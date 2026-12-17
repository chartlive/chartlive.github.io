#!/usr/bin/env python3
"""v4.8.1 검수 — 알림 토스트 정리 · 우측하단 맨 위로 버튼 · AI 비서 명령 확장 · 뒤로가기 2회 가드 · 매매동향 날짜 경계/라벨.

원칙: 사용자가 실제로 누르는 것과 같은 실제 클릭(mouse/tap)으로 검증한다.
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v481.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v481.py
"""
import argparse, asyncio, functools, http.server, json, os, socketserver, sys, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")

PASS, FAIL = [], []
T0 = time.time()


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(port):
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)) if detail else ""))
    return ok


async def wait_until(pg, js, timeout=15000, step=250):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def tap(pg, sel, what="", nth=0, timeout=12000):
    for _ in range(int(timeout / 250)):
        try:
            els = await pg.query_selector_all(sel)
            if len(els) > nth:
                el = els[nth]
                if await el.is_visible():
                    try:
                        await el.evaluate("e => e.scrollIntoView({ block: 'center', inline: 'center' })")
                    except Exception:
                        pass
                    await pg.wait_for_timeout(120)
                    await el.click(timeout=2500)
                    return True
        except Exception:
            pass
        await pg.wait_for_timeout(250)
    print(f"      (클릭 실패: {what or sel})")
    return False


async def new_page(b, base):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, permissions=[])
    pg = await ctx.new_page()
    errs, con = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: con.append(m.text[:200]) if m.type == "error" else None)
    await pg.goto(base, wait_until="load")
    return ctx, pg, errs, con


# 날짜 칸 경계 세로선 픽셀 검사(중앙값 비교) — 막대·누적 공용
BAR_EDGE_JS = """(cfg) => {
  const cv = cfg.cv;
  const ctx = cv.getContext('2d');
  const dpr = cv.width / cv.clientWidth;
  const img = ctx.getImageData(0, 0, cv.width, cv.height).data;
  const lum = (x, y) => { const i = (Math.round(y) * cv.width + Math.round(x)) * 4; const a = img[i+3] / 255; return (0.2126*img[i] + 0.7152*img[i+1] + 0.0722*img[i+2]) * a; };
  const diffs = [];
  for (const xc of cfg.xs) {
    const xl = Math.round(xc) * dpr + (dpr >> 1);
    const xb = Math.round((xc + Math.max(2.5, cfg.slot * 0.08)) * dpr);
    const ds = [];
    for (let y = Math.round((cfg.top + 3) * dpr); y < Math.round((cv.clientHeight - cfg.bottom - 3) * dpr); y += 2) ds.push(lum(xl, y) - lum(xb, y));
    ds.sort((a, b) => a - b);
    diffs.push(Math.round(ds[Math.floor(ds.length / 2)]));
  }
  return diffs;
}"""


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8912)
    ap.add_argument("--tag", default="v481")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    shot = lambda n: os.path.join(OUT, f"{a.tag}-{n}.png")
    R = {"base": base}

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])

        # ═══════════ 0) 로드 · 버전 · 새 버튼 ═══════════
        ctx, pg, errs, con = await new_page(b, base)
        await wait_until(pg, "() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", 25000)
        R["ver"] = await pg.evaluate("""() => ({
            app: (typeof VERSION === 'string' ? VERSION : '?'),
            mod: (window.ML_V480 && ML_V480.version) || null,
            btn: !!document.querySelector('#scrollTopBtn'),
            btnHiddenTop: (document.querySelector('#scrollTopBtn') || {}).hidden,
            state0: history.state, hash0: location.hash, hlen0: history.length
        })""")
        check("앱 버전 v4.8.2", R["ver"]["app"] in ("v4.8.1", "v4.8.2"), R["ver"]["app"])
        check("위젯 모듈 4.8.2", R["ver"]["mod"] in ("4.8.1", "4.8.2"), R["ver"]["mod"])
        check("#scrollTopBtn 존재 · 맨 위에서 숨김", R["ver"]["btn"] and R["ver"]["btnHiddenTop"] is True)
        check("로드 직후(제스처 전) pushState 없음 — history.state 비어 있음",
              R["ver"]["state0"] is None and R["ver"]["hash0"] == "", [R["ver"]["state0"], R["ver"]["hash0"]])

        # ═══════════ 1) 자동 알림 토스트 제거 · 토스트 단일화 ═══════════
        auto_ok = await pg.evaluate("""async () => {
            await ML_V480.notify('거시 속보', '자동 백그라운드 알림 확인용', { tag: 'ml481-auto' });
            await new Promise(r => setTimeout(r, 400));
            return { w480: document.querySelectorAll('.w480-toast').length,
                     appOn: !!document.querySelector('#toast.on') };
        }""")
        await pg.wait_for_timeout(600)
        auto_after = await pg.evaluate("""() => ({ w480: document.querySelectorAll('.w480-toast').length,
                     appOn: !!document.querySelector('#toast.on') })""")
        R["autoToast"] = {"at0": auto_ok, "at600": auto_after}
        check("자동 알림 notify → 앱 하단 토스트 안 뜸(0개)",
              auto_after["w480"] == 0 and not auto_after["appOn"], auto_after)

        await pg.evaluate("() => ML_V480.notify('테스트 알림', '직접 누른 테스트 알림', { inApp: true })")
        got1 = await wait_until(pg, "() => document.querySelector('#toast.on') && document.querySelector('#toast').innerText.includes('직접 누른 테스트')", 4000)
        one = await pg.evaluate("""() => ({
            w480: document.querySelectorAll('.w480-toast').length,
            appOn: document.querySelectorAll('#toast.on').length,
            text: (document.querySelector('#toast') || {}).innerText || '' })""")
        R["inAppToast"] = one
        check("사용자 테스트(inApp) → 앱 토스트 1개만(이중 X)", got1 and one["w480"] == 0 and one["appOn"] == 1, one)
        await wait_until(pg, "() => !document.querySelector('#toast.on')", 8000, step=300)

        # ═══════════ 2) 홈을 스크롤·대기하는 동안 기사/자동 토스트 0 ═══════════
        seen = await pg.evaluate("""() => new Promise(resolve => {
            const hits = [];
            const t0 = Date.now();
            const tick = () => {
              const w = [...document.querySelectorAll('.w480-toast')].map(e => e.innerText.slice(0, 60));
              const t = document.querySelector('#toast.on');
              if (w.length) hits.push({ t: Date.now() - t0, w });
              if (t) hits.push({ t: Date.now() - t0, app: t.innerText.slice(0, 60) });
              if (Date.now() - t0 < 14000) setTimeout(tick, 200); else resolve(hits);
            };
            let y = 0, dir = 1;
            const sc = setInterval(() => {
              y += dir * 260;
              if (y > 2600) { dir = -1; y = 2600; }
              if (y < 0) { y = 0; }
              window.scrollTo(0, Math.max(0, y));
            }, 180);
            setTimeout(() => clearInterval(sc), 12000);
            tick();
        })""")
        R["scrollToastHits"] = seen
        check("14초 스크롤·대기 중 하단 기사/자동 토스트 0건", len(seen) == 0, seen[:3])
        await pg.evaluate("() => window.scrollTo(0, 0)")
        await pg.wait_for_timeout(400)

        # ═══════════ 3) 맨 위로 버튼 — 위치·동작 ═══════════
        await pg.evaluate("() => window.scrollTo(0, 200)")
        await pg.wait_for_timeout(350)
        h200 = await pg.evaluate("() => document.querySelector('#scrollTopBtn').hidden")
        await pg.evaluate("() => window.scrollTo(0, 420)")
        await pg.wait_for_timeout(400)
        st = await pg.evaluate("""() => {
            const btn = document.querySelector('#scrollTopBtn'), nav = document.querySelector('.tabbar');
            const r = btn.getBoundingClientRect(), nb = nav.getBoundingClientRect();
            const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
            const top = document.elementFromPoint(cx, cy);
            return { hidden: btn.hidden, scrollY: Math.round(scrollY),
                     rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)],
                     right: Math.round(r.right), bottom: Math.round(r.bottom),
                     navTop: Math.round(nb.top), navBottom: Math.round(nb.bottom), vw: innerWidth,
                     topEl: top ? (top.id || top.className || top.tagName) : null,
                     inBtn: !!(top && top.closest && top.closest('#scrollTopBtn')),
                     aria: btn.getAttribute('aria-label') };
        }""")
        R["btnGeo"] = st
        check("scrollY 200(≤240)에서는 숨김", h200 is True)
        check("스크롤 다운 → #scrollTopBtn 표시", st["hidden"] is False and st["scrollY"] > 240, st["scrollY"])
        check("40×40 원형 · 우측 14px 고정", abs(st["rect"][2] - 40) <= 1 and abs(st["rect"][3] - 40) <= 1
              and abs(st["right"] - (st["vw"] - 14)) <= 1, st["rect"])
        check("하단 탭바(.tabbar) 바로 위 12px — 탭바 안 가림", abs(st["navTop"] - st["bottom"] - 12) <= 1.5
              and st["bottom"] <= st["navTop"], {"bottom": st["bottom"], "navTop": st["navTop"]})
        check("버튼이 최상단에서 클릭 가능(가려짐 없음)", st["inBtn"], st["topEl"])
        await pg.screenshot(path=shot("scroll-top"))
        rr = st["rect"]
        await pg.mouse.click(rr[0] + rr[2] / 2, rr[1] + rr[3] / 2)
        up = await wait_until(pg, "() => window.scrollY === 0", 3500, step=100)
        await pg.wait_for_timeout(350)
        after = await pg.evaluate("() => ({ y: window.scrollY, hidden: document.querySelector('#scrollTopBtn').hidden })")
        R["btnAfterClick"] = after
        check("실제 클릭 → 맨 위(scrollY 0)로 이동 · 버튼 숨김", up and after["y"] == 0 and after["hidden"] is True, after)

        await pg.evaluate("() => window.scrollTo(0, 900)")
        await pg.wait_for_timeout(400)
        v1 = await pg.evaluate("() => !document.querySelector('#scrollTopBtn').hidden")
        await tap(pg, ".tabbar [data-nav=\"news\"]", "뉴스 탭")
        await pg.wait_for_timeout(500)
        v2 = await pg.evaluate("() => ({ y: window.scrollY, hidden: document.querySelector('#scrollTopBtn').hidden })")
        R["tabSwitch"] = {"shownBefore": v1, "after": v2}
        check("탭 전환 → scrollY 0 · 버튼 즉시 숨김", v1 and v2["y"] == 0 and v2["hidden"] is True, v2)

        await tap(pg, ".tabbar [data-nav=\"home\"]", "홈 탭")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => window.scrollTo(0, 700)")
        await pg.wait_for_timeout(400)
        v3 = await pg.evaluate("() => !document.querySelector('#scrollTopBtn').hidden")
        await tap(pg, "#alertBtn", "헤더 알림 🔔")
        await wait_until(pg, "() => !!document.querySelector('.w480-modal-wrap')", 6000)
        await pg.wait_for_timeout(300)
        v4 = await pg.evaluate("() => document.querySelector('#scrollTopBtn').hidden")
        await tap(pg, ".w480-modal-wrap .w480-modal-x", "알림 설정 ✕")
        await wait_until(pg, "() => !document.querySelector('.w480-modal-wrap')", 6000)
        await pg.wait_for_timeout(400)
        v5 = await pg.evaluate("() => ({ hidden: document.querySelector('#scrollTopBtn').hidden, y: Math.round(scrollY) })")
        R["modalHide"] = {"before": v3, "whileOpen": v4, "after": v5}
        check("모달 열림 → 맨 위로 버튼 숨김 · 닫으면 복귀", v3 and v4 is True and (v5["y"] <= 240 or v5["hidden"] is False), R["modalHide"])

        # ═══════════ 4) 💬 AI 비서 — 추천 칩 12개 · 새 명령 실답변 ═══════════
        await pg.evaluate("() => { document.querySelector('#v480HomeTopSlot').scrollIntoView({block:'start'}); }")
        await pg.wait_for_timeout(500)
        chips = await pg.evaluate("() => [...document.querySelectorAll('#v480HomeTopSlot .w480-chips .w480-chip')].map(e => e.innerText.trim())")
        R["aiChips"] = chips
        check("AI 추천 칩 12개", len(chips) == 12, len(chips))
        need = ["급등", "거래대금", "미증시", "김프", "환율", "D램", "수급", "속보"]
        check("새 추천 칩 8종 포함", all(any(w in c for c in chips) for w in need), chips)

        async def chip_ask(idx, what, expect_re, timeout=22000):
            n0 = await pg.evaluate("() => document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub.ai:not(.on)').length")
            ok_tap = await tap(pg, "#v480HomeTopSlot .w480-chips .w480-chip", what, idx)
            got = False
            for _ in range(int(timeout / 300)):
                r = await pg.evaluate("""(n0) => {
                    const list = [...document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub.ai:not(.on)')];
                    if (list.length <= n0) return null;
                    return { t: list[list.length - 1].innerText.replace(/\\n+/g, ' | ').slice(0, 260),
                             h: list[list.length - 1].innerHTML.length };
                }""", n0)
                if r and r["t"]:
                    got = r
                    break
                await pg.wait_for_timeout(300)
            txt = (got or {}).get("t", "")
            has_digit = any(ch.isdigit() for ch in txt)
            return {"tapped": ok_tap, "text": txt, "digits": has_digit, "ok": bool(got) and has_digit and (expect_re is None or expect_re in txt), "raw": got}

        ai_res = {}
        for idx, what, ex in ((4, "🔥 오늘 급등 TOP 5", "급등"), (5, "💰 거래대금 TOP 5", "거래대금"),
                              (8, "💵 환율 얼마야?", "환율"), (9, "💾 D램 현물가", "D램"),
                              (11, "📰 오늘 주요 속보", "속보")):
            ai_res[what] = await chip_ask(idx, what, ex)
            rr2 = ai_res[what]
            check(f"AI 칩 '{what}' 클릭 → 실제 데이터 답변", rr2["tapped"] and rr2["ok"], rr2["text"][:110])
            if ex == "급등":
                await pg.screenshot(path=shot("ai-ranking"))
        # 미증시 · 김프 · 코스닥·선물 수급 칩도
        for idx, what, ex in ((6, "🇺🇸 미증시·나스닥 어때?", "미증시"), (7, "🪙 비트코인·김프", "김프"),
                              (10, "📊 코스닥·선물 수급", "수급")):
            ai_res[what] = await chip_ask(idx, what, ex)
            rr2 = ai_res[what]
            check(f"AI 칩 '{what}' 클릭 → 실제 데이터 답변", rr2["tapped"] and rr2["ok"], rr2["text"][:110])
        R["aiAnswers"] = {k: v["text"][:200] for k, v in ai_res.items()}
        # 도움말 — 입력칸에 직접 입력 후 전송
        n0 = await pg.evaluate("() => document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub.ai:not(.on)').length")
        inp = await pg.query_selector("#v480HomeTopSlot .w480-form input")
        if inp:
            await inp.click()
            await inp.fill("도움말")
            await inp.press("Enter")
        got = None
        for _ in range(40):
            got = await pg.evaluate("""(n0) => {
                const list = [...document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub.ai:not(.on)')];
                if (list.length <= n0) return null;
                return list[list.length - 1].innerText.replace(/\\n+/g, ' | ').slice(0, 260);
            }""", n0)
            if got:
                break
            await pg.wait_for_timeout(300)
        R["aiHelp"] = got
        check("'도움말' 입력 → 명령어 안내 답변", bool(got) and ("물어" in got or "종목" in got or "수급" in got), (got or "")[:110])
        await pg.screenshot(path=shot("ai-help"))
        await pg.evaluate("() => window.scrollTo(0, 0)")

        # ═══════════ 5) 매매동향 차트 — 날짜 경계·라벨 ═══════════
        await wait_until(pg, "() => document.querySelectorAll('#hTrend [data-trvw]').length > 0", 25000)
        R["trendViews"] = {}
        for vw, n_exp in (("day", 10), ("week", 8), ("month", 6)):
            await tap(pg, f"#hTrend [data-trvw=\"{vw}\"]", f"매매동향 {vw}")
            await wait_until(pg, f"() => MKT_TREND.view === '{vw}' && MKT_TREND.busy === false", 15000)
            await pg.wait_for_timeout(900)
            info = await pg.evaluate("""(vw) => {
                const cv = document.querySelector('#hTrCv'); if (!cv) return null;
                const slots = cv.__trSlots || [];
                const rows = (MKT_TREND.rows[MKT_TREND.sel] || (MKT_TREND.data[MKT_TREND.sel] ? [MKT_TREND.data[MKT_TREND.sel]] : [])).slice().sort((a,b)=>a.d<b.d?-1:1);
                const g = trAgg(rows, vw);
                const labs = trAxisLabels(g, g.trMode);
                const cssW = cv.clientWidth, dpr = cv.width / cssW;
                const padL = 4, padR = 4, top = 8, bottom = 18;
                const plotW = cssW - padL - padR, slot = plotW / Math.max(1, slots.length);
                const c2 = document.createElement('canvas').getContext('2d');
                trFont(c2, 8.5, 700);
                const widest8 = Math.max(...labs.map(s => c2.measureText(s).width));
                const px = widest8 > slot - 2 ? Math.max(6.5, Math.round(8.5 * (slot - 2) / widest8 * 10) / 10) : 8.5;
                trFont(c2, px, 700);
                const widest = Math.max(...labs.map(s => c2.measureText(s).width));
                return { view: MKT_TREND.view, slots: slots.length, labels: labs, slot: +slot.toFixed(1), fontPx: px,
                         widest: +widest.toFixed(1), fits: widest <= slot - 1.5,
                         xs: slots.slice(1).map((_, i) => padL + slot * (i + 1)), cssH: cv.clientHeight };
            }""", vw)
            if info:
                diffs = await pg.evaluate(BAR_EDGE_JS, {"cv": "#hTrCv", "xs": info["xs"], "slot": info["slot"], "top": 8, "bottom": 18}) if False else None
                diffs = await pg.evaluate("""(cfg) => {
                  const cv = document.querySelector(cfg.sel);
                  const ctx = cv.getContext('2d');
                  const dpr = cv.width / cv.clientWidth;
                  const img = ctx.getImageData(0, 0, cv.width, cv.height).data;
                  const lum = (x, y) => { const i = (Math.round(y) * cv.width + Math.round(x)) * 4; const a = img[i+3] / 255; return (0.2126*img[i] + 0.7152*img[i+1] + 0.0722*img[i+2]) * a; };
                  const diffs = [];
                  for (const xc of cfg.xs) {
                    const xl = Math.round(xc) * dpr + (dpr >> 1);
                    const xb = Math.round((xc + Math.max(2.5, cfg.slot * 0.08)) * dpr);
                    const ds = [];
                    for (let y = Math.round((cfg.top + 3) * dpr); y < Math.round((cv.clientHeight - cfg.bottom - 3) * dpr); y += 2) ds.push(lum(xl, y) - lum(xb, y));
                    ds.sort((a, b) => a - b);
                    diffs.push(Math.round(ds[Math.floor(ds.length / 2)]));
                  }
                  /* 교차 배경띠: 막대 없는 칸 왼쪽 여백(6% 지점)에서 짝수 칸·홀수 칸 밝기 */
                  const nSlots = cfg.xs.length + 1;
                  const bandLum = Array.from({length: nSlots}, (_, k) => lum(Math.round((4 + cfg.slot * k + cfg.slot * 0.06) * dpr), Math.round((cfg.top + 4) * dpr)));
                  return { diffs, bandEven: bandLum.filter((_, i) => i % 2 === 0), bandOdd: bandLum.filter((_, i) => i % 2 === 1) };
                }""", {"sel": "#hTrCv", "xs": info["xs"], "slot": info["slot"], "top": 8, "bottom": 18})
                info["lineDiffs"] = diffs["diffs"]
                ev = sum(diffs["bandEven"]) / max(1, len(diffs["bandEven"]))
                od = sum(diffs["bandOdd"]) / max(1, len(diffs["bandOdd"]))
                info["bandContrast"] = round(ev - od, 1)
            R["trendViews"][vw] = info
            if not info:
                check(f"매매동향 {vw} 차트 렌더", False)
                continue
            check(f"매매동향 {vw}: 슬롯 {n_exp}칸", info["slots"] == n_exp, info["slots"])
            check(f"매매동향 {vw}: 모든 칸 날짜 라벨 {n_exp}개", len(info["labels"]) == n_exp and all(info["labels"]), info["labels"])
            check(f"매매동향 {vw}: 라벨이 칸 폭 안에 들어감(겹침 0)", info["fits"],
                  {"slot": info["slot"], "fontPx": info["fontPx"], "widest": info["widest"]})
            check(f"매매동향 {vw}: 경계 세로선 대비(>10) 전부", info["lineDiffs"] and min(info["lineDiffs"]) > 10, info["lineDiffs"])
            check(f"매매동향 {vw}: 교차 배경띠(짝수>홀수)", info["bandContrast"] > 2.5, info["bandContrast"])
            if vw == "day":
                await pg.evaluate("() => { const s = document.querySelector('#hTrendSec'); s && s.scrollIntoView({block:'center'}); }")
                await pg.wait_for_timeout(500)
                await pg.screenshot(path=shot("trend-clear"))
                el = await pg.query_selector("#hTrendSec")
                if el:
                    await el.screenshot(path=shot("trend-home-day-sec"))
        for vw in ("week", "month"):
            await tap(pg, f"#hTrend [data-trvw=\"{vw}\"]", f"매매동향 {vw}")
            await wait_until(pg, f"() => MKT_TREND.view === '{vw}' && MKT_TREND.busy === false", 15000)
            await pg.wait_for_timeout(900)
            await pg.evaluate("() => { const s = document.querySelector('#hTrendSec'); s && s.scrollIntoView({block:'center'}); }")
            await pg.wait_for_timeout(300)
            el = await pg.query_selector("#hTrendSec")
            if el:
                await el.screenshot(path=shot(f"trend-home-{vw}-sec"))

        # ── 종목 상세(삼성전자) 매동 차트 ──
        await pg.evaluate("() => { setNav('market'); selectTab('stk'); openSheet('samsung'); }")
        ok_sec = await wait_until(pg, "() => !!document.querySelector('#dTrendSec table')", 30000, step=500)
        R["stockSec"] = ok_sec
        check("삼성전자 상세 → 투자자 매매동향 섹션", ok_sec)
        if ok_sec:
            await pg.wait_for_timeout(1200)
            cum = await pg.evaluate("""() => {
                const cv = document.querySelector('#dTrendCv'); if (!cv) return null;
                const slots = cv.__trSlots || [];
                const rows = (STK_TREND.get(String(CH.item.key)) || {}).rows || [];
                const g = stkGroups(rows);
                let p = 0, f = 0, o = 0;
                const cum = g.map((r) => { p += r.p || 0; f += r.f || 0; o += r.o || 0; return { p, f, o }; });
                const ctx = cv.getContext('2d');
                const padR = trCumPadR(ctx, (v) => trQty(v), cum);
                const plotW = cv.clientWidth - 3 - padR;
                const step = slots.length > 1 ? plotW / (slots.length - 1) : plotW;
                return { view: STK_VIEW.view, mode: STK_VIEW.mode, slots: slots.length, step: +step.toFixed(1),
                         xs: slots.slice(1).map((_, i) => 3 + step * (i + 1)), labels: trAxisLabels(g, g.trMode) };
            }""")
            if cum:
                diffs = await pg.evaluate("""(cfg) => {
                  const cv = document.querySelector('#dTrendCv');
                  const ctx = cv.getContext('2d');
                  const dpr = cv.width / cv.clientWidth;
                  const img = ctx.getImageData(0, 0, cv.width, cv.height).data;
                  const lum = (x, y) => { const i = (Math.round(y) * cv.width + Math.round(x)) * 4; const a = img[i+3] / 255; return (0.2126*img[i] + 0.7152*img[i+1] + 0.0722*img[i+2]) * a; };
                  const out = [];
                  for (const xc of cfg.xs) {
                    const xl = Math.round(xc) * dpr + (dpr >> 1);
                    const xb = Math.round((xc + Math.max(2.5, cfg.slot * 0.08)) * dpr);
                    const ds = [];
                    for (let y = Math.round((12 + 3) * dpr); y < Math.round((cv.clientHeight - 17 - 3) * dpr); y += 2) ds.push(lum(xl, y) - lum(xb, y));
                    ds.sort((a, b) => a - b);
                    out.push(Math.round(ds[Math.floor(ds.length / 2)]));
                  }
                  return out;
                }""", {"xs": cum["xs"], "slot": cum["step"]})
                cum["diffs"] = diffs
            R["stockCum"] = cum
            if cum:
                check("종목 매동(누적 추세): 슬롯 10개 · 지점마다 세로 구분선", cum["slots"] == 10 and len(cum["labels"]) == 10
                      and min(cum["diffs"]) > 8, {"labels": cum["labels"], "diffs": cum["diffs"]})
            await pg.evaluate("() => { const s = document.querySelector('#dTrendSec'); s && s.scrollIntoView({block:'center'}); }")
            await pg.wait_for_timeout(400)
            el = await pg.query_selector("#dTrendSec")
            if el:
                await el.screenshot(path=shot("trend-stock-cum-sec"))
            await tap(pg, "#dTrend [data-stm=\"bar\"]", "종목 매동 막대")
            await pg.wait_for_timeout(700)
            bar = await pg.evaluate("""() => {
                const cv = document.querySelector('#dTrendCv'); if (!cv) return null;
                const slots = cv.__trSlots || [];
                const rows = (STK_TREND.get(String(CH.item.key)) || {}).rows || [];
                const g = stkGroups(rows);
                const labs = trAxisLabels(g, g.trMode);
                const cssW = cv.clientWidth, cssH = cv.clientHeight;
                const padL = 4, padR = 4, top = 8, bottom = 18;
                const plotW = cssW - padL - padR, slot = plotW / Math.max(1, slots.length);
                return { mode: STK_VIEW.mode, slots: slots.length, labels: labs, slot: +slot.toFixed(1), cssH,
                         xs: slots.slice(1).map((_, i) => padL + slot * (i + 1)) };
            }""")
            if bar:
                diffs = await pg.evaluate("""(cfg) => {
                  const cv = document.querySelector('#dTrendCv');
                  const ctx = cv.getContext('2d');
                  const dpr = cv.width / cv.clientWidth;
                  const img = ctx.getImageData(0, 0, cv.width, cv.height).data;
                  const lum = (x, y) => { const i = (Math.round(y) * cv.width + Math.round(x)) * 4; const a = img[i+3] / 255; return (0.2126*img[i] + 0.7152*img[i+1] + 0.0722*img[i+2]) * a; };
                  const out = [];
                  for (const xc of cfg.xs) {
                    const xl = Math.round(xc) * dpr + (dpr >> 1);
                    const xb = Math.round((xc + Math.max(2.5, cfg.slot * 0.08)) * dpr);
                    const ds = [];
                    for (let y = Math.round((8 + 3) * dpr); y < Math.round((cv.clientHeight - 18 - 3) * dpr); y += 2) ds.push(lum(xl, y) - lum(xb, y));
                    ds.sort((a, b) => a - b);
                    out.push(Math.round(ds[Math.floor(ds.length / 2)]));
                  }
                  return out;
                }""", {"xs": bar["xs"], "slot": bar["slot"]})
                bar["diffs"] = diffs
            R["stockBar"] = bar
            if bar:
                check("종목 매동(막대): 슬롯 10칸 · 모든 날짜 라벨 · 경계선", bar["slots"] == 10 and len(bar["labels"]) == 10
                      and min(bar["diffs"]) > 10, {"labels": bar["labels"], "diffs": bar["diffs"]})
            el = await pg.query_selector("#dTrendSec")
            if el:
                await pg.screenshot(path=shot("trend-clear-stock"))
                await el.screenshot(path=shot("trend-stock-bar-sec"))
            for vw in ("week", "month"):
                await tap(pg, f"#dTrend [data-stv=\"{vw}\"]", f"종목 매동 {vw}")
                await wait_until(pg, f"() => STK_VIEW.view === '{vw}' && !!document.querySelector('#dTrendCv')", 20000)
                await pg.wait_for_timeout(1200)
                info = await pg.evaluate("""(vw) => {
                    const cv = document.querySelector('#dTrendCv'); if (!cv) return null;
                    const slots = cv.__trSlots || [];
                    const rows = (STK_TREND.get(String(CH.item.key)) || {}).rows || [];
                    const g = stkGroups(rows);
                    return { view: STK_VIEW.view, mode: STK_VIEW.mode, slots: slots.length, labels: trAxisLabels(g, g.trMode) };
                }""", vw)
                R[f"stock-{vw}"] = info
                if info:
                    nexp = 8 if vw == "week" else 6
                    check(f"종목 매동 {vw}(누적): 슬롯 {nexp} · 라벨 전부", info["slots"] == nexp and len(info["labels"]) == nexp, info["labels"])

        # ═══════════ 6) 뒤로가기 2회 가드 — 새 페이지에서 ═══════════
        ctx2, pg2, errs2, con2 = await new_page(b, base)
        await wait_until(pg2, "() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", 25000)
        b0 = await pg2.evaluate("() => ({ hlen: history.length, state: history.state, hash: location.hash })")
        R["back0"] = b0
        check("뒤로가기: 로드 직후 pushState 없음(제스처 전)", b0["state"] is None and b0["hash"] == "", b0)
        # 비상호작용 요소(AI 카드 제목)를 실제로 한 번 탭한다 — 화면을 연다거나 하는 동작 없이 신뢰된 제스처만 만든다
        hb = await pg2.query_selector('#v480HomeTopSlot .w480-ai .w480-hd-t')
        box = await hb.bounding_box() if hb else None
        if box:
            await pg2.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
        else:
            await pg2.mouse.click(195, 100)
        await pg2.wait_for_timeout(500)
        no_ov = await pg2.evaluate("""() => ({ sheet: !document.querySelector('#sheet').hidden,
            wm: !!document.querySelector('.w480-modal-wrap'), modal: !document.querySelector('#modal').hidden }) """)
        b1 = await pg2.evaluate("() => ({ hlen: history.length, state: history.state, hash: location.hash })")
        R["back1"] = {**b1, "ov": no_ov}
        check("첫 신뢰 제스처(오버레이 없음) 후 history.length +1 · state.ml=1 · #app",
              not any(no_ov.values()) and b1["hlen"] == b0["hlen"] + 1 and (b1["state"] or {}).get("ml") == 1 and b1["hash"] == "#app", R["back1"])
        await pg2.go_back()
        await pg2.wait_for_timeout(800)
        b2 = await pg2.evaluate("""() => ({ alive: !!document.querySelector('#v480HomeTopSlot .w480-ai'),
            state: history.state, hash: location.hash, url: location.href,
            toastOn: !!document.querySelector('#toast.on'),
            toastTxt: (document.querySelector('#toast') || {}).innerText || '' })""")
        R["back2"] = b2
        check("첫 뒤로가기 → 앱 유지(이탈 X) · 해시 제거", b2["alive"] and b2["hash"] == "" and (b2["state"] or {}).get("ml") != 1, b2["url"])
        check("첫 뒤로가기 → 안내 토스트('한 번 더'/'종료')", b2["toastOn"] and ("한 번 더" in b2["toastTxt"] or "종료" in b2["toastTxt"]), b2["toastTxt"][:60])
        await pg2.wait_for_timeout(400)
        mid = await pg2.evaluate("() => ({ state: history.state, timer: BACK_GUARD.timer ? 1 : 0 })")
        R["backMid"] = mid
        check("2초 안내 중에는 가드를 다시 얹지 않음", (mid["state"] or {}).get("ml") != 1, mid)
        await pg2.wait_for_timeout(2100)
        b3 = await pg2.evaluate("() => ({ state: history.state, hash: location.hash, timer: BACK_GUARD.timer ? 1 : 0 })")
        R["back3"] = b3
        check("2초 뒤 가드 재장착(state.ml=1 · #app)", (b3["state"] or {}).get("ml") == 1 and b3["hash"] == "#app", b3)

        await tap(pg2, "#alertBtn", "헤더 알림 🔔")
        await wait_until(pg2, "() => !!document.querySelector('.w480-modal-wrap')", 6000)
        await pg2.go_back()
        await pg2.wait_for_timeout(900)
        b4 = await pg2.evaluate("""() => ({ alive: !!document.querySelector('#v480HomeTopSlot .w480-ai'),
            modal: !!document.querySelector('.w480-modal-wrap'), state: history.state, hash: location.hash })""")
        R["backOverlay"] = b4
        check("오버레이(모달)에서 뒤로가기 → 모달만 닫힘 · 앱 유지 · 가드 재장착",
              b4["alive"] and not b4["modal"] and (b4["state"] or {}).get("ml") == 1, b4)

        got_rank = await wait_until(pg2, "() => document.querySelectorAll('#v480HomeBottomSlot .w480-rank .w480-rk').length >= 5", 25000)
        if got_rank:
            await tap(pg2, "#v480HomeBottomSlot .w480-rank .w480-rk", "랭킹 1위")
        else:
            # v4.8.2 · 장 시작 전(프리마켓)에는 급등 랭킹이 비어 온다 — 시장 목록 첫 행으로 시트를 연다
            await pg2.evaluate("() => { setNav('market'); state.tab='idx'; buildTabs(); try{renderList();}catch(e){} }")
            await pg2.wait_for_timeout(900)
            await tap(pg2, "#list .row", "시장 첫 행")
        await wait_until(pg2, "() => !document.querySelector('#sheet').hidden", 12000)
        await pg2.wait_for_timeout(500)
        await pg2.go_back()
        await pg2.wait_for_timeout(1200)
        b5 = await pg2.evaluate("""() => ({ alive: !!document.querySelector('#v480HomeTopSlot .w480-ai'),
            sheetOpen: !document.querySelector('#sheet').hidden, state: history.state, hash: location.hash })""")
        R["backSheet"] = b5
        check("상세 시트에서 뒤로가기 → 시트만 닫힘 · 앱 유지 · 가드 재장착",
              b5["alive"] and not b5["sheetOpen"] and (b5["state"] or {}).get("ml") == 1, b5)

        check("JS 예외 0건(본 페이지)", not errs, errs[:3])
        check("JS 예외 0건(뒤로가기 페이지)", not errs2, errs2[:3])
        badcon = [e for e in con + con2 if "Failed to load resource" not in e and "429" not in e and "upbit" not in e.lower()]
        check("콘솔 오류 0건", not badcon, badcon[:4])

        R["pass"] = PASS
        R["fail"] = FAIL
        R["errors"] = {"p1": errs[:5], "p2": errs2[:5], "con": badcon[:5]}
        await b.close()

    print("\n=== 결과 ===")
    print(f"통과 {len(PASS)} / 실패 {len(FAIL)}")
    if FAIL:
        print("실패: " + ", ".join(FAIL))
    os.makedirs(os.path.join(ROOT, ".tmp"), exist_ok=True)
    with open(os.path.join(ROOT, ".tmp", f"verify_{a.tag}.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

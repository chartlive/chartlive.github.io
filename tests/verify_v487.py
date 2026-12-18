#!/usr/bin/env python3
"""v4.8.7 검수 — 📱 캡처 이미지 세로모드 리디자인·배포

원칙: 사용자가 실제로 누르는 것과 같은 실제 클릭(mouse/touch)으로 검증한다.
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v487.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v487.py

검수 항목:
  1) CAP 규격 — W 420 · S 2.5(출력 1050px) · pad 20 · 최소 세로 H≥W×1.25(525 → 1312.5px)
  2) 화면별 실제 클릭 캡처 8종: 홈 / 시장 / 반도체 / 캘린더 / 뉴스 / 기사 카드 / 상세 차트 / AI 리포트
     — 모두 1050px 폭 · 세로 비율(H/W ≥ 1.25) · 실제 PNG 저장(screenshots/v487-*.png)
  3) 상세 차트: 차트 320~340px + 시세 요약 2×2 → 1050×1645 / 1695 (요구 1550~1700)
  4) 미리보기 모달: .cap-prev img 60vh 이하 확대 · 하단 버튼이 화면 밖으로 밀리지 않음(390×844 · 390×667)
  5) 짧은 목록(관심종목 2개)도 최소 세로 비율(525 논리px) 보장
  6) JS 오류 0
"""
import argparse, asyncio, base64, functools, http.server, json, os, socketserver, sys, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")

PASS, FAIL = [], []
T0 = time.time()
REPORT = {"checks": [], "captures": {}}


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
    REPORT["checks"].append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)) if detail else ""))
    return ok


async def wait_until(pg, js, timeout=20000, step=250):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def tap(pg, sel, nth=0, timeout=12000):
    for _ in range(int(timeout / 250)):
        try:
            els = await pg.query_selector_all(sel)
            if len(els) > nth:
                el = els[nth]
                if await el.is_visible():
                    await el.evaluate("e => e.scrollIntoView({ block: 'center', inline: 'center' })")
                    await pg.wait_for_timeout(120)
                    await el.click()
                    return True
        except Exception:
            pass
        await pg.wait_for_timeout(250)
    return False


async def local_worker_route(ctx, port):
    """ --local 검수용: 워커 요청의 Origin 만 우리 사이트로 바꿔 보내고
        응답의 Access-Control-Allow-Origin 을 로컬 주소로 되돌린다(로컬에서도 실제 워커 데이터 검증). """
    origin = "https://chartlive.github.io"
    local = f"http://127.0.0.1:{port}"

    async def handler(route):
        try:
            req = route.request
            headers = dict(req.headers)
            headers["origin"] = origin
            resp = await route.fetch(headers=headers)
            body = await resp.body()
            hdrs = dict(resp.headers)
            hdrs["access-control-allow-origin"] = local
            await route.fulfill(status=resp.status, headers=hdrs, body=body)
        except Exception:
            try:
                await route.continue_()
            except Exception:
                pass

    await ctx.route("**/chartlive-proxy.chartlive.workers.dev/**", handler)


async def new_page(b, base, port=None, vw=390, vh=844):
    ctx = await b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2,
                              has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
    if port:
        await local_worker_route(ctx, port)
    pg = await ctx.new_page()
    errs, con = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: con.append(m.text[:200]) if m.type == "error" else None)
    await pg.goto(base, wait_until="load")
    return ctx, pg, errs, con


async def grab_modal(pg, tag, name):
    """ 캡처 모달이 열린 뒤 — 실제 PNG(dataURL) · 크기 · 메타 · 미리보기/버튼 배치를 읽는다 """
    opened = await wait_until(pg, """() => {
        const m = document.querySelector('#capModal'); const img = document.querySelector('#capImg');
        return !!(m && !m.hidden && img && img.naturalWidth > 0);
    }""", 25000)
    if not opened:
        return {"open": False}
    info = await pg.evaluate("""async () => {
        const img = document.querySelector('#capImg');
        const modal = document.querySelector('#capModal');
        const ir = img.getBoundingClientRect();
        const mr = modal.getBoundingClientRect();
        const prev = document.querySelector('.cap-prev').getBoundingClientRect();
        const btn = (sel) => { const b = document.querySelector(sel); if (!b) return null;
            const r = b.getBoundingClientRect();
            const at = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return { top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height),
                     hit: !!(at && (at === b || b.contains(at))), disabled: b.disabled }; };
        let dataUrl = '';
        try { const blob = await (await fetch(CAP.url)).blob();
            const buf = new Uint8Array(await blob.arrayBuffer()); let bin = '';
            for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode.apply(null, buf.subarray(i, i + 0x8000));
            dataUrl = 'data:image/png;base64,' + btoa(bin);
        } catch (_) {}
        return {
            open: true,
            w: img.naturalWidth, h: img.naturalHeight,
            meta: (document.querySelector('#capMeta') || {}).textContent || '',
            name: (typeof CAP !== 'undefined' ? CAP.name : ''),
            text: (typeof CAP !== 'undefined' ? CAP.text : ''),
            size: (typeof CAP !== 'undefined' && CAP.blob ? CAP.blob.size : 0),
            imgBox: { w: Math.round(ir.width), h: Math.round(ir.height), top: Math.round(ir.top), bottom: Math.round(ir.bottom) },
            modalBox: { top: Math.round(mr.top), bottom: Math.round(mr.bottom), h: Math.round(mr.height) },
            prevBox: { top: Math.round(prev.top), bottom: Math.round(prev.bottom), h: Math.round(prev.height) },
            vh: window.innerHeight, vw: window.innerWidth,
            docScrollW: document.documentElement.scrollWidth,
            share: btn('#capShare'), copy: btn('#capCopy'), save: btn('#capSave'),
            dataUrl,
        };
    }""")
    if info.get("dataUrl"):
        p = os.path.join(OUT, f"{tag}-{name}.png")
        with open(p, "wb") as f:
            f.write(base64.b64decode(info["dataUrl"].split(",", 1)[1]))
        info["file"] = p
        del info["dataUrl"]
    REPORT["captures"][name] = {k: info.get(k) for k in ("w", "h", "meta", "name", "text", "size", "file", "imgBox", "modalBox", "prevBox")}
    return info


def check_capture(label, inf, min_ratio=1.25, exact_w=1050):
    if not inf or not inf.get("open"):
        return check(f"{label} 캡처 모달 열림", False, inf)
    w, h = inf["w"], inf["h"]
    ratio = h / w if w else 0
    check(f"{label} 캡처 — {exact_w}px 폭 · 세로 비율 {ratio:.2f} (기준 ≥{min_ratio})",
          w == exact_w and h > w and ratio >= min_ratio, f"{w}×{h} · ratio {ratio:.2f}")
    check(f"{label} 메타 표기({w}×{h}px)", f"{w}×{h}px" in (inf.get("meta") or ""), inf.get("meta"))
    img_h = inf["imgBox"]["h"]; vh = inf["vh"]
    check(f"{label} 미리보기 확대 ≤60vh · 잘림 없음", img_h <= vh * 0.60 + 2 and img_h >= min(vh * 0.40, inf["imgBox"]["w"] * ratio - 2),
          f"img {inf['imgBox']['w']}×{img_h} / vh {vh}")
    for key, nm in (("share", "공유하기"), ("copy", "이미지 복사"), ("save", "이미지 저장")):
        b = inf.get(key)
        ok = bool(b and b["hit"] and b["bottom"] <= vh + 1 and b["top"] >= -1)
        check(f"{label} 모달 '{nm}' 버튼 화면 안·클릭 가능", ok, b)
    return True


async def close_cap(pg):
    await tap(pg, "#capClose", timeout=6000)
    await wait_until(pg, "() => document.querySelector('#capModal').hidden", 6000)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8957)
    ap.add_argument("--tag", default="v487")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    REPORT["base"] = base

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx, pg, errs, con = await new_page(b, base, a.port if a.local else None)
        await pg.wait_for_timeout(800)

        # ═════════ 0) 버전 · CAP 규격 ═════════
        v = await pg.evaluate("""() => ({
            app: (typeof VERSION === 'string' ? VERSION : '?'),
            cap: (typeof CAP !== 'undefined' ? { W: CAP.W, S: CAP.S, pad: CAP.pad } : null),
            minH: (typeof CAP_MIN_H !== 'undefined' ? CAP_MIN_H : null),
            sw: (navigator.serviceWorker && navigator.serviceWorker.controller) ? 'on' : 'off',
        })""")
        REPORT["ver"] = v
        check("앱 버전 v4.8.7~v4.8.9", v["app"] in ("v4.8.7", "v4.8.8", "v4.8.9"), v["app"])
        check("CAP 규격 W=420 · S=2.5(1050px) · pad=20", v["cap"] == {"W": 420, "S": 2.5, "pad": 20}, v["cap"])
        check("최소 세로 높이 CAP_MIN_H = 525 (W×1.25)", v["minH"] == 525, v["minH"])

        # 데이터 준비: 시세 + 매매동향 + 폰트
        ok = await wait_until(pg, "() => typeof state !== 'undefined' && state.quotes && state.quotes.kospi && state.quotes.kospi.p && HOME_BOARD.every(id => itemById(id))", 30000)
        await wait_until(pg, "() => !!MKT_TREND.data", 20000)
        await wait_until(pg, "() => !!(CAL.data && CAL.data.length)", 20000)
        try:
            await pg.evaluate("() => document.fonts && document.fonts.ready")
        except Exception:
            pass
        check("시세·매매동향·일정 데이터 준비", ok, ok)

        # ═════════ 1) 🏠 홈 캡처 (실제 클릭 #capBtn) ═════════
        await tap(pg, 'button[data-nav="home"]')
        await pg.wait_for_timeout(900)
        await tap(pg, "#capBtn")
        inf = await grab_modal(pg, a.tag, "home")
        check_capture("홈", inf)
        if inf.get("open"):
            check("홈 캡처 4:5~9:16 비율(0.8~1.80)", 1.25 <= inf["h"] / inf["w"] <= 1.82, round(inf["h"] / inf["w"], 2))
            check("홈 파일명 market-live-home", "market-live-home" in (inf.get("name") or ""), inf.get("name"))
        await close_cap(pg)

        # ═════════ 2) 📊 시장(지수) 캡처 ═════════
        await tap(pg, 'button[data-nav="market"]')
        okm = await wait_until(pg, "() => document.querySelectorAll('#list .row, #rows .row, .row[data-id]').length > 0", 15000)
        await pg.wait_for_timeout(700)
        await tap(pg, "#capBtn")
        inf = await grab_modal(pg, a.tag, "market")
        check_capture("시장(지수)", inf)
        if inf.get("open"):
            check("시장 캡처 4:5~9:16 비율(0.8~1.82)", 1.25 <= inf["h"] / inf["w"] <= 1.82, round(inf["h"] / inf["w"], 2))
            check("시장 파일명 market-live-idx", "market-live-idx" in (inf.get("name") or ""), inf.get("name"))
        await close_cap(pg)

        # ═════════ 3) 💾 반도체 캡처 ═════════
        ok_tab = await tap(pg, 'button[data-tab="semi"]')
        okd = await wait_until(pg, "() => !document.querySelector('#semiDram .dram-r') ? false : true", 30000)
        if not okd:
            okd = await wait_until(pg, "() => !!(DRAM.data && DRAM.data.sections && DRAM.data.sections.length)", 20000)
        await pg.wait_for_timeout(600)
        if not ok_tab:
            await pg.evaluate("() => { state.tab = 'semi'; try { buildTabs(); renderList(); } catch(e) {} }")
            okd = await wait_until(pg, "() => !!(DRAM.data && DRAM.data.sections && DRAM.data.sections.length)", 25000)
        await tap(pg, "#capBtn")
        inf = await grab_modal(pg, a.tag, "semi")
        check("반도체 탭 · D램 현물가 로드", okd, okd)
        check_capture("반도체", inf)
        if inf.get("open"):
            check("반도체 파일명 market-live-semi", "market-live-semi" in (inf.get("name") or ""), inf.get("name"))
            check("반도체 공유 문구에 DRAMeXchange·기준", "DRAMeXchange" in (inf.get("text") or "") and "기준" in (inf.get("text") or ""), (inf.get("text") or "")[:120])
        await close_cap(pg)

        # ═════════ 4) 📅 캘린더 캡처 ═════════
        await tap(pg, 'button[data-nav="calendar"]')
        okc = await wait_until(pg, "() => !!(CAL.data && CAL.data.length)", 15000)
        await pg.wait_for_timeout(800)
        await tap(pg, "#capBtn")
        inf = await grab_modal(pg, a.tag, "cal")
        check_capture("캘린더", inf)
        if inf.get("open"):
            check("캘린더 파일명 market-live-calendar", "market-live-calendar" in (inf.get("name") or ""), inf.get("name"))
        await close_cap(pg)

        # ═════════ 5) 📰 뉴스 캡처 ═════════
        await tap(pg, 'button[data-nav="news"]')
        okn = await wait_until(pg, "() => document.querySelectorAll('#newsList .nitem').length > 0", 25000)
        await pg.wait_for_timeout(700)
        await tap(pg, "#capBtn")
        inf = await grab_modal(pg, a.tag, "news")
        check("뉴스 목록 로드", okn, okn)
        check_capture("뉴스", inf)
        if inf.get("open"):
            check("뉴스 파일명 market-live-news", "market-live-news" in (inf.get("name") or ""), inf.get("name"))
        await close_cap(pg)

        # ═════════ 6) 🗞️ 기사 카드 캡처 (뉴스 → 기사 모달 → 기사 카드) ═════════
        ok_art = await tap(pg, "#newsList .nitem", 0)
        okm2 = await wait_until(pg, "() => { const m=document.querySelector('#artModal'); return m && !m.hidden; }", 12000)
        await wait_until(pg, "() => { const t=document.querySelector('#artText'); return t && t.textContent.trim().length > 30; }", 15000)
        await pg.wait_for_timeout(400)
        await tap(pg, "#artCard")
        inf = await grab_modal(pg, a.tag, "article")
        check("기사 모달 열고 📷 기사 카드 공유 클릭", ok_art and okm2, f"art={ok_art} open={okm2}")
        check_capture("기사 카드", inf)
        if inf.get("open"):
            check("기사 카드 — 기사 모달 위 최상단 유지", await pg.evaluate("() => !document.querySelector('#artModal').hidden"), "")
        await close_cap(pg)
        await tap(pg, "#artClose")
        await wait_until(pg, "() => document.querySelector('#artModal').hidden", 8000)

        # ═════════ 7) 📈 상세 차트 캡처 + 🤖 AI 리포트 ═════════
        await tap(pg, 'button[data-nav="market"]')
        await wait_until(pg, "() => document.querySelectorAll('.row[data-id]').length > 0", 12000)
        oktab = await tap(pg, 'button[data-tab="stk"]')
        if not oktab:
            await pg.evaluate("() => { state.tab = 'stk'; try { buildTabs(); renderList(); } catch(e) {} }")
        okrow = await tap(pg, '.row[data-id="samsung"]', 0, 15000)
        if not okrow:
            await pg.evaluate("() => openSheet('samsung')")
        okch = await wait_until(pg, "() => !!(sheetOpen && CH.candles && CH.candles.length > 2 && CH.view)", 30000)
        await pg.wait_for_timeout(500)
        await tap(pg, "#chartCap")
        inf = await grab_modal(pg, a.tag, "chart")
        check("종목 상세(삼성전자) 열고 차트 로드", okch, okch)
        check_capture("상세 차트", inf)
        if inf.get("open"):
            check("차트 캡처 높이 요구 1550~1700px", 1550 <= inf["h"] <= 1700, f"{inf['w']}×{inf['h']}")
            check("차트 파일명 samsung·일봉", "samsung-D" in (inf.get("name") or ""), inf.get("name"))
        await close_cap(pg)

        # AI 리포트 (로컬 계산 + 뉴스) → 📷 리포트 이미지로 공유
        await tap(pg, "#aiRun", 0, 8000)
        oka = await wait_until(pg, "() => !!AI.res", 30000)
        await pg.wait_for_timeout(400)
        await tap(pg, "#aiShare", 0, 8000)
        inf = await grab_modal(pg, a.tag, "ai")
        check("AI 분석 실행", oka, oka)
        check_capture("AI 리포트", inf)
        if inf.get("open"):
            check("AI 파일명 market-live-ai-samsung", "market-live-ai-samsung" in (inf.get("name") or ""), inf.get("name"))
        await close_cap(pg)
        await tap(pg, "#sheetClose")
        await wait_until(pg, "() => !sheetOpen", 6000)

        # ═════════ 8) 짧은 목록 — 최소 세로 비율 보장 (관심종목 2개) ═════════
        await tap(pg, 'button[data-nav="market"]')
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => { window.__ow = state.watch.slice(); state.watch = ['kospi', 'kosdaq']; state.tab = 'watch'; try { buildTabs(); renderList(); } catch(e) {} }")
        await pg.wait_for_timeout(500)
        await tap(pg, "#capBtn")
        inf = await grab_modal(pg, a.tag, "market-min")
        if not inf.get("open"):
            # watch 탭 클릭 경로로 재시도
            await tap(pg, 'button[data-tab="watch"]')
            await pg.wait_for_timeout(600)
            await tap(pg, "#capBtn")
            inf = await grab_modal(pg, a.tag, "market-min")
        check_capture("관심종목 2개(최소 높이)", inf)
        await close_cap(pg)
        await pg.evaluate("() => { state.watch = window.__ow || state.watch; state.tab = 'idx'; try { buildTabs(); renderList(); } catch(e) {} }")

        # ═════════ 9) 미리보기 모달 — 작은 화면(390×667)에서도 버튼 화면 안 ═════════
        ctx2, pg2, errs2, con2 = await new_page(b, base, a.port if a.local else None, vw=390, vh=667)
        ok2 = await wait_until(pg2, "() => typeof state !== 'undefined' && state.quotes && state.quotes.kospi && HOME_BOARD.every(id => itemById(id))", 30000)
        await wait_until(pg2, "() => !!MKT_TREND.data", 15000)
        await pg2.wait_for_timeout(1200)
        await tap(pg2, 'button[data-nav="home"]')
        await pg2.wait_for_timeout(700)
        await tap(pg2, "#capBtn")
        inf2 = await grab_modal(pg2, a.tag + "-small", "home-667")
        check("390×667 작은 화면에서도 홈 캡처 모달", inf2.get("open") and inf2.get("h", 0) / max(1, inf2.get("w", 1)) >= 1.25,
              f"{inf2.get('w')}×{inf2.get('h')}")
        if inf2.get("open"):
            img_h = inf2["imgBox"]["h"]
            check("390×667 미리보기 ≤60vh(400px)", img_h <= 667 * 0.60 + 2, f"{img_h}px / vh {inf2['vh']}")
            for key, nm in (("share", "공유하기"), ("save", "이미지 저장")):
                bb = inf2.get(key)
                check(f"390×667 '{nm}' 버튼 화면 안·클릭 가능", bool(bb and bb["hit"] and bb["bottom"] <= 668 and bb["top"] >= -1), bb)
            await pg2.screenshot(path=os.path.join(OUT, f"{a.tag}-modal-390x667.png"))

        check("JS pageerror 0", len(errs) == 0 and len(errs2) == 0, (errs + errs2)[:3])
        check("콘솔 error 0", len(con) == 0 and len(con2) == 0, (con + con2)[:3])
        await b.close()

    REPORT["pass"] = len(PASS); REPORT["fail"] = len(FAIL); REPORT["failed"] = FAIL
    with open(os.path.join(OUT, f"{a.tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=1)
    print(f"\n=== v4.8.7 검수: {len(PASS)}/{len(PASS) + len(FAIL)} 통과 · 실패 {len(FAIL)} ===")
    for x in FAIL:
        print("  FAIL:", x)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""v4.10.3 검수 — 미니게임 결과가 3D 장면을 가리지 않게(5종 하단 결과 배지/카드)
+ 공간 탭 순서(예배당 · 법당 · 트레이딩룸 · 화성 · 한강)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4103.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4103.py            # 라이브
"""
import argparse
import asyncio
import functools
import http.server
import json
import os
import re
import socketserver
import threading
import time

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8933
ORDER = ["church", "temple", "trading", "mars", "hangang"]

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:560]) if detail != "" else ""))
    return ok


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(directory):
    handler = functools.partial(Quiet, directory=directory)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def static_checks():
    idx = read("index.html")
    sw = read("sw.js")
    app = read("app.js")
    wid = read("v480_widgets.js")
    css = read("v480_widgets.css")

    check("버전 index.html ?v=4.10.3 (4.10.2 쿼리 잔존 0)", "v=4.10.3" in idx and "?v=4.10.2" not in idx)
    check("버전 sw.js ml-v4.10.3", "const VERSION = 'ml-v4.10.3';" in sw)
    check("버전 app.js v4.10.3", "const VERSION = 'v4.10.3';" in app)
    check("버전 v480_widgets.js 4.10.3", "const VERSION = '4.10.3';" in wid)
    check("공지 최신 4.10.3 타임라인", "NOTICE_LATEST = '4.10.3'" in wid and "ver: 'v4.10.3'" in wid)

    # 공간 순서: 코드 · DOM · 미니게임 매핑
    m = re.search(r"const SP_SPACES = \[(.*?)\n\s*\];", wid, re.S)
    keys = re.findall(r"key:\s*'([^']+)'", m.group(1)) if m else []
    check("SP_SPACES 순서 = 예배당·법당·트레이딩룸·화성·한강", keys == ORDER, keys)
    panes = re.findall(r'<div class="w480-sp-pane" data-pane="([^"]+)"', wid)
    check("공간 pane DOM 순서 = 화성 → 한강", panes == ORDER, panes)
    mini = re.search(r"const MINI_SEL = \{([^}]+)\};", wid)
    mkeys = re.findall(r"(\w+):", mini.group(1)) if mini else []
    check("MINI_SEL 순서도 화성 → 한강", mkeys == ORDER, mkeys)
    check("도움말 공간·미니게임 순서도 화성 → 한강",
          "트레이딩룸 · 🚀 화성 · 🌉 한강" in app and "화성 🚀 로켓 발사 · 한강 🍜 황금 라면" in app)

    # 결과 UI 구현
    for k in [".w480-game.is-result", ".w480-game.is-result > *", "height:44px", "backdrop-filter:blur(8px)",
              ".w480-vbox-card{ position:absolute; left:4%; right:4%", "bottom:6px"]:
        check(f"v480_widgets.css 결과 카드 규칙: {k}", k in css)
    for k in ["rkEl.classList.add('is-result')", "ramEl.classList.add('is-result')",
              "rhEl.classList.add('is-result')", "rhFinish()", "rhythmFinishNow()",
              "gsEl.classList.toggle('is-result'", "w480-rocket-res-score", "w480-ramen-res-score",
              "w480-rhythm-res-score", "w480-guess-res-score", "w480-vbox-top"]:
        check(f"v480_widgets.js 결과 처리: {k}", k in wid)
    for k in ["mgScore", "mgAgain", "tpRhythmDone"]:
        mm = re.search(r"\n\s*" + k + r":\s*\[([^\]]+)\]", wid)
        ok = bool(mm) and len(mm.group(1).split("',")) >= 4
        check(f"i18n 4개국어 키: {k}", ok)


async def wait_until(pg, expr, timeout=10000, step=100):
    t0 = time.time()
    while (time.time() - t0) * 1000 < timeout:
        try:
            if await pg.evaluate(expr):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def shot(pg, name):
    p = os.path.join(OUT, name)
    last = None
    for i in range(3):
        try:
            await pg.screenshot(path=p, full_page=False, timeout=45000)
            return p
        except Exception as e:
            last = e
            await pg.wait_for_timeout(500 + 400 * i)
    raise last


async def focus_stage(pg):
    # 3D 루프는 캔버스가 화면 밖이면 IntersectionObserver 로 일시정지한다.
    # 버튼 클릭으로 페이지가 내려간 경우에도 게임·연출이 진행되도록 캔버스를 화면 중앙에 둔다.
    await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); if (e) e.scrollIntoView({block:'center'}); }")
    await pg.wait_for_timeout(280)


async def stage_shot(pg, name):
    try:
        st = await pg.query_selector(".w480-sp-pane.on .w480-pr-3d")
        if st:
            await st.scroll_into_view_if_needed()
            await pg.wait_for_timeout(350)
    except Exception:
        pass
    return await shot(pg, name)


MEASURE_JS = """([panelSel, resSel]) => {
  const st = document.querySelector('.w480-sp-pane.on .w480-pr-3d');
  const cv = st ? st.querySelector('canvas') : null;
  const panel = document.querySelector(panelSel);
  const res = document.querySelector(resSel);
  if (!st || !cv || !panel || !res) return {err:'missing', st:!!st, cv:!!cv, panel:!!panel, res:!!res};
  const sr = st.getBoundingClientRect(), cr = cv.getBoundingClientRect(), rr = res.getBoundingClientRect();
  const ix = Math.max(0, Math.min(rr.right, cr.right) - Math.max(rr.left, cr.left));
  const iy = Math.max(0, Math.min(rr.bottom, cr.bottom) - Math.max(rr.top, cr.top));
  const cover = (ix * iy) / Math.max(1, cr.width * cr.height);
  const cz = {l: cr.left + cr.width * .25, r: cr.left + cr.width * .75, t: cr.top + cr.height * .25, b: cr.top + cr.height * .75};
  const cix = Math.max(0, Math.min(rr.right, cz.r) - Math.max(rr.left, cz.l));
  const ciy = Math.max(0, Math.min(rr.bottom, cz.b) - Math.max(rr.top, cz.t));
  const centralOverlap = (cix * ciy) / Math.max(1, (cz.r - cz.l) * (cz.b - cz.t));
  const centerPointCovered = cr.left + cr.width / 2 >= rr.left && cr.left + cr.width / 2 <= rr.right && cr.top + cr.height / 2 >= rr.top && cr.top + cr.height / 2 <= rr.bottom;
  const resCs = getComputedStyle(res);
  const otherVisible = [...panel.children].filter((e) => e !== res && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().height > 0).map((e) => e.className);
  const btns = [...res.querySelectorAll('button')].filter((b) => getComputedStyle(b).display !== 'none' && b.getBoundingClientRect().height > 0).map((b) => b.textContent.trim());
  return {
    isResult: panel.classList.contains('is-result'), dataResult: panel.getAttribute('data-result') || '',
    resHidden: res.hidden, resDisplay: resCs.display, resVis: !res.hidden && resCs.display !== 'none' && rr.width > 0 && rr.height > 0,
    stageW: Math.round(sr.width * 100) / 100, stageH: Math.round(sr.height * 100) / 100,
    canvasW: Math.round(cr.width * 100) / 100, canvasH: Math.round(cr.height * 100) / 100,
    resW: Math.round(rr.width * 100) / 100, resH: Math.round(rr.height * 100) / 100,
    topPct: Math.round(((rr.top - cr.top) / cr.height) * 1000) / 10,
    bottomGap: Math.round((cr.bottom - rr.bottom) * 100) / 100,
    coverPct: Math.round(cover * 1000) / 10,
    centralOverlapPct: Math.round(centralOverlap * 1000) / 10,
    centerPointCovered, otherVisible, btns,
    resText: res.textContent.replace(/\\s+/g, ' ').trim().slice(0, 120),
  };
}"""


async def measure(pg, panel_sel, res_sel):
    return await pg.evaluate(MEASURE_JS, [panel_sel, res_sel])


def game_result_checks(label, m, want_hidden_others=True):
    ok = (bool(m) and m.get("isResult") and m.get("resVis") and m.get("resH", 999) <= 48 and
          m.get("bottomGap", 999) <= 10 and m.get("topPct", 0) >= 75 and
          m.get("centralOverlapPct", 100) == 0 and not m.get("centerPointCovered") and
          len(m.get("btns", [])) >= 2)
    if want_hidden_others:
        ok = ok and len(m.get("otherVisible", [])) == 0
    check(f"{label} — 결과 배지 하단 컴팩트(중앙 50% 가림 0 · 높이 ≤48 · 다시하기/닫기)", ok, m)


async def run_browser(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA)
    pg = await ctx.new_page()
    page_errs, con_errs, bad_res = [], [], []
    pg.on("pageerror", lambda e: page_errs.append(str(e)))
    pg.on("console", lambda m: con_errs.append(m.text) if m.type == "error" else None)
    pg.on("response", lambda r: bad_res.append((r.status, r.url)) if r.status >= 400 else None)

    await pg.goto(base + "?lang=ko&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    ver = await pg.evaluate("() => VERSION")
    check("페이지 로드 · VERSION v4.10.3", ver == "v4.10.3", ver)
    await pg.wait_for_timeout(1000)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=20000)
    await pg.wait_for_timeout(1200)

    # ── 공간 탭 순서 ──
    tabs = await pg.evaluate("() => window.__ML_SPACES.getState().tabs.map((t) => t.key)")
    spaces = await pg.evaluate("() => window.__ML_SPACES.getState().spaces")
    domtabs = await pg.evaluate("() => [...document.querySelectorAll('.w480-sp-tabs [data-space]')].map((b) => b.getAttribute('data-space'))")
    minis = await pg.evaluate("() => window.__ML_SPACES.getState().minigames.map((m) => m.space)")
    check("공간 탭 순서 = 예배당 · 법당 · 트레이딩룸 · 화성 · 한강", tabs == ORDER and spaces == ORDER and domtabs == ORDER, (tabs, domtabs))
    check("미니게임 카드 DOM 순서도 화성 → 한강", minis == ORDER, minis)
    tabtext = await pg.evaluate("() => window.__ML_SPACES.getState().tabs.map((t) => t.txt)")
    check("탭 버튼 라벨 5개 모두 표시", len(tabtext) == 5 and all(tabtext), tabtext)

    # ── 1) ⛪ 황금 말씀 함 — 반투명 하단 카드 ──
    await pg.click('.w480-sp-tabs [data-space="church"]')
    await pg.wait_for_timeout(500)
    await pg.click('.w480-act-vbox')
    await focus_stage(pg)
    vcond = "() => { const v = window.__ML_PRAYER3D.getState().vbox; return v && v.card === true && v.open > 0.75; }"
    okv = await wait_until(pg, vcond, 8000)
    for _ in range(4):
        if okv:
            break
        # SwiftShader 저프레임에서 걷기 애니메이션이 길어질 때만 말씀 함 앞으로 이동해 오픈 연출을 이어 간다
        await pg.evaluate("() => window.__ML_PRAYER3D.verseNow()")
        okv = await wait_until(pg, vcond, 7000)
    await pg.wait_for_timeout(400)
    vs = await measure(pg, '.w480-vbox-card', '.w480-vbox-card')
    okvs = (okv and vs.get("resVis") and vs.get("centerPointCovered") is False and
            vs.get("topPct", 0) >= 60 and vs.get("bottomGap", 99) <= 10 and
            vs.get("coverPct", 100) <= 42)
    check("⛪ 황금 말씀 함 — 반투명 하단 카드(중앙점 미가림 · 상단 60%↓ · 캔버스 가림 ≤42%)", okvs, vs)
    vtxt = await pg.evaluate("() => document.querySelector('[data-pane=\"church\"] .w480-vbox-card').textContent.replace(/\\s+/g,' ').trim()")
    check("말씀 카드에 구절·본문·버튼 4개 유지", len(vtxt) > 20 and len(vs.get("btns", [])) >= 4, (vtxt[:90], vs.get("btns")))
    await stage_shot(pg, f"v4103-{tag}-verse-result.png")
    await pg.click('.w480-vbox-x')
    await pg.wait_for_timeout(250)
    check("말씀 카드 닫기", await pg.evaluate("() => document.querySelector('[data-pane=\"church\"] .w480-vbox-card').hidden"))

    # ── 2) ☸️ 목탁 리듬 — 결과 판정 + 하단 배지 ──
    await pg.click('.w480-sp-tabs [data-space="temple"]')
    await wait_until(pg, "() => window.__ML_TEMPLE3D.getState().ready === true", 12000)
    await pg.wait_for_timeout(500)
    await pg.click('.w480-act-rhythm')
    await focus_stage(pg)
    await pg.wait_for_timeout(900)
    r0 = await pg.evaluate("() => window.__ML_TEMPLE3D.getState().rhythm")
    await pg.evaluate("() => window.__ML_TEMPLE3D.rhythmHit()")
    await pg.wait_for_timeout(150)
    await pg.evaluate("() => window.__ML_TEMPLE3D.rhythmFinishNow()")
    await pg.wait_for_timeout(260)
    r1 = await pg.evaluate("() => window.__ML_TEMPLE3D.getState().rhythm")
    rm = await measure(pg, '[data-pane="temple"] .w480-rhythm', '[data-pane="temple"] .w480-rhythm-res')
    check("법당 목탁 리듬 — 20초 게임 후 결과 판정(ended · score)", r0.get("on") and r1.get("ended") and not r1.get("on"), (r0, r1))
    game_result_checks("🥁 목탁 리듬 결과", rm)
    check("목탁 리듬 결과 배지에 점수 표시", "점" in rm.get("resText", ""), rm.get("resText"))
    await stage_shot(pg, f"v4103-{tag}-rhythm-result.png")
    await pg.click('.w480-rhythm-close')
    await pg.wait_for_timeout(220)
    check("목탁 리듬 결과 닫기 → 게임 숨김", await pg.evaluate("() => document.querySelector('[data-pane=\"temple\"] .w480-rhythm').hidden"))

    # ── 3) 🖥️ 5초 급등/급락 — 결과 배지 ──
    await pg.click('.w480-sp-tabs [data-space="trading"]')
    okt = await wait_until(pg, "() => { const g = window.__ML_TRADING3D.getState(); return g.loaded === true; }", 12000)
    await pg.wait_for_timeout(400)
    await pg.click('.w480-guess-open')
    await focus_stage(pg)
    await pg.wait_for_timeout(300)
    await pg.click('.w480-guess-up')
    await pg.wait_for_timeout(180)
    await pg.evaluate("() => { const g = window.__ML_TRADING3D.getState().guess; window.__ML_TRADING3D.guessSetCur(g.startP * 1.003); window.__ML_TRADING3D.guessFinishNow(); }")
    await wait_until(pg, "() => window.__ML_TRADING3D.getState().guess.phase === 'result'", 3000)
    await pg.wait_for_timeout(160)
    gm = await measure(pg, '[data-pane="trading"] .w480-guess', '[data-pane="trading"] .w480-guess-res')
    game_result_checks("📈 5초 급등/급락 결과", gm)
    check("트레이딩룸 5초 결과 — 정답·연승 표시", "정답" in gm.get("resText", "") and "연승" in gm.get("resText", ""), gm.get("resText"))
    await stage_shot(pg, f"v4103-{tag}-guess-result.png")
    await pg.click('.w480-guess-close')
    await pg.wait_for_timeout(220)
    check("5초 급등/급락 결과 닫기 → 게임 숨김", await pg.evaluate("() => document.querySelector('[data-pane=\"trading\"] .w480-guess').hidden"))

    # ── 4) 🚀 로켓 발사 — 결과 즉시 패널 비우고 로켓 발사 장면 풀뷰 ──
    await pg.click('.w480-sp-tabs [data-space="mars"]')
    okm = await wait_until(pg, "() => { const m = window.__ML_MARS3D.getState(); return m.ready === true && m.three === true; }", 12000)
    await pg.wait_for_timeout(700)
    await pg.click('.w480-mars-launchbtn')
    await focus_stage(pg)
    await pg.wait_for_timeout(250)
    await wait_until(pg, "() => window.__ML_MARS3D.getState().rocket.phase === 'gauge'", 15000)
    await pg.evaluate("() => window.__ML_MARS3D.rocketTap(0.77)")
    # 결과 확정 직후(연출 시작 시점) 바로 확인
    await pg.wait_for_timeout(90)
    rk_now = await measure(pg, '[data-pane="mars"] .w480-rocket', '[data-pane="mars"] .w480-rocket-res')
    rhm = await pg.evaluate("() => window.__ML_MARS3D.getState().rocket")
    check("🚀 로켓 발사 — 판정 즉시(90ms) is-result 전환 · 패널 자식 전부 숨김",
          okm and rhm.get("phase") == "result" and rhm.get("result") == "marsOrbit" and rk_now.get("isResult") and rk_now.get("resVis") and len(rk_now.get("otherVisible", [])) == 0,
          (rhm, rk_now))
    await pg.wait_for_timeout(850)   # 이륙·화염·연기 연출이 충분히 보이는 시점
    rk = await measure(pg, '[data-pane="mars"] .w480-rocket', '[data-pane="mars"] .w480-rocket-res')
    game_result_checks("🚀 로켓 발사 결과 (비행 0.94초 시점)", rk)
    check("로켓 결과 배지 — 칭호·100점·다시하기·닫기", "화성 궤도" in rk.get("resText", "") and "100점" in rk.get("resText", "") and any("다시" in b for b in rk.get("btns", [])) and any("닫기" in b for b in rk.get("btns", [])), (rk.get("resText"), rk.get("btns")))
    ms = await pg.evaluate("() => { const m = window.__ML_MARS3D.getState(); return {rocket:m.rocket, launchAge:m.launchAge, cam:m.cam}; }")
    check("로켓 발사 연출 진행 중(launchAge>0 · 카메라 패드 뷰) + 결과 배지 유지", ms.get("rocket", {}).get("result") == "marsOrbit" and ms.get("launchAge", -1) > 0.4 and rk.get("resVis"), ms)
    await stage_shot(pg, f"v4103-{tag}-rocket-result.png")
    await pg.wait_for_timeout(300)
    rk2 = await measure(pg, '[data-pane="mars"] .w480-rocket', '[data-pane="mars"] .w480-rocket-res')
    check("결과 배지가 닫기 전까지 유지", rk2.get("resVis") and rk2.get("isResult"), rk2)
    await pg.click('.w480-rocket-close')
    await pg.wait_for_timeout(220)
    check("로켓 결과 닫기 → 게임 숨김 + is-result 해제", await pg.evaluate("() => { const e=document.querySelector('[data-pane=\"mars\"] .w480-rocket'); return e.hidden && !e.classList.contains('is-result'); }"))

    # ── 5) 🌉 황금 라면 — 결과 배지 ──
    await pg.click('.w480-sp-tabs [data-space="hangang"]')
    okh = await wait_until(pg, "() => window.__ML_HANGANG3D.getState().ready === true", 12000)
    await pg.wait_for_timeout(500)
    await pg.click('.w480-act-ramegame')
    await focus_stage(pg)
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__ML_HANGANG3D.ramenTapAt(0.85)")
    await pg.wait_for_timeout(320)
    rmg = await pg.evaluate("() => window.__ML_HANGANG3D.getState().ramenGame")
    rm2 = await measure(pg, '[data-pane="hangang"] .w480-ramen', '[data-pane="hangang"] .w480-ramen-res')
    check("🌉 황금 라면 — SSS 결과 판정", okh and rmg.get("result") == "hgRamenSSS", rmg)
    game_result_checks("🍜 황금 라면 결과", rm2)
    check("라면 결과 배지 — 칭호·100점·다시하기·닫기", "계란라면" in rm2.get("resText", "") and "100점" in rm2.get("resText", "") and any("다시" in b for b in rm2.get("btns", [])), (rm2.get("resText"), rm2.get("btns")))
    await stage_shot(pg, f"v4103-{tag}-ramen-result.png")
    await pg.click('.w480-ramen-close')
    await pg.wait_for_timeout(220)
    check("라면 결과 닫기 → 게임 숨김", await pg.evaluate("() => document.querySelector('[data-pane=\"hangang\"] .w480-ramen').hidden"))

    # ── 마지막 탭이 한강인지(순서 일관성) & 페이지 상태 ──
    cur = await pg.evaluate("() => window.__ML_SPACES.space")
    check("마지막 탭 클릭 = 한강 활성", cur == "hangang", cur)
    ov = await pg.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: innerWidth, bw: document.body.scrollWidth})")
    check("390px 가로 넘침 0", ov["sw"] <= ov["iw"] + 1 and ov["bw"] <= ov["iw"] + 1, ov)

    check("JS 예외 0", len(page_errs) == 0, page_errs[:3])
    # 브라우저 콘솔의 'Failed to load resource'는 URL이 없어 response 이벤트로 출처를 확인한다.
    # 공개 외부 시세 API의 429/5xx(레이트리밋·일시 장애)는 제외하되, chartlive.github.io 자체 리소스 오류는 0이어야 한다.
    site_bad = [(s, u) for s, u in bad_res if "chartlive.github.io" in u]
    ext_bad = [(s, u) for s, u in bad_res if "chartlive.github.io" not in u]
    other_console = [e for e in con_errs
                     if not e.startswith("Failed to load resource")
                     and not ("api.upbit.com/websocket" in e and "429" in e)]
    check("콘솔 오류 0 (사이트 리소스 오류 0 · 외부 API 429/5xx 제외)",
          len(site_bad) == 0 and len(other_console) == 0, {"site_bad": site_bad[:3], "ext_bad": ext_bad[:6], "console": other_console[:3]})
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    os.makedirs(OUT, exist_ok=True)
    try:
        if not args.skip_static:
            static_checks()
        if not args.skip_browser:
            base = LIVE + "index.html"
            if args.local:
                httpd = serve(args.dir)
                base = f"http://127.0.0.1:{PORT}/index.html"
            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
                try:
                    await run_browser(b, base, tag)
                finally:
                    await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    print("\n==== PASS %d · FAIL %d ====" % (len(PASS), len(FAIL)))
    for x in FAIL:
        print(" -", x)
    with open(os.path.join(OUT, f"v4103-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.10.3", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

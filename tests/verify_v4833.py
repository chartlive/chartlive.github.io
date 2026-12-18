#!/usr/bin/env python3
"""v4.8.33 검수 — 내부 스크롤 컨테이너(#main) 전환 + ↑ 맨 위로 버튼 복원 유지
(삼성 인터넷 브라우저가 하단 가운데에 띄우는 '맨 위로 가기(⌅)' 버튼 방지 — 바깥 window 스크롤 0)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4833.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4833.py

검수 항목
  A) 정적 — VERSION v4.8.33 · ?v=4.8.33(15곳) · sw.js ml-v4.8.33
     · styles.css: html,body 바깥 스크롤 잠금(height:100%·overflow:hidden·overscroll-behavior-y:none)
       · body 세로 flex(100dvh·min-height:0) · main flex:1·min-height:0·overflow-y:auto·-webkit-overflow-scrolling:touch
       · .hdr flex:0 0 auto · .sec/.searchwrap/.news-head sticky top:0
     · app.js: appScroller/appScrollTop/appScrollTo/appScrollBy + window.scrollY/scrollTo/scrollBy 직접 사용은 헬퍼 폴백뿐
       · updateScrollTop/overlayOpen/bindScrollTop 이 #main 컨테이너 기준 · setNav 에서 컨테이너 scrollTop=0
     · 뒤로가기 가드(v4.8.31a): pushState 는 제스처 핸들러(onActivate)에서만 · popstate 핸들러 안 pushState 0
  B) 브라우저(390×844 · 모바일 터치) —
     1) 바깥 스크롤 잠금 — documentElement.scrollHeight <= innerHeight · window.scrollY === 0
     2) window.scrollTo(0, 700) 해도 window.scrollY === 0 (바깥 스크롤 0 고정)
     3) 휠/프로그램 스크롤 → #main.scrollTop > 240 정상 작동 · window.scrollY === 0 유지
     4) 스크롤 > 240 → 우측 하단 #scrollTopBtn 표시(40×40 · 탭바 바로 위) → v4833-<tag>-scrolltop.png
     5) 클릭 → #main.scrollTop === 0 복귀 · 버튼 숨김
     6) 헤더(.hdr) 고정(top=0) · 탭바(.tabbar) 하단 고정 · sticky .sec 가 #main 상단(top=0)에 붙음
     7) 시트 열림 → 버튼 숨김 · 닫고 스크롤 → 다시 표시
     8) 탭 전환 시 #main.scrollTop = 0 초기화
     9) 뒤로가기 가드 회귀 — 부팅 pushState 없음 · 첫 탭 → ml=1/#app · 시장 탭 뒤로가기 → 홈 · 홈 뒤로가기 → 안내 토스트 · 앱 유지
    10) JS 예외 0 · pageerror 0
"""
import argparse
import asyncio
import functools
import http.server
import os
import re
import socketserver
import sys
import threading
import time

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8799
PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
    return ok


async def wait_until(pg, js, timeout=15000, step=200):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def static_checks():
    app = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    css = open(os.path.join(ROOT, "styles.css"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    # 주석을 뺀 코드에서만 window.scroll* 사용 횟수를 센다
    app_code = re.sub(r"/\*.*?\*/", "", app, flags=re.S)
    app_code = re.sub(r"(?m)^\s*//.*$", "", app_code)
    check("app.js VERSION = v4.8.33", "const VERSION = 'v4.8.33';" in app)
    check("index.html ?v=4.8.33 ×15 · ?v=4.8.32 0",
          html.count("?v=4.8.33") == 15 and html.count("?v=4.8.32") == 0,
          (html.count("?v=4.8.33"), html.count("?v=4.8.32")))
    check("sw.js VERSION = ml-v4.8.33", "const VERSION = 'ml-v4.8.33';" in sw)
    check("index.html #scrollTopBtn 유지", html.count('id="scrollTopBtn"') == 1 and 'class="scrolltop"' in html)

    # 1) 바깥 스크롤 잠금 + body 세로 flex
    check("styles.css html,body 바깥 스크롤 잠금",
          "html,body{ height:100%; overflow:hidden; overscroll-behavior-y:none; }" in css)
    check("styles.css body 세로 flex · 100dvh · min-height:0",
          "height:100%; height:100dvh;" in css and "min-height:0;" in css
          and "display:flex;" in css and "flex-direction:column;" in css)
    # 2) 내부 스크롤 컨테이너
    check("styles.css main 이 내부 스크롤 컨테이너",
          "flex:1 1 auto; min-height:0;" in css and "overflow-y:auto; overflow-x:hidden;" in css
          and "-webkit-overflow-scrolling:touch;" in css and "overscroll-behavior-y:contain;" in css)
    check("styles.css .hdr flex:0 0 auto · sticky 기준 top:0",
          "flex:0 0 auto;" in css and "position:sticky; top:0; z-index:20;" in css
          and "position:sticky; top:0; z-index:25;" in css
          and "top:var(--hdr-h)" not in css)
    # 3) JS — 컨테이너 기준
    check("app.js 스크롤 헬퍼(appScroller/appScrollTop/appScrollTo/appScrollBy) 존재",
          "function appScroller()" in app and "function appScrollTop()" in app
          and "function appScrollTo(top, smooth)" in app and "function appScrollBy(d)" in app)
    check("app.js window.scrollY/scrollTo/scrollBy 직접 사용은 헬퍼 폴백뿐",
          app_code.count("window.scrollY") == 1 and app_code.count("window.scrollTo") == 2
          and app_code.count("window.scrollBy") == 1,
          (app_code.count("window.scrollY"), app_code.count("window.scrollTo"), app_code.count("window.scrollBy")))
    check("updateScrollTop · bindScrollTop 이 #main 컨테이너 기준",
          "const show = appScrollTop() > 240 && !overlayOpen();" in app
          and "sc.addEventListener('scroll', queue" in app
          and "btn.addEventListener('click', () => appScrollTo(0, true));" in app)
    check("setNav 에서 내부 스크롤 컨테이너 scrollTop=0 초기화",
          "appScrollTo(0, false);   /* v4.8.33 · 탭 전환 시 내부 스크롤 컨테이너(#main)를 맨 위로 초기화 */" in app)
    # 4) 뒤로가기 가드 회귀 (v4.8.31a 그대로)
    i = app.index("window.addEventListener('popstate', () => {")
    body = app[i:i + 400].split("});")[0]
    check("popstate 핸들러 안 pushState/backGuardArm 호출 0",
          "history.pushState" not in body and "backGuardArm(" not in body,
          body.replace("\n", " ")[:180])
    i2 = app.index("const onActivate = (e) => {")
    seg2 = app[i2:i2 + 400]
    check("가드 pushState 는 onActivate(제스처 핸들러)에서만",
          "backGuardArm()" in seg2 and "setTimeout" not in seg2)
    check("backGuardArm 에 force/타이머 재장착 없음",
          "backGuardArm(force)" not in app and "BACK_GUARD.timer" not in app)


async def run_browser(browser, base_url, tag, live):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    if live:
        async def bust(route):
            u = route.request.url.split("?")[0] + f"?v=4.8.33&t={int(time.time())}"
            await route.continue_(url=u)
        await pg.route(re.compile(r"(app|styles)\.(js|css)(\?.*)?$"), bust)

    url = base_url + ("" if not live else "?v=4.8.33")
    await pg.goto(url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(1200)
    ver = await pg.evaluate("() => VERSION")
    check(f"[{tag}] VERSION = v4.8.33", ver == "v4.8.33", ver)

    # 1) 바깥 스크롤 잠금
    st0 = await pg.evaluate("""() => {
        const m = document.getElementById('main');
        const cs = getComputedStyle(m);
        return { innerH: window.innerHeight, docSH: document.documentElement.scrollHeight,
                 bodySH: document.body.scrollHeight, y: window.scrollY,
                 htmlOverflow: getComputedStyle(document.documentElement).overflowY,
                 bodyOverflow: getComputedStyle(document.body).overflowY,
                 mainOverflow: cs.overflowY, mainH: Math.round(m.getBoundingClientRect().height),
                 mainScrollable: m.scrollHeight > m.clientHeight + 50,
                 btn: !!document.querySelector('#scrollTopBtn'), btnHidden: document.querySelector('#scrollTopBtn').hidden,
                 ml: (history.state || {}).ml || 0,
                 overflowX: document.documentElement.scrollWidth > window.innerWidth + 1 };
    }""")
    check(f"[{tag}] 바깥 스크롤 잠금 — doc scrollHeight <= innerHeight · window.scrollY=0",
          st0["docSH"] <= st0["innerH"] and st0["y"] == 0 and st0["htmlOverflow"] == "hidden"
          and st0["bodyOverflow"] == "hidden", st0)
    check(f"[{tag}] #main 이 내부 스크롤 컨테이너(overflow-y:auto · 내용이 더 김) · 버튼 초기 숨김",
          st0["mainOverflow"] == "auto" and st0["mainScrollable"] and st0["btn"] and st0["btnHidden"] is True, st0)
    check(f"[{tag}] 로드 직후(제스처 전) 뒤로가기 가드 없음 · 가로 넘침 없음",
          st0["ml"] == 0 and st0["overflowX"] is False, st0)

    # 2) window.scrollTo 해도 바깥 스크롤 0 고정
    await pg.evaluate("() => { window.scrollTo(0, 700); document.documentElement.scrollTop = 700; document.body.scrollTop = 700; }")
    await pg.wait_for_timeout(300)
    a2 = await pg.evaluate("() => ({ y: window.scrollY, de: document.documentElement.scrollTop, b: document.body.scrollTop })")
    check(f"[{tag}] window.scrollTo(0,700) 해도 바깥 스크롤 0 고정 (window.scrollY === 0)",
          a2["y"] == 0 and a2["de"] == 0 and a2["b"] == 0, a2)

    # 3) 내부 컨테이너 스크롤 정상 작동 (휠 + 프로그램)
    await pg.mouse.move(195, 400)
    await pg.mouse.wheel(0, 600)
    await pg.wait_for_timeout(600)
    a3 = await pg.evaluate("() => ({ st: Math.round(document.getElementById('main').scrollTop), y: window.scrollY })")
    if a3["st"] < 200:
        await pg.evaluate("() => { document.getElementById('main').scrollTop = 700; }")
        await pg.wait_for_timeout(500)
        a3 = await pg.evaluate("() => ({ st: Math.round(document.getElementById('main').scrollTop), y: window.scrollY, via: 'js' })")
    check(f"[{tag}] #main 내부 스크롤 정상 작동 · window.scrollY=0 유지",
          a3["st"] > 240 and a3["y"] == 0, a3)

    # 4) 스크롤 > 240 → ↑ 버튼 표시 (우측 하단 · 탭바 바로 위 · 40×40)
    sc = await pg.evaluate("""() => {
        const b = document.querySelector('#scrollTopBtn');
        const r = b.getBoundingClientRect(), cs = getComputedStyle(b);
        const nav = document.querySelector('.tabbar'); const nr = nav.getBoundingClientRect();
        const hdr = document.getElementById('hdr'); const hr = hdr.getBoundingClientRect();
        const sec = document.querySelector('#main .sec:not([hidden])') || document.querySelector('#main .sec');
        return { st: Math.round(document.getElementById('main').scrollTop), y: window.scrollY,
                 hidden: b.hidden, display: cs.display, left: Math.round(r.left), right: Math.round(r.right),
                 top: Math.round(r.top), bottom: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height),
                 vw: window.innerWidth, vh: window.innerHeight,
                 navTop: Math.round(nr.top), hdrTop: Math.round(hr.top), hdrBottom: Math.round(hr.bottom),
                 label: b.getAttribute('aria-label'), svg: !!b.querySelector('svg'),
                 secTop: sec ? Math.round(sec.getBoundingClientRect().top) : null };
    }""")
    check(f"[{tag}] 스크롤 > 240 → 우측 하단 ↑ 맨 위로 버튼 표시 (40×40)",
          sc["st"] > 240 and sc["hidden"] is False and sc["display"] == "flex"
          and sc["w"] == 40 and sc["h"] == 40 and sc["label"] == "맨 위로" and sc["svg"], sc)
    check(f"[{tag}] ↑ 버튼 우측 하단 · 하단 탭바 바로 위 (안 잘림)",
          sc["right"] > sc["vw"] - 70 and sc["bottom"] <= sc["navTop"] and sc["right"] <= sc["vw"]
          and sc["bottom"] <= sc["vh"] and sc["left"] > sc["vw"] * 0.7, sc)
    check(f"[{tag}] 헤더 고정(hdr top=0) · 탭바 하단 고정(navTop=vh-navH) · sticky .sec 는 #main 상단(top=0)에 붙음",
          sc["hdrTop"] == 0 and sc["hdrBottom"] > 50 and sc["navTop"] >= sc["vh"] - 70
          and (sc["secTop"] is None or 0 <= sc["secTop"] <= 3), sc)
    shot = os.path.join(OUT, "v4831a-fix-scrolltop.png" if live else f"v4833-{tag}-scrolltop.png")
    await pg.screenshot(path=shot)

    # 5) 클릭 → #main.scrollTop === 0 복귀 · 버튼 숨김
    await pg.click("#scrollTopBtn")
    await wait_until(pg, "() => document.getElementById('main').scrollTop <= 5", 3000)
    await pg.wait_for_timeout(400)
    a5 = await pg.evaluate("""() => { const m = document.getElementById('main'), b = document.querySelector('#scrollTopBtn');
        return { st: Math.round(m.scrollTop), y: window.scrollY, hidden: b.hidden, display: getComputedStyle(b).display }; }""")
    check(f"[{tag}] ↑ 버튼 클릭 → #main.scrollTop === 0 복귀 · 버튼 숨김",
          a5["st"] <= 5 and a5["y"] == 0 and a5["hidden"] is True and a5["display"] == "none", a5)

    # 6) 시트 열림 → 버튼 숨김 · 닫고 스크롤 → 다시 표시
    await pg.evaluate("() => { document.getElementById('main').scrollTop = 700; }")
    await pg.wait_for_timeout(400)
    vis_open = await pg.evaluate("() => !document.querySelector('#scrollTopBtn').hidden")
    await pg.evaluate("() => openSheet('samsung')")
    await wait_until(pg, "() => !document.querySelector('#sheet').hidden", 4000)
    await pg.wait_for_timeout(500)
    a6 = await pg.evaluate("""() => ({ sheetOpen: !document.querySelector('#sheet').hidden,
        btnHidden: document.querySelector('#scrollTopBtn').hidden, overlay: overlayOpen() })""")
    check(f"[{tag}] 시트 열리면 ↑ 버튼 숨김",
          vis_open is True and a6["sheetOpen"] and a6["btnHidden"] is True and a6["overlay"] is True, a6)
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { document.getElementById('main').scrollTop = 800; }")
    await pg.wait_for_timeout(500)
    a6b = await pg.evaluate("() => ({ st: Math.round(document.getElementById('main').scrollTop), hidden: document.querySelector('#scrollTopBtn').hidden })")
    check(f"[{tag}] 시트 닫고 다시 스크롤 → ↑ 버튼 다시 표시", a6b["st"] > 240 and a6b["hidden"] is False, a6b)

    # 7) 탭 전환 → #main.scrollTop = 0 초기화
    await pg.click("#tabbar button[data-nav='market']")
    await pg.wait_for_timeout(900)
    a7 = await pg.evaluate("""() => ({ nav: state.nav, st: Math.round(document.getElementById('main').scrollTop),
        ml: (history.state||{}).ml || 0, hidden: document.querySelector('#scrollTopBtn').hidden })""")
    check(f"[{tag}] 탭 전환(시장) → #main.scrollTop = 0 초기화 · 버튼 숨김",
          a7["nav"] == "market" and a7["st"] == 0 and a7["hidden"] is True, a7)

    # 8) 뒤로가기 가드 회귀 — 아직 가드 없으면 첫 탭으로 쌓는다
    ml_before = a7["ml"]
    if ml_before != 1:
        await pg.touchscreen.tap(195, 30)
        await pg.wait_for_timeout(400)
    g8 = await pg.evaluate("() => ({ ml: (history.state || {}).ml || 0, hash: location.hash, nav: state.nav })")
    check(f"[{tag}] 가드 state ml=1 · #app 해시", g8["ml"] == 1 and g8["hash"] == "#app", g8)
    await pg.go_back()
    await pg.wait_for_timeout(600)
    a8 = await pg.evaluate("() => ({ nav: state.nav, alive: !!document.querySelector('#view-home') && !document.querySelector('#view-home').hidden })")
    check(f"[{tag}] 시장 탭 → 뒤로가기 → 홈 탭 · 앱 유지", a8["nav"] == "home" and a8["alive"], a8)

    await pg.click("#tabbar button[data-nav='home']")
    await pg.wait_for_timeout(400)
    await pg.go_back()
    await wait_until(pg, "() => document.querySelector('#toast').classList.contains('on')", 2500)
    await pg.wait_for_timeout(150)
    a9 = await pg.evaluate("""() => ({ toast: (document.querySelector('#toast') || {}).textContent || '',
        on: document.querySelector('#toast').classList.contains('on'),
        alive: !!document.querySelector('#view-home') && !document.querySelector('#view-home').hidden })""")
    check(f"[{tag}] 홈에서 뒤로가기 → '한 번 더 … 종료' 안내 토스트 · 앱 유지",
          a9["on"] and ("한 번 더" in a9["toast"] or "종료" in a9["toast"]) and a9["alive"], a9)

    err_js = await pg.evaluate("() => (window.__errs || []).slice(0, 5)")
    check(f"[{tag}] JS 예외 0 · pageerror 0", len(err_js) == 0 and len(perr) == 0, (err_js, perr[:3]))
    await ctx.close()
    return shot


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
        if not args.skip_static:
            static_checks()
        tag = "local" if args.local else "live"
        base = LIVE
        if args.local:
            httpd = serve()
            base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--no-sandbox"])
            shot = await run_browser(b, base, tag, not args.local)
            await b.close()
            print("screenshot:", shot)
    finally:
        if httpd:
            httpd.shutdown()
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:14]))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())

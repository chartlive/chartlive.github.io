#!/usr/bin/env python3
"""v4.8.31a 검수 — ① 안드로이드 뒤로가기 가드 재작성 ② ↑ 맨 위로 플로팅 버튼 제거.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4831a.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4831a.py

검수 항목
  A) 정적 — VERSION v4.8.31 · ?v=4.8.31(15곳) · sw.js ml-v4.8.31 · #scrollTopBtn/.scrolltop 잔재 0
     · 뒤로가기 가드: pushState 는 제스처 핸들러(onActivate)에서만 · popstate 핸들러 안 pushState 0
  B) 브라우저(390×844 · 모바일 터치) —
     1) 스크롤해도 ↑ 위로가기 버튼 없음 (#scrollTopBtn null · .scrolltop 없음) → v4831a-live-scroll.png
     2) 로드 직후(제스처 없음) history.state.ml 없음 · 합성 click(document.body.click())은 가드 안 쌓음
     3) 첫 실제 탭 → 가드 state ml=1 · #app 해시
     4) 시장 탭 → history.back() → 홈 탭 이동 · 앱 유지 · 가드 소비(ml 없음)
     5) 다시 탭 → 가드 재장착(ml=1)
     6) 홈에서 history.back() → '한 번 더 … 종료' 토스트 · 앱 유지 → v4831a-live-back-toast.png
     7) 안내 2초 뒤에도 pushState 없음(가드 재장착 안 함 — 크롬 인터벤션 독 방지) · history.state.ml 없음
     8) 다시 탭 → 재장착 → 종목 시트 열고 history.back() → 시트만 닫힘 · 앱 유지
     9) 뉴스 탭 → history.back() → 홈 탭 이동 · 앱 유지 · JS 예외 0
"""
import argparse
import asyncio
import functools
import http.server
import json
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
PORT = 8797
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
    check("app.js VERSION = v4.8.31", "const VERSION = 'v4.8.31';" in app)
    check("index.html ?v=4.8.31 ×15 · ?v=4.8.30 0",
          html.count("?v=4.8.31") == 15 and html.count("?v=4.8.30") == 0,
          (html.count("?v=4.8.31"), html.count("?v=4.8.30")))
    check("sw.js VERSION = ml-v4.8.31", "const VERSION = 'ml-v4.8.31';" in sw)
    check("↑ 버튼 잔재 0 (html/css/js)",
          "scrollTopBtn" not in html and "scrolltop" not in css and "scrollTopBtn" not in app
          and "scrolltop" not in html,
          (html.count("scrollTopBtn"), css.count("scrolltop"), app.count("scrollTopBtn")))
    # popstate 핸들러 안에서는 pushState 를 부르지 않는다 (크롬 인터벤션 독 방지)
    i = app.index("window.addEventListener('popstate', () => {")
    seg = app[i:i + 400]
    body = seg.split("});")[0]
    check("popstate 핸들러 안 pushState/backGuardArm 호출 0",
          "history.pushState" not in body and "backGuardArm(" not in body,
          body.replace("\n", " ")[:180])
    i2 = app.index("const onActivate = (e) => {")
    seg2 = app[i2:i2 + 400]
    check("가드 pushState 는 onActivate(제스처 핸들러)에서만", "backGuardArm()" in seg2 and "setTimeout" not in seg2,
          seg2.replace("\n", " ")[:160])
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
            u = route.request.url.split("?")[0] + f"?v=4.8.31&t={int(time.time())}"
            await route.continue_(url=u)
        await pg.route(re.compile(r"(app|styles)\.(js|css)(\?.*)?$"), bust)

    url = base_url + ("" if not live else "?v=4.8.31")
    await pg.goto(url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(1200)
    ver = await pg.evaluate("() => VERSION")
    check(f"[{tag}] VERSION = v4.8.31", ver == "v4.8.31", ver)

    st0 = await pg.evaluate("""() => ({
        btn: !!document.querySelector('#scrollTopBtn'), anyScrollTop: !!document.querySelector('.scrolltop'),
        ml: (history.state || {}).ml || 0, hash: location.hash,
        sw: window.innerWidth, overflowX: document.documentElement.scrollWidth > window.innerWidth + 1
    })""")
    check(f"[{tag}] ↑ 맨 위로 버튼 DOM 에 없음", st0["btn"] is False and st0["anyScrollTop"] is False, st0)
    check(f"[{tag}] 로드 직후(제스처 전) 가드 없음 (크롬 인터벤션 때문에 부팅 pushState 안 함)",
          st0["ml"] == 0, st0)

    # 1) 스크롤해도 ↑ 버튼 없음
    await pg.evaluate("() => window.scrollTo(0, 700)")
    await pg.wait_for_timeout(500)
    await pg.mouse.wheel(0, 500)
    await pg.wait_for_timeout(500)
    sc = await pg.evaluate("""() => ({
        y: Math.round(window.scrollY), btn: !!document.querySelector('#scrollTopBtn'),
        any: !!document.querySelector('.scrolltop'),
        fixedBtns: [...document.querySelectorAll('button')].filter(b => {
            const cs = getComputedStyle(b), r = b.getBoundingClientRect();
            return cs.position === 'fixed' && !b.hidden && r.width > 0 && r.height > 0 && r.top > innerHeight * 0.5;
        }).map(b => (b.id || '') + ':' + (b.className || '')).slice(0, 6)
    })""")
    check(f"[{tag}] 스크롤 내려도 ↑ 위로가기 버튼 없음", sc["y"] > 300 and sc["btn"] is False and sc["any"] is False, sc)
    await pg.screenshot(path=os.path.join(OUT, f"v4831a-{tag}-scroll.png"))
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(300)

    # 2) 합성 클릭(isTrusted=false)은 가드를 쌓지 않는다
    await pg.evaluate("() => { document.body.click(); document.body.dispatchEvent(new PointerEvent('pointerdown', {bubbles:true, pointerType:'touch'})); }")
    await pg.wait_for_timeout(300)
    ml_syn = await pg.evaluate("() => (history.state || {}).ml || 0")
    check(f"[{tag}] 합성 이벤트(isTrusted=false)는 가드 안 쌓음", ml_syn == 0, ml_syn)

    # 3) 첫 실제 탭 → 가드 state 1개 + #app 해시
    await pg.touchscreen.tap(195, 30)
    await pg.wait_for_timeout(400)
    g1 = await pg.evaluate("() => ({ ml: (history.state || {}).ml || 0, hash: location.hash, href: location.href })")
    check(f"[{tag}] 첫 실제 탭 → 가드 state ml=1 · #app 해시", g1["ml"] == 1 and g1["hash"] == "#app", g1)

    # 4) 시장 탭 → 뒤로가기 → 홈 탭 + 앱 유지 + 가드 소비
    await pg.click("#tabbar button[data-nav='market']")
    await pg.wait_for_timeout(900)
    b4 = await pg.evaluate("() => ({ nav: state.nav, ml: (history.state||{}).ml || 0 })")
    check(f"[{tag}] 시장 탭 이동 후에도 가드 유지(ml=1)", b4["nav"] == "market" and b4["ml"] == 1, b4)
    await pg.go_back()
    await pg.wait_for_timeout(500)
    a4 = await pg.evaluate("() => ({ nav: state.nav, ml: (history.state||{}).ml || 0, alive: typeof state !== 'undefined' && !!document.querySelector('#view-home') })")
    check(f"[{tag}] 시장 탭에서 뒤로가기 → 홈 탭 · 앱 유지 · 가드 소비(ml 없음)",
          a4["nav"] == "home" and a4["alive"] and a4["ml"] == 0, a4)

    # 5) 다시 탭 → 재장착
    await pg.click("#tabbar button[data-nav='home']")
    await pg.wait_for_timeout(400)
    g5 = await pg.evaluate("() => ({ ml: (history.state||{}).ml || 0, hash: location.hash })")
    check(f"[{tag}] 다음 탭 순간 가드 재장착(ml=1)", g5["ml"] == 1 and g5["hash"] == "#app", g5)

    # 6) 홈에서 뒤로가기 → 안내 토스트 · 앱 유지
    await pg.go_back()
    await wait_until(pg, "() => document.querySelector('#toast').classList.contains('on')", 2500)
    await pg.wait_for_timeout(150)
    b6 = await pg.evaluate("""() => ({
        toast: (document.querySelector('#toast') || {}).textContent || '',
        on: document.querySelector('#toast').classList.contains('on'),
        ml: (history.state || {}).ml || 0, nav: state.nav, url: location.href,
        alive: !!document.querySelector('#view-home') && !document.querySelector('#view-home').hidden
    })""")
    check(f"[{tag}] 홈에서 뒤로가기 → '한 번 더 … 종료' 토스트 · 앱 유지",
          b6["on"] and ("한 번 더" in b6["toast"] or "종료" in b6["toast"]) and b6["alive"] and b6["nav"] == "home", b6)
    await pg.screenshot(path=os.path.join(OUT, f"v4831a-{tag}-back-toast.png"))

    # 7) 안내 2초 뒤에도 pushState 재장착 없음 (독 방지)
    await pg.wait_for_timeout(2600)
    a7 = await pg.evaluate("() => ({ ml: (history.state||{}).ml || 0, hash: location.hash, len: history.length })")
    check(f"[{tag}] 안내 2초 뒤에도 가드 재-push 없음(ml=0 · #app 없음)", a7["ml"] == 0 and a7["hash"] != "#app", a7)

    # 8) 다시 탭 → 재장착 → 종목 시트 열고 뒤로가기 → 시트만 닫힘
    await pg.click("#tabbar button[data-nav='home']")
    await pg.wait_for_timeout(300)
    g8 = await pg.evaluate("() => (history.state || {}).ml || 0")
    check(f"[{tag}] 안내 뒤 다시 탭 → 가드 재장착", g8 == 1, g8)
    await pg.evaluate("() => openSheet('samsung')")
    await pg.wait_for_timeout(700)
    s8 = await pg.evaluate("() => ({ open: !document.querySelector('#sheet').hidden, ml: (history.state||{}).ml || 0 })")
    await pg.go_back()
    await pg.wait_for_timeout(600)
    a8 = await pg.evaluate("""() => ({ sheetHidden: document.querySelector('#sheet').hidden || !document.querySelector('#sheet').classList.contains('open'),
        nav: state.nav, ml: (history.state||{}).ml || 0, alive: !!document.querySelector('#view-home') })""")
    check(f"[{tag}] 종목 시트 열고 뒤로가기 → 시트만 닫힘 · 앱 유지",
          s8["open"] and s8["ml"] == 1 and a8["sheetHidden"] and a8["nav"] == "home" and a8["alive"], (s8, a8))

    # 9) 뉴스 탭 → 뒤로가기 → 홈
    await pg.click("#tabbar button[data-nav='news']")
    await pg.wait_for_timeout(600)
    n9 = await pg.evaluate("() => ({ nav: state.nav, ml: (history.state||{}).ml || 0 })")
    await pg.go_back()
    await pg.wait_for_timeout(500)
    a9 = await pg.evaluate("() => ({ nav: state.nav, alive: !!document.querySelector('#view-home') })")
    check(f"[{tag}] 뉴스 탭에서 뒤로가기 → 홈 탭 · 앱 유지", n9["ml"] == 1 and n9["nav"] == "news" and a9["nav"] == "home" and a9["alive"], (n9, a9))

    err_js = await pg.evaluate("() => (window.__errs || []).slice(0, 5)")
    check(f"[{tag}] JS 예외 0 · pageerror 0", len(err_js) == 0 and len(perr) == 0, (err_js, perr[:3]))
    await ctx.close()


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
            await run_browser(b, base, tag, not args.local)
            await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:14]))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())

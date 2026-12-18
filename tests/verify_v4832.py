#!/usr/bin/env python3
"""v4.8.32 검수 — v4.8.31a 에서 잘못 지운 ↑ 맨 위로 플로팅 버튼(#scrollTopBtn) 원상복구.
(그리고 v4.8.31a 뒤로가기 가드 재작성은 그대로 유지되는지 회귀 확인)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4832.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4832.py

검수 항목
  A) 정적 — VERSION v4.8.32 · ?v=4.8.32(15곳) · sw.js ml-v4.8.32
     · index.html 에 #scrollTopBtn 복원 · styles.css 에 .scrolltop/@keyframes scrolltopIn 복원
     · app.js 에 bindScrollTop/updateScrollTop/overlayOpen 복원 + init 에서 bindScrollTop() 호출
     · 뒤로가기 가드: pushState 는 제스처 핸들러(onActivate)에서만 · popstate 핸들러 안 pushState 0
  B) 브라우저(390×844 · 모바일 터치) —
     1) 로드 직후(y=0) #scrollTopBtn hidden · .scrolltop fixed 40×40
     2) 스크롤 y>240 → 버튼 표시(우측 하단 · 하단 탭바 바로 위) → v4831a-<tag>-scrolltop.png
     3) 버튼 클릭 → 맨 위로 부드럽게 올라감(scrollY→0) · 버튼 다시 숨김
     4) 다시 스크롤 → 종목 상세 시트 열림 → 버튼 숨김(overlayOpen)
     5) 시트 닫고 스크롤 → 버튼 다시 표시
     6) 뒤로가기 가드 회귀 — 부팅 pushState 없음 · 첫 탭 → ml=1/#app · 시장 탭 뒤로가기 → 홈 · 홈 뒤로가기 → 안내 토스트 · 앱 유지
     7) JS 예외 0 · pageerror 0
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
PORT = 8798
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
    check("app.js VERSION = v4.8.32", "const VERSION = 'v4.8.32';" in app)
    check("index.html ?v=4.8.32 ×15 · ?v=4.8.31 0",
          html.count("?v=4.8.32") == 15 and html.count("?v=4.8.31") == 0,
          (html.count("?v=4.8.32"), html.count("?v=4.8.31")))
    check("sw.js VERSION = ml-v4.8.32", "const VERSION = 'ml-v4.8.32';" in sw)
    check("index.html #scrollTopBtn 복원",
          html.count('id="scrollTopBtn"') == 1 and 'class="scrolltop"' in html
          and 'aria-label="맨 위로"' in html)
    check("styles.css .scrolltop + @keyframes scrolltopIn 복원",
          ".scrolltop{" in css and ".scrolltop[hidden]{ display:none; }" in css
          and "@keyframes scrolltopIn{" in css and "right:14px;" in css)
    check("app.js bindScrollTop/updateScrollTop/overlayOpen 복원",
          "function bindScrollTop()" in app and "function updateScrollTop()" in app
          and "function overlayOpen()" in app and "window.scrollY > 240" in app)
    check("app.js init 에서 bindScrollTop() 호출",
          "bindScrollTop();" in app and "if (!btn) return;" in app)
    check("app.js setNav 에서 updateScrollTop() 호출",
          "updateScrollTop();  /* v4.8.1" in app)
    # 뒤로가기 가드 회귀 (v4.8.31a 그대로)
    i = app.index("window.addEventListener('popstate', () => {")
    seg = app[i:i + 400]
    body = seg.split("});")[0]
    check("popstate 핸들러 안 pushState/backGuardArm 호출 0",
          "history.pushState" not in body and "backGuardArm(" not in body,
          body.replace("\n", " ")[:180])
    i2 = app.index("const onActivate = (e) => {")
    seg2 = app[i2:i2 + 400]
    check("가드 pushState 는 onActivate(제스처 핸들러)에서만",
          "backGuardArm()" in seg2 and "setTimeout" not in seg2,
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
            u = route.request.url.split("?")[0] + f"?v=4.8.32&t={int(time.time())}"
            await route.continue_(url=u)
        await pg.route(re.compile(r"(app|styles)\.(js|css)(\?.*)?$"), bust)

    url = base_url + ("" if not live else "?v=4.8.32")
    await pg.goto(url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(1200)
    ver = await pg.evaluate("() => VERSION")
    check(f"[{tag}] VERSION = v4.8.32", ver == "v4.8.32", ver)

    # 1) 로드 직후 — y=0 이면 숨김 · fixed 40×40
    st0 = await pg.evaluate("""() => {
        const b = document.querySelector('#scrollTopBtn');
        if (!b) return { exists: false };
        const cs = getComputedStyle(b), r = b.getBoundingClientRect();
        return { exists: true, hidden: b.hidden, display: cs.display, pos: cs.position,
                 w: Math.round(r.width), h: Math.round(r.height), y: Math.round(window.scrollY),
                 ml: (history.state || {}).ml || 0, overflowX: document.documentElement.scrollWidth > window.innerWidth + 1 };
    }""")
    check(f"[{tag}] 로드 직후 #scrollTopBtn hidden · display none · position fixed",
          st0.get("exists") and st0["hidden"] is True and st0["display"] == "none"
          and st0["pos"] == "fixed", st0)
    check(f"[{tag}] 로드 직후(제스처 전) 뒤로가기 가드 없음 · 가로 넘침 없음",
          st0.get("ml") == 0 and st0.get("overflowX") is False, st0)

    # 2) 스크롤 y > 240 → 버튼 표시 (우측 하단 · 탭바 바로 위)
    await pg.evaluate("() => window.scrollTo(0, 700)")
    await pg.wait_for_timeout(600)
    sc = await pg.evaluate("""() => {
        const b = document.querySelector('#scrollTopBtn');
        const r = b.getBoundingClientRect(), cs = getComputedStyle(b);
        const nav = document.querySelector('.tabbar');
        const nr = nav ? nav.getBoundingClientRect() : null;
        return { y: Math.round(window.scrollY), hidden: b.hidden, display: cs.display,
                 left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right),
                 bottom: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height),
                 vw: window.innerWidth, vh: window.innerHeight,
                 navTop: nr ? Math.round(nr.top) : null,
                 label: b.getAttribute('aria-label'), svg: !!b.querySelector('svg') };
    }""")
    check(f"[{tag}] 스크롤 y>240 → ↑ 맨 위로 버튼 표시 (40×40)",
          sc["y"] > 240 and sc["hidden"] is False and sc["display"] == "flex"
          and sc["w"] == 40 and sc["h"] == 40
          and sc["label"] == "맨 위로" and sc["svg"], sc)
    check(f"[{tag}] 버튼 위치 우측 하단 · 하단 탭바 바로 위 (안 잘림)",
          sc["right"] > sc["vw"] - 70 and sc["bottom"] <= (sc["navTop"] if sc["navTop"] else sc["vh"])
          and sc["right"] <= sc["vw"] and sc["bottom"] <= sc["vh"] and sc["left"] > sc["vw"] * 0.7, sc)
    shot = os.path.join(OUT, "v4831a-fix-scrolltop.png" if live else f"v4832-{tag}-scrolltop.png")
    await pg.screenshot(path=shot)

    # 3) 버튼 클릭 → 맨 위로 (smooth) · 버튼 다시 숨김
    await pg.click("#scrollTopBtn")
    await wait_until(pg, "() => window.scrollY <= 5", 3000)
    await pg.wait_for_timeout(400)
    a3 = await pg.evaluate("""() => {
        const b = document.querySelector('#scrollTopBtn');
        return { y: Math.round(window.scrollY), hidden: b.hidden, display: getComputedStyle(b).display,
                 ml: (history.state||{}).ml || 0 };
    }""")
    check(f"[{tag}] ↑ 버튼 클릭 → 맨 위로 이동 · 버튼 다시 숨김",
          a3["y"] <= 5 and a3["hidden"] is True and a3["display"] == "none", a3)

    # 4) 다시 스크롤 → 종목 시트 열림 → 버튼 숨김 (overlayOpen)
    await pg.evaluate("() => window.scrollTo(0, 700)")
    await pg.wait_for_timeout(400)
    vis_open = await pg.evaluate("() => !document.querySelector('#scrollTopBtn').hidden")
    await pg.evaluate("() => openSheet('samsung')")
    await wait_until(pg, "() => !document.querySelector('#sheet').hidden", 4000)
    await pg.wait_for_timeout(500)
    a4 = await pg.evaluate("""() => ({ sheetOpen: !document.querySelector('#sheet').hidden,
        btnHidden: document.querySelector('#scrollTopBtn').hidden, overlay: overlayOpen() })""")
    check(f"[{tag}] 시트 열리면 ↑ 버튼 숨김 (overlayOpen)",
          vis_open is True and a4["sheetOpen"] and a4["btnHidden"] is True and a4["overlay"] is True, a4)

    # 5) 시트 닫고 스크롤 → 버튼 다시 표시
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { window.scrollTo(0, 0); }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.scrollTo(0, 800)")
    await pg.wait_for_timeout(600)
    a5 = await pg.evaluate("() => ({ y: Math.round(window.scrollY), hidden: document.querySelector('#scrollTopBtn').hidden })")
    check(f"[{tag}] 시트 닫고 다시 스크롤 → ↑ 버튼 다시 표시",
          a5["y"] > 240 and a5["hidden"] is False, a5)
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(300)

    # 6) 뒤로가기 가드 회귀 (v4.8.31a 그대로)
    await pg.touchscreen.tap(195, 30)
    await pg.wait_for_timeout(400)
    g1 = await pg.evaluate("() => ({ ml: (history.state || {}).ml || 0, hash: location.hash })")
    check(f"[{tag}] 첫 실제 탭 → 가드 state ml=1 · #app 해시", g1["ml"] == 1 and g1["hash"] == "#app", g1)

    await pg.click("#tabbar button[data-nav='market']")
    await pg.wait_for_timeout(900)
    b6 = await pg.evaluate("() => ({ nav: state.nav, ml: (history.state||{}).ml || 0 })")
    await pg.go_back()
    await pg.wait_for_timeout(600)
    a6 = await pg.evaluate("() => ({ nav: state.nav, alive: !!document.querySelector('#view-home') && !document.querySelector('#view-home').hidden })")
    check(f"[{tag}] 시장 탭 → 뒤로가기 → 홈 탭 · 앱 유지",
          b6["nav"] == "market" and b6["ml"] == 1 and a6["nav"] == "home" and a6["alive"], (b6, a6))

    await pg.click("#tabbar button[data-nav='home']")
    await pg.wait_for_timeout(400)
    await pg.go_back()
    await wait_until(pg, "() => document.querySelector('#toast').classList.contains('on')", 2500)
    await pg.wait_for_timeout(150)
    a7 = await pg.evaluate("""() => ({
        toast: (document.querySelector('#toast') || {}).textContent || '',
        on: document.querySelector('#toast').classList.contains('on'),
        alive: !!document.querySelector('#view-home') && !document.querySelector('#view-home').hidden })""")
    check(f"[{tag}] 홈에서 뒤로가기 → '한 번 더 … 종료' 안내 토스트 · 앱 유지",
          a7["on"] and ("한 번 더" in a7["toast"] or "종료" in a7["toast"]) and a7["alive"], a7)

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

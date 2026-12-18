#!/usr/bin/env python3
"""v4.9.5a 빠른 화면 확인 — 4대 성지(예배당·법당·트레이딩룸·한강) 렌더·전환·캡처 스모크.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/probe_v495a.py
"""
import asyncio
import functools
import http.server
import os
import re
import socketserver
import threading
import time

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8861


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(directory):
    handler = functools.partial(Quiet, directory=directory)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def main():
    httpd = serve(ROOT)
    base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR",
                                  user_agent=("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
                                              "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"),
                                  timezone_id="Asia/Seoul")
        pg = await ctx.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)[:300]))

        async def bust(route):
            u = route.request.url.split("?")[0] + f"?v=4.9.5a&t={int(time.time())}"
            await route.continue_(url=u)
        await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
        await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

        await pg.goto(base, wait_until="domcontentloaded")
        await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => setNav('extra')")
        await pg.wait_for_timeout(1200)

        info = await pg.evaluate("""() => ({
          world: !!document.querySelector('.w480-sp-world'),
          tabs: [...document.querySelectorAll('.w480-sp-tabs [data-space]')].map(b => b.textContent.trim()),
          cur: window.__ML_SPACES ? window.__ML_SPACES.space : 'n/a',
          church: !!window.__ML_PRAYER3D,
          voidKeys: Object.keys(window.ML_V480._test.L).filter(k => !Array.isArray(window.ML_V480._test.L[k]) || window.ML_V480._test.L[k].length !== 4),
        })""")
        print("INFO", info)

        await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({block:'start'})")
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(OUT, "v495a-probe-church.png"))

        for key in ["temple", "trading", "hangang"]:
            await pg.evaluate("(k) => window.__ML_SPACES.switchTo(k)", key)
            await pg.wait_for_timeout(2600)
            st = await pg.evaluate("() => window.__ML_SPACES.getState()")
            print("STATE", key, {k: st[k] for k in (key, 'space') if k in st})
            await pg.screenshot(path=os.path.join(OUT, f"v495a-probe-{key}.png"))

        # 법당 액션
        await pg.evaluate("() => window.__ML_SPACES.switchTo('temple')")
        await pg.wait_for_timeout(500)
        for _ in range(3):
            await pg.locator('[data-tp="bow"]').click()
            await pg.wait_for_timeout(260)
        await pg.locator('[data-tp="moktak"]').click()
        await pg.locator('[data-tp="lantern"]').click()
        await pg.locator('[data-tp="med"]').click()
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=os.path.join(OUT, "v495a-probe-temple-act.png"))

        # 트레이딩룸 액션
        await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
        await pg.wait_for_timeout(1200)
        await pg.locator('[data-tr="buy"]').click()
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=os.path.join(OUT, "v495a-probe-trading-buy.png"))
        await pg.locator('[data-tr="ramen"]').click()
        await pg.locator('[data-tr="drink"]').click()
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=os.path.join(OUT, "v495a-probe-drink-pop.png"))
        await pg.locator('.w480-sp-pane.on [data-drink="soju"]').click()
        await pg.wait_for_timeout(600)
        await pg.locator('[data-tr="sleep"]').click()
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=os.path.join(OUT, "v495a-probe-trading-sleep.png"))
        await pg.locator('[data-mode="coin"]').click()
        await pg.wait_for_timeout(3000)
        await pg.screenshot(path=os.path.join(OUT, "v495a-probe-trading-coin.png"))

        # 한강
        await pg.evaluate("() => window.__ML_SPACES.switchTo('hangang')")
        await pg.wait_for_timeout(2500)
        await pg.locator('[data-hg="ramen"]').click()
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=os.path.join(OUT, "v495a-probe-hangang.png"))
        await pg.locator('[data-hg="rail"]').click()
        await pg.wait_for_timeout(2600)
        await pg.screenshot(path=os.path.join(OUT, "v495a-probe-hangang-rail.png"))

        # 뇌동 브레이크 문구
        await pg.evaluate("() => document.querySelector('.w480-brake').scrollIntoView({block:'center'})")
        await pg.locator('.w480-br-sit[data-sit="rush"]').click()
        await pg.wait_for_timeout(600)
        txt = await pg.evaluate("() => ({ btns: [...document.querySelectorAll('.w480-br-acts button')].map(b => b.textContent.trim()), old: document.body.innerText.includes('그래도 참을게요') })")
        print("BRAKE", txt)
        await pg.screenshot(path=os.path.join(OUT, "v495a-probe-brake.png"))
        await pg.locator('.w480-br-hold').click()
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=os.path.join(OUT, "v495a-probe-brake-held.png"))

        print("ERRORS", errs[:12])
        await b.close()
    httpd.shutdown()


asyncio.run(main())

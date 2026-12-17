#!/usr/bin/env python3
"""#hTrendSec · #dTrendSec 만 크게 찍어 보는 진단용 스크립트 (v4.7.1)."""
import asyncio, os, functools, http.server, socketserver, threading, sys
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(port):
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


async def main():
    serve(8902)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                                  is_mobile=True, has_touch=True, locale="ko-KR")
        pg = await ctx.new_page()
        for lang in ("ko", "en", "zh", "ja"):
            await pg.goto(f"http://127.0.0.1:8902/?nav=home&lang={lang}", wait_until="load")
            await pg.wait_for_timeout(5000)
            el = await pg.query_selector("#hTrendSec")
            await el.screenshot(path=os.path.join(OUT, f"_el-home-trend-{lang}.png"))
        await pg.goto("http://127.0.0.1:8902/?nav=market", wait_until="load")
        await pg.wait_for_timeout(3000)
        await pg.evaluate("() => { selectTab('stk'); openSheet('samsung'); }")
        for _ in range(20):
            await pg.wait_for_timeout(700)
            if await pg.evaluate("() => !!document.querySelector('#dTrendSec table')"):
                break
        el = await pg.query_selector("#dTrendSec")
        await el.screenshot(path=os.path.join(OUT, "_el-sheet-trend.png"))
        await pg.evaluate("() => { closeSheet(); setNav('market'); selectTab('fut'); }")
        await pg.wait_for_timeout(1500)
        await pg.evaluate("() => openSheet('kospi200f')")
        for _ in range(16):
            await pg.wait_for_timeout(600)
            if await pg.evaluate("() => !!document.querySelector('#dTrendSec .trm-r')"):
                break
        el = await pg.query_selector("#dTrendSec")
        if el:
            await el.screenshot(path=os.path.join(OUT, "_el-sheet-fut.png"))
        await b.close()


asyncio.run(main())

#!/usr/bin/env python3
"""v4.6.0 문법·로드 스모크 — 로컬 서버에서 JS 예외만 확인."""
import asyncio, functools, http.server, os, socketserver, sys, threading
from playwright.async_api import async_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve(port):
    h = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    s = socketserver.TCPServer(("127.0.0.1", port), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s
async def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8897
    serve(port)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, has_touch=True, is_mobile=True, locale="ko-KR")
        pg = await ctx.new_page()
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(f"http://127.0.0.1:{port}/", wait_until="load")
        await pg.wait_for_timeout(4000)
        print("errors:", errs)
        v = await pg.evaluate("() => (typeof VERSION!=='undefined') ? VERSION : 'none'")
        print("version:", v)
        has = await pg.evaluate("() => typeof drawToolSet==='function' && typeof volumeProfile==='function' && typeof aiTechData==='function' && typeof searchNaver==='function'")
        print("funcs:", has)
        rows = await pg.evaluate("() => document.querySelectorAll('#list .row').length")
        print("rows:", rows)
        await b.close()
asyncio.run(main())

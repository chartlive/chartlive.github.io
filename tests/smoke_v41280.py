#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import asyncio, functools, http.server, socketserver, threading, json, sys, time
from playwright.async_api import async_playwright

ROOT = "/workspace/projects/chartlive-site"
OUT = "/workspace/scratch_v41280/verify"
PORT = 8993
UA = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

async def main():
    serve()
    errs = []
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA, is_mobile=True, has_touch=True)
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)[:300]))
        pg.on("console", lambda m: errs.append("CONSOLE " + m.text[:200]) if m.type == "error" else None)
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded")
        await pg.wait_for_timeout(6000)
        info = await pg.evaluate("""() => ({ver: (window.ML && ML.version) || (typeof VERSION!=='undefined'?VERSION:''), seg: !!document.querySelector('#newsSeg'), rest: !!document.querySelector('#newsRest'), b3: !!document.querySelector('#news3h'), tabs: document.querySelectorAll('#tabs .tab').length})""")
        print("home", info)
        # go to news
        await pg.evaluate("() => { try { setNav('news'); } catch(e) { location.hash = '#news'; } }")
        await pg.wait_for_timeout(4000)
        n = await pg.evaluate("""() => ({items: (window.__N ? 1 : (typeof NEWS !== 'undefined' ? NEWS.items.length : -1)), segRows: document.querySelectorAll('#newsSeg .nrow').length, b3: (document.querySelector('#news3h')||{}).innerText ? document.querySelector('#news3h').innerText.slice(0,300) : '', restRows: document.querySelectorAll('#newsRest .nrest-row').length, foot: (document.querySelector('#newsFoot')||{}).textContent||''})""")
        print("news", json.dumps(n, ensure_ascii=False)[:900])
        await pg.screenshot(path=OUT + "/smoke_news.png")
        # click 2nd seg tab
        await pg.evaluate("() => { const b = document.querySelector('[data-nseg=\"mkt\"]'); if (b) b.click(); }")
        await pg.wait_for_timeout(800)
        n2 = await pg.evaluate("""() => ({seg: document.querySelector('#newsSeg .nrow.rk') ? document.querySelector('#newsSeg .nrow.rk').innerText.slice(0,120) : '', n: document.querySelectorAll('#newsSeg .nrow').length})""")
        print("mkt", json.dumps(n2, ensure_ascii=False))
        # click first news row -> should open modal not navigate
        before = pg.url
        await pg.evaluate("() => { const a = document.querySelector('#newsSeg .nrow'); if (a) a.click(); }")
        await pg.wait_for_timeout(2500)
        art = await pg.evaluate("""() => ({url: location.href, modal: !!document.querySelector('#artModal') && !document.querySelector('#artModal').hidden, title: (document.querySelector('#artTitle')||{}).textContent||'', body: (document.querySelector('#artBody')||document.querySelector('#artText')||{}).innerText ? (document.querySelector('#artBody')||document.querySelector('#artText')).innerText.slice(0,200) : ''})""")
        print("artclick", json.dumps(art, ensure_ascii=False)[:600], "urlsame", pg.url == before)
        await pg.screenshot(path=OUT + "/smoke_art.png")
        print("ERRS", json.dumps(errs[:20], ensure_ascii=False))
        await br.close()

asyncio.run(main())

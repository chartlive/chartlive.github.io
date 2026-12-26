#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import asyncio, functools, http.server, socketserver, threading, json, sys, time
from playwright.async_api import async_playwright
ROOT = "/workspace/projects/chartlive-site"; PORT = 8995
UA = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
async def main():
    serve(); errs = []
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA, is_mobile=True, has_touch=True)
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)[:400]))
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html?nav=market&cat=coin", wait_until="domcontentloaded")
        await pg.wait_for_timeout(6000)
        a = await pg.evaluate("""()=>{ const l=document.querySelector('.w480-liq'); const host=document.getElementById('w480LiqHost');
          return {tab: window.state ? state.tab : '?', nav: window.state ? state.nav : '?', liq: !!l, hostOn: host ? host.className : '', ds: l ? JSON.stringify(l.dataset) : '', html: host ? host.innerHTML.length : 0, view: document.getElementById('view-market') ? document.getElementById('view-market').hidden : null}; }""")
        print("A", json.dumps(a, ensure_ascii=False)[:800])
        await pg.evaluate("()=>{ try{ state.tab='coin'; if (typeof buildTabs==='function') buildTabs(); if (typeof renderList==='function') renderList(); setNav('market'); }catch(e){} }")
        await pg.wait_for_timeout(9000)
        b = await pg.evaluate("""()=>{ const l=document.querySelector('.w480-liq'); const host=document.getElementById('w480LiqHost'); return {tab: state.tab, class: host?host.className:'', ds: l?JSON.stringify(l.dataset):'none'}; }""")
        print("B", json.dumps(b, ensure_ascii=False)[:600])
        print("ERRS", json.dumps(errs[:10], ensure_ascii=False))
        await br.close()
asyncio.run(main())

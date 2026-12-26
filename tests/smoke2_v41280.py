#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import asyncio, functools, http.server, socketserver, threading, json, sys, time, base64
from playwright.async_api import async_playwright

ROOT = "/workspace/projects/chartlive-site"
OUT = "/workspace/scratch_v41280/verify"
PORT = 8994
UA = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"

def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

def save(url, path):
    try: open(path, 'wb').write(base64.b64decode(url.split(',', 1)[1])); return True
    except Exception: return False

async def main():
    serve()
    errs = []
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA, is_mobile=True, has_touch=True)
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: errs.append("PAGEERR " + str(e)[:300]))
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded")
        await pg.wait_for_timeout(4500)
        await pg.evaluate("()=>{ const t=[...document.querySelectorAll('#tabs .tab')].find(x=>/코인/.test(x.textContent)); if(t) t.click(); }")
        for _ in range(40):
            ok = await pg.evaluate("()=>{ const l=document.querySelector('.w480-liq'); return !!(l && l.dataset.top5); }")
            if ok: break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(1200)
        m = await pg.evaluate("""()=>{ const l=document.querySelector('.w480-liq'), cv=document.querySelector('.w480-liq-cv');
          return {top5:l.dataset.top5, labels:l.dataset.labels, groups:l.dataset.groups, cmax:l.dataset.candlemaxx, view:l.dataset.view,
            tf: '', tfcur: (document.querySelector('[data-liq-tfcur]')||{}).textContent||'',
            menu: document.querySelectorAll('.w480-liq-tfmenu [data-liq-tf]').length, cvW: cv?cv.width:0, cvH: cv?cv.height:0, docW: document.documentElement.scrollWidth}; }""")
        print("liq", json.dumps(m, ensure_ascii=False))
        try:
            await (await pg.query_selector('.w480-liq-card')).screenshot(path=OUT + "/smoke_liq.png")
        except Exception as e: print('shot err', e)
        # tf menu → 1d
        await pg.evaluate("()=>{ document.querySelector('[data-liq-tfmenu-btn]').click(); }")
        await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{ const b=document.querySelector('.w480-liq-tfmenu [data-liq-tf=\"1d\"]'); if(b) b.click(); }")
        await pg.wait_for_timeout(4000)
        m2 = await pg.evaluate("""()=>({tf: '', tfcur: (document.querySelector('[data-liq-tfcur]')||{}).textContent||'', on:[...document.querySelectorAll('.w480-liq-tfbtn.on')].map(x=>x.textContent.trim()), top5:(document.querySelector('.w480-liq')||{}).dataset ? document.querySelector('.w480-liq').dataset.top5 : ''})""")
        print("after1d", json.dumps(m2, ensure_ascii=False))
        # fullscreen
        await pg.evaluate("()=>{ const b=document.querySelector('[data-liq-fs]'); if(b) b.click(); }")
        await pg.wait_for_timeout(900)
        fs = await pg.evaluate("""()=>{ const f=document.getElementById('liqFs'); const cv=document.querySelector('.w480-liq-cv'); return {fs:!!f, cvH: cv?cv.clientHeight:0, inFs: !!(f && f.querySelector('.w480-liq-card'))}; }""")
        print("fs", json.dumps(fs))
        await pg.screenshot(path=OUT + "/smoke_liq_fs.png")
        await pg.evaluate("()=>{ const c=document.querySelector('[data-liq-fsclose]'); if(c) c.click(); }")
        await pg.wait_for_timeout(600)
        # capture
        await pg.evaluate("()=>{ const b=document.querySelector('.w480-liq [data-liq-cap]'); if(b) b.click(); }")
        await pg.wait_for_timeout(1600)
        cap = await pg.evaluate("""()=>{ const m=document.getElementById('capModal'); const cv = window.CAP && CAP.items && CAP.items[0] ? CAP.items[0].canvas : null; return {modal: m && !m.hidden, w: cv?cv.width:0, h:cv?cv.height:0, url: cv && cv.toDataURL ? cv.toDataURL('image/png') : ''}; }""")
        print("cap", {k: v for k, v in cap.items() if k != 'url'})
        save(cap.get('url', ''), OUT + "/smoke_cap_liq.png")
        print("ERRS", json.dumps(errs[:10], ensure_ascii=False))
        await br.close()

asyncio.run(main())

"""빠른 스모크 — 로컬 서버로 앱을 열어 JS 예외/기본 렌더만 확인한다.

  python3 tests/smoke.py [--tab coin] [--lang ko]
"""
import argparse, asyncio, functools, http.server, json, os, socketserver, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(port):
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8891)
    ap.add_argument("--tab", default="idx")
    ap.add_argument("--lang", default="ko")
    a = ap.parse_args()
    httpd = serve(a.port)
    base = f"http://127.0.0.1:{a.port}/"
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs, cons = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: cons.append(m.type + ': ' + m.text) if m.type == 'error' else None)
        await pg.goto(base + f"?lang={a.lang}", wait_until="load")
        await pg.wait_for_timeout(1200)
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=20000)
        if a.tab != "idx":
            await pg.evaluate(f"() => selectTab('{a.tab}')")
        await pg.wait_for_timeout(6000)
        out["rows"] = await pg.evaluate("() => document.querySelectorAll('#list .row').length")
        out["first"] = await pg.evaluate("() => [...document.querySelectorAll('#list .row')].slice(0,6).map(r => r.innerText.replace(/\\s+/g,' ').trim())")
        out["coinbar"] = await pg.evaluate("() => { const b = document.querySelector('#coinBar'); return b ? b.innerText.replace(/\\s+/g,' ').trim() : null; }")
        out["sec"] = await pg.evaluate("() => [...document.querySelectorAll('#list .sec')].map(s => s.textContent.replace(/\\s+/g,' ').trim())")
        out["quotes"] = await pg.evaluate("() => { try { return Object.keys(state.quotes).length; } catch(e) { return 'ERR '+e.message } }")
        out["inv"] = await pg.evaluate("() => { try { return ['ymf','esf','nqf','rtyf'].map(id => id + '=' + JSON.stringify(state.quotes[id] && {p:state.quotes[id].p, pc:state.quotes[id].pc, src:state.quotes[id].src, cm:state.quotes[id].cm})); } catch(e) { return 'ERR '+e.message } }")
        out["ndx"] = await pg.evaluate("() => { try { const q = state.quotes.ndx; return q ? {p:q.p, pc:q.pc, src:q.src} : null; } catch(e) { return 'ERR '+e.message } }")
        out["errs"] = errs
        out["console"] = cons[:10]
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", "_smoke.png"))
        await b.close()
    httpd.shutdown()
    print(json.dumps(out, ensure_ascii=False, indent=1))

asyncio.run(main())

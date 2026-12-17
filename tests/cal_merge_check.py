#!/usr/bin/env python3
"""v4.7.0 캘린더 머지 정확도 확인 — 인베스팅 실제 값이 제 지표에 붙는지."""
import asyncio, functools, http.server, json, os, socketserver, threading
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
    serve(8897)
    R = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8897/", wait_until="load")
        await pg.wait_for_timeout(3000)
        await pg.evaluate("() => setNav('calendar')")
        for _ in range(20):
            await pg.wait_for_timeout(700)
            ok = await pg.evaluate("() => !!(window.INV && INV.data && INV.data.length)")
            if ok:
                break
        R["inv"] = await pg.evaluate("() => ({ n: INV.data ? INV.data.length : 0, fired: INV.fired, err: INV.err, hit: CAL.invHit, added: CAL.invAdded })")
        R["inv_aud"] = await pg.evaluate("""() => (INV.data || []).filter(e => e.currency === 'AUD').map(e => [e.time, e.event, e.actual])""")
        R["merged_aud"] = await pg.evaluate("""() => (CAL.data || []).filter(e => e.country === 'AUD' && e.date === '2026-12-17').map(e => [e.time, e.title, e.actual, e.inv || 0, e.added || 0])""")
        R["merged_ecb"] = await pg.evaluate("""() => (CAL.data || []).filter(e => e.country === 'EUR' && e.time >= '22:00').map(e => [e.time, e.title, e.previous, e.forecast, e.actual, e.inv || 0])""")
        R["calview_ecb"] = await pg.evaluate("""() => {
          const rows = [...document.querySelectorAll('#calBody .cev')];
          return rows.filter(r => r.innerText.includes('22:15') || r.innerText.includes('금리결정')).slice(0,4).map(r => r.innerText.replace(/\\s+/g,' ').trim());
        }""")
        R["cal_sum"] = await pg.evaluate("() => (document.querySelector('#calSum')||{}).textContent")
        R["errors"] = errs[:5]
        await b.close()
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())

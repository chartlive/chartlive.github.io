"""코인 탭 필터 전환 · 동적 코인 상세/차트 확인."""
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
    httpd = serve(8892)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8892/?lang=ko", wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=20000)
        await pg.evaluate("() => selectTab('coin')")
        await pg.wait_for_timeout(6000)
        print("chips:", await pg.evaluate("() => document.querySelector('#coinBar').innerText.replace(/\\s+/g,' ')"))
        # 업비트 칩
        await pg.click("#coinBar [data-ex='upbit']")
        await pg.wait_for_timeout(1200)
        print("upbit rows:", await pg.evaluate("() => document.querySelectorAll('#list .row').length"))
        print("upbit head:", await pg.evaluate("() => [...document.querySelectorAll('#list .row')].slice(0,3).map(r=>r.innerText.replace(/\\s+/g,' '))"))
        print("chip state:", await pg.evaluate("() => document.querySelector('#coinBar').innerText.replace(/\\s+/g,' ')"))
        # 빗썸 칩
        await pg.click("#coinBar [data-ex='bithumb']")
        await pg.wait_for_timeout(1200)
        print("bithumb rows:", await pg.evaluate("() => document.querySelectorAll('#list .row').length"))
        print("bithumb head:", await pg.evaluate("() => [...document.querySelectorAll('#list .row')].slice(0,3).map(r=>r.innerText.replace(/\\s+/g,' '))"))
        # 첫 동적 코인 열기(빗썸 전용 심볼 고르기)
        cid = await pg.evaluate("""() => {
          const rows = [...document.querySelectorAll('#list .row')];
          const r = rows.find(x => x.dataset.id.startsWith('cb:')) || rows[0];
          return r.dataset.id;
        }""")
        print("open:", cid)
        await pg.evaluate(f"() => openSheet('{cid}')")
        await pg.wait_for_timeout(7000)
        print("sheet:", await pg.evaluate("() => document.querySelector('#sheet').innerText.replace(/\\s+/g,' ').slice(0, 260)"))
        print("chartSrc:", await pg.evaluate("() => (document.querySelector('#chartSrc')||{}).textContent"))
        print("chartMsg:", await pg.evaluate("() => { const m=document.querySelector('#chartMsg'); return m && !m.hidden ? m.textContent.trim().slice(0,80) : ''; }"))
        print("bars:", await pg.evaluate("() => (window.__CH && __CH.candles) ? __CH.candles.length : -1"))
        # 즐겨찾기
        await pg.evaluate(f"() => toggleWatch('{cid}')")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => { closeSheet(); setNav('watch'); }")
        await pg.wait_for_timeout(1200)
        print("watch rows:", await pg.evaluate("() => [...document.querySelectorAll('#list .row')].map(r=>r.dataset.id).join(',')"))
        print("errs:", errs)
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", "_smoke_coin.png"))
        await b.close()
    httpd.shutdown()

asyncio.run(main())

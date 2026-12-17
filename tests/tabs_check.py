"""모든 탭 렌더 + AI(해외·코인) 가짜 지표 없음 확인."""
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
    httpd = serve(8894)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8894/?lang=ko", wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=20000)
        await pg.wait_for_timeout(3000)
        for tab in ["idx", "fut", "stk", "coin", "cmd", "fx", "bond", "watch"]:
            await pg.evaluate(f"() => selectTab('{tab}')")
            await pg.wait_for_timeout(700)
            n = await pg.evaluate("() => document.querySelectorAll('#list .row').length")
            sec = await pg.evaluate("() => (document.querySelector('#list .sec')||{}).textContent")
            print(tab, n, (sec or '').replace('\n', ' ')[:40])
        # 해외 종목 AI — 억지 지표 없어야 함
        await pg.evaluate("() => selectTab('stk')")
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => openSheet('nvda')")
        await pg.wait_for_timeout(2000)
        await pg.evaluate("() => runAiAnalysis()")
        await pg.wait_for_timeout(14000)
        r = await pg.evaluate("""() => {
          const facts = [...document.querySelectorAll('#aiOut .ai-fact')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
          const items = [...document.querySelectorAll('#aiOut .ai-item')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
          const op = [...document.querySelectorAll('#aiOut .ai-op-sec p')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
          return { facts, val: items[0] || '', op1: (op[0]||'').slice(0, 300) };
        }""")
        print("NVDA facts:", r["facts"])
        print("NVDA val:", r["val"])
        print("NVDA op1:", r["op1"])
        # 코인 AI
        await pg.evaluate("() => { closeSheet(); selectTab('coin'); }")
        await pg.wait_for_timeout(3000)
        await pg.evaluate("() => openSheet('btc')")
        await pg.wait_for_timeout(1500)
        await pg.evaluate("() => runAiAnalysis()")
        await pg.wait_for_timeout(12000)
        r2 = await pg.evaluate("""() => {
          const facts = [...document.querySelectorAll('#aiOut .ai-fact')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
          const items = [...document.querySelectorAll('#aiOut .ai-item')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
          return { facts, val: items[0] || '' };
        }""")
        print("BTC facts:", r2["facts"])
        print("BTC val:", r2["val"])
        print("errs:", errs)
        await b.close()
    httpd.shutdown()

asyncio.run(main())

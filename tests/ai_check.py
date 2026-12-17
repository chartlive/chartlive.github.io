"""AI 종합 분석 — 밸류에이션 카드(동일업종·목표주가·수급·기본) + 리포트 PNG(큰 종목명·종목코드) 확인."""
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
    import sys
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8893/"
    httpd = None if base.startswith("https://") else serve(8893)
    if httpd is None:
        base = base
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(base + "?lang=ko", wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=20000)
        await pg.wait_for_timeout(2500)
        await pg.evaluate("() => openKrx('005930','삼성전자')")
        await pg.wait_for_timeout(3000)
        await pg.evaluate("() => runAiAnalysis()")
        await pg.wait_for_timeout(16000)
        out = await pg.evaluate("""() => {
          const items = [...document.querySelectorAll('#aiOut .ai-item')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
          const facts = [...document.querySelectorAll('#aiOut .ai-fact')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
          const op = [...document.querySelectorAll('#aiOut .ai-op-sec p')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
          return { items, facts, op, hasRes: !!(AI && AI.res) };
        }""")
        print("VAL ITEM:", out["items"][0] if out["items"] else "-")
        print("FACTS:", json.dumps(out["facts"], ensure_ascii=False, indent=1))
        print("OP1:", (out["op"][0] if out["op"] else "-")[:700])
        print("errs:", errs)
        # 리포트 PNG 생성
        png = await pg.evaluate("""async () => {
          const out = capAiImage();
          if (!out || !out.cv) return null;
          return { w: out.cv.width, h: out.cv.height, url: out.cv.toDataURL('image/png') };
        }""")
        if png:
            import base64
            data = png["url"].split(",", 1)[1]
            path = os.path.join(ROOT, "screenshots", os.environ.get("AI_PNG", "_ai_report.png"))
            open(path, "wb").write(base64.b64decode(data))
            print("png:", png["w"], "x", png["h"], "->", path)
        await pg.evaluate("() => { const o = document.querySelector('#aiOut .ai-facts'); if (o) o.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(800)
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", os.environ.get("AI_VIEW", "_ai_view.png")), full_page=False)
        await b.close()
    if httpd:
        httpd.shutdown()

asyncio.run(main())

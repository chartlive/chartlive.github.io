#!/usr/bin/env python3
"""AI 리포트 PNG(v4.7.1) 진단 — 삼성전자 AI 종합 분석을 돌리고 capAiImage 결과를 저장한다."""
import asyncio, base64, os, functools, http.server, socketserver, threading, sys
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
    base = os.environ.get("BASE", "http://127.0.0.1:8911/")
    if "127.0.0.1" in base:
        serve(int(base.split("//")[1].split(":")[1].split("/")[0]))
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR")
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(base + "?nav=market", wait_until="load")
        await pg.wait_for_timeout(3500)
        await pg.evaluate("() => { selectTab('stk'); openSheet('samsung'); }")
        await pg.wait_for_timeout(4000)
        await pg.evaluate("() => document.querySelector('#aiRun').click()")
        for _ in range(40):
            await pg.wait_for_timeout(1000)
            if await pg.evaluate("() => !!(window.AI && AI.res && !AI.busy)"):
                break
        info = await pg.evaluate("""() => {
          const r = AI.res; if (!r) return null;
          return { overall: r.overall, bars: r.bars, tech: !!r.tech,
                   valParts: (r.val.parts || []).length, target: r.val.target, peerN: r.val.peerN,
                   deal: (r.val.deal || []).length, newsTops: (r.news.tops || []).length,
                   opLen: (() => { try { return (aiOpinion(r).f.s1 || '').length + (aiOpinion(r).f.s2 || '').length + (aiOpinion(r).f.s3 || '').length; } catch (e) { return -1; } })() };
        }""")
        print("AI:", info)
        res = await pg.evaluate("""() => {
          const o = capAiImage();
          if (!o) return null;
          return { w: o.cv.width, h: o.cv.height, name: o.name, url: o.cv.toDataURL('image/png') };
        }""")
        if res:
            open(os.path.join(OUT, os.environ.get("OUTNAME", "_ai-report.png")), "wb").write(
                base64.b64decode(res["url"].split(",", 1)[1]))
            print("PNG:", {k: v for k, v in res.items() if k != "url"})
        await pg.evaluate("() => { const o = document.querySelector('.ai-op'); if (o) o.scrollIntoView({block:'start'}); }")
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=os.path.join(OUT, "_ai-screen-op.png"))
        print("errors:", errs)
        await b.close()


asyncio.run(main())

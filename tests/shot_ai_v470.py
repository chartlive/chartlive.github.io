#!/usr/bin/env python3
"""AI 기술적 차트 / 매물대 왼쪽 / 캡처 PNG만 빠르게 다시 뽑는 스크립트."""
import asyncio, base64, functools, http.server, json, os, socketserver, threading
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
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
    serve(8889)
    R = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8889/", wait_until="load")
        await pg.wait_for_timeout(3000)
        await pg.evaluate("() => { setNav('market'); selectTab('stk'); openSheet('samsung'); }")
        await pg.wait_for_timeout(6000)
        # 매물대 왼쪽 + 일반 차트 캡처
        await pg.evaluate("() => { if (!CH.ind.profile) document.querySelector('#chartInd [data-ind=profile]').click(); }")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); c.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(OUT, "v470-profile-left-390x844.png"))
        cap = await pg.evaluate("""() => { const o = capChartImage(); return o && o.cv ? o.cv.toDataURL('image/png') : null; }""")
        if cap:
            open(os.path.join(OUT, "v470-chart-report.png"), "wb").write(base64.b64decode(cap.split(",", 1)[1]))
        # AI
        await pg.evaluate("() => { const o = document.querySelector('#aiRun'); if (o) o.click(); }")
        for _ in range(30):
            await pg.wait_for_timeout(1000)
            if await pg.evaluate("() => !!(window.AI && AI.res && !AI.busy)"):
                break
        await pg.evaluate("() => { const o = document.querySelector('.ai-tech'); if (o) o.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(900)
        await pg.screenshot(path=os.path.join(OUT, "v470-ai-tech-390x844.png"))
        ai = await pg.evaluate("""() => { const cv = document.querySelector('#aiTechCv'); return cv ? { w: cv.width, h: cv.height, url: cv.toDataURL('image/png') } : null; }""")
        if ai:
            open(os.path.join(OUT, "v470-ai-tech.png"), "wb").write(base64.b64decode(ai["url"].split(",", 1)[1]))
            R["ai_canvas"] = {"w": ai["w"], "h": ai["h"]}
        rep = await pg.evaluate("() => { const o = capAiImage(); return o && o.cv ? { w: o.cv.width, h: o.cv.height, url: o.cv.toDataURL('image/png') } : null; }")
        if rep:
            open(os.path.join(OUT, "v470-ai-report.png"), "wb").write(base64.b64decode(rep["url"].split(",", 1)[1]))
            R["ai_report"] = {"w": rep["w"], "h": rep["h"]}
        R["errs"] = errs[:6]
        await b.close()
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())

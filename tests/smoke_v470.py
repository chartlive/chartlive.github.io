#!/usr/bin/env python3
"""v4.7.0 로컬 스모크 — 홈 화면 · 5탭 · 화면별 캡처 · 그리기 선택/이동 · 경제 캘린더.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/smoke_v470.py
"""
import asyncio, functools, http.server, json, os, socketserver, threading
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
    serve(8899)
    base = "http://127.0.0.1:8899/"
    R = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs, logs = [], []
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        pg.on("console", lambda m: logs.append(m.type + ": " + m.text) if m.type in ("error", "warning") else None)
        await pg.goto(base, wait_until="load")
        await pg.wait_for_timeout(4000)
        R["version"] = await pg.evaluate("() => VERSION")
        R["errs_early"] = errs[:6]
        R["logs_early"] = logs[:6]
        R["nav"] = await pg.evaluate("() => state.nav")
        R["home_shown"] = await pg.evaluate("() => !document.querySelector('#view-home').hidden")
        R["tabs"] = await pg.evaluate("() => [...document.querySelectorAll('#tabbar button')].map(b => b.innerText.trim())")
        R["ticker"] = await pg.evaluate("() => [...document.querySelectorAll('#hTkTrack .tk-i')].map(e => e.innerText.replace(/\\s+/g,' ').trim()).slice(0, 8)")
        R["quick"] = await pg.evaluate("() => [...document.querySelectorAll('#hQuick .qc')].map(e => e.innerText.replace(/\\s+/g,' ').trim())")
        R["watch"] = await pg.evaluate("() => [...document.querySelectorAll('#hWatch .hrow')].map(e => e.innerText.replace(/\\s+/g,' ').trim())")
        R["homecals"] = await pg.evaluate("() => [...document.querySelectorAll('#hCal .hrow')].map(e => e.innerText.replace(/\\s+/g,' ').trim())")
        R["homenews"] = await pg.evaluate("() => [...document.querySelectorAll('#hNews .hrow')].map(e => e.innerText.replace(/\\s+/g,' ').trim())")
        await pg.screenshot(path=os.path.join(OUT, "v470-smoke-home-390x844.png"))
        # 오버플로
        R["overflow_home"] = await pg.evaluate("""() => {
          const vw = window.innerWidth, bad = [];
          for (const el of document.querySelectorAll('body *')) {
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
            const r = el.getBoundingClientRect();
            if (r.width === 0) continue;
            if (r.right > vw + 0.6 || r.left < -0.6) {
              let p = el.parentElement, scrollable = false;
              while (p && p !== document.body) {
                const pcs = getComputedStyle(p);
                if (pcs.overflowX === 'auto' || pcs.overflowX === 'scroll') { scrollable = true; break; }
                p = p.parentElement;
              }
              if (scrollable) continue;
              bad.push({ tag: el.tagName, cls: String(el.className).slice(0, 40), right: Math.round(r.right) });
            }
          }
          return { vw, docW: document.documentElement.scrollWidth, bad: bad.slice(0, 6) };
        }""")
        R["errs_after_home"] = errs[:8]
        await b.close()
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""v4.9.6 빠른 로컬 프로브 — 3D 법당·한강·성별 토글·콘솔 오류 확인."""
import asyncio, functools, http.server, os, re, socketserver, threading, time, json
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PORT = 8882
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve(d):
    h = functools.partial(Quiet, directory=d)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s

async def stats(pg, sel):
    return await pg.evaluate("""(sel) => {
      const c = document.querySelector(sel); if (!c) return null;
      const r = c.getBoundingClientRect();
      const t = document.createElement('canvas'); t.width = 180; t.height = 135;
      const x = t.getContext('2d'); x.drawImage(c, 0, 0, 180, 135);
      const d = x.getImageData(0, 0, 180, 135).data;
      let s = 0, nz = 0, bright = 0, warm = 0, cool = 0;
      for (let i = 0; i < d.length; i += 4) { const rr = d[i], gg = d[i+1], bb = d[i+2], l = (rr+gg+bb)/3; s += l; if (l > 18) nz++; if (l > 140) bright++; if (rr > 120 && rr > bb + 30) warm++; if (bb > 120 && bb > rr + 30) cool++; }
      return { w: Math.round(r.width), h: Math.round(r.height), cw: c.width, ch: c.height, avg: Math.round(s/(d.length/4)), nz, bright, warm, cool };
    }""", sel)

async def main():
    httpd = serve(ROOT)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
        pg = await ctx.new_page()
        errs, perr = [], []
        pg.on("console", lambda m: errs.append(m.text[:300]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: perr.append(str(e)[:300]))
        async def bust(route):
            u = route.request.url.split("?")[0] + f"?v=4.9.6&t={int(time.time())}"
            await route.continue_(url=u)
        await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
        await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded")
        await pg.wait_for_function("typeof setNav === 'function'", timeout=30000)
        await pg.evaluate("() => setNav('extra')")
        await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=12000)
        await pg.wait_for_timeout(1500)
        print("spaces ok", await pg.evaluate("() => window.__ML_SPACES.sex()"))
        await pg.evaluate("() => window.__ML_SPACES.switchTo('temple')")
        await pg.wait_for_function("() => window.__ML_TEMPLE3D && window.__ML_TEMPLE3D.getState().ready", timeout=30000)
        print("temple state", json.dumps(await pg.evaluate("() => window.__ML_TEMPLE3D.getState()"), ensure_ascii=False)[:400])
        await pg.wait_for_timeout(1200)
        print("temple stats", await stats(pg, ".w480-sp-pane.on canvas"))
        await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({block:'start'})")
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", "v496-probe-temple.png"))
        await pg.locator('[data-tp="bow"]').click(); await pg.wait_for_timeout(260)
        print("after bow", json.dumps(await pg.evaluate("() => window.__ML_TEMPLE3D.getState().bowP")))
        await pg.locator('[data-tp="lantern"]').click(); await pg.wait_for_timeout(500)
        await pg.locator('[data-tp="moktak"]').click(); await pg.wait_for_timeout(500)
        await pg.locator('[data-tp="med"]').click(); await pg.wait_for_timeout(900)
        print("temple acts", json.dumps(await pg.evaluate("() => window.__ML_TEMPLE3D.getState()"), ensure_ascii=False)[:300])
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", "v496-probe-temple-bow.png"))
        await pg.evaluate("() => window.__ML_SPACES.switchTo('hangang')")
        await pg.wait_for_function("() => window.__ML_HANGANG3D && window.__ML_HANGANG3D.getState().ready", timeout=30000)
        await pg.wait_for_timeout(1500)
        print("hang state", json.dumps(await pg.evaluate("() => window.__ML_HANGANG3D.getState()"), ensure_ascii=False)[:400])
        print("hang stats", await stats(pg, ".w480-sp-pane.on canvas"))
        await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({block:'start'})")
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", "v496-probe-hang.png"))
        await pg.locator('[data-hg="ramen"]').click(); await pg.wait_for_timeout(700)
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", "v496-probe-hang-ramen.png"))
        await pg.locator('[data-hg="rail"]').click(); await pg.wait_for_timeout(2600)
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", "v496-probe-hang-rail.png"))
        print("rail state", json.dumps(await pg.evaluate("() => window.__ML_HANGANG3D.getState()"), ensure_ascii=False)[:300])
        await pg.evaluate("() => window.__ML_SPACES.setSex('female')")
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", "v496-probe-hang-female.png"))
        await pg.evaluate("() => window.__ML_SPACES.switchTo('temple')")
        await pg.wait_for_timeout(800)
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", "v496-probe-temple-female.png"))
        await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", "v496-probe-trading-female.png"))
        print("sex", await pg.evaluate("() => ({s: window.__ML_SPACES.sex(), ls: localStorage.getItem('ml.charSex'), ls2: localStorage.getItem('ml.v480.charSex')})"))
        print("errs", len([e for e in errs if not any(n in e for n in ("CORS","ERR_","WebSocket","429","upbit","api.upbit.com","net::"))]), errs[:5])
        print("perr", perr[:5])
        await b.close()
    httpd.shutdown()

asyncio.run(main())

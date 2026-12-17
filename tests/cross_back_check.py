"""크로스헤어 Y축(터치한 가격) + 뒤로가기 2회 종료 가드 확인."""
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
    httpd = serve(8895)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8895/?lang=ko", wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=20000)
        await pg.wait_for_timeout(3500)
        # ── 1) 뒤로가기 가드: 초기 state
        st0 = await pg.evaluate("() => JSON.stringify(history.state)")
        print("history.state:", st0, "len:", await pg.evaluate("() => history.length"))
        await pg.evaluate("() => { window.__toast = ''; const el=document.getElementById('toast'); new MutationObserver(()=>{ if (el.classList.contains('on')) window.__toast = el.textContent; }).observe(el, {attributes:true, childList:true, characterData:true}); }")
        await pg.evaluate("() => history.back()")
        await pg.wait_for_timeout(600)
        t1 = await pg.evaluate("() => ({ txt: window.__toast, on: document.getElementById('toast').classList.contains('on'), state: history.state })")
        print("after 1st back:", json.dumps(t1, ensure_ascii=False))
        await pg.wait_for_timeout(2400)
        st2 = await pg.evaluate("() => JSON.stringify(history.state)")
        print("after 2s (guard re-armed):", st2)
        # ── 2) 오버레이가 열린 상태에서 뒤로가기 → 오버레이만 닫힌다
        await pg.evaluate("() => openSheet('samsung')")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("() => history.back()")
        await pg.wait_for_timeout(900)
        ov = await pg.evaluate("() => ({ sheet: sheetOpen, nav: state.nav, state: JSON.stringify(history.state) })")
        print("overlay back:", json.dumps(ov, ensure_ascii=False))
        # ── 3) 크로스헤어 Y
        await pg.evaluate("() => openSheet('samsung')")
        await pg.wait_for_timeout(3000)
        box = await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); const r = c.getBoundingClientRect(); return {x:r.x, y:r.y, w:r.width, h:r.height}; }")
        print("canvas box:", box)
        # 위쪽(고가 근처)을 탭 — 종가와 다른 Y
        tx = box["x"] + box["w"] * 0.55
        ty = box["y"] + box["h"] * 0.25
        await pg.mouse.click(tx, ty)
        await pg.wait_for_timeout(500)
        h1 = await pg.evaluate("() => CH.hover ? {idx: CH.hover.idx, y: CH.hover.y} : null")
        print("tap upper:", json.dumps(h1))
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", "_cross_up.png"), clip={"x": box["x"], "y": box["y"], "width": box["w"], "height": box["h"]})
        # 아래쪽 탭
        ty2 = box["y"] + box["h"] * 0.8
        await pg.mouse.click(box["x"] + box["w"] * 0.35, ty2)
        await pg.wait_for_timeout(500)
        h2 = await pg.evaluate("() => CH.hover ? {idx: CH.hover.idx, y: CH.hover.y} : null")
        print("tap lower:", json.dumps(h2))
        await pg.screenshot(path=os.path.join(ROOT, "screenshots", "_cross_down.png"), clip={"x": box["x"], "y": box["y"], "width": box["w"], "height": box["h"]})
        # 드래그로 Y 이동
        await pg.mouse.move(box["x"] + box["w"] * 0.35, box["y"] + box["h"] * 0.8)
        await pg.mouse.down()
        await pg.mouse.move(tx + 30, box["y"] + box["h"] * 0.55, steps=6)
        await pg.mouse.up()
        await pg.wait_for_timeout(400)
        h3 = await pg.evaluate("() => CH.hover ? {idx: CH.hover.idx, y: CH.hover.y} : null")
        print("drag:", json.dumps(h3))
        print("errs:", errs)
        await b.close()
    httpd.shutdown()

asyncio.run(main())

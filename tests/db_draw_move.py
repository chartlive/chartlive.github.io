#!/usr/bin/env python3
"""그리기 선택/이동 디버그 — 포인터 이벤트가 어디서 끊기는지."""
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
    serve(8895)
    R = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://127.0.0.1:8895/", wait_until="load")
        await pg.wait_for_timeout(3500)
        await pg.evaluate("() => { setNav('market'); selectTab('stk'); openSheet('samsung'); }")
        await pg.wait_for_timeout(6000)
        await pg.evaluate("() => { localStorage.removeItem('ml.drawings.1'); CH.drawings = {}; drawLoad(CH.item); }")
        await pg.evaluate("() => { document.getElementById('chartCanvas').scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(600)
        box = await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); const r = c.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        R["box"] = {k: round(v, 1) for k, v in box.items()}
        R["geo"] = await pg.evaluate("() => ({ lo: CH.geo.lo, hi: CH.geo.hi, padT: CH.geo.padT, priceH: CH.geo.priceH, a: CH.geo.a, b: CH.geo.b })")
        # 그리기 도구로 hline 하나
        await pg.evaluate("() => { if (document.getElementById('chartDraw').hidden) document.getElementById('drawBtn').click(); drawToolSet('hline'); }")
        y1 = box["y"] + box["h"] * 0.3
        await pg.mouse.move(box["x"] + box["w"] * 0.5, y1)
        await pg.mouse.down()
        await pg.mouse.move(box["x"] + box["w"] * 0.55, box["y"] + box["h"] * 0.62, steps=6)
        await pg.mouse.up()
        await pg.wait_for_timeout(400)
        R["after_draw"] = await pg.evaluate("() => ({ list: CH.drawList.length, tool: CH.drawTool, sel: CH.drawSel, v: CH.drawList[0] && +CH.drawList[0].v.toFixed(2) })")
        # 도구 끄고 선택
        await pg.evaluate("() => drawToolOff()")
        await pg.wait_for_timeout(200)
        v = await pg.evaluate("() => CH.drawList[0].v")
        yLine = await pg.evaluate("() => { const g = CH.geo, v = CH.drawList[0].v; return g.padT + (1 - (v - g.lo) / (g.hi - g.lo)) * g.priceH; }")
        R["yLine"] = round(yLine, 1)
        R["chart_top"] = box["y"] + yLine
        await pg.mouse.move(box["x"] + box["w"] * 0.4, box["y"] + yLine)
        await pg.mouse.down()
        await pg.wait_for_timeout(150)
        R["after_down"] = await pg.evaluate("() => ({ sel: CH.drawSel, drag: CH.drawDrag && { mode: CH.drawDrag.mode, i: CH.drawDrag.i, v0: +CH.drawDrag.v0.toFixed(2), ptr: CH.drawDrag.ptr }, list: CH.drawList.length, drawing: CH.drawing, tool: CH.drawTool })")
        await pg.mouse.move(box["x"] + box["w"] * 0.4, box["y"] + yLine + 20, steps=4)
        await pg.wait_for_timeout(150)
        R["after_move1"] = await pg.evaluate("() => ({ v: +CH.drawList[0].v.toFixed(2), drag: !!CH.drawDrag, ptrPt: drawPtrPt })")
        await pg.mouse.move(box["x"] + box["w"] * 0.4, box["y"] + yLine + 40, steps=4)
        await pg.wait_for_timeout(150)
        R["after_move2"] = await pg.evaluate("() => ({ v: +CH.drawList[0].v.toFixed(2), drag: !!CH.drawDrag })")
        await pg.mouse.up()
        await pg.wait_for_timeout(300)
        R["after_up"] = await pg.evaluate("() => ({ v: +CH.drawList[0].v.toFixed(2), stored: (JSON.parse(localStorage.getItem('ml.drawings.1')||'{}')['samsung']||[])[0] })")
        # 핸들 끌기: 선택된 hline 핸들(가운데)을 위로
        hx = await pg.evaluate("() => { const h = drawHandles(CH.drawList[0])[0]; return h; }")
        R["handle"] = hx
        await pg.mouse.move(box["x"] + hx["x"], box["y"] + hx["y"])
        await pg.mouse.down()
        await pg.mouse.move(box["x"] + hx["x"], box["y"] + hx["y"] - 30, steps=5)
        await pg.mouse.up()
        await pg.wait_for_timeout(300)
        R["handle_drag"] = await pg.evaluate("() => ({ v: +CH.drawList[0].v.toFixed(2) })")
        R["errs"] = errs[:6]
        await b.close()
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())

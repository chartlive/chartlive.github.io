"""실제 터치 핀치(CDP Input.dispatchTouchEvent 2손가락)로 차트 확대·축소가 되는지 실측"""
import asyncio, json, sys
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://dannyyoon7.github.io/market-live/"

async def touch(cdp, typ, pts):
    await cdp.send("Input.dispatchTouchEvent", {
        "type": typ,
        "touchPoints": [{"x": x, "y": y, "id": i, "radiusX": 6, "radiusY": 6, "force": 1} for i, (x, y) in enumerate(pts)],
    })

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR", has_touch=True, is_mobile=True)
        pg = await ctx.new_page()
        logs = []
        pg.on("console", lambda m: logs.append((m.type, m.text[:160])) if m.type == "error" else None)
        pg.on("pageerror", lambda e: logs.append(("pageerror", str(e)[:160])))
        await pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(5000)
        await pg.evaluate("() => openSheet('btc')")
        await pg.wait_for_timeout(4000)
        await pg.evaluate("() => { const s = document.querySelector('#tfSel'); s.value = '60m'; s.dispatchEvent(new Event('change')); }")
        await pg.wait_for_timeout(3500)
        cdp = await ctx.new_cdp_session(pg)
        box = await pg.locator("#chartCanvas").bounding_box()
        cx, cy = box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5
        v0 = await pg.evaluate("() => ({...CH.view})")
        # 두 손가락: 40px 간격에서 140px 간격으로 벌리기(확대)
        d0, d1, steps = 30, 150, 12
        await touch(cdp, "touchStart", [(cx - d0, cy), (cx + d0, cy)])
        for k in range(1, steps + 1):
            d = d0 + (d1 - d0) * k / steps
            await touch(cdp, "touchMove", [(cx - d, cy), (cx + d, cy)])
            await pg.wait_for_timeout(25)
        await touch(cdp, "touchEnd", [])
        await pg.wait_for_timeout(400)
        v1 = await pg.evaluate("() => ({...CH.view})")
        await pg.screenshot(path="screenshots/_probe_pinch_in.png")
        # 오므리기(축소)
        await touch(cdp, "touchStart", [(cx - 150, cy), (cx + 150, cy)])
        for k in range(1, steps + 1):
            d = 150 - (150 - 40) * k / steps
            await touch(cdp, "touchMove", [(cx - d, cy), (cx + d, cy)])
            await pg.wait_for_timeout(25)
        await touch(cdp, "touchEnd", [])
        await pg.wait_for_timeout(400)
        v2 = await pg.evaluate("() => ({...CH.view})")
        await pg.screenshot(path="screenshots/_probe_pinch_out.png")
        print(json.dumps({"before": v0, "pinchOut(spread=zoomIn)": v1, "pinchIn(close=zoomOut)": v2, "errors": logs}, ensure_ascii=False, indent=1))
        await b.close()

asyncio.run(main())

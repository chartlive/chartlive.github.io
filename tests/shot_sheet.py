import asyncio, sys
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "https://dannyyoon7.github.io/market-live/"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR", has_touch=True)
        pg = await ctx.new_page()
        await pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(4500)
        await pg.evaluate("() => { state.tab='coin'; renderList(); openSheet('btc'); }")
        await pg.wait_for_timeout(4000)
        await pg.evaluate("() => { const q = state.quotes.btc; q.p = q.p * 1.004; paint(); }")
        await pg.wait_for_timeout(80)
        await pg.screenshot(path="screenshots/v4-fixed-sheet-390x844.png")
        print(await pg.evaluate("""() => { const e=document.querySelector('#dPrice .d-px');
          return {cls:e.className, disp:getComputedStyle(e).display, h:e.getBoundingClientRect().height}; }"""))
        await b.close()
asyncio.run(main())

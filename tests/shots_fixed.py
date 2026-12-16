import asyncio, sys
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "https://dannyyoon7.github.io/market-live/"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR", has_touch=True)
        pg = await ctx.new_page()
        await pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(4000)
        # 주식 탭 (스파크라인 있는 행)
        await pg.evaluate("() => { state.tab='stk'; renderList(); }")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path="screenshots/v4-fixed-stk-390x844.png")
        # 선물 탭
        await pg.evaluate("() => { state.tab='fut'; renderList(); }")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path="screenshots/v4-fixed-fut-390x844.png")
        # 검색 결과 목록(.row.plain)
        await pg.evaluate("() => { const b=document.querySelector('#searchBtn'); b && b.click(); }")
        await pg.wait_for_timeout(600)
        try:
            await pg.fill("#searchInput", "삼성")
        except Exception:
            pass
        await pg.wait_for_timeout(2200)
        await pg.screenshot(path="screenshots/v4-fixed-search-390x844.png")
        await b.close()
asyncio.run(main())

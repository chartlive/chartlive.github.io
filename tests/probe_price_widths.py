import asyncio, json, sys
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "https://dannyyoon7.github.io/market-live/"
TABS = ["idx", "fut", "stk", "cmd", "fx", "coin", "bond", "watch"]
JS = r"""
() => Array.from(document.querySelectorAll('#list .row')).map((r) => {
  const px = r.querySelector('.px'), chg = r.querySelector('.chg'), rp = r.querySelector('.r-price');
  if (!px || !chg || !rp) return null;
  return {id: r.dataset.id, txt: px.textContent.trim(), chg: chg.textContent.trim(),
          pxW: Math.round(px.getBoundingClientRect().width * 100) / 100,
          chgW: Math.round(chg.getBoundingClientRect().width * 100) / 100,
          rpW: Math.round(rp.getBoundingClientRect().width * 100) / 100,
          colW: Math.round(r.getBoundingClientRect().width * 100) / 100};
}).filter(Boolean)
"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
        pg = await ctx.new_page()
        await pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(4000)
        out = {}
        for t in TABS:
            await pg.evaluate("(t) => { if (t==='watch' && !state.watch.length) { state.watch=['btc','kospi','samsung','usdkrw']; LS.set(KEY.watch,state.watch);} state.tab=t; renderList(); }", t)
            await pg.wait_for_timeout(700)
            rows = await pg.evaluate(JS)
            out[t] = rows
            print(t, "max px", max([x["pxW"] for x in rows] or [0]), "max chg", max([x["chgW"] for x in rows] or [0]))
            for x in rows:
                if x["pxW"] > 108 or x["chgW"] > 108:
                    print("   wide:", x)
        print(json.dumps(out.get("coin"), ensure_ascii=False, indent=1))
        await b.close()
asyncio.run(main())

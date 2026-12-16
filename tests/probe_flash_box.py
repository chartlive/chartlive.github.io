import asyncio, json, sys
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "https://dannyyoon7.github.io/market-live/"
JS = r"""
() => Array.from(document.querySelectorAll('#list .row')).map((r) => {
  const px = r.querySelector('.px');
  if (!px) return null;
  const rg = document.createRange(); rg.selectNodeContents(px);
  const t = rg.getBoundingClientRect(), e = px.getBoundingClientRect();
  const rp = r.querySelector('.r-price').getBoundingClientRect();
  return {id: r.dataset.id, txt: px.textContent, elemW: Math.round(e.width*10)/10,
          textW: Math.round(t.width*10)/10, textLeft: Math.round(t.left*10)/10,
          elemLeft: Math.round(e.left*10)/10, rpLeft: Math.round(rp.left*10)/10,
          rpW: Math.round(rp.width*10)/10, display: getComputedStyle(px).display,
          align: getComputedStyle(px).textAlign};
}).filter(Boolean)
"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
        pg = await ctx.new_page()
        await pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(3500)
        await pg.evaluate("() => { state.tab='coin'; renderList(); }")
        await pg.wait_for_timeout(600)
        await pg.evaluate("(dir) => { document.querySelectorAll('#list .row').forEach(row => { const q=state.quotes[row.dataset.id]; if(q&&isNum(q.p)) q.p*=1.01; }); paint(); }", 1)
        print(json.dumps(await pg.evaluate(JS), ensure_ascii=False, indent=1))
        await b.close()
asyncio.run(main())

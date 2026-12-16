import asyncio, json, sys
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "https://dannyyoon7.github.io/market-live/"
TAB = sys.argv[2] if len(sys.argv) > 2 else "coin"
JS = r"""
() => {
  const n = (v) => Math.round((Number(v) || 0) * 10) / 10;
  const out = [];
  document.querySelectorAll('#list .row').forEach(function (row) {
    const px = row.querySelector('.px'), chg = row.querySelector('.chg');
    if (!px || !chg) return;
    const a = px.getBoundingClientRect(), b = chg.getBoundingClientRect();
    const rp = row.querySelector('.r-price');
    const rect = rp ? rp.getBoundingClientRect() : row.getBoundingClientRect();
    const rr = row.getBoundingClientRect();
    const sp = row.querySelector('[data-spark]');
    const spr = sp ? sp.getBoundingClientRect() : null;
    out.push({
      id: row.dataset.id,
      cls: String(px.className),
      disp: getComputedStyle(px).display,
      stacked: b.top >= a.bottom - 1,
      inline: b.left >= a.right - 1,
      pxW: n(a.width), pxH: n(a.height),
      rpW: n(rect.width), rpLeft: n(rect.left), rowH: n(rr.height),
      chgLeft: n(b.left), sparkLeft: spr ? n(spr.left) : null
    });
  });
  return out;
}
"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, locale="ko-KR", has_touch=True)
        pg = await ctx.new_page()
        await pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(3000)
        await pg.evaluate("(t) => { state.tab=t; renderList(); }", TAB)
        for _ in range(250):
            s = await pg.evaluate(JS)
            up = [x for x in s if 'fl-up' in x['cls']]
            if up:
                print(json.dumps(up, ensure_ascii=False, indent=1)); break
            await pg.wait_for_timeout(80)
        else:
            print("no fl-up caught")
        await b.close()
asyncio.run(main())

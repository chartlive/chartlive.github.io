"""플래시 중 행 레이아웃 계측(수정 전/후 공용 진단)

사용:
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/probe_flash_layout.py [URL] [탭id]
탭id: idx fut stk cmd fx coin bond watch
결과: 플래시가 걸린 행의 .px / .chg / .r-price 기하를 JSON으로 출력
"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://dannyyoon7.github.io/market-live/"
TAB = sys.argv[2] if len(sys.argv) > 2 else "coin"

JS = """
() => {
  const rows = Array.from(document.querySelectorAll('#list .row'));
  const out = [];
  for (const r of rows) {
    const px = r.querySelector('.px'), chg = r.querySelector('.chg'), rp = r.querySelector('.r-price');
    if (!px || !chg || !rp) continue;
    const a = px.getBoundingClientRect(), b = chg.getBoundingClientRect(), c = rp.getBoundingClientRect(),
          row = r.getBoundingClientRect(), sp = r.querySelector('[data-spark]');
    out.push({
      id: r.dataset.id,
      flash: /fl-(up|down)/.test(px.className),
      pxClass: px.className,
      pxDisplay: getComputedStyle(px).display,
      chgDisplay: getComputedStyle(chg).display,
      rpW: +c.width.toFixed(1), rpH: +c.height.toFixed(1),
      pxW: +a.width.toFixed(1), pxH: +a.height.toFixed(1),
      pxTop: +a.top.toFixed(1), pxBottom: +a.bottom.toFixed(1),
      chgTop: +b.top.toFixed(1), chgLeft: +b.left.toFixed(1),
      rightGap: +(c.right - b.right).toFixed(1),
      stacked: b.top >= a.bottom - 1,
      sparkLeft: sp ? +sp.getBoundingClientRect().left.toFixed(1) : null,
      rowH: +row.height.toFixed(1),
    });
  }
  return out;
}
"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR", has_touch=True)
        pg = await ctx.new_page()
        await pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(3000)
        await pg.evaluate("(t) => { state.tab = t; renderList(); }", TAB)
        # 플래시가 실제로 걸린 순간을 잡는다
        seen = None
        for _ in range(120):
            snap = await pg.evaluate(JS)
            if any(x["flash"] for x in snap):
                seen = snap
                break
            await pg.wait_for_timeout(120)
        print(json.dumps({"url": URL, "tab": TAB, "flashCaught": bool(seen),
                          "rows": seen or await pg.evaluate(JS)}, ensure_ascii=False, indent=1))
        await b.close()

asyncio.run(main())

"""차트 확대/축소 시 봉 너비·Y축 자동 스케일 실측 프로브 (Playwright, 390x844)"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://dannyyoon7.github.io/market-live/"

INSTRUMENT = """
() => {
  window.__draw = { texts: [], rects: [], lines: [] };
  const P = CanvasRenderingContext2D.prototype;
  if (P.__wrapped) return;
  P.__wrapped = true;
  const of = P.fillText;
  P.fillText = function(t, x, y) {
    if (this.canvas && this.canvas.id === 'chartCanvas') window.__draw.texts.push([String(t), x, y]);
    return of.apply(this, arguments);
  };
  const orf = P.fillRect;
  P.fillRect = function(x, y, w, h) {
    if (this.canvas && this.canvas.id === 'chartCanvas') window.__draw.rects.push([x, y, w, h]);
    return orf.apply(this, arguments);
  };
  const ol = P.lineTo;
  P.lineTo = function(x, y) {
    if (this.canvas && this.canvas.id === 'chartCanvas') window.__draw.lines.push([x, y]);
    return ol.apply(this, arguments);
  };
  const oc = P.clearRect;
  P.clearRect = function() {
    if (this.canvas && this.canvas.id === 'chartCanvas') window.__draw = { texts: [], rects: [], lines: [] };
    return oc.apply(this, arguments);
  };
}
"""

MEASURE = """
() => {
  const d = window.__draw;
  // 가격 눈금(오른쪽 라벨): x > plotW 인 fillText
  const geo = CH.geo || {};
  const ticks = d.texts.filter(t => typeof t[1] === 'number' && t[1] > geo.padL + geo.plotW - 1);
  // 캔들 몸통: fillRect 중 plotW 안쪽, 높이 > 0, 폭 >= 1 (거래량 막대는 y > volTop)
  const priceRects = d.rects.filter(r => r[1] < (geo.volTop ?? 1e9));
  const widths = [...new Set(priceRects.map(r => Math.round(r[2])))].sort((a,b)=>a-b);
  const span = CH.view ? CH.view.b - CH.view.a : 0;
  const vi0 = CH.view ? Math.max(0, Math.floor(CH.view.a)) : 0;
  const vi1 = CH.view ? Math.min(CH.candles.length - 1, Math.ceil(CH.view.b)) : 0;
  let lo = Infinity, hi = -Infinity;
  for (let i = vi0; i <= vi1; i++) { const c = CH.candles[i]; if (c.l < lo) lo = c.l; if (c.h > hi) hi = c.h; }
  return {
    view: CH.view ? { a: +CH.view.a.toFixed(2), b: +CH.view.b.toFixed(2), bars: +span.toFixed(1) } : null,
    n: CH.candles.length,
    visibleLo: lo, visibleHi: hi,
    tickLabels: ticks.map(t => t[0]),
    bodyWidths: widths,
    priceBars: priceRects.length,
    geo: { plotW: geo.plotW, priceH: geo.priceH, volH: geo.volH },
  };
}
"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR", has_touch=True)
        pg = await ctx.new_page()
        logs = []
        pg.on("console", lambda m: logs.append((m.type, m.text[:200])) if m.type == "error" else None)
        pg.on("pageerror", lambda e: logs.append(("pageerror", str(e)[:200])))
        await pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(5000)
        await pg.evaluate("() => openSheet('btc')")
        await pg.wait_for_timeout(4000)
        await pg.evaluate(INSTRUMENT)
        # 60분봉 선택
        await pg.evaluate("() => { const s = document.querySelector('#tfSel'); s.value = '60m'; s.dispatchEvent(new Event('change')); }")
        await pg.wait_for_timeout(3500)
        await pg.evaluate("() => drawChart()")
        await pg.wait_for_timeout(300)
        out = {"steps": []}
        out["steps"].append({"label": "default", **(await pg.evaluate(MEASURE))})
        # 휠 줌 인 (확대)
        box = await pg.locator("#chartCanvas").bounding_box()
        cx, cy = box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5
        await pg.mouse.move(cx, cy)
        for _ in range(14):
            await pg.mouse.wheel(0, -120); await pg.wait_for_timeout(30)
        await pg.wait_for_timeout(400)
        out["steps"].append({"label": "zoomed-in", **(await pg.evaluate(MEASURE))})
        await pg.screenshot(path="screenshots/_probe_zoomed.png")
        # 좌우 팬
        await pg.mouse.move(cx, cy); await pg.mouse.down()
        await pg.mouse.move(box["x"] + box["width"] * 0.9, cy, steps=10); await pg.mouse.up()
        await pg.wait_for_timeout(400)
        out["steps"].append({"label": "panned", **(await pg.evaluate(MEASURE))})
        # 리셋 후 최대 축소
        await pg.evaluate("() => resetView()"); await pg.wait_for_timeout(300)
        await pg.mouse.move(cx, cy)
        for _ in range(25):
            await pg.mouse.wheel(0, 120); await pg.wait_for_timeout(20)
        await pg.wait_for_timeout(400)
        out["steps"].append({"label": "zoomed-out-max", **(await pg.evaluate(MEASURE))})
        out["errors"] = logs
        print(json.dumps(out, ensure_ascii=False, indent=1))
        await b.close()

asyncio.run(main())

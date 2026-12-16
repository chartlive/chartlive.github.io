"""v4.1.1 차트 확대·축소 봉 너비 / Y축 자동 스케일 라이브 검증 (Playwright, 390x844)

사용:
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v411.py [URL]
  SHOT_DIR=screenshots  스크린샷 저장 폴더
"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://dannyyoon7.github.io/market-live/"
SHOT_DIR = os.environ.get("SHOT_DIR", "screenshots")
os.makedirs(SHOT_DIR, exist_ok=True)

INSTRUMENT = """
() => {
  window.__draw = { texts: [], rects: [] };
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
  const oc = P.clearRect;
  P.clearRect = function() {
    if (this.canvas && this.canvas.id === 'chartCanvas') window.__draw = { texts: [], rects: [] };
    return oc.apply(this, arguments);
  };
}
"""

MEASURE = """
() => {
  const d = window.__draw, geo = CH.geo || {};
  const num = (s) => Number(String(s).replace(/[^0-9.\\-]/g, ''));
  // 가격 눈금: 오른쪽 라벨 칸(x>plotW) + 세로로 가격 영역 안(y<=padT+priceH+2)
  const ticks = d.texts
    .filter(t => t[1] > geo.padL + geo.plotW - 1 && t[2] <= geo.padT + geo.priceH + 2 && /[0-9]/.test(t[0]))
    .map(t => num(t[0])).filter(v => isFinite(v) && v > 0).sort((a, b) => a - b);
  const pRects = d.rects.filter(r => r[1] < (geo.volTop ?? 1e9));
  const vRects = d.rects.filter(r => r[1] >= (geo.volTop ?? 1e9) - 0.5);
  const widths = [...new Set(pRects.map(r => Math.round(r[2])))].sort((a, b) => a - b);
  const vw = [...new Set(vRects.map(r => Math.round(r[2])))].sort((a, b) => a - b);
  const bars = CH.view ? CH.view.b - CH.view.a : 0;
  const vi0 = CH.view ? Math.max(0, Math.floor(CH.view.a)) : 0;
  const vi1 = CH.view ? Math.min(CH.candles.length - 1, Math.ceil(CH.view.b)) : 0;
  let lo = Infinity, hi = -Infinity;
  for (let i = vi0; i <= vi1; i++) { const c = CH.candles[i]; if (c.l < lo) lo = c.l; if (c.h > hi) hi = c.h; }
  return {
    view: CH.view ? { a: +CH.view.a.toFixed(2), b: +CH.view.b.toFixed(2), bars: +bars.toFixed(1) } : null,
    n: CH.candles.length,
    visLo: lo, visHi: hi,
    tickMin: ticks.length ? ticks[0] : null,
    tickMax: ticks.length ? ticks[ticks.length - 1] : null,
    ticks: ticks,
    bodyW: widths, candleCount: pRects.length,
    volW: vw, volCount: vRects.length,
    volMaxH: vRects.reduce((m, r) => Math.max(m, r[3]), 0), volH: geo.volH || 0,
    plotW: geo.plotW, priceH: geo.priceH,
    yPadPct: (ticks.length && lo < Infinity) ? +(Math.min((lo - ticks[0]) / (hi - lo), (ticks[ticks.length - 1] - hi) / (hi - lo)) * 100).toFixed(1) : null,
    type: effectiveType(),
  };
}
"""

async def clear_hover(pg):
    await pg.evaluate("() => { const cv = document.querySelector('#chartCanvas'); cv.dispatchEvent(new PointerEvent('pointerleave', { pointerType: 'mouse', bubbles: false })); }")
    await pg.wait_for_timeout(180)

async def measure(pg):
    await pg.evaluate("() => drawChart()")
    await pg.wait_for_timeout(80)
    return await pg.evaluate(MEASURE)

async def touch(cdp, typ, pts):
    await cdp.send("Input.dispatchTouchEvent", {
        "type": typ,
        "touchPoints": [{"x": x, "y": y, "id": i, "radiusX": 6, "radiusY": 6, "force": 1} for i, (x, y) in enumerate(pts)],
    })

async def pinch(pg, cdp, cx, cy, d0, d1, steps=12):
    await touch(cdp, "touchStart", [(cx - d0, cy), (cx + d0, cy)])
    for k in range(1, steps + 1):
        d = d0 + (d1 - d0) * k / steps
        await touch(cdp, "touchMove", [(cx - d, cy), (cx + d, cy)])
        await pg.wait_for_timeout(22)
    await touch(cdp, "touchEnd", [])
    await pg.wait_for_timeout(350)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR", has_touch=True, is_mobile=True)
        pg = await ctx.new_page()
        logs, bad = [], []
        pg.on("console", lambda m: logs.append((m.type, m.text[:180])) if m.type == "error" else None)
        pg.on("pageerror", lambda e: logs.append(("pageerror", str(e)[:180])))
        pg.on("response", lambda r: bad.append((r.status, r.url.split("?")[0][:110])) if r.status >= 400 else None)
        await pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(4500)
        out = {"url": URL, "ver": await pg.evaluate("() => document.querySelector('#verLine')?.textContent"),
               "script": await pg.evaluate("() => [...document.scripts].map(s => s.src).filter(s => s.includes('app.js'))[0]")}
        await pg.evaluate("() => openSheet('btc')")
        await pg.wait_for_timeout(4000)
        await pg.evaluate(INSTRUMENT)
        cdp = await ctx.new_cdp_session(pg)
        box = await pg.locator("#chartCanvas").bounding_box()
        cx, cy = box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5
        res = {}

        for tf, label in (("60m", "min60"), ("D", "daily")):
            r = {}
            if tf == "60m":
                await pg.evaluate("() => { const s = document.querySelector('#tfSel'); s.value = '60m'; s.dispatchEvent(new Event('change')); }")
            else:
                await pg.evaluate("() => { const s = document.querySelector('#tfSel'); s.value = ''; s.dispatchEvent(new Event('change')); }")
                await pg.evaluate("() => setRange('D')")
            await pg.wait_for_timeout(4000)
            await clear_hover(pg)
            r["1_default"] = await measure(pg)

            # 핀치 확대(터치 두 손가락 벌리기) — 60분봉에서 실사용 경로 확인
            await pinch(pg, cdp, cx, cy, 28, 150)
            await clear_hover(pg)
            r["2_pinch_zoom_in"] = await measure(pg)

            # 휠 확대 추가 → 15~20봉 구간
            await pg.mouse.move(cx, cy)
            for _ in range(8):
                await pg.mouse.wheel(0, -120); await pg.wait_for_timeout(20)
            await clear_hover(pg)
            r["3_wheel_zoom_in"] = await measure(pg)
            if tf == "60m":
                await pg.screenshot(path=f"{SHOT_DIR}/v411-zoomed-390x844.png")
                # 거래량 패널도 확대 상태에서 보이는 구간 기준으로 스케일되는지
                await pg.click('#chartInd [data-ind="vol"]'); await pg.wait_for_timeout(300)
                r["3b_zoom_vol"] = await measure(pg)
                await pg.screenshot(path=f"{SHOT_DIR}/v411-zoomed-vol-390x844.png")
                await pg.click('#chartInd [data-ind="vol"]'); await pg.wait_for_timeout(250)

            # 좌우 팬 → 다른 가격대 구간으로 두 번 이동
            for k in range(2):
                await pg.mouse.move(cx, cy); await pg.mouse.down()
                await pg.mouse.move(box["x"] + box["width"] * 0.92, cy, steps=10); await pg.mouse.up()
                await pg.wait_for_timeout(300)
                await clear_hover(pg)
                r[f"4_pan_{k+1}"] = await measure(pg)
            if tf == "60m":
                await pg.screenshot(path=f"{SHOT_DIR}/v411-panned-390x844.png")

            # ↺ 리셋
            await pg.click("#chartReset"); await pg.wait_for_timeout(300)
            await clear_hover(pg)
            r["5_reset"] = await measure(pg)

            # 최대로 축소(핀치 오므리기 반복)
            for _ in range(3):
                await pinch(pg, cdp, cx, cy, 150, 35, steps=8)
            await clear_hover(pg)
            r["6_zoom_out_max"] = await measure(pg)
            if tf == "daily":
                await pg.screenshot(path=f"{SHOT_DIR}/v411-daily-out-390x844.png")

            # 일봉 기본 화면 스크린샷
            if tf == "daily":
                pass
            res[label] = r
        out["res"] = res
        out["consoleErrors"] = logs
        out["http4xx"] = bad
        print("JSON_OUT=" + json.dumps(out, ensure_ascii=False))
        await b.close()

asyncio.run(main())

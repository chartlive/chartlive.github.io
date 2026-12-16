"""v4 차트·실시간 검증 스크립트 (Playwright)
사용:
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4.py https://dannyyoon7.github.io/market-live/
옵션 환경변수:
  SHOT_DIR=screenshots  스크린샷 저장 폴더
  MOCK_JINA=1           r.jina.ai가 막힌 테스트 환경에서만: 같은 업스트림 본문으로 대체(프록시 정상 상황 재현)
"""
import asyncio, json, os, sys, urllib.parse, urllib.request, collections
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://dannyyoon7.github.io/market-live/"
SHOT_DIR = os.environ.get("SHOT_DIR", "screenshots")
MOCK_JINA = os.environ.get("MOCK_JINA") == "1"
os.makedirs(SHOT_DIR, exist_ok=True)

_cache = {}
async def jina_mock(route):
    url = route.request.url
    target = urllib.parse.unquote(url.split("r.jina.ai/", 1)[1]) if "r.jina.ai/" in url else url
    if target in _cache:
        await route.fulfill(status=200, content_type="text/plain; charset=utf-8", body=_cache[target]); return
    try:
        req = urllib.request.Request(target, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
            "Referer": "https://m.stock.naver.com/"})
        body = await asyncio.to_thread(lambda: urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace"))
        _cache[target] = body
        await route.fulfill(status=200, content_type="text/plain; charset=utf-8", body=body)
    except Exception as e:
        await route.fulfill(status=502, content_type="text/plain", body=str(e))

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR", has_touch=True)
        pg = await ctx.new_page()
        logs, bad, ws = [], [], []
        pg.on("console", lambda m: logs.append((m.type, m.text[:160])) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: logs.append(("pageerror", str(e)[:200])))
        pg.on("response", lambda r: bad.append((r.status, r.url.split("?")[0][:100])) if r.status >= 400 else None)
        pg.on("websocket", lambda w: ws.append(w.url))
        if MOCK_JINA:
            await pg.route("**/r.jina.ai/**", jina_mock)
        await pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        if os.environ.get("WARM") == "1":
            # 공용 IP 테스트 환경에서 첫 방문에 업비트가 429를 주면 그 사실을 localStorage에 기억해
            # 다음 방문부터 빗썸 경로로 바로 우회한다 — 재방문(정상 상태)을 깨끗하게 측정
            await pg.wait_for_timeout(4000)
            logs.clear(); bad.clear(); ws.clear()
            await pg.reload(wait_until="domcontentloaded")
        await pg.wait_for_timeout(4500)
        await pg.screenshot(path=f"{SHOT_DIR}/v4-main-390x844.png")
        out = {"url": URL, "ver": await pg.evaluate("() => document.querySelector('#verLine')?.textContent"),
               "ws": ws,
               "wsState": await pg.evaluate("() => ({venue: upWS.venue, state: upWS.state, healthy: wsHealthy(), coinSrc: state.quotes.btc?.src})")}
        # 비트코인 상세 — 봉차트
        await pg.evaluate("() => openSheet('btc')")
        await pg.wait_for_timeout(4500)
        out["candle"] = await pg.evaluate("""() => ({src: CH.src, n: CH.candles.length, type: effectiveType(), mode: CH.bucketMode,
            last: CH.candles[CH.candles.length-1], legend: document.querySelector('#chartLegend').innerText.replace(/\\n/g,' '),
            ws: upWS.state, p: state.quotes.btc?.p, srcQ: state.quotes.btc?.src})""")
        await pg.screenshot(path=f"{SHOT_DIR}/v4-candle-390x844.png")
        live1 = await pg.evaluate("() => ({p: state.quotes.btc?.p, lc: CH.candles[CH.candles.length-1].c, lh: CH.candles[CH.candles.length-1].h, ll: CH.candles[CH.candles.length-1].l})")
        await pg.wait_for_timeout(7000)
        live2 = await pg.evaluate("() => ({p: state.quotes.btc?.p, lc: CH.candles[CH.candles.length-1].c, lh: CH.candles[CH.candles.length-1].h, ll: CH.candles[CH.candles.length-1].l})")
        out["live"] = {"before": live1, "after": live2,
                       "moved": live1["p"] != live2["p"] and live2["lc"] == live2["p"]}
        # 선차트 전환
        await pg.click('#chartType [data-ct="line"]'); await pg.wait_for_timeout(500)
        out["line"] = await pg.evaluate("() => ({type: effectiveType(), legend: document.querySelector('#chartLegend').innerText.replace(/\\n/g,' ')})")
        await pg.screenshot(path=f"{SHOT_DIR}/v4-line-390x844.png")
        await pg.click('#chartType [data-ct="candle"]'); await pg.wait_for_timeout(300)
        # 크로스헤어·줌·팬
        box = await pg.locator('#chartCanvas').bounding_box()
        await pg.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5); await pg.wait_for_timeout(250)
        out["hover"] = await pg.evaluate("() => ({idx: CH.hover?.idx, ds: Object.assign({}, document.querySelector('#chartLegend').dataset)})")
        v0 = await pg.evaluate("() => CH.view")
        await pg.mouse.wheel(0, -400); await pg.wait_for_timeout(300)
        v1 = await pg.evaluate("() => CH.view")
        await pg.mouse.down(); await pg.mouse.move(box["x"] + box["width"] * 0.8, box["y"] + box["height"] * 0.5, steps=8); await pg.mouse.up(); await pg.wait_for_timeout(200)
        v2 = await pg.evaluate("() => CH.view")
        await pg.click('#chartReset'); await pg.wait_for_timeout(200)
        v3 = await pg.evaluate("() => CH.view")
        out["view"] = {"initial": v0, "zoomed": v1, "panned": v2, "reset": v3}
        await pg.evaluate("() => closeSheet()"); await pg.wait_for_timeout(500)
        # CNBC 2초 폴링: 나스닥100 선물 상세
        await pg.evaluate("() => openSheet('nqf')"); await pg.wait_for_timeout(4500)
        f1 = await pg.evaluate("() => ({src: CH.src, p: state.quotes.nqf?.p, last: CH.candles[CH.candles.length-1]})")
        await pg.wait_for_timeout(7000)
        f2 = await pg.evaluate("() => ({p: state.quotes.nqf?.p, last: CH.candles[CH.candles.length-1], view: CH.view})")
        out["cnbc"] = {"before": f1, "after": f2}
        out["errs"] = await pg.evaluate("() => window.__errs")
        out["netFails"] = await pg.evaluate("() => window.__netFails")
        out["bad"] = [list(x) for x in collections.Counter(bad).most_common(10)]
        out["console"] = logs[:10]
        print(json.dumps(out, ensure_ascii=False, indent=1))
        await b.close()
asyncio.run(main())

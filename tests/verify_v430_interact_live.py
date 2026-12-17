import asyncio, json, time
from playwright.async_api import async_playwright

BASE = "https://dannyyoon7.github.io/market-live/"

async def touch(cdp, x, y, t="touchMove"):
    await cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [] if t == "touchEnd" else [{"x": x, "y": y}]})

async def main():
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True,
                                  user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        cdp = await ctx.new_cdp_session(pg)
        await pg.goto(f"{BASE}?lang=en&r={int(time.time())}", wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=25000)
        await pg.wait_for_timeout(1200)

        # ── 스와이프 3케이스
        async def sw(x0, x1, steps=6):
            await touch(cdp, x0, 500, "touchStart")
            for i in range(1, steps + 1):
                await touch(cdp, x0 + (x1 - x0) * i / steps, 500)
                await pg.wait_for_timeout(20)
            mid = await pg.evaluate("() => ({tab: __ml.tab, t: document.querySelector('#view-market').style.transform})")
            await touch(cdp, x1, 500, "touchEnd")
            await pg.wait_for_timeout(450)
            after = await pg.evaluate("() => ({tab: __ml.tab, t: document.querySelector('#view-market').style.transform, tr: document.querySelector('#view-market').style.transition})")
            return mid, after
        await pg.evaluate("() => selectTab('idx')"); await pg.wait_for_timeout(150)
        m1, a1 = await sw(340, 230)
        await pg.evaluate("() => selectTab('idx')"); await pg.wait_for_timeout(200)
        m2, a2 = await sw(200, 170, 3)
        await pg.evaluate("() => selectTab('watch')"); await pg.wait_for_timeout(250)
        m3, a3 = await sw(140, 260, 5)
        out["swipe"] = {"follow": m1, "over": a1, "small": [m2, a2], "edge": [m3, a3]}

        # ── 차트(CNBC 직결 종목) 십자가 + 캐시
        await pg.evaluate("() => selectTab('idx')"); await pg.wait_for_timeout(200)
        await pg.evaluate("() => document.querySelector('#list .row[data-id=\"spx\"]').click()")
        await pg.wait_for_function("() => { const s = document.querySelector('#chartSrc'); return s && /CNBC/.test(s.textContent); }", timeout=25000)
        await pg.wait_for_timeout(700)
        out["chartSrc"] = await pg.evaluate("() => document.querySelector('#chartSrc').textContent")
        box = await pg.evaluate("() => { const r = document.querySelector('#chartCanvas').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        cx, cy = box["x"] + box["w"] * 0.55, box["y"] + box["h"] * 0.45
        await pg.mouse.click(cx, cy); await pg.wait_for_timeout(350)
        out["cross_tap"] = await pg.evaluate("() => ({pin: __CH.pinIdx, tip: !document.querySelector('#chartTip').hidden, txt: document.querySelector('#chartTip').innerText.replace(/\\s+/g,' ').slice(0,90)})")
        await pg.screenshot(path="screenshots/v430-crosshair-390x844.png")
        await pg.mouse.click(box["x"] + box["w"] * 0.3, cy); await pg.wait_for_timeout(90)
        out["cross_move_mid"] = await pg.evaluate("() => ({pin: __CH.pinIdx, txt: document.querySelector('#chartTip').innerText.replace(/\\s+/g,' ').slice(0,40)})")
        await pg.wait_for_timeout(300)
        out["cross_move_end"] = await pg.evaluate("() => ({pin: __CH.pinIdx, txt: document.querySelector('#chartTip').innerText.replace(/\\s+/g,' ').slice(0,60)})")
        await pg.mouse.click(box["x"] + box["w"] * 0.3, cy); await pg.wait_for_timeout(300)
        out["cross_off"] = await pg.evaluate("() => ({pinned: __CH.pinned, tip: !document.querySelector('#chartTip').hidden})")
        # 팬 1:1
        await pg.evaluate("() => { __CH.view = {a:100,b:160}; __CH.follow=false; drawChart(); }")
        v0 = await pg.evaluate("() => [__CH.view.a, __CH.view.b]")
        await pg.mouse.move(box["x"] + box["w"] * 0.65, cy); await pg.mouse.down()
        for i in range(1, 7):
            await pg.mouse.move(box["x"] + box["w"] * 0.65 - 10 * i, cy); await pg.wait_for_timeout(20)
        v1 = await pg.evaluate("() => [__CH.view.a, __CH.view.b]")
        await pg.mouse.up(); await pg.wait_for_timeout(150)
        out["pan"] = {"before": v0, "after": v1}
        # 전체화면 2모드 십자가
        for btn, name in [("#chartPort", "port"), ("#chartLand", "land")]:
            await pg.click(btn); await pg.wait_for_timeout(900)
            bb = await pg.evaluate("() => { const r = document.querySelector('#chartCanvas').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
            await pg.mouse.click(bb["x"] + bb["w"] * 0.5, bb["y"] + bb["h"] * 0.5); await pg.wait_for_timeout(320)
            out[name] = await pg.evaluate("() => ({pin: __CH.pinIdx, tip: !document.querySelector('#chartTip').hidden, txt: document.querySelector('#chartTip').innerText.replace(/\\s+/g,' ').slice(0,50)})")
            await pg.screenshot(path=f"screenshots/v430-crosshair-{name}-390x844.png")
            await pg.evaluate("() => exitLandscape()"); await pg.wait_for_timeout(650)
        # 캐시 재열기 속도
        await pg.evaluate("() => document.querySelector('#sheetClose').click()"); await pg.wait_for_timeout(600)
        t0 = time.time()
        await pg.evaluate("() => document.querySelector('#list .row[data-id=\"spx\"]').click()")
        await pg.wait_for_function("() => { const s = document.querySelector('#chartSrc'); return s && /CNBC/.test(s.textContent); }", timeout=5000)
        out["cache_reopen_ms"] = round((time.time() - t0) * 1000)
        out["cache_size"] = await pg.evaluate("() => __CH.cache.size")
        # LRU 상한(코드 직접 검증): 40개를 넣어도 25개 유지
        out["lru"] = await pg.evaluate("""() => {
          __CH.cache.clear();
          for (let i = 0; i < 40; i++) cachePut('k' + i, { candles: [1, 2] }, 45000);
          return { size: __CH.cache.size, hasNewest: __CH.cache.has('k39'), hasOldest: __CH.cache.has('k0') };
        }""")
        out["errs"] = errs[:5]
        await ctx.close()

        # ── 3.8초 타임아웃 폴백: CNBC 를 영구 대기시켜 '응답 지연'으로 넘어가는 시간 측정
        ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        pg2 = await ctx2.new_page()
        await pg2.goto(f"{BASE}?lang=en&r={int(time.time())}", wait_until="load")
        await pg2.wait_for_function("() => !!document.querySelector('#list .row')", timeout=25000)
        await pg2.wait_for_timeout(800)
        await pg2.evaluate("() => { window.cnbcRawBars = () => new Promise(() => {}); }")
        t0 = time.time()
        await pg2.evaluate("() => document.querySelector('#list .row[data-id=\"spx\"]').click()")
        try:
            await pg2.wait_for_function("() => (__ml.lastChartErr || '').includes('응답 지연')", timeout=9000)
            out["fallback"] = {"elapsed_s": round(time.time() - t0, 2), "err": await pg2.evaluate("() => __ml.lastChartErr")}
        except Exception as e:
            out["fallback"] = {"elapsed_s": round(time.time() - t0, 2), "err": await pg2.evaluate("() => __ml.lastChartErr"), "timeout": True}
        await ctx2.close()
        await b.close()
    json.dump(out, open("/workspace/.scratch/live_interact.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

asyncio.run(main())

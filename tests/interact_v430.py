import asyncio, json
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8877/"

READ = """
() => {
  const vm = document.querySelector('#view-market');
  const tip = document.querySelector('#chartTip');
  const cs = getComputedStyle(vm);
  return {
    tab: (window.__ml && __ml.tab) || null,
    inline: vm.style.transform || '',
    computed: cs.transform,
    trans: vm.style.transition || '',
    tipHidden: !tip || tip.hidden,
    tip: tip ? tip.innerText.replace(/\\s+/g, ' ').trim().slice(0, 90) : '',
    chartSrc: (document.querySelector('#chartSrc') || {}).textContent || '',
    msg: (document.querySelector('#chartMsg') || {}).hidden ? '' : ((document.querySelector('#chartMsg') || {}).textContent || '').trim(),
  };
}
"""

async def touch(cdp, x, y, t="touchMove"):
    await cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [] if t == "touchEnd" else [{"x": x, "y": y}]})

async def swipe(pg, cdp, x0, y0, x1, steps=6, hold=0.02):
    await touch(cdp, x0, y0, "touchStart")
    for i in range(1, steps + 1):
        await touch(cdp, x0 + (x1 - x0) * i / steps, y0)
        await pg.wait_for_timeout(int(hold * 1000))
    return await pg.evaluate(READ)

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
        await pg.goto(f"{BASE}?lang=en", wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=15000)
        await pg.wait_for_timeout(800)

        # ── 스와이프: 추종 / 임계 미만 복귀 / 임계 초과 전환 / 러버밴드
        sw = {}
        await pg.evaluate("() => selectTab('idx')")
        await pg.wait_for_timeout(150)
        mid = await swipe(pg, cdp, 340, 500, 230, steps=6)
        await touch(cdp, 230, 500, "touchEnd")
        await pg.wait_for_timeout(420)
        sw["follow"] = mid
        sw["after_over"] = await pg.evaluate(READ)

        await pg.evaluate("() => selectTab('idx')")
        await pg.wait_for_timeout(200)
        mid2 = await swipe(pg, cdp, 200, 500, 165, steps=3)
        await touch(cdp, 165, 500, "touchEnd")
        await pg.wait_for_timeout(420)
        sw["small_move"] = mid2
        sw["after_small"] = await pg.evaluate(READ)

        await pg.evaluate("() => selectTab('watch')")
        await pg.wait_for_timeout(250)
        mid3 = await swipe(pg, cdp, 140, 500, 260, steps=5)
        await touch(cdp, 260, 500, "touchEnd")
        await pg.wait_for_timeout(420)
        sw["edge_move"] = mid3
        sw["after_edge"] = await pg.evaluate(READ)
        out["swipe"] = sw

        # ── 십자가: 탭 고정 → 다른 봉 이동 → 재탭 해제 (일반/세로/가로)
        await pg.evaluate("() => selectTab('idx')")
        await pg.wait_for_timeout(150)
        await pg.evaluate("() => { const r = document.querySelector('#list .row[data-id=\"spx\"]') || document.querySelector('#list .row'); r.click(); }")
        await pg.wait_for_function("() => { const s = document.querySelector('#chartSrc'); return s && !/Loading|불러오는/.test(s.textContent); }", timeout=30000)
        await pg.wait_for_timeout(1200)
        out["chart"] = await pg.evaluate(READ)
        box = await pg.evaluate("() => { const r = document.querySelector('#chartCanvas').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        cx, cy = box["x"] + box["w"] * 0.55, box["y"] + box["h"] * 0.45
        out["tap1_before"] = await pg.evaluate(READ)
        await pg.mouse.click(cx, cy)
        await pg.wait_for_timeout(320)
        out["tap1"] = await pg.evaluate(READ)
        await pg.screenshot(path="screenshots/v430-crosshair-390x844.png")
        await pg.mouse.click(box["x"] + box["w"] * 0.3, cy)
        await pg.wait_for_timeout(320)
        out["tap2"] = await pg.evaluate(READ)
        # 같은 자리 다시 탭 → 해제
        await pg.mouse.click(box["x"] + box["w"] * 0.3, cy)
        await pg.wait_for_timeout(260)
        out["tap3_off"] = await pg.evaluate(READ)

        # 십자가 꺼진 상태의 1:1 팬(드래그)
        v0 = await pg.evaluate("() => ({a: __CH.view.a, b: __CH.view.b})")
        await pg.mouse.move(box["x"] + box["w"] * 0.6, cy)
        await pg.mouse.down()
        for i in range(1, 7):
            await pg.mouse.move(box["x"] + box["w"] * 0.6 - 10 * i, cy)
            await pg.wait_for_timeout(25)
        v1 = await pg.evaluate("() => ({a: __CH.view.a, b: __CH.view.b})")
        await pg.mouse.up()
        await pg.wait_for_timeout(250)
        out["pan"] = {"before": v0, "after": v1, "tip": await pg.evaluate("() => !document.querySelector('#chartTip').hidden")}

        # 십자가 켠 채 드래그 → 봉 따라 이동(팬 아님)
        await pg.mouse.click(cx, cy)
        await pg.wait_for_timeout(260)
        await pg.mouse.move(cx, cy)
        await pg.mouse.down()
        for i in range(1, 7):
            await pg.mouse.move(cx - 8 * i, cy)
            await pg.wait_for_timeout(30)
        drag_mid = await pg.evaluate(READ)
        await pg.mouse.up()
        await pg.wait_for_timeout(300)
        out["cross_drag"] = {"mid": drag_mid, "after": await pg.evaluate(READ)}

        # 세로 전체화면
        await pg.click("#chartPort")
        await pg.wait_for_timeout(900)
        box2 = await pg.evaluate("() => { const r = document.querySelector('#chartCanvas').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        await pg.mouse.click(box2["x"] + box2["w"] * 0.5, box2["y"] + box2["h"] * 0.4)
        await pg.wait_for_timeout(350)
        out["port"] = await pg.evaluate(READ)
        await pg.screenshot(path="screenshots/v430-crosshair-portrait-390x844.png")
        await pg.click("#portClose")
        await pg.wait_for_timeout(700)

        # 가로 회전 전체화면
        await pg.click("#chartLand")
        await pg.wait_for_timeout(1000)
        box3 = await pg.evaluate("() => { const r = document.querySelector('#chartCanvas').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        await pg.mouse.click(box3["x"] + box3["w"] * 0.5, box3["y"] + box3["h"] * 0.5)
        await pg.wait_for_timeout(350)
        out["land"] = await pg.evaluate(READ)
        await pg.screenshot(path="screenshots/v430-crosshair-landscape-390x844.png")
        await pg.click("#landClose")
        await pg.wait_for_timeout(600)

        # 시트 닫고 언어 전환: 헤더 버튼 → 같은 화면 유지한 채 ja 로
        await pg.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }")
        await pg.wait_for_timeout(600)
        await pg.click("#langBtn")
        await pg.wait_for_timeout(200)
        out["menu"] = await pg.evaluate("() => ({hidden: document.querySelector('#langMenu').hidden, items: [...document.querySelectorAll('#langMenu [data-lang]')].map(b=>b.textContent)})")
        await pg.click("#langMenu [data-lang='ja']")
        await pg.wait_for_load_state("load")
        await pg.wait_for_timeout(1500)
        out["switch"] = await pg.evaluate("() => ({url: location.search, lang: ML.lang(), title: document.title, htmlLang: document.documentElement.lang, label: document.querySelector('#langBtnLabel').textContent})")
        await pg.screenshot(path="screenshots/v430-switch-ja-390x844.png")

        out["errors"] = errs[:8]
        json.dump(out, open("/workspace/.scratch/interact.json", "w"), ensure_ascii=False, indent=1)
        await b.close()
    json.dump(out, open("/workspace/.scratch/interact.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1)[:4000])

asyncio.run(main())

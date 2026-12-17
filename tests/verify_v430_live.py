import asyncio, json, time
from playwright.async_api import async_playwright

BASE = "https://dannyyoon7.github.io/market-live/"
SKIP_SEL = "[data-i18n-skip], script, style, textarea, canvas, .n-title, .n-desc"

HANGUL = """
(skipSel) => {
  const out = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
  let n;
  while ((n = walker.nextNode())) {
    const t = (n.nodeValue || '').trim();
    if (!t || !/[\\uAC00-\\uD7A3]/.test(t)) continue;
    const p = n.parentElement;
    if (!p || p.closest(skipSel)) continue;
    out.push({ tag: p.tagName, cls: String(p.className).slice(0, 30), text: t.slice(0, 60) });
  }
  for (const el of document.querySelectorAll('[aria-label],[title],[placeholder],[alt]')) {
    if (el.closest(skipSel)) continue;
    for (const a of ['aria-label', 'title', 'placeholder', 'alt']) {
      const v = el.getAttribute(a);
      if (v && /[\\uAC00-\\uD7A3]/.test(v)) out.push({ tag: el.tagName, attr: a, text: v.slice(0, 60) });
    }
  }
  return out;
}
"""

OVERFLOW = """
() => {
  const vw = window.innerWidth, bad = [];
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0) continue;
    if (r.right > vw + 0.6 || r.left < -0.6) {
      let p = el.parentElement, scrollable = false;
      while (p && p !== document.body) {
        const pcs = getComputedStyle(p);
        if (pcs.overflowX === 'auto' || pcs.overflowX === 'scroll') { scrollable = true; break; }
        p = p.parentElement;
      }
      if (scrollable) continue;
      bad.push({ tag: el.tagName, cls: String(el.className).slice(0, 30), id: el.id, right: Math.round(r.right) });
    }
  }
  return { vw, docW: document.documentElement.scrollWidth, bad: bad.slice(0, 10) };
}
"""

async def touch(cdp, x, y, t="touchMove"):
    await cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [] if t == "touchEnd" else [{"x": x, "y": y}]})

async def swipe(pg, cdp, x0, y0, x1, steps=6):
    await touch(cdp, x0, y0, "touchStart")
    for i in range(1, steps + 1):
        await touch(cdp, x0 + (x1 - x0) * i / steps, y0)
        await pg.wait_for_timeout(20)
    mid = await pg.evaluate("() => ({tab: __ml.tab, t: document.querySelector('#view-market').style.transform || ''})")
    await touch(cdp, x1, y0, "touchEnd")
    await pg.wait_for_timeout(450)
    after = await pg.evaluate("() => ({tab: __ml.tab, t: document.querySelector('#view-market').style.transform || '', tr: document.querySelector('#view-market').style.transition || ''})")
    return mid, after

async def lang_sweep(b, lang):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True,
                              user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
    pg = await ctx.new_page()
    errs, cons = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: cons.append(m.text[:120]) if m.type == "error" else None)
    await pg.goto(f"{BASE}?lang={lang}&v=430", wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=20000)
    await pg.wait_for_timeout(1500)
    r = {"lang": lang, "title": await pg.title(), "htmlLang": await pg.evaluate("document.documentElement.lang")}
    tabs = {}
    for tab in ["idx", "fut", "stk", "cmd", "fx", "coin", "bond"]:
        await pg.evaluate("t => selectTab(t)", tab)
        await pg.wait_for_timeout(160)
        tabs[tab] = {"ov": await pg.evaluate(OVERFLOW), "ko": await pg.evaluate(HANGUL, SKIP_SEL)}
    r["tabs"] = tabs
    await pg.evaluate("() => selectTab('idx')")
    await pg.wait_for_timeout(200)
    await pg.screenshot(path=f"screenshots/v430-{lang}-390x844.png")
    # 상세 시트 (지수 1번)
    await pg.evaluate("() => document.querySelector('#list .row').click()")
    await pg.wait_for_timeout(1200)
    r["sheet"] = {"ov": await pg.evaluate(OVERFLOW), "ko": await pg.evaluate(HANGUL, SKIP_SEL),
                  "name": await pg.evaluate("() => (document.querySelector('.d-name')||{}).textContent||''"),
                  "desc": await pg.evaluate("() => (document.querySelector('.d-desc')||{}).textContent||''")}
    await pg.screenshot(path=f"screenshots/v430-sheet-{lang}-390x844.png")
    await pg.evaluate("() => document.querySelector('#sheetClose').click()")
    await pg.wait_for_timeout(400)
    for nav in ["news", "tools", "search"]:
        await pg.evaluate("n => setNav(n)", nav)
        await pg.wait_for_timeout(900)
        r[nav] = {"ov": await pg.evaluate(OVERFLOW), "ko": await pg.evaluate(HANGUL, SKIP_SEL)}
        await pg.screenshot(path=f"screenshots/v430-{nav}-{lang}-390x844.png")
    r["errors"] = errs[:6]
    r["console"] = cons[:6]
    await ctx.close()
    return r

async def interactions(b):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True,
                              user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    cdp = await ctx.new_cdp_session(pg)
    await pg.goto(f"{BASE}?lang=en&v=430", wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=20000)
    await pg.wait_for_timeout(1200)
    out = {}

    # 스와이프
    await pg.evaluate("() => selectTab('idx')")
    await pg.wait_for_timeout(150)
    m1, a1 = await swipe(pg, cdp, 340, 500, 230)
    await pg.evaluate("() => selectTab('idx')")
    await pg.wait_for_timeout(200)
    m2, a2 = await swipe(pg, cdp, 200, 500, 170, steps=3)
    await pg.evaluate("() => selectTab('watch')")
    await pg.wait_for_timeout(250)
    m3, a3 = await swipe(pg, cdp, 140, 500, 260, steps=5)
    out["swipe"] = {"follow": m1, "over": a1, "small": [m2, a2], "edge": [m3, a3]}

    # 차트 캐시(0ms 재열기) + 십자가
    await pg.evaluate("() => selectTab('idx')")
    await pg.wait_for_timeout(150)
    await pg.evaluate("() => document.querySelector('#list .row[data-id=\"spx\"]').click()")
    await pg.wait_for_function("() => { const s = document.querySelector('#chartSrc'); return s && /CNBC|Yahoo/.test(s.textContent); }", timeout=30000)
    await pg.wait_for_timeout(800)
    out["chartSrc"] = await pg.evaluate("() => document.querySelector('#chartSrc').textContent")
    out["cacheSize"] = await pg.evaluate("() => __CH.cache.size")
    box = await pg.evaluate("() => { const r = document.querySelector('#chartCanvas').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
    cx, cy = box["x"] + box["w"] * 0.55, box["y"] + box["h"] * 0.45
    await pg.mouse.click(cx, cy)
    await pg.wait_for_timeout(350)
    out["cross_tap"] = await pg.evaluate("() => ({pin: __CH.pinIdx, tip: !document.querySelector('#chartTip').hidden, txt: document.querySelector('#chartTip').innerText.replace(/\\s+/g,' ').slice(0,80)})")
    await pg.screenshot(path="screenshots/v430-crosshair-390x844.png")
    await pg.mouse.click(box["x"] + box["w"] * 0.3, cy)
    await pg.wait_for_timeout(90)
    mid_txt = await pg.evaluate("() => document.querySelector('#chartTip').innerText.replace(/\\s+/g,' ').slice(0,40)")
    await pg.wait_for_timeout(300)
    out["cross_move"] = {"mid": mid_txt, "end": await pg.evaluate("() => ({pin: __CH.pinIdx, txt: document.querySelector('#chartTip').innerText.replace(/\\s+/g,' ').slice(0,60)})")}
    await pg.mouse.click(box["x"] + box["w"] * 0.3, cy)
    await pg.wait_for_timeout(300)
    out["cross_off"] = await pg.evaluate("() => ({pinned: __CH.pinned, tip: !document.querySelector('#chartTip').hidden})")
    # 팬(1:1)
    await pg.evaluate("() => { __CH.view = {a:100,b:160}; __CH.follow = false; drawChart(); }")
    v0 = await pg.evaluate("() => ({a: __CH.view.a, b: __CH.view.b})")
    await pg.mouse.move(box["x"] + box["w"] * 0.65, cy); await pg.mouse.down()
    for i in range(1, 7):
        await pg.mouse.move(box["x"] + box["w"] * 0.65 - 10 * i, cy); await pg.wait_for_timeout(20)
    v1 = await pg.evaluate("() => ({a: __CH.view.a, b: __CH.view.b})")
    await pg.mouse.up(); await pg.wait_for_timeout(200)
    out["pan"] = {"before": v0, "after": v1}
    # 전체화면 두 모드
    for btn, name in [("#chartPort", "port"), ("#chartLand", "land")]:
        await pg.click(btn)
        await pg.wait_for_timeout(900)
        bb = await pg.evaluate("() => { const r = document.querySelector('#chartCanvas').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        await pg.mouse.click(bb["x"] + bb["w"] * 0.5, bb["y"] + bb["h"] * 0.5)
        await pg.wait_for_timeout(350)
        out[name] = await pg.evaluate("() => ({pin: __CH.pinIdx, tip: !document.querySelector('#chartTip').hidden, txt: document.querySelector('#chartTip').innerText.replace(/\\s+/g,' ').slice(0,50)})")
        await pg.screenshot(path=f"screenshots/v430-crosshair-{name}-390x844.png")
        await pg.evaluate("() => exitLandscape()")
        await pg.wait_for_timeout(700)
    # 캐시 재열기 속도(닫았다 다시 열기)
    await pg.evaluate("() => document.querySelector('#sheetClose').click()")
    await pg.wait_for_timeout(600)
    t0 = time.time()
    await pg.evaluate("() => document.querySelector('#list .row[data-id=\"spx\"]').click()")
    await pg.wait_for_function("() => { const s = document.querySelector('#chartSrc'); return s && /CNBC|Yahoo/.test(s.textContent); }", timeout=5000)
    out["cache_reopen_ms"] = round((time.time() - t0) * 1000)
    # LRU 상한: 여러 종목·주기로 캐시를 30개 이상 만들고 25 이하인지
    for sid in ["ixic", "dji", "rut", "sox", "vix", "n225", "hsi", "ssec", "sx5e", "ftse", "dax", "kospi200"]:
        await pg.evaluate("(id) => { closeSheet(); }", sid)
        await pg.wait_for_timeout(250)
        await pg.evaluate("(id) => { const r = document.querySelector(`#list .row[data-id=\"${id}\"]`); if (r) r.click(); }", sid)
        await pg.wait_for_timeout(900)
        for rng in ["W", "MO"]:
            await pg.evaluate("(r) => setRange(r)", rng)
            await pg.wait_for_timeout(700)
    out["cache_size_after_many"] = await pg.evaluate("() => __CH.cache.size")
    out["errors"] = errs[:6]
    await ctx.close()
    return out

async def fallback_check(b):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    pg = await ctx.new_page()
    await pg.goto(f"{BASE}?lang=en&v=430", wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=20000)
    await pg.wait_for_timeout(1000)
    # CNBC 응답을 영원히 안 주는 상태로 만들고, 3.8초 예산 뒤 Yahoo 로 넘어가는지 시간 측정
    await pg.evaluate("() => { window.cnbcCandles = () => new Promise(() => {}); window.cnbcRawBars = () => new Promise(() => {}); }")
    t0 = time.time()
    await pg.evaluate("() => document.querySelector('#list .row[data-id=\"spx\"]').click()")
    await pg.wait_for_function("() => { const s = document.querySelector('#chartSrc'); return s && /Yahoo|CNBC/.test(s.textContent); }", timeout=20000)
    el = round(time.time() - t0, 2)
    src = await pg.evaluate("() => document.querySelector('#chartSrc').textContent")
    log = await pg.evaluate("() => __ml.lastChartErr || ''")
    await ctx.close()
    return {"elapsed_s": el, "src": src, "lastErr": log}

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        res = {"languages": {}}
        for lang in ["ko", "en", "zh", "ja"]:
            res["languages"][lang] = await lang_sweep(b, lang)
        res["interactions"] = await interactions(b)
        res["fallback"] = await fallback_check(b)
        await b.close()
    json.dump(res, open("/workspace/.scratch/live.json", "w"), ensure_ascii=False, indent=1)
    for lang, r in res["languages"].items():
        hang = sum(len(v["ko"]) for v in r["tabs"].values()) + len(r["sheet"]["ko"]) + len(r["news"]["ko"]) + len(r["tools"]["ko"]) + len(r["search"]["ko"])
        ovs = sum(len(v["ov"]["bad"]) for v in r["tabs"].values()) + len(r["sheet"]["ov"]["bad"]) + len(r["news"]["ov"]["bad"]) + len(r["tools"]["ov"]["bad"]) + len(r["search"]["ov"]["bad"])
        print(lang, "| title:", r["title"], "| errors:", len(r["errors"]), "| hangul:", hang, "| overflow:", ovs)
    print("interactions:", json.dumps(res["interactions"], ensure_ascii=False)[:1200])
    print("fallback:", res["fallback"])

asyncio.run(main())

import asyncio, json, time
from playwright.async_api import async_playwright

BASE = "https://dannyyoon7.github.io/market-live/"
SKIP_SEL = "[data-i18n-skip], script, style, textarea, canvas, .n-title, .n-desc"
HANGUL = """
(skipSel) => {
  const out = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
  let n;
  while ((n = w.nextNode())) {
    const t = (n.nodeValue || '').trim();
    if (!t || !/[\\uAC00-\\uD7A3]/.test(t)) continue;
    const p = n.parentElement;
    if (!p || p.closest(skipSel)) continue;
    out.push({ cls: String(p.className).slice(0, 24), text: t.slice(0, 50) });
  }
  for (const el of document.querySelectorAll('[aria-label],[title],[placeholder],[alt]')) {
    if (el.closest(skipSel)) continue;
    for (const a of ['aria-label', 'title', 'placeholder', 'alt']) {
      const v = el.getAttribute(a);
      if (v && /[\\uAC00-\\uD7A3]/.test(v)) out.push({ attr: a, text: v.slice(0, 50) });
    }
  }
  return out;
}
"""
OVERFLOW = """
() => {
  const vw = innerWidth, bad = [];
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const r = el.getBoundingClientRect();
    if (!r.width) continue;
    if (r.right > vw + 0.6 || r.left < -0.6) {
      let p = el.parentElement, sc = false;
      while (p && p !== document.body) {
        const pcs = getComputedStyle(p);
        if (pcs.overflowX === 'auto' || pcs.overflowX === 'scroll') { sc = true; break; }
        p = p.parentElement;
      }
      if (!sc) bad.push({ tag: el.tagName, cls: String(el.className).slice(0, 24), right: Math.round(r.right) });
    }
  }
  return bad.slice(0, 8);
}
"""

async def touch(cdp, x, y, t="touchMove"):
    await cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [] if t == "touchEnd" else [{"x": x, "y": y}]})

async def lang_page(b, lang, shots=True):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True,
                              user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(f"{BASE}?lang={lang}&r={int(time.time())}", wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=25000)
    await pg.wait_for_timeout(1500)
    r = {"lang": lang, "title": await pg.title(), "html": await pg.evaluate("document.documentElement.lang"), "tabs": {}, "errs": errs}
    for tab in ["idx", "fut", "stk", "cmd", "fx", "coin", "bond"]:
        await pg.evaluate("t => selectTab(t)", tab)
        await pg.wait_for_timeout(150)
        r["tabs"][tab] = {"ov": await pg.evaluate(OVERFLOW), "ko": await pg.evaluate(HANGUL, SKIP_SEL)}
    await pg.evaluate("() => selectTab('idx')")
    await pg.wait_for_timeout(200)
    if shots: await pg.screenshot(path=f"screenshots/v430-{lang}-390x844.png")
    # 상세: 설명 줄까지 번역되는지
    await pg.evaluate("() => document.querySelector('#list .row').click()")
    await pg.wait_for_timeout(2600)
    r["sheet"] = {"ov": await pg.evaluate(OVERFLOW), "ko": await pg.evaluate(HANGUL, SKIP_SEL),
                  "name": await pg.evaluate("() => (document.querySelector('.d-name')||{}).textContent||''"),
                  "desc": await pg.evaluate("() => (document.querySelector('.d-desc')||{}).textContent||''"),
                  "note": await pg.evaluate("() => (document.querySelector('.d-note')||{}).textContent||''")}
    if shots: await pg.screenshot(path=f"screenshots/v430-sheet-{lang}-390x844.png")
    await pg.evaluate("() => document.querySelector('#sheetClose').click()")
    await pg.wait_for_timeout(400)
    for nav in ["news", "tools", "search"]:
        await pg.evaluate("n => setNav(n)", nav)
        await pg.wait_for_timeout(900)
        r[nav] = {"ov": await pg.evaluate(OVERFLOW), "ko": await pg.evaluate(HANGUL, SKIP_SEL)}
        if shots: await pg.screenshot(path=f"screenshots/v430-{nav}-{lang}-390x844.png")
    await ctx.close()
    return r

async def main():
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for lang in ["ko", "en", "zh", "ja"]:
            out[lang] = await lang_page(b, lang)
            r = out[lang]
            hang = sum(len(v["ko"]) for v in r["tabs"].values()) + len(r["sheet"]["ko"]) + len(r["news"]["ko"]) + len(r["tools"]["ko"]) + len(r["search"]["ko"])
            ov = sum(len(v["ov"]) for v in r["tabs"].values()) + len(r["sheet"]["ov"]) + len(r["news"]["ov"]) + len(r["tools"]["ov"]) + len(r["search"]["ov"])
            print(lang, "| errs", len(r["errs"]), "| hangul", hang, "| overflow", ov, "| title", r["title"], "| note:", r["sheet"]["note"][:70])
        await b.close()
    json.dump(out, open("/workspace/.scratch/live2.json", "w"), ensure_ascii=False, indent=1)

asyncio.run(main())

import asyncio, json, sys
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8877/"

SKIP_SEL = "[data-i18n-skip], script, style, textarea, canvas, .n-title, .n-desc"

HANGUL_SCAN = """
(skipSel) => {
  const out = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
  let n;
  while ((n = walker.nextNode())) {
    const t = (n.nodeValue || '').trim();
    if (!t || !/[\\uAC00-\\uD7A3]/.test(t)) continue;
    const p = n.parentElement;
    if (!p || p.closest(skipSel)) continue;
    out.push({ tag: p.tagName, cls: p.className || '', id: p.id || '', text: t.slice(0, 80) });
  }
  for (const el of document.querySelectorAll('[aria-label],[title],[placeholder],[alt]')) {
    if (el.closest(skipSel)) continue;
    for (const a of ['aria-label', 'title', 'placeholder', 'alt']) {
      const v = el.getAttribute(a);
      if (v && /[\\uAC00-\\uD7A3]/.test(v)) out.push({ tag: el.tagName, attr: a, text: v.slice(0, 80) });
    }
  }
  return out;
}
"""

OVERFLOW_SCAN = """
() => {
  const vw = window.innerWidth;
  const bad = [];
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0) continue;
    if (r.right > vw + 0.6 || r.left < -0.6) {
      // 가로 스크롤 컨테이너(#tabs 등) 내부는 정상
      let p = el.parentElement, scrollable = false;
      while (p && p !== document.body) {
        const pcs = getComputedStyle(p);
        if (pcs.overflowX === 'auto' || pcs.overflowX === 'scroll') { scrollable = true; break; }
        p = p.parentElement;
      }
      if (scrollable) continue;
      bad.push({ tag: el.tagName, cls: String(el.className).slice(0, 40), id: el.id, right: Math.round(r.right), left: Math.round(r.left) });
    }
  }
  return { vw, docW: document.documentElement.scrollWidth, bad: bad.slice(0, 12) };
}
"""

async def run_lang(b, lang, shots=True):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              has_touch=True, is_mobile=True,
                              user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
    pg = await ctx.new_page()
    errs, cons = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: cons.append(m.type + ": " + m.text[:160]) if m.type in ("error",) else None)
    await pg.goto(f"{BASE}?lang={lang}", wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=15000)
    await pg.wait_for_timeout(1200)
    res = {"lang": lang, "title": await pg.title(), "htmlLang": await pg.evaluate("document.documentElement.lang")}
    res["errors"] = errs[:8]
    res["console"] = cons[:8]
    # 시장 탭 4개 카테고리 오가며 넘침/번역 확인
    scan = {}
    for tab in ["idx", "fut", "stk", "fx", "coin"]:
        await pg.evaluate("t => selectTab(t)", tab)
        await pg.wait_for_timeout(180)
        scan[tab] = {"ov": await pg.evaluate(OVERFLOW_SCAN), "ko": await pg.evaluate(HANGUL_SCAN, SKIP_SEL)}
    res["tabs"] = scan
    await pg.evaluate("() => selectTab('idx')")
    await pg.wait_for_timeout(200)
    if shots:
        await pg.screenshot(path=f"screenshots/v430-{lang}-390x844.png")
        await pg.screenshot(path=f"screenshots/v430-{lang}-market-full.png", full_page=True)
    # 상세 시트
    await pg.evaluate("() => { const r = document.querySelector('#list .row'); if (r) r.click(); }")
    await pg.wait_for_timeout(900)
    res["sheet"] = {"ov": await pg.evaluate(OVERFLOW_SCAN), "ko": await pg.evaluate(HANGUL_SCAN, SKIP_SEL),
                    "name": await pg.evaluate("() => (document.querySelector('.d-name')||{}).textContent || ''"),
                    "desc": await pg.evaluate("() => (document.querySelector('.d-desc')||{}).textContent || ''")}
    if shots:
        await pg.screenshot(path=f"screenshots/v430-sheet-{lang}-390x844.png")
    await pg.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }")
    await pg.wait_for_timeout(400)
    # 뉴스 · 도구 · 검색
    for nav in ["news", "tools", "search"]:
        await pg.evaluate("n => setNav(n)", nav)
        await pg.wait_for_timeout(700)
        res[nav] = {"ov": await pg.evaluate(OVERFLOW_SCAN), "ko": await pg.evaluate(HANGUL_SCAN, SKIP_SEL)}
        if shots:
            await pg.screenshot(path=f"screenshots/v430-{nav}-{lang}-390x844.png")
    await ctx.close()
    return res

async def main():
    langs = sys.argv[1:] or ["ko", "en", "zh", "ja"]
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for lang in langs:
            r = await run_lang(b, lang)
            json.dump(r, open(f"/workspace/.scratch/out-{lang}.json", "w"), ensure_ascii=False, indent=1)
            def brief(x):
                if not isinstance(x, dict): return x
                return {"ov": (x.get("ov") or {}).get("bad"), "ko": [k.get("text") for k in (x.get("ko") or [])][:6]}
            print(lang, "errors", r["errors"][:3], "title", r["title"])
            for k in ("idx", "fut", "stk", "fx", "coin"):
                if k in r.get("tabs", {}): print("  tab", k, brief(r["tabs"][k]))
            for k in ("sheet", "news", "tools", "search"):
                if k in r: print("  ", k, brief(r[k]))
            print("-----")
        await b.close()

asyncio.run(main())

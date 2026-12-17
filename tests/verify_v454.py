#!/usr/bin/env python3
"""v4.5.4 라이브 검증 — 390×844 모바일에서 선물 탭(코스피200 선물)·차트·AI 분석·가로 넘침·JS 예외.

  python3 tests/verify_v454.py                 # https://chartlive.github.io/ 라이브
  python3 tests/verify_v454.py --base http://127.0.0.1:8878/   # 로컬 서버
"""
import argparse, asyncio, functools, http.server, json, os, socketserver, threading, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")

OVERFLOW = """() => {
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
      bad.push({ tag: el.tagName, cls: String(el.className).slice(0, 40), id: el.id,
                 right: Math.round(r.right), left: Math.round(r.left) });
    }
  }
  return { vw, docW: document.documentElement.scrollWidth, bad: bad.slice(0, 10) };
}"""

ROWS = """() => {
  const out = [];
  document.querySelectorAll('#list .sec, #list .row').forEach(n => {
    if (n.classList.contains('sec')) out.push({ sec: n.textContent.trim().replace(/\\s+/g, ' ') });
    else out.push({ id: n.dataset.id,
      name: (n.querySelector('.r-name')?.textContent || '').trim(),
      price: (n.querySelector('.px')?.textContent || '').trim(),
      chg: (n.querySelector('.chg')?.textContent || '').trim().replace(/\\s+/g, ' '),
      cm: (n.querySelector('.r-cm')?.textContent || '').trim(),
      st: (n.querySelector('.r-state')?.textContent || '').trim() });
  });
  return out;
}"""

SHEET = """() => ({
  open: !document.querySelector('#sheet')?.hidden,
  head: (document.querySelector('#dHead')?.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 120),
  stats: (document.querySelector('#dStats')?.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 400),
  candles: (typeof CH !== 'undefined' && CH.candles ? CH.candles.length : 0),
  src: (typeof CH !== 'undefined' && CH.src) || '',
  range: (typeof CH !== 'undefined' && CH.range) || '',
  canvas: !!document.querySelector('#chartWrap canvas'),
  aiLen: (document.querySelector('#aiOut')?.textContent || '').trim().length,
})"""


def serve(port):
    Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    class Q(socketserver.TCPServer):
        allow_reuse_address = True
    httpd = Q(("127.0.0.1", port), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def run(base, lang="ko", shots=True, tag="v454"):
    from playwright.async_api import async_playwright
    rep = {"base": base, "lang": lang}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, user_agent=UA,
                                  locale="ko-KR", extra_http_headers={"Accept-Language": "ko-KR,ko;q=0.9"})
        pg = await ctx.new_page()
        errs, cons = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: cons.append(m.type + ": " + m.text[:160]) if m.type == "error" else None)
        t0 = time.time()
        await pg.goto(base, wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=20000)
        rep["firstRowsMs"] = int((time.time() - t0) * 1000)
        await pg.wait_for_timeout(2500)

        # 선물 탭
        await pg.evaluate("() => selectTab('fut')")
        await pg.wait_for_timeout(4000)
        rep["futRows"] = await pg.evaluate(ROWS)
        rep["ovFut"] = await pg.evaluate(OVERFLOW)
        if shots:
            await pg.screenshot(path=os.path.join(OUT, f"{tag}-kospi200f-390x844.png"))

        # 프록시 지연(앱 페이지에서 워커 직접 호출)
        rep["proxyMs"] = await pg.evaluate("""async () => {
          try {
            const u = 'https://api.stock.naver.com/chart/domestic/index/KOSPI/day?startDateTime=20260101&endDateTime=20261217';
            const t0 = performance.now();
            const r = await fetch(CF_PROXY + '/proxy?url=' + encodeURIComponent(u) + '&ct=20');
            const txt = await r.text();
            return { ms: Math.round(performance.now() - t0), ok: r.ok, bytes: txt.length };
          } catch (e) { return { err: String(e.message || e) }; }
        }""")

        # 상세 · 차트
        await pg.evaluate("() => openSheet('kospi200f')")
        try:
            await pg.wait_for_function("() => CH.candles && CH.candles.length > 1", timeout=20000)
        except Exception:
            pass
        await pg.wait_for_timeout(900)
        rep["sheet"] = await pg.evaluate(SHEET)
        if shots:
            await pg.screenshot(path=os.path.join(OUT, f"{tag}-kospi200f-chart-390x844.png"))
        # 주기 전환
        rep["tf"] = {}
        for tf in ["1m", "5m", "15m", "60m", "D", "W", "MO"]:
            await pg.evaluate(f"() => setRange('{tf}')")
            try:
                await pg.wait_for_function(f"() => CH.range === '{tf}' && CH.src.indexOf(tfLabel('{tf}')) >= 0", timeout=12000)
            except Exception:
                await pg.wait_for_timeout(2500)
            s = await pg.evaluate(SHEET)
            rep["tf"][tf] = {"candles": s["candles"], "src": s["src"], "range": s["range"]}
            if tf == "1m" and shots:
                await pg.screenshot(path=os.path.join(OUT, f"{tag}-kospi200f-1m-390x844.png"))
        # AI 종합 분석
        await pg.evaluate("() => setRange('D')")
        await pg.wait_for_timeout(1500)
        try:
            await pg.click("#aiRun", timeout=5000)
            await pg.wait_for_function("() => (document.querySelector('#aiOut')?.textContent || '').trim().length > 120", timeout=25000)
        except Exception as e:
            rep["aiErr"] = str(e)[:120]
        rep["ai"] = await pg.evaluate("() => (document.querySelector('#aiOut')?.innerText || '').trim().slice(0, 700)")
        if shots:
            await pg.screenshot(path=os.path.join(OUT, f"{tag}-kospi200f-ai-390x844.png"))
        rep["ovSheet"] = await pg.evaluate(OVERFLOW)
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(600)
        rep["ovFut2"] = await pg.evaluate(OVERFLOW)

        rep["errors"] = errs[:10]
        rep["console"] = cons[:10]
        rep["netFails"] = await pg.evaluate("() => (window.__netFails || []).slice(0, 12)")
        rep["errsInPage"] = await pg.evaluate("() => (window.__errs || []).slice(0, 10)")
        rep["cfg"] = await pg.evaluate("() => ({ version: VERSION, items: ITEMS.length, fut: ITEMS.filter(i=>i.cat==='fut').length, kis: ITEMS.filter(i=>i.src==='cf_kis').map(i=>i.id) })")
        await b.close()
    return rep


async def langs(base, shots=False):
    from playwright.async_api import async_playwright
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for lang in ["en", "zh", "ja"]:
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                      has_touch=True, is_mobile=True, user_agent=UA)
            pg = await ctx.new_page()
            await pg.goto(base + ("&" if "?" in base else "?") + "lang=" + lang, wait_until="load")
            await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=20000)
            await pg.evaluate("() => selectTab('fut')")
            await pg.wait_for_timeout(1200)
            out[lang] = await pg.evaluate("""() => {
              const pick = id => { const r = document.querySelector('#list .row[data-id="'+id+'"]'); return r ? r.querySelector('.r-name').textContent.trim() : null; };
              return { kospi200f: pick('kospi200f'), kosdaq150f: pick('kosdaq150f'), usdfut: pick('usdfut'), ktb3f: pick('ktb3f') };
            }""")
            await ctx.close()
        await b.close()
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", type=int, default=0)
    ap.add_argument("--langs", action="store_true")
    ap.add_argument("--tag", default="v454")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.local)
        base = f"http://127.0.0.1:{a.local}/"
    os.makedirs(OUT, exist_ok=True)
    rep = asyncio.run(run(base, shots=True, tag=a.tag))
    if a.langs:
        rep["langNames"] = asyncio.run(langs(base))
    print(json.dumps(rep, ensure_ascii=False, indent=1))

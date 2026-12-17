#!/usr/bin/env python3
"""v4.5.5 라이브 검증 — 390×844 모바일.

  1) 지수 탭 `나스닥 100 (US TECH 100)` · 선물 탭 US 30·US 500·US TECH 100·US 2000 (인베스팅 기준)
  2) 안랩 AI 종합 분석(동일업종 대비·목표주가·수급) + AI 리포트 PNG(큰 종목명 + 종목코드)
  3) 코인 탭 업비트(307)·빗썸(489) 필터 전환 + 동적 코인 차트
  4) 가로 넘침 0px · JS 예외 0건 · 뒤로가기 가드 · 십자가 Y축

  python3 tests/verify_v455.py                     # 라이브
  python3 tests/verify_v455.py --base http://127.0.0.1:8896/
"""
import argparse, asyncio, base64, functools, http.server, json, os, socketserver, threading
from playwright.async_api import async_playwright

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
  return { vw, docW: document.documentElement.scrollWidth, bad: bad.slice(0, 8) };
}"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(port):
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--port", type=int, default=8896)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    base = a.base
    httpd = serve(a.port) if base.startswith("http://127.0.0.1") else None
    if base.startswith("http://127.0.0.1"):
        base = f"http://127.0.0.1:{a.port}/"
    R = {"base": base}

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs, reqfail = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("requestfailed", lambda r: reqfail.append(r.url.split('?')[0][-70:] + ' ' + str(r.failure)))
        t0 = __import__("time").time()
        await pg.goto(base, wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=25000)
        await pg.wait_for_timeout(4000)
        R["version"] = await pg.evaluate("() => VERSION")

        # ── 1) 지수 탭 ──
        rows = await pg.evaluate("() => [...document.querySelectorAll('#list .row')].map(r => r.innerText.replace(/\\s+/g,' ').trim())")
        R["idx_rows"] = len(rows)
        R["idx_found"] = {k: [x for x in rows if k in x][:1] for k in ["다우존스 (US 30)", "S&P 500 (US 500)", "나스닥 100 (US TECH 100)", "러셀 2000 (US 2000)"]}
        await pg.screenshot(path=os.path.join(OUT, "v455-idx-390x844.png"))
        R["overflow_idx"] = await pg.evaluate(OVERFLOW)

        # ── 1b) 선물 탭 ──
        await pg.evaluate("() => selectTab('fut')")
        await pg.wait_for_timeout(5000)
        frows = await pg.evaluate("() => [...document.querySelectorAll('#list .row')].map(r => r.innerText.replace(/\\s+/g,' ').trim())")
        R["fut_rows"] = len(frows)
        R["fut_found"] = {k: [x for x in frows if k in x][:1] for k in ["다우 선물 (US 30)", "S&P500 선물 (US 500)", "나스닥100 선물 (US TECH 100)", "러셀2000 선물 (US 2000)"]}
        R["inv_raw"] = await pg.evaluate("() => ['ymf','esf','nqf','rtyf'].map(id => { const q = state.quotes[id]; return q ? {id, p:q.p, c:q.c, pc:q.pc, src:q.src, cm:q.cm} : {id, none:1}; })")
        R["inv_worker"] = None
        try:
            R["inv_worker"] = await pg.evaluate("""async () => {
              const r = await fetch('https://chartlive-proxy.chartlive.workers.dev/investing/futures', {cache:'no-store'});
              return await r.json();
            }""")
        except Exception as e:
            R["inv_worker"] = {"error": str(e)[:120]}
        await pg.screenshot(path=os.path.join(OUT, "v455-fut-390x844.png"))
        R["overflow_fut"] = await pg.evaluate(OVERFLOW)

        # ── 2) 안랩 AI 분석 ──
        await pg.evaluate("() => { setNav('market'); document.querySelector('#searchBtn').click(); }")
        await pg.wait_for_timeout(400)
        await pg.fill("#searchInput", "안랩")
        await pg.wait_for_timeout(2600)
        hit = await pg.evaluate("""() => {
          const el = [...document.querySelectorAll('#view-search .row')].find(e => e.innerText.includes('안랩'));
          if (el) { el.click(); return el.dataset.code || el.innerText.slice(0,20); }
          return null;
        }""")
        R["search_hit"] = hit
        await pg.wait_for_timeout(3500)
        R["anlab_row"] = await pg.evaluate("() => { const s = document.querySelector('#sheet'); return s && !s.hidden ? s.innerText.replace(/\\s+/g,' ').slice(0, 120) : '(닫힘)'; }")
        await pg.evaluate("() => runAiAnalysis()")
        await pg.wait_for_timeout(20000)
        R["ai"] = await pg.evaluate("""() => {
          const items = [...document.querySelectorAll('#aiOut .ai-item')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
          const facts = [...document.querySelectorAll('#aiOut .ai-fact')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
          const op = [...document.querySelectorAll('#aiOut .ai-op-sec p')].map(e => e.innerText.replace(/\\s+/g,' ').trim());
          const overall = (document.querySelector('#aiOut .ai-ringtx b') || {}).textContent;
          return { overall, val: items[0] || '', facts, op1: (op[0] || '').slice(0, 420) };
        }""")
        # AI 섹션까지 스크롤해서 캡처
        await pg.evaluate("() => { const o = document.querySelector('#aiOut'); if (o) o.scrollIntoView({block:'start'}); const s = document.querySelector('#sheet'); if (s) s.scrollTop = s.scrollHeight; }")
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(OUT, "v455-ai-390x844.png"))
        # 리포트 PNG
        png = await pg.evaluate("""async () => {
          if (document.fonts && document.fonts.ready) { try { await document.fonts.ready; } catch(_) {} }
          const out = capAiImage();
          if (!out || !out.cv) return null;
          return { w: out.cv.width, h: out.cv.height, url: out.cv.toDataURL('image/png') };
        }""")
        if png:
            data = png["url"].split(",", 1)[1]
            path = os.path.join(OUT, "v455-ai-report.png")
            open(path, "wb").write(base64.b64decode(data))
            R["ai_png"] = {"w": png["w"], "h": png["h"], "path": "screenshots/v455-ai-report.png"}
        # 십자가 Y축 — 차트를 화면 안으로 끌어온 뒤 측정
        await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); if (c) c.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(700)
        box = await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); const r = c.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        if box and box["w"] > 50:
            await pg.mouse.click(box["x"] + box["w"] * 0.5, box["y"] + box["h"] * 0.22)
            await pg.wait_for_timeout(400)
            y1 = await pg.evaluate("() => CH.hover ? CH.hover.y : null")
            await pg.screenshot(path=os.path.join(OUT, "v455-cross-390x844.png"), clip={"x": box["x"], "y": box["y"], "width": box["w"], "height": box["h"]})
            await pg.mouse.click(box["x"] + box["w"] * 0.28, box["y"] + box["h"] * 0.78)
            await pg.wait_for_timeout(400)
            y2 = await pg.evaluate("() => CH.hover ? CH.hover.y : null")
            R["cross"] = {"tapY1": round(y1, 1) if y1 is not None else None, "h": round(box["h"], 1),
                          "tapY2": round(y2, 1) if y2 is not None else None}
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(700)

        # ── 3) 코인 탭 ──
        await pg.evaluate("() => { setNav('market'); selectTab('coin'); }")
        await pg.wait_for_timeout(9000)
        R["coinbar"] = await pg.evaluate("() => { const b = document.querySelector('#coinBar'); return b ? b.innerText.replace(/\\s+/g,' ').trim() : null; }")
        R["coin_all"] = await pg.evaluate("() => document.querySelectorAll('#list .row').length")
        await pg.screenshot(path=os.path.join(OUT, "v455-coin-all-390x844.png"))
        R["overflow_coin"] = await pg.evaluate(OVERFLOW)
        await pg.click("#coinBar [data-ex='upbit']")
        await pg.wait_for_timeout(1600)
        R["coin_upbit"] = await pg.evaluate("() => document.querySelectorAll('#list .row').length")
        R["coinbar_upbit_on"] = await pg.evaluate("() => (document.querySelector('#coinBar .cchip.on')||{}).innerText")
        await pg.screenshot(path=os.path.join(OUT, "v455-coin-upbit-390x844.png"))
        await pg.click("#coinBar [data-ex='bithumb']")
        await pg.wait_for_timeout(1600)
        R["coin_bithumb"] = await pg.evaluate("() => document.querySelectorAll('#list .row').length")
        R["coinbar_bithumb_on"] = await pg.evaluate("() => (document.querySelector('#coinBar .cchip.on')||{}).innerText")
        await pg.screenshot(path=os.path.join(OUT, "v455-coin-bithumb-390x844.png"))
        # 동적 코인 차트
        cid = await pg.evaluate("""() => {
          const r = [...document.querySelectorAll('#list .row')].find(x => x.dataset.id.startsWith('cb:'));
          return r ? r.dataset.id : null;
        }""")
        R["dyn_id"] = cid
        if cid:
            await pg.evaluate(f"() => openSheet('{cid}')")
            await pg.wait_for_timeout(8000)
            R["dyn_sheet"] = await pg.evaluate("() => { const s = document.querySelector('#sheet'); return s && !s.hidden ? s.innerText.replace(/\\s+/g,' ').slice(0, 150) : '(닫힘)'; }")
            R["dyn_chart"] = await pg.evaluate("() => ({ src: (document.querySelector('#chartSrc')||{}).textContent, bars: (window.__CH && __CH.candles) ? __CH.candles.length : -1 })")
            await pg.screenshot(path=os.path.join(OUT, "v455-coin-chart-390x844.png"))
            # 검색으로도 잡히는지
            await pg.evaluate("() => closeSheet()")
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => { document.querySelector('#searchBtn').click(); }")
            await pg.wait_for_timeout(400)
            sym = cid.split(':')[1]
            await pg.fill("#searchInput", sym)
            await pg.wait_for_timeout(2200)
            R["dyn_search"] = await pg.evaluate(f"() => [...document.querySelectorAll('#view-search .row')].map(e => e.innerText.replace(/\\s+/g,' ').trim().slice(0,40)).slice(0,4)")
            await pg.screenshot(path=os.path.join(OUT, "v455-coin-search-390x844.png"))

        # ── 4) 뒤로가기 가드 ──
        await pg.evaluate("() => { setNav('market'); selectTab('idx'); }")
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => { const el=document.getElementById('toast'); window.__t=''; new MutationObserver(()=>{ if(el.classList.contains('on')) window.__t=el.textContent; }).observe(el,{attributes:true,childList:true,characterData:true}); }")
        await pg.evaluate("() => history.back()")
        await pg.wait_for_timeout(600)
        R["back"] = await pg.evaluate("() => ({ toast: window.__t, on: document.getElementById('toast').classList.contains('on'), state: history.state })")
        await pg.screenshot(path=os.path.join(OUT, "v455-back-toast-390x844.png"))
        await pg.wait_for_timeout(2200)
        R["back_rearm"] = await pg.evaluate("() => history.state")

        R["overflow_final"] = await pg.evaluate(OVERFLOW)
        R["errors"] = errs
        R["reqfail"] = reqfail[:8]
        R["elapsed"] = round(__import__("time").time() - t0, 1)
        await b.close()
    if httpd:
        httpd.shutdown()
    print(json.dumps(R, ensure_ascii=False, indent=1))


asyncio.run(main())

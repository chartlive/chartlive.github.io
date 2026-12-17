#!/usr/bin/env python3
"""v4.6.0 라이브 검증 — 390×844 모바일.

  1) 일반 차트: `매물대` 지표 + `4등분선`·`추세선` 그리기·저장(localStorage ml.drawings.1)·복원,
     도구 해제 후 십자가/팬 정상 동작
  2) 검색창 `모더나` → MRNA (NASDAQ · 미국) 노출 + 상세 시세·차트 열기
  3) 삼성전자 AI 종합 분석: AI 기술적 차트(매물대·추세선·지지/저항) + 리포트 PNG
     + 차트 캡처 PNG — 상단 파란선 없음 / 하단 `🌐 https://chartlive.github.io` 파란 링크
  4) 새로고침(pull-to-refresh) 후 보던 탭(뉴스·선물) 유지
  5) 가로 넘침 0px · JS 예외 0건

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v460.py            # 라이브
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v460.py --base http://127.0.0.1:8898/
"""
import argparse, asyncio, base64, functools, http.server, json, os, socketserver, threading, time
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

# 캔버스 픽셀 검사 — 맨 위 파란 accent 선 유무 / 하단 파란 링크(#60A5FA) 유무
PIXEL_CHECK = """(kind) => {
  const out = kind === 'ai' ? capAiImage() : capChartImage();
  if (!out || !out.cv) return null;
  const c = out.cv, ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  const isAccent = (r,g,b) => b > 140 && b > r + 40 && g < b - 20;      // #4f7cff 계열
  const isLink = (r,g,b) => Math.abs(r-96) < 55 && Math.abs(g-165) < 60 && Math.abs(b-250) < 40;
  const top = ctx.getImageData(0, 0, W, Math.max(2, Math.round(H * 0.012))).data;
  let topAccent = 0;
  for (let i = 0; i < top.length; i += 4) if (isAccent(top[i], top[i+1], top[i+2])) topAccent++;
  const bandH = Math.max(6, Math.round(H * 0.06));
  const bot = ctx.getImageData(0, H - bandH, W, bandH).data;
  let link = 0, linkX0 = 1e9, linkX1 = -1;
  for (let i = 0; i < bot.length; i += 4) {
    if (isLink(bot[i], bot[i+1], bot[i+2])) {
      link++;
      const x = ((i / 4) % W);
      if (x < linkX0) linkX0 = x; if (x > linkX1) linkX1 = x;
    }
  }
  /* 하단 오른쪽 영역(W*0.55 이상)에 링크 색이 있는지 */
  let linkRight = 0;
  for (let i = 0; i < bot.length; i += 4) {
    if (isLink(bot[i], bot[i+1], bot[i+2]) && ((i/4) % W) > W * 0.55) linkRight++;
  }
  return { w: c.width, h: c.height, topAccent, link, linkRight, linkX0, linkX1,
           url: c.toDataURL('image/png') };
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


async def tap(pg, x, y):
    await pg.mouse.click(x, y)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--port", type=int, default=8898)
    a = ap.parse_args()
    base = a.base
    if base.startswith("http://127.0.0.1"):
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    R = {"base": base}

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(base, wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=30000)
        await pg.wait_for_timeout(3500)
        R["version"] = await pg.evaluate("() => VERSION")

        # ───── 2) 한글 검색: 모더나 → MRNA ─────
        await pg.evaluate("() => document.querySelector('#searchBtn').click()")
        await pg.wait_for_timeout(500)
        await pg.fill("#searchInput", "모더나")
        await pg.wait_for_timeout(3500)
        R["search_rows"] = await pg.evaluate(
            "() => [...document.querySelectorAll('#view-search .row')].map(e => e.innerText.replace(/\\s+/g,' ').trim()).slice(0,6)")
        await pg.screenshot(path=os.path.join(OUT, "v460-search-moderna-390x844.png"))
        hit = await pg.evaluate("""() => {
          const el = [...document.querySelectorAll('#view-search .row')].find(e => (e.dataset.sym||'').toUpperCase() === 'MRNA');
          if (el) { el.click(); return { sym: el.dataset.sym, name: el.dataset.name, disp: el.dataset.disp }; }
          return null;
        }""")
        R["search_hit"] = hit
        await pg.wait_for_timeout(7000)
        R["mrna_sheet"] = await pg.evaluate("""() => {
          const s = document.querySelector('#sheet');
          return { open: s && !s.hidden, head: s && !s.hidden ? s.innerText.replace(/\\s+/g,' ').slice(0, 90) : '',
                   bars: (window.__CH && __CH.candles) ? __CH.candles.length : -1,
                   src: (document.querySelector('#chartSrc')||{}).textContent || '' };
        }""")
        await pg.screenshot(path=os.path.join(OUT, "v460-mrna-sheet-390x844.png"))
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(800)

        # ───── 1) 차트 그리기 + 매물대 (삼성전자) ─────
        await pg.evaluate("() => { setNav('market'); openSheet('samsung'); }")
        await pg.wait_for_timeout(6000)
        R["samsung"] = await pg.evaluate("() => ({ bars: CH.candles.length, range: CH.range, src: CH.src })")
        # 매물대 칩
        R["profile_chip"] = await pg.evaluate("() => { const b = document.querySelector('#chartInd [data-ind=profile]'); return b ? b.textContent : null; }")
        await pg.click("#chartInd [data-ind=profile]")
        await pg.wait_for_timeout(700)
        R["profile_on"] = await pg.evaluate("""() => {
          const g = CH.geo; if (!g) return null;
          const vi0 = Math.max(0, Math.floor(CH.view.a)), vi1 = Math.min(CH.candles.length - 1, Math.ceil(CH.view.b));
          const p = volumeProfile(CH.candles, vi0, vi1, g.lo, g.hi, 22);
          return { on: !!CH.ind.profile, bins: p ? p.B : 0, poc: p ? +(p.lo + (p.poc + 0.5) * p.step).toFixed(2) : null, hasVol: p ? p.hasVol : null };
        }""")
        await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); c.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(OUT, "v460-profile-390x844.png"))
        box = await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); const r = c.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        R["chart_box"] = {k: round(v, 1) for k, v in box.items()}

        # 4등분선: 도구 → 두 점 탭
        await pg.click("#drawBtn")
        await pg.wait_for_timeout(300)
        await pg.click("#chartDraw [data-dt=quarters]")
        await pg.wait_for_timeout(300)
        await tap(pg, box["x"] + box["w"] * 0.32, box["y"] + box["h"] * 0.28)
        await pg.wait_for_timeout(350)
        await tap(pg, box["x"] + box["w"] * 0.72, box["y"] + box["h"] * 0.72)
        await pg.wait_for_timeout(500)
        # 추세선: 드래그로
        await pg.click("#chartDraw [data-dt=trend]")
        await pg.wait_for_timeout(250)
        await pg.mouse.move(box["x"] + box["w"] * 0.25, box["y"] + box["h"] * 0.70)
        await pg.mouse.down()
        await pg.mouse.move(box["x"] + box["w"] * 0.55, box["y"] + box["h"] * 0.35, steps=8)
        await pg.mouse.move(box["x"] + box["w"] * 0.85, box["y"] + box["h"] * 0.22, steps=8)
        await pg.mouse.up()
        await pg.wait_for_timeout(600)
        R["draw_list"] = await pg.evaluate("() => CH.drawList.map(d => d.k)")
        R["draw_store"] = await pg.evaluate("() => { try { const v = JSON.parse(localStorage.getItem('ml.drawings.1')||'{}'); return { ids: Object.keys(v), n: (v['samsung']||[]).length }; } catch(e) { return String(e); } }")
        R["draw_tool_after"] = await pg.evaluate("() => CH.drawTool")
        await pg.screenshot(path=os.path.join(OUT, "v460-draw-390x844.png"))
        # 도구 해제 후 십자가·팬 정상 동작
        await tap(pg, box["x"] + box["w"] * 0.5, box["y"] + box["h"] * 0.4)
        await pg.wait_for_timeout(350)
        R["cross_after"] = await pg.evaluate("() => ({ pinned: CH.pinned, idx: CH.hover ? Math.round(CH.hover.idx) : null })")
        # 같은 봉을 다시 탭해 십자가를 풀고, 그 다음 드래그로 팬이 되는지
        await tap(pg, box["x"] + box["w"] * 0.5, box["y"] + box["h"] * 0.4)
        await pg.wait_for_timeout(350)
        R["cross_unpinned"] = await pg.evaluate("() => ({ pinned: CH.pinned, hover: !!CH.hover })")
        v0 = await pg.evaluate("() => CH.view && {a:CH.view.a,b:CH.view.b}")
        # 최신 봉에 붙어 있으므로 오른쪽(과거)으로 끌어 팬을 확인
        await pg.mouse.move(box["x"] + box["w"] * 0.3, box["y"] + box["h"] * 0.5)
        await pg.mouse.down()
        await pg.mouse.move(box["x"] + box["w"] * 0.75, box["y"] + box["h"] * 0.5, steps=10)
        await pg.mouse.up()
        await pg.wait_for_timeout(400)
        v1 = await pg.evaluate("() => CH.view && {a:CH.view.a,b:CH.view.b}")
        R["pan"] = {"before": v0, "after": v1, "moved": bool(v0 and v1 and abs(v0["a"] - v1["a"]) > 0.5)}

        # 전체화면(세로·가로)에서도 그리기 도구가 같은 카드 안에서 동작하는지
        await pg.evaluate("() => openChartFull('port')")
        await pg.wait_for_timeout(1200)
        fsbox = await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); const r = c.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        n0 = await pg.evaluate("() => CH.drawList.length")
        if await pg.evaluate("() => document.getElementById('chartDraw').hidden"):
            await pg.click("#drawBtn")
        await pg.wait_for_timeout(250)
        await pg.click("#chartDraw [data-dt=hline]")
        await pg.wait_for_timeout(250)
        await tap(pg, fsbox["x"] + fsbox["w"] * 0.45, fsbox["y"] + fsbox["h"] * 0.35)
        await pg.wait_for_timeout(450)
        R["fs_port"] = {"box": {k: round(v, 1) for k, v in fsbox.items()}, "drew": (await pg.evaluate("() => CH.drawList.length")) - n0,
                        "kinds": await pg.evaluate("() => CH.drawList.map(d => d.k)")}
        await pg.screenshot(path=os.path.join(OUT, "v460-fullscreen-port-390x844.png"))
        await pg.evaluate("() => closeChartFull()")
        await pg.wait_for_timeout(900)

        # ───── 3) AI 종합 분석 + 기술적 차트 + 리포트 PNG ─────
        await pg.evaluate("() => { const o = document.querySelector('#aiRun'); if (o) o.click(); }")
        for _ in range(30):
            await pg.wait_for_timeout(1000)
            done = await pg.evaluate("() => !!(window.AI && AI.res && !AI.busy)")
            if done:
                break
        R["ai"] = await pg.evaluate("""() => {
          const r = AI.res; if (!r) return null;
          return { overall: r.overall, bars: r.bars, daily: r.daily,
                   tech: r.tech ? { n: r.tech.win.length, poc: r.tech.poc && +r.tech.poc.toFixed(2),
                                    sup: r.tech.sup && +r.tech.sup.p.toFixed(2), res: r.tech.res && +r.tech.res.p.toFixed(2),
                                    tHi: !!r.tech.tHi, tLo: !!r.tech.tLo } : null,
                   canvas: (() => { const cv = document.querySelector('#aiTechCv'); if (!cv) return null;
                     const ctx = cv.getContext('2d'); const d = ctx.getImageData(0, 0, cv.width, cv.height).data;
                     let nonEmpty = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 0) nonEmpty++;
                     return { w: cv.width, h: cv.height, painted: nonEmpty }; })() };
        }""")
        await pg.evaluate("() => { const o = document.querySelector('.ai-tech'); if (o) o.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(800)
        await pg.screenshot(path=os.path.join(OUT, "v460-ai-tech-390x844.png"))
        png = await pg.evaluate(PIXEL_CHECK, "ai")
        if png:
            open(os.path.join(OUT, "v460-ai-report.png"), "wb").write(base64.b64decode(png["url"].split(",", 1)[1]))
            R["ai_png"] = {k: v for k, v in png.items() if k != "url"}
            R["ai_png"]["path"] = "screenshots/v460-ai-report.png"

        # 차트 캡처 PNG (그림·매물대 포함)
        await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); c.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(600)
        png2 = await pg.evaluate(PIXEL_CHECK, "chart")
        if png2:
            open(os.path.join(OUT, "v460-chart-report.png"), "wb").write(base64.b64decode(png2["url"].split(",", 1)[1]))
            R["chart_png"] = {k: v for k, v in png2.items() if k != "url"}
            R["chart_png"]["path"] = "screenshots/v460-chart-report.png"
        await pg.screenshot(path=os.path.join(OUT, "v460-chart-390x844.png"))
        R["overflow_chart"] = await pg.evaluate(OVERFLOW)

        # 그림 복원 — 닫았다 다시 열기
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => openSheet('samsung')")
        await pg.wait_for_timeout(4000)
        R["draw_restored"] = await pg.evaluate("() => CH.drawList.map(d => d.k)")
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(600)
        # 새로고침 뒤에도 저장된 그림이 그대로 (localStorage ml.drawings.1)
        await pg.reload(wait_until="load")
        await pg.wait_for_timeout(3000)
        await pg.evaluate("() => openSheet('samsung')")
        await pg.wait_for_timeout(5000)
        R["draw_after_reload"] = await pg.evaluate("() => CH.drawList.map(d => d.k)")
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(800)

        # ───── 4) 새로고침 후 보던 탭 유지 ─────
        await pg.evaluate("() => setNav('news')")
        await pg.wait_for_timeout(1200)
        await pg.reload(wait_until="load")
        await pg.wait_for_timeout(3500)
        R["reload_news"] = await pg.evaluate("""() => ({ nav: state.nav, newsShown: !document.querySelector('#view-news').hidden,
                                                     marketShown: !document.querySelector('#view-market').hidden, url: location.search })""")
        await pg.screenshot(path=os.path.join(OUT, "v460-reload-news-390x844.png"))

        await pg.evaluate("() => { setNav('market'); selectTab('fut'); }")
        await pg.wait_for_timeout(1500)
        await pg.reload(wait_until="load")
        await pg.wait_for_timeout(4000)
        R["reload_fut"] = await pg.evaluate("""() => ({ nav: state.nav, tab: state.tab, url: location.search,
                                                     tabsOn: (document.querySelector('#tabs .tab.on')||{}).textContent })""")
        await pg.screenshot(path=os.path.join(OUT, "v460-reload-fut-390x844.png"))
        R["overflow_fut"] = await pg.evaluate(OVERFLOW)

        R["js_errors"] = errs
        await b.close()
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    t0 = time.time()
    asyncio.run(main())
    print("elapsed", round(time.time() - t0, 1), "s")

#!/usr/bin/env python3
"""v4.7.0 라이브/로컬 검증 — 390×844 모바일.

  1) 하단 5탭(홈·시장·캘린더·뉴스·도구) + 🏠 홈(전광판·퀵보드·관심종목·오늘 일정·속보)
  2) 📅 캘린더 인베스팅 실시간 — 22:15 ECB 실제 값
  3) 화면별 📷 전용 캡처 — 홈 / 시장(선물) / 캘린더 / 뉴스 (상단 파란선 없음 · 하단 #60A5FA 링크)
  4) 그리기 — 수평선 '끌다가 손 뗄 때 확정' · 기존 도형 선택 · 핸들/몸통 끌기 수정 · 선택 삭제 · 저장
  5) 매물대 왼쪽 배치(일반·AI) · AI 기술적 차트(거래량·범례·축 태그) + 리포트 PNG
  6) 가로 넘침 0px · JS 예외 0건

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v470.py                 # 라이브
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v470.py --local         # 로컬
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
      let p = el.parentElement, clipped = false;
      while (p && p !== document.body) {
        const pcs = getComputedStyle(p);
        if (['auto', 'scroll', 'hidden', 'clip'].includes(pcs.overflowX)) { clipped = true; break; }
        p = p.parentElement;
      }
      if (clipped) continue;
      bad.push({ tag: el.tagName, cls: String(el.className).slice(0, 40), id: el.id,
                 right: Math.round(r.right), left: Math.round(r.left) });
    }
  }
  return { vw, docW: document.documentElement.scrollWidth, bad: bad.slice(0, 8) };
}"""

# 필터 없이 화면별 캡처를 직접 만들어 PNG 로 저장 + 규격 픽셀 검사
CAP_MAKE = """async (kind) => {
  const f = { home: capHomeImage, market: capMarketImage, cal: capCalImage, news: capNewsImage }[kind];
  if (!f) return null;
  const o = await f();
  if (!o || !o.cv) return null;
  const c = o.cv, ctx = c.getContext('2d'), W = c.width, H = c.height;
  const isAccent = (r,g,b) => b > 140 && b > r + 40 && g < b - 20;
  const isLink = (r,g,b) => Math.abs(r-96) < 55 && Math.abs(g-165) < 60 && Math.abs(b-250) < 40;
  const top = ctx.getImageData(0, 0, W, Math.max(2, Math.round(H * 0.012))).data;
  let topAccent = 0;
  for (let i = 0; i < top.length; i += 4) if (isAccent(top[i], top[i+1], top[i+2])) topAccent++;
  const bandH = Math.max(8, Math.round(H * 0.12));
  const bot = ctx.getImageData(0, H - bandH, W, bandH).data;
  let link = 0, linkRight = 0, linkX0 = 1e9, linkX1 = -1;
  for (let i = 0; i < bot.length; i += 4) {
    if (isLink(bot[i], bot[i+1], bot[i+2])) {
      link++;
      const x = ((i / 4) % W);
      if (x < linkX0) linkX0 = x; if (x > linkX1) linkX1 = x;
      if (x > W * 0.55) linkRight++;
    }
  }
  return { w: W, h: H, name: o.name, text: o.text, topAccent, link, linkRight, linkX0, linkX1,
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


def save_png(res, fname):
    if not res or not res.get("url"):
        return None
    raw = base64.b64decode(res["url"].split(",", 1)[1])
    path = os.path.join(OUT, fname)
    open(path, "wb").write(raw)
    return "screenshots/" + fname


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8896)
    a = ap.parse_args()
    base = a.base
    if a.local:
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
        await pg.wait_for_timeout(4500)
        R["version"] = await pg.evaluate("() => VERSION")

        # ───── 1) 5탭 + 홈 ─────
        R["tabs"] = await pg.evaluate("() => [...document.querySelectorAll('#tabbar button')].map(b => b.innerText.trim())")
        R["home"] = await pg.evaluate("""() => ({
          nav: state.nav, shown: !document.querySelector('#view-home').hidden,
          ticker: document.querySelectorAll('#hTkTrack .tk-i').length / 2,
          tickerText: (document.querySelector('#hTkTrack .tk-i') || {}).innerText || '',
          quick: document.querySelectorAll('#hQuick .qc').length,
          quickSpark: [...document.querySelectorAll('#hQuick .q-sp svg')].length,
          watch: document.querySelectorAll('#hWatch .hrow').length,
          cal: document.querySelectorAll('#hCal .hrow').length,
          news: document.querySelectorAll('#hNews .hrow').length,
          calFirst: (document.querySelector('#hCal .hrow') || {}).innerText || '',
          newsFirst: (document.querySelector('#hNews .hrow') || {}).innerText || ''
        })""")
        await pg.screenshot(path=os.path.join(OUT, "v470-home-390x844.png"))
        R["overflow_home"] = await pg.evaluate(OVERFLOW)

        # 전광판이 실제로 흐르는지 (transform 이 시간에 따라 변하는지)
        t0 = await pg.evaluate("() => getComputedStyle(document.querySelector('#hTkTrack')).transform")
        await pg.wait_for_timeout(1200)
        t1 = await pg.evaluate("() => getComputedStyle(document.querySelector('#hTkTrack')).transform")
        R["ticker_moving"] = (t0 != t1)
        # 전광판 탭 → 상세 시트
        await pg.evaluate("() => document.querySelector('#hTkTrack .tk-i').click()")
        await pg.wait_for_timeout(1500)
        R["ticker_tap_sheet"] = await pg.evaluate("() => ({ open: !document.querySelector('#sheet').hidden, head: (document.querySelector('.d-name')||{}).innerText || '' })")
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(500)
        # 홈 캡처 (버튼 경로)
        await pg.evaluate("() => document.querySelector('#capBtn').click()")
        await pg.wait_for_timeout(2500)
        R["cap_modal_home"] = await pg.evaluate("""() => ({
          open: !document.querySelector('#capModal').hidden,
          meta: (document.querySelector('#capMeta')||{}).textContent || '',
          alt: (document.querySelector('#capImg')||{}).alt || ''
        })""")
        await pg.screenshot(path=os.path.join(OUT, "v470-cap-modal-390x844.png"))
        await pg.evaluate("() => closeCapModal()")
        await pg.wait_for_timeout(400)

        # ───── 2) 캘린더 실시간 ─────
        await pg.evaluate("() => setNav('calendar')")
        for _ in range(24):
            await pg.wait_for_timeout(700)
            if await pg.evaluate("() => !!(window.INV && INV.data && INV.data.length)"):
                break
        R["inv"] = await pg.evaluate("() => ({ n: (INV.data||[]).length, fired: INV.fired, err: INV.err, hit: CAL.invHit, added: CAL.invAdded })")
        R["cal_ecb"] = await pg.evaluate("""() => (CAL.data || []).filter(e => e.time === '22:15' && e.country === 'EUR')
          .map(e => [e.time, e.title, e.previous, e.forecast, e.actual])""")
        R["cal_view_ecb"] = await pg.evaluate("""() => [...document.querySelectorAll('#calBody .cev')]
          .filter(r => r.innerText.includes('22:15')).map(r => r.innerText.replace(/\\s+/g,' ').trim()).slice(0,4)""")
        R["cal_sum"] = await pg.evaluate("() => (document.querySelector('#calSum')||{}).textContent")
        await pg.evaluate("() => { const b = document.querySelector('#calChips [data-calf=high]'); if (b) b.click(); }")
        await pg.wait_for_timeout(700)
        R["cal_high_filter"] = await pg.evaluate("() => ({ filter: CAL.filter, rows: document.querySelectorAll('#calBody .cev').length })")
        await pg.evaluate("() => scrollTo(0,0)")
        await pg.screenshot(path=os.path.join(OUT, "v470-calendar-390x844.png"))
        R["overflow_cal"] = await pg.evaluate(OVERFLOW)

        # ───── 3) 화면별 캡처 ─────
        R["caps"] = {}
        for kind, fname in [("cal", "v470-cap-calendar.png"), ("news", "v470-cap-news.png"),
                            ("home", "v470-cap-home.png"), ("market", "v470-cap-market.png")]:
            if kind == "news":
                await pg.evaluate("() => setNav('news')")
                await pg.wait_for_timeout(2500)
                await pg.evaluate("() => { const b = document.querySelector('#newsChips [data-ncat=brk]'); if (b) b.click(); }")
                await pg.wait_for_timeout(800)
            if kind == "market":
                await pg.evaluate("() => { selectTab('fut'); }")
                await pg.wait_for_timeout(1800)
            if kind == "home":
                await pg.evaluate("() => setNav('home')")
                await pg.wait_for_timeout(1500)
            res = await pg.evaluate(CAP_MAKE, kind)
            info = {k: v for k, v in (res or {}).items() if k not in ("url", "text")}
            if res:
                info["text"] = res.get("text")
                info["path"] = save_png(res, fname)
            R["caps"][kind] = info
        # 버튼 경로도 화면별로 확인 (뉴스·시장·캘린더에서 #capBtn → 모달 alt 파일명)
        btn = {}
        for nav, label in [("news", "news"), ("market", "market"), ("calendar", "cal")]:
            await pg.evaluate(f"(n) => setNav(n)", nav)
            await pg.wait_for_timeout(2200)
            await pg.evaluate("() => document.querySelector('#capBtn').click()")
            await pg.wait_for_timeout(2200)
            btn[label] = await pg.evaluate("() => ({ alt: (document.querySelector('#capImg')||{}).alt || '', open: !document.querySelector('#capModal').hidden })")
            await pg.evaluate("() => closeCapModal()")
            await pg.wait_for_timeout(300)
        R["cap_btn"] = btn
        await pg.evaluate("() => setNav('news')")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=os.path.join(OUT, "v470-news-390x844.png"))
        R["overflow_news"] = await pg.evaluate(OVERFLOW)

        # ───── 4) 그리기 — 끌어서 확정 · 선택 · 이동 ─────
        await pg.evaluate("() => { setNav('market'); selectTab('stk'); openSheet('samsung'); }")
        await pg.wait_for_timeout(6500)
        R["chart"] = await pg.evaluate("() => ({ bars: CH.candles.length, range: CH.range })")
        await pg.evaluate("() => { localStorage.removeItem('ml.drawings.1'); CH.drawings = {}; drawLoad(CH.item); }")
        # 도구 모음을 먼저 펼쳐 레이아웃을 고정한 다음 차트 위치를 잰다 (펼치면 차트가 아래로 밀린다)
        await pg.evaluate("() => { const b = document.getElementById('drawBtn'); if (document.getElementById('chartDraw').hidden) b.click(); }")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); c.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(700)
        box = await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); const r = c.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        R["chart_box"] = {k: round(v, 1) for k, v in box.items()}
        await pg.evaluate("() => drawToolSet('hline')")
        await pg.wait_for_timeout(300)
        # 수평선: 누른 뒤 끌어 내리고(미리보기) → 손 뗄 때 확정
        y1 = box["y"] + box["h"] * 0.30
        y2 = box["y"] + box["h"] * 0.62
        await pg.mouse.move(box["x"] + box["w"] * 0.5, y1)
        await pg.mouse.down()
        await pg.mouse.move(box["x"] + box["w"] * 0.55, y2, steps=8)
        await pg.wait_for_timeout(250)
        R["hline_preview"] = await pg.evaluate("() => ({ list: CH.drawList.length, prevV: CH.drawPrev ? +CH.drawPrev.v.toFixed(2) : null })")
        vPrev = R["hline_preview"]["prevV"]
        await pg.mouse.up()
        await pg.wait_for_timeout(500)
        R["hline_after_up"] = await pg.evaluate("""() => ({
          list: CH.drawList.length, kind: (CH.drawList[0]||{}).k, v: (CH.drawList[0]||{}).v,
          stored: (() => { try { const j = JSON.parse(localStorage.getItem('ml.drawings.1')||'{}'); return (j['samsung']||[]).length; } catch(e) { return -1; } })()
        })""")
        R["hline_committed_at_release"] = (R["hline_after_up"]["list"] == 1 and vPrev is not None
                                           and abs((R["hline_after_up"]["v"] or 0) - vPrev) < (abs(vPrev) * 0.001 + 1e-6))
        await pg.screenshot(path=os.path.join(OUT, "v470-draw-hline-390x844.png"))

        # 기존 도형 선택 — 일반 모드(도구 off)에서 선 근처 탭
        await pg.evaluate("() => drawToolOff()")
        await pg.wait_for_timeout(400)
        box = await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); const r = c.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        vLine = R["hline_after_up"]["v"]
        yLine = await pg.evaluate("""(v) => { const g = CH.geo; return g.padT + (1 - (v - g.lo) / (g.hi - g.lo)) * g.priceH; }""", vLine)
        R["sel_click"] = None
        await pg.mouse.click(box["x"] + box["w"] * 0.4, box["y"] + yLine)
        await pg.wait_for_timeout(500)
        R["sel_click"] = await pg.evaluate("() => ({ sel: CH.drawSel, drag: !!CH.drawDrag, barOpen: !document.getElementById('chartDraw').hidden, delOn: !document.getElementById('drawDelSel').disabled })")
        await pg.mouse.move(3, 3)
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=os.path.join(OUT, "v470-draw-selected-390x844.png"))
        # 몸통 끌어 이동
        await pg.mouse.move(box["x"] + box["w"] * 0.4, box["y"] + yLine)
        await pg.mouse.down()
        await pg.mouse.move(box["x"] + box["w"] * 0.4, box["y"] + yLine + 34, steps=8)
        await pg.mouse.up()
        await pg.wait_for_timeout(500)
        R["move"] = await pg.evaluate("""() => ({
          before: arguments0, v: (CH.drawList[0]||{}).v, sel: CH.drawSel,
          stored: (() => { try { const j = JSON.parse(localStorage.getItem('ml.drawings.1')||'{}'); return (j['samsung']||[])[0].v; } catch(e) { return null; } })()
        })""".replace("arguments0", str(vLine)))
        R["moved_down"] = (R["move"]["v"] is not None and vLine is not None and R["move"]["v"] < vLine)
        R["move_saved"] = (R["move"]["stored"] is not None and abs((R["move"]["stored"] or 0) - (R["move"]["v"] or 0)) < 1e-6)

        # 두 점 도형 — 한 번 끌어서 긋고 손 뗄 때 확정
        await pg.evaluate("() => drawToolSet('trend')")
        await pg.wait_for_timeout(250)
        await pg.mouse.move(box["x"] + box["w"] * 0.25, box["y"] + box["h"] * 0.70)
        await pg.mouse.down()
        await pg.mouse.move(box["x"] + box["w"] * 0.55, box["y"] + box["h"] * 0.45, steps=8)
        await pg.mouse.move(box["x"] + box["w"] * 0.85, box["y"] + box["h"] * 0.30, steps=8)
        await pg.mouse.up()
        await pg.wait_for_timeout(500)
        R["trend_drag"] = await pg.evaluate("() => CH.drawList.map(d => d.k)")
        # 수직선 미리보기 → 확정
        await pg.evaluate("() => drawToolSet('vline')")
        await pg.wait_for_timeout(250)
        await pg.mouse.move(box["x"] + box["w"] * 0.62, box["y"] + box["h"] * 0.86)
        await pg.mouse.down()
        await pg.mouse.move(box["x"] + box["w"] * 0.80, box["y"] + box["h"] * 0.86, steps=6)
        await pg.wait_for_timeout(200)
        R["vline_preview"] = await pg.evaluate("() => ({ list: CH.drawList.length, prevT: CH.drawPrev ? CH.drawPrev.t : null })")
        await pg.mouse.up()
        await pg.wait_for_timeout(400)
        R["vline_after"] = await pg.evaluate("() => ({ list: CH.drawList.length, kinds: CH.drawList.map(d => d.k) })")
        # 선택 삭제
        await pg.evaluate("() => { CH.drawSel = CH.drawList.length - 1; syncDrawUI(); }")
        await pg.wait_for_timeout(200)
        before = await pg.evaluate("() => CH.drawList.length")
        await pg.evaluate("() => document.querySelector('#drawDelSel').click()")
        await pg.wait_for_timeout(500)
        R["del_sel"] = await pg.evaluate("""() => ({ before: %d, after: CH.drawList.length, sel: CH.drawSel,
          stored: (() => { try { const j = JSON.parse(localStorage.getItem('ml.drawings.1')||'{}'); return (j['samsung']||[]).length; } catch(e) { return -1; } })() })""" % before)
        await pg.mouse.move(3, 3)
        await pg.wait_for_timeout(250)
        await pg.screenshot(path=os.path.join(OUT, "v470-draw-tools-390x844.png"))
        R["overflow_chart"] = await pg.evaluate(OVERFLOW)

        # 매물대 왼쪽 배치 (일반 차트)
        await pg.evaluate("() => { if (!CH.ind.profile) document.querySelector('#chartInd [data-ind=profile]').click(); }")
        await pg.wait_for_timeout(700)
        R["profile_left"] = await pg.evaluate("""() => {
          const cv = document.getElementById('chartCanvas'), ctx = cv.getContext('2d');
          const dpr = cv.width / cv.clientWidth;
          const g = CH.geo; if (!g) return null;
          const y0 = Math.round((g.padT + g.priceH * 0.45) * dpr), h = Math.round(g.priceH * 0.1 * dpr);
          const left = ctx.getImageData(0, y0, Math.round(g.plotW * 0.30 * dpr), h).data;
          const right = ctx.getImageData(Math.round((g.padL + g.plotW * 0.70) * dpr), y0, Math.round(g.plotW * 0.30 * dpr), h).data;
          const lum = (d) => { let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] + d[i+1] + d[i+2]; return s / (d.length / 4) / 3; };
          return { leftLum: +lum(left).toFixed(2), rightLum: +lum(right).toFixed(2) };
        }""")
        await pg.mouse.move(3, 3)
        await pg.wait_for_timeout(250)
        await pg.screenshot(path=os.path.join(OUT, "v470-profile-left-390x844.png"))

        # ───── 5) AI 기술적 차트 ─────
        await pg.evaluate("() => { const o = document.querySelector('#aiRun'); if (o) o.click(); }")
        for _ in range(30):
            await pg.wait_for_timeout(1000)
            if await pg.evaluate("() => !!(window.AI && AI.res && !AI.busy)"):
                break
        R["ai"] = await pg.evaluate("""() => {
          const r = AI.res; if (!r) return null;
          const cv = document.querySelector('#aiTechCv');
          return { overall: r.overall, tech: r.tech ? { n: r.tech.win.length, poc: r.tech.poc } : null,
                   canvas: cv ? { w: cv.width, h: cv.height } : null };
        }""")
        await pg.evaluate("() => { const o = document.querySelector('.ai-tech'); if (o) o.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(900)
        await pg.screenshot(path=os.path.join(OUT, "v470-ai-tech-390x844.png"))
        ai_png = await pg.evaluate("""() => {
          const cv = document.querySelector('#aiTechCv');
          if (!cv) return null;
          const ctx = cv.getContext('2d');
          const W = cv.width, H = cv.height;
          const volTop = Math.round(H * 0.80);
          const band = ctx.getImageData(0, volTop, W, H - volTop).data;
          let painted = 0;
          for (let i = 3; i < band.length; i += 4) if (band[i] > 0) painted++;
          return { w: W, h: H, url: cv.toDataURL('image/png'), volPainted: painted };
        }""")
        if ai_png:
            open(os.path.join(OUT, "v470-ai-tech.png"), "wb").write(base64.b64decode(ai_png["url"].split(",", 1)[1]))
            R["ai_png"] = {k: v for k, v in ai_png.items() if k != "url"}
        # 리포트 PNG
        rep = await pg.evaluate("() => { const o = capAiImage(); return o && o.cv ? { w: o.cv.width, h: o.cv.height, url: o.cv.toDataURL('image/png') } : null; }")
        if rep:
            open(os.path.join(OUT, "v470-ai-report.png"), "wb").write(base64.b64decode(rep["url"].split(",", 1)[1]))
            R["ai_report"] = {"w": rep["w"], "h": rep["h"], "path": "screenshots/v470-ai-report.png"}
        await pg.evaluate("() => { document.querySelectorAll('.ai-close,#aiClose').forEach(b => b.click()); }")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(600)

        # ───── 5b) 홈 다국어(ko/en/zh/ja) ─────
        R["lang"] = {}
        for lang in ("en", "zh", "ja"):
            await pg.goto(base + "?lang=" + lang + "&nav=home", wait_until="load")
            await pg.wait_for_timeout(3500)
            R["lang"][lang] = await pg.evaluate("""() => ({
              tabs: [...document.querySelectorAll('#tabbar button')].map(b => b.innerText.trim()),
              heads: [...document.querySelectorAll('#view-home .hm-h b')].map(b => b.innerText.trim()),
              quick: (document.querySelector('#hQuick .q-nm') || {}).innerText || '',
              nav: state.nav
            })""")
            await pg.screenshot(path=os.path.join(OUT, f"v470-home-{lang}-390x844.png"))
            R["overflow_" + lang] = await pg.evaluate(OVERFLOW)
        await pg.goto(base + "?nav=home", wait_until="load")
        await pg.wait_for_timeout(2500)

        # ───── 6) 새로고침 유지 + 넘침/오류 ─────
        await pg.evaluate("() => setNav('home')")
        await pg.wait_for_timeout(1200)
        await pg.reload(wait_until="load")
        await pg.wait_for_timeout(4000)
        R["reload_home"] = await pg.evaluate("() => ({ nav: state.nav, url: location.search, homeShown: !document.querySelector('#view-home').hidden })")
        await pg.evaluate("() => { setNav('market'); selectTab('fut'); }")
        await pg.wait_for_timeout(1500)
        await pg.reload(wait_until="load")
        await pg.wait_for_timeout(4500)
        R["reload_fut"] = await pg.evaluate("() => ({ nav: state.nav, tab: state.tab, tabsOn: (document.querySelector('#tabs .tab.on')||{}).textContent })")
        R["overflow_fut"] = await pg.evaluate(OVERFLOW)
        await pg.screenshot(path=os.path.join(OUT, "v470-market-fut-390x844.png"))
        R["js_errors"] = errs
        R["net_fails"] = await pg.evaluate("() => (window.__netFails||[]).slice(0, 8)")
        await b.close()
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    t0 = time.time()
    asyncio.run(main())
    print("elapsed", round(time.time() - t0, 1), "s")

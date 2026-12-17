#!/usr/bin/env python3
"""v4.7.1 라이브/로컬 검증 — 390×844 모바일.

  1) 🏠 홈 · 📊 실시간 투자자 매매동향 카드(코스피·코스닥 개인/외국인/기관 억원 + 게이지 + 기준일)
     — 값이 네이버 지수 trend API 와 일치하는지, 25초 자동 갱신이 도는지
  2) 삼성전자(005930) 상세 시트 · 📊 투자자별 매매동향 표(최근 10거래일 · 종가/개인/외국인/기관/외인%)
     — 값이 stock trend API 와 일치, 가로 넘침 0px
  3) 홈 📷 캡처 PNG 에 코스피·코스닥 매매동향 블록 포함(빨강·파랑 게이지 픽셀 존재, 상단 파란선 없음, 하단 링크)
  4) ko/en/zh/ja 라벨, 가로 넘침 0px, JS 예외 0건 → screenshots/v471-*.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v471.py            # 라이브
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v471.py --local    # 로컬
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

CAP_HOME = """(withTrend) => {
  const keep = MKT_TREND.data;
  if (!withTrend) MKT_TREND.data = null;
  const o = capHomeImage();
  MKT_TREND.data = keep;
  if (!o || !o.cv) return null;
  const c = o.cv, ctx = c.getContext('2d'), W = c.width, H = c.height;
  const isAccent = (r,g,b) => b > 140 && b > r + 40 && g < b - 20;
  const isLink = (r,g,b) => Math.abs(r-96) < 55 && Math.abs(g-165) < 60 && Math.abs(b-250) < 40;
  const isRed = (r,g,b) => r > 170 && g < 120 && b < 120;
  const isBlue = (r,g,b) => b > 170 && r < 110 && g < 150;
  const top = ctx.getImageData(0, 0, W, Math.max(2, Math.round(H * 0.012))).data;
  let topAccent = 0;
  for (let i = 0; i < top.length; i += 4) if (isAccent(top[i], top[i+1], top[i+2])) topAccent++;
  const bandH = Math.max(8, Math.round(H * 0.12));
  const bot = ctx.getImageData(0, H - bandH, W, bandH).data;
  let link = 0, linkRight = 0;
  for (let i = 0; i < bot.length; i += 4) {
    if (isLink(bot[i], bot[i+1], bot[i+2])) {
      link++;
      const x = ((i / 4) % W);
      if (x > W * 0.55) linkRight++;
    }
  }
  /* 본문 전체에서 게이지 빨강/파랑 픽셀 세기 (상단 20%·하단 20% 제외) */
  const y0 = Math.round(H * 0.18), hh = Math.round(H * 0.62);
  const mid = ctx.getImageData(0, y0, W, hh).data;
  let red = 0, blue = 0;
  for (let i = 0; i < mid.length; i += 4) {
    if (isRed(mid[i], mid[i+1], mid[i+2])) red++;
    if (isBlue(mid[i], mid[i+1], mid[i+2])) blue++;
  }
  return { w: W, h: H, name: o.name, text: o.text, topAccent, link, linkRight, red, blue,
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
    ap.add_argument("--port", type=int, default=8897)
    ap.add_argument("--skip-refresh", action="store_true")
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
        errs, fails = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("requestfailed", lambda r: fails.append(r.url[:120]))
        await pg.goto(base, wait_until="load")
        await pg.wait_for_timeout(4500)
        R["version"] = await pg.evaluate("() => VERSION")
        await pg.evaluate("() => setNav('home')")
        for _ in range(20):
            await pg.wait_for_timeout(700)
            if await pg.evaluate("() => !!(MKT_TREND.data)"):
                break
        R["api"] = await pg.evaluate("""async () => {
          const k = await cfGetJSON('https://m.stock.naver.com/api/index/KOSPI/trend', 9000);
          const d = await cfGetJSON('https://m.stock.naver.com/api/index/KOSDAQ/trend', 9000);
          const f = await cfGetJSON('https://m.stock.naver.com/api/index/FUT/trend', 9000);
          return { kospi: k, kosdaq: d, fut: f };
        }""")
        R["card"] = await pg.evaluate("""() => {
          const box = document.querySelector('#hTrend');
          const markets = [...box.querySelectorAll('.trm')].map(m => ({
            name: (m.querySelector('.trm-h b') || {}).innerText || '',
            code: (m.querySelector('.trm-h span') || {}).innerText || '',
            rows: [...m.querySelectorAll('.trm-r')].map(r => ({
              k: (r.querySelector('.trm-k') || {}).innerText || '',
              v: (r.querySelector('.trm-v') || {}).innerText || '',
              cls: (r.querySelector('.trm-v') || {}).className || '',
              bars: r.querySelectorAll('.trg i').length,
              w: (() => { const i = r.querySelector('.trg i'); return i ? +parseFloat(i.style.width).toFixed(1) : 0; })(),
            })),
          }));
          const secs = [...document.querySelectorAll('#view-home .hm-sec')].map(s => (s.querySelector('.hm-h b') || {}).innerText || '');
          return { markets, date: (document.querySelector('#hTrendDate') || {}).innerText || '',
                   unit: (document.querySelector('#hTrendSec .hm-unit') || {}).innerText || '',
                   order: secs, at: MKT_TREND.at, err: MKT_TREND.err,
                   cardTop: Math.round(box.getBoundingClientRect().top),
                   quickBottom: Math.round(document.querySelector('#hQuick').getBoundingClientRect().bottom) };
        }""")
        # 값 일치 검증 (문자열 → 숫자, '+8,578' / '-4,618')
        def num(s):
            try:
                return float(str(s).replace(",", "").replace("+", ""))
            except Exception:
                return None
        api = R["api"]
        card = R["card"]
        mism = []
        for idx, key in [(0, "kospi"), (1, "kosdaq"), (2, "fut")]:
            want = [api[key].get("personalValue"), api[key].get("foreignValue"), api[key].get("institutionalValue")]
            got = [r["v"] for r in card["markets"][idx]["rows"]] if idx < len(card["markets"]) else []
            for w, g in zip(want, got):
                if num(w) != num(g):
                    mism.append({"market": key, "api": w, "card": g})
        R["home_values_match"] = (len(card["markets"]) == 3 and not mism)
        R["home_mismatch"] = mism
        R["home_date_match"] = (card["date"].replace(".", "").replace(".", "") == str(api["kospi"].get("bizdate", "")))
        R["home_below_quickboard"] = card["cardTop"] > card["quickBottom"]
        R["home_auto_at"] = card["at"]
        await pg.screenshot(path=os.path.join(OUT, "v471-home-390x844.png"))
        R["overflow_home"] = await pg.evaluate(OVERFLOW)

        # 25초 자동 갱신 (워커 캐시 20초)
        if not a.skip_refresh:
            at0 = card["at"]
            await pg.wait_for_timeout(26500)
            R["refresh"] = await pg.evaluate("() => ({ at: MKT_TREND.at, busy: MKT_TREND.busy })")
            R["refresh_worked"] = bool(R["refresh"]["at"] and at0 and R["refresh"]["at"] > at0)
            R["refresh_card_alive"] = await pg.evaluate("() => document.querySelectorAll('#hTrend .trm-r').length")

        # ───── 2) 삼성전자 상세 — 투자자별 매매동향 표 ─────
        await pg.evaluate("() => { setNav('market'); selectTab('stk'); openSheet('samsung'); }")
        for _ in range(24):
            await pg.wait_for_timeout(700)
            if await pg.evaluate("() => !!document.querySelector('#dTrendSec table, #dTrendSec .trfail')"):
                break
        for _ in range(12):
            if await pg.evaluate("() => !!document.querySelector('#dTrendSec table')"):
                break
            await pg.wait_for_timeout(800)
        R["trend_api"] = await pg.evaluate("""async () => {
          const j = await cfGetJSON('https://m.stock.naver.com/api/stock/005930/trend', 9000);
          return (Array.isArray(j) ? j : []).slice(0, 10).map(x => [x.bizdate, x.closePrice,
            x.individualPureBuyQuant, x.foreignerPureBuyQuant, x.organPureBuyQuant, x.foreignerHoldRatio]);
        }""")
        R["sheet_trend"] = await pg.evaluate("""() => {
          const sec = document.querySelector('#dTrendSec');
          if (!sec) return null;
          const tb = sec.querySelector('table');
          const head = tb ? [...tb.querySelectorAll('th')].map(t => t.innerText.trim()) : [];
          const rows = tb ? [...tb.querySelectorAll('tbody tr')].map(tr => [...tr.querySelectorAll('td')].map(td => ({
            t: td.innerText.trim(), cls: td.className }))) : [];
          const chips = [...sec.querySelectorAll('.trchip')].map(c => c.innerText.replace(/\\s+/g, ' ').trim());
          return { head, rows, chips, hasTable: !!tb,
                   after: (() => { const a = document.querySelector('#aiCard'); if (!a || !sec) return null;
                     return sec.getBoundingClientRect().top >= a.getBoundingClientRect().bottom - 1; })(),
                   scrollW: tb ? tb.scrollWidth : 0, clientW: tb ? tb.clientWidth : 0,
                   secScrollW: sec.scrollWidth, secClientW: sec.clientWidth };
        }""")
        st = R["sheet_trend"] or {}
        rows = st.get("rows") or []
        R["sheet_rows"] = len(rows)
        R["sheet_cols"] = len(st.get("head") or [])
        # 첫 행 = 가장 최근 거래일 → API 첫 항목과 개인/외국인/기관 부호가 맞는지
        def sign_of(s):
            s = str(s).strip()
            return 0 if s in ("", "–") else (-1 if s.startswith("-") else (1 if s.startswith("+") else 0))
        ok_order, diffs = True, []
        if rows and R["trend_api"]:
            for (d, api_row) in [(rows[0], R["trend_api"][0])] if R["trend_api"] else []:
                for k, api_v in zip((2, 3, 4), api_row[2:5]):
                    if sign_of(d[k]["t"]) != sign_of(api_v):
                        ok_order = False
                        diffs.append({"ui": d[k]["t"], "api": api_v})
        R["sheet_sign_match"] = ok_order
        R["sheet_sign_diff"] = diffs
        R["sheet_no_hscroll"] = bool(st.get("hasTable")) and st["scrollW"] <= st["clientW"] + 1 and st["secScrollW"] <= st["secClientW"] + 1
        R["sheet_below_ai"] = st.get("after")
        R["sheet_colors"] = {"up": sum(1 for r in rows for c in r if "up" in c["cls"]),
                             "down": sum(1 for r in rows for c in r if "down" in c["cls"])}
        # ── 차트(막대) 검증 ──
        R["chart"] = await pg.evaluate('''() => {
          const cv = document.querySelector('#dTrendCv');
          if (!cv) return null;
          const dpr = Math.min(3, window.devicePixelRatio || 2);
          const cssW = cv.clientWidth, cssH = cv.clientHeight;
          const ctx = cv.getContext('2d');
          const W = cv.width, H = cv.height;
          const d = ctx.getImageData(0, 0, W, H).data;
          const near = (r,g,b, t) => Math.abs(r-t[0])<26 && Math.abs(g-t[1])<26 && Math.abs(b-t[2])<26;
          const yellow=[251,191,36], rose=[246,70,93], sky=[56,189,248];
          let y=0, r=0, s=0;
          for (let i=0;i<d.length;i+=4){ if(d[i+3]<200) continue;
            if(near(d[i],d[i+1],d[i+2],yellow)) y++;
            else if(near(d[i],d[i+1],d[i+2],rose)) r++;
            else if(near(d[i],d[i+1],d[i+2],sky)) s++; }
          /* 0선 — 0선 높이(위 10 + plotH/2) 부근에서 가장 길게 이어진 가로선 */
          const zeroCss = 10 + (132 - 10 - 18) / 2, zeroY = Math.round(zeroCss * dpr);
          let best = 0;
          for (let yy = zeroY-4; yy <= zeroY+4; yy++) {
            let run = 0;
            for (let x=0;x<W;x++){ const i=(yy*W+x)*4; const s3=d[i]+d[i+1]+d[i+2];
              if (d[i+3] > 200 && s3 > 90 && s3 < 720) run++; else run = 0;
              if (run > best) best = run; }
          }
          /* 날짜 라벨 3개 폭 — 겹침 여부 */
          const f = '700 8.5px Pretendard, -apple-system, "Noto Sans KR", sans-serif';
          ctx.font = f;
          const labels = ['12.04','12.10','12.17'];
          const widths = labels.map(t => Math.round(ctx.measureText(t).width));
          return { pxW: W, pxH: H, cssW, cssH, dpr, amber: y, rose: r, sky: s, zeroRun: best,
                   labels: widths, slot: +(cssW / 10).toFixed(1),
                   legendH: Math.round((document.querySelector('#dTrendSec .trleg')||{}).getBoundingClientRect ?
                     document.querySelector('#dTrendSec .trleg').getBoundingClientRect().height : 0),
                   legendW: Math.round(document.querySelector('#dTrendSec .trleg').scrollWidth),
                   legendBoxW: Math.round(document.querySelector('#dTrendSec .trleg').clientWidth),
                   chartW: Math.round(cv.getBoundingClientRect().width) };
        }''')
        ch = R["chart"] or {}
        R["chart_ok"] = bool(ch) and ch.get("pxW") == round(ch.get("cssW", 0) * ch.get("dpr", 2)) and abs(ch.get("cssH", 0) - 132) < 1
        R["chart_three_colors"] = all((ch.get(k) or 0) > 300 for k in ("amber", "rose", "sky"))
        R["chart_zero_line"] = (ch.get("zeroRun") or 0) > (ch.get("pxW") or 1) * 0.6
        R["chart_legend_one_line"] = (ch.get("legendH") or 99) < 22 and (ch.get("legendW") or 0) <= (ch.get("legendBoxW") or 0) + 1
        R["chart_no_overlap"] = all(w < (ch.get("slot") or 0) * 2.2 for w in (ch.get("labels") or [99]))

        # 차트 + 표가 한 화면에 함께 보이게 스크롤 후 촬영
        await pg.evaluate('''() => {
          const sec = document.querySelector('#dTrendSec');
          const box = document.querySelector('#sheetScroll');
          if (!sec || !box) return;
          box.scrollTop += sec.getBoundingClientRect().top - box.getBoundingClientRect().top - 6;
        }''')
        await pg.wait_for_timeout(700)
        R["shot_fit"] = await pg.evaluate('''() => {
          const cv = document.querySelector('#dTrendCv'), tb = document.querySelector('#dTrendSec table');
          if (!cv || !tb) return null;
          const a = cv.getBoundingClientRect(), b = tb.getBoundingClientRect();
          return { canvasIn: a.top >= 0 && a.bottom <= innerHeight, tableTopIn: b.top >= 0 && b.top <= innerHeight,
                   lastRowIn: (() => { const tr = tb.querySelector('tbody tr:last-child'); if (!tr) return false;
                     const r = tr.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight; })() };
        }''')
        await pg.screenshot(path=os.path.join(OUT, "v471-sheet-trend-390x844.png"))
        el = await pg.query_selector("#dTrendSec")
        if el:
            await el.screenshot(path=os.path.join(OUT, "v471-sheet-trend-section.png"))
        R["overflow_sheet"] = await pg.evaluate(OVERFLOW)

        # 캐시 재진입(닫았다 다시 열기)에서도 차트가 그려지는지
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => openSheet('samsung')")
        await pg.wait_for_timeout(1600)
        R["chart_reopen"] = await pg.evaluate('''() => {
          const cv = document.querySelector('#dTrendCv');
          if (!cv) return null;
          const dpr = Math.min(3, window.devicePixelRatio || 2);
          return { pxW: cv.width, want: Math.round(cv.clientWidth * dpr), rows: document.querySelectorAll('#dTrendSec tbody tr').length };
        }''')

        # ── 오늘(KST) 행 '실시간' 배지 ──
        R["today_badge"] = await pg.evaluate('''() => {
          const trs = [...document.querySelectorAll('#dTrendSec tbody tr')];
          const d = new Date(Date.now() + 9 * 3600 * 1000), p = (n) => String(n).padStart(2, '0');
          const today = `${d.getUTCFullYear()}${p(d.getUTCMonth() + 1)}${p(d.getUTCDate())}`;
          const mmdd = today.slice(4, 6) + '.' + today.slice(6, 8);
          const b = document.querySelector('#dTrendSec .trlive');
          const cell = document.querySelector('#dTrendSec tbody td.d');
          return {
            badges: document.querySelectorAll('#dTrendSec .trlive').length,
            text: b ? b.innerText.trim() : '',
            row0: trs.length ? trs[0].querySelector('td.d').innerText.replace(/\s+/g, ' ').trim() : '',
            today: mmdd,
            onLatestRow: !!(b && trs.length && b.closest('tr') === trs[0]),
            othersClean: trs.slice(1).every(tr => !tr.querySelector('.trlive')),
            badgeW: b ? Math.round(b.getBoundingClientRect().width) : 0,
            cellW: cell ? Math.round(cell.getBoundingClientRect().width) : 0,
            clipped: cell ? cell.scrollWidth > cell.clientWidth + 1 : true,
          };
        }''')
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(500)

        # ───── 4b) 화면별 우측 상단 📷 캡처 버튼 ─────
        R["screen_btns"] = {}
        for sel, nav, kind, expect in [("#capHome", "home", "home", "market-live-home-"),
                                       ("#capMarket", "market", "market", "market-live-"),
                                       ("#capCal", "calendar", "cal", "market-live-calendar-"),
                                       ("#capNews", "news", "news", "market-live-news-")]:
            await pg.evaluate("(n) => setNav(n)", nav)
            await pg.wait_for_timeout(2600 if nav == "news" else 1400)
            info = await pg.evaluate('''(sel) => {
              const b = document.querySelector(sel);
              if (!b) return { found: false };
              const r = b.getBoundingClientRect();
              return { found: true, text: b.innerText.trim(), x: Math.round(r.x), y: Math.round(r.y),
                       w: Math.round(r.width), h: Math.round(r.height), vis: r.top >= 0 && r.bottom <= innerHeight + 1 && r.left >= 0 && r.right <= innerWidth + 1 };
            }''', sel)
            if info.get("found"):
                await pg.evaluate("(sel) => document.querySelector(sel).click()", sel)
                await pg.wait_for_timeout(3000)
                info["modal"] = await pg.evaluate('''() => ({ open: !document.querySelector('#capModal').hidden,
                  alt: (document.querySelector('#capImg')||{}).alt || '' })''')
                info["ok"] = bool(info["modal"]["open"] and info["modal"]["alt"].startswith(expect))
                await pg.evaluate("() => closeCapModal()")
                await pg.wait_for_timeout(400)
            R["screen_btns"][kind] = info
            R["overflow_" + kind] = await pg.evaluate(OVERFLOW)
            await pg.screenshot(path=os.path.join(OUT, f"v471-screen-{kind}-390x844.png"))

        # ── 코스피200 선물(kospi200f) 상세 — 오늘의 매매동향 ──
        await pg.evaluate("() => { closeSheet(); setNav('market'); selectTab('fut'); }")
        await pg.wait_for_timeout(1600)
        await pg.evaluate("() => openSheet('kospi200f')")
        for _ in range(18):
            await pg.wait_for_timeout(700)
            if await pg.evaluate("() => !!document.querySelector('#dTrendSec .trm-r')"):
                break
        R["fut_sheet"] = await pg.evaluate('''() => {
          const sec = document.querySelector('#dTrendSec');
          if (!sec) return null;
          const rows = [...sec.querySelectorAll('.trm-r')].map(r => ({
            k: (r.querySelector('.trm-k') || {}).innerText || '',
            v: (r.querySelector('.trm-v') || {}).innerText || '',
            cls: (r.querySelector('.trm-v') || {}).className || '',
            bars: r.querySelectorAll('.trg i').length }));
          return { rows, title: (sec.querySelector('.trsec-h b') || {}).innerText || '',
                   sub: (sec.querySelector('.trsec-h span') || {}).innerText || '',
                   note: (sec.querySelector('.trnote') || {}).innerText || '' };
        }''')
        fs = R["fut_sheet"] or {}
        fmism = []
        want = [R["api"]["fut"].get("personalValue"), R["api"]["fut"].get("foreignValue"), R["api"]["fut"].get("institutionalValue")]
        for w, r in zip(want, fs.get("rows") or []):
            if num(w) != num(r["v"]):
                fmism.append({"api": w, "ui": r["v"]})
        R["fut_values_match"] = (len(fs.get("rows") or []) == 3 and not fmism)
        R["fut_mismatch"] = fmism
        await pg.evaluate("() => { const s = document.querySelector('#dTrendSec'); if (s) s.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=os.path.join(OUT, "v471-sheet-fut-390x844.png"))
        R["overflow_fut"] = await pg.evaluate(OVERFLOW)
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(600)

        # ── AI 리포트 PNG — 화면 항목 전부 + 내용에 따른 자동 높이(1080px) ──
        await pg.evaluate("() => { setNav('market'); selectTab('stk'); openSheet('samsung'); }")
        await pg.wait_for_timeout(2500)
        await pg.evaluate("() => document.querySelector('#aiRun').click()")
        for _ in range(45):
            await pg.wait_for_timeout(1000)
            if await pg.evaluate("() => !!(window.AI && AI.res && !AI.busy)"):
                break
        R["ai"] = await pg.evaluate('''() => {
          const r = AI.res; if (!r) return null;
          return { overall: r.overall, tech: !!r.tech, parts: (r.val.parts || []).length,
                   target: r.val.target, peers: r.val.peerN, deal: (r.val.deal || []).length,
                   newsTops: (r.news.tops || []).length,
                   opLen: [aiOpinion(r).f.s1, aiOpinion(r).f.s2, aiOpinion(r).f.s3].map(aiPlain).join('').length };
        }''')
        rep = await pg.evaluate('''() => {
          const o = capAiImage();
          if (!o) return null;
          return { w: o.cv.width, h: o.cv.height, name: o.name, url: o.cv.toDataURL('image/png') };
        }''')
        if rep:
            open(os.path.join(OUT, "v471-ai-report.png"), "wb").write(base64.b64decode(rep["url"].split(",", 1)[1]))
            R["ai_report"] = {"w": rep["w"], "h": rep["h"], "path": "screenshots/v471-ai-report.png"}
        # 의견 전문이 말줄임 없이 100% 그려지는지 (줄을 다시 합쳐 원문과 비교)
        R["ai_full_text"] = await pg.evaluate('''() => {
          const r = AI.res; if (!r) return null;
          const op = aiOpinion(r), inner = 540 - 44;
          const ctx = document.createElement('canvas').getContext('2d');
          const norm = (x) => String(x).replace(/\s+/g, '');
          const res = [op.f.s1, op.f.s2, op.f.s3].map((b) => {
            const body = aiPlain(b);
            ctx.font = '650 10.2px Pretendard, -apple-system, "Noto Sans KR", sans-serif';
            const lines = capWrap(ctx, body, inner - 30);
            return { src: norm(body).length, drawn: norm(lines.join('')).length, lines: lines.length,
                     ellipsis: lines.some(l => l.includes('…')) };
          });
          /* 원문에 '…' 가 있으면(뉴스 헤드라인 인용) 그대로 나오는 것이므로 글자수 일치로만 판정한다 */
          return { secs: res, ok: res.every(x => x.src === x.drawn) };
        }''')
        # 높이 자동 — 의견을 3배로 늘리면 캔버스가 그만큼 길어져야 한다
        R["ai_autoheight"] = await pg.evaluate('''() => {
          const r = AI.res; if (!r) return null;
          const base = capAiImage(); const h0 = base.cv.height;
          const keep = window.aiOpinion;
          window.aiOpinion = (rr) => { const o = keep(rr); const f = Object.assign({}, o.f);
            f.s1 = (f.s1 || '') + ' ' + (f.s1 || '') + ' ' + (f.s1 || ''); return Object.assign({}, o, { f }); };
          const big = capAiImage(); const h1 = big.cv.height;
          window.aiOpinion = keep;
          const keepN = AI.res.news;
          AI.res.news = Object.assign({}, keepN, { tops: [] });
          const noNews = capAiImage(); const h2 = noNews.cv.height;
          AI.res.news = keepN;
          return { h0, h1, h2, grew: h1 > h0 + 100, newsRemoved: h2 < h0 };
        }''')
        await pg.evaluate("() => { const o = document.querySelector('#aiShare'); if (o) o.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(OUT, "v471-ai-screen-390x844.png"))
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(600)

        # ───── 3) 홈 캡처 PNG — 매매동향 블록(코스피·코스닥·선물 3줄) 포함 ─────
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => setNav('home')")
        await pg.wait_for_timeout(1500)
        with_t = await pg.evaluate(CAP_HOME, True)
        without = await pg.evaluate(CAP_HOME, False)
        R["cap"] = {k: v for k, v in (with_t or {}).items() if k not in ("url", "text")}
        R["cap"]["text"] = (with_t or {}).get("text")
        R["cap"]["path"] = save_png(with_t, "v471-cap-home.png")
        R["cap_without"] = {k: v for k, v in (without or {}).items() if k not in ("url", "text")}
        R["cap_fut_row"] = await pg.evaluate('''() => {
          const keep = MKT_TREND.data;
          MKT_TREND.data = Object.assign({}, keep, { fut: null });
          const a = capHomeImage();
          MKT_TREND.data = keep;
          const b = capHomeImage();
          return { h3: b.cv.height, h2: a.cv.height, diff: b.cv.height - a.cv.height };
        }''')
        R["cap_has_trend"] = bool(with_t and without and with_t["h"] > without["h"] + 40
                                  and with_t["red"] > without["red"] + 200 and with_t["blue"] > without["blue"] + 200)
        if without:
            save_png(without, "v471-cap-home-notrend.png")
        # 버튼 경로 (📷) 도 확인
        await pg.evaluate("() => document.querySelector('#capBtn').click()")
        await pg.wait_for_timeout(2600)
        R["cap_modal"] = await pg.evaluate("""() => ({ open: !document.querySelector('#capModal').hidden,
          alt: (document.querySelector('#capImg')||{}).alt || '', meta: (document.querySelector('#capMeta')||{}).textContent || '' })""")
        await pg.screenshot(path=os.path.join(OUT, "v471-cap-modal-390x844.png"))
        await pg.evaluate("() => closeCapModal()")
        await pg.wait_for_timeout(400)

        # ───── 4) 다국어 ko/en/zh/ja ─────
        R["lang"] = {}
        for lang in ("en", "zh", "ja"):
            await pg.goto(base + "?lang=" + lang + "&nav=home", wait_until="load")
            for _ in range(14):
                await pg.wait_for_timeout(600)
                if await pg.evaluate("() => !!(MKT_TREND.data)"):
                    break
            R["lang"][lang] = await pg.evaluate("""() => ({
              title: (document.querySelector('#hTrendSec .hm-h b') || {}).innerText || '',
              unit: (document.querySelector('#hTrendSec .hm-unit') || {}).innerText || '',
              labels: [...document.querySelectorAll('#hTrend .trm-k')].slice(0,3).map(e => e.innerText),
              markets: [...document.querySelectorAll('#hTrend .trm-h b')].map(e => e.innerText),
              nav: state.nav })""")
            await pg.screenshot(path=os.path.join(OUT, f"v471-home-{lang}-390x844.png"))
            R["overflow_" + lang] = await pg.evaluate(OVERFLOW)
        # 상세 표 라벨 다국어(en)
        await pg.goto(base + "?lang=en&nav=market", wait_until="load")
        await pg.wait_for_timeout(3000)
        await pg.evaluate("() => { selectTab('stk'); openSheet('samsung'); }")
        for _ in range(20):
            await pg.wait_for_timeout(800)
            if await pg.evaluate("() => !!document.querySelector('#dTrendSec table')"):
                break
        R["sheet_en"] = await pg.evaluate("""() => {
          const tb = document.querySelector('#dTrendSec table');
          return tb ? { head: [...tb.querySelectorAll('th')].map(t => t.innerText.trim()),
                        chips: [...document.querySelectorAll('#dTrendSec .trchip')].map(c => c.innerText.replace(/\\s+/g,' ').trim()),
                        title: (document.querySelector('#dTrendSec .trsec-h b') || {}).innerText || '' } : null;
        }""")
        await pg.evaluate("() => { const s = document.querySelector('#dTrendSec'); if (s) s.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(800)
        await pg.screenshot(path=os.path.join(OUT, "v471-sheet-trend-en-390x844.png"))
        await pg.evaluate("() => closeSheet()")

        # ───── 6) 뒤로가기 2회 종료 가드 (안드로이드 크롬 User Activation 보완) ─────
        pg2 = await ctx.new_page()
        errs2 = []
        pg2.on("pageerror", lambda e: errs2.append(str(e)))
        await pg2.goto(base + "?nav=home", wait_until="load")
        await pg2.wait_for_timeout(3500)
        R["back"] = {}
        R["back"]["state_at_init"] = await pg2.evaluate("() => (history.state||{}).ml || 0")
        # User Activation 없는 pushState(크롬이 건너뛰는 항목)를 흉내 — 가드 항목이 사라진 상태
        await pg2.evaluate("() => history.replaceState({ page: 'x' }, '')")
        R["back"]["after_strip"] = await pg2.evaluate("() => (history.state||{}).ml || 0")
        await pg2.keyboard.press("Tab")        # 첫 실제 입력(키다운) → 이 순간 가드를 다시 얹어야 한다
        await pg2.wait_for_timeout(400)
        R["back"]["after_gesture"] = await pg2.evaluate("() => (history.state||{}).ml || 0")
        len0 = await pg2.evaluate("() => history.length")
        await pg2.keyboard.press("Shift+Tab")  # 같은 상태에서 또 입력 — 중복 pushState 금지
        await pg2.wait_for_timeout(300)
        len1 = await pg2.evaluate("() => history.length")
        R["back"]["no_duplicate"] = (len1 == len0)
        await pg2.evaluate("() => scrollTo(0,0)")
        try:
            await pg2.go_back()
            await pg2.wait_for_timeout(600)
            R["back"]["first"] = await pg2.evaluate("() => ({ toast: (document.querySelector('#toast')||{}).textContent||'', timer: BACK_GUARD.timer > 0, ml: (history.state||{}).ml || 0 })")
            await pg2.wait_for_timeout(2400)
            R["back"]["rearmed"] = await pg2.evaluate("() => (history.state||{}).ml || 0")
            # 오버레이(상세 시트)를 열고 뒤로가기 → 시트만 닫히고 가드(ml=1) 유지
            await pg2.evaluate("() => openSheet('samsung')")
            await pg2.wait_for_timeout(1600)
            await pg2.go_back()
            await pg2.wait_for_timeout(1000)
            R["back"]["sheet_close"] = await pg2.evaluate("() => ({ sheetHidden: document.querySelector('#sheet').hidden, ml: (history.state||{}).ml || 0, timer: BACK_GUARD.timer > 0 })")
            # 2초 안의 두 번째 뒤로가기 → 가드를 얹지 않고 이탈
            await pg2.evaluate("() => scrollTo(0,0)")
            await pg2.go_back()
            await pg2.wait_for_timeout(250)
            st1 = await pg2.evaluate("() => ({ ml: (history.state||{}).ml || 0, timer: BACK_GUARD.timer > 0, url: location.href })")
            try:
                await pg2.go_back()
                await pg2.wait_for_timeout(700)
                url2 = pg2.url
                try:
                    st2 = await pg2.evaluate("() => ({ ml: (history.state||{}).ml || 0, timer: BACK_GUARD.timer > 0 })")
                except Exception:
                    st2 = {"detached": True}
                st2["url"] = url2
            except Exception as e:
                st2 = {"detached": True, "why": str(e)[:120]}
            R["back"]["second"] = {"warn": st1, "exit": st2,
                                   "rearmed_after_warn": bool(st1.get("ml") == 0 and st1.get("timer")),
                                   "left_app": bool(st2.get("detached") or "about:blank" in str(st2.get("url")) or st2.get("url", "").startswith("chrome"))}
        except Exception as e:
            R["back"]["error"] = str(e)[:200]
        try:
            await pg2.close()
        except Exception:
            pass
        R["js_errors_pg2"] = errs2
        R["js_errors"] = errs
        R["net_fails"] = [f for f in fails if "naver" in f or "worker" in f][:6]
        await b.close()
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    t0 = time.time()
    asyncio.run(main())
    print("elapsed", round(time.time() - t0, 1), "s")

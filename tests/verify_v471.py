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
          return { kospi: k, kosdaq: d };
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
        for idx, key in [(0, "kospi"), (1, "kosdaq")]:
            want = [api[key].get("personalValue"), api[key].get("foreignValue"), api[key].get("institutionalValue")]
            got = [r["v"] for r in card["markets"][idx]["rows"]] if idx < len(card["markets"]) else []
            for w, g in zip(want, got):
                if num(w) != num(g):
                    mism.append({"market": key, "api": w, "card": g})
        R["home_values_match"] = (len(card["markets"]) == 2 and not mism)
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
        await pg.evaluate("() => { const s = document.querySelector('#dTrendSec'); if (s) s.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(900)
        await pg.screenshot(path=os.path.join(OUT, "v471-sheet-trend-390x844.png"))
        R["overflow_sheet"] = await pg.evaluate(OVERFLOW)

        # ───── 3) 홈 캡처 PNG — 매매동향 블록 포함 ─────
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

        R["js_errors"] = errs
        R["net_fails"] = [f for f in fails if "naver" in f or "worker" in f][:6]
        await b.close()
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    t0 = time.time()
    asyncio.run(main())
    print("elapsed", round(time.time() - t0, 1), "s")

#!/usr/bin/env python3
"""v4.7.2 라이브/로컬 검증 — 390×844 모바일.

  1) 뉴스 목록에서 기사를 누르면 앱 안 📰 기사 상세 모달(대표 사진 + 본문 + 원문 보기)이 열리고,
     `📷 기사 카드 공유` 가 1080px PNG(제목·요약·언론사/시각·하단 링크·상단 파란선 없음)를 만든다
  2) 💾 반도체 탭 — 핵심 반도체주/지수(삼성전자·SK하이닉스·한미반도체·SOX·NVDA·MU·TSM·ASML)
     + DRAMeXchange 현물가(고/저/평균/등락률) + 항목 클릭 시 과거 차트(30일/90일/1년)
  3) 홈 매매동향 — 한투 KIS 1순위 + 네이버 폴백, 빈 값 0건, `오늘/일별/주별/월별` 탭 그래프,
     종목 상세 `누적 추세/일별 막대` 전환 + 터치 툴팁, 장 마감 뒤 `장마감` 배지
  4) ko/en/zh/ja 라벨, 가로 넘침 0px, JS 예외 0건 → screenshots/v472-*.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v472.py            # 라이브
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v472.py --local    # 로컬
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

CARD = """async () => {
  const o = await artCardImage();
  if (!o || !o.cv) return null;
  const c = o.cv, ctx = c.getContext('2d'), W = c.width, H = c.height;
  const isLink = (r,g,b) => Math.abs(r-96) < 60 && Math.abs(g-165) < 70 && Math.abs(b-250) < 45;
  const top = ctx.getImageData(0, 0, W, Math.max(2, Math.round(H * 0.008))).data;
  let topBlue = 0;
  for (let i = 0; i < top.length; i += 4) if (top[i+3] > 8 && top[i+2] > 150 && top[i+2] > top[i] + 40) topBlue++;
  const bandH = Math.max(8, Math.round(H * 0.1));
  const bot = ctx.getImageData(0, H - bandH, W, bandH).data;
  let link = 0;
  for (let i = 0; i < bot.length; i += 4) if (isLink(bot[i], bot[i+1], bot[i+2])) link++;
  return { w: W, h: H, name: o.name, text: o.text, topBlue, link, url: c.toDataURL('image/png') };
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
    with open(os.path.join(OUT, fname), "wb") as f:
        f.write(raw)
    return "screenshots/" + fname


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8899)
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    R = {"base": base}
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs, fails = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("requestfailed", lambda r: fails.append(r.url[:110]))
        await pg.goto(base, wait_until="load")
        await pg.wait_for_timeout(4000)
        R["version"] = await pg.evaluate("() => VERSION")

        # ── 1) 뉴스 → 기사 상세 모달 + 기사 카드 ─────────────────
        await pg.evaluate("() => setNav('news')")
        await pg.wait_for_timeout(6000)
        R["newsItems"] = await pg.evaluate("() => document.querySelectorAll('#newsList a.nitem').length")
        await pg.evaluate("() => { const a = document.querySelector('#newsList a.nitem'); a && a.click(); }")
        await pg.wait_for_timeout(7000)
        R["article"] = await pg.evaluate("""() => ({
          open: !document.querySelector('#artModal').hidden,
          title: (document.querySelector('#artTitle')||{}).innerText || '',
          paras: document.querySelectorAll('#artText p').length,
          hero: !document.querySelector('#artHero').hidden,
          pub: (document.querySelector('#artPub')||{}).innerText || '',
          buttons: [...document.querySelectorAll('#artModal .art-acts button')].map(b => b.innerText.trim())
        })""")
        await pg.screenshot(path=os.path.join(OUT, "v472-article-390x844.png"))
        card = await pg.evaluate(CARD)
        R["card"] = {k: v for k, v in (card or {}).items() if k != "url"}
        R["cardPath"] = save_png(card, "v472-article-card.png")
        await pg.evaluate("() => closeNewsArticle()")

        # ── 2) 💾 반도체 탭 — 종목 + DRAM 현물가 + 과거 차트 ──────
        await pg.evaluate("async () => { setNav('market'); selectTab('semi'); }")
        for _ in range(24):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("() => document.querySelectorAll('#semiDram [data-dram]').length > 0"):
                break
        R["semi"] = await pg.evaluate("""() => {
          const names = [...document.querySelectorAll('#list .row .r-name')].map(e => e.innerText.trim());
          return { rows: names, dramRows: document.querySelectorAll('#semiDram [data-dram]').length,
                   dramDate: (document.querySelector('#semiDram .dram-h span')||{}).innerText || '' };
        }""")
        await pg.screenshot(path=os.path.join(OUT, "v472-semi-390x844.png"))
        await pg.evaluate("async () => { await openDramChart('ddr5-16g-2gx8-4800-5600','DDR5 16Gb (2Gx8) 4800/5600','dram'); }")
        await pg.wait_for_timeout(2500)
        R["dram"] = await pg.evaluate("""() => ({
          open: !document.querySelector('#dramModal').hidden,
          pts: DRAM.cur ? DRAM.cur.pts.length : 0,
          ranges: [...document.querySelectorAll('#dramChips [data-drd]')].map(b => b.innerText.trim()),
          w: (document.querySelector('#dramCv')||{}).width
        })""")
        await pg.screenshot(path=os.path.join(OUT, "v472-dram-chart-390x844.png"))
        await pg.evaluate("() => { document.querySelector('#dramModal').hidden = true; document.querySelector('#dramBack').hidden = true; }")

        # ── 3) 홈 매매동향 (KIS 1순위 → 값/배지/탭) ────────────────
        await pg.evaluate("async () => { setNav('home'); await loadMktTrend(true); }")
        for _ in range(24):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("() => !!(MKT_TREND.rows && MKT_TREND.rows.kospi && MKT_TREND.rows.kospi.length)"):
                break
        R["home"] = await pg.evaluate("""() => ({
          markets: [...document.querySelectorAll('#hTrend .trm')].map(m => ({
            name: (m.querySelector('.trm-h b')||{}).innerText || '',
            badge: (m.querySelector('.trbadge')||{}).innerText || '',
            vals: [...m.querySelectorAll('.trm-v')].map(v => v.innerText)
          })),
          headBadge: (document.querySelector('#hTrendBadge')||{}).innerText || '',
          headerBadge: (document.querySelector('#hTrendBadge')||{}).className || '',
          date: (document.querySelector('#hTrendDate')||{}).innerText || '',
          tabs: [...document.querySelectorAll('#hTrend [data-trvw]')].map(b => b.innerText),
          mkts: [...document.querySelectorAll('#hTrend [data-trmk]')].map(b => b.innerText),
          rows: Object.fromEntries(Object.entries(MKT_TREND.rows||{}).map(([k,v]) => [k, v.length])),
          intra: Object.fromEntries(Object.entries(MKT_TREND.intra||{}).map(([k,v]) => [k, (v.pts||[]).length])),
          canvas: !!(document.querySelector('#hTrCv')||{}).width
        })""")
        R["api"] = await pg.evaluate("""async () => {
          const k = await mlApiJSON('/kis/trend/market?market=KOSPI&days=14', 15000);
          return { src: k.src, bizdate: k.bizdate, p: k.personalValue, f: k.foreignValue, o: k.institutionalValue, phase: k.phase };
        }""")
        await pg.screenshot(path=os.path.join(OUT, "v472-home-390x844.png"))
        el = await pg.query_selector("#hTrendSec")
        if el:
            await el.screenshot(path=os.path.join(OUT, "v472-home-trend.png"))
        # 주별 보기
        await pg.evaluate("""async () => { const b = document.querySelector('#hTrend [data-trvw=\\"week\\"]'); b && b.click(); }""")
        await pg.wait_for_timeout(9000)
        R["homeWeek"] = await pg.evaluate("""() => ({
          view: MKT_TREND.view, rows: (MKT_TREND.rows.kospi||[]).length,
          canvas: (document.querySelector('#hTrCv')||{}).width,
          groups: (document.querySelector('#hTrCv').__trSlots||[]).map(s => s.label)
        })""")
        el = await pg.query_selector("#hTrendSec")
        if el:
            await el.screenshot(path=os.path.join(OUT, "v472-home-trend-week.png"))
        await pg.evaluate("""async () => { const b = document.querySelector('#hTrend [data-trvw=\\"day\\"]'); b && b.click(); }""")
        await pg.wait_for_timeout(6000)
        R["overflowHome"] = await pg.evaluate(OVERFLOW)

        # ── 4) 종목 상세 — 누적 추세 / 일별 막대 / 툴팁 / 배지 ─────
        await pg.evaluate("async () => { openSheet('samsung'); }")
        for _ in range(30):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("() => document.querySelectorAll('#dTrendSec .trtab tbody tr').length > 0"):
                break
        R["sheet"] = await pg.evaluate("""() => ({
          rows: document.querySelectorAll('#dTrendSec .trtab tbody tr').length,
          tabs: [...document.querySelectorAll('#dTrend [data-stv]')].map(b => b.innerText),
          modes: [...document.querySelectorAll('#dTrend [data-stm]')].map(b => b.innerText),
          badges: [...document.querySelectorAll('#dTrendSec .trbadge')].map(b => b.innerText),
          src: (STK_TREND.get('005930')||{}).rows ? STK_TREND.get('005930').rows.length : 0,
          canvas: (document.querySelector('#dTrendCv')||{}).width
        })""")
        sec = await pg.query_selector("#dTrendSec")
        if sec:
            await sec.screenshot(path=os.path.join(OUT, "v472-sheet-trend.png"))
        await pg.evaluate("""() => { const b = document.querySelector('#dTrend [data-stm=\\"bar\\"]'); b && b.click(); }""")
        await pg.wait_for_timeout(900)
        R["sheetBar"] = await pg.evaluate("() => ({ mode: STK_VIEW.mode, slots: (document.querySelector('#dTrendCv').__trSlots||[]).length })")
        sec = await pg.query_selector("#dTrendSec")
        if sec:
            await sec.screenshot(path=os.path.join(OUT, "v472-sheet-trend-bar.png"))
        # 툴팁 — 캔버스 가운데를 눌렀을 때
        box = await pg.query_selector("#dTrendCv")
        if box:
            bb = await box.bounding_box()
            if bb:
                await pg.mouse.move(bb["x"] + bb["width"] * 0.5, bb["y"] + bb["height"] * 0.5)
                await pg.mouse.down()
                await pg.mouse.up()
                await pg.wait_for_timeout(350)
                R["tip"] = await pg.evaluate("""() => {
                  const t = document.querySelector('#dTrendTip');
                  return { shown: !t.hidden, text: t.innerText.replace(/\\n/g, ' ') };
                }""")
        R["overflowSheet"] = await pg.evaluate(OVERFLOW)
        await pg.evaluate("() => closeSheet()")

        # ── 5) 다국어 · 넘침 ─────────────────────────────────────
        R["langs"] = {}
        for lang in ["en", "zh", "ja"]:
            await pg.evaluate(f"() => {{ try {{ localStorage.setItem('ml.lang', '{lang}'); }} catch(_) {{}} }}")
            await pg.goto(base.rstrip("/") + f"/?lang={lang}&nav=market&cat=semi", wait_until="load")
            await pg.wait_for_timeout(4500)
            R["langs"][lang] = await pg.evaluate("""() => {
              const tab = [...document.querySelectorAll('#tabs .tab')].find(b => b.dataset.tab === 'semi');
              const dram = document.querySelector('#semiDram .dram-h b');
              return { tab: tab ? tab.innerText.trim() : '', dram: dram ? dram.innerText.trim() : '',
                       ov: document.documentElement.scrollWidth <= window.innerWidth + 1 };
            }""")
        await pg.evaluate("() => { try { localStorage.setItem('ml.lang', 'ko'); } catch(_) {} }")
        R["errors"] = errs[:6]
        R["fails"] = [f for f in fails if "favicon" not in f][:6]
        await b.close()
    print(json.dumps(R, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

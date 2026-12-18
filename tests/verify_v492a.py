#!/usr/bin/env python3
"""v4.9.2a 검수 — 💥 BTC·ETH 4대 거래소 종합 청산맵.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v492a.py

  A) 정적 — v480_widgets.js/css(VERSION 4.9.2 · mountLiqMap · MutationObserver · 캔버스 · 4개국어)
             worker(/crypto/liq · Edge Cache · KV 쓰기 0 · health v1.9.2 site 4.9.2)
  B) 워커(라이브) — /crypto/liq : 4대 거래소 stats 1h/4h/24h · BTC/ETH 버킷(실제) · est 4단계(추정)
                    · OKX 롱숏비율 · OI · 현재가 · 피드 · CORS
  C) 브라우저(라이브 390×844 · 1440×900) — 시장 > 암호화폐 탭 상단 청산맵 표시
     · BTC/ETH 토글 · 1h/4h/24h 요약 카드 · 캔버스 렌더 · 레버리지 추정표 · 실시간 피드
     · 캔버스 탭 구간 상세 · 다른 탭 전환 시 숨김 · 접기/펼치기 · 가로 넘침 0
     · 스크린샷 screenshots/v492a-live-liqmap.png · v492a-live-liqmap-eth.png
       · v492a-live-liqmap-pc.png · v492a-live-liqmap-bottom.png
"""
import asyncio, json, os, sys, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
    return ok


def wget(path, origin="https://chartlive.github.io"):
    req = urllib.request.Request(WORKER + path, headers={"user-agent": UA, "Origin": origin})
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            return f.status, dict(f.headers), json.loads(f.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, dict(e.headers), json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            return e.code, dict(e.headers), {}


def static_checks():
    rd = lambda n: open(os.path.join(ROOT, n), encoding="utf-8").read()
    wjs, wcss, worker = rd("v480_widgets.js"), rd("v480_widgets.css"), rd("worker/index.js")
    check("v480_widgets.js VERSION 4.9.2", "const VERSION = '4.9.2';" in wjs)
    check("mountLiqMap · /crypto/liq · MutationObserver · 캔버스 · BTC/ETH 토글",
          "function mountLiqMap(" in wjs and "wurl('/crypto/liq')" in wjs and "new MutationObserver(" in wjs
          and "w480-liq-cv" in wjs and 'data-sym="BTC"' in wjs and 'data-sym="ETH"' in wjs)
    check("1h/4h/24h 요약 · 실제 버킷 · 레버리지 추정 · 피드 · 출처",
          "LIQ_WIN_KEYS" in wjs and "w480-liq-gauge" in wjs and "w480-liq-est-rows" in wjs
          and "w480-liq-feed" in wjs and "Binance·Bybit·OKX·Bitget" in wjs)
    check("4개국어 liq* 키", all(k in wjs for k in ["liqTitle:", "liqSub:", "liqMapT:", "liqEstT:", "liqFeedT:", "liqSrc:"])
          and wjs.count("liqSrc:") == 1)
    check("CSS — 청산맵 호스트/카드/캔버스/게이지/추정표/피드/PC 2단",
          ".w480-liq-host" in wcss and ".w480-liq-cv" in wcss and ".w480-liq-gauge" in wcss
          and ".w480-liq-fr" in wcss and "@media (min-width:1024px)" in wcss)
    check("worker /crypto/liq · /api/stats · /api/liq/latest · OKX ratio · OI · Edge Cache · KV 쓰기 0",
          "p === '/crypto/liq'" in worker and "liquidation.lol/api/stats" in worker
          and "liquidation.lol/api/liq/latest" in worker and "long-short-account-ratio" in worker
          and "open-interest" in worker and "liqCache('liq:" in worker
          and "KIS_KV" not in worker[worker.index("async function cryptoLiq"):worker.index("export default {")])
    check("기존 v4.9.1 코드 보존(prayer/성전/NPC/사주/대나무숲)",
          all(s in wjs for s in ["function mountPrayerChurch(", "function mountPrayer(", "function mountSaju(", "function mountBamboo("]))


def worker_checks():
    st, hd, h = wget("/health")
    check("/health v1.9.2 site 4.9.2 · crypto/liq feat", st == 200 and h.get("v") == "1.9.2" and h.get("site") == "4.9.2" and "crypto/liq" in (h.get("feats") or []), h.get("v"))
    st, hd, d = wget("/crypto/liq")
    check("/crypto/liq ok · CORS chartlive.github.io",
          st == 200 and d.get("ok") and hd.get("Access-Control-Allow-Origin") == "https://chartlive.github.io",
          f"status={st} acao={hd.get('Access-Control-Allow-Origin')}")
    m = d.get("market", {})
    okw = True
    for k in ("w1h", "w4h", "w24h"):
        w = m.get(k) or {}
        okw = okw and (w.get("totalUsd") or 0) > 0 and (w.get("count") or 0) > 0 and (w.get("longUsd") is not None) and (w.get("shortUsd") is not None)
    check("4대 거래소 1h/4h/24h 총액·건수·롱/숏 금액", okw,
          {k: (round((m.get(k) or {}).get("totalUsd", 0)), (m.get(k) or {}).get("count")) for k in ("w1h", "w4h", "w24h")})
    for sym in ("BTC", "ETH"):
        a = (d.get("assets") or {}).get(sym) or {}
        b = a.get("buckets") or {}
        est = a.get("est") or {}
        rows = est.get("rows") or []
        real_cnt = b.get("recent", {}).get("count", 0)
        check(f"{sym} 현재가·롱숏비율·OI", (a.get("price") or 0) > 0 and (a.get("ratio") or {}).get("v", 0) > 0 and (a.get("oi") or {}).get("usd", 0) > 0,
              f"price={a.get('price')} src={a.get('priceSrc')} ratio={(a.get('ratio') or {}).get('v')} oi={(a.get('oi') or {}).get('src')}:{(a.get('oi') or {}).get('usd')}")
        check(f"{sym} 실제 최근 청산 버킷(40구간 ±10%·0.5%) · 최근 {real_cnt}건",
              len(b.get("rows") or []) == 40 and real_cnt > 0 and any((r.get("usd") or 0) > 0 for r in (b.get("rows") or []))
              and (b.get("rangePct") == 10 and b.get("stepPct") == 0.5), f"nonzero={sum(1 for r in (b.get('rows') or []) if r.get('usd', 0) > 0)} recent=${round(b.get('recent', {}).get('usd', 0))}")
        check(f"{sym} 레버리지 추정 4단계(100/50/25/10x) 롱·숏 가격·금액",
              [r.get("lev") for r in rows] == [100, 50, 25, 10]
              and all(r.get("longPx", 0) < a.get("price", 0) < r.get("shortPx", 0) and r.get("longUsd", 0) > 0 and r.get("shortUsd", 0) > 0 for r in rows),
              [(r["lev"], r["longPct"], r["shortPct"]) for r in rows])
        feed = a.get("feed") or []
        exs = sorted(set(x.get("ex") for x in feed))
        check(f"{sym} 실시간 강제청산 피드 {len(feed)}건 · 거래소 {','.join(exs)}",
              len(feed) > 0 and all(x.get("side") in ("LONG", "SHORT") and x.get("usd", 0) > 0 for x in feed)
              and len(exs) >= 2)
    check("소스 표기", "Binance·Bybit·OKX·Bitget" in (d.get("source") or ""), d.get("source"))


async def browser_checks():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        # ── 모바일 390×844 ──
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                                  device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
        await pg.goto(LIVE + "?nav=market&cat=coin", wait_until="domcontentloaded")
        try:
            await pg.wait_for_selector("#w480LiqHost.on", timeout=20000)
        except Exception as e:
            check("모바일 — 시장>암호화폐 탭 상단 청산맵 표시", False, str(e)[:200])
        await pg.wait_for_function("() => /\\$/.test((document.querySelector('.w480-liq-price')||{}).textContent||'')", timeout=25000)
        await pg.wait_for_timeout(1000)
        info = await pg.evaluate("""() => {
          const host = document.getElementById('w480LiqHost');
          const cv = document.querySelector('.w480-liq-cv');
          const g = cv && cv.getContext('2d');
          let painted = 0;
          if (g) { const d = g.getImageData(0, 0, cv.width, cv.height).data; for (let i = 3; i < d.length; i += 4) if (d[i]) painted++; }
          return {
            on: host && host.classList.contains('on'),
            rect: host ? host.getBoundingClientRect().toJSON() : null,
            price: (document.querySelector('.w480-liq-price')||{}).textContent,
            chg: (document.querySelector('.w480-liq-chg')||{}).textContent,
            meta: [...document.querySelectorAll('.w480-liq-meta span')].map(x => x.textContent),
            wins: [...document.querySelectorAll('.w480-liq-win')].map(x => x.innerText.replace(/\\n/g, ' | ')),
            gauges: [...document.querySelectorAll('.w480-liq-gauge i')].length,
            estRows: document.querySelectorAll('.w480-liq-est-rows tr').length,
            estFirst: (document.querySelector('.w480-liq-est-rows tr')||{}).innerText,
            feedRows: document.querySelectorAll('.w480-liq-fr').length,
            feedMeta: (document.querySelector('.w480-liq-feedmeta')||{}).textContent,
            src: (document.querySelector('.w480-liq-src')||{}).textContent,
            cv: cv ? { w: cv.width, h: cv.height, cw: cv.clientWidth, ch: cv.clientHeight } : null,
            painted,
            overflowX: document.documentElement.scrollWidth - window.innerWidth,
            innerW: window.innerWidth,
            listTop: (document.getElementById('list')||{}).getBoundingClientRect ? document.getElementById('list').getBoundingClientRect().top : null,
            hostBottom: host ? host.getBoundingClientRect().bottom : null,
            asof: (document.querySelector('.w480-liq-asof')||{}).textContent,
          };
        }""")
        check("모바일 — 청산맵 카드 표시 · 가로 넘침 0", info["on"] and info["overflowX"] <= 0 and info["rect"] and info["rect"]["width"] <= 390, f"w={info['rect']['width'] if info['rect'] else None} overflowX={info['overflowX']}")
        check("모바일 — BTC 현재가·등락·OKX 롱숏비율·OI", bool(info["price"] and info["price"].startswith("$")) and "OKX 롱숏비율" in " ".join(info["meta"]) and "OI" in " ".join(info["meta"]), f"{info['price']} {info['chg']} {info['meta']}")
        check("모바일 — 1h/4h/24h 요약 카드 3장 · 롱/숏 게이지 6칸", len(info["wins"]) == 3 and info["gauges"] == 6 and all("$" in x for x in info["wins"]), info["wins"])
        check("모바일 — 캔버스 청산맵 렌더(비어 있지 않음)", info["painted"] > 500 and info["cv"] and info["cv"]["cw"] > 250, f"painted={info['painted']} cv={info['cv']}")
        check("모바일 — 레버리지 추정 4단계(100/50/25/10x)", info["estRows"] == 4 and "100x" in info["estFirst"], info["estFirst"].replace("\n", " ")[:120])
        check("모바일 — 실시간 피드 표시", info["feedRows"] > 0, f"{info['feedRows']}건 · {info['feedMeta']}")
        check("모바일 — 출처 표기(4대 거래소)", "Binance·Bybit·OKX·Bitget" in (info["src"] or ""))
        check("모바일 — 코인 목록보다 위(#list 바로 위)에 배치", info["hostBottom"] is not None and info["listTop"] is not None and info["hostBottom"] <= info["listTop"] + 4, f"hostBottom={round(info['hostBottom'] or 0)} listTop={round(info['listTop'] or 0)}")
        await pg.screenshot(path=os.path.join(OUT, "v492a-live-liqmap.png"))
        # ETH 토글
        btc_price = info["price"]
        await pg.click(".w480-liq-seg [data-sym='ETH']")
        await pg.wait_for_function("() => /\\$1,/.test((document.querySelector('.w480-liq-price')||{}).textContent||'')", timeout=8000)
        await pg.wait_for_timeout(600)
        eth = await pg.evaluate("""() => ({price: document.querySelector('.w480-liq-price').textContent, meta: [...document.querySelectorAll('.w480-liq-meta span')].map(x=>x.textContent), est: (document.querySelector('.w480-liq-est-rows tr')||{}).innerText, feed: document.querySelectorAll('.w480-liq-fr').length, on: document.querySelector('.w480-liq-seg [data-sym=ETH]').classList.contains('on')})""")
        check("모바일 — ETH 토글 전환(가격·추정·피드 갱신)", eth["price"] != btc_price and eth["on"] and eth["price"].startswith("$1,") and "100x" in eth["est"], eth)
        await pg.screenshot(path=os.path.join(OUT, "v492a-live-liqmap-eth.png"))
        # 캔버스 탭 → 구간 상세
        box = await pg.locator(".w480-liq-cv").bounding_box()
        if box:
            await pg.mouse.click(box["x"] + box["width"] * 0.55, box["y"] + box["height"] * 0.5)
            await pg.wait_for_timeout(350)
        tip = await pg.evaluate("() => document.querySelector('.w480-liq-tip').textContent")
        check("모바일 — 캔버스 구간 클릭 → 상세 문구", ("$" in tip) and ("%" in tip), tip)
        # 다른 탭 전환 시 숨김 → 복귀 표시
        await pg.click("#tabs .tab[data-tab='idx']")
        await pg.wait_for_timeout(450)
        disp1 = await pg.evaluate("() => getComputedStyle(document.getElementById('w480LiqHost')).display")
        await pg.click("#tabs .tab[data-tab='coin']")
        await pg.wait_for_timeout(700)
        disp2 = await pg.evaluate("() => getComputedStyle(document.getElementById('w480LiqHost')).display")
        check("모바일 — 다른 탭에서 숨김 · 코인 탭 복귀 시 표시", disp1 == "none" and disp2 == "block", f"{disp1} -> {disp2}")
        # 접기 → 펼치기
        await pg.click("[data-liq-fold]")
        await pg.wait_for_timeout(250)
        folded = await pg.evaluate("() => getComputedStyle(document.querySelector('.w480-liq-body')).display")
        await pg.click("[data-liq-fold]")
        await pg.wait_for_timeout(350)
        unfolded = await pg.evaluate("() => getComputedStyle(document.querySelector('.w480-liq-body')).display")
        check("모바일 — 접기/펼치기", folded == "none" and unfolded != "none", f"{folded} -> {unfolded}")
        # 하단(추정표·피드) 스크롤 스크린샷
        await pg.evaluate("""() => { const m = document.getElementById('main'); const el = document.querySelector('.w480-liq-right'); const r = el.getBoundingClientRect(), mr = m.getBoundingClientRect(); m.scrollTop = m.scrollTop + (r.top - mr.top) - 8; }""")
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=os.path.join(OUT, "v492a-live-liqmap-bottom.png"))
        check("모바일 — JS 예외 없음", not errs, errs[:3])
        await ctx.close()

        # ── PC 1440×900 ──
        ctx = await b.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR", device_scale_factor=1, user_agent=UA)
        pg = await ctx.new_page()
        perrs = []
        pg.on("pageerror", lambda e: perrs.append("PAGEERROR: " + str(e)))
        await pg.goto(LIVE + "?nav=market&cat=coin", wait_until="domcontentloaded")
        try:
            await pg.wait_for_selector("#w480LiqHost.on", timeout=20000)
        except Exception as e:
            check("PC — 시장>암호화폐 탭 상단 청산맵 표시", False, str(e)[:200])
        await pg.wait_for_function("() => /\\$/.test((document.querySelector('.w480-liq-price')||{}).textContent||'')", timeout=25000)
        await pg.wait_for_timeout(900)
        pinfo = await pg.evaluate("""() => {
          const host = document.getElementById('w480LiqHost');
          const cv = document.querySelector('.w480-liq-cv');
          const g = cv && cv.getContext('2d'); let painted = 0;
          if (g) { const d = g.getImageData(0, 0, cv.width, cv.height).data; for (let i = 3; i < d.length; i += 4) if (d[i]) painted++; }
          const cols = [...document.querySelectorAll('.w480-liq-body > .w480-liq-col')].map(x => x.getBoundingClientRect().toJSON());
          return { on: host && host.classList.contains('on'), rect: host ? host.getBoundingClientRect().toJSON() : null,
            painted, cv: cv ? { cw: cv.clientWidth, ch: cv.clientHeight, w: cv.width } : null,
            cols, overflowX: document.documentElement.scrollWidth - window.innerWidth,
            estRows: document.querySelectorAll('.w480-liq-est-rows tr').length,
            feedRows: document.querySelectorAll('.w480-liq-fr').length };
        }""")
        cols = pinfo["cols"]
        two_col = len(cols) == 2 and cols[0]["right"] <= cols[1]["left"] + 2 and abs(cols[0]["top"] - cols[1]["top"]) < 8
        check("PC — 2단(좌 청산맵 · 우 추정표/피드) · 가로 넘침 0", pinfo["on"] and two_col and pinfo["overflowX"] <= 0 and pinfo["rect"]["width"] <= 1400,
              f"cols={[(round(c['left']), round(c['right'])) for c in cols]} overflowX={pinfo['overflowX']}")
        check("PC — 캔버스 렌더 · 추정표 4줄 · 피드 표시", pinfo["painted"] > 800 and pinfo["estRows"] == 4 and pinfo["feedRows"] > 0,
              f"painted={pinfo['painted']} cv={pinfo['cv']} est={pinfo['estRows']} feed={pinfo['feedRows']}")
        await pg.screenshot(path=os.path.join(OUT, "v492a-live-liqmap-pc.png"))
        check("PC — JS 예외 없음", not perrs, perrs[:3])
        await ctx.close()
        await b.close()


def main():
    static_checks()
    worker_checks()
    asyncio.run(browser_checks())
    try:
        json.dump({"version": "v4.9.2a", "when": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "pass": len(PASS), "fail": len(FAIL), "passed": PASS, "failed": FAIL},
                  open(os.path.join(OUT, "v492a-live-report.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    except Exception:
        pass
    print("\n== RESULT: PASS %d · FAIL %d ==" % (len(PASS), len(FAIL)))
    for f in FAIL:
        print("  FAIL:", f)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""v4.9.8 검수 — 💥 코인글래스 스타일 청산 히트맵 개편

  · 정적: 버전(v4.9.8) · 워커 /crypto/liq-heatmap 코드(TTL·96구간·레버리지 가중치·Sweep·KV 쓰기 0)
          · 히트맵 캔버스(컬러맵 정지점 · 캔들 오버레이 · 축 · 컬러바 · 툴팁) · i18n 4개국어 · 기본 접힘
  · 워커 라이브: /health · /crypto/liq-heatmap (BTC/ETH × 24h/3d/7d) · /crypto/liq 회귀
  · 브라우저 라이브(390×844 모바일 · 1440×900 PC): 기본 접힘 → 펼침 → BTC 24h → BTC 1주 → ETH 24h
          → 터치/마우스 호버 툴팁 → 📷 캡처 카드 → 콘솔/페이지 오류 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v498.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v498.py            # 라이브
"""
import argparse
import asyncio
import base64
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time
import urllib.request
from datetime import datetime, timezone, timedelta

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8863

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
    return ok


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(directory):
    handler = functools.partial(Quiet, directory=directory)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def http_get(url, timeout=45):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify/498"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, dict(f.headers), f.read().decode("utf-8", "replace")


def http_json(url, timeout=60):
    st, hd, txt = http_get(url, timeout)
    return st, hd, json.loads(txt)


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    app, wjs, wcss, idx, sw, wk = rd("app.js"), rd("v480_widgets.js"), rd("v480_widgets.css"), rd("index.html"), rd("sw.js"), rd("worker/index.js")

    check("버전 — app.js v4.9.8 · v480_widgets 4.9.8 · sw.js ml-v4.9.8 · index.html ?v=4.9.8 (15곳 이상)",
          "const VERSION = 'v4.9.8';" in app and "const VERSION = '4.9.8';" in wjs
          and "const VERSION = 'ml-v4.9.8';" in sw and idx.count("?v=4.9.8") >= 15 and "?v=4.9.7" not in idx)
    check("워커 /health — v 1.9.4 · site 4.9.8 · feats 에 crypto/liq-heatmap + crypto/liq 유지",
          "v: '1.9.4'" in wk and "site: '4.9.8'" in wk and "'crypto/liq-heatmap'" in wk and "'crypto/liq'" in wk)

    # 워커 히트맵 블록
    m = re.search(r"v4\.9\.8 · 💥 코인글래스 스타일 청산 히트맵.*?(?=\nexport default \{)", wk, re.S)
    blk = m.group(0) if m else ""
    check("워커 — GET /crypto/liq-heatmap 라우트 · sym=BTC|ETH · tf=24h|3d|7d",
          "if (p === '/crypto/liq-heatmap')" in wk and "function cryptoLiqHeat" in wk
          and "function lhSym" in wk and "function lhTf" in wk)
    check("워커 — 캔들 24h 15m×96 · 3d 30m×144 · 7d 1H×168 (OKX 1순위 → Gate/Bitget/Coinbase 폴백)",
          "'24h': { bar: '15m'" in wk and "limit: 96" in wk and "'3d':  { bar: '30m'" in wk and "limit: 144" in wk
          and "'7d':  { bar: '1H'" in wk and "limit: 168" in wk
          and "function lhOkxCandles" in wk and "function lhGateCandles" in wk and "function lhBitgetCandles" in wk and "function lhCoinbaseCandles" in wk)
    check("워커 — Edge Cache TTL 24h 30초 / 3d 60초 / 7d 120초 · KV 쓰기 0 (liqCache 만 사용)",
          "ttl: 30000" in wk and "ttl: 60000" in wk and "ttl: 120000" in wk
          and "liqCache('liq:heatmap:'" in wk and blk and "KIS_KV" not in blk and "KV.put" not in blk)
    check("워커 — 청산 매트릭스: 96구간 · 레버리지 [100,50,25,10,5] 가중치 0.14/0.24/0.28/0.22/0.12 · mm 0.005 · sweep ×0.08",
          "const LH_BINS = 96;" in wk and "const LH_LEV = [[100, 0.14], [50, 0.24], [25, 0.28], [10, 0.22], [5, 0.12]];" in wk
          and "const LH_MM = 0.005;" in wk and "const LH_SWEEP = 0.08;" in wk
          and "cur[b] *= LH_SWEEP;" in wk and "1 / lev - LH_MM" in wk and "p * (1 - d)" in wk and "p * (1 + d)" in wk)
    check("워커 — 과거→현재 순회 · 거래대금(volCcyQuote r[7]) × 가중치 · 가우시안 ±2칸 · 실제 강제청산(liqLatest) 보정 · 0~255 루트 압축 base64",
          "for (const [k, w] of LH_KERNEL)" in wk and "LH_OPEN_FRAC" in wk
          and "liqLatest()" in wk and "realRows" in wk and "Math.sqrt(v) * inv" in wk and "btoa(bin)" in wk
          and "r[7]" in wk and "0x8000" in wk)

    # 프론트엔드 — 컬러맵·캔버스·컨트롤
    check("프론트 — 컬러맵 정지점 0.00 #280946 → 0.18 #3d2173 → 0.38 #28608e → 0.58 #219e8c → 0.80 #67d15f → 1.00 #fde725",
          "const LH_STOPS = [[0.00, [40, 9, 70]], [0.18, [61, 33, 115]], [0.38, [40, 96, 142]], [0.58, [33, 158, 140]], [0.80, [103, 209, 95]], [1.00, [253, 231, 37]]];" in wjs
          and "#280946" in wcss and "#3d2173" in wcss and "#28608e" in wcss and "#219e8c" in wcss and "#67d15f" in wcss and "#fde725" in wcss)
    check("프론트 — 캔버스 배경 #23073f · 히트맵 픽셀 drawImage · 캔들스틱(양봉 #22c55e·음봉 #ef4444·심지) · 워터마크 없음",
          "g.fillStyle = '#23073f'; g.fillRect(0, 0, w, h);" in wjs
          and "g.drawImage(hdat._cv, 0, 0, NT, bins, x0, y0, pw, ph);" in wjs
          and "const col = up ? '#22c55e' : '#ef4444';" in wjs
          and "coinglass" not in wjs.lower() and "watermark" not in wjs.lower())
    check("프론트 — 왼쪽 컬러바(0 ~ maxUsd) · 오른쪽 가격 눈금+현재가 배지 · 아래 KST 시간 라벨 · 호버 크로스헤어+툴팁",
          "g.createLinearGradient(0, y1, 0, y0)" in wjs and "lhAxisPx(v)" in wjs
          and "liqRoundRect(g, bx, by, bw2, bh2, 3.5); g.fillStyle = '#fbbf24'; g.fill();" in wjs
          and "const offK = 9 * 3600e3;" in wjs and "setLineDash([2, 3])" in wjs and "w480-liq-hov" in wjs
          and ".w480-liq-hov{" in wcss and "touch-action:pan-y" in wcss)
    check("프론트 — 헤더(💥 청산 히트맵 · BTC/USDT·ETH/USDT · LIVE · 📷 · ↻) · 세그(🟠BTC/🔷ETH + 24시간/3일/1주) · 기본 접힘 유지",
          "data-sym=\"BTC\" class=\"on\">🟠 BTC" in wjs and "data-tf=\"24h\"" in wjs and "data-tf=\"3d\"" in wjs and "data-tf=\"7d\"" in wjs
          and "w480-liq-pair" in wjs and "w480-liq-tfseg" in wjs
          and "let fold = store('liq.fold') !== false;" in wjs and "root.classList.toggle('fold', fold);" in wjs)
    check("프론트 — 상단 요약(1시간/4시간/24시간 총청산·롱숏 게이지) · 레버리지 추정 표 · 실시간 청산 피드 유지",
          "function paintWins()" in wjs and "function paintEst(a)" in wjs and "function paintFeed(a)" in wjs
          and "w480-liq-est-rows" in wjs and "w480-liq-feed" in wjs and "LIQ_WIN_KEYS.map" in wjs)
    check("프론트 — 범례: 컬러 미니 바(낮음~높음 청산 추정) + 캔들(src) + 추정치·참고용 배지 · liqLegendHeat/liqLegendCandle/liqLegendNote",
          "liqLegendHeat:" in wjs and "liqLegendCandle: ['캔들 ({src})'" in wjs and "liqLegendNote:" in wjs
          and "class=\"heat\"><i class=\"w480-liq-grad\"></i>" in wjs and "class=\"candle\"" in wjs and "w480-liq-legend .note" in wcss)
    check("프론트 — 📷 캡처 카드(liqCardCanvas: 히트맵+현재가+기간+브랜딩+컬러 범례) · openWidgetCap 공유",
          "function liqCardCanvas(d, sym, mapCv, info)" in wjs and "tfLabel" in wjs and "maxUsd: hdat ? hdat.maxUsd : 0" in wjs
          and "openWidgetCap(out.cv, out.name, liqShareText(data, sym, tfLabel));" in wjs and "lhColorCss(i / 10)" in wjs)
    check("프론트 — 워커 호출 /crypto/liq-heatmap?sym=&tf= · 종목/기간 전환 시 재조회 · 기본 접힘 상태에서도 도구줄 유지",
          "wurl('/crypto/liq-heatmap?sym=' + encodeURIComponent(s) + '&tf=' + encodeURIComponent(t))" in wjs
          and "TF_KEYS = ['24h', '3d', '7d']" in wjs)
    keys = ["liqTitle", "liqSub", "liqTf24", "liqTf3d", "liqTf7d", "liqMapT", "liqMapS", "liqLegendHeat", "liqLegendCandle",
            "liqLegendNote", "liqOhlcO", "liqOhlcH", "liqOhlcL", "liqOhlcC", "liqHoverLiq", "liqHeatWait", "liqHeatErr", "liqTapHint", "liqSrc"]
    miss = [k for k in keys if not re.search(r"\b" + k + r":\s*\[", wjs)]
    check("i18n — 히트맵 신규 키 19종 수록(4개국어 배열)", not miss, miss)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 검사
# ══════════════════════════════════════════════════════════════════════
def worker_checks():
    st, hd, h = http_json(WORKER + "/health", 30)
    check("/health — ok · v 1.9.4 · site 4.9.8 · feats crypto/liq-heatmap",
          st == 200 and h.get("ok") and h.get("v") == "1.9.4" and h.get("site") == "4.9.8"
          and "crypto/liq-heatmap" in (h.get("feats") or []) and "crypto/liq" in (h.get("feats") or []),
          {k: h.get(k) for k in ("v", "site")})

    specs = [("BTC", "24h", 96, 900000, 30), ("BTC", "3d", 144, 1800000, 60), ("BTC", "7d", 168, 3600000, 120),
             ("ETH", "24h", 96, 900000, 30), ("ETH", "3d", 144, 1800000, 60), ("ETH", "7d", 168, 3600000, 120)]
    for sym, tf, lim, step, maxage in specs:
        ok = False
        detail = ""
        for attempt in range(3):
            try:
                st, hd, j = http_json(f"{WORKER}/crypto/liq-heatmap?sym={sym}&tf={tf}&cb={int(time.time()*1000)}{attempt}", 50)
                detail = {k: j.get(k) for k in ("ok", "sym", "tf", "src", "limit", "bins", "maxUsd", "price", "pMin", "pMax", "real", "stale")} if isinstance(j, dict) else j
                if not (st == 200 and j.get("ok")):
                    time.sleep(2)
                    continue
                mx = base64.b64decode(j["matrix"])
                cs = j["candles"]
                cc = (hd.get("cache-control") or hd.get("Cache-Control") or "")
                ohlc_ok = all(c[3] <= min(c[1], c[4]) and c[2] >= max(c[1], c[4]) and c[0] > 0 for c in cs)
                asc = all(cs[i + 1][0] > cs[i][0] for i in range(len(cs) - 1))
                ok = (j.get("sym") == sym and j.get("tf") == tf and j.get("bins") == 96 and j.get("limit") == lim
                      and j.get("stepMs") == step and len(cs) == lim and len(mx) == lim * 96 and j.get("maxUsd", 0) > 0
                      and max(mx) == 255 and sum(1 for x in mx if x > 0) > 1000 and j.get("pMin") < j.get("price") < j.get("pMax")
                      and j.get("t1") - j.get("t0") == lim * step and ohlc_ok and asc
                      and j.get("src") in ("OKX", "Gate", "Bitget", "Coinbase")
                      and f"max-age={maxage}" in cc)
                detail = dict(detail or {}, matrixBytes=len(mx), nz=sum(1 for x in mx if x > 0), maxByte=max(mx),
                              cc=cc, candles=len(cs), src=j.get("src"))
                break
            except Exception as e:
                detail = f"err {e!r}"
                time.sleep(2)
        check(f"라이브 /crypto/liq-heatmap?sym={sym}&tf={tf} — 200 · limit {lim} · bins 96 · matrix {lim * 96}B · maxByte 255 · max-age={maxage}s · 출처/캔들 정상", ok, detail)

    st, hd, j = http_json(WORKER + "/crypto/liq", 40)
    a = (j.get("assets") or {})
    check("회귀 — /crypto/liq 그대로 동작(ok · BTC/ETH · 1h/4h/24h · buckets/est/feed)",
          st == 200 and j.get("ok") and all(k in a for k in ("BTC", "ETH"))
          and all(k in (j.get("market") or {}) for k in ("w1h", "w4h", "w24h"))
          and len((a.get("BTC") or {}).get("buckets", {}).get("rows", [])) == 40
          and isinstance((a.get("BTC") or {}).get("feed"), list),
          {"assets": list(a.keys()), "w1h": ((j.get("market") or {}).get("w1h") or {}).get("totalUsd")})


# ══════════════════════════════════════════════════════════════════════
# C) 브라우저 라이브 검사
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, js, timeout=20000, step=200, arg=None):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js, arg):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


CV_STATS_JS = """() => {
  const c = document.querySelector('.w480-liq-cv');
  if (!c || !c.width || !c.height) return null;
  const r = c.getBoundingClientRect();
  const t = document.createElement('canvas'); t.width = 220; t.height = Math.round(220 * c.height / c.width);
  const x = t.getContext('2d'); x.drawImage(c, 0, 0, t.width, t.height);
  const d = x.getImageData(0, 0, t.width, t.height).data;
  const W = t.width, H = t.height;
  let sum = 0, yellow = 0, green = 0, purple = 0, teal = 0, amber = 0, red = 0, rightAmber = 0, leftYellow = 0, leftPurple = 0;
  let hash = 0;
  for (let yy = 0; yy < H; yy++) for (let xx = 0; xx < W; xx++) {
    const k = (yy * W + xx) * 4, rr = d[k], gg = d[k+1], bb = d[k+2];
    sum += rr + gg + bb;
    hash = (hash * 31 + rr * 7 + gg * 3 + bb) >>> 0;
    if (rr > 200 && gg > 190 && bb < 130) yellow++;
    if (gg > 140 && rr < 150 && bb < 150) green++;
    if (rr < 90 && gg < 60 && bb > 50) purple++;
    if (rr < 90 && gg > 110 && bb > 100) teal++;
    if (rr > 220 && gg > 150 && bb < 90) { amber++; if (xx > W * (1 - 56 / Math.max(1, r.width))) rightAmber++; }
    if (rr > 180 && gg < 110 && bb < 120) red++;
    if (xx < W * (12 / Math.max(1, r.width))) { if (rr > 200 && gg > 190 && bb < 130) leftYellow++; if (rr < 90 && gg < 60 && bb > 50) leftPurple++; }
  }
  return { cw: c.width, ch: c.height, rw: Math.round(r.width), rh: Math.round(r.height), avg: Math.round(sum / (d.length / 4) / 3),
           yellow, green, purple, teal, amber, red, rightAmber, leftYellow, leftPurple, hash,
           heat: (document.querySelector('.w480-liq') || { dataset: {} }).dataset.heat || '' };
}"""

HOV_JS = """() => {
  const e = document.querySelector('.w480-liq-hov'); const w = document.querySelector('.w480-liq-mapwrap');
  if (!e || e.hidden) return null;
  const er = e.getBoundingClientRect(), wr = w.getBoundingClientRect();
  return { text: e.innerText, time: (e.querySelector('.h-time')||{}).textContent || '',
           px: (e.querySelector('.h-px')||{}).textContent || '',
           liq: (e.querySelector('.h-liq b')||{}).textContent || '',
           inside: er.left >= wr.left - 1 && er.right <= wr.right + 1 && er.top >= wr.top - 1 && er.bottom <= wr.bottom + 1,
           w: e.offsetWidth, h: e.offsetHeight };
}"""


async def bust_routes(pg, ver="4.9.8"):
    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v={ver}&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))


async def run_mobile(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    await bust_routes(pg)
    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(900)

    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version })")
    check(f"[{tag}] 버전 — app {ver['app']} · widgets {ver['w']}", ver["app"] == "v4.9.8" and ver["w"] == "4.9.8", ver)

    bad = await pg.evaluate("""() => { const L = window.ML_V480 && window.ML_V480._test && window.ML_V480._test.L; if (!L) return 'noL';
      return Object.keys(L).filter(k => !Array.isArray(L[k]) || L[k].length !== 4 || L[k].some(x => !String(x || '').trim())); }""")
    nk = await pg.evaluate("() => Object.keys(window.ML_V480._test.L).length")
    check(f"[{tag}] i18n 4개국어 사전 무결성 — 전 {nk}키 4언어 완비(빈 항목 0)", bad == [], bad if bad != [] else "")

    # 시장 > 암호화폐 탭
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { const t=[...document.querySelectorAll('#tabs .tab')].find(x=>x.getAttribute('data-tab')==='coin'); if(t) t.click(); }")
    oklq = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); const p=document.querySelector('.w480-liq-price'); return !!(h && h.classList.contains('on') && p && p.textContent.trim().startsWith('$')); }", 25000)
    check(f"[{tag}] 💥 청산 히트맵 카드 — 암호화폐 탭에서 표시 · 현재가 로드", oklq)

    fold0 = await pg.evaluate("""() => { const h=document.getElementById('w480LiqHost'); const root=h.querySelector('.w480-liq'); const body=h.querySelector('.w480-liq-body');
      const fb=h.querySelector('[data-liq-fold]'); const list=document.getElementById('list');
      const hr=h.getBoundingClientRect(), lr=list?list.getBoundingClientRect():null;
      const tools=[...h.querySelectorAll('.w480-liq-tfseg [data-tf]')].map(b=>b.textContent.trim());
      return { fold: root.classList.contains('fold'), bodyH: body?Math.round(body.getBoundingClientRect().height):-1,
               foldTxt: fb?fb.textContent.trim():'', aria: fb?fb.getAttribute('aria-expanded'):'',
               hostH: Math.round(hr.height), listVisible: !!(list && lr && lr.top < innerHeight && lr.height > 100),
               title: (h.querySelector('.w480-hd-t b')||{}).textContent||'', pair: (h.querySelector('.w480-liq-pair')||{}).textContent||'',
               tf: tools, sym: [...h.querySelectorAll('.w480-liq-seg [data-sym]')].map(b=>b.textContent.trim()),
               live: !!h.querySelector('.w480-live'), cap: !!h.querySelector('[data-liq-cap]'), ref: !!h.querySelector('[data-liq-refresh]') }; }""")
    check(f"[{tag}] 기본 접힘 — 본문 숨김(h={fold0['bodyH']}) · '펼치기' 버튼 · 시세 목록 바로 보임 · 헤더(💥 청산 히트맵 · BTC/USDT · LIVE · 📷 · ↻)",
          fold0["fold"] and fold0["bodyH"] == 0 and "펼치기" in fold0["foldTxt"] and fold0["aria"] == "false"
          and fold0["hostH"] < 170 and fold0["listVisible"]
          and "청산 히트맵" in fold0["title"] and fold0["pair"] == "BTC/USDT" and fold0["live"] and fold0["cap"] and fold0["ref"],
          {"title": fold0["title"], "pair": fold0["pair"], "tf": fold0["tf"], "sym": fold0["sym"], "hostH": fold0["hostH"]})
    check(f"[{tag}] 컨트롤 — [🟠 BTC · 🔷 ETH] + [24시간 · 3일 · 1주]", len(fold0["sym"]) == 2 and fold0["tf"] == ["24시간", "3일", "1주"], fold0["tf"])

    await pg.locator('[data-liq-fold]').click()
    okun = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); return !h.querySelector('.w480-liq').classList.contains('fold') && h.querySelector('.w480-liq-body').getBoundingClientRect().height > 200; }", 5000)
    # BTC 24h 히트맵 로드 대기
    okheat = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('BTC|24h|') === 0; }", 60000)
    st1 = await pg.evaluate(CV_STATS_JS) if okheat else None
    check(f"[{tag}] BTC 24h 히트맵 렌더 — dataset.heat={st1['heat'] if st1 else '-'} · 캔버스 {st1['cw'] if st1 else 0}×{st1['ch'] if st1 else 0}px (CSS {st1['rw'] if st1 else 0}×{st1['rh'] if st1 else 0}, DPR 2배)",
          okun and okheat and st1 and st1["cw"] >= st1["rw"] * 2 - 4 and st1["ch"] >= 320 * 2 - 4,
          st1 and {k: st1[k] for k in ("cw", "ch", "rw", "rh", "heat")})
    check(f"[{tag}] 컬러맵 픽셀 — 형광노랑 {st1['yellow'] if st1 else 0} · 라임/그린 {st1['green'] if st1 else 0} · 청록 {st1['teal'] if st1 else 0} · 딥퍼플 배경 {st1['purple'] if st1 else 0} · 캔들 빨강 {st1['red'] if st1 else 0}",
          st1 and st1["yellow"] > 0 and st1["green"] > 20 and st1["teal"] > 20 and st1["purple"] > 200 and st1["red"] > 0,
          st1 and {k: st1[k] for k in ("yellow", "green", "teal", "purple", "red", "avg")})
    check(f"[{tag}] 왼쪽 컬러바(위 옐로우 {st1['leftYellow'] if st1 else 0}·아래 퍼플 {st1['leftPurple'] if st1 else 0}) · 오른쪽 현재가 앰버 배지 픽셀 {st1['rightAmber'] if st1 else 0}",
          st1 and st1["leftYellow"] > 0 and st1["leftPurple"] > 0 and st1["amber"] > 0 and st1["rightAmber"] > 0)

    leg = await pg.evaluate("""() => { const h=document.getElementById('w480LiqHost');
      return { heat:(h.querySelector('.w480-liq-legend .heat')||{}).textContent||'', candle:(h.querySelector('.w480-liq-legend .candle')||{}).textContent||'',
               note:(h.querySelector('.w480-liq-legend .note')||{}).textContent||'',
               wins:h.querySelectorAll('.w480-liq-win').length, est:h.querySelectorAll('.w480-liq-est-rows tr').length,
               feed:h.querySelectorAll('.w480-liq-feed .w480-liq-fr').length,
               winsTxt:[...h.querySelectorAll('.w480-liq-win em')].map(e=>e.textContent.trim()).join('·') }; }""")
    check(f"[{tag}] 범례 — '{leg['heat']}' + '{leg['candle']}' + '{leg['note']}' · 상단 요약 {leg['wins']}칸({leg['winsTxt']}) · 레버리지 추정 {leg['est']}행 · 피드 {leg['feed']}건",
          "낮음~높음 청산 추정" in leg["heat"] and leg["candle"].startswith("캔들 (") and "추정치 · 참고용" in leg["note"]
          and leg["wins"] == 3 and "1시간" in leg["winsTxt"] and "24시간" in leg["winsTxt"] and leg["est"] >= 1 and leg["feed"] >= 1, leg)

    await pg.evaluate("() => document.querySelector('.w480-liq-mapwrap').scrollIntoView({block:'center'})")
    await pg.wait_for_timeout(350)
    shot_btc = os.path.join(OUT, f"v498-{tag}-liqmap-btc.png")
    await pg.screenshot(path=shot_btc)
    print("SHOT=" + shot_btc)

    # 터치 탭 → 크로스헤어 툴팁
    geo = await pg.evaluate("() => { const r=document.querySelector('.w480-liq-cv').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
    await pg.touchscreen.tap(geo["x"] + geo["w"] * 0.58, geo["y"] + geo["h"] * 0.42)
    await pg.wait_for_timeout(500)
    hov = await pg.evaluate(HOV_JS)
    okhov = bool(hov and re.search(r"\d\d-\d\d \d\d:\d\d", hov["time"]) and "청산 추정" in hov["text"] and "$" in hov["liq"]
                 and hov["px"].startswith("$") and "고" in hov["text"] and "저" in hov["text"] and "시" in hov["text"] and "종" in hov["text"]
                 and hov["inside"])
    check(f"[{tag}] 👆 터치 크로스헤어 툴팁 — 시간·가격대·고/저·시/종·청산 추정 USD 표시 · 지도 영역 안에 배치",
          okhov, hov)
    shot_hov = os.path.join(OUT, f"v498-{tag}-liqmap-hover.png")
    await pg.screenshot(path=shot_hov)
    print("SHOT=" + shot_hov)

    # BTC 1주 전환
    await pg.locator('.w480-liq-tfseg [data-tf="7d"]').click()
    ok7 = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('BTC|7d|') === 0; }", 60000)
    st7 = await pg.evaluate(CV_STATS_JS) if ok7 else None
    check(f"[{tag}] 기간 1주 전환 — dataset.heat={st7['heat'] if st7 else '-'} · 캔버스 그림 갱신(해시 {st1['hash'] if st1 else '-'} → {st7['hash'] if st7 else '-'}) · 노랑 {st7['yellow'] if st7 else 0}",
          ok7 and st7 and st7["hash"] != (st1["hash"] if st1 else 0) and st7["yellow"] > 0 and st7["green"] > 20, st7 and {k: st7[k] for k in ("heat", "yellow", "green", "purple", "hash")})
    await pg.evaluate("() => document.querySelector('.w480-liq-mapwrap').scrollIntoView({block:'center'})")
    await pg.wait_for_timeout(300)
    shot7 = os.path.join(OUT, f"v498-{tag}-liqmap-7d.png")
    await pg.screenshot(path=shot7)
    print("SHOT=" + shot7)

    # ETH 24h 전환
    await pg.locator('.w480-liq-seg [data-sym="ETH"]').click()
    await pg.locator('.w480-liq-tfseg [data-tf="24h"]').click()
    oke = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('ETH|24h|') === 0; }", 60000)
    ste = await pg.evaluate(CV_STATS_JS) if oke else None
    pairE = await pg.evaluate("() => (document.querySelector('.w480-liq-pair')||{}).textContent || ''")
    check(f"[{tag}] 종목 ETH · 24시간 전환 — dataset.heat={ste['heat'] if ste else '-'} · 헤더 {pairE} · 노랑 {ste['yellow'] if ste else 0} · 그린 {ste['green'] if ste else 0}",
          oke and ste and pairE == "ETH/USDT" and ste["yellow"] > 0 and ste["green"] > 20 and ste["hash"] != (st7["hash"] if st7 else 0),
          ste and {k: ste[k] for k in ("heat", "yellow", "green", "purple")})
    await pg.evaluate("() => document.querySelector('.w480-liq-mapwrap').scrollIntoView({block:'center'})")
    await pg.wait_for_timeout(300)
    shotE = os.path.join(OUT, f"v498-{tag}-liqmap-eth.png")
    await pg.screenshot(path=shotE)
    print("SHOT=" + shotE)

    # 📷 캡처 카드
    await pg.locator('[data-liq-cap]').click()
    okc = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); const i=document.querySelector('#capImg'); return !!(m && !m.hidden && i && i.naturalWidth>0); }", 15000)
    cinfo = None
    if okc:
        cinfo = await pg.evaluate("""() => {
          const cv = (typeof CAP !== 'undefined' && CAP.items && CAP.items[0] && CAP.items[0].canvas) || null;
          let px = null;
          if (cv && cv.width > 0) {
            const tw = 240, th = Math.max(1, Math.round(cv.height * tw / cv.width));
            const t = document.createElement('canvas'); t.width = tw; t.height = th; const x = t.getContext('2d'); x.drawImage(cv, 0, 0, tw, th);
            const d = x.getImageData(0, 0, tw, th).data; let yellow = 0, purple = 0, green = 0, gold = 0, sum = 0;
            for (let k = 0; k < d.length; k += 4) { const r = d[k], g = d[k+1], b = d[k+2]; sum += r + g + b;
              if (r > 200 && g > 190 && b < 130) yellow++; if (r < 90 && g < 60 && b > 50) purple++;
              if (g > 140 && r < 150 && b < 150) green++; if (r > 120 && g > 90 && r > b + 25) gold++; }
            px = { w: cv.width, h: cv.height, yellow, purple, green, gold, avg: Math.round(sum / (d.length / 4) / 3) };
          }
          return { w: cv ? cv.width : 0, h: cv ? cv.height : 0, name: (typeof CAP !== 'undefined' ? CAP.name : ''), text: (typeof CAP !== 'undefined' ? CAP.text : ''), px };
        }""")
    check(f"[{tag}] 📷 캡처 카드 — 1080px 카드 · 히트맵(노랑 {cinfo['px']['yellow'] if cinfo and cinfo['px'] else 0}·퍼플 {cinfo['px']['purple'] if cinfo and cinfo['px'] else 0}·그린 {cinfo['px']['green'] if cinfo and cinfo['px'] else 0}) · 제목/기간/현재가/브랜딩",
          okc and cinfo and cinfo["w"] == 1080 and 1100 < cinfo["h"] < 2800 and cinfo["px"]
          and cinfo["px"]["yellow"] > 20 and cinfo["px"]["purple"] > 1000 and cinfo["px"]["green"] > 50 and cinfo["px"]["gold"] > 100
          and "청산 히트맵" in cinfo["text"] and "ETH/USDT" in cinfo["text"] and "24시간" in cinfo["text"]
          and "market-live-liq-eth-24h" in cinfo["name"],
          cinfo and {k: cinfo[k] for k in ("w", "h", "name", "px")} | {"text": (cinfo.get("text") or "")[:90]})
    if okc:
        data_url = await pg.evaluate("() => { const cv=(typeof CAP!=='undefined' && CAP.items && CAP.items[0] && CAP.items[0].canvas)||null; return cv ? cv.toDataURL('image/png') : ''; }")
        if data_url and "," in data_url:
            with open(os.path.join(OUT, f"v498-{tag}-liqmap-cap.png"), "wb") as f:
                f.write(base64.b64decode(data_url.split(",", 1)[1]))
            print("SHOT=" + os.path.join(OUT, f"v498-{tag}-liqmap-cap.png"))
        await pg.evaluate("() => { const c=document.querySelector('#capClose'); if(c) c.click(); }")
        await wait_until(pg, "() => { const m=document.querySelector('#capModal'); return !m || m.hidden; }", 4000)

    # 펼침 상태 기억(새로고침 후에도 펼침) + BTC/기간 저장
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => { const t=[...document.querySelectorAll('#tabs .tab')].find(x=>x.getAttribute('data-tab')==='coin'); if(t) t.click(); }")
    okr = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); return !!(h && h.classList.contains('on')); }", 20000)
    fold2 = await pg.evaluate("""() => { const h=document.getElementById('w480LiqHost');
      const js = (k) => { try { return JSON.parse(localStorage.getItem(k)); } catch (_) { return localStorage.getItem(k); } };
      return { fold: h.querySelector('.w480-liq').classList.contains('fold'), stored: localStorage.getItem('ml.v480.liq.fold'),
               tf: js('ml.v480.liq.tf'), sym: js('ml.v480.liq.sym'), pair: (h.querySelector('.w480-liq-pair')||{}).textContent||'' }; }""")
    check(f"[{tag}] 상태 기억 — 새로고침 후 펼침 유지(fold={fold2['fold']}) · 기간 {fold2['tf']} · 종목 {fold2['sym']} ({fold2['pair']})",
          okr and fold2["fold"] is False and fold2["stored"] == "false" and fold2["tf"] == "24h" and fold2["sym"] == "ETH" and fold2["pair"] == "ETH/USDT", fold2)

    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    site_errs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check(f"[{tag}] 사이트 콘솔 오류 0(외부 429·CORS 제외)", len(site_errs) == 0, site_errs[:3])
    await ctx.close()


async def run_pc(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, has_touch=False,
                                    is_mobile=False, locale="ko-KR", timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    await bust_routes(pg)
    sep = "&" if "?" in base_url else "?"
    await pg.goto(base_url + sep + "nav=market&cat=coin&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(900)
    okon = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); const p=document.querySelector('.w480-liq-price'); return !!(h && h.classList.contains('on') && p && p.textContent.trim().startsWith('$')); }", 25000)
    if await pg.evaluate("() => document.querySelector('.w480-liq').classList.contains('fold')"):
        await pg.locator('[data-liq-fold]').click()
    okheat = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('BTC|24h|') === 0; }", 60000)
    st = await pg.evaluate(CV_STATS_JS) if okheat else None
    lay = await pg.evaluate("""() => { const h=document.getElementById('w480LiqHost'); const l=h.querySelector('.w480-liq-left').getBoundingClientRect();
      const r=h.querySelector('.w480-liq-right').getBoundingClientRect(); const c=h.querySelector('.w480-liq-cv').getBoundingClientRect();
      return { grid: getComputedStyle(h.querySelector('.w480-liq-body')).display, sideBySide: r.left > l.right - 2 && Math.abs(r.top - l.top) < 40,
               leftW: Math.round(l.width), cvW: Math.round(c.width), cvH: Math.round(c.height) }; }""")
    check(f"[{tag}] PC 와이드 히트맵 — 캔버스 {st['rw'] if st else 0}×{st['rh'] if st else 0}px · 좌(히트맵)/우(추정·피드) 2단({lay['grid']}, 나란히={lay['sideBySide']}) · 노랑 {st['yellow'] if st else 0}",
          okon and okheat and st and lay["grid"] == "grid" and lay["sideBySide"] and lay["cvW"] >= 600 and lay["cvH"] >= 360 and st["yellow"] > 0 and st["green"] > 20,
          {"st": st and {k: st[k] for k in ("cw", "ch", "rw", "rh", "yellow", "green", "purple", "heat")}, "lay": lay})
    await pg.evaluate("() => document.querySelector('#w480LiqHost').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(400)
    shot_pc = os.path.join(OUT, f"v498-{tag}-liqmap-pc.png")
    await pg.screenshot(path=shot_pc)
    print("SHOT=" + shot_pc)
    # 마우스 호버
    geo = await pg.evaluate("() => { const r=document.querySelector('.w480-liq-cv').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
    await pg.mouse.move(geo["x"] + geo["w"] * 0.62, geo["y"] + geo["h"] * 0.45)
    await pg.wait_for_timeout(500)
    hov = await pg.evaluate(HOV_JS)
    check(f"[{tag}] 🖱 마우스 호버 크로스헤어 툴팁 — '{hov['time'] if hov else '-'}' · {hov['px'] if hov else '-'} · 청산 추정 {hov['liq'] if hov else '-'} · 지도 안",
          bool(hov and re.search(r"\d\d-\d\d \d\d:\d\d", hov["time"]) and hov["px"].startswith("$") and "청산 추정" in hov["text"] and "$" in hov["liq"] and hov["inside"]), hov)
    await pg.mouse.move(5, 5)
    await pg.wait_for_timeout(300)
    hv2 = await pg.evaluate("() => { const e=document.querySelector('.w480-liq-hov'); return e ? e.hidden : null; }")
    check(f"[{tag}] 마우스가 지도 밖으로 나가면 툴팁 숨김(hidden={hv2})", hv2 is True)
    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    site_errs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check(f"[{tag}] 사이트 콘솔 오류 0(외부 429·CORS 제외)", len(site_errs) == 0, site_errs[:3])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-worker", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    try:
        if not args.skip_static:
            static_checks()
        if not args.skip_worker:
            worker_checks()
        base = LIVE
        if args.local:
            httpd = serve(args.dir)
            base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--no-sandbox"])
            try:
                if args.only != "pc":
                    await run_mobile(b, base, tag)
                if args.only != "mobile":
                    await run_pc(b, base, tag)
            finally:
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.8", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v498-{'local' if args.local else 'live'}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

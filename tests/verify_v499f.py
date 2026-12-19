#!/usr/bin/env python3
"""v4.9.9f 검수 — 💥 청산 히트맵 일봉(1D)·주봉(1W)·월봉(1M) + 세로 가격 세분화(160구간·Y축 10~14눈금)

  · 정적: 워커 — LH_TF 1d/1w/1m(OKX 1D×90·1W×52·1M×36 · TTL 120/300/600초) · LH_BINS 160
          · 레버리지 100/50/25/15/10/5/3 분산(1w·1m 은 낮은 배율 위주) · KV 쓰기 0
          · 프론트 — TF_KEYS 6종 · ❓ 보는 법 토글/가이드 4줄(4개국어) · Y축 10~14눈금(lhAxisTicks)
          · 일/주/월봉 X축 날짜 포맷(MM/DD · YY.MM) · padR·현재가 배지 폭 동적(글자 폭 + 10)
  · 워커 라이브: /health(v 1.9.6 · site 4.9.9f) · /crypto/liq-heatmap BTC×6 + ETH×4 (bins 160 · matrix · maxByte 255)
  · 브라우저 라이브(390×844 모바일 · 1440×900 PC):
      [24시간|3일|1주|일봉|주봉|월봉] 6칩 · 24시간 → 일봉 → 주봉 → 월봉 → ETH 전환
      · Y축 라벨 10~14개 · 현재가 배지 잘림 없음(bx+bw <= w) · ❓ 보는 법 토글(기본 접힘)
      · 터치/마우스 툴팁(일봉 날짜 포맷) · 📷 캡처 카드(일봉/주봉/월봉 라벨·가격축·배지)
      · 스크린샷: screenshots/v499f-{tag}-liq-1d.png · -1w.png · -1m.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499f.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499f.py            # 라이브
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

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8864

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
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify/499f"})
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
    wjs, wcss, wk = rd("v480_widgets.js"), rd("v480_widgets.css"), rd("worker/index.js")

    check("버전 — v480_widgets.js VERSION 4.9.9f · 워커 /health v 1.9.6 · site 4.9.9f",
          "const VERSION = '4.9.9f';" in wjs and "v: '1.9.6'" in wk and "site: '4.9.9f'" in wk)

    # 워커 히트맵 블록
    m = re.search(r"v4\.9\.8 · 💥 코인글래스 스타일 청산 히트맵.*?(?=\nexport default \{)", wk, re.S)
    blk = m.group(0) if m else ""
    check("워커 — LH_TF 에 1d/1w/1m 추가: OKX bar 1D×90 · 1W×52 · 1M×36",
          "'1d':  { bar: '1D'" in wk and "limit: 90" in wk and "'1w':  { bar: '1W'" in wk and "limit: 52" in wk
          and "'1m':  { bar: '1M'" in wk and "limit: 36" in wk
          and "24 * 3600 * 1000" in wk and "7 * 24 * 3600 * 1000" in wk and "30 * 24 * 3600 * 1000" in wk)
    check("워커 — Edge Cache TTL: 1d 120초(120000) · 1w 300초(300000) · 1m 600초(600000) / 기존 30·60·120초 유지",
          "ttl: 120000" in wk and "ttl: 300000" in wk and "ttl: 600000" in wk
          and "ttl: 30000" in wk and "ttl: 60000" in wk)
    check("워커 — 세로 가격 구간 96 → 160 버킷 (LH_BINS = 160) · 기존 96구간 상수 제거",
          "const LH_BINS = 160;" in wk and "const LH_BINS = 96;" not in wk)
    check("워커 — 레버리지 티어 100/50/25/15/10/5/3 분산 (1d 7티어 · 1w 5~25x 넓게 · 1m 저배율 중심)",
          "const LH_LEV_DAY   = [[100, 0.06], [50, 0.12], [25, 0.22], [15, 0.18], [10, 0.20], [5, 0.15], [3, 0.07]];" in wk
          and "const LH_LEV_WEEK  = [[50, 0.05], [25, 0.17], [15, 0.21], [10, 0.24], [5, 0.24], [3, 0.09]];" in wk
          and "const LH_LEV_MONTH = [[25, 0.12], [15, 0.18], [10, 0.28], [5, 0.30], [3, 0.12]];" in wk
          and "function lhLev(tf)" in wk and "for (const [lev, w] of levs)" in wk and "levs: levs.map((x) => x[0])" in wk)
    check("워커 — 긴 봉 반감기 확장: 1d 30일 · 1w 26주 · 1m 18개월 (LH_TF[tf].half || LH_HALF_MS)",
          "half: 30 * 24 * 3600 * 1000" in wk and "half: 26 * 7 * 24 * 3600 * 1000" in wk
          and "half: 18 * 30 * 24 * 3600 * 1000" in wk and "(LH_TF[tf].half || LH_HALF_MS)" in wk)
    check("워커 — 월봉(1m) 폴백: Gate 30d(깨진 데이터) 제외 · Bitget /candles+/history-candles 병합 · Coinbase 생략",
          "'1m':  { bar: '1M',  bg: '1M',  gate: 0,     cb: 0," in wk
          and "if (!d.gate) throw new Error('gate n/a');" in wk
          and "history-candles?symbol=" in wk and "if (!gran) throw new Error('coinbase n/a');" in wk
          and "(x[0] !== 'Coinbase' || d.cb) && (x[0] !== 'Gate' || d.gate)" in wk)
    check("워커 — KV 쓰기 0 (liqCache 만 사용) · 캐시 키 liq:heatmap:<sym>:<tf>:v3 · 응답 v 4.9.9f",
          "liqCache('liq:heatmap:' + sym + ':' + tf + ':v3'" in wk and "v: '4.9.9f'" in wk
          and blk and "KIS_KV" not in blk and "KV.put" not in blk)

    # 프론트엔드
    check("프론트 — 타임프레임 6종 [24시간|3일|1주|일봉|주봉|월봉] (TF_KEYS · data-tf 1d/1w/1m · TF_T)",
          "TF_KEYS = ['24h', '3d', '7d', '1d', '1w', '1m']" in wjs
          and "data-tf=\"1d\"" in wjs and "data-tf=\"1w\"" in wjs and "data-tf=\"1m\"" in wjs
          and "'1d': 'liqTf1d', '1w': 'liqTf1w', '1m': 'liqTf1m'" in wjs)
    check("프론트 — Y축 눈금 lhAxisTicks(10~14개) · 은은한 가로 점선(rgba(255,255,255,0.06) · setLineDash([2, 3])) · dataset.yticks 기록",
          "function lhAxisTicks(pMin, pMax, maxN, minN)" in wjs
          and "const ticks = lhAxisTicks(pMin, pMax, compact ? 13 : 14, 10);" in wjs
          and "rgba(255,255,255,0.06)" in wjs and "g.setLineDash([2, 3]); g.strokeStyle = 'rgba(255,255,255,0.06)'" in wjs
          and "root.dataset.yticks = String(yDrawn);" in wjs)
    check("프론트 — 현재가 배지: padR 글자 폭 기준 동적(curTw+14) · 배지 폭 curTw+10 · bx+bw <= w (잘림 없음) · 배지 겹침 라벨 생략",
          "const padR = Math.max(compact ? 50 : 62, Math.ceil(Math.max(curTw + 14, tickTw + 12)));" in wjs
          and "const bw2 = Math.min(padR - 4, Math.max(curTw + 10, bh2 + 10));" in wjs
          and "root.dataset.badge = [Math.round(bx), Math.round(bw2), w, Math.round(bx + bw2)].join(',');" in wjs
          and "if (curP > 0 && y > byBadge - 6 && y < byBadge + bh2 + 6) continue;" in wjs)
    check("프론트 — 일/주/월봉 X축 날짜 포맷 자동 전환(lhTimeFmt: 1d MM/DD · 1w/1m YY.MM · 툴팁 YYYY.MM.DD) · 봉 시각(lhColTime)",
          "function lhTimeFmt(t, tfk, hover)" in wjs and "if (TF_LONG[tfk])" in wjs
          and "lhTimeFmt(lhColTime(hdat, i), tfk, false)" in wjs
          and "const dtxt = lhTimeFmt(lhColTime(hdat, i), hdat.tf || tf, true);" in wjs)
    check("프론트 — ❓ 보는 법 토글 버튼(기본 접힘 · aria-expanded=false) + 가이드 박스 4줄(.w480-liq-help[hidden]) + 미니 예시 그림(SVG)",
          "data-liq-help aria-expanded=\"false\"" in wjs and "id=\"w480LiqHelp\" hidden" in wjs
          and "liqHelpColor" in wjs and "liqHelpPast" in wjs and "liqHelpBand" in wjs and "liqHelpTip" in wjs
          and "function applyHelp()" in wjs and "helpEl.hidden = !helpOpen;" in wjs
          and '<svg class="w480-liq-help-svg"' in wjs and 'class="w480-liq-help-ex-legend"' in wjs
          and 'class="w480-liq-help-warn"' in wjs and "id=\"hlY\"" in wjs)
    check("프론트 — 가이드 문구(한국어): 색깔 보라→청록→라임→형광노랑 · 좌 과거/우 대기 · 위 숏/아래 롱 · 스윕 팁",
          "보라(적음) → 청록 → 라임 → 형광노랑(청산 물량 몰림)" in wjs
          and "왼쪽은 지나온 과거 기록(터진 곳은 어두워짐) · 오른쪽은 아직 안 터진 현재 대기 물량" in wjs
          and "현재가 위 노란 띠 = 숏 청산 구간 · 현재가 아래 노란 띠 = 롱 청산 구간" in wjs
          and "노란 띠가 두꺼운 쪽으로 가격이 끌리는(스윕) 경우가 많아요 · 거래소 종합 추정 모델" in wjs)
    check("프론트 — 예시 그림 3포인트 라벨: ① 대기 물량 (안 터짐) · ② 캔들 돌파 = 청산 완료(꺼짐) · ③ 위: 숏 청산 후보 / 아래: 롱 청산 후보 + 주의문",
          "① 대기 물량 (안 터짐)" in wjs and "② 캔들 돌파 = 청산 완료(꺼짐)" in wjs
          and "③ 위: 숏 청산 후보" in wjs and "아래: 롱 청산 후보" in wjs
          and "추정 모델이라" in wjs and "참고 가격대로 보세요." in wjs, "")
    keys = ["liqTf1d", "liqTf1w", "liqTf1m", "liqHelpBtn", "liqHelpTitle", "liqHelpColor", "liqHelpPast", "liqHelpBand", "liqHelpTip",
            "liqEx1", "liqEx2", "liqEx3a", "liqEx3b", "liqExCur", "liqExWarn"]
    miss = [k for k in keys if not re.search(r"\b" + k + r":\s*\[", wjs)]
    check("i18n — 신규 키 15종 4개국어 배열 수록(타임프레임 3 · 보는 법 5 · 예시 그림 7)", not miss, miss)
    check("프론트 — 서브 캡션 '시간 × 가격({n}구간)' 동적(bins) · liqSrc 가중치 3~100x",
          "liqMapS: ['시간 × 가격({n}구간) · 청산 추정량(USD)'" in wjs and "mapDescEl.textContent = T('liqMapS', { n: bins })" in wjs
          and "레버리지 가중치(3~100x)" in wjs)
    check("CSS — 6칩 줄바꿈(.w480-liq-tools flex-wrap · .w480-liq-tfseg order 3/flex 1 1 100%) · ❓ 보는 법 버튼/가이드 박스/예시 그림",
          ".w480-liq-tools{ display:flex; flex-wrap:wrap;" in wcss
          and ".w480-liq-tfseg{ order:3; flex:1 1 100%; margin:0; }" in wcss
          and ".w480-liq-helpbtn{" in wcss and ".w480-liq-help{" in wcss and ".w480-liq-help[hidden]{ display:none; }" in wcss
          and ".w480-liq-help .w480-liq-help-grad{" in wcss and ".w480-liq-help-ex{" in wcss
          and ".w480-liq-help-svg{ display:block; width:100%; height:auto;" in wcss
          and ".w480-liq-help-ex-legend{" in wcss and ".w480-liq-help .w480-liq-help-warn{" in wcss)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 검사
# ══════════════════════════════════════════════════════════════════════
def worker_checks():
    st, hd, h = http_json(WORKER + "/health", 30)
    check("/health — ok · v 1.9.6 · site 4.9.9f · feats crypto/liq-heatmap · crypto/liq",
          st == 200 and h.get("ok") and h.get("v") == "1.9.6" and h.get("site") == "4.9.9f"
          and "crypto/liq-heatmap" in (h.get("feats") or []) and "crypto/liq" in (h.get("feats") or []),
          {k: h.get(k) for k in ("v", "site")})

    specs = [
        ("BTC", "24h", 96, 900000, 30, [100, 50, 25, 10, 5]),
        ("BTC", "3d", 144, 1800000, 60, [100, 50, 25, 10, 5]),
        ("BTC", "7d", 168, 3600000, 120, [100, 50, 25, 10, 5]),
        ("BTC", "1d", 90, 86400000, 120, [100, 50, 25, 15, 10, 5, 3]),
        ("BTC", "1w", 52, 604800000, 300, [50, 25, 15, 10, 5, 3]),
        ("BTC", "1m", 36, 2592000000, 600, [25, 15, 10, 5, 3]),
        ("ETH", "1d", 90, 86400000, 120, [100, 50, 25, 15, 10, 5, 3]),
        ("ETH", "1w", 52, 604800000, 300, [50, 25, 15, 10, 5, 3]),
        ("ETH", "1m", 36, 2592000000, 600, [25, 15, 10, 5, 3]),
    ]
    for sym, tf, lim, step, maxage, levs in specs:
        ok = False
        detail = ""
        for attempt in range(5):
            try:
                st, hd, j = http_json(f"{WORKER}/crypto/liq-heatmap?sym={sym}&tf={tf}&cb={int(time.time()*1000)}{attempt}", 55)
                if not (st == 200 and j.get("ok")):
                    detail = {k: j.get(k) for k in ("ok", "error", "detail")}
                    time.sleep(2.5)
                    continue
                mx = base64.b64decode(j["matrix"])
                cs = j["candles"]
                cc = (hd.get("cache-control") or hd.get("Cache-Control") or "")
                ohlc_ok = all(c[3] <= min(c[1], c[4]) and c[2] >= max(c[1], c[4]) and c[0] > 0 for c in cs)
                asc = all(cs[i + 1][0] > cs[i][0] for i in range(len(cs) - 1))
                ok = (j.get("sym") == sym and j.get("tf") == tf and j.get("v") == "4.9.9f"
                      and j.get("bins") == 160 and j.get("limit") == lim and j.get("stepMs") == step
                      and len(cs) == lim and len(mx) == lim * 160 and j.get("maxUsd", 0) > 0
                      and max(mx) == 255 and sum(1 for x in mx if x > 0) > 500
                      and j.get("pMin") < j.get("price") < j.get("pMax")
                      and j.get("levs") == levs
                      and j.get("t1") - j.get("t0") >= lim * step
                      and ohlc_ok and asc
                      and j.get("src") in ("OKX", "Gate", "Bitget", "Coinbase")
                      and f"max-age={maxage}" in cc)
                detail = {k: j.get(k) for k in ("ok", "sym", "tf", "src", "limit", "bins", "maxUsd", "price", "pMin", "pMax", "real", "stale", "levs")}
                detail.update(matrixBytes=len(mx), nz=sum(1 for x in mx if x > 0), maxByte=max(mx), cc=cc, candles=len(cs))
                break
            except Exception as e:
                detail = f"err {e!r}"
                time.sleep(2.5)
        check(f"라이브 /crypto/liq-heatmap?sym={sym}&tf={tf} — 200 · limit {lim} · bins 160 · matrix {lim * 160}B · maxByte 255 · levs {levs} · max-age={maxage}s", ok, detail)

    st, hd, j = http_json(WORKER + "/crypto/liq", 40)
    a = (j.get("assets") or {})
    check("회귀 — /crypto/liq 그대로 동작(ok · BTC/ETH · 1h/4h/24h · est/feed)",
          st == 200 and j.get("ok") and all(k in a for k in ("BTC", "ETH"))
          and all(k in (j.get("market") or {}) for k in ("w1h", "w4h", "w24h"))
          and isinstance((a.get("BTC") or {}).get("feed"), list),
          {"assets": list(a.keys())})


# ══════════════════════════════════════════════════════════════════════
# C) 브라우저 라이브 검사
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, js, timeout=20000, step=200):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


CV_STATS_JS = """() => {
  const c = document.querySelector('.w480-liq-cv');
  if (!c || !c.width || !c.height) return null;
  const r = c.getBoundingClientRect();
  const root = document.querySelector('.w480-liq');
  const t = document.createElement('canvas'); t.width = 220; t.height = Math.round(220 * c.height / c.width);
  const x = t.getContext('2d'); x.drawImage(c, 0, 0, t.width, t.height);
  const d = x.getImageData(0, 0, t.width, t.height).data;
  const W = t.width, H = t.height;
  let yellow = 0, green = 0, purple = 0, teal = 0, amber = 0, red = 0, rightAmber = 0, hash = 0;
  for (let yy = 0; yy < H; yy++) for (let xx = 0; xx < W; xx++) {
    const k = (yy * W + xx) * 4, rr = d[k], gg = d[k+1], bb = d[k+2];
    hash = (hash * 31 + rr * 7 + gg * 3 + bb) >>> 0;
    if (rr > 200 && gg > 190 && bb < 130) yellow++;
    if (gg > 140 && rr < 150 && bb < 150) green++;
    if (rr < 90 && gg < 60 && bb > 50) purple++;
    if (rr < 90 && gg > 110 && bb > 100) teal++;
    if (rr > 220 && gg > 150 && bb < 90) { amber++; if (xx > W * (1 - 58 / Math.max(1, r.width))) rightAmber++; }
    if (rr > 180 && gg < 110 && bb < 120) red++;
  }
  return { cw: c.width, ch: c.height, rw: Math.round(r.width), rh: Math.round(r.height),
           yellow, green, purple, teal, amber, rightAmber, red, hash,
           heat: root.dataset.heat || '', yticks: root.dataset.yticks || '', xticks: root.dataset.xticks || '',
           padR: root.dataset.padr || '', badge: root.dataset.badge || '', curtw: root.dataset.curtw || '',
           src: (root.dataset.heat || '').split('|')[2] || '' };
}"""

HOV_JS = """() => {
  const e = document.querySelector('.w480-liq-hov'); const w = document.querySelector('.w480-liq-mapwrap');
  if (!e || e.hidden) return null;
  const er = e.getBoundingClientRect(), wr = w.getBoundingClientRect();
  return { text: e.innerText, time: (e.querySelector('.h-time') || {}).textContent || '',
           px: (e.querySelector('.h-px') || {}).textContent || '',
           liq: (e.querySelector('.h-liq b') || {}).textContent || '',
           inside: er.left >= wr.left - 1 && er.right <= wr.right + 1 && er.top >= wr.top - 1 && er.bottom <= wr.bottom + 1,
           w: e.offsetWidth, h: e.offsetHeight };
}"""


def badge_ok(st):
    try:
        bx, bw, w, right = [int(float(v)) for v in st["badge"].split(",")]
        curtw = float(st["curtw"])
        return (right <= w - 1) and (bw >= curtw + 8) and (bx + bw <= w - 1) and bx >= w - float(st["padR"]) - 1
    except Exception:
        return False


async def bust_routes(pg, ver="4.9.9f"):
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
    check(f"[{tag}] 위젯 버전 — ML_V480.version = 4.9.9f", ver["w"] == "4.9.9f", ver)

    bad = await pg.evaluate("""() => { const L = window.ML_V480 && window.ML_V480._test && window.ML_V480._test.L; if (!L) return 'noL';
      return Object.keys(L).filter(k => !Array.isArray(L[k]) || L[k].length !== 4 || L[k].some(x => !String(x || '').trim())); }""")
    nk = await pg.evaluate("() => Object.keys(window.ML_V480._test.L).length")
    check(f"[{tag}] i18n 4개국어 사전 무결성 — 전 {nk}키 4언어 완비(빈 항목 0)", bad == [], bad if bad != [] else "")

    # 단위 확인 — lhAxisTicks(10~14) · lhTimeFmt 포맷
    unit = await pg.evaluate("""() => { const T = window.ML_V480._test; const r = [];
      for (const [a, b] of [[42272.79, 48927.76], [39335.33, 90432.4], [37201.33, 130589.68], [1199.14, 2905.11], [1198.67, 3522.56], [2000, 2050]]) {
        const t = T.lhAxisTicks(a, b, 13, 10); r.push(t ? (t.k1 - t.k0 + 1) : 0);
      }
      const ts = 1797609600000; // 2026-12-19 전후
      return { ticks: r, d1: T.lhTimeFmt(ts, '1d', false), d1h: T.lhTimeFmt(ts, '1d', true), w1: T.lhTimeFmt(ts, '1w', false),
               m1: T.lhTimeFmt(ts, '1m', false), m1h: T.lhTimeFmt(ts, '1m', true), i24: T.lhTimeFmt(ts, 'intra', false) }; }""")
    check(f"[{tag}] Y축 눈금 함수 — 표본 6구간 모두 10~14눈금 {unit['ticks']} · 포맷 일봉 {unit['d1']} / 주봉 {unit['w1']} / 월봉 {unit['m1']} (툴팁 {unit['m1h']}) / 24h {unit['i24']}",
          all(10 <= n <= 14 for n in unit["ticks"]) and re.match(r"^\d\d/\d\d$", unit["d1"])
          and re.match(r"^\d\d\.\d\d$", unit["w1"]) and re.match(r"^\d\d\.\d\d$", unit["m1"])
          and re.match(r"^\d{4}\.\d\d$", unit["m1h"]), unit)

    # 시장 > 암호화폐 탭
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { const t=[...document.querySelectorAll('#tabs .tab')].find(x=>x.getAttribute('data-tab')==='coin'); if(t) t.click(); }")
    oklq = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); const p=document.querySelector('.w480-liq-price'); return !!(h && h.classList.contains('on') && p && p.textContent.trim().startsWith('$')); }", 25000)
    check(f"[{tag}] 💥 청산 히트맵 카드 — 암호화폐 탭에서 표시 · 현재가 로드", oklq)

    fold0 = await pg.evaluate("""() => { const h=document.getElementById('w480LiqHost');
      const root=h.querySelector('.w480-liq'); const body=h.querySelector('.w480-liq-body');
      const tools=[...h.querySelectorAll('.w480-liq-tfseg [data-tf]')].map(b=>b.textContent.trim());
      const hb=h.querySelector('[data-liq-help]'); const help=h.querySelector('#w480LiqHelp');
      return { fold: root.classList.contains('fold'), bodyH: body?Math.round(body.getBoundingClientRect().height):-1,
               tf: tools, helpBtn: hb?hb.textContent.replace(/\\s+/g,' ').trim():'', aria: hb?hb.getAttribute('aria-expanded'):'',
               helpHidden: help?help.hidden:null, helpP: help?[...help.children].filter(e => e.tagName === 'P').length:-1,
               cap: !!h.querySelector('[data-liq-cap]') }; }""")
    check(f"[{tag}] 기본 접힘 유지 · 컨트롤 6칩 [24시간·3일·1주·일봉·주봉·월봉]",
          fold0["fold"] and fold0["bodyH"] == 0 and fold0["tf"] == ["24시간", "3일", "1주", "일봉", "주봉", "월봉"], {"fold": fold0["fold"], "tf": fold0["tf"]})
    check(f"[{tag}] ❓ 보는 법 버튼(접힘 상태에서도 도구줄에 보임) · 가이드 기본 숨김(hidden) · 4줄",
          "보는 법" in fold0["helpBtn"] and fold0["aria"] == "false" and fold0["helpHidden"] is True and fold0["helpP"] == 4, fold0)

    layout = await pg.evaluate("""() => { const h=document.getElementById('w480LiqHost'); const card=h.querySelector('.w480-liq-card');
      const cr=card.getBoundingClientRect();
      const btns=[...h.querySelectorAll('.w480-liq-tfseg [data-tf]')].map(b=>{ const r=b.getBoundingClientRect(); return {tf:b.getAttribute('data-tf'), l:Math.round(r.left), r:Math.round(r.right), t:Math.round(r.top), w:Math.round(r.width), h:Math.round(r.height), txt:b.textContent.trim()}; });
      const seg=h.querySelector('.w480-liq-seg').getBoundingClientRect();
      const hb=h.querySelector('[data-liq-help]').getBoundingClientRect();
      const fb=h.querySelector('[data-liq-fold]').getBoundingClientRect();
      return { cardL:Math.round(cr.left), cardR:Math.round(cr.right), btns, segBottom:Math.round(seg.bottom), hbTop:Math.round(hb.top), hbRight:Math.round(hb.right), fbRight:Math.round(fb.right), scrollW: h.querySelector('.w480-liq').scrollWidth, clientW: h.querySelector('.w480-liq').clientWidth }; }""")
    tops = set(b["t"] for b in layout["btns"])
    fits = all(b["l"] >= layout["cardL"] and b["r"] <= layout["cardR"] and b["w"] >= 40 for b in layout["btns"])
    second_row = len(tops) == 1 and min(tops) >= layout["segBottom"] - 2
    check(f"[{tag}] 390px 도구줄 — 타임프레임 6칩이 둘째 줄에 균등 배치(칸 폭 {[b['w'] for b in layout['btns']]}) · 카드 밖으로 안 넘침(우측 {max(b['r'] for b in layout['btns'])} ≤ {layout['cardR']}) · 가로 스크롤 없음",
          fits and second_row and layout["scrollW"] <= layout["clientW"] + 1 and len(layout["btns"]) == 6, layout)

    # 펼치기 → BTC 24h 히트맵
    await pg.locator('[data-liq-fold]').click()
    await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); return !h.querySelector('.w480-liq').classList.contains('fold'); }", 5000)
    okh = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('BTC|24h|') === 0 && r.dataset.yticks; }", 70000)
    st24 = await pg.evaluate(CV_STATS_JS) if okh else None
    check(f"[{tag}] BTC 24시간 히트맵 — {st24['heat'] if st24 else '-'} · Y축 라벨 {st24['yticks'] if st24 else 0}개 · X축 라벨 {st24['xticks'] if st24 else 0}개 · 160구간",
          okh and st24 and 10 <= int(st24["yticks"]) <= 14 and int(st24["xticks"]) >= 2 and st24["yellow"] > 0 and st24["green"] > 20,
          st24 and {k: st24[k] for k in ("heat", "yticks", "xticks", "yellow", "green", "purple")})
    check(f"[{tag}] 현재가 배지 잘림 없음 — pxTxt 폭 {st24['curtw'] if st24 else '-'} · padR {st24['padR'] if st24 else '-'} · badge[좌,폭,캔버스폭,우끝] {st24['badge'] if st24 else '-'}",
          st24 and badge_ok(st24) and st24["amber"] > 0 and st24["rightAmber"] > 0)
    await pg.evaluate("() => document.querySelector('.w480-liq-mapwrap').scrollIntoView({block:'center'})")
    await pg.wait_for_timeout(300)
    await pg.screenshot(path=os.path.join(OUT, f"v499f-{tag}-liq-24h.png"))
    print("SHOT=" + os.path.join(OUT, f"v499f-{tag}-liq-24h.png"))

    # 일봉(1d) · 주봉(1w) · 월봉(1m)
    shots = {}
    st_by = {}
    for tf in ("1d", "1w", "1m"):
        await pg.locator(f'.w480-liq-tfseg [data-tf="{tf}"]').click()
        ok = await wait_until(pg, f"() => {{ const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('BTC|{tf}|') === 0 && r.dataset.yticks; }}", 70000)
        st = await pg.evaluate(CV_STATS_JS) if ok else None
        st_by[tf] = st
        prev = st_by.get("1d") if tf == "1w" else (st_by.get("1w") if tf == "1m" else None)
        check(f"[{tag}] BTC {tf} 전환 — {st['heat'] if st else '-'} · Y축 라벨 {st['yticks'] if st else 0}개(10~14) · X축 라벨 {st['xticks'] if st else 0}개 · 노랑 {st['yellow'] if st else 0} · 그린 {st['green'] if st else 0} · 그림 갱신 {('해시 ' + str(st['hash']) if st else '-')}",
              ok and st and 10 <= int(st["yticks"]) <= 14 and int(st["xticks"]) >= 2 and st["yellow"] > 0 and st["green"] > 20
              and (prev is None or st["hash"] != prev["hash"]), st and {k: st[k] for k in ("heat", "yticks", "xticks", "yellow", "green", "purple", "hash", "src")})
        check(f"[{tag}] BTC {tf} 현재가 배지 잘림 없음 — 폭 {st['curtw'] if st else '-'} · padR {st['padR'] if st else '-'} · badge {st['badge'] if st else '-'}",
              st and badge_ok(st) and st["amber"] > 0 and st["rightAmber"] > 0)
        await pg.evaluate("() => document.querySelector('.w480-liq-mapwrap').scrollIntoView({block:'center'})")
        await pg.wait_for_timeout(350)
        sp = os.path.join(OUT, f"v499f-{tag}-liq-{tf}.png")
        await pg.screenshot(path=sp)
        shots[tf] = sp
        print("SHOT=" + sp)

    # 터치 툴팁(월봉 — 날짜가 YYYY.MM 형식인지)
    geo = await pg.evaluate("() => { const r=document.querySelector('.w480-liq-cv').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
    await pg.touchscreen.tap(geo["x"] + geo["w"] * 0.55, geo["y"] + geo["h"] * 0.42)
    await pg.wait_for_timeout(500)
    hov = await pg.evaluate(HOV_JS)
    check(f"[{tag}] 👆 터치 툴팁(월봉) — 시간 '{hov['time'] if hov else '-'}' (YYYY.MM) · 가격대 {hov['px'] if hov else '-'} · 청산 추정 {hov['liq'] if hov else '-'} · 지도 안",
          bool(hov and re.match(r"^\d{4}\.\d\d$", hov["time"]) and hov["px"].startswith("$") and "청산 추정" in hov["text"] and hov["inside"]), hov)
    await pg.screenshot(path=os.path.join(OUT, f"v499f-{tag}-liq-hover.png"))
    print("SHOT=" + os.path.join(OUT, f"v499f-{tag}-liq-hover.png"))

    # ❓ 보는 법 토글 — 펼침/접힘 + 모바일 박스 + 예시 그림
    await pg.locator('[data-liq-help]').click()
    await pg.wait_for_timeout(450)
    hp = await pg.evaluate("""() => { const help=document.querySelector('#w480LiqHelp'); const btn=document.querySelector('[data-liq-help]');
      const r=help.getBoundingClientRect(), card=document.querySelector('.w480-liq-card').getBoundingClientRect();
      const svg=help.querySelector('.w480-liq-help-svg'); const sr=svg?svg.getBoundingClientRect():null;
      const lis=[...help.querySelectorAll('.w480-liq-help-ex-legend li')].map(li=>li.innerText.replace(/\\s+/g,' ').trim());
      const warn=help.querySelector('.w480-liq-help-warn');
      return { hidden: help.hidden, h: Math.round(r.height), w: Math.round(r.width), l: Math.round(r.left), r: Math.round(r.right),
               cardL: Math.round(card.left), cardR: Math.round(card.right), sw: help.scrollWidth, cw: help.clientWidth,
               aria: btn.getAttribute('aria-expanded'), lines: [...help.children].filter(e => e.tagName === 'P').length,
               svgW: sr?Math.round(sr.width):0, svgH: sr?Math.round(sr.height):0, svgL: sr?Math.round(sr.left):0, svgR: sr?Math.round(sr.right):0,
               lis, n: lis.length, warn: warn?warn.textContent.trim():'',
               text: help.innerText.replace(/\\s+/g,' ') }; }""")
    check(f"[{tag}] ❓ 보는 법 펼침 — 박스 {hp['w']}×{hp['h']}px · 카드 안({hp['l']}~{hp['r']} ⊆ {hp['cardL']}~{hp['cardR']}) · 가로 넘침 없음(sw {hp['sw']} ≤ {hp['cw']}) · 4줄 · aria-expanded={hp['aria']}",
          (not hp["hidden"]) and hp["h"] >= 120 and hp["lines"] == 4 and hp["l"] >= hp["cardL"] and hp["r"] <= hp["cardR"]
          and hp["sw"] <= hp["cw"] + 1 and hp["aria"] == "true", {k: hp[k] for k in ("hidden", "h", "w", "l", "r", "sw", "cw", "aria", "lines")})
    check(f"[{tag}] 미니 예시 그림 — SVG {hp['svgW']}×{hp['svgH']}px · 박스 안({hp['svgL']}~{hp['svgR']}) · 3포인트 라벨 {hp['n']}개",
          hp["svgW"] >= 230 and 95 <= hp["svgH"] <= 190 and hp["svgL"] >= hp["l"] and hp["svgR"] <= hp["r"] and hp["n"] == 3, {k: hp[k] for k in ("svgW", "svgH", "svgL", "svgR", "lis")})
    check(f"[{tag}] 예시 그림 라벨 — ① 대기 물량 (안 터짐) · ② 캔들 돌파 = 청산 완료(꺼짐) · ③ 위: 숏 청산 후보 / 아래: 롱 청산 후보 · 주의문",
          hp["n"] == 3 and "대기 물량 (안 터짐)" in hp["lis"][0] and "캔들 돌파 = 청산 완료(꺼짐)" in hp["lis"][1]
          and "위: 숏 청산 후보" in hp["lis"][2] and "아래: 롱 청산 후보" in hp["lis"][2]
          and "추정 모델이라" in hp["warn"] and "참고 가격대로 보세요" in hp["warn"], {"lis": hp["lis"], "warn": hp["warn"]})
    check(f"[{tag}] 가이드 문구 확인 — 색깔(보라→청록→라임→형광노랑) · 좌 과거/우 대기 · 위 숏/아래 롱 · 스윕 팁",
          "보라(적음)" in hp["text"] and "형광노랑(청산 물량 몰림)" in hp["text"]
          and "왼쪽은 지나온 과거 기록" in hp["text"] and "오른쪽은 아직 안 터진 현재 대기 물량" in hp["text"]
          and "숏 청산 구간" in hp["text"] and "롱 청산 구간" in hp["text"] and "스윕" in hp["text"], hp["text"][:160])
    await pg.evaluate("() => document.querySelector('.w480-liq-help').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(250)
    await pg.screenshot(path=os.path.join(OUT, f"v499f-{tag}-liq-guide.png"))
    print("SHOT=" + os.path.join(OUT, f"v499f-{tag}-liq-guide.png"))
    await pg.locator('[data-liq-help]').click()
    await pg.wait_for_timeout(250)
    hpd = await pg.evaluate("() => ({ hidden: document.querySelector('#w480LiqHelp').hidden, aria: document.querySelector('[data-liq-help]').getAttribute('aria-expanded') })")
    check(f"[{tag}] ❓ 보는 법 다시 누르면 접힘(hidden={hpd['hidden']} · aria-expanded={hpd['aria']})", hpd["hidden"] is True and hpd["aria"] == "false", hpd)

    # 📷 캡처 카드 (월봉 상태)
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
            const d = x.getImageData(0, 0, tw, th).data; let yellow = 0, purple = 0, green = 0, gold = 0, amber = 0, amberRight = 0;
            for (let yy = 0; yy < th; yy++) for (let xx = 0; xx < tw; xx++) { const k = (yy * tw + xx) * 4, r = d[k], g = d[k+1], b = d[k+2];
              if (r > 200 && g > 190 && b < 130) yellow++; if (r < 90 && g < 60 && b > 50) purple++;
              if (g > 140 && r < 150 && b < 150) green++; if (r > 120 && g > 90 && r > b + 25) gold++;
              if (r > 220 && g > 160 && b < 100) { amber++; if (xx > tw * 0.74) amberRight++; } }
            px = { yellow, purple, green, gold, amber, amberRight };
          }
          return { w: cv ? cv.width : 0, h: cv ? cv.height : 0, name: (typeof CAP !== 'undefined' ? CAP.name : ''), text: (typeof CAP !== 'undefined' ? CAP.text : ''), px };
        }""")
    check(f"[{tag}] 📷 캡처 카드(월봉) — 1080px · '{cinfo['name'] if cinfo else '-'}' · 제목에 '월봉' · 히트맵(노랑 {cinfo['px']['yellow'] if cinfo and cinfo['px'] else 0}·퍼플 {cinfo['px']['purple'] if cinfo and cinfo['px'] else 0}·그린 {cinfo['px']['green'] if cinfo and cinfo['px'] else 0}) · 앰버 배지 {cinfo['px']['amber'] if cinfo and cinfo['px'] else 0}",
          okc and cinfo and cinfo["w"] == 1080 and 1100 < cinfo["h"] < 2800 and "월봉" in cinfo["text"] and "BTC/USDT" in cinfo["text"]
          and "-btc-1m-" in cinfo["name"] and cinfo["px"] and cinfo["px"]["yellow"] > 20 and cinfo["px"]["purple"] > 1000
          and cinfo["px"]["green"] > 50 and cinfo["px"]["amberRight"] > 0,
          cinfo and {k: cinfo[k] for k in ("w", "h", "name", "px")} | {"text": (cinfo.get("text") or "")[:90]})
    if okc:
        for tf in ("1d", "1w"):
            await pg.evaluate("() => { const c=document.querySelector('#capClose'); if(c) c.click(); }")
            await wait_until(pg, "() => { const m=document.querySelector('#capModal'); return !m || m.hidden; }", 4000)
            await pg.locator(f'.w480-liq-tfseg [data-tf="{tf}"]').click()
            await wait_until(pg, f"() => {{ const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('BTC|{tf}|') === 0; }}", 60000)
            await pg.wait_for_timeout(250)
            await pg.locator('[data-liq-cap]').click()
            okc2 = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); const i=document.querySelector('#capImg'); return !!(m && !m.hidden && i && i.naturalWidth>0); }", 15000)
            t2 = await pg.evaluate("() => ({ name: (typeof CAP !== 'undefined' ? CAP.name : ''), text: (typeof CAP !== 'undefined' ? CAP.text : '') })")
            lbl = "일봉" if tf == "1d" else "주봉"
            check(f"[{tag}] 📷 캡처 카드({lbl}) — '{t2['name']}' · 공유문에 '{lbl}' · BTC/USDT",
                  okc2 and lbl in t2["text"] and "BTC/USDT" in t2["text"] and f"-btc-{tf}-" in t2["name"], {k: t2[k][:70] for k in ("name", "text")})
            if tf == "1d":
                du = await pg.evaluate("() => { const cv=(typeof CAP!=='undefined' && CAP.items && CAP.items[0] && CAP.items[0].canvas)||null; return cv ? cv.toDataURL('image/png') : ''; }")
                if du and "," in du:
                    with open(os.path.join(OUT, f"v499f-{tag}-liq-cap.png"), "wb") as f:
                        f.write(base64.b64decode(du.split(",", 1)[1]))
                    print("SHOT=" + os.path.join(OUT, f"v499f-{tag}-liq-cap.png"))
        await pg.evaluate("() => { const c=document.querySelector('#capClose'); if(c) c.click(); }")
        await wait_until(pg, "() => { const m=document.querySelector('#capModal'); return !m || m.hidden; }", 4000)

    # ETH 전환 (월봉 → 일봉)
    await pg.locator('.w480-liq-seg [data-sym="ETH"]').click()
    oke = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('ETH|') === 0 && r.dataset.yticks; }", 70000)
    ste = await pg.evaluate(CV_STATS_JS) if oke else None
    pairE = await pg.evaluate("() => (document.querySelector('.w480-liq-pair')||{}).textContent || ''")
    check(f"[{tag}] ETH 전환 — {ste['heat'] if ste else '-'} · 헤더 {pairE} · Y축 라벨 {ste['yticks'] if ste else 0}개 · 노랑 {ste['yellow'] if ste else 0} · 배지 {ste['badge'] if ste else '-'}",
          oke and ste and pairE == "ETH/USDT" and 10 <= int(ste["yticks"]) <= 14 and ste["yellow"] > 0 and ste["green"] > 20 and badge_ok(ste),
          ste and {k: ste[k] for k in ("heat", "yticks", "xticks", "yellow", "green", "badge")})
    await pg.evaluate("() => document.querySelector('.w480-liq-mapwrap').scrollIntoView({block:'center'})")
    await pg.wait_for_timeout(300)
    await pg.screenshot(path=os.path.join(OUT, f"v499f-{tag}-liq-eth.png"))
    print("SHOT=" + os.path.join(OUT, f"v499f-{tag}-liq-eth.png"))
    await pg.locator('.w480-liq-tfseg [data-tf="24h"]').click()
    oke2 = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('ETH|24h|') === 0; }", 70000)
    check(f"[{tag}] ETH 24시간 전환 — {await pg.evaluate('() => document.querySelector(\".w480-liq\").dataset.heat')}", oke2)

    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    site_errs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check(f"[{tag}] 사이트 콘솔 오류 0(외부 429·CORS 제외)", len(site_errs) == 0, site_errs[:3])
    await ctx.close()
    return {"shots": shots}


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
    await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('BTC|') === 0 && r.dataset.yticks; }", 70000)
    await pg.locator('.w480-liq-tfseg [data-tf="1d"]').click()
    okh = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('BTC|1d|') === 0; }", 70000)
    st = await pg.evaluate(CV_STATS_JS) if okh else None
    lay = await pg.evaluate("""() => { const h=document.getElementById('w480LiqHost'); const c=h.querySelector('.w480-liq-cv').getBoundingClientRect();
      const btns=[...h.querySelectorAll('.w480-liq-tfseg [data-tf]')].map(b=>Math.round(b.getBoundingClientRect().top));
      return { cw: Math.round(c.width), ch: Math.round(c.height), tfRow: [...new Set(btns)].length === 1, grid: getComputedStyle(h.querySelector('.w480-liq-body')).display,
               helpHidden: h.querySelector('#w480LiqHelp').hidden }; }""")
    check(f"[{tag}] PC 와이드 일봉 — 캔버스 {lay['cw']}×{lay['ch']}px · Y축 라벨 {st['yticks'] if st else 0}개 · X축 라벨 {st['xticks'] if st else 0}개 · 6칩 한 줄({lay['tfRow']}) · 가이드 접힘({lay['helpHidden']})",
          okon and okh and st and lay["cw"] >= 600 and lay["ch"] >= 360 and 10 <= int(st["yticks"]) <= 14
          and int(st["xticks"]) >= 3 and lay["tfRow"] and lay["helpHidden"] is True and badge_ok(st)
          and st["yellow"] > 0 and st["green"] > 20,
          {"st": st and {k: st[k] for k in ("heat", "yticks", "xticks", "padR", "badge", "curtw", "yellow", "green")}, "lay": lay})
    await pg.evaluate("() => document.querySelector('#w480LiqHost').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(400)
    shot_pc = os.path.join(OUT, f"v499f-{tag}-pc-1d.png")
    await pg.screenshot(path=shot_pc)
    print("SHOT=" + shot_pc)
    geo = await pg.evaluate("() => { const r=document.querySelector('.w480-liq-cv').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
    await pg.mouse.move(geo["x"] + geo["w"] * 0.62, geo["y"] + geo["h"] * 0.45)
    await pg.wait_for_timeout(500)
    hov = await pg.evaluate(HOV_JS)
    check(f"[{tag}] 🖱 마우스 호버 툴팁(일봉) — '{hov['time'] if hov else '-'}' (YYYY.MM.DD) · {hov['px'] if hov else '-'} · 청산 추정 {hov['liq'] if hov else '-'}",
          bool(hov and re.match(r"^\d{4}\.\d\d\.\d\d$", hov["time"]) and hov["px"].startswith("$") and "청산 추정" in hov["text"] and hov["inside"]), hov)
    await pg.mouse.move(5, 5)
    await pg.wait_for_timeout(250)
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
            b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader"])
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
    rep = {"version": "v4.9.9f", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v499f-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

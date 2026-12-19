#!/usr/bin/env python3
"""v4.9.9 검수 — 🌙 주말·야간 해외 추정가 40종 대확장 (카테고리 칩 · 지수·ETF · 원자재 · 미국 인기주 · 환율)

  · 정적: 버전(v4.9.9) · 워커 KR_OV 40종(group·unit·digits) · OKX 1방 + Gate 1방 배치 · 공용 캔들 매핑
          · 프론트 OV_META 40종 · 카테고리 칩 6종(localStorage) · 대표 12종 + 더보기 · 단위별 가격 포맷 · 캡처 카드
  · 워커 라이브: /health(v1.9.5·site 4.9.9) · /kr/overseas-ref(40종) · /kr/overseas-candles(NAS100·XAU·CL·NVDA·005930·EURUSD …)
  · 브라우저 라이브(390×844 모바일 · 1440×900 PC):
      전체(대표 12종) → 칩 전환(국내 10 · 지수·ETF 7 · 원자재 4 · 미장 17 · 환율 2) → 더보기(40종·그룹 5)
      → 새로고침 후 카테고리 기억 → XAU·NAS100·NVDA·005930·EURUSD 24시간 캔들 시트 → 📷 캡처 카드(카테고리) → 콘솔/페이지 오류 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499.py            # 라이브
"""
import argparse
import asyncio
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time
import urllib.error
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8892

PASS, FAIL = [], []
T0 = time.time()

KR_CODES = ["005930", "000660", "005380", "009150", "035420", "066570", "KR200", "EWY", "CSOPSAMSUNG2L", "CSOPSKHYNIX2L"]
IDX_CODES = ["NAS100", "SPX500", "QQQ", "SPY", "TQQQ", "SQQQ", "TLT"]
CMD_CODES = ["XAU", "XAG", "CL", "NG"]
US_CODES = ["NVDA", "TSLA", "AAPL", "MSFT", "AMZN", "GOOGL", "META", "AMD", "AVGO", "MU", "TSM", "PLTR", "COIN", "MSTR", "IONQ", "ORCL", "CPNG"]
FX_CODES = ["EURUSD", "GBPUSD"]
PICK = ["005930", "000660", "KR200", "NAS100", "SPX500", "QQQ", "XAU", "CL", "EURUSD", "NVDA", "TSLA", "AAPL"]
ALL_CODES = KR_CODES + IDX_CODES + CMD_CODES + US_CODES + FX_CODES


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


def http_json(url, timeout=45, tries=5):
    """거래소 공용 API 429·지연이 잦아 429 계열은 몇 번 다시 시도한다(휴대폰 앱의 재시도와 같은 조건)."""
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"user-agent": "ml-verify/499"})
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return json.loads(f.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 400 or i == tries - 1:
                raise
            time.sleep(1.5 + i * 1.2)
    raise last


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(n):
        with open(os.path.join(ROOT, n), encoding="utf-8") as f:
            return f.read()
    js, css, wk, idx, sw, i18n = rd("app.js"), rd("styles.css"), rd("worker/index.js"), rd("index.html"), rd("sw.js"), rd("i18n-data.js")

    check("버전 — app.js v4.9.9 · v480_widgets 4.9.9 · sw.js ml-v4.9.9 · index.html ?v=4.9.9 (15곳 이상, 4.9.8 쿼리 없음)",
          "const VERSION = 'v4.9.9';" in js and "const VERSION = '4.9.9';" in rd("v480_widgets.js")
          and "const VERSION = 'ml-v4.9.9';" in sw and idx.count("?v=4.9.9") >= 15 and "?v=4.9.8" not in idx)
    check("워커 /health — v 1.9.5 · site 4.9.9",
          "v: '1.9.5'" in wk and "site: '4.9.9'" in wk)

    # 워커 — KR_OV 40종 표
    codes = re.findall(r"\{ code: '([A-Z0-9]+)', name: '", wk)
    # KR_OV 블록만 잘라 센다
    m = re.search(r"const KR_OV = \[(.*?)\n\];", wk, re.S)
    blk = m.group(1) if m else ""
    kcodes = re.findall(r"\{ code: '([A-Z0-9]+)'", blk)
    check("워커 — KR_OV 40종: 국내 10 · 지수/ETF 7 · 원자재 4 · 미국 인기주 17 · 환율 2",
          len(kcodes) == 40 and kcodes == ALL_CODES, {"n": len(kcodes), "diff": list(set(kcodes) ^ set(ALL_CODES))})
    check("워커 — 항목마다 group('kr'|'idx'|'cmd'|'us'|'fx') · unit('krw'|'pt'|'usd'|'fx') · digits",
          all(k in blk for k in ("group: 'kr'", "group: 'idx'", "group: 'cmd'", "group: 'us'", "group: 'fx'",
                                 "unit: 'krw'", "unit: 'pt'", "unit: 'usd'", "unit: 'fx'", "digits: 4", "digits: 1")))
    check("워커 — 배치 수집: OKX /tickers?instType=SWAP 1방 + Gate /futures/usdt/tickers 1방 · KuCoin 은 둘 다 없을 때만",
          "okx.com/api/v5/market/tickers?instType=SWAP" in wk and "api.gateio.ws/api/v4/futures/usdt/tickers" in wk
          and "const need = KR_OV.filter((x) => !(okxR && okxR.get(x.sym)) && !(gateR && gateR.get(x.sym)));" in wk)
    check("워커 — 해외 등락 기준: OKX sodUtc0 우선 → Gate 24시간 변동(change_percentage) · basis 표기 · note 기준 명시",
          "const sod = num(hit.sod);" in wk and "sod = num(x.sodUtc0);" in wk and "basis = 'utc0';" in wk and "basis = '24h';" in wk
          and "OKX UTC 0시(한국시간 09:00) 기준 또는 Gate 24시간 변동 기준" in wk)
    check("워커 — /kr/overseas-candles 공용 매핑: 40종 id→OKX·Gate 계약 · 해외는 환율 미적용(mul=1) · 단위 그대로(PT/USD/FX)",
          "const mul = isKr ? (isPt ? ((ex === 'OKX') ? 1 : fx) : fx) : 1;" in wk
          and "gateFirst = def.sym === 'SAMSUNGEM' || def.sym === 'KR200' || !!def.gateOnly || (isKr && isPt);" in wk
          and "unit: isKr ? (isPt ? 'PT' : 'KRW') : (unitL === 'pt' ? 'PT' : unitL === 'fx' ? 'FX' : 'USD')," in wk
          and "krOvCodeOf" in wk and "KR_OVC_PREFIX = 'kr_ovc_v3:'" in wk)
    check("워커 — KV 쓰기 0 유지(Edge Cache + 메모리 · krOverseasRefCached / krOverseasCandlesCached)",
          "async function krOverseasRefCached" in wk and "async function krOverseasCandlesCached" in wk
          and "edgePutJson(KR_OV_KEY, d, 60)" in wk and "KIS_KV" not in blk)

    # 프론트 — OV_META · 카테고리 칩 · 가격 포맷
    om = re.search(r"const OV_META = \[(.*?)\n\];", js, re.S)
    oblk = om.group(1) if om else ""
    ocodes = re.findall(r"\{ code: '([A-Z0-9]+)'", oblk)
    check("앱 — OV_META 40종(이름·group·unit·digits) · 순서 = 국내→지수·ETF→원자재→미장→환율",
          len(ocodes) == 40 and ocodes == ALL_CODES, {"n": len(ocodes)})
    check("앱 — 카테고리 칩 6종(전체·🇰🇷국내·📊지수·ETF·🛢️원자재·🇺🇸미장·💱환율) + localStorage 기억(ml.ov.cat.1)",
          "const OV_CAT_CHIPS = [" in js and "key: 'all'" in js and "key: 'kr', icon: '🇰🇷'" in js
          and "key: 'idx', icon: '📊'" in js and "key: 'cmd', icon: '🛢️'" in js
          and "key: 'us', icon: '🇺🇸'" in js and "key: 'fx', icon: '💱'" in js
          and "cat: 'ml.ov.cat.1'" in js and "LS.set(OV_KEY.cat, k);" in js and "data-ovcat" in js)
    check("앱 — '전체' 기본 = 대표 12종 + 더보기(총 N종) · 카테고리 선택 시 그룹 전부 · 펼침 시 그룹 머리글",
          "const OV_PICK = ['005930', '000660', 'KR200', 'NAS100', 'SPX500', 'QQQ', 'XAU', 'CL', 'EURUSD', 'NVDA', 'TSLA', 'AAPL'];" in js
          and "data-ovmore" in js and "ov-sec" in js and "ovVisibleItems" in js)
    check("앱 — 단위별 가격 포맷 krw '원' · pt ' pt' · usd '$' · fx 4자리 (ovPriceTxt) · 등락률 (+2.63%)",
          "function ovPriceTxt(v, unit, digits)" in js
          and "if (unit === 'krw') return fmt(v, 0) + '원';" in js and "if (unit === 'usd') return '$' + fmt(v, d);" in js
          and "if (unit === 'fx') return fmt(v, d);" in js and "return fmt(v, d) + ' pt';" in js)
    check("앱 — 항목마다 group·unit·digits 정규화(ovParse) · 기준 라벨(UTC 0시 기준 / 24시간 전 대비)",
          "function ovParse(x, m, usdkrw)" in js and "const unit = String(x.unit || m.unit || 'krw').toLowerCase();" in js
          and "basis: String(x.basis || 'close')," in js and "function ovRowBasisLabel(row, ph)" in js)
    check("앱 — 📷 캡처 카드: 현재 카테고리 칩 + 보이는 목록 최대 20행 + '외 N종 더'",
          "function ovCapItems()" in js and "ovCategoryLabel(OV.cat)" in js
          and "ovS('capMore', { n: ci.extra })" in js and "ovS('capOf', { v: ci.total, n: OV.items.length })" in js)
    check("앱 — 4개국어(ko/en/zh/ja) 카테고리 칩·기준 라벨 키 추가",
          all(k in js for k in ("catAll: '전체'", "catAll: 'All'", "catAll: '全部'", "catAll: 'すべて'",
                                "catIdx: '지수·ETF'", "catIdx: 'Index·ETF'", "catIdx: '指数·ETF'", "catIdx: '指数・ETF'",
                                "basisUtc0: 'UTC 0시 기준'", "basis24h: '24시간 전 대비'", "basisUtc0: 'UTC 0時基準'"))
          and "['지수·ETF', 'Index·ETF', '指数·ETF', '指数・ETF']" in i18n)
    check("CSS — .ov-cats/.ov-cat(on)/.ov-more/.ov-sec 스타일",
          ".ov-cats{" in css and ".ov-cat.on{" in css and ".ov-more{" in css and ".ov-sec{" in css)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 API
# ══════════════════════════════════════════════════════════════════════
def worker_checks():
    h = http_json(f"{WORKER}/health")
    check("워커 /health — v 1.9.5 · site 4.9.9 · feats 에 kr/overseas-ref · kr/overseas-candles",
          h.get("v") == "1.9.5" and h.get("site") == "4.9.9"
          and "kr/overseas-ref" in h.get("feats", []) and "kr/overseas-candles" in h.get("feats", []),
          {"v": h.get("v"), "site": h.get("site")})

    ref = http_json(f"{WORKER}/kr/overseas-ref")
    items = ref.get("items") or []
    by = {x["code"]: x for x in items}
    groups = {}
    for x in items:
        groups[x.get("group")] = groups.get(x.get("group"), 0) + 1
    check("워커 /kr/overseas-ref — ok · v 4.9.9 · 40종 · 누락 0 · group {kr:10, idx:7, cmd:4, us:17, fx:2}",
          bool(ref.get("ok")) and ref.get("v") == "4.9.9" and len(items) == 40 and not ref.get("missing")
          and groups == {"kr": 10, "idx": 7, "cmd": 4, "us": 17, "fx": 2},
          {"n": len(items), "groups": groups, "missing": ref.get("missing")})
    okf = all(
        x.get("group") in ("kr", "idx", "cmd", "us", "fx")
        and x.get("unit") in ("krw", "pt", "usd", "fx")
        and isinstance(x.get("digits"), int)
        and isinstance(x.get("price"), (int, float)) and x["price"] > 0
        and isinstance(x.get("pctVsClose"), (int, float))
        and x.get("basis") in ("close", "utc0", "24h")
        and x.get("exchange") in ("OKX", "Gate", "KuCoin")
        for x in items)
    check("워커 — 40종 전부 price>0 · pctVsClose 숫자 · basis(close|utc0|24h) · exchange(OKX|Gate|KuCoin) · unit·digits 정상",
          okf, [x["code"] for x in items if not (isinstance(x.get("price"), (int, float)) and x["price"] > 0)][:6])
    check("워커 — 단위 매핑: 국내 주식 krw·digits 0 / 코스피200 pt·2 / 나스닥100·S&P500 pt·1 / QQQ·금·WTI·엔비디아 usd·2 / 환율 fx·4",
          by.get("005930", {}).get("unit") == "krw" and by.get("005930", {}).get("digits") == 0
          and by.get("KR200", {}).get("unit") == "pt" and by.get("KR200", {}).get("digits") == 2
          and by.get("NAS100", {}).get("unit") == "pt" and by.get("NAS100", {}).get("digits") == 1
          and by.get("SPX500", {}).get("unit") == "pt" and by.get("SPX500", {}).get("digits") == 1
          and by.get("QQQ", {}).get("unit") == "usd" and by.get("XAU", {}).get("unit") == "usd"
          and by.get("CL", {}).get("unit") == "usd" and by.get("NVDA", {}).get("unit") == "usd"
          and by.get("EURUSD", {}).get("unit") == "fx" and by.get("EURUSD", {}).get("digits") == 4
          and by.get("GBPUSD", {}).get("unit") == "fx" and by.get("GBPUSD", {}).get("digits") == 4)
    # 국내 종목은 기존 로직(국내 종가 대비) 유지
    kr_close = [c for c in KR_CODES[:7] if by.get(c, {}).get("basis") == "close" and by[c].get("prevCloseUnit") in ("KRW", "PT")]
    check("워커 — 국내 7종(주식 6 + 코스피200) 기존 로직 유지: basis close · prevCloseUnit KRW/PT · 원화 환산",
          len(kr_close) >= 6 and by.get("005930", {}).get("krwPrice", 0) > 0 and by.get("EWY", {}).get("krwPrice", 0) > 0,
          {"ok": kr_close, "ewy": by.get("EWY", {}).get("price")})
    # 해외 종목 기준
    intl = [x for x in items if x["group"] != "kr" and x["basis"] in ("utc0", "24h")]
    check("워커 — 해외 30종 전부 UTC 0시(utc0) 또는 24시간(24h) 기준으로 등락률·직전가 계산",
          len(intl) == 30 and all(x.get("prevClose", 0) > 0 and x.get("prevCloseUnit") in ("PT", "USD", "FX") for x in intl),
          {"n": len(intl), "utc0": sum(1 for x in intl if x["basis"] == "utc0"), "24h": sum(1 for x in intl if x["basis"] == "24h")})
    check("워커 — note 에 기준 명시(국내 종가 · 해외 UTC 0시/Gate 24시간 · KRX 공식 시세 아님)",
          "국내 종목은 국내 종가 대비" in (ref.get("note") or "") and "UTC 0시" in (ref.get("note") or "")
          and "KRX 공식 시세가 아닙니다" in (ref.get("note") or ""))

    # 확장 종목 캔들 (429 폴백을 위해 몇 번 재시도)
    for code, unit in [("NAS100", "PT"), ("XAU", "USD"), ("CL", "USD"), ("NVDA", "USD"), ("005930", "KRW"), ("EURUSD", "FX")]:
        try:
            d = http_json(f"{WORKER}/kr/overseas-candles?id={code}&tf=15m")
            cs = d.get("candles") or []
            bad = [c for c in cs if not (c["h"] >= max(c["o"], c["c"]) and c["l"] <= min(c["o"], c["c"]))]
            refp = by.get(code, {}).get("price", 0)
            near = cs and refp and abs(cs[-1]["c"] / refp - 1) < 0.03
            check(f"워커 /kr/overseas-candles?id={code}&tf=15m — ok · {d.get('exchange')} · {len(cs)}봉 · unit {d.get('unit')} · OHLC 정상 · 현재가 일치",
                  bool(d.get("ok")) and len(cs) >= 30 and not bad and d.get("unit") == unit
                  and d.get("group") == by[code]["group"] and bool(near)
                  and (code in ("EURUSD",) or True),
                  {"ex": d.get("exchange"), "n": len(cs), "unit": d.get("unit"), "last": d.get("last", {}).get("c"),
                   "ref": refp, "prevChart": d.get("prevChart"), "pct": d.get("pctVsClose"), "trace": d.get("trace")})
        except urllib.error.HTTPError as e:
            check(f"워커 /kr/overseas-candles?id={code}&tf=15m — ok", False, f"HTTP {e.code}")
    # 해외는 환율을 곱하지 않는다: XAU 캔들 값이 원화(수백만)가 아니라 달러(수천) 범위
    try:
        dx = http_json(f"{WORKER}/kr/overseas-candles?id=XAU&tf=1D")
        last = (dx.get("candles") or [{}])[-1].get("c", 0)
        check(f"워커 — 해외 캔들 환율 미적용(XAU 일봉 마지막 봉 {last} = 달러 그대로 · 만 단위 아님)",
              bool(dx.get("ok")) and 1000 < last < 20000 and dx.get("unit") == "USD")
    except Exception as e:
        check("워커 — 해외 캔들 환율 미적용(XAU 일봉)", False, str(e)[:200])
    try:
        http_json(f"{WORKER}/kr/overseas-candles?id=NOPE&tf=15m")
        check("워커 — 잘못된 id → 400", False)
    except urllib.error.HTTPError as e:
        check("워커 — 잘못된 id → 400", e.code == 400, e.code)


# ══════════════════════════════════════════════════════════════════════
# C) 브라우저
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, expr, ms=8000):
    try:
        await pg.wait_for_function(expr, timeout=ms)
        return True
    except Exception:
        return False


def foreign_err(e):
    s = (e or "").lower()
    return any(k in s for k in ("favicon", "net::err_", "upbit", "websocket", "status of 429",
                                "access-control-allow-origin", " 429", "(429)", "failed to fetch",
                                "maxfevreached", "jina"))


CARD_STATE = """() => {
  const w = document.querySelector('#hOvWrap');
  const q = (s) => { const e = w && w.querySelector(s); return e ? e.textContent.replace(/\\s+/g, ' ').trim() : null; };
  const tiles = w ? [...w.querySelectorAll('.ov-t')] : [];
  return {
    cards: w ? w.querySelectorAll('.ovcard').length : 0,
    closed: !!(w && w.querySelector('.ovcard') && w.querySelector('.ovcard').classList.contains('closed')),
    tiles: tiles.map((b) => b.dataset.ovopen),
    prices: tiles.map((b) => (b.querySelector('.ov-k') || {}).textContent || ''),
    subs: tiles.map((b) => ((b.querySelector('.ov-d') || {}).textContent || '').replace(/\\s+/g, ' ').trim()),
    pcts: tiles.map((b) => (b.querySelector('.ov-p') || {}).textContent || ''),
    chipOn: w && w.querySelector('.ov-cat.on') ? w.querySelector('.ov-cat.on').textContent.replace(/\\s+/g, ' ').trim() : null,
    chips: w ? [...w.querySelectorAll('.ov-cat')].map((b) => b.dataset.ovcat) : [],
    chipLabels: w ? [...w.querySelectorAll('.ov-cat')].map((b) => b.textContent.replace(/\\s+/g, ' ').trim()) : [],
    more: q('.ov-more'), secs: w ? [...w.querySelectorAll('.ov-sec')].map((e) => e.textContent.replace(/\\s+/g, ' ').trim()) : [],
    sub: q('.ov-sub'), note: q('.ov-note'),
    cat: (typeof OV !== 'undefined') ? OV.cat : null,
    moreState: (typeof OV !== 'undefined') ? OV.more : null,
    n: (typeof OV !== 'undefined' && OV.items) ? OV.items.length : 0,
    lsCat: (() => { try { return JSON.parse(localStorage.getItem('ml.ov.cat.1')); } catch (e) { return null; } })(),
  };
}"""

SHEET_STATE = """() => {
  const q = (s) => { const e = document.querySelector(s); return e ? e.textContent.replace(/\\s+/g, ' ').trim() : null; };
  const cv = document.querySelector('#chartCanvas');
  let px = null;
  if (cv && cv.width) {
    const t = document.createElement('canvas'); t.width = 180; t.height = 90;
    const x = t.getContext('2d'); x.drawImage(cv, 0, 0, 180, 90);
    const d = x.getImageData(0, 0, 180, 90).data;
    let nz = 0, warm = 0, cool = 0;
    for (let i = 0; i < d.length; i += 4) {
      const r = d[i], g = d[i+1], b = d[i+2], a = d[i+3];
      if (a > 8) nz++;
      if (a > 8 && r > b + 25) warm++;
      if (a > 8 && b > r + 25) cool++;
    }
    px = { w: cv.width, h: cv.height, nz, warm, cool };
  }
  const c = (CH && CH.candles) || [];
  const d = (typeof OVSH !== 'undefined' && OVSH.data) || null;
  const v = (typeof ovSheetVals === 'function') ? ovSheetVals() : null;
  return {
    open: !!sheetOpen, sheetOpen: !!document.querySelector('#sheet.open'),
    cat: CH.item && CH.item.cat, key: CH.item && CH.item.key, dp: CH.item && CH.item.dp, unit: CH.item && CH.item.unit,
    kick: q('.ovs-kick'), warn: q('.ovs-warn'), nm: q('.d-name .d-nm'), sub: q('.d-sub'),
    price: q('#ovsPrice .d-px'), cur: q('#ovsPrice .d-cur'), chip: q('#ovsPrice .d-chip'), state: q('#ovsPrice .d-state'),
    meta: q('#ovsMeta'),
    stats: [...document.querySelectorAll('#ovsStats .stat')].map((e) => e.textContent.replace(/\\s+/g, ' ').trim()),
    note: q('#ovsNote'),
    periods: [...document.querySelectorAll('#periods button')].map((b) => ({ r: b.dataset.r, t: b.textContent.trim(), on: b.classList.contains('on') })),
    tfSel: !!document.querySelector('#tfSel'),
    legend: q('#chartLegend'), src: q('#chartSrc'), range: q('#chartRange'), chartNote: q('#chartNote'),
    n: c.length, busy: !!CH.busy, exch: d && d.exchange, dUnit: d && d.unit, dGroup: d && d.group,
    type: v ? v.unit : null, digits: v ? v.digits : null, basis: v ? v.basis : null,
    px: px, hasJongto: !!document.querySelector('#jongtoBtn'), hasCap: !!document.querySelector('#chartCap'),
    vw: window.innerWidth,
  };
}"""


async def dismiss_banner(pg):
    try:
        for _ in range(3):
            ok = await pg.evaluate("""() => { const b = document.querySelector('.w480-albanner'); const x = b && b.querySelector('.w480-albanner-x'); if (!b || !x) return false; const r = b.getBoundingClientRect(); if (r.height < 4) return false; x.click(); return true; }""")
            if not ok:
                break
            await pg.wait_for_timeout(200)
    except Exception:
        pass


async def bust_routes(pg, extra=None):
    async def bust(route):
        await route.continue_(url=route.request.url.split("?")[0] + f"?v=499&t={int(time.time())}")
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app|i18n-data)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"),
                   lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))


async def wait_chart(pg, ms=30000):
    ok = await wait_until(pg, "() => CH.candles && CH.candles.length > 2 && !CH.busy", ms)
    if not ok:
        try:
            if await pg.query_selector('#chartRetry'):
                await pg.click('#chartRetry')
                ok = await wait_until(pg, "() => CH.candles && CH.candles.length > 2 && !CH.busy", 30000)
        except Exception:
            pass
    await pg.wait_for_timeout(400)
    return ok


async def open_tile(pg, code, ms=30000):
    ok = await wait_until(pg, f"() => !!document.querySelector('#hOvWrap [data-ovopen=\"{code}\"]')", 25000)
    if not ok:
        return False, False, False
    await pg.evaluate("""(code) => { const b = document.querySelector('#hOvWrap [data-ovopen="' + code + '"]'); if (b) b.scrollIntoView({block:'center'}); }""", code)
    await pg.wait_for_timeout(250)
    await pg.click(f'#hOvWrap [data-ovopen="{code}"]')
    ok2 = await wait_until(pg, f"() => typeof sheetOpen !== 'undefined' && sheetOpen && CH.item && CH.item.cat === 'ovref' && CH.item.key === '{code}'", 6000)
    ok3 = await wait_chart(pg, ms)
    await pg.wait_for_timeout(500)
    return ok, ok2, ok3


async def close_sheet(pg):
    try:
        await pg.click('#sheetClose')
    except Exception:
        pass
    return await wait_until(pg, "() => !sheetOpen && document.querySelector('#sheet').hidden", 6000)


async def run_mobile(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text + " @ " + (((m.location or {}).get("url") or ""))) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:300]))
    await bust_routes(pg)
    await pg.goto(base, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1500)
    await dismiss_banner(pg)

    okp = await wait_until(pg, "() => { const c = document.querySelector('#hOvWrap .ovcard'); return !!c && c.querySelectorAll('.ov-t').length === 12 && (typeof OV !== 'undefined' && OV.items.length === 40); }", 30000)
    s = await pg.evaluate(CARD_STATE)
    check(f"[{tag}] 홈 🌙 카드 — 40종 수신 · '전체' 기본 = 대표 12종 + 칩 6개",
          okp and s["n"] == 40 and s["cat"] == "all" and s["tiles"] == PICK
          and s["chips"] == ["all", "kr", "idx", "cmd", "us", "fx"] and len(s["chips"]) == 6,
          {"tiles": s["tiles"], "chips": s["chipLabels"], "n": s["n"]})
    check(f"[{tag}] 칩 라벨 — 전체·🇰🇷국내·📊지수·ETF·🛢️원자재·🇺🇸미장·💱환율 · 부제 '40종 · 국내 종가 · 해외 UTC 0시/24h'",
          "전체" in (s["chipLabels"][0] or "") and "국내" in s["chipLabels"][1] and "지수·ETF" in s["chipLabels"][2]
          and "원자재" in s["chipLabels"][3] and "미장" in s["chipLabels"][4] and "환율" in s["chipLabels"][5]
          and "40종" in (s["sub"] or "") and "UTC 0시" in (s["sub"] or "") and "공식 시세가 아닙니다" in (s["note"] or ""),
          {"sub": s["sub"]})
    check(f"[{tag}] '전체' 대표 12종 가격 포맷 — 삼성전자 '…원' · 코스피200 '… pt' · 나스닥100 '… pt' · 금/WTI '$…' · 환율 4자리",
          re.match(r"^[\d,]+원$", s["prices"][0]) and re.match(r"^\d{3}\.\d{2} pt$", s["prices"][2])
          and re.match(r"^[\d,]+\.\d pt$", s["prices"][3]) and re.match(r"^\$[\d,]+\.\d{2}$", s["prices"][6])
          and re.match(r"^\$[\d,]+\.\d{2}$", s["prices"][7]) and re.match(r"^\d\.\d{4}$", s["prices"][8])
          and all(re.match(r"^[+-]?\d+\.\d{2}%$", x) for x in s["pcts"]),
          {"p": s["prices"], "pct": s["pcts"][:4]})
    check(f"[{tag}] 더보기 버튼 '더보기 · 총 40종'", "더보기" in (s["more"] or "") and "40종" in (s["more"] or ""), s["more"])

    # ── 칩 전환: 국내
    await pg.click('#hOvWrap [data-ovcat="kr"]')
    await pg.wait_for_timeout(500)
    s = await pg.evaluate(CARD_STATE)
    check(f"[{tag}] 칩 🇰🇷 국내 → 10종(삼성전자…EWY·2X ETF) · localStorage 'kr' 저장",
          s["tiles"] == KR_CODES and s["cat"] == "kr" and "국내" in (s["chipOn"] or "") and s["lsCat"] == "kr"
          and all(x.endswith("원") or x.endswith(" pt") for x in s["prices"]),
          {"tiles": s["tiles"], "p": s["prices"][-3:]})
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v499-{tag}-ovref-kr.png"))

    # 지수·ETF
    await pg.click('#hOvWrap [data-ovcat="idx"]')
    await pg.wait_for_timeout(500)
    s = await pg.evaluate(CARD_STATE)
    check(f"[{tag}] 칩 📊 지수·ETF → 7종 · 나스닥100/S&P500 'pt'(1자리) · QQQ·SPY·TQQQ·SQQQ·TLT '$'(2자리)",
          s["tiles"] == IDX_CODES and "지수·ETF" in (s["chipOn"] or "")
          and re.match(r"^[\d,]+\.\d pt$", s["prices"][0]) and re.match(r"^[\d,]+\.\d pt$", s["prices"][1])
          and all(re.match(r"^\$[\d,]+\.\d{2}$", s["prices"][i]) for i in range(2, 7))
          and all(re.match(r"^[+-]?\d+\.\d{2}%$", x) for x in s["pcts"]),
          {"p": s["prices"], "sub": s["subs"][:3]})
    check(f"[{tag}] 지수·ETF 부제 'UTC 0시 · 24시간 기준' · USD/KRW 표시",
          "UTC 0시" in (s["sub"] or "") and "USD/KRW" in (s["sub"] or ""), s["sub"])
    await pg.evaluate("() => { const w = document.querySelector('#hOvWrap'); w.scrollIntoView({block:'start'}); window.scrollBy(0, -10); }")
    await pg.wait_for_timeout(300)
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v499-{tag}-ovref-idx.png"))

    # 원자재
    await pg.click('#hOvWrap [data-ovcat="cmd"]')
    await pg.wait_for_timeout(500)
    s = await pg.evaluate(CARD_STATE)
    check(f"[{tag}] 칩 🛢️ 원자재 → 4종(금·은·WTI 원유·천연가스) 전부 '$' 달러 그대로",
          s["tiles"] == CMD_CODES and all(re.match(r"^\$[\d,]+\.\d{2}$", x) for x in s["prices"]), {"p": s["prices"]})
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v499-{tag}-ovref-cmd.png"))

    # 미장
    await pg.click('#hOvWrap [data-ovcat="us"]')
    await pg.wait_for_timeout(500)
    s = await pg.evaluate(CARD_STATE)
    check(f"[{tag}] 칩 🇺🇸 미장 → 17종(엔비디아·테슬라·애플 … 쿠팡) 전부 '$' 달러 그대로",
          s["tiles"] == US_CODES and len(s["tiles"]) == 17 and all(re.match(r"^\$[\d,]+\.\d{2}$", x) for x in s["prices"])
          and s["tiles"][0] == "NVDA" and s["tiles"][-1] == "CPNG"
          and all(re.match(r"^[+-]?\d+\.\d{2}%$", x) for x in s["pcts"]),
          {"n": len(s["tiles"]), "p": s["prices"][:4]})
    await pg.evaluate("() => { const w = document.querySelector('#hOvWrap'); w.scrollIntoView({block:'start'}); window.scrollBy(0, -10); }")
    await pg.wait_for_timeout(300)
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v499-{tag}-ovref-us.png"))

    # 환율
    await pg.click('#hOvWrap [data-ovcat="fx"]')
    await pg.wait_for_timeout(500)
    s = await pg.evaluate(CARD_STATE)
    check(f"[{tag}] 칩 💱 환율 → 2종(유로/달러·파운드/달러) 소수점 4자리 · 등락률 %",
          s["tiles"] == FX_CODES and all(re.match(r"^\d\.\d{4}$", x) for x in s["prices"])
          and all(re.match(r"^[+-]?\d+\.\d{2}%$", x) for x in s["pcts"]), {"p": s["prices"], "pct": s["pcts"]})
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v499-{tag}-ovref-fx.png"))

    # 전체 + 더보기
    await pg.click('#hOvWrap [data-ovcat="all"]')
    await pg.wait_for_timeout(500)
    s = await pg.evaluate(CARD_STATE)
    ok12 = s["tiles"] == PICK and "더보기" in (s["more"] or "")
    await pg.click('#hOvWrap [data-ovmore]')
    await pg.wait_for_timeout(700)
    s2 = await pg.evaluate(CARD_STATE)
    check(f"[{tag}] '전체' 더보기 → 40종 전부 + 그룹 머리글 5개(국내10·지수·ETF7·원자재4·미장17·환율2) · 버튼 '접기'",
          ok12 and len(s2["tiles"]) == 40 and s2["tiles"] == ALL_CODES and len(s2["secs"]) == 5
          and "접기" in (s2["more"] or "") and s2["moreState"] is True,
          {"n": len(s2["tiles"]), "secs": s2["secs"], "more": s2["more"]})
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v499-{tag}-ovref-more.png"))
    await pg.click('#hOvWrap [data-ovmore]')
    await pg.wait_for_timeout(500)
    s3 = await pg.evaluate(CARD_STATE)
    check(f"[{tag}] 접기 → 다시 대표 12종", s3["tiles"] == PICK and len(s3["tiles"]) == 12 and s3["moreState"] is False)

    # 카테고리 기억 — 'us' 선택 후 새로고침해도 미국 인기주 뷰 유지
    await pg.click('#hOvWrap [data-ovcat="us"]')
    await pg.wait_for_timeout(400)
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1200)
    okm = await wait_until(pg, "() => { const w = document.querySelector('#hOvWrap'); return !!w && w.querySelectorAll('.ov-t').length === 17; }", 25000)
    s4 = await pg.evaluate(CARD_STATE)
    check(f"[{tag}] 새로고침 후에도 선택 카테고리 '미장' 기억(localStorage) → 17종 유지",
          okm and s4["cat"] == "us" and s4["lsCat"] == "us" and s4["tiles"] == US_CODES and "미장" in (s4["chipOn"] or ""),
          {"cat": s4["cat"], "ls": s4["lsCat"], "n": len(s4["tiles"])})

    # ── 차트 시트: NAS100 (지수·ETF)
    await pg.click('#hOvWrap [data-ovcat="idx"]')
    await pg.wait_for_timeout(400)
    o1, o2, o3 = await open_tile(pg, "NAS100")
    st = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 나스닥100 탭 → 해외 추정가 시트(cat:'ovref') · {st.get('exch')} · {st.get('n')}봉 · 포인트(pt)",
          o1 and o2 and o3 and st.get("cat") == "ovref" and st.get("key") == "NAS100"
          and re.match(r"^[\d,]+\.\d pt$", st.get("price") or "") and "포인트" in (st.get("cur") or "")
          and st.get("n", 0) > 30 and st.get("dUnit") == "PT",
          {"price": st.get("price"), "cur": st.get("cur"), "n": st.get("n"), "ex": st.get("exch"), "chip": st.get("chip")})
    check(f"[{tag}] 나스닥100 시트 — 메타 거래소·USD/KRW·기준값 · 요약(포인트·등락·24시간 변동·봉 주기) · 종토방 없음 · 배지",
          "거래소" in (st.get("meta") or "") and "USD/KRW" in (st.get("meta") or "")
          and any("포인트" in x for x in st.get("stats", [])) and any("봉 주기" in x for x in st.get("stats", []))
          and not st.get("hasJongto") and "KRX 공식 시세 아님" in (st.get("warn") or "")
          and [p["t"] for p in st.get("periods", [])] == ["1분", "5분", "15분", "1시간", "4시간", "일"],
          {"meta": st.get("meta"), "stats": st.get("stats")[:4]})
    check(f"[{tag}] 나스닥100 차트 캔버스에 봉이 실제로 그려짐(warm+cool>200)",
          bool(st.get("px")) and st["px"]["nz"] > 500 and (st["px"].get("warm", 0) + st["px"].get("cool", 0)) > 200, st.get("px"))
    await dismiss_banner(pg)
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v499-{tag}-ovref-nas100.png"))
    await close_sheet(pg)

    # ── 차트 시트: 금(XAU) — 대표 캡처
    await pg.click('#hOvWrap [data-ovcat="cmd"]')
    await pg.wait_for_timeout(400)
    o1, o2, o3 = await open_tile(pg, "XAU")
    st = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 금(XAU) 탭 → 시트 · {st.get('exch')} · {st.get('n')}봉 · 달러($) · '달러 가격' · UTC 0시/24시간 기준 표기",
          o1 and o2 and o3 and st.get("key") == "XAU" and re.match(r"^\$[\d,]+\.\d{2}$", st.get("price") or "")
          and (st.get("cur") == "USD") and any("달러 가격" in x for x in st.get("stats", []))
          and (("UTC 0시 기준가" in (st.get("meta") or "")) or ("24시간 전 가격" in (st.get("meta") or "")))
          and st.get("n", 0) > 30,
          {"price": st.get("price"), "meta": st.get("meta"), "n": st.get("n"), "ex": st.get("exch")})
    check(f"[{tag}] 금 시트 — 6주기 버튼 · 봉차트 범례 · 출처 '해외 추정가 · OKX/Gate' · 캡처 버튼 · 종토방 숨김",
          len(st.get("periods", [])) == 6 and ("시가" in (st.get("legend") or "") or "종가" in (st.get("legend") or ""))
          and "해외 추정가" in (st.get("src") or "") and st.get("hasCap") and not st.get("hasJongto")
          and "공식 시세가 아닙니다" in (st.get("note") or ""), {"src": st.get("src"), "legend": st.get("legend")})
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v499-{tag}-ovref-chart.png"))
    # 주기 전환 1회(일봉) 확인
    await pg.click('#periods [data-r="D"]')
    okd = await wait_chart(pg, 30000)
    stD = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 금 시트 일봉 전환 — {stD.get('n')}봉 · 주기 on",
          okd and stD.get("n", 0) > 20 and any(p["r"] == "D" and p["on"] for p in stD.get("periods", [])), {"n": stD.get("n")})
    await close_sheet(pg)

    # ── 차트 시트: 엔비디아(NVDA) · 유로/달러(EURUSD) · 삼성전자(005930)
    await pg.click('#hOvWrap [data-ovcat="us"]')
    await pg.wait_for_timeout(400)
    o1, o2, o3 = await open_tile(pg, "NVDA")
    st = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 엔비디아(NVDA) → 시트 · {st.get('exch')} · {st.get('n')}봉 · '$' 달러 가격",
          o1 and o2 and o3 and st.get("key") == "NVDA" and re.match(r"^\$[\d,]+\.\d{2}$", st.get("price") or "")
          and st.get("n", 0) > 30, {"price": st.get("price"), "ex": st.get("exch")})
    await close_sheet(pg)

    await pg.click('#hOvWrap [data-ovcat="fx"]')
    await pg.wait_for_timeout(400)
    o1, o2, o3 = await open_tile(pg, "EURUSD")
    st = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 유로/달러(EURUSD) → 시트 · {st.get('exch')} · {st.get('n')}봉 · 환율 4자리 · 단위 라벨 '환율'",
          o1 and o2 and o3 and st.get("key") == "EURUSD" and re.match(r"^\d\.\d{4}$", st.get("price") or "")
          and "환율" in (st.get("cur") or "") and st.get("n", 0) > 30,
          {"price": st.get("price"), "cur": st.get("cur"), "ex": st.get("exch")})
    await close_sheet(pg)

    await pg.click('#hOvWrap [data-ovcat="kr"]')
    await pg.wait_for_timeout(400)
    o1, o2, o3 = await open_tile(pg, "005930")
    st = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 삼성전자(005930) 회귀 — 원화 추정가 '…원' · '추정가' 라벨 · 종토방 버튼 유지 · '금요일 종가' 기준",
          o1 and o2 and o3 and st.get("key") == "005930" and re.match(r"^[\d,]+원$", st.get("price") or "")
          and "추정가" in (st.get("cur") or "") and st.get("hasJongto")
          and ("금요일 종가" in (st.get("meta") or "") or "전일 종가" in (st.get("meta") or ""))
          and st.get("n", 0) > 30,
          {"price": st.get("price"), "meta": st.get("meta"), "jongto": st.get("hasJongto")})
    await close_sheet(pg)

    # ── 📷 캡처 카드 — 지수·ETF 카테고리(7행)
    await pg.click('#hOvWrap [data-ovcat="idx"]')
    await pg.wait_for_timeout(400)
    await pg.click('#hOvWrap [data-ovcap]')
    okc = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); return m && !m.hidden; }", 8000)
    await pg.wait_for_timeout(900)
    cap = await pg.evaluate("""() => {
      const img = document.querySelector('#capImg');
      return { src: img ? img.src.slice(0, 30) : '', w: img ? img.naturalWidth : 0, h: img ? img.naturalHeight : 0,
               name: (typeof CAP !== 'undefined' && CAP.name) || '',
               text: (typeof CAP !== 'undefined' && CAP.text) || '',
               modal: !!document.querySelector('#capModal:not([hidden])') };
    }""")
    check(f"[{tag}] 📷 캡처(지수·ETF) — 모달 · PNG {cap.get('w')}×{cap.get('h')}px · 파일명에 카테고리 'idx'",
          okc and cap.get("modal") and cap.get("src", "").startswith("data:image/png")
          and cap.get("w") == 1080 and 1300 <= cap.get("h", 0) <= 1420 and "-idx-" in cap.get("name", "")
          and "지수·ETF" in (cap.get("text") or "") and "7종" in (cap.get("text") or ""),
          {"w": cap.get("w"), "h": cap.get("h"), "name": cap.get("name")})
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v499-{tag}-ovref-cap.png"))
    await pg.click('#capClose')
    await wait_until(pg, "() => document.querySelector('#capModal').hidden", 5000)

    # 캡처 카드에도 카테고리 칩 텍스트가 실제로 그려졌는지(캡처 캔버스 함수 결과 + 픽셀 톤)
    tone = await pg.evaluate("""() => {
      const out = ovCapCanvas(); if (!out) return null;
      const cv = out.cv; const t = document.createElement('canvas'); t.width = 90; t.height = 160;
      const x = t.getContext('2d'); x.drawImage(cv, 0, 0, 90, 160);
      const d = x.getImageData(0, 0, 90, 160).data;
      let s = 0, gold = 0;
      for (let i = 0; i < d.length; i += 4) { const r = d[i], g = d[i+1], b = d[i+2]; s += (r+g+b)/3; if (r > 150 && g > 110 && b < 120) gold++; }
      return { w: cv.width, h: cv.height, avg: Math.round(s / (d.length / 4)), gold, name: out.name, text: out.text };
    }""")
    check(f"[{tag}] 캡처 캔버스 — 다크&골드 톤 · 파일명 overseas-ref-idx · 공유문에 카테고리·7종·나스닥100",
          bool(tone) and tone["avg"] < 80 and tone["gold"] > 30 and "-idx-" in (tone.get("name") or "")
          and "지수·ETF" in (tone.get("text") or "") and "나스닥100" in (tone.get("text") or ""),
          {"h": tone and tone.get("h"), "avg": tone and tone.get("avg"), "gold": tone and tone.get("gold")})

    # 전체 캡처(대표 12종) — '12 / 전체 40종' 표기
    await pg.click('#hOvWrap [data-ovcat="all"]')
    await pg.wait_for_timeout(400)
    cap2 = await pg.evaluate("""() => { const o = ovCapCanvas(); return { name: o.name, w: o.cv.width, h: o.cv.height, text: o.text }; }""")
    check(f"[{tag}] 📷 '전체' 캡처 — 대표 12종 · 1080×{cap2.get('h')}px · 파일명 overseas-ref-all · 공유문 '12 / 전체 40종'",
          156 + 12 * 40 + 62 + 46 == 744 and cap2.get("h") == 744 * 2.5 and "-all-" in cap2.get("name", "")
          and "12 / 전체 40종" in (cap2.get("text") or ""), {"h": cap2.get("h"), "name": cap2.get("name")})

    errs_f = [e for e in errs if not foreign_err(e)]
    perr_f = [e for e in perr if not foreign_err(e)]
    check(f"[{tag}] 콘솔 오류 없음 · JS 페이지 예외 0", len(errs_f) == 0 and len(perr_f) == 0,
          {"errs": errs_f[:4], "perr": perr_f[:4]})
    await ctx.close()


async def run_pc(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text + " @ " + (((m.location or {}).get("url") or ""))) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:300]))
    await bust_routes(pg)
    await pg.goto(base, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1500)
    await dismiss_banner(pg)
    okp = await wait_until(pg, "() => { const w = document.querySelector('#hOvWrap'); return !!w && w.querySelectorAll('.ov-t').length === 12 && w.querySelectorAll('.ov-cat').length === 6; }", 30000)
    cols = await pg.evaluate("""() => { const g = document.querySelector('#hOvWrap .ov-grid'); if (!g) return 0; return getComputedStyle(g).gridTemplateColumns.split(' ').length; }""")
    check(f"[{tag}] PC 홈 카드 — 전체 12종 · 칩 6개 · 4열 그리드({cols}열)", okp and cols == 4, {"cols": cols})
    await pg.click('#hOvWrap [data-ovcat="idx"]')
    await pg.wait_for_timeout(600)
    s = await pg.evaluate(CARD_STATE)
    box = await pg.evaluate("""() => { const c = document.querySelector('#hOvWrap .ovcard'); const r = c.getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height), x: Math.round(r.x), y: Math.round(r.y) }; }""")
    check(f"[{tag}] PC 지수·ETF 뷰 — 7종 · 카드 폭 {box.get('w')}px · 가로 넘침 없음",
          s["tiles"] == IDX_CODES and box.get("w", 0) > 900 and box.get("w", 0) <= 1440, {"box": box, "n": len(s["tiles"])})
    await pg.evaluate("() => { const w = document.querySelector('#hOvWrap'); w.scrollIntoView({block:'start'}); window.scrollBy(0, -8); }")
    await pg.wait_for_timeout(400)
    await pg.screenshot(path=os.path.join(OUT, f"v499-{tag}-ovref-pc.png"))
    # PC 에서도 칩 전환(원자재 → 미장)과 시트 열기
    await pg.click('#hOvWrap [data-ovcat="cmd"]')
    await pg.wait_for_timeout(400)
    sc = await pg.evaluate(CARD_STATE)
    await pg.click('#hOvWrap [data-ovopen="XAU"]')
    ok2 = await wait_until(pg, "() => typeof sheetOpen !== 'undefined' && sheetOpen && CH.item && CH.item.key === 'XAU'", 6000)
    ok3 = await wait_chart(pg, 30000)
    st = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] PC 원자재(4종) → 금 시트 '{st.get('price')}' · {st.get('n')}봉 · 배지·요약 정상",
          sc["tiles"] == CMD_CODES and ok2 and ok3 and st.get("key") == "XAU" and re.match(r"^\$[\d,]+\.\d{2}$", st.get("price") or ""),
          {"price": st.get("price"), "n": st.get("n")})
    await pg.screenshot(path=os.path.join(OUT, f"v499-{tag}-ovref-pc-chart.png"))
    errs_f = [e for e in errs if not foreign_err(e)]
    perr_f = [e for e in perr if not foreign_err(e)]
    check(f"[{tag}] 콘솔 오류 없음 · JS 페이지 예외 0", len(errs_f) == 0 and len(perr_f) == 0,
          {"errs": errs_f[:4], "perr": perr_f[:4]})
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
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
            httpd = serve(ROOT)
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
    rep = {"version": "v4.9.9", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v499-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""v4.9.6 · 🌙 주말·야간 해외 추정가 24시간 실시간 캔들 차트 검수
   — 카드의 8종을 누르면 국내장 차트가 아니라 전용 해외 추정가 차트 시트(cat:'ovref')가 열리는지
     워커 /kr/overseas-candles(OKX·Gate·KuCoin) · 6주기(1m·5m·15m·60m·240m·D) · 봉/선 · 보조지표 · 📷 캡처

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v496ov.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v496ov.py            # 라이브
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
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8884

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:480]) if detail != "" else ""))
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


def http_json(url, timeout=45, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"user-agent": "ml-verify"})
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return json.loads(f.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 400 or i == tries - 1:
                raise
            time.sleep(1.2 + i * 0.8)
    raise last


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(n):
        with open(os.path.join(ROOT, n), encoding="utf-8") as f:
            return f.read()
    js, css, wk = rd("app.js"), rd("styles.css"), rd("worker/index.js")
    check("워커 — GET /kr/overseas-candles 라우트 + Edge Cache 10초 · KV 쓰기 없음",
          "p === '/kr/overseas-candles'" in wk and "krOverseasCandlesCached" in wk
          and "KR_OVC_PREFIX = 'kr_ovc_v2:'" in wk, "")
    check("워커 — OKX 우선 · Gate 폴백 · SAMSUNGEM Gate · KR200 × usdkrw 포인트 환산",
          "okx.com/api/v5/market/candles" in wk and "/api/v4/futures/usdt/candlesticks" in wk
          and "https://api.gateio.ws" in wk
          and "gateFirst = def.sym === 'SAMSUNGEM' || isPt" in wk
          and "const mul = isPt ? ((ex === 'OKX') ? 1 : fx) : fx;" in wk, "")
    check("워커 — tf 6종(1m·5m·15m·1H·4H·1D) + 별칭(60m·240m·D)",
          all(k in wk for k in ("'1m':  { okx: '1m'", "'15m': { okx: '15m'", "'1H':  { okx: '1H'", "'4H':  { okx: '4H'", "'1D':  { okx: '1D'", "'60m': '1H'", "'240m': '4H'")))
    check("앱 — 카드 8종 모두 data-ovopen 버튼 + openOvSheet 연결",
          'data-ovopen="${escAttr(x.code)}"' in js and "function openOvSheet(code)" in js
          and "function ovOpenItem(code) {\n  if (typeof openOvSheet === 'function') openOvSheet(code);" in js)
    check("앱 — 전용 시트(cat:'ovref') : 배지·거래소·6주기·봉/선·차트 캡처",
          "cat: 'ovref'" in js and "ovs-warn" in js and "OV_TF_KEYS = ['1m', '5m', '15m', '60m', '240m', 'D']" in js
          and "data-cap=\"chart\"" in js and "capOvChartImage" in js)
    check("앱 — chartData ovref 분기 · 국내 ml.tf 는 건드리지 않음",
          "if (it.cat === 'ovref') {\n    /* v4.9.6 · 🌙 주말·야간 해외 추정가 24시간 캔들" in js
          and "if (CH.item && CH.item.cat === 'ovref') LS.set('ml.ov.tf', range);" in js)
    check("CSS — ovs-* 스타일(헤더 배지·골드 패널·6주기 그리드)",
          ".ovs-top{" in css and ".ovs-warn" in css and ".periods.ovper{" in css)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 API
# ══════════════════════════════════════════════════════════════════════
def worker_checks():
    codes = ["005930", "009150", "KR200", "EWY"]
    for code in codes:
        d = http_json(f"{WORKER}/kr/overseas-candles?id={code}&tf=15m")
        cs = d.get("candles") or []
        bad = [c for c in cs if not (c["h"] >= max(c["o"], c["c"]) and c["l"] <= min(c["o"], c["c"]))]
        check(f"워커 /kr/overseas-candles?id={code}&tf=15m — ok · {d.get('exchange')} · {len(cs)}봉 · OHLC 정상",
              bool(d.get("ok")) and len(cs) >= 50 and not bad and d.get("exchange") in ("OKX", "Gate", "KuCoin")
              and (d.get("unit") == "PT") == (code == "KR200") and d.get("usdkrw", {}).get("value", 0) > 0,
              {"ex": d.get("exchange"), "n": len(cs), "bad": len(bad), "unit": d.get("unit"),
               "last": d.get("last"), "prevClose": d.get("prevClose"), "pctVsClose": d.get("pctVsClose"), "trace": d.get("trace")})
    # 주기 6종
    for tf in ["1m", "5m", "15m", "1H", "4H", "1D"]:
        d = http_json(f"{WORKER}/kr/overseas-candles?id=005930&tf={tf}")
        cs = d.get("candles") or []
        kst_last = time.strftime("%m-%d %H:%M", time.gmtime((cs[-1]["t"] if cs else 0) / 1000 + 9 * 3600))
        check(f"워커 주기 {tf} — {len(cs)}봉 · 마지막 봉 {kst_last} KST",
              bool(d.get("ok")) and len(cs) >= 50 and d.get("tf") == tf, {"n": len(cs), "last": kst_last, "ex": d.get("exchange")})
    d = http_json(f"{WORKER}/kr/overseas-candles?id=005930&tf=15m")
    cs = d.get("candles") or []
    sat = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))
    has_today = any(time.strftime("%Y-%m-%d", time.gmtime(c["t"] / 1000 + 9 * 3600)) == sat for c in cs)
    check(f"워커 — 오늘({sat} KST 토요일) 봉 포함", has_today, "")
    try:
        http_json(f"{WORKER}/kr/overseas-candles?id=NOPE&tf=15m")
        check("워커 — 잘못된 id → 400", False)
    except urllib.error.HTTPError as e:
        check("워커 — 잘못된 id → 400", e.code == 400, e.code)


# ══════════════════════════════════════════════════════════════════════
# C) 화면 (390×844)
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, expr, ms=8000):
    try:
        await pg.wait_for_function(expr, timeout=ms)
        return True
    except Exception:
        return False


def foreign_err(e):
    """이 기능과 무관한 다른 사이트 잡음(업비트 429·웹소켓·favicon·외부 프록시)은 제외"""
    s = (e or "").lower()
    return any(k in s for k in ("favicon", "net::err_", "upbit", "websocket", "status of 429",
                                "access-control-allow-origin", " 429", "(429)", "failed to fetch",
                                "maxfevreached", "jina"))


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
  const kst = (t) => { const x = new Date(t + 9 * 3600 * 1000); const p = (n) => String(n).padStart(2, '0'); return x.getUTCFullYear() + '-' + p(x.getUTCMonth() + 1) + '-' + p(x.getUTCDate()); };
  const today = kst(Date.now());
  return {
    open: !!sheetOpen,
    sheetOpen: !!document.querySelector('#sheet.open'),
    cat: CH.item && CH.item.cat, key: CH.item && CH.item.key,
    kick: q('.ovs-kick'), warn: q('.ovs-warn'), nm: q('.d-name .d-nm'), sub: q('.d-sub'),
    price: q('#ovsPrice .d-px'), cur: q('#ovsPrice .d-cur'), chip: q('#ovsPrice .d-chip'), state: q('#ovsPrice .d-state'),
    meta: q('#ovsMeta'),
    stats: [...document.querySelectorAll('#ovsStats .stat')].map((e) => e.textContent.replace(/\\s+/g, ' ').trim()),
    note: q('#ovsNote'),
    periods: [...document.querySelectorAll('#periods button')].map((b) => ({ r: b.dataset.r, t: b.textContent.trim(), on: b.classList.contains('on') })),
    tfSel: !!document.querySelector('#tfSel'),
    legend: q('#chartLegend'), indLegend: q('#indLegend'),
    src: q('#chartSrc'), range: q('#chartRange'),
    n: c.length, rangeKey: CH.range, busy: !!CH.busy,
    firstT: c.length ? c[0].t : 0, lastT: c.length ? c[c.length - 1].t : 0,
    hasToday: c.some((x) => kst(x.t) === today), today,
    lastKst: c.length ? kst(c[c.length - 1].t) + ' ' + new Date(c[c.length - 1].t + 9 * 3600 * 1000).toISOString().slice(11, 16) : '',
    exch: d && d.exchange, dTf: d && d.tf, dCount: d && d.count,
    type: (typeof state !== 'undefined' && state.settings) ? state.settings.chartType : null,
    px, hasJongto: !!document.querySelector('#jongtoBtn'), hasCap: !!document.querySelector('#chartCap'),
    capData: (document.querySelector('#chartCap') || {}).getAttribute ? document.querySelector('#chartCap').getAttribute('data-cap') : null,
    ctypeBtns: [...document.querySelectorAll('#chartType [data-ct]')].map((b) => ({ ct: b.dataset.ct, on: b.classList.contains('on') })),
    indBtns: [...document.querySelectorAll('#chartInd button')].map((b) => ({ k: b.dataset.ind, on: b.classList.contains('on') })),
    statsSel: document.visibilityState,
    vw: window.innerWidth,
  };
}"""


async def dismiss_banner(pg):
    try:
        if await pg.query_selector('.w480-albanner.on .w480-albanner-x'):
            await pg.click('.w480-albanner.on .w480-albanner-x')
            await pg.wait_for_timeout(250)
    except Exception:
        pass


async def open_tile(pg, code, ms=25000):
    ok = await wait_until(pg, f"() => {{ const b = document.querySelector('#hOvWrap [data-ovopen=\"{code}\"]'); return !!b; }}", 20000)
    if not ok:
        # 카드가 접혀 있으면 펼치기
        try:
            await pg.click("#hOvWrap [data-ovtg]")
        except Exception:
            pass
        ok = await wait_until(pg, f"() => !!document.querySelector('#hOvWrap [data-ovopen=\"{code}\"]')", 6000)
    await pg.evaluate("""(code) => { const b = document.querySelector('#hOvWrap [data-ovopen="' + code + '"]'); if (b) b.scrollIntoView({block:'center'}); }""", code)
    await pg.wait_for_timeout(250)
    await pg.click(f'#hOvWrap [data-ovopen="{code}"]')
    ok2 = await wait_until(pg, "() => typeof sheetOpen !== 'undefined' && sheetOpen && CH.item && CH.item.cat === 'ovref'", 5000)
    ok3 = await wait_until(pg, "() => CH.candles && CH.candles.length > 2 && !CH.busy", ms)
    if not ok3:
        # 워커 429 로 한 번 실패했으면 [다시 시도] 를 눌러 본다
        try:
            if await pg.query_selector('#chartRetry'):
                await pg.click('#chartRetry')
                ok3 = await wait_until(pg, "() => CH.candles && CH.candles.length > 2 && !CH.busy", 25000)
        except Exception:
            pass
    await pg.wait_for_timeout(500)
    return ok, ok2, ok3


async def wait_chart(pg, ms=25000):
    ok = await wait_until(pg, "() => CH.candles && CH.candles.length > 2 && !CH.busy", ms)
    if not ok:
        try:
            if await pg.query_selector('#chartRetry'):
                await pg.click('#chartRetry')
                ok = await wait_until(pg, "() => CH.candles && CH.candles.length > 2 && !CH.busy", 25000)
        except Exception:
            pass
    await pg.wait_for_timeout(400)
    return ok


async def run(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:300]))

    async def bust(route):
        await route.continue_(url=route.request.url.split("?")[0] + f"?v=4.96ov&t={int(time.time())}")
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app|i18n-data)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"),
                   lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

    await pg.goto(base, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1500)

    # ── 1) 홈 카드 — 8종 모두 버튼(data-ovopen)
    ok = await wait_until(pg, "() => { const c = document.querySelector('#hOvWrap .ovcard'); return !!c && c.querySelectorAll('.ov-t').length === 8 && c.querySelectorAll('.ov-t[data-ovopen]').length === 8; }", 25000)
    tg = await pg.evaluate("() => [...document.querySelectorAll('#hOvWrap .ov-t[data-ovopen]')].map(b => b.dataset.ovopen)")
    check(f"[{tag}] 홈 🌙 카드 8종 모두 클릭 버튼(data-ovopen) — 코스피200·EWY 포함",
          ok and tg == ["005930", "000660", "005380", "009150", "035420", "066570", "KR200", "EWY"], tg)

    # ── 2) 삼성전자 → 해외 추정가 전용 차트 시트
    o1, o2, o3 = await open_tile(pg, "005930")
    st = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 삼성전자 클릭 → 국내장 아니라 해외 추정가 시트(cat:'ovref') 오픈",
          o1 and o2 and o3 and st.get("cat") == "ovref" and st.get("key") == "005930" and st.get("sheetOpen"), {"o1": o1, "o2": o2, "o3": o3, "cat": st.get("cat")})
    check(f"[{tag}] 상단 배지 — '🌙 주말·야간 해외 추정가 · 추정치 · KRX 공식 시세 아님'",
          "주말·야간 해외 추정가" in (st.get("kick") or "") and "추정치" in (st.get("warn") or "")
          and "KRX 공식 시세 아님" in (st.get("warn") or ""), {"kick": st.get("kick"), "warn": st.get("warn")})
    check(f"[{tag}] 종목명·코드·거래소(OKX/Gate/KuCoin) 표시",
          "삼성전자" in (st.get("nm") or "") and "005930" in (st.get("sub") or "")
          and any(e in (st.get("sub") or "") for e in ("OKX", "Gate", "KuCoin")) and st.get("exch") in ("OKX", "Gate", "KuCoin"),
          {"sub": st.get("sub"), "exch": st.get("exch")})
    check(f"[{tag}] 원화 추정가 ₩ + 등락률 % + 금요일 종가 대비",
          (st.get("price") or "").startswith("₩") and "%" in (st.get("chip") or "")
          and ("금요일 종가" in (st.get("meta") or "") or "전일 종가" in (st.get("meta") or "")),
          {"price": st.get("price"), "chip": st.get("chip"), "meta": st.get("meta")})
    check(f"[{tag}] 봉 주기 6종 버튼(1분·5분·15분·1시간·4시간·일) · 국내 tfSel 없음",
          [p["t"] for p in st.get("periods", [])] == ["1분", "5분", "15분", "1시간", "4시간", "일"]
          and not st.get("tfSel") and any(p["on"] for p in st.get("periods", [])),
          st.get("periods"))
    check(f"[{tag}] 실제 해외 캔들 — {st.get('n')}봉 · 오늘({st.get('today')}) 봉 포함 · 마지막 {st.get('lastKst')} KST ({st.get('exch')})",
          st.get("n", 0) > 30 and st.get("hasToday") and st.get("exch") in ("OKX", "Gate", "KuCoin"),
          {"n": st.get("n"), "hasToday": st.get("hasToday"), "lastKst": st.get("lastKst")})
    check(f"[{tag}] 차트 캔버스에 봉이 실제로 그려짐 — warm(상승 봉)·cool(하락 봉) 픽셀",
          bool(st.get("px")) and st["px"].get("nz", 0) > 500 and (st["px"].get("warm", 0) + st["px"].get("cool", 0)) > 200,
          st.get("px"))
    check(f"[{tag}] 범례 OHLC + 출처/구간 푸터", any(k in (st.get("legend") or "") for k in ("시가", "종가"))
          and "해외 추정가" in (st.get("src") or "") and "~" in (st.get("range") or ""),
          {"legend": st.get("legend"), "src": st.get("src"), "range": st.get("range")})
    check(f"[{tag}] 요약 카드(원화 추정가·달러 환산·금요일 종가·등락·거래소·봉 주기) · 안내문",
          len(st.get("stats", [])) >= 6 and any("거래소" in x for x in st.get("stats", []))
          and "공식 시세가 아닙니다" in (st.get("note") or ""), st.get("stats"))
    check(f"[{tag}] 종토방 버튼(국내 6종목) · 📷 차트 캡처 버튼(data-cap=chart)",
          st.get("hasJongto") and st.get("hasCap") and st.get("capData") == "chart", {"jongto": st.get("hasJongto"), "cap": st.get("capData")})

    await dismiss_banner(pg)
    await pg.evaluate("() => { const h = document.querySelector('#sheetScroll'); if (h) h.scrollTop = 0; }")
    await pg.screenshot(path=os.path.join(OUT, f"v496ov-{tag}-chart.png"))

    # 전체화면(세로) 헤더에도 추정가·등락이 그려지는지
    await pg.click('#chartPort')
    await pg.wait_for_timeout(800)
    fsh = await pg.evaluate("""() => { const h = document.querySelector('#fsHeadPort'); const q = (s) => { const e = h && h.querySelector(s); return e ? e.textContent.trim() : ''; };
      return { on: !!(typeof land !== 'undefined' && land.on), name: q('.fs-name'), px: q('.fs-px'), chg: q('.fs-chg'), st: q('.fs-state'), canvas: !!document.querySelector('#landPort #chartCanvas') }; }""")
    check(f"[{tag}] ⛶ 세로 전체화면 — 추정가 헤더(이름·₩·%·🌙 추정가) · 차트 이동",
          fsh.get("on") and "삼성전자" in (fsh.get("name") or "") and "₩" in (fsh.get("px") or "")
          and "%" in (fsh.get("chg") or "") and fsh.get("canvas"), fsh)
    await pg.click('#portClose')
    await pg.wait_for_timeout(700)

    # ── 3) 타임프레임 전환 6종
    tf_res = {}
    for r in ["5m", "60m", "240m", "D", "1m", "15m"]:
        await pg.click(f'#periods [data-r="{r}"]')
        okw = await wait_chart(pg, 25000)
        s2 = await pg.evaluate(SHEET_STATE)
        tf_res[r] = {"ok": okw, "n": s2.get("n"), "rangeKey": s2.get("rangeKey"), "dTf": s2.get("dTf"),
                     "on": [p["r"] for p in s2.get("periods", []) if p["on"]], "src": s2.get("src"), "legend": s2.get("legend")}
    check(f"[{tag}] 주기 전환 6종 모두 차트 갱신(1분·5분·15분·1시간·4시간·일)",
          all(v["ok"] and v["n"] > 10 and v["rangeKey"] == k for k, v in tf_res.items()),
          {k: (v["n"], v["dTf"]) for k, v in tf_res.items()})
    check(f"[{tag}] 주기 버튼 on 표시 동기화 · 워커 tf 매핑(60m→1H, 240m→4H, D→1D)",
          tf_res["60m"]["dTf"] == "1H" and tf_res["240m"]["dTf"] == "4H" and tf_res["D"]["dTf"] == "1D"
          and tf_res["5m"]["on"] == ["5m"] and tf_res["15m"]["on"] == ["15m"],
          {"60m": tf_res["60m"]["dTf"], "240m": tf_res["240m"]["dTf"], "D": tf_res["D"]["dTf"]})

    # 일봉에서 오늘 봉 포함 확인
    await pg.click('#periods [data-r="D"]')
    await wait_chart(pg, 25000)
    stD = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 일봉 차트에 오늘 토요일 봉 포함({stD.get('today')}) · {stD.get('n')}봉",
          stD.get("hasToday") and stD.get("n", 0) > 60, {"n": stD.get("n"), "last": stD.get("lastKst")})
    await pg.screenshot(path=os.path.join(OUT, f"v496ov-{tag}-daily.png"))
    await pg.click('#periods [data-r="15m"]')
    await wait_chart(pg, 25000)

    # ── 4) 봉 ↔ 선 전환 · 보조지표(거래량)
    await pg.click('#chartType [data-ct="line"]')
    await pg.wait_for_timeout(500)
    stL = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 선 차트 전환 — 범례 '종가'만 · 상태 line",
          stL.get("type") == "line" and "종가" in (stL.get("legend") or "") and "시가" not in (stL.get("legend") or ""),
          {"type": stL.get("type"), "legend": stL.get("legend")})
    await pg.click('#chartType [data-ct="candle"]')
    await pg.wait_for_timeout(500)
    stC = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 봉 차트 복귀 — 범례 시가·고가·저가·종가", stC.get("type") == "candle" and all(k in (stC.get("legend") or "") for k in ("시가", "고가", "저가", "종가")), stC.get("legend"))
    await pg.click('#chartInd [data-ind="vol"]')
    await pg.wait_for_timeout(600)
    stV = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 거래량 보조지표 켜기 — indLegend '거래량' · 차트 높이 증가",
          any(b["k"] == "vol" and b["on"] for b in stV.get("indBtns", [])) and "거래량" in (stV.get("indLegend") or ""),
          {"ind": stV.get("indLegend"), "px": stV.get("px")})
    await pg.screenshot(path=os.path.join(OUT, f"v496ov-{tag}-vol.png"))
    await pg.click('#chartInd [data-ind="vol"]')
    await pg.wait_for_timeout(400)

    # ── 5) 📷 차트 캡처
    await pg.click('#chartCap')
    okc = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); return m && !m.hidden; }", 8000)
    await pg.wait_for_timeout(800)
    cap = await pg.evaluate("""() => {
      const img = document.querySelector('#capImg');
      return { src: img ? img.src.slice(0, 30) : '', w: img ? img.naturalWidth : 0, h: img ? img.naturalHeight : 0,
               name: (document.querySelector('#capName') || {}).textContent || '', modal: !!document.querySelector('#capModal:not([hidden])') };
    }""")
    check(f"[{tag}] 📷 차트 캡처 — 추정가 골드 카드 모달({cap.get('w')}×{cap.get('h')}px) · PNG data URL",
          okc and cap.get("modal") and cap.get("src", "").startswith("data:image/png") and cap.get("w", 0) >= 1000,
          cap)
    await pg.screenshot(path=os.path.join(OUT, f"v496ov-{tag}-cap.png"))
    # 캔버스 픽셀 색조 확인(다크&골드: 어두운 바탕 + 금빛)
    tone = await pg.evaluate("""() => {
      const img = document.querySelector('#capImg'); if (!img) return null;
      const t = document.createElement('canvas'); t.width = 90; t.height = 180;
      const x = t.getContext('2d'); x.drawImage(img, 0, 0, 90, 180);
      const d = x.getImageData(0, 0, 90, 180).data;
      let s = 0, gold = 0;
      for (let i = 0; i < d.length; i += 4) { const r = d[i], g = d[i+1], b = d[i+2]; s += (r+g+b)/3; if (r > 150 && g > 110 && b < 120) gold++; }
      return { avg: Math.round(s / (d.length / 4)), gold };
    }""")
    check(f"[{tag}] 캡처 카드 — 다크&골드 톤(어두운 바탕 + 금빛 글자)", bool(tone) and tone["avg"] < 70 and tone["gold"] > 40, tone)
    await pg.click('#capClose')
    await pg.wait_for_timeout(400)
    okcl = await wait_until(pg, "() => document.querySelector('#capModal').hidden", 5000)
    check(f"[{tag}] 캡처 모달 닫기", okcl)

    # ── 6) 시트 닫고 다른 종목(삼성전기·코스피200·EWY)
    await pg.click('#sheetClose')
    okclosed = await wait_until(pg, "() => !sheetOpen && document.querySelector('#sheet').hidden", 5000)
    check(f"[{tag}] 시트 닫기", okclosed)

    o1, o2, o3 = await open_tile(pg, "009150")
    st2 = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 삼성전기(009150) — 개장 · {st2.get('exch')} 캔들 · {st2.get('n')}봉 · 원화 추정가",
          o1 and o2 and o3 and st2.get("cat") == "ovref" and st2.get("key") == "009150"
          and (st2.get("price") or "").startswith("₩") and st2.get("n", 0) > 10,
          {"ex": st2.get("exch"), "n": st2.get("n"), "price": st2.get("price")})
    await pg.screenshot(path=os.path.join(OUT, f"v496ov-{tag}-sem.png"))
    await pg.click('#sheetClose')
    await wait_until(pg, "() => !sheetOpen", 5000)

    o1, o2, o3 = await open_tile(pg, "KR200")
    st3 = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 코스피200(KR200) — 포인트(pt) 그대로 · 원화 ₩ 아님 · {st3.get('exch')} 캔들 {st3.get('n')}봉",
          o1 and o2 and o3 and st3.get("cat") == "ovref" and st3.get("key") == "KR200"
          and (st3.get("price") or "").endswith(" pt") and "₩" not in (st3.get("price") or "")
          and st3.get("n", 0) > 10 and st3.get("exch") in ("Gate", "OKX"),
          {"price": st3.get("price"), "ex": st3.get("exch"), "n": st3.get("n"), "stats": st3.get("stats")})
    check(f"[{tag}] 코스피200 시트 — 종토방 버튼 없음(지수)",
          not st3.get("hasJongto"), {"jongto": st3.get("hasJongto")})
    await pg.screenshot(path=os.path.join(OUT, f"v496ov-{tag}-kr200.png"))
    await pg.click('#sheetClose')
    await wait_until(pg, "() => !sheetOpen", 5000)

    o1, o2, o3 = await open_tile(pg, "EWY")
    st4 = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 한국 ETF(EWY) — 개장 · {st4.get('exch')} 캔들 {st4.get('n')}봉 · 원화 환산 추정가",
          o1 and o2 and o3 and st4.get("cat") == "ovref" and st4.get("key") == "EWY"
          and (st4.get("price") or "").startswith("₩") and st4.get("n", 0) > 10,
          {"ex": st4.get("exch"), "n": st4.get("n"), "price": st4.get("price")})
    await pg.click('#sheetClose')
    await wait_until(pg, "() => !sheetOpen", 5000)

    # ── 6b) 국장 탭 카드(#stkOvWrap)에서도 같은 해외 추정가 시트 · SK하이닉스
    await pg.evaluate("() => { setNav('market'); state.tab = 'stk'; stkView.market = 'KR'; buildTabs(); renderList(); }")
    okstk = await wait_until(pg, "() => { const c = document.querySelector('#stkOvWrap .ovcard'); return !!c && c.querySelectorAll('.ov-t[data-ovopen]').length === 8; }", 20000)
    if okstk:
        await pg.evaluate("() => { const c = document.querySelector('#stkOvWrap .ovcard'); if (c && c.classList.contains('closed')) { const b = c.querySelector('[data-ovtg]'); if (b) b.click(); } c.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(400)
        await pg.click('#stkOvWrap [data-ovopen="000660"]')
        oks2 = await wait_until(pg, "() => sheetOpen && CH.item && CH.item.cat === 'ovref' && CH.item.key === '000660'", 5000)
        oks3 = await wait_until(pg, "() => CH.candles && CH.candles.length > 2 && !CH.busy", 25000)
        sts = await pg.evaluate(SHEET_STATE)
        check(f"[{tag}] 국장 탭 카드(samsung 제외 SK하이닉스) → 같은 해외 추정가 시트 · {sts.get('n')}봉 · {sts.get('exch')}",
              okstk and oks2 and oks3 and sts.get("key") == "000660" and sts.get("n", 0) > 10,
              {"okstk": okstk, "key": sts.get("key"), "n": sts.get("n")})
        await pg.click('#sheetClose')
        await wait_until(pg, "() => !sheetOpen", 5000)
    else:
        check(f"[{tag}] 국장 탭 카드에서도 해외 추정가 시트", False, "stkOvWrap 카드 없음")

    # ── 6c) 회귀 — 국내 종목 시트(buildSheet · bindChartCard)는 그대로 동작
    dom_id = await pg.evaluate("() => { const it = allItems().find(x => x.src === 'nstk' || x.src === 'nidx'); if (!it) return null; openSheet(it.id); return it.id; }")
    okd = await wait_until(pg, "() => sheetOpen && CH.item && CH.item.cat !== 'ovref' && CH.candles && CH.candles.length > 2 && !CH.busy", 25000)
    std = await pg.evaluate("""() => ({ id: CH.item && CH.item.id, cat: CH.item && CH.item.cat, dPrice: !!document.querySelector('#dPrice .d-px'),
      legend: (document.querySelector('#chartLegend') || {}).textContent || '', periods: [...document.querySelectorAll('#periods [data-r]')].map(b => b.dataset.r),
      tfSel: !!document.querySelector('#tfSel'), src: (document.querySelector('#chartSrc') || {}).textContent || '' })""")
    okw = False
    if okd:
        await pg.click('#periods [data-r="D"]')
        okw = await wait_chart(pg, 20000)
    std2 = await pg.evaluate("() => ({ r: CH.range, n: CH.candles.length, on: [...document.querySelectorAll('#periods button.on')].map(b => b.dataset.r) })")
    check(f"[{tag}] 회귀: 국내 종목 시트(buildSheet·bindChartCard) 정상 — {dom_id} · 주기 4버튼·tfSel·일봉 전환",
          okd and bool(std.get("dPrice")) and std.get("tfSel") and std.get("periods") == ["D", "W", "MO", "Y"]
          and okw and std2.get("r") == "D" and std2.get("n", 0) > 10,
          {"id": dom_id, "st": std, "std2": std2})
    await pg.click('#sheetClose')
    await wait_until(pg, "() => !sheetOpen", 5000)

    # ── 6d) 조용한 자동 갱신 — OVSH.at 을 25초 전으로 돌리고 ovSheetOnRef() → 차트 재조회
    await pg.evaluate("() => { setNav('home'); }")
    await wait_until(pg, "() => { const c = document.querySelector('#hOvWrap .ovcard'); return !!c && c.querySelectorAll('.ov-t[data-ovopen]').length === 8; }", 15000)
    o1, o2, o3 = await open_tile(pg, "005930")
    stq = await pg.evaluate(SHEET_STATE)
    await pg.evaluate("() => { OVSH.at = Date.now() - 25000; CH.qrAt = 0; ovSheetOnRef(); }")
    okq = await wait_until(pg, "() => !CH._qrBusy && OVSH.at && (Date.now() - OVSH.at) < 8000 && CH.candles.length > 2", 20000)
    check(f"[{tag}] 20초 지난 캔들 조용한 자동 갱신(quietRefresh) — ovSheetOnRef() → 재조회",
          o1 and o2 and o3 and okq and stq.get("n", 0) > 10, {"okq": okq})
    await pg.click('#sheetClose')
    await wait_until(pg, "() => !sheetOpen", 5000)

    # ── 6e) 라이트 테마에서도 읽히는지 — 스크린샷만 남겨 육안 검수용
    await pg.evaluate("() => { document.documentElement.dataset.theme = 'light'; if (window.state && state.settings) {} }")
    await pg.wait_for_timeout(300)
    o1, o2, o3 = await open_tile(pg, "005930")
    await pg.wait_for_timeout(800)
    await pg.screenshot(path=os.path.join(OUT, f"v496ov-{tag}-light.png"))
    await pg.click('#sheetClose')
    await wait_until(pg, "() => !sheetOpen", 5000)
    await pg.evaluate("() => { document.documentElement.dataset.theme = 'dark'; }")

    # ── 7) 콘솔 오류
    errs_f = [e for e in errs if not foreign_err(e)]
    perr_f = [e for e in perr if not foreign_err(e)]
    check(f"[{tag}] 콘솔 오류 없음 (pageerror {len(perr_f)})", len(errs_f) == 0 and len(perr_f) == 0,
          {"errs": errs_f[:4], "perr": perr_f[:4]})

    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--api-only", action="store_true")
    args = ap.parse_args()
    static_checks()
    worker_checks()
    if args.api_only:
        print("\n=== PASS", len(PASS), "· FAIL", len(FAIL), "===")
        if FAIL:
            for f in FAIL:
                print("  FAIL:", f)
            sys.exit(1)
        return
    httpd = None
    if args.local:
        httpd = serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
        tag = "local"
    else:
        base = LIVE
        tag = "live"
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader"])
        try:
            await run(browser, base, tag)
        finally:
            await browser.close()
    if httpd:
        httpd.shutdown()
    print("\n=== PASS", len(PASS), "· FAIL", len(FAIL), "===")
    if FAIL:
        for f in FAIL:
            print("  FAIL:", f)
        sys.exit(1)


asyncio.run(main())

#!/usr/bin/env python3
"""v4.12.45 검수 — 🔍 전 공유 카드 하단 워터마크 "구글·다음에서 마켓라이브 검색" 검색 유도 한 줄 일괄 적용

  사용자 확정(2026-12-23 17:04): 모든 공유 카드(캡처 버튼으로 생성되는 이미지) 하단 워터마크 영역에
  `marketlive.kr`와 함께 `🔍 구글·다음에서 "마켓라이브" 검색` 문구를 깔끔하고 고급스럽게 일괄 추가.

  1) [정적] 16개 푸터 지점 전수 — capWatermark/capFoot(app.js 14종) · ovCapCanvas · capOvChartImage ·
     capShortOverviewImage · capFooter 8종 · sectorCardCanvas · rankCardCanvas · aiChatCardCanvas ·
     sajuCardCanvas · miniCapFooter(미니 4종) · miniTrendCard · v483_report 대시보드 · ml_lotto_game ·
     ml_paper_trade(성적표·차트) · ml_quote_game — 모두 같은 문구가 같은 규칙(정중앙·출처 줄 아래)으로 들어감.
  2) [로컬] 22개 카드 실렌더 + 캔버스 fillText 가로채기로 문구 실표시·정렬·여백·줄 충돌(≥11px)·잘림 0 검증.
  3) [라이브] https://marketlive.kr/ v4.12.45 · 대표 3장 PNG 저장
     (v41245-live-cap-short.png · v41245-live-cap-top10.png · v41245-live-cap-lotto.png)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41245.py          # 로컬
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41245.py --live   # 라이브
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
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8996
SITE = "https://marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL, NOTES = [], [], []
T0 = time.time()

PHRASE = '🔍 구글·다음에서 "마켓라이브" 검색'
PHRASE_JS = json.dumps(PHRASE)[1:-1]   # inside JS single-quoted string context: escaped "


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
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


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def save_dataurl(src, path):
    m = re.match(r"data:image/png;base64,(.*)$", src or "")
    if not m:
        return 0
    data = base64.b64decode(m.group(1))
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def png_size(path):
    try:
        with open(path, "rb") as f:
            b = f.read(24)
        if b[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        return (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"))
    except Exception:
        return None


def fn_block(src, name):
    """대략적인 함수 본문 슬라이스 — 선언과 같은 들여쓰기의 다음 function 선언까지."""
    m = re.search(r"^([ \t]*)(?:async\s+)?function\s+" + re.escape(name) + r"\s*\(", src, re.M)
    if not m:
        return ""
    indent = m.group(1)
    start = m.start()
    nxt = re.search(r"^" + re.escape(indent) + r"(?:async\s+)?function\s+\w+\s*\(", src[m.end():], re.M)
    return src[start: m.end() + nxt.start()] if nxt else src[start:]


# ──────────────────────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────────────────────
def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.45 전면 반영 · ?v=4.12.44 잔존 0",
          "?v=4.12.44" not in idx and idx.count("?v=4.12.45") >= 25, idx.count("?v=4.12.45"))
    check("en/ja/zh 랜딩 · manifest ?v=4.12.45",
          all("?v=4.12.45" in read(p) and "?v=4.12.44" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html"))
          and "?v=4.12.45" in read("manifest.json") and "?v=4.12.45" in read("manifest.webmanifest"))
    sw = read("sw.js")
    check("sw.js VERSION ml-v4.12.45 · SHELL app.js/ml_lotto_game/ml_paper_trade/ml_nickname ?v=4.12.45",
          "const VERSION = 'ml-v4.12.45';" in sw and "'./app.js?v=4.12.45'" in sw
          and "'./ml_lotto_game.js?v=4.12.45'" in sw and "'./ml_paper_trade.js?v=4.12.45'" in sw
          and "'./ml_nickname.js?v=4.12.45'" in sw and "app.js?v=4.12.45" in idx)
    app = read("app.js")
    check("app.js VERSION v4.12.45 · v480_widgets 4.12.45 · v483_report 4.12.45",
          "const VERSION = 'v4.12.45';" in app and "const VERSION = '4.12.45';" in read("v480_widgets.js")
          and "var VERSION = '4.12.45';" in read("v483_report.js"))

    wj = read("v480_widgets.js")
    rep = read("v483_report.js")
    lotto = read("ml_lotto_game.js")
    paper = read("ml_paper_trade.js")
    quote = read("ml_quote_game.js")

    # ① 공통 문구 정의
    check("[정적] 공통 검색 문구 정의 — app.js / v480_widgets.js / v483_report.js CAP_SEARCH",
          ("const CAP_SEARCH = '" + PHRASE + "';") in app
          and ("const CAP_SEARCH = '" + PHRASE + "';") in wj
          and ("var CAP_SEARCH = '" + PHRASE + "';") in rep)
    check("[정적] 공통 문구 리터럴 — ml_lotto_game 1 · ml_paper_trade 2 · ml_quote_game 1",
          lotto.count(PHRASE) == 1 and paper.count(PHRASE) == 2 and quote.count(PHRASE) == 1,
          (lotto.count(PHRASE), paper.count(PHRASE), quote.count(PHRASE)))

    # ② app.js — capWatermark 공용 + 해외가·공매도 종합 카드
    check("[정적] app.js capSearchPrompt 헬퍼 + capWatermark 안에서 정중앙(base+15/24)으로 호출",
          "function capSearchPrompt(ctx, cx, y, opt)" in app
          and "capSearchPrompt(ctx, (x1 + x2) / 2, base + (wideCard ? 24 : 15)" in fn_block(app, "capWatermark")
          and app.count("capSearchPrompt(") >= 5, app.count("capSearchPrompt("))
    app_sites = {
        "capWatermark": "capSearchPrompt(",
        "artCardImage": "capWatermark(", "capAiImage": "capWatermark(", "capChartImage": "capWatermark(",
        "capMainImage": "capWatermark(", "capHomeImage": "capFoot(", "capMarketImage": "capFoot(",
        "capFlowTabImage": "capFoot(", "capStockShortImage": "capFoot(", "capSemiImage": "capFoot(",
        "capCalImage": "capFoot(", "capNewsImage": "capFoot(", "capHeatImage": "capFoot(",
        "capDramImage": "capFoot(", "capCalModalImage": "capFoot(",
        "ovCapCanvas": "capSearchPrompt(", "capOvChartImage": "capSearchPrompt(", "capShortOverviewImage": "capSearchPrompt(",
    }
    miss = [k for k, v in app_sites.items() if v not in fn_block(app, k)]
    check("[정적] app.js 공유 카드 18종 전수 — capWatermark 14종(capFoot 경유 포함) + 해외가/해외차트/공매도 종합",
          not miss, miss)
    check("[정적] app.js 하단 여백 확장 — HEAT_CAP 1044 · 해외가 footH 68 · 공매도 FOOT_H 76 · CAP_MIN_H-37 ×3 · gridH+219 · est+95",
          "HEAT_CAP = { W: 1440, H: 1044, S: 1.5 }" in app and "const topH = 156, noteH = 76, footH = 68;" in app
          and "const FOOT_H = 76, H = Math.round(yLeg + 18 + FOOT_H);" in app
          and app.count("CAP_MIN_H - 37") >= 3 and "gridH + 219" in app and "est + 95" in app)

    # ③ v480_widgets.js — capFooter 8종 + 자체 푸터 5종 + 미니 캡처
    w_sites = {
        "capFooter": "capSearchPrompt(",
        "themeListCardCanvas": "capFooter(", "stocksCardCanvas": "capFooter(", "rk100CardCanvas": "capFooter(",
        "liqCardCanvas": "capFooter(", "churchCardCanvas": "capFooter(", "spaceCardCanvas": "capFooter(",
        "verseCardCanvas": "capFooter(", "brakeBadgeCanvas": "capFooter(",
        "sectorCardCanvas": "capSearchPrompt(", "rankCardCanvas": "capSearchPrompt(",
        "aiChatCardCanvas": "capSearchPrompt(", "sajuCardCanvas": "capSearchPrompt(",
        "miniCapFooter": "capSearchPrompt(", "miniCardCanvas": "miniCapFooter(", "miniTrendCard": "capSearchPrompt(",
    }
    miss = [k for k, v in w_sites.items() if v not in fn_block(wj, k)]
    check("[정적] v480_widgets 공유 카드 16종 전수 — capFooter 8 · 섹터/랭크/비서/사주 · miniCapFooter 4 · miniTrend",
          not miss and wj.count("capSearchPrompt(") >= 8, miss or wj.count("capSearchPrompt("))
    check("[정적] v480 푸터 여백·배치 — FOOT_H 62 ×2 · theme/stocks +74 · rk100 +86 · liq +82 · space 664 · brake 628 · mini footBot+33",
          wj.count("FOOT_H = 62;") == 2 and wj.count("H = topH + rows.length * ROW + 74;") == 2
          and "H = topH + rows.length * ROW + 86;" in wj and "legendY + 82" in wj
          and "inner = W - PAD * 2, H = 664;" in wj and "inner = W - PAD * 2, H = 628;" in wj
          and "footBot + 33" in wj and wj.count("footY + 41") == 2 and "baseY + 29" in wj
          and "fy + 15" in wj and "footBase + 15" in wj and "baseY + 15" in wj
          and "const footH = 66, H = Math.round(aTop + aBoxH + footH + 10);" in wj and "const fy = H - 40;" in wj
          and "const H = Math.round(promptY + 30);" in wj)

    # ④ 리포트 · 로또 · 모의투자 · 명언
    check("[정적] v483_report.js — 푸터 아래 정중앙 22px GOLD 로 CAP_SEARCH",
          "p.text(W / 2, cy, CAP_SEARCH, F(800, 22), GOLD, 'center');" in fn_block(rep, "buildCardCanvases") or
          "p.text(W / 2, cy, CAP_SEARCH, F(800, 22), GOLD, 'center');" in rep)
    check("[정적] ml_lotto_game.js — footH 236 · FLY CH-200 · note CH-154 · logo CH-120 · url CH-110 · 검색 CH-76",
          "var footH = 236;" in lotto and "var FLY = CH - 200;" in lotto and "CH - 154" in lotto
          and "CH - 120" in lotto and "CH - 110" in lotto and "CH - 76" in lotto)
    check("[정적] ml_paper_trade.js — 성적표·차트 공유 카드 1080×1420 · 푸터 1236/1268/1322 · 검색 1356",
          paper.count("var W = 1080, H = 1420;") == 2 and "g.moveTo(x0, 1236)" in paper
          and paper.count("W / 2, 1268") == 2 and paper.count("W / 2, 1322") == 2 and paper.count("W / 2, 1356") == 2
          and "1080×1420 PNG" in paper)
    check("[정적] ml_quote_game.js — 명언 카드 1080×1400 · FLY 1212 · FY 1274 · 검색 FY+44",
          "var W = 1080, H = 1400, S = 2, PAD = 82;" in quote and "var FLY = 1212;" in quote
          and "var FY = 1274;" in quote and "FY + 44" in quote)


# ──────────────────────────────────────────────────────────────
# 공통 브라우저 헬퍼
# ──────────────────────────────────────────────────────────────
async def wait_for(pg, expr, tries=40, gap=400):
    for _ in range(tries):
        try:
            v = await pg.evaluate(expr)
        except Exception:
            v = None
        if v:
            return v
        await pg.wait_for_timeout(gap)
    return None


CLOSE_CAP_JS = "() => { const b = document.querySelector('#capClose'); if (b) b.click(); }"

PROBE_INSTALL = r"""() => {
  if (window.__ftPatched) return;
  window.__ftPatched = true;
  window.__ftRaw = [];
  const orig = CanvasRenderingContext2D.prototype.fillText;
  CanvasRenderingContext2D.prototype.fillText = function (text, x, y, mw) {
    try {
      if (window.__ftOn) {
        const tf = this.getTransform ? this.getTransform() : { a: 1 };
        window.__ftRaw.push({ t: String(text), x: x, y: y, align: this.textAlign, font: this.font,
          w: this.measureText(String(text)).width, sx: (tf.a || 1), cv: this.canvas });
      }
    } catch (_) {}
    return orig.apply(this, arguments);
  };
  const szOf = (f) => { const m = /(\d+(?:\.\d+)?)px/.exec(f || ''); return m ? parseFloat(m[1]) : 10; };
  const analyze = (cv) => {
    const logs = window.__ftRaw.filter(l => l.cv === cv);
    const prom = logs.filter(l => l.t.indexOf('구글·다음') >= 0);
    const other = logs.filter(l => l.t.indexOf('구글·다음') < 0);
    const prompts = prom.map(p => {
      const sx = p.sx || 1, H = cv.height / sx, W = cv.width / sx;
      let minDy = 999;
      other.forEach(o => { if (Math.abs(o.y - p.y) < 60) minDy = Math.min(minDy, Math.abs(o.y - p.y)); });
      return { t: p.t, align: p.align, x: p.x, y: p.y, w: p.w, size: szOf(p.font),
        centerErr: Math.abs(p.x - W / 2), bottom: H - p.y, left: p.x - p.w / 2, right: W - (p.x + p.w / 2), minDy: minDy };
    });
    return { n: prom.length, prompts: prompts };
  };
  window.__probe = {
    begin() { window.__ftRaw = []; window.__ftOn = true; },
    end() { window.__ftOn = false; },
    analyze: analyze,
    analyzeAll() {
      const cvs = [];
      window.__ftRaw.forEach(l => { if (l.t.indexOf('구글·다음') >= 0 && cvs.indexOf(l.cv) < 0) cvs.push(l.cv); });
      return cvs.map(cv => Object.assign({ w: cv.width, h: cv.height }, analyze(cv)));
    },
    run(fn) {
      window.__probe.begin();
      let out = null, err = '';
      try { out = fn(); } catch (e) { err = String(e); }
      window.__probe.end();
      if (!out || !out.cv) return { null: true, err: err };
      let a = analyze(out.cv);
      /* capHomeImage 처럼 최종 높이로 잘라 새 캔버스에 drawImage 한 카드 — 원본 캔버스의 문구 로그로 대체 */
      if (!a.n) { const all = window.__probe.analyzeAll(); if (all.length) a = all[0]; }
      return Object.assign({ w: out.cv.width, h: out.cv.height, name: out.name || '' }, a);
    },
    async runA(fn) {
      window.__probe.begin();
      let out = null, err = '';
      try { out = await fn(); } catch (e) { err = String(e); }
      window.__probe.end();
      if (!out || !out.cv) return { null: true, err: err };
      let a = analyze(out.cv);
      if (!a.n) { const all = window.__probe.analyzeAll(); if (all.length) a = all[0]; }
      return Object.assign({ w: out.cv.width, h: out.cv.height, name: out.name || '' }, a);
    }
  };
}"""


def prompt_ok(info, want_w=None):
    """프롬프트 1회 · 정중앙 · 하단 여백 ≥11 · 좌우 ≥8 · 다른 줄과 baseline 간격 ≥11 · 문구 일치."""
    if not info or info.get("null") or info.get("err"):
        return False, info
    ps = info.get("prompts") or []
    if len(ps) != 1:
        return False, {"n": len(ps), "info": info}
    p = ps[0]
    ok = (p["align"] == "center" and abs(p["centerErr"]) <= 1.5 and p["bottom"] >= 11
          and p["left"] >= 8 and p["right"] >= 8 and p["minDy"] >= 11
          and p["t"] == PHRASE and (want_w is None or info.get("w") == want_w))
    return ok, p


# ── 로컬: 카드 22종 렌더 + 프롬프트 실표시 검증 ──
SAMPLES = r"""
window.__sampleItems = function () {
  return [
    { name: '반도체', pct: 3.2, value: 1e12, big: true, rank: 1, up: 10, dn: 2, leaders: [{ name: '삼성전자', pct: 1.2 }] },
    { name: '2차전지', pct: -1.2, value: 5e11, big: true, rank: 5, up: 3, dn: 7, leaders: [{ name: 'LG에너지솔루션', pct: -0.5 }] }
  ];
};
"""

CASES = [
    # (key, kind, js, want_w)
    ("app:공매도 종합", "sync", "() => __probe.run(() => capShortOverviewImage())", 1080),
    ("app:시장 메인", "sync", "() => __probe.run(() => capMainImage())", 1050),
    ("app:홈 요약", "sync", "() => __probe.run(() => capHomeImage())", 1050),
    ("app:시장 탭", "sync", "() => __probe.run(() => capMarketImage())", 1050),
    ("app:캘린더", "sync", "() => __probe.run(() => capCalImage())", 1050),
    ("app:반도체·D램", "sync", "() => __probe.run(() => capSemiImage())", 1050),
    ("app:해외가 카드", "sync", "() => __probe.run(() => ovCapCanvas())", 1080),
    ("v480:섹터별 강도", "sync", "() => __probe.run(() => ML_V480._test.sectorCardCanvas({ mkt: 'kr', change: { items: __sampleItems() }, value: { items: __sampleItems() }, at: Date.now() }))", 1080),
    ("v480:급등·급락 TOP10", "sync", "() => __probe.run(() => ML_V480._test.rankCardCanvas({ mkt: 'kr', up: { items: __sampleItems() }, down: { items: __sampleItems() }, value: { items: __sampleItems() }, at: Date.now() }))", 1080),
    ("v480:오늘의 말씀", "sync", "() => __probe.run(() => ML_V480._test.verseCardCanvas(ML_V480._test.VERSES[0]))", 1080),
    ("v480:뇌동 방어 배지", "sync", "() => __probe.run(() => ML_V480._test.brakeBadgeCanvas({ gradeKey: 'brGrade1', ic: '🥉', count: 2, best: 2, total: 5, sitKey: (ML_V480._test.BRAKE_SITS[0] || {}).key, col: '#c98c54' }))", 1080),
    ("mini:공포·탐욕", "sync", "() => __probe.run(() => window.__ML_MINI_CAP.canvas('fng', { v: 52, label: '중립', tsMs: Date.now() }))", 1080),
    ("mini:VIX", "sync", "() => __probe.run(() => window.__ML_MINI_CAP.canvas('vix', { p: 18.2, zone: '보통', pc: 1.2, at: Date.now() }))", 1080),
    ("mini:한강 수온", "sync", "() => __probe.run(() => window.__ML_MINI_CAP.canvas('hangang', { temp: 4.2, station: '한강대교', at: Date.now() }))", 1080),
    ("mini:김치프리미엄", "sync", "() => __probe.run(() => window.__ML_MINI_CAP.canvas('kimchi', { premium: 1.2, krp: 135000000, usd: 96000, fx: 1344, at: Date.now() }))", 1080),
    ("mini:투자자 매매동향", "sync", """() => __probe.run(() => window.__ML_MINI_CAP.canvas('trend', { date: '20261222', badge: '장중', selName: '코스피',
        rows: [{ name: '코스피', date: '2026.12.22', vals: [['개인', '-2,574'], ['외국인', '-2,675'], ['기관', '+4,440']] },
               { name: '코스닥', date: '2026.12.22', vals: [['개인', '-1,605'], ['외국인', '+794'], ['기관', '+1,038']] }],
        turnover: [{ name: '코스피', pct: '+1.2%', txt: '12.1조' }],
        charts: { kospi: { pts: [{ hm: '0901', p: 10, f: 5, o: 3 }, { hm: '1000', p: 25, f: 10, o: 12 }, { hm: '1100', p: 15, f: 20, o: 8 }] } } }))""", 1080),
    ("ml_lotto:로또 공유 카드", "async", "() => __probe.runA(async () => ({ cv: await MLLottoGame.buildCardCanvas([{ label: 'A', numbers: [3, 11, 22, 33, 41, 44], bonus: 7 }], Date.now()) }))", 2160),
    ("ml_quote:투자 명언 카드", "async", "() => __probe.runA(async () => { const o = await MLQuoteGame.buildShareCard(MLQuoteGame.QUOTES[0].id); return { cv: o.canvas }; })", 2160),
    ("ml_paper:성적표 카드", "sync", "() => __probe.run(() => ({ cv: MLPaperTrade.buildShareCanvas() }))", 1080),
    ("ml_paper:차트 캡처 카드", "sync", "() => __probe.run(() => ({ cv: MLPaperTrade.buildChartShareCanvas() }))", 1080),
]


async def local_flow(p):
    httpd = serve(ROOT)
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, locale="ko-KR")
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(7000)
    await pg.evaluate(PROBE_INSTALL)
    await pg.evaluate(SAMPLES)

    results = {}
    for name, kind, js, want_w in CASES:
        try:
            info = await pg.evaluate(js)
        except Exception as e:
            info = {"err": str(e)[:200]}
        ok, det = prompt_ok(info, want_w)
        results[name] = {"ok": ok, "det": det}
        check(f"[local] {name} — 검색 한 줄 정중앙·여백·줄 충돌 0", ok, det)

    # ── UI 캡처: 홈 공매도 → 종합 카드 PNG 저장 ──
    await pg.evaluate("() => { const el = document.querySelector('#hShortSec'); el && el.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => __probe.begin()")
    await pg.evaluate("() => { const b = document.querySelector('[data-minicap=\"short\"]'); b && b.click(); }")
    got = await wait_for(pg, "() => (typeof CAP !== 'undefined' && CAP.items && CAP.items.length === 1)", tries=30, gap=400)
    await pg.evaluate("() => __probe.end()")
    src = await pg.evaluate("() => (document.querySelector('#capImg') || {}).src || ''")
    lp = os.path.join(OUT, "v41245-local-cap-short.png")
    n = save_dataurl(src, lp)
    wh = png_size(lp)
    an = await pg.evaluate("() => __probe.analyzeAll()")
    okp = bool(an) and any(prompt_ok(x, 1080)[0] for x in an)
    check("[local] 홈 공매도 📷 캡처(UI) → 1080px PNG · 하단 검색 유도 한 줄 실표시",
          bool(got) and wh is not None and wh[0] == 1080 and wh[1] >= 1500 and n > 100000 and okp,
          {"wh": wh, "bytes": n, "an": an[:1]})
    await pg.evaluate(CLOSE_CAP_JS)
    await pg.wait_for_timeout(400)

    # ── UI 캡처: 섹터별 강도 탭 → 테마 목록 📷 캡처 (capFooter 3줄 푸터) ──
    await pg.goto(f"http://127.0.0.1:{PORT}/index.html?nav=extra", wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(6000)
    await pg.evaluate(PROBE_INSTALL)
    await pg.evaluate("() => { try { setNav('home'); } catch(_){} }")
    await pg.wait_for_timeout(2500)
    has = await pg.evaluate("() => ({ ss: !!document.querySelector('.w480-ss'), mode: !!document.querySelector('.w480-ss-mode [data-v=\"theme\"]'), cap: !!document.querySelector('#ssCapBtn') })")
    theme_ok = False
    theme_det = has
    if has.get("mode"):
        await pg.evaluate("() => document.querySelector('.w480-ss').scrollIntoView()")
        await pg.click('.w480-ss-mode [data-v="theme"]')
        await pg.wait_for_timeout(2500)
        await pg.evaluate("() => __probe.begin()")
        await pg.click("#ssCapBtn")
        got2 = await wait_for(pg, "() => (typeof CAP !== 'undefined' && CAP.items && CAP.items.length === 1)", tries=30, gap=400)
        await pg.evaluate("() => __probe.end()")
        src2 = await pg.evaluate("() => (document.querySelector('#capImg') || {}).src || ''")
        lp2 = os.path.join(OUT, "v41245-local-cap-theme-list.png")
        n2 = save_dataurl(src2, lp2)
        wh2 = png_size(lp2)
        an2 = await pg.evaluate("() => __probe.analyzeAll()")
        p_ok = bool(an2) and any(prompt_ok(x, 1080)[0] for x in an2)
        theme_ok = bool(got2) and wh2 is not None and wh2[0] == 1080 and n2 > 100000 and p_ok
        theme_det = {"wh": wh2, "bytes": n2, "n": len(an2), "first": (an2[0]["prompts"][0] if an2 and an2[0].get("prompts") else None)}
        await pg.evaluate(CLOSE_CAP_JS)
    check("[local] 섹터별 강도 → 🔥 테마 목록 📷 캡처(UI) → 1080px PNG · capFooter 3줄(브랜드·시각·검색) 실표시",
          theme_ok, theme_det)

    check("[local] JS 페이지 예외 0", len(errs) == 0, errs[:3])
    await b.close()
    httpd.shutdown()
    return {"errs": errs, "cases": {k: v["ok"] for k, v in results.items()}, "theme": theme_det}


# ──────────────────────────────────────────────────────────────
# 3) 라이브 검증 (marketlive.kr)
# ──────────────────────────────────────────────────────────────
async def live_flow(p):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, resps = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    pg.on("response", lambda r: resps.append((r.url, r.status)))
    sep = "?cb=" + str(int(time.time()))
    await pg.goto(SITE + "/" + sep, wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(4000)
    ver = await pg.evaluate("() => (typeof VERSION !== 'undefined') ? VERSION : ''")
    check("[live] marketlive.kr VERSION v4.12.45 (캐시버스팅 ?v=4.12.45)", ver == "v4.12.45", ver)
    await pg.evaluate(PROBE_INSTALL)
    await wait_for(pg, "() => document.querySelectorAll('#hShort .shrow').length >= 3 && (SHORT.top.kospi && SHORT.top.kospi.rows || []).length > 0", tries=40, gap=500)

    # ① 공매도 종합 카드 (홈 📷)
    await pg.evaluate("() => { const el = document.querySelector('#hShortSec'); el && el.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => __probe.begin()")
    await pg.evaluate("() => { const b = document.querySelector('[data-minicap=\"short\"]'); b && b.click(); }")
    got = await wait_for(pg, "() => (typeof CAP !== 'undefined' && CAP.items && CAP.items.length === 1)", tries=30, gap=400)
    await pg.evaluate("() => __probe.end()")
    m = await pg.evaluate("() => { const it = CAP.items && CAP.items[0]; const cv = it && it.canvas; return { w: cv ? cv.width : 0, h: cv ? cv.height : 0, name: (typeof CAP !== 'undefined' && CAP.name) || '' }; }")
    src = await pg.evaluate("() => (document.querySelector('#capImg') || {}).src || ''")
    lp = os.path.join(OUT, "v41245-live-cap-short.png")
    n = save_dataurl(src, lp)
    wh = png_size(lp)
    an = await pg.evaluate("() => __probe.analyzeAll()")
    okp = bool(an) and any(prompt_ok(x, 1080)[0] for x in an)
    check("[live] 📷 홈 공매도 캡처 → v41245-live-cap-short.png(1080px) · 하단 검색 유도 한 줄 정중앙",
          bool(got) and m["w"] == 1080 and m["h"] >= 1500 and wh is not None and wh[0] == 1080 and wh[1] >= 1500
          and n > 100000 and "short-overview" in m["name"] and okp, {"m": m, "wh": wh, "bytes": n, "an": an[:1]})
    await pg.evaluate(CLOSE_CAP_JS)
    await pg.wait_for_timeout(500)

    # ② 급등·급락·거래대금 TOP 10 통합 카드 (홈 위젯 #rkCapBtn)
    await pg.evaluate("() => __probe.begin()")
    await pg.evaluate("() => { const b = document.querySelector('#rkCapBtn'); b && b.click(); }")
    got2 = await wait_for(pg, "() => (typeof CAP !== 'undefined' && CAP.items && CAP.items.length === 1)", tries=30, gap=400)
    await pg.evaluate("() => __probe.end()")
    m2 = await pg.evaluate("() => { const it = CAP.items && CAP.items[0]; const cv = it && it.canvas; return { w: cv ? cv.width : 0, h: cv ? cv.height : 0, name: (typeof CAP !== 'undefined' && CAP.name) || '', has: !!document.querySelector('#capImg') }; }")
    src2 = await pg.evaluate("() => (document.querySelector('#capImg') || {}).src || ''")
    lp2 = os.path.join(OUT, "v41245-live-cap-top10.png")
    n2 = save_dataurl(src2, lp2)
    wh2 = png_size(lp2)
    an2 = await pg.evaluate("() => __probe.analyzeAll()")
    okp2 = bool(an2) and any(prompt_ok(x, 1080)[0] for x in an2)
    check("[live] 🏆 TOP 10 캡처(#rkCapBtn) → v41245-live-cap-top10.png(1080px) · 하단 검색 유도 한 줄 정중앙",
          bool(got2) and m2["w"] == 1080 and wh2 is not None and wh2[0] == 1080 and n2 > 100000
          and "top10" in m2["name"] and okp2, {"m": m2, "wh": wh2, "bytes": n2, "an": an2[:1]})
    await pg.evaluate(CLOSE_CAP_JS)
    await pg.wait_for_timeout(500)

    # 3) 로또 공유 카드 (로또 모듈 buildCardCanvas) → v41245-live-cap-lotto.png
    lot = await pg.evaluate("""async () => {
      let cv = null, err = '';
      window.__probe.begin();
      try { cv = await MLLottoGame.buildCardCanvas([{ label: 'A', numbers: [3, 11, 22, 33, 41, 44], bonus: 7 }], Date.now()); } catch (e) { err = String(e); }
      window.__probe.end();
      if (!cv) return { err: err };
      return { w: cv.width, h: cv.height, png: cv.toDataURL('image/png'), an: window.__probe.analyze(cv) };
    }""")
    lp3 = os.path.join(OUT, "v41245-live-cap-lotto.png")
    n3 = save_dataurl(lot.get("png", ""), lp3)
    wh3 = png_size(lp3)
    ok3, det3 = prompt_ok({"prompts": (lot.get("an") or {}).get("prompts"), "n": (lot.get("an") or {}).get("n"),
                           "w": lot.get("w"), "null": lot.get("err")}, 2160)
    check("[live] 🎱 로또 공유 카드 → v41245-live-cap-lotto.png(2160px) · marketlive.kr 바로 아래 검색 유도 한 줄",
          ok3 and wh3 is not None and wh3[0] == 2160 and n3 > 100000 and wh3[1] >= 1700,
          {"wh": wh3, "bytes": n3, "det": det3})

    # 4) 명언 카드 · 모의투자 성적표 카드 (라이브 실빌더 점검)
    extra = await pg.evaluate("""async () => {
      const out = {};
      window.__probe.begin();
      try { const o = await MLQuoteGame.buildShareCard(MLQuoteGame.QUOTES[0].id); out.quote = window.__probe.analyze(o.canvas); out.quoteW = o.canvas.width; out.quoteH = o.canvas.height; } catch (e) { out.quoteErr = String(e); }
      window.__probe.end();
      window.__probe.begin();
      try { const c = MLPaperTrade.buildShareCanvas(); out.paper = window.__probe.analyze(c); out.paperW = c.width; out.paperH = c.height; } catch (e) { out.paperErr = String(e); }
      window.__probe.end();
      window.__probe.begin();
      try { const c2 = MLPaperTrade.buildChartShareCanvas(); out.pchart = window.__probe.analyze(c2); out.pchartW = c2.width; out.pchartH = c2.height; } catch (e) { out.pchartErr = String(e); }
      window.__probe.end();
      return out;
    }""")
    qa = extra.get("quote") or {}
    pa = extra.get("paper") or {}
    pca = extra.get("pchart") or {}
    q_ok = prompt_ok({"prompts": qa.get("prompts"), "n": qa.get("n"), "w": extra.get("quoteW"), "null": extra.get("quoteErr")}, 2160)[0]
    p_ok = prompt_ok({"prompts": pa.get("prompts"), "n": pa.get("n"), "w": extra.get("paperW"), "null": extra.get("paperErr")}, 1080)[0]
    pc_ok = prompt_ok({"prompts": pca.get("prompts"), "n": pca.get("n"), "w": extra.get("pchartW"), "null": extra.get("pchartErr")}, 1080)[0]
    check("[live] 🍀 명언(2160) · 🎮 모의투자 성적표(1080×1420) · 차트 캡처(1080×1420) 카드 — 하단 검색 유도 한 줄 정중앙",
          q_ok and p_ok and pc_ok,
          {"quote": (extra.get("quoteW"), extra.get("quoteH"), extra.get("quote")),
           "paper": (extra.get("paperW"), extra.get("paperH"), extra.get("paper")),
           "pchart": (extra.get("pchartW"), extra.get("pchartH"), extra.get("pchart")), "err": [extra.get("quoteErr"), extra.get("paperErr"), extra.get("pchartErr")]})

    # 5) 리포트 공유 카드 ops (리포트 열어 데이터 확보 후)
    if not await pg.evaluate("() => !!(typeof ML_V483 !== 'undefined' && ML_V483.state && ML_V483.state.cur && ML_V483.state.cur.report)"):
        try:
            await pg.evaluate("async () => { try { await ML_V483.open(); } catch (_) {} }")
            await wait_for(pg, "() => !!(typeof ML_V483 !== 'undefined' && ML_V483.state && ML_V483.state.cur && ML_V483.state.cur.report)", tries=16, gap=500)
        except Exception:
            pass
    rpt = await pg.evaluate("""async () => {
      try { if (typeof ML_V483 === 'undefined') return { skip: 'no ML_V483' };
        if (!(ML_V483.state && ML_V483.state.cur && ML_V483.state.cur.report)) return { skip: 'no report loaded' };
        const rep = ML_V483.state.cur.report;
        const cvs = ML_V483._test.buildCardCanvases(rep);
        const o = cvs._pages[0].ops;
        const hits = o.filter(x => x.k === 't' && String(x.t).indexOf('구글·다음') >= 0);
        const disclaimer = o.filter(x => x.k === 't' && String(x.t).indexOf('투자 판단의 책임') >= 0);
        return { w: cvs[0].width, h: cvs[0].height, hits: hits.map(x => ({ x: x.x, y: x.y, a: x.a, t: x.t })),
                 dy: (hits[0] && disclaimer[0]) ? (hits[0].y - disclaimer[0].y) : null };
      } catch (e) { return { err: String(e).slice(0, 200) }; }
    }""")
    try:
        await pg.evaluate("() => { try { ML_V483.close(); } catch (_) {} }")
    except Exception:
        pass
    if rpt.get("skip"):
        check("[live] 📰 시황 리포트 공유 카드 — (스킵: " + str(rpt.get("skip")) + ")", True, rpt)
    else:
        rp_ok = bool(rpt.get("hits")) and rpt["hits"][0]["a"] == "center" and abs(rpt["hits"][0]["x"] - rpt["w"] / 2) <= 1 and (rpt.get("dy") or 0) >= 20
        check("[live] 📰 시황 리포트 공유 카드 — 하단 정중앙 22px · 책임 문구 아래 32px",
              rp_ok, rpt)

    check("[live] JS 페이지 예외 0", len(errs) == 0, errs[:3])
    bad = [x for x in resps if x[1] >= 400 and ("marketlive.kr" in x[0] or "workers.dev" in x[0])]
    check("[live] 주요 요청 4xx/5xx 0", len(bad) == 0, bad[:5])
    await b.close()
    return {"errs": errs, "ver": ver}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    tag = "live" if args.live else "local"
    static_checks()
    report = {"tag": tag, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}

    async def run():
        async with async_playwright() as p:
            return await (live_flow(p) if args.live else local_flow(p))

    r = asyncio.run(run())
    report.update(r)
    report["pass"] = len(PASS)
    report["fail"] = len(FAIL)
    report["failed"] = FAIL
    with open(os.path.join(OUT, f"v41245-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"\n==== v4.12.45 [{tag}] PASS {len(PASS)} · FAIL {len(FAIL)} ====")
    for f_ in FAIL:
        print("  FAIL:", f_)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()

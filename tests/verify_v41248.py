#!/usr/bin/env python3
"""v4.12.48 검수 — 🏆 주간 모의투자 랭킹(무료 D1 · 워커 v1.10.6) + 회귀 안정화 + 공유 카드 'by 닉네임' 제거·중앙 marketlive.kr

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41248.py          # 로컬(정적 + 모의 랭킹 UI + 카드 fillText 캡처)
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41248.py --live   # 라이브(정적 + D1 실제 읽기/쓰기 + 회귀 + 스크린샷)

  산출물(live): screenshots/v41248-live-paper-ranking.png (390px 모바일)
                screenshots/v41248-live-tcg-footer.png (TCG 명언 카드 2160×2800 — by 대니 제거·중앙 marketlive.kr)
                screenshots/v41248-{local|live}-report.json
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
import threading
import time
import urllib.error
import urllib.request
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8995
SITE = "https://marketlive.kr"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL, NOTES = [], [], []
T0 = time.time()
LANDING_SLUGS = ["lotto", "kimp", "liquidation", "night-futures", "paper-trade", "heatmap"]
FOOT_NOTE = "※ 재미·모의투자 랭킹 (매주 월요일 00:00 KST 초기화 · 현금화 불가)"
SEARCH_LINE = '🔍 구글·다음에서 "마켓라이브" 검색'

CHIP_ORDER = ["report", "ai", "mkt", "watch", "trend", "rank", "sector", "short", "sent", "news", "cal", "ov"]
ORDER_BASE = ["floor1", "report", "ai", "ticker", "mkt", "watch", "floor2", "trend", "rank", "sector",
              "short", "sent", "floor3", "news", "cal", "floor4", "ov", "kimchi", "liq", "fine"]
ORDER_PROMOTED = ["floor1", "report", "ai", "ov", "ticker", "mkt", "watch", "floor2", "trend", "rank", "sector",
                  "short", "sent", "floor3", "news", "cal", "floor4", "kimchi", "liq", "fine"]
ORDER_JS = r"""() => {
  const keys = [];
  const map = (el) => {
    if (el.id === 'hmFloor1') return 'floor1';
    if (el.id === 'reportBanner') return 'report';
    if (el.classList.contains('w480-ai')) return 'ai';
    if (el.id === 'homeTicker') return 'ticker';
    if (el.id === 'hMktSec') return 'mkt';
    if (el.id === 'hWatchSec') return 'watch';
    if (el.id === 'hmFloor2') return 'floor2';
    if (el.id === 'hTrendSec') return 'trend';
    if (el.classList.contains('w480-rank')) return 'rank';
    if (el.classList.contains('w480-ss')) return 'sector';
    if (el.id === 'hShortSec') return 'short';
    if (el.id === 'hSentSec') return 'sent';
    if (el.id === 'hmFloor3') return 'floor3';
    if (el.id === 'hNewsSec') return 'news';
    if (el.id === 'hCalSec') return 'cal';
    if (el.id === 'hmFloor4') return 'floor4';
    if (el.id === 'hOvWrap') return 'ov';
    if (el.classList.contains('w480-kc')) return 'kimchi';
    if (el.classList.contains('w480-liqlink')) return 'liq';
    if (el.id === 'hFine') return 'fine';
    return '';
  };
  const els = document.querySelectorAll('#view-home #hmFloor1, #view-home #reportBanner, #view-home .w480-ai, #view-home #homeTicker, #view-home #hMktSec, #view-home #hWatchSec, #view-home #hmFloor2, #view-home #hTrendSec, #view-home #v480HomeBottomSlot .w480-rank, #view-home #v480HomeBottomSlot .w480-ss, #view-home #hShortSec, #view-home #hSentSec, #view-home #hmFloor3, #view-home #hNewsSec, #view-home #hCalSec, #view-home #hmFloor4, #view-home #hOvWrap, #view-home #v480HomeFunSlot .w480-kc, #view-home #v480HomeFunSlot .w480-liqlink, #view-home #hFine');
  els.forEach((el) => { const k = map(el); if (k && keys.indexOf(k) < 0) keys.push(k); });
  return keys;
}"""
CLOSE_CAP_JS = "() => { const b = document.querySelector('#capClose'); if (b) b.click(); }"


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
    return ok


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(directory):
    if getattr(serve, "_s", None) is not None:
        return serve._s
    handler = functools.partial(Quiet, directory=directory)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    serve._s = httpd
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


def http_req(method, url, body=None, timeout=25, ua=None):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"user-agent": ua or "ml-verify-v41248", "cache-control": "no-cache"}
    if body is not None:
        headers["content-type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            raw = f.read().decode("utf-8", "replace")
            return f.status, raw
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def http_json(method, url, body=None, timeout=25):
    st, raw = http_req(method, url, body, timeout)
    try:
        return st, json.loads(raw)
    except Exception:
        return st, {"_raw": raw[:300]}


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


# ──────────────────────────────────────────────────────────────
# 1) 정적 검증 (로컬/라이브 공용)
# ──────────────────────────────────────────────────────────────
def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.48 전면 반영 · ?v=4.12.46 쿼리 잔존 0",
          "?v=4.12.46" not in idx and idx.count("?v=4.12.48") >= 28, idx.count("?v=4.12.48"))
    check("index.html 스크립트 — ml_paper_trade.js?v=4.12.48b · app.js?v=4.12.48b · ml_quote_game.js?v=4.12.48 · ml_nickname.js?v=4.12.48",
          'src="ml_paper_trade.js?v=4.12.48b"' in idx and 'src="app.js?v=4.12.48b"' in idx
          and 'src="ml_quote_game.js?v=4.12.48"' in idx and 'src="ml_nickname.js?v=4.12.48"' in idx)
    check("en/ja/zh 랜딩 · manifest ?v=4.12.48",
          all("?v=4.12.48" in read(p) and "?v=4.12.46" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html"))
          and "?v=4.12.48" in read("manifest.json") and "?v=4.12.48" in read("manifest.webmanifest"))
    check("SEO 6장 — ?v=4.12.48 · 페이지 버전 v4.12.48",
          all("?v=4.12.48" in read(f"{s}/index.html") and "페이지 버전 v4.12.48" in read(f"{s}/index.html") for s in LANDING_SLUGS))
    sw = read("sw.js")
    check("sw.js VERSION ml-v4.12.48b · SHELL app/ml_paper ?v=4.12.48b · ml_quote/ml_lotto/ml_nickname ?v=4.12.48",
          "const VERSION = 'ml-v4.12.48b';" in sw and "'./app.js?v=4.12.48b'" in sw
          and "'./ml_quote_game.js?v=4.12.48'" in sw and "'./ml_lotto_game.js?v=4.12.48'" in sw
          and "'./ml_paper_trade.js?v=4.12.48b'" in sw and "'./ml_nickname.js?v=4.12.48'" in sw)
    check("sw.js LANDING_RE 6장 예외 유지 · SHELL 랜딩 6장 사전 캐시 유지",
          r"/^\/(lotto|kimp|liquidation|night-futures|paper-trade|heatmap)\/?$/" in sw
          and all(f"'./{s}/'" in sw for s in LANDING_SLUGS))
    app = read("app.js")
    check("app.js VERSION v4.12.48 · v480_widgets 4.12.48 · v483_report 4.12.48",
          "const VERSION = 'v4.12.48';" in app and "const VERSION = '4.12.48';" in read("v480_widgets.js")
          and "var VERSION = '4.12.48';" in read("v483_report.js"))

    # v4.12.48b — 차트 축소 확장(모의투자·종목 상세 공통) + 1px 얇은 봉
    pt = read("ml_paper_trade.js")
    check("[v4.12.48b] 모의투자 차트 최대 축소 = 로드된 전체 봉 — maxBarsOf·maxOffsetOf·핀치/휠 clamp, 140봉 제한 제거",
          "function maxBarsOf(view)" in pt and "function maxOffsetOf(view)" in pt
          and "clamp(Math.round(pinch.bars0 * pinch.d0 / d), 24, maxBarsOf(view))" in pt
          and "clamp(view.vb.bars + delta, 24, maxBarsOf(view))" in pt and ", 24, 140)" not in pt
          and "var thin = g.bw < 2.2;" in pt and "var bodyW = thin ? 1 : Math.max(1.5" in pt)
    check("[v4.12.48b] app.js 종목 상세 차트 최대 축소 = 로드된 전체 봉 + 1px 얇은 봉(thinBar)",
          "const maxBars = Math.max(minBars, n);" in app and "const thinBar = barStep < 2.2;" in app
          and "const bodyW = thinBar ? 1 :" in app and "const bx = thinBar ? Math.round(x) :" in app)

    # v4.12.48b — 실폰 버그(재연결 중 고착·오버레이 가림) + 칩 바 제거 + LIVE 배지 위치
    check("[v4.12.48b] 재연결 표시 슬림화 — 중앙 오버레이 no-op · 얇은 상태 칩(#mlpStockChip/#mlpCoinChip) · 장 마감 '장 마감 · 마지막 체결 기준'",
          "function drawReconnectOverlay(view, g) { /* no-op */ }" in pt and "function updateChartStatus(view)" in pt
          and "function krMarketClosedNow()" in pt and "장 마감 · 마지막 체결 기준" in pt
          and "rgba(6,10,20,.58)" not in pt and "id=\"mlpStockChip\"" in pt and "id=\"mlpCoinChip\"" in pt)
    check("[v4.12.48b] 국장 1분봉 — 오늘만 먼저 요청 + 이틀 폴백 · 일시 실패 1회는 조용히, 2회 연속부터 stale · 백오프 재시도(2.5→5→10→15초)",
          "var back = tf === '1m' ? 0 :" in pt and "var fb = tf === '1m' ? 2 : back + 1;" in pt
          and "view.failN = view.failN >= 2;" not in pt and "view.stale = view.failN >= 2;" in pt
          and "[2500, 5000, 10000, 15000]" in pt)
    check("[v4.12.48b] 기본 종목 가로 칩 바 제거(mlpStockSyms·mlpCoinSyms 0) · 내 보유종목 칩 바(#mlpHoldBar)·🔍 종목 검색은 유지",
          'id="mlpStockSyms"' not in pt and 'id="mlpCoinSyms"' not in pt
          and 'id="mlpHoldBar"' in pt and "id=\"mlpStockSearch\"" in pt and "id=\"mlpCoinSearch\"" in pt)
    check("[v4.12.48b] LIVE 배지 타임프레임 밖(statrow)으로 이동 — .mlp-tfrow 안에 mlpStockLive/mlpCoinLive 없음",
          '<div class="mlp-tfrow"><div class="mlp-tfs" data-mlp-tfs="stock"></div></div>' in pt
          and '<div class="mlp-tfrow"><div class="mlp-tfs" data-mlp-tfs="coin"></div></div>' in pt
          and '<div class="mlp-statrow"><span class="mlp-stchip" id="mlpStockChip" hidden></span><span class="mlp-live off" id="mlpStockLive">' in pt
          and '<div class="mlp-statrow"><span class="mlp-stchip" id="mlpCoinChip" hidden></span><span class="mlp-live off" id="mlpCoinLive">' in pt)

    pt = read("ml_paper_trade.js")
    check("ml_paper_trade.js VERSION 1.5.1 · 🏆 랭킹 탭(4번째)·RANK_API·D1 랭킹 구현",
          "var VERSION = '1.5.1';" in pt and 'data-mlp-tab="rank"' in pt and "/paper/rank" in pt
          and "ml.paper.uid.v1" in pt and "ml.paper.rank.auto.v1" in pt)
    check("랭킹 UI 문구 — 이번 주 라벨·참가자 수·내 수익률/순위/닉네임·등록/갱신·닉네임 변경·TOP 3/30·하단 안내",
          all(x in pt for x in ["내 수익률", "내 순위", "내 닉네임", "🏆 랭킹 등록", "랭킹 갱신", "✏️ 닉네임 변경",
                                "TOP 3", "TOP 30", FOOT_NOTE.replace("·", "·"), "익명개미", "MLNick"]))
    check("랭킹 연결 — 탭 열 때만 GET(30초 캐시 · 폴링 없음) · 첫 등록 뒤 체결/리필 자동 갱신 · 서버 60초 쿨다운",
          "rankFetch(false)" in pt and "Date.now() - RANK.loadedAt < 30000" in pt and "rankMaybeAuto" in pt
          and "afterOrderChange" in pt and "cooldown" in pt and "rankSetAuto(true)" in pt)

    w = read("worker/index.js")
    check("워커 v1.10.6 · health site 4.12.48 · feats paper/rank",
          "v: '1.10.6', site: '4.12.48'" in w and "'paper/rank'" in w)
    check("워커 /paper/rank — D1 paper_rank DDL·행 번호 순위·upsert·60초 쿨다운·상하한 clamp·닉네임 2차 검증·삭제",
          all(x in w for x in ["CREATE TABLE IF NOT EXISTS paper_rank", "ON CONFLICT(week,uid) DO UPDATE",
                               "ROW_NUMBER() OVER (ORDER BY return_pct DESC", "PAPER_RANK_COOLDOWN_MS = 60000",
                               "function paperRankClampPct", "function paperRankNick", "action === 'delete'",
                               "edgeGetJson(ck, 30000)", "if (x > 1000) x = 1000", "if (x < -100) x = -100",
                               "1100000000"]))
    check("워커 AI 프롬프트 — 운영자 닉네임('대니') 제거(중립 '마켓라이브 AI 증시 비서')",
          "AI 증시 비서 \\'대니\\'" not in w and "대니" not in w)

    # 공유 카드 'by 닉네임' 크레딧 제거 — 전 공유 카드 빌더
    qg = read("ml_quote_game.js")
    lg = read("ml_lotto_game.js")
    check("공유 카드 'by 닉네임' 크레딧 제거 — ml_quote_game(푸터·공유문구) · ml_lotto_game(헤더·공유문구)",
          "'by ' +" not in qg and " · by " not in qg and "nkQuote" not in qg
          and "'by ' +" not in lg and " · by " not in lg and "nkLot" not in lg)
    check("TCG 명언 카드 — 중앙에 marketlive.kr(등급 그라데이션) · 아래 검색 한 줄 정중앙 유지",
          "g.fillText('marketlive.kr', W / 2, FY);" in qg and "g.textAlign = 'center';" in qg
          and SEARCH_LINE in qg)
    check("로또 카드 — 푸터 중앙 marketlive.kr + 검색 한 줄 유지 · 헤더 크레딧 0",
          "var url = 'marketlive.kr';" in lg and SEARCH_LINE in lg and "drawLogo(g, ux0 + 12, CH - 120, 11.5)" in lg)

    # 운영자 개인 닉네임 노출 — 공개 자산 전수 grep
    public_files = ["index.html", "about.html", "privacy.html", "en/index.html", "ja/index.html", "zh/index.html",
                    "app.js", "v480_widgets.js", "v483_report.js", "v486_news_rank.js", "i18n.js", "i18n-data.js",
                    "ml_nickname.js", "ml_paper_trade.js", "ml_quote_game.js", "ml_lotto_game.js", "sw.js",
                    "manifest.json", "manifest.webmanifest", "sitemap.xml", "robots.txt"] + [f"{s}/index.html" for s in LANDING_SLUGS]
    hits = []
    for f in public_files:
        txt = read(f)
        for token in ("대니",):
            if token in txt:
                hits.append((f, token))
        if re.search(r"danny|by\s*danny|made\s*by", txt, re.I):
            hits.append((f, "Danny"))
    check("운영자 개인 닉네임 노출 0 — 공개 HTML·JS·manifest·sitemap·SEO 6장 전체에 '대니'/'Danny'/'MADE BY' 0건",
          not hits, hits[:8])
    w_hits = [t for t in ("대니", "BY 대니", "by Danny") if t in w]
    w_danny_allow = [ln.strip()[:90] for ln in w.splitlines()[:20] if "dannyyoon7" in ln]
    check("워커 — '대니' 0건 · 'dannyyoon7.github.io'는 구 도메인 301 화이트리스트(ALLOWED_ORIGINS)에만 존재",
          not w_hits and len(w_danny_allow) >= 1 and all("github.io" in x for x in w_danny_allow), w_danny_allow[:3])


# ──────────────────────────────────────────────────────────────
# 2) 로컬 브라우저 — 모의 랭킹 UI 전수 (Playwright route mock)
# ──────────────────────────────────────────────────────────────
def mock_payload(me_rank=2, total=32, topn=30):
    top = []
    for i in range(1, topn + 1):
        top.append({"rank": i, "nick": ("테스트개미" if i == me_rank else "개미%02d" % i),
                    "returnPct": round(12.34 - i * 0.31, 2), "totalAsset": 112340000 - i * 1000000,
                    "trades": i * 2, "bestSymbol": "삼성전자"})
    me = None
    for o in top:
        if o["rank"] == me_rank:
            me = o
    if me_rank and me_rank > topn:
        me = {"rank": me_rank, "nick": "테스트개미", "returnPct": 1.23, "totalAsset": 101230000,
              "trades": 2, "bestSymbol": "비트코인"}
    return {"ok": True, "week": "2026-W52", "label": "2026년 12월 4주차", "total": total, "top": top,
            "me": me, "ts": 1, "cached": False}


async def local_rank_flow(p):
    serve(ROOT)
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    pg.set_default_timeout(45000)
    errs = []; bad = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    pg.on("response", lambda r: bad.append((r.status, r.url[:120])) if r.status >= 400 and "127.0.0.1" in r.url else None)

    MOCK = {"me_rank": 2, "total": 32, "topn": 30, "mode": "normal", "posts": [], "post_mode": "ok"}

    async def handle(route):
        req = route.request
        if req.method == "POST":
            body = json.loads(req.post_data or "{}")
            MOCK["posts"].append(body)
            if MOCK["post_mode"] == "cooldown":
                d = {"ok": False, "error": "cooldown", "retry": 44, "message": "44초 뒤에 다시 갱신할 수 있어요."}
            else:
                d = mock_payload(1, MOCK["total"] + 1, 30)
                d["me"] = {"rank": 1, "nick": body.get("nick"), "returnPct": body.get("returnPct"),
                           "totalAsset": body.get("totalAsset"), "trades": body.get("trades"),
                           "bestSymbol": body.get("bestSymbol")}
                d["registered"] = True
            await route.fulfill(status=200, content_type="application/json", body=json.dumps(d))
        else:
            if MOCK["mode"] == "empty":
                d = {"ok": True, "week": "2026-W52", "label": "2026년 12월 4주차", "total": 0, "top": [], "me": None, "ts": 1, "cached": False}
            elif MOCK["mode"] == "outside":
                d = mock_payload(35, 40, 30)
            else:
                d = mock_payload(MOCK["me_rank"], MOCK["total"], MOCK["topn"])
            await route.fulfill(status=200, content_type="application/json", body=json.dumps(d))

    await pg.route("**/paper/rank*", handle)
    await pg.goto(f"http://127.0.0.1:{PORT}/tests/paper_trade_harness.html", wait_until="domcontentloaded")
    await pg.wait_for_timeout(500)
    await pg.evaluate("localStorage.clear()")
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_timeout(500)
    ver = await pg.evaluate("window.MLPaperTrade.version")
    check("[local] ml_paper_trade.js 로드 · version 1.5.1", ver == "1.5.1", ver)
    await pg.evaluate("window.openPaperTrade()")
    await wait_for(pg, "() => !!document.querySelector('#mlpModal.on')", tries=20, gap=200)
    await pg.wait_for_timeout(500)

    tabs = await pg.evaluate("[...document.querySelectorAll('.mlp-tabs button')].map(b=>b.textContent.trim())")
    ov0 = await pg.evaluate("""() => { const t=document.querySelector('.mlp-tabs'); const m=document.querySelector('.mlp');
      return {tabSW:t.scrollWidth, tabCW:t.clientWidth, docW:document.documentElement.scrollWidth, winW:window.innerWidth, mSW:m.scrollWidth, mCW:m.clientWidth}; }""")
    check("[local] 탭 4개 — 📈 주식 | 🪙 코인 | 📊 내 계좌 | 🏆 랭킹 · 390px 가로 넘침 0",
          tabs == ["📈 주식", "🪙 코인", "📊 내 계좌", "🏆 랭킹"]
          and ov0["tabSW"] <= ov0["tabCW"] + 1 and ov0["docW"] <= ov0["winW"] + 1 and ov0["mSW"] <= ov0["mCW"] + 1, {"tabs": tabs, "ov": ov0})

    await pg.click('[data-mlp-tab="rank"]')
    ok_load = await wait_for(pg, "() => { const r = MLPaperTrade._test.rank(); return r.loadedOnce && !r.loading; }", tries=30, gap=200)
    await pg.wait_for_timeout(300)
    info = await pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      const rect = e => { if(!e) return null; const r = e.getBoundingClientRect(); return {x:Math.round(r.left), y:Math.round(r.top), w:Math.round(r.width), h:Math.round(r.height), r:Math.round(r.right), b:Math.round(r.bottom)}; };
      const pods = [...document.querySelectorAll('.mlp-rk-pod')];
      const rows = [...document.querySelectorAll('.mlp-rk-row')];
      const modal = q('.mlp').getBoundingClientRect();
      return {
        week: q('#mlpRkWeek').textContent, count: q('#mlpRkCount').textContent,
        myRet: q('#mlpRkMyRet').textContent, myRank: q('#mlpRkMyRank').textContent, myNick: q('#mlpRkMyNick').textContent,
        btn: q('#mlpRkRegBtn').textContent, status: q('#mlpRkStatus').textContent,
        pods: pods.map(e => ({cls:e.className, txt:e.innerText.replace(/\\n/g,' | '), r:rect(e)})),
        nRows: rows.length, row0: rows[0] ? rows[0].innerText.replace(/\\n/g,' | ') : '',
        rowMaxRight: rows.length ? Math.max(...rows.map(e => e.getBoundingClientRect().right)) : 0, modalRight: Math.round(modal.right),
        foot: q('.mlp-rk-foot').textContent, msgHidden: q('#mlpRkMsg').hidden, msg: q('#mlpRkMsg').textContent,
        podHdHidden: q('#mlpRkPodHd').hidden, listHdHidden: q('#mlpRkListHd').hidden,
        paneSW: q('#mlpPaneRank').scrollWidth, paneCW: q('#mlpPaneRank').clientWidth,
        docW: document.documentElement.scrollWidth, winW: window.innerWidth,
        nickState: q('#mlpRkMyNick').textContent
      };
    }""")
    p1, p2, p3 = info["pods"][0]["r"], info["pods"][1]["r"], info["pods"][2]["r"]
    check("[local] 랭킹 상단 — 이번 주 '2026년 12월 4주차' · 참가자 32명 · 내 수익률·내 순위(2위 / 32명)·내 닉네임(익명개미XXXX) · [🏆 랭킹 갱신]",
          bool(ok_load) and info["week"] == "2026년 12월 4주차" and info["count"] == "참가자 32명"
          and re.match(r"^[+-]?\d+\.\d{2}%$", info["myRet"]) is not None and info["myRank"] == "2위 / 32명"
          and re.match(r"^익명개미\d{4}$", info["myNick"]) is not None and info["btn"] == "🏆 랭킹 갱신",
          {k: info[k] for k in ("week", "count", "myRet", "myRank", "myNick", "btn")})
    check("[local] TOP 3 포디움 — 금🥇·은🥈·동🥉 뱃지 · 포디움 정렬(2위 왼쪽 · 1위 중앙·더 높음 · 3위 오른쪽) · '나' 강조",
          len(info["pods"]) == 3 and "🥇" in info["pods"][0]["txt"] and "🥈" in info["pods"][1]["txt"] and "🥉" in info["pods"][2]["txt"]
          and "개미01" in info["pods"][0]["txt"] and "테스트개미 나" in info["pods"][1]["txt"]
          and p2["x"] < p1["x"] < p3["x"] and p1["h"] > p2["h"] and "me" in info["pods"][1]["cls"]
          and abs((p1["x"] + p1["w"] / 2) - 195) <= 25,
          {"pods": [(p["txt"][:24], p["r"]["x"], p["r"]["h"]) for p in info["pods"]]})
    check("[local] 4~30위 리스트 27행 — 닉네임 · 수익률% · 총자산 · 거래 횟수 · 주력 종목 · 하단 안내 문구",
          info["nRows"] == 27 and "개미04" in info["row0"] and "총자산" in info["row0"] and "거래 8회" in info["row0"]
          and "주력 삼성전자" in info["row0"] and "+11.10%" in info["row0"] and info["foot"] == FOOT_NOTE,
          {"n": info["nRows"], "row0": info["row0"], "foot": info["foot"]})
    check("[local] 390px 가로 넘침 0 — 모달·랭킹 패널·행 우측 ≤ 모달 우측 · 문서 scrollWidth == innerWidth",
          info["paneSW"] <= info["paneCW"] + 1 and info["docW"] <= info["winW"] + 1
          and info["rowMaxRight"] <= info["modalRight"] + 1, {k: info[k] for k in ("paneSW", "paneCW", "docW", "winW", "rowMaxRight", "modalRight")})
    await pg.screenshot(path=os.path.join(OUT, "v41248-local-rank-top.png"))

    # 내가 TOP 30 밖(35위)일 때 — 리스트 끝 '내 순위 · TOP 30 밖' 행
    MOCK["mode"] = "outside"
    await pg.evaluate("() => MLPaperTrade._test.rankFetch(true)")
    await pg.wait_for_timeout(600)
    out = await pg.evaluate("""() => ({ rows: document.querySelectorAll('.mlp-rk-row').length,
      meRow: (document.querySelector('.mlp-rk-row.me') || {}).innerText || '', split: (document.querySelector('.mlp-rk-split') || {}).innerText || '',
      myRank: document.getElementById('mlpRkMyRank').textContent })""")
    check("[local] 내 순위 TOP 30 밖(35위) — 리스트 끝에 '내 순위 · TOP 30 밖' 강조 행 · 상단 '35위 / 40명'",
          out["rows"] == 28 and "테스트개미 나" in out["meRow"] and "TOP 30 밖" in out["split"] and out["myRank"] == "35위 / 40명", out)

    # 참가자 0명 — 빈 상태
    MOCK["mode"] = "empty"
    await pg.evaluate("() => MLPaperTrade._test.rankFetch(true)")
    await pg.wait_for_timeout(600)
    emp = await pg.evaluate("""() => ({ msg: document.getElementById('mlpRkMsg').textContent, hidden: document.getElementById('mlpRkMsg').hidden,
      podN: document.getElementById('mlpRkPodium').getAttribute('data-n'), podDisp: getComputedStyle(document.getElementById('mlpRkPodium')).display,
      podHd: document.getElementById('mlpRkPodHd').hidden, listHd: document.getElementById('mlpRkListHd').hidden,
      count: document.getElementById('mlpRkCount').textContent, myRank: document.getElementById('mlpRkMyRank').textContent })""")
    check("[local] 참가자 0명 — '아직 이번 주 참가자가 없어요' 안내 · 포디움·TOP3/30 헤더 숨김 · 참가자 0명 · 내 순위 미등록",
          (not emp["hidden"]) and "아직 이번 주 참가자가 없어요" in emp["msg"] and emp["podDisp"] == "none"
          and emp["podHd"] and emp["listHd"] and emp["count"] == "참가자 0명" and emp["myRank"] == "미등록", emp)

    # 등록(첫 POST) — 모의 성공 응답
    MOCK["mode"] = "normal"
    await pg.evaluate("() => MLPaperTrade._test.rankFetch(true)")
    await pg.wait_for_timeout(500)
    await pg.click("#mlpRkRegBtn")
    await pg.wait_for_timeout(900)
    post = MOCK["posts"][0] if MOCK["posts"] else {}
    after = await pg.evaluate("""() => ({ myRank: document.getElementById('mlpRkMyRank').textContent, btn: document.getElementById('mlpRkRegBtn').textContent,
      toast: document.getElementById('mlpToast').textContent, auto: localStorage.getItem('ml.paper.rank.auto.v1'),
      nick: document.getElementById('mlpRkMyNick').textContent, uid: localStorage.getItem('ml.paper.uid.v1') })""")
    check("[local] [🏆 랭킹 등록] POST — uid(익명 UUID)·nick(MLNick 익명개미XXXX)·returnPct·totalAsset(1억)·trades·bestSymbol 전송",
          re.match(r"^[A-Za-z0-9_-]{8,64}$", post.get("uid", "")) is not None and post.get("nick") == after["nick"]
          and re.match(r"^익명개미\d{4}$", post.get("nick", "")) is not None and post.get("totalAsset") == 100000000 and post.get("trades") == 0
          and isinstance(post.get("returnPct"), (int, float)) and post.get("bestSymbol") == "" and post.get("uid") == after["uid"],
          post)
    check("[local] 등록 성공 — 상단 '내 순위 1위 / 33명' 즉시 갱신 · 버튼 '🏆 랭킹 갱신' · 토스트 · 자동 갱신 모드 저장(ml.paper.rank.auto.v1=1)",
          after["myRank"] == "1위 / 33명" and after["btn"] == "🏆 랭킹 갱신" and "랭킹에 등록" in after["toast"] and after["auto"] == "1", after)

    # 서버 쿨다운 — 다시 누르면 44초 안내
    MOCK["post_mode"] = "cooldown"
    n_before = len(MOCK["posts"])
    await pg.wait_for_timeout(2400)
    await pg.click("#mlpRkRegBtn")
    await pg.wait_for_timeout(500)
    cd = await pg.evaluate("() => ({ toast: document.getElementById('mlpToast').textContent, disabled: document.getElementById('mlpRkRegBtn').disabled })")
    check("[local] 서버 60초 쿨다운 응답 — '44초 뒤에 다시 갱신할 수 있어요' 토스트 · 버튼 다시 활성",
          len(MOCK["posts"]) == n_before + 1 and "44초 뒤에 다시 갱신" in cd["toast"] and cd["disabled"] is False, cd)

    # 체결·리필 시 자동 갱신 (첫 등록 뒤 · 60초 간격) — 61초 지난 것으로 시계 리셋 후 리필
    MOCK["post_mode"] = "ok"
    n_before = len(MOCK["posts"])
    auto = await pg.evaluate("""async () => {
      MLPaperTrade._test.rankResetAutoClock();
      const r = MLPaperTrade.refill();
      await new Promise(x => setTimeout(x, 900));
      const n1 = 0; const after = MLPaperTrade._test.rank();
      return { refill: r && r.ok, auto: after.auto };
    }""")
    await pg.wait_for_timeout(300)
    n_after_refill = len(MOCK["posts"])
    await pg.evaluate("() => MLPaperTrade._test.rankMaybeAuto()")
    await pg.wait_for_timeout(400)
    n_after_second = len(MOCK["posts"])
    check("[local] 거래 체결·리필 자동 갱신 — 리필 때 조용히 1회 POST(백그라운드 폴링 없음) · 같은 60초 안엔 다시 안 보냄",
          auto["refill"] is True and auto["auto"] is True and n_after_refill == n_before + 1 and n_after_second == n_after_refill,
          {"before": n_before, "afterRefill": n_after_refill, "afterSecond": n_after_second, "auto": auto})

    # [✏️ 닉네임 변경] → 모달 닫힘(하니스에는 탭바 없음)
    await pg.evaluate("() => { const b = document.querySelector('[data-mlp-tab=\"rank\"]'); b && b.click(); }")
    await pg.wait_for_timeout(400)
    await pg.click("#mlpRkNickBtn")
    await pg.wait_for_timeout(500)
    closed = await pg.evaluate("() => MLPaperTrade.isOpen()")
    check("[local] [✏️ 닉네임 변경] 클릭 → 모의투자 모달 닫힘(JS 예외 0)", closed is False)

    # ── 공유 카드 'by 닉네임' 제거 — fillText 캡처로 그려진 글자 전수 확인 (닉네임 '대니'를 넣어도!) ──
    await pg.evaluate("() => { try { MLNick.set('대니'); } catch(_) {} }")
    nick_now = await pg.evaluate("() => MLNick.get()")
    await pg.add_script_tag(url=f"http://127.0.0.1:{PORT}/ml_quote_game.js")
    await pg.wait_for_timeout(400)

    PATCH_FT = r"""() => {
      window.__capTexts = [];
      const P = CanvasRenderingContext2D.prototype;
      window.__origFT = P.fillText;
      P.fillText = function(t, x, y) {
        try { window.__capTexts.push({ t: String(t), x: Math.round(x), y: Math.round(y), al: this.textAlign, f: this.font }); } catch(_) {}
        return window.__origFT.apply(this, arguments);
      };
    }"""
    UNPATCH_FT = "() => { if (window.__origFT) CanvasRenderingContext2D.prototype.fillText = window.__origFT; }"

    await pg.evaluate(PATCH_FT)
    qc = await pg.evaluate("""async () => {
      try {
        const q = MLQuoteGame.QUOTES.find(x => x.grade === 'SSR') || MLQuoteGame.QUOTES[0];
        const out = await MLQuoteGame.buildShareCard(q.id);
        return { name: out.name, text: out.text, w: out.canvas.width, h: out.canvas.height, png: out.canvas.toDataURL('image/png'), texts: window.__capTexts };
      } catch (e) { return { err: String(e) }; }
      finally { }
    }""")
    await pg.evaluate(UNPATCH_FT)
    if qc.get("err"):
        check("[local] TCG 명언 카드 생성(닉네임 '대니')", False, qc)
    else:
        tcs = [t["t"] for t in qc["texts"]]
        url_t = [t for t in qc["texts"] if t["t"] == "marketlive.kr"]
        search_t = [t for t in qc["texts"] if t["t"] == SEARCH_LINE]
        lp = os.path.join(OUT, "v41248-local-tcg-footer.png")
        n = save_dataurl(qc["png"], lp)
        wh = png_size(lp)
        check(f"[local] TCG 명언 카드(닉네임 '{nick_now}') — 'by 닉네임' 글자 0 · 공유 문구 '· by' 0",
              nick_now == "대니" and not any(t.strip().lower().startswith("by ") or "by 대니" in t for t in tcs)
              and "대니" not in " ".join(tcs) and " by " not in qc["text"] and "대니" not in qc["text"], {"texts:by": [t for t in tcs if "by" in t.lower()][:5], "text": qc["text"][-60:]})
        check("[local] TCG 명언 카드 푸터 — marketlive.kr 정중앙(align center · x≈540) · 검색 한 줄 그 아래 정중앙 · 2160×2800 PNG 저장",
              len(url_t) == 1 and url_t[0]["al"] == "center" and abs(url_t[0]["x"] - 540) <= 2
              and len(search_t) == 1 and search_t[0]["al"] == "center" and abs(search_t[0]["x"] - 540) <= 2
              and search_t[0]["y"] > url_t[0]["y"] and wh == (2160, 2800) and n > 100000,
              {"url": url_t, "search": search_t, "wh": wh, "bytes": n})

    # 로또 공유 카드 — 헤더 'by 닉네임' 제거 · 푸터 중앙 marketlive.kr
    await pg.add_script_tag(url=f"http://127.0.0.1:{PORT}/ml_lotto_game.js")
    await pg.wait_for_timeout(400)
    await pg.evaluate(PATCH_FT)
    lc = await pg.evaluate("""async () => {
      try {
        const sets = [{ label: 'A', numbers: [3, 7, 15, 22, 31, 44], bonus: null }];
        const ts = Date.now();
        const text = MLLottoGame._test.setsText(sets, ts);
        const cv = await MLLottoGame.buildCardCanvas(sets, ts);
        return { w: cv.width, h: cv.height, png: cv.toDataURL('image/png'), texts: window.__capTexts, text: text };
      } catch (e) { return { err: String(e) }; }
    }""")
    await pg.evaluate(UNPATCH_FT)
    if lc.get("err"):
        check("[local] 로또 공유 카드 생성(닉네임 '대니')", False, lc)
    else:
        lts = [t["t"] for t in lc["texts"]]
        lp2 = os.path.join(OUT, "v41248-local-lotto-footer.png")
        n2 = save_dataurl(lc["png"], lp2)
        wh2 = png_size(lp2)
        check("[local] 로또 공유 카드(닉네임 '대니') — 'by 닉네임' 글자 0 · 공유 문구 '· by' 0 · 푸터 marketlive.kr + 검색 한 줄 유지",
              not any(t.strip().lower().startswith("by ") or "by 대니" in t for t in lts) and "대니" not in " ".join(lts)
              and " by " not in lc["text"] and "대니" not in lc["text"]
              and "marketlive.kr" in lts and SEARCH_LINE in lts and "marketlive.kr" in lc["text"]
              and wh2 == (2160, wh2[1] if wh2 else 0) and n2 > 80000,
              {"wh": wh2, "bytes": n2, "by": [t for t in lts if "by" in t.lower()][:5], "text": lc["text"][-50:]})

    check("[local] 로컬 브라우저 JS 예외 0 · 4xx/5xx 0", not errs and not bad, {"errs": errs[:3], "bad": bad[:3]})
    await b.close()


# ──────────────────────────────────────────────────────────────
# 2b) 로컬 브라우저 — v4.12.48b 실폰 버그 수정·UI 정리·차트 확대/축소 (실제 네이버 캔들)
# ──────────────────────────────────────────────────────────────
async def local_chart_flow(p):
    serve(ROOT)
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    pg.set_default_timeout(45000)
    errs = []; bad = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    pg.on("response", lambda r: bad.append((r.status, r.url[:120])) if r.status >= 400 and "127.0.0.1" in r.url else None)
    BLOCK = {"minute": False}

    async def proxy_route(route):
        u = route.request.url
        if BLOCK["minute"] and ("minute" in u and "005930" in u):
            await route.fulfill(status=200, content_type="application/json", body="[]")   # 200 빈 배열 — HTTP 오류 없이 '분봉 없음' 오류 재현
            return
        await route.continue_()

    await pg.route("**/proxy?**", proxy_route)
    await pg.goto(f"http://127.0.0.1:{PORT}/tests/paper_trade_harness.html", wait_until="domcontentloaded")
    await pg.wait_for_timeout(500)
    await pg.evaluate("localStorage.clear()")
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_timeout(400)
    await pg.evaluate("window.openPaperTrade()")
    await pg.wait_for_timeout(1200)
    ok = await wait_for(pg, "() => { const c = MLPaperTrade._test.chart('stock'); return c && c.n >= 60 && !c.loading && c.src.indexOf('네이버') >= 0; }", tries=40, gap=400)
    info = await pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      const r = e => { if (!e) return null; const b = e.getBoundingClientRect(); return {x:Math.round(b.left), y:Math.round(b.top), w:Math.round(b.width), h:Math.round(b.height), r:Math.round(b.right), b:Math.round(b.bottom)}; };
      const live = q('#mlpStockLive'), tfrow = q('#mlpPaneStock .mlp-tfrow'), tf = [...document.querySelectorAll('[data-mlp-tfs="stock"] button')];
      const chipsGone = !q('#mlpStockSyms') && document.querySelectorAll('.mlp-syms').length === 0;
      let ov = 0;
      if (live) { const lb = live.getBoundingClientRect(); for (const btn of tf) { const br = btn.getBoundingClientRect(); const w = Math.min(lb.right, br.right) - Math.max(lb.left, br.left); const h = Math.min(lb.bottom, br.bottom) - Math.max(lb.top, br.top); if (w > 0 && h > 0) ov += w * h; } }
      return { chipsGone, holdbar: !!q('#mlpHoldBar'), search: !!q('#mlpStockSearch'), tfCount: tf.length,
        tfrow: r(tfrow), live: r(live), liveTxt: live ? live.innerText.trim() : '', overlap: Math.round(ov),
        lastTfR: Math.round(tf[tf.length - 1].getBoundingClientRect().right), tfrowR: Math.round(tfrow.getBoundingClientRect().right),
        chipHidden: q('#mlpStockChip').hidden, chipTxt: q('#mlpStockChip').textContent, chart: MLPaperTrade._test.chart('stock'),
        fixedExtra: q('#mlpStockFixed') ? 1 : 0 };
    }""")
    check("[local][v4.12.48b] 기본 종목 가로 칩 바 제거 — #mlpStockSyms·.mlp-syms 0 · 내 보유종목 칩 바(#mlpHoldBar) · 🔍 종목 검색 유지",
          info["chipsGone"] and info["holdbar"] and info["search"], {k: info[k] for k in ("chipsGone", "holdbar", "search")})
    check("[local][v4.12.48b] LIVE 배지 타임프레임 밖(statrow) — 배지 겹침 면적 0px² · 배지 하단 ≤ 타임프레임 스크롤 바 상단 · 타임프레임 10개 모두 배지 가림 없음",
          info["live"] is not None and info["overlap"] == 0 and info["live"]["b"] <= info["tfrow"]["y"] + 1
          and info["tfCount"] == 10, {"live": info["live"], "tfrow_y": info["tfrow"]["y"], "overlap": info["overlap"], "tfCount": info["tfCount"]})
    check("[local][v4.12.48b] 삼성전자 1분봉 정상 로드 — 실제 네이버 캔들 n≥60 · stale false · 상태 칩 숨김 · LIVE · 네이버",
          bool(ok) and info["chart"]["stale"] is False and info["chipHidden"] is True and "LIVE · 네이버" in info["liveTxt"] and info["chart"]["n"] >= 60,
          {"n": info["chart"]["n"], "src": info["chart"]["src"], "live": info["liveTxt"]})

    # ── 차트 최대 축소 — 휠 줌아웃으로 로드된 전체 봉(420)까지 한 화면 ──
    zo = await pg.evaluate("""() => {
      const cv = document.getElementById('mlpStockCv');
      for (let i = 0; i < 60; i++) cv.dispatchEvent(new WheelEvent('wheel', { deltaY: 120, bubbles: true, cancelable: true }));
      return new Promise(res => {
        let done = false;
        const fin = () => {
          if (done) return; done = true;
          try {
            const c = MLPaperTrade._test.chart('stock');
            const g = c.geom; const dpr = Math.min(2, window.devicePixelRatio || 1);
            const ctx = cv.getContext('2d');
            const plotW = g.plotR - g.plotL; const visN = Math.max(1, Math.min(c.n, c.bars)); const bw = plotW / visN;
            const w0 = Math.round((g.plotR + 2) * dpr), h0 = Math.round((g.mainBottom - g.mainTop) * dpr);
            const img = ctx.getImageData(0, Math.round(g.mainTop * dpr), w0, h0).data;
            let cols = 0;
            for (let px = 0; px < w0; px++) {
              let hit = false;
              for (let py = 0; py < h0; py += 2) {
                const k = (py * w0 + px) * 4; const R = img[k], G = img[k+1], B = img[k+2];
                if ((R > 140 && G < 120 && B < 135) || (B > 150 && R < 120)) { hit = true; break; }
              }
              if (hit) cols++;
            }
            res({ n: c.n, bars: c.bars, offset: c.offset, bw: Math.round(bw * 100) / 100, thin: bw < 2.2, drawnCols: cols, plotW: Math.round(plotW) });
          } catch (e) { res({ err: String(e) }); }
        };
        requestAnimationFrame(() => requestAnimationFrame(fin));
        setTimeout(fin, 400);
      });
    }""")
    await pg.evaluate("() => MLPaperTrade._test.setCrossAt('stock', 160, 90)")
    await pg.wait_for_timeout(400)
    zc = await pg.evaluate("""() => { const c = MLPaperTrade._test.chart('stock'); const ind = MLPaperTrade._test.indicators('stock');
      return { crossTip: !!c.crossTip, ma5: ind.ma5, ma20: ind.ma20, bbUp: ind.bbUp }; }""")
    check("[local][v4.12.48b] 최대 축소 — 휠 줌아웃 60회 → 보이는 봉 = 로드된 전체(420봉) · offset 0 · bw<2.2px · 1px 얇은 봉 렌더링(색 컬럼 ≥ plotW×0.9)",
          zo.get("err") is None and zo.get("bars") == zo.get("n") and zo.get("n", 0) >= 200 and zo.get("offset") == 0 and zo.get("thin") is True
          and zo.get("drawnCols", 0) >= zo.get("plotW", 999) * 0.9, zo)
    check("[local][v4.12.48b] 최대 축소 상태 십자가 툴팁·MA/볼린저 지표 정상", bool(zc.get("crossTip")) and isinstance(zc.get("ma5"), (int, float)) and isinstance(zc.get("bbUp"), (int, float)), zc)
    await pg.screenshot(path=os.path.join(OUT, "v41248-local-zoomout.png"))

    # ── 실패 1회는 조용히 · 2회 연속 실패부터 얇은 상태 칩(장 마감 → '장 마감 · 마지막 체결 기준') · 복구되면 자동 해제 ──
    BLOCK["minute"] = True
    await pg.evaluate("() => { MLPaperTrade._test.selectStock('samsung'); }")
    await pg.wait_for_timeout(1300)
    f1 = await pg.evaluate("""() => { const c = MLPaperTrade._test.chart('stock'); const ch = document.getElementById('mlpStockChip');
      return { failN: c.stale, chipHidden: ch.hidden, chip: ch.textContent, live: document.getElementById('mlpStockLive').innerText.trim() }; }""")
    check("[local][v4.12.48b] 일시 실패 1회 — stale 미표시(조용히 재시도) · 상태 칩 숨김",
          f1["failN"] is False and f1["chipHidden"] is True, f1)
    await pg.wait_for_timeout(3400)
    f2 = await pg.evaluate("""() => { const c = MLPaperTrade._test.chart('stock'); const ch = document.getElementById('mlpStockChip'); const tfrow = document.querySelector('#mlpPaneStock .mlp-tfrow').getBoundingClientRect();
      const cr = ch.getBoundingClientRect();
      return { stale: c.stale, chipHidden: ch.hidden, chip: ch.textContent, chipCls: ch.className, chipH: Math.round(cr.height), chipBottom: Math.round(cr.bottom), tfTop: Math.round(tfrow.top),
        live: document.getElementById('mlpStockLive').innerText.trim(), liveCls: document.getElementById('mlpStockLive').className,
        n: c.n }; }""")
    check("[local][v4.12.48b] 2회 연속 실패 — 상태 칩 '장 마감 · 마지막 체결 기준'(calm·1줄 ≤22px) · 배지도 같은 문구 · 타임프레임 미가림 · 캔들 유지",
          f2["stale"] is True and f2["chipHidden"] is False and f2["chip"] == "장 마감 · 마지막 체결 기준"
          and "calm" in f2["chipCls"] and f2["chipH"] <= 22 and f2["chipBottom"] <= f2["tfTop"] + 1
          and f2["live"] == "장 마감 · 마지막 체결 기준" and f2["n"] >= 60, f2)
    await pg.screenshot(path=os.path.join(OUT, "v41248-local-stale-chip.png"))
    BLOCK["minute"] = False
    await pg.wait_for_timeout(6500)
    f3 = await pg.evaluate("""() => { const c = MLPaperTrade._test.chart('stock'); const ch = document.getElementById('mlpStockChip');
      return { stale: c.stale, chipHidden: ch.hidden, n: c.n, live: document.getElementById('mlpStockLive').innerText.trim(), err: c.err }; }""")
    check("[local][v4.12.48b] 복구 — 백오프 재시도 성공 → stale false · 상태 칩 자동 숨김 · LIVE · 네이버 복귀",
          f3["stale"] is False and f3["chipHidden"] is True and "LIVE · 네이버" in f3["live"] and f3["n"] >= 60, f3)
    check("[local][v4.12.48b] 로컬 차트 흐름 JS 예외 0 · 4xx/5xx 0", not errs and not bad, {"errs": errs[:3], "bad": bad[:3]})
    await b.close()


# ──────────────────────────────────────────────────────────────
# 3) 라이브 — D1 실제 읽기/쓰기 + UI + 회귀 + 스크린샷
# ──────────────────────────────────────────────────────────────
def live_api_checks():
    st, h = http_json("GET", WORKER + "/health")
    check("[live] 워커 /health — v1.10.6 · site 4.12.48 · d1 true · feats paper/rank",
          st == 200 and h.get("v") == "1.10.6" and h.get("site") == "4.12.48" and h.get("d1") is True
          and "paper/rank" in (h.get("feats") or []), {k: h.get(k) for k in ("v", "site", "d1")})

    st, base = http_json("GET", WORKER + "/paper/rank?week=current")
    base_total = base.get("total", 0) if isinstance(base, dict) else 0
    check("[live] GET /paper/rank?week=current — D1 paper_rank 조회 성공 · KST 주(YYYY-Www) · 라벨 '2026년 12월 4주차'",
          st == 200 and base.get("ok") is True and re.match(r"^\d{4}-W\d{2}$", str(base.get("week", ""))) is not None
          and base.get("week") == "2026-W52" and base.get("label") == "2026년 12월 4주차" and isinstance(base.get("top"), list),
          {k: base.get(k) for k in ("week", "label", "total")})

    tag = str(int(time.time()))[-7:]
    uidA = "verify-v41248-a-" + tag
    uidB = "verify-v41248-b-" + tag
    uidC = "verify-v41248-c-" + tag
    created = []
    try:
        # ① 실제 제출 → 노출 확인 (upsert)
        st, a = http_json("POST", WORKER + "/paper/rank", {"uid": uidA, "nick": "검증개미", "returnPct": 12.34,
                                                           "totalAsset": 112340000, "trades": 3, "bestSymbol": "삼성전자"})
        created.append(uidA)
        me = a.get("me") or {}
        check("[live] POST /paper/rank — D1 실제 쓰기 성공 · 응답에 내 순위(me)·TOP30 즉시 반영",
              st == 200 and a.get("ok") is True and a.get("registered") is True and me.get("rank", 0) >= 1
              and me.get("nick") == "검증개미" and me.get("returnPct") == 12.34 and me.get("totalAsset") == 112340000
              and me.get("trades") == 3 and me.get("bestSymbol") == "삼성전자"
              and any(r.get("nick") == "검증개미" and r.get("rank") == me.get("rank") for r in a.get("top", [])),
              {"me": me, "total": a.get("total")})
        st, g = http_json("GET", WORKER + "/paper/rank?week=current&uid=" + uidA)
        gm = g.get("me") or {}
        check("[live] GET /paper/rank?week=current&uid=... — 제출 값 그대로 노출 · 전체 참가자 수 +1",
              st == 200 and g.get("ok") is True and gm.get("rank") == me.get("rank") and gm.get("nick") == "검증개미"
              and g.get("total") == base_total + 1, {"me": gm, "total": g.get("total")})

        # ② 60초 쿨다운 — 바로 재제출은 거부(ok:false, cooldown)
        st, c = http_json("POST", WORKER + "/paper/rank", {"uid": uidA, "nick": "검증개미", "returnPct": 99.0,
                                                           "totalAsset": 120000000, "trades": 9, "bestSymbol": "삼성전자"})
        check("[live] uid당 60초 쿨다운 — 바로 재제출은 ok:false error:'cooldown' · retry 초 안내 · 기존 값 유지",
              st == 200 and c.get("ok") is False and c.get("error") == "cooldown" and c.get("retry", 0) > 0
              and isinstance(c.get("message"), str) and "초 뒤에" in c.get("message", ""), c)

        # ③ sanity clamp — 극단값 제출
        st, b = http_json("POST", WORKER + "/paper/rank", {"uid": uidB, "nick": "한도검증", "returnPct": 99999,
                                                           "totalAsset": 99999999999, "trades": 9999999, "bestSymbol": "<b>삼성전자</b>"})
        created.append(uidB)
        bm = b.get("me") or {}
        check("[live] 조작 방지 clamp — returnPct 99999→1000 · totalAsset→11억 · trades→100000 · bestSymbol 꺾쇠(<>) 제거·20자 제한",
              st == 200 and b.get("ok") is True and bm.get("returnPct") == 1000 and bm.get("totalAsset") == 1100000000
              and bm.get("trades") == 100000 and "<" not in bm.get("bestSymbol", "") and ">" not in bm.get("bestSymbol", "")
              and len(bm.get("bestSymbol", "")) <= 20, bm)

        # ④ 닉네임 2차 검증 — 사칭·욕설(숫자 우회 포함)·길이
        nick_res = {}
        for bad_nick in ("관리자", "시1발", "ㄱ"):
            st, r = http_json("POST", WORKER + "/paper/rank", {"uid": uidC, "nick": bad_nick, "returnPct": 1,
                                                               "totalAsset": 100000000, "trades": 0, "bestSymbol": ""})
            nick_res[bad_nick] = (st, r.get("ok"), r.get("error"), r.get("message"))
        check("[live] 닉네임 서버 2차 검증 — '관리자'(사칭)·'시1발'(욕설 숫자 우회)·'ㄱ'(1자) 전부 거부(ok:false error:'nick')",
              all(v[0] == 200 and v[1] is False and v[2] == "nick" for v in nick_res.values()), nick_res)
        st, g2 = http_json("GET", WORKER + "/paper/rank?week=current&uid=" + uidC)
        check("[live] 닉네임 거부 시 D1에 행이 생기지 않음(me:null)", st == 200 and g2.get("me") is None, g2.get("me"))

        # ⑤ 테스트 row 정리 — 삭제 API
        st, d = http_json("POST", WORKER + "/paper/rank", {"uid": uidA, "action": "delete"})
        ok_del_a = st == 200 and d.get("ok") is True and d.get("deleted") == 1
        created.remove(uidA)
        st, d2 = http_json("POST", WORKER + "/paper/rank", {"uid": uidB, "action": "delete"})
        ok_del_b = st == 200 and d2.get("ok") is True and d2.get("deleted") == 1
        created.remove(uidB)
        check("[live] 테스트 row 삭제 정리 — uidA·uidB 삭제(deleted:1) · GET 후 참가자 수 원복",
              ok_del_a and ok_del_b, {"a": d.get("deleted"), "b": d2.get("deleted")})
        st, fin = http_json("GET", WORKER + "/paper/rank?week=current")
        check("[live] 정리 확인 — 전체 참가자 수 기준값 원복 · '검증개미'/'한도검증' 잔존 0",
              fin.get("total") == base_total and not any(r.get("nick") in ("검증개미", "한도검증") for r in fin.get("top", [])),
              {"total": fin.get("total"), "base": base_total})
    finally:
        for u in created:
            try:
                http_json("POST", WORKER + "/paper/rank", {"uid": u, "action": "delete"})
            except Exception:
                pass


async def live_flow(p):
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                              has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    pg.set_default_timeout(45000)
    errs = []; bad = []; loaded = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    def on_resp(r):
        try:
            u = r.url
            if "marketlive.kr" in u and ("?v=" in u or u.endswith(".js") or u.endswith(".css")):
                loaded.append(u)
            if r.status >= 400 and ("marketlive.kr" in u or "chartlive-proxy.chartlive.workers.dev" in u):
                bad.append((r.status, u[:140]))
        except Exception:
            pass
    pg.on("response", on_resp)
    await pg.goto(SITE + "/", wait_until="domcontentloaded")
    await wait_for(pg, "() => !!document.querySelector('#reportBanner') && !!document.querySelector('#v480HomeTopSlot .w480-ai') && !!document.querySelector('#v480HomeBottomSlot .w480-rank')", tries=40, gap=500)
    await wait_for(pg, "() => { const c = document.querySelector('#hgChip'); return !!c && !c.hidden; }", tries=40, gap=400)
    await pg.wait_for_timeout(1200)

    ver = await pg.evaluate("() => ({ app: (typeof VERSION !== 'undefined' ? VERSION : ''), pt: (window.MLPaperTrade || {}).version, quote: (window.MLQuoteGame || {}).version, lotto: (window.MLLottoGame || {}).version, sw: !!(navigator.serviceWorker && navigator.serviceWorker.controller) })")
    check("[live] 라이브 버전 — app v4.12.48 · ml_paper_trade 1.5.1 · ml_quote_game/ml_lotto_game 로드 · ?v=4.12.48(b) 요청 확인",
          ver.get("app") == "v4.12.48" and ver.get("pt") == "1.5.1" and bool(ver.get("quote")) and bool(ver.get("lotto"))
          and any("ml_paper_trade.js?v=4.12.48b" in u for u in loaded) and any("app.js?v=4.12.48b" in u for u in loaded)
          and not any("ml_paper_trade.js?v=4.12.48\"" in u for u in loaded) and not any("?v=4.12.46" in u for u in loaded),
          {"ver": ver, "v48b": len([u for u in loaded if "?v=4.12.48b" in u]), "v46": [u for u in loaded if "?v=4.12.46" in u][:3]})

    # ── 회귀 ①: 홈 4층 순서 (+24H 자동 승격) ──
    dem = await pg.evaluate("""() => { homeApplyFloorOrder(Date.parse('2026-12-23T10:30:00+09:00'));
      return { order: (""" + ORDER_JS + """)(), promoted: document.querySelector('#hOvWrap').classList.contains('promoted') }; }""")
    pro = await pg.evaluate("""() => { homeApplyFloorOrder(Date.parse('2026-12-23T16:00:00+09:00'));
      const ov = document.querySelector('#hOvWrap');
      return { order: (""" + ORDER_JS + """)(), prev: ov.previousElementSibling && ov.previousElementSibling.id, promoted: ov.classList.contains('promoted') }; }""")
    await pg.evaluate("() => homeApplyFloorOrder(Date.now())")
    check("[live][회귀] 홈 4층 순서 — 1층 리포트→AI→전광판→지수→관심 / 2층 수급→랭킹→섹터→공매도→심리 / 3층 속보→일정 / 4층 24H→김프→청산 · 24H 자동 승격 유지",
          dem.get("order") == ORDER_BASE and dem.get("promoted") is False and pro.get("order") == ORDER_PROMOTED and pro.get("promoted") is True,
          {"base": dem.get("order") == ORDER_BASE, "promoted": pro.get("promoted")})
    chips = await pg.evaluate("() => Array.from(document.querySelectorAll('#homeJumpTrack .hj-chip')).map(c => c.dataset.hj)")
    check("[live][회귀] 홈 점프 칩 12개 순서 유지", chips == CHIP_ORDER, chips)

    # ── 회귀 ②: 🌊 한강 수온 미니 칩 (+상세 팝업) ──
    hg = await pg.evaluate("""() => { const c = document.querySelector('#hgChip'), wx = document.querySelector('#wxChip');
      const r = c.getBoundingClientRect(), w = wx.getBoundingClientRect();
      return { hidden: c.hidden, text: c.querySelector('.wx-t').textContent, top: Math.round(r.top), left: Math.round(r.left), wxTop: Math.round(w.top), wxLeft: Math.round(w.left) }; }""")
    check("[live][회귀] 🌊 한강 수온 미니 칩 — 날씨 칩 바로 옆 같은 줄 · '한강 N.N°C' 실측",
          (not hg["hidden"]) and re.match(r"^한강 \d+(\.\d)?°C$", hg["text"]) is not None and abs(hg["top"] - hg["wxTop"]) <= 3 and hg["left"] > hg["wxLeft"], hg)
    await pg.evaluate("() => document.querySelector('#hgChip').click()")
    okm = await wait_for(pg, "() => !!document.querySelector('#mlHgModal .hgcard')", tries=15, gap=200)
    mod = await pg.evaluate("""() => { const c = document.querySelector('#mlHgModal .hgcard'); if (!c) return null;
      return { txt: c.innerText.replace(/\\n/g, ' | ').slice(0, 200), src: (c.querySelector('.hg-r-src') || {}).textContent || '' }; }""")
    check("[live][회귀] 🌊 한강 미니 칩 탭 → 상세 팝업(출처 서울 열린데이터광장)",
          bool(okm) and mod is not None and "서울 열린데이터광장" in mod["src"], mod)
    await pg.evaluate("() => { const b = document.querySelector('#mlHgModal [data-hgclose]'); if (b) b.click(); }")
    await pg.wait_for_timeout(300)

    # ── 회귀 ③: 초성 검색 'ㅅㅅㅈㅈ' ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => { const b=[...document.querySelectorAll('#tabs .tab, #tabs button')].find(b=>b.textContent.includes('주식')); if(b) b.click(); }")
    await pg.wait_for_timeout(2200)
    await pg.click("#stkQ")
    await pg.type("#stkQ", "ㅅㅅㅈㅈ", delay=70)
    await pg.wait_for_timeout(1800)
    st = await pg.evaluate("""() => ({ q: stkView.q, rows: [...document.querySelectorAll('#stkRows .stkrow .r-name span')].map(e => e.textContent),
      ovhidden: document.querySelector('#stkOvWrap').hidden })""")
    check("[live][회귀] 주식 초성 검색 'ㅅㅅㅈㅈ' → 삼성전자 노출 · 검색 중 24H 카드 접힘",
          st["q"] == "ㅅㅅㅈㅈ" and any("삼성전자" in r for r in st["rows"]) and st["ovhidden"] is True, st)
    await pg.evaluate("() => { const q = document.querySelector('#stkQ'); if (q) { q.value = ''; q.dispatchEvent(new Event('input', { bubbles: true })); } }")
    await pg.wait_for_timeout(400)

    # ── 회귀 ④: 공매도 더보기 → 시장 탭 공매도 → 📷 캡처 ──
    await pg.evaluate("() => { const b=[...document.querySelectorAll('#tabs .tab, #tabs button')].find(x=>x.textContent.includes('공매도')); if(b) b.click(); }")
    ok_sh = await wait_for(pg, "() => state.nav === 'market' && state.tab === 'short' && !!document.querySelector('#shList .shrow')", tries=30, gap=400)
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { const b = document.querySelector('#capMarket'); b && b.click(); }")
    ok_cap = await wait_for(pg, "() => (typeof CAP !== 'undefined' && CAP.items && CAP.items.length === 1)", tries=30, gap=400)
    mst = await pg.evaluate("""() => { const it = (CAP.items && CAP.items[0]) || null; const cv = it && it.canvas;
      return { items: CAP.items ? CAP.items.length : 0, w: cv ? cv.width : 0, h: cv ? cv.height : 0, name: CAP.name || '', toast: (document.querySelector('#toast') || {}).textContent || '' }; }""")
    check("[live][회귀] 공매도 더보기(시장 탭 공매도) 📷 캡처 → 1080px 종합 카드 생성 · '캡처할 시세가 없어요' 0",
          bool(ok_sh) and bool(ok_cap) and mst["items"] == 1 and mst["w"] == 1080 and mst["h"] >= 1400
          and "short-overview" in mst["name"] and "캡처할 시세가 없어요" not in mst["toast"], mst)
    await pg.evaluate(CLOSE_CAP_JS)
    await pg.wait_for_timeout(400)

    # ── 회귀 ⑤: 로또 — 개미놀이터 로또 카드 → 모달 오픈 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)
    lotto_card = await pg.evaluate("""() => { const els = [...document.querySelectorAll('#view-extra *')].filter(e => /로또/.test(e.textContent || '') && e.children.length === 0); return els.length; }""")
    await pg.evaluate("() => { try { window.openLottoGame && window.openLottoGame(); } catch (_) {} }")
    ok_lot = await wait_for(pg, "() => !!(window.MLLottoGame && MLLottoGame.isOpen && MLLottoGame.isOpen())", tries=20, gap=300)
    lot = await pg.evaluate("""() => { const m = document.querySelector('.mll'); const b = document.querySelector('#mllDraw');
      return { open: !!(m && !m.hidden), draw: !!b, buy: !!document.querySelector('#mllBuy'), txt: (m ? m.innerText : '').slice(0, 60) }; }""")
    check("[live][회귀] 로또 — 개미놀이터 카드 존재 · 로또 모달 오픈(번호 뽑기·로또 사러 가기 버튼)",
          lotto_card >= 1 and bool(ok_lot) and lot["open"] and lot["draw"] and lot["buy"], {"card": lotto_card, "lot": lot})
    await pg.evaluate("() => { try { MLLottoGame.close(); } catch (_) {} }")
    await pg.wait_for_timeout(400)

    # ── 회귀 ⑥: SEO 6장 HTTP 200 + title/canonical ──
    seo_bad = []
    for s in LANDING_SLUGS:
        stc, html = http_req("GET", f"{SITE}/{s}/", ua=UA_M)
        if stc != 200 or f'rel="canonical" href="https://marketlive.kr/{s}/"' not in html or "<title>" not in html:
            seo_bad.append((s, stc))
    check("[live][회귀] SEO 6장(/lotto/ /kimp/ /liquidation/ /night-futures/ /paper-trade/ /heatmap/) 전부 200 · canonical·title 유지", not seo_bad, seo_bad)

    # ── 회귀 ⑦: 공유 카드 'by 닉네임' 제거 — 라이브 TCG 명언 카드 실렌더(닉네임 '대니'로 설정) ──
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { try { MLNick.set('대니'); } catch (_) {} }")
    nick_now = await pg.evaluate("() => MLNick.get()")
    PATCH_FT = r"""() => {
      window.__capTexts = [];
      const P = CanvasRenderingContext2D.prototype;
      window.__origFT = P.fillText;
      P.fillText = function(t, x, y) {
        try { window.__capTexts.push({ t: String(t), x: Math.round(x), y: Math.round(y), al: this.textAlign }); } catch(_) {}
        return window.__origFT.apply(this, arguments);
      };
    }"""
    await pg.evaluate(PATCH_FT)
    qc = await pg.evaluate("""async () => {
      const q = MLQuoteGame.QUOTES.find(x => x.grade === 'SSR') || MLQuoteGame.QUOTES[0];
      const out = await MLQuoteGame.buildShareCard(q.id);
      return { name: out.name, text: out.text, w: out.canvas.width, h: out.canvas.height, png: out.canvas.toDataURL('image/png'), texts: window.__capTexts };
    }""")
    await pg.evaluate("() => { if (window.__origFT) CanvasRenderingContext2D.prototype.fillText = window.__origFT; }")
    tcs = [t["t"] for t in qc["texts"]]
    url_t = [t for t in qc["texts"] if t["t"] == "marketlive.kr"]
    search_t = [t for t in qc["texts"] if t["t"] == SEARCH_LINE]
    lp = os.path.join(OUT, "v41248-live-tcg-footer.png")
    n = save_dataurl(qc["png"], lp)
    wh = png_size(lp)
    check(f"[live] TCG 명언 카드(닉네임 '{nick_now}') 'by 닉네임' 0 — 스크린샷 v41248-live-tcg-footer.png (2160×2800)",
          nick_now == "대니" and not any(t.strip().lower().startswith("by ") or "by 대니" in t for t in tcs) and "대니" not in " ".join(tcs)
          and " by " not in qc["text"] and "대니" not in qc["text"] and wh == (2160, 2800) and n > 100000,
          {"wh": wh, "bytes": n, "text": qc["text"][-60:], "by": [t for t in tcs if "by" in t.lower()][:5]})
    check("[live] TCG 카드 푸터 — marketlive.kr 정중앙(align center · x≈540) · 검색 한 줄 그 아래 정중앙",
          len(url_t) == 1 and url_t[0]["al"] == "center" and abs(url_t[0]["x"] - 540) <= 2
          and len(search_t) == 1 and search_t[0]["al"] == "center" and abs(search_t[0]["x"] - 540) <= 2 and search_t[0]["y"] > url_t[0]["y"],
          {"url": url_t, "search": search_t})

    # 로또 카드 (라이브)
    await pg.evaluate(PATCH_FT)
    lc = await pg.evaluate("""async () => {
      const sets = [{ label: 'A', numbers: [3, 7, 15, 22, 31, 44], bonus: null }];
      const ts = Date.now();
      const text = MLLottoGame._test.setsText(sets, ts);
      const cv = await MLLottoGame.buildCardCanvas(sets, ts);
      return { w: cv.width, h: cv.height, texts: window.__capTexts, text: text };
    }""")
    await pg.evaluate("() => { if (window.__origFT) CanvasRenderingContext2D.prototype.fillText = window.__origFT; }")
    lts = [t["t"] for t in lc["texts"]]
    check("[live] 로또 공유 카드(닉네임 '대니') — 'by 닉네임' 0 · 공유 문구 '· by' 0 · 푸터 marketlive.kr + 검색 한 줄",
          not any(t.strip().lower().startswith("by ") or "by 대니" in t for t in lts) and "대니" not in " ".join(lts)
          and " by " not in lc["text"] and "대니" not in lc["text"] and "marketlive.kr" in lts and SEARCH_LINE in lts,
          {"by": [t for t in lts if "by" in t.lower()][:5], "text": lc["text"][-40:]})
    # 카드 검증용으로 넣은 닉네임 '대니' 초기화 → 이후 랭킹 플로우는 기본 익명개미XXXX로 검증
    await pg.evaluate("() => { try { MLNick.reset(); } catch(_) {} }")
    await pg.wait_for_timeout(200)

    # ── 🏆 주간 모의투자 랭킹 — 라이브 실동작 (D1 실제 쓰기 → UI → 스크린샷 → 정리) ──
    tag = str(int(time.time()))[-7:]
    uidD = "verify-v41248-d-" + tag
    uidE = "verify-v41248-e-" + tag
    uid_me = None
    try:
        http_json("POST", WORKER + "/paper/rank", {"uid": uidD, "nick": "검증개미둘", "returnPct": 5.21, "totalAsset": 105210000, "trades": 4, "bestSymbol": "SK하이닉스"})
        http_json("POST", WORKER + "/paper/rank", {"uid": uidE, "nick": "검증개미셋", "returnPct": -2.1, "totalAsset": 97900000, "trades": 2, "bestSymbol": "비트코인"})

        await pg.evaluate("() => window.openPaperTrade()")
        await wait_for(pg, "() => !!document.querySelector('#mlpModal.on')", tries=20, gap=200)
        await pg.wait_for_timeout(600)
        tabs = await pg.evaluate("[...document.querySelectorAll('.mlp-tabs button')].map(b=>b.textContent.trim())")
        check("[live] 통합 모의투자 탭 4개 — 📈 주식 | 🪙 코인 | 📊 내 계좌 | 🏆 랭킹", tabs == ["📈 주식", "🪙 코인", "📊 내 계좌", "🏆 랭킹"], tabs)
        await pg.click('[data-mlp-tab="rank"]')
        await wait_for(pg, "() => { const r = MLPaperTrade._test.rank(); return r.loadedOnce && !r.loading; }", tries=30, gap=300)
        await pg.wait_for_timeout(500)
        pre = await pg.evaluate("""() => ({ week: document.getElementById('mlpRkWeek').textContent, count: document.getElementById('mlpRkCount').textContent,
          myRank: document.getElementById('mlpRkMyRank').textContent, nick: document.getElementById('mlpRkMyNick').textContent,
          btn: document.getElementById('mlpRkRegBtn').textContent, total: document.getElementById('mlpRkPodium').getAttribute('data-n'),
          uid: MLPaperTrade._test.rank().uid, auto: MLPaperTrade._test.rank().auto })""")
        check("[live] 🏆 랭킹 탭 — 이번 주 '2026년 12월 4주차' · 참가자 2명(D1 실데이터) · 포디움 2 · 내 닉네임(익명개미XXXX) · 미등록 상태 [🏆 랭킹 등록]",
              pre["week"] == "2026년 12월 4주차" and "참가자 2명" in pre["count"] and pre["myRank"] == "미등록"
              and re.match(r"^익명개미\d{4}$", pre["nick"]) is not None and pre["btn"] == "🏆 랭킹 등록"
              and pre["total"] == "2" and re.match(r"^[A-Za-z0-9_-]{8,64}$", pre["uid"]) is not None,
              pre)

        # [🏆 랭킹 등록] 클릭 → 실제 D1 POST → 내 순위·포디움 갱신
        await pg.click("#mlpRkRegBtn")
        ok_reg = await wait_for(pg, "() => { const m = (MLPaperTrade._test.rank().me) || null; return !!(m && m.rank); }", tries=30, gap=300)
        await pg.wait_for_timeout(700)
        post = await pg.evaluate("""() => { const q = s => document.querySelector(s);
          const pods = [...document.querySelectorAll('.mlp-rk-pod')];
          const rows = [...document.querySelectorAll('.mlp-rk-row')];
          return { myRank: q('#mlpRkMyRank').textContent, btn: q('#mlpRkRegBtn').textContent, toast: q('#mlpToast').textContent,
            auto: localStorage.getItem('ml.paper.rank.auto.v1'), count: q('#mlpRkCount').textContent,
            pods: pods.map(e => e.innerText.replace(/\\n/g, ' | ')), rows: rows.length,
            podOrder: pods.map(e => ({ cls: e.className, x: Math.round(e.getBoundingClientRect().left), h: Math.round(e.getBoundingClientRect().height) })),
            me: MLPaperTrade._test.rank().me, uid: MLPaperTrade._test.rank().uid,
            foot: q('.mlp-rk-foot').textContent, paneSW: q('#mlpPaneRank').scrollWidth, paneCW: q('#mlpPaneRank').clientWidth,
            docW: document.documentElement.scrollWidth, winW: window.innerWidth }; }""")
        uid_me = post["uid"]
        p1, p2 = post["podOrder"][0], post["podOrder"][1]
        check("[live] [🏆 랭킹 등록] 클릭 → D1 실제 저장 · 상단 '내 순위 N위 / 3명' · 포디움 3(1위 검증개미둘 +5.21% · 내 행 0.00% · 3위 검증개미셋 -2.10%) · 토스트",
              bool(ok_reg) and post["count"] == "참가자 3명" and "위 / 3명" in post["myRank"] and post["btn"] == "🏆 랭킹 갱신"
              and "랭킹에 등록" in post["toast"] and post["auto"] == "1" and len(post["pods"]) == 3
              and "검증개미둘" in post["pods"][0] and "+5.21%" in post["pods"][0] and "검증개미셋" in post["pods"][2] and "-2.10%" in post["pods"][2]
              and "🥇" in post["pods"][0] and "🥈" in post["pods"][1] and "🥉" in post["pods"][2]
              and p1["x"] > p2["x"] and p1["h"] > p2["h"] and post["foot"] == FOOT_NOTE
              and post["paneSW"] <= post["paneCW"] + 1 and post["docW"] <= post["winW"] + 1,
              {k: post[k] for k in ("myRank", "btn", "count", "pods", "rows")})
        await pg.screenshot(path=os.path.join(OUT, "v41248-live-paper-ranking.png"))
        wh_s = png_size(os.path.join(OUT, "v41248-live-paper-ranking.png"))
        check("[live] 스크린샷 v41248-live-paper-ranking.png 저장(390px 모바일 · 2x)", wh_s == (780, 1688), wh_s)

        # 쿨다운 — 바로 한 번 더 누르면 서버가 거부(토스트 안내)
        await pg.wait_for_timeout(2400)
        await pg.click("#mlpRkRegBtn")
        await pg.wait_for_timeout(700)
        cd = await pg.evaluate("() => ({ toast: document.getElementById('mlpToast').textContent, disabled: document.getElementById('mlpRkRegBtn').disabled })")
        check("[live] 같은 uid 바로 재갱신 → 서버 60초 쿨다운 토스트('초 뒤에 다시 갱신') · 버튼 활성 유지",
              "초 뒤에 다시 갱신" in cd["toast"] and cd["disabled"] is False, cd)

        # ✏️ 닉네임 변경 → 모달 닫고 설정 탭 이동 + 전역 닉네임 카드
        await pg.click("#mlpRkNickBtn")
        await wait_for(pg, "() => { try { return state.nav === 'tools' && !document.querySelector('#view-tools').hidden; } catch(_) { return false; } }", tries=20, gap=250)
        await pg.wait_for_timeout(600)
        nv = await pg.evaluate("""() => ({ nav: state.nav, toolsHidden: document.querySelector('#view-tools').hidden,
          modalOpen: MLPaperTrade.isOpen(), nickCard: !!document.querySelector('.mlnk-card, #mlnkCard, [class*=mlnk]'),
          hasNick: /닉네임/.test((document.querySelector('#view-tools') || {}).innerText || '') })""")
        check("[live] [✏️ 닉네임 변경] → 모의투자 모달 닫힘 · 앱 설정 탭(state.nav 'tools') 이동 · 전역 닉네임 카드 표시",
              nv["nav"] == "tools" and nv["toolsHidden"] is False and nv["modalOpen"] is False and nv["hasNick"] is True, nv)
        await pg.evaluate("() => setNav('home')")
        await pg.wait_for_timeout(400)

        # 정리 — 브라우저 uid 행 + 테스트 행 삭제
        st, delr = http_json("POST", WORKER + "/paper/rank", {"uid": uid_me, "action": "delete"})
        http_json("POST", WORKER + "/paper/rank", {"uid": uidD, "action": "delete"})
        http_json("POST", WORKER + "/paper/rank", {"uid": uidE, "action": "delete"})
        uid_me = None
        st, fin = http_json("GET", WORKER + "/paper/rank?week=current")
        check("[live] 검증 후 테스트 row 전부 삭제 정리 — 참가자 0명 · 검증개미 잔존 0 (D1 깨끗)",
              st == 200 and fin.get("total") == 0 and not fin.get("top"), {"total": fin.get("total"), "top": fin.get("top")[:2]})
    finally:
        for u in (uid_me, uidD, uidE):
            if u:
                try:
                    http_json("POST", WORKER + "/paper/rank", {"uid": u, "action": "delete"})
                except Exception:
                    pass

    # ── v4.12.48b · 실폰 버그 수정 + UI 정리 + 차트 최대 축소(모의투자·종목 상세) — 라이브 실측 ──
    BLOCK = {"minute": False}
    async def live_proxy(route):
        u = route.request.url
        if BLOCK["minute"] and ("minute" in u and "005930" in u):
            await route.fulfill(status=200, content_type="application/json", body="[]")
            return
        await route.continue_()
    await pg.route("**/proxy?**", live_proxy)
    await pg.evaluate("() => window.openPaperTrade()")
    await wait_for(pg, "() => !!document.querySelector('#mlpModal.on')", tries=20, gap=200)
    await pg.wait_for_timeout(600)
    await pg.click('[data-mlp-tab="stock"]')   # 직전 랭킹 탭이 기억돼 있을 수 있어 주식 탭을 명시적으로 연다
    await pg.wait_for_timeout(900)
    ok_c = await wait_for(pg, "() => { const c = MLPaperTrade._test.chart('stock'); return c && c.n >= 60 && !c.loading && c.src.indexOf('네이버') >= 0; }", tries=40, gap=400)
    chinfo = await pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      const r = e => { if (!e) return null; const b = e.getBoundingClientRect(); return {x:Math.round(b.left), y:Math.round(b.top), w:Math.round(b.width), h:Math.round(b.height), r:Math.round(b.right), b:Math.round(b.bottom)}; };
      const live = q('#mlpStockLive'), tfrow = q('#mlpPaneStock .mlp-tfrow'), tf = [...document.querySelectorAll('[data-mlp-tfs="stock"] button')];
      let ov = 0;
      if (live) { const lb = live.getBoundingClientRect(); for (const btn of tf) { const br = btn.getBoundingClientRect(); const w = Math.min(lb.right, br.right) - Math.max(lb.left, br.left); const h = Math.min(lb.bottom, br.bottom) - Math.max(lb.top, br.top); if (w > 0 && h > 0) ov += w * h; } }
      return { chipsGone: !q('#mlpStockSyms') && document.querySelectorAll('.mlp-syms').length === 0, holdbar: !!q('#mlpHoldBar'), search: !!q('#mlpStockSearch'),
        tfCount: tf.length, tfrow: r(tfrow), live: r(live), liveTxt: live ? live.innerText.trim() : '', overlap: Math.round(ov),
        chipHidden: q('#mlpStockChip').hidden, chart: MLPaperTrade._test.chart('stock') };
    }""")
    check("[live][v4.12.48b] 삼성전자 1분봉 정상 — 실제 네이버 캔들 n≥60 · stale false · 상태 칩 숨김 · LIVE · 네이버 · 기본 종목 칩 바 0 · 보유 칩 바·종목 검색 유지",
          bool(ok_c) and chinfo["chart"]["stale"] is False and chinfo["chipHidden"] is True and "LIVE · 네이버" in chinfo["liveTxt"]
          and chinfo["chipsGone"] and chinfo["holdbar"] and chinfo["search"] and chinfo["chart"]["n"] >= 60,
          {"n": chinfo["chart"]["n"], "src": chinfo["chart"]["src"], "live": chinfo["liveTxt"], "chipsGone": chinfo["chipsGone"]})
    check("[live][v4.12.48b] LIVE 배지 타임프레임 밖 — 배지 겹침 0px² · 배지 하단 ≤ 타임프레임 스크롤 바 상단 · 타임프레임 10개",
          chinfo["live"] is not None and chinfo["overlap"] == 0 and chinfo["live"]["b"] <= chinfo["tfrow"]["y"] + 1 and chinfo["tfCount"] == 10,
          {"live": chinfo["live"], "tfrow_y": chinfo["tfrow"]["y"], "overlap": chinfo["overlap"]})
    await pg.screenshot(path=os.path.join(OUT, "v41248-live-paper-stock-chart.png"))

    zo2 = await pg.evaluate("""() => {
      const cv = document.getElementById('mlpStockCv');
      for (let i = 0; i < 60; i++) cv.dispatchEvent(new WheelEvent('wheel', { deltaY: 120, bubbles: true, cancelable: true }));
      return new Promise(res => { let done = false; const fin = () => { if (done) return; done = true; try {
        const c = MLPaperTrade._test.chart('stock'); const g = c.geom; const dpr = Math.min(2, window.devicePixelRatio || 1);
        const ctx2 = cv.getContext('2d'); const plotW = g.plotR - g.plotL; const visN = Math.max(1, Math.min(c.n, c.bars)); const bw = plotW / visN;
        const w0 = Math.round((g.plotR + 2) * dpr), h0 = Math.round((g.mainBottom - g.mainTop) * dpr);
        const img = ctx2.getImageData(0, Math.round(g.mainTop * dpr), w0, h0).data; let cols = 0;
        for (let px = 0; px < w0; px++) { let hit = false; for (let py = 0; py < h0; py += 2) { const k = (py * w0 + px) * 4; const R = img[k], G = img[k+1], B = img[k+2]; if ((R > 140 && G < 120 && B < 135) || (B > 150 && R < 120)) { hit = true; break; } } if (hit) cols++; }
        res({ n: c.n, bars: c.bars, offset: c.offset, bw: Math.round(bw * 100) / 100, thin: bw < 2.2, drawnCols: cols, plotW: Math.round(plotW), plotR: Math.round(g.plotR) });
      } catch (e) { res({ err: String(e) }); } }; requestAnimationFrame(() => requestAnimationFrame(fin)); setTimeout(fin, 400); });
    }""")
    check("[live][v4.12.48b] 모의투자 차트 최대 축소 — 420봉 전체 한 화면 · offset 0 · bw<2.2px · 1px 얇은 봉 렌더링(색 컬럼 ≥ plotW×0.9)",
          zo2.get("err") is None and zo2.get("bars") == zo2.get("n") and zo2.get("n", 0) >= 200 and zo2.get("offset") == 0 and zo2.get("thin") is True
          and zo2.get("drawnCols", 0) >= zo2.get("plotW", 999) * 0.9, zo2)
    await pg.screenshot(path=os.path.join(OUT, "v41248-live-paper-zoomout.png"))

    # 실패 시뮬레이션(200 빈 배열) — 1회는 조용히 · 2회 연속부터 얇은 상태 칩 · 중앙 오버레이 0 · 복구 확인
    BLOCK["minute"] = True
    await pg.evaluate("() => MLPaperTrade._test.selectStock('samsung')")
    await pg.wait_for_timeout(1300)
    lf1 = await pg.evaluate("""() => { const c = MLPaperTrade._test.chart('stock'); const ch = document.getElementById('mlpStockChip');
      return { stale: c.stale, chipHidden: ch.hidden }; }""")
    await pg.wait_for_timeout(3400)
    lf2 = await pg.evaluate("""() => { const c = MLPaperTrade._test.chart('stock'); const ch = document.getElementById('mlpStockChip'); const tfrow = document.querySelector('#mlpPaneStock .mlp-tfrow').getBoundingClientRect(); const cr = ch.getBoundingClientRect();
      const tf = [...document.querySelectorAll('[data-mlp-tfs="stock"] button')]; let ov = 0; for (const b of tf) { const br = b.getBoundingClientRect(); const w = Math.min(cr.right, br.right) - Math.max(cr.left, br.left); const h = Math.min(cr.bottom, br.bottom) - Math.max(cr.top, br.top); if (w > 0 && h > 0) ov += w * h; }
      return { stale: c.stale, chipHidden: ch.hidden, chip: ch.textContent, cls: ch.className, chipH: Math.round(cr.height), chipBottom: Math.round(cr.bottom), tfTop: Math.round(tfrow.top), ovChip: Math.round(ov),
        live: document.getElementById('mlpStockLive').innerText.trim(), n: c.n }; }""")
    check("[live][v4.12.48b] 재연결 표시 슬림 — 1회 실패 조용히 · 2회 연속 → 1줄 상태 칩 '장 마감 · 마지막 체결 기준'(calm·≤22px·타임프레임 미가림) · 배지 같은 문구 · 캔들 유지",
          lf1["stale"] is False and lf1["chipHidden"] is True and lf2["stale"] is True and lf2["chipHidden"] is False
          and lf2["chip"] == "장 마감 · 마지막 체결 기준" and "calm" in lf2["cls"] and lf2["chipH"] <= 22 and lf2["chipBottom"] <= lf2["tfTop"] + 1
          and lf2["ovChip"] == 0 and lf2["live"] == "장 마감 · 마지막 체결 기준" and lf2["n"] >= 60, {**lf1, **lf2})
    await pg.screenshot(path=os.path.join(OUT, "v41248-live-paper-stale-chip.png"))
    BLOCK["minute"] = False
    await pg.wait_for_timeout(6500)
    lf3 = await pg.evaluate("""() => { const c = MLPaperTrade._test.chart('stock'); const ch = document.getElementById('mlpStockChip');
      return { stale: c.stale, chipHidden: ch.hidden, n: c.n, live: document.getElementById('mlpStockLive').innerText.trim() }; }""")
    check("[live][v4.12.48b] 복구 — 백오프 재시도 성공 → stale false · 상태 칩 숨김 · LIVE · 네이버 복귀",
          lf3["stale"] is False and lf3["chipHidden"] is True and "LIVE · 네이버" in lf3["live"] and lf3["n"] >= 60, lf3)
    await pg.evaluate("() => { try { MLPaperTrade.close(); } catch(_) {} }")
    await pg.wait_for_timeout(700)

    # ── app.js 종목 상세 차트 최대 축소(전체 봉) + 1px 얇은 봉 ──
    await pg.evaluate("() => { try { setNav('market'); } catch(_) {} }")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { try { openSheet('samsung'); } catch(_) {} }")
    ok_dc = await wait_for(pg, "() => typeof CH !== 'undefined' && CH.candles && CH.candles.length >= 50 && !!CH.view", tries=30, gap=400)
    await pg.wait_for_timeout(600)
    dz = await pg.evaluate("""() => { try {
      for (let i = 0; i < 60; i++) zoomAt(0.5, 1.2);
      return new Promise(res => { let d = false; const fin = () => { if (d) return; d = true; try {
        const n = CH.candles.length; const span = CH.view.b - CH.view.a; const g = chartGeom();
        const plotW = g.plotW; const barStep = plotW / Math.max(1, span);
        const cv = document.getElementById('chartCanvas'); const dpr = Math.min(2, window.devicePixelRatio || 1);
        const ctx2 = cv.getContext('2d');
        const x0 = Math.round(g.padL * dpr), y0 = Math.round(g.padT * dpr), w0 = Math.round(plotW * dpr), h0 = Math.round(g.plotH * dpr);
        const img = ctx2.getImageData(x0, y0, w0, h0).data; let cols = 0;
        for (let px = 0; px < w0; px++) { let hit = false; for (let py = 0; py < h0; py += 2) { const k = (py * w0 + px) * 4; const R = img[k], G = img[k+1], B = img[k+2]; if ((R > 140 && G < 120 && B < 135) || (B > 150 && R < 120)) { hit = true; break; } } if (hit) cols++; }
        res({ n, span: Math.round(span * 10) / 10, a: Math.round(CH.view.a * 100) / 100, b: Math.round(CH.view.b * 100) / 100, barStep: Math.round(barStep * 100) / 100, thin: barStep < 2.2, cols, plotW: Math.round(plotW), maxBars: chartBarRange(n).maxBars });
      } catch (e) { res({ err: String(e) }); } }; setTimeout(fin, 350); });
    } catch (e) { return { err: String(e) }; } }""")
    check("[live][v4.12.48b] 종목 상세 차트(app.js) 최대 축소 — 로드된 전체 봉(n) 한 화면 · barStep<2.2px · 1px 얇은 봉 렌더링 · chartBarRange maxBars=n",
          bool(ok_dc) and dz.get("err") is None and dz.get("span", 0) >= dz.get("n", 99999) - 0.6 and dz.get("maxBars") == dz.get("n")
          and dz.get("thin") is True and dz.get("cols", 0) >= dz.get("plotW", 999) * 0.85, dz)
    await pg.screenshot(path=os.path.join(OUT, "v41248-live-detail-zoomout.png"))
    await pg.evaluate("() => { try { closeSheet && closeSheet(); } catch(_) {} }")
    await pg.wait_for_timeout(300)

    check("[live] 라이브 브라우저 JS 예외 0 · marketlive.kr·워커 4xx/5xx 0 (외부 업스트림 순간 502 제외)",
          not errs and not [x for x in bad if "/kr/overseas-candles" not in x[1]],
          {"errs": errs[:4], "bad": [x for x in bad if "/kr/overseas-candles" not in x[1]][:4], "overseas502": len([x for x in bad if "/kr/overseas-candles" in x[1]])})
    await b.close()


# ──────────────────────────────────────────────────────────────
async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    print("== 정적 검증 ==")
    static_checks()
    async with async_playwright() as p:
        if a.live:
            print("== 라이브 API(D1 실제 읽기/쓰기) ==")
            live_api_checks()
            print("== 라이브 브라우저(랭킹 UI · 회귀 · 스크린샷) ==")
            await live_flow(p)
        else:
            print("== 로컬 브라우저(모의 API) ==")
            await local_rank_flow(p)
            print("== 로컬 브라우저(실폰 버그 수정 · 차트 확대/축소) ==")
            await local_chart_flow(p)
    tag = "live" if a.live else "local"
    rep = {"version": "4.12.48", "mode": tag, "passed": len(PASS), "failed": len(FAIL), "pass": PASS, "fail": FAIL, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    with open(os.path.join(OUT, f"v41248-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    print(f"== {tag.upper()} 결과: PASS {len(PASS)} · FAIL {len(FAIL)} ==")
    if FAIL:
        print("FAIL:", FAIL)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

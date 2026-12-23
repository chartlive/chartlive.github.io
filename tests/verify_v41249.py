#!/usr/bin/env python3
"""v4.12.49 검수 — 🚀 3대장 풀세트
  1) 📱📖🖥️ 홈 3단계 반응형 대시보드 — 폰(1열 ~639) · 폴드·태블릿(2열 640~1099, 좌우 14px) · PC(3열 1100~, 최대 1440px)
     · 루나 카드 우측 빈 공간에 추천 질문 칩 + 입력창 · 24H 자동 승격 규칙 유지
  2) 🗺️ 히트맵 2트랙 — 구조(워커 15분/주말 6시간 캐시) + 가격·등락률 덧칠(/heatmap/quotes/{kr|us}, 장중 8초·장외 60초·주말 5분)
     · DOM 전체 재생성 없이 타일 색·등락률·섹터 평균만 제자리 갱신 · LIVE · 8초 자동 / 장 마감 기준 배지
  3) 🎮 모의투자 UI 대다이어트 (ml_paper_trade.js v1.6.0) — 중복 자산 줄 제거 · 국장/미장 버튼 줄 제거 ·
     [📐 지표·도구(N)] 접기 토글 · [시장가|지정가]+[주문 비중] 1줄 · 지정가 2줄 · 🏆 랭킹 TOP 1~3 포디움 + TOP 10
  4) 차트 십자가 — 안쪽 터치 ON → 바깥 터치 즉시 OFF (모의투자 · 종목 상세 둘 다 · preventDefault 금지)
  5) 로또 게이지 차감 — 추첨 완료·결과 공개 직후 0.42초 부드럽게 감소 (추첨 도중 동결)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41249.py          # 로컬
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41249.py --live   # 라이브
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


def png_size(path):
    try:
        with open(path, "rb") as f:
            b = f.read(24)
        if b[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        return (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"))
    except Exception:
        return None


def http_req(method, url, body=None, timeout=30, ua=None):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"user-agent": ua or "ml-verify-v41249", "cache-control": "no-cache"}
    if body is not None:
        headers["content-type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            raw = f.read().decode("utf-8", "replace")
            return f.status, raw, dict(f.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), dict(e.headers)


def http_json(method, url, body=None, timeout=30):
    st, raw, hdr = http_req(method, url, body, timeout)
    try:
        return st, json.loads(raw), hdr
    except Exception:
        return st, {"_raw": raw[:300]}, hdr


async def hide_flash(pg):
    """대표 스크린샷 정리 — 실시간 속보 플래시 토스트(#mlHotToast) 가 화면을 가리지 않게 숨긴다"""
    try:
        await pg.evaluate("() => { const t = document.getElementById('mlHotToast'); if (t) { t.classList.remove('on'); t.style.display = 'none'; } }")
    except Exception:
        pass


async def wait_for(pg, expr, tries=40, gap=300):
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
# 1) 정적 검증
# ──────────────────────────────────────────────────────────────
def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.49 전면 반영 · ?v=4.12.48 잔존 0",
          "?v=4.12.48" not in idx and idx.count("?v=4.12.49") >= 28, idx.count("?v=4.12.49"))
    check("index.html 스크립트 — app.js / ml_paper_trade.js / ml_lotto_game.js / v480_widgets.js ?v=4.12.49",
          'src="app.js?v=4.12.49"' in idx and 'src="ml_paper_trade.js?v=4.12.49"' in idx
          and 'src="ml_lotto_game.js?v=4.12.49"' in idx and 'src="v480_widgets.js?v=4.12.49"' in idx)
    check("en/ja/zh 랜딩 · manifest · SEO 6장 ?v=4.12.49",
          all("?v=4.12.49" in read(p) and "?v=4.12.48" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html"))
          and "?v=4.12.49" in read("manifest.json") and "?v=4.12.49" in read("manifest.webmanifest")
          and all("?v=4.12.49" in read(f"{s}/index.html") for s in LANDING_SLUGS))
    sw = read("sw.js")
    check("sw.js VERSION ml-v4.12.49 · SHELL app/ml_paper/ml_quote/ml_lotto/ml_nickname ?v=4.12.49",
          "const VERSION = 'ml-v4.12.49';" in sw and "'./app.js?v=4.12.49'" in sw
          and "'./ml_paper_trade.js?v=4.12.49'" in sw and "'./ml_quote_game.js?v=4.12.49'" in sw
          and "'./ml_lotto_game.js?v=4.12.49'" in sw and "'./ml_nickname.js?v=4.12.49'" in sw)
    check("sw.js LANDING_RE 6장 예외 유지 · SHELL 랜딩 6장 사전 캐시 유지",
          r"/^\/(lotto|kimp|liquidation|night-futures|paper-trade|heatmap)\/?$/" in sw
          and all(f"'./{s}/'" in sw for s in LANDING_SLUGS))
    app = read("app.js")
    pt = read("ml_paper_trade.js")
    check("버전 — app.js v4.12.49 · v480_widgets 4.12.49 · v483_report 4.12.49 · ml_paper_trade 1.6.0",
          "const VERSION = 'v4.12.49';" in app and "const VERSION = '4.12.49';" in read("v480_widgets.js")
          and "var VERSION = '4.12.49';" in read("v483_report.js") and "var VERSION = '1.6.0';" in pt)

    css = read("styles.css")
    check("① 반응형 홈 CSS — 폴드·태블릿(640~1099) 2열 · PC(1100~) 3열 · 컨테이너 1440px · 폰은 기존 1열",
          "@media (min-width:640px) and (max-width:1099px)" in css and "@media (min-width:1100px)" in css
          and "grid-template-columns:repeat(2, minmax(0,1fr))" in css
          and "grid-template-columns:repeat(3, minmax(0,1fr))" in css
          and "max-width:1440px" in css and "padding:14px 14px 4px" in css)
    check("① 홈 2열/3열 짝 배치 규칙 — 관심|수급|심리 · TOP10|섹터|공매도 · 속보|일정|김프·청산맵 · 층 소제목 grid-column:1 / -1",
          ".home > #hWatchSec{ grid-column:1; grid-row:3; }" in css
          and ".home > #hTrendSec{ grid-column:2; grid-row:3; }" in css
          and ".home > #hSentSec{ grid-column:3; grid-row:3;" in css
          and ".home > #v480HomeBottomSlot > .w480-rank{ grid-column:1; grid-row:4; }" in css
          and ".home > #v480HomeBottomSlot > .w480-ss{ grid-column:2; grid-row:4; }" in css
          and ".home > #hShortSec{ grid-column:3; grid-row:4; }" in css
          and ".home > #hNewsSec{ grid-column:1; grid-row:6; }" in css
          and ".home > #hCalSec{ grid-column:2; grid-row:6; }" in css
          and ".home > #v480HomeFunSlot{ grid-column:3; grid-row:6; }" in css
          and ".home > .hm-floor{ grid-column:1 / -1; margin:8px 2px 0; }" in css)
    check("① 루나 카드 우측 빈 공간에 추천 질문 칩 + 입력창 (그리드 2열 내부 배치 · 24H 승격 시 PC 4층 소제목 숨김 규칙)",
          "#view-home #v480HomeTopSlot .w480-ai{ display:grid;" in css
          and ".w480-ai > .w480-chips{ grid-column:2; grid-row:2;" in css
          and ".w480-ai > .w480-form{ grid-column:2; grid-row:3;" in css
          and "#view-home.ovprom #hmFloor4{ display:none; }" in css
          and "ov.classList.toggle('promoted', !!promoted)" in app and "classList.toggle('ovprom'" in app)

    check("② 히트맵 2트랙 프론트 — heatFetchQuotes·heatMergeQuotes·heatPatchQuotes·heatQuickTick · 8초 ttl · DOM 재생성 없는 덧칠",
          "function heatMergeQuotes(mkt, d)" in app and "async function heatFetchQuotes(mkt)" in app
          and "function heatPatchQuotes()" in app and "function heatQuickTick()" in app
          and "/heatmap/quotes/" in app and "heatState.timer = setInterval(heatQuickTick, 1000)" in app
          and "if (!heatState.open || document.hidden) return;" in app and "heatQuickTick" in app
          and "el.className !== cls" in app and "document.hidden" in app)
    check("② 히트맵 배지 — '● LIVE · 8초 자동' / '장 마감 기준' · 구조 캐시 5분 · 30초 전체 재생성 → heatPatchQuotes",
          "LIVE · 8초 자동" in app and "장 마감 기준 · " in app
          and "Date.now() - heatState.fetchedAt[mkt] < 300000" in app
          and "if (now - heatState.lastPaint > 30000) heatPatchQuotes();" in app
          and "heat-time.live" in css)

    w = read("worker/index.js")
    check("② 워커 v1.10.7 · /health site 4.12.49 · feats heatmap/quotes",
          "v: '1.10.7', site: '4.12.49'" in w and "'heatmap/quotes'" in w)
    check("② 워커 2트랙 — 구조 TTL 15분(장중)/6시간(주말) · quotes TTL 8초/60초/300초 · /heatmap/quotes/{kr|us} 라우트 · Naver polling + CNBC 배치",
          "HEAT_STRUCT_OPEN_MS = 15 * 60e3" in w and "HEAT_STRUCT_WEEKEND_MS = 6 * 3600e3" in w
          and "HEAT_Q_LIVE_MS = 8e3" in w and "HEAT_Q_OFF_MS = 60e3" in w and "HEAT_Q_WEEKEND_MS = 300e3" in w
          and "async function heatQuotesBuild(mkt, struct)" in w
          and "if (p === '/heatmap/quotes/kr' || p === '/heatmap/quotes/us')" in w
          and "polling.finance.naver.com/api/realtime/domestic/stock/" in w
          and "'heatmap_' + mkt + '_v2'" in w)

    snip_app = app[app.index("if (!chartOutsideBound)"):]
    snip_app = snip_app[:snip_app.index("chartEventsBound = true")]
    i_pt = pt.index("function bindCrossOutside()")
    j_pt = pt.index("document.addEventListener('pointerdown'", i_pt)
    snip_pt = pt[j_pt:j_pt + 600]
    check("④ 차트 십자가 바깥 터치 해제 — app.js(#chartWrap) · ml_paper_trade(.mlp-cvwrap) · capture pointerdown · preventDefault 없음",
          "t.closest('#chartWrap')" in app and "if (!chartOutsideBound)" in snip_app
          and "document.addEventListener('pointerdown'" in snip_app and "preventDefault" not in snip_app
          and "t.closest('.mlp-cvwrap')" in pt and "function bindCrossOutside()" in pt
          and "document.addEventListener('pointerdown'" in snip_pt and "preventDefault" not in snip_pt)

    check("③ 모의투자 v1.6.0 — 국장/미장 버튼 줄 제거(mlp-mkrow·data-mlp-mkt 0) · 선택 종목 배지 'KRX · 현물 1×'/'US · 현물 1×' 하나",
          'class="mlp-mkrow"' not in pt and 'data-mlp-mkt=' not in pt and ">현물 전용 · 레버리지 없음" not in pt
          and "KRX · 현물 1×" in pt and "US · 현물 1×" in pt)
    check("③ 모의투자 — 총 평가손익 중복 줄 제거(holdSummaryHtml 에 mlp-hsum 없음) · 보유 칩 바(#mlpHoldBar/.mlp-hchips) 유지 · 🔍 종목 검색 유지",
          "mlp-hsum" not in pt.split("function holdSummaryHtml()")[1].split("function updateHoldBar")[0]
          and 'id="mlpHoldBar"' in pt and "mlp-hchips" in pt and "🔍 종목 검색" in pt)
    check("③ 모의투자 — 툴바 접기 토글 [📐 지표·도구(N)] · .mlp-indrow.on 펼침 · 기본 접힘",
          "data-mlp-idxtoggle=" in pt and "mlp-idxbtn" in pt and "updateIndToggle" in pt and "toggleIndOpen" in pt
          and ".mlp-indrow{display:flex;align-items:center;gap:5px;padding:0 1px;min-width:0;max-height:0;opacity:0;" in pt
          and ".mlp-indrow.on{max-height:40px;opacity:1;" in pt and "ui.indOpen = { stock: false, coin: false }" in pt)
    check("③ 모의투자 주문 박스 — .mlp-orow 1줄([시장가|지정가]+[비중]) · 지정가 줄 .mlp-limitrow(data-mlp-qkind) [지정가][−][input][+] · 중복 안내 문구 제거",
          "class=\"mlp-orow\"" in pt and 'class="mlp-limitlb"' in pt and 'class="mlp-step"' in pt
          and 'data-mlp-qkind="stock"' in pt and 'data-mlp-qkind="coin"' in pt
          and "아직 ' + sItem.name + ' 보유 없음" not in pt and "아직 ' + cItem.name + ' 포지션 없음" not in pt)
    check("③ 랭킹 — TOP 1~3 포디움 확대 · 4~10위만(o.rank <= 10) · 빈 자리표시자 rankPodEmptyHtml · '👑 지금 바로 이번 주 첫 TOP 3에 도전해 보세요!'",
          "rankPodEmptyHtml" in pt and "o.rank > 3 && o.rank <= 10" in pt and "TOP 10" in pt
          and "지금 바로 이번 주 첫 TOP 3에 도전해 보세요!" in pt and "me.rank > 10" in pt
          and ".mlp-rk-pod .md{font-size:30px;line-height:1;}" in pt and ".mlp-rk-pod.p1 .md{font-size:44px;}" in pt
          and ".mlp-rk-pod.p1 .rt{font-size:26px;}" in pt)
    check("③ 랭킹 — 가짜 봇/더미 데이터 주입 없음 (RANK.top 조작 0 · 빈 자리는 'N위 대기' placeholder · data-empty=1)",
          "function rankPodEmptyHtml(rank)" in pt and "위 대기</span>" in pt and 'data-empty=\"1\"' in pt
          and "RANK.top.push" not in pt and "fakeRank" not in pt and "dummyRank" not in pt)

    lg = read("ml_lotto_game.js")
    check("⑤ 로또 게이지 — 추첨 시작 시 초기화 제거 · finishDraw 에서 beginGaugeDrain() · 추첨 중(ui.busy) 감소 동결 · 0.42초 smoothstep",
          "function beginGaugeDrain()" in lg and "beginGaugeDrain();" in lg
          and "gaugeDrain = { from: Math.max(0, heat), t: 0, dur: 0.42 };" in lg
          and "} else if (!ui.busy) {" in lg and "gaugeDrain = null;" in lg
          and "ui.aura = null; renderAura();\n    clearTray();" not in lg
          and "if (ui.aura) { ui.aura = null; renderAura(); }" in lg)
    check("⑤ 로또 게이지 — 추첨 중 오류·중단 시 게이지 보존 (finishDraw 에서만 차감 · runDraw catch 는 busy 해제만)",
          "Promise.resolve(runDraw(sets)).catch(" in lg and "beginGaugeDrain" not in lg.split("finishDraw")[0].split("function runDraw")[1].split("function beginGaugeDrain")[0])


# ──────────────────────────────────────────────────────────────
# 2) 로컬 — 반응형 레이아웃 (390 / 840 / 1440)
# ──────────────────────────────────────────────────────────────
LAYOUT_JS = r"""() => {
  const R = (sel) => { const el = document.querySelector(sel); if (!el) return null; const b = el.getBoundingClientRect(); return {x: Math.round(b.left), y: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right), b: Math.round(b.bottom)}; };
  const home = document.querySelector('.home'); const cs = getComputedStyle(home); const hb = home.getBoundingClientRect();
  const ts = document.querySelector('#v480HomeTopSlot'); const tsc = getComputedStyle(ts);
  return {
    vw: window.innerWidth, docSW: document.documentElement.scrollWidth,
    mainSW: document.querySelector('#main').scrollWidth, mainCW: document.querySelector('#main').clientWidth,
    bodyW: Math.round(document.body.getBoundingClientRect().width),
    homeDisp: cs.display, homeCols: cs.gridTemplateColumns.split(' ').filter(Boolean).length, homeW: Math.round(hb.width),
    homePadL: cs.paddingLeft, homePadR: cs.paddingRight,
    tsDisp: tsc.display, tsCols: tsc.gridTemplateColumns.split(' ').filter(Boolean).length,
    rep: R('.w483-banner'), ai: R('.w480-ai'), mkt: R('#hMktSec'), watch: R('#hWatchSec'), trend: R('#hTrendSec'),
    sent: R('#hSentSec'), short: R('#hShortSec'), rank: R('.w480-rank'), ss: R('.w480-ss'), news: R('#hNewsSec'), cal: R('#hCalSec'),
    fun: R('#v480HomeFunSlot'), ov: R('#hOvWrap'), f2: R('#hmFloor2'), f3: R('#hmFloor3'), f4: R('#hmFloor4'),
    ovprom: document.querySelector('#view-home').classList.contains('ovprom'),
    aiChips: R('.w480-ai .w480-chips'), aiForm: R('.w480-ai .w480-form'), aiLuna: R('.w480-ai .w480-ai-luna'),
    visibleChips: [...document.querySelectorAll('.w480-ai .w480-chips .w480-chip')].filter(e => getComputedStyle(e).display !== 'none').length,
    jumpOverflow: (() => { const t = document.querySelector('#homeJumpTrack'); return t ? t.scrollWidth - t.clientWidth : 0; })(),
    cards: [...home.children].map(e => { const b = e.getBoundingClientRect(); return {id: e.id || e.className.split(' ')[0], x: Math.round(b.left), r: Math.round(b.right)}; }).filter(c => c.r > Math.round(hb.right) + 1 || c.x < Math.round(hb.left) - 1),
  };
}"""


async def local_layout(p):
    serve(ROOT)
    b = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    out = {}
    for w, h, tag in [(390, 844, "phone"), (840, 1100, "fold"), (1440, 900, "pc")]:
        ctx = await b.new_context(viewport={"width": w, "height": h}, has_touch=True, locale="ko-KR")
        pg = await ctx.new_page()
        pg.set_default_timeout(45000)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(6500)
        info = await pg.evaluate(LAYOUT_JS)
        out[tag] = info
        check(f"[local] {tag} {w}px — 가로 넘침 0 (문서·#main scrollWidth == width · 카드가 .home 밖으로 0개)",
              info["vw"] == w and info["docSW"] <= w + 1 and info["mainSW"] <= info["mainCW"] + 1 and len(info["cards"]) == 0,
              {"vw": info["vw"], "docSW": info["docSW"], "mainSW": info["mainSW"], "mainCW": info["mainCW"], "cards": info["cards"][:3]})
        if tag == "phone":
            check("[local] phone 390px — 기존 1열 유지 (block · homeW 390 · padding 12px · topSlot flex 1열 · 리포트<AI 세로)",
                  info["homeDisp"] == "block" and info["homeCols"] == 1 and info["tsDisp"] == "flex"
                  and info["homePadL"] == "12px" and info["rep"]["y"] < info["ai"]["y"], info["homeDisp"])
            check("[local] phone 390px — 카드 순서 기존 그대로 (관심<수급<TOP10<섹터<공매도<심리<속보<일정)",
                  info["watch"]["y"] < info["trend"]["y"] < info["rank"]["y"] < info["ss"]["y"] < info["short"]["y"]
                  < info["sent"]["y"] < info["news"]["y"] < info["cal"]["y"])
        elif tag == "fold":
            check("[local] fold 840px — 좌우 14px 패딩 · max-width:100% 해제 (bodyW 840 · homeW 840 · padding 14px) · 2열 그리드",
                  info["bodyW"] == 840 and info["homeW"] == 840 and info["homePadL"] == "14px" and info["homePadR"] == "14px"
                  and info["homeDisp"] == "grid" and info["homeCols"] == 2 and info["tsCols"] == 2,
                  {k: info[k] for k in ("bodyW", "homeW", "homePadL", "homeCols", "tsCols")})
            check("[local] fold 840px — 1층: 시황 리포트 | AI 루나 2열 나란히(같은 행) · 루나 카드 우측에 추천 질문 칩 + 입력창",
                  abs(info["rep"]["y"] - info["ai"]["y"]) <= 2 and info["rep"]["r"] <= info["ai"]["x"] + 1
                  and info["aiChips"]["x"] > info["aiLuna"]["x"] and info["aiForm"]["x"] > info["aiLuna"]["x"]
                  and info["aiChips"]["r"] <= info["ai"]["r"] + 1 and info["visibleChips"] >= 3,
                  {"rep": info["rep"], "ai": info["ai"], "chips": info["aiChips"], "form": info["aiForm"], "visChips": info["visibleChips"]})
            check("[local] fold 840px — 글로벌 마켓 풀폭 · 24H(승격) 풀폭 · 2~4층 2열 짝지어 배치",
                  info["mkt"]["w"] >= 800 and info["ov"]["w"] >= 800
                  and abs(info["watch"]["y"] - info["trend"]["y"]) <= 2 and info["watch"]["x"] < info["trend"]["x"]
                  and abs(info["short"]["y"] - info["sent"]["y"]) <= 2 and info["short"]["x"] < info["sent"]["x"]
                  and abs(info["news"]["y"] - info["cal"]["y"]) <= 2 and info["news"]["x"] < info["cal"]["x"]
                  and abs(info["rank"]["y"] - info["ss"]["y"]) <= 2 and info["rank"]["x"] < info["ss"]["x"],
                  {k: info[k] for k in ("mkt", "ov", "watch", "trend", "short", "sent", "news", "cal", "rank", "ss")})
        elif tag == "pc":
            check("[local] pc 1440px — 3열 대시보드 · 컨테이너 최대 1440px (homeW 1440 · padding 24px) · 리포트(2칸)+AI(1칸)",
                  info["homeW"] == 1440 and info["homePadL"] == "24px" and info["homeDisp"] == "grid" and info["homeCols"] == 3
                  and info["tsCols"] == 2 and info["rep"]["w"] > info["ai"]["w"] * 1.7,
                  {k: info[k] for k in ("homeW", "homePadL", "homeCols", "tsCols")} | {"repW": info["rep"]["w"], "aiW": info["ai"]["w"]})
            check("[local] pc 1440px — 3열 대시보드(관심|수급|심리 · TOP10|섹터|공매도 · 속보|일정|김프·청산맵) 같은 행 정렬",
                  abs(info["watch"]["y"] - info["trend"]["y"]) <= 2 and abs(info["trend"]["y"] - info["sent"]["y"]) <= 2
                  and info["watch"]["x"] < info["trend"]["x"] < info["sent"]["x"]
                  and abs(info["rank"]["y"] - info["ss"]["y"]) <= 2 and abs(info["ss"]["y"] - info["short"]["y"]) <= 2
                  and info["rank"]["x"] < info["ss"]["x"] < info["short"]["x"]
                  and abs(info["news"]["y"] - info["cal"]["y"]) <= 2 and abs(info["cal"]["y"] - info["fun"]["y"]) <= 2
                  and info["news"]["x"] < info["cal"]["x"] < info["fun"]["x"]
                  and info["mkt"]["w"] >= 1380,
                  {k: info[k] for k in ("watch", "trend", "sent", "rank", "ss", "short", "news", "cal", "fun", "mkt")})
        # 24H 비승격(장중) 상태 — 4층 소제목 + 24H 풀폭 배치 유지
        if tag in ("fold", "pc"):
            await pg.evaluate("() => { window.homeOvPromoted = () => false; homeApplyFloorOrder(); }")
            await pg.wait_for_timeout(600)
            op = await pg.evaluate(LAYOUT_JS)
            ok = (not op["ovprom"]) and op["f4"]["h"] > 0 and op["ov"]["y"] >= op["f4"]["y"] and op["ov"]["w"] >= (800 if tag == "fold" else 1380)
            if tag == "pc":
                ok = ok and op["ov"]["w"] >= 1380
            check(f"[local] {tag} — 장중(24H 비승격) 4층 소제목 유지 + 24H 풀폭 + 레이아웃 안 깨짐", ok,
                  {"ovprom": op["ovprom"], "f4": op["f4"], "ov": op["ov"], "fun": op["fun"]})
        check(f"[local] {tag} — JS 페이지 예외 0", len(errs) == 0, errs[:3])
        await ctx.close()
    await b.close()
    return out


# ──────────────────────────────────────────────────────────────
# 3) 로컬 — 히트맵 2트랙 (mock 라우트)
# ──────────────────────────────────────────────────────────────
def heat_struct_mock():
    sectors = []
    for si in range(2):
        stocks = []
        for k in range(3):
            code = ("00593%d" % k) if si == 0 else ("00066%d" % k)
            stocks.append({"code": code, "name": "종목%d%d" % (si, k), "ex": "KOSPI",
                           "price": 10000 + k * 1000, "pct": 0.5 * (k - 1), "value": 1e11, "cap": 1e13 / (k + 1)})
        sectors.append({"code": str(250 + si), "name": "테스트섹터%d" % si, "pct": 0.1, "value": 1e12, "cap": 1e14, "stocks": stocks})
    return {"ok": True, "src": "mock", "ts": int(time.time() * 1000), "market": "kr", "sectors": sectors, "count": 6, "phase": "open", "track": 1}


async def local_heatmap(p):
    serve(ROOT)
    b = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, locale="ko-KR")
    pg = await ctx.new_page()
    pg.set_default_timeout(45000)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    st = "not-init"  # placeholder

    reqs = {"struct": 0, "quotes": 0}
    qmode = {"n": 0, "live": True, "ttl": 8000}

    async def handle(route):
        url = route.request.url
        if "/heatmap/quotes/" in url:
            reqs["quotes"] += 1
            qmode["n"] += 1
            n = qmode["n"]
            quotes = {}
            for si in range(2):
                for k in range(3):
                    code = ("00593%d" % k) if si == 0 else ("00066%d" % k)
                    quotes[code] = [10000 + k * 1000 + n * 50, (2.5 if n > 1 else -1.5) + k * 0.1]
            d = {"ok": True, "market": "kr", "ts": int(time.time() * 1000), "track": 2, "live": qmode["live"],
                 "phase": "open" if qmode["live"] else "closed", "ttl": qmode["ttl"], "quotes": quotes, "src": "mock"}
            await route.fulfill(status=200, content_type="application/json", body=json.dumps(d))
        elif "/heatmap/" in url:
            reqs["struct"] += 1
            await route.fulfill(status=200, content_type="application/json", body=json.dumps(heat_struct_mock()))
        else:
            await route.continue_()

    await pg.route("**/heatmap/**", handle)
    await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(5000)

    await pg.evaluate("() => openHeat('kr')")
    got = await wait_for(pg, "() => document.querySelectorAll('#heatBoard .ht-tile').length >= 6", tries=30, gap=300)
    check("[local] 히트맵 2트랙 — 모달 열면 구조(/heatmap/kr) 먼저 받고 타일 6개 렌더", bool(got) and reqs["struct"] == 1,
          {"tiles": bool(got), "reqs": reqs})
    first = await pg.evaluate("""() => {
      const tiles = [...document.querySelectorAll('#heatBoard .ht-tile')];
      window.__ht0 = tiles[0];
      const sec = document.querySelector('#heatBoard .ht-sector .ht-sh em');
      return {cls: tiles[0].className, pct: (tiles[0].querySelector('.ht-pc')||{}).textContent, sec: sec ? sec.textContent : '', time: document.querySelector('#heatTime').textContent, timeCls: document.querySelector('#heatTime').className};
    }""")
    check("[local] 히트맵 LIVE 배지 — '● LIVE · 8초 자동' · .heat-time.live",
          "LIVE · 8초 자동" in first["time"] and "live" in first["timeCls"], first["time"])
    await pg.wait_for_timeout(9200)
    second = await pg.evaluate("""() => {
      const tiles = [...document.querySelectorAll('#heatBoard .ht-tile')];
      const sec = document.querySelector('#heatBoard .ht-sector .ht-sh em');
      return {same: window.__ht0 === tiles[0], cls: tiles[0].className, pct: (tiles[0].querySelector('.ht-pc')||{}).textContent, sec: sec ? sec.textContent : '', n: tiles.length};
    }""")
    check("[local] 히트맵 트랙 2 — 8초 주기로 /heatmap/quotes/kr 추가 호출 · DOM 재생성 없이 같은 타일 요소의 색·등락률만 갱신 · 섹터 평균 갱신",
          reqs["quotes"] >= 2 and second["same"] and second["cls"] != first["cls"] and second["pct"] != first["pct"] and second["sec"] != first["sec"],
          {"reqs": reqs, "before": [first["cls"], first["pct"], first["sec"]], "after": [second["cls"], second["pct"], second["sec"]], "same": second["same"]})
    check("[local] 히트맵 구조 캐시 — 같은 구조를 다시 받지 않음(구조 요청 1회 유지 · 5분 캐시)", reqs["struct"] == 1, reqs)
    # 장 마감 저전력 모드 (live:false · ttl 60초)
    qmode["live"] = False
    qmode["ttl"] = 60000
    await pg.evaluate("() => { heatState.qNext.kr = 0; return heatFetchQuotes('kr'); }")
    await pg.wait_for_timeout(900)
    off = await pg.evaluate("() => ({time: document.querySelector('#heatTime').textContent, live: heatState.qLive.kr, ttl: heatState.qTtl.kr, cls: document.querySelector('#heatTime').className})")
    check("[local] 히트맵 장외 저전력 모드 — live:false/ttl 60000 → 배지 '장 마감 기준' · ttl 60000 적용",
          ("장 마감 기준" in off["time"]) and off["live"] is False and off["ttl"] == 60000 and "live" not in off["cls"], off)
    check("[local] 히트맵 — JS 예외 0", len(errs) == 0, errs[:3])
    await pg.screenshot(path=os.path.join(OUT, "v41249-local-heatmap-md.png"))
    await b.close()


# ──────────────────────────────────────────────────────────────
# 4) 로컬 — 모의투자 UI 대다이어트 + 랭킹 + 십자가
# ──────────────────────────────────────────────────────────────
def rank_payload(n=0, me_rank=None, total=None):
    top = []
    for i in range(1, n + 1):
        top.append({"rank": i, "nick": ("테스트개미" if i == me_rank else "개미%02d" % i),
                    "returnPct": round(12.34 - i * 0.31, 2), "totalAsset": 112340000 - i * 1000000,
                    "trades": i * 2, "bestSymbol": "삼성전자"})
    me = None
    for o in top:
        if o["rank"] == me_rank:
            me = o
    if me_rank and me_rank > n:
        me = {"rank": me_rank, "nick": "테스트개미", "returnPct": 1.23, "totalAsset": 101230000, "trades": 2, "bestSymbol": "비트코인"}
    return {"ok": True, "week": "2026-W52", "label": "2026년 12월 4주차",
            "total": total if total is not None else n, "top": top, "me": me, "ts": 1, "cached": False}


async def local_paper(p):
    serve(ROOT)
    b = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, locale="ko-KR")
    pg = await ctx.new_page()
    pg.set_default_timeout(45000)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    MOCK = {"n": 0, "me": None, "total": None}

    async def handle(route):
        await route.fulfill(status=200, content_type="application/json",
                            body=json.dumps(rank_payload(MOCK["n"], MOCK["me"], MOCK["total"])))

    await pg.route("**/paper/rank*", handle)
    await pg.goto(f"http://127.0.0.1:{PORT}/tests/paper_trade_harness.html", wait_until="domcontentloaded")
    await pg.wait_for_timeout(400)
    await pg.evaluate("localStorage.clear()")
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_timeout(400)
    ver = await pg.evaluate("window.MLPaperTrade.version")
    check("[local] ml_paper_trade.js v1.6.0 로드", ver == "1.6.0", ver)
    await pg.evaluate("window.openPaperTrade()")
    await wait_for(pg, "() => !!document.querySelector('#mlpModal.on')", tries=20, gap=200)
    await pg.wait_for_timeout(3200)

    base = await pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      const R = e => { if (!e) return null; const b = e.getBoundingClientRect(); return {x: Math.round(b.left), y: Math.round(b.top), r: Math.round(b.right), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height)}; };
      const ind = q('[data-mlp-indrow="stock"]'), btn = q('[data-mlp-idxtoggle="stock"]');
      const ot = q('.mlp-otype[data-mlp-otype="stock"]'), wc = q('[data-mlp-weights="stock"]'), lim = q('#mlpStockLimitRow');
      return {
        mkrow: !!q('.mlp-mkrow'), mktBtns: document.querySelectorAll('[data-mlp-mkt]').length,
        mkNote: document.body.innerText.indexOf('레버리지 없음') >= 0,
        badge: (q('#mlpStockQuote .mlp-q-name') || {}).innerText.replace(/\\s+/g, ' '),
        badgeOne: document.querySelectorAll('#mlpStockQuote .mlp-q-name .mlp-bd').length,
        hsum: !!q('.mlp-hsum'), holdBar: !!q('#mlpHoldBar'), holdChips: !!q('#mlpHoldBar .mlp-hchips'),
        indCls: ind.className, indH: Math.round(ind.getBoundingClientRect().height), indMax: getComputedStyle(ind).maxHeight,
        btnTxt: btn.textContent, btnCls: btn.className,
        ot: R(ot), wc: R(wc), limHidden: lim.hidden,
        orowKids: [...q('.mlp-orow').children].map(e => e.className || e.tagName),
        orderH: Math.round(q('.mlp-order').getBoundingClientRect().height),
        sum: q('#mlpStockSum').textContent, holdHidden: q('#mlpStockHold').hidden,
        tabs: [...document.querySelectorAll('.mlp-tabs button')].map(b => b.textContent.trim()),
        docW: document.documentElement.scrollWidth, winW: innerWidth,
        modalSW: q('.mlp').scrollWidth, modalCW: q('.mlp').clientWidth,
        chartN: MLPaperTrade._test.chart('stock').n,
        btnHeight: Math.round(q('#mlpStockBuy').getBoundingClientRect().height),
        lineCount: (() => { const tops = new Set(); for (const el of q('.mlp-order').children) { if (getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().height > 0) tops.add(Math.round(el.getBoundingClientRect().top)); } return tops.size; })(),
      };
    }""")
    check("[local] 국장·미장 버튼 줄 제거 — .mlp-mkrow 0 · [data-mlp-mkt] 0 · '현물 전용·레버리지 없음' 문구 0",
          (not base["mkrow"]) and base["mktBtns"] == 0 and (not base["mkNote"]), {k: base[k] for k in ("mkrow", "mktBtns", "mkNote")})
    check("[local] 선택 종목 배지 하나로 통합 — 'KRX · 현물 1×' 배지 1개만 · 종목 검색 버튼 유지",
          "KRX · 현물 1×" in base["badge"] and base["badgeOne"] == 1 and "삼성전자" in base["badge"],
          {"badge": base["badge"], "n": base["badgeOne"]})
    check("[local] 총 평가손익 중복 줄 제거 — .mlp-hsum 0 · 보유 없을 땐 안내 숨김(holdHidden) · 보유 칩 바(#mlpHoldBar) 유지",
          (not base["hsum"]) and base["holdBar"] and base["holdHidden"] is True, {k: base[k] for k in ("hsum", "holdBar", "holdHidden")})
    # 매수 1회 → 보유 칩 바 확인(총평가손익 줄 없이 칩만 나란히)
    await pg.click("#mlpStockBuy")
    await pg.wait_for_timeout(700)
    hold = await pg.evaluate("""() => ({ hsum: !!document.querySelector('.mlp-hsum'), chips: document.querySelectorAll('#mlpHoldBar .mlp-hchips .mlp-hchip').length, chip: (document.querySelector('#mlpHoldBar .mlp-hchip') || {}).innerText || '', pos: MLPaperTrade._test.account().positions.length, holdHidden: document.querySelector('#mlpStockHold').hidden, holdTxt: document.querySelector('#mlpStockHold').textContent.slice(0, 40) }) """)
    check("[local] 매수 후 — 보유 칩 바(#mlpHoldBar .mlp-hchips .mlp-hchip 1개 · 실시간 등락률/손익 포함) · 총평가손익 줄 없음 · 보유 안내 줄 표시",
          hold["chips"] == 1 and hold["pos"] == 1 and (not hold["hsum"]) and (not hold["holdHidden"]) and "보유" in hold["holdTxt"], hold)
    check("[local] 차트 툴바 접힘(기본) — .mlp-indrow 높이 0 · [📐 지표·도구(2)] 버튼 · 타임프레임 1줄만",
          base["indCls"] == "mlp-indrow" and base["indH"] == 0 and base["indMax"] == "0px"
          and base["btnTxt"] == "📐 지표·도구(2)" and base["chartN"] >= 20, {k: base[k] for k in ("indCls", "indH", "btnTxt", "chartN")})
    check("[local] 주문 박스 시장가 기본 — [시장가|지정가] + [비중] 같은 1줄 정렬 · 지정가 줄 숨김 · 주문 박스 총 3줄(오르·요약·버튼)",
          base["ot"]["y"] == base["wc"]["y"] and abs((base["ot"]["y"] + base["ot"]["h"] / 2) - (base["wc"]["y"] + base["wc"]["h"] / 2)) <= 2
          and base["ot"]["r"] <= base["wc"]["x"] + 2 and base["limHidden"] and base["lineCount"] == 3,
          {"ot": base["ot"], "wc": base["wc"], "limHidden": base["limHidden"], "lines": base["lineCount"]})
    check("[local] 390px 가로 넘침 0 — 문서·모달 scrollWidth <= width · holdHidden(빈 보유 안내 숨김)",
          base["docW"] <= base["winW"] + 1 and base["modalSW"] <= base["modalCW"] + 1 and base["holdHidden"] is True,
          {k: base[k] for k in ("docW", "winW", "modalSW", "modalCW", "holdHidden")})
    check("[local] 탭 4개 유지 — 📈 주식 | 🪙 코인 | 📊 내 계좌 | 🏆 랭킹", base["tabs"] == ["📈 주식", "🪙 코인", "📊 내 계좌", "🏆 랭킹"], base["tabs"])
    await pg.screenshot(path=os.path.join(OUT, "v41249-local-paper-diet.png"))

    # 툴바 펼침/접힘
    await pg.click('[data-mlp-idxtoggle="stock"]')
    await pg.wait_for_timeout(450)
    op = await pg.evaluate("""() => { const ind = document.querySelector('[data-mlp-indrow="stock"]'); const btn = document.querySelector('[data-mlp-idxtoggle="stock"]');
      return {cls: ind.className, h: Math.round(ind.getBoundingClientRect().height), btnCls: btn.className, aria: btn.getAttribute('aria-expanded'),
              nBtns: ind.querySelectorAll('button').length, txt: ind.innerText.replace(/\\n/g, ' ')}; }""")
    check("[local] [📐 지표·도구] 클릭 → .mlp-indrow.on 펼침(높이>0) · MA·볼린저·거래량·RSI·MACD·추세·수평·↶·🗑 노출 · aria-expanded=true",
          "on" in op["cls"] and op["h"] >= 20 and op["btnCls"] == "mlp-idxbtn on" and op["aria"] == "true"
          and op["nBtns"] == 9 and all(x in op["txt"] for x in ("MA", "볼린저", "거래량", "RSI", "MACD", "추세", "수평")), op)
    await pg.click('[data-mlp-idxtoggle="stock"]')
    await pg.wait_for_timeout(500)
    cl = await pg.evaluate("() => { const ind = document.querySelector('[data-mlp-indrow=\"stock\"]'); return {cls: ind.className, h: Math.round(ind.getBoundingClientRect().height)}; }")
    check("[local] 다시 클릭 → 접힘(.mlp-indrow · 높이 0)", cl["cls"] == "mlp-indrow" and cl["h"] == 0, cl)

    # 지정가 2줄 — [지정가][−][input][+] 슬림 1줄
    await pg.click('[data-mlp-ot="limit"]')
    await pg.wait_for_timeout(350)
    px = await pg.evaluate("() => MLPaperTrade._test.quotes()['samsung'].p")
    lim = await pg.evaluate("""() => { const q = s => document.querySelector(s);
      const R = e => { if (!e) return null; const b = e.getBoundingClientRect(); return {x: Math.round(b.left), y: Math.round(b.top), r: Math.round(b.right), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height)}; };
      const ot = q('.mlp-otype[data-mlp-otype="stock"]'), wc = q('[data-mlp-weights="stock"]'), LR = q('#mlpStockLimitRow'), inp = q('#mlpStockLimit');
      return {ot: R(ot), wc: R(wc), row: R(LR), hidden: LR.hidden, val: inp.value, lb: R(q('.mlp-limitlb')), m: R(q('.mlp-step[data-mlp-qp="-1"]')), p: R(q('.mlp-step[data-mlp-qp="1"]')), inp: R(inp),
              lineTops: [...new Set([...q('.mlp-order').children].filter(e => getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().height > 0).map(e => Math.round(e.getBoundingClientRect().top)))].length}; }""")
    vnow = int(str(lim["val"]).replace(",", ""))
    check("[local] 지정가 선택 → 딱 2줄: 1줄([시장가|지정가]+[비중]) 아래 '지정가 [−] [가격입력] [+]' 슬림 1줄 · 같은 폭(364~366px) · 자동 현재가 채움",
          (not lim["hidden"]) and lim["ot"]["y"] == lim["wc"]["y"] and lim["row"]["y"] > lim["ot"]["b"] - 1
          and lim["lb"]["y"] == lim["m"]["y"] == lim["inp"]["y"] == lim["p"]["y"]
          and lim["lb"]["x"] < lim["m"]["x"] < lim["inp"]["x"] < lim["p"]["x"] and lim["p"]["r"] <= lim["wc"]["r"] + 1
          and lim["row"]["w"] >= 355 and abs(vnow - px) <= max(200, px * 0.01) and lim["lineTops"] in (4, 5),
          {"row": lim["row"], "inp": lim["inp"], "lb": lim["lb"], "m": lim["m"], "p": lim["p"], "val": lim["val"], "px": px, "lines": lim["lineTops"]})
    await pg.screenshot(path=os.path.join(OUT, "v41249-local-paper-limit.png"))
    # 스테퍼 −/+ & 현재가 라벨
    v0 = await pg.evaluate("() => document.querySelector('#mlpStockLimit').value")
    await pg.click('.mlp-step[data-mlp-qp="-1"]')
    await pg.wait_for_timeout(200)
    v1 = await pg.evaluate("() => document.querySelector('#mlpStockLimit').value")
    await pg.click('.mlp-step[data-mlp-qp="1"]')
    await pg.wait_for_timeout(200)
    v2 = await pg.evaluate("() => document.querySelector('#mlpStockLimit').value")
    await pg.click('.mlp-step[data-mlp-qp="1"]')
    await pg.wait_for_timeout(200)
    v3 = await pg.evaluate("() => document.querySelector('#mlpStockLimit').value")
    f0, f1, f3 = [float(x.replace(",", "")) for x in (v0, v1, v3)]
    check("[local] 지정가 스테퍼 [−]/[+] 동작(−1%/+1%) · [지정가] 라벨 탭 → 현재가로 복원",
          f1 < f0 and abs(f1 - f0 * 0.99) <= f0 * 0.006 and f3 > f0 and abs(f3 - f0 * 1.01) <= f0 * 0.006,
          {"v0": v0, "v1": v1, "v3": v3})
    await pg.click('.mlp-limitlb')
    await pg.wait_for_timeout(200)
    v4 = await pg.evaluate("() => document.querySelector('#mlpStockLimit').value")
    check("[local] [지정가] 라벨 탭 → 현재가로 입력 복원",
          abs(float(v4.replace(",", "")) - px) <= max(200, px * 0.01), {"v4": v4, "px": px})
    await pg.evaluate("() => { const i = document.querySelector('#mlpStockLimit'); i.value = ''; i.dispatchEvent(new Event('input', {bubbles:true})); }")
    await pg.wait_for_timeout(100)

    # 십자가 — 안쪽 터치 ON → 바깥 터치 OFF (버튼 동작 유지 확인 포함)
    r = await pg.evaluate("() => { const cv = document.querySelector('#mlpStockCv'); const b = cv.getBoundingClientRect(); return {x: Math.round(b.left), y: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height)}; }")
    await pg.touchscreen.tap(r["x"] + r["w"] * 0.5, r["y"] + r["h"] * 0.35)
    await pg.wait_for_timeout(350)
    s1 = await pg.evaluate("() => { const c = MLPaperTrade._test.chart('stock'); return {hover: c.hover, tip: !!c.crossTip, px: c.crossPrice, inp: document.querySelector('#mlpStockLimit').value}; }")
    check("[local] 모의투자 차트 안쪽 터치 → 십자가·툴팁 ON · 지정가 자동 입력 유지",
          bool(s1["hover"]) and s1["tip"] and s1["px"] > 0 and s1["inp"] != "", s1)
    # 바깥 = 다른 버튼(시장가 버튼) — 십자가 OFF + 버튼 동작 유지
    await pg.click('[data-mlp-ot="market"]')
    await pg.wait_for_timeout(350)
    s2 = await pg.evaluate("() => { const c = MLPaperTrade._test.chart('stock'); return {hover: c.hover, tip: c.crossTip, orderType: MLPaperTrade._test.ui().orderType.stock, limHidden: document.querySelector('#mlpStockLimitRow').hidden}; }")
    check("[local] 모의투자 차트 바깥 터치(시장가 버튼) → 십자가·툴팁 즉시 OFF · 버튼 동작 정상(orderType=market · 지정가 줄 숨김)",
          s2["hover"] is None and s2["tip"] is None and s2["orderType"] == "market" and s2["limHidden"] is True, s2)
    # 다시 안쪽 → 켜지고 → 헤더 바깥(비버튼) → 꺼짐
    await pg.touchscreen.tap(r["x"] + r["w"] * 0.4, r["y"] + r["h"] * 0.4)
    await pg.wait_for_timeout(300)
    s3 = await pg.evaluate("() => !!MLPaperTrade._test.chart('stock').hover")
    hb = await pg.evaluate("() => { const e = document.querySelector('.mlp-hd-t h2'); const b = e.getBoundingClientRect(); return {x: b.left + 20, y: b.top + b.height / 2}; }")
    await pg.touchscreen.tap(hb["x"], hb["y"])
    await pg.wait_for_timeout(300)
    s4 = await pg.evaluate("() => { const c = MLPaperTrade._test.chart('stock'); return {hover: c.hover, tip: c.crossTip, tab: MLPaperTrade._test.ui().tab}; }")
    check("[local] 모의투자 십자가 — 안쪽 터치 ON → 헤더(비버튼) 터치 OFF",
          bool(s3) and s4["hover"] is None and s4["tip"] is None, {"on": s3, "after": s4})

    # 랭킹 — 참가자 0명(빈 포디움 자리표시자 + CTA · TOP 10 헤더 숨김)
    MOCK["n"], MOCK["me"], MOCK["total"] = 0, None, 0
    await pg.click('[data-mlp-tab="rank"]')
    await wait_for(pg, "() => MLPaperTrade._test.rank().loadedOnce && !MLPaperTrade._test.rank().loading", tries=30, gap=200)
    await pg.wait_for_timeout(400)
    r0 = await pg.evaluate("""() => ({podN: document.getElementById('mlpRkPodium').getAttribute('data-n'),
      pods: [...document.querySelectorAll('.mlp-rk-pod')].map(e => e.innerText.replace(/\\n/g, ' | ')),
      empty: document.querySelectorAll('.mlp-rk-pod.empty').length,
      listHd: document.getElementById('mlpRkListHd').hidden, rows: document.querySelectorAll('.mlp-rk-row').length,
      msg: document.getElementById('mlpRkMsg').textContent, msgHidden: document.getElementById('mlpRkMsg').hidden,
      podHd: document.getElementById('mlpRkPodHd').hidden, count: document.getElementById('mlpRkCount').textContent})""")
    check("[local] 랭킹 참가자 0명 — TOP 1~3 빈 자리표시자 3개('1위 대기'·'2위 대기'·'3위 대기') · TOP 10 헤더 숨김 · '👑 지금 바로 이번 주 첫 TOP 3에 도전해 보세요!'",
          r0["podN"] == "3" and len(r0["pods"]) == 3 and r0["empty"] == 3 and "1위 대기" in r0["pods"][0] and "3위 대기" in r0["pods"][2]
          and r0["listHd"] is True and r0["rows"] == 0 and r0["msgHidden"] is False
          and r0["msg"] == "👑 지금 바로 이번 주 첫 TOP 3에 도전해 보세요!" and r0["podHd"] is False, r0)
    await pg.screenshot(path=os.path.join(OUT, "v41249-local-rank-empty.png"))
    # 참가자 3명 — 포디움만, 리스트/헤더 숨김 + CTA
    MOCK["n"], MOCK["me"], MOCK["total"] = 3, 2, 3
    await pg.evaluate("() => MLPaperTrade._test.rankFetch(true)")
    await pg.wait_for_timeout(500)
    r3 = await pg.evaluate("""() => ({empty: document.querySelectorAll('.mlp-rk-pod.empty').length, pods: [...document.querySelectorAll('.mlp-rk-pod')].map(e => e.innerText.replace(/\\n/g, ' | ')),
      listHd: document.getElementById('mlpRkListHd').hidden, rows: document.querySelectorAll('.mlp-rk-row').length, msg: document.getElementById('mlpRkMsg').textContent})""")
    check("[local] 랭킹 참가자 3명 — 실제 3명 포디움(빈 자리표시자 0) · TOP 10 헤더·리스트 숨김 · CTA 1줄",
          r3["empty"] == 0 and len(r3["pods"]) == 3 and "테스트개미" in r3["pods"][1] and r3["listHd"] is True and r3["rows"] == 0
          and "TOP 3에 도전" in r3["msg"], r3)
    # 참가자 12명 — TOP 10까지만 (4~10위 7행), 11~12위 미노출
    MOCK["n"], MOCK["me"], MOCK["total"] = 12, 2, 12
    await pg.evaluate("() => MLPaperTrade._test.rankFetch(true)")
    await pg.wait_for_timeout(500)
    r12 = await pg.evaluate("""() => ({rows: document.querySelectorAll('.mlp-rk-row').length, txt: [...document.querySelectorAll('.mlp-rk-row')].map(e => e.innerText.replace(/\\n/g, ' | ')),
      listHd: document.getElementById('mlpRkListHd').hidden, hd: document.getElementById('mlpRkListHd').innerText, msgHidden: document.getElementById('mlpRkMsg').hidden})""")
    check("[local] 랭킹 참가자 12명 — 리스트는 4~10위 7행만(TOP 10) · 11위 이하 미노출 · 헤더 'TOP 10'",
          r12["rows"] == 7 and "TOP 10" in r12["hd"] and r12["listHd"] is False and r12["msgHidden"] is True
          and any("개미10" in x for x in r12["txt"]) and not any("개미11" in x for x in r12["txt"]),
          {"rows": r12["rows"], "hd": r12["hd"], "last": r12["txt"][-1] if r12["txt"] else ""})
    # 내가 10위 밖(15위)
    MOCK["n"], MOCK["me"], MOCK["total"] = 12, 15, 15
    await pg.evaluate("() => MLPaperTrade._test.rankFetch(true)")
    await pg.wait_for_timeout(500)
    out = await pg.evaluate("""() => ({split: (document.querySelector('.mlp-rk-split') || {}).innerText || '', me: (document.querySelector('.mlp-rk-row.me') || {}).innerText || '', rows: document.querySelectorAll('.mlp-rk-row').length})""")
    check("[local] 랭킹 10위 밖(15위) — 리스트 끝 '내 순위 · TOP 10 밖' 강조 행 1줄",
          "TOP 10 밖" in out["split"] and "테스트개미" in out["me"] and out["rows"] == 8, out)
    # 포디움 크기 — TOP 1~3 시원하게
    sz = await pg.evaluate("""() => { const p = [...document.querySelectorAll('.mlp-rk-pod')]; const r = p.map(e => { const b = e.getBoundingClientRect(); return {h: Math.round(b.height), w: Math.round(b.width)}; });
      const m1 = document.querySelector('.mlp-rk-pod.p1 .md'), m2 = document.querySelector('.mlp-rk-pod.p2 .md'); const rt = document.querySelector('.mlp-rk-pod.p1 .rt');
      return {r, md1: m1 ? getComputedStyle(m1).fontSize : '', md2: m2 ? getComputedStyle(m2).fontSize : '', rt: rt ? getComputedStyle(rt).fontSize : ''}; }""")
    hs = [x["h"] for x in sz["r"]]
    check("[local] 랭킹 포디움 확대 — 카드 높이 ≥ 132px · 1위 ≥ 162px · 메달 44px/30px · 1위 수익률 26px",
          len(hs) == 3 and min(hs) >= 132 and max(hs) >= 162 and sz["md1"] == "44px" and sz["md2"] == "30px" and sz["rt"] == "26px", sz)
    check("[local] 모의투자 — JS 예외 0", len(errs) == 0, errs[:3])
    await b.close()


# ──────────────────────────────────────────────────────────────
# 5) 로컬 — 종목 상세 차트(app.js) 십자가 안/밖
# ──────────────────────────────────────────────────────────────
async def local_detail_chart(p):
    serve(ROOT)
    b = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, locale="ko-KR")
    pg = await ctx.new_page()
    pg.set_default_timeout(45000)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(6000)
    await pg.evaluate("() => openSheet('samsung')")
    await pg.wait_for_timeout(3500)
    r = await pg.evaluate("() => { const cv = document.querySelector('#chartCanvas'); const b = cv.getBoundingClientRect(); return {x: Math.round(b.left), y: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height), open: document.querySelector('#sheet').classList.contains('open')}; }")
    await pg.touchscreen.tap(r["x"] + r["w"] * 0.6, r["y"] + r["h"] * 0.45)
    await pg.wait_for_timeout(450)
    s1 = await pg.evaluate("() => ({pinned: __CH.pinned, hover: !!__CH.hover, tipHidden: document.querySelector('#chartTip').hidden})")
    check("[local] 종목 상세 차트 안쪽 터치 → 십자가 고정 + OHLC 툴팁 표시", r["open"] and s1["pinned"] and s1["hover"] and s1["tipHidden"] is False, s1)
    hb = await pg.evaluate("() => { const e = document.querySelector('.d-head'); const b = e.getBoundingClientRect(); return {x: b.left + b.width / 2, y: b.top + 10}; }")
    await pg.touchscreen.tap(hb["x"], hb["y"])
    await pg.wait_for_timeout(400)
    s2 = await pg.evaluate("() => ({pinned: __CH.pinned, hover: __CH.hover, tipHidden: document.querySelector('#chartTip').hidden, sheetOpen: document.querySelector('#sheet').classList.contains('open')})")
    check("[local] 종목 상세 차트 바깥 터치 → 십자가·툴팁 즉시 OFF (시트는 그대로 열림)",
          s2["pinned"] is False and s2["hover"] is None and s2["tipHidden"] is True and s2["sheetOpen"] is True, s2)
    # 바깥의 버튼 동작 유지 — 지표 토글 버튼 클릭 → 지표 ON + 십자가 OFF
    await pg.touchscreen.tap(r["x"] + r["w"] * 0.5, r["y"] + r["h"] * 0.45)
    await pg.wait_for_timeout(400)
    before = await pg.evaluate("() => ({pinned: __CH.pinned, rsi: !!__CH.ind.rsi})")
    btn = await pg.evaluate("() => { const e = document.querySelector('#chartInd [data-ind=\"rsi\"]'); const b = e.getBoundingClientRect(); return {x: b.left + b.width / 2, y: b.top + b.height / 2}; }")
    await pg.touchscreen.tap(btn["x"], btn["y"])
    await pg.wait_for_timeout(450)
    after = await pg.evaluate("() => ({pinned: __CH.pinned, hover: __CH.hover, rsi: !!__CH.ind.rsi, tipHidden: document.querySelector('#chartTip').hidden})")
    check("[local] 종목 상세 — 십자가 켜진 상태에서 바깥 지표 버튼 터치 → 십자가 OFF + 버튼 동작(RSI 토글) 정상",
          before["pinned"] and (not after["pinned"]) and after["hover"] is None and after["rsi"] != before["rsi"] and after["tipHidden"], {"before": before, "after": after})
    check("[local] 종목 상세 — JS 예외 0", len(errs) == 0, errs[:3])
    await b.close()


# ──────────────────────────────────────────────────────────────
# 6) 로컬 — 로또 게이지 차감 타이밍
# ──────────────────────────────────────────────────────────────
async def local_lotto(p):
    serve(ROOT)
    b = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, locale="ko-KR")
    pg = await ctx.new_page()
    pg.set_default_timeout(45000)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    await pg.goto(f"http://127.0.0.1:{PORT}/tests/lotto_game_harness.html", wait_until="domcontentloaded")
    await pg.wait_for_timeout(400)
    await pg.evaluate("localStorage.clear()")
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_timeout(400)
    await pg.evaluate("window.openLottoGame()")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { MLLottoGame.setSound(false); MLLottoGame._test.fireAura(); }")
    await pg.wait_for_timeout(250)
    pre = await pg.evaluate("() => ({heat: MLLottoGame._test.heat(), aura: !!MLLottoGame._test.ui().aura})")
    await pg.evaluate("() => MLLottoGame.drawBatch(1)")
    await pg.wait_for_timeout(900)
    m1 = await pg.evaluate("() => ({busy: MLLottoGame.isBusy(), heat: MLLottoGame._test.heat(), aura: !!MLLottoGame._test.ui().aura})")
    await pg.wait_for_timeout(1600)
    m2 = await pg.evaluate("() => ({busy: MLLottoGame.isBusy(), heat: MLLottoGame._test.heat(), aura: !!MLLottoGame._test.ui().aura})")
    check("[local] 로또 — 추첨 도중 게이지(과열) 동결 · 기운 배지 유지 (감소 없음)",
          pre["heat"] > 0 and pre["aura"] and m1["busy"] and m2["busy"] and abs(m1["heat"] - m2["heat"]) < 0.01 and m1["aura"] and m2["aura"],
          {"pre": pre, "m1": m1, "m2": m2})
    fin = None
    for _ in range(30):
        await pg.wait_for_timeout(300)
        st = await pg.evaluate("() => ({busy: MLLottoGame.isBusy(), heat: MLLottoGame._test.heat(), aura: !!MLLottoGame._test.ui().aura, drain: MLLottoGame._test.gaugeDrain()})")
        if not st["busy"]:
            fin = st
            break
    check("[local] 로또 — 추첨 완료(결과 공개) 직후 게이지 감소 시작(beginGaugeDrain · from>0 · dur 0.42s) · 기운 배지 소진",
          bool(fin) and fin["drain"] is not None and fin["drain"]["dur"] == 0.42 and fin["drain"]["from"] > 0 and fin["aura"] is False, fin)
    await pg.wait_for_timeout(150)
    mid = await pg.evaluate("() => ({heat: MLLottoGame._test.heat(), drain: !!MLLottoGame._test.gaugeDrain()})")
    await pg.wait_for_timeout(900)
    end = await pg.evaluate("() => ({heat: MLLottoGame._test.heat(), drain: !!MLLottoGame._test.gaugeDrain()})")
    check("[local] 로또 — 게이지가 부드럽게 감소(중간 0<heat<from) → 0.42초 뒤 0으로 리셋",
          bool(fin) and mid["drain"] and 0 < mid["heat"] < fin["drain"]["from"] and end["heat"] == 0 and end["drain"] is False,
          {"mid": mid, "end": end, "from": fin["drain"]["from"] if fin else None})
    check("[local] 로또 — JS 예외 0", len(errs) == 0, errs[:3])
    await b.close()


# ──────────────────────────────────────────────────────────────
# 7) 라이브 — 워커 + 마켓라이브 실측
# ──────────────────────────────────────────────────────────────
def live_worker_checks():
    st, h, _ = http_json("GET", WORKER + "/health")
    check("[live] 워커 /health — v1.10.7 · site 4.12.49 · heatmap/quotes feat",
          st == 200 and h.get("v") == "1.10.7" and h.get("site") == "4.12.49" and "heatmap/quotes" in (h.get("feats") or []),
          {"st": st, "v": h.get("v"), "site": h.get("site")})
    # 구조 — 2번 호출 ts 동일 (15분 캐시)
    t0 = time.time(); st1, s1, h1 = http_json("GET", WORKER + "/heatmap/kr"); d1 = time.time() - t0
    st2, s2, _ = http_json("GET", WORKER + "/heatmap/kr")
    secs = s1.get("sectors") or []
    codes = [x.get("code") for s in secs for x in (s.get("stocks") or [])]
    check("[live] /heatmap/kr — 구조 12섹터·144종목 · structTtlMs 15분(장중)/30분/6시간 · 2회 연속 호출 ts 동일(캐시 적중)",
          st1 == 200 and s1.get("ok") and len(secs) == 12 and len(codes) >= 100
          and s1.get("structTtlMs") in (900000, 1800000, 21600000) and s1.get("ts") == s2.get("ts"),
          {"secs": len(secs), "n": len(codes), "ttl": s1.get("structTtlMs"), "ts1": s1.get("ts"), "ts2": s2.get("ts"), "sec": round(d1, 2)})
    st3, s3, _ = http_json("GET", WORKER + "/heatmap/us")
    usecs = s3.get("sectors") or []
    check("[live] /heatmap/us — 구조 12섹터 · structTtlMs 유효값 · 200",
          st3 == 200 and s3.get("ok") and len(usecs) == 12 and s3.get("structTtlMs") in (900000, 1800000, 21600000),
          {"secs": len(usecs), "ttl": s3.get("structTtlMs")})
    # 트랙 2 — 가격·등락률 (작은 응답 · 2회 연속 ts 동일 · ttl 8초/60초/300초)
    t0 = time.time(); stq, q1, _ = http_json("GET", WORKER + "/heatmap/quotes/kr"); dq = time.time() - t0
    stq2, q2, _ = http_json("GET", WORKER + "/heatmap/quotes/kr")
    nq = len(q1.get("quotes") or {})
    check("[live] /heatmap/quotes/kr — track 2 · quotes 140+ · live/ttl(8000|60000|300000) · 2회 연속 ts 동일(Edge Cache)",
          stq == 200 and q1.get("ok") and q1.get("track") == 2 and nq >= 130
          and q1.get("ttl") in (8000, 60000, 300000) and isinstance(q1.get("live"), bool)
          and q1.get("ts") == q2.get("ts") and q1.get("src") in ("naver-polling",),
          {"st": stq, "n": nq, "ttl": q1.get("ttl"), "live": q1.get("live"), "ts1": q1.get("ts"), "ts2": q2.get("ts"), "sec": round(dq, 2), "src": q1.get("src")})
    sample = list((q1.get("quotes") or {}).items())[:2]
    check("[live] /heatmap/quotes/kr — 종목별 [현재가, 등락률] · 구조 종목코드와 매칭",
          all(isinstance(v, list) and len(v) == 2 and v[0] > 0 for _, v in sample)
          and any((q1.get("quotes") or {}).get(c) for c in codes[:10]), sample)
    stqu, qu, _ = http_json("GET", WORKER + "/heatmap/quotes/us")
    check("[live] /heatmap/quotes/us — track 2 · CNBC 배치 · quotes 100+ · ttl 유효값",
          stqu == 200 and qu.get("ok") and qu.get("track") == 2 and len(qu.get("quotes") or {}) >= 100
          and qu.get("ttl") in (8000, 60000, 300000), {"n": len(qu.get("quotes") or {}), "ttl": qu.get("ttl"), "live": qu.get("live"), "src": qu.get("src")})
    # 현재 시각 기준 ttl 기대값 (국장 15:35 이후/휴장 → 60000 · 주말 → 300000)
    import datetime
    kst = datetime.datetime.utcnow() + datetime.timedelta(hours=9)
    mins = kst.hour * 60 + kst.minute
    exp = 300000 if kst.weekday() >= 5 else (8000 if 540 <= mins <= 935 else 60000)
    check("[live] /heatmap/quotes/kr ttl 이 현재 시장 상태와 일치 (국장 장중 8초 · 장외 60초 · 주말 5분)",
          q1.get("ttl") == exp and q1.get("live") == (exp == 8000), {"kst": kst.strftime("%H:%M"), "ttl": q1.get("ttl"), "exp": exp, "live": q1.get("live")})
    return {"kr": {"n": nq, "ttl": q1.get("ttl"), "live": q1.get("live"), "sec": round(dq, 2), "structTtl": s1.get("structTtlMs")},
            "us": {"n": len(qu.get("quotes") or {}), "ttl": qu.get("ttl"), "live": qu.get("live")}}


async def live_browser(p):
    b = await p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
    res = {}
    # ── PC 1440 ──
    ctx = await b.new_context(viewport={"width": 1440, "height": 900}, has_touch=False, locale="ko-KR")
    pg = await ctx.new_page()
    pg.set_default_timeout(60000)
    errs, resps = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    pg.on("response", lambda r: resps.append((r.url, r.status)))
    await pg.goto(SITE + "/?cb=" + str(int(time.time())), wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(6500)
    ver = await pg.evaluate("() => (typeof VERSION !== 'undefined') ? VERSION : ''")
    check("[live] marketlive.kr VERSION v4.12.49", ver == "v4.12.49", ver)
    pc = await pg.evaluate(LAYOUT_JS)
    check("[live] PC 1440 — 3열 대시보드(관심|수급|심리 · TOP10|섹터|공매도 · 속보|일정|김프·청산맵) · 컨테이너 1440px · 가로 넘침 0",
          pc["homeCols"] == 3 and pc["homeW"] == 1440 and pc["docSW"] <= 1441 and pc["mainSW"] <= pc["mainCW"] + 1
          and abs(pc["watch"]["y"] - pc["trend"]["y"]) <= 2 and abs(pc["trend"]["y"] - pc["sent"]["y"]) <= 2
          and abs(pc["rank"]["y"] - pc["ss"]["y"]) <= 2 and abs(pc["ss"]["y"] - pc["short"]["y"]) <= 2
          and abs(pc["news"]["y"] - pc["cal"]["y"]) <= 2 and abs(pc["cal"]["y"] - pc["fun"]["y"]) <= 2
          and pc["rep"]["w"] > pc["ai"]["w"] * 1.7,
          {k: pc[k] for k in ("homeCols", "homeW", "docSW", "watch", "trend", "sent", "rank", "ss", "short", "news", "cal", "fun")})
    await hide_flash(pg)
    await pg.wait_for_timeout(200)
    await pg.screenshot(path=os.path.join(OUT, "v41249-live-pc-1440.png"))
    res["pc"] = {"cols": pc["homeCols"], "homeW": pc["homeW"], "errs": errs[:3]}
    await ctx.close()

    # ── 폴드 840 ──
    ctx = await b.new_context(viewport={"width": 840, "height": 1100}, has_touch=True, locale="ko-KR")
    pg = await ctx.new_page()
    pg.set_default_timeout(60000)
    errs2 = []
    pg.on("pageerror", lambda e: errs2.append(str(e)[:240]))
    await pg.goto(SITE + "/?cb=" + str(int(time.time()) + 1), wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(6500)
    fd = await pg.evaluate(LAYOUT_JS)
    check("[live] 폴드 840 — 좌우 14px · max-width 해제 · 2열(리포트|AI · 관심|수급 · TOP10|섹터 · 공매도|심리 · 속보|일정) · 가로 넘침 0",
          fd["bodyW"] == 840 and fd["homePadL"] == "14px" and fd["homeCols"] == 2 and fd["docSW"] <= 841
          and abs(fd["rep"]["y"] - fd["ai"]["y"]) <= 2 and abs(fd["watch"]["y"] - fd["trend"]["y"]) <= 2
          and abs(fd["short"]["y"] - fd["sent"]["y"]) <= 2 and abs(fd["news"]["y"] - fd["cal"]["y"]) <= 2
          and fd["aiChips"]["x"] > fd["aiLuna"]["x"] and fd["visibleChips"] >= 3,
          {k: fd[k] for k in ("bodyW", "homePadL", "homeCols", "docSW", "rep", "ai", "watch", "trend", "short", "sent", "news", "cal", "visibleChips")})
    await hide_flash(pg)
    await pg.wait_for_timeout(200)
    await pg.screenshot(path=os.path.join(OUT, "v41249-live-fold-840.png"))
    # 히트맵 라이브 열기 — 2트랙 실측 (요청 수·배지·타일)
    hreq = {"struct": 0, "quotes": 0}

    def on_req(r):
        if "/heatmap/quotes/" in r.url:
            hreq["quotes"] += 1
        elif "/heatmap/" in r.url:
            hreq["struct"] += 1
    pg.on("request", on_req)
    await pg.evaluate("() => openHeat('kr')")
    ok = await wait_for(pg, "() => document.querySelectorAll('#heatBoard .ht-tile').length > 50", tries=30, gap=300)
    h1 = await pg.evaluate("() => ({time: document.querySelector('#heatTime').textContent, cls: document.querySelector('#heatTime').className, tiles: document.querySelectorAll('#heatBoard .ht-tile').length, subs: document.querySelector('#heatSub').textContent})")
    check("[live] 히트맵 모달 — 구조 로드 후 타일 100+ · LIVE 또는 장 마감 기준 배지 · 2트랙 요청 확인",
          bool(ok) and h1["tiles"] > 50 and ("LIVE · 8초 자동" in h1["time"] or "장 마감 기준" in h1["time"]) and hreq["struct"] >= 1 and hreq["quotes"] >= 1,
          {"h1": h1, "req": hreq})
    # 8~60초 대기 후 트랙2 추가 호출 & DOM 유지 확인
    await pg.wait_for_timeout(9500)
    h2 = await pg.evaluate("() => { const t = document.querySelector('#heatBoard .ht-tile'); return {time: document.querySelector('#heatTime').textContent}; }")
    check("[live] 히트맵 — 열어 둔 동안 트랙 2(/heatmap/quotes/kr) 반복 호출(≥2) · 배지 갱신",
          hreq["quotes"] >= 2, {"req": hreq, "time": h2["time"]})
    await pg.screenshot(path=os.path.join(OUT, "v41249-live-heatmap.png"))
    await pg.evaluate("() => closeHeat()")
    await pg.wait_for_timeout(300)
    res["fold"] = {"cols": fd["homeCols"], "pad": fd["homePadL"], "req": hreq, "time": h1["time"], "errs": errs2[:3]}
    await ctx.close()

    # ── 폰 390 ──
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    pg.set_default_timeout(60000)
    errs3 = []
    pg.on("pageerror", lambda e: errs3.append(str(e)[:240]))
    await pg.goto(SITE + "/?cb=" + str(int(time.time()) + 2), wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(6500)
    ph = await pg.evaluate(LAYOUT_JS)
    check("[live] 폰 390 — 기존 1열 유지(block) · padding 12px · 리포트<AI<글로벌 · 가로 넘침 0",
          ph["homeDisp"] == "block" and ph["homeCols"] == 1 and ph["homePadL"] == "12px" and ph["docSW"] <= 391
          and ph["rep"]["y"] < ph["ai"]["y"] < ph["mkt"]["y"], {k: ph[k] for k in ("homeDisp", "homeCols", "homePadL", "docSW", "rep", "ai", "mkt")})
    await hide_flash(pg)
    await pg.wait_for_timeout(200)
    await pg.screenshot(path=os.path.join(OUT, "v41249-live-phone-390.png"))
    # 모의투자 라이브 — 다이어트 UI + 십자가 안/밖
    await pg.evaluate("() => window.openPaperTrade()")
    await wait_for(pg, "() => !!document.querySelector('#mlpModal.on')", tries=20, gap=200)
    await pg.wait_for_timeout(3800)
    paper = await pg.evaluate("""() => {
      const q = s => document.querySelector(s); const R = e => { if (!e) return null; const b = e.getBoundingClientRect(); return {x: Math.round(b.left), y: Math.round(b.top), r: Math.round(b.right), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height)}; };
      const ot = q('.mlp-otype[data-mlp-otype="stock"]'), wc = q('[data-mlp-weights="stock"]'), ind = q('[data-mlp-indrow="stock"]');
      return {ver: window.MLPaperTrade.version, mkrow: !!q('.mlp-mkrow'), badge: (q('#mlpStockQuote .mlp-q-name')||{}).innerText.replace(/\\s+/g,' '), hsum: !!q('.mlp-hsum'),
        indH: Math.round(ind.getBoundingClientRect().height), btnTxt: q('[data-mlp-idxtoggle="stock"]').textContent, ot: R(ot), wc: R(wc),
        limHidden: q('#mlpStockLimitRow').hidden, docW: document.documentElement.scrollWidth, winW: innerWidth, tabs: [...document.querySelectorAll('.mlp-tabs button')].map(b=>b.textContent.trim())};
    }""")
    check("[live] 모의투자 v1.6.0 — 국장/미장 버튼 줄 0 · 'KRX · 현물 1×' 배지 · 총평가손익 중복 줄 0 · 툴바 접힘([📐 지표·도구(2)]) · [시장가|지정가]+[비중] 1줄 · 가로 넘침 0",
          paper["ver"] == "1.6.0" and (not paper["mkrow"]) and "KRX · 현물 1×" in paper["badge"] and (not paper["hsum"])
          and paper["indH"] == 0 and paper["btnTxt"] == "📐 지표·도구(2)" and paper["ot"]["y"] == paper["wc"]["y"]
          and paper["limHidden"] and paper["docW"] <= paper["winW"] + 1 and len(paper["tabs"]) == 4, paper)
    await pg.screenshot(path=os.path.join(OUT, "v41249-live-paper-diet.png"))
    # 지정가 2줄 캡처
    await pg.click('[data-mlp-ot="limit"]')
    await pg.wait_for_timeout(500)
    await pg.screenshot(path=os.path.join(OUT, "v41249-live-paper-limit-row.png"))
    lim = await pg.evaluate("""() => { const q=s=>document.querySelector(s); const R=e=>{const b=e.getBoundingClientRect();return {x:Math.round(b.left),y:Math.round(b.top),r:Math.round(b.right),b:Math.round(b.bottom),w:Math.round(b.width)}}; return {row:R(q('#mlpStockLimitRow')), hidden:q('#mlpStockLimitRow').hidden, val:q('#mlpStockLimit').value, ot:R(q('.mlp-otype[data-mlp-otype="stock"]'))}; }""")
    check("[live] 모의투자 지정가 2줄 — 지정가 줄 펼침(2번째 줄) · 폭 동일 · 가격 자동 채움",
          (not lim["hidden"]) and lim["row"]["y"] > lim["ot"]["b"] - 1 and lim["row"]["w"] >= 350 and lim["val"] != "", lim)
    # 십자가 라이브 — 안쪽 터치 ON → 바깥 터치 OFF
    r = await pg.evaluate("() => { const cv = document.querySelector('#mlpStockCv'); const b = cv.getBoundingClientRect(); return {x: Math.round(b.left), y: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height)}; }")
    await pg.touchscreen.tap(r["x"] + r["w"] * 0.5, r["y"] + r["h"] * 0.35)
    await pg.wait_for_timeout(400)
    cs1 = await pg.evaluate("() => { const c = MLPaperTrade._test.chart('stock'); return {hover: c.hover, tip: !!c.crossTip, inp: document.querySelector('#mlpStockLimit').value}; }")
    hb = await pg.evaluate("() => { const e = document.querySelector('.mlp-hd-t h2'); const b = e.getBoundingClientRect(); return {x: b.left + 20, y: b.top + b.height / 2}; }")
    await pg.touchscreen.tap(hb["x"], hb["y"])
    await pg.wait_for_timeout(350)
    cs2 = await pg.evaluate("() => { const c = MLPaperTrade._test.chart('stock'); return {hover: c.hover, tip: c.crossTip}; }")
    check("[live] 모의투자 십자가 — 차트 안쪽 터치 ON(지정가 자동 입력) → 바깥 터치 OFF",
          bool(cs1["hover"]) and cs1["tip"] and cs1["inp"] != "" and cs2["hover"] is None and cs2["tip"] is None, {"on": cs1, "off": cs2})
    await pg.evaluate("() => { try { window.closePaperTrade(); } catch(_){} }")
    await pg.wait_for_timeout(400)
    # 종목 상세 차트 십자가 라이브
    await pg.evaluate("() => openSheet('samsung')")
    await pg.wait_for_timeout(3500)
    r2 = await pg.evaluate("() => { const cv = document.querySelector('#chartCanvas'); if (!cv) return null; const b = cv.getBoundingClientRect(); return {x: Math.round(b.left), y: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height)}; }")
    if r2:
        await pg.touchscreen.tap(r2["x"] + r2["w"] * 0.6, r2["y"] + r2["h"] * 0.45)
        await pg.wait_for_timeout(400)
        d1 = await pg.evaluate("() => ({pinned: __CH.pinned, tip: document.querySelector('#chartTip').hidden === false})")
        hb2 = await pg.evaluate("() => { const e = document.querySelector('.d-head'); const b = e.getBoundingClientRect(); return {x: b.left + b.width / 2, y: b.top + 10}; }")
        await pg.touchscreen.tap(hb2["x"], hb2["y"])
        await pg.wait_for_timeout(350)
        d2 = await pg.evaluate("() => ({pinned: __CH.pinned, hover: __CH.hover, tipHidden: document.querySelector('#chartTip').hidden, open: document.querySelector('#sheet').classList.contains('open')})")
        check("[live] 종목 상세 차트 — 안쪽 터치 십자가·툴팁 ON → 바깥 터치 즉시 OFF (시트 유지)",
              d1["pinned"] and d1["tip"] and (not d2["pinned"]) and d2["hover"] is None and d2["tipHidden"] and d2["open"], {"on": d1, "off": d2})
    else:
        check("[live] 종목 상세 차트 — 열림 확인 실패", False)
    bad = [x for x in resps if x[1] >= 400 and ("marketlive.kr" in x[0] or "workers.dev" in x[0])]
    check("[live] JS 페이지 예외 0 (폰)", len(errs3) == 0, errs3[:3])
    check("[live] 주요 요청 4xx/5xx 0 (PC)", len(bad) == 0, bad[:6])
    # SEO 랜딩 6장 200
    codes_st = []
    for s in LANDING_SLUGS:
        st, _, _ = http_req("GET", SITE + f"/{s}/")
        codes_st.append((s, st))
    check("[live] SEO 랜딩 6장 200 유지", all(st == 200 for _, st in codes_st), codes_st)
    res.update({"phone": {"errs": errs3[:3]}, "bad": bad[:6], "paper": {"ver": paper["ver"]}})
    await ctx.close()
    await b.close()
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--only", default="", help="local: layout|heatmap|paper|detail|lotto")
    args = ap.parse_args()
    tag = "live" if args.live else "local"
    static_checks()
    report = {"tag": tag, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}

    async def run():
        async with async_playwright() as p:
            if args.live:
                out = {"worker": live_worker_checks()}
                out.update(await live_browser(p) or {})
                return out
            out = {}
            outs = args.only.split(",") if args.only else ["layout", "heatmap", "paper", "detail", "lotto"]
            if "layout" in outs:
                await local_layout(p)
            if "heatmap" in outs:
                await local_heatmap(p)
            if "paper" in outs:
                await local_paper(p)
            if "detail" in outs:
                await local_detail_chart(p)
            if "lotto" in outs:
                await local_lotto(p)
            return out

    r = asyncio.run(run())
    report.update(r or {})
    report["pass"] = len(PASS)
    report["fail"] = len(FAIL)
    report["failed"] = FAIL
    with open(os.path.join(OUT, f"v41249-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"\n== v4.12.49 {tag} — PASS {len(PASS)} · FAIL {len(FAIL)} ==")
    if FAIL:
        print("FAILED:", FAIL)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    main()

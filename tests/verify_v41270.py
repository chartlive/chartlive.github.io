#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.12.70 검수 — ⚡ 속도·데이터 다이어트 TOP6 · 🌐 24H 기준 배지(12/24종가·09시대비·24h전)
  · 🎨 네이비+골드 캡처 통일 + 2열 자동 · 미장 섹터별 강도 순위 버그 · 📋 요약 복사 + 📊 3시간 뉴스 브리핑
  · 🌙 시장 탭 24시간 독립 탭 + 동적 CTA · 🗺️ 히트맵 빈 타일 0 · v4.12.69 시각 수정 5건 · ads.txt/AdSense
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41270.py [--live]
"""
# NOTE(v4.12.76): `.sb-chips`·#sbOv/#sbKr 칩은 v4.12.76 A안 #sbPill 로 바뀌었다 — v4.12.76 검수는 tests/verify_v41276.py [A1~B3] 를 본다.

import argparse, asyncio, base64, functools, http.server, json, os, re, socketserver, threading, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
SITE = "https://marketlive.kr"
PORT = 8996
CF = "https://chartlive-proxy.chartlive.workers.dev"
UA_M = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
PASS, FAIL, EXTRA = [], [], {}
T0 = time.time()
TAG = "local"


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time()-T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)[:480]) if detail != "" else ""))
    return ok


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def http_get(url, timeout=40):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41270", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def static_checks():
    idx = read("index.html"); sw = read("sw.js"); app = read("app.js"); w4 = read("v480_widgets.js"); st = read("styles.css")
    r4 = read("v483_report.js"); xm = read("ml_xmas.js"); pv = read("privacy.html")
    check("[1] index.html ?v=4.12.70 전면 · 4.12.69 쿼리 0 · verLine v4.12.70",
          "?v=4.12.70" in idx and "?v=4.12.69" not in idx and 'id="verLine">v4.12.70<' in idx, idx.count("?v=4.12.70"))
    check("[1] 버전 상수 — app v4.12.70 · widgets 4.12.70/ASSET_V/공지 · report 4.12.70",
          "const VERSION = 'v4.12.70'" in app and "const VERSION = '4.12.70'" in w4 and "const ASSET_V = '4.12.70'" in w4
          and "const NOTICE_LATEST = '4.12.70'" in w4 and '"ver": "v4.12.70"' in w4 and "var VERSION = '4.12.70'" in r4)
    # ── perf anchors
    shell = sw[sw.index("const SHELL = ["):sw.index("];", sw.index("const SHELL = ["))]
    check("[2] sw.js ml-v4.12.70 · SHELL 에 MP4 0 · 셸 40개 미만 · ?v=4.12.70 키 1:1",
          "ml-v4.12.70" in sw and ".mp4" not in shell and shell.count("'./") < 40 and "./app.js?v=4.12.70" in shell and "./styles.css?v=4.12.70" in shell, shell.count("'./"))
    check("[2] sw.js ?v= 버전 자산 cache-first(isVersioned) · install 4개 병렬 · reload 제거",
          "isVersioned" in sw and "cache: 'reload'" not in sw and "worker(), worker()" in sw)
    check("[2] 홈 AI 영상 lazy — preload=none · src 없음 · aiNetAllowsAuto · AI_SEQ.autoOk",
          'class="w480-ai-lvid w480-ai-lseam on" data-slot="0" poster=' in w4 and 'src="${esc(initAssist.seamless)}?v=${ASSET_V}" poster' not in w4
          and "function aiNetAllowsAuto" in w4 and "AI_SEQ.autoOk" in w4 and "seen: false" in w4)
    loaders = ["ml_quote_game.js", "ml_lotto_game.js", "ml_paper_trade.js", "ml_stress_game.js", "ml_fortune.js", "ml_why_moved.js", "ml_company_info.js", "ml_portfolio.js", "ml_stock_brief.js"]
    check("[2] 모듈 lazy — index 에 __MLLazyLoad · 9개 defer <script> 제거(ml_xmas 만 유지)",
          "window.__MLLazyLoad" in idx and all(f'src="{f}?v=4.12.70"' not in idx for f in loaders) and 'src="ml_xmas.js?v=4.12.70" defer' in idx)
    check("[2] Intl 캐시 — _dtfOf · 분 단위 메모(_TZ_MEMO/_YMD_MEMO/_etMdMemo)",
          "function _dtfOf" in app and "_TZ_MEMO[tz] = { mk, v }" in app and "_YMD_MEMO[key] = out" in app and "_etMdMemo = { mk, v }" in app
          and app.count("new Intl.DateTimeFormat") <= 4, app.count("new Intl.DateTimeFormat"))
    check("[2] updateLiveChip 1초 스로틀 · ovPaintLive 변경 시만 · OKX SPOT 5분 · WS SPOT 12종",
          "let _liveChipAt = 0" in app and "_ovPaintLiveK" in app and "okx:     { last:0, min:300000" in app and "filter(s => s && s !== 'USDT').slice(0, 12)" in app)
    # ── 24H basis labels
    check("[3] 기준 배지 — 12/24종가 · 미국종가 · 09시대비 · 24h전 · ovLegendLine",
          "tagCloseDate: '{d}종가'" in app and "tagCloseUs: '미국종가'" in app and "tagUtc0: '09시대비'" in app and "tag24h: '24h전'" in app
          and "function ovLegendLine" in app and "기준: 국내주식={d} KRX 정규장 종가 대비 · 해외/지수/2X=OKX 전일 09시(UTC 0시) 또는 24시간 전 대비 · EWY=미국 전일 종가" in app)
    check("[3] 24H 캡처 — 자동 2열(TWO) · 스파크 시작 X 고정(spX0) · 빈칸 대신 점선 · Gate 직결 폴백",
          "const TWO = list.length > 12" in app and "const spX0 = NAMEW + 8" in app and "setLineDash([3, 3])" in app
          and "api.gateio.ws" in app and "/api/v4/futures/usdt/candlesticks?contract=" in app)
    # ── theme
    check("[4] 테마 — capFrame · capTheme 네이비(#0d1424/#111c30) · 갈색(#0c0906) 0 · 골드 테두리 rgba(212,175,95",
          "function capFrame(ctx, T, W, H)" in app and "'#0d1424'" in app and "'#111c30'" in app
          and "#0c0906" not in app and "'#0c0906'" not in w4 and "'#0d1424'" in w4 and "rgba(212,175,95,0.48)" in app)
    check("[4] 섹터 강도 버그 — sectorCardRank 풀 순번 · posPool/negPool (상승↔하락 분리)",
          "return idx + 1;" in w4 and "const posPool = pctPool.filter" in w4 and "const negPool = pctPool.filter" in w4 and "isNum(r && r.rank) ? Math.round(r.rank)" not in w4)
    code4 = "\n".join(l for l in r4.splitlines() if not l.strip().startswith(("/*", "*", "//")))
    check("[4] 리포트 CFD 정리 — cfdKo 가 CFD 를 지우고 '선물추종'만 남김 · 캡처 제목 CFD 0 · 선물 탭 각주 CFD/인베스팅 0",
          "function cfdKo(s)" in r4 and ".replace(/CFD/g, '')" in r4
          and "미국 지수 선물추종 (CFD)" not in code4 and "선물추종 (CFD)</span>" not in code4
          and "return '인베스팅닷컴 CFD · '" not in app and "return '선물추종 (CFD)';" not in app
          and "미국 지수 선물(US 500·US TECH 100·US 30)은 Ostium 실시간 시세" in app)
    rtc = read("ml_rt_client.js")
    check("[11] 실시간 릴레이 — 탭 숨김 5초 초과 시 연결 정리(HIDDEN_PAUSE_MS = 5000)",
          "var HIDDEN_PAUSE_MS = 5000;" in rtc and "탭 숨김 5초 초과 → 연결 정리" in rtc)
    check("[4] 리포트 캡처 테마 — 네이비 그라디언트 + 골드 외곽/strokeRect",
          "#0d1424" in r4 and "rgba(212,175,95,0.50)" in r4 and "strokeRect(1.5, 1.5, W - 3, H - 3)" in r4)
    # ── summary copy + news 3h
    check("[5] 리포트 📋 요약 복사 — reportSumCopy · buildSummaryCopy · 5기호(📈🔥✔🔺🔻) · 단일 링크",
          "id=\"reportSumCopy\">📋 요약 복사" in r4 and "function buildSummaryCopy" in r4 and "function onSumCopy" in r4
          and all(s in r4 for s in ["📈 ", "🔥 ", "✔ ", "🔺 ", "🔻 "]) and "더 자세히 보기 · " in r4)
    check("[5] 뉴스 3시간 브리핑 — #news3h · news3hData · 캡처 모달 [📋 브리핑 텍스트 복사] · 📸 이미지 공유",
          'id="news3h"' in idx and "function news3hData" in app and "마켓라이브 3시간 뉴스 브리핑" in app
          and 'id="capBriefCopy"' in idx and "CAP.briefText" in app and "📸 이미지 공유" in app)
    # ── market 24h tab
    check("[5] 🌙 시장 24시간 탭 — CATS ov24 · renderOv24Tab · regularMarketOpenNow 자동 · CTA 3문구",
          "{ id: 'ov24',  label: '24시간',   icon: '🌙' }" in app and "function renderOv24Tab" in app and "function regularMarketOpenNow" in app
          and "'휴일에도 뛰는 해외가'" in app and "'장마감 후 해외가'" in app and "'24시간 해외가'" in app
          and 'id="stkOvWrap"' not in app)
    # ── heatmap
    check("[6] 히트맵 빈 타일 0 — 최소 3.8px · 점선 없음 · geometricPrecision",
          "fs = Math.max(3.8," in app and "text-rendering:geometricPrecision" in st and "ht-nm ht-nm-main" in app)
    # ── v4.12.69 visual fixes
    check("[7] 상단 리본 안전대(padding 82px) · 홈 AI 비디오 dropY 0.18 · 칩 한 줄(nowrap) · privacy 문구 · 헤더 칩",
          "padding:0 82px 0 5px" in xm and "dropY: 0.18" in w4 and "flex-wrap:nowrap" in st and "flex-wrap:wrap" not in st[st.index(".calv-chips{"):st.index(".calv-chips{")+120]
          and "회원가입이 없으며 회원 개인정보를 서버에 저장하지 않습니다" in pv and "회원가입도, 로그인도, 자체 서버도" not in pv)
    check("[7] 헤더 칩 — 한강 글자(hg-short/hg-full, 🌊 제거) · 도시명 항상 표시(.wx-c inline) · .sb-wx margin-left:auto",
          'hg-short">한강' in idx and 'hg-full">한강수온' in idx and "🌊" not in idx[idx.index('id="hgChip"'):idx.index('id="hgChip"')+400]
          and ".statusbar .sb-wx .wxchip .wx-c{ display:inline; }" in st and "margin-left:auto" in st[st.index(".sb-wx{"):st.index(".sb-wx{")+300])
    # ── adsense
    ads = os.path.join(ROOT, "ads.txt")
    ads_txt = open(ads, encoding="utf-8").read().strip() if os.path.exists(ads) else ""
    check("[8] ads.txt — google.com, pub-6434460045873857, DIRECT, f08c47fec0942fa0 (단 한 줄)",
          ads_txt == "google.com, pub-6434460045873857, DIRECT, f08c47fec0942fa0", ads_txt)
    check("[8] AdSense async 스크립트 <head> 안 · ca-pub-6434460045873857 · crossorigin",
          'async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6434460045873857" crossorigin="anonymous"' in idx
          and idx.index("adsbygoogle.js") < idx.index("</head>") and idx.index("adsbygoogle.js") > idx.index("<head"))
    check("[8] 공개 UI '대니/Danny' 0", not re.search(r"대니|Danny|danny", idx + app[:2000000]))
    # ── 🔥 라이브 버그 픽스 — 패치노트 안 열림(원인: it 없는 항목 → noticeHtml 예외) + 중복 라벨
    ni, nj = w4.index("const NOTICES = ["), w4.index("\n  ];", w4.index("const NOTICES = ["))
    narr = w4[ni:nj]
    nver, nit = narr.count('"ver":'), narr.count('"it":')
    check("[10] 패치노트 — NOTICES 전 항목 it 보유(예외 0) · noticeHtml 이 (n.it || []) 방어",
          nver == nit and nver >= 24 and "(n.it || []).map" in w4 and "function noticeHtml" in w4, {"ver": nver, "it": nit})
    check("[10] 설정 공지 카드 — 제목 '📢 공지사항 · 패치노트' 와 행 라벨 '📋 전체 업데이트 기록 보기 (v4.12.70)' 서로 다름 · noticeRow i18n 변경",
          'id="noticeCardH" data-i18n-skip>📢 공지사항 · 패치노트<' in idx and '<span id="noticeRowTxt">📋 전체 업데이트 기록 보기 (v4.12.70)</span>' in idx
          and "noticeRow: ['전체 업데이트 기록 보기'" in w4 and "T('noticeRow') + ' (v' + NOTICE_LATEST + ')'" in w4)


def api_checks(live):
    s, b = http_get(CF + "/health")
    try:
        j = json.loads(b)
        check("[9] 워커 /health 200", s == 200 and j.get("ok") is not False, b[:160])
    except Exception:
        check("[9] 워커 /health", False, b[:160])
    s, b = http_get(CF + "/kr/overseas-ref")
    try:
        j = json.loads(b)
        by = {x.get("code"): x for x in (j.get("items") or [])}
        check("[9] /kr/overseas-ref — krCloseDate 20261224 · 삼성전기 009150 closeDate",
              str(j.get("krCloseDate", "")).startswith("20261224") and str((by.get("009150") or {}).get("closeDate", "")).startswith("20261224"),
              {"krCloseDate": j.get("krCloseDate"), "009150": (by.get("009150") or {}).get("closeDate")})
    except Exception as e:
        check("[9] /kr/overseas-ref", False, str(e)[:120] + b[:120])
    if live:
        s, b = http_get(SITE + "/ads.txt")
        check("[9] LIVE https://marketlive.kr/ads.txt — 200 · 정확한 한 줄",
              s == 200 and b.strip() == "google.com, pub-6434460045873857, DIRECT, f08c47fec0942fa0", (s, b[:120]))
        s, b = http_get(SITE + "/")
        check("[9] LIVE index — v4.12.70 · adsbygoogle 스크립트",
              "v4.12.70" in b and "ca-pub-6434460045873857" in b and "?v=4.12.70" in b, s)
        s, b = http_get(SITE + "/sw.js")
        shl = b[b.index("const SHELL = ["):b.index("];", b.index("const SHELL = ["))] if "const SHELL = [" in b else ""
        check("[9] LIVE sw.js — ml-v4.12.70 · SHELL mp4 0 · ?v=4.12.70 키", "ml-v4.12.70" in b and ".mp4" not in shl and "./app.js?v=4.12.70" in shl, s)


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


async def shot(pg, name, full=False):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    await pg.screenshot(path=p, full_page=full)
    return os.path.basename(p)


def save_png(data_url, name):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    with open(p, "wb") as f:
        f.write(base64.b64decode(data_url.split(",", 1)[1]))
    return os.path.basename(p)


async def warm(pg, url):
    await pg.goto(url, wait_until="domcontentloaded", timeout=70000)
    await wait_for(pg, "() => !!(window.__ml && window.ML_V480 && window.ML_V483)", tries=90, gap=400)
    await pg.wait_for_timeout(4500)


async def mobile_suite(browser, url, tag):
    global TAG
    TAG = tag.lower()
    res = {}
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad4xx, reqs = [], [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: bad4xx.append((r.status, r.url)) if ("marketlive.kr" in r.url and 400 <= r.status < 500) else None)
    pg.on("request", lambda r: reqs.append(r.url))
    await warm(pg, url)
    await pg.wait_for_timeout(2500)

    # ── [A] 첫 로드 다이어트 — lazy 모듈·MP4 요청 0 · AI 영상 src 비어 있음
    lazy_req = [u for u in reqs if any(k in u for k in ["ml_quote_game", "ml_lotto_game", "ml_paper_trade", "ml_stress_game", "ml_fortune", "ml_why_moved", "ml_company_info", "ml_portfolio", "ml_stock_brief"])]
    mp4_req = [u for u in reqs if ".mp4" in u]
    home0 = await pg.evaluate("""() => {
      const T = (sel) => { const e = document.querySelector(sel); return e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : ''; };
      const R = (sel) => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)]; };
      const rb = document.querySelector('#mlx-ribbon'); const rbt = rb ? rb.querySelector('.mlx-rb-t') : null;
      return { ver: T('#verLine'), cta: T('#sbBoard .sb-cta'), wx: T('#wxChip'), hg: T('#hgChip'), hgHtml: (document.querySelector('#hgChip')||{}).innerHTML || '',
        chips: T('.sb-chips'), sbW: document.querySelector('#statusBar').scrollWidth + '/' + document.querySelector('#statusBar').clientWidth,
        docW: document.documentElement.scrollWidth + '/' + window.innerWidth,
        wxEdge: R('#sbWx'), sbEdge: R('#statusBar'),
        wxCity: (() => { const c = document.querySelector('#wxChip .wx-c'); return c ? getComputedStyle(c).display : ''; })(),
        hgEmoji: !!document.querySelector('#hgChip .wx-e'),
        vids: [...document.querySelectorAll('video.w480-ai-lvid')].map(v => v.getAttribute('src') || ''),
        mktHidden: document.querySelector('#hMktSec').hidden, cards: document.querySelectorAll('#sbBoard .sb-ovc').length,
        instBefore: (() => { const a = document.querySelector('#hInstWrap'), b = document.querySelector('#sbBoard'); return !!(a && b && (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)); })(),
        rbTextR: rbt ? Math.round(rbt.getBoundingClientRect().right) : null, snowL: R('#mlx-snowBtn') ? R('#mlx-snowBtn')[0] : null,
        rbEllipsis: rbt ? (rbt.scrollWidth > rbt.clientWidth + 1) : null,
        rbTx: rbt ? rbt.textContent : '',
        ovHidden: document.querySelector('#hOvWrap').hidden,
        hasOvDiff: !!document.querySelector('#ovDiffFut') };
    }""")
    res["home"] = home0
    res["homeShot"] = await shot(pg, f"v41270-{tag.lower()}-home-mobile.png")
    check(f"[{tag}] 홈 상단 — 24H 6카드 · 글로벌 마켓(#hMktSec) 노출 · 설치배너가 보드보다 위",
          home0["cards"] == 6 and home0["mktHidden"] is False and home0["instBefore"], {"cards": home0["cards"], "mkt": home0["mktHidden"]})
    check(f"[{tag}] 🚀 첫 로드 다이어트 — lazy 모듈 요청 0 · MP4 요청 0 · AI 영상 src 비어 있음(preload none)",
          len(lazy_req) == 0 and len(mp4_req) == 0 and all(v == "" for v in home0["vids"]), {"lazy": lazy_req[:3], "mp4": mp4_req[:3], "vids": home0["vids"]})
    check(f"[{tag}] 🌙 홈 CTA 동적 문구 — '🌙 휴일에도 뛰는 해외가 (40종) ›' (휴장일) · 스크린샷 {res['homeShot']}",
          "휴일에도 뛰는 해외가" in home0["cta"] and re.search(r"\(\d+종\)", home0["cta"]) and "›" in home0["cta"], home0["cta"])
    check(f"[{tag}] 헤더 칩 — 날씨 '이모지+도시명+온도' · 한강 '한강 6.5°' 글자(🌊 0) · 390px 한 줄 · 우측 정렬 · 넘침 0",
          home0["wxCity"] != "none" and bool(re.search(r"(서울|대구|부산|인천|대전|광주|울산|창원|제주)", home0["wx"])) and bool(re.search(r"\d+°", home0["wx"]))
          and home0["hg"].startswith("한강 ") and "°" in home0["hg"] and home0["hgEmoji"] is False
          and home0["sbW"].split("/")[0] == home0["sbW"].split("/")[1] and home0["docW"].split("/")[0] == home0["docW"].split("/")[1]
          and home0["wxEdge"] and home0["sbEdge"] and abs(home0["wxEdge"][2] - home0["sbEdge"][2]) <= 2,
          {"wx": home0["wx"], "hg": home0["hg"], "sbW": home0["sbW"], "edge": home0["wxEdge"], "sb": home0["sbEdge"]})
    check(f"[{tag}] 상단 리본 문구 ↔ ❄️ 도크 겹침 0 · 말줄임 0",
          home0["rbTextR"] is not None and home0["snowL"] is not None and home0["rbTextR"] <= home0["snowL"] - 6 and home0["rbEllipsis"] is False,
          {"textR": home0["rbTextR"], "snowL": home0["snowL"], "ellipsis": home0["rbEllipsis"]})

    # ── 3칩: 뉴스/캘린더 탭에서 눌러도 홈 전환 + 스크롤
    await pg.evaluate("() => setNav('news')"); await pg.wait_for_timeout(900)
    await pg.evaluate("() => document.querySelector('#sbOv').click()"); await pg.wait_for_timeout(1500)
    chip1 = await pg.evaluate("""() => { const r = document.querySelector('#sbBoard').getBoundingClientRect(); return { nav: state.nav, top: Math.round(r.top), on: document.querySelector('#sbOv').classList.contains('on') }; }""")
    check(f"[{tag}] 뉴스 탭에서 '24시간 해외가' 칩 → 홈 전환 + #sbBoard 보이게", chip1["nav"] == "home" and 0 <= chip1["top"] < 400 and chip1["on"], chip1)
    await pg.evaluate("() => setNav('calendar')"); await pg.wait_for_timeout(800)
    await pg.evaluate("() => document.querySelector('#sbKr').click()"); await pg.wait_for_timeout(1500)
    chip2 = await pg.evaluate("""() => { const r = document.querySelector('#hMktSec').getBoundingClientRect(); return { nav: state.nav, on: document.querySelector('#sbKr').classList.contains('on'), top: Math.round(r.top) }; }""")
    check(f"[{tag}] 캘린더 탭에서 '국장' 칩 → 홈 전환 + #hMktSec 로 스크롤", chip2["nav"] == "home" and chip2["on"] and chip2["top"] < 420, chip2)
    await pg.evaluate("() => { const m = document.querySelector('#main'); m.scrollTop = 0; }")
    # CTA 펼치기
    await pg.evaluate("() => document.querySelector('#sbBoard .sb-cta').click()"); await pg.wait_for_timeout(1000)
    cta = await pg.evaluate("""() => { const b = document.querySelector('#sbBoard'), o = document.querySelector('#hOvWrap'); return { ov: o.hidden, after: !!(b.nextElementSibling && b.nextElementSibling.id === 'hOvWrap'), lbl: (document.querySelector('#sbBoard .sb-cta')||{}).innerText }; }""")
    check(f"[{tag}] CTA 클릭 → 전체 24H 카드 펼침(#hOvWrap 이 보드 바로 아래) · '접기'", cta["ov"] is False and cta["after"] and "접기" in cta["lbl"], cta)
    await pg.evaluate("() => document.querySelector('#sbBoard .sb-cta').click()"); await pg.wait_for_timeout(500)

    # ── [B] 🌙 시장 탭 첫 진입 (휴장일) → 자동 24시간 탭 + 40종 펼침
    await pg.evaluate("() => { window.__ovAutoDone = false; state.tab = 'idx'; }")
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(5500)
    m24 = await pg.evaluate("""() => {
      const tiles = [...document.querySelectorAll('#ov24Card .ov-t')];
      const chips = [...document.querySelectorAll('#ov24Card .ov-cat')];
      const calChips = [...document.querySelectorAll('#newsChips, #calChips button')].filter(e => e.matches && e.matches('#calChips button'));
      const tags = tiles.map(t => { const b = t.querySelector('.ov-basis'); const k = t.querySelector('.ov-k'); return { k: (k ? k.innerText : '').trim(), tag: b ? b.innerText.trim() : '', code: t.getAttribute('data-ovopen') }; });
      return { tab: state.tab, n: tiles.length, chips: chips.map(c => c.innerText.replace(/\\s+/g, ' ').trim()), chipTops: [...new Set(chips.map(c => Math.round(c.getBoundingClientRect().top)))],
        legend: (document.querySelector('#ov24Card .ov-legend') || {}).innerText || '', tags,
        docW: document.documentElement.scrollWidth, inner: window.innerWidth, more: !!document.querySelector('#ov24Card [data-ovmore]'),
        tabHas24: [...document.querySelectorAll('#tabs .tab')].map(b => b.innerText.trim()).filter(t => /24시간/.test(t)),
        hasStkOv: !!document.querySelector('#stkOvWrap') };
    }""")
    res["m24"] = m24
    res["m24Shot"] = await shot(pg, f"v41270-{tag.lower()}-market-24h-tab.png")
    tagmap = {t["code"]: t["tag"] for t in m24["tags"]}
    check(f"[{tag}] 🌙 시장 첫 진입 자동 '24시간' 탭 · 40종 전부 펼침 · 상단 탭에 '24시간' · 스크린샷 {res['m24Shot']}",
          m24["tab"] == "ov24" and m24["n"] == 40 and m24["more"] is True and any("24시간" in t for t in m24["tabHas24"]) and m24["hasStkOv"] is False,
          {"tab": m24["tab"], "n": m24["n"], "tabs": m24["tabHas24"]})
    check(f"[{tag}] 기준 한 줄 — '기준: 국내주식=12/24(목) KRX 정규장 종가 대비 · 해외/지수/2X=OKX 전일 09시(UTC 0시) 또는 24시간 전 대비 · EWY=미국 전일 종가'",
          "기준: 국내주식=12/24(목) KRX 정규장 종가 대비" in m24["legend"] and "해외/지수/2X=OKX 전일 09시(UTC 0시) 또는 24시간 전 대비" in m24["legend"] and "EWY=미국 전일 종가" in m24["legend"], m24["legend"])
    check(f"[{tag}] 기준 배지 — 삼성전자 12/24종가 · EWY 미국종가 · 2X 09시대비 · 나스닥100 24h전 · 맨몸 '종가' 0",
          tagmap.get("005930") == "12/24종가" and tagmap.get("EWY") == "미국종가" and tagmap.get("CSOPSAMSUNG2L") == "09시대비"
          and tagmap.get("NAS100") == "24h전" and all(t != "종가" for t in tagmap.values()),
          {"005930": tagmap.get("005930"), "EWY": tagmap.get("EWY"), "2X": tagmap.get("CSOPSAMSUNG2L"), "NAS100": tagmap.get("NAS100")})
    check(f"[{tag}] 24H 필터 칩 6개 한 줄 · 가로 넘침 0 · '한국 ETF(EWY)'·'삼성전기' 타일 존재",
          len(m24["chips"]) == 6 and len(m24["chipTops"]) == 1 and m24["docW"] <= m24["inner"] + 1 and "CSOPSKHYNIX2L" in tagmap and "009150" in tagmap,
          {"chips": m24["chips"], "tops": m24["chipTops"], "docW": m24["docW"]})

    # ── 24H 캡처 (40종 → 2열 · 1440px) — 네이비+골드 · 스파크라인(삼성전기 포함)
    await pg.evaluate("() => { OV.more = true; ovCapture(''); }")
    await pg.wait_for_timeout(6500)
    cap = await pg.evaluate("""() => { const cv = (CAP.items[0] || {}).canvas; const m = document.querySelector('#capModal');
      return { w: cv ? cv.width : 0, h: cv ? cv ? cv.height : 0 : 0, modal: !m.hidden, text: (CAP.text || '').slice(0, 600), data: cv ? cv.toDataURL('image/png') : '',
        sparks: [...document.querySelectorAll('#ov24Card [data-ovsp]')].filter(e => e.querySelector('svg')).map(e => e.getAttribute('data-ovsp')) }; }""")
    capfile = save_png(cap["data"], f"v41270-{tag.lower()}-capture-24h-navy-gold.png") if cap["data"] else ""
    res["cap24"] = capfile
    check(f"[{tag}] 📸 24H 캡처 — 20종 이상 자동 2열(1440px) · 네이비+골드 · 기준 한 줄 포함 · 스크린샷 {capfile}",
          cap["modal"] and cap["w"] == 1440 and "더 자세히 보기" not in cap["text"] and "12/24(목) KRX 정규장 종가 대비" in cap["text"], {"w": cap["w"], "h": cap["h"]})
    check(f"[{tag}] 삼성전기(009150) 스파크라인 렌더 · 스파크 요소 존재",
          "009150" in cap["sparks"] and len(cap["sparks"]) >= 20, {"has009150": "009150" in cap["sparks"], "sparks": len(cap["sparks"])})
    await pg.evaluate("() => { try { closeCapModal(); } catch (_) {} }"); await pg.wait_for_timeout(300)
    # 1열 캡처(국내 10종) — 1080px
    await pg.evaluate("() => { ovSetCat('kr'); OV.more = false; }"); await pg.wait_for_timeout(2000)
    await pg.evaluate("() => { OV.more = true; ovCapture(''); }"); await pg.wait_for_timeout(5000)
    cap1 = await pg.evaluate("""() => { const cv = (CAP.items[0] || {}).canvas; return { w: cv ? cv.width : 0, h: cv ? cv.height : 0 }; }""")
    check(f"[{tag}] 📸 24H 캡처(국내 10종) — 1열 1080px", cap1["w"] == 1080, cap1)
    await pg.evaluate("() => { try { closeCapModal(); } catch (_) {} }")
    await pg.evaluate("() => { ovSetCat('all'); OV.more = true; }")
    await pg.wait_for_timeout(600)

    # ── 시장 탭 전수 폭 검사 (신규 ov24 포함)
    tabs = ["watch", "idx", "fut", "stk", "coin", "fx", "etf", "semi", "cmd", "bond", "short", "flow", "ov24"]
    bad = []
    for tb in tabs:
        await pg.evaluate("() => setNav('market')"); await pg.wait_for_timeout(300)
        ok_click = await pg.evaluate("""(tb) => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === tb); if (b) { b.click(); return true; } return false; }""", tb)
        if not ok_click:
            continue
        await pg.wait_for_timeout(1300)
        st1 = await pg.evaluate("""() => { const m = document.querySelector('#main'); const v = document.querySelector('#view-market'); const r = v.getBoundingClientRect(); m.scrollTop = 0;
          return { docW: document.documentElement.scrollWidth, inner: window.innerWidth, viewW: Math.round(r.width), padR: getComputedStyle(m).paddingRight }; }""")
        await pg.evaluate("() => { const m = document.querySelector('#main'); m.scrollTop = Math.min(900, m.scrollHeight - m.clientHeight); }")
        await pg.wait_for_timeout(500)
        st2 = await pg.evaluate("""() => { const m = document.querySelector('#main'); const v = document.querySelector('#view-market'); const r = v.getBoundingClientRect();
          return { docW: document.documentElement.scrollWidth, inner: window.innerWidth, viewW: Math.round(r.width), padR: getComputedStyle(m).paddingRight }; }""")
        if not (st1["docW"] <= st1["inner"] + 1 and st1["viewW"] == 390 and st2["docW"] <= st2["inner"] + 1 and st2["viewW"] == 390 and st2["padR"] == "0px"):
            bad.append((tb, st1, st2))
    check(f"[{tag}] 전 시장 탭 13개(ov24 포함) 390px — top·스크롤 가로 넘침 0 · 본문 폭 390 유지", not bad, bad[:3])

    # ── 선물 탭: CFD/인베스팅/지연 0 · 휴장 라벨
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'fut'); if (b) b.click(); }""")
    await pg.wait_for_timeout(2200)
    fut = await pg.evaluate("""() => { const t = (document.querySelector('#view-market') || {}).innerText || ''; const rows = [...document.querySelectorAll('#list .row')].map(r => r.innerText.replace(/\\s+/g, ' ').trim());
      return { row0: rows[0] || '', cfd: /CFD|인베스팅|지연/.test(t), exts: document.querySelectorAll('#list .r-ext').length }; }""")
    check(f"[{tag}] 선물 탭 — CFD·인베스팅·지연 0 · 첫 행 '휴장' · 장외 2줄 슬롯", fut["cfd"] is False and "휴장" in fut["row0"] and fut["exts"] >= 2, {"row0": fut["row0"][:120], "cfd": fut["cfd"]})

    # ── 코인: USDT 정상
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'coin'); if (b) b.click(); }""")
    await pg.wait_for_timeout(2400)
    coin = await pg.evaluate("""() => { const rows = [...document.querySelectorAll('#list .row')]; const t = rows.find(r => /테더|USDT/.test(r.innerText));
      return { n: rows.length, tether: t ? t.innerText.replace(/\\s+/g, ' ').trim().slice(0, 70) : '', anom: t ? !!t.querySelector('.r-anom:not([hidden])') : null }; }""")
    check(f"[{tag}] 코인 탭 — 테더(USDT) 정상 노출 · 이상값 배지 0", bool(coin["tether"]) and coin["anom"] is False and coin["n"] > 150, coin)

    # ── 홈: 연준 금리 확률 · 홈 브리핑
    await pg.evaluate("() => setNav('home')"); await pg.wait_for_timeout(2500)
    fed = await pg.evaluate("""() => { const h = document.querySelector('#hFedWrap'); return { txt: h ? h.innerText.replace(/\\s+/g, ' ').slice(0, 200) : '', bars: document.querySelectorAll('#hFedWrap .fedbar .fedb').length }; }""")
    check(f"[{tag}] 홈 연준 금리 확률 카드 — 3-way 바 · CME FedWatch 아님", "인상" in fed["txt"] and "동결" in fed["txt"] and "인하" in fed["txt"] and "CME FedWatch 아님" in fed["txt"] and fed["bars"] >= 2, fed)

    # ── 캘린더: 5개 칩 한 줄 + 연준 요약
    await pg.evaluate("() => setNav('calendar')"); await pg.wait_for_timeout(2200)
    cal = await pg.evaluate("""() => { const ch = [...document.querySelectorAll('#calChips button')]; const tops = [...new Set(ch.map(c => Math.round(c.getBoundingClientRect().top)))];
      const e = document.querySelector('#fedCalWrap'); return { n: ch.length, tops, fedRows: e ? e.querySelectorAll('.fedrow').length : 0, fedTxt: e ? e.innerText.replace(/\\s+/g, ' ').slice(0, 120) : '',
        docW: document.documentElement.scrollWidth, inner: window.innerWidth }; }""")
    res["calShot"] = await shot(pg, f"v41270-{tag.lower()}-calendar-chips.png")
    check(f"[{tag}] 📅 캘린더 필터 칩 5개 한 줄(고아 [기타] 0) · 연준 금리 확률 요약 · 스크린샷 {res['calShot']}",
          cal["n"] == 5 and len(cal["tops"]) == 1 and cal["fedRows"] >= 3 and cal["docW"] <= cal["inner"] + 1, cal)

    # ── 뉴스: 3시간 브리핑 카드 + 캡처 모달 2버튼
    await pg.evaluate("() => setNav('news')"); await pg.wait_for_timeout(1200)
    try:
        await pg.wait_for_function("() => (window.NEWS && NEWS.items && NEWS.items.length > 0) || (NEWS.busy === false && NEWS.at > 0)", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(3500)
    await pg.evaluate("() => { try { renderNews(); } catch (_) {} }")
    await pg.wait_for_timeout(800)
    n3 = await pg.evaluate("""() => { const e = document.querySelector('#news3h'); const d = NEWS._b3 || {};
      return { txt: e ? e.innerText.replace(/\\s+/g, ' ').slice(0, 400) : '', brief: d.text || '', items: NEWS.items.length, short: NEWS._short || '',
        docW: document.documentElement.scrollWidth, inner: innerWidth, first: (() => { const first = document.querySelector('#view-news .nbrf'); return !!first; })() }; }""")
    res["newsShot"] = await shot(pg, f"v41270-{tag.lower()}-news-3h-briefing.png")
    check(f"[{tag}] 📊 뉴스 탭 맨 위 '마켓라이브 3시간 뉴스 브리핑' 카드 · 5줄 · 단일 링크 · 스크린샷 {res['newsShot']}",
          "마켓라이브 3시간 뉴스 브리핑" in n3["txt"] and "더 자세히 보기" in n3["txt"] and n3["brief"].startswith("📊 마켓라이브 3시간 뉴스 브리핑")
          and "더 자세히 보기 · https://marketlive.kr/" in n3["brief"] and n3["brief"].count("http") == 1 and n3["docW"] <= n3["inner"] + 1,
          {"items": n3["items"], "brief": n3["brief"][:200]})
    await pg.evaluate("() => doCapture('news')")
    await pg.wait_for_timeout(7000)
    ncap = await pg.evaluate("""() => { const m = document.querySelector('#capModal'); return { modal: !m.hidden, share: (document.querySelector('#capShare') || {}).innerText, briefHidden: document.querySelector('#capBriefCopy').hidden, brief: (CAP.briefText || ''), briefLbl: (document.querySelector('#capBriefCopy') || {}).innerText }; }""")
    check(f"[{tag}] 뉴스 캡처 모달 — [📸 이미지 공유] + [📋 브리핑 텍스트 복사] 둘 다 · 같은 브리핑 문구",
          ncap["modal"] and "📸 이미지 공유" in ncap["share"] and ncap["briefHidden"] is False and "📋" in ncap["briefLbl"]
          and ncap["brief"].startswith("📊 마켓라이브 3시간 뉴스 브리핑") and "더 자세히 보기 · https://marketlive.kr/" in ncap["brief"], ncap)
    await pg.evaluate("() => { try { closeCapModal(); } catch (_) {} }")

    # ── 시황 리포트: [📋 요약 복사] · 5기호 · CFD 0
    await pg.evaluate("() => setNav('home')"); await pg.wait_for_timeout(1000)
    await pg.evaluate("() => ML_V483.openFromDeepLink()")
    try:
        await pg.wait_for_function("() => { const j = ML_V483.state.cur; return !!(j && j.report); }", timeout=40000)
    except Exception:
        pass
    await pg.wait_for_timeout(1500)
    rep = await pg.evaluate("""() => { const j = ML_V483.state.cur; if (!j || !j.report) return { err: 'no report' };
      const s = ML_V483._test.buildSummaryCopy(j.report, 'https://marketlive.kr/ABCD');
      const body = (document.querySelector('#reportBody') || {}).innerText || '';
      const btn = document.querySelector('#reportSumCopy');
      return { txt: s, btn: !!btn, lbl: btn ? btn.innerText.trim() : '', cfdBody: /CFD|인베스팅/.test(body), bodyLen: body.length,
        lines: s.split('\\n') }; }""")
    res["sum"] = rep.get("txt", "")
    ok5 = all(any(l.startswith(s) for l in rep.get("lines", [])) for s in ["📈 ", "🔥 ", "✔ ", "🔺 ", "🔻 "])
    check(f"[{tag}] 📋 시황 리포트 [요약 복사] 버튼 · 5기호(📈🔥✔🔺🔻) · 단일 링크(더 자세히 보기 · https://marketlive.kr/XXXX) · 광고문구 0",
          rep.get("btn") and rep.get("lbl") == "📋 요약 복사" and ok5 and rep.get("txt", "").count("http") == 1
          and rep.get("txt", "").rstrip().split("\n")[-1].startswith("더 자세히 보기 · https://marketlive.kr/"), {"lbl": rep.get("lbl"), "txt": rep.get("txt", "")[:420]})
    check(f"[{tag}] 리포트 본문 CFD·인베스팅 잔존 0 · 미국=VIX·공탐·다음 개장 포함", rep.get("cfdBody") is False and "VIX" in rep.get("txt", "") and "공탐" in rep.get("txt", "") and "다음 개장" in rep.get("txt", ""), {"cfd": rep.get("cfdBody"), "len": rep.get("bodyLen")})
    await pg.evaluate("() => { try { ML_V483.close(); } catch (_) {} }")
    await pg.wait_for_timeout(400)

    # ── 히트맵: 빈 타일 0
    await pg.evaluate("() => { try { openHeat(); } catch (_) {} }")
    await pg.wait_for_timeout(5500)
    heat = await pg.evaluate("""() => { const tiles = [...document.querySelectorAll('#heatBoard .ht-tile')];
      const blank = tiles.filter(t => !(t.innerText || '').trim()); const sizes = tiles.map(t => { const r = t.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; });
      const tiny = tiles.filter(t => { const r = t.getBoundingClientRect(); return r.width < 40 || r.height < 24; });
      const tinyHasTxt = tiny.filter(t => (t.innerText || '').trim().length > 0).length;
      return { n: tiles.length, blank: blank.length, minW: Math.min(...sizes.map(s => s[0])), minH: Math.min(...sizes.map(s => s[1])), tiny: tiny.length, tinyHasTxt,
        docW: document.documentElement.scrollWidth, inner: innerWidth }; }""")
    res["heatShot"] = await shot(pg, f"v41270-{tag.lower()}-heatmap-zero-blank.png")
    check(f"[{tag}] 🗺️ 히트맵 빈 타일 0 — 144타일 전부 이름·등락률 · 작은 타일({heat['tiny']}개)도 100% 텍스트 · 스크린샷 {res['heatShot']}",
          heat["n"] >= 100 and heat["blank"] == 0 and heat["tinyHasTxt"] == heat["tiny"] and heat["docW"] <= heat["inner"] + 1, heat)
    await pg.evaluate("() => { try { closeHeat(); } catch (_) {} }"); await pg.wait_for_timeout(500)

    # ── 🎅 트레이딩룸 고정 산타 루나 — 발이 그림자에 닿게 내림(footY ≈ 1.20)
    await pg.evaluate("() => setNav('extra')"); await pg.wait_for_timeout(900)
    await pg.evaluate("""() => { const b = document.querySelector('[data-hub3d="trading"]'); if (b) b.click(); else if (window.__ML_SPACES) window.__ML_SPACES.switchTo('trading'); }""")
    try:
        await pg.wait_for_function("() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState(); return !!(s && s.ready && s.three); }", timeout=70000)
    except Exception:
        pass
    await pg.wait_for_timeout(2500)
    LX, LZ, LDIR = 3.62, 4.12, -0.72
    await pg.evaluate("([x,z,d]) => { try { window.__ML_TRADING3D.lunaWarp(x, z, d); } catch (_) {} }", [LX, LZ, LDIR])
    await pg.wait_for_timeout(600)
    await pg.evaluate("(c) => window.__ML_TRADING3D.qa(c)", {"tx": LX, "ty": 1.35, "tz": LZ, "az": LDIR, "el": 0.20, "dist": 5.2, "fov": 36})
    await pg.wait_for_timeout(3200)
    luna = await pg.evaluate("""() => { const i = window.__ML_TRADING3D.lunaInfo(); return { outfit: i.outfit, key: i.sprite && i.sprite.key, footY: i.sprite && i.sprite.footY, shadow: i.sprite && i.sprite.shadow,
      ring: i.sprite && i.sprite.ring, source: i.source, ready: i.ready, paused: i.paused, t: i.t }; }""")
    res["lunaShot"] = await shot(pg, f"v41270-{tag.lower()}-trading-santa-luna-grounded.png")
    await pg.evaluate("() => window.__ML_TRADING3D.qa(null)")
    check(f"[{tag}] 🎅 고정 산타 루나 — 영상 누끼 · 발 높이 내림(footY≈1.20, π 0.18) · 그림자 ON · 링 OFF · 스크린샷 {res['lunaShot']}",
          luna["outfit"] == "santa" and luna["key"] == "video" and luna["source"] == "video-cutout" and isinstance(luna["footY"], (int, float))
          and 1.15 <= luna["footY"] <= 1.26 and luna["shadow"] is True and luna["ring"] is False and luna["paused"] is False, luna)
    await pg.evaluate("() => { try { const b = document.querySelector('#tr3Close') || document.querySelector('[data-hub3d-close]'); if (b) b.click(); else if (window.__ML_SPACES && window.__ML_SPACES.exit) window.__ML_SPACES.exit(); } catch (_) {} }")
    await pg.wait_for_timeout(500)

    # ── 🔥 설정 › 공지사항 · 패치노트 — 행 클릭 → 모달 열림(v4.12.70 최상단) · 라벨 중복 없음
    await pg.evaluate("() => setNav('tools')"); await pg.wait_for_timeout(1500)
    nr = await pg.evaluate("""() => { const h = (document.getElementById('noticeCardH') || {}).innerText || '', r = (document.getElementById('noticeRowTxt') || {}).innerText || '';
      return { h: h.trim(), r: r.trim(), newShown: !(document.getElementById('noticeRowNew') || {}).hidden }; }""")
    res["noticeRowShot"] = await shot(pg, f"v41270-{tag.lower()}-notice-row.png")
    check(f"[{tag}] 설정 공지 카드 — 제목과 행 라벨이 다름('📋 전체 업데이트 기록 보기 (v4.12.70)') · NEW 배지",
          nr["h"] == "📢 공지사항 · 패치노트" and nr["r"] == "📋 전체 업데이트 기록 보기 (v4.12.70)" and nr["h"] != nr["r"], nr)
    await pg.evaluate("() => document.getElementById('noticeRowBtn').click()"); await pg.wait_for_timeout(1200)
    nm = await pg.evaluate("""() => { const w = document.querySelector('.w480-modal-wrap'); if (!w) return { none: true };
      const vers = [...w.querySelectorAll('.w480-nt-ver')].map(e => e.innerText.trim());
      return { n: vers.length, first: vers[0], has70: vers.includes('v4.12.70'), title: ((w.querySelector('.w480-modal-hd b') || {}).innerText || '').trim(),
        newBadge: !!w.querySelector('.w480-nt-new'), firstTxt: ((w.querySelector('.w480-nt-item') || {}).innerText || '').slice(0, 80), noBody: vers.length - w.querySelectorAll('.w480-nt-list li').length }; }""")
    res["noticeModalShot"] = await shot(pg, f"v41270-{tag.lower()}-notice-modal.png")
    check(f"[{tag}] 🔥 공지사항 행 클릭 → 패치노트 모달 열림 · 최상단 v4.12.70 NEW · 스크린샷 {res['noticeModalShot']}",
          nm.get("none") is not True and nm["title"] == "📢 공지사항 · 패치노트" and nm["first"] == "v4.12.70" and nm["has70"] and nm["newBadge"] and nm["n"] >= 24, nm)
    await pg.evaluate("() => { const x = document.querySelector('.w480-modal-x'); if (x) x.click(); }"); await pg.wait_for_timeout(400)
    nclosed = await pg.evaluate("() => !document.querySelector('.w480-modal-wrap')")
    check(f"[{tag}] 모달 닫기(✕) 정상", nclosed)

    res["errs"] = errs; res["bad4xx"] = bad4xx
    check(f"[{tag}] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad4xx) == 0, {"errs": errs[:3], "bad": bad4xx[:3]})
    await ctx.close()
    return res


async def pc_suite(browser, url, tag="LIVE"):
    res = {}
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, user_agent=UA_PC)
    pg = await ctx.new_page()
    errs, reqs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("request", lambda r: reqs.append(r.url))
    await warm(pg, url)
    await pg.wait_for_timeout(2500)
    pc = await pg.evaluate("""() => {
      const T = (sel) => { const e = document.querySelector(sel); return e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : ''; };
      const bd = document.querySelector('#sbBoard'); const g = bd ? bd.querySelector('.sb-ovgrid') : null;
      const cards = g ? [...g.querySelectorAll('.sb-ovc')].map(e => { const r = e.getBoundingClientRect(); return { l: Math.round(r.left), t: Math.round(r.top), w: Math.round(r.width) }; }) : [];
      const rows = {}; cards.forEach(c => { rows[c.t] = (rows[c.t] || 0) + 1; });
      const hgShort = getComputedStyle(document.querySelector('#hgChip .hg-short')).display, hgFull = getComputedStyle(document.querySelector('#hgChip .hg-full')).display;
      return { cta: T('#sbBoard .sb-cta'), rows, wx: T('#wxChip'), hg: T('#hgChip'), hgShort, hgFull,
        wxCity: getComputedStyle(document.querySelector('#wxChip .wx-c')).display, docW: document.documentElement.scrollWidth, inner: innerWidth,
        mktHidden: document.querySelector('#hMktSec').hidden,
        vids: [...document.querySelectorAll('video.w480-ai-lvid')].map(v => v.getAttribute('src') || '') };
    }""")
    res["pc"] = pc
    res["pcShot"] = await shot(pg, f"v41270-{tag.lower()}-pc-home.png")
    check(f"[{tag}] PC 1440 — 24H 6열 한 줄 · CTA '🌙 휴일에도 뛰는 해외가 (40종) ›' · #hMktSec 노출 · 넘침 0 · 스크린샷 {res['pcShot']}",
          len(pc["rows"]) == 1 and sum(pc["rows"].values()) == 6 and "휴일에도 뛰는 해외가" in pc["cta"] and pc["mktHidden"] is False and pc["docW"] <= pc["inner"] + 1, pc["rows"])
    check(f"[{tag}] PC 헤더 칩 — 날씨 '도시+온도' · 한강 '한강수온 6.5°C'(hg-full) · 짧은 라벨 숨김",
          pc["wxCity"] != "none" and re.search(r"(서울|대구|부산|인천|대전|광주|울산|창원|제주).*\d+°", pc["wx"]) is not None
          and pc["hgFull"] != "none" and pc["hgShort"] == "none" and "한강수온" in pc["hg"] and "°C" in pc["hg"].replace(" ", ""), {"wx": pc["wx"], "hg": pc["hg"]})
    lazy_req = [u for u in reqs if any(k in u for k in ["ml_quote_game", "ml_lotto_game", "ml_paper_trade", "ml_stress_game", "ml_why_moved", "ml_company_info", "ml_portfolio", "ml_stock_brief"])]
    check(f"[{tag}] PC 첫 로드 — lazy 모듈 요청 0 (AI 영상은 데스크톱이라 자동 로드 허용)", len(lazy_req) == 0, lazy_req[:3])
    res["errs"] = errs
    check(f"[{tag}] PC pageerror 0", len(errs) == 0, errs[:2])
    await ctx.close()
    return res


async def run(args):
    static_checks()
    api_checks(args.live)
    base = SITE if args.live else f"http://127.0.0.1:{PORT}"
    if not args.live:
        serve()
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--no-sandbox", "--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        try:
            if args.live:
                res = await mobile_suite(browser, base + "/?qa=v41270live", "LIVE")
                res["pc"] = await pc_suite(browser, base + "/?qa=v41270livepc", "LIVE")
                with open(os.path.join(ROOT, "v41270-live-report.json"), "w", encoding="utf-8") as f:
                    json.dump({"pass": len(PASS), "fail": len(FAIL), "passed": PASS, "failed": FAIL, "extra": EXTRA}, f, ensure_ascii=False, indent=1)
            else:
                res = await mobile_suite(browser, base + "/index.html?qa=v41270local", "LOCAL")
                res["pc"] = await pc_suite(browser, base + "/index.html?qa=v41270localpc", "LOCAL")
                with open(os.path.join(ROOT, "v41270-local-report.json"), "w", encoding="utf-8") as f:
                    json.dump({"pass": len(PASS), "fail": len(FAIL), "passed": PASS, "failed": FAIL, "extra": EXTRA}, f, ensure_ascii=False, indent=1)
        finally:
            await browser.close()
    print(f"\n=== PASS {len(PASS)} / FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED:")
        for x in FAIL:
            print(" -", x)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    raise SystemExit(asyncio.run(run(a)))

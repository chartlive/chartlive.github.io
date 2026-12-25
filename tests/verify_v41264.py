#!/usr/bin/env python3
"""v4.12.64 검수 — 📑 종목 핵심 요약표(52주 게이지·2열 지표·목표가 괴리·배당 계산) · 용어 ⓘ 팝오버 · 4탭 상세(차트|AI 분석|수급·공매도|기업·재무)
 + AI 카드 가격 헤더 동기화 · 시가총액 목록값 우선 · 반도체 현물가(DRAMeXchange) 차트(현재가 점 밀착·고점/저점 마커·요약줄)
 + (urgent) 원/달러 1분봉 CNBC 유령 꼬리 제거 · 전체화면 헤더 중복 📷 제거

 1) 정적
    · index.html ?v=4.12.64 전면 · verLine v4.12.64 · 4.12.63 잔존 0 · #dramSum
    · sw.js ml-v4.12.64 · SHELL ?v=4.12.64 · 체인지로그 v4.12.64
    · app.js VERSION v4.12.64 · sheetTabsFor/setSheetTab/syncSheetSticky · d-tabs·d-pane 템플릿
      · renderSheetSummary(52주 게이지·2열 지표·목표가 괴리·배당 100만원 계산·시총 목록값 우선)
      · sheetTermInfo 11개 용어(그 종목 실제 숫자 예시) · termPopEl/closeTermPop · Escape·바깥 탭 닫기
      · syncSheetLive · MLStockBrief.syncQuote · fxFixPhantomWicks(FX 유령 꼬리) · updateFsHead 중복 fs-cap 0
      · drawDramChart(padR 54 · 고점/저점 마커 · #dramSum 요약줄)
    · styles.css v4.12.64 블록(.d-tabs · .d-pane[hidden] · .dsum · .termpop · .dram-sum · PC 2열)
    · ml_stock_brief.js v1.1.1(syncQuote · pxHtml · data-mlbr-up · liveCap) · ml_company_info.js v1.0.1(repaint · 배당일/배당락일/액면분할)
    · v480_widgets.js 4.12.64 · 패치노트 v4.12.64 4개국어 · 금지어 0 · NOTICE_LATEST 4.12.64
    · ml_xmas.js 상단 리본 문구 그대로 · 워커 v1.10.15 유지(무변경) · 새 JS 파일 없음
 2) Cloudflare 라우트 — 58 그대로
 3) 로컬(--local) — 127.0.0.1:8996 · 390×844 + 1440×900 · 스크린샷 v41264-local-*.png
 4) 라이브(--live, https://marketlive.kr)
    · ?v=4.12.64 200 · sw ml-v4.12.64 · SSE mode sse · CF <= 4건/분 · 리본 문구 그대로
    · 삼성전자 — 4탭(기본=차트) · 1줄 하이라이트(시총·PER·배당률) · 요약 카드(52주 중 하위 27% · 저점 111,600원/380,000원 고점 ·
      PER 5.78배 · 추정PER 4.06배 · PBR 1.98배 · 배당수익률 3.27% · 외인소진율 45.56% · 목표주가 460,000원 +150.1% ·
      100만 원 투자 시 연 약 32,700원) · PER ⓘ 실제 숫자 설명·바깥 탭/Esc/✕ 닫기
      · 탭 전환: AI 분석(AI 카드 가격 == 헤더) · 수급·공매도(캔버스 폭 정상) · 기업·재무(차트 재그리기) · 차트 복귀(캔버스 재그리기)
    · NVDA — 3탭(수급 탭 없음) · 배당일 2026.12.23 · 배당락일 2026.12.02 · 액면분할 1:10 분할 · 헤더 가격 == AI 카드 가격
    · DRAM DDR4 16Gb 1년 — 요약줄 '기간 고점 $… (날짜) · 저점 $… (날짜) · 고점 대비 -x.x%'
    · 원/달러 1분 — 유령 꼬리 0(고점 1336.79 반복 0 · 1.5 넘는 꼬리 0) · 전체화면 헤더 중복 📷 0 · 확대 캡처 1개
    · PC 1440×900 도킹 상세 2열(차트 | 요약 카드) · JS 예외 0 · 자사 4xx 0
    · 스크린샷: v41264-live-samsung-chart-tab.png · v41264-live-samsung-tooltip.png · v41264-live-samsung-ai-tab.png
              · v41264-live-samsung-flow-tab.png · v41264-live-samsung-company-tab.png · v41264-live-nvda-3tabs.png
              · v41264-live-dram-chart.png · v41264-live-usdkrw-1m.png · v41264-live-pc-detail.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41264.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41264.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41264.py --live
"""
# NOTE(v4.12.76): 종목 상세의 'AI 분석' 탭은 v4.12.76 에서 없어지고 헤더 [🤖 AI 분석] 버튼 → 모달 #aiBd 로 옮겨졌다. 기본 탭은 '종합'(2열 16칸). 이 스크립트의 4탭(AI 분석) 가정은 이력용이며 v4.12.76 검수는 tests/verify_v41276.py [C1~D2, E1] 를 본다.

import argparse, asyncio, datetime, functools, http.server, json, os, re, socketserver, threading, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
SITE = "https://marketlive.kr"
RT = "https://rt.marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
UA_PC = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
CF_ZONE = "8f0a96edd805f9bb29ed1eadeedbe25d"
PORT = 8996
PASS, FAIL, NOTES, EXTRA = [], [], [], {}
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
    return ok


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def http_get(url, timeout=40, raw=False, headers=None):
    req = urllib.request.Request(url, headers=headers or {"user-agent": "ml-verify-v41264", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            b = f.read()
            return f.status, (b if raw else b.decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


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


def path_dist(win):
    dist = {}
    for (_, u) in win:
        key = re.sub(r"^https?://[^/]+", "", u).split("?")[0]
        dist[key] = dist.get(key, 0) + 1
    return dict(sorted(dist.items(), key=lambda kv: -kv[1]))


BANNED = ["2초", "개통", "검수", "워커", "Cloudflare", "Worker", "no-script", "대니", "오라클"]


# ──────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────
def static_checks():
    idx = read("index.html"); sw = read("sw.js"); app = read("app.js"); css = read("styles.css")
    v4 = read("v480_widgets.js"); brf = read("ml_stock_brief.js"); wk = read("worker/index.js")
    xm = read("ml_xmas.js"); ci = read("ml_company_info.js")

    check("[1] index.html v4.12.64 — ?v=4.12.64 전면 · verLine v4.12.64 · 4.12.63 잔존 0 · #dramSum",
          "4.12.63" not in idx and 'id="verLine">v4.12.64<' in idx
          and "app.js?v=4.12.64" in idx and "styles.css?v=4.12.64" in idx
          and "ml_stock_brief.js?v=4.12.64" in idx and "ml_company_info.js?v=4.12.64" in idx
          and "ml_xmas.js?v=4.12.64" in idx and idx.count("?v=4.12.64") >= 36
          and 'id="dramSum"' in idx)
    check("[1] sw.js ml-v4.12.64 · SHELL ?v=4.12.64 · 체인지로그 v4.12.64 · 4.12.63 쿼리 0",
          "const VERSION = 'ml-v4.12.64';" in sw and "./app.js?v=4.12.64" in sw
          and "./ml_stock_brief.js?v=4.12.64" in sw and "./ml_company_info.js?v=4.12.64" in sw
          and "./ml_xmas.js?v=4.12.64" in sw and " * v4.12.64:" in sw and "?v=4.12.63" not in sw
          and "캐시 ml-v4.12.64" in sw)
    check("[1] app.js v4.12.64 · 4탭 — sheetTabsFor(국장 4 · 미장 3 · ETF/선물 수급) · setSheetTab · bindSheetTabs · syncSheetSticky",
          "const VERSION = 'v4.12.64';" in app
          and "function sheetTabsFor(it)" in app and "if (krFlow) out.push({ k: 'flow', lb: '수급·공매도' });" not in app
          and "if (it.src === 'nstk') out.push({ k: 'flow', lb: '수급·공매도' });" in app
          and "else if (it.id === 'kospi200f') out.push({ k: 'flow', lb: '수급' });" in app
          and "if (isStk) out.push({ k: 'company', lb: '기업·재무' });" in app
          and "function setSheetTab(k, silent)" in app and "function bindSheetTabs()" in app
          and "function syncSheetSticky()" in app and 'class="d-tabs" id="dTabs"' in app
          and 'data-pane="chart"' in app and 'data-pane="ai"' in app and 'data-pane="flow"' in app and 'data-pane="company"' in app
          and 'id="dKeyStrip"' in app and 'id="dHead"' in app)
    check("[1] app.js 핵심 요약 카드 — 52주 게이지(w52PillTxt) · 2열 지표 · 목표가 괴리 · 배당 100만 원 계산 · 시총 목록값 우선",
          "function renderSheetSummary(it)" in app and "function w52PillTxt(pos)" in app
          and "'52주 중 하위 '" in app and "'52주 중 상위 '" in app
          and "저점 ${escHtml(pricePlain(it, lo))}" in app and "${escHtml(pricePlain(it, hi))} 고점" in app
          and "목표주가 <b>${escHtml(tgt)}</b>" in app and "현재가 대비" in app
          and "100만 원 투자 시 연 약 <b>${Math.round(1000000 * divyN / 100).toLocaleString('en-US')}원</b>" in app
          and "$1,000 투자 시 연 약 <b>$${(1000 * divyN / 100).toFixed(2)}</b>" in app
          and "function sumCapTxt(it, model)" in app and "if (meta.capText) return meta.capText;" in app
          and "function syncSummaryLive(it, q)" in app and "function syncSheetLive(it, q)" in app
          and "cells.length % 2 === 1" in app and "class=\"dc wide\"" in app)
    check("[1] app.js 요약 지표 항목 — KR(외인소진율·추정PER·추정EPS·거래대금) · US(배당일·배당락일·업종·액면분할) · KR 배당락일 미조작",
          "sumCellHtml('추정PER', '추정PER', cnsPer, '증권사 예상')" in app
          and "sumCellHtml('추정EPS', '추정EPS', cnsEps, '증권사 예상')" in app
          and "sumCellHtml('배당일', '배당일', sumDotDate(dAt), '')" in app
          and "sumCellHtml('배당락일', '배당락일', sumDotDate(xAt), '')" in app
          and "sumCellHtml('액면분할', '', split," in app
          and "data-term=\"외인소진율\"" in app and "dc-bar" in app
          and "sumCellHtml('거래대금', '', valV, valS)" in app)
    check("[1] app.js 용어 ⓘ 팝오버 — sheetTermInfo 11용어(PER·추정PER·PBR·EPS·추정EPS·BPS·배당수익률·주당배당금·배당일·배당락일·외인소진율·목표주가·52w) · 바깥 탭/Esc/✕",
          all(s in app for s in ["case 'PER':", "case '추정PER':", "case 'PBR':", "case 'EPS':", "case '추정EPS':", "case 'BPS':",
                                  "case '배당수익률':", "case '주당배당금':", "case '배당일':", "case '배당락일':", "case '외인소진율':",
                                  "case '목표주가':", "case '52w':"])
          and "function termPopEl()" in app and "function closeTermPop()" in app and "function positionTermPop(anchor)" in app
          and "data-termclose" in app and "pointerdown" in app and "termPopOpen()" in app
          and "if (typeof termPopOpen === 'function' && termPopOpen()) { closeTermPop(); return; }" in app
          and "지금 ${info.name} 기준" in app and "data-term=\"" in app)
    check("[1] app.js AI 카드 가격 동기화 — syncSheetLive → MLStockBrief.syncQuote · liveCap ctx(목록 시총)",
          "if (host && window.MLStockBrief && MLStockBrief.syncQuote) { try { MLStockBrief.syncQuote(host, it, q); } catch (_) {} }" in app
          and "try { syncSheetLive(it, q); } catch (_) {}" in app
          and "liveCap: (function () { try { return sumCapTxt(it, { metricMap: {} }); } catch (_) { return ''; } })()," in app)
    check("[1] app.js 탭 전환 캔버스 재그리기 — 차트 복귀(syncChartHeight·drawChart) · 수급 캐시 재렌더 · 기업 MLCompanyInfo.repaint",
          "function sheetTabPaint(k)" in app and "if (SHEET_TAB.cur === 'chart' && CH.item && sheetOpen) { syncChartHeight(); updateChartLegend(); drawChart(); }" in app
          and "if (it.src === 'nstk') { loadStockTrend(it); loadStockShortSheet(it); }" in app
          and "MLCompanyInfo.repaint) MLCompanyInfo.repaint($('#dCompany'));" in app
          and "cv.__shRows = rows;" in app)
    check("[1] app.js 원/달러 1분봉 유령 꼬리 — fxFixPhantomWicks(FX_SPOT_SYMS · 반복값 · KRW= 첫 등장 1회) · cnbcRawBars 에서 적용",
          "const FX_SPOT_SYMS = new Set(['KRW=', 'JPY=', 'EUR=', 'CNY=', 'GBP=', 'AUD=', 'CAD=', 'CHF=', 'HKD=', 'SGD=', 'TWD=', 'THB=', 'VND=']);" in app
          and "function fxFixPhantomWicks(sym, bars)" in app
          and "rec.occ >= 3 && rec.far >= Math.max(3, rec.occ * 0.5) && (closeCnt.get(k) || 0) <= rec.occ * 0.15" in app
          and "const krwOneOff = String(sym || '').toUpperCase() === 'KRW=';" in app
          and "return fxFixPhantomWicks(sym, bars);" in app
          and "XAU=" not in app[app.index("const FX_SPOT_SYMS"):app.index("function fxFixPhantomWicks")])
    check("[1] app.js 전체화면 헤더 중복 📷 제거 — updateFsHead 에 fs-cap 0",
          app.count('class="fs-cap"') == 0 and "function updateFsHead()" in app
          and "v4.12.64 · 전체화면 헤더의 중복 📷 제거" in app)
    check("[1] app.js 반도체 현물가 차트 — padR 54 · 고점/저점 마커 · 현재가 알약(점 옆) · #dramSum 요약줄",
          "const padL = 40, padR = 54, top = 16, bottom = 18;" in app
          and "mark(hiI, P.light ? '#DC2626' : '#F87171', homeT('고점'))" in app
          and "mark(loI, P.light ? '#059669' : '#34D399', homeT('저점'))" in app
          and "const lx = xOf(n - 1), ly = Math.max(top + 9, Math.min(top + plotH - 4, yOf(last[1])));" in app
          and "const sumEl = $('#dramSum');" in app and "고점 대비 <b class=" in app)
    check("[1] styles.css v4.12.64 블록 — .d-tabs 고정 · .d-pane[hidden] · .dsum/.dc-grid/.d52 · .termpop · .dram-sum · PC 2열",
          ".d-tabs{" in css and "position:sticky; top:var(--dhead-h, 56px);" in css
          and ".d-pane[hidden]{ display:none !important; }" in css
          and ".dsum-card{" in css and ".dc-grid{" in css and ".d52-bar{" in css
          and ".termpop{" in css and ".dram-sum{" in css
          and '.d-pane[data-pane="chart"]{ display:grid; grid-template-columns:minmax(0,1.42fr) minmax(0,1fr);' in css)
    check("[1] ml_stock_brief.js v1.1.1 — syncQuote · pxHtml · data-mlbr-up · liveCap · 가격 헤더 동일 함수",
          "var VERSION = '1.1.1';" in brf and "function syncQuote(container, item, q)" in brf and "function pxHtml(m)" in brf
          and "container.__mlbrModel = model;" in brf and "data-mlbr-up" in brf and "ctx.liveCap" in brf
          and "syncQuote: syncQuote," in brf and "html += pxHtml(m);" in brf)
    check("[1] ml_company_info.js v1.0.1 — repaint 훅 · 배당일/배당락일/액면분할 수집",
          "var VERSION = '1.0.1';" in ci and "function repaint(host)" in ci and "host.__mlciPaint = paint;" in ci
          and "repaint: repaint," in ci and "dividendAt: 1, exDividendAt: 1, faceValueDivisionRate: 1" in ci)
    check("[1] v480_widgets.js 4.12.64 · 패치노트 v4.12.64 4개국어 · 금지어 0 · v4.12.63 유지",
          "const VERSION = '4.12.64';" in v4 and "const ASSET_V = '4.12.64';" in v4 and "const NOTICE_LATEST = '4.12.64';" in v4
          and '{"ver": "v4.12.64"' in v4 and v4.index('{"ver": "v4.12.64"') < v4.index('{"ver": "v4.12.63"'))
    seg = v4[v4.index('{"ver": "v4.12.64"'):v4.index('{"ver": "v4.12.63"')]
    check("[1] 패치노트 v4.12.64 — 4개국어 중첩 it · 금지어 0",
          '"it": [[' in seg and seg.count('", "') >= 3 and all(b not in seg for b in BANNED), [b for b in BANNED if b in seg])
    check("[1] ml_xmas.js 리본 문구 그대로 · 워커 v1.10.15 유지(무변경)",
          "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" in xm
          and "v: '1.10.15', site: '4.12.59'" in wk and "v1.10.15" in wk)


def cf_routes_check():
    tok = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not tok:
        NOTES.append("CLOUDFLARE_API_TOKEN 없음 — 라우트 검증 생략"); return
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/zones/{CF_ZONE}/workers/routes",
                                 headers={"Authorization": "Bearer " + tok})
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            d = json.load(f)
    except Exception as e:
        check("CF 라우트 조회", False, str(e)[:200]); return
    routes = d.get("result", [])
    pats = {x["pattern"] for x in routes}
    scripted = [(x["pattern"], x.get("script")) for x in routes if x.get("script")]
    nulls = [x for x in routes if not x.get("script")]
    need = ["marketlive.kr/luna_routine.js*", "marketlive.kr/ml_why_moved.js*", "marketlive.kr/ml_xmas.js*",
            "marketlive.kr/ml_rt_client.js*", "marketlive.kr/app.js*", "marketlive.kr/v480_widgets.js*"]
    check("[2] Cloudflare routes 58 = no-script 57 + marketlive.kr/* 1 · 새 JS 파일 없음(기존 라우트 그대로)",
          d.get("success") and len(routes) == 58 and len(nulls) == 57 and scripted == [("marketlive.kr/*", "marketlive-short-route")]
          and all(p in pats for p in need), {"count": len(routes), "null": len(nulls), "missing": [p for p in need if p not in pats]})


async def shot(pg, name, path=None, clip=None):
    p = path or os.path.join(OUT, name)
    for _ in range(4):
        try:
            if clip:
                await pg.screenshot(path=p, clip=clip)
            else:
                await pg.screenshot(path=p)
            if os.path.exists(p) and os.path.getsize(p) > 15000:
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(800)
    return False


async def scroll_to(pg, sel, offset=0):
    await pg.evaluate("""([sel, off]) => { const sc=document.querySelector('#sheetScroll'); const t=document.querySelector(sel);
        if (!sc || !t) return; const head=document.querySelector('#sheet .d-head');
        const d = t.getBoundingClientRect().top - (head ? head.getBoundingClientRect().bottom : 0); sc.scrollTop += d + off; }""", [sel, offset])
    await pg.wait_for_timeout(450)


async def open_samsung(pg, base):
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(1000)
    await pg.evaluate("() => { document.querySelector('[data-tab=\"stk\"]')?.click(); }")
    await wait_for(pg, "() => !!document.querySelector('#list [data-id=\"samsung\"]')", tries=70, gap=400)
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { const r=document.querySelector('#list [data-id=\"samsung\"]'); if (r) r.click(); }")
    await wait_for(pg, "() => !!(document.querySelector('#mlBriefSlot .mlbr'))", tries=50, gap=300)
    await wait_for(pg, "() => { const s=document.querySelector('#dSummary'); return s && !!s.querySelector('.dsum-card .dc-grid'); }", tries=70, gap=400)
    await wait_for(pg, "() => !!(CH.candles && CH.candles.length > 30)", tries=60, gap=400)
    await pg.wait_for_timeout(1400)


DETAIL_JS = r"""() => {
  const s = document.querySelector('#dSummary');
  const tabs = document.querySelector('#dTabs');
  return {
    tabLabels: tabs ? [...tabs.querySelectorAll('button')].map(b => b.innerText.trim()) : [],
    tabOn: tabs ? (tabs.querySelector('button.on') || {}).innerText : '',
    panesVisible: [...document.querySelectorAll('.d-pane')].filter(p => !p.hidden).map(p => p.dataset.pane),
    sumText: s ? s.innerText.replace(/\n/g, ' | ') : '',
    sumCells: s ? s.querySelectorAll('.dc').length : 0,
    gauge: s && s.querySelector('.dsum-52') ? s.querySelector('.dsum-52').innerText.replace(/\n/g, ' ') : '',
    gaugePill: (document.getElementById('dsumPos') || {}).textContent || '',
    terms: s ? [...s.querySelectorAll('[data-term]')].map(b => b.dataset.term) : [],
    strip: (document.querySelector('#dKeyStrip') || {}).innerText || '',
    stripHidden: (document.querySelector('#dKeyStrip') || {}).hidden,
    docW: document.documentElement.scrollWidth,
    sheetW: Math.round(document.querySelector('#sheet').getBoundingClientRect().width),
    tabsH: tabs ? Math.round(tabs.getBoundingClientRect().height) : 0,
    tabOverflow: tabs ? [...tabs.querySelectorAll('button')].filter(b => b.scrollWidth > b.clientWidth + 1).map(b => b.innerText) : [],
    capList: (krAll.meta['samsung'] || {}).capText || '',
    summaryHidden: s ? s.hidden : null
  };
}"""


async def run_mobile_suite(pg, prefix, shotdir, names, do_cf=False):
    """390×844 — 삼성전자 4탭·요약·ⓘ / NVDA / DRAM / 원달러 1분. do_cf=True 면 CF 요청/분도 잰다."""
    if do_cf:
        cf = []
        pg.on("request", lambda r: cf.append((time.time(), r.url)) if "chartlive-proxy.chartlive.workers.dev" in r.url else None)
        t_a = time.time()
        await pg.wait_for_timeout(60000)
        t_b = time.time()
        win = [(t, u) for (t, u) in cf if t_a <= t <= t_b]
        per_min = len(win) * 60.0 / max(1.0, (t_b - t_a))
        dist = path_dist(win)
        EXTRA["cf_60s"] = {"requests": len(win), "per_min": round(per_min, 1), "dist": dist}
        NOTES.append(f"live 60s CF = {len(win)}건 → {per_min:.1f}건/분 · dist={dist}")
        check(f"[3] CF 요청/분 — {per_min:.1f}건/분 (<= 4건/분)", per_min <= 4.0, {"per_min": round(per_min, 1), "dist": dist})

    # ── 상단 리본 ──
    rb = await pg.evaluate("() => { const r=document.getElementById('mlx-ribbon'); return r ? r.innerText.replace(/\\n/g,' | ') : ''; }")
    check("[3] 상단 리본 — '🔧 이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요' 그대로",
          "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" in rb and "🔧" in rb, rb[:120])

    # ── 삼성전자 ──
    await open_samsung(pg, None)
    await pg.evaluate("() => { const sc=document.querySelector('#sheetScroll'); if (sc) sc.scrollTop = 0; }")
    await pg.wait_for_timeout(700)
    info = await pg.evaluate(DETAIL_JS)
    EXTRA["samsung"] = info
    check("[3] 삼성전자 — 4탭(차트·AI 분석·수급·공매도·기업·재무) · 기본 탭=차트 · 390px 넘침 0 · 탭 글자 잘림 0",
          info["tabLabels"] == ["차트", "AI 분석", "수급·공매도", "기업·재무"] and info["tabOn"].strip() == "차트"
          and info["panesVisible"] == ["chart"] and info["docW"] <= 390 and not info["tabOverflow"],
          {"tabs": info["tabLabels"], "on": info["tabOn"], "docW": info["docW"], "ov": info["tabOverflow"]})
    st = info["sumText"]
    ok_sum = ("52주 중 하위 27%" in info["gaugePill"] and "저점 111,600원" in info["gauge"] and "380,000원 고점" in info["gauge"]
              and "PER" in st and "5.78배" in st and "추정PER" in st and "4.06배" in st
              and "PBR" in st and "1.98배" in st and "BPS" in st and "92,903원" in st
              and "EPS" in st and "31,809원" in st and "추정EPS" in st and "45,205원" in st
              and "배당수익률" in st and "3.27%" in st and "2025.12 기준" in st and "5,913원" in st
              and "외인소진율" in st and "45.56%" in st and "거래대금" in st and info["sumCells"] >= 11)
    check("[3] 삼성전자 — 핵심 요약 카드: 52주 게이지(하위 27% · 저점 111,600원 · 380,000원 고점) + 2열 지표 11칸 + 기준 연월",
          ok_sum, {"gauge": info["gauge"][:120], "cells": info["sumCells"], "sum": st[:240]})
    check("[3] 삼성전자 — 직관 해석 2줄: 목표주가 460,000원 · 현재가 대비 +150.1% / 배당률 3.27% → 100만 원 투자 시 연 약 32,700원 (세전)",
          "목표주가 460,000원" in st and "현재가 대비 +150.1%" in st and "100만 원 투자 시 연 약 32,700원" in st and "(세전)" in st,
          st[-160:])
    cap_list = info["capList"]
    check("[3] 삼성전자 — 가격 헤더 아래 1줄 하이라이트(시총·PER·배당률) · 시총은 목록 신선값 우선(1,073조 아님)",
          info["stripHidden"] is False and "PER" in info["strip"] and "5.78배" in info["strip"] and "3.27%" in info["strip"]
          and cap_list and cap_list in info["strip"] and "1075조" in info["strip"] and "1,073조" not in info["strip"],
          {"strip": info["strip"][:120], "capList": cap_list})
    check("[3] 삼성전자 — 용어 ⓘ 11개(PER·추정PER·PBR·BPS·EPS·추정EPS·배당수익률·주당배당금·외인소진율·목표주가·52w)",
          all(t in info["terms"] for t in ["PER", "추정PER", "PBR", "BPS", "EPS", "추정EPS", "배당수익률", "주당배당금", "외인소진율", "목표주가", "52w"]),
          info["terms"])

    # chart-tab screenshot — 차트 아래 요약 카드(52주 게이지)까지 한 장에 보이도록 스크롤 조정
    await scroll_to(pg, "#dSummary", -372)
    await pg.wait_for_timeout(400)
    ok1 = await shot(pg, names["chart"], os.path.join(shotdir, names["chart"]))
    check("[3] 스크린샷 " + names["chart"] + " 저장", ok1)

    # ⓘ PER 팝오버
    await scroll_to(pg, "#dSummary", -150)
    await pg.evaluate("() => { const b=document.querySelector('#dSummary [data-term=\"PER\"]'); if (b) b.click(); }")
    await pg.wait_for_timeout(550)
    tip = await pg.evaluate("""() => { const el=document.getElementById('termPop'); if (!el || el.hidden) return null;
        const r=el.getBoundingClientRect(); return { t: el.innerText.replace(/\\n/g,' | '), x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), vh: innerHeight, vw: innerWidth }; }""")
    EXTRA["tooltip_PER"] = tip
    ok_tip = bool(tip) and "PER · 주가수익비율" in tip["t"] and "5.78배" in tip["t"] and "5.8년" in tip["t"] \
        and "지금 삼성전자 기준" in tip["t"] and "2026.09 실적 기준" in tip["t"] \
        and tip["y"] >= 0 and tip["y"] + tip["h"] <= tip["vh"] and tip["x"] >= 0 and tip["x"] + tip["w"] <= tip["vw"]
    check("[3] 삼성전자 PER ⓘ — 실제 숫자로 설명(5.78배 → 약 5.8년 · 2026.09 실적 기준) · 화면 안에 온전히 표시",
          ok_tip, tip)
    ok2 = await shot(pg, names["tooltip"], os.path.join(shotdir, names["tooltip"]))
    check("[3] 스크린샷 " + names["tooltip"] + " 저장", ok2)
    # 닫기: 시트 안이지만 팝오버 바깥인 곳(헤더 제목 영역)을 탭
    await pg.mouse.click(200, 130)
    await pg.wait_for_timeout(260)
    hid1 = await pg.evaluate("() => { const e=document.getElementById('termPop'); return e ? e.hidden : true; }")
    open_sheet1 = await pg.evaluate("() => sheetOpen")
    # 다시 열고 Escape
    await pg.evaluate("() => { document.querySelector('#dSummary [data-term=\"배당수익률\"]').click(); }")
    await pg.wait_for_timeout(350)
    tipd = await pg.evaluate("() => (document.getElementById('termPop')||{}).innerText || ''")
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(260)
    hid2 = await pg.evaluate("() => { const e=document.getElementById('termPop'); return e ? e.hidden : true; }")
    open_sheet2 = await pg.evaluate("() => sheetOpen")
    # 다시 열고 ✕
    await pg.evaluate("() => { document.querySelector('#dSummary [data-term=\"52w\"]').click(); }")
    await pg.wait_for_timeout(350)
    tip52 = await pg.evaluate("() => (document.getElementById('termPop')||{}).innerText || ''")
    await pg.evaluate("() => document.querySelector('#termPop [data-termclose]').click()")
    await pg.wait_for_timeout(240)
    hid3 = await pg.evaluate("() => { const e=document.getElementById('termPop'); return e ? e.hidden : true; }")
    check("[3] ⓘ 팝오버 닫기 — 바깥 탭 ✓ · Escape ✓(시트는 유지) · ✕ ✓  |  배당수익률·52주 위치 예시도 실제 숫자",
          hid1 and hid2 and open_sheet1 and open_sheet2 and hid3
          and "100만 원 투자하면 1년에 배당을 약 32,700원" in tipd
          and "52주 저점 111,600원과 고점 380,000원 사이에서 하위 27%" in tip52,
          {"hid": [hid1, hid2, hid3], "sheetOpen": [open_sheet1, open_sheet2], "div": tipd[-140:], "w52": tip52[-120:]})

    # 탭 전환 — AI 분석
    await pg.evaluate("() => document.querySelector('[data-dtab=\"ai\"]').click()")
    await pg.wait_for_timeout(900)
    ai = await pg.evaluate("""() => ({ vis: [...document.querySelectorAll('.d-pane')].filter(p=>!p.hidden).map(p=>p.dataset.pane),
        on: (document.querySelector('#dTabs button.on')||{}).innerText,
        txt: (document.querySelector('#mlBriefSlot')||{}).innerText?.replace(/\\n/g,' | ').slice(0,220) || '',
        aiPx: (document.querySelector('#mlBriefSlot .mlbr-px')||{}).innerText?.replace(/\\n/g,' ') || '',
        hdrPx: ((document.querySelector('#dPrice .d-px')||{}).innerText || '').trim(),
        hdrPct: ((document.querySelector('#dPrice .d-chip em')||{}).innerText || '').trim(),
        aiPct: ((document.querySelector('#mlBriefSlot .mlbr-chg')||{}).innerText || '').trim(),
        aiCap: ((document.querySelector('#mlBriefSlot .mlbr-chip b')||{}).innerText || '').trim(),
        tabTop: Math.round(document.querySelector('#dTabs').getBoundingClientRect().top),
        headBottom: Math.round(document.querySelector('#sheet .d-head').getBoundingClientRect().bottom) })""")
    EXTRA["ai_tab"] = ai
    check("[3] AI 분석 탭 — 패널 표시 · 탭바가 헤더 바로 아래 고정 · AI 카드 가격/등락률 == 헤더 값(100% 일치) · 시총 목록값",
          ai["vis"] == ["ai"] and ai["on"].strip() == "AI 분석" and "종목 AI 분석" in ai["txt"]
          and ai["hdrPx"] and ai["hdrPx"] in ai["aiPx"] and ai["hdrPct"] and ai["hdrPct"] in ai["aiPct"]
          and abs(ai["tabTop"] - ai["headBottom"]) <= 6 and ai["aiCap"] == cap_list,
          {"aiPx": ai["aiPx"], "hdrPx": ai["hdrPx"], "hdrPct": ai["hdrPct"], "aiPct": ai["aiPct"], "aiCap": ai["aiCap"], "tab": [ai["tabTop"], ai["headBottom"]]})
    ok3 = await shot(pg, names["ai"], os.path.join(shotdir, names["ai"]))
    check("[3] 스크린샷 " + names["ai"] + " 저장", ok3)

    # 탭 전환 — 수급·공매도
    await pg.evaluate("() => document.querySelector('[data-dtab=\"flow\"]').click()")
    await wait_for(pg, "() => { const c=document.querySelector('#dTrendCv'); return c && c.width > 300; }", tries=30, gap=300)
    await pg.wait_for_timeout(1200)
    fl = await pg.evaluate("""() => ({ vis: [...document.querySelectorAll('.d-pane')].filter(p=>!p.hidden).map(p=>p.dataset.pane),
        trend: (c=>c?[c.width,c.height,Math.round(c.getBoundingClientRect().width)]:null)(document.querySelector('#dTrendCv')),
        short: (c=>c?[c.width,c.height,Math.round(c.getBoundingClientRect().width)]:null)(document.querySelector('#dShortCv')),
        trendTxt: (document.querySelector('#dTrend')||{}).innerText?.slice(0,60) || '',
        shortTxt: (document.querySelector('#dShort')||{}).innerText?.slice(0,60) || '',
        scrollW: document.querySelector('#sheetScroll').scrollWidth, clientW: document.querySelector('#sheetScroll').clientWidth })""")
    EXTRA["flow_tab"] = fl
    ok_fl = (fl["vis"] == ["flow"] and fl["trend"] and fl["trend"][0] >= 600 and fl["trend"][1] >= 200
             and fl["short"] and fl["short"][0] >= 600 and fl["short"][1] >= 180
             and "매매동향" in fl["trendTxt"] and "공매도" in fl["shortTxt"])
    check("[3] 수급·공매도 탭 — 투자자 매매동향 + 공매도 현황 표시 · 캔버스 폭이 숨김 폭(0/320)으로 찌그러지지 않음",
          ok_fl, {"trend": fl["trend"], "short": fl["short"], "ov": [fl["scrollW"], fl["clientW"]]})
    ok4 = await shot(pg, names["flow"], os.path.join(shotdir, names["flow"]))
    check("[3] 스크린샷 " + names["flow"] + " 저장", ok4)

    # 탭 전환 — 기업·재무
    await pg.evaluate("() => document.querySelector('[data-dtab=\"company\"]').click()")
    await wait_for(pg, "() => { const c=document.querySelector('#dCompany canvas.mlci-chart'); return c && c.width > 300; }", tries=30, gap=300)
    await pg.wait_for_timeout(900)
    co = await pg.evaluate("""() => ({ vis: [...document.querySelectorAll('.d-pane')].filter(p=>!p.hidden).map(p=>p.dataset.pane),
        cv: (c=>c?[c.width,c.height,Math.round(c.getBoundingClientRect().width)]:null)(document.querySelector('#dCompany canvas.mlci-chart')),
        txt: (document.querySelector('#dCompany')||{}).innerText?.slice(0,80) || '' })""")
    EXTRA["company_tab"] = co
    check("[3] 기업·재무 탭 — 기업 개요·재무 패널 · 차트 캔버스가 실제 폭으로 다시 그려짐(340 고정 아님)",
          co["vis"] == ["company"] and co["cv"] and co["cv"][0] >= 600 and "뭐 하는 회사" in co["txt"], co)
    ok5 = await shot(pg, names["company"], os.path.join(shotdir, names["company"]))
    check("[3] 스크린샷 " + names["company"] + " 저장", ok5)

    # 탭 전환 — 차트 복귀 (캔버스 재그리기)
    await pg.evaluate("() => document.querySelector('[data-dtab=\"chart\"]').click()")
    await pg.wait_for_timeout(900)
    ch = await pg.evaluate("""() => { const cv=document.querySelector('#chartCanvas'); const wrap=document.querySelector('#chartWrap');
        const g=cv.getContext('2d'); const d=g.getImageData(Math.round(cv.width*0.4), Math.round(cv.height*0.4), 24, 24).data;
        let nz=0; for (let i=0;i<d.length;i+=4) if (d[i+3]>8) nz++;
        return { vis: [...document.querySelectorAll('.d-pane')].filter(p=>!p.hidden).map(p=>p.dataset.pane),
          cv:[cv.width, cv.height], wrap:[Math.round(wrap.getBoundingClientRect().width), Math.round(wrap.getBoundingClientRect().height)], nz,
          legend: (document.querySelector('#chartLegend')||{}).innerText?.slice(0,60) || '',
          candles: CH.candles.length, range: CH.range };
      }""")
    EXTRA["chart_back"] = ch
    check("[3] 차트 탭 복귀 — 캔버스 크기 정상(90px 아님) · 차트 픽셀 그려짐 · 봉 유지 · 범례 표시",
          ch["vis"] == ["chart"] and ch["cv"][0] >= 600 and ch["wrap"][1] >= 180 and ch["nz"] > 0 and ch["candles"] > 20,
          {"cv": ch["cv"], "wrap": ch["wrap"], "nz": ch["nz"], "legend": ch["legend"][:40]})

    # 시트 닫고 NVDA
    await pg.evaluate("() => document.querySelector('#sheetClose')?.click()")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => { document.querySelector('[data-tab=\"stk\"]')?.click(); }")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => { const b=[...document.querySelectorAll('button')].filter(x=>/미장/.test(x.innerText) && x.offsetParent); if (b[0]) b[0].click(); }")
    await wait_for(pg, "() => !!document.querySelector('#list [data-id=\"nvda\"]')", tries=70, gap=400)
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => { const r=document.querySelector('#list [data-id=\"nvda\"]'); if (r) r.click(); }")
    await wait_for(pg, "() => !!(typeof CH !== 'undefined' && CH.item && CH.item.id === 'nvda')", tries=30, gap=300)
    await wait_for(pg, "() => { const s=document.querySelector('#dSummary'); return s && !!s.querySelector('.dsum-card .dc-grid'); }", tries=70, gap=400)
    await wait_for(pg, "() => !!(document.querySelector('#mlBriefSlot .mlbr'))", tries=30, gap=300)
    await pg.wait_for_timeout(2600)
    nv = await pg.evaluate("""() => ({ tabs: [...document.querySelectorAll('#dTabs button')].map(b=>b.innerText.trim()),
        flowTab: !!document.querySelector('#dTabs [data-dtab=\"flow\"]'),
        cells: [...document.querySelectorAll('#dSummary .dc')].map(c=>c.innerText.replace(/\\n/g,' ')),
        lines: [...document.querySelectorAll('#dSummary .dsum-line')].map(c=>c.innerText.replace(/\\n/g,' ')),
        gauge: (document.querySelector('#dSummary .dsum-52')||{}).innerText?.replace(/\\n/g,' ') || '',
        hdrPx: ((document.querySelector('#dPrice .d-px')||{}).innerText || '').trim(),
        hdrPct: ((document.querySelector('#dPrice .d-chip em')||{}).innerText || '').trim(),
        aiPx: ((document.querySelector('#mlBriefSlot .mlbr-px b')||{}).innerText || '').trim(),
        aiPct: ((document.querySelector('#mlBriefSlot .mlbr-chg')||{}).innerText || '').trim(),
        aiAll: (document.querySelector('#mlBriefSlot .mlbr-px')||{}).innerText?.replace(/\\n/g,' ') || '',
        docW: document.documentElement.scrollWidth })""")
    EXTRA["nvda"] = nv
    cells = nv["cells"]
    check("[3] NVDA — 3탭(차트·AI 분석·기업·재무, 수급 탭 없음) · 390px 넘침 0",
          nv["tabs"] == ["차트", "AI 분석", "기업·재무"] and not nv["flowTab"] and nv["docW"] <= 390, nv["tabs"])
    ok_nv = (any("배당일" in c and "2026.12.23" in c for c in cells)
             and any("배당락일" in c and "2026.12.02" in c for c in cells)
             and any("액면분할" in c and "1:10" in c for c in cells)
             and any("업종" in c and "반도체" in c for c in cells)
             and any("시가총액" in c and "$" in c for c in cells)
             and any("PER" in c and "15.01배" in c for c in cells)
             and any("배당수익률" in c and "0.74%" in c for c in cells)
             and any("목표주가" in c and "$225.29" in c and "현재가 대비 +" in c for c in nv["lines"])
             and any("$1,000 투자 시 연 약 $" in c for c in nv["lines"])
             and "$118.25" in nv["gauge"] and "$243.37" in nv["gauge"])
    check("[3] NVDA 요약 — 배당일 2026.12.23 · 배당락일 2026.12.02 · 액면분할 1:10 분할 · 업종 반도체 · 목표가 $225.29 · $1,000 배당 계산",
          ok_nv, {"cells": cells, "lines": nv["lines"], "gauge": nv["gauge"]})
    check("[3] NVDA — 헤더 가격·등락률 == AI 카드 가격·등락률 (v4.12.63 3센트 드리프트 해소)",
          nv["hdrPx"] and nv["hdrPx"] == nv["aiPx"] and nv["hdrPct"] and nv["hdrPct"] in nv["aiPct"],
          {"hdr": [nv["hdrPx"], nv["hdrPct"]], "ai": [nv["aiPx"], nv["aiPct"]], "all": nv["aiAll"]})
    await scroll_to(pg, "#dSummary", -70)
    ok6 = await shot(pg, names["nvda"], os.path.join(shotdir, names["nvda"]))
    check("[3] 스크린샷 " + names["nvda"] + " 저장", ok6)
    await pg.evaluate("() => document.querySelector('#sheetClose')?.click()")
    await pg.wait_for_timeout(600)

    # ── DRAM 현물가 (반도체 탭) ──
    await pg.evaluate("() => { document.querySelector('[data-tab=\"semi\"]')?.click(); }")
    okd = await wait_for(pg, "() => !!document.querySelector('#semiDram [data-dram=\"ddr4-16g-2gx8-3200\"]')", tries=50, gap=400)
    await pg.evaluate("() => document.querySelector('#semiDram [data-dram=\"ddr4-16g-2gx8-3200\"]').click()")
    await wait_for(pg, "() => !!(document.querySelector('#dramModal') && !document.querySelector('#dramModal').hidden && DRAM.cur)", tries=30, gap=300)
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => { const b=document.querySelector('#dramChips [data-drd=\"365\"]'); if (b) b.click(); }")
    await wait_for(pg, "() => !!(document.querySelector('#dramSum') && !document.querySelector('#dramSum').hidden && document.querySelector('#dramSum').innerText.length > 10)", tries=50, gap=400)
    await pg.wait_for_timeout(1800)
    dr = await pg.evaluate("""() => { const s=document.querySelector('#dramSum'); const cv=document.querySelector('#dramCv');
        const pts=DRAM.cur ? DRAM.cur.pts : []; let hiI=0, loI=0;
        pts.forEach(([,v],i)=>{ if(v>pts[hiI][1]) hiI=i; if(v<pts[loI][1]) loI=i; });
        return { title: document.querySelector('#dramTitle').innerText, sum: s ? s.innerText.replace(/\\n/g,' ') : '', sumHidden: s ? s.hidden : null,
          sumH: s ? Math.round(s.getBoundingClientRect().height) : 0,
          n: pts.length, hi: pts.length?pts[hiI]:null, lo: pts.length?pts[loI]:null, last: pts.length?pts[pts.length-1]:null,
          days: DRAM.days, cv: cv ? [cv.width, cv.height] : null }; }""")
    EXTRA["dram"] = dr
    pr = dr["sum"]
    ok_dr = (okd and dr["days"] == 365 and dr["n"] >= 60 and not dr["sumHidden"]
             and re.search(r"고점 \$[\d.]+ \([\d.]+\)", pr) and re.search(r"저점 \$[\d.]+", pr)
             and re.search(r"고점 대비 [+-]?[\d.]+%", pr)
             and dr["sumH"] <= 26   # 한 줄
             and dr["hi"] and dr["lo"] and dr["hi"][1] > dr["last"][1] > dr["lo"][1])
    check("[3] DRAM DDR4 16Gb 1년 — 요약줄(고점·저점·고점 대비 %) 한 줄 · pts>=60 · cv 정상",
          ok_dr, {"sum": pr, "n": dr["n"], "hi": dr["hi"], "lo": dr["lo"], "h": dr["sumH"]})
    ok7 = await shot(pg, names["dram"], os.path.join(shotdir, names["dram"]))
    check("[3] 스크린샷 " + names["dram"] + " 저장", ok7)
    await pg.evaluate("() => document.querySelector('#dramClose')?.click()")
    await pg.wait_for_timeout(400)

    # ── 원/달러 1분봉 (유령 꼬리 + 전체화면 헤더) ──
    await pg.evaluate("() => openSheet('usdkrw')")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => setRange('1m')")
    okr = await wait_for(pg, "() => !!(typeof CH!=='undefined' && CH.item && CH.item.id==='usdkrw' && CH.range==='1m' && CH.candles && CH.candles.length > 200)", tries=70, gap=500)
    await pg.wait_for_timeout(1200)
    fx = await pg.evaluate("""() => { const cs=CH.candles||[];
        const comb=cs.filter(c=>c.h-Math.max(c.o,c.c)>1.5).length;
        const combL=cs.filter(c=>Math.min(c.o,c.c)-c.l>1.5).length;
        const badH=cs.filter(c=>Math.abs(c.h-1336.79)<1e-6).length;
        const top=[...cs.map(c=>c.h)].sort((a,b)=>b-a).slice(0,3);
        const bot=[...cs.map(c=>c.l)].sort((a,b)=>a-b).slice(0,3);
        return { n: cs.length, comb, combL, badH, top, bot, src: (document.querySelector('#chartSrc')||{}).innerText,
          rng: (document.querySelector('#chartRange')||{}).innerText,
          tabs: !!document.querySelector('#dTabs'), sumHidden: (document.querySelector('#dSummary')||{}).hidden,
          stripHidden: (document.querySelector('#dKeyStrip')||{}).hidden, vis: [...document.querySelectorAll('.d-pane')].filter(p=>!p.hidden).map(p=>p.dataset.pane) }; }""")
    EXTRA["usdkrw_1m"] = fx
    ok_fx = (okr and fx["comb"] == 0 and fx["combL"] == 0 and fx["badH"] == 0
             and fx["top"][0] < 1350 and fx["bot"][0] > 1300 and fx["n"] > 200
             and not fx["tabs"] and fx["sumHidden"] and fx["stripHidden"] and fx["vis"] == ["chart"])
    check("[3] 원/달러 1분봉 — 유령 꼬리 0(1,336.79 반복 0 · 1.5 초과 꼬리 0) · 실제 변동 폭 유지 · 탭바 없는 차트 전용 시트",
          ok_fx, {k: fx[k] for k in ("n", "comb", "combL", "badH", "top", "bot", "src", "rng")})
    # 전체화면(세로 확대) 헤더 — 중복 📷 0
    await pg.evaluate("() => document.querySelector('#chartPort')?.click()")
    await pg.wait_for_timeout(900)
    fsf = await pg.evaluate("""() => ({ on: land.on, mode: land.mode,
        fsCap: document.querySelectorAll('#landPort .fs-cap').length,
        head: (document.querySelector('#fsHeadPort')||{}).innerText.replace(/\\n/g,' '),
        headH: Math.round(document.querySelector('#fsHeadPort').getBoundingClientRect().height),
        closeR: (r=>[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)])(document.querySelector('#portClose').getBoundingClientRect()),
        camBtns: document.querySelectorAll('#landPort [data-cap=\"chart\"]').length,
        camR: (el=>{ const r=el.getBoundingClientRect(); return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]; })(document.querySelector('#landPort [data-cap=\"chart\"]')) })""")
    EXTRA["usdkrw_fs"] = fsf
    check("[3] 원/달러 전체화면 헤더 — 중복 📷 0(fs-cap 제거) · 헤더 한 줄(h<=44) · 캡처 버튼은 차트 상단 줄에 1개 · ✕ 버튼과 겹침 0",
          fsf["on"] and fsf["fsCap"] == 0 and fsf["camBtns"] == 1 and fsf["headH"] <= 44
          and "원/달러" in fsf["head"] and fsf["camR"][1] >= fsf["closeR"][1] + fsf["closeR"][3] - 2,
          fsf)
    ok8 = await shot(pg, names["usdkrw"], os.path.join(shotdir, names["usdkrw"]))
    check("[3] 스크린샷 " + names["usdkrw"] + " 저장 (꼬리 수정 + 헤더 정리 한 장)", ok8)
    await pg.evaluate("() => closeChartFull && closeChartFull()")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => document.querySelector('#sheetClose')?.click()")
    await pg.wait_for_timeout(500)


async def local_checks():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{PORT}/index.html"
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
            pg = await ctx.new_page()
            errs, bad = [], []
            pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
            pg.on("response", lambda r: bad.append((r.status, r.url[-60:])) if r.status >= 400 and r.url.startswith(f"http://127.0.0.1:{PORT}") else None)
            await pg.goto(base + "?cb=v41264-local-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
            await wait_for(pg, "() => !!(window.__ml && window.ML_RT && window.ML_V480 && window.MLStockBrief && window.MLCompanyInfo)", tries=90, gap=400)
            await pg.wait_for_timeout(2500)
            names = {"chart": "v41264-local-samsung-chart-tab.png", "tooltip": "v41264-local-samsung-tooltip.png",
                     "ai": "v41264-local-samsung-ai-tab.png", "flow": "v41264-local-samsung-flow-tab.png",
                     "company": "v41264-local-samsung-company-tab.png", "nvda": "v41264-local-nvda-3tabs.png",
                     "dram": "v41264-local-dram-chart.png", "usdkrw": "v41264-local-usdkrw-1m.png"}
            await run_mobile_suite(pg, "local", OUT, names, do_cf=False)
            check("[3] 로컬 JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:4], "bad": bad[:4]})
            await ctx.close()

            # PC 1440×900
            ctx2 = await b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, user_agent=UA_PC)
            pg2 = await ctx2.new_page()
            e2 = []
            pg2.on("pageerror", lambda e: e2.append(str(e)[:200]))
            await pg2.goto(base + "?cb=v41264-localpc-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
            await wait_for(pg2, "() => !!(window.__ml && window.MLCompanyInfo && window.MLStockBrief)", tries=90, gap=400)
            await pg2.wait_for_timeout(1500)
            await open_samsung(pg2, None)
            pc = await pg2.evaluate("""() => { const pane=document.querySelector('.d-pane[data-pane=\"chart\"]');
                return { sheet:(r=>[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)])(document.querySelector('#sheet').getBoundingClientRect()),
                  cols: getComputedStyle(pane).gridTemplateColumns, docW: document.documentElement.scrollWidth,
                  chartW: document.querySelector('#chartCanvas').width, sumW: Math.round(document.querySelector('#dSummary').getBoundingClientRect().width) }; }""")
            EXTRA["pc"] = pc
            check("[3] PC 1440×900 — 상세 2열(차트 | 요약 카드) · 넘침 0 · 차트·요약폭 정상",
                  len(pc["cols"].split()) == 2 and pc["docW"] <= 1440 and pc["chartW"] >= 400 and pc["sumW"] >= 220, pc)
            await shot(pg2, "v41264-local-pc-detail.png")
            await pg2.evaluate("() => document.querySelector('[data-dtab=\"ai\"]').click()")
            await pg2.wait_for_timeout(800)
            await shot(pg2, "v41264-local-pc-ai.png")
            await pg2.evaluate("() => document.querySelector('[data-dtab=\"chart\"]').click()")
            await pg2.wait_for_timeout(800)
            check("[3] PC JS 예외 0", len(e2) == 0, e2[:4])
            await ctx2.close()
            await b.close()
    finally:
        httpd.shutdown()


# ──────────────────────────────────────────────
# 4) 라이브 검증
# ──────────────────────────────────────────────
async def live_checks():
    ist, ihtml = http_get(SITE + "/index.html", timeout=40)
    check("[3] index.html 라이브 — ?v=4.12.64 · verLine v4.12.64 · 4.12.63 0",
          ist == 200 and "?v=4.12.64" in ihtml and 'id="verLine">v4.12.64<' in ihtml
          and 'verLine">v4.12.63' not in ihtml and "?v=4.12.63" not in ihtml, {"st": ist})
    sts = {}
    for f in ("app.js?v=4.12.64", "i18n-data.js?v=4.12.64", "ml_stock_brief.js?v=4.12.64", "styles.css?v=4.12.64",
              "v480_widgets.js?v=4.12.64", "ml_rt_client.js?v=4.12.64", "ml_xmas.js?v=4.12.64", "ml_company_info.js?v=4.12.64"):
        sts[f] = http_get(SITE + "/" + f, timeout=30)[0]
    check("[3] app.js·i18n-data.js·ml_stock_brief.js·styles.css·v480_widgets.js·ml_rt_client.js·ml_xmas.js·ml_company_info.js (?v=4.12.64) 라이브 200",
          all(v == 200 for v in sts.values()), sts)
    stw, swl = http_get(SITE + "/sw.js?cb=" + str(int(time.time())), timeout=30)
    check("[3] 라이브 sw.js(캐시버스트) ml-v4.12.64 · SHELL ./app.js?v=4.12.64",
          stw == 200 and "const VERSION = 'ml-v4.12.64'" in swl and "./app.js?v=4.12.64" in swl)

    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page()
        errs, bad = [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-70:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        await pg.goto(SITE + "/index.html?cb=v41264-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg, "() => !!(window.__ml && window.ML_RT && window.ML_V480 && window.MLStockBrief && window.MLCompanyInfo)", tries=90, gap=400)
        await wait_for(pg, "() => ML_RT.status().mode === 'sse' && ML_RT.status().alive", tries=60, gap=300)
        await pg.wait_for_timeout(3500)
        s0 = await pg.evaluate("() => ML_RT.status()")
        EXTRA["rt0"] = {k: s0.get(k) for k in ("v", "mode", "alive", "uslive", "url")}
        check("[3] SSE — mode sse · alive · Relay v2 uslive 구독",
              s0["mode"] == "sse" and s0["alive"] and s0["stats"]["hellos"] >= 1 and s0.get("uslive") is True,
              {"mode": s0["mode"], "uslive": s0.get("uslive")})

        names = {"chart": "v41264-live-samsung-chart-tab.png", "tooltip": "v41264-live-samsung-tooltip.png",
                 "ai": "v41264-live-samsung-ai-tab.png", "flow": "v41264-live-samsung-flow-tab.png",
                 "company": "v41264-live-samsung-company-tab.png", "nvda": "v41264-live-nvda-3tabs.png",
                 "dram": "v41264-live-dram-chart.png", "usdkrw": "v41264-live-usdkrw-1m.png"}
        await run_mobile_suite(pg, "live", OUT, names, do_cf=True)

        check("[3] 라이브 JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:4], "bad": bad[:4]})
        await ctx.close()

        # PC 1440×900 라이브
        ctx2 = await b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, user_agent=UA_PC)
        pg2 = await ctx2.new_page()
        e2, b2 = [], []
        pg2.on("pageerror", lambda e: e2.append(str(e)[:200]))
        pg2.on("response", lambda r: b2.append((r.status, r.url[-60:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        await pg2.goto(SITE + "/index.html?cb=v41264-pc-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg2, "() => !!(window.__ml && window.MLCompanyInfo && window.MLStockBrief)", tries=90, gap=400)
        await pg2.wait_for_timeout(1500)
        await open_samsung(pg2, None)
        await pg2.wait_for_timeout(1200)
        pc = await pg2.evaluate("""() => { const pane=document.querySelector('.d-pane[data-pane=\"chart\"]');
            return { sheet:(r=>[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)])(document.querySelector('#sheet').getBoundingClientRect()),
              cols: getComputedStyle(pane).gridTemplateColumns, docW: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight,
              chartW: document.querySelector('#chartCanvas').width, sumW: Math.round(document.querySelector('#dSummary').getBoundingClientRect().width),
              body: document.body.className }; }""")
        EXTRA["pc"] = pc
        ok_pc = await shot(pg2, "v41264-live-pc-detail.png")
        check("[3] PC 1440×900 — 도킹 상세 2열(차트 | 요약 카드) · 넘침 0 · 차트·요약폭 정상 · 스크린샷 저장",
              ok_pc and len(pc["cols"].split()) == 2 and pc["docW"] <= 1440 and pc["chartW"] >= 400 and pc["sumW"] >= 220, pc)
        check("[3] PC JS 예외 0 · 자사 4xx 0", len(e2) == 0 and len(b2) == 0, {"errs": e2[:3], "bad": b2[:3]})
        await ctx2.close()
        await b.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--no-routes", action="store_true")
    args = ap.parse_args()
    if args.live:
        asyncio.run(live_checks())
        tag = "live"
    else:
        static_checks()
        if not args.no_routes:
            cf_routes_check()
        if args.local:
            asyncio.run(local_checks())
        tag = "local"
    print(f"\n=== {tag}: PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED:", FAIL)
    out = {"tag": tag, "pass": PASS, "fail": FAIL, "notes": NOTES, "ts": int(time.time())}
    out.update(EXTRA)
    with open(os.path.join(ROOT, f"v41264-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())

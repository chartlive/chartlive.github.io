#!/usr/bin/env python3
"""v4.12.63 검수 — 🤖 종목 AI 분석 통일(왜 움직였나 제거 · 공매도 현황 내장 · 빈 주의할 점 숨김 · 소형 테마 필터)
 + 전수검사 P0(copyBtn · 옛 푸터 · rtyf 부제 중복 · KR/US 휴장일 가드 · fastTick CNBC 중복 폴링 차단)
 + Relay v2 직결(ExtendedMktQuote 프리·애프터 실시간 · uslive Hyperliquid 1초)

 1) 정적
    · index.html ?v=4.12.63 전면 · verLine v4.12.63 · 4.12.62 잔존 0
    · sw.js ml-v4.12.63 · SHELL ?v=4.12.63 · 체인지로그 v4.12.63
    · app.js VERSION v4.12.63 · mountSheetModules 왜 움직였나 제거 · stockShort 캡처 버튼 제거
      · ExtendedMktQuote(프리·애프터 기준=직전 정규장 종가 top.last) · overlayUsLive/rtApplyUsLive · ML_RT uslive 브리지
      · fastTick rtOk('us') 스킵 · listFootSrc(Ostium/인베스팅 · CNBC XAU=·XAG=) · cfdSubSrcTxt(rtyf 중복 제거)
      · KR/US 휴장일 가드(KR_HOLIDAYS · US_HOLIDAYS · marketState/futOpenNow/krStockOpen/krStatusSession/usExtBadge/nxtLive)
    · ml_rt_client.js v1.1.0 — uslive 선택 구독(probeV2) · STALE.uslive 8000 · CONFIRM_CH us
    · ml_stock_brief.js v1.1.0 — 🤖 종목 AI 분석 · 점수 없이 핵심 사실만 · 한눈에 요약 · 왜 움직였나 0
      · 공매도 현황(shortBarsHtml · shortZone · shortComment) · 소형 테마 필터(rank<=15 · total>=10) · 빈 주의할 점 숨김
    · v480_widgets.js 4.12.63 · copyBtn 4개국어 + 폴백 · 패치노트 v4.12.63(4개국어 중첩 · 금지어 0)
    · ml_xmas.js v1.2.2 · 상단 리본 문구 그대로 · 안내 모달 '왜 움직였나' 0 / '종목 AI 분석'
    · i18n-data.js 새 문구 4개국어 · worker/index.js v1.10.15 유지(미변경)
 2) Cloudflare 라우트 — 58 (새 JS 파일 없음)
 3) 라이브(https://marketlive.kr)
    · ?v=4.12.63 200 · sw ml-v4.12.63 · SSE mode sse · uslive 구독·프레임 · CF <= 4건/분 + CNBC 프록시 0건
    · 삼성전자 상세 — 제목 '종목 AI 분석' · '왜 움직였나' 0 · stockShort 캡처 0 · 공매도 현황 내장(평단·10일 평균·전일 대비·미니 막대)
      · 빈 '주의할 점' 제목 없음 · 제습기 0 · KIS 0 · 공유 이미지 1080×1350 저장
    · AI 증시비서 답변 copyBtn 원문 키 0 · 복사 버튼 '복사'
    · NVDA 프리마켓 — 실제 ExtendedMktQuote/uslive 가격(전일 종가 140.81 아님) · 등락률 기준 = 직전 정규장 종가
    · 선물 푸터(Ostium/인베스팅) · 원자재 푸터(CNBC XAU=·XAG=) · rtyf 부제 중복 없음
    · 12/25 휴장 가드(시계 모의) — 국장·국내선물 '휴장'
    · JS 예외 0 · 자사 4xx 0
    · 스크린샷: v41263-live-samsung-ai.png · v41263-live-samsung-share.png · v41263-live-ai-assistant.png
              · v41263-live-nvda-premarket.png · v41263-live-futures-footer.png (+ short·rtyf·holiday)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41263.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41263.py --live
"""
import argparse, asyncio, base64, datetime, json, os, re, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
SITE = "https://marketlive.kr"
RT = "https://rt.marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
CF_ZONE = "8f0a96edd805f9bb29ed1eadeedbe25d"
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
    req = urllib.request.Request(url, headers=headers or {"user-agent": "ml-verify-v41263", "cache-control": "no-cache"})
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


def cf_counter(page, store, pred=None):
    def on_req(r):
        try:
            u = r.url
            if pred and not pred(u):
                return
            store.append((time.time(), u))
        except Exception:
            pass
    page.on("request", on_req)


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
    idx = read("index.html"); sw = read("sw.js"); app = read("app.js")
    v4 = read("v480_widgets.js"); i18n = read("i18n-data.js"); css = read("styles.css")
    brf = read("ml_stock_brief.js"); wk = read("worker/index.js"); xm = read("ml_xmas.js"); rtc = read("ml_rt_client.js")

    check("[1] index.html v4.12.63 — ?v=4.12.63 전면 · verLine v4.12.63 · 4.12.62 잔존 0",
          "?v=4.12.62" not in idx and "4.12.62" not in idx and 'id="verLine">v4.12.63<' in idx
          and "app.js?v=4.12.63" in idx and "styles.css?v=4.12.63" in idx
          and "ml_stock_brief.js?v=4.12.63b" in idx and "ml_rt_client.js?v=4.12.63" in idx
          and "ml_xmas.js?v=4.12.63" in idx and idx.count("?v=4.12.63") >= 36)
    check("[1] sw.js ml-v4.12.63b · SHELL ?v=4.12.63(app·ml_rt_client·ml_xmas) · ml_stock_brief ?v=4.12.63b · 체인지로그 v4.12.63",
          "const VERSION = 'ml-v4.12.63b'" in sw and "./app.js?v=4.12.63" in sw
          and "./ml_stock_brief.js?v=4.12.63b" in sw and "./ml_rt_client.js?v=4.12.63" in sw
          and "./ml_xmas.js?v=4.12.63" in sw and " * v4.12.63:" in sw and "?v=4.12.62" not in sw
          and "캐시 ml-v4.12.63" in sw)
    check("[1] app.js v4.12.63 — mountSheetModules 왜 움직였나 마운트 제거 · stockShort 캡처 버튼 제거 · KRX 표기",
          "const VERSION = 'v4.12.63';" in app
          and "mlwmCardHost" not in app and "renderCard(wmHost" not in app
          and 'data-trcap="stockShort"' not in app
          and "한국거래소(KRX) · 공매도 거래 기준 · 비중 = 공매도 체결수량 ÷ 거래량" in app
          and "KIS 공매도 일별추이(거래 기준)" not in app)
    check("[1] app.js ExtendedMktQuote — 프리·애프터 기준 종가 = 직전 정규장 종가(top.last) · ext/prevOut · overlayUsLive",
          "q.ExtendedMktQuote" in app and "const regClose = p;" in app and "prevOut = regClose;" in app
          and "pcOut = (extP / regClose - 1) * 100;" in app and "ext: extOut, extP: extPxOut," in app
          and "function overlayUsLive(sym, id)" in app and "const RT_USLIVE = { quotes: {}, ts: 0 };" in app
          and "q.hl = 1;" in app and "function rtApplyUsLive(msg)" in app)
    check("[1] app.js fastTick — rtOk('us') 신선하면 CF CNBC 직접 폴링 스킵 · ML_RT uslive 브리지 등록",
          "if (rtOk('us')) {\n      fast.cnbcNext = now + 5000;" in app
          and "uslive: (m) => rtApplyUsLive(m)," in app)
    check("[1] app.js 푸터 — 선물(Ostium 실시간 / US 2000 인베스팅) · 원자재(CNBC XAU=·XAG=) · rtyf 부제 중복 제거",
          "미국 지수 선물추종(CFD) US 500·US TECH 100·US 30은 Ostium 실시간, US 2000은 인베스팅닷컴 CFD 기준이에요." in app
          and "원자재는 CNBC · 금·은 현물은 CNBC(XAU=·XAG=) 기준이에요." in app
          and "금·은은 gold-api 기준" not in app
          and "function cfdSubSrcTxt(it, q)" in app and "return `인베스팅 CFD · ${cfdTimeTxt(q)}`;" in app)
    check("[1] app.js KR/US 휴장일 가드 — 12/25·12/31(KR)·1/1 · marketState/futOpenNow/krStockOpen/krStatusSession/usExtBadge/nxtLive",
          "const KR_HOLIDAYS = new Set(['2026-12-25', '2026-12-31', '2027-01-01']);" in app
          and "const US_HOLIDAYS = new Set(['2026-12-25', '2027-01-01']);" in app
          and "function isKrHoliday(ms)" in app and "function isUsHoliday(ms)" in app
          and app.count("if (isKrHoliday()) return { on:false, label:'휴장', cls:'closed' };") >= 2
          and "if (isKrHoliday()) return '휴장';" in app
          and "if (isUsHoliday()) return { on:false, label:'휴장' + dt, cls:'closed' };" in app
          and "if (isUsHoliday()) return false;" in app
          and "return !isKrHoliday() && !t.weekend && t.mins >= 480 && t.mins < 1200;" in app
          and "function nxtLive(it) {\n  if (isKrHoliday()) return null;" in app
          and "if (isUsHoliday()) return { label: '휴장', cls: 'closed', title: '미국 증시 휴장일 — 마지막 정규장 종가 기준' };" in app)
    check("[1] ml_rt_client.js v1.1.0 — uslive 선택 구독(probeV2) · STALE.uslive 8000 · CONFIRM_CH us · 구 릴레이 폴백",
          "var VERSION = '1.1.0';" in rtc and "var CH_BASE = ['futures', 'inv', 'kr_stk', 'kr_idx', 'heat_kr', 'heat_us', 'us'];" in rtc
          and "function probeV2(cb)" in rtc and "uslive: 8000" in rtc
          and "var CONFIRM_CH = ['futures', 'inv', 'kr_stk', 'kr_idx', 'us'];" in rtc
          and "CH = CH_BASE.concat(['uslive']);" in rtc and "uslive: v2HasLive" in rtc)
    check("[1] ml_stock_brief.js v1.1.0 — '🤖 종목 AI 분석' · '점수 없이 핵심 사실만 · 한눈에 요약' · '왜 움직였나' 0 · KIS 0",
          "var VERSION = '1.1.0';" in brf
          and "<b>종목 AI 분석</b><small>점수 없이 핵심 사실만 · 한눈에 요약</small>" in brf
          and "sub: '🤖 종목 AI 분석 · 점수 없이 핵심 사실만 · 한눈에 요약'" in brf
          and "왜 움직였나" not in brf and "KIS" not in brf and "종목 브리핑" not in brf)
    check("[1] ml_stock_brief.js — 공매도 현황 내장(shortBarsHtml·shortZone·shortComment·평단 vs 현재가·10일 평균·%p) · 소형 테마 필터",
          "function shortBarsHtml(sh)" in brf and "function shortZone(price, avg)" in brf and "function shortComment(s)" in brf
          and "var THEME_TOP_RANK = 15, THEME_MIN_TOTAL = 10;" in brf and "function themeIsMajor(th)" in brf
          and "전일 ' + fmtShortPct(s.prevR) + ' → ' + fmtShortPct(s.rlim) + ' (' + fmtPp(s.chgPp) + ')'" in brf
          and "공매도 평단 <b>" in brf and "공매도 손실 구간" in brf and "공매도 이익 구간" in brf
          and "한국거래소(KRX) · 공매도 거래 기준" in brf and 'data-mlbr-sec="short"' in brf
          and "if (risks.length) {\n      html += '<div class=\"mlbr-fact-h risk\">주의할 점" in brf
          and "if (L.risks.length) {" in brf and "if (L.pros.length) {" in brf)
    check("[1] v480_widgets.js — 4.12.63 상수 · copyBtn 4개국어 키 + 폴백",
          "const VERSION = '4.12.63';" in v4 and "const ASSET_V = '4.12.63';" in v4 and "const NOTICE_LATEST = '4.12.63';" in v4
          and "copyBtn: ['복사', 'Copy', '复制', 'コピー']," in v4
          and "const _cbLbl = T('copyBtn'); const copyLbl = (_cbLbl && _cbLbl !== 'copyBtn') ? _cbLbl : T('복사');" in v4
          and "📋 ${esc(copyLbl)}</button>" in v4)
    seg = v4[v4.index('{"ver": "v4.12.63"'):v4.index('{"ver": "v4.12.62"')]
    check("[1] 패치노트 v4.12.63 — 4개국어 중첩 it 배열 · 금지어 0 · v4.12.62 유지",
          '{"ver": "v4.12.63"' in v4 and v4.index('{"ver": "v4.12.63"') < v4.index('{"ver": "v4.12.62"')
          and '"it": [[' in seg and seg.count('", "') >= 3
          and all(b not in seg for b in BANNED) and '{"ver": "v4.12.62"' in v4)
    check("[1] ml_xmas.js v1.2.2 — 상단 리본 문구 그대로 · 안내 모달 '왜 움직였나' 0 · '종목 AI 분석'",
          "var VERSION = '1.2.2';" in xm
          and "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" in xm
          and "왜 움직였나" not in xm and "['🤖', '종목 AI 분석'" in xm)
    check("[1] i18n-data.js — v4.12.63 새 문구 4개국어(종목 AI 분석 · 공매도 현황 · KRX 기준 등)",
          "['종목 AI 분석', 'Stock AI Analysis', '个股 AI 分析', '銘柄AI分析']," in i18n
          and "['점수 없이 핵심 사실만 · 한눈에 요약', 'Just the key facts, no score · at a glance', '不要评分，只看核心事实 · 一目了然', '点数なしで要点だけ・ひと目で要約']," in i18n
          and "['공매도 현황', 'Short-selling status', '卖空现况', '空売り状況']," in i18n
          and "['한국거래소(KRX) · 공매도 거래 기준', 'KRX · based on short-sale trades', '韩国交易所(KRX) · 卖空成交基准', '韓国取引所(KRX)・空売り取引基準']," in i18n
          and "['공매도 손실 구간', 'Shorts in the red', '卖空亏损区间', '空売り損失圏']," in i18n)
    check("[1] 워커 변경 없음 — v1.10.15 / site 4.12.59 유지",
          "v: '1.10.15', site: '4.12.59'" in wk and "v1.10.15" in wk)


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


# ──────────────────────────────────────────────
# 2) 라이브 검증
# ──────────────────────────────────────────────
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


async def scroll_title(pg, sel):
    await pg.evaluate("""(sel) => { const sc=document.querySelector('#sheetScroll'); const t=document.querySelector(sel); const head=document.querySelector('#sheet .d-head');
        if (!sc || !t) return; t.scrollIntoView({block:'start'});
        const d = t.getBoundingClientRect().top - (head ? head.getBoundingClientRect().bottom : 0) - 10; sc.scrollTop += d; }""", sel)
    await pg.wait_for_timeout(500)


def relay_nvda():
    try:
        _, s = http_get(RT + "/snapshot?ch=us,uslive", timeout=15)
        j = json.loads(s)
        us = j["channels"]["us"]["data"]["FormattedQuoteResult"]["FormattedQuote"]
        top = next((q for q in us if q.get("symbol") == "NVDA"), None)
        live = j["channels"]["uslive"]["data"]["items"]
        hl = next((x for x in live if x.get("sym") == "NVDA"), None)
        return {"top": top, "hl": hl}
    except Exception as e:
        return {"err": str(e)}


async def live_checks():
    ist, ihtml = http_get(SITE + "/index.html", timeout=40)
    check("[3] index.html 라이브 — ?v=4.12.63 · verLine v4.12.63 · 4.12.62 0",
          ist == 200 and "?v=4.12.63" in ihtml and 'id="verLine">v4.12.63<' in ihtml
          and 'verLine">v4.12.62' not in ihtml and "?v=4.12.62" not in ihtml, {"st": ist})
    sts = {}
    for f in ("app.js?v=4.12.63", "i18n-data.js?v=4.12.63", "ml_stock_brief.js?v=4.12.63b", "styles.css?v=4.12.63",
              "v480_widgets.js?v=4.12.63", "ml_rt_client.js?v=4.12.63", "ml_xmas.js?v=4.12.63"):
        sts[f] = http_get(SITE + "/" + f, timeout=30)[0]
    check("[3] app.js·i18n-data.js·ml_stock_brief.js·styles.css·v480_widgets.js·ml_rt_client.js·ml_xmas.js (?v=4.12.63) 라이브 200",
          all(v == 200 for v in sts.values()), sts)
    stw, swl = http_get(SITE + "/sw.js?cb=" + str(int(time.time())), timeout=30)
    check("[3] 라이브 sw.js(캐시버스트) ml-v4.12.63b · SHELL ./app.js?v=4.12.63",
          stw == 200 and "const VERSION = 'ml-v4.12.63b'" in swl and "./app.js?v=4.12.63" in swl)

    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page()
        errs, bad, cf = [], [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-70:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        cf_counter(pg, cf, lambda u: "chartlive-proxy.chartlive.workers.dev" in u)
        await pg.goto(SITE + "/index.html?cb=v41263-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg, "() => !!(window.__ml && window.ML_RT && window.ML_V480 && window.MLStockBrief && window.MLWhyMoved && window.MLCompanyInfo)", tries=90, gap=400)
        await wait_for(pg, "() => ML_RT.status().mode === 'sse' && ML_RT.status().alive", tries=60, gap=300)
        await pg.wait_for_timeout(4500)
        s0 = await pg.evaluate("() => ML_RT.status()")
        EXTRA["rt0"] = {k: s0.get(k) for k in ("v", "mode", "alive", "uslive", "ch", "url", "fresh", "lastChAgeMs")}
        check("[3] SSE — mode sse · alive · Relay v2 uslive 구독(url ch=...us,uslive)",
              s0["mode"] == "sse" and s0["alive"] and s0["stats"]["hellos"] >= 1
              and s0.get("uslive") is True and "uslive" in (s0.get("url") or "")
              and s0["url"].startswith(RT + "/stream?ch=futures,inv,kr_stk,kr_idx,heat_kr,heat_us,us,uslive"),
              {"mode": s0["mode"], "url": s0["url"], "uslive": s0.get("uslive")})
        await pg.wait_for_timeout(6000)
        s1 = await pg.evaluate("() => ML_RT.status()")
        EXTRA["rt1"] = {"byCh": s1["stats"]["byCh"], "fresh": s1["fresh"]}
        check("[3] uslive 프레임 수신(1초틱) · us 프레임 수신 · fresh.us/fresh.uslive",
              s1["stats"]["byCh"].get("uslive", 0) >= 4 and s1["stats"]["byCh"].get("us", 0) >= 1
              and s1["fresh"].get("uslive") is True and s1["fresh"].get("us") is True,
              {"byCh": s1["stats"]["byCh"], "fresh": s1["fresh"]})

        # 60초 CF 요청 계수(홈) — fastTick CNBC 중복 폴링이 꺼졌는지(CNBC 프록시 0건)
        t_a = time.time(); cf.clear()
        await pg.wait_for_timeout(60000)
        t_b = time.time()
        win = [(t, u) for (t, u) in cf if t_a <= t <= t_b]
        per_min = len(win) * 60.0 / max(1.0, (t_b - t_a))
        dist = path_dist(win)
        cnbc_hits = sum(1 for (_, u) in win if "quote.cnbc.com" in u)
        EXTRA["cf_60s"] = {"requests": len(win), "per_min": round(per_min, 1), "dist": dist, "cnbc_proxy": cnbc_hits}
        NOTES.append(f"live 60s CF = {len(win)}건 → {per_min:.1f}건/분 · CNBC proxy {cnbc_hits}건 · dist={dist}")
        check(f"[3] CF 요청/분 — {per_min:.1f}건/분 (<= 4건/분) · CNBC 프록시 직접 폴링 0건(fastTick 스킵)",
              per_min <= 4.0 and cnbc_hits == 0, {"per_min": round(per_min, 1), "cnbc": cnbc_hits, "dist": dist})

        rb = await pg.evaluate("() => { const r=document.getElementById('mlx-ribbon'); return r ? r.innerText.replace(/\\n/g,' | ') : ''; }")
        check("[3] 상단 리본 — '🔧 이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요' 그대로",
              "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" in rb and "🔧" in rb, rb[:120])

        # ── 삼성전자 상세: 🤖 종목 AI 분석 + 공매도 내장 ──
        await pg.evaluate("() => setNav('market')")
        await pg.wait_for_timeout(1500)
        await pg.evaluate("() => { document.querySelector('[data-tab=\\\"stk\\\"]')?.click(); }")
        await pg.wait_for_timeout(2500)
        await pg.evaluate("() => { const r=[...document.querySelectorAll('#list [data-id]')].find(x => /삼성전자/.test(x.innerText)); if (r) r.click(); }")
        await wait_for(pg, "() => !!(document.querySelector('#mlBriefSlot .mlbr'))", tries=40, gap=300)
        await wait_for(pg, "() => { const t=document.querySelector('#mlBriefSlot')?.innerText||''; return /공매도 현황/.test(t) && /기업·재무 자세히/.test(t) && !/불러오는 중/.test(t); }", tries=70, gap=400)
        await pg.wait_for_timeout(1500)
        sm = await pg.evaluate("""() => {
          const host = document.querySelector('#mlBriefSlot'); const t = host ? host.innerText : '';
          const sheetT = document.querySelector('#sheet') ? document.querySelector('#sheet').innerText : '';
          const short = host && host.querySelector('[data-mlbr-sec="short"]');
          const checks = host && host.querySelector('[data-mlbr-sec="checks"]');
          const riskH = checks ? [...checks.querySelectorAll('.mlbr-fact-h')].map(x=>x.innerText) : [];
          const riskItems = checks ? checks.querySelectorAll('.mlbr-fact li.risk').length : -1;
          const prosItems = checks ? checks.querySelectorAll('.mlbr-fact li.pro').length : -1;
          const bars = host ? [...host.querySelectorAll('.mlbr-bar')].length : 0;
          return {
            version: window.MLStockBrief.version,
            title: host ? (host.querySelector('.mlbr-title')?.innerText||'') : '',
            sheetWhy: (sheetT.match(/왜 움직였나/g)||[]).length,
            cardWhy: (t.match(/왜 움직였나/g)||[]).length,
            mlbrWhyEls: host ? host.querySelectorAll('.mlbr-why, [data-mlbr-why]').length : -1,
            stockShortBtns: document.querySelectorAll('[data-trcap="stockShort"]').length,
            dShortCapBtn: document.querySelectorAll('#dShortSec button.ml-capbtn, #dShortSec [data-trcap]').length,
            shortText: short ? short.innerText : '', bars: bars,
            riskH: riskH, riskItems: riskItems, prosItems: prosItems,
            briefText: t.slice(0, 260),
            hasKIS: /KIS/.test(t), hasJeseupgi: /제습기/.test(t),
            hasKRX: /한국거래소\\(KRX\\)/.test(t),
            shareBtn: host ? host.querySelector('[data-mlbr-share]')?.innerText : '',
            copyBtn: host ? host.querySelector('[data-mlbr-copy]')?.innerText : '',
            docW: document.documentElement.scrollWidth
          };
        }""")
        EXTRA["samsung"] = sm
        check("[3] 삼성전자 — 제목 '🤖 종목 AI 분석' + 부제 '점수 없이 핵심 사실만 · 한눈에 요약'",
              "종목 AI 분석" in sm["title"] and "점수 없이 핵심 사실만 · 한눈에 요약" in sm["title"], sm["title"])
        check("[3] 삼성전자 — '왜 움직였나' 0 (상세 시트·AI 카드·요소) · stockShort 캡처 버튼 0",
              sm["sheetWhy"] == 0 and sm["cardWhy"] == 0 and sm["mlbrWhyEls"] == 0
              and sm["stockShortBtns"] == 0 and sm["dShortCapBtn"] == 0,
              {"sheetWhy": sm["sheetWhy"], "cardWhy": sm["cardWhy"], "stockShort": sm["stockShortBtns"], "dShortBtn": sm["dShortCapBtn"]})
        st = sm["shortText"]
        ok_short = ("공매도 현황" in st and "한국거래소(KRX) · 공매도 거래 기준" in st and "당일 공매도 비중" in st
                    and "공매도 거래량" in st and "공매도 거래대금" in st
                    and re.search(r"공매도 평단 [\d,]+원", st) and re.search(r"현재가 대비 [+-]\d+\.\d+%", st)
                    and re.search(r"공매도 (손실|이익) 구간", st)
                    and re.search(r"전일 \d+\.\d+% → \d+\.\d+% \([+-]\d+\.\d+%p\)", st)
                    and re.search(r"10일 평균\(\d+\.\d+%\) (하회|상회|부합)", st)
                    and sm["bars"] >= 5 and (not sm["hasKIS"]) and sm["hasKRX"])
        check("[3] 삼성전자 — 📉 공매도 현황이 종목 AI 분석 안에(당일 비중·거래량·대금 · 평단 vs 현재가 · 10일 평균 · 전일 대비 %p · 미니 막대) · KIS 0",
              ok_short, {"short": st[:300], "bars": sm["bars"], "hasKIS": sm["hasKIS"]})
        check("[3] 삼성전자 — '제습기' 소형 테마 0 · 빈 '주의할 점' 제목 없음(위험 0이면 머리글 0) · 요약 복사/이미지 공유 버튼",
              (not sm["hasJeseupgi"])
              and (("주의할 점" in " ".join(sm["riskH"])) == (sm["riskItems"] > 0))
              and (("긍정 근거" in " ".join(sm["riskH"])) == (sm["prosItems"] > 0))
              and "요약 복사" in (sm["copyBtn"] or "") and "이미지 공유" in (sm["shareBtn"] or ""),
              {"jeseupgi": sm["hasJeseupgi"], "riskH": sm["riskH"], "riskItems": sm["riskItems"], "pros": sm["prosItems"], "copy": sm["copyBtn"], "share": sm["shareBtn"]})
        await scroll_title(pg, "#mlBriefSlot .mlbr-title")
        ok_a = await shot(pg, "v41263-live-samsung-ai.png")
        await scroll_title(pg, '#mlBriefSlot [data-mlbr-sec="short"]')
        ok_a2 = await shot(pg, "v41263-live-samsung-short.png")
        check("[3] 스크린샷 v41263-live-samsung-ai.png · v41263-live-samsung-short.png 저장", ok_a and ok_a2)
        # 공유 이미지 1080×1350
        await pg.evaluate("() => { document.querySelector('#mlBriefSlot [data-mlbr-share]')?.click(); }")
        await wait_for(pg, "() => { const b=document.querySelector('#mlbrShareBd'); return b && !b.hidden && b.querySelector('#mlbrShareCv'); }", tries=20, gap=300)
        await pg.wait_for_timeout(600)
        sh = await pg.evaluate("""() => { const cv=document.querySelector('#mlbrShareCv'); const bd=document.querySelector('#mlbrShareBd');
            let txt=''; try { txt = window.MLStockBrief.shareLines(JSON.parse(window.__mlbrLastModel||'null')) || {}; } catch(_){}
            return { w: cv ? cv.width : 0, h: cv ? cv.height : 0, data: cv ? cv.toDataURL('image/png') : '', modal: bd ? bd.innerText.replace(/\\n/g,' | ').slice(0,80) : '' }; }""")
        raw = base64.b64decode(sh["data"].split(",", 1)[1]) if sh["data"] else b""
        pth = os.path.join(OUT, "v41263-live-samsung-share.png")
        open(pth, "wb").write(raw)
        EXTRA["share_size"] = len(raw)
        check("[3] 삼성전자 공유 이미지 — 1080×1350 PNG 저장 · 모달 제목 '종목 AI 분석 공유 카드'",
              sh["w"] == 1080 and sh["h"] == 1350 and len(raw) > 60000 and "종목 AI 분석 공유 카드" in sh["modal"],
              {"w": sh["w"], "h": sh["h"], "bytes": len(raw), "modal": sh["modal"]})
        await pg.evaluate("() => document.querySelector('#mlbrShareBd [data-mlbr-shclose]')?.click()")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => document.querySelector('#sheetClose')?.click()")
        await pg.wait_for_timeout(700)

        # ── NVDA 프리마켓: 실제 확장시간 가격 ──
        await pg.evaluate("() => { document.querySelector('[data-tab=\\\"stk\\\"]')?.click(); }")
        await pg.wait_for_timeout(900)
        await pg.evaluate("() => { const b=[...document.querySelectorAll('button')].filter(x=>/미장/.test(x.innerText) && x.offsetParent); if (b[0]) b[0].click(); }")
        await pg.wait_for_timeout(2500)
        await pg.evaluate("() => { const r=[...document.querySelectorAll('#list [data-id]')].find(x => /엔비디아|NVIDIA|NVDA/.test(x.innerText)); if (r) r.click(); }")
        await wait_for(pg, "() => !!(typeof CH !== 'undefined' && CH.item && CH.item.id === 'nvda')", tries=30, gap=300)
        await pg.wait_for_timeout(3500)
        rn = relay_nvda()
        nv = await pg.evaluate("""() => { const q=window.__ml.quotes['nvda']||{};
            return { p:q.p, c:q.c, pc:q.pc, prev:q.prev, mst:q.mst, ext:q.ext, extP:q.extP, hl:q.hl, ts:q.ts, src:q.src,
                     px: (document.querySelector('#dPrice')?.innerText||'').replace(/\\n/g,' | '),
                     stat: (document.querySelector('#dStats')?.innerText||'').replace(/\\n/g,' | ').slice(0,160) }; }""")
        EXTRA["nvda"] = {"app": nv, "relay": rn}
        top = rn.get("top") or {}; hl = rn.get("hl") or {}
        last_top = float(top.get("last") or 0); chg_top = float(str(top.get("change") or "0").replace("+", ""))
        ext_last = float((top.get("ExtendedMktQuote") or {}).get("last") or 0)
        hl_mid = float(hl.get("mid") or 0)
        real_px = hl_mid or ext_last
        ok_prev = abs((nv.get("prev") or 0) - last_top) < 0.02 if last_top else False
        ok_px = bool(real_px) and abs((nv.get("p") or 0) - real_px) / real_px < 0.006
        ok_pct = abs(((nv.get("pc") or 0) - ((nv.get("p") or 0) / (nv.get("prev") or 1) - 1) * 100)) < 0.01
        ok_not_stale = nv.get("p") is not None and last_top > 0 and abs(nv["p"] - last_top) > 0.01 or (real_px and abs(real_px - last_top) < 0.01)
        check("[3] NVDA 프리마켓 — 실제 확장시간 가격(uslive/ExtendedMktQuote) · 등락률 기준 = 직전 정규장 종가(top.last)",
              (nv.get("mst") in ("PRE_MKT", "POST_MKT", "AFTER_MKT")) and ok_prev and ok_px and ok_pct
              and (nv.get("ext") == 1 or nv.get("hl") == 1)
              and ("프리마켓" in nv["px"] or "시간외" in nv["px"]) and ("+4.36" not in nv["px"]),
              {"app": {k: nv[k] for k in ("p", "pc", "prev", "mst", "ext", "hl")}, "relay": {"top_last": last_top, "ext": ext_last, "hl_mid": hl_mid}, "px": nv["px"][:120]})
        await pg.evaluate("() => { const sc=document.querySelector('#sheetScroll'); if (sc) sc.scrollTop = 0; }")
        await pg.wait_for_timeout(500)
        ok_nv = await shot(pg, "v41263-live-nvda-premarket.png")
        check("[3] 스크린샷 v41263-live-nvda-premarket.png 저장", ok_nv)
        await pg.evaluate("() => document.querySelector('#sheetClose')?.click()")
        await pg.wait_for_timeout(700)

        # ── 선물 푸터 · rtyf 부제 · 원자재 푸터 ──
        await pg.evaluate("() => { document.querySelector('[data-tab=\\\"fut\\\"]')?.click(); }")
        await pg.wait_for_timeout(1800)
        fut = await pg.evaluate("() => document.querySelector('.listfoot')?.innerText || ''")
        await pg.evaluate("() => { const m=document.querySelector('#main'); if (m) m.scrollTop = m.scrollHeight; else window.scrollTo(0, document.body.scrollHeight); }")
        await pg.wait_for_timeout(500)
        ok_f = await shot(pg, "v41263-live-futures-footer.png")
        check("[3] 선물 탭 푸터 — Ostium 실시간(US 500·US TECH 100·US 30) / US 2000 인베스팅 CFD · 옛 '인베스팅 기준' 0",
              "Ostium 실시간" in fut and "US 2000은 인베스팅닷컴 CFD 기준" in fut
              and "US 500·US TECH 100·US 30)은 인베스팅닷컴" not in fut and ok_f, fut[:160])
        await pg.evaluate("() => { const r=[...document.querySelectorAll('#list [data-id]')].find(x => x.dataset.id==='rtyf'); if (r) r.click(); }")
        await wait_for(pg, "() => !!(typeof CH !== 'undefined' && CH.item && CH.item.id === 'rtyf')", tries=30, gap=300)
        await pg.wait_for_timeout(2000)
        rty = await pg.evaluate("() => ({ sub: document.querySelector('.d-sub')?.innerText || '', nm: document.querySelector('.d-nm')?.innerText || '' })")
        EXTRA["rtyf"] = rty
        check("[3] rtyf(US 2000) 부제 — 'US 2000 · 인베스팅 CFD · 시각 · 지연' · '선물추종·CFD'/'인베스팅닷컴 선물추종' 중복 0 · 제목 '러셀2000 선물추종'",
              rty["nm"] == "러셀2000 선물추종" and rty["sub"].startswith("US 2000 · 인베스팅 CFD")
              and "선물추종·CFD" not in rty["sub"] and "인베스팅닷컴 선물추종" not in rty["sub"]
              and "인베스팅닷컴" not in rty["sub"], rty)
        await scroll_title(pg, ".d-title")
        await shot(pg, "v41263-live-rtyf-sub.png")
        await pg.evaluate("() => document.querySelector('#sheetClose')?.click()")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => { document.querySelector('[data-tab=\\\"cmd\\\"]')?.click(); }")
        await pg.wait_for_timeout(1500)
        cmd = await pg.evaluate("() => document.querySelector('.listfoot')?.innerText || ''")
        check("[3] 원자재 탭 푸터 — '금·은 현물은 CNBC(XAU=·XAG=) 기준' · gold-api 기준 문구 0",
              "CNBC(XAU=·XAG=)" in cmd and "gold-api 기준" not in cmd, cmd[:140])

        # ── AI 증시비서 copyBtn ──
        await pg.evaluate("() => setNav('home')")
        await pg.wait_for_timeout(2500)
        await pg.evaluate("() => { const i=document.querySelector('.w480-ai form input'); if (i) i.scrollIntoView({block:'center'}); }")
        await pg.fill(".w480-ai form input", "안랩 어때?")
        await pg.evaluate("() => document.querySelector('.w480-ai form').requestSubmit()")
        got = await wait_for(pg, "() => document.querySelector('.w480-ai .w480-bub.ai [data-aicopy]')?.innerText || ''", tries=130, gap=500)
        ai = await pg.evaluate("""() => ({ btn: document.querySelector('.w480-ai .w480-bub.ai [data-aicopy]')?.innerText || '',
            foot: document.querySelector('.w480-ai .w480-bub.ai .w480-a-foot')?.innerText || '',
            raw: (document.body.innerText.match(/copyBtn/g)||[]).length })""")
        EXTRA["ai"] = ai
        check("[3] AI 증시비서 답변 — copyBtn 원문 키 0 · 복사 버튼 '📋 복사'",
              bool(got) and "복사" in ai["btn"] and "copyBtn" not in ai["btn"] and ai["raw"] == 0 and "copyBtn" not in ai["foot"], ai)
        await pg.evaluate("() => { const b=document.querySelector('.w480-ai .w480-bub.ai [data-aicopy]'); if (b) b.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(400)
        ok_ai = await shot(pg, "v41263-live-ai-assistant.png")
        check("[3] 스크린샷 v41263-live-ai-assistant.png 저장", ok_ai)

        check("[3] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:4], "bad": bad[:4]})
        await ctx.close()

        # ── 12/25 휴장 가드(시계 모의) ──
        ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg2 = await ctx2.new_page()
        errs2 = []
        pg2.on("pageerror", lambda e: errs2.append(str(e)[:200]))
        await pg2.clock.install(time=datetime.datetime(2026, 12, 25, 10, 0, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=9))))
        await pg2.goto(SITE + "/index.html?cb=v41263-hol-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg2, "() => !!(window.__ml && typeof marketState === 'function')", tries=80, gap=400)
        await pg2.wait_for_timeout(1800)
        hol = await pg2.evaluate("""() => ({ kr: marketState({id:'samsung', mk:'KR', src:'nstk', key:'005930'}),
            krx: marketState({id:'kospi200f', mk:'KRX', src:'cf_kis', key:'KOSPI200'}),
            kospi: marketState({id:'kospi', mk:'KR', src:'nidx', key:'KOSPI'}),
            status: document.querySelector('#statusText')?.innerText || '', sess: krStatusSession(), krOpen: krStockOpen(),
            days: { kr25: isKrHoliday(Date.parse('2026-12-25T10:00:00+09:00')), kr31: isKrHoliday(Date.parse('2026-12-31T10:00:00+09:00')),
                    kr0101: isKrHoliday(Date.parse('2027-01-01T10:00:00+09:00')), us25: isUsHoliday(Date.parse('2026-12-25T23:00:00+09:00')),
                    us31: isUsHoliday(Date.parse('2026-12-31T23:00:00+09:00')), us0101: isUsHoliday(Date.parse('2027-01-01T23:00:00+09:00')) } })""")
        EXTRA["holiday"] = hol
        d = hol["days"]
        check("[3] 12/25 휴장 가드(시계 모의) — 국장·국내선물 '휴장' · 상태 필 '휴장' · krStockOpen false · 12/25·12/31·1/1 달력",
              hol["kr"]["label"] == "휴장" and hol["krx"]["label"] == "휴장" and hol["kospi"]["label"] == "휴장"
              and "휴장" in hol["status"] and hol["sess"] == "휴장" and hol["krOpen"] is False
              and d["kr25"] and d["kr31"] and d["kr0101"] and d["us25"] and (not d["us31"]) and d["us0101"] and len(errs2) == 0, hol)
        await pg2.evaluate("() => setNav('market')")
        await pg2.wait_for_timeout(1500)
        await pg2.evaluate("() => { document.querySelector('[data-tab=\\\"stk\\\"]')?.click(); }")
        await pg2.wait_for_timeout(2000)
        await shot(pg2, "v41263-live-holiday.png")
        await ctx2.close()
        await b.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--no-routes", action="store_true")
    args = ap.parse_args()
    if args.live:
        asyncio.run(live_checks())
    else:
        static_checks()
        if not args.no_routes:
            cf_routes_check()
    tag = "live" if args.live else "local"
    print(f"\n=== {tag}: PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED:", FAIL)
    out = {"tag": tag, "pass": PASS, "fail": FAIL, "notes": NOTES, "ts": int(time.time())}
    out.update(EXTRA)
    with open(os.path.join(ROOT, f"v41263-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())

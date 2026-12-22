#!/usr/bin/env python3
"""v4.12.25 검수 — 🔥 국장·미장 TOP 10 · 🏭 국장·미장 섹터별 강도 · 🗺️ 국장·미장 세부 히트맵 · 📖 용어 비교표 4열 · 설정 용어 사전 위치

  1) 🔥 홈 랭킹 — 🇰🇷 국장 | 🇺🇸 미장 전환 탭 · 미장 급등·거래대금·하락 TOP 10(시간외·USD/원화) · 100위 모달
  2) 🏭 국장·미장 섹터별 강도 — 국장 78업종 · 미장 138섹터 · 등락률순/거래대금순 · 상승 상위/하락 하위 · 대장주 TOP 3 펼침 · 전체 모달
  3) 🗺️ 히트맵 — 국장 | 미장 전환 탭 · 12섹터 × 최대 12종목(최대 144종목) · 타일 탭 → 종목 상세(국장 openKrx · 미장 openSheet/openYahoo)
  4) 📖 초보자 용어 사전 — 현물·선물·CFD 비교표 모바일 390px 4열 무잘림(table-layout:fixed · 22/26/26/26)
  5) ⚙️ 설정 — 📖 용어 정리 카드를 ✉️ 문의 바로 아래로 이동
  6) 공지 v4.12.25 · 버전 4.12.25 · 워커 v1.9.30 / site 4.12.25 · 신규 엔드포인트 KV 쓰기 0회

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41225.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41225.py --live
"""
import argparse
import asyncio
import functools
import http.server
import json
import os
import re
import socketserver
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
PORT = 8995

PASS, FAIL, NOTES = [], [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:700]) if detail != "" else ""))
    return ok


def note(name, detail=""):
    NOTES.append(f"{name}: {detail}")
    print(f"[{time.time() - T0:6.1f}s] NOTE  {name}  -> {str(detail)[:500]}")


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


def http_get(url, timeout=60, headers=None):
    req = urllib.request.Request(url, headers=headers or {"user-agent": "Mozilla/5.0 (compatible; marketlive-verify)"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def http_json(url, timeout=90, headers=None):
    st, b = http_get(url, timeout=timeout, headers=headers)
    try:
        return st, json.loads(b.decode("utf-8"))
    except Exception:
        return st, {"raw": b[:200].decode("utf-8", "replace")}


def kst_now():
    return time.gmtime(time.time() + 9 * 3600)


def kr_market_open():
    t = kst_now()
    wd = (t.tm_wday + 1) % 7  # 0=Sun..6=Sat
    mins = t.tm_hour * 60 + t.tm_min
    return (1 <= wd <= 5) and (9 * 60 <= mins <= 15 * 60 + 35)


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    w480 = read("v480_widgets.js")
    r483 = read("v483_report.js")
    sw = read("sw.js")
    idx = read("index.html")
    css = read("v480_widgets.css")
    stcss = read("styles.css")
    wk = read("worker/index.js")
    dep = read("worker/deploy.py")

    check("[정적] app.js VERSION v4.12.25", "const VERSION = 'v4.12.25';" in app)
    check("[정적] v480_widgets.js VERSION 4.12.25", "const VERSION = '4.12.25';" in w480)
    check("[정적] v483_report.js VERSION 4.12.25", "var VERSION = '4.12.25';" in r483)
    check("[정적] sw.js VERSION ml-v4.12.25 + v4.12.25 주석", "const VERSION = 'ml-v4.12.25';" in sw and " * v4.12.25:" in sw)
    for rel in ("index.html", "en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html", "manifest.json", "manifest.webmanifest"):
        s = read(rel)
        check(f"[정적] {rel} — 4.12.25 버전만(4.12.24 잔재 0)", "4.12.24" not in s and s.count("4.12.25") >= 5, s.count("4.12.25"))

    # ── 워커 v1.9.30
    check("[정적] 워커 /health — v1.9.30 · site 4.12.25 · feats 5종(ranking/us·sectors/kr·sectors/us·heatmap/kr·heatmap/us)",
          "v: '1.9.30', site: '4.12.25'" in wk and all(f"'{f}'" in wk for f in ("ranking/us", "sectors/kr", "sectors/us", "heatmap/kr", "heatmap/us")))
    check("[정적] 워커 신규 라우트 5개", all(f"p === '{r}'" in wk or (r in ("/sectors/kr", "/sectors/us") and "p === '/sectors/kr' || p === '/sectors/us'" in wk) or (r in ("/heatmap/kr", "/heatmap/us") and "p === '/heatmap/kr' || p === '/heatmap/us'" in wk) for r in ("/ranking/us", "/sectors/kr", "/sectors/us", "/heatmap/kr", "/heatmap/us")))
    seg_new = wk.split("v1.9.30 · site 4.12.25 — 🚀 미장 TOP 10")[1].split("v1.9.28 · KRX 정규장 종가 캐시")[0]
    seg_rt = wk.split("if (p === '/ranking/us')")[1].split("if (p === '/krx/close')")[0]
    check("[정적] 워커 신규 코드 KV 쓰기 0회 — KIS_KV 없음 · Edge Cache(edgePutJson)+메모리(cachedJSON)만",
          "env.KIS_KV" not in seg_new and "env.KIS_KV" not in seg_rt and "edgePutJson" in seg_rt and "edgeGetJsonAny" in seg_rt and "cachedJSON" in seg_rt and "cachedJSON" in seg_new)
    check("[정적] 워커 — 미장 필터(가격≥$2·시총≥$3억·Acquisition/Units/Warrant/Rights 제외) · 국장 code 25 '기타' 제외 · 12섹터×12종목 · 장 상태별 TTL",
          all(x in wk for x in ("price < 2 || cap < 3e8", "Acquisition|Units?\\b|Warrants?\\b|Rights?\\b", "String(it.code) === '25'", "HEAT_SECTORS_N = 12", "HEAT_STOCKS_PER_SEC = 12", "function heatTtlMs(mkt)", "sortType: 'marketCap'", "stockEndType !== 'stock'")))
    check("[정적] 워커 국장 히트맵 — 업종 종목 페이지 끝까지(totalCount−100단위) 모아 시총순 정렬(주문 변경내성) · 중복 코드 제거",
          all(x in wk for x in ("Math.ceil(total / pageSize)", "pg = 2; pg <= pages; pg++", "seen.has(code)", "it.itemCode || it.stockSymbol")))
    check("[정적] Cloudflare 한도 절약 — deploy.py observability {\"enabled\": False} 유지 · wrangler.toml enabled = false",
          '"observability": {"enabled": False}' in dep and "enabled = false" in read("worker/wrangler.toml"))

    # ── 프론트 — 홈 랭킹 + 섹터 강도 + 히트맵
    check("[정적] 🔥 랭킹 — 국장|미장 전환 탭 · 하락 탭 · usRow · usRanking(/ranking/us) · 원화 환산 krwFromUsd",
          all(x in w480 for x in ("w480-rk-mkt", "data-m=\"kr\"", "data-m=\"us\"", "data-t=\"down\"", "function usRow(", "async function usRanking(", "function krwFromUsd(", "function usRankRow(")))
    check("[정적] 🏭 섹터별 강도 위젯 — mountSectorStrength · 등락률순/거래대금순 · 상승 상위/하락 하위 · 대장주 TOP 3 · 전체 모달",
          all(x in w480 for x in ("function mountSectorStrength(", "function openSectorAll(", "w480-ss-mkt", "data-s=\"changeRate\"", "data-s=\"tradingValue\"", "ssTop", "ssBottom", "ssLeaders", "function sectorItemHtml(", "function sectorsFetch(")))
    check("[정적] 섹터 강도 마운트·공개 — mountIntoSlots out.sectors · ML_V480.mountSectorStrength/openSectorAll",
          "out.sectors = mountSectorStrength(bottom, ctx)" in w480 and "    mountSectorStrength,\n" in w480 and "    openSectorAll,\n" in w480)
    check("[정적] 4개국어 사전 — 신규 키(rkMktKr/rkMktUs/rkDown/rkNoteUs/rkOver · ssTitle/ssTop/ssBottom/ssLeaders/ssMoreKr/ssMoreUs …)",
          all(x in w480 for x in ("rkMktKr:", "rkMktUs:", "rkDown:", "rkNoteUs:", "rkOver:", "ssTitle:", "ssSortPct:", "ssSortVal:", "ssTop:", "ssBottom:", "ssLeaders:", "ssMoreKr:", "ssMoreUs:", "ssAllTitle:")))
    check("[정적] 🗺️ 히트맵 v2 — /heatmap/{kr|us} · 국장|미장 전환 탭(#heatMktSeg · ml.heat.mkt) · 12섹터 heatModel · heatOpenStock · 옛 HEAT_IDS 제거",
          all(x in app for x in ("HEAT_MKT_KEY = 'ml.heat.mkt'", "function heatModel(mkt)", "async function heatFetch(mkt, force)", "function heatOpenStock(", "CF_PROXY + '/heatmap/'", "heatState.mkt")) and 'data-heatmkt="kr"' in idx and "const HEAT_IDS =" not in app and "for (const id of HEAT_IDS)" not in app)
    check("[정적] 히트맵 캡처 capHeatImage — heatModel(heatState.mkt) · 국장/미장 제목·파일명",
          "const hModel = heatModel(heatState.mkt);" in app and "market-live-${hMkt}-heatmap-" in app and "hMkt === 'kr' ? '🇰🇷 국장 히트맵' : '🇺🇸 미장 히트맵'" in app)
    check("[정적] index.html 히트맵 모달 — heatMktSeg(국장·미장) · 초기 부제 거래대금 상위 · 네이버 금융 기준", all(x in idx for x in ('id="heatMktSeg"', 'data-heatmkt="kr"', 'data-heatmkt="us"', "거래대금 상위", "시세 네이버 금융 기준")))
    check("[정적] styles.css — 히트맵 헤더 2줄(모바일) · .heat-msg · PC 1줄", all(x in stcss for x in (".heat-mkt button{", ".heat-msg{", "@media (min-width:1024px){\n  .heat-top{ flex-wrap:nowrap;")))
    check("[정적] app.js v480OpenDetail — 미장 티커(A-Z 1~8자)는 openYahoo 로 열기(openKrx 오인 방지)", "openYahoo(cu, cu, 'US', 'STOCK'); return;" in app)
    check("[정적] 도움말 — heat 4개국어 갱신(국장·미장) · sectorStrength 항목 추가", "국장·미장 시총별 섹터 히트맵" in app and "sectorStrength: helpItem(" in app and "data-help=\"sectorStrength\"" in w480)
    check("[정적] 🌤️ 날씨 시안 B — Open-Meteo daily=temperature_2m_min,temperature_2m_max (호출 추가 0) · krweather_v2 · 응답 min/max 반올림 · Edge Cache 30분 유지",
          all(x in wk for x in ("daily=temperature_2m_min,temperature_2m_max", "krweather_v2", "min: isFinite(dmin) ? dmin : null", "max: isFinite(dmax) ? dmax : null", "edgeGetJson(key, 30 * 60 * 1000)", "edgePutJson(key, out, 1800)")) and "krweather_v1" not in wk)
    check("[정적] 🌤️ 날씨 팝업 — 3×3 카드 대신 인라인 SVG 지도(WX_MAP_MAIN·WX_MAP_JEJU·WX_PINS 9도시) + 배지 .wxpin + 최저(파랑)/최고(빨강) + 요약 .wxsum · 외부 지도/이미지 0",
          all(x in w480 for x in ("WX_MAP_MAIN =", "WX_MAP_JEJU =", "const WX_PINS = {", "'서울': { x: 132.3", "'인천': { x: 114.3", "'대구': { x: 239.5", "'창원': { x: 244.8", "'울산': { x: 286.4", "'부산': { x: 270.8", "'광주': { x: 124.1", "'제주': { x: 102.9", "function wxMapSvgHtml(", "function wxPinHtml(", "wxcell-lh", "wx-lo", "wx-hi", "wxLo:", "wxHi:", "class=\"wxsum\"")) and all(x in css for x in (".wxmap{", ".wxpin{", ".wxcell-lh .wx-lo{", ".wxcell-lh .wx-hi{", ".wxsum{")) and "&lt;img" not in w480.split("wxMapSvgHtml")[1][:400])
    check("[정적] 🌤️ AI 기상캐스터 — 선택된 비서(ml_ai_assistant aiAssistGet) 루나/레오 · 기존 포스터(luna/leo-poster.webp) 재사용 · AI 호출 0 템플릿 멘트(눈/비·추위·일교차 10°)",
          all(x in w480 for x in ("function wxCastBrief()", "function wxCastPaint()", "aiAssistGet()", "assets/leo-poster.webp", "assets/luna-poster.webp", "기상캐스터", "snow.length", "wet.length", "maxR >= 10", "minLow <= -5")) and "/ai/chat" not in w480.split("function wxCastBrief()")[1].split("function wxInit")[0][:2500] and all(x in css for x in (".wxcast{", ".wxcast-av{", ".wxcast-line{")))
    check("[정적] 스크롤 체이닝 — .w480-log overscroll-behavior:auto (contain/none 아님) · AI 위젯 touchmove 차단 리스너 없음",
          ".w480-log{ display:flex; flex-direction:column; gap:8px; margin:11px 0 9px; max-height:340px; overflow-y:auto; overscroll-behavior:auto;" in css and "touchmove" not in w480.split("function mountAiAssistant(")[1].split("function ")[0])
    check("[정적] 📷 AI 대화 캡처 — 헤더 #aiChatCap(ICO cam) · .w480-ai-cap 32×32 골드 1.8px · aiChatCardCanvas(432×2.5=1080px · 발행 kstStamp · ※ 투자 참고용 · AI 자동 정리 · marketlive.kr) · 빈 대화 토스트 · openWidgetCap",
          all(x in w480 for x in ("id=\"aiChatCap\"", "ICO('cam', '', 16)", "function aiChatCardCanvas(o)", "const W = 432, PAD = 22, inner = W - PAD * 2, S = 2.5;", "'발행 ' + kstStamp(", "※ 투자 참고용 · AI 자동 정리", "g.fillText('marketlive.kr', W - PAD, fy);", "aiCapEmpty", "openWidgetCap(out.cv, out.name, text)", "AI_CAP_IMG", "luna-poster.webp", "leo-poster.webp", ".w480-a-news a")) and all(x in css for x in (".w480-ai-cap{", "width:32px; height:32px;", ".w480-ai-cap .ml-ic{")))

    # ── 용어 사전 비교표 4열 + 설정 위치
    check("[정적] 용어 비교표 — colgroup 22/26/26/26 + table-layout:fixed · min-width:0 · overflow 고정",
          'width:22%' in w480 and w480.count('width:26%') == 3 and "table-layout:fixed" in css and ".glocomp{ width:100%; min-width:0;" in css and "min-width:480px" not in css and "overflow:hidden; border:1px solid var(--line); border-radius:12px; }\n/* v4.12.25" in css)
    check("[정적] 설정 — 📖 용어 정리(glossaryCard)가 ✉️ 문의(contactCard) 바로 아래",
          idx.find('id="contactCard"') < idx.find('id="glossaryCard"') and
          re.search(r'id="contactCard".*?</section>\s*<section class="card" id="glossaryCard">', idx, re.S) is not None and
          re.search(r'id="contactCard".*?</section>\s*<section class="card" id="glossaryCard">', idx, re.S).group(0) is not None and
          idx.find('id="glossaryCard"') < idx.find('id="alertSetCard"'))

    # ── 공지사항
    m = re.search(r"const NOTICES = \[\s*\{(.{0,1400})", w480, re.S)
    first = m.group(1) if m else ""
    check("[정적] 공지사항 — NOTICE_LATEST '4.12.25' · 맨 위 v4.12.25 4개국어 · 국장·미장 TOP 10/섹터/히트맵 · 개발 용어 0",
          "const NOTICE_LATEST = '4.12.25';" in w480 and 'ver: "v4.12.25"' in first and first.count("🔥") >= 4 and
          all(k in first for k in ("국장", "미장", "섹터", "히트맵")) and
          not any(bad in first for bad in ("워커", "KV", "API", "정규식", "v1.9", "table-layout")))
    check("[정적] README — v4.12.25 절 있음", "v4.12.25" in read("README.md"))


# ══════════════════════════ 라이브 엔드포인트 ══════════════════════════
def endpoint_checks():
    try:
        st, h = http_json(WORKER + "/health")
        check("[워커] /health — v1.9.30 · site 4.12.25 · feats 5종 포함",
              st == 200 and h.get("v") == "1.9.30" and h.get("site") == "4.12.25" and
              all(f in h.get("feats", []) for f in ("ranking/us", "sectors/kr", "sectors/us", "heatmap/kr", "heatmap/us")), h)
    except Exception as e:
        check("[워커] /health", False, str(e))

    # ── /ranking/us
    try:
        st, v = http_json(WORKER + "/ranking/us?type=value&limit=10")
        rows = v.get("rows", [])
        check("[워커] /ranking/us value — ok · 10행 · 한국어 종목명 · USD 거래대금·등락률·시간외(over)",
              st == 200 and v.get("ok") is True and len(rows) == 10 and all(r.get("name") and r.get("code") and isinstance(r.get("price"), (int, float)) and isinstance(r.get("pct"), (int, float)) and isinstance(r.get("value"), (int, float)) and r.get("sector") for r in rows) and any((r.get("over") or {}).get("pct") is not None for r in rows) and rows[0]["value"] == max(x["value"] for x in rows),
              [(r["code"], r["name"], r["pct"], round(r["value"] / 1e9, 2)) for r in rows[:3]])
        note("미장 거래대금 TOP 3", ", ".join(f"{r['name']} {r['pct']:+.2f}% ${r['value']/1e9:.1f}B" for r in rows[:3]))
        st2, v2 = http_json(WORKER + "/ranking/us?type=value&limit=100")
        check("[워커] /ranking/us value limit=100 — 100행", st2 == 200 and len(v2.get("rows", [])) == 100, len(v2.get("rows", [])))
        st3, v3 = http_json(WORKER + "/ranking/us?type=value&limit=100")
        check("[워커] /ranking/us 재호출 정상 — 200 · ok · 100행(캐시 히트면 ts 동일 · 다중 isolate면 새 ts)", st3 == 200 and v3.get("ok") is True and len(v3.get("rows", [])) == 100 and v3.get("ts", 0) >= v2.get("ts", 0))
        note("ranking/us 캐시", ("재호출 ts 동일(캐시 히트) " if v3.get("ts") == v2.get("ts") else "재호출 ts 갱신(다른 isolate로 분산 — workers.dev Edge Cache 제한 가능) ") + f"{v2.get('ts')}→{v3.get('ts')}")
    except Exception as e:
        check("[워커] /ranking/us value", False, str(e))

    try:
        st, u = http_json(WORKER + "/ranking/us?type=up&limit=10")
        ru = u.get("rows", [])
        okf = len(ru) == 10 and all(r["price"] >= 2 and r["cap"] >= 3e8 and not re.search(r"Acquisition|Units?\b|Warrants?\b|Rights?\b", r["name"], re.I) for r in ru) and all(ru[i]["pct"] >= ru[i + 1]["pct"] for i in range(9))
        st2, d = http_json(WORKER + "/ranking/us?type=down&limit=10")
        rd = d.get("rows", [])
        okd = len(rd) == 10 and all(r["price"] >= 2 and r["cap"] >= 3e8 for r in rd) and all(rd[i]["pct"] <= rd[i + 1]["pct"] for i in range(9)) and all(r["pct"] < 0 for r in rd)
        check("[워커] /ranking/us up·down — 각 10행 · 필터(가격≥$2·시총≥$3억·스팩/유닛 제외) · 정렬(급등 내림/급락 오름)", st == 200 and st2 == 200 and okf and okd,
              {"up": [(r["code"], r["pct"]) for r in ru[:3]], "down": [(r["code"], r["pct"]) for r in rd[:3]]})
        note("미장 급등·급락 TOP3", "급등 " + ", ".join(f"{r['name']} {r['pct']:+.1f}%" for r in ru[:3]) + " / 급락 " + ", ".join(f"{r['name']} {r['pct']:+.1f}%" for r in rd[:3]))
    except Exception as e:
        check("[워커] /ranking/us up·down", False, str(e))

    # ── /sectors/kr · /sectors/us
    try:
        st, k = http_json(WORKER + "/sectors/kr?sort=changeRate&limit=200")
        it = k.get("items", [])
        st2, kv = http_json(WORKER + "/sectors/kr?sort=tradingValue&limit=200")
        itv = kv.get("items", [])
        check("[워커] /sectors/kr — ok · 78업종('기타' 제외) · 등락률 내림차순 · 거래대금 내림차순 · 대장주 TOP3 · big 플래그",
              st == 200 and k.get("ok") is True and len(it) == 78 and k.get("total") == 78 and all(x["name"] != "기타" and x["code"] != "25" for x in it) and
              all(it[i]["pct"] >= it[i + 1]["pct"] for i in range(len(it) - 1)) and all(itv[i]["value"] >= itv[i + 1]["value"] for i in range(len(itv) - 1)) and
              all(1 <= len(x.get("leaders", {}).get("val", [])) <= 3 and isinstance(x["value"], (int, float)) and isinstance(x["cap"], (int, float)) and isinstance(x["big"], bool) for x in it) and any(x["big"] for x in it) and not all(x["big"] for x in it),
              {"top": [(x["name"], x["pct"], round(x["value"] / 1e8)) for x in it[:3]], "valTop": [(x["name"], round(x["value"] / 1e8)) for x in itv[:3]]})
        note("국장 섹터 상위", ", ".join(f"{x['name']} {x['pct']:+.2f}%" for x in it[:3]) + " / 거래대금 " + ", ".join(f"{x['name']} {x['value']/1e8:.0f}억" for x in itv[:3]))
    except Exception as e:
        check("[워커] /sectors/kr", False, str(e))

    try:
        st, u = http_json(WORKER + "/sectors/us?sort=changeRate&limit=200")
        it = u.get("items", [])
        st2, uv = http_json(WORKER + "/sectors/us?sort=tradingValue&limit=200")
        itv = uv.get("items", [])
        check("[워커] /sectors/us — ok · 138섹터 · 등락률·거래대금 정렬 · 대장주 TOP3 · 국장과 같은 필드 · big(거래대금 $1B+)",
              st == 200 and u.get("ok") is True and len(it) == 138 and u.get("total") == 138 and all(it[i]["pct"] >= it[i + 1]["pct"] for i in range(len(it) - 1)) and all(itv[i]["value"] >= itv[i + 1]["value"] for i in range(len(itv) - 1)) and
              all(1 <= len(x.get("leaders", {}).get("val", [])) <= 3 and x.get("up") is not None for x in it) and 50 <= sum(1 for x in it if x["big"]) <= 100 and itv[0]["value"] >= 5e10,
              {"n": len(it), "big": sum(1 for x in it if x["big"]), "valTop": [(x["name"], x["pct"], round(x["value"] / 1e9, 1)) for x in itv[:3]]})
        note("미장 섹터 거래대금 상위", ", ".join(f"{x['name']} {x['pct']:+.2f}% ${x['value']/1e9:.1f}B" for x in itv[:3]))
        st3, u2 = http_json(WORKER + "/sectors/us?sort=tradingValue&limit=200")
        check("[워커] /sectors/us 재호출 정상 — 200 · ok · 138섹터(캐시 히트면 ts 동일)", st3 == 200 and u2.get("ok") is True and len(u2.get("items", [])) == 138 and u2.get("ts", 0) >= uv.get("ts", 0))
        note("sectors/us 캐시", ("재호출 ts 동일(캐시 히트) " if u2.get("ts") == uv.get("ts") else "재호출 ts 갱신(다른 isolate로 분산) ") + f"{uv.get('ts')}→{u2.get('ts')}")
    except Exception as e:
        check("[워커] /sectors/us", False, str(e))

    # ── /heatmap/us · /heatmap/kr
    try:
        st, hu = http_json(WORKER + "/heatmap/us", timeout=90)
        secs = hu.get("sectors", [])
        cnt = hu.get("count", 0)
        stocks = [x for s in secs for x in s.get("stocks", [])]
        check("[워커] /heatmap/us — ok · 12섹터 · 100~150종목 · 종목별 한국어명·가격·등락률·시총 · 시총 내림차순",
              st == 200 and hu.get("ok") is True and len(secs) == 12 and 100 <= cnt <= 150 and cnt == len(stocks) and
              all(s.get("name") and len(s.get("stocks", [])) <= 12 for s in secs) and
              all(x["name"] and x["price"] > 0 and isinstance(x["pct"], (int, float)) and x["cap"] > 0 for x in stocks) and
              any(abs(x["pct"]) >= 0.5 for x in stocks),
              {"sectors": [(s["name"], len(s["stocks"])) for s in secs[:4]], "count": cnt})
        note("미장 히트맵", f"{len(secs)}섹터 {cnt}종목 · 대표 " + ", ".join(f"{x['name']} {x['pct']:+.2f}%" for x in stocks[:4]))
    except Exception as e:
        check("[워커] /heatmap/us", False, str(e))

    try:
        st, hk = http_json(WORKER + "/heatmap/kr", timeout=90)
        secs = hk.get("sectors", [])
        cnt = hk.get("count", 0)
        stocks = [x for s in secs for x in s.get("stocks", [])]
        open_now = kr_market_open()
        nz = sum(1 for x in stocks if abs(x["pct"]) >= 0.01)
        okp = (nz >= 30) if open_now else True
        check("[워커] /heatmap/kr — ok · 12업종 · 100~150종목 · 한국어명·가격·시총 · (장중) 등락률 숫자 표시",
              st == 200 and hk.get("ok") is True and len(secs) == 12 and 100 <= cnt <= 150 and cnt == len(stocks) and
              all(s.get("name") and len(s.get("stocks", [])) <= 12 for s in secs) and
              all(x["name"] and x["price"] > 0 and x["cap"] > 0 and isinstance(x["pct"], (int, float)) for x in stocks) and okp,
              {"count": cnt, "nonzeroPct": nz, "open": open_now, "sample": [(x["code"], x["name"], x["pct"]) for x in stocks[:3]]})
        if not open_now:
            note("국장 히트맵 장전", f"장전이라 종목 등락률 0.00% (nonzero {nz}) — 09:00 개장 후 라이브 재검수 필요")
        note("국장 히트맵", f"{len(secs)}업종 {cnt}종목 · 대표 " + ", ".join(f"{x['name']} {x['pct']:+.2f}%" for x in stocks[:4]))
    except Exception as e:
        check("[워커] /heatmap/kr", False, str(e))


    # ── 🌤️ 날씨 시안 B (최저/최고)
    try:
        st, w = http_json(WORKER + "/weather/kr")
        cs = w.get("cities", [])
        names = [c.get("name") for c in cs]
        mm = all(hasattr(c, "get") and (c.get("min") is None or isinstance(c.get("min"), int)) and (c.get("max") is None or isinstance(c.get("max"), int)) for c in cs)
        both = sum(1 for c in cs if isinstance(c.get("min"), int) and isinstance(c.get("max"), int) and c["min"] <= c["max"])
        check("[워커] /weather/kr 시안 B — 9개 도시 · 각 도시 min·max(정수 반올림) · 최저≤최고 · Open-Meteo · 30분 Edge Cache",
              st == 200 and w.get("ok") is True and names == ["서울", "부산", "대구", "창원", "인천", "광주", "대전", "울산", "제주"] and mm and both == 9 and w.get("src") == "open-meteo",
              [(c.get("name"), c.get("temp"), c.get("min"), c.get("max")) for c in cs])
        note("날씨 9도시 최저/최고", ", ".join(f"{c['name']} {c['temp']}°({c['min']}~{c['max']}°)" for c in cs))
    except Exception as e:
        check("[워커] /weather/kr 시안 B", False, str(e))


# ══════════════════════════ 브라우저 도우미 ══════════════════════════
async def shot(pg, path, tries=3):
    for _ in range(tries):
        try:
            await pg.screenshot(path=path)
            im = Image.open(path).convert("RGB")
            g = im.convert("L").resize((64, 64))
            px = list(g.getdata())
            if sum(px) / len(px) > 6:
                return path
        except Exception:
            await pg.wait_for_timeout(400)
    return path


async def dismiss_transient(pg):
    try:
        await pg.evaluate("""() => {
          document.querySelectorAll('.w480-toasts').forEach(e => e.remove());
          document.querySelectorAll('.w480-albanner').forEach(e => { e.classList.remove('on'); e.innerHTML = ''; });
          const t = document.querySelector('#toast'); if (t) { t.classList.remove('on'); t.textContent = ''; }
        }""")
    except Exception:
        pass


def new_listeners(pg, errs, bad):
    def on_console(m):
        if m.type == "error":
            t = m.text
            if any(k in t for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR",
                                    "ERR_", "THREE.WebGLProgram", "Shader Error", "upbit.com", "youtube", "quote.cnbc.com")):
                return
            errs.append("console:" + t)
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", on_console)

    def on_resp(r):
        if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url or "workers.dev" in r.url):
            bad.append((r.status, r.url))
    pg.on("response", on_resp)


async def open_home(pg, base):
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.25'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(3000)
    await dismiss_transient(pg)
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} const m = document.querySelector('#main'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); }")
    await pg.wait_for_timeout(800)
    await dismiss_transient(pg)
    return await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")


WEATHER_JS = r"""() => {
  const ov = document.getElementById('mlWxModal'); if (!ov) return { miss: true };
  const map = document.getElementById('wxMap'), svg = map && map.querySelector('svg');
  const mr = map ? map.getBoundingClientRect() : null;
  const pins = Array.from(document.querySelectorAll('#wxMap .wxpin')).map(e => {
    const r = e.getBoundingClientRect();
    const lo = e.querySelector('.wxcell-lh .wx-lo'), hi = e.querySelector('.wxcell-lh .wx-hi');
    const rgb = (s) => (s.match(/[0-9]+/g) || []).map(Number);
    return { city: e.dataset.city, t: e.innerText.split(String.fromCharCode(10)).join(' '), l: r.left, r: r.right, top: r.top, bottom: r.bottom, w: r.width, h: r.height,
      lo: lo ? lo.innerText.trim() : '', hi: hi ? hi.innerText.trim() : '', lrgb: lo ? rgb(getComputedStyle(lo).color) : [], hrgb: hi ? rgb(getComputedStyle(hi).color) : [] };
  });
  let ovArea = 0, worst = '';
  for (let i = 0; i < pins.length; i++) for (let j = i + 1; j < pins.length; j++) {
    const a = pins[i], b = pins[j];
    const ow = Math.min(a.r, b.r) - Math.max(a.l, b.l), oh = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (ow > 0 && oh > 0) { const ar = ow * oh; if (ar > ovArea) { ovArea = ar; worst = a.city + '×' + b.city + ' ' + ow.toFixed(1) + 'x' + oh.toFixed(1); } }
  }
  const outside = mr ? pins.filter(p => p.l < mr.left - 0.5 || p.r > mr.right + 0.5 || p.top < mr.top - 0.5 || p.bottom > mr.bottom + 0.5).map(p => p.city) : [];
  const sum = Array.from(document.querySelectorAll('#wxSum .wxsum-i')).map(e => e.innerText.split(String.fromCharCode(10)).join(' '));
  const cast = document.querySelector('#mlWxModal .wxcast');
  const av = cast && cast.querySelector('.wxcast-av');
  const cr = cast ? cast.getBoundingClientRect() : null;
  const imgs = Array.from(document.querySelectorAll('#mlWxModal img')).map(e => e.getAttribute('src') || '');
  return { open: true, svg: !!svg, paths: svg ? svg.querySelectorAll('path').length : 0, dots: document.querySelectorAll('#wxMap .wxmap-dot').length,
    pins, ovArea, worst, outside, sum, sumN: sum.length,
    cast: cast ? cast.innerText.split(String.fromCharCode(10)).join(' ') : '', avSrc: av ? (av.getAttribute('src') || '') : '', avLoaded: av ? (av.complete && av.naturalWidth > 0) : false,
    castBox: cr ? { l: cr.left, r: cr.right, top: cr.top, bottom: cr.bottom } : null,
    mapBox: mr ? { l: mr.left, r: mr.right, top: mr.top, bottom: mr.bottom } : null,
    imgs, extImg: imgs.filter(s => /^https?:/i.test(s) || s.includes('map')).length,
    cardW: Math.round(document.querySelector('#mlWxModal .wxcard').getBoundingClientRect().width),
    vw: window.innerWidth, overflowX: document.querySelector('#mlWxModal .wxcard').scrollWidth > document.querySelector('#mlWxModal .wxcard').clientWidth + 2 };
}"""


async def weather_checks(pg, tag, is_live, is_pc=False):
    chip = await pg.evaluate("""() => { const c = document.getElementById('wxChip'); if (!c) return { miss: true };
      const r = c.getBoundingClientRect(); const sb = document.getElementById('statusBar').getBoundingClientRect();
      return { hidden: c.hidden, txt: c.innerText.split(String.fromCharCode(10)).join(' '), w: Math.round(r.width), h: Math.round(r.height), inBar: r.top >= sb.top - 1 && r.bottom <= sb.bottom + 2 }; }""")
    check(f"[{tag}] 🌤️ 상단 날씨 미니 칩 — 슬림 유지(높이≤26px · 상태표 줄 안) · '도시 온도°'",
          (not chip.get("miss")) and not chip.get("hidden") and 0 < chip["w"] < 120 and chip["h"] <= 26 and chip["inBar"] and "°" in chip.get("txt", ""), chip)
    await pg.click("#wxChip")
    await pg.wait_for_timeout(900)
    w = await pg.evaluate(WEATHER_JS)
    pins = w.get("pins", [])
    names9 = ["서울", "인천", "대전", "대구", "창원", "울산", "부산", "광주", "제주"]
    ok0 = (not w.get("miss")) and w["svg"] and w["paths"] >= 2 and w["dots"] == 9 and len(pins) == 9 and \
          all(c in [p["city"] for p in pins] for c in names9) and w["ovArea"] == 0 and w["outside"] == [] and not w["overflowX"]
    check(f"[{tag}] 🌤️ 날씨 팝업 SVG 지도 — 인라인 SVG(대한민국 경로 2 · 제주 포함) · 9개 도시 지리 배치 · 배지 겹침 0px² · 지도 밖 배지 0 · overflow 0",
          ok0, {"svg": w.get("svg"), "paths": w.get("paths"), "dots": w.get("dots"), "pins": len(pins), "ovArea": w.get("ovArea"), "worst": w.get("worst"), "outside": w.get("outside"), "cardW": w.get("cardW"), "overflowX": w.get("overflowX")})
    ok1 = len(pins) == 9 and all("°" in p["t"] and ("최저" in p["lo"] or "Low" in p["lo"] or "最低" in p["lo"]) and ("최고" in p["hi"] or "High" in p["hi"] or "最高" in p["hi"]) and len(p["lrgb"]) == 3 and len(p["hrgb"]) == 3 and p["lrgb"][2] > p["lrgb"][0] and p["hrgb"][0] > p["hrgb"][2] for p in pins)
    check(f"[{tag}] 🌤️ 도시 배지 9개 — 도시명·날씨 아이콘·현재기온 + 최저(파랑)/최고(빨강)", ok1,
          [f"{p['city']} [{p['t']}] ({p['lo']} | {p['hi']})" for p in pins[:4]])
    ok2 = w.get("sumN") == 9 and all("°" in s and ("최저" in s or "Low" in s or "最低" in s) and ("최고" in s or "High" in s or "最高" in s) for s in w.get("sum", []))
    check(f"[{tag}] 🌤️ 9개 도시 한눈에 요약 스트립 — 3×3 · 현재/최저/최고", ok2, w.get("sum", [])[:3])
    cast = w.get("cast", "")
    ok3 = ("기상캐스터" in cast) and (("루나" in cast) or ("레오" in cast)) and ("오늘은 서울" in cast) and ("대구" in cast) and any(k in cast for k in ("챙겨", "겉옷", "보내세요")) and \
          any(k in w.get("avSrc", "") for k in ("luna-poster.webp", "leo-poster.webp")) and w.get("avLoaded") and w.get("extImg") == 0 and len(w.get("imgs", [])) == 1
    check(f"[{tag}] 🎙️ AI 기상캐스터 한 줄 브리핑 — 선택 비서(루나/레오) 포스터 아바타 · 배지 · 서울/대구 기온·일교차·복장 멘트 · 외부 이미지 0", ok3,
          {"cast": cast[:150], "av": w.get("avSrc"), "loaded": w.get("avLoaded"), "imgs": len(w.get("imgs", [])), "ext": w.get("extImg")})
    if is_pc:
        cb, mb = w.get("castBox") or {}, w.get("mapBox") or {}
        side = bool(cb and mb) and cb["r"] <= mb["l"] + 2 and abs(cb["top"] - mb["top"]) < mb["bottom"] - mb["top"]
        check(f"[{tag}] 🎙️ PC 날씨 팝업 — 기상캐스터 카드가 지도 왼쪽에 나란히(뉴스 기상도 레이아웃)", side, {"cast": cb, "map": mb, "cardW": w.get("cardW")})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-weather-popup{'-pc' if is_pc else ''}.png"))
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(250)



async def ai_chat_checks(pg, tag, is_live):
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} const r = document.querySelector('.w480-ai'); if (r) r.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(700)
    hdr = await pg.evaluate("""() => { const root = document.querySelector('.w480-ai'); if (!root) return { miss: true };
      const hd = root.querySelector('.w480-hd'); const help = hd.querySelector('.ml-help-btn'); const cap = hd.querySelector('#aiChatCap');
      const cr = cap ? cap.getBoundingClientRect() : null; const svg = cap ? cap.querySelector('svg') : null;
      const kids = Array.from(hd.children).map(e => e.id || (e.className || '').split(' ')[0]);
      const col = cap ? getComputedStyle(cap).color : ''; const brd = cap ? getComputedStyle(cap).borderColor : '';
      return { has: !!cap, w: cr ? Math.round(cr.width) : 0, h: cr ? Math.round(cr.height) : 0, sw: svg ? svg.getAttribute('stroke-width') : '', helpIdx: kids.indexOf('ml-help-btn'), capIdx: kids.indexOf('aiChatCap'), kids,
        capR: cr ? Math.round(cr.right) : 0, hdR: Math.round(hd.getBoundingClientRect().right), vw: window.innerWidth, col, brd, title: (hd.querySelector('.w480-hd-t b') || {}).innerText || '' };
    }""")
    okh = (not hdr.get("miss")) and hdr["has"] and hdr["w"] == 32 and hdr["h"] == 32 and hdr["sw"] == "1.8" and hdr["capIdx"] == hdr["helpIdx"] + 1 and hdr["capR"] <= hdr["hdR"] + 1
    check(f"[{tag}] 📷 AI 카드 헤더 캡처 버튼 — ? 도움말 바로 뒤 · 32×32 · SVG stroke-width 1.8 · 헤더 안(넘침 0)", okh,
          {"kids": hdr.get("kids"), "size": (hdr.get("w"), hdr.get("h")), "sw": hdr.get("sw"), "capR": hdr.get("capR"), "hdR": hdr.get("hdR"), "col": hdr.get("col"), "brd": hdr.get("brd")})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-ai-chat-header.png"))

    # 1) 대화가 없을 때 토스트
    await pg.evaluate("() => { const b = document.getElementById('aiChatCap'); if (b) b.click(); }")
    await pg.wait_for_timeout(500)
    tst = await pg.evaluate("() => { const t = document.getElementById('toast'); return t ? { txt: t.textContent || '', on: t.classList.contains('on') || getComputedStyle(t).opacity !== '0' } : { txt: '', on: false }; }")
    check(f"[{tag}] 📷 빈 대화에서 캡처 클릭 — '먼저 질문을 입력해 주세요' 토스트 안내(공유 모달 안 열림)",
          "먼저 질문을 입력해 주세요" in tst.get("txt", "") and await pg.evaluate("() => document.getElementById('capModal').hidden"), tst)
    await dismiss_transient(pg)

    # 2) 실제 질문 1건 → AI 답변 대기 (제안 칩 클릭)
    await pg.evaluate("() => { const b = document.querySelector('.w480-ai .w480-chips .w480-chip:not(.w480-chip-clear)'); if (b) b.click(); }")
    try:
        await pg.wait_for_function("() => { const ai = Array.from(document.querySelectorAll('.w480-ai .w480-log .w480-bub.ai')).pop(); const btn = document.querySelector('.w480-ai form button'); return ai && !ai.classList.contains('on') && ai.innerText.trim().length > 15 && btn && !btn.classList.contains('w480-stop'); }", timeout=60000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    chat = await pg.evaluate("""() => { const log = document.querySelector('.w480-ai .w480-log'); const me = Array.from(log.querySelectorAll('.w480-bub.me')).pop(); const ai = Array.from(log.querySelectorAll('.w480-bub.ai')).pop();
      return { q: me ? me.innerText.trim() : '', a: ai ? ai.innerText.trim() : '', news: ai ? ai.querySelectorAll('.w480-a-news a').length : 0, n: log.querySelectorAll('.w480-bub').length }; }""")
    check(f"[{tag}] 💬 AI 비서 대화 1건 — 질문 말풍선 + AI 답변 도착", len(chat.get("q", "")) > 2 and len(chat.get("a", "")) > 15, {"q": chat.get("q", "")[:60], "a": chat.get("a", "")[:120], "news": chat.get("news")})

    # 3) 스크롤 체이닝 — 채팅 로그가 맨 아래일 때 휠 아래 → 전체 홈(#main) 스크롤 이어짐
    await pg.wait_for_timeout(500)
    sc0 = await pg.evaluate("""() => { const log = document.querySelector('.w480-ai .w480-log'), main = document.getElementById('main');
      log.scrollIntoView({ block: 'center' });
      let added = 0;
      while (log.scrollHeight <= log.clientHeight + 40 && added < 14) { const d = document.createElement('div'); d.className = 'w480-bub me w480-sctest'; d.innerHTML = '<span>스크롤 체이닝 검증용 임시 말풍선 ' + added + '</span>'; log.appendChild(d); added++; }
      log.scrollTop = log.scrollHeight;
      const st = getComputedStyle(log);
      return { mainBefore: main.scrollTop, logTop: log.scrollTop, logSH: log.scrollHeight, logCH: log.clientHeight, added, ob: st.overscrollBehaviorY || st.overscrollBehavior, winY: window.scrollY };
    }""")
    await pg.wait_for_timeout(400)
    sc_c = await pg.evaluate("""() => { const log = document.querySelector('.w480-ai .w480-log'), main = document.getElementById('main'); const r = log.getBoundingClientRect(); log.scrollTop = log.scrollHeight; return { x: r.left + r.width / 2, y: Math.min(Math.max(r.top + r.height / 2, 100), window.innerHeight - 100), main: main.scrollTop, inView: r.top < window.innerHeight - 80 && r.bottom > 80 }; }""")
    m0 = sc_c["main"]; main_after = m0; ltop = 0; lmax = 0; winY = sc0["winY"]
    for _attempt in range(4):
        await pg.mouse.move(sc_c["x"], sc_c["y"])
        await pg.mouse.wheel(0, 220)
        await pg.wait_for_timeout(450)
        st = await pg.evaluate("() => { const log = document.querySelector('.w480-ai .w480-log'), main = document.getElementById('main'); return { main: main.scrollTop, logTop: log.scrollTop, logMax: log.scrollHeight - log.clientHeight, winY: window.scrollY }; }")
        main_after, ltop, lmax, winY = st["main"], st["logTop"], st["logMax"], st["winY"]
        if main_after > m0 + 5:
            break
    ok_chain = sc0["logSH"] > sc0["logCH"] and main_after > m0 + 5 and abs(ltop - lmax) <= 2
    check(f"[{tag}] 📜 스크롤 체이닝(아래) — 채팅창이 맨 아래일 때 아래 휠 → 홈(#main)이 이어서 스크롤", ok_chain,
          {"ob": sc0["ob"], "mainBefore": m0, "mainAfter": main_after, "logTop": ltop, "logMax": lmax, "added": sc0["added"], "winY": [sc0["winY"], winY], "inView": sc_c["inView"], "pt": (round(sc_c["x"]), round(sc_c["y"]))})
    note("스크롤 컨테이너", f"{tag}: 이 앱은 v4.8.33부터 html·body 잠금(overflow:hidden) 후 #main 내부 스크롤 구조 — window.scrollY=0 고정, 전체 페이지 스크롤 = #main.scrollTop ({m0}→{main_after})")
    # 위쪽 체이닝 — 로그를 맨 위로 올리고 위 휠 → #main 위로 스크롤
    uc = await pg.evaluate("() => { const log = document.querySelector('.w480-ai .w480-log'), main = document.getElementById('main'); const r = log.getBoundingClientRect(); log.scrollTop = 0; return { x: r.left + r.width / 2, y: Math.min(Math.max(r.top + r.height / 2, 100), window.innerHeight - 100), main: main.scrollTop }; }")
    await pg.wait_for_timeout(250)
    m2 = uc["main"]; m3 = m2
    for _attempt in range(4):
        await pg.mouse.move(uc["x"], uc["y"])
        await pg.mouse.wheel(0, -220)
        await pg.wait_for_timeout(450)
        m3 = await pg.evaluate("() => document.getElementById('main').scrollTop")
        if m3 < m2 - 5:
            break
    check(f"[{tag}] 📜 스크롤 체이닝(위) — 채팅창이 맨 위일 때 위 휠 → 홈(#main)이 이어서 위로 스크롤", m3 < m2 - 5, {"before": m2, "after": m3})
    await pg.evaluate("() => { document.querySelectorAll('.w480-sctest').forEach(e => e.remove()); const log = document.querySelector('.w480-ai .w480-log'); log.scrollTop = log.scrollHeight; }")

    # 4) 캡처 → 공유 카드 PNG
    await pg.evaluate("() => { const b = document.getElementById('aiChatCap'); if (b) b.click(); }")
    try:
        await pg.wait_for_function("() => { const m = document.getElementById('capModal'); const im = document.getElementById('capImg'); return m && !m.hidden && im && /^data:image/.test(im.src) && im.complete && im.naturalWidth > 0; }", timeout=20000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    cap = await pg.evaluate("""() => { const m = document.getElementById('capModal'), im = document.getElementById('capImg');
      return { open: m && !m.hidden, src: im ? (im.src || '').slice(0, 30) : '', nw: im ? im.naturalWidth : 0, nh: im ? im.naturalHeight : 0, len: im ? (im.src || '').length : 0, name: (document.getElementById('capMeta') || {}).innerText || '' }; }""")
    okc = cap.get("open") and cap.get("nw") == 1080 and cap.get("nh", 0) > 400 and cap.get("len", 0) > 20000
    check(f"[{tag}] 📷 AI 대화 캡처 — 1080px 폭 고화질 공유 카드 PNG · 높이 동적({cap.get('nh')}px) · 공유/캡처 모달 열림", okc, {k: cap.get(k) for k in ("open", "src", "nw", "nh", "len")})
    if okc:
        data_url = await pg.evaluate("() => document.getElementById('capImg').src")
        try:
            import base64
            b64 = data_url.split(",", 1)[1]
            card_path = os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-ai-chat-card.png")
            with open(card_path, "wb") as f:
                f.write(base64.b64decode(b64))
        except Exception as e:
            note("카드 PNG 저장 실패", str(e))
        await dismiss_transient(pg)
        await shot(pg, os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-ai-chat-capmodal.png"))
    await pg.evaluate("() => { const b = document.getElementById('capClose'); if (b) b.click(); }")
    await pg.wait_for_timeout(400)
    try:
        await pg.evaluate("() => { const b = document.getElementById('capClose'); if (b) b.click(); }")
    except Exception:
        pass
    await pg.evaluate("() => { window.scrollTo(0, 0); const m = document.getElementById('main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(300)


async def ranking_checks(pg, tag, is_live):
    rootinfo = await pg.evaluate("""() => {
      const root = document.querySelector('.w480-rank');
      if (!root) return { miss: true };
      return {
        mkts: Array.from(root.querySelectorAll('.w480-rk-mkt button')).map(b => ({ m: b.dataset.m, t: b.innerText, on: b.classList.contains('on') })),
        types: Array.from(root.querySelectorAll('.w480-rk-type button')).map(b => ({ t: b.dataset.t, hidden: b.hidden, on: b.classList.contains('on') })),
        rows: Array.from(root.querySelectorAll('.w480-rk-list .w480-rk')).map(e => e.innerText.replace(/\\n/g, ' | ')),
        sub: (root.querySelector('.w480-rk-sub') || {}).innerText || '',
      };
    }""")
    ok0 = (not rootinfo.get("miss")) and len(rootinfo["mkts"]) == 2 and rootinfo["mkts"][0]["m"] == "kr" and rootinfo["mkts"][1]["m"] == "us" and \
          [x["t"] for x in rootinfo["types"] if not x["hidden"]] == ["up", "value"] and rootinfo["types"][2]["hidden"] is True and len(rootinfo["rows"]) == 10
    check(f"[{tag}] 🔥 랭킹 카드 — 🇰🇷 국장|🇺🇸 미장 전환 탭 · 국장 기본 10행 · (국장) 급등/거래대금 2탭 · 하락 탭 숨김", ok0, {"mkts": [m["t"] for m in rootinfo.get("mkts", [])], "types": rootinfo.get("types"), "n": len(rootinfo.get("rows", []))})

    # 🇺🇸 미장
    await pg.evaluate("() => { const r = document.querySelector('.w480-rank'); r.scrollIntoView({ block: 'start' }); r.querySelector('.w480-rk-mkt [data-m=\"us\"]').click(); }")
    try:
        await pg.wait_for_function("() => { const rows = Array.from(document.querySelectorAll('.w480-rank .w480-rk-list .w480-rk')); return rows.length === 10 && rows.some(e => e.innerText.includes('$')); }", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    us = await pg.evaluate("""() => {
      const root = document.querySelector('.w480-rank');
      return {
        rows: Array.from(root.querySelectorAll('.w480-rk-list .w480-rk')).map(e => e.innerText.replace(/\\n/g, ' | ')),
        types: Array.from(root.querySelectorAll('.w480-rk-type button')).map(b => ({ t: b.dataset.t, hidden: b.hidden, on: b.classList.contains('on') })),
        sub: (root.querySelector('.w480-rk-sub') || {}).innerText || '',
        ov: root.querySelectorAll('.w480-rk-ov').length,
        mktOn: Array.from(root.querySelectorAll('.w480-rk-mkt button.on')).map(b => b.dataset.m),
      };
    }""")
    ok1 = len(us["rows"]) == 10 and all("$" in r for r in us["rows"]) and all(re.search(r"[+-]\d+\.\d+%", r) for r in us["rows"]) and \
          [x["t"] for x in us["types"] if not x["hidden"]] == ["up", "value", "down"] and us["mktOn"] == ["us"] and "미국" in us["sub"] and us["ov"] >= 5
    check(f"[{tag}] 🔥 미장 급등 TOP 10 — 한국어 종목명·$가격·등락률·시간외 배지 · 하락 탭 등장", ok1, {"rows": us["rows"][:2], "types": us["types"], "ov": us["ov"], "sub": us["sub"]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-rank-us.png"))

    # 거래대금
    await pg.evaluate("() => { document.querySelector('.w480-rank .w480-rk-type [data-t=\"value\"]').click(); }")
    try:
        await pg.wait_for_function("() => { const rows = Array.from(document.querySelectorAll('.w480-rank .w480-rk-list .w480-rk')); return rows.length === 10 && rows.some(e => /\\$[\\d.]+[BM]/.test(e.innerText)); }", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    val = await pg.evaluate("() => Array.from(document.querySelectorAll('.w480-rank .w480-rk-list .w480-rk')).map(e => e.innerText.replace(/\\n/g, ' | '))")
    ok2 = len(val) == 10 and all(re.search(r"\$[\d.]+[BM]", r) for r in val) and all("≈" in r or "조" in r for r in val) and all(re.search(r"[+-]\d+\.\d+%", r) for r in val)
    check(f"[{tag}] 🔥 미장 거래대금 TOP 10 — USD($B/$M) + 원화 환산(≈ …조) + 등락률 + 시간외", ok2, val[:3])
    await dismiss_transient(pg)

    # 하락
    await pg.evaluate("() => { document.querySelector('.w480-rank .w480-rk-type [data-t=\"down\"]').click(); }")
    try:
        await pg.wait_for_function("() => { const rows = Array.from(document.querySelectorAll('.w480-rank .w480-rk-list .w480-rk')); const m = rows[0] && rows[0].innerText.match(/\\$[\\d.]+\\s+([+-][\\d.]+)%/); return rows.length === 10 && m && parseFloat(m[1]) < 0; }", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    dn = await pg.evaluate("() => Array.from(document.querySelectorAll('.w480-rank .w480-rk-list .w480-rk')).map(e => e.innerText.replace(/\\n/g, ' | '))")
    pcts = [float(m.group(1)) for r in dn for m in [re.search(r"\$[\d.]+\s*\|\s*([+-][\d.]+)%", r)] if m]
    check(f"[{tag}] 🔥 미장 하락 TOP 10 — 10행 모두 하락률(음수)", len(dn) == 10 and len(pcts) == 10 and all(v < 0 for v in pcts), pcts[:4])

    # 100위 모달 (미장)
    await pg.evaluate("() => { document.querySelector('.w480-rank .w480-rk-more').click(); }")
    try:
        await pg.wait_for_function("() => { const l = document.querySelector('.w480-rk100-list'); return l && l.querySelectorAll('.w480-rk100-row').length >= 10; }", timeout=20000)
    except Exception:
        pass
    await pg.wait_for_timeout(700)
    mdl = await pg.evaluate("""() => {
      const root = document.querySelector('.w480-rk100'); if (!root) return { miss: true };
      const rows = Array.from(root.querySelectorAll('.w480-rk100-row'));
      return { n: rows.length, first: rows[0] ? rows[0].innerText.replace(/\\n/g, ' | ') : '',
        usRow: rows.filter(e => e.classList.contains('us')).length,
        mHide: root.querySelector('.w480-rk100-m').hidden,
        types: Array.from(root.querySelectorAll('.w480-rk100-t button')).map(b => ({ t: b.dataset.rt, hidden: b.hidden })) };
    }""")
    check(f"[{tag}] 🔥 미장 100위 모달 — 미장 탭 · 100행 · $가격/등락률/거래대금 · 코스피·코스닥 세그 숨김 · 3탭",
          (not mdl.get("miss")) and mdl.get("n", 0) >= 10 and mdl.get("usRow", 0) == mdl.get("n") and "$" in mdl.get("first", "") and mdl.get("mHide") is True and [x["t"] for x in mdl.get("types", []) if not x["hidden"]] == ["up", "value", "down"],
          mdl)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)
    # 국장으로 되돌리기(다음 검사 영향 없게)
    await pg.evaluate("() => { const b = document.querySelector('.w480-rank .w480-rk-mkt [data-m=\"kr\"]'); if (b) b.click(); }")
    await pg.wait_for_timeout(600)


async def sector_checks(pg, tag, is_live):
    await pg.evaluate("() => { const r = document.querySelector('.w480-ss'); if (r) r.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(500)
    s0 = await pg.evaluate("""() => {
      const root = document.querySelector('.w480-ss'); if (!root) return { miss: true };
      return {
        title: (root.querySelector('.w480-hd-t b') || {}).innerText || '',
        mkts: Array.from(root.querySelectorAll('.w480-ss-mkt button')).map(b => b.dataset.m),
        sorts: Array.from(root.querySelectorAll('.w480-ss-sort button')).map(b => b.dataset.s),
        secs: Array.from(root.querySelectorAll('.w480-ss-sec')).map(e => e.innerText),
        items: Array.from(root.querySelectorAll('.w480-ss-item')).map(e => e.innerText.replace(/\\n/g, ' | ')),
        more: (root.querySelector('.w480-ss-more') || {}).innerText || '',
      };
    }""")
    ok0 = (not s0.get("miss")) and s0["title"] == "국장·미장 섹터별 강도" and s0["mkts"] == ["kr", "us"] and s0["sorts"] == ["changeRate", "tradingValue"] and \
          s0["secs"] == ["상승 상위", "하락 하위"] and len(s0["items"]) == 10 and "78" in s0["more"] and all("%" in x for x in s0["items"])
    check(f"[{tag}] 🏭 섹터별 강도 카드(국장) — 등락률순 · 상승 상위 5 + 하락 하위 5 · 등락률/거래대금 · 전체 78개 업종 버튼", ok0, {"secs": s0.get("secs"), "n": len(s0.get("items", [])), "row": s0.get("items", [""])[0]})

    # 첫 줄 펼침 → 대장주 TOP 3
    await pg.evaluate("() => { const r = document.querySelector('.w480-ss .w480-ss-row'); if (r) r.click(); }")
    await pg.wait_for_timeout(300)
    exp = await pg.evaluate("""() => {
      const item = document.querySelector('.w480-ss .w480-ss-item.open');
      if (!item) return { miss: true };
      const p = item.querySelector('.w480-ss-leads');
      return { hidden: p.hidden, h: (p.querySelector('.w480-ss-ldh') || {}).innerText || '', leads: Array.from(p.querySelectorAll('.w480-ss-lead')).map(b => b.innerText.split(String.fromCharCode(10)).join(' ')), exp: item.querySelector('.w480-ss-row').getAttribute('aria-expanded') };
    }""")
    check(f"[{tag}] 🏭 섹터 줄 누르면 펼침 — 대장주 TOP 3(거래대금 기준) · 종목명+거래대금 · aria-expanded",
          (not exp.get("miss")) and exp.get("hidden") is False and "대장주 TOP 3" in exp.get("h", "") and len(exp.get("leads", [])) == 3 and exp.get("exp") == "true", exp)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-sector-strength-kr.png"))

    # 미장
    await pg.evaluate("() => { document.querySelector('.w480-ss .w480-ss-mkt [data-m=\"us\"]').click(); }")
    try:
        await pg.wait_for_function("() => { const items = Array.from(document.querySelectorAll('.w480-ss .w480-ss-item')); return items.length === 10 && items.some(e => e.innerText.includes('$')); }", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    us = await pg.evaluate("""() => { const root = document.querySelector('.w480-ss');
      return { secs: Array.from(root.querySelectorAll('.w480-ss-sec')).map(e => e.innerText),
        items: Array.from(root.querySelectorAll('.w480-ss-item')).map(e => e.innerText.replace(/\\n/g, ' | ')),
        more: (root.querySelector('.w480-ss-more') || {}).innerText || '' }; }""")
    ok1 = len(us["items"]) == 10 and all("$" in x and "%" in x for x in us["items"]) and "138" in us["more"] and us["secs"] == ["상승 상위", "하락 하위"]
    check(f"[{tag}] 🏭 섹터별 강도(미장) — 상승 상위 5 + 하락 하위 5 · 거래대금 $ · 전체 138개 섹터 버튼", ok1, {"row": us["items"][:2], "more": us["more"]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-sector-strength-us.png"))

    # 거래대금순
    await pg.evaluate("() => { document.querySelector('.w480-ss .w480-ss-sort [data-s=\"tradingValue\"]').click(); }")
    try:
        await pg.wait_for_function("() => { const s = document.querySelector('.w480-ss .w480-ss-sec'); return s && s.innerText.includes('거래대금 상위'); }", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    tv = await pg.evaluate("""() => { const root = document.querySelector('.w480-ss');
      return { sec: (root.querySelector('.w480-ss-sec') || {}).innerText || '', n: root.querySelectorAll('.w480-ss-item').length,
               rows: Array.from(root.querySelectorAll('.w480-ss-item')).slice(0, 3).map(e => e.innerText.replace(/\\n/g, ' | ')) }; }""")
    check(f"[{tag}] 🏭 거래대금순 정렬 — '거래대금 상위' 10줄", tv["sec"] == "거래대금 상위" and tv["n"] == 10 and all("$" in r for r in tv["rows"]), tv.get("rows"))

    # 전체 모달 — 138개 + 주요만
    await pg.evaluate("() => { document.querySelector('.w480-ss .w480-ss-more').click(); }")
    try:
        await pg.wait_for_function("() => { const l = document.querySelector('.w480-ss100-list'); return l && l.querySelectorAll('.w480-ss-item').length > 50; }", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    mdl = await pg.evaluate("""() => {
      const root = document.querySelector('.w480-ss100'); if (!root) return { miss: true };
      return { n: root.querySelectorAll('.w480-ss100-list .w480-ss-item').length,
               meta: (root.querySelector('.w480-ss100-meta') || {}).innerText || '',
               fb: (root.querySelector('.w480-ss100-f [data-f="big"]') || {}).innerText || '' };
    }""")
    check(f"[{tag}] 🏭 전체 섹터 모달 — 미장 138개 · '주요 N개' 카운트 표시", (not mdl.get("miss")) and mdl.get("n") == 138 and "138" in mdl.get("meta", "") and re.search(r"\d+", mdl.get("fb", "")) is not None, mdl)
    await pg.evaluate("() => { const b = document.querySelector('.w480-ss100-f [data-f=\"big\"]'); if (b) b.click(); }")
    await pg.wait_for_timeout(400)
    big = await pg.evaluate("() => document.querySelectorAll('.w480-ss100-list .w480-ss-item').length")
    check(f"[{tag}] 🏭 전체 모달 '주요만' 필터 — 138개 → 50~100개 사이", 50 <= big <= 100, big)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)
    # 국장·등락률순으로 복귀
    await pg.evaluate("() => { const r = document.querySelector('.w480-ss'); const m = r.querySelector('.w480-ss-mkt [data-m=\"kr\"]'); if (m) m.click(); const s = r.querySelector('.w480-ss-sort [data-s=\"changeRate\"]'); if (s) s.click(); }")
    await pg.wait_for_timeout(700)


async def heatmap_checks(pg, tag, is_live):
    await pg.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); document.querySelector('#homeHeatBtn').click(); }")
    try:
        await pg.wait_for_function("() => !document.getElementById('heatModal').hidden && document.querySelectorAll('#heatBoard .ht-tile').length > 100", timeout=30000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    us = await pg.evaluate("""() => {
      const m = document.getElementById('heatModal');
      const tiles = Array.from(document.querySelectorAll('#heatBoard .ht-tile'));
      return { open: !m.hidden, title: document.getElementById('heatTitle').innerText, sub: document.getElementById('heatSub').innerText,
        time: document.getElementById('heatTime').innerText, sectors: document.querySelectorAll('#heatBoard .ht-sector').length, tiles: tiles.length,
        txt: tiles.slice(0, 12).map(e => e.innerText.split(String.fromCharCode(10)).join(' ')),
        mktOn: Array.from(document.querySelectorAll('#heatMktSeg button.on')).map(b => b.dataset.heatmkt),
        overflowX: m.scrollWidth > window.innerWidth + 1,
        actsW: Math.round(document.querySelector('.heat-acts').getBoundingClientRect().width),
        actsR: Math.round(document.querySelector('.heat-acts').getBoundingClientRect().right) };
    }""")
    ok0 = us["open"] and "미장 히트맵" in us["title"] and us["mktOn"] == ["us"] and 10 <= us["sectors"] <= 12 and 100 <= us["tiles"] <= 150 and \
          (int(re.search(r"(\d+)종목", us["sub"]).group(1)) == us["tiles"] if re.search(r"(\d+)종목", us["sub"]) else False) and \
          sum(1 for t in us["txt"] if "%" in t) >= 6 and any(re.search(r"[+-]\d+\.\d+%", t) for t in us["txt"]) and \
          all(t.strip() != "" for t in us["txt"]) and not us["overflowX"] and us["actsR"] <= (390 if "모바일" in tag else 1280) + 1
    check(f"[{tag}] 🗺️ 미장 히트맵 — 12섹터 · {us['tiles']}종목(100~150) · 타일 등락률/이름 · 헤더 한 화면(overflow 0)", ok0, {"title": us["title"], "sub": us["sub"], "sectors": us["sectors"], "tiles": us["tiles"], "acts": (us["actsW"], us["actsR"]), "txt": us["txt"][:4]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-heatmap-us.png"))

    # 타일 탭 → 상세
    await pg.evaluate("() => { const t = document.querySelector('#heatBoard .ht-tile'); if (t) t.click(); }")
    await pg.wait_for_timeout(1400)
    dt = await pg.evaluate("""() => { const sh = document.getElementById('sheet');
      return { open: !sh.hidden && sh.classList.contains('open'), nm: (document.querySelector('#sheet .d-nm') || {}).innerText || '',
               heatClosed: document.getElementById('heatModal').hidden }; }""")
    check(f"[{tag}] 🗺️ 미장 히트맵 타일 탭 → 종목 상세 시트 열림(히트맵 닫힘 · 종목명 표시)", dt.get("open") is True and dt.get("nm") != "" and dt.get("heatClosed") is True, dt)
    if dt.get("open"):
        await pg.evaluate("() => { const b = document.getElementById('sheetClose'); if (b) b.click(); }")
        await pg.wait_for_timeout(500)

    # 국장 전환
    await pg.evaluate("() => { document.querySelector('#homeHeatBtn').click(); }")
    try:
        await pg.wait_for_function("() => !document.getElementById('heatModal').hidden", timeout=10000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { document.querySelector('#heatMktSeg [data-heatmkt=\"kr\"]').click(); }")
    try:
        await pg.wait_for_function("() => document.getElementById('heatTitle').innerText.includes('국장') && document.querySelectorAll('#heatBoard .ht-tile').length >= 130 && document.querySelector('#heatMktSeg button.on') && document.querySelector('#heatMktSeg button.on').dataset.heatmkt === 'kr'", timeout=30000)
    except Exception:
        pass
    await pg.wait_for_timeout(700)
    kr = await pg.evaluate("""() => {
      const m = document.getElementById('heatModal');
      const tiles = Array.from(document.querySelectorAll('#heatBoard .ht-tile'));
      const pcts = tiles.map(e => { const s = e.querySelector('.ht-pc'); return s ? parseFloat(s.innerText.replace('%', '')) : null; }).filter(v => v !== null && !isNaN(v));
      return { title: document.getElementById('heatTitle').innerText, sub: document.getElementById('heatSub').innerText, time: document.getElementById('heatTime').innerText,
        sectors: document.querySelectorAll('#heatBoard .ht-sector').length, tiles: tiles.length,
        mktOn: Array.from(document.querySelectorAll('#heatMktSeg button.on')).map(b => b.dataset.heatmkt),
        body: (document.getElementById('heatBoard') || {}).innerText || '',
        pcts, nz: pcts.filter(v => Math.abs(v) >= 0.01).length, overflowX: m.scrollWidth > window.innerWidth + 1 };
    }""")
    open_now = kr_market_open()
    ok1 = "국장 히트맵" in kr["title"] and kr["mktOn"] == ["kr"] and 10 <= kr["sectors"] <= 12 and 100 <= kr["tiles"] <= 150 and \
          (int(re.search(r"(\d+)종목", kr["sub"]).group(1)) == kr["tiles"] if re.search(r"(\d+)종목", kr["sub"]) else False) and \
          ("삼성전자" in kr["body"]) and (not kr["overflowX"]) and ((kr["nz"] >= max(3, int(len(kr["pcts"]) * 0.5))) if open_now else True)
    check(f"[{tag}] 🗺️ 국장 히트맵 — 🇰🇷 국장 탭 · 12업종 · {kr['tiles']}종목 · 삼성전자 등 한국어명 · 등락률 타일색(비영 {kr['nz']}/{len(kr['pcts'])}) · overflow 0", ok1,
          {"title": kr["title"], "mktOn": kr["mktOn"], "hasSam": ("삼성전자" in kr["body"]), "overflowX": kr["overflowX"], "sub": kr["sub"], "time": kr["time"], "sectors": kr["sectors"], "tiles": kr["tiles"], "nz": kr["nz"], "n": len(kr["pcts"]), "open": open_now})
    if not open_now:
        note("국장 히트맵 장전", f"{tag}: 장전이라 타일 등락률 0.00% — 개장 후 라이브 재검수 필요")
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-heatmap-kr.png"))

    # 국장 타일 탭 → 상세 (005930 삼성전자)
    tapped = await pg.evaluate("""() => { const t = document.querySelector('#heatBoard .ht-tile[data-id="005930"]') || document.querySelector('#heatBoard .ht-tile'); if (!t) return false; t.click(); return true; }""")
    await pg.wait_for_timeout(1500)
    dt2 = await pg.evaluate("""() => { const sh = document.getElementById('sheet');
      return { open: !sh.hidden && sh.classList.contains('open'), nm: (document.querySelector('#sheet .d-nm') || {}).innerText || '' }; }""")
    check(f"[{tag}] 🗺️ 국장 히트맵 타일 탭 → 국내 종목 상세 시트(삼성전자 등) 열림", bool(tapped) and dt2.get("open") is True and dt2.get("nm") != "", dt2)
    if dt2.get("open"):
        await pg.evaluate("() => { const b = document.getElementById('sheetClose'); if (b) b.click(); }")
        await pg.wait_for_timeout(500)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)


async def glossary_checks(pg, tag, is_live):
    await pg.evaluate("() => { try { setNav('tools'); } catch (_) {} }")
    await pg.wait_for_timeout(700)
    pos = await pg.evaluate("""() => {
      const secs = Array.from(document.querySelectorAll('#view-tools section.card'));
      const ids = secs.map(s => s.id || '');
      const c = document.getElementById('contactCard'), g = document.getElementById('glossaryCard');
      if (!c || !g) return { miss: true };
      const cr = c.getBoundingClientRect(), gr = g.getBoundingClientRect();
      return { ci: ids.indexOf('contactCard'), gi: ids.indexOf('glossaryCard'), adj: ids.indexOf('glossaryCard') === ids.indexOf('contactCard') + 1,
               below: gr.top > cr.top, ct: (c.querySelector('.card-h') || {}).innerText || '', gt: (g.querySelector('.card-h') || {}).innerText || '' };
    }""")
    check(f"[{tag}] ⚙️ 설정 — 📖 용어 정리가 ✉️ 문의 바로 아래(다음 카드)에 위치", (not pos.get("miss")) and pos["adj"] is True and pos["below"] is True and "문의" in pos["ct"] and "용어" in pos["gt"], pos)
    # 두 카드가 함께 보이게 스크롤 후 스크린샷 (위치 증빙)
    await pg.evaluate("""() => { const g = document.getElementById('glossaryCard'); const c = document.getElementById('contactCard');
      const m = document.getElementById('main'); if (g && c && m) { m.scrollTop = Math.max(0, Math.min(g.offsetTop - 140, c.offsetTop - 92)); } }""")
    await pg.wait_for_timeout(400)
    await shot(pg, os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-settings-glossary-pos.png"))

    await pg.evaluate("() => { const b = document.getElementById('glossaryBtn'); if (b) b.click(); }")
    await pg.wait_for_timeout(700)
    g = await pg.evaluate("""() => {
      const t = document.querySelector('.glocomp');
      const wrap = document.querySelector('.glocomp-wrap');
      const card = document.querySelector('.glocard');
      if (!t || !card) return { miss: true };
      const cr = card.getBoundingClientRect(), wr = wrap.getBoundingClientRect();
      const ths = Array.from(t.querySelectorAll('thead th')).map(e => { const r = e.getBoundingClientRect(); return { t: e.innerText.trim(), l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width) }; });
      const tdLast = Array.from(t.querySelectorAll('tbody tr')).map(tr => { const td = tr.lastElementChild.getBoundingClientRect(); return Math.round(td.right); });
      return { open: !!document.getElementById('mlGloModal'), rows: t.querySelectorAll('tbody tr').length, ths,
        cardL: Math.round(cr.left), cardR: Math.round(cr.right), vw: window.innerWidth,
        wrapW: Math.round(wr.width), wrapScrollW: wrap.scrollWidth, scrollX: BODY_SCROLLX(),
        lastColsRight: tdLast, maxRight: Math.max(...tdLast), terms: document.querySelectorAll('#gloList .gloterm').length };
    }""".replace("BODY_SCROLLX()", "document.documentElement.scrollWidth"))
    ok = (not g.get("miss")) and g["open"] and g["rows"] == 5 and [x["t"] for x in g["ths"]] == ["구분", "현물", "선물", "CFD"] and \
         all(x["r"] <= g["cardR"] + 0.5 and x["r"] <= g["vw"] for x in g["ths"]) and g["maxRight"] <= g["cardR"] + 0.5 and \
         g["wrapScrollW"] <= g["wrapW"] + 2 and g["scrollX"] <= g["vw"]
    widths = [x["w"] for x in g.get("ths", [])]
    ratio_ok = len(widths) == 4 and abs(widths[0] / widths[1] - 22 / 26) < 0.06 and abs(widths[1] / widths[2] - 1) < 0.05 and abs(widths[2] / widths[3] - 1) < 0.05
    check(f"[{tag}] 📖 용어 사전 비교표 — 4열(구분·현물·선물·CFD) 전부 카드/화면 안 · 가로 스크롤 0 · 열 너비 22/26/26/26 비율",
          ok and ratio_ok, {"ths": g.get("ths"), "cardR": g.get("cardR"), "maxRight": g.get("maxRight"), "wrap": (g.get("wrapW"), g.get("wrapScrollW")), "widths": widths, "ratio_ok": ratio_ok})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-glossary-compare.png"))
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} }")
    await pg.wait_for_timeout(500)


async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                              user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}·모바일] 390×844 로드 — VERSION v4.12.25 · JS 예외 0", ver == "v4.12.25" and not errs, {"ver": ver, "errs": errs[:3]})

    await weather_checks(pg, tag + "·모바일", is_live)
    await ai_chat_checks(pg, tag + "·모바일", is_live)
    await ranking_checks(pg, tag + "·모바일", is_live)
    await sector_checks(pg, tag + "·모바일", is_live)
    await heatmap_checks(pg, tag + "·모바일", is_live)
    await glossary_checks(pg, tag + "·모바일", is_live)

    check(f"[{tag}·모바일] JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad, {"errs": errs[:4], "bad": bad[:4]})
    await ctx.close()
    await b.close()


async def pc_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}·PC] 1280×800 로드 — VERSION v4.12.25", ver == "v4.12.25", ver)

    await weather_checks(pg, tag + "·PC", is_live, is_pc=True)

    rk = await pg.evaluate("""() => { const root = document.querySelector('.w480-rank');
      return root ? { mkts: root.querySelectorAll('.w480-rk-mkt button').length, n: root.querySelectorAll('.w480-rk-list .w480-rk').length,
        cardW: Math.round(root.getBoundingClientRect().width) } : null; }""")
    check(f"[{tag}·PC] 🔥 랭킹 카드 — 국장|미장 2탭 · 10행", bool(rk) and rk["mkts"] == 2 and rk["n"] == 10, rk)
    await pg.evaluate("() => { const r = document.querySelector('.w480-rank'); r.querySelector('.w480-rk-mkt [data-m=\"us\"]').click(); }")
    try:
        await pg.wait_for_function("() => { const rows = Array.from(document.querySelectorAll('.w480-rank .w480-rk-list .w480-rk')); return rows.length === 10 && rows.some(e => e.innerText.includes('$')); }", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    us = await pg.evaluate("() => Array.from(document.querySelectorAll('.w480-rank .w480-rk-list .w480-rk')).map(e => e.innerText.replace(/\\n/g, ' | '))")
    check(f"[{tag}·PC] 🔥 미장 급등 TOP 10 — $가격 · 등락률 · 시간외", len(us) == 10 and all("$" in x for x in us) and all("%" in x for x in us), us[:2])
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-home-pc.png"))

    # PC 섹터 카드
    ss = await pg.evaluate("""() => { const root = document.querySelector('.w480-ss');
      return root ? { title: (root.querySelector('.w480-hd-t b') || {}).innerText || '', n: root.querySelectorAll('.w480-ss-item').length,
        secs: Array.from(root.querySelectorAll('.w480-ss-sec')).map(e => e.innerText) } : null; }""")
    check(f"[{tag}·PC] 🏭 섹터별 강도 카드 — 국장 10줄 · 상승 상위/하락 하위", bool(ss) and ss["n"] == 10 and ss["secs"] == ["상승 상위", "하락 하위"], ss)

    # PC 히트맵
    await pg.evaluate("() => { document.querySelector('#homeHeatBtn').click(); }")
    try:
        await pg.wait_for_function("() => !document.getElementById('heatModal').hidden && document.querySelectorAll('#heatBoard .ht-tile').length > 100", timeout=30000)
    except Exception:
        pass
    await pg.wait_for_timeout(700)
    hm = await pg.evaluate("""() => { const m = document.getElementById('heatModal'); const acts = document.querySelector('.heat-acts').getBoundingClientRect(); const top = document.querySelector('.heat-top').getBoundingClientRect();
      const titles = document.querySelector('.heat-ttl').getBoundingClientRect();
      return { title: document.getElementById('heatTitle').innerText, sectors: document.querySelectorAll('#heatBoard .ht-sector').length,
        tiles: document.querySelectorAll('#heatBoard .ht-tile').length, overflowX: m.scrollWidth > window.innerWidth + 1,
        singleRow: Math.abs(acts.top + acts.height / 2 - titles.top - titles.height / 2) < 14, actsR: Math.round(acts.right), vw: window.innerWidth }; }""")
    check(f"[{tag}·PC] 🗺️ 미장 히트맵 — 12섹터 · {hm['tiles']}종목 · 헤더 한 줄 정렬 · overflow 0",
          "미장 히트맵" in hm["title"] and 10 <= hm["sectors"] <= 12 and 100 <= hm["tiles"] <= 150 and not hm["overflowX"] and hm["singleRow"] and hm["actsR"] <= hm["vw"], hm)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41225-{'live' if is_live else 'local'}-heatmap-pc.png"))
    await pg.evaluate("() => { document.querySelector('#heatMktSeg [data-heatmkt=\"kr\"]').click(); }")
    try:
        await pg.wait_for_function("() => document.getElementById('heatTitle').innerText.includes('국장') && document.querySelectorAll('#heatBoard .ht-tile').length >= 130 && document.querySelector('#heatMktSeg button.on') && document.querySelector('#heatMktSeg button.on').dataset.heatmkt === 'kr'", timeout=30000)
    except Exception:
        pass
    await pg.wait_for_timeout(700)
    hk = await pg.evaluate("() => ({ title: document.getElementById('heatTitle').innerText, sub: document.getElementById('heatSub').innerText, sectors: document.querySelectorAll('#heatBoard .ht-sector').length, tiles: document.querySelectorAll('#heatBoard .ht-tile').length, body: document.getElementById('heatBoard').innerText })")
    check(f"[{tag}·PC] 🗺️ 국장 히트맵 탭 전환 — 12업종 · {hk['tiles']}종목 · 삼성전자 포함", "국장 히트맵" in hk["title"] and 10 <= hk["sectors"] <= 12 and hk["tiles"] == 144 and "삼성전자" in hk["body"], {"title": hk["title"], "sub": hk["sub"], "tiles": hk["tiles"], "sectors": hk["sectors"], "hasSam": ("삼성전자" in hk["body"]), "bodyHead": hk["body"][:120]})
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)

    # PC 용어 사전
    await pg.evaluate("() => { try { setNav('tools'); } catch (_) {} }")
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => { const b = document.getElementById('glossaryBtn'); if (b) b.click(); }")
    await pg.wait_for_timeout(700)
    g = await pg.evaluate("""() => { const t = document.querySelector('.glocomp'), card = document.querySelector('.glocard'), wrap = document.querySelector('.glocomp-wrap');
      if (!t) return { miss: true };
      const cr = card.getBoundingClientRect(), wr = wrap.getBoundingClientRect();
      const ths = Array.from(t.querySelectorAll('thead th')).map(e => { const r = e.getBoundingClientRect(); return { t: e.innerText.trim(), r: Math.round(r.right) }; });
      return { ths, cardR: Math.round(cr.right), wrapW: Math.round(wr.width), wrapScrollW: wrap.scrollWidth }; }""")
    check(f"[{tag}·PC] 📖 용어 사전 비교표 — 4열 모두 카드 안 · 가로 스크롤 0",
          (not g.get("miss")) and [x["t"] for x in g["ths"]] == ["구분", "현물", "선물", "CFD"] and all(x["r"] <= g["cardR"] for x in g["ths"]) and g["wrapScrollW"] <= g["wrapW"] + 2, g)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)
    check(f"[{tag}·PC] JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad, {"errs": errs[:4], "bad": bad[:4]})
    await ctx.close()
    await b.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    if not args.local and not args.live:
        args.local = True

    static_checks()
    endpoint_checks()

    if args.local:
        httpd = serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            await mobile_runtime(p, base, "local", False)
            await pc_runtime(p, base, "local", False)
        httpd.shutdown()

    if args.live:
        async with async_playwright() as p:
            await mobile_runtime(p, LIVE, "live", True)
            await pc_runtime(p, LIVE, "live", True)

    print(f"\n===== v4.12.25 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if NOTES:
        print("NOTES:")
        for n in NOTES:
            print("  *", n)
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41225-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "notes": NOTES, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

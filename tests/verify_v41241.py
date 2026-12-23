#!/usr/bin/env python3
"""v4.12.41 검수 — 🔥 네이버 테마 264개(자동 확장) · 카테고리 7분류 + 인기 20 · 실시간 검색(초성) · 테마 구성종목 + 편입 사유 · 워커 v1.10.3.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41241.py          # 로컬
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41241.py --live   # 라이브

  산출물(live): screenshots/v41241-live-themes-list.png    (카테고리 칩 + 인기 20 테마 목록)
                screenshots/v41241-live-theme-search.png   (원전 검색 결과)
                screenshots/v41241-live-theme-stocks.png   (테마 상세 구성종목 + 편입 사유)
                screenshots/v41241-{local|live}-report.json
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
PORT = 8998
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
UA_PC = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
SITE = "https://marketlive.kr"
PASS, FAIL, NOTES = [], [], []
T0 = time.time()
EXPECT_TOTAL_THEMES = 264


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


def http_json(url, timeout=40):
    req = urllib.request.Request(url, headers={"user-agent": UA_M, "accept": "application/json", "referer": "https://marketlive.kr/"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace")), {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            body = None
        return e.code, body, ({k.lower(): v for k, v in e.headers.items()} if e.headers else {})
    except Exception as e:
        return 0, {"_err": str(e)[:200]}, {}


def http_text(url, timeout=30):
    req = urllib.request.Request(url, headers={"user-agent": UA_M, "accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:
        return 0, ""


def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.41 전면 반영 (4.12.40 잔존 0)", "4.12.41" in idx and "4.12.40" not in idx, idx.count("4.12.41"))
    check("en/ja/zh 랜딩 ?v=4.12.41", all("4.12.41" in read(p) and "4.12.40" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html")))
    check("manifest ?v=4.12.41", "4.12.41" in read("manifest.json") and "4.12.41" in read("manifest.webmanifest"))
    check("index.html ml_nickname.js ?v=4.12.41b", 'src="ml_nickname.js?v=4.12.41b"' in idx)
    check("PC 상단 탭 이름 통일 — '개미놀이터'→pcnav-l1 '모의투자 · 개미놀이터'(1줄) · pcnav-l2 2줄 폴백 · i18n 4개국어 · CSS 미디어쿼리",
          all(x in idx for x in ('<span class="pcnav-l1">모의투자 · 개미놀이터</span>', '<span class="pcnav-l2"><b>모의투자</b><em>개미놀이터</em></span>', 'class="pcnav-extra"'))
          and "<span>개미놀이터</span>" not in idx
          and "['모의투자 · 개미놀이터', 'Paper trading · Playground', '模拟投资 · 散户游乐场', '模擬投資・個人投資家の広場']" in read("i18n-data.js")
          and ".pcnav .pcnav-extra .pcnav-l2" in read("styles.css") and "@media (min-width:1024px) and (max-width:1199px)" in read("styles.css"))
    check("🎅 산타룩 캐시버스팅 — hostAsset ?v=4.12.41 · ml_lotto_game.js ?v=4.12.41b · sw SHELL 에셋 4종 ?v=4.12.41",
          "'assets/' + name + '?v=4.12.41'" in read("ml_lotto_game.js") and 'src="ml_lotto_game.js?v=4.12.41b"' in idx
          and "'./ml_lotto_game.js?v=4.12.41b'" in read("sw.js")
          and all(("'./assets/%s?v=4.12.41'" % n) in read("sw.js") for n in ("luna-lotto-cutout.mp4", "luna-lotto-cutout-poster.webp", "leo-lotto-cutout.mp4", "leo-lotto-cutout-poster.webp")))
    bk = os.path.join(ROOT, "assets", "backup_normal")
    check("🎅 산타룩 에셋 교체 + 일반 복장 백업(assets/backup_normal/ 4종)",
          all(os.path.exists(os.path.join(bk, n)) for n in ("luna-lotto-cutout.mp4", "luna-lotto-cutout-poster.webp", "leo-lotto-cutout.mp4", "leo-lotto-cutout-poster.webp"))
          and os.path.getsize(os.path.join(ROOT, "assets", "luna-lotto-cutout.mp4")) > 1800000 and os.path.getsize(os.path.join(ROOT, "assets", "leo-lotto-cutout.mp4")) > 1800000
          and os.path.getsize(os.path.join(bk, "luna-lotto-cutout.mp4")) < 1600000 and os.path.getsize(os.path.join(bk, "leo-lotto-cutout.mp4")) < 1600000,
          f"santa luna {os.path.getsize(os.path.join(ROOT, 'assets', 'luna-lotto-cutout.mp4'))} · leo {os.path.getsize(os.path.join(ROOT, 'assets', 'leo-lotto-cutout.mp4'))}")
    app = read("app.js"); w480 = read("v480_widgets.js"); r483 = read("v483_report.js"); sw = read("sw.js"); wk = read("worker/index.js"); css = read("v480_widgets.css")
    ap = read("app.js"); v4 = read("v480_widgets.js"); v4c = read("v480_widgets.css"); stc = read("styles.css")
    check("📷 캡처 버튼 누락분 보강 — 홈 공매도 TOP 5 · 시장 공매도 상위 30 · 수급주체별 상위 · 종목 상세 공매도 현황 · 테마 목록 · 테마/섹터 관련주 모달",
          all(x in idx for x in ('data-minicap="short"', 'aria-label="공매도 상위 TOP 5 캡처"'))
          and all(x in ap for x in ('data-trcap="shortTab"', 'data-trcap="flowTab"', 'data-trcap="stockShort"', 'function capShortHomeImage(', 'function capShortTabImage(', 'function capFlowTabImage(', 'function capStockShortImage(', 'function bindTrCapBtns('))
          and all(x in v4 for x in ('function themeListCardCanvas(', 'function stocksCardCanvas(', 'w480-thx-cap', 'w480-ssx-cap', "if (mode === 'theme') {", 'function modalHeadBtn(', 'function modalFsToggle(')))
    check("⛶ 전체화면 — 테마/섹터 관련주 모달 전용(슬림 헤더 버튼 · 561px↑ 노출) · 뒤로가기 전체화면 먼저 해제",
          '.w480-rk100-wrap.fs .w480-modal' in v4c and '.w480-modal-hd .w480-fsbtn' in v4c and "wm.classList.contains('fs')" in ap and 'w480-fsbtn' in ap)
    check("공매도 상위 30 게이지 절대 스케일(0~100%) · 3단 색 · 범례 · 정렬 3종(대금순 기본|비중순|거래량순)",
          "sort: 'amt'" in ap and 'function shortSortLabel(' in ap and 'function shortBarCol(' in ap
          and 'Math.max(0, Math.min(100, rl))' in ap and 'sh-bar-abs' in ap and '총 거래량 대비 공매도 비중' in ap
          and all(('data-shsort="%s"' % k) in ap for k in ('amt', 'ratio', 'vol'))
          and '.sh-bar i.lv-hi' in stc and '.sh-legend' in stc)
    check("app.js VERSION v4.12.41 · 도움말 sectorStrength에 테마 안내", "const VERSION = 'v4.12.41';" in app and "네이버 금융 테마 264개" in app)
    check("v480_widgets VERSION 4.12.41 · NOTICE_LATEST 4.12.41 · 공지 4개국어 항목",
          "const VERSION = '4.12.41';" in w480 and "const NOTICE_LATEST = '4.12.41';" in w480 and 'ver: "v4.12.41"' in w480 and all(k in w480[w480.index('ver: "v4.12.41"'):w480.index('ver: "v4.12.41"') + 3000] for k in ("테마", "themes", "主题", "テーマ")))
    check("v483_report VERSION 4.12.41", "var VERSION = '4.12.41';" in r483)
    check("sw.js VERSION ml-v4.12.41 · SHELL ml_nickname ?v=4.12.41b · v4.12.41 주석", "const VERSION = 'ml-v4.12.41';" in sw and "'./ml_nickname.js?v=4.12.41b'" in sw and "v4.12.41:" in sw)
    check("v480_widgets: 업종|테마 전환 탭 구조 (w480-ss-mode · w480-ss-ind · w480-ss-th · syncMode)",
          all(x in w480 for x in ("w480-seg w480-ss-mode", "w480-ss-ind", "w480-ss-th", "ssModeInd:", "thModeTheme:", "function syncMode()")))
    check("v480_widgets: 업종 78개 유지 — ssModeInd·ssMoreKr·sectorItemHtml 그대로 · 테마 탭 추가",
          all(x in w480 for x in ("ssModeInd: ['🏭 업종 78'", "ssMoreKr:", "function sectorItemHtml(", "function openSectorStocks(", "w480-seg w480-ss-mode", "data-v=\"ind\"", "data-v=\"theme\"")))
    check("v480_widgets: 테마 상수/함수 — TH_CAT_ORDER(인기·7분류·전체) · TH_ALIAS(원전→원자력) · 초성 · 검색",
          all(x in w480 for x in ("const TH_CAT_ORDER = ['popular', 'ai', 'energy', 'battery', 'bio', 'defense', 'finance', 'industry', 'all'];",
                                  "TH_CHOSEONG = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'", "'원전': ['원자력', '핵융합']", "function thChoseong(", "function thTokenHit(", "function thApply(", "async function themesFetch()", "function thItemHtml(", "function thLeadersHtml(", "function openThemeStocks(", "function openThemeAll(")))
    check("v480_widgets: 워커 경로 /themes/kr · /themes/kr/{no} · 클라 캐시 60s(목록)/120s(상세)",
          "'/themes/kr'" in w480 and "'/themes/kr/' + encodeURIComponent(no)" in w480 and "cached('themes_kr_list', 60e3, themesFetch)" in w480 and "cached('theme_stocks_' + no, 120e3" in w480)
    check("v480_widgets: i18n 카테고리 7분류 4개국어 (thCatAi·Energy·Battery·Bio·Defense·Finance·Industry·Pop·All)",
          all((k + ": [") in w480 for k in ("thCatPop", "thCatAi", "thCatEnergy", "thCatBattery", "thCatBio", "thCatDefense", "thCatFinance", "thCatIndustry", "thCatAll", "thSearchPh", "thSearchRes", "thSearchEmpty", "thLeadersH", "thMore", "thAllTitle", "thNote", "thAsOf", "thStocksPxCol", "thStocksNote", "thStocksEmpty", "thListCol")))
    check("v480_widgets: 편입 사유 1~2줄(.w480-thx-rs) · 주도주 2개 · 상승/하락 수 · 검색 결과 문구",
          "w480-thx-rs" in w480 and "thLeadersH" in w480 and "T('ssUpDn', { u: num(r.up) || 0, d: num(r.dn) || 0 })" in w480 and "T('thSearchRes', { q: qTxt, n: arr.length })" in w480)
    check("v480_widgets.css: 테마 칩·행·모달 스타일 + 편입 사유 2줄 말줄임(-webkit-line-clamp:2)",
          all(x in css for x in (".w480-th-chip{", ".w480-th-chip.on{", ".w480-th-row{", ".w480-th-lead{", ".w480-thx-row{", ".w480-thx-rs{", "-webkit-line-clamp:2", ".w480-th100-cats{")))
    check("워커 v1.10.3 (site 4.12.41) · /themes/kr · /themes/kr/{no} 라우트 · feats 등재",
          "v: '1.10.3', site: '4.12.41'" in wk and "if (p === '/themes/kr')" in wk and "if (p.startsWith('/themes/kr/'))" in wk and "'themes/kr', 'themes/kr/{no}'" in wk)
    check("워커: stock.naver cursor 루프(무중복·무누락) · m.stock 페이지 루프 · themeItemInfoMap 편입 사유",
          all(x in wk for x in ("api/stockSecurity/rankings/v2/domestic/themes?", "size: '100'", "if (!arr.length || !j.hasNext || !j.cursor || j.cursor === cursor) break;",
                                "/api/stocks/theme/' + encodeURIComponent(no) + '?page=' + pg + '&pageSize=100'", "themeItemInfoMap", "reason: map[cd] || ''")))
    check("워커: TTL 장중 60s(목록)/120s(상세) · 마감 600s · 주말 6h · Edge Cache + stale 폴백 · KV 쓰기 0",
          all(x in wk for x in ("function themeTtlMs(kind)", "if (ph === 'weekend') return 6 * 3600e3;", "return kind === 'detail' ? 120e3 : 60e3;", "return 600e3;", "themes_kr_list_bak_v1", "themes_kr_item_bak_v1_"))
          and "KIS_KV" not in wk[wk.index("v1.10.3 (site 4.12.41) · 🔥 네이버 테마"):wk.index("/* ── 세부 히트맵")])
    # 카테고리 매핑 전수 — 264개 코드가 7분류에 정확히 1곳씩 + 인기 20
    m = re.search(r"const THEME_CATS = \{(.*?)\n\};", wk, re.S)
    cats = dict(re.findall(r"(\w+): '([0-9,]+)'", m.group(1))) if m else {}
    popm = re.search(r"const THEME_POP = '([0-9,]+)';", wk)
    pop = popm.group(1).split(",") if popm else []
    allcodes = [c for k in cats for c in cats[k].split(",")]
    check("워커 THEME_CATS 7분류 전수 264개 · 중복 0 · 인기 20",
          len(allcodes) == 264 and len(set(allcodes)) == 264 and {k: len(v.split(",")) for k, v in cats.items()} == {"ai": 51, "energy": 23, "battery": 21, "bio": 29, "defense": 9, "finance": 36, "industry": 95} and len(pop) == 20 and len(set(pop)) == 20 and set(pop) <= set(allcodes),
          {k: len(v.split(",")) for k, v in cats.items()})
    # 조사 원본 themes_by_category.json 과 같은 집합인지
    src_json = os.path.join(ROOT, "..", "..", "handoffs", "🔍-네이버-테마-260-0원-무료-api-실측-조사", "themes_by_category.json")
    if os.path.exists(src_json):
        sj = json.load(open(src_json, encoding="utf-8"))
        km = {"ai_semi": "ai", "energy": "energy", "battery_auto": "battery", "bio": "bio", "defense_space_robot": "defense", "finance_policy": "finance", "industry_consumer": "industry"}
        ok_sets = all(set(t["code"] for t in c["themes"]) == set(cats[km[c["key"]]].split(",")) for c in sj["categories"])
        ok_pop = set(t["code"] for t in sj["popular"]["themes"]) == set(pop)
        check("조사 원본 themes_by_category.json 과 워커 매핑 코드 집합 100% 일치 (7분류·인기 20)", ok_sets and ok_pop)


def worker_api_checks(tag):
    st, j, hd = http_json(WORKER + "/health")
    check(f"[{tag}] 워커 /health v1.10.3 · site 4.12.41 · feats themes/kr·themes/kr/{{no}} (+기존 short/top·supply/top 유지)",
          st == 200 and j.get("v") == "1.10.3" and j.get("site") == "4.12.41"
          and all(f in (j.get("feats") or []) for f in ("themes/kr", "themes/kr/{no}", "short/top", "short/stock", "supply/top", "sectors/kr", "sectors/stocks")),
          f"{st} {j.get('v')} {j.get('site')} {[f for f in (j.get('feats') or []) if 'theme' in f]}")

    t1 = time.time()
    st, j, hd = http_json(WORKER + "/themes/kr?cb=" + str(int(time.time())))
    dt1 = time.time() - t1
    items = (j or {}).get("items") or []
    c = {}
    for x in items:
        c[x.get("cat")] = c.get(x.get("cat"), 0) + 1
    popn = sum(1 for x in items if x.get("pop"))
    check(f"[{tag}] /themes/kr ok · 200 via Cloudflare · src naver · total {EXPECT_TOTAL_THEMES} · items == total · 중복 0",
          st == 200 and j.get("ok") and j.get("src") == "naver" and j.get("total") == len(items) and len(items) >= EXPECT_TOTAL_THEMES and len(set(x["no"] for x in items)) == len(items),
          f"{st} total={j.get('total')} src={j.get('src')} phase={j.get('phase')} {round(dt1, 2)}s max-age={hd.get('cache-control')}")
    check(f"[{tag}] /themes/kr 항목 필드 · 카테고리 7분류(51/23/21/29/9/36/95) · 인기 20 · 주도주 2개",
          c == {"ai": 51, "energy": 23, "battery": 21, "bio": 29, "defense": 9, "finance": 36, "industry": 95} and popn == 20
          and all(k in items[0] for k in ("no", "name", "cat", "pop", "pct", "value", "up", "dn", "fl", "total", "leaders", "rank"))
          and all(len(x.get("leaders") or []) == 2 and all(k in x["leaders"][0] for k in ("code", "name", "pct")) for x in items[:30]),
          f"cats={c} pop={popn} top={items[0]['name']} {items[0]['pct']}%")
    pcts = [x["pct"] for x in items]
    check(f"[{tag}] /themes/kr 등락률 내림차순 정렬 · updatedAt 존재 · 1위 {items[0]['name']} {items[0]['pct']}%",
          all(pcts[i] >= pcts[i + 1] for i in range(len(pcts) - 1)) and bool(j.get("updatedAt")),
          f"{j.get('updatedAt')} 1위 {items[0]['name']} {items[0]['pct']}% / 2위 {items[1]['name']} {items[1]['pct']}%")
    t2 = time.time()
    st2, j2, hd2 = http_json(WORKER + "/themes/kr?cb=" + str(int(time.time())))
    dt2 = time.time() - t2
    check(f"[{tag}] /themes/kr 2회 호출 Edge Cache 적중 (첫 {round(dt1, 2)}s → {round(dt2, 2)}s) · cache-control max-age",
          st2 == 200 and j2.get("total") == j.get("total") and dt2 < 2.0 and "max-age" in (hd2.get("cache-control") or ""),
          f"{round(dt1, 2)}s → {round(dt2, 2)}s · {hd2.get('cache-control')}")

    # 상세 — 원자력발전소 해체(401)
    st, jd, hd = http_json(WORKER + "/themes/kr/401")
    stocks = (jd or {}).get("stocks") or []
    reasons = [s for s in stocks if (s.get("reason") or "").strip()]
    check(f"[{tag}] /themes/kr/401 ok · name 원자력발전소 해체 · 구성종목 {len(stocks)} == total · 편입 사유 매핑",
          st == 200 and jd.get("ok") and jd.get("name") == "원자력발전소 해체" and jd.get("total") == len(stocks) and len(stocks) >= 10
          and all(k in stocks[0] for k in ("code", "name", "ex", "price", "pct", "value", "cap", "reason")) and len(reasons) == len(stocks),
          f"{len(stocks)}종목 · 사유 {len(reasons)}개 · {stocks[0]['name']} {stocks[0]['price']} {stocks[0]['pct']}% · 사유 {stocks[0]['reason'][:40]}…")
    check(f"[{tag}] /themes/kr/401 테마 설명(desc)·상승/하락 수(up/dn)·기준시각(updatedAt) · 종목 reason 1~2줄 분량",
          len(jd.get("desc") or "") > 20 and jd.get("up", 0) + jd.get("dn", 0) > 0 and bool(jd.get("updatedAt")) and all(len(s["reason"]) >= 8 for s in stocks[:10]),
          f"desc {len(jd.get('desc') or '')}자 up {jd.get('up')} dn {jd.get('dn')} at {jd.get('updatedAt')}")
    # 100종목 초과 대형 테마 2페이지 루프
    st, j27, hd = http_json(WORKER + "/themes/kr/27")
    s27 = (j27 or {}).get("stocks") or []
    check(f"[{tag}] /themes/kr/27 대형 테마(147종목) page 2 루프 포함 전부 수신 · 편입 사유",
          st == 200 and j27.get("ok") and j27.get("total") >= 100 and len(s27) == j27.get("total") and len(set(x["code"] for x in s27)) == len(s27) and sum(1 for x in s27 if x.get("reason")) >= len(s27) * 0.95,
          f"total={j27.get('total')} stocks={len(s27)} 사유={sum(1 for x in s27 if x.get('reason'))}")
    # 없는 테마 404
    st, jx, hd = http_json(WORKER + "/themes/kr/999999")
    check(f"[{tag}] /themes/kr/999999 없는 테마 → 404 ok false", st == 404 and (jx or {}).get("ok") is False, f"{st}")
    # 상세 2회 적중
    t3 = time.time(); st3, jd3, hd3 = http_json(WORKER + "/themes/kr/401?cb=" + str(int(time.time()))); dt3 = time.time() - t3
    check(f"[{tag}] /themes/kr/401 2회 호출 Edge Cache 적중 ({round(dt3, 2)}s) · cache-control max-age",
          st3 == 200 and dt3 < 2.0 and "max-age" in (hd3.get("cache-control") or ""), f"{round(dt3, 2)}s {hd3.get('cache-control')}")
    return j


async def wait_for(pg, expr, tries=30, gap=500):
    for _ in range(tries):
        try:
            v = await pg.evaluate(expr)
        except Exception:
            v = None
        if v:
            return v
        await pg.wait_for_timeout(gap)
    return None


async def scroll_main_to(pg, sel, tries=8):
    for _ in range(tries):
        await pg.evaluate("""(sel) => { const m=document.querySelector('#main'), el=document.querySelector(sel); if (!m||!el) return null;
            const yy = el.getBoundingClientRect().top - m.getBoundingClientRect().top + m.scrollTop - 56; m.scrollTop = yy;
            return Math.round(el.getBoundingClientRect().top); }""", sel)
        await pg.wait_for_timeout(450)
        y2 = await pg.evaluate("(sel) => { const el=document.querySelector(sel); return el ? Math.round(el.getBoundingClientRect().top) : null; }", sel)
        if y2 is not None and 8 <= y2 <= 220:
            return y2


async def cap_wait(pg, tries=24):
    st = {}
    for _ in range(tries):
        st = await pg.evaluate("""() => { const m = document.getElementById('capModal'); const img = m ? m.querySelector('img') : null;
            return { open: !!(m && !m.hidden), src: img ? String(img.src || '').slice(0, 22) : '', tw: img ? img.naturalWidth : 0, th: img ? img.naturalHeight : 0 }; }""")
        if st.get("open") and st.get("src", "").startswith("data:image/png"):
            return st
        await pg.wait_for_timeout(250)
    return st


async def cap_close(pg):
    await pg.evaluate("() => { try { closeCapModal(); } catch (_) {} }")
    await pg.wait_for_timeout(200)


def attach_err(pg):
    errs, bad = [], []

    def on_resp(r):
        u = r.url
        if r.status >= 400 and ("marketlive.kr" in u or "chartlive-proxy.chartlive.workers.dev" in u or "127.0.0.1" in u):
            bad.append((r.status, u[:150]))

    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    pg.on("response", on_resp)
    return errs, bad


async def flow_browser(p, base, tag, live):
    b = await p.chromium.launch(headless=True, args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"] if live else [])
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad = attach_err(pg)
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "nav=extra&cb=" + str(int(time.time())), wait_until="load")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("setNav('home')")
    await pg.wait_for_timeout(2500)

    # ── 0) 기존 업종 78개 그대로 유지 ──
    await scroll_main_to(pg, ".w480-ss")
    ok_ind = await wait_for(pg, "document.querySelectorAll('.w480-ss-list .w480-ss-item').length >= 10", tries=30, gap=500)
    await pg.wait_for_timeout(400)
    ind = await pg.evaluate("""() => ({ rows: document.querySelectorAll('.w480-ss-list .w480-ss-item').length,
        mkt: document.querySelector('.w480-ss-mkt .on')?.dataset.m || '', sort: document.querySelector('.w480-ss-sort .on')?.dataset.s || '',
        more: document.querySelector('.w480-ss-more')?.textContent || '', modes: [...document.querySelectorAll('.w480-ss-mode [data-v]')].map(x => x.innerText.trim()),
        indHidden: document.querySelector('.w480-ss-ind')?.hidden, thHidden: document.querySelector('.w480-ss-th')?.hidden,
        w: Math.round(document.querySelector('.w480-ss').getBoundingClientRect().width), ov: document.documentElement.scrollWidth - document.documentElement.clientWidth })""")
    check(f"[{tag}] 기존 업종 78개 그대로 유지 — 10행 · 국장·등락률순 · 더보기 '전체 78개 업종 보기 →' · 업종|테마 탭",
          bool(ok_ind) and ind["rows"] == 10 and ind["mkt"] == "kr" and ind["sort"] == "changeRate" and "78" in ind["more"] and ind["indHidden"] is False and ind["thHidden"] is True and ind["ov"] <= 0,
          ind)

    # ── 1) 🔥 테마 탭 → 카테고리 칩 + 인기 20 목록 ──
    await pg.click('.w480-ss-mode [data-v="theme"]')
    ok_th = await wait_for(pg, "document.querySelectorAll('.w480-ss-th .w480-th-list .w480-th-item').length >= 20", tries=30, gap=500)
    await pg.wait_for_timeout(600)
    th = await pg.evaluate("""() => { const rows = [...document.querySelectorAll('.w480-ss-th .w480-th-item')];
        const first = rows[0];
        return { n: rows.length, chips: [...document.querySelectorAll('.w480-ss-th .w480-th-chip')].map(x => x.textContent.trim()),
          on: document.querySelector('.w480-ss-th .w480-th-chip.on')?.textContent.trim() || '',
          names: rows.slice(0, 3).map(x => x.getAttribute('data-thn')),
          firstTxt: first ? first.innerText.replace(/\\n/g, ' | ') : '', leads: first ? first.querySelectorAll('.w480-th-lead').length : 0,
          leadCodes: first ? [...first.querySelectorAll('.w480-th-lead')].map(x => x.dataset.code) : [],
          note: document.querySelector('.w480-ss-th .w480-th-note')?.textContent || '',
          more: document.querySelector('.w480-th-more')?.textContent || '',
          mbtn: document.querySelector('.w480-ss-mode [data-v="theme"]')?.textContent || '',
          cardW: Math.round(document.querySelector('.w480-ss').getBoundingClientRect().width),
          ov: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          pcts: [...document.querySelectorAll('.w480-ss-th .w480-th-item .w480-th-px b')].map(x => parseFloat(x.textContent.replace(/[+%,]/g, ''))) }; }""")
    want_chips = ["⭐ 인기 20", "AI·반도체", "에너지·원전", "2차전지·자동차", "바이오·헬스", "방산·우주·로봇", "금융·정책", "산업·소재", "전체 264"]
    check(f"[{tag}] 🔥 테마 (264) 탭 진입 · 카테고리 칩 9개(가로 스크롤) · 기본 ⭐ 인기 20",
          bool(ok_th) and th["chips"] == want_chips and th["on"] == "⭐ 인기 20" and "테마 (264)" in th["mbtn"],
          th["chips"])
    check(f"[{tag}] 인기 20 테마 목록 — 20행 · 테마명·등락률·상승/하락 수·주도주 2개 · 등락률 내림차순 · 넘침 0",
          th["n"] == 20 and th["leads"] == 2 and "상승" in th["firstTxt"] and "하락" in th["firstTxt"] and "%" in th["firstTxt"] and "주도주" in th["firstTxt"]
          and all(th["pcts"][i] >= th["pcts"][i + 1] for i in range(len(th["pcts"]) - 1)) and th["ov"] <= 0 and abs(th["cardW"] - 366) <= 2,
          f"n={th['n']} 1위 {th['firstTxt'][:110]}")
    check(f"[{tag}] 테마 기준 시각·출처 각주 + '전체 264개 테마 보기 →'",
          "네이버 금융" in th["note"] and "기준" in th["note"] and "264" in th["more"], f"{th['note']} / {th['more']}")
    await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-themes-top.png"))
    # v4.12.41 · 🔥 테마 목록 📷 캡처 (테마 모드에서도 캡처 버튼 유지)
    await pg.click("#ssCapBtn")
    tc0 = await cap_wait(pg)
    check(f"[{tag}] 🔥 테마 목록 📷 캡처 — 캡처 모달 + PNG (테마 모드에서도 버튼 유지)", tc0["open"] and tc0["tw"] >= 1000, tc0)
    await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-cap-theme-list.png"))
    await cap_close(pg)
    # 카테고리 칩 + 인기 20 테마 20행이 한 장에 — 390×2000 세로 캡처 (themes-list)
    await pg.set_viewport_size({"width": 390, "height": 2000})
    await pg.wait_for_timeout(500)
    await scroll_main_to(pg, ".w480-ss")
    await pg.wait_for_timeout(500)
    await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-themes-list.png"))
    NOTES.append(f"themes-list tall viewport 390x2000 · rows={th['n']}")
    await pg.set_viewport_size({"width": 390, "height": 844})
    await pg.wait_for_timeout(400)
    await scroll_main_to(pg, ".w480-ss")
    # 카테고리 칩: 에너지·원전
    await pg.click('.w480-ss-th .w480-th-chip[data-tc="energy"]')
    await pg.wait_for_timeout(400)
    en = await pg.evaluate("""() => ({ on: document.querySelector('.w480-ss-th .w480-th-chip.on')?.textContent.trim(),
        n: document.querySelectorAll('.w480-ss-th .w480-th-item').length,
        names: [...document.querySelectorAll('.w480-ss-th .w480-th-nm b')].map(x => x.textContent) })""")
    check(f"[{tag}] 카테고리 칩 '에너지·원전' → 23개 중 상위 20행 · 원자력발전 포함 · HBM 미포함",
          en["on"] == "에너지·원전" and en["n"] == 20 and "원자력발전" in en["names"] and "HBM(고대역폭메모리)" not in en["names"], en["names"][:6])
    # 거래대금순
    await pg.click('.w480-ss-th .w480-th-sort [data-ts="value"]')
    await pg.wait_for_timeout(400)
    vs = await pg.evaluate("""() => { const p = (s) => { const t = s.replace(/,/g, ''); if (t.endsWith('조')) return parseFloat(t) * 1e12; if (t.endsWith('억')) return parseFloat(t) * 1e8; return parseFloat(t) || 0; };
        return { sort: document.querySelector('.w480-ss-th .w480-th-sort .on')?.dataset.ts, vals: [...document.querySelectorAll('.w480-ss-th .w480-th-item .w480-th-px i')].map(x => p(x.textContent)),
          first: document.querySelector('.w480-ss-th .w480-th-item .w480-th-nm b')?.textContent }; }""")
    check(f"[{tag}] 정렬 토글 '거래대금순' — 거래대금 내림차순 · 1위 {vs['first']}",
          vs["sort"] == "value" and len(vs["vals"]) == 20 and all(vs["vals"][i] >= vs["vals"][i + 1] for i in range(len(vs["vals"]) - 1)), vs["vals"][:5])
    await pg.click('.w480-ss-th .w480-th-sort [data-ts="pct"]')
    await pg.wait_for_timeout(300)
    # 전체 264
    await pg.click('.w480-ss-th .w480-th-chip[data-tc="all"]')
    await pg.wait_for_timeout(400)
    al = await pg.evaluate("() => ({ on: document.querySelector('.w480-ss-th .w480-th-chip.on')?.textContent.trim(), n: document.querySelectorAll('.w480-ss-th .w480-th-item').length })")
    check(f"[{tag}] 카테고리 칩 '전체 264' → 264개 중 상위 20행", al["on"] == "전체 264" and al["n"] == 20, al)

    # ── 2) 실시간 검색 — 원전 / 초성 / 유리기판 / HBM ──
    await pg.click('.w480-ss-th .w480-th-chip[data-tc="popular"]')
    await pg.wait_for_timeout(250)
    await pg.fill(".w480-ss-th .w480-th-search input", "원전")
    await pg.wait_for_timeout(500)
    s1 = await pg.evaluate("""() => ({ names: [...document.querySelectorAll('.w480-ss-th .w480-th-nm b')].map(x => x.textContent),
        note: document.querySelector('.w480-ss-th .w480-th-note')?.textContent || '', chipsOn: document.querySelectorAll('.w480-ss-th .w480-th-chip.on').length,
        val: document.querySelector('.w480-ss-th .w480-th-search input')?.value || '', ov: document.documentElement.scrollWidth - document.documentElement.clientWidth })""")
    check(f"[{tag}] 검색 '원전' → 3개(원자력발전소 해체·핵융합에너지·원자력발전) · '원전 검색 결과 3개' · 칩 비활성",
          len(s1["names"]) == 3 and "원자력발전" in s1["names"] and "원자력발전소 해체" in s1["names"] and "핵융합에너지" in s1["names"] and "검색 결과 3개" in s1["note"] and s1["chipsOn"] == 0 and s1["ov"] <= 0,
          f"{s1['names']} / {s1['note']}")
    await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-theme-search.png"))
    for q, must, label in (("ㅇㅈㄹ", "원자력발전", "초성 'ㅇㅈㄹ'"), ("유리기판", "유리 기판", "공백 무시 '유리기판'"), ("HBM", "HBM(고대역폭메모리)", "'HBM'")):
        await pg.fill(".w480-ss-th .w480-th-search input", q)
        await pg.wait_for_timeout(420)
        names = await pg.evaluate("[...document.querySelectorAll('.w480-ss-th .w480-th-nm b')].map(x => x.textContent)")
        check(f"[{tag}] 검색 {label} → '{must}' 포함 ({len(names)}건)", must in names and 1 <= len(names) <= 8, names[:5])

    # ── 3) 테마 행 클릭 → 관련주 전체 모달 (편입 사유) ──
    await pg.fill(".w480-ss-th .w480-th-search input", "원전")
    await pg.wait_for_timeout(450)
    row_pct = await pg.evaluate("() => document.querySelector('.w480-ss-th .w480-th-item .w480-th-px b')?.textContent || ''")
    row_name = await pg.evaluate("() => document.querySelector('.w480-ss-th .w480-th-item .w480-th-nm b')?.textContent || ''")
    await pg.click(".w480-ss-th .w480-th-row")
    ok_m = await wait_for(pg, "document.querySelectorAll('.w480-thx-list .w480-thx-row').length >= 10", tries=30, gap=500)
    await pg.wait_for_timeout(700)
    md = await pg.evaluate("""() => { const rows = [...document.querySelectorAll('.w480-thx-list .w480-thx-row')];
        return { title: document.querySelector('.w480-modal-hd b')?.textContent || '', head: document.querySelector('.w480-thx-name')?.innerText.replace(/\\n/g, ' ') || '',
          pct: document.querySelector('.w480-thx-pct')?.textContent || '', desc: document.querySelector('.w480-thx-desc')?.textContent || '',
          meta: document.querySelector('.w480-thx-meta')?.textContent || '', n: rows.length, rs: document.querySelectorAll('.w480-thx-rs').length,
          first: rows[0] ? rows[0].innerText.replace(/\\n/g, ' | ') : '', firstRs: rows[0]?.querySelector('.w480-thx-rs')?.textContent || '',
          sorts: [...document.querySelectorAll('.w480-thx-sort [data-tx]')].map(x => x.textContent.trim()),
          pxOk: rows.every(r => /원$/.test(r.querySelector('.w480-thx-px b')?.textContent.trim() || '')), pctOk: rows.every(r => /%$/.test(r.querySelector('.w480-thx-px i')?.textContent.trim() || '')),
          valOk: rows.every(r => /(억|조|만)$/.test(r.querySelector('.w480-thx-px em')?.textContent.trim() || '')),
          dw: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          lw: (document.querySelector('.w480-thx-list')?.scrollWidth || 0) - (document.querySelector('.w480-thx-list')?.clientWidth || 0),
          pcts: rows.map(r => parseFloat(r.querySelector('.w480-thx-px i').textContent.replace(/[+%,]/g, ''))) }; }""")
    check(f"[{tag}] 테마 행 클릭({row_name}) → '{row_name} 관련주 전체' 모달 · 목록 등락률({row_pct})과 헤더 등락률 일치",
          bool(ok_m) and md["title"] == f"{row_name} 관련주 전체" and md["pct"].strip() == row_pct.strip() and md["head"].startswith(row_name),
          f"{md['title']} · {md['head']}")
    check(f"[{tag}] 모달 구성 — 테마 설명 2줄 · 정렬 토글(등락률순|거래대금순) · 메타(N종목·상승·하락)",
          len(md["desc"]) > 20 and md["sorts"] == ["등락률순", "거래대금순"] and "종목" in md["meta"] and "상승" in md["meta"] and "하락" in md["meta"], f"{md['meta']} · {md['desc'][:50]}…")
    check(f"[{tag}] 구성 종목 전부 + 편입 사유 1~2줄 — {md['n']}행 · 사유 {md['rs']}개 · 현재가·등락률·거래대금 전 행 표시 · 가로 넘침 0",
          md["n"] >= 10 and md["rs"] == md["n"] and md["pxOk"] and md["pctOk"] and md["valOk"] and len(md["firstRs"]) >= 8 and md["dw"] <= 0 and md["lw"] <= 0,
          md["first"][:160])
    check(f"[{tag}] 모달 기본 등락률 내림차순", all(md["pcts"][i] >= md["pcts"][i + 1] for i in range(len(md["pcts"]) - 1)), md["pcts"][:6])
    await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-theme-stocks.png"))
    # v4.12.41 · 모달 헤더 📷 캡처 · ⛶ 전체화면 버튼(모바일 숨김) + 캡처
    thtools = await pg.evaluate("""() => { const w = document.querySelector('.w480-modal-wrap'); const cap = w.querySelector('.w480-thx-cap'); const fs = w.querySelector('.w480-fsbtn');
        return { cap: !!cap, fs: !!fs, fsDisp: fs ? getComputedStyle(fs).display : '', capDisp: cap ? getComputedStyle(cap).display : '' }; }""")
    check(f"[{tag}] 테마 관련주 모달 헤더 — 📷 캡처 버튼 · ⛶ 전체화면 버튼(모바일 390px 숨김)", thtools["cap"] and thtools["fs"] and thtools["fsDisp"] == "none" and thtools["capDisp"] != "none", thtools)
    await pg.click(".w480-thx-cap")
    tc1 = await cap_wait(pg)
    check(f"[{tag}] 🔥 테마 관련주 모달 📷 캡처 — 캡처 모달 + PNG (편입 사유 카드)", tc1["open"] and tc1["tw"] >= 1000, tc1)
    await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-cap-theme-stocks.png"))
    await cap_close(pg)
    # 거래대금순 토글
    await pg.click('.w480-thx-sort [data-tx="value"]')
    await pg.wait_for_timeout(500)
    mv = await pg.evaluate("""() => { const p = (s) => { const t = s.replace(/,/g, ''); if (t.endsWith('조')) return parseFloat(t) * 1e12; if (t.endsWith('억')) return parseFloat(t) * 1e8; return parseFloat(t) || 0; };
        return { on: document.querySelector('.w480-thx-sort .on')?.dataset.tx, vals: [...document.querySelectorAll('.w480-thx-px em')].map(x => p(x.textContent)),
          first: document.querySelector('.w480-thx-row .w480-thx-ttl b')?.textContent }; }""")
    check(f"[{tag}] 모달 '거래대금순' 정렬 — 거래대금 내림차순 · 1위 {mv['first']}",
          mv["on"] == "value" and all(mv["vals"][i] >= mv["vals"][i + 1] for i in range(len(mv["vals"]) - 1)), mv["vals"][:5])
    # 행 클릭 → 상세 차트 시트
    first_stock = await pg.evaluate("() => document.querySelector('.w480-thx-row .w480-thx-ttl b')?.textContent || ''")
    await pg.click(".w480-thx-row")
    ok_sheet = await wait_for(pg, "!document.querySelector('#sheet').hidden", tries=30, gap=500)
    await pg.wait_for_timeout(900)
    sheet_txt = await pg.evaluate("() => (document.querySelector('#sheet')?.innerText || '').replace(/\\n/g, ' ')")
    check(f"[{tag}] 관련주 행 클릭 → 종목 상세 차트 시트 열림 ({first_stock})", bool(ok_sheet) and bool(first_stock) and first_stock in sheet_txt, f"{first_stock} / {sheet_txt[:80]}")
    await pg.evaluate("document.querySelector('#sheetClose')?.click()")
    await pg.wait_for_timeout(400)

    # ── 4) 더보기 → 테마 전체 모달 (인기 20 전부 · 전체 264 · 카테고리 · 검색) ──
    await scroll_main_to(pg, ".w480-ss")
    await pg.fill(".w480-ss-th .w480-th-search input", "")
    await pg.wait_for_timeout(350)
    await pg.click('.w480-ss-th .w480-th-more')
    ok_all = await wait_for(pg, "document.querySelectorAll('.w480-th100-list .w480-th-item').length >= 20", tries=30, gap=500)
    await pg.wait_for_timeout(500)
    am = await pg.evaluate("""() => ({ title: document.querySelector('.w480-modal-hd b')?.textContent || '', n: document.querySelectorAll('.w480-th100-list .w480-th-item').length,
        chips: [...document.querySelectorAll('.w480-th100-cats .w480-th-chip')].map(x => x.textContent.trim()), on: document.querySelector('.w480-th100-cats .w480-th-chip.on')?.textContent.trim(),
        meta: document.querySelector('.w480-th100-meta')?.textContent || '', q: document.querySelector('.w480-th100-q input')?.value || '' })""")
    check(f"[{tag}] '전체 264개 테마 보기 →' → 테마 전체 모달 · ⭐ 인기 20 전부(20행) · 칩 9개 · 검색어 비움",
          bool(ok_all) and am["n"] == 20 and am["chips"] == want_chips and am["on"] == "⭐ 인기 20" and "20" in am["meta"] and am["q"] == "", f"{am['title']} / {am['meta']}")
    await pg.click('.w480-th100-cats .w480-th-chip[data-tc="all"]')
    await pg.wait_for_timeout(600)
    a264 = await pg.evaluate("() => ({ n: document.querySelectorAll('.w480-th100-list .w480-th-item').length, meta: document.querySelector('.w480-th100-meta')?.textContent || '', on: document.querySelector('.w480-th100-cats .w480-th-chip.on')?.textContent.trim() })")
    check(f"[{tag}] 테마 전체 모달 '전체 264' → 264행 전부 표시", a264["n"] == 264 and a264["on"] == "전체 264" and "264" in a264["meta"], a264)
    await pg.click('.w480-th100-cats .w480-th-chip[data-tc="ai"]')
    await pg.wait_for_timeout(450)
    aai = await pg.evaluate("() => ({ n: document.querySelectorAll('.w480-th100-list .w480-th-item').length, meta: document.querySelector('.w480-th100-meta')?.textContent || '' })")
    check(f"[{tag}] 테마 전체 모달 'AI·반도체' → 51행", aai["n"] == 51 and "51" in aai["meta"], aai)
    await pg.fill('.w480-th100-q input', '로봇')
    await pg.wait_for_timeout(500)
    ar = await pg.evaluate("""() => ({ names: [...document.querySelectorAll('.w480-th100-list .w480-th-item .w480-th-nm b')].map(x => x.textContent),
        meta: document.querySelector('.w480-th100-meta')?.textContent || '', on: document.querySelectorAll('.w480-th100-cats .w480-th-chip.on').length,
        ov: document.documentElement.scrollWidth - document.documentElement.clientWidth })""")
    check(f"[{tag}] 테마 전체 모달 검색 '로봇' → 3개(로봇·피지컬 AI·지능형로봇) · 넘침 0",
          len(ar["names"]) == 3 and all("로봇" in n or "AI" in n for n in ar["names"]) and "검색 결과 3개" in ar["meta"] and ar["on"] == 0 and ar["ov"] <= 0, ar["names"])
    # 모달 안에서 테마 클릭 → 관련주 모달로 이어짐
    await pg.click('.w480-th100-list .w480-th-row')
    ok_m2 = await wait_for(pg, "document.querySelectorAll('.w480-thx-list .w480-thx-row').length >= 3", tries=30, gap=500)
    await pg.wait_for_timeout(500)
    m2 = await pg.evaluate("() => ({ title: document.querySelector('.w480-modal-hd b')?.textContent || '', n: document.querySelectorAll('.w480-thx-row').length })")
    check(f"[{tag}] 테마 전체 모달 행 클릭 → '{m2['title']}' 관련주 모달 전환 ({m2['n']}종목)", bool(ok_m2) and "로봇" in m2["title"] and m2["n"] >= 3, m2)
    await pg.evaluate("document.querySelector('.w480-modal-x')?.click()")
    await pg.wait_for_timeout(350)

    # ── 5) 업종 탭 복귀 — 업종 78개 유지 + 섹터 관련주 모달 회귀 ──
    await scroll_main_to(pg, ".w480-ss")
    await pg.click('.w480-ss-mode [data-v="ind"]')
    await pg.wait_for_timeout(600)
    back = await pg.evaluate("""() => ({ rows: document.querySelectorAll('.w480-ss-list .w480-ss-item').length, indHidden: document.querySelector('.w480-ss-ind')?.hidden,
        thHidden: document.querySelector('.w480-ss-th')?.hidden, capHidden: document.querySelector('#ssCapBtn')?.hidden, on: document.querySelector('.w480-ss-mode .on')?.dataset.v })""")
    check(f"[{tag}] 업종 탭 복귀 — 업종 10행 · 테마 숨김 · 캡처 버튼 유지", back["rows"] == 10 and back["indHidden"] is False and back["thHidden"] is True and back["capHidden"] is False and back["on"] == "ind", back)
    await pg.click(".w480-ss-list .w480-ss-row")
    ok_sec = await wait_for(pg, "document.querySelectorAll('.w480-ssx-list .w480-ssx-row').length >= 3", tries=30, gap=500)
    await pg.wait_for_timeout(500)
    secm = await pg.evaluate("() => ({ title: document.querySelector('.w480-modal-hd b')?.textContent || '', n: document.querySelectorAll('.w480-ssx-row').length })")
    check(f"[{tag}] 회귀: 섹터 행 클릭 → 기존 '섹터 관련주 전체' 모달 정상 ({secm['n']}종목)", bool(ok_sec) and "관련주 전체" in secm["title"] and secm["n"] >= 3, secm)
    sct = await pg.evaluate("() => { const w = document.querySelector('.w480-modal-wrap'); return { cap: !!w.querySelector('.w480-ssx-cap'), fs: !!w.querySelector('.w480-fsbtn') }; }")
    await pg.click(".w480-ssx-cap")
    tc2 = await cap_wait(pg)
    check(f"[{tag}] 🏭 섹터 관련주 모달 — 📷 캡처 · ⛶ 전체화면 버튼 + 캡처 모달 + PNG", sct["cap"] and sct["fs"] and tc2["open"] and tc2["tw"] >= 1000, tc2)
    await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-cap-sector-stocks.png"))
    await cap_close(pg)
    await pg.evaluate("document.querySelector('.w480-modal-x')?.click()")
    await pg.wait_for_timeout(350)

    # ── 6) v4.12.40 회귀 + 📷 캡처 · 게이지 절대 스케일 · 정렬 3종 ──
    ok_sh = await wait_for(pg, "document.querySelectorAll('#hShort .hrow').length >= 5", tries=30, gap=500)
    shn = await pg.evaluate("() => document.querySelectorAll('#hShort .hrow').length")
    shdate = await pg.evaluate("() => document.querySelector('#hShortDate')?.textContent || ''")
    check(f"[{tag}] 회귀(v4.12.40): 홈 📉 공매도 상위 TOP 5 — 5행 · 정렬 라벨 대금순", bool(ok_sh) and shn == 5 and "대금순" in shdate, f"{shn}행 · {shdate}")
    await pg.click('#hShortSec [data-minicap="short"]')
    tc3 = await cap_wait(pg)
    check(f"[{tag}] 📷 홈 공매도 TOP 5 캡처 (신규) — 캡처 모달 + PNG", tc3["open"] and tc3["tw"] >= 1000, tc3)
    await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-cap-short-home.png"))
    await cap_close(pg)
    await pg.evaluate("selectTab('short')")
    ok_s30 = await wait_for(pg, "document.querySelectorAll('#shList .shrow').length >= 10", tries=30, gap=500)
    await pg.wait_for_timeout(400)
    n30 = await pg.evaluate("() => document.querySelectorAll('#shList .shrow').length")
    gs = await pg.evaluate("""() => { const rows = [...document.querySelectorAll('#shList .shrow')].slice(0, 30);
        const pcts = rows.map((r) => parseFloat(r.querySelector('.sh-pct').textContent));
        const ws = rows.map((r) => parseFloat(r.querySelector('.sh-bar i').style.width));
        const colorOk = rows.every((r, i) => { const v = pcts[i]; const want = v >= 20 ? 'lv-hi' : v >= 10 ? 'lv-mid' : 'lv-lo';
          return (r.querySelector('.sh-bar i').className || '').includes(want) && (r.querySelector('.sh-pct').className || '').includes(want); });
        const sorts = [...document.querySelectorAll('#shSec [data-shsort]')].map((b) => b.getAttribute('data-shsort') + ':' + (b.classList.contains('on') ? '1' : '0') + ':' + b.innerText.trim());
        const leg = (document.querySelector('#shSec .sh-legend') || {}).innerText || '';
        return { n: rows.length, maxPct: Math.max(...pcts), maxW: Math.max(...ws), absOk: rows.every((r, i) => Math.abs(ws[i] - Math.min(100, Math.max(0, pcts[i]))) < 0.11), colorOk, sorts, leg }; }""")
    check(f"[{tag}] 📉 공매도 상위 30 게이지 절대 스케일(0~100%) — 막대 폭 == 비중% 그대로 · 최대 {gs['maxPct']}% → {gs['maxW']}%",
          bool(ok_s30) and n30 == 30 and gs["absOk"] and gs["maxW"] == gs["maxPct"] and gs["maxPct"] < 100, f"{gs['maxPct']} → {gs['maxW']}")
    check(f"[{tag}] 게이지 3단 색(<10% 파랑·10~20% 골드·20%↑ 빨강) + 범례 '총 거래량 대비 공매도 비중'", gs["colorOk"] and "총 거래량 대비 공매도 비중" in gs["leg"], gs["leg"][:90])
    check(f"[{tag}] 정렬 3종 대금순(기본)|비중순|거래량순", gs["sorts"] == ["amt:1:대금순", "ratio:0:비중순", "vol:0:거래량순"], gs["sorts"])
    await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-short-tab.png"))
    await pg.click('#shSec [data-trcap="shortTab"]')
    tc4 = await cap_wait(pg)
    check(f"[{tag}] 📷 시장 공매도 상위 30 캡처 — 캡처 모달 + PNG", tc4["open"] and tc4["tw"] >= 1000, tc4)
    await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-cap-short-tab.png"))
    await cap_close(pg)
    await pg.click('#shSec [data-shsort="ratio"]')
    await pg.wait_for_timeout(400)
    gr = await pg.evaluate("""() => { const rows = [...document.querySelectorAll('#shList .shrow')]; const p2 = rows.map((r) => parseFloat(r.querySelector('.sh-pct').textContent));
        return { sorted: p2.every((v, i) => i === 0 || p2[i - 1] >= v - 1e-9), on: document.querySelector('#shSec [data-shsort].on')?.dataset.shsort }; }""")
    check(f"[{tag}] 비중순 전환 — 내림차순 정렬", gr["sorted"] and gr["on"] == "ratio", gr)
    await pg.click('#shSec [data-shsort="amt"]')
    await pg.wait_for_timeout(300)
    # 종목 상세 📉 공매도 현황 📷 캡처
    await pg.click("#shList .shrow")
    ok_dsh = await wait_for(pg, "!!document.querySelector('#dShortSec [data-trcap=\"stockShort\"]')", tries=30, gap=500)
    await pg.wait_for_timeout(500)
    await pg.click('#dShortSec [data-trcap="stockShort"]')
    tc5 = await cap_wait(pg)
    check(f"[{tag}] 📷 종목 상세 공매도 현황 캡처 — 캡처 모달 + PNG", bool(ok_dsh) and tc5["open"] and tc5["tw"] >= 1000, tc5)
    await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-cap-stock-short.png"))
    await cap_close(pg)
    await pg.evaluate("() => { try { closeSheet(); } catch (_) {} }")
    await pg.wait_for_timeout(350)
    await pg.evaluate("selectTab('flow')")
    ok_fl = await wait_for(pg, "document.querySelectorAll('#flList .shrow').length >= 10", tries=30, gap=500)
    nf = await pg.evaluate("() => document.querySelectorAll('#flList .shrow').length")
    check(f"[{tag}] 회귀(v4.12.40): 수급주체별 상위({nf}행) 정상", bool(ok_fl) and nf >= 10, f"{nf}행")
    await pg.click('#flSec [data-trcap="flowTab"]')
    tc6 = await cap_wait(pg)
    check(f"[{tag}] 📷 수급주체별 상위 캡처 — 캡처 모달 + PNG", tc6["open"] and tc6["tw"] >= 1000, tc6)
    await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-cap-flow-tab.png"))
    await cap_close(pg)
    await pg.evaluate("setNav('home')")
    await pg.wait_for_timeout(600)

    # ── 🎅 크리스마스 산타룩 로또 MC (루나) ──
    try:
        await pg.evaluate("() => { try { window.openLottoGame(); } catch (_) {} }")
        ok_lot = await wait_for(pg, "!!(window.MLLottoGame && MLLottoGame.isOpen() && document.querySelector('#mllLunaVid') && (document.querySelector('#mllLunaVid').currentSrc || '').indexOf('luna-lotto-cutout.mp4') >= 0)", tries=30, gap=500)
        await pg.wait_for_timeout(3200)
        lot = await pg.evaluate("""() => { const v = document.querySelector('#mllLunaVid');
            return { open: !!(window.MLLottoGame && MLLottoGame.isOpen()), src: v ? (v.currentSrc || v.src || '') : '', ready: v ? v.readyState : -1,
              host: document.querySelector('#mllLuna')?.getAttribute('data-host') || '', cv: !!document.querySelector('#mllCanvas'),
              ov: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
        check(f"[{tag}] 🎅 로또 모달 산타룩 루나 — 영상 URL ?v=4.12.41 · video readyState {lot['ready']} · 캔버스 합성 · 넘침 0",
              bool(ok_lot) and lot["open"] and "luna-lotto-cutout.mp4?v=4.12.41" in lot["src"] and lot["ready"] >= 1 and lot["host"] == "luna" and lot["cv"] and lot["ov"] <= 0, lot)
        await pg.screenshot(path=os.path.join(OUT, f"v41241-{tag}-lotto-santa.png"))
    except Exception as e:
        check(f"[{tag}] 🎅 로또 모달 산타룩 루나", False, str(e)[:200])
    await pg.evaluate("() => { try { MLLottoGame.close(); } catch (_) {} }")
    await pg.wait_for_timeout(300)

    check(f"[{tag}] 모바일 JS 페이지 예외 0", len(errs) == 0, errs[:4])
    check(f"[{tag}] 모바일 자사/워커 4xx·5xx 0", len(bad) == 0, bad[:6])
    await ctx.close()

    # ── 7) PC 1280×800 ──
    ctx2 = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", user_agent=UA_PC)
    pg2 = await ctx2.new_page()
    errs2, bad2 = attach_err(pg2)
    await pg2.goto(base + sep + "nav=extra&cb=" + str(int(time.time())), wait_until="load")
    await pg2.wait_for_timeout(1500)
    await pg2.evaluate("setNav('home')")
    await pg2.wait_for_timeout(3000)

    # ── v4.12.41 · PC 상단 탭 이름 통일 — '모의투자 · 개미놀이터' ──
    nav = await pg2.evaluate("""() => { const ex=document.querySelector('#pcNav [data-nav="extra"]'); const l1=ex?.querySelector('.pcnav-l1'), l2=ex?.querySelector('.pcnav-l2');
        const bs=[...document.querySelectorAll('#pcNav button')].map(b=>{const q=b.getBoundingClientRect(); return Math.round(q.top)+':'+Math.round(q.height);});
        const r=ex.getBoundingClientRect();
        return { txt: ex.innerText.replace(/\\n/g,'/'), l1d: getComputedStyle(l1).display, l1h: Math.round(l1.getBoundingClientRect().height), l2d: getComputedStyle(l2).display,
          btnH: Math.round(r.height), btnW: Math.round(r.width), bh: [...new Set(bs)], hdr: Math.round(document.querySelector('.hdr-row').getBoundingClientRect().height),
          ov: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
    check(f"[{tag}] PC 1280×800 상단 탭 이름 통일 — '모의투자 · 개미놀이터' 1줄 · 버튼 38px·상단 정렬 일치 · 머리글 58px · 넘침 0",
          nav["txt"].strip() == "모의투자 · 개미놀이터" and nav["l1d"] != "none" and nav["l1h"] <= 22 and nav["l2d"] == "none"
          and len(nav["bh"]) == 1 and nav["btnH"] == 38 and nav["hdr"] == 58 and nav["ov"] <= 0, nav)
    await pg2.screenshot(path=os.path.join(OUT, f"v41241-{tag}-pc-nav.png"))
    await pg2.set_viewport_size({"width": 1024, "height": 768})
    await pg2.wait_for_timeout(600)
    nav2 = await pg2.evaluate("""() => { const ex=document.querySelector('#pcNav [data-nav="extra"]'); const l1=ex?.querySelector('.pcnav-l1'), l2=ex?.querySelector('.pcnav-l2');
        const bs=[...document.querySelectorAll('#pcNav button')].map(b=>Math.round(b.getBoundingClientRect().top)+':'+Math.round(b.getBoundingClientRect().height));
        const r=ex.getBoundingClientRect(); const b2=l2?l2.querySelector('b').getBoundingClientRect():null; const e2=l2?l2.querySelector('em').getBoundingClientRect():null;
        const mid=(q)=>Math.round((q.left+q.right)/2), cx=Math.round((r.left+r.right)/2);
        return { l1d: getComputedStyle(l1).display, l2d: getComputedStyle(l2).display, l2h: l2?Math.round(l2.getBoundingClientRect().height):0,
          btnH: Math.round(r.height), bh: [...new Set(bs)], hdr: Math.round(document.querySelector('.hdr-row').getBoundingClientRect().height),
          centered: !!(b2 && e2 && Math.abs(mid(b2)-mid(e2)) <= 2 && mid(b2) > r.left && mid(b2) < r.right), ov: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
    check(f"[{tag}] PC 1024px(좁은 PC) 상단 탭 — 2줄 중앙 정렬('모의투자'/'개미놀이터') · 버튼 38px·상단 일치 · 넘침 0",
          nav2["l1d"] == "none" and nav2["l2d"] == "flex" and nav2["btnH"] == 38 and len(nav2["bh"]) == 1 and nav2["hdr"] == 58 and nav2["centered"] and nav2["ov"] <= 0, nav2)
    await pg2.set_viewport_size({"width": 1280, "height": 800})
    await pg2.wait_for_timeout(500)

    await pg2.evaluate("() => { const m=document.querySelector('#main'), el=document.querySelector('.w480-ss'); if (m && el) m.scrollTop = el.getBoundingClientRect().top - m.getBoundingClientRect().top + m.scrollTop - 56; }")
    await pg2.wait_for_timeout(500)
    pc_ind = await pg2.evaluate("() => document.querySelectorAll('.w480-ss-list .w480-ss-item').length")
    await pg2.click('.w480-ss-mode [data-v="theme"]')
    ok_pc = await wait_for(pg2, "document.querySelectorAll('.w480-ss-th .w480-th-item').length >= 20", tries=30, gap=500)
    await pg2.wait_for_timeout(500)
    pc = await pg2.evaluate("""() => ({ n: document.querySelectorAll('.w480-ss-th .w480-th-item').length,
        w: Math.round(document.querySelector('.w480-ss').getBoundingClientRect().width), ov: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        chips: document.querySelectorAll('.w480-ss-th .w480-th-chip').length })""")
    check(f"[{tag}] PC 홈 — 업종 10행 유지 · 테마 탭 20행 · 카드 폭 {pc['w']}px(>=600) · 가로 넘침 0",
          pc_ind == 10 and bool(ok_pc) and pc["n"] == 20 and pc["w"] >= 600 and pc["ov"] <= 0 and pc["chips"] == 9, f"ind={pc_ind} {pc}")
    await pg2.screenshot(path=os.path.join(OUT, f"v41241-{tag}-pc-themes.png"))
    await pg2.click(".w480-ss-th .w480-th-row")
    ok_pcm = await wait_for(pg2, "document.querySelectorAll('.w480-thx-row').length >= 5", tries=30, gap=500)
    await pg2.wait_for_timeout(500)
    pcm = await pg2.evaluate("""() => ({ title: document.querySelector('.w480-modal-hd b')?.textContent || '', n: document.querySelectorAll('.w480-thx-row').length,
        rs: document.querySelectorAll('.w480-thx-rs').length, w: Math.round(document.querySelector('.w480-modal')?.getBoundingClientRect().width || 0) })""")
    check(f"[{tag}] PC 테마 상세 모달 — {pcm['n']}종목 · 사유 {pcm['rs']}개 · 모달 폭 {pcm['w']}px", bool(ok_pcm) and pcm["rs"] == pcm["n"] and pcm["w"] >= 600 and pcm["w"] <= 720, pcm)
    await pg2.screenshot(path=os.path.join(OUT, f"v41241-{tag}-pc-theme-stocks.png"))
    # v4.12.41 · ⛶ 전체화면 토글 (테마 관련주 모달 — PC 561px↑ 노출)
    pfs = await pg2.evaluate("""() => { const w = document.querySelector('.w480-modal-wrap'); const b = w.querySelector('.w480-fsbtn'); const m = w.querySelector('.w480-modal').getBoundingClientRect();
        return { disp: b ? getComputedStyle(b).display : '', mw: Math.round(m.width), mh: Math.round(m.height) }; }""")
    check(f"[{tag}] PC ⛶ 전체화면 버튼 노출(visible) · 기본 모달 폭 {pfs['mw']}px(<=720)", pfs["disp"] != "none" and 600 <= pfs["mw"] <= 722, pfs)
    await pg2.click(".w480-fsbtn")
    await pg2.wait_for_timeout(500)
    pfs2 = await pg2.evaluate("""() => { const w = document.querySelector('.w480-modal-wrap'); const m = w.querySelector('.w480-modal').getBoundingClientRect(); const b = w.querySelector('.w480-fsbtn');
        return { fs: w.classList.contains('fs'), mw: Math.round(m.width), mh: Math.round(m.height), mx: Math.round(m.x), my: Math.round(m.y), pressed: b.getAttribute('aria-pressed'), ov: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
    check(f"[{tag}] ⛶ 전체화면 토글 — 모달 1280×800 꽉 채움 · aria-pressed=true · 넘침 0", pfs2["fs"] and pfs2["mw"] == 1280 and pfs2["mh"] == 800 and pfs2["mx"] == 0 and pfs2["my"] == 0 and pfs2["pressed"] == "true" and pfs2["ov"] <= 0, pfs2)
    await pg2.screenshot(path=os.path.join(OUT, f"v41241-{tag}-pc-fs-modal.png"))
    pback1 = await pg2.evaluate("() => { const r = closeTopOverlay(); const w = document.querySelector('.w480-modal-wrap'); return { r, still: !!w, fs: w ? w.classList.contains('fs') : null }; }")
    check(f"[{tag}] 뒤로가기 1번 — 전체화면만 해제(모달 유지)", pback1["r"] and pback1["still"] and pback1["fs"] is False, pback1)
    pback2 = await pg2.evaluate("() => { const r = closeTopOverlay(); return { r, gone: !document.querySelector('.w480-modal-wrap') }; }")
    check(f"[{tag}] 뒤로가기 2번 — 모달 닫힘", pback2["r"] and pback2["gone"], pback2)
    # PC 테마 목록 📷 캡처
    await pg2.click("#ssCapBtn")
    tc7 = await cap_wait(pg2)
    check(f"[{tag}] PC 🔥 테마 목록 📷 캡처 — 캡처 모달 + PNG", tc7["open"] and tc7["tw"] >= 1000, tc7)
    await cap_close(pg2)
    check(f"[{tag}] PC JS 페이지 예외 0", len(errs2) == 0, errs2[:4])
    check(f"[{tag}] PC 자사/워커 4xx·5xx 0", len(bad2) == 0, bad2[:6])
    await ctx2.close()
    await b.close()


def live_static_checks():
    for p, must in (("/index.html", "4.12.41"), ("/app.js", "v4.12.41"), ("/sw.js", "ml-v4.12.41"), ("/v480_widgets.js", "4.12.41")):
        st, body = http_text(SITE + p + "?cb=v41241chk" + str(int(time.time())))
        check(f"라이브 정적 {p} 200 · 4.12.41", st == 200 and must in body, f"status={st}")


def save_report(tag, mode):
    rep = {"tag": tag, "mode": mode, "at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "pass": len(PASS), "fail": len(FAIL), "failed": FAIL, "passed": PASS, "notes": NOTES}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"v41241-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    print(f"\n=== v4.12.41 [{tag}] PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED:", FAIL)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--url", default="")
    args = ap.parse_args()
    tag = "live" if args.live else "local"
    static_checks()
    worker_api_checks(tag)
    if args.live:
        live_static_checks()
        base = args.url or SITE + "/"
    else:
        serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        await flow_browser(p, base, tag, args.live)
    save_report(tag, tag)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

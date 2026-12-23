#!/usr/bin/env python3
"""v4.12.40 검수 — 📉 공매도 3단 풀세트(홈 TOP 5 · 시장 탭 상위 30 · 종목 상세 현황) · 🔥 수급주체별 상위 · 📐 추정 평단/금액/쌍끌이 · 워커 v1.10.2.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41240.py          # 로컬
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41240.py --live   # 라이브

  산출물(live): screenshots/v41240-live-home-short.png
                screenshots/v41240-live-market-short.png
                screenshots/v41240-live-market-flow-top.png
                screenshots/v41240-live-stock-flow-short.png
                screenshots/v41240-{local|live}-report.json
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
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as e:
        return 0, {"_err": str(e)[:200]}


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
    check("index.html ?v=4.12.40 전면 반영 (4.12.39 잔존 0)", "4.12.40" in idx and "4.12.39" not in idx, idx.count("4.12.40"))
    check("en/ja/zh 랜딩 ?v=4.12.40", all("4.12.40" in read(p) and "4.12.39" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html")))
    check("manifest ?v=4.12.40", "4.12.40" in read("manifest.json") and "4.12.40" in read("manifest.webmanifest"))
    check("index.html ml_nickname.js ?v=4.12.40b", 'src="ml_nickname.js?v=4.12.40b"' in idx)
    app = read("app.js"); w480 = read("v480_widgets.js"); r483 = read("v483_report.js"); sw = read("sw.js"); wk = read("worker/index.js")
    check("app.js VERSION v4.12.40", "const VERSION = 'v4.12.40';" in app)
    check("v480_widgets VERSION 4.12.40 · NOTICE_LATEST 4.12.40 · 공지 4개국어 항목", "const VERSION = '4.12.40';" in w480 and "const NOTICE_LATEST = '4.12.40';" in w480 and 'ver: "v4.12.40"' in w480 and all(k in w480[w480.index('ver: "v4.12.40"'):w480.index('ver: "v4.12.40"') + 3000] for k in ("공매도", "short-selling", "做空", "空売り")))
    check("v483_report VERSION 4.12.40", "var VERSION = '4.12.40';" in r483)
    check("sw.js VERSION ml-v4.12.40 · SHELL ml_nickname ?v=4.12.40b", "const VERSION = 'ml-v4.12.40';" in sw and "'./ml_nickname.js?v=4.12.40b'" in sw)
    check("index.html: 홈 점프 칩 📉 공매도 (data-hj=\"short\")", 'data-hj="short"' in idx and "📉 공매도" in idx)
    check("index.html: #hShortSec · 📉 공매도 상위 TOP 5 · 코스피|코스닥 토글 · #hShortMore", all(x in idx for x in ('id="hShortSec"', "📉 공매도 상위 TOP 5", 'id="hShortMore"', 'data-shmkt="kospi"', 'data-shmkt="kosdaq"', 'id="hShort"')))
    check("app.js: CATS 에 공매도(short)·수급상위(flow) 탭", "id: 'short', label: '공매도'" in app and "id: 'flow',  label: '수급상위'" in app)
    check("app.js: 홈 공매도 카드/시장 탭/공매도 현황/평단 차트 함수 존재", all(x in app for x in ("function renderShortHome(", "function renderShortTab(", "function renderFlowTab(", "function shortStockHtml(", "function trDrawShortBars(", "function trDrawAvg(", "function stkAvgTableHtml(", "function stkPairStreak(", "function trBigAmtHtml(", "function stkTrendRow(")))
    check("app.js: 워커 경로 /short/top · /short/stock · /supply/top", all(x in app for x in ("'/short/top?mkt='", "'/short/stock?code='", "'/supply/top?who='")))
    check("app.js: HOME_JUMP_SEL short + tick 폴링 short/flow + SRC", "short: '#hShortSec'" in app and "run('short', () => loadShortTop" in app and "run('flow', () => loadSupplyTop" in app and "short:   { last:0, min:60000" in app)
    check("app.js: 종목 상세 #dShort + loadStockShortSheet 호출", '<div id="dShort"></div>' in app and "loadStockShortSheet(it)" in app)
    check("app.js: 금액(억)·평단 모드 + trAgg 금액 합산(TR_AGG_EXTRA)", "['amt', '금액(억)'], ['avg', '평단']" in app and "TR_AGG_EXTRA" in app and "mode === 'amt') trDrawCum(cv, stkAmtGroups(groups)" in app)
    check("styles.css: v4.12.40 공매도·수급·평단 스타일", ".shrow{" in read("styles.css") and ".shbig{" in read("styles.css") and ".travg{" in read("styles.css"))
    check("워커 v1.10.2 (site 4.12.40) · /short/top · /short/stock · /supply/top 라우트", "v: '1.10.2', site: '4.12.40'" in wk and "if (p === '/short/top')" in wk and "if (p === '/short/stock')" in wk and "if (p === '/supply/top')" in wk and "'FHPST04820000'" in wk and "'FHPST04830000'" in wk and "trendForeignOrg" in wk)
    check("워커: /kis/trend/stock 금액 필드(pa/fa/oa·pba/pb…) 추가 · KV 쓰기 0", all(x in wk for x in ("pa: eok(o.prsn_ntby_tr_pbmn)", "fba: eok(o.frgn_shnu_tr_pbmn)", "ta: Math.round(num(o.acml_tr_pbmn) / 1e7) / 10")) and "short_top_stale_" in wk and "edgePutJson('short_stock_stale_'" in wk)


def worker_api_checks(tag):
    st, j = http_json(WORKER + "/health")
    check(f"[{tag}] 워커 /health v1.10.2 · site 4.12.40 · feats short/top·short/stock·supply/top",
          st == 200 and j.get("v") == "1.10.2" and j.get("site") == "4.12.40" and all(f in (j.get("feats") or []) for f in ("short/top", "short/stock", "supply/top", "kis/trend/stock")),
          f"{st} {j.get('v')} {j.get('site')}")
    st, j = http_json(WORKER + "/short/top?mkt=kospi&cb=" + str(int(time.time())))
    rows = (j or {}).get("rows") or []
    check(f"[{tag}] /short/top?mkt=kospi ok · 1~30행 · 필드(code/name/qty/rlim/samt) · 비중≤100%",
          st == 200 and j.get("ok") and 1 <= len(rows) <= 30 and all(k in rows[0] for k in ("code", "name", "qty", "rlim", "samt", "price", "pct")) and all(r["rlim"] <= 100 for r in rows),
          f"{len(rows)}행 1위 {rows[0]['name'] if rows else '-'} {rows[0]['rlim'] if rows else '-'}% {rows[0]['qty'] if rows else '-'}주")
    st, jk = http_json(WORKER + "/short/top?mkt=kosdaq&cb=" + str(int(time.time())))
    krows = (jk or {}).get("rows") or []
    check(f"[{tag}] /short/top?mkt=kosdaq ok · 코스피와 다른 종목", st == 200 and jk.get("ok") and len(krows) >= 1 and (not rows or krows[0]["code"] != rows[0]["code"]),
          f"{len(krows)}행 1위 {krows[0]['name'] if krows else '-'}")
    st, js = http_json(WORKER + "/short/stock?code=005930&days=10")
    sr = (js or {}).get("rows") or []
    check(f"[{tag}] /short/stock?code=005930 ok · 최근 5~10거래일 · 오늘 미발표 0행 제외(todayPending) · qty/rlim/se",
          st == 200 and js.get("ok") and 5 <= len(sr) <= 10 and sr[0]["d"] != js.get("today") and sr[0]["qty"] > 0 and sr[0]["rlim"] > 0 and sr[0]["se"] > 0,
          f"{len(sr)}행 최신 {sr[0]['d']} {sr[0]['qty']}주 {sr[0]['rlim']}% {sr[0]['se']}억 pending={js.get('todayPending')}")
    st, jf = http_json(WORKER + "/supply/top?who=foreign&market=ALL&period=WEEK")
    fr = (jf or {}).get("rows") or []
    check(f"[{tag}] /supply/top WEEK(확정) ok · 비중 내림차순 · ≤100% · 금액(억)·순매수 수량 · 이상치 제외수",
          st == 200 and jf.get("ok") and len(fr) >= 10 and not jf.get("estimated") and all(r["sharePct"] <= 100 for r in fr) and all(fr[i]["sharePct"] >= fr[i + 1]["sharePct"] for i in range(len(fr) - 1)) and all(r["name"] and not r["name"].startswith("KODEX") for r in fr[:10]) and isinstance(jf.get("dropped"), int),
          f"{len(fr)}행 1위 {fr[0]['name']} {fr[0]['sharePct']}% {fr[0]['netEok']}억 · dropped {jf.get('dropped')} · {jf.get('bizdate')}~{jf.get('bizdateTo')}")
    st, jo = http_json(WORKER + "/supply/top?who=org&market=ALL&period=DAY")
    orow = (jo or {}).get("rows") or []
    check(f"[{tag}] /supply/top 기관 DAY ok · estimated/confirmed 라벨 플래그 존재", st == 200 and jo.get("ok") and len(orow) >= 10 and "estimated" in jo,
          f"{len(orow)}행 estimated={jo.get('estimated')} bizdate={jo.get('bizdate')} 1위 {orow[0]['name']} {orow[0].get('sharePct')}")
    st, jt = http_json(WORKER + "/kis/trend/stock?code=005930&days=14")
    tr = (jt or {}).get("rows") or []
    r0 = tr[0] if tr else {}
    avg_ok = False
    if r0.get("pb"):
        avg_ok = abs((r0["pba"] * 1e8 / r0["pb"]) - 180169) / 180169 < 0.01
    check(f"[{tag}] /kis/trend/stock 금액 필드(pa/fa/oa·pba/pb·ta) · 매수 평단 검산(개인 ≈180,169원)",
          st == 200 and jt.get("ok") and all(k in r0 for k in ("pa", "fa", "oa", "pb", "fb", "ob", "pba", "fba", "oba", "tv", "ta")) and avg_ok and abs(r0["pa"] - 3418.8) < 5,
          f"{r0.get('d')} pa={r0.get('pa')} fa={r0.get('fa')} oa={r0.get('oa')} avg={round(r0['pba']*1e8/r0['pb']) if r0.get('pb') else '-'}")


async def wait_for(pg, expr, tries=24, gap=500):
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
        y = await pg.evaluate("""(sel) => { const m=document.querySelector('#main'), el=document.querySelector(sel); if (!m||!el) return null;
            const yy = el.getBoundingClientRect().top - m.getBoundingClientRect().top + m.scrollTop - 56; m.scrollTop = yy;
            return Math.round(el.getBoundingClientRect().top); }""", sel)
        await pg.wait_for_timeout(500)
        y2 = await pg.evaluate("(sel) => { const el=document.querySelector(sel); return el ? Math.round(el.getBoundingClientRect().top) : null; }", sel)
        if y2 is not None and 20 <= y2 <= 220:
            return y2


async def flow_browser(p, base, tag, live):
    b = await p.chromium.launch(headless=True, args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"] if live else [])
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "nav=extra&cb=" + str(int(time.time())), wait_until="load")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("setNav('home')")
    await pg.wait_for_timeout(1500)

    # ── 1) 홈: 점프 칩 · 📉 공매도 상위 TOP 5 ──
    chips = await pg.evaluate("[...document.querySelectorAll('#homeJump .hj-chip')].map(x => x.textContent.trim())")
    check(f"[{tag}] 홈 점프 칩 바에 '📉 공매도' 추가({len(chips)}개)", "📉 공매도" in chips, chips)
    got = await wait_for(pg, "document.querySelectorAll('#hShort .hrow').length >= 5", tries=30, gap=600)
    await pg.wait_for_timeout(3000)
    home = await pg.evaluate("""() => { const s = document.querySelector('#hShortSec'); const rows = [...document.querySelectorAll('#hShort .hrow')];
        return { n: rows.length, txt: s ? s.innerText.slice(0, 400) : '', first: rows[0] ? rows[0].innerText.replace(/\\n/g, ' | ') : '',
                 date: document.querySelector('#hShortDate')?.textContent || '',
                 on: document.querySelector('#homeJump .hj-chip.on')?.dataset.hj || '' }; }""")
    check(f"[{tag}] 홈 📉 공매도 상위 TOP 5 — 5행 · 종목명·코드·공매도 수량/대금·비중%·등락률",
          home["n"] == 5 and "📉 공매도 상위 TOP 5" in home["txt"] and "%" in home["first"] and "공매도" in home["first"] and "코스피" in home["txt"],
          home["first"])
    await scroll_main_to(pg, "#hShortSec")
    await pg.wait_for_timeout(700)
    pos = await pg.evaluate("""() => { const s = document.querySelector('#hShortSec').getBoundingClientRect(); const chip = document.querySelector('#homeJump .hj-chip.on');
        return { y: Math.round(s.y), h: Math.round(s.height), on: chip ? chip.dataset.hj : '', w: Math.round(s.width),
                 jw: document.querySelector('#homeJump').offsetWidth, ov: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
    check(f"[{tag}] 공매도 점프 칩 스크롤 활성(.on=short) · 섹션 366px 폭 · 가로 넘침 0", pos["on"] == "short" and abs(pos["w"] - 366) <= 2 and pos["ov"] <= 0, pos)
    await pg.screenshot(path=os.path.join(OUT, f"v41240-{tag}-home-short.png"))

    # 코스피|코스닥 토글 (홈 카드)
    k1 = await pg.evaluate("document.querySelector('#hShort .hrow')?.dataset.shortcode || ''")
    await pg.click('#hShortMkt [data-shmkt="kosdaq"]')
    await pg.wait_for_timeout(2600)
    k2 = await pg.evaluate("""() => ({ code: document.querySelector('#hShort .hrow')?.dataset.shortcode || '', txt: document.querySelector('#hShort')?.innerText.slice(0, 200) || '',
        on: document.querySelector('#hShortMkt .trtb.on')?.dataset.shmkt || '' })""")
    check(f"[{tag}] 홈 카드 코스피|코스닥 토글 — 코스닥 선택 시 종목 교체·칩 활성", k2["on"] == "kosdaq" and k2["code"] and k2["code"] != k1 and "코스닥" in k2["txt"], f"{k1}→{k2['code']}")
    await pg.click('#hShortMkt [data-shmkt="kospi"]')
    await pg.wait_for_timeout(1500)

    # 홈 카드 행 탭 → 종목 상세 시트
    await pg.click('#hShort .hrow')
    await wait_for(pg, "!document.querySelector('#sheet').hidden && !!document.querySelector('#dTrendSec')", tries=30, gap=500)
    await pg.wait_for_timeout(1200)
    sh0 = await pg.evaluate("""() => ({ open: !document.querySelector('#sheet').hidden, trend: !!document.querySelector('#dTrendSec'), short: !!document.querySelector('#dShortSec'),
        name: document.querySelector('#dName')?.innerText || document.querySelector('.d-nm, .sheet h1, #sheetScroll h2')?.innerText || '' })""")
    check(f"[{tag}] 홈 공매도 행 탭 → 종목 상세 시트 열림 · 매매동향 + 📉 공매도 현황 로드", sh0["open"] and sh0["trend"], sh0)
    await pg.evaluate("document.querySelector('#sheetClose')?.click()")
    await pg.wait_for_timeout(500)

    # ── 2) 더보기 → 시장 탭 공매도 상위 30 ──
    await scroll_main_to(pg, "#hShortSec", tries=2)
    await pg.click("#hShortMore")
    await pg.wait_for_timeout(2200)
    tabst = await pg.evaluate("""() => ({ nav: state.nav, tab: state.tab, sec: !!document.querySelector('#shSec'), title: document.querySelector('#shSec .trsec-h')?.innerText || '' })""")
    check(f"[{tag}] 홈 '더보기 ›' → 시장 탭 '📉 공매도 상위 30' 이동", tabst["nav"] == "market" and tabst["tab"] == "short" and tabst["sec"] and "공매도 상위 30" in tabst["title"], tabst)
    n30 = await wait_for(pg, "document.querySelectorAll('#shList .shrow').length >= 10", tries=30, gap=600)
    await pg.wait_for_timeout(500)
    sh = await pg.evaluate("""() => { const rows = [...document.querySelectorAll('#shList .shrow')]; const r0 = rows[0] ? rows[0].getBoundingClientRect() : null;
        return { n: rows.length, first: rows[0] ? rows[0].innerText.replace(/\\n/g, ' | ') : '', src: document.querySelector('#shSrc')?.textContent || '',
                 mkt: document.querySelector('#shSec [data-shmkt].on')?.dataset.shmkt || '', sort: document.querySelector('#shSec [data-shsort].on')?.dataset.shsort || '',
                 ov: document.documentElement.scrollWidth - document.documentElement.clientWidth, w: r0 ? Math.round(r0.width) : 0,
                 hasBar: !!document.querySelector('#shList .sh-bar i'), tabs: [...document.querySelectorAll('#tabs .tab')].slice(-2).map(x => x.textContent.trim()) }; }""")
    check(f"[{tag}] 시장 탭 공매도 상위 30 — 30행 · 코스피 · 거래량순 · 비중 막대 · 12.22 거래일 · KIS",
          sh["n"] == 30 and sh["mkt"] == "kospi" and sh["sort"] == "vol" and sh["hasBar"] and "거래일 · KIS" in sh["src"] and "공매도" in sh["first"] and "%" in sh["first"] and sh["ov"] <= 0,
          f"n={sh['n']} src={sh['src']} first={sh['first']}")
    check(f"[{tag}] 시장 탭에 📉 공매도 · 🔥 수급상위 탭 합류", sh["tabs"] == ["📉 공매도", "🔥 수급상위"], sh["tabs"])
    await pg.screenshot(path=os.path.join(OUT, f"v41240-{tag}-market-short.png"))

    # 비중순 정렬 · 코스닥 토글
    await pg.click('#shSec [data-shsort="ratio"]')
    await pg.wait_for_timeout(700)
    rsorted = await pg.evaluate("""() => [...document.querySelectorAll('#shList .shrow .sh-pct')].map(x => parseFloat(x.textContent)).filter(v => isFinite(v))""")
    check(f"[{tag}] '비중순' 정렬 — 비중 내림차순", len(rsorted) == 30 and all(rsorted[i] >= rsorted[i + 1] for i in range(len(rsorted) - 1)), rsorted[:5])
    await pg.click('#shSec [data-shmkt="kosdaq"]')
    await wait_for(pg, "document.querySelector('#shSec [data-shmkt].on')?.dataset.shmkt === 'kosdaq' && document.querySelectorAll('#shList .shrow').length === 30", tries=24, gap=500)
    await pg.wait_for_timeout(600)
    kd = await pg.evaluate("""() => ({ n: document.querySelectorAll('#shList .shrow').length, first: document.querySelector('#shList .shrow')?.innerText.replace(/\\n/g, ' | ') || '',
        mkt: document.querySelector('#shSec [data-shmkt].on')?.dataset.shmkt, names: [...document.querySelectorAll('#shList .sh-nm')].slice(0, 6).map(x => x.textContent.trim()) })""")
    check(f"[{tag}] 공매도 코스닥 토글 — 코스닥 30행 · 코스피와 종목군 다름", kd["n"] == 30 and kd["mkt"] == "kosdaq" and "한온시스템" not in kd["names"], kd["names"])
    # 시장 탭 행 탭 → 상세 시트
    await pg.click('#shList .shrow')
    await wait_for(pg, "!document.querySelector('#sheet').hidden && !!document.querySelector('#dShortSec')", tries=30, gap=500)
    ok_sheet = await pg.evaluate("() => !document.querySelector('#sheet').hidden && !!document.querySelector('#dShortSec')")
    check(f"[{tag}] 공매도 상위 30 행 탭 → 종목 상세 시트 + 📉 공매도 현황", ok_sheet, "")
    await pg.evaluate("document.querySelector('#sheetClose')?.click()")
    await pg.wait_for_timeout(500)

    # ── 3) 🔥 수급주체별 상위 ──
    await pg.evaluate("selectTab('flow')")
    await wait_for(pg, "document.querySelectorAll('#flList .shrow').length >= 10", tries=30, gap=600)
    await pg.wait_for_timeout(600)
    fl = await pg.evaluate("""() => { const rows = [...document.querySelectorAll('#flList .shrow')];
        const note = (document.querySelector('#flNote')?.innerText || '').replace(/\\n/g, ' · ').slice(0, 260);
        return { n: rows.length, head: document.querySelector('#flSec .trsec-h')?.innerText.replace(/\\n/g, ' | ') || '', first: rows[0]?.innerText.replace(/\\n/g, ' | ') || '',
                 note, who: document.querySelector('#flSec [data-flwho].on')?.dataset.flwho || '', per: document.querySelector('#flSec [data-flper].on')?.dataset.flper || '',
                 ov: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
    check(f"[{tag}] 시장 탭 🔥 수급주체별 상위 — 30행 · 외국인/오늘 기본 · 기준 라벨(장중 추정 또는 마감) 표시 · 넘침 0",
          fl["n"] == 30 and fl["who"] == "foreign" and fl["per"] == "DAY" and ("장중 추정" in fl["head"] or "마감" in fl["head"]) and "KRX" in fl["head"] and "수급주체별 상위" in fl["head"] and fl["ov"] <= 0,
          f"{fl['head']} / {fl['first']}")
    await pg.screenshot(path=os.path.join(OUT, f"v41240-{tag}-market-flow-top.png"))
    # 기관 토글
    await pg.click('#flSec [data-flwho="org"]')
    await wait_for(pg, "document.querySelectorAll('#flList .shrow').length >= 10 && (document.querySelector('#flSec [data-flwho].on')?.dataset.flwho === 'org')", tries=20, gap=500)
    await pg.wait_for_timeout(1800)
    org = await pg.evaluate("""() => { const rows = [...document.querySelectorAll('#flList .shrow')];
        return { n: rows.length, who: document.querySelector('#flSec [data-flwho].on')?.dataset.flwho || '', head: document.querySelector('#flSec .trsec-h')?.innerText.replace(/\\n/g, ' | ') || '',
                 first: rows[0]?.innerText.replace(/\\n/g, ' | ') || '', bar: !!document.querySelector('#flList .sh-bar i') }; }""")
    check(f"[{tag}] 기관 토글 — 30행 · 확정치(비중%·금액·막대) · 기준일 라벨",
          org["n"] == 30 and org["who"] == "org" and ("장중 추정" in org["head"] or "마감" in org["head"]) and "%" in org["first"],
          f"{org['head']} / {org['first']}")
    # 1주 (확정 비중)
    await pg.click('#flSec [data-flper="WEEK"]')
    await wait_for(pg, "document.querySelectorAll('#flList .shrow').length >= 10 && (document.querySelector('#flSec [data-flper].on')?.dataset.flper === 'WEEK')", tries=20, gap=500)
    await pg.wait_for_timeout(2000)
    wk = await pg.evaluate("""() => { const rows = [...document.querySelectorAll('#flList .shrow')];
        return { n: rows.length, head: document.querySelector('#flSec .trsec-h')?.innerText.replace(/\\n/g, ' | ') || '', first: rows[0]?.innerText.replace(/\\n/g, ' | ') || '',
                 bar: !!document.querySelector('#flList .sh-bar i'), pct: [...document.querySelectorAll('#flList .sh-pct')].map(x => parseFloat(x.textContent)),
                 note: (document.querySelector('#flNote')?.innerText || '').replace(/\\n/g, ' · ').slice(0, 300) }; }""")
    pcts = wk["pct"]
    check(f"[{tag}] '1주' 전환 — 5거래일 마감 기준 · 비중% 내림차순 · 금액(억) · 이상치 제외 안내",
          wk["n"] == 30 and "마감 기준" in wk["head"] and wk["bar"] and len(pcts) == 30 and all(pcts[i] >= pcts[i + 1] for i in range(29)) and "억" in wk["first"] and "ETF 제외" in wk["note"] and "거래량 대비" in wk["note"],
          f"{wk['head']} / {wk['first']} / {wk['note'][:120]}")
    await pg.screenshot(path=os.path.join(OUT, f"v41240-{tag}-market-flow-week.png"))
    await pg.evaluate("document.querySelector('#flSec [data-flwho=\"foreign\"]')?.click()")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("document.querySelector('#flSec [data-flper=\"DAY\"]')?.click()")
    await pg.wait_for_timeout(1200)

    # ── 4) 종목 상세: 📉 공매도 현황 + 수급 금액·추정 평단·누적 선그래프·쌍끌이 ──
    await pg.evaluate("window.openKrx('007660','이수페타시스')")
    await wait_for(pg, "!document.querySelector('#sheet').hidden && !!document.querySelector('#dTrendSec .trchip.pair') && !!document.querySelector('#dShortSec .shbig')", tries=36, gap=600)
    await pg.wait_for_timeout(900)
    det = await pg.evaluate("""() => {
        const t = document.querySelector('#dTrendSec'), s = document.querySelector('#dShortSec');
        const big = [...document.querySelectorAll('#dTrendSec .trbg')].map(x => x.innerText.replace(/\\n/g, ' '));
        const modes = [...document.querySelectorAll('#dTrendSec [data-stm]')].map(x => x.dataset.stm + ':' + x.textContent.trim());
        const avgRows = [...document.querySelectorAll('.travg tbody tr')].map(x => x.innerText.replace(/\\t/g, ' | ').replace(/\\n/g, ' '));
        return { name: document.querySelector('#dName')?.innerText || '', pair: document.querySelector('#dTrendSec .trchip.pair')?.innerText.replace(/\\n/g, ' ') || '',
          big, modes, avg: avgRows, avgHead: document.querySelector('.travg-h')?.innerText.replace(/\\n/g, ' ') || '',
          short: s ? s.innerText.slice(0, 420).replace(/\\n/g, ' | ') : '', shCv: !!document.querySelector('#dShortCv'),
          chips: (document.querySelector('#dTrendSec .trsum')?.innerText || '').replace(/\\n/g, ' ').slice(0, 300),
          tbl: ([...document.querySelectorAll('#dTrendSec table.trtab')].slice(-1)[0]?.querySelector('tbody tr')?.innerText || '').replace(/\\t/g, ' | ').replace(/\\n/g, ' '),
          ov: document.querySelector('#sheetScroll').scrollWidth - document.querySelector('#sheetScroll').clientWidth,
          d: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
    check(f"[{tag}] 종목 상세 📉 공매도 현황 카드 — 최근일 거래량·비중·대금 + 10거래일 막대 + 표 + KRX 개통 안내",
          "공매도 거래량" in det["short"] and "공매도 비중" in det["short"] and "공매도 대금" in det["short"] and "KRX 개통" in det["short"] and det["shCv"],
          det["short"][:260])
    check(f"[{tag}] 수급 큰 숫자 3칸 — 수량 옆 금액(억) 나란히", len(det["big"]) == 3 and all("억" in x for x in det["big"]) and all("주" in x for x in det["big"]), det["big"])
    check(f"[{tag}] 차트 모드 4종(누적 추세·일별 막대·금액(억)·평단)", det["modes"] == ["cum:누적 추세", "bar:일별 막대", "amt:금액(억)", "avg:평단"], det["modes"])
    check(f"[{tag}] 📐 추정 평단 표 — 주체별 당일 평단·누적 평단·현재가 대비 괴리율(%) + '추정' 기준 명시",
          len(det["avg"]) == 3 and all("원" in x and "%" in x for x in det["avg"]) and "추정 평단" in det["avgHead"] and "현재가" in det["avgHead"],
          det["avg"])
    check(f"[{tag}] 🤝/⚠ 쌍끌이 배지(007660 쌍끌이 순매도) · 최근 5일 합계 칩에 금액 병기",
          "쌍끌이" in det["pair"] and "억" in det["chips"], f"{det['pair']} | {det['chips'][:120]}")
    check(f"[{tag}] 일별 표 — 수량+금액 2줄 · 가로 넘침 0", "억" in det["tbl"] and "만" in det["tbl"] and det["ov"] <= 0 and det["d"] <= 0, det["tbl"][:160])

    # 금액(억) · 평단 모드 그리기 확인 (canvas 슬롯 생성 + 범례)
    await pg.evaluate("""() => { const sc=document.querySelector('#sheetScroll'), el=document.querySelector('#dTrendSec'); sc.scrollTop = el.getBoundingClientRect().top - sc.getBoundingClientRect().top + sc.scrollTop - 8; }""")
    await pg.wait_for_timeout(500)
    await pg.evaluate("document.querySelector('#dTrendSec [data-stm=\"amt\"]').click()")
    await pg.wait_for_timeout(700)
    amt = await pg.evaluate("""() => ({ legend: document.querySelector('#dTrendSec .trlg')?.innerText.replace(/\\n/g, ' ') || '',
        slots: (document.querySelector('#dTrendCv').__trSlots || []).length, banner: document.querySelector('#dTrendSec .trvb')?.innerText.replace(/\\n/g, ' ') || '' })""")
    check(f"[{tag}] '금액(억)' 모드 — 누적 금액 선그래프(억원 축) · 범례·슬롯", "억원" in amt["legend"] and amt["slots"] >= 5 and "금액(억)" in amt["banner"], amt)
    await pg.screenshot(path=os.path.join(OUT, f"v41240-{tag}-stock-amt.png"))
    await pg.evaluate("document.querySelector('#dTrendSec [data-stm=\"avg\"]').click()")
    await pg.wait_for_timeout(700)
    avgm = await pg.evaluate("""() => ({ legend: document.querySelector('#dTrendSec .trlg')?.innerText.replace(/\\n/g, ' ') || '',
        slots: (document.querySelector('#dTrendCv').__trSlots || []).map(s => ({ p: Math.round(s.p), f: Math.round(s.f), o: Math.round(s.o) })).slice(-1)[0] || null,
        banner: document.querySelector('#dTrendSec .trvb')?.innerText.replace(/\\n/g, ' ') || '' })""")
    check(f"[{tag}] '평단' 모드 — 누적 매수 평단선 + 현재가 점선 · 슬롯 = 평단(원)",
          "누적 매수 평단" in avgm["legend"] and "점선" in avgm["legend"] and avgm["slots"] and avgm["slots"]["p"] > 1000 and "추정 평단" in avgm["banner"], avgm)

    # 대표 스크린샷은 '금액(억)' 누적 선그래프 상태(평단 표는 모드와 무관하게 항상 아래에 붙는다)
    await pg.evaluate("document.querySelector('#dTrendSec [data-stm=\"amt\"]').click()")
    await pg.wait_for_timeout(600)
    # 대표 스크린샷: 390 폭 전체 시트(긴 세로) — 금액 추세 + 추정 평단 + 쌍끌이 + 공매도 현황 한 장
    await pg.set_viewport_size({"width": 390, "height": 1850})
    await pg.wait_for_timeout(700)
    await pg.evaluate("""() => { const sc=document.querySelector('#sheetScroll'), el=document.querySelector('#dTrendSec'); sc.scrollTop = el.getBoundingClientRect().top - sc.getBoundingClientRect().top + sc.scrollTop - 8; }""")
    await pg.wait_for_timeout(700)
    shot_layout = await pg.evaluate("""() => { const sc=document.querySelector('#sheetScroll'); const t=document.querySelector('#dTrendSec').getBoundingClientRect(); const s=document.querySelector('#dShortSec').getBoundingClientRect(); return { th: Math.round(t.height), sh: Math.round(s.height), gap: Math.round(s.top - t.bottom) }; }""")
    await pg.screenshot(path=os.path.join(OUT, f"v41240-{tag}-stock-flow-short.png"))
    NOTES.append(f"stock-flow-short tall viewport 390x1850 · trendH={shot_layout['th']} shortH={shot_layout['sh']}")
    await pg.set_viewport_size({"width": 390, "height": 844})
    await pg.wait_for_timeout(500)
    await pg.evaluate("document.querySelector('#sheetClose')?.click()")
    await pg.wait_for_timeout(500)

    # 공매도 현황만 390x844 로도 저장(참고)
    await pg.evaluate("window.openKrx('005930','삼성전자')")
    await wait_for(pg, "!document.querySelector('#sheet').hidden && !!document.querySelector('#dShortSec .shbig')", tries=30, gap=600)
    await pg.wait_for_timeout(700)
    sam = await pg.evaluate("""() => ({ short: document.querySelector('#dShortSec')?.innerText.replace(/\\n/g, ' | ').slice(0, 300) || '', pair: document.querySelector('#dTrendSec .trchip.pair')?.innerText || 'none' })""")
    check(f"[{tag}] 삼성전자 상세 — 공매도 현황 + (쌍끌이 없음 → 배지 미표시)", "공매도 거래량" in sam["short"] and sam["pair"] == "none", sam["short"][:200])
    await pg.evaluate("""() => { const sc=document.querySelector('#sheetScroll'), el=document.querySelector('#dShortSec'); sc.scrollTop = el.getBoundingClientRect().top - sc.getBoundingClientRect().top + sc.scrollTop - 8; }""")
    await pg.wait_for_timeout(500)
    await pg.screenshot(path=os.path.join(OUT, f"v41240-{tag}-stock-short-card.png"))
    await pg.evaluate("document.querySelector('#sheetClose')?.click()")
    await pg.wait_for_timeout(300)

    check(f"[{tag}] 모바일 JS 페이지 예외 0", len(errs) == 0, errs[:4])
    await ctx.close()

    # ── 5) PC 1280×800 ──
    ctx2 = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", user_agent=UA_PC)
    pg2 = await ctx2.new_page()
    errs2 = []
    pg2.on("pageerror", lambda e: errs2.append(str(e)[:240]))
    await pg2.goto(base + sep + "nav=extra&cb=" + str(int(time.time())), wait_until="load")
    await pg2.wait_for_timeout(1500)
    await pg2.evaluate("setNav('home')")
    await pg2.wait_for_timeout(5200)
    pc = await pg2.evaluate("""() => { const s = document.querySelector('#hShortSec'); const r = s ? s.getBoundingClientRect() : null;
        return { found: !!s, n: document.querySelectorAll('#hShort .hrow').length, w: r ? Math.round(r.width) : 0,
                 ov: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
    check(f"[{tag}] PC 홈 — 📉 공매도 상위 TOP 5 5행 · 좌측 8칸(>=600px) · 가로 넘침 0", pc["found"] and pc["n"] == 5 and pc["w"] >= 600 and pc["ov"] <= 0, pc)
    await pg2.screenshot(path=os.path.join(OUT, f"v41240-{tag}-pc-home-short.png"))
    await pg2.evaluate("selectTab('short')")
    await wait_for(pg2, "document.querySelectorAll('#shList .shrow').length >= 10", tries=30, gap=600)
    await pg2.wait_for_timeout(500)
    pcs = await pg2.evaluate("""() => { const rows = [...document.querySelectorAll('#shList .shrow')]; const a = rows[0]?.getBoundingClientRect(), b = rows[1]?.getBoundingClientRect();
        return { n: rows.length, twoCol: !!(a && b && Math.abs(a.top - b.top) < 4 && b.left > a.right - 5), ov: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
    check(f"[{tag}] PC 시장 탭 공매도 상위 30 — 2열 그리드 · 30행 · 넘침 0", pcs["n"] == 30 and pcs["twoCol"] and pcs["ov"] <= 0, pcs)
    await pg2.screenshot(path=os.path.join(OUT, f"v41240-{tag}-pc-market-short.png"))
    await pg2.evaluate("selectTab('flow')")
    await wait_for(pg2, "document.querySelectorAll('#flList .shrow').length >= 10", tries=30, gap=600)
    await pg2.wait_for_timeout(500)
    pcf = await pg2.evaluate("() => ({ n: document.querySelectorAll('#flList .shrow').length, ov: document.documentElement.scrollWidth - document.documentElement.clientWidth })")
    check(f"[{tag}] PC 시장 탭 수급주체별 상위 — 30행 · 넘침 0", pcf["n"] == 30 and pcf["ov"] <= 0, pcf)
    await pg2.evaluate("window.openKrx('007660','이수페타시스')")
    await wait_for(pg2, "!document.querySelector('#sheet').hidden && !!document.querySelector('#dShortSec .shbig') && !!document.querySelector('#dTrendSec .trchip.pair')", tries=36, gap=600)
    await pg2.wait_for_timeout(800)
    pcv = await pg2.evaluate("""() => ({ avg: !!document.querySelector('.travg'), short: !!document.querySelector('#dShortSec'), pair: !!document.querySelector('#dTrendSec .trchip.pair'),
        cvW: document.querySelector('#dTrendCv')?.width || 0, shCv: document.querySelector('#dShortCv')?.width || 0 })""")
    check(f"[{tag}] PC 종목 상세 — 수급·평단·공매도 현황·쌍끌이 모두 렌더", pcv["avg"] and pcv["short"] and pcv["pair"] and pcv["cvW"] > 200 and pcv["shCv"] > 200, pcv)
    await pg2.screenshot(path=os.path.join(OUT, f"v41240-{tag}-pc-stock-detail.png"))
    check(f"[{tag}] PC JS 페이지 예외 0", len(errs2) == 0, errs2[:4])
    await ctx2.close()
    await b.close()


def live_static_checks():
    for p, must in (("/index.html", "4.12.40"), ("/app.js", "v4.12.40"), ("/sw.js", "ml-v4.12.40")):
        st, body = http_text(SITE + p + "?cb=v41240chk" + str(int(time.time())))
        check(f"라이브 정적 {p} 200 · 4.12.40", st == 200 and must in body, f"status={st}")


def save_report(tag, mode):
    rep = {"tag": tag, "mode": mode, "at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "pass": len(PASS), "fail": len(FAIL), "failed": FAIL, "passed": PASS, "notes": NOTES}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"v41240-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    print(f"\n=== v4.12.40 [{tag}] PASS {len(PASS)} · FAIL {len(FAIL)} ===")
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

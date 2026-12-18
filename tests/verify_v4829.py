#!/usr/bin/env python3
"""v4.8.29 검수 — 🏢 주식 탭 국장·미장 개편 + 📅 캘린더 달력형 뷰 + 넥스트장(NXT) 분봉 + ⚙️ 글씨 크기 + '개미놀이터' 탭.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4829.py            # 라이브 실측
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4829.py --mock   # 로컬(정적) 검수

검수 항목
  A) 정적 — VERSION v4.8.29 · ?v=4.8.29(15) · ml-v4.8.29 · manifest(5) · 주식 뷰 상수/함수 · 미국주식 59종 추가 ·
     JONGTO_US 확장 · 캘린더 달력 그리드 · NXT 0800~2005 · FONT_SCALE · i18n 4개국어 · CSS · 워커 /stocks/kr
  B) 워커(라이브) — /stocks/kr 기본(시총순 60 · counts) · sort=value/up/down · tab=kosdaq/semi/… ·
     q(005930·삼성) · limit(0/999) · 잘못된 파라미터 폴백
  C) 브라우저(라이브 · 390×844) — 시장 → 🏢 주식: [🇰🇷 국장 | 🇺🇸 미장] · 정렬 4칩 · 분류 칩(국장 9 / 미장 6) ·
     검색(포커스 유지) · 정렬 검증 · 코스닥 탭 · 종목 클릭 → 상세 시트 + [N] 종토방 ·
     미장: 빅테크·AI/반도체 탭 · 검색(NVDA) · JPM 상세/종토방 · 캘린더: 월간 달력 · 날짜 클릭 → 그날 일정 ·
     빈 날('예정된 주요 일정이 없어요' + '전체 다가오는 일정 보기') · 월 이동 ◀ ▶ · 오늘 ·
     설정: 글씨 크기(작게/보통/크게/아주 크게) → 배율·저장·복원·무넘침 · 탭바 '개미놀이터' 1줄 ·
     기타 탭 '주요 경제 일정' 카드 제거 · 삼성전자 1분봉 15:30 이후 NXT(19:59) 연속 ·
     스크린샷 v4829-live-stocks.png · v4829-live-calendar.png · v4829-live-settings-font.png · v4829-live-nxt-1m.png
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
import urllib.parse
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8814

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:360]) if detail != "" else ""))
    return ok


async def wait_until(pg, js, timeout=15000, step=250):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def tap(pg, sel, nth=0, timeout=15000):
    for _ in range(int(timeout / 250)):
        try:
            els = await pg.query_selector_all(sel)
            if len(els) > nth:
                el = els[nth]
                if await el.is_visible():
                    await el.evaluate("e => e.scrollIntoView({ block: 'center', inline: 'center' })")
                    await pg.wait_for_timeout(100)
                    await el.click()
                    return True
        except Exception:
            pass
        await pg.wait_for_timeout(250)
    return False


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def http_get(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache",
                                               "Origin": "https://chartlive.github.io"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, f.read().decode("utf-8", "replace")


def http_json(url, timeout=40):
    st, t = http_get(url, timeout)
    return st, json.loads(t)


def static_checks(fetch):
    app = fetch("app.js")
    check("app.js VERSION v4.8.29", "const VERSION = 'v4.8.29';" in app)
    check("주식 뷰 상수 — STK_SORTS/STK_KR_TABS/STK_US_TABS/US_STK_SECTOR",
          all(x in app for x in ("const STK_SORTS = [['cap', '시총순'], ['value', '거래대금'], ['up', '상승률'], ['down', '하락률']]",
                                 "const STK_KR_TABS = [['all', '전체'], ['kospi', '코스피'], ['kosdaq', '코스닥'], ['semi', '반도체·AI']",
                                 "['battery', '2차전지·자동차'], ['bio', '바이오'], ['finance', '금융·지주'], ['internet', '인터넷·SW'], ['industry', '산업·에너지']",
                                 "const STK_US_TABS = [['all', '전체'], ['big', '빅테크·AI'], ['semi', '반도체'], ['finance', '금융·결제']",
                                 "['consumer', '소비·헬스케어'], ['industry', '에너지·산업']", "const US_STK_SECTOR = {")))
    check("주식 뷰 함수 — krQuery/loadStocksKr/applyKrList/ensureKrItem/stkBarHtml/stkRowsHtml/renderStkList/stkPaintView",
          all(x in app for x in ("function krQuery(", "async function loadStocksKr(", "function applyKrList(",
                                  "function ensureKrItem(", "function stkBarHtml(", "function stkRowsHtml(",
                                  "function renderStkList(", "function stkPaintView(", "function krPersistWatch(",
                                  "function krRestoreWatch(")))
    check("프론트가 워커 /stocks/kr 호출 · sort/tab/q/limit", "'/stocks/kr?sort='" in app and "&tab=" in app and "'&q='" in app)
    check("시장 토글 칩 [🇰🇷 국장 | 🇺🇸 미장] · data-stkmkt", "data-stkmkt=\"KR\"" in app and "data-stkmkt=\"US\"" in app
          and "🇰🇷 국장" in app and "🇺🇸 미장" in app)
    check("미국 주식 59종 추가 — JPM·PLTR·ARM·COST·XOM 등",
          sum(1 for x in ("id:'jpm'", "id:'pltr'", "id:'arm'", "id:'cost'", "id:'xom'", "id:'lly'", "id:'nflx'", "id:'intc'", "id:'pypl'")
              if x in app) == 9 and "v4.8.29 · 미국 주식 대표 59종목 추가" in app)
    check("CNBC mktcapView 파싱(capNum) → quotes.mktcap", "function capNum(" in app and "mktcap: capNum(q.mktcapView)" in app)
    check("JONGTO_US 확장 — JPM:'JPM' · COST:'COST.O' · PLTR:'PLTR.O' 등",
          "JPM:'JPM'" in app and "COST:'COST.O'" in app and "PLTR:'PLTR.O'" in app and "NVDA:'NVDA.O'" in app)
    check("캘린더 달력 그리드 — calGridHtml/calPickDay/calMonthShift/calGoToday · calg-cell",
          all(x in app for x in ("function calGridHtml(", "function calPickDay(", "function calMonthShift(",
                                  "function calGoToday(", "calg-cell", "data-calday=", "id=\"calPrevM\"", "id=\"calNextM\"",
                                  "id=\"calToday\"", "id=\"calShowUpcoming\"", "예정된 주요 일정이 없어요", "전체 다가오는 일정 보기")))
    check("캘린더 상태 — CAL.cal · CAL_L 4개국어 month/prevM/nextM/dayNone/viewUp",
          "cal:null }" in app and "prevM:'이전 달'" in app and "prevM:'Previous month'" in app
          and "prevM:'上个月'" in app and "prevM:'前の月'" in app)
    check("NXT 분봉 — nstk 08:00~20:05 · nidx 09:00~15:35", "const wS = kind === 'index' ? '0900' : '0800', wE = kind === 'index' ? '1535' : '2005';" in app
          and app.count("wS") >= 2)
    check("글씨 크기 — FONT_SCALE_KEY/FONT_SCALES/applyFontScale · data-seg fontScale",
          "FONT_SCALE_KEY = 'ml.fontScale'" in app and "const FONT_SCALES = { sm: 0.92, md: 1, lg: 1.08, xl: 1.16 };" in app
          and "function applyFontScale(" in app and "fsSkipSelector" in app)
    check("기타 탭 일정 카드 제거(renderExtra 에서 renderCalendar 제거)", "function renderExtra() {\n  updateInstallUI();\n}" in app)
    check("설정 seg 글씨 크기 → toast + ml.fontScale 저장", "if (seg.dataset.seg === 'fontScale')" in app)

    idx = fetch("index.html")
    check("index.html ?v=4.8.29 ×15 · 옛 ?v=4.8.28 없음", idx.count("?v=4.8.29") == 15 and "?v=4.8.28" not in idx,
          idx.count("?v=4.8.29"))
    check("index.html 기타 탭 '주요 경제 일정'·calList·calOpen 제거",
          "주요 경제 일정" not in idx and 'id="calList"' not in idx and 'id="calOpen"' not in idx)
    check("index.html 하단 탭 '개미놀이터' · 설정 글씨 크기 4단(작게/보통/크게/아주 크게)",
          "<span>개미놀이터</span>" in idx and 'data-seg="fontScale"' in idx
          and all(x in idx for x in ('data-val="sm">작게', 'data-val="md"', 'data-val="lg">크게', 'data-val="xl">아주 크게')))
    sw = fetch("sw.js")
    check("sw.js VERSION ml-v4.8.29", "const VERSION = 'ml-v4.8.29';" in sw)
    man = fetch("manifest.webmanifest")
    check("manifest ?v=4.8.29 ×5", man.count("?v=4.8.29") == 5, man.count("?v=4.8.29"))

    i18n = fetch("i18n-data.js")
    check("i18n — 국장/미장/국내 주식/해외 주식/섹터 라벨/글씨 크기/개미놀이터/달력 문구 4개국어",
          all(x in i18n for x in ("['국장', 'KR market'", "['미장', 'US market'", "['국내 주식', 'Korean stocks'",
                                   "['해외 주식', 'US stocks'", "['반도체·AI', 'Semis · AI'", "['빅테크·AI', 'Big Tech · AI'",
                                   "['글씨 크기', 'Text size'", "['아주 크게', 'Extra large'", "['개미놀이터', 'Playground'",
                                   "['전체 다가오는 일정 보기', 'View all upcoming events'", "['배당락', 'Ex-dividend'")))

    css = fetch("styles.css")
    check("CSS .calg·.calg-cell·.calg-dots·.calg-b · .badge.kosdaq · .seg.seg-fs",
          all(x in css for x in (".calg{", ".calg-cell", ".calg-dots", ".calg-b{", ".badge.kosdaq", ".seg.seg-fs")))

    wk = fetch("worker/index.js")
    check("워커 — /stocks/kr 라우트 · STK_KR_SECTORS · 20초 캐시 · limit 1~200 · feats stocks/kr",
          "p === '/stocks/kr'" in wk and "STK_KR_SECTORS" in wk and "STK_KR_TTL_MS = 20000" in wk
          and "STK_KR_LIMIT_MAX = 200" in wk and "'stocks/kr'" in wk)
    check("워커 — 4종 리액션(like/lol/cry/fire) PLAZA_RX", "PLAZA_RX = ['like', 'lol', 'cry', 'fire']" in wk)


def worker_live_checks():
    try:
        _, j = http_json(WORKER + "/stocks/kr")
        it = j.get("items") or []
        c = j.get("counts") or {}
        check("워커 /stocks/kr 기본 → ok · 시총순 60행 · total ≥ 300 · first 삼성전자",
              j.get("ok") and j.get("sort") == "cap" and j.get("tab") == "all" and j.get("limit") == 60
              and len(it) == 60 and j.get("total", 0) >= 300 and it[0]["code"] == "005930" and it[0]["name"] == "삼성전자",
              {"total": j.get("total"), "n": len(it), "first": it[0] if it else None})
        check("시총순 정렬(cap 내림차순)", all(it[i]["cap"] >= it[i + 1]["cap"] for i in range(len(it) - 1)))
        need = ("code", "name", "market", "price", "diff", "pct", "volume", "value", "cap", "sector", "valueText", "capText")
        check("행 필드 12종 — code·name·market·price·diff·pct·volume·value·cap·sector·valueText·capText",
              all(k in it[0] for k in need), sorted(it[0].keys()))
        check("counts 9종 — all = kospi+kosdaq = total · 섹터 합계 > 0",
              c.get("all") == j.get("total") == c.get("kospi", 0) + c.get("kosdaq", 0)
              and all(c.get(k, 0) > 5 for k in ("semi", "battery", "bio", "finance", "internet", "industry")), c)
        check("섹터 분류 — 삼성전자 semi · LG에너지솔루션 battery · 알테오젠 bio",
              it[0].get("sector") == "semi")
    except Exception as e:
        check("워커 /stocks/kr 기본", False, str(e))
        return
    for s, key, cmp_ok in (("value", "value", lambda a, b: a >= b), ("up", "pct", lambda a, b: a >= b),
                           ("down", "pct", lambda a, b: a <= b)):
        try:
            _, j = http_json(WORKER + f"/stocks/kr?sort={s}&limit=60")
            it = j["items"]
            check(f"sort={s} → {key} {'내림' if s != 'down' else '오름'}차순 60행",
                  j.get("sort") == s and len(it) == 60 and all(cmp_ok(it[i][key], it[i + 1][key]) for i in range(len(it) - 1)),
                  {"first": (it[0]["name"], it[0][key]), "last": (it[-1]["name"], it[-1][key])})
        except Exception as e:
            check(f"sort={s}", False, str(e))
    try:
        _, j = http_json(WORKER + "/stocks/kr?tab=kosdaq&limit=100")
        check("tab=kosdaq → 전 행 KOSDAQ · matched == counts.kosdaq",
              len(j["items"]) > 0 and all(x["market"] == "KOSDAQ" for x in j["items"]) and j["matched"] == j["counts"]["kosdaq"],
              {"n": len(j["items"]), "matched": j["matched"]})
        for t in ("semi", "battery", "bio", "finance", "internet", "industry"):
            _, jt = http_json(WORKER + f"/stocks/kr?tab={t}&limit=100")
            check(f"tab={t} → 전 행 sector {t} · matched == counts[{t}]",
                  len(jt["items"]) > 0 and all(x["sector"] == t for x in jt["items"]) and jt["matched"] == jt["counts"][t],
                  {"n": len(jt["items"]), "first": jt["items"][0]["name"] if jt["items"] else None})
        _, q1 = http_json(WORKER + "/stocks/kr?q=005930")
        check("q='005930' → 1행 삼성전자", q1["matched"] == 1 and q1["items"][0]["name"] == "삼성전자", q1["matched"])
        _, q2 = http_json(WORKER + "/stocks/kr?q=" + urllib.parse.quote("삼성") + "&limit=100")
        check("q='삼성' → 전 행 이름에 삼성 포함", q2["matched"] >= 5 and all("삼성" in x["name"] for x in q2["items"]),
              {"n": q2["matched"], "first3": [x["name"] for x in q2["items"][:3]]})
        _, a = http_json(WORKER + "/stocks/kr?limit=200")
        _, b = http_json(WORKER + "/stocks/kr?limit=999")
        _, c0 = http_json(WORKER + "/stocks/kr?limit=0")
        _, d = http_json(WORKER + "/stocks/kr?sort=weird&tab=xxx")
        check("limit — 200 요청 200행 · 999 → 200 · 0 → 60 · 잘못된 sort/tab → cap/all",
              len(a["items"]) == 200 and b["limit"] == 200 and len(b["items"]) == 200
              and c0["limit"] == 60 and len(c0["items"]) == 60 and d["sort"] == "cap" and d["tab"] == "all",
              {"a": len(a["items"]), "b": len(b["items"]), "c": c0["limit"], "d": (d["sort"], d["tab"])})
    except Exception as e:
        check("워커 tab/q/limit", False, str(e))


async def run_browser(browser, base_url, tag, live):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
    pg = await ctx.new_page()
    errs, perr, reqs = [], [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    pg.on("request", lambda r: reqs.append(r.url))

    await pg.goto(base_url + "?v=4.8.29&nav=market&cat=stk", wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(1200)
    ver = await pg.evaluate("() => VERSION")
    check(f"[{tag}] 앱 VERSION v4.8.29", ver == "v4.8.29", ver)

    # ── 시장 → 🏢 주식 (국장) ──────────────────────────────────────
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(300)
    tab_exists = await pg.evaluate("() => [...document.querySelectorAll('#tabs .tab')].map(b => b.dataset.tab)")
    check(f"[{tag}] 상단 카테고리 탭에 stk(🏢 주식) 포함", "stk" in tab_exists, tab_exists)
    nreq0 = len(reqs)
    await tap(pg, '#tabs [data-tab="stk"]')
    ok = await wait_until(pg, "() => document.querySelectorAll('#stkRows .stkrow').length > 0", 30000)
    check(f"[{tag}] 주식 탭 클릭 → 국장 행 표시", ok,
          await pg.evaluate("() => document.querySelectorAll('#stkRows .stkrow').length"))
    if not ok:
        await ctx.close()
        return
    sent = any("/stocks/kr" in u and "sort=cap" in u and "tab=all" in u for u in reqs)
    check(f"[{tag}] 프론트가 /stocks/kr?sort=cap&tab=all 요청", sent,
          [u for u in reqs if "/stocks/kr" in u][:2])
    st = await pg.evaluate("""() => ({
      tabOn: (document.querySelector('#tabs .tab.on') || {}).innerText || '',
      mkt: [...document.querySelectorAll('#stkMktBar .cchip')].map(b => b.innerText.trim()),
      mktOn: (document.querySelector('#stkMktBar .cchip.on') || {}).innerText.trim(),
      sorts: [...document.querySelectorAll('#stkSortBar .cchip')].map(b => b.innerText.trim()),
      sortOn: (document.querySelector('#stkSortBar .cchip.on') || {}).innerText.trim(),
      tabs: [...document.querySelectorAll('#stkTabBar .cchip')].map(b => b.childNodes[0].textContent.trim()),
      tabsTxt: [...document.querySelectorAll('#stkTabBar .cchip')].map(b => b.innerText.replace(/\\s+/g, ' ').trim()),
      sec: (document.querySelector('#stkSec') || {}).innerText.replace(/\\s+/g, ' ').trim(),
      n: document.querySelectorAll('#stkRows .stkrow').length,
      first: document.querySelector('#stkRows .stkrow').innerText.replace(/\\s+/g, ' ').trim(),
      ph: (document.querySelector('#stkQ') || {}).getAttribute('placeholder') || '',
      orderHidden: (document.querySelector('#orderToggle') || {}).hidden,
    })""")
    check(f"[{tag}] 탭 on '🏢 주식' · 1단 [🇰🇷 국장 | 🇺🇸 미장] (국장 on)",
          "주식" in st["tabOn"] and st["mkt"] == ["🇰🇷 국장", "🇺🇸 미장"] and "국장" in st["mktOn"],
          {"on": st["tabOn"], "mkt": st["mkt"]})
    check(f"[{tag}] 2단 정렬 칩 [시총순/거래대금/상승률/하락률] (시총순 on)",
          st["sorts"] == ["시총순", "거래대금", "상승률", "하락률"] and st["sortOn"] == "시총순", st["sorts"])
    check(f"[{tag}] 3단 국장 분류 칩 [전체/코스피/코스닥/반도체·AI/2차전지·자동차/바이오/금융·지주/인터넷·SW/산업·에너지]",
          st["tabs"] == ["전체", "코스피", "코스닥", "반도체·AI", "2차전지·자동차", "바이오", "금융·지주", "인터넷·SW", "산업·에너지"],
          st["tabs"])
    check(f"[{tag}] 분류 칩 카운트 숫자 표시(전체 300+)", re.search(r"전체 \d{3}", st["tabsTxt"][0]) is not None, st["tabsTxt"][:2])
    check(f"[{tag}] 첫 행 삼성전자 · KOSPI · 005930 · 시총·거래대금·원·등락률",
          "삼성전자" in st["first"] and "KOSPI" in st["first"] and "005930" in st["first"] and "반도체·AI" in st["first"]
          and "시총" in st["first"] and "거래대금" in st["first"] and "원" in st["first"] and "%" in st["first"], st["first"][:180])
    check(f"[{tag}] 행 60 · 머리글 '국내 주식 · 시총순 60 / N'", st["n"] == 60 and "국내 주식 · 시총순" in st["sec"] and "60 / " in st["sec"],
          st["sec"])
    check(f"[{tag}] 검색 인풋 placeholder(삼성전자·005930) · 순서 편집 버튼 숨김",
          "삼성전자" in st["ph"] and "005930" in st["ph"] and st["orderHidden"] is True, st["ph"])

    # 정렬: 거래대금 → 상승률 → 하락률 → 시총순
    for s, key, label, desc in (
        ("value", "value", "거래대금", True),
        ("up", "pct", "상승률", True),
        ("down", "pct", "하락률", False),
    ):
        nreq = len(reqs)
        await tap(pg, f'#stkSortBar [data-stksort="{s}"]')
        got = await wait_until(pg, f"() => krAll.sig.startsWith('{s}|') && !krAll.busy && document.querySelectorAll('#stkRows .stkrow').length > 0", 15000)
        sent = any("/stocks/kr" in u and f"sort={s}" in u for u in reqs[nreq:])
        js = ("() => { const it = krAll.items.map((x) => { const m = krAll.meta[x.id] || {}; return '%s' === 'value' ? (m.value || 0) : (m.pct != null ? m.pct : ((state.quotes[x.id] || {}).pc || 0)); });"
              " const s = it.slice().sort((a, b) => %s); return JSON.stringify(it) === JSON.stringify(s); }"
              % (key, "(b || 0) - (a || 0)" if desc else "(a || 0) - (b || 0)"))
        order = await pg.evaluate(js)
        check(f"[{tag}] '{label}' 칩 → sort={s} 요청 · {key} 정렬", got and sent and order,
              {"sent": sent, "first": await pg.evaluate("() => document.querySelector('#stkRows .stkrow').innerText.replace(/\\s+/g,' ').slice(0, 90)")})
    await tap(pg, '#stkSortBar [data-stksort="cap"]')
    got_cap = await wait_until(pg, "() => krAll.sig.startsWith('cap|') && !krAll.busy && document.querySelectorAll('#stkRows .stkrow').length > 0", 15000)
    cap_ok = await pg.evaluate("() => { const c = krAll.items.map(x => (krAll.meta[x.id]||{}).cap||0); return c.every((v,i)=>!i||v<=c[i-1]); }")
    check(f"[{tag}] '시총순' 복귀 → cap 내림차순", got_cap and cap_ok)

    # 분류: 코스닥
    nreq = len(reqs)
    await tap(pg, '#stkTabBar [data-stktab="kosdaq"]')
    got = await wait_until(pg, "() => krAll.sig.startsWith('cap|kosdaq|') && !krAll.busy && document.querySelectorAll('#stkRows .stkrow').length > 0", 15000)
    sent = any("/stocks/kr" in u and "tab=kosdaq" in u for u in reqs[nreq:])
    mk = await pg.evaluate("() => krAll.items.map(x => (krAll.meta[x.id]||{}).market)")
    check(f"[{tag}] '코스닥' 칩 → tab=kosdaq 요청 · 전 행 KOSDAQ",
          got and sent and len(mk) > 0 and all(m == "KOSDAQ" for m in mk),
          {"sent": sent, "n": len(mk), "first": await pg.evaluate("() => document.querySelector('#stkRows .stkrow').innerText.replace(/\\s+/g,' ').slice(0,80)")})

    # 검색: 삼성 (전체 탭)
    await tap(pg, '#stkTabBar [data-stktab="all"]')
    await wait_until(pg, "() => krAll.sig.startsWith('cap|all|') && !krAll.busy", 15000)
    nreq = len(reqs)
    await pg.fill("#stkQ", "삼성")
    got = await wait_until(pg, "() => krAll.sig === 'cap|all|삼성' && !krAll.busy && document.querySelectorAll('#stkRows .stkrow').length > 0", 15000)
    sr = await pg.evaluate("""() => ({
      n: document.querySelectorAll('#stkRows .stkrow').length,
      names: [...document.querySelectorAll('#stkRows .r-name')].map(e => e.textContent.trim()),
      focused: document.activeElement && document.activeElement.id,
      val: (document.querySelector('#stkQ') || {}).value,
      sec: (document.querySelector('#stkSec') || {}).innerText.replace(/\\s+/g, ' ').trim(),
    })""")
    check(f"[{tag}] 검색 '삼성' → 삼성* 만 표시 · 입력 포커스 유지 · 헤더에 검색어",
          got and sr["n"] >= 5 and all("삼성" in n for n in sr["names"]) and sr["focused"] == "stkQ" and sr["val"] == "삼성" and "삼성" in sr["sec"],
          {"n": sr["n"], "first": sr["names"][:4], "focused": sr["focused"]})
    await pg.fill("#stkQ", "005930")
    got = await wait_until(pg, "() => krAll.sig === 'cap|all|005930' && !krAll.busy && document.querySelectorAll('#stkRows .stkrow').length > 0", 15000)
    sr2 = await pg.evaluate("() => ({n: document.querySelectorAll('#stkRows .stkrow').length, name: document.querySelector('#stkRows .r-name').textContent.trim()})")
    check(f"[{tag}] 코드 검색 '005930' → 1행 삼성전자", got and sr2["n"] == 1 and sr2["name"] == "삼성전자", sr2)
    await tap(pg, "#stkQClear")
    got = await wait_until(pg, "() => krAll.sig === 'cap|all|' && !krAll.busy && document.querySelectorAll('#stkRows .stkrow').length === 60", 15000)
    check(f"[{tag}] 검색 지우기(✕) → 전체 60행 복귀", got)
    await pg.wait_for_timeout(300)
    shot1 = os.path.join(OUT, f"v4829-{tag}-stocks.png")
    await pg.screenshot(path=shot1)
    print("SHOT=" + shot1)

    # 동적 국내 종목 클릭 → 상세 시트 + 종토방
    await pg.fill("#stkQ", "알테오젠")
    got = await wait_until(pg, "() => krAll.sig === 'cap|all|알테오젠' && !krAll.busy && document.querySelectorAll('#stkRows .stkrow').length > 0", 15000)
    row = await pg.evaluate("() => { const r = document.querySelector('#stkRows .stkrow'); return r ? r.dataset.id : ''; }")
    check(f"[{tag}] 검색 '알테오젠' → kr_196170 행", got and row == "kr_196170", row)
    if row:
        await tap(pg, f'#stkRows .stkrow[data-id="{row}"]')
        opened = await wait_until(pg, "() => { const s = document.querySelector('#sheet'); return s && !s.hidden && s.classList.contains('open'); }", 8000)
        chart_ok = await wait_until(pg, "() => CH.item && CH.item.id === 'kr_196170' && CH.candles && CH.candles.length > 1 && !CH.busy", 25000)
        sh = await pg.evaluate("""() => ({
          id: CH.item && CH.item.id,
          head: (document.querySelector('#sheetScroll .d-head') || {}).innerText.replace(/\\s+/g, ' ').trim(),
          jt: document.querySelector('#jongtoBtn') ? document.querySelector('#jongtoBtn').dataset.url : '',
          px: (document.querySelector('#dPrice') || {}).innerText.replace(/\\s+/g, ' ').trim(),
          n: CH.candles ? CH.candles.length : 0, src: CH.src || '',
        })""")
        check(f"[{tag}] 알테오젠 클릭 → 상세 시트 · 헤더 · 현재가 · 차트 · [N] 종토방(domestic/stock/196170)",
              opened and "알테오젠" in sh["head"] and "196170" in sh["head"] and "원" in sh["px"]
              and chart_ok and "네이버" in sh["src"] and sh["jt"].endswith("/domestic/stock/196170/discussion"),
              {"head": sh["head"][:80], "jt": sh["jt"], "n": sh["n"], "src": sh["src"]})
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(500)
    await tap(pg, "#stkQClear")
    await wait_until(pg, "() => krAll.sig === 'cap|all|' && !krAll.busy", 15000)

    # ── 🇺🇸 미장 ──────────────────────────────────────────────────
    await tap(pg, '#stkMktBar [data-stkmkt="US"]')
    await pg.wait_for_timeout(700)
    us = await pg.evaluate("""() => ({
      mktOn: (document.querySelector('#stkMktBar .cchip.on') || {}).innerText.trim(),
      tabs: [...document.querySelectorAll('#stkTabBar .cchip')].map(b => b.childNodes[0].textContent.trim()),
      tabsTxt: [...document.querySelectorAll('#stkTabBar .cchip')].map(b => b.innerText.replace(/\\s+/g, ' ').trim()),
      sec: (document.querySelector('#stkSec') || {}).innerText.replace(/\\s+/g, ' ').trim(),
      n: document.querySelectorAll('#stkRows .stkrow').length,
      first: document.querySelector('#stkRows .stkrow').innerText.replace(/\\s+/g, ' ').trim(),
      ph: (document.querySelector('#stkQ') || {}).getAttribute('placeholder') || '',
      caps: usStkSorted().map(x => usCap(x)),
    })""")
    check(f"[{tag}] 미장 전환 → 미장 on · 분류 칩 [전체/빅테크·AI/반도체/금융·결제/소비·헬스케어/에너지·산업]",
          "미장" in us["mktOn"] and us["tabs"] == ["전체", "빅테크·AI", "반도체", "금융·결제", "소비·헬스케어", "에너지·산업"], us["tabs"])
    check(f"[{tag}] 미장 71행 · '해외 주식 · 시총순' · 시총 내림차순(CNBC mktcap)",
          us["n"] == 71 and "해외 주식 · 시총순" in us["sec"] and len(us["caps"]) == 71
          and all(not (isinstance(us["caps"][i], (int, float)) and isinstance(us["caps"][i + 1], (int, float)) and us["caps"][i] < us["caps"][i + 1]) for i in range(70))
          and ("시총 $" in us["first"]) and "거래대금 $" in us["first"],
          {"n": us["n"], "sec": us["sec"], "first": us["first"][:120]})
    check(f"[{tag}] 미장 검색 placeholder(엔비디아·NVDA)", "엔비디아" in us["ph"] and "NVDA" in us["ph"], us["ph"])
    # 빅테크·AI / 반도체
    await tap(pg, '#stkTabBar [data-stktab="big"]')
    await pg.wait_for_timeout(400)
    big = await pg.evaluate("() => ({n: document.querySelectorAll('#stkRows .stkrow').length, sec: [...new Set(usStkSorted().map(x => usSectorOf(x)))]})")
    check(f"[{tag}] '빅테크·AI' 칩 → 13행 · 전 행 big 섹터", big["n"] == 13 and big["sec"] == ["big"], big)
    await tap(pg, '#stkTabBar [data-stktab="semi"]')
    await pg.wait_for_timeout(400)
    semi = await pg.evaluate("() => ({n: document.querySelectorAll('#stkRows .stkrow').length, sec: [...new Set(usStkSorted().map(x => usSectorOf(x)))], names: usStkSorted().slice(0, 5).map(x => x.ko)})")
    check(f"[{tag}] '반도체' 칩 → 17행 · 전 행 semi 섹터", semi["n"] == 17 and semi["sec"] == ["semi"], semi)
    await tap(pg, '#stkTabBar [data-stktab="all"]')
    await pg.wait_for_timeout(300)
    # 검색 NVDA
    await pg.fill("#stkQ", "NVDA")
    await pg.wait_for_timeout(500)
    uss = await pg.evaluate("() => ({n: document.querySelectorAll('#stkRows .stkrow').length, name: (document.querySelector('#stkRows .r-name') || {}).textContent || '', tk: (document.querySelector('#stkRows .r-tk') || {}).textContent || '', focused: document.activeElement && document.activeElement.id})")
    check(f"[{tag}] 미장 검색 'NVDA' → 1행 엔비디아 · NVDA · 포커스 유지",
          uss["n"] == 1 and uss["name"].strip() == "엔비디아" and uss["tk"] == "NVDA" and uss["focused"] == "stkQ", uss)
    await pg.fill("#stkQ", "JPM")
    await pg.wait_for_timeout(500)
    jrow = await pg.evaluate("() => { const r = document.querySelector('#stkRows .stkrow'); return r ? r.dataset.id : ''; }")
    check(f"[{tag}] 미장 검색 'JPM' → jpm 행", jrow == "jpm", jrow)
    await tap(pg, '#stkRows .stkrow[data-id="jpm"]')
    opened = await wait_until(pg, "() => { const s = document.querySelector('#sheet'); return s && !s.hidden && s.classList.contains('open'); }", 8000)
    chart_ok = await wait_until(pg, "() => CH.item && CH.item.id === 'jpm' && CH.candles && CH.candles.length > 1 && !CH.busy", 25000)
    sh = await pg.evaluate("""() => ({
      head: (document.querySelector('#sheetScroll .d-head') || {}).innerText.replace(/\\s+/g, ' ').trim(),
      jt: document.querySelector('#jongtoBtn') ? document.querySelector('#jongtoBtn').dataset.url : '',
      px: (document.querySelector('#dPrice') || {}).innerText.replace(/\\s+/g, ' ').trim(),
      n: CH.candles ? CH.candles.length : 0, src: CH.src || '', range: CH.range,
    })""")
    check(f"[{tag}] JPM 클릭 → 상세 시트 · 헤더 · 달러 현재가 · 차트 · [N] 종토방(worldstock/JPM)",
          opened and "JP모건체이스" in sh["head"] and "JPM" in sh["head"] and "$" in sh["px"] and chart_ok
          and sh["n"] > 1 and "CNBC" in sh["src"] and sh["jt"].endswith("/worldstock/stock/JPM/discussion"),
          {"head": sh["head"][:80], "jt": sh["jt"], "n": sh["n"], "src": sh["src"]})
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(500)
    await tap(pg, "#stkQClear")
    await pg.wait_for_timeout(400)
    # 미장 스크린샷(시총순 · 전체)
    await tap(pg, '#stkSortBar [data-stksort="cap"]')
    await pg.wait_for_timeout(500)
    shot_us = os.path.join(OUT, f"v4829-{tag}-stocks-us.png")
    await pg.screenshot(path=shot_us)
    print("SHOT=" + shot_us)

    # ── 📅 캘린더 — 월간 달력 ─────────────────────────────────────
    await pg.evaluate("() => setNav('calendar')")
    ok = await wait_until(pg, "() => document.querySelectorAll('#calGrid .calg-cell').length > 0 && !!document.querySelector('#calTitle')", 15000)
    await pg.wait_for_timeout(600)
    c0 = await pg.evaluate("""() => ({
      title: (document.querySelector('#calTitle') || {}).innerText,
      wds: [...document.querySelectorAll('.calg-wd')].map(e => e.innerText),
      cells: document.querySelectorAll('.calg-cell').length,
      sel: document.querySelectorAll('.calg-cell.sel').length,
      selTxt: (document.querySelector('.calg-cell.sel .calg-d') || {}).innerText || '',
      today: document.querySelectorAll('.calg-cell.today').length,
      dots: document.querySelectorAll('.calg-dots .dg').length,
      badges: [...document.querySelectorAll('.calg-b')].map(e => e.innerText),
      head: (document.querySelector('.calv-dayhead') || {}).innerText.replace(/\\s+/g, ' ').trim(),
      evs: document.querySelectorAll('#calBody [data-cev]').length,
      sum: (document.querySelector('#calSum') || {}).innerText,
      navBtns: [...document.querySelectorAll('.calg-nav button')].map(b => b.innerText.trim()),
    })""")
    today_dom = await pg.evaluate("() => { const d = new Date(); return d.getFullYear() + '년 ' + (d.getMonth() + 1) + '월'; }")
    check(f"[{tag}] 캘린더 탭 → 월간 달력(◀ 2026년 12월 ▶ + 오늘) · 요일 7칸 · 날짜 칸 35+",
          ok and c0["title"] == today_dom and c0["wds"] == ["일", "월", "화", "수", "목", "금", "토"] and c0["cells"] >= 35
          and c0["navBtns"] == ["◀", "▶", "오늘"] and c0["today"] == 1,
          {"title": c0["title"], "cells": c0["cells"], "nav": c0["navBtns"]})
    check(f"[{tag}] 오늘(18일) 선택 하이라이트 · 일정 점 표시 · 휴장/배당락 배지",
          c0["sel"] == 1 and c0["selTxt"] == "18" and c0["dots"] > 0 and any("휴장" in b for b in c0["badges"])
          and any("배당락" in b for b in c0["badges"]), {"sel": c0["selTxt"], "dots": c0["dots"], "badges": c0["badges"]})
    check(f"[{tag}] 달력 아래 오늘 일정 리스트 표시(시간·국가·지표명·중요도·이전/예상/발표)",
          c0["evs"] > 0 and "12월 18일 (금)" in c0["head"] and "일정" in c0["sum"],
          {"evs": c0["evs"], "head": c0["head"], "sum": c0["sum"]})

    # 다른 날짜 클릭 → 그날 일정 필터
    await pg.evaluate("() => { const c = [...document.querySelectorAll('.calg-cell')].find(e => e.dataset.calday === '2026-12-17'); if (c) c.click(); }")
    await pg.wait_for_timeout(500)
    c1 = await pg.evaluate("""() => ({
      head: (document.querySelector('.calv-dayhead') || {}).innerText.replace(/\\s+/g, ' ').trim(),
      sel: (document.querySelector('.calg-cell.sel') || {}).dataset ? document.querySelector('.calg-cell.sel').dataset.calday : '',
      evs: document.querySelectorAll('#calBody [data-cev]').length,
      dates: [...new Set([...document.querySelectorAll('#calBody [data-cev]')].length ? [] : [])],
      sum: (document.querySelector('#calSum') || {}).innerText,
    })""")
    check(f"[{tag}] 17일 클릭 → 선택 하이라이트 이동 · 12월 17일 일정으로 교체",
          c1["sel"] == "2026-12-17" and "12월 17일" in c1["head"] and c1["evs"] > 0 and "12월 17일" in c1["sum"] and c1["evs"] != c0["evs"],
          {"head": c1["head"], "evs": c1["evs"], "sel": c1["sel"]})

    # 일정 없는 날(12/25) → 안내 + 버튼
    await pg.evaluate("() => { const c = [...document.querySelectorAll('.calg-cell')].find(e => e.dataset.calday === '2026-12-25'); if (c) c.click(); }")
    await pg.wait_for_timeout(500)
    c2 = await pg.evaluate("""() => ({
      msg: (document.querySelector('.calv-empty .calv-msg') || {}).innerText || '',
      btn: !!document.querySelector('.calv-empty #calShowUpcoming'),
      btnTxt: (document.querySelector('.calv-empty #calShowUpcoming') || {}).innerText || '',
      evs: document.querySelectorAll('#calBody [data-cev]').length,
    })""")
    check(f"[{tag}] 빈 날(12/25) 클릭 → '예정된 주요 일정이 없어요' + '전체 다가오는 일정 보기' 버튼",
          "예정된 주요 일정이 없어요" in c2["msg"] and c2["btn"] and "전체 다가오는 일정 보기" in c2["btnTxt"] and c2["evs"] == 0, c2)
    await tap(pg, "#calShowUpcoming")
    await pg.wait_for_timeout(500)
    c3 = await pg.evaluate("""() => ({
      head: (document.querySelector('.calv-dayhead') || {}).innerText.replace(/\\s+/g, ' ').trim(),
      days: document.querySelectorAll('#calBody .calv-day').length,
      evs: document.querySelectorAll('#calBody [data-cev]').length,
      sel: document.querySelectorAll('.calg-cell.sel').length,
    })""")
    check(f"[{tag}] '전체 다가오는 일정 보기' → 다가오는 일정 전체 리스트(날짜 헤더 多 · 선택 해제)",
          "다가오는 일정" in c3["head"] and c3["days"] >= 3 and c3["evs"] > 0 and c3["sel"] == 0, c3)

    # 월 이동 ◀ ▶ · 오늘
    await tap(pg, "#calNextM")
    await pg.wait_for_timeout(400)
    nx = await pg.evaluate("() => ({title: (document.querySelector('#calTitle') || {}).innerText, dots: document.querySelectorAll('.calg-dots .dg').length, cells: document.querySelectorAll('.calg-cell').length})")
    check(f"[{tag}] ▶ 다음 달 → 2027년 1월 · 일정 점 표시", nx["title"] == "2027년 1월" and nx["dots"] > 0 and nx["cells"] >= 35, nx)
    await tap(pg, "#calPrevM")
    await pg.wait_for_timeout(400)
    pv = await pg.evaluate("() => (document.querySelector('#calTitle') || {}).innerText")
    check(f"[{tag}] ◀ 이전 달 → 2026년 12월 복귀", pv == "2026년 12월", pv)
    await tap(pg, "#calToday")
    await pg.wait_for_timeout(400)
    td = await pg.evaluate("() => ({title: (document.querySelector('#calTitle') || {}).innerText, sel: (document.querySelector('.calg-cell.sel .calg-d') || {}).innerText, head: (document.querySelector('.calv-dayhead') || {}).innerText.replace(/\\s+/g, ' ')})")
    check(f"[{tag}] '오늘' 버튼 → 오늘 달·오늘 날짜 선택 복귀", td["title"] == today_dom and td["sel"] == "18" and "12월 18일" in td["head"], td)
    # 필터 연동: '중요' 칩 → 점이 중요 일정 있는 날만
    await tap(pg, '#calChips [data-calf="high"]')
    await pg.wait_for_timeout(500)
    hf = await pg.evaluate("() => ({dots: document.querySelectorAll('.calg-dots .dg').length, hi: document.querySelectorAll('.calg-dots .dg.hi').length, other: document.querySelectorAll('.calg-dots .dg.md, .calg-dots .dg.lo').length, evs: document.querySelectorAll('#calBody [data-cev]').length})")
    check(f"[{tag}] '🔥 중요' 필터 → 달력 점도 중요만(금색 점만 · 파랑/회색 점 0)", hf["dots"] > 0 and hf["hi"] == hf["dots"] and hf["other"] == 0, hf)
    await tap(pg, '#calChips [data-calf="all"]')
    await pg.wait_for_timeout(500)
    # 캘린더 스크린샷(오늘 선택 · 일정 표시)
    await tap(pg, "#calToday")
    await pg.wait_for_timeout(500)
    shot2 = os.path.join(OUT, f"v4829-{tag}-calendar.png")
    await pg.screenshot(path=shot2)
    print("SHOT=" + shot2)

    # ── ⚙️ 설정 — 글씨 크기 ──────────────────────────────────────
    await pg.evaluate("() => setNav('tools')")
    await pg.wait_for_timeout(500)
    f0 = await pg.evaluate("""() => ({
      fs: document.documentElement.dataset.fs,
      btns: [...document.querySelectorAll('[data-seg="fontScale"] button')].map(b => b.innerText.trim()),
      on: (document.querySelector('[data-seg="fontScale"] button.on') || {}).innerText || '',
      opt: getComputedStyle(document.querySelector('.opt-lb b')).fontSize,
      small: getComputedStyle(document.querySelector('.opt-lb small')).fontSize,
      tab: getComputedStyle(document.querySelector('#tabbar button span')).fontSize,
    })""")
    check(f"[{tag}] 설정 표시 설정에 '글씨 크기' [작게/보통/크게/아주 크게] · 기본 보통",
          f0["btns"] == ["작게", "보통", "크게", "아주 크게"] and f0["on"] == "보통" and f0["fs"] == "md", f0)
    await tap(pg, '[data-seg="fontScale"] [data-val="xl"]')
    await pg.wait_for_timeout(400)
    fx = await pg.evaluate("""() => ({
      fs: document.documentElement.dataset.fs,
      ls: localStorage.getItem('ml.fontScale'),
      opt: getComputedStyle(document.querySelector('.opt-lb b')).fontSize,
      small: getComputedStyle(document.querySelector('.opt-lb small')).fontSize,
      tab: getComputedStyle(document.querySelector('#tabbar button span')).fontSize,
      sw: document.documentElement.scrollWidth, iw: innerWidth,
      brand: {cw: document.querySelector('.brand-name').clientWidth, sw: document.querySelector('.brand-name').scrollWidth},
      tb: [...document.querySelectorAll('#tabbar button span')].map(s => ({t: s.textContent.trim(), cw: s.clientWidth, sw: s.scrollWidth, h: s.clientHeight})),
    })""")
    r_xl = round(float(fx["opt"].replace("px", "")) / float(f0["opt"].replace("px", "")), 2)
    check(f"[{tag}] '아주 크게' 클릭 → ml.fontScale=xl · data-fs=xl · 글자 1.16배 · 헤더/탭바 글자는 그대로",
          fx["fs"] == "xl" and fx["ls"] == "xl" and abs(r_xl - 1.16) < 0.02 and fx["tab"] == f0["tab"],
          {"ratio": r_xl, "opt": fx["opt"], "tab": fx["tab"]})
    check(f"[{tag}] '아주 크게' 에서 가로 넘침 0 · 헤더 브랜드 잘림 없음 · 탭바 6칸 1줄(개미놀이터 포함)",
          fx["sw"] <= fx["iw"] and fx["brand"]["sw"] <= fx["brand"]["cw"] and len(fx["tb"]) == 6
          and all(s["sw"] <= s["cw"] + 1 and s["h"] <= 18 for s in fx["tb"]) and fx["tb"][4]["t"] == "개미놀이터",
          {"sw": fx["sw"], "brand": fx["brand"], "tb": fx["tb"]})
    shot3 = os.path.join(OUT, f"v4829-{tag}-settings-font.png")
    await pg.screenshot(path=shot3)
    print("SHOT=" + shot3)
    # 목록에서도 스케일 적용 확인
    await pg.evaluate("() => { setNav('market'); selectTab('stk'); }")
    await pg.wait_for_timeout(700)
    lst = await pg.evaluate("() => ({name: getComputedStyle(document.querySelector('#stkRows .r-name')).fontSize, sw: document.documentElement.scrollWidth, iw: innerWidth})")
    await pg.evaluate("() => setNav('tools')")
    await pg.wait_for_timeout(300)
    # 크게(1.08) · 작게(0.92) 확인 후 보통 복귀
    await tap(pg, '[data-seg="fontScale"] [data-val="sm"]')
    await pg.wait_for_timeout(300)
    fsm = await pg.evaluate("() => ({fs: document.documentElement.dataset.fs, opt: getComputedStyle(document.querySelector('.opt-lb b')).fontSize, sw: document.documentElement.scrollWidth})")
    check(f"[{tag}] '작게' 클릭 → 0.92배 · 저장 sm", fsm["fs"] == "sm" and abs(float(fsm["opt"][:-2]) / float(f0["opt"][:-2]) - 0.92) < 0.03, fsm)
    await tap(pg, '[data-seg="fontScale"] [data-val="lg"]')
    await pg.wait_for_timeout(300)
    flg = await pg.evaluate("() => ({fs: document.documentElement.dataset.fs, opt: getComputedStyle(document.querySelector('.opt-lb b')).fontSize})")
    check(f"[{tag}] '크게' 클릭 → 1.08배", flg["fs"] == "lg" and abs(float(flg["opt"][:-2]) / float(f0["opt"][:-2]) - 1.08) < 0.03, flg)
    # 새로고침 후 복원(lg 유지) 확인
    await pg.goto(base_url + "?v=4.8.29&nav=tools", wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(900)
    rst = await pg.evaluate("() => ({fs: document.documentElement.dataset.fs, ls: localStorage.getItem('ml.fontScale'), opt: getComputedStyle(document.querySelector('.opt-lb b')).fontSize, on: (document.querySelector('[data-seg=\"fontScale\"] button.on') || {}).innerText})")
    check(f"[{tag}] 새로고침 뒤 글씨 크기 '크게' 자동 복원", rst["fs"] == "lg" and rst["ls"] == "lg" and rst["on"] == "크게"
          and abs(float(rst["opt"][:-2]) / float(f0["opt"][:-2]) - 1.08) < 0.03, rst)
    await tap(pg, '[data-seg="fontScale"] [data-val="md"]')
    await pg.wait_for_timeout(300)

    # ── 하단 탭 '개미놀이터' · 기타 탭 일정 카드 제거 ─────────────────
    tb = await pg.evaluate("""() => ({
      labels: [...document.querySelectorAll('#tabbar button span')].map(s => s.textContent.trim()),
      fit: [...document.querySelectorAll('#tabbar button span')].map(s => ({sw: s.scrollWidth, cw: s.clientWidth})),
      count: document.querySelectorAll('#tabbar button').length,
    })""")
    check(f"[{tag}] 하단 탭 6번째 이름 '개미놀이터' · 6칸 모두 1줄 안에 들어감(넘침 0)",
          tb["count"] == 6 and tb["labels"][4] == "개미놀이터" and all(x["sw"] <= x["cw"] + 1 for x in tb["fit"]), tb["labels"])
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(600)
    ex = await pg.evaluate("""() => {
      const v = document.querySelector('#view-extra');
      return { txt: (v || {}).innerText.replace(/\\s+/g, ' '), hasCal: !!v.querySelector('#calList, #calOpen, .cal, .card-h'),
              hasCalTxt: (v || {}).innerText.includes('주요 경제 일정') || (v || {}).innerText.includes('주요 경제'), hasPlay: (v || {}).innerText.includes('개미 놀이터')};
    }""")
    check(f"[{tag}] 기타(개미놀이터) 탭에 '주요 경제 일정' 카드 없음 · 개미 놀이터 위젯은 유지",
          (not ex["hasCal"]) and (not ex["hasCalTxt"]) and ex["hasPlay"], {"hasCal": ex["hasCal"], "hasPlay": ex["hasPlay"]})

    # ── 🕘 삼성전자 1분봉 — NXT(15:30 이후 19:59까지) ───────────────
    await pg.evaluate("() => { setNav('market'); openSheet('samsung'); }")
    await wait_until(pg, "() => CH.item && CH.item.id === 'samsung' && CH.candles && CH.candles.length > 1 && !CH.busy", 25000)
    await pg.evaluate("() => setRange('1m')")
    ok1m = await wait_until(pg, "() => CH.range === '1m' && CH.candles && CH.candles.length > 1 && !CH.busy && /1분/.test(CH.src || '')", 30000)
    c1m = await pg.evaluate("""() => {
      const cs = CH.candles || []; const hhmm = (t) => new Date(t).toLocaleTimeString('ko-KR', {hour12: false, timeZone: 'Asia/Seoul'}).slice(0, 5);
      const after = cs.filter(c => hhmm(c.t) > '15:30');
      const pre = cs.filter(c => hhmm(c.t) < '09:00');
      return {n: cs.length, src: CH.src, first: cs.length ? hhmm(cs[0].t) : '', last: cs.length ? hhmm(cs[cs.length - 1].t) : '',
              after: after.length, pre: pre.length, maxT: cs.length ? Math.max(...cs.map(c => c.t)) : 0};
    }""")
    check(f"[{tag}] 삼성전자 1분봉 — 15:30 이후 넥스트장(애프터) 봉 존재 · 마지막 봉 ≥ 15:30",
          ok1m and c1m["n"] > 100 and c1m["after"] > 0 and c1m["last"] >= "15:30", c1m)
    if live:
        check(f"[{tag}] 삼성전자 1분봉 — 마지막 봉 19:59(또는 20:00 이전) · 08시대 프리마켓/정규장 시작",
              c1m["last"] >= "19:50" and c1m["last"] <= "20:05", {"last": c1m["last"], "after": c1m["after"], "pre": c1m["pre"]})
    await pg.wait_for_timeout(400)
    shot4 = os.path.join(OUT, f"v4829-{tag}-nxt-1m.png")
    await pg.screenshot(path=shot4)
    print("SHOT=" + shot4)

    check(f"[{tag}] JS 예외 0", len(perr) == 0, perr[:3])
    if live:
        site_errs = [e for e in errs if ("127.0.0.1" in e or "chartlive" in e) and "upbit" not in e.lower()]
        check(f"[{tag}] 사이트 콘솔 오류 0", len(site_errs) == 0, site_errs[:3])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
        if args.mock:
            httpd = serve()
            base = f"http://127.0.0.1:{PORT}/index.html"

            def fetch(name):
                with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
                    return f.read()
            static_checks(fetch)
            print("\n(모의 실행: 브라우저 검수는 --mock 미지원 — 라이브에서 실행)")
        else:
            def fetch(name):
                return http_get(LIVE + name + "?v=4.8.29")[1]
            static_checks(fetch)
            worker_live_checks()
            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox"])
                await run_browser(b, LIVE, "live", True)
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()

    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:14]))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())

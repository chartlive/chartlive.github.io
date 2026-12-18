#!/usr/bin/env python3
"""v4.8.27 검수 — 🧺 국내 ETF 탭 (워커 /etf/kr + 프론트 전용 뷰 + 기존 상세 시트 연결).

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4827.py --mock
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4827.py            # 라이브 실측

검수 항목
  A) 정적 — app.js v4.8.27 · CATS 국내 ETF · ETF_SORTS/ETF_TABS · /etf/kr · i18n 4개국어 ·
     index.html ?v=4.8.27 ×15 · manifest ?v=4.8.27 ×5 · sw.js ml-v4.8.27 · CSS .etfrow/.badge.etf ·
     워커 /etf/kr (etfItemList.nhn · euc-kr · 20초 캐시 · limit 1~200)
  B) 워커(라이브) — /etf/kr 기본(시총순 60) · sort=value/up/down · tab=4/6 · q(KODEX 200·kodex200·
     반도체·069500) · limit(0/999/200) · 잘못된 파라미터 폴백 · 단위(amonut 백만원→원/억원, marketSum 억원)를
     네이버 원문과 대조
  C) 브라우저(mock·live, 390×844) — 시장 → 🧺 국내 ETF 탭 → 정렬 칩(시총순/거래대금/상승률/하락률) ·
     분류 칩(전체/국내지수/업종·테마/파생·레버/해외/채권) · 검색 실시간 필터(KODEX 200 · 069500, 포커스 유지) ·
     행 필드(종목명·코드·현재가·등락폭/등락률·NAV·3개월·거래대금·시총) · KODEX 200(069500) 클릭 →
     상세 차트 시트(일봉·분봉 · ETF 지표 · 네이버 OHLC) · ⭐ 즐겨찾기 → 관심종목 탭 → 새로고침 후 유지
  D) i18n(mock) — ?lang=en → 탭 'Korean ETFs' · 정렬 'Market cap' · 분류 'Sector · Theme'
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
ETF_NAVER = "https://finance.naver.com/api/sise/etfItemList.nhn?etfType=0&targetColumn=market_sum&sortOrder=desc"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8799

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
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


def http_get(url, ua=UA, timeout=40, headers=None):
    h = {"User-Agent": ua, "Cache-Control": "no-cache"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, f.read().decode("utf-8", "replace")


def http_get_json(url, timeout=40):
    st, t = http_get(url, timeout=timeout, headers={"Origin": "https://chartlive.github.io"})
    return st, json.loads(t)


# ── mock ETF 데이터 (탭 1·2·3·4·5·6·7 골고루 · 정렬/검색 확인용) ───────────────
# amonut = 백만원 · marketSum = 억원 (네이버 원문과 같은 단위)
MOCK_ETFS = [
    ("069500", "KODEX 200", 1, 80075, -145, -0.18, 80235.0, -24.4135, 17582990, 1414371, 209756),
    ("102110", "TIGER 200", 1, 79765, -120, -0.15, 79910.0, -24.0, 9000000, 700000, 95000),
    ("122630", "KODEX 레버리지", 3, 53455, 320, 0.60, 53400.0, -41.2, 23000000, 1242192, 37312),
    ("114800", "KODEX 인버스", 3, 6120, -35, -0.57, 6118.0, 12.4, 15000000, 1020903, 21000),
    ("396500", "TIGER 반도체TOP10", 2, 25615, 410, 1.63, 25500.0, 6.4, 9000000, 255523, 65318),
    ("091160", "KODEX 반도체", 2, 34500, 120, 0.35, 34410.0, 4.1, 3000000, 98000, 25000),
    ("412560", "TIGER BBIG레버리지", 2, 1223, 9, 0.74, 1222.0, -22.8227, 3721, 4, 9),
    ("360750", "TIGER 미국S&P500", 4, 23790, 360, 1.54, 23973.0, -9.8641, 32332583, 771201, 205403),
    ("133690", "TIGER 미국나스닥100", 4, 160750, 2485, 1.57, 162844.0, -11.1059, 2353910, 379469, 114534),
    ("379800", "KODEX 미국S&P500", 4, 21575, 340, 1.60, 21731.0, -9.9189, 29307543, 633926, 102913),
    ("381170", "TIGER 미국필라델피아반도체나스닥", 4, 12345, -120, -0.96, 12300.0, 2.22, 800000, 30000, 12000),
    ("411060", "ACE KRX금현물", 5, 22150, 15, 0.07, 22100.0, 14.5, 600000, 10578, 32915),
    ("459580", "KODEX CD금리액티브(합성)", 6, 1075135, 75, 0.01, 1075500.0, 3.21, 250000, 244328, 62844),
    ("488770", "KODEX 머니마켓액티브", 7, 102755, 20, 0.02, 102758.0, 0.9402, 781645, 80316, 119922),
    ("091170", "KODEX 배당", 2, 15400, -50, -0.32, 15420.0, 1.11, 120000, 9000, 7000),
]


def mock_shape(row):
    code, name, tab, price, diff, pct, nav, r3m, vol, amonut, cap = row
    val = amonut * 1_000_000

    def won(v):
        if v >= 1e12:
            jo = int(v // 1e12)
            eok = round((v % 1e12) / 1e8)
            return f"{jo}조" + (f" {eok:,}억" if eok else "")
        if v >= 1e8:
            return f"{round(v / 1e8):,}억"
        return f"{v:,}"

    return {"code": code, "name": name, "tab": tab, "price": price, "diff": diff, "pct": pct,
            "nav": nav, "r3m": r3m, "vol": vol, "val": val, "valEok": amonut / 100,
            "valText": won(val), "cap": cap, "capText": won(cap * 1e8)}


def mock_etf(query):
    items = [mock_shape(r) for r in MOCK_ETFS]
    counts = {"all": len(items)}
    for t in range(1, 8):
        counts[str(t)] = sum(1 for x in items if x["tab"] == t)
    try:
        tab = int((query.get("tab") or ["0"])[0])
    except ValueError:
        tab = 0
    if tab < 0 or tab > 7:
        tab = 0
    q = (query.get("q") or [""])[0].strip()
    qq = q.lower()
    qn = re.sub(r"\s+", "", qq)
    out = []
    for x in items:
        if tab and x["tab"] != tab:
            continue
        if qq and not (qq in x["name"].lower() or (qn and qn in re.sub(r"\s+", "", x["name"].lower())) or qq in x["code"]):
            continue
        out.append(x)
    sort = (query.get("sort") or ["cap"])[0]
    if sort == "value":
        out.sort(key=lambda a: (-a["val"], -a["cap"]))
    elif sort == "up":
        out.sort(key=lambda a: (-a["pct"], -a["cap"]))
    elif sort == "down":
        out.sort(key=lambda a: (a["pct"], -a["cap"]))
    else:
        sort = "cap"
        out.sort(key=lambda a: (-a["cap"], -a["val"]))
    try:
        lim = int((query.get("limit") or ["60"])[0])
    except ValueError:
        lim = 60
    lim = 60 if lim <= 0 else min(200, lim)
    return {"ok": True, "src": "mock", "ts": int(time.time() * 1000), "dataTs": int(time.time() * 1000),
            "unit": {"val": "원", "cap": "억원"}, "sort": sort, "tab": tab, "q": q, "limit": lim,
            "total": counts["all"], "matched": len(out), "counts": counts, "items": out[:lim]}


async def static_checks(fetch):
    app = fetch("app.js")
    check("app.js VERSION v4.8.27", "const VERSION = 'v4.8.27';" in app)
    check("CATS 에 국내 ETF(🧺) 추가 (semi 옆)",
          "{ id: 'etf',   label: '국내 ETF', icon: '🧺' }" in app)
    check("ETF_SORTS — 시총순/거래대금/상승률/하락률",
          all(x in app for x in ("['cap', '시총순']", "['value', '거래대금']", "['up', '상승률']", "['down', '하락률']")))
    check("ETF_TABS — 전체(0)/국내지수(1)/업종·테마(2)/파생·레버(3)/해외(4)/채권(6)",
          all(x in app for x in ("['0', '전체']", "['1', '국내지수']", "['2', '업종·테마']",
                                  "['3', '파생·레버']", "['4', '해외']", "['6', '채권']")))
    check("프론트가 워커 /etf/kr 호출 · sort/tab/q/limit 쿼리",
          "'/etf/kr?sort='" in app and "&tab=" in app and "'&q='" in app and "&limit=" in app)
    check("임시 ETF 객체 id etf_<코드> · src nstk · badge ETF · mk KR",
          "const id = 'etf_' + code;" in app and "badge: 'ETF'" in app and "src: 'nstk'" in app)
    check("renderEtfList · etfRowHtml · etfPaintView · applyEtfList · loadEtfKr 존재",
          all(x in app for x in ("function renderEtfList(", "function etfRowHtml(", "function etfPaintView(",
                                  "function applyEtfList(", "async function loadEtfKr(")))
    check("행 지표 — NAV · 3개월 · 거래대금 · 시총",
          all(x in app for x in ("NAV <b>", "3개월 <b", "거래대금 <b>", "시총 <b>")))
    check("검색 인풋 placeholder 예시(KODEX, TIGER, S&P, 반도체, 배당)",
          "ETF 이름·코드 검색 (예: KODEX, TIGER, S&P, 반도체, 배당)" in app)
    check("상세 시트 연결 — openSheet(el.dataset.id) · ETF 지표(NAV/3개월 수익률/거래대금/시총/분류)",
          "el.onclick = () => openSheet(el.dataset.id);" in app
          and "if (it.cat === 'etf' && etfAll.meta[it.id])" in app and "add('3개월 수익률'" in app)
    check("⭐ 즐겨찾기 — toggleWatch → etfPersistWatch · init → etfRestoreWatch",
          "etfPersistWatch();" in app and "etfRestoreWatch();" in app and "ETF_WATCH_KEY = 'ml.etf.watch.1'" in app)
    check("applyNaver · itemById 가 etfAll(codeId/reg) 를 해석",
          "etfAll.codeId[code] || ('kx:' + code)" in app and "etfAll.reg[id] || null" in app)
    check("보안 — 검색어·이름 escHtml 로 출력", "escHtml(nm(it))" in app and "escHtml(q)" in app)

    idx = fetch("index.html")
    check("index.html ?v=4.8.27 ×15 · 옛 ?v=4.8.26 없음",
          idx.count("?v=4.8.27") == 15 and "?v=4.8.26" not in idx, idx.count("?v=4.8.27"))
    sw = fetch("sw.js")
    check("sw.js VERSION ml-v4.8.27", "const VERSION = 'ml-v4.8.27';" in sw)
    man = fetch("manifest.webmanifest")
    check("manifest ?v=4.8.27 ×5", man.count("?v=4.8.27") == 5, man.count("?v=4.8.27"))

    i18n = fetch("i18n-data.js")
    check("i18n-data.js — 국내 ETF 4개국어",
          "['국내 ETF', 'Korean ETFs', '韩国ETF', '韓国ETF']" in i18n)
    check("i18n-data.js — 시총순/상승률/하락률/국내지수/업종·테마/파생·레버/채권 라벨 4개국어",
          all(x in i18n for x in ("['시총순', 'Market cap'", "['상승률', 'Top gainers'", "['하락률', 'Top losers'",
                                   "['국내지수', 'Domestic index'", "['업종·테마', 'Sector · Theme'",
                                   "['파생·레버', 'Derivatives · Leverage'", "['3개월 수익률', '3-month return'")))
    check("i18n-data.js — 검색 placeholder·로딩·빈결과·안내 문구",
          all(x in i18n for x in ("ETF 이름·코드 검색 (예: KODEX", "ETF 목록을 불러오는 중…", "찾는 ETF가 없어요.")))

    css = fetch("styles.css")
    check("CSS .row.etfrow · .badge.etf · .etfbar · .etf-s · .etfsearch",
          all(x in css for x in (".row.etfrow", ".badge.etf", ".etfbar", ".etf-s", ".etfsearch")))

    wk = fetch("worker/index.js")
    check("워커 — /etf/kr 라우트 · etfItemList.nhn · euc-kr · 20초 캐시 · limit 1~200",
          "p === '/etf/kr'" in wk and "etfItemList.nhn?etfType=0" in wk and "TextDecoder('euc-kr')" in wk
          and "ETF_TTL_MS = 20000" in wk and "ETF_LIMIT_MAX = 200" in wk and "ETF_LIMIT_DEF = 60" in wk)
    check("워커 — 백만원→원/억원 · 억원→원 텍스트 변환(wonText) · health feats etf/kr",
          "const val = Math.round(amonutM * 1e6);" in wk and "valEok: Math.round(amonutM) / 100" in wk
          and "capText: wonText(capEok * 1e8)" in wk and "'etf/kr'" in wk)


def worker_live_checks():
    # ① 기본 — 시총순 · 60행 · 전체 1,199종
    try:
        _, j = http_get_json(WORKER + "/etf/kr")
        it = j.get("items") or []
        check("워커 /etf/kr 기본 → ok · total 1,000+ · limit 60행 · sort cap · tab 0",
              j.get("ok") and j.get("sort") == "cap" and j.get("tab") == 0 and j.get("limit") == 60
              and len(it) == 60 and j.get("total", 0) >= 1000,
              {"total": j.get("total"), "n": len(it), "first": it[0] if it else None})
        check("시총순 정렬(cap 내림차순) · 첫 행 KODEX 200(069500)",
              all(it[i]["cap"] >= it[i + 1]["cap"] for i in range(len(it) - 1))
              and it[0]["code"] == "069500" and it[0]["name"] == "KODEX 200",
              it[0] if it else None)
        need = ("code", "name", "tab", "price", "diff", "pct", "nav", "r3m", "vol", "val", "cap")
        check("행 필드 11종 — code·name·tab·price·diff·pct·nav·r3m·vol·val·cap (+valText·capText)",
              all(k in it[0] for k in need) and "valText" in it[0] and "capText" in it[0], sorted(it[0].keys()))
        c = j.get("counts") or {}
        check("분류 카운트 — all = 1..7 합계",
              c.get("all") == sum(int(c.get(str(t), 0)) for t in range(1, 8)) and c.get("all") == j.get("total"), c)
    except Exception as e:
        check("워커 /etf/kr 기본", False, str(e))
        return
    # ② 단위 — 네이버 원문과 대조 (amonut 백만원 → val 원 / valEok 억원, marketSum 억원 → cap)
    try:
        req = urllib.request.Request(ETF_NAVER, headers={"User-Agent": UA, "Referer": "https://finance.naver.com/"})
        raw = urllib.request.urlopen(req, timeout=30).read()
        try:
            rj = json.loads(raw.decode("utf-8"))
        except UnicodeDecodeError:
            rj = json.loads(raw.decode("euc-kr"))
        rl = rj["result"]["etfItemList"]
        src = next(x for x in rl if x["itemcode"] == "069500")
        _, j = http_get_json(WORKER + "/etf/kr?q=069500")
        x = j["items"][0]
        check("단위 — amonut(백만원)×1e6 = val(원) · valEok = amonut/100(억원)",
              x["val"] == src["amonut"] * 1_000_000 and abs(x["valEok"] - src["amonut"] / 100) < 0.01,
              {"naver_amonut": src["amonut"], "val": x["val"], "valEok": x["valEok"]})
        check("단위 — marketSum(억원) = cap 그대로 (KODEX 200 시총 ~20.9조)",
              x["cap"] == src["marketSum"] and "조" in x["capText"],
              {"marketSum": src["marketSum"], "cap": x["cap"], "capText": x["capText"], "valText": x["valText"]})
        check("단위 — NAV·3개월 수익률·등락·거래량 원문 일치",
              abs(x["nav"] - src["nav"]) < 0.01 and abs(x["r3m"] - src["threeMonthEarnRate"]) < 0.01
              and x["price"] == src["nowVal"] and abs(x["pct"] - src["changeRate"]) < 0.01
              and x["vol"] == src["quant"],
              {"nav": x["nav"], "r3m": x["r3m"], "price": x["price"], "pct": x["pct"]})
        check("라벨 — valText '1조 4,144억' 꼴(조·억) · capText '20조 9,756억' 꼴",
              re.match(r"^\d+(조( \d{1,3}(,\d{3})*억)?|,\d{3}억|억)$", x["valText"]) is not None
              and re.match(r"^\d+(조( \d{1,3}(,\d{3})*억)?|,\d{3}억|억)$", x["capText"]) is not None,
              [x["valText"], x["capText"]])
    except Exception as e:
        check("워커 단위 대조", False, str(e))
    # ③ 정렬
    for s, key, cmp_ok in (("value", "val", lambda a, b: a >= b), ("up", "pct", lambda a, b: a >= b),
                           ("down", "pct", lambda a, b: a <= b)):
        try:
            _, j = http_get_json(WORKER + f"/etf/kr?sort={s}&limit=60")
            it = j["items"]
            check(f"sort={s} → {key} {'내림' if s != 'down' else '오름'}차순 60행",
                  j.get("sort") == s and len(it) == 60
                  and all(cmp_ok(it[i][key], it[i + 1][key]) for i in range(len(it) - 1)),
                  {"first": (it[0]["name"], it[0][key]), "last": (it[-1]["name"], it[-1][key])})
        except Exception as e:
            check(f"sort={s}", False, str(e))
    # ④ 분류 필터
    for t, lb in ((4, "해외"), (6, "채권"), (1, "국내지수")):
        try:
            _, j = http_get_json(WORKER + f"/etf/kr?tab={t}&limit=200")
            it = j["items"]
            check(f"tab={t}({lb}) → 전 행 tab {t} · matched == counts[{t}]",
                  len(it) > 0 and all(x["tab"] == t for x in it) and j["matched"] == j["counts"][str(t)],
                  {"n": len(it), "matched": j["matched"], "first": it[0]["name"] if it else None})
        except Exception as e:
            check(f"tab={t}", False, str(e))
    # ⑤ 검색
    try:
        _, j1 = http_get_json(WORKER + "/etf/kr?q=" + urllib.parse.quote("KODEX 200"))
        _, j2 = http_get_json(WORKER + "/etf/kr?q=kodex200")
        check("q='KODEX 200' · q='kodex200'(공백 무시) 둘 다 같은 결과 · 행에 KODEX 200 포함",
              j1["matched"] >= 1 and j1["matched"] == j2["matched"]
              and all(("kodex 200" in x["name"].lower()) or ("kodex200" in x["name"].lower().replace(" ", "")) or "kodex 200" in x["name"].lower() for x in j1["items"])
              and any(x["code"] == "069500" for x in j1["items"]),
              {"n": j1["matched"], "first3": [x["name"] for x in j1["items"][:3]]})
        _, j3 = http_get_json(WORKER + "/etf/kr?q=" + urllib.parse.quote("반도체") + "&limit=200")
        check("q='반도체' → 전 행 이름에 '반도체' 포함",
              j3["matched"] >= 10 and all("반도체" in x["name"] for x in j3["items"]),
              {"n": j3["matched"], "first3": [x["name"] for x in j3["items"][:3]]})
        _, j4 = http_get_json(WORKER + "/etf/kr?q=069500")
        check("q='069500'(코드) → 1행 KODEX 200",
              j4["matched"] == 1 and j4["items"][0]["code"] == "069500" and j4["items"][0]["name"] == "KODEX 200",
              {"n": j4["matched"], "name": j4["items"][0]["name"]})
        _, j5 = http_get_json(WORKER + "/etf/kr?q=" + urllib.parse.quote("S&P") + "&limit=200")
        check("q='S&P' → 전 행 S&P 포함(대소문자 무시)",
              j5["matched"] >= 20 and all("s&p" in x["name"].lower() for x in j5["items"]),
              {"n": j5["matched"], "first3": [x["name"] for x in j5["items"][:3]]})
    except Exception as e:
        check("워커 검색 q", False, str(e))
    # ⑥ limit · 잘못된 파라미터
    try:
        _, a = http_get_json(WORKER + "/etf/kr?limit=200")
        _, b = http_get_json(WORKER + "/etf/kr?limit=999")
        _, c = http_get_json(WORKER + "/etf/kr?limit=0")
        _, d = http_get_json(WORKER + "/etf/kr?limit=abc")
        check("limit — 200 요청 200행 · 999 → 200 · 0/abc → 60",
              len(a["items"]) == 200 and a["limit"] == 200 and len(b["items"]) == 200 and b["limit"] == 200
              and len(c["items"]) == 60 and c["limit"] == 60 and len(d["items"]) == 60 and d["limit"] == 60,
              {"a": (len(a["items"]), a["limit"]), "b": (len(b["items"]), b["limit"]), "c": c["limit"], "d": d["limit"]})
        _, e = http_get_json(WORKER + "/etf/kr?sort=weird&tab=9")
        check("잘못된 sort/tab → cap/0 폴백",
              e["sort"] == "cap" and e["tab"] == 0 and len(e["items"]) == 60, {"sort": e["sort"], "tab": e["tab"]})
        _, h = http_get_json(WORKER + "/health")
        check("워커 /health feats 에 etf/kr 포함", "etf/kr" in (h.get("feats") or []), h.get("feats"))
    except Exception as e:
        check("워커 limit/폴백", False, str(e))


async def run_browser(browser, base_url, tag, live=False):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
    pg = await ctx.new_page()
    errs, perr, reqs = [], [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    pg.on("request", lambda r: reqs.append(r.url))

    async def mock_etf_route(route):
        u = route.request.url
        q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
        await route.fulfill(status=200, content_type="application/json",
                            headers={"access-control-allow-origin": "*"},
                            body=json.dumps(mock_etf(q), ensure_ascii=False))

    if not live:
        await pg.route("**/etf/kr*", mock_etf_route)

    await pg.goto(base_url + "?v=4.8.27", wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(1200)
    ver = await pg.evaluate("() => VERSION")
    check(f"[{tag}] 앱 VERSION v4.8.27", ver == "v4.8.27", ver)

    # ── 시장 → 🧺 국내 ETF 탭 ─────────────────────────────────────────
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(300)
    tab_exists = await pg.evaluate("() => [...document.querySelectorAll('#tabs .tab')].map(b => b.dataset.tab)")
    check(f"[{tag}] 상단 카테고리 탭에 etf(🧺 국내 ETF) 포함", "etf" in tab_exists, tab_exists)
    nreq0 = len(reqs)
    await tap(pg, '#tabs [data-tab="etf"]')
    ok = await wait_until(pg, "() => document.querySelectorAll('#etfRows .etfrow').length > 0", 30000)
    check(f"[{tag}] 국내 ETF 탭 클릭 → ETF 행 표시", ok,
          await pg.evaluate("() => document.querySelectorAll('#etfRows .etfrow').length"))
    if not ok:
        await ctx.close()
        return
    got_req = any("/etf/kr" in u and "sort=cap" in u and "tab=0" in u and "limit=60" in u for u in reqs[nreq0:])
    check(f"[{tag}] /etf/kr?sort=cap&tab=0&limit=60 호출", got_req,
          [u for u in reqs[nreq0:] if "/etf/kr" in u][:2])
    st = await pg.evaluate("""() => ({
      tabOn: (document.querySelector('#tabs .tab.on') || {}).innerText || '',
      sorts: [...document.querySelectorAll('#etfSortBar .cchip')].map(b => b.innerText.trim()),
      sortOn: (document.querySelector('#etfSortBar .cchip.on') || {}).innerText || '',
      tabs: [...document.querySelectorAll('#etfTabBar .cchip')].map(b => b.innerText.replace(/\\s+/g, ' ').trim()),
      tabOnChip: (document.querySelector('#etfTabBar .cchip.on') || {}).innerText.replace(/\\s+/g, ' ').trim(),
      sec: (document.querySelector('#etfSec') || {}).innerText.replace(/\\s+/g, ' ').trim(),
      n: document.querySelectorAll('#etfRows .etfrow').length,
      first: document.querySelector('#etfRows .etfrow').innerText.replace(/\\s+/g, ' ').trim(),
      ph: (document.querySelector('#etfQ') || {}).getAttribute('placeholder') || '',
      orderHidden: (document.querySelector('#orderToggle') || {}).hidden,
      tabsNames: [...document.querySelectorAll('#etfTabBar .cchip')].map(b => b.childNodes[0].textContent.trim()),
    })""")
    check(f"[{tag}] 탭 on '🧺 국내 ETF' · 정렬 칩 [시총순/거래대금/상승률/하락률] (시총순 on)",
          ("국내 ETF" in st["tabOn"]) and st["sorts"] == ["시총순", "거래대금", "상승률", "하락률"] and st["sortOn"] == "시총순",
          {"on": st["tabOn"], "sorts": st["sorts"], "sortOn": st["sortOn"]})
    check(f"[{tag}] 분류 칩 [전체/국내지수/업종·테마/파생·레버/해외/채권] · 전체 on · 카운트",
          st["tabsNames"] == ["전체", "국내지수", "업종·테마", "파생·레버", "해외", "채권"]
          and st["tabOnChip"].startswith("전체") and re.search(r"전체 \d", st["tabOnChip"]) is not None,
          st["tabs"])
    check(f"[{tag}] 검색 인풋 placeholder (KODEX, TIGER, S&P, 반도체, 배당)",
          "KODEX" in st["ph"] and "TIGER" in st["ph"] and "반도체" in st["ph"] and "배당" in st["ph"], st["ph"])
    check(f"[{tag}] 순서 편집 버튼 숨김(ETF 탭 전용 정렬 칩)", st["orderHidden"] is True)
    check(f"[{tag}] 첫 행 = KODEX 200 · 코드 069500 · NAV · 3개월 · 거래대금 · 시총 · 현재가원 · 등락률%",
          "KODEX 200" in st["first"] and "069500" in st["first"] and "국내지수" in st["first"]
          and "NAV" in st["first"] and "3개월" in st["first"] and "%" in st["first"]
          and "거래대금" in st["first"] and "시총" in st["first"] and "원" in st["first"]
          and re.search(r"[▲▼]", st["first"]) is not None,
          st["first"][:160])
    check(f"[{tag}] 행 수 {'60' if live else len(MOCK_ETFS)} · 머리글 '국내 ETF · 시총순' + 카운트",
          st["n"] == (60 if live else len(MOCK_ETFS)) and "국내 ETF · 시총순" in st["sec"]
          and (("/" in st["sec"]) if live else (str(len(MOCK_ETFS)) in st["sec"])),
          {"n": st["n"], "sec": st["sec"]})
    if live:
        check(f"[{tag}] 전체 1,199종 안내(상위 60 / 전체 1,199)", "1,199" in st["sec"], st["sec"])

    # 시총순 정렬 확인
    caps = await pg.evaluate("() => etfAll.items.map(x => (etfAll.meta[x.id] || {}).cap)")
    check(f"[{tag}] 시총순 = cap 내림차순", all(caps[i] >= caps[i + 1] for i in range(len(caps) - 1)), caps[:4])
    # 첫 화면 스크린샷 (시총순·전체)
    await pg.wait_for_timeout(400)
    shot1 = os.path.join(OUT, f"v4827-{tag}-etf-list.png")
    await pg.screenshot(path=shot1)
    print("SHOT=" + shot1)

    # ── 정렬: 거래대금 ──────────────────────────────────────────────
    nreq1 = len(reqs)
    await tap(pg, '#etfSortBar [data-etfsort="value"]')
    got = await wait_until(pg, "() => etfAll.sig.startsWith('value|') && !etfAll.busy && document.querySelectorAll('#etfRows .etfrow').length > 0", 15000)
    sent = any("/etf/kr" in u and "sort=value" in u for u in reqs[nreq1:])
    vals = await pg.evaluate("() => etfAll.items.map(x => (etfAll.meta[x.id] || {}).val)")
    check(f"[{tag}] 거래대금 칩 → sort=value 요청 · 거래대금(val) 내림차순",
          got and sent and all(vals[i] >= vals[i + 1] for i in range(len(vals) - 1)),
          {"sent": sent, "first": await pg.evaluate("() => document.querySelector('#etfRows .etfrow').innerText.replace(/\\s+/g,' ').slice(0, 80)")})

    # ── 정렬: 상승률 ────────────────────────────────────────────────
    nreq2 = len(reqs)
    await tap(pg, '#etfSortBar [data-etfsort="up"]')
    got = await wait_until(pg, "() => etfAll.sig.startsWith('up|') && !etfAll.busy && document.querySelectorAll('#etfRows .etfrow').length > 0", 15000)
    sent = any("/etf/kr" in u and "sort=up" in u for u in reqs[nreq2:])
    pcts = await pg.evaluate("() => etfAll.items.map(x => (state.quotes[x.id] || {}).pc)")
    first_up = await pg.evaluate("() => document.querySelector('#etfRows .etfrow').innerText.replace(/\\s+/g,' ').trim()")
    check(f"[{tag}] 상승률 칩 → sort=up 요청 · pct 내림차순 · 첫 행 +%",
          got and sent and all(pcts[i] >= pcts[i + 1] for i in range(len(pcts) - 1)) and "+" in first_up,
          {"sent": sent, "first": first_up[:120], "pct0": pcts[0]})

    # ── 정렬: 하락률 ────────────────────────────────────────────────
    nreq3 = len(reqs)
    await tap(pg, '#etfSortBar [data-etfsort="down"]')
    got = await wait_until(pg, "() => etfAll.sig.startsWith('down|') && !etfAll.busy && document.querySelectorAll('#etfRows .etfrow').length > 0", 15000)
    sent = any("/etf/kr" in u and "sort=down" in u for u in reqs[nreq3:])
    pcts = await pg.evaluate("() => etfAll.items.map(x => (state.quotes[x.id] || {}).pc)")
    check(f"[{tag}] 하락률 칩 → sort=down 요청 · pct 오름차순",
          got and sent and all(pcts[i] <= pcts[i + 1] for i in range(len(pcts) - 1)),
          {"sent": sent, "pct0": pcts[0] if pcts else None})

    # ── 분류: 해외 ──────────────────────────────────────────────────
    nreq4 = len(reqs)
    await tap(pg, '#etfTabBar [data-etftab="4"]')
    got = await wait_until(pg, "() => etfAll.sig.startsWith('down|4|') && !etfAll.busy && document.querySelectorAll('#etfRows .etfrow').length > 0", 15000)
    sent = any("/etf/kr" in u and "tab=4" in u for u in reqs[nreq4:])
    cats = await pg.evaluate("() => [...document.querySelectorAll('#etfRows .etf-cat')].map(e => e.textContent.trim())")
    tabs_ = await pg.evaluate("() => etfAll.items.map(x => x.etfTab)")
    check(f"[{tag}] 해외 칩 → tab=4 요청 · 전 행 분류 '해외'",
          got and sent and len(cats) > 0 and all(c == "해외" for c in cats) and all(t == 4 for t in tabs_),
          {"sent": sent, "n": len(cats), "cats": sorted(set(cats))})

    # ── 분류: 채권 ──────────────────────────────────────────────────
    nreq5 = len(reqs)
    await tap(pg, '#etfTabBar [data-etftab="6"]')
    got = await wait_until(pg, "() => etfAll.sig.startsWith('down|6|') && !etfAll.busy && document.querySelectorAll('#etfRows .etfrow').length > 0", 15000)
    sent = any("/etf/kr" in u and "tab=6" in u for u in reqs[nreq5:])
    cats = await pg.evaluate("() => [...document.querySelectorAll('#etfRows .etf-cat')].map(e => e.textContent.trim())")
    tabs_ = await pg.evaluate("() => etfAll.items.map(x => x.etfTab)")
    check(f"[{tag}] 채권 칩 → tab=6 요청 · 전 행 분류 '채권'",
          got and sent and len(cats) > 0 and all(c == "채권" for c in cats) and all(t == 6 for t in tabs_),
          {"sent": sent, "n": len(cats), "cats": sorted(set(cats))})

    # ── 검색: 전체 + 시총순 복귀 후 KODEX 200 ──────────────────────────
    await tap(pg, '#etfTabBar [data-etftab="0"]')
    await wait_until(pg, "() => etfAll.sig.startsWith('down|0|') && !etfAll.busy", 15000)
    await tap(pg, '#etfSortBar [data-etfsort="cap"]')
    await wait_until(pg, "() => etfAll.sig.startsWith('cap|0|') && !etfAll.busy && document.querySelectorAll('#etfRows .etfrow').length > 0", 15000)
    nreq6 = len(reqs)
    await pg.fill("#etfQ", "KODEX 200")
    got = await wait_until(pg, "() => etfAll.sig === 'cap|0|KODEX 200' && !etfAll.busy && document.querySelectorAll('#etfRows .etfrow').length > 0", 15000)
    sent = any("/etf/kr" in u and "q=KODEX%20200" in u for u in reqs[nreq6:])
    sr = await pg.evaluate("""() => ({
      n: document.querySelectorAll('#etfRows .etfrow').length,
      names: [...document.querySelectorAll('#etfRows .r-name')].map(e => e.textContent.trim()),
      codes: [...document.querySelectorAll('#etfRows .r-tk')].map(e => e.textContent.trim()),
      focused: document.activeElement && document.activeElement.id,
      val: (document.querySelector('#etfQ') || {}).value,
      sec: (document.querySelector('#etfSec') || {}).innerText.replace(/\\s+/g, ' ').trim(),
    })""")
    check(f"[{tag}] 검색 'KODEX 200' → q=KODEX%20200 요청 · 일치 행만 · 입력 포커스 유지",
          got and sent and sr["n"] >= 1 and all("kodex 200" in n.lower() for n in sr["names"])
          and sr["focused"] == "etfQ" and sr["val"] == "KODEX 200",
          {"sent": sent, "n": sr["n"], "first": sr["names"][:3], "focused": sr["focused"]})
    if live:
        check(f"[{tag}] 검색 'KODEX 200' → 14건 · 069500(KODEX 200) 포함 · 헤더에 검색어",
              sr["n"] == 14 and "069500" in sr["codes"] and "KODEX 200" in sr["sec"], {"n": sr["n"], "sec": sr["sec"]})
    else:
        check(f"[{tag}] 검색 'KODEX 200' → mock 1건 · 헤더에 검색어",
              sr["n"] == 1 and "KODEX 200" in sr["sec"], {"n": sr["n"], "sec": sr["sec"]})

    # 코드 검색
    nreq7 = len(reqs)
    await pg.fill("#etfQ", "069500")
    got = await wait_until(pg, "() => etfAll.sig === 'cap|0|069500' && !etfAll.busy && document.querySelectorAll('#etfRows .etfrow').length > 0", 15000)
    sr2 = await pg.evaluate("() => ({n: document.querySelectorAll('#etfRows .etfrow').length, names: [...document.querySelectorAll('#etfRows .r-name')].map(e => e.textContent.trim()), codes: [...document.querySelectorAll('#etfRows .r-tk')].map(e => e.textContent.trim())})")
    check(f"[{tag}] 코드 검색 '069500' → 1행 KODEX 200",
          got and sr2["n"] == 1 and sr2["names"][0] == "KODEX 200" and sr2["codes"][0] == "069500",
          {"n": sr2["n"], "names": sr2["names"]})

    # 지우기 버튼 → 전체 복귀
    await tap(pg, "#etfQClear")
    got = await wait_until(pg, "() => etfAll.sig === 'cap|0|' && !etfAll.busy && document.querySelectorAll('#etfRows .etfrow').length >= 14", 15000)
    check(f"[{tag}] 검색 지우기(✕) → 전체 목록 복귀", got,
          await pg.evaluate("() => document.querySelectorAll('#etfRows .etfrow').length"))

    # ── KODEX 200(069500) 클릭 → 상세 차트 시트 ─────────────────────────
    row_sel = '#etfRows .etfrow[data-id="etf_069500"]'
    found = await pg.evaluate("(s) => !!document.querySelector(s)", row_sel)
    check(f"[{tag}] 목록에 etf_069500(KODEX 200) 행 존재", found)
    if found:
        await pg.evaluate("(s) => document.querySelector(s).scrollIntoView({ block: 'center' })", row_sel)
        await pg.wait_for_timeout(150)
        await tap(pg, row_sel)
        opened = await wait_until(pg, "() => { const s = document.querySelector('#sheet'); return s && !s.hidden && s.classList.contains('open'); }", 8000)
        await wait_until(pg, "() => { const e = document.querySelector('#dStats'); return !!(e && e.innerText.trim().length); }", 8000)
        sh = await pg.evaluate("""() => ({
          id: CH.item && CH.item.id, src: CH.item && CH.item.src, cat: CH.item && CH.item.cat,
          badge: CH.item && CH.item.badge, key: CH.item && CH.item.key,
          head: (document.querySelector('#sheetScroll .d-head') || {}).innerText.replace(/\\s+/g, ' ').trim(),
          px: (document.querySelector('#dPrice') || {}).innerText.replace(/\\s+/g, ' ').trim(),
          stats: (document.querySelector('#dStats') || {}).innerText.replace(/\\s+/g, ' ').trim(),
          note: (document.querySelector('#dNote') || {}).innerText.replace(/\\s+/g, ' ').trim(),
          range: CH.range, candle0: CH.candles ? CH.candles.length : 0, csrc: CH.src || '',
        })""")
        check(f"[{tag}] KODEX 200 클릭 → 상세 시트 열림 · 헤더 'KODEX 200' + ETF 배지 + 069500",
              opened and sh["id"] == "etf_069500" and "KODEX 200" in sh["head"] and "ETF" in sh["head"] and "069500" in sh["head"],
              {"open": opened, "head": sh["head"]})
        check(f"[{tag}] 시트 상세 지표 — NAV · 3개월 수익률 · 거래대금 · 시총 · 분류",
              all(k in sh["stats"] for k in ("NAV", "3개월 수익률", "거래대금", "시총", "분류")),
              sh["stats"][:200])
        check(f"[{tag}] 현재가 '80,075원' 형태 · 등락률 % 표시",
              "원" in sh["px"] and "%" in sh["px"], sh["px"][:80])
        # 일봉 차트 로딩
        chart_ok = await wait_until(pg, "() => CH.item && CH.item.id === 'etf_069500' && CH.candles && CH.candles.length > 1 && !CH.busy", 20000)
        ch = await pg.evaluate("() => ({n: CH.candles.length, src: CH.src || '', range: CH.range, err: state.lastChartErr || '', lineOnly: !!CH.lineOnly})")
        check(f"[{tag}] 일봉 차트 — 네이버 OHLC 봉(candles > 1)",
              chart_ok and ch["n"] > 1 and "네이버" in ch["src"], ch)
        if live:
            check(f"[{tag}] 일봉 차트 — 실제 OHLC 캔들(선차트 아님) · '네이버 · 일봉'",
                  (not ch["lineOnly"]) and "일봉" in ch["src"]
                  and await pg.evaluate("() => CH.candles.every(c => isFinite(c.o) && isFinite(c.h) && isFinite(c.l) && isFinite(c.c))"),
                  ch)
            # 분봉 전환 — 5분
            await pg.evaluate("() => setRange('5m')")
            m_ok = await wait_until(pg, "() => CH.range === '5m' && CH.candles && CH.candles.length > 1 && !CH.busy && /네이버/.test(CH.src || '')", 20000)
            m = await pg.evaluate("() => ({n: CH.candles.length, src: CH.src || '', range: CH.range, err: state.lastChartErr || ''})")
            check(f"[{tag}] 분봉 전환(5분) → 네이버 분봉 봉 > 1",
                  m_ok and m["n"] > 1 and "5분" in m["src"], m)
            await pg.evaluate("() => setRange('1m')")
            m1_ok = await wait_until(pg, "() => CH.range === '1m' && CH.candles && CH.candles.length > 1 && !CH.busy", 20000)
            m1 = await pg.evaluate("() => ({n: CH.candles.length, src: CH.src || '', range: CH.range})")
            check(f"[{tag}] 분봉 전환(1분) → 봉 > 1", m1_ok and m1["n"] > 1, m1)
            await pg.evaluate("() => setRange('D')")
            await wait_until(pg, "() => CH.range === 'D' && CH.candles && CH.candles.length > 1 && !CH.busy", 15000)
            await pg.wait_for_timeout(500)
        shot2 = os.path.join(OUT, f"v4827-{tag}-etf-detail.png")
        await pg.screenshot(path=shot2)
        print("SHOT=" + shot2)

        # ── ⭐ 즐겨찾기 → 관심종목 탭 → 새로고침 유지 ─────────────────────
        await tap(pg, "#starBtn")
        await pg.wait_for_timeout(300)
        fav = await pg.evaluate("() => ({inWatch: state.watch.includes('etf_069500'), saved: !!((JSON.parse(localStorage.getItem('ml.etf.watch.1') || '{}') || {})['etf_069500'])})")
        check(f"[{tag}] ⭐ 클릭 → 관심종목 등록 · ml.etf.watch.1 저장",
              fav["inWatch"] and fav["saved"], fav)
        await pg.evaluate("() => { const b = document.querySelector('#sheetClose'); if (b) b.click(); }")
        await pg.wait_for_timeout(600)
        await pg.evaluate("() => selectTab('watch')")
        w_ok = await wait_until(pg, "() => !!document.querySelector('#list .row[data-id=\"etf_069500\"]:not(.etfrow)')", 8000)
        wrow = await pg.evaluate("() => { const r = document.querySelector('#list .row[data-id=\"etf_069500\"]:not(.etfrow)'); return r ? r.innerText.replace(/\\s+/g, ' ').trim() : ''; }")
        check(f"[{tag}] 관심종목 탭에 etf_069500 행 표시(KODEX 200 · ETF 배지)",
              w_ok and "KODEX 200" in wrow and "ETF" in wrow and "069500" in wrow, wrow[:140])

        # 새로고침 후 유지 (목록을 받기 전에도 저장한 정의로 행이 보여야 한다)
        await pg.goto(base_url + "?v=4.8.27&nav=watch", wait_until="domcontentloaded")
        await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => setNav('watch')")
        r_ok = await wait_until(pg, "() => !!document.querySelector('#list .row[data-id=\"etf_069500\"]:not(.etfrow)')", 10000)
        rrow = await pg.evaluate("() => { const r = document.querySelector('#list .row[data-id=\"etf_069500\"]:not(.etfrow)'); return r ? r.innerText.replace(/\\s+/g, ' ').trim() : ''; }")
        check(f"[{tag}] 새로고침 뒤에도 관심종목에 etf_069500 유지", r_ok and "KODEX 200" in rrow, rrow[:120])
        # 정리 — 관심종목 원복
        await pg.evaluate("() => { try { toggleWatch('etf_069500'); } catch (_) {} }")

    # ── i18n (mock 전용) ─────────────────────────────────────────────
    if not live:
        await pg.goto(base_url + "?v=4.8.27&lang=en", wait_until="domcontentloaded")
        await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
        await pg.wait_for_timeout(1000)
        await pg.evaluate("() => { setNav('market'); selectTab('etf'); }")
        ok = await wait_until(pg, "() => document.querySelectorAll('#etfRows .etfrow').length > 0", 20000)
        await pg.wait_for_timeout(700)
        en = await pg.evaluate("""() => ({
          tabOn: (document.querySelector('#tabs .tab.on') || {}).innerText || '',
          sorts: [...document.querySelectorAll('#etfSortBar .cchip')].map(b => b.innerText.trim()),
          firstTabChip: (document.querySelector('#etfTabBar .cchip') || {}).innerText.replace(/\\s+/g, ' ').trim(),
          tabs: [...document.querySelectorAll('#etfTabBar .cchip')].map(b => b.childNodes[0].textContent.trim()),
          ph: (document.querySelector('#etfQ') || {}).getAttribute('placeholder') || '',
          row: document.querySelector('#etfRows .etfrow') ? document.querySelector('#etfRows .etfrow').innerText.replace(/\\s+/g, ' ').trim() : '',
        })""")
        check(f"[{tag}] ?lang=en → 탭 'Korean ETFs' · 정렬 'Market cap' · 분류 'Sector · Theme' 등",
              ok and "Korean ETFs" in en["tabOn"] and en["sorts"][0] == "Market cap"
              and "Sector · Theme" in en["tabs"] and "Derivatives · Leverage" in en["tabs"]
              and "Search ETF" in en["ph"],
              {"tabOn": en["tabOn"], "sorts": en["sorts"], "tabs": en["tabs"], "ph": en["ph"][:60]})
        check(f"[{tag}] 영문 행 지표 라벨 — NAV · 3M · + 거래대금/시총 번역",
              "NAV" in en["row"] and "3M" in en["row"] and "거래대금" not in en["row"] and "시총" not in en["row"],
              en["row"][:160])
        await pg.goto(base_url + "?v=4.8.27&lang=ko", wait_until="domcontentloaded")
        await pg.wait_for_timeout(400)

    check(f"[{tag}] JS 예외 0", len(perr) == 0, perr[:3])
    if live:
        site_errs = [e for e in errs if "127.0.0.1" in e or "chartlive" in e]
        check(f"[{tag}] 사이트 콘솔 오류 0", len(site_errs) == 0, errs[:3])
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
            await static_checks(fetch)

            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox"])
                await run_browser(b, base, "mock", live=False)
                await b.close()
        else:
            def fetch(name):
                return http_get(LIVE + name + "?v=4.8.27")[1]
            await static_checks(fetch)
            worker_live_checks()

            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox"])
                await run_browser(b, LIVE, "live", live=True)
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()

    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:12]))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())

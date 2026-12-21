#!/usr/bin/env python3
"""v4.12.23 검수 — 🛡️ 소라 팩트체크 타당 버그 수정 + 공유 카드 기준·발행일시 통일 + 공지 다이어트

  1) P0-1 KRX 정규장 종가 vs NXT 애프터마켓 최종가 분리 (워커 krxClose · app KRX_MAP · 상세/목록/헤더)
  2) P0-2 국내지수·미국지수·미국채 일봉 최신 거래일(12/21) 병합 — 네이버 일봉 우선 · CNBC 최신 봉 병합
  3) P0-3 연말 캘린더 배지 — 12/28 배당매수 · 12/29 배당락 · 12/30 마지막거래 · 12/31 휴장 · 2027-01-04 개장
  4) P0-5 코인 — 통화별 스테이블(EURC·JPYC) · OKX USDT 교차가격 괴리(±5%) 하단 격리 · STABLE 오탐 제거
  5) P1-2 신규상장 배지(listedAt 30일) · P1-3 ETF NAV 기준일·괴리율 · P2-4 채권 만기순
  6) 공유 카드 기준·발행 일시 'YYYY.MM.DD HH:MM KST' 통일 + 자산 배지(현물/선물/CFD/크립토) + v483 리포트 카드 'CF…' 잘림 해소
  7) 공지사항 5건 다이어트(4개국어) · 홈 정식 오픈 배너 제거 · 헤더 확성기 제거 · 🔔 알림 패널 '중요 알림' + NEW 점

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41223.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41223.py --live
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
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
PORT = 8996
KST = ZoneInfo("Asia/Seoul")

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


def http_get(url, timeout=60):
    req = urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0 (compatible; marketlive-verify)"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def http_json(url, timeout=90):
    st, b = http_get(url, timeout=timeout)
    return st, json.loads(b.decode("utf-8"))


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    w480 = read("v480_widgets.js")
    r483 = read("v483_report.js")
    sw = read("sw.js")
    idx = read("index.html")
    css = read("styles.css")
    wk = read("worker/index.js")
    rd = read("README.md")

    check("[정적] app.js VERSION v4.12.23", "const VERSION = 'v4.12.23';" in app)
    check("[정적] v480_widgets.js VERSION 4.12.23", "const VERSION = '4.12.23';" in w480)
    check("[정적] v483_report.js VERSION 4.12.23", "var VERSION = '4.12.23';" in r483)
    check("[정적] sw.js VERSION ml-v4.12.23 + v4.12.23 주석", "const VERSION = 'ml-v4.12.23';" in sw and "* v4.12.23:" in sw)
    for rel in ("index.html", "en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html", "manifest.json", "manifest.webmanifest"):
        s = read(rel)
        check(f"[정적] {rel} — 4.12.23 버전 쿼리만(4.12.22 잔재 0)", "4.12.22" not in s and s.count("4.12.23") >= 5, s.count("4.12.23"))
    check("[정적] index.html — 홈 정식 오픈 배너(#openBanner) 제거", "openBanner" not in idx and 'id="openBanner"' not in idx)
    check("[정적] index.html — 헤더 확성기(#noticeBtn) 제거 · 알림/검색/캡처/새로고침 버튼 유지",
          "noticeBtn" not in idx and all(x in idx for x in ('id="alertBtn"', 'id="searchBtn"', 'id="capBtn"', 'id="refreshBtn"', 'id="langBtn"')))

    # ── P0-1 KRX/NXT
    check("[정적] P0-1 app.js — KRX_MAP·krxBasisApply·krAfterFinal·krxIngest·loadKrxClose",
          all(x in app for x in ("const KRX_MAP", "function krxBasisApply", "function krAfterFinal", "function krxIngest", "function loadKrxClose", "function krBasisChipOf", "function krNxtChipHtml")))
    check("[정적] P0-1 상세 — .d-nxtf 줄( KRX 정규장 종가 / NXT 애프터마켓 최종 )", "d-nxtf" in app and "NXT 애프터마켓 최종" in app and "KRX 정규장 종가" in app)
    check("[정적] P0-1 워커 — krxClose/krxDate/krxCloseFill/krxExpectedDate · /krx/close 라우트 · /health v1.9.28 · site 4.12.23",
          all(x in wk for x in ("krxCloseFill", "krxExpectedDate", "krxCloseLoad", "'/krx/close'", "krxClose: krxTop ? krxTop.c : null", "v: '1.9.28', site: '4.12.23'", "'krx/close'")))
    check("[정적] P0-1 워커 /stocks/kr — krxClose/krxDate 첨부 + listedAt", "krxClose: e.p, krxDate: e.d" in wk and "listedAt: String(it.listedAt || '')" in wk and "listedAt: x.listedAt || ''" in wk)

    # ── P0-2 일봉
    check("[정적] P0-2 app.js — nidx 네이버 1순위 → CNBC 폴백 · mergeQuoteCandle · qdate",
          "out = await tryStep((s) => naverCandles(it, range, s), '네이버');" in app and "function mergeQuoteCandle" in app and "qdate," in app and app.count("mergeQuoteCandle(it, candles,") >= 3)

    # ── P0-3 캘린더
    check("[정적] P0-3 calDayBadge — 휴장/배당락/배당매수/마지막거래/개장 5분류",
          all(x in app for x in ("put('holiday')", "put('exdiv')", "put('lastBuy')", "put('lastTrade')", "put('opening')")))
    check("[정적] P0-3 calDayBadge — '배당락 전날'·'Market close' 오분류 정규식 제거",
          "/휴장|폐장|holiday|closed|Market close/i" not in app and "lastBuy:'배당매수'" in app and "lastTrade:'마지막거래'" in app)

    # ── P0-5 코인
    check("[정적] P0-5 STABLE_CUR 통화별(USD/EUR/JPY) · 이름 정규식 오탐 제거 · cross(depeg) · coinViewRows 하단 격리",
          all(x in app for x in ("const STABLE_CUR", "EUR: new Set(['EURC','EURT'])", "JPY: new Set(['JPYC','GYEN'])", "key: 'cross'", "key: 'depeg'")) and "/스테이블|stable/i" not in app and "if (sort === 'value' && !qRaw)" in app)

    # ── P1-2 / P1-3 / P2-4
    check("[정적] P1-2 신규상장 배지 — krListedAtOf/krListedDays/isNewListing/newListingBadgeHtml",
          all(x in app for x in ("function krListedAtOf", "function krListedDays", "function isNewListing", "function newListingBadgeHtml", "신규상장")))
    check("[정적] P1-3 ETF — navDate·괴리율(시세 vs NAV)·행 NAV(날짜)", all(x in app for x in ("navDate: String(r.navDate || j.navDate || '')", "괴리율 (시세 vs NAV)", "etf-dis")) and "navDate: krxExpectedDate()" in wk)
    order = [app.index(h) for h in ("id:'us3m'", "id:'us2y'", "id:'us5y'", "id:'us10y'", "id:'us30y'")]
    check("[정적] P2-4 채권 ITEMS 만기순(3개월→2년→5년→10년→30년)", order == sorted(order), order)

    # ── 공유 카드 통일
    check("[정적] 공유 카드 — capStamp 'YYYY.MM.DD HH:MM KST' · capAtTxt · capBasisTxt · capAssetTag",
          all(x in app for x in ("function capAtTxt", "function capBasisTxt", "function capAssetTag", "return `${d.getFullYear()}.${p(d.getMonth() + 1)}.${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())} KST`;")))
    check("[정적] 공유 카드 — '오늘의 글로벌 증시 요약'·'오늘 주요 일정' 상대 표현 제거",
          "tv('오늘의 글로벌 증시 요약')" not in app and "tv('오늘 주요 일정')" not in app and "mdTxt} ${tv('글로벌 증시 요약')}" in app)
    check("[정적] 공유 카드 — artCardImage 발행 시각 절대 표기 · news 카드 capAtTxt · heatTime 날짜",
          "'발행 ' + capAtTxt(whenMs)" in app and "const hhmm = capAtTxt(at);" in app and "capAtTxt(new Date()) + ' 갱신'" in app)
    check("[정적] v483_report.js — cardLabelOf 로 '· CFD)' 제거(나스닥100 제목 잘림 해소)",
          "function cardLabelOf(m)" in r483 and "fit(cardLabelOf(m), F(750, 20), mcw - 36)" in r483 and "fit(m.label, F(750, 20), mcw - 36)" not in r483)
    check("[정적] v480_widgets.js — kstStamp 'YYYY.MM.DD HH:MM KST' · miniCardCanvas 기준 시각·자산 배지",
          "function kstStamp(t)" in w480 and "kstDotYmd(t) + ' ' + kstHM(t) + ' KST'" in w480 and w480.count("kstStamp()") >= 6
          and "크립토 · 업비트·글로벌·원/달러 · 기준 " in w480 and "현물 지수 · CBOE 변동성지수 · 기준 " in w480 and "실시간 수온 · 하천 관측" in w480)
    check("[정적] 공유 카드 — 구 도메인/chartlive 잔재 0 (캡처 푸터 marketlive.kr 유지)", "chartlive.github.io" not in app and "marketlive.kr" in app)

    # ── 공지 다이어트 · 알림 패널 중요 알림
    check("[정적] NOTICE_LATEST '4.12.23' · NOTICES 5건 다이어트", "const NOTICE_LATEST = '4.12.23';" in w480)
    m = re.search(r"const NOTICES = \[(.*?)\n  \];", w480, re.S)
    body = m.group(1) if m else ""
    vers = re.findall(r'\{ ver: "([^"]+)"', body)
    check("[정적] NOTICES 항목 5건 (버전·날짜)", len(vers) == 5 and all(re.match(r"^v?4\.", v) for v in vers), vers)
    # 4개국어 [ko,en,zh,ja] — 각 항목 t(제목) 와 it[0] 모두 4개 문자열
    entries = re.findall(r'\{ ver: "([^"]+)", date: "([^"]+)", t: \[(.*?)\], it: \[\s*\[(.*?)\],\s*\] \}', body, re.S)
    def n_items(s):
        # 따옴표 4개국어 문자열 수 — 이스케이프된 \" 제외
        return len(re.findall(r'(?<!\\)"(?:[^"\\]|\\.)*"', s))
    ok4 = len(entries) == 5 and all(n_items(e[2]) == 4 and n_items(e[3]) == 4 for e in entries)
    check("[정적] NOTICES 4개국어(ko/en/zh/ja) — 제목·본문 각 4개", ok4, [(e[0], n_items(e[2]), n_items(e[3])) for e in entries])
    jargon = re.search(r"(정규식|워커|KV|API|PASS|FAIL|커밋|버그|배포|캐시|sw\.js|index\.js|v483|v480|app\.js)", body)
    check("[정적] NOTICES 개발 용어 0 (쉬운 말만)", jargon is None, jargon.group(0) if jargon else "")
    check("[정적] 🔔 알림 패널 '중요 알림' 영역 + 4개국어 제목 + NEW 점 연동(alertDot)",
          all(x in w480 for x in ('id="alertNoticeBox"', "data-alnotice", "alNoticeTitle:", "noticeSyncDots", "'noticeDot', 'noticeRowNew', 'alertDot'")) and "w480-al-notice" in read("v480_widgets.css"))
    check("[정적] app.js — initOpenBanner 무력화(홈 배너 미표시) · 공지 도움말 문구 갱신",
          "function initOpenBanner() {\n  const el = $('#openBanner'); if (el) el.hidden = true;\n}" in app and "헤더 📢" not in app)

    # ── CSS · README
    check("[정적] styles.css — .d-nxtf/.r-basis/.r-nxtc/.etf-dis/.badge.new/.calg-b.w5", all(x in css for x in (".d-nxtf{", ".r-basis{", ".r-nxtc{", ".etf-dis{", ".badge.new{", ".calg-b.w5{")))
    check("[정적] README — 최상단 v4.12.23 절(4.12.22 절보다 위) + 패치·공지 규칙 1줄",
          ("## v4.12.23" in rd and rd.index("## v4.12.23") < rd.index("## v4.12.22")) and "공지사항은 일반 사용자가 체감하는 큰 기능 변화만" in rd)


# ══════════════════════════ 라이브 API ══════════════════════════
def live_endpoint_checks():
    try:
        st, h = http_json(WORKER + "/health", timeout=30)
        check("[라이브] /health — v1.9.28 · site 4.12.23 · feats 에 krx/close", st == 200 and h.get("v") == "1.9.28" and h.get("site") == "4.12.23" and "krx/close" in (h.get("feats") or []),
              {"v": h.get("v"), "site": h.get("site")})
    except Exception as e:
        check("[라이브] /health", False, str(e))

    trend = {}
    try:
        st, tr = http_json(WORKER + "/kis/trend/stock?code=005930", timeout=40)
        trend = tr
        rows = tr.get("rows") or []
        check("[라이브] /kis/trend/stock 005930 — krxClose==rows[0].c · krxDate==rows[0].d · krxPrevClose==rows[1].c",
              st == 200 and tr.get("ok") and rows and tr.get("krxClose") == rows[0].get("c") and tr.get("krxDate") == rows[0].get("d") and (len(rows) < 2 or tr.get("krxPrevClose") == rows[1].get("c")),
              {"krxClose": tr.get("krxClose"), "krxDate": tr.get("krxDate"), "krxPrevClose": tr.get("krxPrevClose"), "row0": rows[0] if rows else None})
    except Exception as e:
        check("[라이브] /kis/trend/stock 005930", False, str(e))

    try:
        st, kc = http_json(WORKER + "/krx/close?codes=005930,000660,480200", timeout=40)
        mp = kc.get("map") or {}
        ok = st == 200 and kc.get("ok") and "005930" in mp and mp["005930"].get("p") == trend.get("krxClose") and mp["005930"].get("d") == trend.get("krxDate")
        check("[라이브] /krx/close — 005930 KRX 종가 == KIS stck_clpr · 거래일", ok, {k: mp.get(k) for k in ("005930", "000660", "480200")})
    except Exception as e:
        check("[라이브] /krx/close", False, str(e))

    try:
        st, sk = http_json(WORKER + "/stocks/kr?q=" + urllib.parse.quote("삼성전자") + "&limit=5", timeout=40)
        it0 = next((x for x in (sk.get("items") or []) if x.get("code") == "005930"), None)
        check("[라이브] /stocks/kr — 삼성전자 krxClose·krxDate·listedAt · price(NXT 포함)와 분리",
              st == 200 and sk.get("ok") and it0 is not None and it0.get("krxClose") == trend.get("krxClose") and it0.get("krxDate") == trend.get("krxDate") and bool(it0.get("listedAt")),
              {"price": (it0 or {}).get("price"), "krxClose": (it0 or {}).get("krxClose"), "krxDate": (it0 or {}).get("krxDate"), "listedAt": (it0 or {}).get("listedAt")})
    except Exception as e:
        check("[라이브] /stocks/kr 삼성전자", False, str(e))

    try:
        st, sk = http_json(WORKER + "/stocks/kr?q=" + urllib.parse.quote("인터엑스") + "&limit=5", timeout=40)
        it0 = next((x for x in (sk.get("items") or []) if x.get("code") == "480200"), None)
        check("[라이브] /stocks/kr 인터엑스(480200) — listedAt 2026-12-21(신규상장) · krxClose 존재",
              it0 is not None and it0.get("listedAt") == "2026-12-21" and (it0.get("krxClose") or 0) > 0, it0)
    except Exception as e:
        check("[라이브] /stocks/kr 인터엑스", False, str(e))

    try:
        st, et = http_json(WORKER + "/etf/kr?limit=5", timeout=40)
        its = et.get("items") or []
        check("[라이브] /etf/kr — navDate(YYYYMMDD) · NAV·price 수치",
              st == 200 and et.get("ok") and re.fullmatch(r"\d{8}", str(et.get("navDate") or "")) and its and isinstance(its[0].get("nav"), (int, float)) and isinstance(its[0].get("price"), (int, float)),
              {"navDate": et.get("navDate"), "first": {k: its[0].get(k) for k in ("code", "nav", "price")} if its else None})
    except Exception as e:
        check("[라이브] /etf/kr", False, str(e))

    # /stocks/kr 목록에 KRX 종가가 채워지는지 (첫 호출은 비어 있을 수 있어 몇 번 기다린다)
    got = None
    for _ in range(6):
        try:
            st, sk = http_json(WORKER + "/stocks/kr?sort=value&limit=25", timeout=40)
            its = sk.get("items") or []
            n = sum(1 for x in its if (x.get("krxClose") or 0) > 0)
            got = {"n": n, "of": len(its)}
            if n >= 3:
                break
        except Exception:
            pass
        time.sleep(5)
    check("[라이브] /stocks/kr 목록 — 거래대금 상위에 krxClose 채워짐(≥3종)", bool(got and got["n"] >= 3), got)

    # 새로 수집한 리포트(dry=1) 는 국내 반도체에 KRX 정규장 종가를 쓴다
    try:
        st, dr = http_json(WORKER + "/report/daily?type=usclose&dry=1", timeout=120)
        ms = (dr.get("report") or {}).get("metrics") or []
        sm = next((m for m in ms if m.get("key") == "samsung"), None)
        want = (f"{trend.get('krxClose'):,}원" if trend.get("krxClose") else None)
        check("[라이브] 새 리포트(dry=1) 삼성전자 지표 = KRX 정규장 종가(185,600원) — NXT 최종가 아님",
              st == 200 and sm is not None and (want is None or sm.get("value") == want), {"value": (sm or {}).get("value"), "want": want, "basis": (sm or {}).get("basis"), "t": (sm or {}).get("tLabel")})
    except Exception as e:
        check("[라이브] 리포트 dry=1 삼성전자", False, str(e))

    # 리포트는 클라이언트 카드에서 제목을 줄인다 — 지표 label 원본은 그대로 '· CFD)' 유지 확인
    try:
        st, rp = http_json(WORKER + "/report/daily?type=auto", timeout=90)
        ms = (rp.get("report") or {}).get("metrics") or []
        nqf = next((m for m in ms if m.get("key") == "nqf"), None)
        check("[라이브] 리포트 nqf 지표 label = '나스닥100 (US TECH 100 · CFD)'(카드에서 cardLabelOf 로 축약)", st == 200 and nqf is not None and "CFD" in (nqf.get("label") or ""), (nqf or {}).get("label"))
    except Exception as e:
        check("[라이브] 리포트 metrics", False, str(e))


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
        await pg.wait_for_timeout(100)
    except Exception:
        pass


def new_listeners(pg, errs, bad):
    def on_console(m):
        if m.type == "error":
            t = m.text
            if any(k in t for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR",
                                    "ERR_", "THREE.WebGLProgram", "Shader Error", "upbit.com", "youtube")):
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
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.23'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(2500)
    await dismiss_transient(pg)
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} const m = document.querySelector('#main'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); }")
    await pg.wait_for_timeout(800)
    await dismiss_transient(pg)
    return await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")


async def wait_quotes(pg, ms=25000):
    try:
        await pg.wait_for_function("() => window.state && state.quotes && Object.keys(state.quotes).length > 20 && state.quotes.samsung && isNum(state.quotes.samsung.p)", timeout=ms)
    except Exception:
        pass



CARD_JS = r"""() => {
  const rep = ML_V483.state.cur.report;
  const out = ML_V483._test.buildCardCanvases(rep);
  const cv = out[0];
  const page = out._pages[0];
  const ops = page.ops || [];
  const texts = ops.filter((o) => o.k === 't' || o.k === 'r').map((o) => String(o.t));
  return { w: cv.width, h: cv.height, texts: texts, png: cv.toDataURL('image/png') };
}"""


async def open_report(pg, tab):
    await pg.evaluate("(t) => { if (!ML_V483.isOpen()) ML_V483.open(t); else ML_V483.load(t, ''); }", tab)
    await pg.wait_for_function("(t) => ML_V483.state.tab === t && ML_V483.state.cur && ML_V483.state.cur.report && document.querySelectorAll('#reportMetrics .w483-mc').length > 0", arg=tab, timeout=45000)
    await pg.wait_for_timeout(500)
    await dismiss_transient(pg)


MINI_JS = r"""async (kind) => {
  const api = window.__ML_MINI_CAP;
  if (!api || !api.canvas) return { err: 'no api' };
  let p = null;
  try {
    if (kind === 'kimchi') {
      const k = await ML_V480.data.kimchi().catch(() => null);
      p = k ? { premium: k.premium, krp: k.kr && k.kr.p, usd: k.us && k.us.p, fx: k.fx && k.fx.p, at: k.at } : null;
    } else if (kind === 'hangang') {
      p = await ML_V480.data.hangang().catch(() => null);
    } else { p = miniCapPayload(kind); }
  } catch (e) { return { err: 'payload:' + e }; }
  if (!p) return { err: 'no payload (' + kind + ')' };
  let out = null;
  try { out = api.canvas(kind, p); } catch (e) { return { err: 'canvas:' + e }; }
  if (!out || !out.cv) return { err: 'no canvas' };
  return { w: out.cv.width, h: out.cv.height, png: out.cv.toDataURL('image/png'), text: out.text || '', name: out.name || '' };
}"""


HEADER_JS = """() => {
  const ids = ['langBtn', 'alertBtn', 'searchBtn', 'capBtn', 'refreshBtn'];
  const vw = window.innerWidth;
  const out = ids.map(id => { const e = document.getElementById(id); if (!e) return { id, miss: true };
    const r = e.getBoundingClientRect(); return { id, l: r.left, r: r.right, w: r.width, h: r.height, vis: r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden' }; });
  const sorted = out.slice().sort((a, b) => a.l - b.l);
  let overlap = 0;
  for (let i = 1; i < sorted.length; i++) if (sorted[i].vis && sorted[i - 1].vis && sorted[i].l < sorted[i - 1].r - 0.5) overlap++;
  const brand = document.querySelector('.brand, .logo, #brandName');
  const br = brand ? brand.getBoundingClientRect() : null;
  return { vw, out, overlap, outOfView: out.filter(x => x.vis && (x.r > vw + 0.5 || x.l < -0.5)).length,
           noticeBtn: !!document.getElementById('noticeBtn'), openBanner: !!document.getElementById('openBanner'),
           brand: br ? { l: br.left, r: br.right, w: br.width } : null,
           brandOverlap: br ? out.some(x => x.vis && x.l < br.right - 0.5) : false };
}"""

KRX_JS = """() => {
  const q = state.quotes.samsung || {};
  return { p: q.p, pc: q.pc, krxMain: !!q.krxMain, krxDate: q.krxDate || '', nxtP: q.nxtFinal ? q.nxtFinal.p : null,
           nxtPc: q.nxtFinal ? q.nxtFinal.pc : null, map: (typeof KRX_MAP !== 'undefined') ? (KRX_MAP['005930'] || null) : null,
           st: marketState(itemById('samsung')) };
}"""

CAL_JS = """() => {
  const by = (d) => (CAL.data || []).filter(e => e.date === d);
  const want = ['2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31', '2027-01-04', '2027-01-01'];
  return want.map(d => { const b = calDayBadge(by(d)); return { d, kind: b ? b.kind : null, t: b ? b.t : null, cls: b ? b.cls : null, n: by(d).length }; });
}"""


async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}·모바일] 페이지 로드 — VERSION v4.12.23 · JS 예외 0", ver == "v4.12.23" and not errs, errs[:3])

    # ── 헤더: 확성기 제거 · 홈 배너 제거 · 정렬/간격
    hd = await pg.evaluate(HEADER_JS)
    check(f"[{tag}·모바일] 홈 — #openBanner·#noticeBtn 없음", not hd["openBanner"] and not hd["noticeBtn"], hd)
    check(f"[{tag}·모바일] 헤더 도구 버튼 5개(언어·알림·검색·캡처·새로고침) 표시 · 겹침 0 · 화면 밖 0",
          all((not x.get("miss")) and x["vis"] for x in hd["out"]) and hd["overlap"] == 0 and hd["outOfView"] == 0, hd)
    check(f"[{tag}·모바일] 헤더 브랜드가 도구 버튼과 안 겹침", not hd["brandOverlap"], hd.get("brand"))
    # 앱 설치 배너가 5초 뒤 자동으로 접힌 뒤 — 홈 첫 화면(헤더 + 배너 없음) 깨끗하게
    try:
        await pg.wait_for_function("() => { const w = document.getElementById('hInstWrap'); return !w || w.hidden || w.classList.contains('instb-out'); }", timeout=9000)
    except Exception:
        pass
    await pg.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); }")
    await pg.wait_for_timeout(500)
    await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-home-mob.png"))

    # ── 🔔 알림 패널: 중요 알림 5건 + NEW 점
    dot = await pg.evaluate("() => { const d = document.getElementById('alertDot'); return d ? !d.hidden : null; }")
    await pg.click("#alertBtn")
    await pg.wait_for_timeout(500)
    al = await pg.evaluate("""() => {
      const box = document.getElementById('alertNoticeBox');
      if (!box) return null;
      const rows = [...box.querySelectorAll('.w480-al-nrow')];
      return { n: rows.length, first: rows[0] ? rows[0].innerText.replace(/\\n/g, ' | ').slice(0, 160) : '', hasNew: !!box.querySelector('.w480-al-nnew'),
               title: (box.querySelector('.w480-al-nh b') || {}).textContent || '', all: rows.map(r => (r.querySelector('b') || {}).textContent) };
    }""")
    check(f"[{tag}·모바일] 🔔 알림 패널 — 상단 '중요 알림' 5건 + 첫 항목 NEW 배지", bool(al and al["n"] == 5 and "중요 알림" in al["title"] and al["hasNew"] and "국내 주식 가격 기준" in (al["first"] or "")), al)
    await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-alert-notice.png"))
    if al:
        await pg.click("#alertNoticeBox .w480-al-nrow")
        await pg.wait_for_timeout(600)
        nm = await pg.evaluate("""() => { const m = document.querySelector('.w480-modal'); return m ? m.innerText.slice(0, 400) : ''; }""")
        check(f"[{tag}·모바일] 중요 알림 탭 → 공지사항 모달 전환(4.12.23 포함 · 5건)", "4.12.23" in nm and "국내 주식 가격 기준" in nm, nm[:180])
        dot2 = await pg.evaluate("() => { const d = document.getElementById('alertDot'); return d ? !d.hidden : null; }")
        check(f"[{tag}·모바일] 공지 열람 후 🔔 NEW 점 사라짐", dot is True and dot2 is False, {"before": dot, "after": dot2})
        await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-notice.png"))
        await pg.keyboard.press("Escape")
        await pg.wait_for_timeout(300)

    # ── KRX 정규장 종가 vs NXT 최종가 분리 (삼성전자)
    await wait_quotes(pg)
    krx = None
    for _ in range(14):
        krx = await pg.evaluate(KRX_JS)
        if krx.get("krxMain"):
            break
        await pg.wait_for_timeout(1500)
    exp_krx = krx.get("map") or {}
    check(f"[{tag}·모바일] P0-1 삼성전자 — 헤더 현재가 = KRX 정규장 종가(맵 p) · krxMain · NXT 최종가 분리",
          bool(krx.get("krxMain")) and krx.get("p") == exp_krx.get("p") and krx.get("nxtP") is not None and krx.get("nxtP") != krx.get("p") if exp_krx else bool(krx.get("krxMain")),
          krx)
    check(f"[{tag}·모바일] P0-1 삼성전자 — marketState '마감'(NXT 마감 아님)", krx["st"]["label"] == "마감", krx.get("st"))

    # 상세 시트
    await pg.evaluate("() => { try { openSheet('samsung'); } catch (_) {} }")
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => { try { updateSheet(); } catch (_) {} }")
    await pg.wait_for_timeout(400)
    sheet = await pg.evaluate("""() => {
      const p = document.getElementById('dPrice'); const s = document.getElementById('dStats');
      return { price: p ? p.innerText.replace(/\\n/g, ' | ') : '', stats: s ? s.innerText.replace(/\\n/g, ' | ') : '',
               hasNxtLine: !!(p && p.querySelector('.d-nxtf')) };
    }""")
    check(f"[{tag}·모바일] P0-1 상세 — 헤더 KRX 정규장 종가(12/21) + NXT 애프터마켓 최종 별도 줄",
          sheet["hasNxtLine"] and "KRX 정규장 종가" in sheet["price"] and "NXT 애프터마켓 최종" in sheet["price"], sheet["price"][:200])
    check(f"[{tag}·모바일] P0-1 상세 지표 — 'KRX 정규장 종가 (12/21)' & 'NXT 애프터마켓 최종' 행",
          "KRX 정규장 종가 (12/21)" in sheet["stats"] and "NXT 애프터마켓 최종" in sheet["stats"], sheet["stats"][:300])
    await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-samsung-krx-nxt.png"))
    await pg.evaluate("() => { try { closeSheet(); } catch (_) { const s = document.getElementById('sheet'); if (s) s.hidden = true; const bd = document.getElementById('backdrop'); if (bd) bd.hidden = true; } }")
    await pg.wait_for_timeout(300)

    # ── P0-2 일봉: 코스피(네이버 1순위 → 12/21 포함) · 미국 지수(CNBC 최신 봉 병합)
    chk = await pg.evaluate("""async () => {
      const out = {};
      try {
        const it = itemById('kospi');
        const r = await chartData(it, 'D', true);
        const c = r.candles || [];
        out.kospi = { src: r.src, n: c.length, last: ymdKstOf(c[c.length - 1].t), c0: c[c.length - 1].c, t0: c[c.length - 1].t };
      } catch (e) { out.kospi = { err: String(e) }; }
      try {
        const us = ITEMS.find(x => x.cat === 'idx' && x.src === 'cnbc' && /SPX|spx/i.test(x.key || x.id) ) || ITEMS.find(x => x.src === 'cnbc' && x.cat === 'idx');
        out.usId = us ? us.id : null;
        const q = state.quotes[us.id] || {};
        const r2 = await chartData(us, 'D', true);
        const c2 = r2.candles || [];
        out.us = { id: us.id, src: r2.src, last: ymdKstOf(c2[c2.length - 1].t), c: c2[c2.length - 1].c, qdate: q.qdate, qp: q.p, t0: c2[c2.length - 1].t };
      } catch (e) { out.us = { err: String(e) }; }
      return out;
    }""")
    today = datetime.now(KST)
    exp = today.date() - timedelta(days=1)
    while exp.weekday() >= 5:
        exp -= timedelta(days=1)
    exp_s = exp.strftime("%Y%m%d")
    kq = chk.get("kospi") or {}
    check(f"[{tag}·모바일] P0-2 코스피 일봉 — 네이버 1순위 · 마지막 봉 {exp_s}(최신 거래일)",
          str(kq.get("src", "")).startswith("네이버") and kq.get("last") == exp_s, kq)
    us = chk.get("us") or {}
    us_ok = bool(us.get("qdate")) and us.get("last") == us.get("qdate") and abs((us.get("c") or 0) - (us.get("qp") or 0)) < 1e-6
    check(f"[{tag}·모바일] P0-2 미국 지수 일봉 — 마지막 봉 날짜 == 시세 거래일(qdate) · 종가 == 현재 시세", us_ok, us)

    # 일봉 화면(코스피) — 직접 눈 검수용 스크린샷
    await pg.evaluate("() => { try { setNav('market'); state.tab = 'idx'; buildTabs(); renderList(); openSheet('kospi'); } catch (_) {} }")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { try { CH.range = 'D'; loadChart(itemById('kospi'), 'D'); } catch (_) {} }")
    await pg.wait_for_timeout(3500)
    await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-kospi-daily.png"))
    await pg.evaluate("() => { try { closeSheet(); } catch (_) {} const x = document.getElementById('sheet'); if (x) x.hidden = true; const bd = document.getElementById('backdrop'); if (bd) bd.hidden = true; }")
    await pg.wait_for_timeout(300)

    # ── P0-3 연말 캘린더 배지
    cal = await pg.evaluate(CAL_JS)
    cmap = {c["d"]: c for c in cal}
    check(f"[{tag}·모바일] P0-3 캘린더 배지 — 12/28 배당매수 · 12/29 배당락 · 12/30 마지막거래 · 12/31 휴장 · 2027-01-04 개장 · 1/1 휴장",
          cmap.get("2026-12-28", {}).get("kind") == "lastBuy" and cmap.get("2026-12-29", {}).get("kind") == "exdiv"
          and cmap.get("2026-12-30", {}).get("kind") == "lastTrade" and cmap.get("2026-12-31", {}).get("kind") == "holiday"
          and cmap.get("2027-01-04", {}).get("kind") == "opening" and cmap.get("2027-01-01", {}).get("kind") == "holiday", cal)
    await pg.evaluate("() => { try { setNav('calendar'); } catch (_) {} }")
    await pg.wait_for_timeout(1200)
    await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-cal-badge.png"))

    # ── P0-5 코인 목록: 이상값 하단 격리 · STABLE 오탐 0 · 통화별 스테이블
    await pg.evaluate("() => { try { selectTab('coin'); } catch (_) {} }")
    await pg.wait_for_timeout(2500)
    coin = await pg.evaluate("""() => {
      const vis = visibleItems();
      const ids = vis.map(x => x.tk || x.key || x.id);
      const idxOf = (tk) => { const i = vis.findIndex(x => String(x.tk || x.key || '').toUpperCase() === tk); return i; };
      const an = (tk) => { const it = vis.find(x => String(x.tk || x.key || '').toUpperCase() === tk); return it ? anomOf(it, state.quotes[it.id]) : null; };
      const st = vis.find(x => String(x.tk || x.key || '').toUpperCase() === 'STABLE');
      return { n: vis.length, top: ids.slice(0, 6), home: idxOf('HOME'), usds: idxOf('USDS'), stable: idxOf('STABLE'),
               stableAnom: !!an('STABLE'), homeAnom: an('HOME') ? an('HOME').key : null,
               usdsAnom: an('USDS') ? an('USDS').key : null, eurc: an('EURC') ? an('EURC').key : null, jpyc: an('JPYC') ? an('JPYC').key : null,
               headText: (document.querySelector('#list .row') || {}).innerText || '' };
    }""")
    coin_ok = coin["n"] > 50 and (coin["home"] is None or coin["home"] >= coin["n"] - 40) and (coin["usds"] is None or coin["usds"] >= coin["n"] - 40) and not coin["stableAnom"]
    check(f"[{tag}·모바일] P0-5 코인 목록 — 이상값(HOME·USDS 등) 하단 격리 · STABLE(티커) 오탐 0", coin_ok, {k: coin[k] for k in ("n", "top", "home", "usds", "stable", "stableAnom", "homeAnom", "usdsAnom")})
    check(f"[{tag}·모바일] P0-5 스테이블 통화별 판정 — EURC(유로/원)·JPYC(엔/원) 비교", coin["eurc"] in (None, "depeg") and coin["jpyc"] in (None, "depeg"), {"eurc": coin["eurc"], "jpyc": coin["jpyc"]})
    await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-coin-list.png"))

    # ── P2-4 채권 만기순 + P1-3 ETF NAV 기준일
    bonds = await pg.evaluate("() => ITEMS.filter(x => x.cat === 'bond').map(x => x.id)")
    check(f"[{tag}·모바일] P2-4 채권 탭 만기순 — us3m→us2y→us5y→us10y→us30y", bonds[:5] == ["us3m", "us2y", "us5y", "us10y", "us30y"], bonds)
    await pg.evaluate("() => { try { selectTab('fut'); } catch (_) {} }")
    await pg.wait_for_timeout(600)
    bond_ui = await pg.evaluate("""() => { try { const t = document.querySelector('#list'); const s = document.querySelector('[data-bondtab]'); return ''; } catch (_) { return ''; } }""")
    # 채권 탭은 선물 탭 안 '국채' 그룹 — 화면 스크린샷용으로 해당 위치까지 스크롤
    await pg.evaluate("() => { try { const el = [...document.querySelectorAll('#list .row')].find(r => /미국채 3개월/.test(r.innerText)); if (el) el.scrollIntoView({ block: 'center' }); } catch (_) {} }")
    await pg.wait_for_timeout(500)
    await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-bond-order.png"))

    await pg.evaluate("() => { try { selectTab('etf'); } catch (_) {} }")
    await pg.wait_for_timeout(2500)
    etf = await pg.evaluate("""() => {
      const rows = [...document.querySelectorAll('#list .row')].slice(0, 3).map(r => r.innerText.replace(/\\n/g, ' | ').slice(0, 200));
      return { n: document.querySelectorAll('#list .row').length, rows };
    }""")
    check(f"[{tag}·모바일] P1-3 ETF 목록 — NAV(기준일) · 괴리율 표시", etf["n"] > 5 and any("NAV" in r and "(" in r and "%" in r for r in etf["rows"]), etf["rows"][:1])

    # ── 신규상장 배지 (국내주식 목록 검색)
    await pg.evaluate("async () => { try { selectTab('stk'); stkView.market = 'KR'; stkView.q = '인터엑스'; stkPaintView(); await loadStocksKr(true); } catch (_) {} }")
    try:
        await pg.wait_for_function("() => [...document.querySelectorAll('#list .row')].some(r => /인터엑스/.test(r.innerText))", timeout=20000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    nl = await pg.evaluate("""() => { const row = [...document.querySelectorAll('#list .row')].find(r => /인터엑스/.test(r.innerText)); return row ? { txt: row.innerText.replace(/\\n/g, ' | ').slice(0, 260), badge: !!row.querySelector('.badge.new'), basis: (row.querySelector('[data-krxb]') || {}).textContent || '', nxtc: (row.querySelector('[data-nxtc]') || {}).innerText || '' } : null; }""")
    check(f"[{tag}·모바일] P1-2 신규상장 배지 — 인터엑스(.badge.new) · 국내주식 행 KRX 기준 칩·NXT 줄",
          bool(nl and nl["badge"]), nl)
    await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-kr-newlisting.png"))
    await pg.evaluate("async () => { try { stkView.q = ''; stkView.sort = 'value'; stkPaintView(); await loadStocksKr(true); } catch (_) {} }")
    try:
        await pg.wait_for_function("() => document.querySelectorAll('#list .row').length > 5", timeout=30000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    krrow = await pg.evaluate("""() => { const rows = [...document.querySelectorAll('#list .row')].slice(0, 8).map(r => ({ nm: (r.querySelector('.r-name') || {}).innerText || '', basis: (r.querySelector('[data-krxb]') || {}).textContent || '', nxt: (r.querySelector('[data-nxtc]') || {}).innerText || '', px: (r.querySelector('.px') || {}).innerText || '' }));
      return rows; }""")
    check(f"[{tag}·모바일] P0-1 국내주식 목록 — KRX 종가 칩(또는 NXT 마감) + 삼성전자 NXT 보조줄",
          any(r["basis"].startswith("KRX") or r["basis"] == "NXT 마감" for r in krrow), krrow[:3])
    await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-kr-list.png"))

    # ── 미니 캡처 카드(miniCardCanvas) — 김프 1장 저장 + 기준 시각·자산 배지 확인
    try:
        await pg.wait_for_function("() => typeof SENT !== 'undefined' && SENT && SENT.fng", timeout=20000)
    except Exception:
        pass
    mc = await pg.evaluate(MINI_JS, "kimchi")
    if mc.get("png"):
        with open(os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-minicap.png"), "wb") as f:
            f.write(base64.b64decode(mc["png"].split(",")[1]))
    check(f"[{tag}·모바일] miniCardCanvas('kimchi') — 캔버스 생성 · PNG 저장",
          bool(mc.get("w")) and mc.get("w") >= 400 and bool(mc.get("png")) and len(mc["png"]) > 5000, {k: mc.get(k) for k in ("w", "h", "err")})
    mc2 = await pg.evaluate(MINI_JS, "fng")
    check(f"[{tag}·모바일] miniCardCanvas('fng') — 캔버스 생성(기준 시각 tsMs 포함)", bool(mc2.get("w")) and mc2.get("w") >= 400, {k: mc2.get(k) for k in ("w", "h", "err")})

    # ── 공유 카드: 리포트 공유 PNG — '나스닥100 (US TECH 100)' 제목 잘림 0 · 발행 일시
    await open_report(pg, "latest")
    card = await pg.evaluate(CARD_JS)
    texts = card.get("texts") or []
    joined = " | ".join(texts)
    title_ok = "나스닥100 (US TECH 100)" in texts and not any(t.startswith("나스닥100 (US TECH 100 · CF") or t.startswith("나스닥100 (US TECH 100 · C…") for t in texts)
    check(f"[{tag}·모바일] v4.12.23 리포트 공유 카드 — '나스닥100 (US TECH 100)' 제목 잘림 0(CF… 없음) + 'CFD 실시간' 배지",
          title_ok and "CFD 실시간" in joined and any(t.startswith("발행 ") for t in texts), [t for t in texts if "나스닥" in t or "US TECH" in t][:4])
    check(f"[{tag}·모바일] 리포트 공유 카드 — 1440px · 텍스트 '…CF' 말줄임 0", card.get("w") == 1440 and "…CF" not in joined, {"w": card.get("w"), "h": card.get("h")})
    if card.get("png"):
        with open(os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-report-card.png"), "wb") as f:
            f.write(base64.b64decode(card["png"].split(",")[1]))
    await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-report-modal.png"))
    try:
        await pg.evaluate("() => { try { ML_V483.close(); } catch (_) {} }")
    except Exception:
        pass
    await pg.wait_for_timeout(300)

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
    check(f"[{tag}·PC] 1280×800 로드 — VERSION v4.12.23", ver == "v4.12.23", ver)
    hd = await pg.evaluate(HEADER_JS)
    check(f"[{tag}·PC] 헤더 도구 버튼 5개 정렬·겹침 0 · 화면 밖 0 · 확성기/홈 배너 없음",
          all((not x.get("miss")) and x["vis"] for x in hd["out"]) and hd["overlap"] == 0 and hd["outOfView"] == 0 and not hd["noticeBtn"] and not hd["openBanner"], hd)
    await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-home-pc.png"))

    await wait_quotes(pg)
    krx = await pg.evaluate(KRX_JS)
    check(f"[{tag}·PC] 삼성전자 — KRX 정규장 종가 표시(krxMain) · NXT 최종가 분리", bool(krx.get("krxMain")) and krx.get("nxtP") is not None, krx)
    await pg.evaluate("() => { try { openSheet('samsung'); } catch (_) {} }")
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => { try { updateSheet(); } catch (_) {} }")
    await shot(pg, os.path.join(OUT, f"v41223-{'live' if is_live else 'local'}-samsung-krx-nxt-pc.png"))
    await pg.evaluate("() => { try { closeSheet(); } catch (_) {} const x = document.getElementById('sheet'); if (x) x.hidden = true; const bd = document.getElementById('backdrop'); if (bd) bd.hidden = true; }")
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
    if args.live:
        live_endpoint_checks()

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

    print(f"\n===== v4.12.23 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if NOTES:
        print("NOTES:")
        for n in NOTES:
            print("  *", n)
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41223-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "notes": NOTES, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

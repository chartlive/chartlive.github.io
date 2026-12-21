#!/usr/bin/env python3
"""v4.12.3 · 워커 v1.9.22 검수 — 전수 오류 올클리어 패치 + 개미놀이터 슬림화 + 시트 외부탭 닫기 + 리포트 정리 (390×844)

정적:
  · 버전 4.12.3 (app·v480_widgets·v483_report·sw ml-v4.12.3·?v=4.12.3·manifest) · 워커 v1.9.22·site 4.12.3
  · 공지사항 최상단 v4.12.3 4개국어 · feats 정비(404 8개 제거 + investing/calendar)
  · P0/P1/P2 코드 반영 확인 (applyKrList 가드·tick 목록코드·badge.nxt·nxtParse value·applyNaver nx 가드·
    nightEst 4개국어·trBadge 장전·futPtZero 스킵·YSYM hsif·lineFallback 인자 버그·지수 현물 표기·AI 시점·헤더 간격)
  · v4.12.3 추가: 개미놀이터 상단 슬림화(장소 드롭다운·부제 숨김·탭 팝오버) · 3D 탭 시트 닫기 훅
  · 리포트: 공유 카드 푸터 'marketlive.kr' 단독 · 실시간 덮어쓰기 중단(단일 스냅샷) · 워커 rptUsFutures(인베스팅 우선)
워커 라이브:
  · /health v1.9.22·site 4.12.3·feats
  · /investing/calendar HTTP 200·ok:true·이벤트 행 반환 · (12/18 실데이터로 actual 파서 검증)
  · /kis/trend/market?market=FUT — intraday 0값 점 0개
  · /ranking/kr?type=up — ok:true · rows
  · /investing/futures + nqf 일봉 회귀 0
  · (--report) /report/daily?type=urgent&refresh=1&dry=1 — nqf·esf = 인베스팅 ustech100·us500 · 본문↔지표 숫자 불일치 0
브라우저(390×844):
  · 헤더 390px 가로 넘침 0 · 아이콘 사이 간격 ≥2px
  · 지수 탭 이름(현물) · ndx 상세 설명 '현물 지수 · 정규장 마감 기준'
  · 국장 주식 탭 36초·3초 간격 샘플링 — 삼성전자·SK하이닉스·SK스퀘어·LG에너지솔루션 깜빡임 0
  · nqf 일봉·15분봉 상단=차트·가짜 폭락 봉 0 (v4.12.2 회귀 0)
  · hsif 상세 차트 선 로드(참고용 현물 ^HSI)
  · 캘린더 INV.data 로드 · AI 컨텍스트 장전 예상·수급 기준일
  · 개미놀이터: 첫 화면(스크롤 0)에서 말풍선+행동 버튼 8개 모두 탭바 위에 보임 · [📍 예배당 ▾] 팝오버 7곳 ·
    7곳 전환 · 조이스틱 이동 · 날씨 · 캐릭터 · 미니게임 · 전체화면 시트(행동/말풍선/미니게임) 3D 짧은 탭 닫힘(드래그는 유지)
  · JS 예외 0 · 페이지에러 0 · 4xx 리소스 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4123.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4123.py --live --report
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
import urllib.parse
import urllib.request

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8995

PASS, FAIL = [], []
T0 = time.time()
TARGETS = ["삼성전자", "SK하이닉스", "SK스퀘어", "LG에너지솔루션"]
SPACES = ["church", "temple", "trading", "mars", "hangang", "hawaii", "street"]


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:1200]) if detail != "" else ""))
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


def http_req(url, data=None, headers=None, timeout=30):
    hdr = {"User-Agent": UA, "Accept": "application/json"}
    if headers:
        hdr.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdr, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


def fetch_json(url, timeout=30):
    st, txt = http_req(url, timeout=timeout)
    return json.loads(txt)


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    wid = read("v480_widgets.js")
    sw = read("sw.js")
    idx = read("index.html")
    rep = read("v483_report.js")
    about = read("about.html")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")
    wrk = read("worker/index.js")
    css = read("styles.css")
    wcss = read("v480_widgets.css")
    i18n = read("i18n-data.js")

    check("버전 4.12.3 — app·v480_widgets·v483_report·sw ml-v4.12.3·?v=4.12.3·manifest",
          "const VERSION = 'v4.12.3';" in app and "const VERSION = '4.12.3';" in wid
          and "var VERSION = '4.12.3';" in rep and "const VERSION = 'ml-v4.12.3';" in sw
          and 'app.js?v=4.12.3' in idx and '?v=4.12.2' not in idx
          and '?v=4.12.3' in about and '?v=4.12.3' in man and '?v=4.12.3' in wman
          and '4.12.2' not in man and '4.12.2' not in wman)
    check("워커 v1.9.22·site 4.12.3·AI_PROMPT_VER 1.9.22",
          "v: '1.9.22'" in wrk and "site: '4.12.3'" in wrk and "const AI_PROMPT_VER = '1.9.22';" in wrk)
    m_latest = re.search(r"const NOTICE_LATEST = '([^']+)';", wid)
    check("공지사항 최상단 v4.12.3 4개국어 · NOTICE_LATEST 4.12.3",
          m_latest is not None and m_latest.group(1) == "4.12.3"
          and re.search(r'ver: "v4\.12\.3", date: "2026\.12\.21"', wid) is not None
          and wid.index('ver: "v4.12.3"') < wid.index('ver: "v4.12.2"')
          and "Korean stock prices steady" in wid and "韩国股价不再跳动" in wid and "韓国株の価格ちらつき修正" in wid)

    # P0
    check("P0-1 applyKrList 가드 — 60초 내 실시간·nxtLive 이면 state.quotes 덮지 않음",
          "const fresh = old && isNum(old.ts) && (Date.now() - old.ts < 60000);" in app
          and "if (!fresh && !nxtLive(it)) {" in app)
    check("P0-2 tick() 국장 목록 상위 18종목 pollKr 합류(중복 제거·최대 24종)",
          "const listCodes = (state.tab === 'stk' && stkView.market === 'KR') ? krAll.items.slice(0, 18).map(it => it.key) : [];" in app
          and "Array.from(new Set([].concat(listCodes, krCodes, wEtf, wKr))).slice(0, 24)" in app)
    check("P0-3 NXT 배지 — krStkRowHtml·stkPaintQuotes·styles.css .badge.nxt (#8b5cf6)",
          'class="badge nxt" data-nxtb' in app and "nxEl.textContent = nxtLabel(nx);" in app
          and ".badge.nxt{ color:#8b5cf6;" in css)
    check("P0-4 applyNaver 방어 — overMarketPriceInfo 누락 시 같은 세션 OPEN nx(15분) 유지",
          "if (!nx) {" in app and "const sameWin = onx.sess === 'pre'" in app
          and "Date.now() - onx.ts < 15 * 60e3" in app)
    check("P0-5 거래대금 0 → NXT 거래대금·개장 전·– (nxtParse value 포함)",
          "value: num(om.accumulatedTradingValueRaw ?? om.accumulatedTradingValue)," in app
          and "function krValTxt(it)" in app and "return (!t.weekend && t.mins < 540) ? '개장 전' : '–';" in app
          and "krValTxt(it)" in app and "valEl.textContent = krValTxt(it);" in app)

    # P1
    check("P1-1 주말 해외 추정 배지 분기 — OV_SAY nightEst 4개국어",
          "ovS(ph.weekend ? 'weekendEst' : 'nightEst')" in app
          and "nightEst: '야간 해외 추정'" in app and "nightEst: 'Overnight overseas estimate'" in app
          and "nightEst: '夜间海外估值'" in app and "nightEst: '夜間海外推定'" in app)
    check("P1-2 trBadge 장전 — phase==='pre' → '장전'",
          "if (phase === 'pre') return `<span class=\"trbadge shut\">${T('장전')}</span>`;" in app
          and app.count("T('장전')") >= 2)
    check("P1-3 워커 investingCalendar — getCalendarFilteredData POST 1순위 + __NEXT_DATA__ 폴백",
          "const INV_CAL_API = 'https://kr.investing.com/economic-calendar/Service/getCalendarFilteredData';" in wrk
          and "function invCalParseHtml(html)" in wrk and "body.set('timeZone', '88')" in wrk
          and "'x-requested-with': 'XMLHttpRequest'" in wrk and "function invCalFromNext(html)" in wrk)
    check("P1-4 장전 빈 급등 랭킹 — naverUpPrevFallback + prevDay + 프론트 안내 문구",
          "async function naverUpPrevFallback(marketType, limit)" in wrk and "prevDay = true" in wrk
          and "prevDay: !!(j && j.prevDay)" in wid and "rkPreNote:" in wid and "rkPreWait:" in wid)
    check("P1-6 선물 장중 0값 스킵 — 워커 futPtZero + 프론트 futPtZero/lineOk",
          "function futPtZero(x)" in wrk and "if (futPtZero(nv)) return st;" in wrk
          and "st.pts = st.pts.filter((x) => !futPtZero(x));" in wrk
          and "function futPtZero(x)" in app and ".filter((x) => !futPtZero(x))" in app)
    check("P1-7 AI 시점 — 수급 기준일·PREOPEN 장전 예상 4개소 + 프롬프트 규칙",
          "function flowDateLabel(ymd)" in wid and "'수급 기준일': dl" in wid
          and "'장전 예상 현재가'" in wid and "row['비고'] = '장전 예상(PREOPEN)" in wid
          and "4-1) 시점 강제" in wrk)
    check("P1-8 hsif — YSYM hsif:'^HSI' + 참고용 현물 라벨 + lineFallback undefined 변수(s) 수정",
          "hsif:'^HSI'" in app and "isHsiFut ? '참고용 현물(^HSI) (선)'" in app
          and "await lineFallback(it, range, s)" not in app and "await lineFallback(it, range)" in app)
    check("지수 탭 현물 표기 — (US TECH 100) 등 제거 · desc 4개국어 '현물 지수 · 정규장 마감 기준'",
          "ko:'S&P 500'," in app and "ko:'나스닥 100'," in app and "ko:'다우존스'," in app and "ko:'러셀 2000'," in app
          and "ko:'나스닥 100 (US TECH 100)'" not in app and "ko:'S&P 500 (US 500)'" not in app
          and "미국 기술주 100종목 현물 지수 · 정규장 마감 기준" in i18n
          and "Nasdaq 100 cash index · regular-session close" in i18n
          and "['ndx', '纳斯达克100', 'ナスダック100']" in i18n)

    # P2
    check("P2-1 헤더 아이콘 간격 3px (max-width:460px) · .hdr-tools gap 0 제거",
          ".hdr-tools{ gap:3px; }" in css and ".hdr-tools{ gap:0; }" not in css)
    check("P2-2 개미놀이터 부제 — 카드 부제 줄바꿈 유지 · 기도예배당 긴 부제는 숨김(슬림화)",
          "class=\"w480-pr-sub\"" in wid and ".w480-hd-t small.w480-pr-sub{" in wcss
          and ".w480-sp-world .w480-pr-churchsub{ display:none !important; }" in wcss
          and ".w480-sp-world .w480-sp-tool-lb{ display:none !important; }" in wcss)
    dead = ['prayer/seeds', 'report/cron', 'report/v484', 'report/8slot', 'fut_intraday', 'fut_night', 'fut_night_close', 'hk_spark']
    feats_line = next((l for l in wrk.splitlines() if "feats: [" in l), "")
    check("P2-3 /health feats — 404 8개 제거 + investing/calendar 추가",
          all(("'" + d + "'") not in feats_line for d in dead) and "'investing/calendar'" in feats_line)

    # v4.12.3 추가 UI
    check("슬림 장소 드롭다운 — [📍 현재공간 ▾] · 7탭 팝오버(평소·전체화면 공통) · aria-expanded 토글",
          "placeTxt.textContent = '📍 ' + T(curMeta.ttl);" in wid
          and "if (placeLb) placeLb.addEventListener('click', () => {\n      spTabsSet(!spTabsOpen);\n    });" in wid
          and ".w480-sp-world .w480-sp-tabs{ display:none; }" in wcss
          and ".w480-sp-world.sp-tabs-open .w480-sp-tabs{" in wcss
          and ".w480-sp-world .w480-sp-placelb{" in wcss and "height:32px" in wcss)
    check("전체화면 3D 짧은 탭 → 하단 시트 닫기 훅 — SP3D_TAP.fn · 드래그(moved≥8) 제외 · 바닥탭 이동 건너뜀",
          "const SP3D_TAP = { fn: null, closedAt: 0 };" in wid
          and "if (wasSingle && d0 && d0.moved < 8 && e.type === 'pointerup') {\n        try { if (SP3D_TAP.fn) SP3D_TAP.fn(e, canvas); } catch (_) {}" in wid
          and "if (cur && cur.open) { try { cur.setOpen(''); } catch (_) {} SP3D_TAP.closedAt = performance.now(); return; }" in wid
          and wid.count("!(SP3D_TAP.closedAt && performance.now() - SP3D_TAP.closedAt < 150)") == 2)
    check("리포트 공유 카드 푸터 — marketlive.kr 단독 (?nav=report·https:// 제거) · 앱 전역 푸터/공유문 정리",
          "p.text(W - PAD, cy, 'marketlive.kr', F(800, 24), TX, 'right');" in rep
          and "marketlive.kr/?nav=report" not in rep.split("canvas")[-1]
          and "' · marketlive.kr'" in app and "' · marketlive.kr'" in wid
          and "https://${CAP_SITE}" not in app and "const url = CAP_SITE;" in app
          and "https://marketlive.kr/" not in rep.replace("https://marketlive.kr/?nav=report", "")
          and "· https://marketlive.kr" not in wid.split("/* 푸터")[0])
    check("리포트 지표 실시간 덮어쓰기 중단 — applyLive 즉시 return (본문·표 단일 스냅샷 일치)",
          "function applyLive() {\n    /* v4.12.3 · 리포트 본문과 표 숫자 100% 일치" in rep
          and "function applyLiveLegacy() {" in rep
          and "if (!state.date) loadLive(false);" not in rep)
    check("워커 리포트 미국 선물 — rptUsFutures(investingFutures 우선) · rptCollect·rptLiveSnapshot 적용",
          "async function rptUsFutures(env)" in wrk and "const d = await investingFutures();" in wrk
          and "['ustech100', 'NQ=F', '나스닥100 선물'], ['us500', 'ES=F', 'S&P500 선물'], ['us30', 'YM=F', '다우 선물'], ['us2000', 'RTY=F', '러셀2000 선물']" in wrk
          and wrk.count("rptSafe(rptUsFutures(env), 14000)") == 2)


# ══════════════════════════ 워커 라이브 데이터 ══════════════════════════
def worker_checks(do_report=False):
    try:
        st, txt = http_req(WORKER + "/health")
        h = json.loads(txt)
        feats = h.get("feats") or []
        dead = ['prayer/seeds', 'report/cron', 'report/v484', 'report/8slot', 'fut_intraday', 'fut_night', 'fut_night_close', 'hk_spark']
        check("[worker] /health — v1.9.22 · site 4.12.3 · feats investing/calendar 포함 · 404 8개 없음",
              h.get("v") == "1.9.22" and h.get("site") == "4.12.3" and "investing/calendar" in feats
              and not any(d in feats for d in dead), {"v": h.get("v"), "site": h.get("site")})
    except Exception as e:
        check("[worker] /health", False, repr(e))

    try:
        st, txt = http_req(WORKER + "/investing/calendar")
        d = json.loads(txt)
        ev = d.get("events") or []
        have = [e for e in ev if e.get("currency") and e.get("event") and e.get("ts")]
        check(f"[worker] /investing/calendar — HTTP {st} · ok:{d.get('ok')} · via {d.get('via')} · 이벤트 {len(ev)}행 (필수필드 {len(have)}행)",
              st == 200 and d.get("ok") is True and len(ev) >= 5 and len(have) == len(ev),
              {"count": d.get("count"), "fired": d.get("fired"), "via": d.get("via"), "first": ev[0] if ev else None})
    except Exception as e:
        check("[worker] /investing/calendar", False, repr(e))

    try:
        d = fetch_json(WORKER + "/kis/trend/market?market=FUT&days=8")
        pts = ((d.get("intraday") or {}).get("pts") or [])
        bad = [p for p in pts if not any(abs(float(p.get(k) or 0)) > 0 for k in ("p", "f", "o"))]
        check(f"[worker] /kis/trend/market?market=FUT — intraday {len(pts)}점 · 전부 0인 점 {len(bad)}개",
              d.get("ok") is True and len(pts) >= 1 and len(bad) == 0, {"pts": pts[-3:], "bad": bad})
    except Exception as e:
        check("[worker] /kis/trend/market?market=FUT", False, repr(e))

    try:
        d = fetch_json(WORKER + "/ranking/kr?type=up&market=all&limit=10")
        check("[worker] /ranking/kr?type=up — ok:true · 10행 · prevDay 필드 존재",
              d.get("ok") is True and len(d.get("rows") or []) == 10 and "prevDay" in d,
              {"note": d.get("note"), "prevDay": d.get("prevDay"), "n": len(d.get("rows") or [])})
    except Exception as e:
        check("[worker] /ranking/kr?type=up", False, repr(e))

    # nqf 회귀 0 (v4.12.2)
    try:
        items = fetch_json(WORKER + "/investing/futures").get("items") or {}
        q = items.get("ustech100") or {}
        dd = fetch_json(WORKER + "/investing/candles?id=nqf&tf=p1d&limit=100")
        cs = dd.get("candles") or []
        last = cs[-1] if cs else {}
        prev = cs[-2] if len(cs) > 1 else {}
        gap = abs(last.get("c", 0) - q.get("last", 0)) / max(1e-9, q.get("last", 1)) * 100
        last_drop = (1 - last.get("c", 0) / last.get("o", 1)) if last.get("o") else 0
        open_gap = abs(last.get("o", 0) / prev.get("c", 1) - 1) if (last.get("o") and prev.get("c")) else 0
        recent = cs[-20:]
        recent_worst = max([(1 - c["c"] / c["o"]) for c in recent if c.get("o")] or [0])
        check(f"[worker] nqf 일봉 회귀 0 — 종가 {last.get('c')} ≈ 상단 {q.get('last')} ({gap:.3f}%) · 마지막 봉 하락 {last_drop*100:.2f}% · 시가 갭 {open_gap*100:.2f}% · 최근 20봉 최대 하락 {recent_worst*100:.2f}%",
              dd.get("ok") is True and len(cs) >= 50 and gap < 0.3 and last_drop < 0.02 and open_gap < 0.03 and recent_worst < 0.08
              and last.get("h", 0) <= q.get("high", 0) * 1.002 and last.get("l", 0) >= q.get("low", 0) * 0.995,
              {"candle": last, "top": {"last": q.get("last"), "high": q.get("high"), "low": q.get("low")}})
    except Exception as e:
        check("[worker] nqf 회귀", False, repr(e))

    if do_report:
        try:
            inv = fetch_json(WORKER + "/investing/futures").get("items") or {}
            d = fetch_json(WORKER + "/report/daily?type=urgent&refresh=1&dry=1", timeout=150)
            r = d.get("report") or {}
            ms = {m.get("key"): m for m in (r.get("metrics") or [])}
            fut = r.get("facts", {}).get("usFut") or []
            nq_v = float(str(ms.get("nqf", {}).get("value", "0")).replace(",", "") or 0)
            es_v = float(str(ms.get("esf", {}).get("value", "0")).replace(",", "") or 0)
            inv_tech = inv.get("ustech100", {}).get("last", 0)
            inv_500 = inv.get("us500", {}).get("last", 0)
            ok_match = (inv_tech > 0 and abs(nq_v - inv_tech) / inv_tech < 0.005
                        and inv_500 > 0 and abs(es_v - inv_500) / inv_500 < 0.005)
            ok_src = len(fut) >= 3 and all(x.get("src") == "investing" for x in fut)
            # 본문 ↔ 지표 숫자 일치 (rptNumberAudit 와 같은 규칙 · 소수 trailing zero 무시)
            text = " ".join((r.get("summary") or []) + [p for s in (r.get("sections") or []) for p in (s.get("paras") or [])] + [r.get("strategy") or ""])
            tokens = re.findall(r"\d[\d,]*(?:\.\d+)?", text)
            allowed = set()

            def add_floats(s):
                for x in re.findall(r"\d[\d,]*(?:\.\d+)?", s):
                    try:
                        allowed.add(float(x.replace(",", "")))
                    except Exception:
                        pass
            add_floats(json.dumps(r.get("facts"), ensure_ascii=False))
            add_floats(json.dumps(r.get("metrics"), ensure_ascii=False))
            add_floats(str(r.get("facts", {}).get("asOf", "")))
            bad = []
            for t in tokens:
                c = t.replace(",", "")
                if re.fullmatch(r"\d{1,2}", c) and int(c) <= 12:
                    continue
                if re.fullmatch(r"(19|20)\d\d", c):
                    continue
                try:
                    if float(c) in allowed:
                        continue
                except Exception:
                    pass
                bad.append(t)
            check(f"[worker] 리포트(드라이빌드, {r.get('source')}) — nqf {ms.get('nqf', {}).get('value')} ≈ 인베스팅 {inv_tech} · esf {ms.get('esf', {}).get('value')} ≈ {inv_500} · usFut 전부 investing",
                  d.get("ok") is True and ok_match and ok_src,
                  {"nqf": ms.get("nqf"), "esf": ms.get("esf"), "fut": [(x.get("key"), x.get("v"), x.get("src")) for x in fut]})
            check(f"[worker] 리포트 본문↔지표 숫자 일치 — 본문 숫자 토큰 {len(tokens)}개 중 facts·metrics 에 없는 값 {len(bad)}개",
                  len(tokens) > 30 and len(bad) == 0, {"bad": bad[:20], "model": r.get("model"), "aiCheck": r.get("aiCheck")})
        except Exception as e:
            check("[worker] 리포트 드라이빌드", False, repr(e))


def fetch_inv_html_1218():
    body = urllib.parse.urlencode({
        "dateFrom": "2026-12-18", "dateTo": "2026-12-18", "timeZone": "88",
        "timeFilter": "timeRemain", "currentTab": "custom", "limit_from": "0",
    }).encode()
    st, txt = http_req("https://kr.investing.com/economic-calendar/Service/getCalendarFilteredData", data=body,
                       headers={"X-Requested-With": "XMLHttpRequest", "Referer": "https://kr.investing.com/economic-calendar/",
                                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                                "Accept-Language": "ko-KR,ko;q=0.9",
                                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"})
    return st, json.loads(txt).get("data", "")


# ══════════════════════════ 브라우저 런타임 ══════════════════════════
async def new_ctx(b):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True,
                              is_mobile=True, user_agent=UA, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", lambda m: errs.append("console:" + m.text) if (m.type == "error" and not any(
        k in m.text for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR", "ERR_",
                              "THREE.WebGLProgram: Shader Error 0 - VALIDATE_STATUS false"))) else None)
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url) else None)
    return ctx, pg, errs, bad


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
            await pg.wait_for_timeout(450)
    return path


async def dismiss_transient(pg):
    try:
        await pg.evaluate("() => { document.querySelectorAll('.w480-ci-toast').forEach(e => e.remove()); }")
    except Exception:
        pass


CH_JS = r"""
(id) => {
  const it = CH.item, q = state.quotes[id] || {}, cs = CH.candles || [];
  const last = cs[cs.length - 1] || null;
  const dp = (it && typeof dpOf === 'function') ? dpOf(it, q.p) : 2;
  const fm = (v) => (typeof fmt === 'function' && isNum(v)) ? fmt(v, dp) : '';
  const norm = (el) => el ? el.textContent.replace(/\s+/g, '') : '';
  const legendEl = document.querySelector('#chartLegend'), drEl = document.querySelector('#dRange'),
        dpEl = document.querySelector('#dPrice'), msgEl = document.querySelector('#chartMsg');
  const n = cs.length;
  let crash = 0, worst = 0, worstAt = null, joinGap = 0;
  for (let i = 0; i < n; i++) {
    const c = cs[i];
    if (!(c.o > 0)) continue;
    const drop = 1 - c.c / c.o;
    if (drop > worst) { worst = drop; worstAt = { i, t: c.t, o: c.o, h: c.h, l: c.l, c: c.c }; }
    if (drop > 0.01) crash++;
    if (i > 0 && cs[i - 1].c > 0) { const g = Math.abs(c.c / cs[i - 1].c - 1); if (g > joinGap) joinGap = g; }
  }
  const lt = last || {};
  const lastDrop = (lt.o > 0 && isNum(lt.c)) ? (1 - lt.c / lt.o) : 0;
  const prevC = n > 1 ? cs[n - 2].c : NaN;
  const openGap = (n > 1 && prevC > 0 && lt.o > 0) ? Math.abs(lt.o / prevC - 1) : 0;
  let recentWorst = 0;
  for (let i = Math.max(0, n - 20); i < n; i++) { const c = cs[i]; if (c.o > 0) recentWorst = Math.max(recentWorst, 1 - c.c / c.o); }
  const noteEl = document.querySelector('#chartNote');
  return {
    id: it && it.id, range: CH.range, src: CH.src, qsrc: CH.qsrc, n, busy: !!CH.busy, lineOnly: !!CH.lineOnly,
    reason: CH.reason || '', last, worst, worstAt, crash, joinGap, lastDrop, openGap, recentWorst, prevC,
    msg: msgEl ? msgEl.textContent.trim() : '', msgHidden: !!(msgEl && msgEl.hidden),
    noteTxt: noteEl ? noteEl.textContent.trim() : '', noteHidden: !!(noteEl && noteEl.hidden),
    legendNorm: norm(legendEl), dRangeNorm: norm(drEl), dPriceNorm: norm(dpEl),
    chartSrc: norm(document.querySelector('#chartSrc')),
    top: { p: fm(q.p), high: fm(q.high), low: fm(q.low) },
    q: { p: q.p, high: q.high, low: q.low, prev: q.prev },
    ovf: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}
"""


async def wait_chart(pg, ids, range_, qsrc="inv", ms=25000):
    try:
        await pg.wait_for_function(
            """([ids, range_, qsrc]) => typeof CH !== 'undefined' && CH.item && ids.includes(CH.item.id)
                 && CH.range === range_ && !CH.busy && CH.candles && CH.candles.length > 2
                 && (!qsrc || CH.qsrc === qsrc)""",
            arg=[ids, range_, qsrc], timeout=ms)
        # maybeLiveTick 이 마지막 봉·범례를 상단 현재가로 맞출 때까지 최대 9초
        try:
            await pg.wait_for_function(
                """(ids) => { const q = state.quotes[CH.item.id], cs = CH.candles || [], l = cs[cs.length - 1];
                     if (!(ids.includes(CH.item.id) && q && l && Math.abs(l.c - q.p) <= Math.max(0.02, q.p * 2e-5))) return false;
                     const s = fmt(q.p, dpOf(CH.item, q.p));
                     const lg = document.querySelector('#chartLegend'), dp = document.querySelector('#dPrice');
                     return !!(lg && dp && lg.textContent.replace(/\\s+/g, '').includes(s)
                               && dp.textContent.replace(/\\s+/g, '').includes(s)); }""",
                arg=ids, timeout=9000)
        except Exception:
            pass
        return True
    except Exception:
        return False


SAMPLE_JS = r"""
(names) => {
  const out = {};
  const rows = [...document.querySelectorAll('.stkrow')];
  for (const nm of names) {
    const el = rows.find(r => (r.querySelector('.r-name')?.textContent || '').trim() === nm);
    if (!el) { out[nm] = null; continue; }
    const id = el.dataset.id;
    const q = state.quotes[id] || {};
    const nxEl = el.querySelector('[data-nxtb]');
    out[nm] = {
      id,
      px: (el.querySelector('.px')?.textContent || '').replace(/\s+/g, ''),
      chg: (el.querySelector('.chg')?.textContent || '').replace(/\s+/g, ''),
      val: (el.querySelector('[data-stkval]')?.textContent || '').trim(),
      stateP: q.p, statePrev: q.prev, stateTs: q.ts, src: q.src, mst: q.mst || '',
      nx: q.nx ? q.nx.status : '', nxHidden: nxEl ? !!nxEl.hidden : null,
      hasBadge: !!nxEl,
    };
  }
  return out;
}
"""


def flicker_stats(series):
    """A→B→A 로 되돌아온 횟수(깜빡임)."""
    arr = [x for x in series if x is not None]
    rev = 0
    for i in range(len(arr)):
        for k in range(i + 2, len(arr)):
            if arr[k] == arr[i] and any(x != arr[i] for x in arr[i + 1:k]):
                rev += 1
                break
    return rev


EXTRA_JS = r"""
() => {
  const R = (sel) => { const e = document.querySelector(sel); if (!e) return null; const b = e.getBoundingClientRect(); return {t: Math.round(b.top), b: Math.round(b.bottom), h: Math.round(b.height), l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width)}; };
  const world = document.querySelector('.w480-sp-world');
  const pane = world.querySelector('.w480-sp-pane.on');
  const say = pane.querySelector('.w480-saybar');
  const actBtns = [...pane.querySelectorAll('.w480-zone-act button, .w480-sp-ctl button, .w480-pr-ctl button')].filter(e => e.offsetParent !== null);
  const firstAct = actBtns.length ? Math.min(...actBtns.map(b => b.getBoundingClientRect().top)) : null;
  const lastAct = actBtns.length ? Math.max(...actBtns.map(b => b.getBoundingClientRect().bottom)) : null;
  const tabbar = document.querySelector('.tabbar, nav.bottom, #tabbar');
  const tb = tabbar ? tabbar.getBoundingClientRect() : null;
  const doc = document.documentElement;
  return {
    vh: window.innerHeight, scrollY: Math.round(window.scrollY),
    bar: R('.w480-sp-bar'), row1: R('.w480-sp-row1'), row2: R('.w480-sp-row2'), placelb: R('.w480-sp-placelb'),
    tabsDisplay: getComputedStyle(world.querySelector('.w480-sp-tabs')).display,
    subH: R('.w480-pr-churchsub') ? R('.w480-pr-churchsub').h : 0,
    subDisp: getComputedStyle(document.querySelector('.w480-pr-churchsub')).display,
    cardHd: R('.w480-pr > .w480-hd'), prsub: R('.w480-pr-sub'),
    stage: R('.w480-sp-pane.on .w480-pr-3d'),
    say: say ? {t: Math.round(say.getBoundingClientRect().top), b: Math.round(say.getBoundingClientRect().bottom), h: Math.round(say.getBoundingClientRect().height)} : null,
    firstAct: Math.round(firstAct), lastAct: Math.round(lastAct), nAct: actBtns.length,
    tabbarTop: tb ? Math.round(tb.top) : null,
    ovf: doc.scrollWidth - doc.clientWidth,
    placeTxt: (document.querySelector('.w480-sp-placetxt') || {}).textContent,
    placeBtnH: R('.w480-sp-placelb') ? R('.w480-sp-placelb').h : 0,
    tabsHiddenDefault: getComputedStyle(world.querySelector('.w480-sp-tabs')).display === 'none',
    wxH: R('.w480-sp-wxbtn') ? R('.w480-sp-wxbtn').h : 0,
  };
}
"""


async def runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx, pg, errs, bad = await new_ctx(b)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_function("() => typeof state !== 'undefined' && VERSION === 'v4.12.3'", timeout=35000)
    await pg.wait_for_function("() => !!document.querySelector('#list .row, .home')", timeout=30000)
    await pg.wait_for_timeout(1500)
    await dismiss_transient(pg)
    await pg.evaluate("() => { document.querySelectorAll('.w480-ci-toast,[id^=\"evb\"],.evb').forEach(e => e.remove()); }")

    # ── 1) 헤더 ──
    hdr = await pg.evaluate("""() => {
      const r = el => { const b = el.getBoundingClientRect(); return { l: b.left, r: b.right, w: b.width }; };
      const tools = document.querySelector('.hdr-tools');
      const kids = [...tools.children].filter(e => !e.hidden && getComputedStyle(e).display !== 'none').map(e => ({ id: e.id || e.className, ...r(e) }));
      const gaps = [];
      for (let i = 1; i < kids.length; i++) gaps.push(Math.round((kids[i].l - kids[i - 1].r) * 10) / 10);
      const brand = r(document.querySelector('.brand'));
      return { ovf: document.documentElement.scrollWidth - document.documentElement.clientWidth,
               gaps, minGap: Math.min(...gaps), brand, kids };
    }""")
    check(f"[{tag}] 헤더 390px — 가로 넘침 {hdr['ovf']} · 아이콘 사이 최소 간격 {hdr['minGap']}px (≥2px)",
          hdr["ovf"] <= 0 and hdr["minGap"] >= 2 and hdr["brand"]["r"] <= hdr["kids"][0]["l"] + 0.5, hdr)
    sp = await shot(pg, os.path.join(OUT, f"v4123-{tag}-home.png"))
    check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp), sp)

    # ── 2) 지수 탭 이름 + ndx 설명 ──
    await pg.evaluate("() => { setNav('market'); selectTab('idx'); }")
    await pg.wait_for_timeout(1500)
    names = await pg.evaluate("() => [...document.querySelectorAll('#list .row .r-name')].map(e => e.textContent.trim())")
    check(f"[{tag}] 지수 탭 이름 — S&P 500·나스닥 100·다우존스·러셀 2000 (US TECH 100 등 제거)",
          all(n in names for n in ["S&P 500", "나스닥 100", "다우존스", "러셀 2000"])
          and not any("(US" in n for n in names), names[:10])
    await pg.evaluate("() => openSheet('ndx')")
    await pg.wait_for_timeout(1800)
    desc = await pg.evaluate("() => (document.querySelector('.d-desc') || {}).textContent || ''")
    check(f"[{tag}] 나스닥 100 상세 설명 — '현물 지수 · 정규장 마감 기준' 포함 (인베스팅 CFD 문구 없음)",
          "현물 지수" in desc and "정규장 마감 기준" in desc and "인베스팅" not in desc, desc)
    sp = await shot(pg, os.path.join(OUT, f"v4123-{tag}-idx-desc.png"))
    check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp), sp)
    await pg.evaluate("() => { const b = document.querySelector('#sheetClose'); if (b) b.click(); }")
    await pg.wait_for_timeout(600)

    # ── 3) 국장 주식 탭 — 36초·3초 샘플링 ──
    await pg.evaluate("() => { selectTab('stk'); if (stkView.market !== 'KR') stkView.market = 'KR'; }")
    try:
        await pg.wait_for_function("() => document.querySelectorAll('.stkrow').length >= 20 && state.quotes.samsung && state.quotes.samsung.p > 0", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(2500)
    samples = []
    for i in range(13):
        s = await pg.evaluate(SAMPLE_JS, TARGETS)
        samples.append(s)
        if i == 0:
            sp = await shot(pg, os.path.join(OUT, f"v4123-{tag}-stk-kr.png"))
            check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp), sp)
        if i < 12:
            await pg.wait_for_timeout(3000)
    detail = {}
    ok_all = True
    for nm in TARGETS:
        seq = [s.get(nm) for s in samples]
        if any(x is None for x in seq):
            ok_all = False
            detail[nm] = {"missing": True}
            continue
        pxs = [x["px"] for x in seq]
        chgs = [x["chg"] for x in seq]
        rev = flicker_stats(pxs)
        revc = flicker_stats(chgs)
        prev_c = seq[0].get("statePrev")

        def px_num(s):
            try:
                return int(float(str(s).replace(",", "").replace("원", "").strip()))
            except Exception:
                return None
        # 종가(전일 종가) 누출 = 표시 가격이 전일 종가인데 실시간 quote 는 다른 값 (P0-1 목록 API 덮어쓰기 신호)
        leak = sum(1 for x in seq if prev_c and px_num(x["px"]) == prev_c and x["stateP"] != prev_c)
        # 실제 깜빡임 = 다른 값 사이를 오간 뒤 전일 종가로 되돌아온 경우
        arrn = [px_num(p) for p in pxs]
        rev_to_prev = 0
        for i in range(len(arrn)):
            for k in range(i + 2, len(arrn)):
                if arrn[k] == arrn[i] and any(v != arrn[i] for v in arrn[i + 1:k]):
                    if prev_c and arrn[k] == prev_c:
                        rev_to_prev += 1
                    break
        bohap = sum(1 for c in chgs if "보합" in c)
        bohap_bad = sum(1 for x in seq if "보합" in x["chg"] and px_num(x["px"]) != x["stateP"])
        badges = all(x["hasBadge"] for x in seq)
        fresh = all(x["stateTs"] and (time.time() * 1000 - x["stateTs"]) < 60000 for x in seq[-2:])
        detail[nm] = {"id": seq[0]["id"], "prev": prev_c, "px": pxs, "chg": chgs[-1], "revertPx": rev, "revertChg": revc,
                      "revToPrev": rev_to_prev, "leak": leak, "bohap": bohap, "bohapBad": bohap_bad,
                      "badge": badges, "fresh": fresh,
                      "nxHidden": seq[-1]["nxHidden"], "val": seq[-1]["val"], "stateP": seq[-1]["stateP"]}
        if leak or rev_to_prev or bohap_bad or not badges or not fresh:
            ok_all = False
    check(f"[{tag}] 국장 주식 36초 샘플링(3초×13회) — 4종목 깜빡임(종가 누출·종가로 되돌아옴) 0건 · 실시간 보합 일치 · 시세 신선",
          ok_all, detail)
    check(f"[{tag}] 국장 행 배지 구조 — 4종목 모두 [data-nxtb] 보유(정규장엔 숨김)",
          all((s.get(TARGETS[0]) or {}).get("hasBadge") for s in samples if s.get(TARGETS[0])), None)
    await pg.wait_for_timeout(1200)
    sp = await shot(pg, os.path.join(OUT, f"v4123-{tag}-stk-kr-after.png"))
    check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp), sp)

    # ── 4) nqf 회귀 0 ──
    await pg.evaluate("() => openSheet('nqf')")
    await pg.evaluate("() => setRange('D')")
    ok = await wait_chart(pg, ["nqf"], "D")
    s = await pg.evaluate(CH_JS, "nqf")
    last, q = s["last"] or {}, s["q"]
    tol = 0.03
    check(f"[{tag}] nqf 일봉 — 출처 '{s['src']}'(qsrc={s['qsrc']}) · {s['n']}봉 · 상단 {q['p']} / 고 {q['high']} / 저 {q['low']} = 마지막 봉 {last.get('c')}/{last.get('h')}/{last.get('l')} · 오류 숨김 {s['msgHidden']}",
          ok and s["src"].startswith("인베스팅 · 일봉") and s["qsrc"] == "inv" and s["n"] > 100 and not s["msg"] and s["msgHidden"]
          and abs(last.get("c", 0) - q["p"]) / max(1e-9, q["p"]) <= 0.003
          and last.get("h", 0) <= q["high"] * 1.002 and last.get("l", 0) >= q["low"] * 0.995
          and q["low"] <= q["p"] <= q["high"],
          {"candle": last, "q": q})
    check(f"[{tag}] nqf 일봉 — 가짜 폭락 봉 없음 · 마지막 봉 하락 {s['lastDrop']*100:.2f}% · 시가 갭 {s['openGap']*100:.2f}% · 최근 20봉 최대 하락 {s['recentWorst']*100:.2f}%",
          s["lastDrop"] < 0.02 and s["openGap"] < 0.03 and s["recentWorst"] < 0.08, None)
    sp = await shot(pg, os.path.join(OUT, f"v4123-{tag}-nqf-day.png"))
    check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp), sp)
    await pg.evaluate("() => setRange('15m')")
    ok2 = await wait_chart(pg, ["nqf"], "15m")
    s2 = await pg.evaluate(CH_JS, "nqf")
    l2, q2 = s2["last"] or {}, s2["q"]
    check(f"[{tag}] nqf 15분봉 — 출처 '{s2['src']}' · {s2['n']}봉 · 마지막 봉 종가 {l2.get('c')} = 상단 {q2['p']} · 가짜 폭락 봉 {s2['crash']}개 (최대 하락 {s2['worst']*100:.2f}% · 최대 점프 {s2['joinGap']*100:.2f}%)",
          ok2 and s2["src"].startswith("인베스팅 · 15분") and s2["qsrc"] == "inv" and s2["n"] > 100 and not s2["msg"] and s2["msgHidden"]
          and abs(l2.get("c", 0) - q2["p"]) <= tol and s2["crash"] == 0 and s2["worst"] < 0.01 and s2["joinGap"] < 0.05
          and l2.get("c", 0) >= l2.get("o", 0) * 0.99 and s2["top"]["p"] in s2["legendNorm"],
          {"last": l2, "q": q2, "worstAt": s2["worstAt"]})
    await pg.evaluate("() => { const b = document.querySelector('#sheetClose'); if (b) b.click(); }")
    await pg.wait_for_timeout(700)

    # ── 5) hsif 상세 차트 ──
    await pg.evaluate("() => openSheet('hsif')")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => setRange('D')")
    try:
        await pg.wait_for_function("() => CH.item && CH.item.id === 'hsif' && !CH.busy && ((CH.candles && CH.candles.length > 2) || !(document.querySelector('#chartMsg')||{}).hidden)", timeout=30000)
    except Exception:
        pass
    hs = await pg.evaluate(CH_JS, "hsif")
    hlast = hs["last"] or {}
    check(f"[{tag}] hsif 상세 차트 — 선 로드 {hs['n']}점 · lineOnly {hs['lineOnly']} · 출처 '{hs['src']}' · chartSrc '{hs['chartSrc']}' · 오류 숨김 {hs['msgHidden']}",
          hs["id"] == "hsif" and hs["n"] > 50 and hs["lineOnly"] and "참고용 현물" in hs["src"] and "^HSI" in hs["chartSrc"]
          and hs["msgHidden"] and not hs["msg"], {"src": hs["src"], "chartSrc": hs["chartSrc"], "n": hs["n"],
                                                 "reason": hs["reason"], "note": hs["noteTxt"][:120], "last": hlast, "q": hs["q"]})
    check(f"[{tag}] hsif 안내 — 참고용 현물(^HSI) 선차트 이유 노출",
          "참고용 현물" in hs["reason"] and "참고용 현물" in hs["noteTxt"] and not hs["noteHidden"],
          {"reason": hs["reason"], "note": hs["noteTxt"][:160]})
    sp = await shot(pg, os.path.join(OUT, f"v4123-{tag}-hsif.png"))
    check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp), sp)
    await pg.evaluate("() => { const b = document.querySelector('#sheetClose'); if (b) b.click(); }")
    await pg.wait_for_timeout(600)

    # ── 6) 캘린더 ──
    await pg.evaluate("() => setNav('calendar')")
    await pg.wait_for_timeout(1200)
    try:
        await pg.wait_for_function("() => (typeof INV !== 'undefined') && (INV.data && INV.data.length > 0)", timeout=14000)
    except Exception:
        await pg.evaluate("() => { try { loadInvCal(true); } catch (_) {} }")
        try:
            await pg.wait_for_function("() => (typeof INV !== 'undefined') && (INV.data && INV.data.length > 0)", timeout=12000)
        except Exception:
            pass
    await pg.wait_for_timeout(1500)
    cal = await pg.evaluate("""() => ({
      n: (INV.data || []).length, err: INV.err || '', fired: INV.fired || 0, updated: INV.updated || '',
      cev: document.querySelectorAll('.cev').length,
    })""")
    check(f"[{tag}] 캘린더 — INV.data {cal['n']}행 · 오류 '{cal['err']}' · 표시 이벤트 {cal['cev']}개",
          cal["n"] >= 5 and not cal["err"] and cal["cev"] >= 1, cal)
    sp = await shot(pg, os.path.join(OUT, f"v4123-{tag}-calendar.png"))
    check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp), sp)

    # ── 7) AI 컨텍스트 — PREOPEN 장전 예상 · 수급 기준일 ──
    ai = await pg.evaluate("""async () => {
      const t = ML_V480._test;
      const orig = state.quotes.kospi ? Object.assign({}, state.quotes.kospi) : null;
      if (state.quotes.kospi) state.quotes.kospi.mst = 'PREOPEN';
      let ctx = null, err = '';
      try { ctx = await t.gatherMarketFacts('market', '오늘 코스피 어때?'); } catch (e) { err = String(e); }
      if (orig) state.quotes.kospi = orig;
      const idx = (ctx && ctx['국내 지수'] || []).find(x => String(x['지수'] || '').includes('코스피')) || null;
      const flow = (ctx && ctx['코스피 수급(억원)']) || null;
      const fDemo = { t: { kind: 'index', id: 'kospi', name: '코스피', code: 'KOSPI' }, name: '코스피', code: 'KOSPI', market: '',
        quote: { p: 5277.96, c: 127.48, pc: 2.48, src: '앱', mst: 'PREOPEN' }, stats: null, val: {}, flows: [], research: [], news: [],
        indexFlow: { foreign: -2675, inst: 4410, personal: -2574, date: '20261218', dateLabel: t.flowDateLabel('20261218') } };
      const out = t.aiContextOf(fDemo);
      return { err, idx, flow, outPx: out['시세'] || null, outFlow: out['지수 수급(억원)'] || null, outFlowNote: out['지수 수급 안내'] || '' };
    }""")
    ok_ai = (ai["idx"] and "장전 예상" in str(ai["idx"].get("지수")) and "장전 예상" in str(ai["idx"].get("비고"))
             and ai["flow"] and re.search(r"\d{2}/\d{2}\((오늘|직전 거래일)\)", str(ai["flow"].get("수급 기준일")))
             and "장전 예상 현재가" in ai["outPx"] and "PREOPEN" in str(ai["outPx"].get("시점"))
             and "(직전 거래일)" in str(ai["outFlow"].get("수급 기준일")) and "현재 수급처럼" in ai["outFlowNote"])
    check(f"[{tag}] AI 컨텍스트 — PREOPEN '장전 예상' 강제 · 수급 기준일 'MM/DD(오늘|직전 거래일)' 명시",
          bool(ok_ai), ai)

    # ── 8) 개미놀이터 — 슬림 상단 · 장소 드롭다운 · 7곳 · 조이스틱 · 날씨 · 캐릭터 · 미니게임 · 시트 탭 닫기 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(4500)
    lay = await pg.evaluate(EXTRA_JS)
    ok_lay = (lay["bar"] and lay["bar"]["h"] <= 84 and lay["subDisp"] == "none" and lay["tabsHiddenDefault"]
              and lay["placeTxt"] == "📍 예배당" and lay["placeBtnH"] >= 30
              and lay["say"] and lay["say"]["t"] >= lay["stage"]["t"] and lay["say"]["b"] <= lay["firstAct"] + 2
              and lay["firstAct"] > lay["say"]["b"] - 2
              and lay["lastAct"] <= lay["tabbarTop"] - 2 and lay["nAct"] >= 8
              and lay["scrollY"] == 0 and lay["ovf"] <= 0
              and lay["prsub"] and lay["prsub"]["h"] >= 24)
    check(f"[{tag}] 개미놀이터 첫 화면(390×844·스크롤 0) — 말풍선 {lay['say']['t'] if lay['say'] else None}~{lay['say']['b'] if lay['say'] else None} · 행동 {lay['nAct']}개 {lay['firstAct']}~{lay['lastAct']} ≤ 탭바 {lay['tabbarTop']} · 상단바 {lay['bar']['h']}px 높이",
          bool(ok_lay), lay)
    sp = await shot(pg, os.path.join(OUT, f"v4123-{tag}-extra.png"))
    check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp), sp)

    # 장소 팝오버
    await pg.evaluate("() => document.querySelector('.w480-sp-placelb').click()")
    await pg.wait_for_timeout(350)
    pop = await pg.evaluate("""() => {
      const w = document.querySelector('.w480-sp-world');
      const tabs = [...document.querySelectorAll('.w480-sp-tabs button')].map(b => { const r = b.getBoundingClientRect(); return { key: b.dataset.space, txt: b.textContent.trim(), on: b.classList.contains('on'), l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom) }; });
      return { open: w.classList.contains('sp-tabs-open'), disp: getComputedStyle(document.querySelector('.w480-sp-tabs')).display,
               aria: document.querySelector('.w480-sp-placelb').getAttribute('aria-expanded'), tabs,
               ovf: document.documentElement.scrollWidth - document.documentElement.clientWidth };
    }""")
    check(f"[{tag}] [📍 예배당 ▾] 탭 → 7개 공간 목록 팝오버 · 현재 공간 강조 · 화면 밖 없음",
          pop["open"] and pop["disp"] == "grid" and pop["aria"] == "true" and len(pop["tabs"]) == 7
          and sum(1 for t in pop["tabs"] if t["on"]) == 1 and next(t for t in pop["tabs"] if t["on"])["key"] == "church"
          and all(t["l"] >= 0 and t["r"] <= 390 for t in pop["tabs"]) and pop["ovf"] <= 0,
          {"disp": pop["disp"], "tabs": [(t["txt"], t["on"], t["l"], t["r"], t["t"]) for t in pop["tabs"]]})
    sp = await shot(pg, os.path.join(OUT, f"v4123-{tag}-extra-popover.png"))
    check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp), sp)

    # 7곳 전환 루프 (팝오버 탭 클릭 → 전환 · 팝오버 닫힘 · 활성 화면 교체)
    sp_ok, sp_det = True, {}
    for key in SPACES[1:] + ["church"]:
        if not await pg.evaluate("() => document.querySelector('.w480-sp-world').classList.contains('sp-tabs-open')"):
            await pg.evaluate("() => document.querySelector('.w480-sp-placelb').click()")
            await pg.wait_for_timeout(150)
        await pg.evaluate("(k) => document.querySelector('.w480-sp-tabs button[data-space=\"' + k + '\"]').click()", key)
        await pg.wait_for_timeout(450)
        st = await pg.evaluate("""() => ({ space: __ML_SPACES.space, open: document.querySelector('.w480-sp-world').classList.contains('sp-tabs-open'),
            paneOn: !!document.querySelector('.w480-sp-pane.on[data-pane="' + __ML_SPACES.space + '"]'),
            canvas: !!document.querySelector('.w480-sp-pane.on canvas'),
            place: (document.querySelector('.w480-sp-placetxt') || {}).textContent,
            tabsDisp: getComputedStyle(document.querySelector('.w480-sp-tabs')).display })""")
        sp_det[key] = st
        if not (st["space"] == key and not st["open"] and st["paneOn"] and st["canvas"] and st["tabsDisp"] == "none" and st["place"].startswith("📍 ")):
            sp_ok = False
    check(f"[{tag}] 7곳 전환(예배당→법당→트레이딩룸→화성→한강→하와이→길바닥→예배당) — 활성 화면·캔버스·라벨 갱신",
          sp_ok, sp_det)
    await pg.wait_for_timeout(600)

    # 조이스틱 이동
    joy = await pg.evaluate("() => { const r = document.querySelector('.w480-sp-pane.on .w480-pr-joy').getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }")
    p0 = await pg.evaluate("() => __ML_SPACES.getState().church.player")
    await pg.mouse.move(joy["x"], joy["y"])
    await pg.mouse.down()
    await pg.mouse.move(joy["x"] + 36, joy["y"], steps=4)
    await pg.wait_for_timeout(1000)
    await pg.mouse.up()
    await pg.wait_for_timeout(200)
    p1 = await pg.evaluate("() => __ML_SPACES.getState().church.player")
    check(f"[{tag}] 조이스틱 이동 — 캐릭터 x {p0['x']} → {p1['x']} (이동 {abs(p1['x']-p0['x']):.2f})",
          abs(p1["x"] - p0["x"]) > 0.1, {"p0": p0, "p1": p1})

    # 날씨 패널
    await pg.evaluate("() => document.querySelector('.w480-sp-wxbtn').click()")
    await pg.wait_for_timeout(350)
    wx1 = await pg.evaluate("""() => ({ hidden: document.querySelector('.w480-sp-drawer').hidden, tab: document.querySelector('.w480-sp-drawer').getAttribute('data-spd-tab'),
      btn: document.querySelector('.w480-sp-wxbtn').getAttribute('aria-expanded'), items: document.querySelectorAll('.w480-sp-wx [data-wx]').length })""")
    await pg.evaluate("() => document.querySelector('.w480-sp-wx [data-wx=\"rain\"]').click()")
    await pg.wait_for_timeout(500)
    wx2 = await pg.evaluate("() => ({ pref: __ML_SPACES.weather.pref, eff: __ML_SPACES.weather.eff, ar: document.querySelector('.w480-sp-wx [data-wx=\"rain\"]').getAttribute('aria-pressed') })")
    await pg.evaluate("() => document.querySelector('.w480-sp-wx [data-wx=\"auto\"]').click()")
    await pg.wait_for_timeout(300)
    wx3 = await pg.evaluate("() => __ML_SPACES.weather.pref")
    await pg.evaluate("() => document.querySelector('.w480-sp-wxbtn').click()")
    await pg.wait_for_timeout(250)
    check(f"[{tag}] 날씨 패널 — 열림(tab {wx1['tab']}, 날씨 버튼 {wx1['items']}개) · 비 선택 → pref {wx2['pref']} · 자동 복귀 {wx3}",
          wx1["hidden"] is False and wx1["tab"] == "wx" and wx1["btn"] == "true" and wx1["items"] == 5
          and wx2["pref"] == "rain" and wx2["ar"] == "true" and wx3 == "auto",
          {"wx1": wx1, "wx2": wx2, "wx3": wx3})
    await pg.wait_for_timeout(250)

    # 캐릭터 패널
    await pg.evaluate("() => document.querySelector('.w480-sp-charbtn').click()")
    await pg.wait_for_timeout(350)
    ch1 = await pg.evaluate("""() => ({ hidden: document.querySelector('.w480-sp-drawer').hidden, tab: document.querySelector('.w480-sp-drawer').getAttribute('data-spd-tab'),
      sexes: document.querySelectorAll('.w480-sp-sex [data-sex]').length })""")
    await pg.evaluate("() => document.querySelector('.w480-sp-sex [data-sex=\"female\"]').click()")
    await pg.wait_for_timeout(300)
    ch2 = await pg.evaluate("() => ({ sex: __ML_SPACES.sex(), pr: document.querySelector('.w480-sp-sex [data-sex=\"female\"]').getAttribute('aria-pressed') })")
    await pg.evaluate("() => document.querySelector('.w480-sp-sex [data-sex=\"male\"]').click()")
    await pg.wait_for_timeout(200)
    await pg.evaluate("() => document.querySelector('.w480-codybtn').click()")
    await pg.wait_for_timeout(300)
    ch3 = await pg.evaluate("() => ({ sex: __ML_SPACES.sex(), panel: !document.querySelector('.w480-av-panel').hidden, cody: document.querySelector('.w480-codybtn').getAttribute('aria-expanded') })")
    await pg.evaluate("() => document.querySelector('.w480-sp-charbtn').click()")
    await pg.wait_for_timeout(250)
    check(f"[{tag}] 캐릭터 패널 — 열림(tab {ch1['tab']}, 성별 {ch1['sexes']}개) · 여자 선택 → {ch2['sex']} · 남자 복귀 {ch3['sex']} · 코디 패널 열림 {ch3['panel']}",
          ch1["hidden"] is False and ch1["tab"] == "char" and ch1["sexes"] == 2
          and ch2["sex"] == "female" and ch2["pr"] == "true" and ch3["sex"] == "male" and ch3["panel"] and ch3["cody"] == "true",
          {"ch1": ch1, "ch2": ch2, "ch3": ch3})
    await pg.wait_for_timeout(250)

    # 전체화면 + 하단 시트 + 3D 짧은 탭 닫기
    await pg.evaluate("() => document.querySelector('.w480-pr-fsbtn').click()")
    await pg.wait_for_timeout(800)
    fs0 = await pg.evaluate("() => ({ full: __ML_SPACES.full, dock: [...document.querySelectorAll('.w480-sp-pane.on .w480-fs-dockbtn')].map(b => b.dataset.fsd) })")
    cbox = await pg.evaluate("() => { const r = document.querySelector('.w480-sp-pane.on .w480-pr-3d').getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height * 0.42, t: r.top, b: r.bottom }; }")
    # 미니게임 시트 확인
    await pg.evaluate("() => document.querySelector('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd=\"game\"]').click()")
    await pg.wait_for_timeout(400)
    gm0 = await pg.evaluate("""() => ({ sheetOn: !!document.querySelector('.w480-sp-pane.on .w480-fs-sheet.on'), sec: !!document.querySelector('.w480-sp-pane.on .w480-fs-sec.on[data-fs-sec="game"]'),
        cards: document.querySelectorAll('.w480-sp-pane.on .w480-fs-sec[data-fs-sec="game"] .w480-minigame-card').length,
        btnTxt: (document.querySelector('.w480-sp-pane.on .w480-fs-sec[data-fs-sec="game"] .w480-minigame-card .w480-actbtn') || {}).textContent || '' })""")
    # 미니게임(황금 말씀 함) 시작 → 말씀 함으로 걸어가 카드 열림 확인 → 닫기
    await pg.evaluate("() => document.querySelector('.w480-sp-pane.on .w480-fs-sec[data-fs-sec=\"game\"] .w480-minigame-card .w480-actbtn').click()")
    try:
        await pg.wait_for_function("() => { const g = __ML_SPACES.getState().church; return g.vbox.walk || g.vbox.open > 0.05 || g.vbox.card; }", timeout=2500)
    except Exception:
        pass
    gm1a = await pg.evaluate("() => __ML_SPACES.getState().church.vbox")
    await pg.wait_for_timeout(500)
    gm1 = await pg.evaluate("() => ({ vboxOpen: __ML_SPACES.getState().church.vbox.open, walk: !!__ML_SPACES.getState().church.vbox.walk, card: !!__ML_SPACES.getState().church.vbox.card, p: __ML_SPACES.getState().church.player })")
    await pg.evaluate("() => { const b = document.querySelector('.w480-sp-pane.on .w480-vbox-x, .w480-sp-pane.on .w480-vbox-quit'); if (b) b.click(); }")
    await pg.wait_for_timeout(400)
    gm1c = await pg.evaluate("() => ({ walk: !!__ML_SPACES.getState().church.vbox.walk, card: !!__ML_SPACES.getState().church.vbox.card })")
    await pg.evaluate("() => { const b = document.querySelector('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd=\"game\"]'); if (b && b.classList.contains('on')) b.click(); }")
    await pg.wait_for_timeout(250)
    # 행동 시트 → 드래그(유지) → 짧은 탭(닫힘)
    await pg.evaluate("() => document.querySelector('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd=\"act\"]').click()")
    await pg.wait_for_timeout(400)
    sh1 = await pg.evaluate("() => ({ sheetOn: !!document.querySelector('.w480-sp-pane.on .w480-fs-sheet.on'), on: document.querySelector('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd=\"act\"]').classList.contains('on') })")
    sp = await shot(pg, os.path.join(OUT, f"v4123-{tag}-fs-sheet.png"))
    await pg.mouse.move(cbox["x"], cbox["y"])
    await pg.mouse.down()
    await pg.mouse.move(cbox["x"] + 40, cbox["y"] + 8, steps=5)
    await pg.mouse.up()
    await pg.wait_for_timeout(300)
    sh2 = await pg.evaluate("() => !!document.querySelector('.w480-sp-pane.on .w480-fs-sheet.on')")
    await pg.mouse.move(cbox["x"], cbox["y"])
    await pg.mouse.down()
    await pg.mouse.up()
    await pg.wait_for_timeout(300)
    sh3 = await pg.evaluate("""() => ({ sheetOn: !!document.querySelector('.w480-sp-pane.on .w480-fs-sheet.on'),
        btns: [...document.querySelectorAll('.w480-sp-pane.on .w480-fs-dockbtn')].map(b => ({ k: b.dataset.fsd, on: b.classList.contains('on'), exp: b.getAttribute('aria-expanded') })) })""")
    sp = await shot(pg, os.path.join(OUT, f"v4123-{tag}-fs-tapclosed.png"))
    check(f"[{tag}] 전체화면 — 독 {fs0['dock']} · 미니게임 시트(카드 {gm0['cards']}개 '{gm0['btnTxt'].strip()}') → 말씀 함으로 이동 시작({gm1['walk']}, x={gm1['p']['x']}) → 닫기 후 walk {gm1c['walk']}",
          fs0["full"] and fs0["dock"] == ["say", "act", "game"] and gm0["sheetOn"] and gm0["sec"] and gm0["cards"] >= 1
          and (gm1a.get("walk") or gm1["walk"] or gm1["card"] or gm1["vboxOpen"] > 0.05) and gm1c["walk"] is False,
          {"fs0": fs0, "gm0": gm0, "gm1a": gm1a, "gm1": gm1, "gm1c": gm1c})
    check(f"[{tag}] 행동 시트 열림 → 3D 캔버스 드래그는 유지({sh2}) → 3D 캔버스 짧은 탭에서 닫힘 · 독 버튼 비활성",
          sh1["sheetOn"] and sh1["on"] and sh2 is True and sh3["sheetOn"] is False
          and all((not x["on"]) and x["exp"] == "false" for x in sh3["btns"]),
          {"sh1": sh1, "afterDrag": sh2, "sh3": sh3})

    # 말풍선·미니게임 시트도 짧은 탭으로 닫히는지 + 전체화면 장소 팝오버 바깥 탭 닫힘
    await pg.evaluate("() => document.querySelector('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd=\"say\"]').click()")
    await pg.wait_for_timeout(300)
    say1 = await pg.evaluate("() => !!document.querySelector('.w480-sp-pane.on .w480-fs-sheet.on')")
    await pg.mouse.move(cbox["x"], cbox["y"]); await pg.mouse.down(); await pg.mouse.up()
    await pg.wait_for_timeout(250)
    say2 = await pg.evaluate("() => !!document.querySelector('.w480-sp-pane.on .w480-fs-sheet.on')")
    await pg.evaluate("() => document.querySelector('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd=\"game\"]').click()")
    await pg.wait_for_timeout(300)
    gm2 = await pg.evaluate("() => !!document.querySelector('.w480-sp-pane.on .w480-fs-sheet.on')")
    await pg.mouse.move(cbox["x"], cbox["y"]); await pg.mouse.down(); await pg.mouse.up()
    await pg.wait_for_timeout(250)
    gm3 = await pg.evaluate("() => !!document.querySelector('.w480-sp-pane.on .w480-fs-sheet.on')")
    await pg.evaluate("() => document.querySelector('.w480-sp-placelb').click()")
    await pg.wait_for_timeout(300)
    tp1 = await pg.evaluate("() => document.querySelector('.w480-sp-world').classList.contains('sp-tabs-open')")
    await pg.mouse.move(cbox["x"], cbox["y"]); await pg.mouse.down(); await pg.mouse.up()
    await pg.wait_for_timeout(300)
    tp2 = await pg.evaluate("() => document.querySelector('.w480-sp-world').classList.contains('sp-tabs-open')")
    check(f"[{tag}] 전체화면 말풍선 시트 탭 닫힘({say1}→{say2}) · 미니게임 시트 탭 닫힘({gm2}→{gm3}) · 📍 장소 팝오버 바깥 탭 닫힘({tp1}→{tp2})",
          say1 and not say2 and gm2 and not gm3 and tp1 and not tp2, None)
    await pg.evaluate("() => document.querySelector('.w480-pr-fsbtn').click()")
    await pg.wait_for_timeout(500)
    fsEnd = await pg.evaluate("() => ({ full: __ML_SPACES.full, tabs: getComputedStyle(document.querySelector('.w480-sp-tabs')).display })")
    check(f"[{tag}] 전체화면 종료 → 평소 화면 복귀(full {fsEnd['full']}, 탭 {fsEnd['tabs']})", fsEnd["full"] is False and fsEnd["tabs"] == "none", fsEnd)

    # ── 9) 최종 ──
    ovf = await pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check(f"[{tag}] JS 예외 0 · 페이지에러 0 · 4xx 리소스 0 · 가로 넘침 {ovf}",
          len(errs) == 0 and len(bad) == 0 and ovf <= 0, {"errs": errs[:5], "bad": bad[:3], "ovf": ovf})
    await ctx.close()
    await b.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--report", action="store_true", help="워커 리포트 드라이빌드(70초 내외)까지 검증")
    a = ap.parse_args()
    if not a.local and not a.live:
        a.local = True
    tags = []
    if a.local:
        serve(ROOT)
        tags.append(("local", f"http://127.0.0.1:{PORT}/index.html"))
    if a.live:
        tags.append(("live", LIVE))
    if not a.skip_static:
        static_checks()
        worker_checks(do_report=a.report)
    async with async_playwright() as p:
        for tag, base in tags:
            await runtime(p, base, tag, tag == "live")
            if not a.skip_static and tag == tags[0][0]:
                try:
                    st, html = fetch_inv_html_1218()
                    wrk = read("worker/index.js")
                    i0 = wrk.index("function invCalText(")
                    i1 = wrk.index("/* 예전 경로")
                    src = wrk[i0:i1]
                    b2 = await p.chromium.launch(headless=True)
                    pg2 = await b2.new_page()
                    res = await pg2.evaluate("""([src, html]) => {
                      const IMP = { '1': 'Low', '2': 'Medium', '3': 'High' };
                      const fn = new Function('INV_IMP', src + '; return invCalParseHtml;')(IMP);
                      const evs = fn(html);
                      const fired = evs.filter(e => e.actual);
                      return { n: evs.length, fired: fired.length, sample: fired.slice(0, 3), high: evs.filter(e => e.importance === 'High').length };
                    }""", [src, html])
                    await b2.close()
                    check(f"[worker] 캘린더 actual 파서 검증(12/18 실응답 {st}) — {res['n']}행 · 실제값 {res['fired']}행 · High {res['high']}행",
                          res["n"] >= 20 and res["fired"] >= 5 and res["high"] >= 1
                          and any("%" in str(x.get("actual")) for x in res["sample"]),
                          {"n": res["n"], "fired": res["fired"], "sample": res["sample"][:2]})
                except Exception as e:
                    check("[worker] 캘린더 actual 파서 검증", False, repr(e))
    print("\n==== v4.12.3 검수 결과 ====")
    print(f"PASS {len(PASS)} · FAIL {len(FAIL)}")
    for f in FAIL:
        print("  FAIL:", f)
    rep = {"version": "4.12.3", "worker": "1.9.22", "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    for tag, _ in tags:
        with open(os.path.join(OUT, f"v4123-{tag}-report.json"), "w", encoding="utf-8") as fp:
            json.dump(rep, fp, ensure_ascii=False, indent=1)
    raise SystemExit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

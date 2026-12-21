#!/usr/bin/env python3
"""v4.12.10 검수 — CFD 라벨 정확화 + AI 추세선 재설계 + 소라 QA 5건 올클리어 (390×844 실폰)

  [A] US 500 / US TECH 100 라벨 정확화 (값은 인베스팅닷컴 CFD 그대로)
    - S&P500 (US 500 · CFD) / 나스닥100 (US TECH 100 · CFD) · 다우 (US 30 · CFD) · 러셀2000 (US 2000 · CFD)
    - '선물'·'3월물(만기월)' 표기 0 · 카드·상세 헤더·차트·리포트·AI 컨텍스트에 '인베스팅닷컴 CFD 기준 · HH:MM:SS'
    - 값 = /investing/futures 실시간 CFD 와 동일 (CME/Yahoo 로 바뀌지 않음)
  [B] 종목 AI 분석 2건
    1. 장기/중기/단기(최대 3선) 비관통 접선 · 돌파 지점에서 선이 멈추고 '돌파' 표시
       - 이수스페셜티케미컬(457190) 금색 장기 저항선이 131,800 → 92,900(핵심 고점)을 지나 돌파 지점에서 멈춤
       - 원익홀딩스(030530) · 삼성전자(005930) 2× 리포트 PNG 직접 확인
    2. '20일선 기울기 +5.52% 보합' 오표기 수정 — 단일 판정 함수(aiSlopeBand) 로 모달·코멘트·PNG 100% 일치
  [C] 소라 2차 기능 검수 5건
    1. 주식 목록(국장/미장) 초성 검색  2. 전역 검색 ✕ — 지우기 → 닫기  3. 홈·목록 카드 첫 클릭(pointer 위임 · 자동 갱신 중에도)
    4. 코인 검색 + 정렬(시총순/상승률/하락률/거래대금)  5. 모바일 390px 탭 페이드 힌트 · 가시성
  [유지] v4.12.8 SEO 자산(robots.txt·sitemap.xml·og-share.png·IndexNow 키) 무변경 · 워커 v1.9.24 · site 4.12.10

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41210.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41210.py --live --report
"""
import argparse
import asyncio
import base64
import functools
import http.server
import io
import json
import os
import re
import socketserver
import subprocess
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
UA_PC = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
UA_M = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8997
BASE_COMMIT = "8fbfe5b"   # v4.12.8 SEO 기준 커밋

PASS, FAIL = [], []
T0 = time.time()
REPORT_JSON = {}


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:700]) if detail != "" else ""))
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


def fetch_text(url, timeout=40):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126",
        "Origin": "https://marketlive.kr", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.read().decode("utf-8", "replace")


def fetch_json(url, timeout=40):
    return json.loads(fetch_text(url, timeout))


def git_unchanged(paths):
    try:
        r = subprocess.run(["git", "diff", "--name-only", BASE_COMMIT, "--"] + paths,
                           cwd=ROOT, capture_output=True, text=True, timeout=20)
        if r.returncode != 0:
            return None
        return not r.stdout.strip()
    except Exception:
        return None


def i18n_rows(data, keys):
    return {k: (re.search(r"^\s*\['" + re.escape(k) + r"',.*$", data, re.M).group(0) if re.search(r"^\s*\['" + re.escape(k) + r"',.*$", data, re.M) else "") for k in keys}


def quoted_count(line):
    return len(re.findall(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"", line))


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    wid = read("v480_widgets.js")
    rep = read("v483_report.js")
    sw = read("sw.js")
    idx = read("index.html")
    css = read("styles.css")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")
    i18n = read("i18n-data.js")
    wk = read("worker/index.js")

    # ── 버전 동기화 4.12.10 ──
    check("버전 4.12.10 — app·v480_widgets·v483_report·sw ml-v4.12.10·?v=4.12.10·manifest",
          "const VERSION = 'v4.12.10';" in app and "const VERSION = '4.12.10';" in wid
          and "var VERSION = '4.12.10';" in rep and "const VERSION = 'ml-v4.12.10';" in sw
          and "app.js?v=4.12.10" in idx and "?v=4.12.9" not in idx
          and "?v=4.12.10" in man and "?v=4.12.10" in wman
          and "4.12.9" not in man and "4.12.9" not in wman)
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.10 쿼리 · 이전 4.12.9 없음", "?v=4.12.10" in s and "4.12.9" not in s)
    check("sw.js v4.12.10 주석 · 캐시 ml-v4.12.10", "* v4.12.10:" in sw and "캐시 ml-v4.12.10" in sw)
    check("공지사항 NOTICE_LATEST 4.12.10 · v4.12.10 공지 4개국어 2줄",
          "const NOTICE_LATEST = '4.12.10';" in wid and 'ver: "v4.12.10"' in wid)
    m = re.search(r'\{ ver: "v4\.12\.10".*?\n    \] \},', wid, re.S)
    okn, dn = False, {}
    if m:
        body = m.group(0)
        tm = re.search(r"\bt: \[(.*?)\], it: \[", body, re.S)
        lit = body[body.index("it: ["):]
        rows = re.findall(r"^\s{6}\[.*\],\s*$", lit, re.M)[:2]
        t_cnt = len(re.findall(r'"(?:[^"\\]|\\.)*"', tm.group(1))) if tm else 0
        r_cnts = [len(re.findall(r'"(?:[^"\\]|\\.)*"', r)) for r in rows]
        dn = {"t": t_cnt, "rows": r_cnts}
        okn = t_cnt == 4 and len(rows) == 2 and all(c == 4 for c in r_cnts)
    check(f"[공지] v4.12.10 항목 — 제목 4개국어 · 본문 2줄 × 4개국어 {dn}", okn, dn)

    # ── v4.12.8 SEO 자산 무변경 ──
    for f in ("robots.txt", "sitemap.xml", "icons/og-share.png", "cbdf27cb493d4bba9fa615091a4a63c5.txt"):
        check(f"[SEO 유지] {f} 존재", os.path.isfile(os.path.join(ROOT, f)))
    unch = git_unchanged(["robots.txt", "sitemap.xml", "icons/og-share.png", "cbdf27cb493d4bba9fa615091a4a63c5.txt"])
    check("[SEO 유지] v4.12.8 기준(8fbfe5b) 대비 robots·sitemap·og-share·IndexNow 키 diff 0", unch is not False, {"unchanged": unch})
    check("[SEO 유지] index.html JSON-LD/meta description 유지 · about.html FAQPage 유지",
          'application/ld+json' in idx and 'name="description"' in idx and "FAQPage" in read("about.html"))

    # ── A. CFD 라벨 ──
    it_block = "\n".join(l for l in app.split("\n") if re.search(r"\{ id:'(esf|nqf|ymf|rtyf)',", l))
    check("[A] ITEMS — S&P500 (US 500 · CFD) · 나스닥100 (US TECH 100 · CFD) · 다우 (US 30 · CFD) · 러셀2000 (US 2000 · CFD)",
          "ko:'S&P500 (US 500 · CFD)'" in it_block and "ko:'나스닥100 (US TECH 100 · CFD)'" in it_block
          and "ko:'다우 (US 30 · CFD)'" in it_block and "ko:'러셀2000 (US 2000 · CFD)'" in it_block
          and it_block.count("cfd:true") == 4, it_block[:120])
    check("[A] ITEMS 4종에 '선물'·'Futures'·3월물 표기 0 · short 슬롯 'US 500 · CFD' / 'US TECH 100 · CFD'",
          "선물" not in it_block and "Futures" not in it_block and "3월물" not in it_block
          and "short:'US 500 · CFD'" in it_block and "short:'US TECH 100 · CFD'" in it_block, it_block[:160])
    check("[A] 만기월 제거 — contractMonthOf/cmOf 가 cfd·src inv 를 null 로 (3월물 배지 0)",
          "function contractMonthOf(it, q) {\n  if (!it || it.cfd || it.src === 'inv') return null;" in app
          and "function cmOf(it) {\n  if (!it || it.cfd || it.src === 'inv') return null;" in app)
    check("[A] loadInvestingFutures — cm/cmT/contract 제거 · 기준 시각(ts) 유지",
          "cm: cm.label, cmT: cm.title, contract: d.name" not in app and "stale: !!j.stale," in app)
    check("[A] CFD 출처·기준 시각 문구 — '인베스팅닷컴 CFD 기준' · hmsKst(HH:MM:SS) · 카드(r-cfd)·상세(dCfd)·차트(qsrc inv)",
          "인베스팅닷컴 CFD 기준" in app and "function hmsKst(ms)" in app and "r-cm r-cfd" in app
          and 'class="d-cfd" id="dCfd"' in app and "인베스팅닷컴 CFD · ${tfLabel(range)}" in app)
    check("[A] 상세 통계 — CFD 는 계약·만기 없이 기준/출처/갱신(HH:MM:SS) · 시세 상태 라벨 실시간/마감",
          "if (it.cfd) {\n      /* v4.12.10 · CFD — 계약·만기 없음" in app and "if (it && it.cfd) return futOpenNow() ? { on:true, label:'실시간'" in app)
    check("[A] 홈 퀵카드 = 짧은 슬롯(nmShort) · 공유문 '미국 지수 CFD (인베스팅닷컴)' 분리 · AI 컨텍스트 cfd 기준·시각",
          "nmShort(it)" in app and "미국 지수 CFD (인베스팅닷컴)" in app
          and "인베스팅닷컴 CFD 기준" in wid and "cfd: !!it.cfd" in wid and "px['출처'] = '인베스팅닷컴 CFD'" in wid)
    check("[A] 4개국어 i18n — NAMES(zh/ja) CFD 라벨 · DESC 4개국어 CFD · '인베스팅닷컴 CFD 기준' 4개국어",
          "['esf', '标普500 (US 500 · CFD)', 'S&P500 (US 500 · CFD)']" in i18n
          and "['nqf', '纳斯达克100 (US TECH 100 · CFD)', 'ナスダック100 (US TECH 100 · CFD)']" in i18n
          and quoted_count(re.search(r"^\s*\['인베스팅닷컴 CFD 기준',.*$", i18n, re.M).group(0)) == 4
          and "CME 실물 선물과 값이 달라요" in i18n)
    check("[A] 워커 rptUsFutures — CFD 라벨(US TECH 100 · CFD / US 500 · CFD) · 기준 시각(초) · Yahoo 폴백은 CME 표기",
          "['ustech100', 'NQ=F', '나스닥100 (US TECH 100 · CFD)'], ['us500', 'ES=F', 'S&P500 (US 500 · CFD)']" in wk
          and "tLabel: rptKstHMS(ts), src: 'investing'" in wk and "'나스닥100 선물(CME)'" in wk)
    check("[A] 워커 rptMetrics — CFD 라벨 + sub '인베스팅닷컴 CFD 기준 · HH:MM:SS' · 프롬프트 '선물' 금지",
          "addIdx('nqf', '나스닥100 (US TECH 100 · CFD)'" in wk and "addIdx('esf', 'S&P500 (US 500 · CFD)'" in wk
          and "('인베스팅닷컴 CFD 기준 · ' + (o.tLabel || rptKstHMS(o.t || Date.now())))" in wk
          and "\\'선물\\'이라는 말은 쓰지 않는다" in wk
          and "나스닥100 선물 -0.83%" not in wk and "S&P500 선물 -0.42%" not in wk and "나스닥100·S&P500 선물" not in wk)
    check("[A] 리포트 카드(프론트) — '미국 지수 CFD' 제목 · 짧은 이름(나스닥100 (US TECH 100·CFD))",
          "간밤 미 증시 & 미국 지수 CFD" in rep and "나스닥100 (US TECH 100·CFD)" in rep and "S&P500 (US 500·CFD)" in rep)

    # ── B. AI 추세선 · 기울기 ──
    check("[B2] 기울기 단일 판정 — aiSlopeBand/aiSlopeWord · aiTrend.slopeBand 반환 · aiTipText 는 aiSlopeWord(d.slope) (d.slopeBand 제거)",
          "function aiSlopeBand(v)" in app and "function aiSlopeWord(v)" in app
          and "slopeBand, tip };" in app and "c.slopeBand = aiSlopeBand(c.slope);" in app
          and "T(aiSlopeWord(d.slope))" in app and "({ up: '상승', down: '하락', flat: '보합' })[d.slopeBand]" not in app)
    check("[B1] 비관통 접선 — TOL 0.006 · pickLine2(intact 우선 → broken) · breakI · 피벗 중요도 · trendMid(보조 dedup) · 최대 3선",
          "const TOL = 0.006;" in app and "const pickLine2 = (sw, kind, i0, minSpan, opt)" in app
          and "broken: true, breakI" in app and "promPct" in app
          and "let trendMid = W >= 110 ? channel(" in app and "trendMid.useHi" in app and "trendMid.useLo" in app)
    check("[B1] 그리기 — 돌파/이탈 지점에서 멈춤(drawTrend endI=breakI) · 돌파/이탈 칩(drawBreak) · 장기/중기/단기 범례",
          "const endI = (line.broken && line.breakI >= 0) ? Math.min(n - 1, line.breakI) : n - 1;" in app
          and "const drawBreak = (line, kind, col)" in app and "DT('돌파')" in app and "DT('이탈')" in app
          and "{ t: DT('장기'), c: longCol, k: 'line' }" in app and "chips.push({ t: DT('중기'), c: midCol, k: 'line' });" in app)
    check("[B] i18n — 장기/중기/돌파/이탈 4개국어 · '장기·중기·단기 추세선 · 지지/저항' 4개국어",
          all(quoted_count(re.search(r"^\s*\['" + re.escape(k) + r"',.*$", i18n, re.M).group(0)) == 4
              for k in ("장기", "중기", "돌파", "이탈", "장기·중기·단기 추세선 · 지지/저항", "장기·단기 추세선 · 지지/저항")))
    check("[B] 코멘트 문구 '장기 ○○ 추세 상단 돌파' (ko/en/zh/ja)",
          "l1.push(`장기 ${dirW} 추세 ${B(posW)}`)" in app and "长期${dirW}趋势" in app and "長期${dirW}トレンド" in app)

    # ── C. 소라 QA 5건 ──
    check("[C1] 초성 공용 매칭 choHit — 전역(matchItem)·미장(usStkFiltered)·코인(coinViewRows) + 워커 stkKrShape(stkChosung)",
          "function choHit(names, q)" in app and "if (choHit([it.ko, it.en, ...(it.al || [])], q)) return true;" in app
          and "!choHit([it.ko, it.en, ...(it.al || [])], qRaw)" in app and "return choHit(names, qRaw);" in app
          and "function stkChosung(str)" in wk and "(isCho && stkChosung(x.name).includes(qq))" in wk)
    check("[C1] 주식 검색 placeholder 에 초성 안내(국장/미장) + i18n 4개국어",
          "주식 이름·코드·초성 검색 (예: 삼성전자, 005930, ㅅㅅ)" in app and "미국 주식 이름·티커·초성 검색 (예: 엔비디아, NVDA, ㅇㅂ)" in app
          and "['주식 이름·코드·초성 검색 (예: 삼성전자, 005930, ㅅㅅ)'" in i18n)
    check("[C2] 전역 검색 ✕ — 검색어 있으면 지우기 / 비어 있으면 닫기(closeSearch → 직전 화면) · 항상 노출 · aria-label 전환",
          'id="clearSearch" type="button" aria-label="검색 닫기" title="검색 닫기">' in idx
          and "function closeSearch()" in app and "const SEARCH_NAV = { back: 'home' };" in app
          and "if (input.value) { input.value = ''; onSearchInput(''); input.focus(); return; }\n    closeSearch();" in app
          and "b.setAttribute('aria-label', has ? '지우기' : '검색 닫기');" in app
          and "['검색 닫기', 'Close search'" in i18n)
    check("[C3] 첫 클릭 유실 차단 — #view-home·#list pointerdown→pointerup 위임(HOME_PTR·LIST_PTR) · click 폴백 700ms 가드 · renderHome 시그니처 캐시",
          "const HOME_PTR = { cur: null, openedAt: 0 };" in app and "const LIST_PTR = { cur: null, openedAt: 0 };" in app
          and "homePtrUp" in app and "if (Date.now() - LIST_PTR.openedAt < 700) return;" in app
          and "if (tk.dataset.sig !== tkSig)" in app and "if (q.dataset.sig !== qSig)" in app
          and "$$('.row', host).forEach(el => {\n    el.addEventListener('click'" not in app)
    check("[C4] 코인 검색+정렬 — COIN_SORTS 4종 · coinBarHtml(#coinQ·#coinQClear) · coinViewRows(이름·티커·초성) · coinPaintView(부분 갱신) · /coin/caps",
          "const COIN_SORTS = [['cap', '시총순'], ['up', '상승률'], ['down', '하락률'], ['value', '거래대금']];" in app
          and "function coinBarHtml()" in app and "function coinViewRows()" in app and "function coinPaintView()" in app
          and "mlApiJSON('/coin/caps', 12000)" in app and "r-cm r-cap" in app
          and "p === '/coin/caps'" in wk and "async function coinCaps()" in wk and "api.coinmarketcap.com" in wk)
    check("[C4] i18n — 상승률 순/하락률 순/코인 시총 불러오는 중…/코인 검색 4개국어",
          all(quoted_count(re.search(r"^\s*\['" + re.escape(k) + r"',.*$", i18n, re.M).group(0)) == 4
              for k in ("상승률 순", "하락률 순", "코인 시총 불러오는 중…", "코인 검색")))
    check("[C5] 모바일 탭 잘림 — .tabs.fade-l/.fade-r 마스크 페이드 + ≤400px 탭 여백 축소 + updateTabsFade(buildTabs·scroll·resize·selectTab)",
          ".tabs.fade-r{" in css and ".tabs.fade-l{" in css and ".tabs.fade-l.fade-r{" in css
          and "function updateTabsFade()" in app and "el.classList.toggle('fade-r'" in app
          and "el.addEventListener('scroll', updateTabsFade" in app and "updateTabsFade(); setTimeout(updateTabsFade, 320);" in app
          and "@media (max-width:400px){" in css and ".tabs{ gap:5px; padding-left:10px; padding-right:22px; }" in css)


# ══════════════════════════ 워커 검사 ══════════════════════════
def worker_checks(do_report=False):
    try:
        h = fetch_json(WORKER + "/health")
        check("[worker] /health v1.9.24 · site 4.12.10 · ai/kv true", h.get("v") == "1.9.24" and h.get("site") == "4.12.10" and h.get("ok"), {"v": h.get("v"), "site": h.get("site")})
        inv = fetch_json(WORKER + "/investing/futures")
        it = inv.get("items") or {}
        check("[worker] /investing/futures — US 500·US TECH 100 CFD 4종 (값 유지)",
              inv.get("ok") and all(k in it and it[k].get("last", 0) > 0 for k in ("us500", "ustech100", "us30", "us2000")),
              {k: (it.get(k) or {}).get("last") for k in ("us500", "ustech100")})
        st = fetch_json(WORKER + "/stocks/kr?market=all&sort=cap&tab=all&q=" + urllib.parse.quote("ㅅㅅ") + "&limit=12")
        names = [x.get("name") for x in (st.get("items") or [])]
        check(f"[worker] /stocks/kr 초성 'ㅅㅅ' → 삼성전자 포함 {len(names)}건", st.get("ok") and "삼성전자" in names, names[:5])
        st2 = fetch_json(WORKER + "/stocks/kr?market=all&sort=cap&tab=all&q=005930&limit=5")
        check("[worker] /stocks/kr 코드 005930 검색 유지", any(x.get("code") == "005930" for x in (st2.get("items") or [])))
        cc = fetch_json(WORKER + "/coin/caps", timeout=60)
        caps = cc.get("caps") or {}
        check(f"[worker] /coin/caps 시총 맵 ok · {len(caps)}종 · BTC 1,000조 이상 · src={cc.get('src')}",
              bool(cc.get("ok")) and len(caps) > 100 and caps.get("BTC", 0) > 1e15, {"n": len(caps), "btc": caps.get("BTC"), "src": cc.get("src")})
        if do_report:
            try:
                d = fetch_json(WORKER + "/report/daily?type=urgent&refresh=1&dry=1", timeout=220)
                r = d.get("report") or {}
                ms = {m.get("key"): m for m in (r.get("metrics") or []) if isinstance(m, dict)}
                nq, es = ms.get("nqf"), ms.get("esf")
                check("[worker] 리포트 지표 — nqf '나스닥100 (US TECH 100 · CFD)' / esf 'S&P500 (US 500 · CFD)' + sub '인베스팅닷컴 CFD 기준 · HH:MM:SS'",
                      bool(nq and es) and nq.get("label") == "나스닥100 (US TECH 100 · CFD)" and es.get("label") == "S&P500 (US 500 · CFD)"
                      and re.match(r"^인베스팅닷컴 CFD 기준 · \d\d:\d\d:\d\d$", nq.get("sub") or "")
                      and re.match(r"^인베스팅닷컴 CFD 기준 · \d\d:\d\d:\d\d$", es.get("sub") or ""),
                      {"nqf": (nq or {}).get("label"), "nsub": (nq or {}).get("sub"), "esf": (es or {}).get("label"), "esub": (es or {}).get("sub")})
                txt = json.dumps(r, ensure_ascii=False)
                bad = [w for w in ("나스닥100 선물", "S&P500 선물", "미국 선물", "미 선물", "S&P 500 선물", "나스닥 선물") if w in txt]
                check("[worker] 리포트 본문·지표에 '나스닥100 선물 / S&P500 선물' 등 선물 오표기 0 · CFD 라벨 표기", not bad and "CFD" in txt, bad)
            except Exception as e:
                check("[worker] 리포트 드라이빌드", False, repr(e))
    except Exception as e:
        check("[worker] 워커 검사", False, repr(e))


# ══════════════════════════ 브라우저 런타임 ══════════════════════════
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
        await pg.evaluate("() => { document.querySelectorAll('.w480-ci-toast,[id^=\"evb\"],.evb,.w480-albanner,.w480-toasts').forEach(e => e.remove()); }")
        await pg.wait_for_timeout(120)
    except Exception:
        pass


def new_listeners(pg, errs, bad, worker_bad=None):
    def on_console(m):
        if m.type == "error":
            t = m.text
            if any(k in t for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR", "ERR_",
                                    "THREE.WebGLProgram", "Shader Error", "upbit.com", "okx")):
                return
            errs.append("console:" + t)
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e) + " @" + str(getattr(e, "stack", ""))[:400]))
    pg.on("console", on_console)

    def on_resp(r):
        if r.status >= 400:
            if "127.0.0.1" in r.url or "marketlive.kr" in r.url:
                bad.append((r.status, r.url))
            elif worker_bad is not None and "chartlive-proxy" in r.url:
                worker_bad.append((r.status, r.url))
    pg.on("response", on_resp)


NO_PIERCE_JS = r"""() => {
  const r = AI.res; if (!r || !r.tech) return null;
  const t = r.tech, W = t.win.length;
  const hi = t.win.map(c => c.h), lo = t.win.map(c => c.l);
  const L = (x) => x ? { i1: x.i1, p1: x.p1, i2: x.i2, p2: x.p2, k: x.k, broken: !!x.broken, breakI: x.breakI, end: x.broken && x.breakI >= 0 ? x.breakI : W - 1 } : null;
  const lines = [];
  const add = (tier, side, x, used) => { if (!x || used === false) return; const l = L(x); if (!l) return; l.tier = tier; l.side = side; lines.push(l); };
  add('long', 'hi', t.trendLong && t.trendLong.hi, true); add('long', 'lo', t.trendLong && t.trendLong.lo, true);
  if (t.trendMid) { add('mid', 'hi', t.trendMid.hi, t.trendMid.useHi); add('mid', 'lo', t.trendMid.lo, t.trendMid.useLo); }
  add('short', 'hi', t.trendShort && t.trendShort.hi, true); add('short', 'lo', t.trendShort && t.trendShort.lo, true);
  const TOL = 0.006;
  for (const l of lines) {
    const at = (i) => l.p1 + l.k * (i - l.i1);
    let maxExc = 0;
    /* 돌파선은 breakI 에서 선이 '끝난다' — breakI 자체가 뚫린 지점이므로 비관통 검사는 breakI 직전까지 */
    const pEnd = (l.broken && l.breakI >= 0) ? l.breakI - 1 : l.end;
    for (let i = l.i1; i <= pEnd; i++) {
      const v = at(i);
      const exc = l.side === 'hi' ? (hi[i] / v - 1) : (1 - lo[i] / v);
      if (exc > maxExc) maxExc = exc;
    }
    l.maxExc = Math.round(maxExc * 10000) / 100;   // %
    if (l.broken && l.breakI >= 0) { const v0 = at(l.breakI); l.brkExc = Math.round((l.side === 'hi' ? (hi[l.breakI] / v0 - 1) : (1 - lo[l.breakI] / v0)) * 10000) / 100; }
    let brk = -1;
    for (let i = l.i2 + 1; i < W; i++) {
      const v = at(i);
      const b = l.side === 'hi' ? (hi[i] > v * (1 + TOL)) : (lo[i] < v * (1 - TOL));
      if (b) { brk = i; break; }
    }
    l.brkCalc = brk;
    let brkAfter = false;
    for (let i = Math.max(l.i2 + 1, l.end + 1); i < W; i++) {
      const v = at(i);
      if (l.side === 'hi' ? (hi[i] > v * (1 + TOL)) : (lo[i] < v * (1 - TOL))) { brkAfter = true; break; }
    }
    l.brkAfter = brkAfter;
  }
  const tips = [aiTipText(r, 'val'), aiTipText(r, 'trend'), aiTipText(r, 'heat'), aiTipText(r, 'news')].join(' | ');
  const out = (document.querySelector('#aiOut') || {}).innerText || '';
  return { lines, slope: r.trend.slope, slopeBand: r.trend.slopeBand, slopeWord: aiSlopeWord(r.trend.slope),
    tips, out: out.slice(0, 4000), trendTip: (document.querySelector('.ai-tip') || {}).innerText || '',
    hiLast: t.trendLong && t.trendLong.hiLast, loLast: t.trendLong && t.trendLong.loLast, dir: t.trendLong && t.trendLong.dir,
    sup: t.sup, res: t.res, hasMid: !!t.trendMid, midUse: t.trendMid ? [t.trendMid.useHi, t.trendMid.useLo] : null,
    vclass: r.val && r.val.cls, overall: r.overall, bars: r.bars, itemId: r.it && r.it.id };
}"""


async def run_ai(pg, code, name, mk, tag):
    """종목 AI 분석 실행 후 tech/텍스트 반환 + 2× 리포트 PNG 저장"""
    await pg.evaluate(
        "(a) => { const it = ensureKrItem(a.code, a.name, a.mk, ''); selectTab('stk'); openSheet(it.id); }",
        {"code": code, "name": name, "mk": mk})
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => { AI.res = null; AI.itemId = null; document.querySelector('#aiRun').click(); }")
    got = False
    for _ in range(70):
        await pg.wait_for_timeout(700)
        st = await pg.evaluate("() => ({ res: (typeof AI !== 'undefined' && !!AI.res), tech: (typeof AI !== 'undefined' && !!(AI.res && AI.res.tech)), busy: AI.busy })")
        if st["res"] and not st["busy"] and st["tech"]:
            got = True
            break
    if not got:
        return None, None
    await pg.wait_for_timeout(600)
    info = await pg.evaluate(NO_PIERCE_JS)
    png = await pg.evaluate("""() => { const o = capAiImage(); if (!o) return null;
        return { w: o.cv.width, h: o.cv.height, name: o.name || '', url: o.cv.toDataURL('image/png') }; }""")
    path = None
    if png:
        raw = base64.b64decode(png["url"].split(",", 1)[1])
        path = os.path.join(OUT, f"v41210-{tag}-report-{code}.png")
        with open(path, "wb") as f:
            f.write(raw)
        info["png"] = {"w": png["w"], "h": png["h"], "name": png["name"], "bytes": len(raw), "path": path}
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41210-{tag}-aimodal-{code}.png"))
    return info, png


async def mobile_runtime(p, base, tag, is_live):
    browser = await p.chromium.launch(headless=True)
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad, wbad = [], [], []
    new_listeners(pg, errs, bad, wbad)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_timeout(4000)
    try:
        await pg.wait_for_function("() => { try { return state.quotes && state.quotes.esf && state.quotes.nqf && typeof cmOf === 'function'; } catch(_) { return false; } }", timeout=25000)
    except Exception:
        pass

    # ── 0. 버전 표기 ──
    ver = await pg.evaluate("() => (typeof VERSION !== 'undefined' ? VERSION : '')")
    check(f"[{tag}] 앱 버전 v4.12.10 로드", ver == "v4.12.10", ver)

    # ══════════ A. CFD 라벨 ══════════
    await dismiss_transient(pg)
    await pg.evaluate("() => { setNav('market'); selectTab('fut'); }")
    await pg.wait_for_timeout(1800)
    rows = await pg.evaluate("""() => [...document.querySelectorAll('#list .row')].map(el => ({
        id: el.dataset.id, name: el.querySelector('.r-name').textContent.replace(/\\u200b/g,'').trim(),
        meta: el.querySelector('.r-meta').innerText.replace(/\\s+/g,' ').trim(), full: el.innerText.replace(/\\s+/g,' ').trim() }))""")
    by = {r["id"]: r for r in rows}
    es, nq, ym, ry = by.get("esf"), by.get("nqf"), by.get("ymf"), by.get("rtyf")
    re_cfd = re.compile(r"인베스팅닷컴 CFD 기준 · \d\d:\d\d:\d\d")
    check(f"[{tag}] A 시장 목록 — esf 'S&P500 (US 500 · CFD)' · nqf '나스닥100 (US TECH 100 · CFD)' · CFD 배지 · 기준 시각",
          bool(es and nq) and "S&P500" in es["name"] and "US 500 · CFD" in es["name"]
          and "나스닥100" in nq["name"] and "US TECH 100 · CFD" in nq["name"]
          and "CFD" in es["meta"] and bool(re_cfd.search(es["meta"])) and bool(re_cfd.search(nq["meta"])),
          {"esf": es and es["meta"], "nqf": nq and nq["meta"]})
    check(f"[{tag}] A 시장 목록 — esf/nqf/ymf/rtyf 에 '선물'·'3월물' 잔존 0 (다우·러셀 CFD 라벨 포함)",
          all(r and ("선물" not in r["full"] and "3월물" not in r["full"]) for r in (es, nq, ym, ry))
          and "US 30 · CFD" in (ym or {}).get("name", "") and "US 2000 · CFD" in (ry or {}).get("name", ""),
          {"ymf": ym and ym["name"], "rtyf": ry and ry["name"]})
    # 값 = 인베스팅 CFD 그대로 (CME/Yahoo 로 바뀌지 않음) — 앱 로더 직후의 값과 /investing/futures 응답을 같은 6초 캐시 안에서 비교
    okval, cmpv = False, {}
    for attempt in range(4):
        inv_now = fetch_json(WORKER + "/investing/futures")
        cmpv = await pg.evaluate("""async (inv) => {
            await loadInvestingFutures();
            const it = (inv && inv.items) || {};
            const o = {};
            for (const [id, key] of [['esf','us500'],['nqf','ustech100']]) {
              const q = state.quotes[id] || {};
              const row = document.querySelector('#list .row[data-id="' + id + '"] .r-price .px');
              o[id] = { app: q.p, inv: it[key] && it[key].last, ts: q.ts, src: q.src, cm: q.cm || '', txt: row ? row.innerText : '' };
            }
            return o;
        }""", inv_now)
        okval = all(v.get("app") and v.get("inv") and abs(v["app"] - v["inv"]) / v["inv"] < 0.0002 and v.get("src") == "인베스팅" and not v.get("cm") for v in cmpv.values())
        if okval:
            break
        await pg.wait_for_timeout(400)
    check(f"[{tag}] A 값 유지 — 앱 카드 값 = 인베스팅닷컴 CFD(/investing/futures) 그대로 · src=인베스팅 · 만기월 없음 (CME·Yahoo 아님)", okval, cmpv)
    await shot(pg, os.path.join(OUT, f"v41210-{tag}-fut-list.png"))

    # 상세 헤더
    await pg.evaluate("() => openSheet('esf')")
    await pg.wait_for_timeout(1800)
    sh = await pg.evaluate("""() => {
        const h = document.querySelector('#sheetScroll .d-head'); const sub = document.querySelector('#sheetScroll .d-sub');
        const st = document.querySelector('#dStats'); const ft = document.querySelector('#chartSrc');
        return { title: h ? h.innerText.replace(/\\s+/g,' ').slice(0, 140) : '', sub: sub ? sub.innerText.replace(/\\s+/g,' ') : '',
          stats: st ? st.innerText.replace(/\\s+/g,' ') : '', foot: ft ? ft.innerText.replace(/\\s+/g,' ') : '', cls: sub ? sub.className : '' };
    }""")
    check(f"[{tag}] A 상세 헤더 — 'US 500 · CFD · 인베스팅닷컴 CFD 기준 · HH:MM:SS' · CFD 배지",
          "US 500 · CFD" in sh["sub"] and bool(re_cfd.search(sh["sub"])) and "CFD" in sh["title"] and "S&P500 (US 500 · CFD)" in sh["title"], sh["title"] + " | " + sh["sub"])
    check(f"[{tag}] A 상세 통계 — 기준(인베스팅닷컴 CFD 기준)·출처·갱신(HH:MM:SS) · 계약·만기 없음",
          "인베스팅닷컴 CFD 기준" in sh["stats"] and "출처" in sh["stats"] and bool(re.search(r"갱신\s*\d\d:\d\d:\d\d", sh["stats"]))
          and "계약" not in sh["stats"] and "만기" not in sh["stats"], sh["stats"][:200])
    check(f"[{tag}] A 차트 푸터 — '인베스팅닷컴 CFD · ○봉 · ○개 · 인베스팅닷컴 CFD 기준 · HH:MM:SS' (또는 로딩 전 라벨)",
          "인베스팅닷컴 CFD" in sh["foot"], sh["foot"])
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41210-{tag}-sheet-esf.png"))
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(300)

    # 홈 퀵보드(짧은 슬롯)
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(700)
    hq = await pg.evaluate("""() => {
        const g = (id) => { const el = document.querySelector('#hQuick [data-hid="' + id + '"]'); return el ? el.innerText.replace(/\\s+/g,' ').trim() : ''; };
        return { esf: g('esf'), nqf: g('nqf'), all: (document.querySelector('#hQuick') || {}).innerText || '' };
    }""")
    check(f"[{tag}] A 홈 퀵카드 — esf 'US 500 · CFD' 짧은 이름 · 'S&P500 선물' 표기 0 (홈 보드는 ndx 현물 지수 사용)",
          hq["esf"].startswith("US 500 · CFD") and "선물" not in hq["esf"] and "S&P500 선물" not in hq["all"],
          {"esf": hq["esf"][:40], "hasNqf": bool(hq["nqf"])})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41210-{tag}-home.png"))

    # ══════════ B. AI 분석 3종 ══════════
    specs = [
        ("457190", "이수스페셜티케미컬", "KOSDAQ", {"slope": "up", "long_hi": {"p1": 131800, "p2": 92900, "broken": True}, "comment": "장기 하락 추세 상단 돌파"}),
        ("005930", "삼성전자", "KOSPI", {"slope": "down", "long_hi": {"p1": 374500, "broken": False}}),
        ("030530", "원익홀딩스", "KOSDAQ", {"slope": "down", "long_hi": {"p1": 37300, "p2": 36850, "broken": False}}),
    ]
    ai_infos = {}
    for code, name, mk, exp in specs:
        info, png = await run_ai(pg, code, name, mk, tag)
        if not info:
            check(f"[{tag}] B {name}({code}) AI 분석 실행", False, "AI.res 없음")
            continue
        ai_infos[code] = info
        lines = info["lines"]
        # 비관통: 모든 선이 [i1..end] 에서 0.6% 초과 침범 0 (end = broken ? breakI : W-1)
        pierce = [f"{l['tier']}:{l['side']} maxExc={l['maxExc']}%" for l in lines if l["maxExc"] > 0.61]
        check(f"[{tag}] B1 {name} — 추세선 {len(lines)}개 전부 비관통(허용 0.6% 이내) · 돌파선은 breakI 에서 멈춤",
              not pierce and len(lines) >= 2, {"lines": [(l['tier'], l['side'], l['i1'], l['i2'], l['end'], l['broken'], l['maxExc']) for l in lines], "pierce": pierce})
        # broken 표시 정합성
        broken_lines = [l for l in lines if l["broken"]]
        intact_ok = all(l["brkCalc"] == -1 for l in lines if not l["broken"])
        check(f"[{tag}] B1 {name} — 돌파 표시: broken 선 breakI=첫 침범 지점·그 뒤 침범 있음 / 유효 선 끝까지 침범 0",
              all(l["breakI"] == l["brkCalc"] and l["brkAfter"] and l["end"] == l["breakI"] for l in broken_lines) and intact_ok,
              {"broken": [(l['tier'], l['side'], l['breakI'], l['brkCalc']) for l in broken_lines], "intact_ok": intact_ok})
        # 기대값(앵커)
        lh = next((l for l in lines if l["tier"] == "long" and l["side"] == "hi"), None)
        okexp = bool(lh) and abs(lh["p1"] - exp["long_hi"]["p1"]) < 1 and lh["broken"] == exp["long_hi"]["broken"]
        if "p2" in exp["long_hi"]:
            okexp = okexp and abs(lh["p2"] - exp["long_hi"]["p2"]) < 1
        if code == "457190":
            okexp = okexp and (not info["hasMid"]) and bool(info["dir"] == "down")
        check(f"[{tag}] B1 {name} — 장기 상단선 앵커 {exp['long_hi']} · broken={exp['long_hi']['broken']}",
              okexp, {"long_hi": lh, "mid": info["hasMid"], "dir": info["dir"]})
        if code == "457190":
            check(f"[{tag}] B1 이수 — 코멘트 '장기 하락 추세 상단 돌파' (돌파 사실 반영)",
                  "장기 하락 추세 상단 돌파" in info["out"], info["out"][info["out"].find("추세·자리"):][:150])
        if code == "030530":
            tiers = sorted(set(l["tier"] for l in lines))
            check(f"[{tag}] B1 원익 — 추세선 최대 3선 이내(티어 {tiers}) · 장기(37,300→36,850) + 단기 채널 · 차트 밖으로 잘리는 선 0",
                  len(tiers) <= 3 and "long" in tiers and "short" in tiers and all(l["maxExc"] <= 0.61 for l in lines),
                  {"tiers": tiers, "mid": info["midUse"], "n": len(lines)})
        # B2 기울기 100% 일치
        band, word = info["slopeBand"], info["slopeWord"]
        pct = f"{'+' if info['slope'] > 0 else ''}{info['slope']:.2f}%"
        tip_ok = f"{pct} {word}" in info["tips"] and f"{pct} {word}" in info["trendTip"]
        out = info["out"]
        out_ok = (f"20일선 기울기 {word} ({pct})" in out or f"20일선 기울기는 {pct}로 {word}" in out) and f"기울기 {pct} 보합" not in out and f"기울기 {pct} 보합" not in info["trendTip"]
        check(f"[{tag}] B2 {name} — 기울기 {pct} → '{word}' (band {band}) · 모달 팁·코멘트·PNG 요약(aiTipText) 100% 일치 · '보합' 오표기 0",
              band == exp["slope"] and tip_ok and out_ok and (f"{pct} {word}" in info["tips"]) and ("보합" not in info["tips"]),
              {"band": band, "word": word, "tips": info["tips"][:140], "tip": info["trendTip"][:120]})
        # PNG
        if png:
            im = Image.open(io.BytesIO(base64.b64decode(png["url"].split(",", 1)[1]))).convert("RGB")
            px = im.load()
            w0, h0 = im.size
            # 금색(장기 추세선) 픽셀이 차트 영역에 존재하는지 (배경 대비)
            import numpy as np
            arr = np.asarray(im.resize((w0 // 4, h0 // 4))).astype(int)
            r_, g_, b_ = arr[..., 0], arr[..., 1], arr[..., 2]
            gold = int(((r_ > 150) & (g_ > 110) & (b_ < 90) & (g_ < r_) & (r_ - b_ > 90)).sum())
            check(f"[{tag}] B {name} — 2× 리포트 PNG {w0}×{h0} · 금색 추세선 픽셀 {gold}개 · 파일 저장",
                  w0 == 2160 and gold > 300 and (code in png["name"] or (code == "005930" and "samsung" in png["name"]))
                  and os.path.isfile(os.path.join(OUT, f"v41210-{tag}-report-{code}.png")),
                  {"w": w0, "h": h0, "gold": gold, "name": png["name"]})
        else:
            check(f"[{tag}] B {name} — 2× 리포트 PNG 생성", False, "capAiImage null")
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(400)

    # ══════════ C1. 주식 목록 초성 검색 ══════════
    c1 = await pg.evaluate("""async () => {
        const w = (ms) => new Promise(r => setTimeout(r, ms));
        setNav('market'); selectTab('stk'); await w(700);
        const krBtn = document.querySelector('[data-stkmkt="KR"]'); if (krBtn) krBtn.click(); await w(500);
        const inp = document.querySelector('#stkQ'); inp.value = 'ㅅㅅ'; inp.dispatchEvent(new Event('input', { bubbles: true })); await w(1700);
        const kr = [...document.querySelectorAll('#stkRows .stkrow')].map(e => e.innerText.replace(/\\s+/g,' '));
        const usBtn = document.querySelector('[data-stkmkt="US"]'); if (usBtn) usBtn.click(); await w(500);
        const inp2 = document.querySelector('#stkQ'); inp2.value = 'ㅇㅂ'; inp2.dispatchEvent(new Event('input', { bubbles: true })); await w(600);
        const us = [...document.querySelectorAll('#stkRows .stkrow')].map(e => e.innerText.replace(/\\s+/g,' '));
        return { krN: kr.length, kr0: kr.slice(0, 4), usN: us.length, us0: us.slice(0, 4),
                 ph: (document.querySelector('#stkQ') || {}).placeholder || '' };
    }""")
    check(f"[{tag}] C1 주식 목록(국장) 초성 'ㅅㅅ' → {c1['krN']}건 · 삼성전자 포함",
          c1["krN"] >= 3 and any("삼성전자" in x for x in c1["kr0"]), c1["kr0"])
    check(f"[{tag}] C1 주식 목록(미장) 초성 'ㅇㅂ' → {c1['usN']}건 · 엔비디아 포함 · placeholder 초성 안내",
          c1["usN"] >= 1 and any("엔비디아" in x for x in c1["us0"]) and "초성" in c1["ph"], {"us": c1["us0"], "ph": c1["ph"]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41210-{tag}-stk-chosung.png"))

    # ══════════ C2. 전역 검색 ✕ ══════════
    c2 = await pg.evaluate("""async () => {
        const w = (ms) => new Promise(r => setTimeout(r, ms));
        setNav('home'); await w(300);
        document.querySelector('#searchBtn').click(); await w(350);
        const inp = document.querySelector('#searchInput'); inp.value = '삼성'; inp.dispatchEvent(new Event('input', { bubbles: true })); await w(400);
        const clr = document.querySelector('#clearSearch');
        const s1 = { label: clr.getAttribute('aria-label'), hidden: clr.hidden, nav: state.nav, val: inp.value, res: !!document.querySelector('#searchRes, .sres, #searchList') };
        clr.click(); await w(250);
        const s2 = { label: clr.getAttribute('aria-label'), hidden: clr.hidden, nav: state.nav, val: inp.value, focused: document.activeElement === inp };
        clr.click(); await w(350);
        const s3 = { nav: state.nav, searchHidden: document.querySelector('#view-search').hidden, homeHidden: document.querySelector('#view-home').hidden };
        return { s1, s2, s3 };
    }""")
    check(f"[{tag}] C2 전역 검색 ✕ 1차 — 검색어 있을 때: 지우기(입력 비움·검색 화면 유지·라벨 '지우기')",
          c2["s1"]["hidden"] is False and c2["s1"]["label"] == "지우기" and c2["s1"]["val"] == "삼성" and c2["s2"]["val"] == "" and c2["s2"]["nav"] == "search" and c2["s2"]["label"] == "검색 닫기" and c2["s2"]["hidden"] is False,
          c2)
    check(f"[{tag}] C2 전역 검색 ✕ 2차 — 비어 있을 때: 검색 패널 닫고 직전 화면(home) 복귀",
          c2["s3"]["nav"] == "home" and c2["s3"]["searchHidden"] is True and c2["s3"]["homeHidden"] is False, c2["s3"])

    # ══════════ C3. 첫 클릭 유실 0 ══════════
    c3 = await pg.evaluate("""async () => {
        const w = (ms) => new Promise(r => setTimeout(r, ms));
        setNav('home'); await w(700);
        const out = { ok: 0, tries: 10, detail: [] };
        const fire = (el, type, x, y, pid) => el.dispatchEvent(new PointerEvent(type, { bubbles: true, cancelable: true, clientX: x, clientY: y, pointerId: pid, pointerType: 'touch', isPrimary: true }));
        for (let i = 0; i < 10; i++) {
          const c = document.querySelector('#hQuick [data-hid="esf"]');
          if (!c) { out.detail.push('no-card'); continue; }
          const b = c.getBoundingClientRect(); const x = b.left + b.width / 2, y = b.top + b.height / 2;
          fire(c, 'pointerdown', x, y, 10 + i);
          window.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientX: x, clientY: y, pointerId: 10 + i, pointerType: 'touch' }));
          c.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, clientX: x, clientY: y }));
          await w(140);
          const opened = (typeof sheetId !== 'undefined' && sheetId === 'esf') && document.querySelector('#sheet') && !document.querySelector('#sheet').hidden;
          if (opened) out.ok++; else out.detail.push('miss#' + i);
          closeSheet(); await w(180);
        }
        // renderHome 이 DOM 을 교체하는 순간에도: pointerdown → renderHome() → pointerup
        const n0 = document.querySelector('#hQuick .qc');
        renderHome(); await w(30);
        out.sameNode = n0 === document.querySelector('#hQuick .qc');
        const c2 = document.querySelector('#hQuick [data-hid="esf"]');
        const b2 = c2.getBoundingClientRect(); const x2 = b2.left + b2.width / 2, y2 = b2.top + b2.height / 2;
        fire(c2, 'pointerdown', x2, y2, 99);
        renderHome(); await w(30);
        window.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientX: x2, clientY: y2, pointerId: 99, pointerType: 'touch' }));
        await w(200);
        out.midRender = (typeof sheetId !== 'undefined' && sheetId === 'esf') && document.querySelector('#sheet') && !document.querySelector('#sheet').hidden;
        closeSheet(); await w(200);
        // 시장 목록 행: pointerdown → renderList() 로 DOM 교체 → pointerup
        selectTab('fut'); await w(600);
        const row = document.querySelector('#list > .row[data-id]');
        out.rowId = row ? row.dataset.id : '';
        if (row) {
          const b3 = row.getBoundingClientRect(); const x3 = b3.left + b3.width / 2, y3 = b3.top + b3.height / 2;
          fire(row, 'pointerdown', x3, y3, 77);
          renderList(); await w(30);
          window.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientX: x3, clientY: y3, pointerId: 77, pointerType: 'touch' }));
          await w(200);
          out.listMidRender = (typeof sheetId !== 'undefined' && sheetId === out.rowId) && document.querySelector('#sheet') && !document.querySelector('#sheet').hidden;
          closeSheet(); await w(150);
        }
        return out;
    }""")
    check(f"[{tag}] C3 홈 선물(CFD) 카드 10회 연속 첫 클릭 → 10/10 즉시 열림", c3["ok"] == 10 and c3["tries"] == 10, {"ok": c3["ok"], "detail": c3["detail"]})
    check(f"[{tag}] C3 자동 갱신 시뮬레이션 — renderHome 이 사이에 끼어도 포인터 위임으로 열림 · #hQuick 시그니처 캐시(노드 유지)",
          c3["midRender"] is True and c3["sameNode"] is True, {"midRender": c3["midRender"], "sameNode": c3["sameNode"]})
    check(f"[{tag}] C3 시장 목록 행 — renderList 로 DOM 이 바뀌는 순간에도 포인터 위임으로 열림",
          c3.get("listMidRender") is True, {"row": c3.get("rowId"), "opened": c3.get("listMidRender")})

    # ══════════ C4. 코인 검색 + 정렬 ══════════
    c4 = await pg.evaluate("""async () => {
        const w = (ms) => new Promise(r => setTimeout(r, ms));
        selectTab('coin'); await w(1300);
        const out = {};
        out.chips = [...document.querySelectorAll('[data-coin-sort]')].map(b => b.innerText.trim());
        out.title0 = (document.querySelector('#list .sec span') || {}).innerText.replace(/\\s+/g, ' ').trim();
        out.total = document.querySelectorAll('#coinRows .row').length;
        out.hasQ = !!document.querySelector('#coinQ');
        const inp = document.querySelector('#coinQ');
        inp.value = 'ㅂㅌ'; inp.dispatchEvent(new Event('input', { bubbles: true })); await w(450);
        out.cho = [...document.querySelectorAll('#coinRows .row .r-name')].map(e => e.innerText.trim());
        inp.value = 'BTC'; inp.dispatchEvent(new Event('input', { bubbles: true })); await w(450);
        out.tk = [...document.querySelectorAll('#coinRows .row .r-name')].map(e => e.innerText.trim());
        inp.value = '비트코인'; inp.dispatchEvent(new Event('input', { bubbles: true })); await w(450);
        out.name = [...document.querySelectorAll('#coinRows .row .r-name')].map(e => e.innerText.trim());
        document.querySelector('#coinQClear').click(); await w(450);
        out.cleared = document.querySelectorAll('#coinRows .row').length;
        const pcts = () => [...document.querySelectorAll('#coinRows .row')].map(e => { const p = e.querySelector('.pct'); return p ? parseFloat(p.innerText.replace(/[^0-9.+-]/g, '')) : NaN; });
        document.querySelector('[data-coin-sort="up"]').click();   /* 동기 반영 — 라이브 틱 전 스냅샷 */
        const up = pcts();
        out.upTitle = document.querySelector('#list .sec span').innerText.replace(/\\s+/g, ' ').trim();
        out.upFirst = up[0]; out.upSorted = up.every((v, i) => i === 0 || isNaN(v) || isNaN(up[i - 1]) || up[i - 1] >= v - 0.15);   /* 라이브 틱 역전 허용 */
        document.querySelector('[data-coin-sort="down"]').click();
        const dn = pcts();
        out.downTitle = document.querySelector('#list .sec span').innerText.replace(/\\s+/g, ' ').trim();
        out.downFirst = dn[0]; out.downSorted = dn.every((v, i) => i === 0 || isNaN(v) || isNaN(dn[i - 1]) || dn[i - 1] <= v + 0.15);
        document.querySelector('[data-coin-sort="cap"]').click();
        for (let k = 0; k < 60; k++) { await w(250); if (typeof COIN_CAPS !== 'undefined' && Object.keys(COIN_CAPS.map).length) break; }
        await w(700);
        out.capN = typeof COIN_CAPS !== 'undefined' ? Object.keys(COIN_CAPS.map).length : 0;
        out.capTitle = document.querySelector('#list .sec span').innerText.replace(/\\s+/g, ' ').trim();
        out.capRows = [...document.querySelectorAll('#coinRows .row')].slice(0, 4).map(e => ({ id: e.dataset.id, name: e.querySelector('.r-name').innerText.trim(), cap: (e.querySelector('.r-cap') || {}).innerText || '' }));
        document.querySelector('[data-coin-sort="value"]').click(); await w(350);
        out.valTitle = document.querySelector('#list .sec span').innerText.replace(/\\s+/g, ' ').trim();
        out.val0 = [...document.querySelectorAll('#coinRows .row')].slice(0, 3).map(e => e.dataset.id);
        return out;
    }""")
    check(f"[{tag}] C4 코인 탭 — 정렬 칩 4종(시총순/상승률/하락률/거래대금) + 검색창 · 기본 거래대금 순 · {c4.get('total')}종",
          c4.get("chips") == ["시총순", "상승률", "하락률", "거래대금"] and c4.get("hasQ") and "거래대금 순" in (c4.get("title0") or "") and c4.get("total", 0) > 50, c4.get("chips"))
    check(f"[{tag}] C4 코인 검색 — 초성 'ㅂㅌ' → 비트코인 포함 · 티커 'BTC' → 비트코인 · 이름 '비트코인' → 비트코인 · 지우기 → 전체 복원",
          any("비트코인" in x for x in c4.get("cho", [])) and c4.get("tk", [None])[0] == "비트코인"
          and c4.get("name", [None])[0] == "비트코인" and c4.get("cleared") == c4.get("total"),
          {"cho": c4.get("cho", [])[:4], "tk": c4.get("tk", [])[:2], "cleared": c4.get("cleared")})
    check(f"[{tag}] C4 코인 정렬 — 상승률(최고 {c4.get('upFirst')}% 맨 위·내림차순) / 하락률(최저 {c4.get('downFirst')}% 맨 위·오름차순) + 제목 전환",
          c4.get("upSorted") is True and c4.get("downSorted") is True and "상승률 순" in (c4.get("upTitle") or "") and "하락률 순" in (c4.get("downTitle") or ""),
          {"upTitle": c4.get("upTitle"), "downTitle": c4.get("downTitle"), "upFirst": c4.get("upFirst"), "downFirst": c4.get("downFirst"), "upSorted": c4.get("upSorted"), "downSorted": c4.get("downSorted")})
    check(f"[{tag}] C4 코인 시총순 — 시총 맵 {c4.get('capN')}종 로드 · 비트코인·이더리움·테더 순 · 행에 '시총 ○○조' 칩 · 제목 '시총순'",
          c4.get("capN", 0) > 100 and [x["id"] for x in c4.get("capRows", [])][:3] == ["btc", "eth", "usdt"]
          and all(x["cap"].startswith("시총 ") and "조" in x["cap"] for x in c4.get("capRows", []))
          and "시총순" in (c4.get("capTitle") or ""),
          {"capN": c4.get("capN"), "rows": c4.get("capRows"), "title": c4.get("capTitle")})
    check(f"[{tag}] C4 거래대금 순 복귀 — 제목 '거래대금 순' · 상위 {c4.get('val0')}", "거래대금 순" in (c4.get("valTitle") or ""), c4.get("val0"))
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41210-{tag}-coin-cap.png"))

    # ══════════ C5. 모바일 탭 잘림 ══════════
    c5 = await pg.evaluate("""async () => {
        const w = (ms) => new Promise(r => setTimeout(r, ms));
        selectTab('idx'); await w(500);
        const el = document.querySelector('#tabs');
        const r0 = { cls: el.className, sw: el.scrollWidth, cw: el.clientWidth, sl: el.scrollLeft };
        el.scrollLeft = el.scrollWidth; el.dispatchEvent(new Event('scroll')); await w(250);
        const r1 = { cls: el.className, sl: el.scrollLeft };
        el.scrollLeft = 0; el.dispatchEvent(new Event('scroll')); await w(200);
        selectTab('bond'); await w(600);
        const on = el.querySelector('.tab.on');
        const b = on ? on.getBoundingClientRect() : null;
        const tabsB = el.getBoundingClientRect();
        return { r0, r1, active: on ? on.innerText.trim() : '', left: b && Math.round(b.left), right: b && Math.round(b.right), vw: window.innerWidth, tabsRight: Math.round(tabsB.right), clsAfter: el.className };
    }""")
    check(f"[{tag}] C5 탭 스크롤 페이드 — 390px 에서 넘침({c5['r0']['sw']}>{c5['r0']['cw']}) · 시작 fade-r · 끝 fade-l(양끝 페이드)",
          c5["r0"]["sw"] > c5["r0"]["cw"] and "fade-r" in c5["r0"]["cls"] and "fade-l" not in c5["r0"]["cls"]
          and "fade-l" in c5["r1"]["cls"] and "fade-r" not in c5["r1"]["cls"], c5)
    check(f"[{tag}] C5 활성 탭 가시성 — '{c5['active']}' 탭 좌우 {c5.get('left')}~{c5.get('right')}px (뷰포트 390 안)",
          c5.get("left", -1) >= 0 and c5.get("right", 9999) <= 390, c5)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41210-{tag}-tabs.png"))

    # ── 마무리: JS 예외 · 자사 4xx/5xx ──
    check(f"[{tag}] 모바일 JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad,
          {"errs": errs[:5], "bad": bad[:5], "worker_bad": wbad[:5]})
    await ctx.close()
    await browser.close()
    REPORT_JSON[tag] = {"ai": {k: {kk: vv for kk, vv in v.items() if kk not in ("out", "tips")} for k, v in ai_infos.items()},
                        "c1": c1, "c2": c2, "c3": c3, "c4": c4, "c5": c5}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--report", action="store_true", help="워커 리포트 드라이빌드(70초 안팎)까지 검증")
    ap.add_argument("--no-worker", action="store_true", help="워커 HTTP 검사 생략")
    args = ap.parse_args()
    if not args.local and not args.live:
        args.local = True
    os.makedirs(OUT, exist_ok=True)

    static_checks()
    if not args.no_worker:
        worker_checks(do_report=args.report)

    if args.local:
        httpd = serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            await mobile_runtime(p, base, "local", False)
        httpd.shutdown()
    if args.live:
        async with async_playwright() as p:
            await mobile_runtime(p, LIVE, "live", True)

    print(f"\n===== v4.12.10 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41210-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local", "detail": REPORT_JSON}, f, ensure_ascii=False, indent=1, default=str)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

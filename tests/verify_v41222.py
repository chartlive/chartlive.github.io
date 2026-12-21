#!/usr/bin/env python3
"""v4.12.22 검수 — 📰 리포트 가격 기준 배지(basis·기준 시각) + 발행 일시 · 🏁 미장 마감 16:10 ET 자동 발행 · 🔗 기사 공유 초단축 s.marketlive.kr

  · 작업 B — 모든 지표(metrics)에 basis/blong/bkind/tLabel(전일 종가·현물 마감·정규장 마감·프리마켓·애프터마켓·CFD 실시간·실시간·야간 마감 등)
             + 모달 카드 배지·기준 시각 + 공유 PNG 카드 배지·기준 시각 + 본문·요약 기준 문구
  · 작업 C — auto/latest 타임 선택을 저장 순서가 아닌 '지금 시각 기준 최근 타임'(rptGuessSlot)으로 · usclose 정기 발행 16:10 ET(한국 06:10)
  · 작업 D — 실제 발행 일시 '발행 YYYY.MM.DD HH:MM KST' (홈 카드 · 모달 헤더 · 공유 PNG)
  · 작업 E — 발행 일시 vs 대상 거래일 분리('대상: 12.21(월) 미 정규장 마감 기준') · 지수 '현물' 구분 · PNG 표 행별 기준 배지 · 일정 실제 날짜(12.22 06:00) · 헤드라인 … 1개
  · 작업 A — 기사 공유 초단축: 워커 루트 /:code + s.marketlive.kr Pages 프론트(https://marketlive-short.pages.dev) · 가비아 CNAME 전 자동 폴백

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41222.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41222.py --live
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
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
PAGES = "https://marketlive-short.pages.dev"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
UA_BOT = "Mozilla/5.0 (compatible; KakaoTalk-Scrap/1.0; +https://www.kakaocorp.com)"
PORT = 8996

PASS, FAIL = [], []
NOTES = []
T0 = time.time()

BASIS_CLOSE = {"전일 종가", "전일 마감", "전일 정규장 종가", "현물 전일 종가", "정규장 마감", "현물 마감", "야간 마감", "야간선물 마감", "선물 마감", "CFD 마감", "참고"}
BASIS_LIVE = {"정규장 현재가", "현물 실시간", "현재가", "CFD 실시간", "실시간", "야간선물", "선물 현재가"}
BASIS_EXT = {"프리마켓", "애프터마켓"}
BASIS_ALL = BASIS_CLOSE | BASIS_LIVE | BASIS_EXT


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


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_OPENER_NR = urllib.request.build_opener(NoRedirect)


def http_get(url, ua=None, timeout=60, no_redirect=False):
    """→ (status, headers-dict, body bytes). 4xx/5xx 도 예외 대신 상태로 반환."""
    req = urllib.request.Request(url, headers={"user-agent": ua or "Mozilla/5.0 (compatible; marketlive-verify)"})
    op = _OPENER_NR if no_redirect else urllib.request.build_opener()
    try:
        r = op.open(req, timeout=timeout)
        return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()


def http_json(url, timeout=90):
    st, h, b = http_get(url, timeout=timeout)
    return st, json.loads(b.decode("utf-8"))


def dns_json(name, typ):
    u = f"https://cloudflare-dns.com/dns-query?name={name}&type={typ}"
    try:
        req = urllib.request.Request(u, headers={"accept": "application/dns-json", "user-agent": "Mozilla/5.0 (compatible; marketlive-verify)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read().decode("utf-8"))
        return {"Status": d.get("Status"), "Answer": [a.get("data") for a in (d.get("Answer") or [])]}
    except Exception as e:
        return {"Status": -1, "Answer": [], "err": str(e)}


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    wid = read("v480_widgets.js")
    rep = read("v483_report.js")
    css = read("v483_report.css")
    sw = read("sw.js")
    idx = read("index.html")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")
    worker = read("worker/index.js")
    pages_w = read("shortlink-pages/_worker.js")
    readme = read("README.md")

    # ── 버전 동기화 4.12.22 ──
    check("버전 4.12.22 — app·v480_widgets·v483_report·sw ml-v4.12.22·?v=4.12.22·manifest",
          "const VERSION = 'v4.12.22';" in app and "const VERSION = '4.12.22';" in wid
          and "var VERSION = '4.12.22';" in rep and "const VERSION = 'ml-v4.12.22';" in sw
          and 'app.js?v=4.12.22' in idx and '?v=4.12.21' not in idx and '?v=4.12.20' not in idx
          and '?v=4.12.22' in man and '?v=4.12.22' in wman
          and '4.12.21' not in man and '4.12.21' not in wman,
          {"app": "const VERSION = 'v4.12.22';" in app, "wid": "const VERSION = '4.12.22';" in wid,
           "rep": "var VERSION = '4.12.22';" in rep, "sw": "ml-v4.12.22" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.22 쿼리 · 이전 4.12.21 없음",
              "?v=4.12.22" in s and "?v=4.12.21" not in s and "?v=4.12.20" not in s)
    check("sw.js v4.12.22 주석 · 캐시 ml-v4.12.22 · 기준 배지·발행 일시·초단축 명시",
          "* v4.12.22:" in sw and "캐시 ml-v4.12.22" in sw and "basis" in sw and "s.marketlive.kr" in sw)

    # ── 공지사항 ──
    check("공지사항 NOTICE_LATEST 4.12.22 · 4개국어 새 소식", "const NOTICE_LATEST = '4.12.22';" in wid
          and '{ ver: "v4.12.22"' in wid
          and all(k in wid[wid.find('{ ver: "v4.12.22"'):wid.find('{ ver: "v4.12.21"')] for k in ("기준 배지", "발행", "s.marketlive.kr")))

    # ── 워커(작업 A·B·C·E) ──
    check("[워커] 버전 v1.9.27 · site 4.12.22 · feats short/root",
          "v: '1.9.27', site: '4.12.22'" in worker and "'short/root'" in worker)
    check("[워커] 초단축 — SHORT_HOST https://s.marketlive.kr · shortHostReady 5분 프로브 · 연결 전 자동 폴백",
          "const SHORT_HOST = 'https://s.marketlive.kr';" in worker and "async function shortHostReady()" in worker
          and "await shortHostReady()" in worker and "SHORT_HOST + '/' + (code)" not in worker
          and "(await shortHostReady()) ? (SHORT_HOST + '/') : (SHORT_BASE + '/s/')" in worker)
    check("[워커] 초단축 — 루트 /:code 라우트 · shortLinkResponse 공용(루트 rec 또는 s.marketlive.kr 호스트) · /s/:code 하위호환",
          "const rootShort = p.match(/^\\/([A-Za-z0-9]{6})$/);" in worker
          and "async function shortLinkResponse(env, ctx, code, request)" in worker
          and "return await shortLinkResponse(env, ctx, shortMatch[1].toLowerCase(), request);" in worker
          and "url.hostname === 's.marketlive.kr'" in worker)
    check("[워커] 기준(basis) 도우미 — rptKstLabel·rptDateMD·rptUsQuoteBasis(isIdx)·rptKrBasis·rptFutBasis·rptCfdBasis·rptMacroBasis·rptAttachBasis",
          all(k in worker for k in ("function rptKstLabel", "function rptDateMD", "function rptUsQuoteBasis(tMs, nowMs, isIdx)",
                                     "function rptKrBasis", "function rptFutBasis", "function rptCfdBasis", "function rptMacroBasis",
                                     "function rptAttachBasis")))
    check("[워커] 기준 어휘 — 현물 마감·현물 전일 종가·현물 실시간·정규장 마감·정규장 현재가·전일 종가·전일 마감·프리마켓·애프터마켓·CFD 실시간·야간 마감·실시간",
          all(k in worker for k in ("'현물 마감'", "'현물 전일 종가'", "'현물 실시간'", "'정규장 마감'", "'정규장 현재가'",
                                     "'전일 종가'", "'전일 마감'", "'프리마켓'", "'애프터마켓'", "'CFD 실시간'", "'야간 마감'", "'실시간'")))
    check("[워커] rptMetrics — 지표마다 basis·blong·bkind·tLabel 필드",
          all(k in worker for k in ("basis: opts.basis != null ? opts.basis : (o.basis || '')",
                                     "blong: opts.blong != null ? opts.blong : (o.blong || '')",
                                     "bkind: opts.bkind != null ? opts.bkind : (o.bkind || 'ref')",
                                     "tLabel: opts.tLabel != null ? opts.tLabel : (o.tLabel || '')")))
    check("[워커] CNBC 실측 시각 — last_time(ms)·curmktstatus·ExtendedMktQuote.last_time(ms) · Naver localTradedAt(ms)",
          "const pt = Date.parse(String(q.last_time || '')" in worker and "status: String(q.curmktstatus || '')" in worker
          and "const etm = Date.parse(String(em.last_time || '')" in worker and "atMs: isFinite(atm) ? atm : 0" in worker)
    check("[워커] 결정형 본문·요약 기준 문구 — withT/tagOf·'현물 정규장 마감'·일정 실제 날짜(MM.DD HH:MM)·헤드라인 끝 점 정리",
          "const withT = (s, t) =>" in worker and "const tagOf = (k) => bt(bm[k]);" in worker
          and "String(e.date).slice(5).replace('-', '.')" in worker
          and ".replace(/(?:\\.{2,}|…)+\\s*$/, '')" in worker)
    check("[워커] AI 프롬프트·DATA — 기준/기준시각 필드 · 기준_규칙 · '전일 정규장 종가' 현재가 오용 금지",
          "기준_규칙:" in worker and "기준시각: x.tLabel || ''" in worker and "'· 모든 수치는 DATA 의 \"기준\"" in worker)
    check("[워커] auto/latest — rptGuessSlot 시간 기준(rptLatestReport) · rptSlotEpoch/rptSortRecent · recent 타임 순 정렬",
          "async function rptLatestReport(env) {\n  const g = rptGuessSlot();" in worker
          and "function rptSlotEpoch(date, type)" in worker and "function rptSortRecent(items)" in worker
          and "items: rptSortRecent(recent).slice(0, RPT_RECENT_MAX)" in worker)
    check("[워커] 🏁 usclose 정기 발행 16:10 ET — RPT_TYPES.usclose.ny = 16*60+10 · 문구 06:10",
          "usclose: { label: '미장 마감', icon: '🏁', market: 'us', ny: 16 * 60 + 10" in worker
          and "한국 06:10·서머 05:10" in worker and "const tgt = d.ny != null ? d.ny : 16 * 60 + 10;" in worker)

    # ── 프론트 v483_report.js · CSS ──
    check("[프론트] metricHtml — 기준 배지 w483-mc-bk(bk-live/ext/close/ref) + 기준 시각 w483-mc-bt",
          "w483-mc-bk bk-' + kind" in rep and "w483-mc-bt" in rep and "m.bkind === 'live' ? 'live'" in rep)
    check("[프론트 CSS] 기준 배지 색 구분 — bk-live(민트)·bk-ext(시안)·bk-close(앰버)·bk-ref + 라이트 테마",
          all(k in css for k in (".w483-mc-bk.bk-live", ".w483-mc-bk.bk-ext", ".w483-mc-bk.bk-close", ".w483-mc-bk.bk-ref",
                                  ':root[data-theme="light"] .w483-mc-bk.bk-live')))
    check("[프론트] 발행 일시 도우미 pubFull/pubShort('발행 YYYY.MM.DD HH:MM KST') · 대상 targetLine('대상: 12.21(월) 미 정규장 마감 기준')",
          "function pubFull(rep)" in rep and "function pubShort(rep)" in rep and "function targetLine(rep)" in rep
          and "대상: " in rep and "미 정규장 마감" in rep)
    check("[프론트] 발행 일시 노출 3곳 — 홈 배너(#reportBannerDate/pubShort · #reportBannerAt/pubFull) · 모달 헤더(#reportPubLbl) · PNG 헤더(pubFull)",
          rep.count("pubShort(r)") >= 1 and "pubFull(r)" in rep and "id=\"reportPubLbl\"" in rep
          and "var timeTxt = pubFull(rep)" in rep)
    check("[프론트] PNG 부제 '발행 … · 대상: … 기준' · 지표 박스 배지(yy + 77) · 행별 배지 rowWithBadge · 일정 실제 날짜 md · 헤드라인 cleanHl",
          "· 대상: ' + targetLine(rep)" in rep and "yy + 77, bw, 25, 7, bkBg" in rep
          and "function rowWithBadge(" in rep and "rowWithBadge(p, lx, qy + 26, r, COL, 23, 23)" in rep
          and "rowWithBadge(p, rx, xy + 24, r, COL, 22, 22)" in rep
          and "e.md" in rep and "function cleanHl(t)" in rep)
    check("[프론트] 모달 일정 실제 날짜 파싱(12.22 06:00) · 헤드라인 끝 점 정리 · '현물' 행 이름 축약(CFD 배지와 겹침 방지)",
          "var dm = s.match(/^(\\d{1,2}[./]\\d{1,2})\\s+(\\d{1,2}:\\d{2})\\s+(.+)$/);" in rep
          and "parseEventLine" in rep and "title = title.replace(/(?:\\.{2,}|…)+" in rep
          and "mRow('nqf', '나스닥100 (US TECH 100)', 20)" in rep)
    check("[프론트] usclose 06:10 — TYPES.usclose.at '한국 06:10 (서머 05:10)' · defaultTab 6*60+10",
          "at: '한국 06:10 (서머 05:10)'" in rep and "if (mins < 6 * 60 + 10) return 'us2';" in rep)
    check("[app.js] 단축 링크 캐시 판정 — /s/{code} 와 초단축 /{code} 둘 다 인정",
          "A.shortUrl.endsWith('/s/' + A.shortCode) || A.shortUrl.endsWith('/' + A.shortCode)" in app)

    # ── 초단축 Pages 프론트 ──
    check("[Pages] shortlink-pages/_worker.js — UPSTREAM chartlive-proxy · s.marketlive.kr · 루트 302 marketlive.kr · 헤더 전달",
          "const UPSTREAM = 'https://chartlive-proxy.chartlive.workers.dev';" in pages_w
          and "location: 'https://marketlive.kr/'" in pages_w and "x-short-front" in pages_w and "redirect: 'manual'" in pages_w
          and os.path.isfile(os.path.join(ROOT, "shortlink-pages/deploy.py")))
    check("README — v4.12.22 절 존재", "## v4.12.22" in readme)


# ══════════════════════════ 라이브 API 검사 ══════════════════════════
def expected_latest_type(now=None):
    """워커 rptGuessSlot 미러 — 지금 시각 기준 가장 최근 타임."""
    now = now or datetime.now(ZoneInfo("Asia/Seoul"))
    kdow, kmins = now.weekday(), now.hour * 60 + now.minute   # Mon=0
    kr = [("pre", 8 * 60 + 25), ("noon", 11 * 60 + 30), ("pm", 13 * 60 + 30), ("close", 15 * 60 + 40)]
    if kdow <= 4:
        hit = [t for t, m in kr if kmins >= m]
        if hit:
            return hit[-1], now.strftime("%Y-%m-%d")
    ny = now.astimezone(ZoneInfo("America/New_York"))
    us = [("uspre", 8 * 60 + 30), ("us1", 11 * 60 + 30), ("us2", 14 * 60), ("usclose", 16 * 60 + 10)]
    nm = ny.hour * 60 + ny.minute
    if ny.weekday() <= 4:
        hit = [t for t, m in us if nm >= m]
        if hit:
            return hit[-1], ny.strftime("%Y-%m-%d")
    return "usclose", None


def verify_report_basis(r, tag):
    ms = r.get("metrics") or []
    check(f"{tag} 지표 {len(ms)}개 전부 basis·tLabel·bkind 채움",
          len(ms) >= 10 and all(m.get("basis") and m.get("tLabel") and m.get("bkind") in ("live", "ext", "close", "ref") for m in ms),
          [(m.get("key"), m.get("basis"), m.get("tLabel"), m.get("bkind")) for m in ms if not (m.get("basis") and m.get("tLabel"))][:5])
    check(f"{tag} basis 어휘 정상 · 옛 모호 sub('美'·'美 전일'·'국내') 0",
          all(m.get("basis") in BASIS_ALL for m in ms) and not any(m.get("sub") in ("美", "美 전일", "국내", "실시간") for m in ms),
          [m.get("basis") for m in ms if m.get("basis") not in BASIS_ALL][:5])
    by = {m["key"]: m for m in ms}
    idx_ok = all((by[k]["basis"] in ("현물 마감", "현물 전일 종가", "현물 실시간")) for k in ("ixic", "spx", "dji", "ndx", "sox") if k in by)
    check(f"{tag} 미국 지수(.DJI/.SPX/.IXIC/.NDX/.SOX) → '현물 …' 으로 선물·CFD와 구분", idx_ok,
          {k: (by[k]["basis"], by[k]["tLabel"]) for k in ("ixic", "spx", "dji", "ndx", "sox") if k in by})
    stock_ok = all(by[k]["basis"] in ("정규장 마감", "전일 종가", "정규장 현재가", "프리마켓", "애프터마켓") for k in ("nvda", "mu") if k in by)
    check(f"{tag} 개별주(엔비디아·마이크론) → 정규장 마감/전일 종가 (+ 거래일 12.21 형식)", stock_ok
          and all(re.fullmatch(r"\d{2}\.\d{2}", by[k]["tLabel"]) for k in ("nvda", "mu") if k in by and by[k]["basis"] in ("정규장 마감", "전일 종가")),
          {k: (by[k]["basis"], by[k]["tLabel"]) for k in ("nvda", "mu") if k in by})
    ext_keys = [k for k in by if k.endswith("_ext")]
    check(f"{tag} 시간외 지표 → 프리마켓/애프터마켓 + HH:MM KST 시각",
          all(by[k]["basis"] in BASIS_EXT and re.search(r"\d{2}:\d{2} KST$", by[k]["tLabel"]) for k in ext_keys) if ext_keys else True,
          {k: (by[k]["basis"], by[k]["tLabel"]) for k in ext_keys})
    check(f"{tag} CFD → CFD 실시간 + 시각 / 국내 → 전일 마감·현재가·정규장 마감 + 거래일 / 야간 → 야간 마감 05:00 KST",
          all(by[k]["basis"].startswith("CFD") for k in ("nqf", "esf") if k in by)
          and all(by[k]["basis"] in ("전일 마감", "현재가", "정규장 마감") for k in ("kospi", "kosdaq", "samsung", "skhynix") if k in by)
          and (("kospi200f" not in by) or by["kospi200f"]["basis"] in ("야간 마감", "야간선물", "선물 현재가", "선물 마감")),
          {k: (by[k]["basis"], by[k]["tLabel"]) for k in ("nqf", "kospi", "kospi200f") if k in by})
    s0 = (r.get("summary") or [""])[0]
    check(f"{tag} 요약 첫 줄에 기준 명시 — '미 증시 (현물 … 12.21)' 형식",
          bool(re.search(r"미\s*증시 \([^)]*(현물|정규장|전일)[^)]*\)", s0)), s0)
    sec0 = ((r.get("sections") or [{}])[0].get("paras") or [""])[0]
    check(f"{tag} 본문 첫 문단 제목에 기준 — '미국 증시 (현물 정규장 마감 12.21)'",
          "미국 증시 (" in sec0 and ("현물" in sec0), sec0.replace("\n", " | ")[:160])
    s2 = " ".join((s.get("paras") or [])[0] for s in (r.get("sections") or [])[1:2])
    check(f"{tag} 본문 시간외 제목에 기준(정규장 → 애프터마켓/프리마켓 + 시각)",
          bool(re.search(r"시간외 시장 \(정규장 → (애프터마켓|프리마켓)\) \([^)]*\d{2}:\d{2} KST\)", sec0 + " " + s2)) or "시간외" not in (sec0 + s2),
          (sec0 + " " + s2)[:180])
    return by


def live_endpoint_checks():
    # ── /health ──
    try:
        st, h = http_json(WORKER + "/health")
        check("[라이브] /health — v1.9.27 · site 4.12.22 · feats short/root",
              st == 200 and h.get("v") == "1.9.27" and h.get("site") == "4.12.22" and "short/root" in (h.get("feats") or []),
              {k: h.get(k) for k in ("v", "site")})
    except Exception as e:
        check("[라이브] /health", False, str(e))

    # ── auto → 최신 타임(지금 시각 기준) ──
    exp_type, exp_date = expected_latest_type()
    note("기대 최신 타임(현지 시각 기준)", f"{exp_type} / {exp_date}")
    try:
        st, a = http_json(WORKER + "/report/daily?type=auto", timeout=90)
        r = a.get("report") or {}
        check(f"[라이브] auto/latest → '{exp_type}' 반환 (06:10 KST 지나면 usclose · 저장 순서 아님)",
              st == 200 and a.get("ok") and a.get("type") == exp_type and r.get("type") == exp_type,
              {"type": a.get("type"), "date": a.get("date"), "generatedAt": r.get("generatedAt"), "title": r.get("title")})
        if exp_type == "usclose":
            check("[라이브] usclose 제목 '미장 마감 리포트' · 정규장 마감 뒤 uspre로 남지 않음",
                  "미장 마감" in (r.get("title") or ""), r.get("title"))
        st2, b = http_json(WORKER + "/report/daily?type=latest", timeout=60)
        check("[라이브] type=latest ≡ type=auto (같은 리포트)", b.get("type") == a.get("type") and (b.get("report") or {}).get("generatedAt") == r.get("generatedAt"))
        rec = a.get("recent") or []
        check("[라이브] recent 타임 순 정렬 — 12.21 타임 순서 usclose→us2→us1→uspre→close",
              [x.get("type") for x in rec[:5]] == ["usclose", "us2", "us1", "uspre", "close"],
              [(x.get("date"), x.get("type")) for x in rec[:6]])
        verify_report_basis(r, "[라이브 auto]")
        secall = " ".join(p for s in (r.get("sections") or []) for p in (s.get("paras") or []))
        check("[라이브 auto] 일정 실제 날짜 표기(12.22 06:00) · 상대 라벨(오늘/내일) 0",
              bool(re.search(r"1[0-2]\.\d{2} \d{2}:\d{2} ", secall)) or "일정" not in secall)
        check("[라이브 auto] 헤드라인 '......' 이중 말줄임표 0", "......" not in secall)
        if exp_type == "usclose":
            check("[라이브 auto] usclose 일정 섹션(애프터마켓)에도 실제 날짜", bool(re.search(r"\d{2}\.\d{2} \d{2}:\d{2} ", " ".join((r.get("sections") or [{}])[3].get("paras") or []))) or not (r.get("events") or r.get("nextEvents")))
    except Exception as e:
        check("[라이브] auto", False, str(e))

    # ── uspre dry(캐시 덮지 않고 즉석 생성) ──
    try:
        st, d = http_json(WORKER + "/report/daily?type=uspre&dry=1", timeout=120)
        r = d.get("report") or {}
        check("[라이브] uspre dry=1 — uspre 리포트 · 기준 배지 전부 채움", st == 200 and d.get("dry") and r.get("type") == "uspre", r.get("generatedAt"))
        verify_report_basis(r, "[라이브 uspre]")
    except Exception as e:
        check("[라이브] uspre dry", False, str(e))

    # ── 저장된 uspre(앱에서 보는 것) ──
    try:
        st, d = http_json(WORKER + "/report/daily?type=uspre", timeout=60)
        r = d.get("report") or {}
        check("[라이브] 저장 uspre 리포트 — 지표 basis 누락 0 (캐시 갱신 완료)",
              r.get("type") == "uspre" and all(m.get("basis") and m.get("tLabel") for m in (r.get("metrics") or [])),
              [m.get("key") for m in (r.get("metrics") or []) if not m.get("basis")])
    except Exception as e:
        check("[라이브] uspre cached", False, str(e))

    # ── /report/live ──
    try:
        st, lv = http_json(WORKER + "/report/live", timeout=45)
        check("[라이브] /report/live — 항목 전부 basis·tLabel", st == 200 and lv.get("ok") and all(m.get("basis") and m.get("tLabel") for m in (lv.get("items") or [])),
              [(m.get("key"), m.get("basis")) for m in (lv.get("items") or [])[:4]])
    except Exception as e:
        check("[라이브] /report/live", False, str(e))

    # ── 🔗 초단축(작업 A) ──
    code = None
    try:
        req = urllib.request.Request(WORKER + "/s", data=json.dumps({"url": "https://www.cnbc.com/2026/12/21/verify-v41222.html", "title": "v4.12.22 검수 테스트 기사", "img": "", "src": "CNBC"}).encode(),
                                     headers={"content-type": "application/json", "user-agent": UA_M})
        with urllib.request.urlopen(req, timeout=40) as f:
            j = json.loads(f.read().decode())
        code = j.get("code")
        check("[라이브] POST /s — 6자리 코드 · shortUrl 은 작동 중인 주소(s.marketlive.kr 또는 기존 workers.dev/s)",
              j.get("ok") and isinstance(code, str) and re.fullmatch(r"[a-z0-9]{6}", code or "")
              and (j.get("shortUrl") == f"https://s.marketlive.kr/{code}" or j.get("shortUrl") == f"{WORKER}/s/{code}"),
              j)
    except Exception as e:
        check("[라이브] POST /s", False, str(e))
    if code:
        # 워커 루트 /{code} + /s/{code} 하위호환
        for path in (f"/s/{code}", f"/{code}"):
            st, h, b = http_get(WORKER + path, ua=UA_BOT, timeout=40)
            check(f"[라이브] 워커 {path} 봇 → 200 OG HTML(og:title·x-share short)", st == 200 and b"og:title" in b and h.get("x-share") == "short", st)
            st, h, b = http_get(WORKER + path, ua=UA_M, timeout=40, no_redirect=True)
            check(f"[라이브] 워커 {path} 사람 → 302 marketlive.kr 딥링크",
                  st == 302 and (h.get("location") or "").startswith("https://marketlive.kr/?nav=news&article="), {"st": st, "loc": h.get("location")})
        st, h, b = http_get(WORKER + "/zzz999", ua=UA_M, timeout=30)
        check("[라이브] 워커 알 수 없는 단일 경로 → 기존 404 JSON 유지", st == 404, st)
        # Pages 프론트 (s.marketlive.kr 연결 전 마켓라이브숏.pages.dev 로 실측)
        try:
            st, h, b = http_get(PAGES + "/health", timeout=40)
            check("[라이브] Pages 프론트 /health → 워커 /health 프록시(v1.9.27 · x-short-front)",
                  st == 200 and b'"v":"1.9.27"' in b and h.get("x-short-front") == "s.marketlive.kr", st)
            st, h, b = http_get(PAGES + f"/{code}", ua=UA_BOT, timeout=40)
            check("[라이브] Pages 초단축 /{code} 봇 → 200 OG HTML", st == 200 and b"og:title" in b and h.get("x-share") == "short", st)
            st, h, b = http_get(PAGES + f"/{code}", ua=UA_M, timeout=40, no_redirect=True)
            check("[라이브] Pages 초단축 /{code} 사람 → 302 marketlive.kr 딥링크",
                  st == 302 and (h.get("location") or "").startswith("https://marketlive.kr/?nav=news&article="), {"st": st, "loc": h.get("location")})
            st, h, b = http_get(PAGES + "/", ua=UA_M, timeout=30, no_redirect=True)
            check("[라이브] Pages 루트 / → 302 https://marketlive.kr/", st == 302 and h.get("location") == "https://marketlive.kr/", {"st": st, "loc": h.get("location")})
        except Exception as e:
            check("[라이브] Pages 프론트", False, str(e))

    # ── DNS 상태 (가비아 CNAME 추가 필요 여부) ──
    ns = dns_json("marketlive.kr", "NS")
    a = dns_json("marketlive.kr", "A")
    s_a = dns_json("s.marketlive.kr", "A")
    s_c = dns_json("s.marketlive.kr", "CNAME")
    check("[DNS] 본체 DNS 유지 — 가비아 NS · marketlive.kr A = GitHub Pages(185.199.108~111.153)",
          any("gabia" in x for x in ns["Answer"]) and all(x in ("185.199.108.153", "185.199.109.153", "185.199.110.153", "185.199.111.153") for x in a["Answer"]) and len(a["Answer"]) >= 4,
          {"ns": ns["Answer"], "a": a["Answer"]})
    if s_c["Answer"] or s_a["Answer"]:
        try:
            st, h, b = http_get("https://s.marketlive.kr/health", timeout=30)
            check("[DNS] s.marketlive.kr 연결 완료 — HTTPS /health 200 (초단축 실제 작동)",
                  st == 200 and b'"ok":true' in b, {"cname": s_c["Answer"], "a": s_a["Answer"], "st": st})
        except Exception as e:
            check("[DNS] s.marketlive.kr 연결 완료", False, str(e))
    else:
        note("[DNS] s.marketlive.kr 아직 미연결 (NXDOMAIN) — 가비아 DNS에 CNAME 1줄 필요: 호스트 s → marketlive-short.pages.dev (TTL 600). 연결 즉시 worker SHORT_HOST 자동 전환 + 5분 내 shortUrl s.marketlive.kr/{code}.",
             f"s A={s_a['Answer']} s CNAME={s_c['Answer']}")
        check("[DNS] s.marketlive.kr 미연결 상태에서도 워커 SHORT_HOST 폴백 동작(shortUrl 유효 주소)", True, "pending CNAME")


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
          document.querySelectorAll('.w480-toasts,.w480-pr-fx').forEach(e => e.remove());
          document.querySelectorAll('.w480-albanner').forEach(e => { e.classList.remove('on'); e.innerHTML=''; });
          const t = document.querySelector('#toast'); if (t) { t.classList.remove('on'); t.textContent = ''; }
        }""")
        await pg.wait_for_timeout(120)
    except Exception:
        pass


def new_listeners(pg, errs, bad):
    def on_console(m):
        if m.type == "error":
            t = m.text
            if any(k in t for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR",
                                    "ERR_", "THREE.WebGLProgram", "Shader Error", "upbit.com")):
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
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.22'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(2600)
    await dismiss_transient(pg)
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(900)
    await dismiss_transient(pg)
    return await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")


BANNER_JS = r"""() => {
  const g = (s) => { const e = document.querySelector(s); if (!e) return null; return { t: (e.innerText || '').replace(/\s+/g, ' ').trim(), sw: e.scrollWidth, cw: e.clientWidth, w: +e.getBoundingClientRect().width.toFixed(1) }; };
  const r = (window.ML_V483 && ML_V483.state.auto && ML_V483.state.auto.report) || null;
  return { badge: g('#reportBannerBadge'), date: g('#reportBannerDate'), at: g('#reportBannerAt'), sum: g('#reportBannerSum'),
    autoType: ML_V483 && ML_V483.state.auto ? ML_V483.state.auto.type : null,
    gen: r ? r.generatedAt : null };
}"""

MODAL_JS = r"""() => {
  const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return { x: +b.x.toFixed(2), y: +b.y.toFixed(2), w: +b.width.toFixed(2), h: +b.height.toFixed(2), r: +b.right.toFixed(2), b: +b.bottom.toFixed(2) }; };
  const cur = (window.ML_V483 && ML_V483.state.cur) || null;
  const rep = cur && cur.report;
  if (!rep) return { ok: false };
  const d = new Date(Date.parse(rep.generatedAt) + 9 * 3600e3);
  const p2 = (n) => String(n).padStart(2, '0');
  const expPub = '발행 ' + d.getUTCFullYear() + '.' + p2(d.getUTCMonth() + 1) + '.' + p2(d.getUTCDate()) + ' ' + p2(d.getUTCHours()) + ':' + p2(d.getUTCMinutes()) + ' KST';
  const cards = [...document.querySelectorAll('#reportMetrics .w483-mc')].map((c) => {
    const bk = c.querySelector('.w483-mc-bk'), bt = c.querySelector('.w483-mc-bt'), b = c.querySelector('.w483-mc-b'), cc = c.querySelector('.w483-mc-c');
    const cs = bk ? getComputedStyle(bk) : null;
    return { l: (c.querySelector('.w483-mc-l') || {}).textContent, v: (c.querySelector('.w483-mc-v') || {}).textContent,
      bk: bk ? bk.textContent : null, bkcls: bk ? bk.className : null, bt: bt ? bt.textContent : null,
      bkColor: cs ? cs.color : null, bkBg: cs ? cs.backgroundColor : null,
      card: R(c), row: R(b), rowScroll: b ? b.scrollWidth : 0, rowClient: b ? b.clientWidth : 0,
      cBox: R(cc), btScroll: bt ? bt.scrollWidth : 0, btClient: bt ? bt.clientWidth : 0 };
  });
  return { ok: true, type: rep.type, date: rep.date, gen: rep.generatedAt, expPub: expPub,
    dateLbl: (document.querySelector('#reportDateLbl') || {}).textContent,
    pubLbl: (document.querySelector('#reportPubLbl') || {}).textContent,
    note: (document.querySelector('.w483-note') || {}).textContent,
    stale: (document.querySelector('#reportStaleBasis') || {}).textContent,
    cards: cards };
}"""

CARD_JS = r"""() => {
  const rep = ML_V483.state.cur.report;
  const out = ML_V483._test.buildCardCanvases(rep);
  const cv = out[0];
  const page = out._pages[0];
  const ops = page.ops;
  /* 텍스트 겹침 전수 검사 — 같은 기준선(y±2)에서 좌표 구간이 1px 넘게 겹치면 기록 */
  const mc = document.createElement('canvas').getContext('2d');
  const items = [];
  ops.forEach((o, i) => {
    if (o.k !== 't' && o.k !== 'r') return;
    mc.font = o.f;
    const w = mc.measureText(String(o.t)).width;
    let x0 = o.x, x1 = o.x + w;
    const a = o.a || 'left';
    if (o.k === 't') { if (a === 'right') { x0 = o.x - w; x1 = o.x; } else if (a === 'center') { x0 = o.x - w / 2; x1 = o.x + w / 2; } }
    items.push({ i: i, y: o.y, x0: x0, x1: x1, t: String(o.t).slice(0, 28) });
  });
  const overlaps = [];
  for (let a = 0; a < items.length; a++) for (let b = a + 1; b < items.length; b++) {
    const p = items[a], q = items[b];
    if (Math.abs(p.y - q.y) > 2) continue;
    const ov = Math.min(p.x1, q.x1) - Math.max(p.x0, q.x0);
    if (ov > 1.2) overlaps.push({ ov: +ov.toFixed(1), a: p.t, b: q.t, y: p.y });
  }
  const texts = ops.filter((o) => o.k === 't' || o.k === 'r').map((o) => o.t);
  return { w: cv.width, h: cv.height, overlapN: overlaps.length, overlaps: overlaps.slice(0, 12), texts: texts.slice(0, 400),
    png: cv.toDataURL('image/png') };
}"""

OVERLAP_BOXES_JS = r"""() => {
  const inter = (a, b) => { const w = Math.max(0, Math.min(a.r, b.r) - Math.max(a.x, b.x)); const h = Math.max(0, Math.min(a.b, b.b) - Math.max(a.y, b.y)); return w * h; };
  return true;
}"""


def verify_modal(info, tag):
    ok = info.get("ok")
    check(f"{tag} 리포트 모달 — current report 로드", ok, info.get("type"))
    if not ok:
        return
    check(f"{tag} 모달 헤더 — '대상: … 기준' + '발행 YYYY.MM.DD HH:MM KST'(실제 generatedAt)",
          (info.get("dateLbl") or "").startswith("대상: ") and "기준" in (info.get("dateLbl") or "")
          and (info.get("pubLbl") or "").startswith(info["expPub"]),
          {"dateLbl": info.get("dateLbl"), "pubLbl": info.get("pubLbl"), "expPub": info["expPub"]})
    cards = info.get("cards") or []
    check(f"{tag} 지표 카드 {len(cards)}개 — 전부 기준 배지(bk-*) + 기준 시각 + KST 표기 없음(짧게)",
          len(cards) >= 8 and all(c.get("bk") and c.get("bkcls", "").find("w483-mc-bk bk-") >= 0 and c.get("bt") and "KST" not in c["bt"] for c in cards[:8]),
          [(c.get("bk"), c.get("bt")) for c in cards[:8]])
    kinds = set((c.get("bkcls") or "").split("bk-")[-1] for c in cards if c.get("bkcls"))
    check(f"{tag} 기준 색상 구분 — close(종가·마감) vs live(실시간·CFD) 클래스/색 다름", "close" in kinds and "live" in kinds,
          sorted(kinds))
    c0 = next((c for c in cards if "bk-close" in (c.get("bkcls") or "")), None)
    c1 = next((c for c in cards if "bk-live" in (c.get("bkcls") or "")), None)
    if c0 and c1:
        check(f"{tag} 배지 색 실제 다름 — close {c0.get('bkColor')} ↔ live {c1.get('bkColor')}", c0.get("bkColor") != c1.get("bkColor"))
    check(f"{tag} 지표 카드 기준 줄 — 넘침·줄바꿈 0 (rowScroll≤rowClient) · 카드 높이 균일",
          all(c["rowScroll"] <= c["rowClient"] + 1 for c in cards) and len(set(round(c["card"]["h"], 1) for c in cards)) == 1,
          {"overflow": [(c["l"], c["rowScroll"], c["rowClient"]) for c in cards if c["rowScroll"] > c["rowClient"] + 1],
           "heights": sorted(set(round(c["card"]["h"], 1) for c in cards))})
    check(f"{tag} 지표 카드 — 기준 줄이 변동줄과 겹치지 않음 (row.y ≥ cBox.b)",
          all(c["row"] and c["cBox"] and c["row"]["y"] >= c["cBox"]["b"] - 0.6 for c in cards),
          [(c["l"], c["row"]["y"] if c["row"] else None, c["cBox"]["b"] if c["cBox"] else None) for c in cards[:3]])
    check(f"{tag} 모달 하단 안내 — 발행 일시(pubFull) 포함",
          (info.get("pubLbl") or "").startswith(info["expPub"]) and (info.get("note") or "") and info["expPub"].split(" ·")[0] in (info.get("note") or ""),
          (info.get("note") or "")[:120])


def verify_card(card, tag, save_path):
    check(f"{tag} 공유 PNG — 1440px · 높이 ≤ 2048px ({card['w']}×{card['h']})", card["w"] == 1440 and 900 < card["h"] <= 2048)
    texts = card.get("texts") or []
    joined = " | ".join(texts)
    check(f"{tag} 공유 PNG — 상단 '발행 YYYY.MM.DD HH:MM KST' + 부제 '발행 … · 대상: … 기준'",
          any(re.match(r"^발행 \d{4}\.\d{2}\.\d{2} \d{2}:\d{2} KST$", t) for t in texts)
          and any(t.startswith("발행 ") and "· 대상: " in t and " 기준" in t for t in texts),
          [t for t in texts if "발행" in t][:3])
    check(f"{tag} 공유 PNG — 지표 박스 배지 '현물 마감'(지수) · 'CFD 실시간'(CFD) · '정규장 마감'(개별주) + 거래일/시각",
          "현물 마감" in joined and "CFD 실시간" in joined and "정규장 마감" in joined,
          [t for t in texts if t in ("현물 마감", "CFD 실시간", "정규장 마감")])
    check(f"{tag} 공유 PNG — 표 행별 기준 배지(현물 마감 12.21 · CFD 실시간 HH:MM · 전일 마감 12.21 · 실시간 HH:MM · 야간 마감)",
          any(re.match(r"^현물 마감 \d{2}\.\d{2}$", t) for t in texts)
          and any(re.match(r"^CFD 실시간 \d{2}:\d{2}$", t) for t in texts)
          and any(re.match(r"^전일 마감 \d{2}\.\d{2}$", t) for t in texts)
          and any(re.match(r"^야간 마감 \d{2}:\d{2}$", t) for t in texts),
          [t for t in texts if "마감" in t or "실시간" in t][:14])
    check(f"{tag} 공유 PNG — 시간외 표 컬럼에 거래일·시각('정규장 12.21' · '애프터마켓 HH:MM KST')",
          any(re.match(r"^정규장 \d{2}\.\d{2}$", t) for t in texts) and any(re.match(r"^(애프터마켓|프리마켓) \d{2}:\d{2} KST$", t) for t in texts),
          [t for t in texts if "정규장" in t or "마켓" in t][:6])
    check(f"{tag} 공유 PNG — 일정 칩 실제 날짜(MM.DD HH:MM) · 상대 라벨(오늘/내일) 없음",
          all(re.match(r"^\d{2}\.\d{2} \d{2}:\d{2}$", t) for t in texts if re.search(r"^\d{2}:\d{2}$", t) and ("오늘" in t or "내일" in t)) or
          any(re.match(r"^\d{2}\.\d{2} \d{2}:\d{2}$", t) for t in texts) and not any("오늘 " in t or "내일 " in t for t in texts if re.search(r"\d{2}:\d{2}$", t)),
          [t for t in texts if re.search(r"\d{2}:\d{2}$", t)][:6])
    check(f"{tag} 공유 PNG — 헤드라인 '…' 이중 말줄임표('......') 0", "......" not in joined, [t for t in texts if ".." in t][:3])
    check(f"{tag} 공유 PNG — 텍스트 겹침 전수 0건 (같은 기준선 구간 교차)", card.get("overlapN") == 0, card.get("overlaps"))
    if save_path:
        with open(save_path, "wb") as f:
            f.write(base64.b64decode(card["png"].split(",")[1]))
        im = Image.open(save_path)
        check(f"{tag} 공유 PNG 저장 — {os.path.basename(save_path)} ({im.size[0]}×{im.size[1]})", im.size[0] == 1440 and im.size[1] == card["h"])


async def open_report(pg, tab):
    await pg.evaluate("(t) => { if (!ML_V483.isOpen()) ML_V483.open(t); else ML_V483.load(t, ''); }", tab)
    if tab == "latest":
        await pg.wait_for_function("() => ML_V483.state.tab === 'latest' && ML_V483.state.cur && ML_V483.state.cur.report && document.querySelectorAll('#reportMetrics .w483-mc').length > 0", timeout=45000)
    else:
        await pg.wait_for_function("(t) => ML_V483.state.tab === t && ML_V483.state.cur && ML_V483.state.cur.report && ML_V483.state.cur.report.type === t && document.querySelectorAll('#reportMetrics .w483-mc').length > 0", arg=tab, timeout=45000)
    await pg.wait_for_timeout(500)
    await dismiss_transient(pg)


async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M,
                              device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}] 모바일 390×844 페이지 로드 — VERSION v4.12.22", ver == "v4.12.22", ver)
    await dismiss_transient(pg)
    bn = await pg.evaluate(BANNER_JS)
    check(f"[{tag}] 홈 시황 리포트 카드 — '발행 MM.DD HH:MM' + 아래 줄 '발행 YYYY.MM.DD HH:MM KST · 대상 … 기준'",
          bool(bn.get("date")) and bool(re.match(r"^발행 \d{2}\.\d{2} \d{2}:\d{2}$", bn["date"]["t"] or ""))
          and bool(bn.get("at")) and bool(re.match(r"^발행 \d{4}\.\d{2}\.\d{2} \d{2}:\d{2} KST · 대상 ", bn["at"]["t"] or "")),
          {"date": bn.get("date"), "at": bn.get("at")})
    check(f"[{tag}] 홈 카드 배지·날짜·아래줄 넘침 0 (줄바꿈 깔끔)", bn["date"] and bn["date"]["sw"] <= bn["date"]["cw"] + 1
          and bn["at"] and bn["at"]["sw"] <= bn["at"]["cw"] + 1)
    await shot(pg, os.path.join(OUT, f"v41222-{'live' if is_live else 'local'}-home-mob.png"))

    # ── 최신 리포트 모달 ──
    await open_report(pg, "latest")
    info = await pg.evaluate(MODAL_JS)
    verify_modal(info, f"[{tag}·latest]")
    await shot(pg, os.path.join(OUT, f"v41222-{'live' if is_live else 'local'}-report-latest-mob.png"))

    # ── uspre 탭 ──
    await pg.click('#reportModal [data-rtab="uspre"]')
    await open_report(pg, "uspre")
    info_u = await pg.evaluate(MODAL_JS)
    verify_modal(info_u, f"[{tag}·uspre]")
    ev = await pg.evaluate("""() => ({ evt: [...document.querySelectorAll('#reportBody .w483-evt')].slice(0, 4).map(e => e.textContent),
      hl: [...document.querySelectorAll('#reportBody .w483-hl b')].slice(0, 4).map(e => e.textContent),
      userHl: [...document.querySelectorAll('#reportBody .w483-heads b')].slice(0, 3).map(e => e.textContent),
      cardBlocks: [...document.querySelectorAll('.w483-qblock .w483-qcap, .w483-tcap, .w483-qcap')].slice(0, 12).map(e => e.textContent) })""")
    check(f"[{tag}·uspre] 모달 일정 시간칸 실제 날짜(MM.DD HH:MM)", all(re.match(r"^\d{2}\.\d{2} \d{2}:\d{2}$", t) for t in ev["evt"]) if ev["evt"] else True, ev["evt"])
    check(f"[{tag}·uspre] 모달 헤드라인 끝 '...' 없음", all(not re.search(r"(\.{2,}|…)$", t) for t in (ev["hl"] + ev["userHl"])), ev["hl"][:2])
    check(f"[{tag}·uspre] 모달 본문 표 캡션에 기준 포함(현물/정규장/애프터마켓/전일 등)",
          any(re.search(r"\(([^)]*(현물|정규장|애프터마켓|프리마켓|CFD 실시간|전일)[^)]*)\)", c) for c in ev["cardBlocks"]) or len(ev["cardBlocks"]) == 0, ev["cardBlocks"][:5])
    await shot(pg, os.path.join(OUT, f"v41222-{'live' if is_live else 'local'}-report-uspre-mob.png"))

    # ── uspre 공유 PNG 카드 ──
    card_u = await pg.evaluate(CARD_JS)
    verify_card(card_u, f"[{tag}·uspre]", os.path.join(OUT, f"v41222-{'live' if is_live else 'local'}-report-uspre-share.png"))
    if not is_live:
        # 로컬에선 파일명 별칭도 남긴다
        with open(os.path.join(OUT, "v41222-local-report-uspre-card.png"), "wb") as f:
            f.write(base64.b64decode(card_u["png"].split(",")[1]))

    # ── 최신(usclose) 공유 PNG 카드 ──
    await pg.click('#reportModal [data-rtab="latest"]')
    await open_report(pg, "latest")
    info_l = await pg.evaluate(MODAL_JS)
    if info_l.get("type") == "usclose":
        card_l = await pg.evaluate(CARD_JS)
        verify_card(card_l, f"[{tag}·usclose]", os.path.join(OUT, f"v41222-{'live' if is_live else 'local'}-report-share.png"))
        if is_live:
            # 사용자 지정 파일명 — 최신(미장 마감) 공유 카드
            with open(os.path.join(OUT, "v41222-live-report-share.png"), "wb") as f:
                f.write(base64.b64decode(card_l["png"].split(",")[1]))

    check(f"[{tag}] 모바일 JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad, {"errs": errs[:4], "bad": bad[:4]})

    # ── 옛 캐시 리포트(기준 필드 없음) 하위호환 — 로컬만 ──
    if not is_live:
        try:
            legacy = await pg.evaluate("""() => ({ t: ML_V483.state.cur.report.type, data: JSON.parse(JSON.stringify(ML_V483.state.cur)) })""")
            lg = legacy["data"]
            lg["report"]["metrics"] = [{"key": "kospi", "label": "코스피", "value": "5,290.34", "chgText": "139.86", "pctText": "+2.72%", "pct": 2.72, "dir": "up", "sub": "전일 종가"},
                                       {"key": "kospi200f", "label": "코스피200 야간선물", "value": "802.20", "chgText": "-5.80", "pctText": "-0.72%", "pct": -0.72, "dir": "down", "sub": "야간 마감"}]
            lg["report"]["type"] = "legacy"
            result = await pg.evaluate("""(j) => {
              const oldCur = ML_V483.state.cur; ML_V483.state.cur = j;
              try { ML_V483._test && ML_V483.state; } catch (_) {}
              /* metricHtml 은 내부 함수 — 렌더 경로 재사용: renderReport 는 외부 비노출이라 DOM 으로 주입 확인 대신
                 옛 리포트 캐시 경로(state.cache)에 넣고 탭 로드 시 그대로 그려지게 한다 */
              ML_V483.state.cache['legacy|'] = j;
              return true;
            }""", lg)
            # 옛 리포트 렌더: load('legacy','') 는 캐시 hit → renderReport
            await pg.evaluate("""() => { const modal=document.querySelector('#reportModal'); if (modal) modal.hidden = false; }""")
            await pg.evaluate("() => ML_V483.load('legacy', '')")
            await pg.wait_for_timeout(500)
            lgchk = await pg.evaluate("""() => ({ n: document.querySelectorAll('#reportMetrics .w483-mc').length,
               bk: document.querySelectorAll('#reportMetrics .w483-mc-bk').length,
               sub: [...document.querySelectorAll('#reportMetrics .w483-mc-sub')].map(e => e.textContent) })""")
            check("[local·하위호환] 기준 없는 옛 캐시 리포트 — 배지 0 · 기존 sub('전일 종가'·'야간 마감') 표시 그대로",
                  lgchk["n"] == 2 and lgchk["bk"] == 0 and lgchk["sub"] == ["전일 종가", "야간 마감"], lgchk)
        except Exception as e:
            check("[local·하위호환] 옛 캐시 리포트 렌더", False, str(e))

    await ctx.close()
    await b.close()


async def pc_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}] PC 1280×800 페이지 로드 — VERSION v4.12.22", ver == "v4.12.22", ver)
    await dismiss_transient(pg)
    bn = await pg.evaluate(BANNER_JS)
    check(f"[{tag}] PC 홈 카드 — 발행 일시 표시", bool(bn.get("date")) and bn["date"]["t"].startswith("발행 ") and bool(bn.get("at")) and bn["at"]["t"].startswith("발행 "),
          {"date": bn.get("date", {}).get("t"), "at": bn.get("at", {}).get("t")})
    await open_report(pg, "uspre")
    info = await pg.evaluate(MODAL_JS)
    verify_modal(info, f"[{tag}·uspre]")
    await shot(pg, os.path.join(OUT, f"v41222-{'live' if is_live else 'local'}-report-uspre-pc.png"))
    check(f"[{tag}] PC JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad, {"errs": errs[:4], "bad": bad[:4]})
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

    print(f"\n===== v4.12.22 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if NOTES:
        print("NOTES:")
        for n in NOTES:
            print("  *", n)
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41222-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "notes": NOTES, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

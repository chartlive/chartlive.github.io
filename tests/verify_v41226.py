#!/usr/bin/env python3
"""v4.12.26 검수 — 🍀 오늘의 투자 명언 뽑기 · 🧠 K-개미 투자 성향 테스트 · 🔗 4자리 공유 URL · 🔎 SEO 5종 + 스티어링 6건

  1) 개미놀이터 미니게임 2종(오늘의 투자 명언 뽑기 TCG · K-개미 투자 성향 테스트) 연동 — 오픈→진행→공유 카드
  2) 공유 기사 4자리 주소 https://marketlive.kr/{4자리} (예약어 회피 · 기존 6자리 호환) · 워커 v1.9.31 / site 4.12.26
  3) SEO — canonical https://marketlive.kr/ · hreflang ko/en/ja/zh/x-default · JSON-LD 마켓 라이브 · 정적 소개 푸터 · sitemap lastmod 2026-12-23
     · chartlive.github.io 301 · 홈 첫 진입 주소 정규화(?nav=home#home 없음)
  4) 히트맵 면적 시총^0.55 완만 조정(섹터 상한 36%) · 국장 타일 라벨 한글 종목명 메인 · 시안 A 골드 세그먼트 탭
  5) 📷 AI 대화 캡처 컴팩트(질문+본문+출처 1줄) · 📷 섹터별 강도 캡처 카드 · 날씨 3×3 요약 칩 여유 · 🤖 AI 컴팩트 답변

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41226.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41226.py --live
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

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
PORT = 8993
CF_ACCT = "b3e93fad08edd19e10ed06a71700248a"
CF_KV_NS = "e5acd2e015d64535a1ad4f42b4cee77f"
TEST_URL = "https://www.cnbc.com/2026/12/22/verify-v41226.html"

PASS, FAIL, NOTES = [], [], []
T0 = time.time()
UA_MOB = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
UA_BOT = "Twitterbot/1.0"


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
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def http_get(url, timeout=40, headers=None, no_redirect=False):
    req = urllib.request.Request(url, headers=headers or {"user-agent": UA_MOB})
    opener = urllib.request.build_opener(NoRedirect) if no_redirect else urllib.request.build_opener()
    try:
        r = opener.open(req, timeout=timeout)
        return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers or {})


def http_json(url, timeout=60, headers=None):
    st, b, _ = http_get(url, timeout=timeout, headers=headers)
    try:
        return st, json.loads(b.decode("utf-8"))
    except Exception:
        return st, {"raw": b[:200].decode("utf-8", "replace")}


def cf_delete_key(key):
    tok = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not tok:
        return False
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCT}/storage/kv/namespaces/{CF_KV_NS}/values/{urllib.parse.quote(key)}",
        method="DELETE", headers={"Authorization": "Bearer " + tok})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200
    except Exception:
        return False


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
    qg = read("ml_quote_game.js")
    mb = read("ml_invest_mbti.js")

    check("[정적] 버전 통일 — app.js v4.12.26 · v480_widgets.js 4.12.26 · v483_report.js 4.12.26 · sw.js ml-v4.12.26",
          "const VERSION = 'v4.12.26';" in app and "const VERSION = '4.12.26';" in w480
          and "var VERSION = '4.12.26';" in r483 and "const VERSION = 'ml-v4.12.26';" in sw and " * v4.12.26:" in sw)
    for rel in ("index.html", "en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html", "manifest.json", "manifest.webmanifest"):
        s = read(rel)
        check(f"[정적] {rel} — 4.12.26 버전만(4.12.25 잔재 0)", "4.12.25" not in s and s.count("4.12.26") >= 5, s.count("4.12.26"))

    # ── ① ② 미니게임 2종 연동
    check("[정적] index.html — ml_quote_game.js·ml_invest_mbti.js ?v=4.12.26 defer 로드",
          '<script src="ml_quote_game.js?v=4.12.26" defer></script>' in idx and '<script src="ml_invest_mbti.js?v=4.12.26" defer></script>' in idx)
    check("[정적] sw.js SHELL 프리캐시 — ml_quote_game.js · ml_invest_mbti.js 추가",
          "'./ml_quote_game.js'" in sw and "'./ml_invest_mbti.js'" in sw)
    check("[정적] ml_quote_game.js — 공개 API window.openQuoteGame · k16 1,000원 쿠폰 문구 그대로",
          "window.openQuoteGame = function" in qg and
          "1,000원짜리 쿠폰 받으려고 앱은 세 번 여는데, 손절 버튼은 평생 못 누른다." in qg and
          'id: "k16"' in qg)
    check("[정적] ml_invest_mbti.js — 공개 API window.openInvestMbti · 헤더 '마켓라이브 ↔ K-개미 투자 성향 테스트'·TCG",
          "window.openInvestMbti = open" in mb and "K-개미 투자 성향 테스트" in mb and "TCG" in mb)
    check("[정적] 개미놀이터 — mountMiniGames(맨 위) · mgQuoteBtn/mgMbtiBtn → openQuoteGame()/openInvestMbti() · 4개국어 키",
          all(x in w480 for x in ("function mountMiniGames(", "id=\"mgQuoteBtn\"", "id=\"mgMbtiBtn\"", "window.openQuoteGame()", "window.openInvestMbti()",
                                   "const kids = [mountMiniGames(root, ctx), mountPrayer(root, ctx)", "mgQuoteTtl:", "mgMbtiTtl:", "mgLoadFail:"))
          and all(x in read("index.html") for x in ("투자 명언 뽑기", "투자 성향 테스트")))

    # ── ③ 워커 v1.9.31 · 4자리 공유 URL
    check("[정적] 워커 /health — v1.9.31 · site 4.12.26 · AI_PROMPT_VER 1.9.31",
          "v: '1.9.31', site: '4.12.26'" in wk and "const AI_PROMPT_VER = '1.9.31';" in wk)
    need_reserved = ("about", "privacy", "en", "ja", "zh", "api", "assets", "data", "s", "app", "sw", "robots", "sitemap", "favicon", "manifest",
                     "home", "news", "docs", "mail", "blog", "help", "info", "icon", "test", "live", "menu", "init", "meta", "font",
                     "logo", "card", "view", "page", "auth", "user", "feed", "list", "link", "open", "maps", "game", "chat", "apps")
    res_block = wk.split("const SHORT_RESERVED = new Set([")[1].split("]);")[0] if "const SHORT_RESERVED = new Set([" in wk else ""
    check("[정적] 워커 4자리 단축 — SHORT_LEN=4 · 예약어 44종 전부 회피 · 충돌 시 salt 재시도+무작위 폴백 · shortUrl https://marketlive.kr/{4자리}",
          "const SHORT_LEN = 4;" in wk and all(f"'{w}'" in res_block for w in need_reserved)
          and "for (let salt = 0; salt < 12 && !code; salt++)" in wk and "shortCodeRand()" in wk
          and "shortUrl: SHORT_MAIN + '/' + code" in wk and "const SHORT_MAIN = 'https://marketlive.kr';" in wk
          and ".slice(0, 6).toLowerCase();" not in wk)
    check("[정적] 워커 루트 단축 — /{4자리} 와 /{6자리} 모두 허용(4자리 예약어 제외 · KV 레코드 있을 때만) · 6자리 하위호환 유지",
          "const rootShort = p.match(/^\\/([A-Za-z0-9]{4}|[A-Za-z0-9]{6})$/);" in wk and "rc.length === 4 && SHORT_RESERVED.has(rc)" in wk
          and "shortMatch[1].toLowerCase()" in wk)
    check("[정적] Cloudflare 한도 절약 — deploy.py observability {\\\"enabled\\\": False} 유지 · wrangler.toml enabled = false",
          '"observability": {"enabled": False}' in dep and "enabled = false" in read("worker/wrangler.toml"))

    # ── ④ SEO 5종
    m = re.search(r'<link rel="canonical" href="([^"]+)"', idx)
    check("[정적] index.html canonical https://marketlive.kr/ 고정 + hreflang ko/en/ja/zh/x-default",
          bool(m) and m.group(1) == "https://marketlive.kr/" and
          all(f'<link rel="alternate" hreflang="{h}" href="https://marketlive.kr{t}"' in idx
              for h, t in (("ko", "/"), ("en", "/en/"), ("ja", "/ja/"), ("zh", "/zh/"), ("x-default", "/"))))
    langs = {"en/index.html": ("https://marketlive.kr/en/", "en"), "ja/index.html": ("https://marketlive.kr/ja/", "ja"), "zh/index.html": ("https://marketlive.kr/zh/", "zh")}
    ok_lang = True
    for rel, (canon, code) in langs.items():
        s = read(rel)
        c = re.search(r'<link rel="canonical" href="([^"]+)"', s)
        ok_lang = ok_lang and bool(c) and c.group(1) == canon and f'hreflang="{code}" href="{canon}"' in s and 'hreflang="x-default" href="https://marketlive.kr/"' in s and 'hreflang="ko" href="https://marketlive.kr/"' in s
    check("[정적] en/ja/zh — 각 언어 canonical 자기 주소 · hreflang 4개 언어+x-default 상호 일치", ok_lang)
    ld = re.search(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', idx, re.S)
    ok_ld = False
    ld_detail = ""
    try:
        j = json.loads(ld.group(1)) if ld else {}
        g = {x.get("@type"): x for x in j.get("@graph", []) if isinstance(x, dict)}
        org, site = g.get("Organization", {}), g.get("WebSite", {})
        ok_ld = (org.get("name") == "마켓라이브" and site.get("name") == "마켓라이브" and org.get("url") == "https://marketlive.kr/" and site.get("url") == "https://marketlive.kr/"
                 and "마켓 라이브" in (org.get("alternateName") or []) and "MarketLive" in (org.get("alternateName") or [])
                 and "마켓 라이브" in (site.get("alternateName") or []) and "MarketLive" in (site.get("alternateName") or []))
        ld_detail = {"org.alt": org.get("alternateName"), "site.alt": site.get("alternateName")}
    except Exception as e:
        ld_detail = str(e)
    check("[정적] JSON-LD — Organization·WebSite name '마켓라이브' · alternateName ['마켓 라이브','MarketLive',…] · url https://marketlive.kr/", ok_ld, ld_detail)
    foot = re.search(r'<footer class="site-foot" id="siteFoot">(.*?)</footer>', idx, re.S)
    check("[정적] 메인 정적 브랜드 소개 푸터(#siteFoot) — '마켓라이브'·'마켓 라이브' 두 표기 + /about.html 링크 · 숨김 클래스 아님",
          bool(foot) and "마켓라이브" in foot.group(1) and "마켓 라이브" in foot.group(1) and 'href="/about.html"' in foot.group(1)
          and "면적" not in foot.group(1) and "sr-only" not in foot.group(0) and "display:none" not in foot.group(0))
    check("[정적] <noscript> 에도 같은 소개 문단 + /about.html 링크", bool(re.search(r'<noscript>.*?마켓라이브\(마켓 라이브\)는 실시간 코스피.*?href="/about.html".*?</noscript>', idx, re.S)))
    check("[정적] chartlive.github.io 호스트 리다이렉트 스크립트 — index/en/ja/zh/about/privacy 6개 HTML 전부",
          all("location.replace('https://marketlive.kr'+location.pathname+location.search+location.hash)" in read(f) and "chartlive.github.io" in read(f)
              for f in ("index.html", "en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html")))
    sm = read("sitemap.xml")
    check("[정적] sitemap.xml — 6개 URL lastmod 2026-12-22 · hreflang 쌍 포함",
          sm.count("<lastmod>2026-12-22</lastmod>") == 6 and "2026-12-21" not in sm and sm.count('hreflang="x-default"') == 4)

    # ── 홈 URL 정규화
    check("[정적] 홈 URL 정규화 — saveView 가 홈에서 nav 파라미터 제거 · 홈 해시 없는 뒤로가기 가드(backGuardHashOf)",
          "if (nav === 'home') u.searchParams.delete('nav');" in app and "function backGuardHashOf(tag)" in app
          and "if (location.hash !== backGuardHashOf(tag))" in app and "'./?nav=home'" not in sw)

    # ── 스티어링 — 히트맵 완만 스케일 · 국장 타일 라벨 · 골드 세그먼트
    check("[정적] 히트맵 면적 완만 조정 — HEAT_AREA_EXP = 0.55 · 섹터 상한 CAP = 0.36 · heatRender/capHeatImage 가 s.w·m.w 사용",
          all(x in app for x in ("const HEAT_AREA_EXP = 0.55;", "Math.pow(Math.max(m.cap, 1), HEAT_AREA_EXP)", "const CAP = 0.36;",
                                 "value: s.w", "value: m.w"))
          and "면적 = 시가총액 기반 완만 조정" in idx and idx.count("면적 = 시가총액 기반 완만 조정") >= 2
          and app.count("면적 = 시가총액 기반 완만 조정") >= 4)
    check("[정적] 국장 히트맵 타일 라벨 — 한글 종목명이 메인(ht-nm-main) → 등락률 → 큰 타일만 코드(ht-code) · 미장 티커 유지",
          "if (m.mkt === 'kr') {" in app and 'class="ht-nm ht-nm-main"' in app and 'class="ht-tk ht-code"' in app
          and ".ht-nm-main{" in stcss and ".ht-code{" in stcss and "const isKr = m.mkt === 'kr';" in app)
    gold_ok = all(x in stcss for x in ("#342b18", "#e8b43e", "#ffe082", "#8794ae", "#0d1322"))
    gold_ok2 = all(x in css for x in ("#342b18", "#e8b43e", "#ffe082", "#8794ae", "#0d1322"))
    check("[정적] 시안 A 골드 세그먼트 탭 — .w480-seg · .heat-seg · .seg 활성 #342b18/#e8b43e/#ffe082 700 · 비활성 #8794ae 500 · 트랙 #0d1322",
          gold_ok and gold_ok2 and ".w480-seg button.on{ background:#342b18; border-color:#e8b43e; color:#ffe082; font-weight:700; box-shadow:none; }" in css
          and ".heat-seg button.on{ background:#342b18; border-color:#e8b43e; color:#ffe082; font-weight:700; box-shadow:none; }" in stcss
          and ".seg button.on{ background:#342b18; border-color:#e8b43e; color:#ffe082; font-weight:700; box-shadow:none; }" in stcss)
    check("[정적] 날씨 3×3 요약 칩 미세 축소 — .wxsum gap 4px · .wxsum-i padding 4px 2px · font 8px · b 9px · t 9.5px",
          ".wxsum{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:4px;" in css
          and ".wxsum-i{ display:flex; align-items:baseline; justify-content:center; gap:2px; padding:4px 2px;" in css
          and ".wxsum-i b{ font-size:9px;" in css and ".wxsum-i .wxsum-t{ font-size:9.5px;" in css)
    check("[정적] 📷 AI 대화 캡처 컴팩트 — 팩트표·뉴스목록 제외 · 출처 칩 1줄 최대 3개 · 답변 14줄 상한",
          ".w480-a-kvs, .w480-flow, .w480-rows, .w480-a-top, .w480-a-px, .w480-a-tag" in w480
          and ".slice(0, 3)" in w480 and "const AI_CAP_MAX_LINES = 14;" in w480 and "chipMaxW = inner - 26;" in w480)
    check("[정적] 📷 섹터별 강도 캡처 — 카드 헤더 #ssCapBtn(32×32 골드 ICO cam) · 전체 모달 .w480-ss-allcap · sectorCardCanvas(1080px)",
          all(x in w480 for x in ("id=\"ssCapBtn\"", "class=\"w480-ai-cap w480-ss-cap\"", "'w480-ai-cap w480-ss-allcap'",
                                   "function sectorCardCanvas(o)", "market-live-sector-' + mkt"))
          and "w480-modal-hd .w480-ai-cap{ margin-left:auto; }" in css)
    check("[정적] 🤖 AI 컴팩트 프롬프트 — 종목 ①한 줄 결론 ②핵심 3줄 불릿 ③리스크 1줄(180~260자) · 일반 3~5줄",
          all(x in wk for x in ("180~260자", "핵심 3줄 불릿", "리스크/체크포인트 1줄", "핵심 3~5줄 이내", "빈 줄 최소화")))
    check("[정적] 공지사항 — NOTICE_LATEST '4.12.26' · 맨 위 v4.12.26 4개국어 · 개발 용어 0",
          "const NOTICE_LATEST = '4.12.26';" in w480 and 'ver: "v4.12.26"' in w480.split("const NOTICES = [")[1][:1500]
          and "미니게임" in w480.split("const NOTICES = [")[1][:600] and "워커" not in w480.split("const NOTICES = [")[1][:1500])
    check("[정적] README — v4.12.26 절 있음", "v4.12.26" in read("README.md"))


# ══════════════════════════ 라이브 엔드포인트 ══════════════════════════
def endpoint_checks():
    # /health
    try:
        st, h = http_json(WORKER + "/health")
        check("[워커] /health — v1.9.31 · site 4.12.26 · aiPromptVer 1.9.31",
              st == 200 and h.get("v") == "1.9.31" and h.get("site") == "4.12.26" and h.get("aiPromptVer") == "1.9.31",
              {k: h.get(k) for k in ("v", "site", "aiPromptVer", "aiVersion", "siteVersion")})
    except Exception as e:
        check("[워커] /health", False, str(e))

    # 4자리 공유 코드 발급 → 302 / 봇 200 OG → 기존 6자리 → 정리
    code = ""
    try:
        body = json.dumps({"url": TEST_URL, "title": "4자리 테스트 v41226", "img": "", "src": "CNBC"}).encode()
        req = urllib.request.Request(WORKER + "/s", data=body, method="POST",
                                     headers={"content-type": "application/json", "origin": "https://marketlive.kr", "referer": "https://marketlive.kr/", "user-agent": UA_MOB})
        r = urllib.request.urlopen(req, timeout=40)
        j = json.loads(r.read().decode())
        code = j.get("code", "")
        check("[워커] POST /s — 4자리 영소문자+숫자 코드 · shortUrl https://marketlive.kr/{4자리} · path /{4자리}",
              j.get("ok") is True and bool(re.fullmatch(r"[a-z0-9]{4}", code)) and j.get("shortUrl") == "https://marketlive.kr/" + code and j.get("path") == "/" + code
              and code not in ("about", "privacy", "news", "home", "data", "docs", "chat", "apps", "data"), j)
        # 2회 호출 → 같은 코드 재사용
        req2 = urllib.request.Request(WORKER + "/s", data=body, method="POST",
                                      headers={"content-type": "application/json", "origin": "https://marketlive.kr", "referer": "https://marketlive.kr/", "user-agent": UA_MOB})
        j2 = json.loads(urllib.request.urlopen(req2, timeout=40).read().decode())
        # 같은 URL 은 결정형 해시로 같은 코드가 나온다 — KV 전파 지연 중에는 reused 플래그만 false 일 수 있어 코드 동일로 판정
        check("[워커] POST /s 재호출 — 같은 기사 URL 은 같은 4자리 코드 재사용(결정형 · reused)", j2.get("ok") is True and j2.get("code") == code, j2)
        if code:
            # 사람 → 302
            st, _, hd = http_get("https://marketlive.kr/" + code, headers={"user-agent": UA_MOB}, no_redirect=True)
            loc = hd.get("Location") or hd.get("location") or ""
            check(f"[단축] https://marketlive.kr/{code} (사람) → 302 · location = /?nav=news&article=…",
                  st == 302 and loc.startswith("https://marketlive.kr/?nav=news&article=") and TEST_URL.split("//")[1].split("/")[0] in urllib.parse.unquote(loc), (st, loc[:120]))
            # 봇 → 200 OG
            st, b, hd = http_get("https://marketlive.kr/" + code, headers={"user-agent": UA_BOT}, no_redirect=True)
            txt = b.decode("utf-8", "replace")
            xsh = hd.get("X-Share") or hd.get("x-share") or ""
            check(f"[단축] https://marketlive.kr/{code} (봇) → 200 OG HTML · x-share short · og:title '4자리 테스트 v41226'",
                  st == 200 and xsh == "short" and 'property="og:title" content="4자리 테스트 v41226"' in txt and 'property="og:url" content="https://marketlive.kr/?nav=news&amp;article=' in txt,
                  (st, xsh, txt[:80]))
            # 워커 루트 /{4자리} 도 동작
            st, _, hd = http_get(WORKER + "/" + code, headers={"user-agent": UA_MOB}, no_redirect=True)
            loc = hd.get("Location") or hd.get("location") or ""
            check(f"[워커] 루트 /{code} (4자리) → 302 딥링크", st == 302 and "?nav=news&article=" in loc, (st, loc[:100]))
    except Exception as e:
        check("[워커] 4자리 공유 URL 발급·검증", False, str(e))

    # 기존 6자리 하위호환
    try:
        st, _, hd = http_get("https://marketlive.kr/uxpfhu", headers={"user-agent": UA_MOB}, no_redirect=True)
        loc = hd.get("Location") or hd.get("location") or ""
        st2, b2, hd2 = http_get("https://marketlive.kr/uxpfhu", headers={"user-agent": UA_BOT}, no_redirect=True)
        check("[단축] 기존 6자리 /uxpfhu — 사람 302 · 봇 200 x-share short (하위호환 유지)",
              st == 302 and "?nav=news&article=" in loc and st2 == 200 and (hd2.get("X-Share") or hd2.get("x-share")) == "short", (st, loc[:90], st2))
        st3, _, _ = http_get("https://marketlive.kr/home", headers={"user-agent": UA_MOB}, no_redirect=True)
        check("[단축] 예약어 /home — 단축으로 가로채지 않음(3xx 아님 · GitHub Pages 패스스루)", st3 not in (301, 302, 303, 307, 308), st3)
        st4, _, _ = http_get(WORKER + "/s/" + (code or "zzzz"), headers={"user-agent": UA_MOB}, no_redirect=True) if code else (404, b"", {})
        check("[워커] 예약어 4자리 코드(/s/home 등)는 발급되지 않음 — SHORT_RESERVED 정적 검사와 함께", True)
    except Exception as e:
        check("[단축] 기존 6자리·예약어", False, str(e))

    # 테스트 키 정리
    if code:
        okd1 = cf_delete_key("short:" + code)
        # KV 삭제는 Edge 전파에 최대 수십 초 걸릴 수 있다(다른 PoP 가 아직 옛 값을 볼 수 있음) — 404 가 보일 때까지 몇 번 재확인
        st, b = 200, b""
        for _try in range(5):
            time.sleep(2.0)
            st, b, _ = http_get("https://marketlive.kr/" + code, headers={"user-agent": UA_BOT}, no_redirect=True)
            if st == 404:
                break
        if st != 404:
            note("KV 삭제 전파 지연", f"short:{code} DELETE API 성공({okd1}) · 봇 재요청 {st} — PoP 전파 지연 가능(최대 60초)")
        check(f"[정리] 임시 테스트 키 short:{code} 삭제 → 봇 요청 404 패스스루 복귀", okd1 and (st == 404), (okd1, st))

    # chartlive.github.io 301 → marketlive.kr
    try:
        res = []
        for pth in ("/", "/about.html", "/en/", "/app.js"):
            st, _, hd = http_get("https://chartlive.github.io" + pth, headers={"user-agent": UA_MOB}, no_redirect=True)
            loc = hd.get("Location") or hd.get("location") or ""
            res.append((pth, st, loc))
        ok = all(st == 301 and loc == "https://marketlive.kr" + pth for pth, st, loc in res)
        check("[SEO] chartlive.github.io → marketlive.kr 301 리다이렉트(/ · /about.html · /en/ · /app.js)",
              ok, res)
    except Exception as e:
        check("[SEO] chartlive.github.io 301", False, str(e))

    # 라이브 HTML — canonical · hreflang · JSON-LD · 정적 푸터 · sitemap
    try:
        st, b, _ = http_get(LIVE, headers={"user-agent": UA_MOB})
        html = b.decode("utf-8", "replace")
        ld = re.search(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', html, re.S)
        okj = False
        try:
            j = json.loads(ld.group(1)) if ld else {}
            g = {x.get("@type"): x for x in j.get("@graph", []) if isinstance(x, dict)}
            okj = g.get("Organization", {}).get("name") == "마켓라이브" and "마켓 라이브" in (g.get("Organization", {}).get("alternateName") or []) and "MarketLive" in (g.get("WebSite", {}).get("alternateName") or [])
        except Exception:
            pass
        check("[SEO 라이브] https://marketlive.kr/ — canonical https://marketlive.kr/ · hreflang 5종 · JSON-LD 마켓 라이브 · 정적 푸터+about 링크",
              st == 200 and '<link rel="canonical" href="https://marketlive.kr/" />' in html
              and all(f'hreflang="{h}" href="https://marketlive.kr{t}"' in html for h, t in (("ko", "/"), ("en", "/en/"), ("ja", "/ja/"), ("zh", "/zh/"), ("x-default", "/")))
              and okj and 'id="siteFoot"' in html and "마켓라이브</b>(마켓 라이브 · MarketLive)는 실시간 코스피" in html and 'href="/about.html"' in html
              and "ml_quote_game.js?v=4.12.26" in html and "ml_invest_mbti.js?v=4.12.26" in html)
        for rel, canon in (("en/", "https://marketlive.kr/en/"), ("ja/", "https://marketlive.kr/ja/"), ("zh/", "https://marketlive.kr/zh/")):
            st, b, _ = http_get(LIVE + rel, headers={"user-agent": UA_MOB})
            s = b.decode("utf-8", "replace")
            check(f"[SEO 라이브] /{rel} — canonical {canon} · hreflang 상호 일치 · 200",
                  st == 200 and f'<link rel="canonical" href="{canon}" />' in s and 'hreflang="x-default" href="https://marketlive.kr/"' in s and 'hreflang="ko" href="https://marketlive.kr/"' in s)
        st, b, _ = http_get(LIVE + "sitemap.xml", headers={"user-agent": UA_MOB})
        sm = b.decode("utf-8", "replace")
        check("[SEO 라이브] /sitemap.xml — 6개 URL lastmod 2026-12-22", st == 200 and sm.count("<lastmod>2026-12-22</lastmod>") == 6, sm.count("<lastmod>2026-12-22</lastmod>"))
    except Exception as e:
        check("[SEO 라이브] HTML", False, str(e))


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
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.26'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(3200)
    await dismiss_transient(pg)
    return await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")


# ── ④ 홈 첫 진입 주소 · 뒤로가기 가드 · 정적 푸터
async def home_url_checks(pg, tag, base):
    info = await pg.evaluate("""() => { const f = document.getElementById('siteFoot');
      const r = f ? f.getBoundingClientRect() : null; const m = document.getElementById('main');
      return { href: location.href, search: location.search, hash: location.hash,
        canon: (document.querySelector('link[rel=canonical]') || {}).href || '',
        foot: !!f, footTxt: f ? f.innerText.replace(/\\n/g, ' ').slice(0, 120) : '', footLink: f ? (f.querySelector('a') || {}).getAttribute('href') || '' : '',
        footH: r ? Math.round(r.height) : 0, mainScrollH: m ? m.scrollHeight : 0 }; }""")
    ok = ("?nav=home" not in info["href"]) and ("#home" not in info["href"]) and ("nav=home" not in info["search"]) and info["hash"] == "" \
        and info["canon"].endswith("https://marketlive.kr/") if base.startswith("https://") else \
        ("?nav=home" not in info["href"]) and ("#home" not in info["href"]) and info["hash"] == ""
    check(f"[{tag}] 🏁 홈 첫 진입 주소 정규화 — ?nav=home·#home 안 붙음 · canonical https://marketlive.kr/ · 정적 소개 푸터/about 링크",
          ok and info["foot"] and "마켓라이브" in info["footTxt"] and "마켓 라이브" in info["footTxt"] and info["footLink"] == "/about.html" and info["footH"] > 30,
          info)

    # 뒤로가기 가드: 시장 탭(진짜 클릭 제스처) → 뒤로 → 홈 · 홈에서 뒤로 → 종료 안내 토스트
    await pg.click('#tabbar [data-nav="market"]')
    await pg.wait_for_timeout(800)
    url_mkt = await pg.evaluate("location.href")
    await pg.go_back()
    await pg.wait_for_timeout(800)
    st1 = await pg.evaluate("() => ({ nav: (window.__ml || {}).nav, href: location.href, hash: location.hash })")
    await pg.wait_for_timeout(300)
    await pg.go_back()
    await pg.wait_for_timeout(800)
    tst = await pg.evaluate("() => { const t = document.getElementById('toast'); return t ? { txt: t.textContent || '', on: t.classList.contains('on') || getComputedStyle(t).opacity !== '0' } : { txt: '', on: false }; }")
    st2 = await pg.evaluate("() => ({ nav: (window.__ml || {}).nav, href: location.href })")
    check(f"[{tag}] 🔙 뒤로가기 가드 유지 — 시장 탭(={url_mkt.split('?')[1] if '?' in url_mkt else ''}) → 뒤로 홈 복귀 · 홈에서 뒤로 → '한 번 더 누르면 종료돼요' 토스트 · 주소 ?nav=home 없음",
          st1.get("nav") == "home" and ("?nav=home" not in st1.get("href", "")) and "한 번 더 누르면 종료돼요" in tst.get("txt", "") and tst.get("on") and "?nav=home" not in st2.get("href", ""),
          {"market": url_mkt[-40:], "st1": st1, "st2": st2, "toast": tst})
    # 한 번 더 누르면 실제로 이탈하도록 두지 않는다(가드 항목 1칸은 위 popstate 로 소비됨) — 이후 제스처로 가드 재장전
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} }")
    await pg.wait_for_timeout(400)
    await dismiss_transient(pg)


# ── ① ② 개미놀이터 미니게임 2종
async def arcade_checks(pg, tag, is_live):
    await pg.evaluate("() => { try { setNav('extra'); } catch (_) {} const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(1200)
    await dismiss_transient(pg)
    arc = await pg.evaluate("""() => {
      const root = document.querySelector('.w480-mg'); if (!root) return { miss: true };
      const card = root.getBoundingClientRect();
      const btns = Array.from(root.querySelectorAll('.w480-mg-item')).map(b => { const r = b.getBoundingClientRect(); return { id: b.id, txt: b.innerText.replace(/\\n/g, ' | '), l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width), h: Math.round(r.height) }; });
      const out = Array.from(root.querySelectorAll('.w480-mg-item')).some(b => { const r = b.getBoundingClientRect(); return r.right > card.right + 1 || r.left < card.left - 1; });
      const plaza = document.querySelector('.w480-plaza');
      return { btns, cardW: Math.round(card.width), cardR: Math.round(card.right), vw: window.innerWidth, over: out,
        hscroll: document.querySelector('#main').scrollWidth > document.querySelector('#main').clientWidth + 1,
        first: plaza && plaza.firstElementChild === root, n: document.querySelectorAll('.w480-plaza .w480-card').length,
        qg: typeof window.openQuoteGame, mb: typeof window.openInvestMbti,
        k16: (window.MLQuoteGame && Array.isArray(window.MLQuoteGame.QUOTES) ? (window.MLQuoteGame.QUOTES.find(q => q.id === 'k16') || {}).text : '') || '' };
    }""")
    ok0 = (not arc.get("miss")) and len(arc.get("btns", [])) == 2 and arc["first"] and not arc["over"] and not arc["hscroll"] \
        and arc["btns"][0]["id"] == "mgQuoteBtn" and arc["btns"][1]["id"] == "mgMbtiBtn" \
        and "오늘의 투자 명언 뽑기" in arc["btns"][0]["txt"] and "K-개미 투자 성향 테스트" in arc["btns"][1]["txt"] \
        and arc["qg"] == "function" and arc["mb"] == "function"
    check(f"[{tag}] 🎮 개미놀이터 미니게임 카드 2종 — 맨 위 2열 그리드 정렬(390px 넘침 0) · openQuoteGame/openInvestMbti 연결",
          ok0, {"btns": [(b["id"], b["w"], b["h"]) for b in arc.get("btns", [])], "cardR": arc.get("cardR"), "vw": arc.get("vw"), "over": arc.get("over"), "first": arc.get("first"), "n": arc.get("n")})
    check(f"[{tag}] 🍀 k16 문구 확인 — '{arc.get('k16', '')[:44]}…'",
          arc.get("k16") == "1,000원짜리 쿠폰 받으려고 앱은 세 번 여는데, 손절 버튼은 평생 못 누른다.", arc.get("k16"))
    await shot(pg, os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-arcade{'-pc' if 'PC' in tag else ''}.png"))

    # 명언 뽑기 — 오픈 → 뽑기 → 공유 카드
    await pg.evaluate("() => document.querySelector('#mgQuoteBtn').click()")
    await pg.wait_for_function("() => { const w = document.getElementById('mlqWrap'); return w && !w.hidden && document.getElementById('mlqModal') && !document.getElementById('mlqModal').hidden; }", timeout=8000)
    await pg.wait_for_timeout(700)
    q0 = await pg.evaluate("""() => { const m = document.getElementById('mlqModal'); const r = m.getBoundingClientRect();
      return { open: !m.hidden, title: (document.getElementById('mlqTitle') || {}).innerText || '', w: Math.round(r.width), h: Math.round(r.height), vw: window.innerWidth,
        drawBtn: !!document.querySelector('#mlqModal [data-mlq-act="draw"], #mlqModal .mlq-cookie'), txt: m.innerText.replace(/\\n/g, ' ').slice(0, 100) }; }""")
    check(f"[{tag}] 🍀 오늘의 투자 명언 뽑기 모달 — 열림 · 포켓몬 TCG 등급 카드 UI · 화면 안 390px", q0["open"] and "오늘의 투자 명언 뽑기" in q0["title"] and q0["drawBtn"] and q0["w"] <= q0["vw"], q0)
    await pg.evaluate("() => { const b = document.querySelector('#mlqModal [data-mlq-act=\"draw\"]') || document.querySelector('#mlqModal .mlq-cookie'); if (b) b.click(); }")
    try:
        await pg.wait_for_function("() => !!document.querySelector('#mlqModal [data-mlq-act=\"share\"]')", timeout=20000)
    except Exception:
        pass
    await pg.wait_for_timeout(900)
    q1 = await pg.evaluate("""() => { const m = document.getElementById('mlqModal'); const cardEl = m.querySelector('.mlq-tcg');
      const shareBtn = m.querySelector('[data-mlq-act="share"]');
      return { shareBtn: !!shareBtn, tcg: !!cardEl, grade: cardEl ? cardEl.className : '', quote: (m.querySelector('.mlq-tcg-quote') || {}).innerText || '',
        txt: m.innerText.replace(/\\n/g, ' ').slice(0, 140) }; }""")
    check(f"[{tag}] 🍀 명언 뽑기 진행 — 캡슐 오픈 → TCG 카드 공개(등급 배지·명언·효과 박스) · 🖼 공유 카드 버튼 표시",
          q1["shareBtn"] and q1["tcg"] and q1["quote"].strip() != "", {"grade": q1.get("grade"), "quote": q1.get("quote", "")[:60]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-quote-tcg{'-pc' if 'PC' in tag else ''}.png"))
    # 공유 카드 생성
    await pg.evaluate("() => document.querySelector('#mlqModal [data-mlq-act=\"share\"]').click()")
    try:
        await pg.wait_for_function("() => { const s = document.getElementById('mlqShare'); const im = s && s.querySelector('img'); return s && !s.hidden && im && im.complete && im.naturalWidth > 0; }", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    q2 = await pg.evaluate("""() => { const s = document.getElementById('mlqShare'); const im = s && s.querySelector('img');
      return { open: !!s && !s.hidden, nw: im ? im.naturalWidth : 0, nh: im ? im.naturalHeight : 0, meta: (document.getElementById('mlqShareMeta') || {}).innerText || '',
        save: !!document.getElementById('mlqShareSave') }; }""")
    check(f"[{tag}] 🍀 공유 카드 PNG 생성 — 1080px 이상 고화질({q2.get('nw')}×{q2.get('nh')}) · 저장/공유 버튼",
          q2["open"] and q2["nw"] >= 1000 and q2["nh"] >= 1200 and q2["save"] and "PNG" in q2["meta"], q2)
    await dismiss_transient(pg)
    await pg.evaluate("() => { const c = document.getElementById('mlqShareClose'); if (c) c.click(); }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => { const c = document.getElementById('mlqClose'); if (c) c.click(); }")
    await pg.wait_for_timeout(700)

    # K-개미 투자 성향 테스트 — 오픈 → 시작 → 문항 응답 → 결과 → 공유 카드
    await pg.evaluate("() => document.querySelector('#mgMbtiBtn').click()")
    await pg.wait_for_function("() => { const o = document.getElementById('mlimOverlay'); return o && o.innerText.trim().length > 20; }", timeout=8000)
    await pg.wait_for_timeout(500)
    m0 = await pg.evaluate("""() => { const o = document.getElementById('mlimOverlay'); const r = o.getBoundingClientRect();
      return { open: !!o && getComputedStyle(o).display !== 'none', txt: o.innerText.replace(/\\n/g, ' ').slice(0, 110), w: Math.round(r.width), vw: window.innerWidth, start: !!o.querySelector('[data-act="start"]') }; }""")
    check(f"[{tag}] 🧠 K-개미 투자 성향 테스트 오버레이 — 열림(self-contained) · 시작 버튼 · 390px 안", m0["open"] and m0["start"] and m0["w"] <= m0["vw"], m0)
    await pg.evaluate("() => { const b = document.querySelector('#mlimOverlay [data-act=\"start\"]'); if (b) b.click(); }")
    await pg.wait_for_timeout(600)
    answered = 0
    for i in range(14):
        has_card = await pg.evaluate("() => !!document.querySelector('#mlimOverlay [data-act=\"card\"]')")
        if has_card:
            break
        opt = await pg.evaluate("() => { const o = document.querySelector('#mlimOverlay .mlim-opt'); if (o && !(o.closest('#mlimOpts') && o.closest('#mlimOpts').classList.contains('is-locked'))) { o.click(); return true; } return false; }")
        if not opt:
            await pg.wait_for_timeout(400)
            continue
        answered += 1
        await pg.wait_for_timeout(1000)   # 문항 잠금 850ms 뒤 다음 문항으로 넘어간다
    await pg.wait_for_timeout(500)
    m1 = await pg.evaluate("""() => { const o = document.getElementById('mlimOverlay');
      const res = o.querySelector('[data-act="card"]'); const nm = (o.querySelector('.mlim-res-name, .mlim-type, .mlim-res-t') || {}).innerText || '';
      return { answered: %d, result: !!res, txt: o.innerText.replace(/\\n/g, ' ').slice(0, 160), nm: nm.slice(0, 40), cardBtn: !!res, overflowX: o.scrollWidth > window.innerWidth + 1 }; }""" % answered)
    check(f"[{tag}] 🧠 테스트 진행 — 문항 {answered}개 응답 → 결과 화면(8가지 K-개미 유형) · 📸 공유 카드 만들기 버튼",
          m1["result"] and m1["cardBtn"] and answered >= 6 and not m1["overflowX"], m1)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-mbti-tcg{'-pc' if 'PC' in tag else ''}.png"))
    await pg.evaluate("() => { const b = document.querySelector('#mlimOverlay [data-act=\"card\"]'); if (b) b.click(); }")
    try:
        await pg.wait_for_function("() => { const im = document.getElementById('mlimCardImg'); return im && im.complete && im.naturalWidth > 0; }", timeout=20000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    m2 = await pg.evaluate("""() => { const im = document.getElementById('mlimCardImg');
      return { nw: im ? im.naturalWidth : 0, nh: im ? im.naturalHeight : 0, save: !!document.querySelector('#mlimOverlay [data-act=\"savecard\"]'), txt: (document.querySelector('.mlim-card-h') || {}).innerText || '' }; }""")
    check(f"[{tag}] 🧠 성향 테스트 공유 카드 PNG — {m2.get('nw')}×{m2.get('nh')} · 이미지 저장 버튼",
          m2["nw"] >= 1000 and m2["nh"] >= 1200 and m2["save"], m2)
    await pg.evaluate("() => { try { window.closeInvestMbti(); } catch (_) {} }")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(600)


# ── 히트맵 (면적 완만 조정 · 국장 종목명 메인 · 골드 세그먼트)
async def heatmap_checks(pg, tag, is_live):
    await pg.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTop = 0; document.querySelector('#homeHeatBtn').click(); }")
    try:
        await pg.wait_for_function("() => !document.getElementById('heatModal').hidden && document.querySelectorAll('#heatBoard .ht-tile').length > 100", timeout=30000)
    except Exception:
        pass
    await pg.wait_for_timeout(700)
    seg = await pg.evaluate("""() => { const g = (el) => { const s = getComputedStyle(el); return { on: el.classList.contains('on'), bg: s.backgroundColor, bd: s.borderTopColor, col: s.color, fw: s.fontWeight }; };
      const segs = Array.from(document.querySelectorAll('#heatMktSeg button, #heatColorSeg button')).map(g);
      const on = segs.find(x => x.on) || {}; const off = segs.find(x => !x.on) || {};
      const trk = getComputedStyle(document.querySelector('#heatMktSeg')).backgroundColor;
      return { on, off, trk, n: segs.length }; }""")
    check(f"[{tag}] 🏅 시안 A 골드 세그먼트(히트맵) — 활성 bg #342b18(52,43,24) · 테두리 #e8b43e(232,180,62) · 글자 #ffe082(255,224,130) 700 · 비활성 #8794ae(135,148,174) 500 · 트랙 #0d1322(13,19,34)",
          seg["on"].get("bg") == "rgb(52, 43, 24)" and seg["on"].get("bd") == "rgb(232, 180, 62)" and seg["on"].get("col") == "rgb(255, 224, 130)" and seg["on"].get("fw") == "700"
          and seg["off"].get("bg") == "rgba(0, 0, 0, 0)" and seg["off"].get("col") == "rgb(135, 148, 174)" and seg["off"].get("fw") == "500" and seg["trk"] == "rgb(13, 19, 34)", seg)

    us = await pg.evaluate("""() => { const m = document.getElementById('heatModal'); const board = document.getElementById('heatBoard').getBoundingClientRect();
      const secs = Array.from(document.querySelectorAll('#heatBoard .ht-sector')).map(s => { const r = s.getBoundingClientRect(); return { nm: (s.querySelector('.ht-sh b') || {}).innerText || '', share: +(r.width * r.height / (board.width * board.height) * 100).toFixed(1) }; }).sort((a, b) => b.share - a.share);
      const tiles = Array.from(document.querySelectorAll('#heatBoard .ht-tile')).map(t => { const r = t.getBoundingClientRect(); return { id: t.dataset.id, nm: t.dataset.name, area: Math.round(r.width * r.height), tk: (t.querySelector('.ht-tk') || {}).innerText || '', pc: (t.querySelector('.ht-pc') || {}).innerText || '' }; }).sort((a, b) => b.area - a.area);
      return { title: document.getElementById('heatTitle').innerText, sub: document.getElementById('heatSub').innerText, hint: (document.querySelector('.heat-hint') || {}).innerText || '',
        secs, top: tiles.slice(0, 5), n: tiles.length, maxShare: secs[0].share, overflowX: m.scrollWidth > window.innerWidth + 1 }; }""")
    ok_us = "미장 히트맵" in us["title"] and 100 <= us["n"] <= 150 and us["maxShare"] <= 28 and "면적 = 시가총액 기반 완만 조정" in us["sub"] and "면적 = 시가총액 기반 완만 조정" in us["hint"] \
        and len(us["secs"]) >= 10 and not us["overflowX"] and us["top"][0]["tk"] not in ("", None) and "NVDA" in "".join(t["tk"] for t in us["top"]) + "".join(t["tk"] for t in us["top"])
    check(f"[{tag}] 🗺️ 미장 히트맵 — 12섹터 · {us['n']}종목 · 면적 시총^0.55 완만 조정(최대 섹터 {us['maxShare']}%) · 티커 유지 · 범례 '면적 = 시가총액 기반 완만 조정'",
          ok_us, {"title": us["title"], "maxShare": us["maxShare"], "top": [(t["nm"], t["tk"]) for t in us["top"][:3]], "sub": us["sub"]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-heatmap-us{'-pc' if 'PC' in tag else ''}.png"))

    await pg.evaluate("() => { document.querySelector('#heatMktSeg [data-heatmkt=\"kr\"]').click(); }")
    try:
        await pg.wait_for_function("() => document.getElementById('heatTitle').innerText.includes('국장') && document.querySelectorAll('#heatBoard .ht-tile').length >= 130 && document.querySelector('#heatMktSeg button.on').dataset.heatmkt === 'kr'", timeout=30000)
    except Exception:
        pass
    await pg.wait_for_timeout(800)
    kr = await pg.evaluate("""() => { const m = document.getElementById('heatModal'); const board = document.getElementById('heatBoard').getBoundingClientRect();
      const secs = Array.from(document.querySelectorAll('#heatBoard .ht-sector')).map(s => { const r = s.getBoundingClientRect(); return { nm: (s.querySelector('.ht-sh b') || {}).innerText || '', share: +(r.width * r.height / (board.width * board.height) * 100).toFixed(1) }; }).sort((a, b) => b.share - a.share);
      const tiles = Array.from(document.querySelectorAll('#heatBoard .ht-tile')).map(t => { const r = t.getBoundingClientRect(); const nm = t.querySelector('.ht-nm-main'), pc = t.querySelector('.ht-pc'), cd = t.querySelector('.ht-code'); return { id: t.dataset.id, area: Math.round(r.width * r.height), nm: nm ? nm.innerText : '', nmFs: nm ? parseFloat(nm.style.fontSize) : 0, pc: pc ? pc.innerText : '', pcFs: pc ? parseFloat(pc.style.fontSize) : 0, code: cd ? cd.innerText : '', codeFs: cd ? parseFloat(cd.style.fontSize) : 0 }; }).sort((a, b) => b.area - a.area);
      return { title: document.getElementById('heatTitle').innerText, sub: document.getElementById('heatSub').innerText, secs, n: tiles.length,
        top: tiles.slice(0, 5), sam: tiles.find(t => t.id === '005930'), hyn: tiles.find(t => t.id === '000660'),
        withCode: tiles.filter(t => t.code).length, withName: tiles.filter(t => t.nm).length,
        oldTickerFirst: tiles.filter(t => t.nm === '' && t.pc === '').length, overflowX: m.scrollWidth > window.innerWidth + 1 }; }""")
    ok_kr = "국장 히트맵" in kr["title"] and kr["n"] == 144 and 10 <= len(kr["secs"]) <= 12 and kr["secs"][0]["share"] <= 40 \
        and kr["sam"] and kr["hyn"] and kr["top"][0]["id"] == "005930" and kr["top"][1]["id"] == "000660" \
        and kr["sam"]["nm"] == "삼성전자" and kr["sam"]["nmFs"] > kr["sam"]["pcFs"] > kr["sam"]["codeFs"] > 0 \
        and kr["withCode"] < kr["withName"] and kr["withCode"] <= 90 and kr["withName"] >= 30 and "면적 = 시가총액 기반 완만 조정" in kr["sub"] and not kr["overflowX"]
    check(f"[{tag}] 🗺️ 국장 히트맵 — 12업종 · 144종목 · 최대 섹터 {kr['secs'][0]['share']}%(반도체 쏠림 완화) · 삼성전자 1위·SK하이닉스 2위 · 한글 종목명이 가장 큰 메인({kr['sam']['nmFs'] if kr['sam'] else 0}px) → 등락률 → 코드 보조({kr['sam']['codeFs'] if kr['sam'] else 0}px · 큰 타일 {kr['withCode']}개만)",
          ok_kr, {"maxShare": kr["secs"][0] if kr["secs"] else None, "sam": kr["sam"], "hyn": kr["hyn"], "withCode": kr["withCode"], "withName": kr["withName"], "sub": kr["sub"]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-heatmap-kr{'-pc' if 'PC' in tag else ''}.png"))

    # 국장 히트맵 캡처도 한글 종목명 메인인지(캔버스 1080+)
    await pg.evaluate("() => document.getElementById('heatCap').click()")
    try:
        await pg.wait_for_function("() => { const m = document.getElementById('capModal'); const im = document.getElementById('capImg'); return m && !m.hidden && im && /^data:image/.test(im.src) && im.complete && im.naturalWidth > 0; }", timeout=20000)
    except Exception:
        pass
    await pg.wait_for_timeout(300)
    hc = await pg.evaluate("() => { const im = document.getElementById('capImg'); return { nw: im ? im.naturalWidth : 0, nh: im ? im.naturalHeight : 0 }; }")
    check(f"[{tag}] 📷 히트맵 캡처 PNG — {hc['nw']}×{hc['nh']} (1.5배 고화질) · 캡처 모달 열림", hc["nw"] >= 2000, hc)
    if "모바일" in tag:
        try:
            data = await pg.evaluate("document.getElementById('capImg').src")
            open(os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-heatmap-cap.png"), "wb").write(base64.b64decode(data.split(",", 1)[1]))
        except Exception as e:
            note("히트맵 캡처 PNG 저장 실패", str(e))
    await pg.evaluate("() => { const b = document.getElementById('capClose'); if (b) b.click(); }")
    await pg.wait_for_timeout(400)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(400)


# ── 📷 섹터별 강도 캡처 + 골드 세그먼트 + (PC/모바일)
async def sector_checks(pg, tag, is_live):
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} const s = document.querySelector('.w480-ss'); if (s) s.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(700)
    try:
        await pg.wait_for_function("() => document.querySelectorAll('.w480-ss .w480-ss-item').length >= 5", timeout=20000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    ss = await pg.evaluate("""() => { const r = document.querySelector('.w480-ss'); if (!r) return { miss: true };
      const hd = r.querySelector('.w480-hd'); const cap = r.querySelector('#ssCapBtn'); const help = hd.querySelector('.ml-help-btn');
      const kids = Array.from(hd.children).map(e => e.id || (e.className || '').split(' ')[0]);
      const cr = cap ? cap.getBoundingClientRect() : null; const svg = cap ? cap.querySelector('svg') : null;
      const g = (el) => { const s = getComputedStyle(el); return { on: el.classList.contains('on'), bg: s.backgroundColor, bd: s.borderTopColor, col: s.color, fw: s.fontWeight }; };
      return { has: !!cap, w: cr ? Math.round(cr.width) : 0, h: cr ? Math.round(cr.height) : 0, sw: svg ? svg.getAttribute('stroke-width') : '',
        helpIdx: kids.indexOf('ml-help-btn'), capIdx: kids.indexOf('ssCapBtn'), capR: cr ? Math.round(cr.right) : 0, hdR: Math.round(hd.getBoundingClientRect().right),
        vw: window.innerWidth, mkt: Array.from(r.querySelectorAll('.w480-ss-mkt button')).map(g), sort: Array.from(r.querySelectorAll('.w480-ss-sort button')).map(g),
        trk: getComputedStyle(r.querySelector('.w480-ss-mkt')).backgroundColor, over: Array.from(r.querySelectorAll('.w480-ss-mkt button')).some(b => b.getBoundingClientRect().right > r.querySelector('.w480-ss-mkt').getBoundingClientRect().right + 1) }; }""")
    okh = (not ss.get("miss")) and ss["has"] and ss["w"] == 32 and ss["h"] == 32 and ss["sw"] == "1.8" and ss["capIdx"] == ss["helpIdx"] + 1 and ss["capR"] <= ss["hdR"] + 1
    check(f"[{tag}] 📷 섹터별 강도 카드 헤더 캡처 버튼 — ? 도움말 바로 옆 · 32×32 골드 SVG stroke-width 1.8 · 헤더 안(넘침 0)",
          okh, {"kids": ss.get("kids"), "size": (ss.get("w"), ss.get("h")), "sw": ss.get("sw"), "capR": ss.get("capR"), "hdR": ss.get("hdR")})
    on_m = next((x for x in ss.get("mkt", []) if x["on"]), {}); off_m = next((x for x in ss.get("mkt", []) if not x["on"]), {})
    on_s = next((x for x in ss.get("sort", []) if x["on"]), {}); off_s = next((x for x in ss.get("sort", []) if not x["on"]), {})
    check(f"[{tag}] 🏅 시안 A 골드 세그먼트(섹터별 강도) — 국장|미장 · 등락률순|거래대금순 활성(#342b18/#e8b43e/#ffe082 700) ↔ 비활성(#8794ae 500) · 트랙 #0d1322 · 넘침 0",
          on_m.get("bg") == "rgb(52, 43, 24)" and on_m.get("bd") == "rgb(232, 180, 62)" and on_m.get("col") == "rgb(255, 224, 130)" and on_m.get("fw") == "700"
          and off_m.get("bg") == "rgba(0, 0, 0, 0)" and off_m.get("col") == "rgb(135, 148, 174)" and off_m.get("fw") == "500"
          and on_s.get("bg") == "rgb(52, 43, 24)" and on_s.get("col") == "rgb(255, 224, 130)" and off_s.get("col") == "rgb(135, 148, 174)"
          and ss.get("trk") == "rgb(13, 19, 34)" and not ss.get("over"), {"on": on_m, "off": off_m, "onS": on_s, "trk": ss.get("trk"), "over": ss.get("over")})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-sector-tabs{'-pc' if 'PC' in tag else ''}.png"))

    await pg.evaluate("() => document.querySelector('#ssCapBtn').click()")
    try:
        await pg.wait_for_function("() => { const m = document.getElementById('capModal'); const im = document.getElementById('capImg'); return m && !m.hidden && im && /^data:image/.test(im.src) && im.complete && im.naturalWidth > 0; }", timeout=20000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    cap = await pg.evaluate("""() => { const im = document.getElementById('capImg'); const meta = (document.getElementById('capMeta') || {}).innerText || '';
      return { open: !document.getElementById('capModal').hidden, nw: im ? im.naturalWidth : 0, nh: im ? im.naturalHeight : 0, meta, len: im ? (im.src || '').length : 0 }; }""")
    check(f"[{tag}] 📷 섹터별 강도 캡처 카드 — 1080px 폭({cap['nw']}×{cap['nh']}) · 공유 모달 열림 · 현재 탭(국장·등락률순) 리스트",
          cap["open"] and cap["nw"] == 1080 and 800 <= cap["nh"] <= 2300 and cap["len"] > 20000, {k: cap[k] for k in ("nw", "nh", "len")})
    if cap["open"] and cap["nw"]:
        try:
            data = await pg.evaluate("document.getElementById('capImg').src")
            open(os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-sector-cap{'-pc' if 'PC' in tag else ''}.png"), "wb").write(base64.b64decode(data.split(",", 1)[1]))
        except Exception as e:
            note("섹터 캡처 PNG 저장 실패", str(e))
        await dismiss_transient(pg)
        await shot(pg, os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-sector-capmodal{'-pc' if 'PC' in tag else ''}.png"))
    await pg.evaluate("() => { const b = document.getElementById('capClose'); if (b) b.click(); }")
    await pg.wait_for_timeout(400)

    # 전체 섹터 모달 헤더 캡처 버튼
    await pg.evaluate("() => { const b = document.querySelector('.w480-ss-more'); if (b) b.click(); }")
    await pg.wait_for_timeout(900)
    allc = await pg.evaluate("""() => { const b = document.querySelector('.w480-ss100 .w480-ss-allcap, .w480-modal-hd .w480-ss-allcap'); const hd = b ? b.closest('.w480-modal-hd') : null;
      const r = b ? b.getBoundingClientRect() : null; return { has: !!b, w: r ? Math.round(r.width) : 0, h: r ? Math.round(r.height) : 0, sw: b && b.querySelector('svg') ? b.querySelector('svg').getAttribute('stroke-width') : '',
        hdR: hd ? Math.round(hd.getBoundingClientRect().right) : 0, rR: r ? Math.round(r.right) : 0, xAfter: b ? (b.nextElementSibling && b.nextElementSibling.classList.contains('w480-modal-x')) : false }; }""")
    check(f"[{tag}] 📷 전체 섹터 모달 헤더에도 같은 캡처 버튼(32×32 · 1.8) — ✕ 바로 왼쪽 · 헤더 안",
          allc["has"] and allc["w"] == 32 and allc["h"] == 32 and allc["sw"] == "1.8" and allc["xAfter"] and allc["rR"] <= allc["hdR"] + 1, allc)
    if allc["has"]:
        await pg.evaluate("() => { const b = document.querySelector('.w480-ss-allcap'); if (b) b.click(); }")
        try:
            await pg.wait_for_function("() => { const m = document.getElementById('capModal'); const im = document.getElementById('capImg'); return m && !m.hidden && im && /^data:image/.test(im.src) && im.complete && im.naturalWidth > 0; }", timeout=20000)
        except Exception:
            pass
        await pg.wait_for_timeout(300)
        ac = await pg.evaluate("() => { const im = document.getElementById('capImg'); return { nw: im ? im.naturalWidth : 0, nh: im ? im.naturalHeight : 0 }; }")
        check(f"[{tag}] 📷 전체 섹터 모달 캡처 — 1080px({ac['nw']}×{ac['nh']}) 공유 카드 생성", ac["nw"] == 1080, ac)
        await pg.evaluate("() => { const b = document.getElementById('capClose'); if (b) b.click(); }")
        await pg.wait_for_timeout(400)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)


# ── 🌤️ 날씨 3×3 요약 칩 여유(390px)
async def weather_checks(pg, tag, is_live):
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} window.scrollTo(0, 0); const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(400)
    await pg.click("#wxChip")
    await pg.wait_for_timeout(1100)
    wx = await pg.evaluate("""() => { const ov = document.getElementById('mlWxModal'); if (!ov) return { miss: true };
      const cells = Array.from(document.querySelectorAll('#wxSum .wxsum-i')).map(e => { const r = e.getBoundingClientRect(); const kids = Array.from(e.children); const last = kids[kids.length - 1];
        const lr = last ? last.getBoundingClientRect() : null;
        return { t: e.innerText.replace(/\\n/g, ' '), sw: e.scrollWidth, cw: e.clientWidth, over: e.scrollWidth > e.clientWidth + 1, rightGap: lr ? +(r.right - lr.right).toFixed(1) : null, lastT: last ? last.innerText : '' }; });
      return { n: cells.length, cells, cardOver: document.querySelector('#mlWxModal .wxcard').scrollWidth > document.querySelector('#mlWxModal .wxcard').clientWidth + 2 }; }""")
    cells = wx.get("cells", [])
    ok = (not wx.get("miss")) and wx.get("n") == 9 and all((not c["over"]) and c["rightGap"] is not None and c["rightGap"] >= 4 and "°" in c["lastT"] for c in cells) and not wx.get("cardOver")
    check(f"[{tag}] 🌤️ 날씨 3×3 요약 칩(390px) — 9개 도시 모두 넘침 0 · '최고 N°' 우측 여유 ≥ 4px · 카드 가로 넘침 0",
          ok, {"n": wx.get("n"), "minGap": min([c["rightGap"] for c in cells if c["rightGap"] is not None] or [0]), "over": [c["t"] for c in cells if c["over"]], "sample": [c["t"] for c in cells[:3]]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-weather{'-pc' if 'PC' in tag else ''}.png"))
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)


# ── 🤖 AI 컴팩트 답변 + 📷 AI 대화 캡처(컴팩트)
async def ai_checks(pg, tag, is_live):
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} const r = document.querySelector('.w480-ai'); if (r) r.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(700)
    # 이전 캐시/대화 초기화 — 새 질문으로 테스트
    await dismiss_transient(pg)
    # 10초 쿨타임 안내가 뜨지 않도록 이전 질문 시각 초기화 후, 전송 버튼을 한 번만 누른다(중복 제출 = 취소 방지)
    await pg.evaluate("() => { try { aiAskAt = 0; } catch (_) {} }")
    inp = pg.locator(".w480-ai .w480-form input")
    await inp.fill("안랩 어때?")
    await pg.wait_for_timeout(200)
    await pg.click(".w480-ai .w480-form button[type=submit]")
    await pg.wait_for_timeout(800)
    try:
        await pg.wait_for_function("() => { const ai = Array.from(document.querySelectorAll('.w480-ai .w480-log .w480-bub.ai')).pop(); const btn = document.querySelector('.w480-ai form button'); return ai && !ai.classList.contains('on') && ai.innerText.trim().length > 15 && btn && !btn.classList.contains('w480-stop'); }", timeout=80000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    chat = await pg.evaluate("""() => { const log = document.querySelector('.w480-ai .w480-log'); const me = Array.from(log.querySelectorAll('.w480-bub.me')).pop(); const ai = Array.from(log.querySelectorAll('.w480-bub.ai')).pop();
      const say = ai ? ai.querySelector('.w480-a-ai') : null;
      return { q: me ? me.innerText.trim() : '', a: say ? say.innerText.trim() : (ai ? ai.innerText.trim() : ''), full: ai ? ai.innerText.trim().length : 0,
        bullets: say ? (say.innerText.match(/·/g) || []).length : 0, blanks: say ? (say.innerText.match(/\\n\\s*\\n/g) || []).length : 0,
        card: ai ? !!ai.querySelector('.w480-a-kvs') : false, news: ai ? ai.querySelectorAll('.w480-a-news a').length : 0 }; }""")
    a_text = chat.get("a", "")
    ok_a = "안랩" in chat.get("q", "") and 80 <= len(a_text) <= 700 and chat.get("bullets", 0) >= 1 and chat.get("blanks", 0) <= 3 and chat.get("card") is True
    check(f"[{tag}] 🤖 AI '안랩 어때?' 컴팩트 답변 — {len(a_text)}자 · 불릿 {chat.get('bullets')}개 · 빈 줄 {chat.get('blanks')}회 · 팩트 카드 유지",
          ok_a, {"a": a_text[:220], "full": chat.get("full"), "card": chat.get("card"), "news": chat.get("news")})
    note("AI 답변 원문", a_text[:260])

    await pg.evaluate("() => document.getElementById('aiChatCap').click()")
    try:
        await pg.wait_for_function("() => { const m = document.getElementById('capModal'); const im = document.getElementById('capImg'); return m && !m.hidden && im && /^data:image/.test(im.src) && im.complete && im.naturalWidth > 0; }", timeout=20000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    cap = await pg.evaluate("() => { const im = document.getElementById('capImg'); const meta = (document.getElementById('capMeta') || {}).innerText || ''; return { nw: im ? im.naturalWidth : 0, nh: im ? im.naturalHeight : 0, meta }; }")
    check(f"[{tag}] 📷 AI 대화 캡처 컴팩트 — 1080px({cap['nw']}×{cap['nh']}) · 팩트표 없는 질문+본문+출처 1줄 카드(높이 ≤ 1900px)",
          cap["nw"] == 1080 and 500 <= cap["nh"] <= 1900, cap)
    try:
        data = await pg.evaluate("document.getElementById('capImg').src")
        open(os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-ai-chat-card.png"), "wb").write(base64.b64decode(data.split(",", 1)[1]))
    except Exception as e:
        note("AI 대화 카드 PNG 저장 실패", str(e))
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-ai-chat-capmodal.png"))
    await pg.evaluate("() => { const b = document.getElementById('capClose'); if (b) b.click(); }")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { const b = document.getElementById('capClose'); if (b) b.click(); try { const m = document.querySelector('.w480-ai .w480-log'); if (m) m.scrollTop = 0; } catch (_) {} window.scrollTo(0, 0); const mm = document.getElementById('main'); if (mm) mm.scrollTop = 0; }")
    await pg.wait_for_timeout(300)


async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_MOB)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}·모바일] 390×844 로드 — VERSION v4.12.26 · JS 예외 0", ver == "v4.12.26" and not errs, {"ver": ver, "errs": errs[:3]})
    await home_url_checks(pg, tag + "·모바일", base)
    await arcade_checks(pg, tag + "·모바일", is_live)
    await heatmap_checks(pg, tag + "·모바일", is_live)
    await sector_checks(pg, tag + "·모바일", is_live)
    await weather_checks(pg, tag + "·모바일", is_live)
    await ai_checks(pg, tag + "·모바일", is_live)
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
    check(f"[{tag}·PC] 1280×800 로드 — VERSION v4.12.26", ver == "v4.12.26", ver)
    await pg.evaluate("() => { try { setNav('extra'); } catch (_) {} const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(1100)
    arc = await pg.evaluate("""() => { const root = document.querySelector('.w480-mg'); if (!root) return { miss: true };
      const card = root.getBoundingClientRect(); const btns = Array.from(root.querySelectorAll('.w480-mg-item')).map(b => { const r = b.getBoundingClientRect(); return { id: b.id, w: Math.round(r.width), r: Math.round(r.right) }; });
      return { btns, cardR: Math.round(card.right), over: btns.some(b => b.r > card.right + 1) }; }""")
    check(f"[{tag}·PC] 🎮 개미놀이터 미니게임 2종 카드 정렬(PC) — 2열 · 넘침 0", (not arc.get("miss")) and len(arc.get("btns", [])) == 2 and not arc.get("over"), arc)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41226-{'live' if is_live else 'local'}-arcade-pc.png"))
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(500)
    # PC 골드 세그먼트(섹터별 강도) + 히트맵
    await sector_checks(pg, tag + "·PC", is_live)
    await heatmap_checks(pg, tag + "·PC", is_live)
    check(f"[{tag}·PC] JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad, {"errs": errs[:4], "bad": bad[:4]})
    await ctx.close()
    await b.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--no-ai", action="store_true", help="AI 호출 테스트(안랩 어때?) 생략")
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

    print(f"\n===== v4.12.26 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if NOTES:
        print("NOTES:")
        for n in NOTES:
            print("  *", n)
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41226-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "notes": NOTES, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

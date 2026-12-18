#!/usr/bin/env python3
"""v4.8.28 검수 — 🎡 종토방 · 개미 놀이터 · AI 24시간 백업 · 차트 캡처 버튼 이동.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4828.py --local   # 로컬 서버 + 실워커
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4828.py           # 라이브 실측

검수 항목
  A) 정적 — app.js v4.8.28 · 종토방(jongtoUrl/JONGTO_US/jongtoBtnHtml) · 차트 캡처 버튼 첫 줄 이동(chartcap-first · #chartType 안에 #chartCap 없음) ·
     기타 탭에서 물타기·포트폴리오·단타게임 제거(persona pf/calc/game 코드·HTML 잔재 0) ·
     v480_widgets.js mountPlaza/mountBamboo/mountBrake/mountSaju + 사주 만세력(년·월·일·시주·오행·오늘 일진) ·
     워커 /plaza/posts · /plaza/react · GEMINI_KEY 폴백 · i18n '종토방' 4개국어 · index.html ?v=4.8.28 ×15 · manifest ?v=4.8.28 ×5 · sw.js ml-v4.8.28
  B) 워커(라이브) — /health(v1.8.7·site 4.8.28·gemini≥1) · POST /ai/chat → ok:true · model gemini:* · 한국어 답변 ·
     /plaza/posts GET·POST(HTML 차단 400 · 정상 200 · 15초 쿨타임 429) · /plaza/react(공감/ㅋ 토글) — 끝나면 KV 원상 복구
  C) 브라우저(390×844) — 상세 시트 [N] 종토방 버튼: ☆·✕ 와 같은 36px 높이·11px 라운딩·카드 배경·1px 테두리·4px 간격,
     네이버 초록(#03C75A) N 배지, 한 줄 고정(flex-shrink 0) → 클릭 시 새 창 URL(국내 005930) ·
     긴 이름 ETF 상세에서도 안 찌그러짐 · 미국 NVDA.O/TSM 매핑 · 지수·환율·코인·선물은 숨김 ·
     📷 캡처 버튼: 차트 첫 줄(분봉+일·주·월·년) 맨 오른쪽 · 둘째 줄에서 제거 · 클릭 시 캡처 모달 ·
     기타 탭: 🎡 개미 놀이터 헤더 · 대나무숲/뇌동 브레이크/사주 투자운 3카드 · 삭제 3종 잔재 0 ·
     대나무숲 글 작성(서버 저장)·👍 공감 토글 · 뇌동 브레이크 10초 카운트다운→판정 · 사주 1990-05-15=庚辰 일주·오늘 일진 丙寅·
     점수·섹터·습관·복사·새로고침 유지 · 홈의 한강 수온·김프·투표 유지 ·
     AI 비서 질문 → Gemini 답변(쉬는 중 아님) · JS 예외 0 · 스크린샷 v4828-live-jongto.png / v4828-live-playground.png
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
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8798

PASS, FAIL = [], []
T0 = time.time()

CF_API = "https://api.cloudflare.com/client/v4"
CF_ACCT = "b3e93fad08edd19e10ed06a71700248a"
CF_NS = "e5acd2e015d64535a1ad4f42b4cee77f"
PLAZA_KEY = "plaza_v1"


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


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def http_get(url, timeout=40, headers=None):
    h = {"User-Agent": UA, "Cache-Control": "no-cache"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, f.read().decode("utf-8", "replace")


def wcurl(method, path, body=None, timeout=60):
    """워커 JSON 호출 — 브라우저 UA 를 붙여야 Cloudflare 봇 차단(403)을 피한다."""
    data = json.dumps(body).encode() if body is not None else None
    headers = {"content-type": "application/json", "user-agent": UA,
               "Origin": "https://chartlive.github.io"}
    req = urllib.request.Request(WORKER + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, json.loads(f.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            return e.code, {"raw": ""}


# ── Cloudflare KV (plaza_v1) 스냅샷 · 원복 — 공개 대나무숲에 검수 글이 남지 않게 ──
def cf_token():
    return os.environ.get("CLOUDFLARE_API_TOKEN", "")


def kv_raw(method, body=None):
    tok = cf_token()
    if not tok:
        return None, "no-token"
    url = f"{CF_API}/accounts/{CF_ACCT}/storage/kv/namespaces/{CF_NS}/values/{PLAZA_KEY}"
    data = body.encode("utf-8") if isinstance(body, str) else body
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + tok,
        "Content-Type": "text/plain; charset=utf-8",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            return f.status, f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]


def kv_snapshot():
    st, txt = kv_raw("GET")
    if st == 200 and txt:
        return txt
    return None


def kv_restore(snap):
    if snap is None:
        st, _ = kv_raw("DELETE")
        return st in (200, 404)
    st, _ = kv_raw("PUT", snap)
    return st == 200


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
async def static_checks(fetch, local_read):
    app = fetch("app.js")
    html = fetch("index.html")
    man = fetch("manifest.webmanifest")
    sw = fetch("sw.js")
    wjs = fetch("v480_widgets.js")
    wcss = fetch("v480_widgets.css")
    css = fetch("styles.css")
    i18n = fetch("i18n-data.js")
    worker = local_read("worker/index.js")
    dw = local_read("worker/deploy.py")

    check("app.js VERSION v4.8.28", "const VERSION = 'v4.8.28';" in app)
    check("app.js 종토방 — JONGTO_US 매핑 · jongtoUrl · jongtoBtnHtml",
          "JONGTO_US" in app and "function jongtoUrl" in app and "function jongtoBtnHtml" in app
          and "m.stock.naver.com/domestic/stock/" in app and "worldstock/stock/" in app
          and "NVDA:'NVDA.O'" in app and "TSM:'TSM'" in app)
    check("app.js 상세 헤더 d-acts 안에 ${jongtoBtnHtml(it)} · #jongtoBtn 클릭 window.open(_blank,noopener)",
          "${jongtoBtnHtml(it)}" in app and "window.open(u, '_blank', 'noopener')" in app)
    check("app.js 차트 캡처 — #chartCap 이 .chart-top 첫 줄(chartcap-first) · #chartType 안엔 제거",
          'class="chartcap-first"' in app and 'class="cfull ccap"' not in app
          and app.find('id="chartCap"') < app.find('id="chartType"'))
    check("app.js 포트폴리오·물타기 코드 제거 (PF · renderPortfolio · bindPortfolio · pfLoad 없음)",
          not re.search(r"renderPortfolio|bindPortfolio|pfLoad|const PF\b|pfSum|pfCalc|wdQty", app))
    check("styles.css — .jongtobtn 36px/11px/var(--card)/var(--line) · .jongto-n #03C75A · .chartcap-first margin-left:auto",
          ".jongtobtn{" in css and "height:36px" in css and "border-radius:11px" in css
          and "background:#03C75A" in css and ".chartcap-first{ margin-left:auto" in css)
    check("index.html ?v=4.8.28 전부(15+) · 4.8.27 잔존 0",
          html.count("?v=4.8.28") >= 15 and "?v=4.8.27" not in html, html.count("?v=4.8.28"))
    ex0 = html.find('<section class="view" id="view-extra"'); ex1 = html.find('</section>', ex0)
    ex_html = html[ex0:ex1]
    check("index.html 기타 탭 → 🎡 개미 놀이터 · #v480PlazaSlot · 물타기/포트폴리오/단타게임/도구슬롯 없음",
          "🎡 개미 놀이터" in ex_html and 'id="v480PlazaSlot"' in html and ex_html.find('id="v480PlazaSlot"') > 0
          and "v480ToolsSlot" not in html and "pfSum" not in html and "pfList" not in html
          and "pfCalc" not in html and "물타기" not in ex_html and "내 포트폴리오" not in ex_html)
    check("manifest ?v=4.8.28 ×5 · sw.js ml-v4.8.28", man.count("?v=4.8.28") == 5 and "const VERSION = 'ml-v4.8.28';" in sw)
    check("i18n-data.js — 종토방 4개국어 · 개미 놀이터 라벨",
          "['종토방', 'Forum', '讨论区', '掲示板']" in i18n and "🎡 개미 놀이터" in i18n)
    check("v480_widgets.js — mountPlaza/Bamboo/Brake/Saju · 옛 계산기·단타게임·도구 묶음 제거",
          "function mountPlaza" in wjs and "function mountBamboo" in wjs and "function mountBrake" in wjs
          and "function mountSaju" in wjs
          and not re.search(r"function mountAvgCalc|function mountScalpingGame|function mountTools|computeAvgCalc", wjs))
    check("v480_widgets.js — 사주 만세력(60갑자·JDN·절기·오행·일진) · 대나무숲(/plaza/posts·/plaza/react)",
          "function sajuPillars" in wjs and "function sajuToday" in wjs and "function sajuFortune" in wjs
          and "const SAJU_TERMS" in wjs and "jdnOf" in wjs and "/plaza/posts" in wjs and "/plaza/react" in wjs)
    check("v480_widgets.js — 대나무숲 120자·랜덤 닉네임·15초 쿨타임·👍 공감/😂 ㅋ",
          "maxlength=\"120\"" in wjs and "PLAZA_NICKS" in wjs and "15000" in wjs
          and "data-rx=\"like\"" in wjs and "data-rx=\"lol\"" in wjs)
    check("v480_widgets.css — 개미 놀이터 스타일(.w480-plaza/.w480-bm-/.w480-br-/.w480-sj-)",
          ".w480-plaza{" in wcss and ".w480-bm-post{" in wcss and ".w480-br-ring{" in wcss and ".w480-sj-pils{" in wcss)
    check("worker — /plaza/posts · /plaza/react · PLAZA_MAX 30 · 15초 쿨타임 · HTML 차단",
          "p === '/plaza/posts' || p === '/plaza/react'" in worker and "PLAZA_MAX = 30" in worker
          and "PLAZA_COOLDOWN = 15 * 1000" in worker and "pollSpammy(text)" in worker)
    check("worker — GEMINI_KEY 시크릿 폴백(하드코딩 키 없음 · geminiChat · aiChat 폴백)",
          "env.GEMINI_KEY" in worker and "function geminiChat" in worker and "gemini:gemini:" not in worker
          and "AI_DOWN_UNTIL" in worker and "GEMINI_MODELS" in worker
          and not re.search(r"AQ\.Ab8RN6", worker + app + wjs))
    check("deploy.py — GEMINI_KEY 시크릿 등록(키 파일에서 읽어 값은 출력 금지)",
          "GEMINI_KEY" in dw and "put_secret(\"GEMINI_KEY\"" in dw and "gemini keys:" in dw)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 검사
# ══════════════════════════════════════════════════════════════════════
def worker_live_checks():
    st, h = wcurl("GET", "/health")
    check("워커 /health — v1.8.7 · site 4.8.28 · gemini ≥1 · plaza feats",
          st == 200 and h.get("ok") and h.get("v") == "1.8.7" and h.get("site") == "4.8.28"
          and int(h.get("gemini") or 0) >= 1 and "plaza/posts" in (h.get("feats") or [])
          and "plaza/react" in (h.get("feats") or []),
          {k: h.get(k) for k in ("v", "site", "gemini", "aiModel")})

    t0 = time.time()
    st, a = wcurl("POST", "/ai/chat", {"query": "코스피 지금 어때?", "lang": "ko",
                                       "contextData": {"kospi": {"price": 3990.5, "pct": -0.42}}})
    dt = time.time() - t0
    check("POST /ai/chat → ok:true · Gemini 백업 응답(한국어 · '쉬는 중' 아님)",
          st == 200 and a.get("ok") is True and str(a.get("model", "")).startswith("gemini:")
          and len(str(a.get("text", ""))) > 20 and re.search(r"[가-힣]", str(a.get("text", ""))) is not None,
          {"model": a.get("model"), "ms": int(dt * 1000), "text": str(a.get("text", ""))[:140]})

    # ── 대나무숲 — 스냅샷 후 테스트, 끝나면 원복 ──
    snap = kv_snapshot()
    print("  KV plaza_v1 snapshot:", "none" if snap is None else f"{len(snap)} bytes")
    try:
        st, g0 = wcurl("GET", "/plaza/posts?clientId=verify-v4828-a")
        check("GET /plaza/posts → ok · posts 배열", st == 200 and g0.get("ok") is True and isinstance(g0.get("posts"), list),
              {"count": len(g0.get("posts") or [])})
        n0 = len(g0.get("posts") or [])
        st, bad = wcurl("POST", "/plaza/posts", {"text": "<script>alert(1)</script> 해킹", "nick": "검수", "clientId": "verify-v4828-a"})
        check("POST /plaza/posts HTML/스크립트 글 → 400 차단", st == 400 and bad.get("ok") is False, str(bad)[:160])
        st, bad2 = wcurl("POST", "/plaza/posts", {"text": "광고 https://evil.example.com 지금 가입", "nick": "검수", "clientId": "verify-v4828-a"})
        check("POST /plaza/posts 링크 광고 글 → 400 차단", st == 400 and bad2.get("ok") is False, str(bad2)[:160])

        uniq = "검수 테스트 한 줄 — " + time.strftime("%H:%M:%S")
        st, okp = wcurl("POST", "/plaza/posts", {"text": uniq, "nick": "검수 흑우", "clientId": "verify-v4828-a"})
        post = okp.get("post") or {}
        check("POST /plaza/posts 정상 글(120자 이하) → 200 · id/nick/text/ts 반환",
              st == 200 and okp.get("ok") is True and post.get("id") and post.get("text") == uniq and post.get("nick") == "검수 흑우",
              {"id": post.get("id"), "count": okp.get("count")})
        pid = post.get("id")
        st, g1 = wcurl("GET", "/plaza/posts?clientId=verify-v4828-a")
        p0 = (g1.get("posts") or [{}])[0]
        check("GET /plaza/posts 에 방금 글이 최신 순 첫 번째 · 최근 30개 유지(max≤30)",
              st == 200 and p0.get("id") == pid and p0.get("text") == uniq and len(g1.get("posts") or []) <= 30
              and len(g1.get("posts") or []) == min(30, n0 + 1),
              {"n": len(g1.get("posts") or [])})

        st, cd = wcurl("POST", "/plaza/posts", {"text": "15초 안에 두 번째 글", "nick": "검수 둘째", "clientId": "verify-v4828-b"})
        check("POST /plaza/posts 15초 쿨타임(IP 기준) → 429 · retry 1~15초",
              st == 429 and cd.get("error") == "cooldown" and 1 <= int(cd.get("retry") or 0) <= 15, str(cd)[:160])

        st, r1 = wcurl("POST", "/plaza/react", {"id": pid, "type": "like", "clientId": "verify-v4828-a"})
        check("POST /plaza/react like → like 1 · mine like", st == 200 and r1.get("like") == 1 and r1.get("mine") == "like", r1)
        st, r2 = wcurl("POST", "/plaza/react", {"id": pid, "type": "lol", "clientId": "verify-v4828-b"})
        check("POST /plaza/react lol(다른 브라우저) → lol 1", st == 200 and r2.get("lol") == 1 and r2.get("mine") == "lol", r2)
        st, r3 = wcurl("POST", "/plaza/react", {"id": pid, "type": "lol", "clientId": "verify-v4828-b"})
        check("POST /plaza/react 같은 버튼 다시 → 토글 해제(lol 0 · mine null)", st == 200 and r3.get("lol") == 0 and r3.get("mine") is None, r3)
        st, r4 = wcurl("POST", "/plaza/react", {"id": pid, "type": "like", "clientId": "verify-v4828-a"})
        check("POST /plaza/react like 다시 → 토글 해제(like 0)", st == 200 and r4.get("like") == 0 and r4.get("mine") is None, r4)
        st, r5 = wcurl("POST", "/plaza/react", {"id": "nonexistent-id", "type": "like", "clientId": "verify-v4828-a"})
        check("POST /plaza/react 없는 글 → 404", st == 404, str(r5)[:120])
    finally:
        restored = kv_restore(snap)
        print("  KV plaza_v1 restore:", "ok" if restored else "FAILED")
        # Cloudflare KV 는 전파에 최대 ~60초 — 워커 GET 이 원래 상태(기준 개수)로 돌아올 때까지 기다린다
        try:
            base = len(json.loads(snap).get("posts") or []) if snap else 0
        except Exception:
            base = 0
        okw = False
        for _ in range(45):
            st, gx = wcurl("GET", "/plaza/posts")
            if st == 200 and len(gx.get("posts") or []) <= base:
                okw = True
                break
            time.sleep(2)
        print("  KV plaza_v1 settled:", "ok" if okw else "timeout", "count=", len(gx.get("posts") or []) if st == 200 else "?")


# ══════════════════════════════════════════════════════════════════════
# C) 브라우저 검사 (390×844)
# ══════════════════════════════════════════════════════════════════════
async def run_browser(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    permissions=["clipboard-read", "clipboard-write"])
    await ctx.add_init_script("""
      window.__opened = [];
      window.open = function (u, t, f) { window.__opened.push([String(u), String(t || ''), String(f || '')]); return null; };
    """)
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    await pg.goto(base_url + "?v=4.8.28", wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(1200)
    ver = await pg.evaluate("() => VERSION")
    check(f"[{tag}] 앱 VERSION v4.8.28", ver == "v4.8.28", ver)

    # ── 1) 사주 만세력 단위 검증 (알려진 만세력 대조) ─────────────────────
    sj = await pg.evaluate("""() => {
      const t = ML_V480._test;
      const a = t.sajuPillars(1990, 5, 15, -1);       // 1990-05-15 = 경진(庚辰)일 · 1990 庚午년 · 辛巳월
      const b = t.sajuPillars(2000, 1, 1, -1);         // 2000-01-01 = 무오(戊午)일
      const c = t.sajuPillars(2003, 2, 9, -1);         // 2003-02-09 = 계축(癸丑)일
      const d = t.sajuPillars(1990, 5, 15, 14);        // 오후 2시 = 미시(未時)
      const td = t.sajuToday(new Date('2026-12-18T12:00:00Z'));  // 2026-12-18 KST = 병인(丙寅)일
      const f = t.sajuFortune(a, td, 'M');
      const share = t.sajuShareText(a, td, f, { date: '1990-05-15', hour: -1, sexLabel: '남' });
      return { a: [a.day.s, a.day.b, a.year.s, a.year.b, a.month.s, a.month.b, a.elems], b: [b.day.s, b.day.b],
               c: [c.day.s, c.day.b], d: [d.hour && d.hour.s, d.hour && d.hour.b], td: [td.s, td.b, td.ymd],
               f: { score: f.score, sectors: f.sectors, habit: f.habit }, share };
    }""")
    check(f"[{tag}] 만세력: 1990-05-15 = 庚辰(경진)일 · 2000-01-01 = 戊午일 · 2003-02-09 = 癸丑일 · 2026-12-18 일진 丙寅",
          sj["a"][0] == 6 and sj["a"][1] == 4 and sj["b"] == [4, 6] and sj["c"] == [9, 1]
          and sj["td"][:2] == [2, 2] and sj["td"][2] == "2026-12-18",
          {"1990": sj["a"], "2000": sj["b"], "2003": sj["c"], "today": sj["td"]})
    check(f"[{tag}] 만세력: 1990 庚午년(6,6) · 辛巳월(7,5) · 14시 癸未時(9,7) · 오행 합 6(시간 모름)",
          sj["a"][2:6] == [6, 6, 7, 5] and sj["d"] == [9, 7] and sum(sj["a"][6]) == 6,
          {"year_month": sj["a"][2:6], "hour14": sj["d"], "elems": sj["a"][6]})
    check(f"[{tag}] 투자운 점수 0~100 · 섹터 ≥2 · 습관 · 공유문에 庚辰·오늘 일진 포함",
          0 <= sj["f"]["score"] <= 100 and len(sj["f"]["sectors"]) >= 2 and len(sj["f"]["habit"]) >= 2
          and "庚辰" in sj["share"] and "丙寅" in sj["share"] and "오늘의 사주 투자운" in sj["share"],
          {"score": sj["f"]["score"], "sectors": sj["f"]["sectors"], "habit": sj["f"]["habit"]})

    # ── 2) 상세 시트 — [N] 종토방 버튼 (SK하이닉스) ─────────────────────────
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => selectTab('stk')")
    await wait_until(pg, "() => !!document.querySelector('#list .row[data-id=\"hynix\"]')", 15000)
    await pg.evaluate("() => { const r = document.querySelector('#list .row[data-id=\"hynix\"]'); if (r) r.click(); }")
    ok = await wait_until(pg, "() => !!document.querySelector('#jongtoBtn') && !document.querySelector('#sheet').hidden", 12000)
    await pg.wait_for_timeout(500)
    g = await pg.evaluate("""() => {
      const jb = document.querySelector('#jongtoBtn'), sb = document.querySelector('#starBtn'), cb = document.querySelector('#sheetClose');
      if (!jb) return null;
      const cs = (el) => getComputedStyle(el);
      const R = (el) => el.getBoundingClientRect();
      const n = jb.querySelector('.jongto-n');
      return { name: (document.querySelector('.d-nm') || {}).innerText || '', text: jb.innerText.replace(/\\s+/g, ' ').trim(),
        url: jb.dataset.url, jh: R(jb).height, sh: R(sb).height, ch: R(cb).height,
        jr: [R(jb).width, R(jb).height], sameTop: Math.abs(R(jb).top - R(sb).top) < 0.6,
        gapStar: R(sb).left - R(jb).right, gapClose: R(cb).left - R(sb).right,
        radius: [cs(jb).borderRadius, cs(sb).borderRadius, cs(cb).borderRadius],
        bg: [cs(jb).backgroundColor, cs(sb).backgroundColor], bd: [cs(jb).borderColor, cs(sb).borderColor],
        badgeBg: cs(n).backgroundColor, badgeTx: n.textContent.trim(), badge: [R(n).width, R(n).height],
        ws: cs(jb).whiteSpace, shrink: cs(jb).flexShrink, sw: jb.scrollWidth, cw: jb.clientWidth,
        sheetOverflowX: document.documentElement.scrollWidth - window.innerWidth };
    }""")
    check(f"[{tag}] SK하이닉스 상세 시트 — ☆ 왼쪽 [N] 종토방 버튼 존재(텍스트·N 배지)",
          bool(ok and g and "종토방" in g["text"] and g["badgeTx"] == "N"), g and {"text": g["text"], "name": g["name"]})
    if g:
        check(f"[{tag}] 종토방 버튼 — ☆·✕ 와 같은 36px 높이·11px 라운딩·같은 배경/테두리·같은 줄·4px 간격",
              g["jh"] == g["sh"] == g["ch"] == 36 and g["sameTop"] and abs(g["gapStar"] - 4) < 0.8 and abs(g["gapClose"] - 4) < 0.8
              and g["radius"][0] == g["radius"][1] == g["radius"][2] and g["bg"][0] == g["bg"][1] and g["bd"][0] == g["bd"][1],
              {k: g[k] for k in ("jh", "sameTop", "gapStar", "gapClose", "radius", "bg", "bd")})
        check(f"[{tag}] 종토방 버튼 — 네이버 초록(#03C75A) N 배지 · 줄바꿈 없음(nowrap·flex-shrink 0·넘침 0)",
              g["badgeBg"] == "rgb(3, 199, 90)" and g["ws"] == "nowrap" and g["shrink"] == "0"
              and g["sw"] <= g["cw"] + 1 and g["sheetOverflowX"] <= 0,
              {"badgeBg": g["badgeBg"], "ws": g["ws"], "shrink": g["shrink"], "w": g["sw"]})
        check(f"[{tag}] 국내 종목 URL = https://m.stock.naver.com/domestic/stock/000660/discussion",
              g["url"] == "https://m.stock.naver.com/domestic/stock/000660/discussion", g["url"])
    await pg.evaluate("() => document.querySelector('#jongtoBtn').click()")
    await pg.wait_for_timeout(300)
    opened = await pg.evaluate("() => window.__opened.slice(-1)[0] || null")
    check(f"[{tag}] 종토방 클릭 → 새 창(_blank · noopener)으로 네이버 종토방 열기",
          bool(opened and opened[0] == "https://m.stock.naver.com/domestic/stock/000660/discussion"
               and opened[1] == "_blank" and "noopener" in opened[2]), opened)
    await wait_until(pg, "() => typeof CH !== 'undefined' && CH.candles && CH.candles.length > 0", 12000)
    await pg.wait_for_timeout(500)
    shot_sk = os.path.join(OUT, f"v4828-{tag}-jongto-sk.png")
    await pg.screenshot(path=shot_sk)

    # 차트 캡처 버튼 위치 (같은 시트)
    cc = await pg.evaluate("""() => {
      const c = document.querySelector('#chartCap'), p = document.querySelector('#periods'), t = document.querySelector('.tfsel'),
            ct = document.querySelector('#chartType'), card = document.querySelector('.chartcard');
      if (!c) return null;
      const R = (el) => el.getBoundingClientRect(); const cs = getComputedStyle(c);
      return { parentChartTop: c.parentElement.classList.contains('chart-top'), inType: !!document.querySelector('#chartType [data-cap]'),
        cap: [R(c).left, R(c).top, R(c).width, R(c).height], per: [R(p).left, R(p).top, R(p).width, R(p).height],
        tf: [R(t).left, R(t).top, R(t).width, R(t).height], type: [R(ct).left, R(ct).top, R(ct).width, R(ct).height],
        cardRight: R(card).right, ml: cs.marginLeft, ctypeHTML: ct.innerHTML.includes('chartCap'),
        overflowX: document.documentElement.scrollWidth - window.innerWidth };
    }""")
    if cc:
        check(f"[{tag}] 📷 캡처 버튼 — .chart-top 첫 줄 직계 · #chartType 안에 없음",
              cc["parentChartTop"] and not cc["inType"] and not cc["ctypeHTML"], {"inType": cc["inType"], "ctypeHTML": cc["ctypeHTML"]})
        check(f"[{tag}] 📷 캡처 버튼 — 일·주·월·년 줄 맨 오른쪽 끝(margin-left:auto · 34×34 · 오른쪽 정렬)",
              cc["cap"][2] == 34 and cc["cap"][3] == 34
              and abs(cc["cap"][1] - cc["per"][1]) <= 2 and cc["cap"][0] > cc["per"][0] + cc["per"][2]
              and abs((cc["cardRight"] - cc["cap"][0] - cc["cap"][2]) - 11) <= 2
              and cc["type"][1] >= cc["per"][1] + cc["per"][3] - 2 and cc["overflowX"] <= 0,
              {"cap": cc["cap"], "per": cc["per"], "tf": cc["tf"], "type": cc["type"], "cardRight": cc["cardRight"]})
    # 캡처 클릭 → 모달
    await pg.evaluate("() => document.querySelector('#chartCap').click()")
    cap_ok = await wait_until(pg, "() => !document.querySelector('#capModal').hidden", 15000)
    check(f"[{tag}] 📷 캡처 버튼 클릭 → 캡처 모달 열림", cap_ok)
    if cap_ok:
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=os.path.join(OUT, f"v4828-{tag}-chartcap.png"))
        await pg.evaluate("() => { if (typeof closeCapModal === 'function') closeCapModal(); }")
    await pg.wait_for_timeout(300)

    # 미국 종목 · 숨김 대상
    us = {}
    for sid in ["nvda", "tsm", "kospi", "usdkrw", "btc", "goldf"]:
        us[sid] = await pg.evaluate("""(id) => {
          const b0 = document.querySelector('#jongtoBtn'); if (b0) b0.remove();
          openSheet(id); const b = document.querySelector('#jongtoBtn');
          const u = b ? b.dataset.url : null; closeSheet(); return u;
        }""", sid)
        await pg.wait_for_timeout(120)
    check(f"[{tag}] 미국 주식 매핑 — NVDA→NVDA.O · TSM→TSM(접미사 없음) · 지수·환율·코인·금선물은 버튼 숨김",
          us["nvda"] == "https://m.stock.naver.com/worldstock/stock/NVDA.O/discussion"
          and us["tsm"] == "https://m.stock.naver.com/worldstock/stock/TSM/discussion"
          and not any(us[k] for k in ["kospi", "usdkrw", "btc", "goldf"]), us)

    # ── 3) 긴 이름 ETF 상세 — 종토방 버튼 안 찌그러짐 ───────────────────────
    await pg.evaluate("() => { setNav('market'); selectTab('etf'); }")
    ok = await wait_until(pg, "() => document.querySelectorAll('#etfRows .etfrow').length > 0 && !etfAll.busy", 30000)
    check(f"[{tag}] 국내 ETF 탭 목록 로드", ok, await pg.evaluate("() => document.querySelectorAll('#etfRows .etfrow').length"))
    await pg.fill("#etfQ", "타겟데일리커버드콜")
    await pg.wait_for_timeout(1200)
    await wait_until(pg, "() => !etfAll.busy && document.querySelectorAll('#etfRows .etfrow').length > 0", 15000)
    rows = await pg.evaluate("() => [...document.querySelectorAll('#etfRows .etfrow')].map(e => [e.dataset.id, e.querySelector('.r-name').innerText.trim(), e.querySelector('.r-tk').innerText.trim()]).slice(0, 8)")
    if not rows:
        await pg.fill("#etfQ", "")
        await wait_until(pg, "() => !etfAll.busy && document.querySelectorAll('#etfRows .etfrow').length > 0", 15000)
        rows = await pg.evaluate("() => [...document.querySelectorAll('#etfRows .etfrow')].map(e => [e.dataset.id, e.querySelector('.r-name').innerText.trim(), e.querySelector('.r-tk').innerText.trim()]).sort((a,b)=>b[1].length-a[1].length).slice(0, 3)")
    etf_id, etf_name, etf_code = (rows[0] if rows else [None, "", ""])
    print("  long ETF:", etf_id, etf_name, etf_code)
    if etf_id:
        await pg.evaluate("(id) => { const r = document.querySelector(`#etfRows .etfrow[data-id=\"${id}\"]`); if (r) r.click(); }", etf_id)
        ok2 = await wait_until(pg, "() => !!document.querySelector('#jongtoBtn')", 12000)
        await pg.wait_for_timeout(500)
        ge = await pg.evaluate("""() => { const jb = document.querySelector('#jongtoBtn'); const nm = document.querySelector('.d-nm');
          if (!jb) return null; const R = (el) => el.getBoundingClientRect(); const cs = getComputedStyle(jb);
          return { name: nm ? nm.innerText.trim() : '', url: jb.dataset.url, w: R(jb).width, h: R(jb).height, sw: jb.scrollWidth, cw: jb.clientWidth,
            ws: cs.whiteSpace, shrink: cs.flexShrink, nameLines: Math.round(R(nm).height / parseFloat(cs.lineHeight || 22)), nameH: R(nm).height,
            overflowX: document.documentElement.scrollWidth - window.innerWidth, titleW: R(document.querySelector('.d-title')).width }; }""")
        check(f"[{tag}] 긴 이름 ETF({etf_name}) 상세 — 종토방 버튼 한 줄 유지(안 찌그러짐) · 국내 ETF URL",
              bool(ok2 and ge and len(etf_name) >= 12 and ge["h"] == 36 and ge["ws"] == "nowrap" and ge["shrink"] == "0"
                   and ge["sw"] <= ge["cw"] + 1 and ge["url"] == f"https://m.stock.naver.com/domestic/stock/{etf_code}/discussion"
                   and ge["overflowX"] <= 0),
              ge and {"name": ge["name"], "w": ge["w"], "h": ge["h"], "sw": ge["sw"], "cw": ge["cw"], "titleW": round(ge["titleW"])})
        await wait_until(pg, "() => typeof CH !== 'undefined' && CH.candles && CH.candles.length > 0", 12000)
        await pg.wait_for_timeout(500)
        shot_etf = os.path.join(OUT, f"v4828-{tag}-jongto-etf.png")
        await pg.screenshot(path=shot_etf)
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(400)
        # 두 장을 나란히 합쳐 v4828-live-jongto.png 로 저장
        try:
            from PIL import Image
            a = Image.open(shot_sk).convert("RGB"); b = Image.open(shot_etf).convert("RGB")
            w = a.width + b.width + 12; h = max(a.height, b.height)
            canvas = Image.new("RGB", (w, h), (10, 14, 22))
            canvas.paste(a, (0, 0)); canvas.paste(b, (a.width + 12, 0))
            canvas = canvas.resize((w // 2, h // 2))
            canvas.save(os.path.join(OUT, f"v4828-{tag}-jongto.png"))
            print("SHOT=" + os.path.join(OUT, f"v4828-{tag}-jongto.png"))
        except Exception as e:
            print("compose fail", e)

    # ── 4) 기타 탭 → 🎡 개미 놀이터 ───────────────────────────────────────
    await pg.evaluate("() => { const b = document.querySelector('#sheetClose'); if (b && !document.querySelector('#sheet').hidden) b.click(); setNav('extra'); }")
    ok = await wait_until(pg, "() => document.querySelectorAll('#v480PlazaSlot .w480-card').length === 3", 15000)
    st = await pg.evaluate("""() => {
      const view = document.querySelector('#view-extra');
      const txt = view ? view.innerText : '';
      return { hd: (document.querySelector('#view-extra .extra-hd b') || {}).innerText || '',
        titles: [...document.querySelectorAll('#v480PlazaSlot .w480-hd-t b')].map(e => e.innerText.trim()),
        gone: { pfSum: !!document.querySelector('#pfSum'), pfList: !!document.querySelector('#pfList'), pfCalc: !!document.querySelector('#pfCalc'),
          tools: !!document.querySelector('#v480ToolsSlot'), calc: document.querySelectorAll('.w480-calc').length,
          game: document.querySelectorAll('.w480-g-stage').length },
        badWords: ['물타기', '포트폴리오', '단타', '60초'].filter(w => txt.includes(w)),
        cards: [...document.querySelectorAll('#v480PlazaSlot .w480-card')].map(e => e.className),
        calCard: !!document.querySelector('#view-extra #calList'), copyBtn: !!document.querySelector('#copyBtn') };
    }""")
    check(f"[{tag}] 기타 탭 헤더 '🎡 개미 놀이터' · 3카드(대나무숲 · 뇌동매매 브레이크 · 오늘의 주식 운세)",
          ok and "개미 놀이터" in st["hd"] and len(st["titles"]) == 3
          and "대나무숲" in st["titles"][0] and "뇌동매매 브레이크" in st["titles"][1] and "주식 운세" in st["titles"][2],
          {"hd": st["hd"], "titles": st["titles"]})
    check(f"[{tag}] 기타 탭에서 물타기·포트폴리오·단타게임 완전 삭제(요소 0 · 문구 0) · 경제일정/공유는 유지",
          not any(st["gone"].values()) and st["badWords"] == [] and st["calCard"] and st["copyBtn"],
          {"gone": st["gone"], "badWords": st["badWords"]})

    # 홈의 기존 위젯 유지
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(500)
    hw = await pg.evaluate("""() => { const t = (document.querySelector('#v480HomeBottomSlot') || {}).innerText || '';
      return { n: document.querySelectorAll('#v480HomeBottomSlot .w480-card').length, hangang: t.includes('한강 수온'),
        kimchi: t.includes('김치프리미엄'), poll: t.includes('내일 증시 1초 투표') }; }""")
    check(f"[{tag}] 홈 하단 기존 위젯 유지 — 🌊 한강 수온 · 🪙 김치프리미엄 · 🗳️ 내일 증시 1초 투표",
          hw["n"] >= 4 and hw["hangang"] and hw["kimchi"] and hw["poll"], hw)

    # 대나무숲: 자동 닉네임 · 글 작성 · 15초 쿨타임 · 👍 공감 토글
    await pg.evaluate("() => setNav('extra')")
    await wait_until(pg, "() => document.querySelectorAll('#v480PlazaSlot .w480-card').length === 3", 12000)
    await pg.wait_for_timeout(600)
    nick0 = await pg.evaluate("() => (document.querySelector('.w480-bm-nick') || {}).value || ''")
    check(f"[{tag}] 대나무숲 — 자동 랜덤 닉네임 채워짐(수정 가능 input)", len(nick0) >= 2, nick0)
    await pg.evaluate("() => { const i = document.querySelector('.w480-bm-nick'); i.value = '물린 흑우'; i.dispatchEvent(new Event('change')); }")
    uniq = "검수한 줄 " + time.strftime("%H:%M:%S") + " — 오늘도 성투!"
    await pg.fill(".w480-bm-text", uniq)
    cnt = await pg.evaluate("() => document.querySelector('.w480-bm-cnt').innerText")
    check(f"[{tag}] 대나무숲 — 글자 수 카운터(120자 제한 maxlength)", "maxLength" not in cnt and "/120" in cnt, cnt)
    await pg.evaluate("() => document.querySelector('.w480-bm-send').click()")
    ok = False
    for _ in range(48):
        first = await pg.evaluate("() => { const p = document.querySelector('.w480-bm-post .w480-bm-msg'); return p ? p.innerText.trim() : ''; }")
        if first == uniq:
            ok = True
            break
        await pg.wait_for_timeout(250)
    top = await pg.evaluate("""() => { const li = document.querySelector('.w480-bm-post'); if (!li) return null;
      const b = li.querySelector('[data-rx="like"]'); const send = document.querySelector('.w480-bm-send');
      return { nick: li.querySelector('.w480-bm-meta b').innerText.trim(), text: li.querySelector('.w480-bm-msg').innerText.trim(),
        like: b ? b.querySelector('em').innerText.trim() : '', sendDisabled: send.disabled, sendTx: send.innerText.trim(),
        myNickSaved: (JSON.parse(localStorage.getItem('ml.v480.plazaNick') || '""') || ''), n: document.querySelectorAll('.w480-bm-post').length }; }""")
    check(f"[{tag}] 대나무숲 — 글 작성 → 서버 저장 후 목록 첫 줄에 표시(닉네임·HTML 이스케이프)",
          ok and top and top["text"] == uniq and top["nick"] == "물린 흑우" and top["myNickSaved"] == "물린 흑우",
          top and {k: top[k] for k in ("text", "nick", "n")})
    check(f"[{tag}] 대나무숲 — 등록 직후 15초 쿨타임(버튼 비활성 · 남은 초 표시)",
          bool(top and top["sendDisabled"] and re.search(r"\d+", top["sendTx"]) is not None), top and top["sendTx"])
    await pg.evaluate("() => document.querySelector('.w480-bm-post [data-rx=\"like\"]').click()")
    liked = False
    for _ in range(24):
        lk = await pg.evaluate("() => { const b = document.querySelector('.w480-bm-post [data-rx=\"like\"]'); return b ? { on: b.classList.contains('on'), n: b.querySelector('em').innerText.trim() } : null; }")
        if lk and lk["on"] and lk["n"] == "1":
            liked = True
            break
        await pg.wait_for_timeout(250)
    check(f"[{tag}] 대나무숲 — 👍 공감 클릭 → 서버 반영(개수 1 · 활성 표시)", liked, lk)
    await pg.evaluate("() => document.querySelector('.w480-bm-post [data-rx=\"like\"]').click()")
    unliked = False
    for _ in range(24):
        lk2 = await pg.evaluate("() => { const b = document.querySelector('.w480-bm-post [data-rx=\"like\"]'); return b ? { on: b.classList.contains('on'), n: b.querySelector('em').innerText.trim() } : null; }")
        if lk2 and (not lk2["on"]) and lk2["n"] == "0":
            unliked = True
            break
        await pg.wait_for_timeout(250)
    check(f"[{tag}] 대나무숲 — 👍 다시 클릭 → 토글 해제(개수 0)", unliked, lk2)

    # 뇌동매매 브레이크: 10초 카운트다운 → 판정, 중단 버튼
    await pg.evaluate("() => document.querySelector('.w480-br-go').click()")
    await pg.wait_for_timeout(400)
    br1 = await pg.evaluate("""() => ({ hidden: document.querySelector('.w480-br-stage').hidden,
      n: document.querySelector('.w480-br-ring b').innerText.trim(), msg: document.querySelector('.w480-br-msg').innerText.trim().length,
      stop: !!document.querySelector('.w480-br-stop'), goHidden: document.querySelector('.w480-br-go').hidden })""")
    check(f"[{tag}] 뇌동매매 브레이크 — '지금 추격매수 마렵다' 클릭 → 스테이지 표시 · 카운트다운 시작 · 냉정 멘트",
          (not br1["hidden"]) and br1["goHidden"] and br1["msg"] > 10 and br1["stop"], br1)
    await pg.wait_for_timeout(1800)
    br2 = await pg.evaluate("() => document.querySelector('.w480-br-ring b').innerText.trim()")
    check(f"[{tag}] 뇌동매매 브레이크 — 10초 카운트다운 감소({br1['n']} → {br2})", br2.isdigit() and int(br2) < int(br1["n"]), br2)
    done = False
    for _ in range(60):
        d = await pg.evaluate("() => ({ done: document.querySelector('.w480-br-ring').classList.contains('done'), n: document.querySelector('.w480-br-ring b').innerText.trim(), msg: document.querySelector('.w480-br-msg').innerText.trim(), again: !!document.querySelector('[data-a=\"again\"]') })")
        if d["done"] and d["n"] == "✓" and d["again"]:
            done = True
            break
        await pg.wait_for_timeout(250)
    check(f"[{tag}] 뇌동매매 브레이크 — 10초 종료 → ✓ 판정 멘트 · '다시 10초' 버튼", done, d["msg"][:60] if done else d)
    await pg.evaluate("() => document.querySelector('[data-a=\"again\"]').click()")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => document.querySelector('.w480-br-stop').click()")
    await pg.wait_for_timeout(300)
    br3 = await pg.evaluate("() => ({ hidden: document.querySelector('.w480-br-stage').hidden, goHidden: document.querySelector('.w480-br-go').hidden })")
    check(f"[{tag}] 뇌동매매 브레이크 — '그래도 참을게요' 중단 → 스테이지 닫힘 · 버튼 복귀", br3["hidden"] and not br3["goHidden"], br3)

    # 사주 투자운: 입력 → 계산 → 결과 · 복사
    await pg.fill(".w480-sj-form input[name=\"date\"]", "1990-05-15")
    await pg.select_option(".w480-sj-form select[name=\"hour\"]", "-1")
    await pg.evaluate("() => document.querySelector('.w480-sj-sex [data-sex=\"M\"]').click()")
    await pg.evaluate("() => document.querySelector('.w480-sj-go').click()")
    ok = await wait_until(pg, "() => !document.querySelector('.w480-sj-out').hidden", 6000)
    await pg.wait_for_timeout(400)
    so = await pg.evaluate("""() => { const out = document.querySelector('.w480-sj-out'); const txt = out.innerText;
      return { hidden: out.hidden, txt: txt.replace(/\\s+/g, ' ').slice(0, 600),
        pils: [...out.querySelectorAll('.w480-sj-pil b')].map(e => e.innerText.replace(/\\s+/g, '')),
        off: !!out.querySelector('.w480-sj-pil.off'), hasUnknown: txt.includes('시 모름'),
        els: out.querySelectorAll('.w480-sj-el').length, chips: [...out.querySelectorAll('.w480-sj-chips span')].map(e => e.innerText.trim()),
        score: (out.querySelector('.w480-sj-score b') || {}).innerText || '', today: (out.querySelector('.w480-sj-today-l b') || {}).innerText.replace(/\\s+/g, ''),
        habit: (out.querySelector('.w480-sj-habit') || {}).innerText || '', copy: !!out.querySelector('.w480-sj-copy'),
        note: (document.querySelector('.w480-sj-note') || {}).innerText || '',
        saved: localStorage.getItem('ml.v480.saju') };
    }""")
    check(f"[{tag}] 사주 투자운 — 입력 후 결과: 년·월·일·시주(시 모름) · 일주 庚辰 · 오행 분포 5줄",
          (not so["hidden"]) and so["pils"][0] == "庚午" and so["pils"][1] == "辛巳" and so["pils"][2] == "庚辰"
          and so["pils"][3] == "–" and so["off"] and so["hasUnknown"] and so["els"] == 5, so["pils"])
    check(f"[{tag}] 사주 투자운 — 오늘 일진 丙寅 · 점수 0~100 · 섹터 · 조심할 습관 · 안내 1줄 · 복사 버튼",
          "丙寅" in so["today"] and so["score"].isdigit() and 0 <= int(so["score"]) <= 100 and len(so["chips"]) >= 2
          and len(so["habit"]) > 4 and "재미로" in so["note"] and so["copy"]
          and "1990-05-15" in (so["saved"] or ""), {"score": so["score"], "today": so["today"], "chips": so["chips"]})
    await pg.evaluate("() => document.querySelector('.w480-sj-copy').click()")
    await pg.wait_for_timeout(600)
    clip = await pg.evaluate("() => navigator.clipboard.readText().catch(() => '')")
    toast_tx = await pg.evaluate("() => (document.querySelector('#toast') || {}).innerText || ''")
    check(f"[{tag}] 사주 투자운 — '단톡방 공유 복사' → 클립보드에 공유문(庚辰·丙寅·섹터·습관) · 토스트",
          "오늘의 사주 투자운" in clip and "庚辰" in clip and "丙寅" in clip and "조심할 습관" in clip and "복사" in toast_tx,
          {"toast": toast_tx[:40], "clip": clip[:120].replace("\n", " / ")})
    # 토스트가 사라진 뒤 — 위(대나무숲·브레이크)와 사주 결과 화면을 나란히 합쳐 한 장으로
    await pg.wait_for_timeout(3600)
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(350)
    shot_top = os.path.join(OUT, f"v4828-{tag}-playground-top.png")
    await pg.screenshot(path=shot_top)
    await pg.evaluate("() => { const el = document.querySelector('.w480-saju'); if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 8); }")
    await pg.wait_for_timeout(350)
    shot_bot = os.path.join(OUT, f"v4828-{tag}-playground-saju.png")
    await pg.screenshot(path=shot_bot)
    shot_pg = os.path.join(OUT, f"v4828-{tag}-playground.png")
    try:
        from PIL import Image
        a = Image.open(shot_top).convert("RGB"); b = Image.open(shot_bot).convert("RGB")
        w = a.width + b.width + 12; h = max(a.height, b.height)
        cv = Image.new("RGB", (w, h), (10, 14, 22)); cv.paste(a, (0, 0)); cv.paste(b, (a.width + 12, 0))
        cv = cv.resize((w // 2, h // 2)); cv.save(shot_pg)
    except Exception as e:
        print("compose fail", e)
    print("SHOT=" + shot_pg)

    # 새로고침 유지 — 사주 입력값 저장 · 개미 놀이터 다시 마운트
    await pg.goto(base_url + "?v=4.8.28", wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => setNav('extra')")
    await wait_until(pg, "() => document.querySelectorAll('#v480PlazaSlot .w480-card').length === 3", 12000)
    await pg.wait_for_timeout(600)
    rs = await pg.evaluate("""() => ({ date: (document.querySelector('.w480-sj-form input[name=\"date\"]') || {}).value || '',
      out: !document.querySelector('.w480-sj-out').hidden, sexOn: (document.querySelector('.w480-sj-sex button.on') || {}).innerText || '',
      saved: localStorage.getItem('ml.v480.saju') })""")
    check(f"[{tag}] 새로고침 뒤 사주 입력값(1990-05-15·남) 유지 및 결과 자동 표시",
          rs["date"] == "1990-05-15" and rs["out"] and rs["sexOn"] == "남", rs)

    # ── 5) AI 비서 — Gemini 백업 답변 ─────────────────────────────────────
    await pg.evaluate("() => setNav('home')")
    await wait_until(pg, "() => !!document.querySelector('#v480HomeTopSlot .w480-ai form input')", 12000)
    await pg.evaluate("() => { const el = document.querySelector('#v480HomeTopSlot .w480-ai'); if (el) el.scrollIntoView({ block: 'center' }); }")
    await pg.fill("#v480HomeTopSlot .w480-ai form input", "코스피 지금 어때?")
    await pg.evaluate("() => document.querySelector('#v480HomeTopSlot .w480-ai form button').click()")
    ai_ok = False
    ai = {}
    for _ in range(120):
        ai = await pg.evaluate("""() => { const bs = [...document.querySelectorAll('#v480HomeTopSlot .w480-ai .w480-bub.ai')];
          const last = bs[bs.length - 1]; if (!last) return null;
          const on = last.classList.contains('on');
          return { on, tx: last.innerText.trim(), aiP: !!last.querySelector('.w480-a-ai'), foot: (last.querySelector('.w480-a-foot') || {}).innerText || '' }; }""")
        if ai and (not ai["on"]) and len(ai["tx"]) > 25:
            ai_ok = True
            break
        await pg.wait_for_timeout(250)
    check(f"[{tag}] AI 비서 '코스피 지금 어때?' → 실제 Gemini 백업 답변('쉬는 중' 아님 · AI 본문 표시)",
          ai_ok and ai["aiP"] and ("쉬는 중" not in ai["tx"]) and len(ai["tx"]) > 25, ai and ai["tx"][:180].replace("\n", " / "))
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => { const el = document.querySelector('#v480HomeTopSlot .w480-ai'); if (el) el.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(300)
    shot_ai = os.path.join(OUT, f"v4828-{tag}-ai-gemini.png")
    await pg.screenshot(path=shot_ai)
    print("SHOT=" + shot_ai)

    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    site_errs = [e for e in errs if ("chartlive" in e or "127.0.0.1" in e)]
    print("  console errors:", errs[:6])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-worker", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
        if args.local:
            httpd = serve()
            base = f"http://127.0.0.1:{PORT}/index.html"

            def fetch(name):
                with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
                    return f.read()

            def local_read(name):
                with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
                    return f.read()

            await static_checks(fetch, local_read)
            if not args.skip_worker:
                worker_live_checks()
            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox"])
                await run_browser(b, base, "local")
                await b.close()
        else:
            def fetch(name):
                return http_get(LIVE + name + "?v=4.8.28")[1]

            def local_read(name):
                with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
                    return f.read()

            await static_checks(fetch, local_read)
            if not args.skip_worker:
                worker_live_checks()
            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox"])
                await run_browser(b, LIVE, "live")
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()

    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:12]))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())

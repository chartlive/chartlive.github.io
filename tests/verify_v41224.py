#!/usr/bin/env python3
"""v4.12.24 검수 — AI 증시비서 완전 개편 · 전국 9개 도시 날씨 · 초보자 용어 사전 · Cloudflare 무료 한도 절약

  1) AI 비서(루나·레오): 0ms 전송 UX(즉시 클리어·점 3개·2.5s/6s 문구·■ 취소·자동 1회 재시도·사유+[다시 시도])
     · Intent 라우터(이유/왜/뉴스/전망/비교/일정/일반대화 AI 스킵 금지) · 오탐 차단(ASK_STOP 확장·어미 차단·AC 게이트·코코아 수정)
     · 멀티턴 대화 기억 6턴(sessionStorage ml_ai_hist_v1) · 미국장 23시간 시계 · 실시간 뉴스 RAG(/ai/search · Bing News RSS)
     · Gemini 3.1/3.5 flash-lite 1순위 → Workers AI 폴백 · AI_PROMPT_VER 1.9.30
  2) 🌤️ 전국 9개 도시(서울·부산·대구·창원·인천·광주·대전·울산·제주) 미니 날씨 칩 — 3.5초 페이드 전환 · 탭 → 9개 도시 팝업
  3) 📖 초보자 증시 용어 사전(설정 → 📖 용어 정리) — 24개 용어 · 4분류 · 검색 · 현물 vs 선물 vs CFD 비교표 · ? 도움말 연결
  4) Cloudflare 무료 한도 절약 — Observability 끄기(deploy.py·wrangler.toml) · AI/날씨 KV 0회 · 백그라운드 폴링 일시정지
  5) 공지사항 v4.12.24 · 버전 v4.12.24 · 워커 v1.9.29 / site 4.12.24

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41224.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41224.py --live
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
PORT = 8995

PASS, FAIL, NOTES = [], [], []
IGNORE_AI_BAD = [False]   # /ai/chat 500 가로채기(실패 UX 검증) 중에는 4xx/5xx 카운트 제외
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


def http_get(url, timeout=60, headers=None):
    req = urllib.request.Request(url, headers=headers or {"user-agent": "Mozilla/5.0 (compatible; marketlive-verify)"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def http_json(url, timeout=90, headers=None):
    st, b = http_get(url, timeout=timeout, headers=headers)
    try:
        return st, json.loads(b.decode("utf-8"))
    except Exception:
        return st, {"raw": b[:200].decode("utf-8", "replace")}


def http_post_json(url, body, timeout=90):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"content-type": "application/json", "user-agent": "Mozilla/5.0 (compatible; marketlive-verify)"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, {}


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    w480 = read("v480_widgets.js")
    r483 = read("v483_report.js")
    sw = read("sw.js")
    idx = read("index.html")
    css = read("v480_widgets.css")
    wk = read("worker/index.js")
    dep = read("worker/deploy.py")

    check("[정적] app.js VERSION v4.12.24", "const VERSION = 'v4.12.24';" in app)
    check("[정적] v480_widgets.js VERSION 4.12.24", "const VERSION = '4.12.24';" in w480)
    check("[정적] v483_report.js VERSION 4.12.24", "var VERSION = '4.12.24';" in r483)
    check("[정적] sw.js VERSION ml-v4.12.24 + v4.12.24 주석", "const VERSION = 'ml-v4.12.24';" in sw and "* v4.12.24:" in sw)
    for rel in ("index.html", "en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html", "manifest.json", "manifest.webmanifest"):
        s = read(rel)
        check(f"[정적] {rel} — 4.12.24 버전만(4.12.23 잔재 0)", "4.12.23" not in s and s.count("4.12.24") >= 5, s.count("4.12.24"))

    # ── 워커 v1.9.29
    check("[정적] 워커 /health — v1.9.29 · site 4.12.24 · feats ai/search·weather/kr",
          "v: '1.9.29', site: '4.12.24'" in wk and "'ai/search'" in wk and "'weather/kr'" in wk)
    check("[정적] 워커 AI_PROMPT_VER 1.9.30 · Gemini 1순위 모델 2종(3.1/3.5 flash-lite) · 죽은 모델 제거",
          "const AI_PROMPT_VER = '1.9.30';" in wk and
          "const GEMINI_MODELS = ['gemini-3.1-flash-lite', 'gemini-3.5-flash-lite'];" in wk and
          "gemini-2.5-flash" not in wk.split("const GEMINI_MODELS")[1].split("\n")[0] and
          "gemini-2.0-flash" not in wk)
    check("[정적] 워커 usMarketPhase 23시간(주5일) · 12/7 시행 · 정비 10:00~11:00 KST · 24시간 아님 문구",
          all(x in wk for x in ("function usMarketPhase(ny)", "2026-12-07부터 주 5일 23시간 거래", "정비 휴장", "24시간 거래가 아니다", "오버나이트 20:00~04:00")))
    check("[정적] 워커 멀티턴 history — sanitizeHistory · geminiCall contents history · messages = system+hist+user",
          "function sanitizeHistory(h)" in wk and "const contents = [];" in wk and "].concat(hist).concat(" in wk)
    check("[정적] 워커 뉴스 RAG — bingNewsRss(3.5s 타임아웃) · newsSearch Edge Cache 5분 · /ai/search 라우트",
          all(x in wk for x in ("function bingNewsRss", "setTimeout(() => ctl.abort(), 3500)", "async function newsSearch", "edgePutJson(key, out, 300)", "if (p === '/ai/search')", "bing.com/news/search")))
    check("[정적] 워커 날씨 — /weather/kr · Open-Meteo · 9개 도시(창원 포함) · Edge Cache 30분",
          all(x in wk for x in ("if (p === '/weather/kr')", "api.open-meteo.com/v1/forecast", "['서울', 37.5665, 126.9780]", "['창원', 35.2281, 128.6811]", "['제주', 33.4996, 126.5312]", "edgePutJson(key, out, 1800)")))
    seg = wk.split("async function bingNewsRss")[1].split("async function aiChat")[0]
    check("[정적] 워커 AI/날씨 경로 KV 0회 (newsSearch·krWeather 구간에 KIS_KV·cachedJSON 없음)",
          "KIS_KV" not in seg and "cachedJSON" not in seg and "edgeGetJson" in seg)
    check("[정적] Cloudflare 한도 절약 — deploy.py observability {\"enabled\": False} + worker/wrangler.toml enabled = false",
          '"observability": {"enabled": False}' in dep and os.path.exists(os.path.join(ROOT, "worker/wrangler.toml")) and
          "enabled = false" in read("worker/wrangler.toml"))
    check("[정적] 프론트 백그라운드 폴링 정지 — document.hidden / visibilitychange (날씨 칩 + 기존 앱)",
          "document.hidden" in w480.split("function initKrWeather")[1][:900] and "visibilitychange" in w480.split("function initKrWeather")[1][:1200] and "document.hidden" in app)

    # ── AI 비서 프론트
    check("[정적] 0ms 전송 UX — askRun · AbortController · submitAsk · ■ 취소 · aiSlow · aiErrRate · aiErrNet",
          all(x in w480 for x in ("async function askRun(text, ui)", "new AbortController()", "function submitAsk()", "w480-stop", "aiSlow:", "aiErrRate:", "aiErrNet:", "data-retryq", "aiAnswerInnerHtml")))
    check("[정적] 입력창 즉시 클리어 — submitAsk 안 input.value = '' 가 askRun 호출보다 먼저",
          w480.index("input.value = '';               /* ★ 0ms") < w480.index("askRun(text, ui);", w480.index("function submitAsk()")))
    check("[정적] 3D 홀로그램도 공용 askRun 사용 · lunaAiInput.value='' 즉시",
          "const lunaUi = {" in w480 and "return await askRun(text, lunaUi);" in w480 and "lunaAiInput.value = '';   /* ★ 0ms" in w480)
    check("[정적] Intent 라우터 — RE_WHY_Q·RE_NEWS_Q·RE_OUTLOOK_Q·RE_COMPARE_Q · routeAsk · quoteOnly 유일 스킵",
          all(x in w480 for x in ("RE_WHY_Q", "RE_NEWS_Q", "RE_OUTLOOK_Q", "RE_COMPARE_Q", "function routeAsk(q, t, intent0)", "quoteOnly")))
    check("[정적] 오탐 차단 — ASK_STOP 확장(아니/있었잖아) · ASK_SUFFIX 어미 블랙리스트 · ALIAS_GENERIC · list.length===1 삭제",
          all(x in w480 for x in ("ASK_SUFFIX =", "ASK_TWO_OK", "ALIAS_GENERIC =", "아니요 아니야", "있었잖아", "if (best && best.hit === 3)", "if (best && best.hit === 2 && candOk && preCount <= 2)")) and
          "if (best && list.length === 1) return best;" not in w480)
    check("[정적] app.js 코코아 선물 ko:'카카오' → '코코아' 수정", "id:'cocoa',    ko:'코코아'" in app and "id:'cocoa',    ko:'카카오'" not in app)
    check("[정적] TARGETS 경계 정규식·name 추가·ndx 우선", "name: '나스닥 100'" in w480 and "이더(?!라|니|면|다|며|서)" in w480 and w480.index("key: 'ndx'") < w480.index("key: 'nasdaq'"))
    check("[정적] 멀티턴 기억 — ml_ai_hist_v1 · histLoad/histPush/histClear · /ai/chat body.history + searchQ",
          all(x in w480 for x in ("ml_ai_hist_v1", "function histLoad()", "function histPush(userText, asstText, meta)", "function histClear()", "if (opts.history && opts.history.length) body.history")))
    check("[정적] 뉴스 RAG 트리거·검색어 — buildAskSearchQ · 24시간→23시간 거래 보정 · 끝내기 문구 제거(실시간 팩트)",
          "function buildAskSearchQ(q, tName)" in w480 and "return (isNasdaq ? '나스닥 ' : '') + '23시간 거래';" in w480 and "aiNoAi: ['실시간 팩트'" in w480)
    check("[정적] 조용한 강등 토스트 제거 — app.js mountV480 에 bindAiCooldown 호출 없음", "bindAiCooldown(); } catch" not in app)

    # ── 날씨 칩 + 용어 사전
    check("[정적] index.html — 상태표 wxChip(버튼) · 설정 카드 glossaryBtn", 'id="wxChip"' in idx and 'id="glossaryBtn"' in idx and "📖 용어 정리" in idx)
    check("[정적] CSS — .wxchip(작고 슬림) · 3.5초 페이드(fade) · 9도시 팝업 .wxgrid · 용어 사전 .gloterm/.glocomp",
          all(x in css for x in (".wxchip{", ".wxchip.fade", ".wxgrid", ".gloterm", ".glocomp", ".glosearch")))
    terms = re.findall(r"\{ c: '(price|flow|chart|coin)', n: '", w480)
    check("[정적] 용어 사전 24개(4분류) · 현물 vs 선물 vs CFD 비교표", len(terms) == 24 and "compare: {" in w480 and "'현물', '선물', 'CFD'" in w480)
    check("[정적] ? 도움말 → 📖 용어 사전 보기 연결", "mlHelpGlo" in app and "openGlossary" in app and "mlhelp-glo" in read("styles.css"))

    # ── 공지사항
    m = re.search(r"const NOTICES = \[\s*\{(.{0,1400})", w480, re.S)
    first = m.group(1) if m else ""
    check("[정적] 공지사항 — NOTICE_LATEST '4.12.24' · 맨 위 v4.12.24 4개국어 · 개발 용어 0(KV·워커·API·정규식 없음)",
          "const NOTICE_LATEST = '4.12.24';" in w480 and 'ver: "v4.12.24"' in first and first.count("🤖") >= 4 and
          not any(bad in first for bad in ("워커", "KV", "API", "정규식", "v1.9")))
    check("[정적] README — v4.12.24 절 있음", "v4.12.24" in read("README.md"))


# ══════════════════════════ 라이브 엔드포인트 ══════════════════════════
def endpoint_checks():
    try:
        st, h = http_json(WORKER + "/health")
        check("[워커] /health — v1.9.29 · site 4.12.24 · aiPromptVer 1.9.30 · gemini>=1 · feats ai/search·weather/kr",
              st == 200 and h.get("v") == "1.9.29" and h.get("site") == "4.12.24" and h.get("aiPromptVer") == "1.9.30" and
              (h.get("gemini") or 0) >= 1 and "ai/search" in h.get("feats", []) and "weather/kr" in h.get("feats", []), h)
    except Exception as e:
        check("[워커] /health", False, str(e))

    try:
        st, w = http_json(WORKER + "/weather/kr")
        names = [c.get("name") for c in w.get("cities", [])]
        check("[워커] /weather/kr — ok · 9개 도시 순서(서울·부산·대구·창원·인천·광주·대전·울산·제주) · 기온 숫자 · Open-Meteo",
              st == 200 and w.get("ok") is True and names == ["서울", "부산", "대구", "창원", "인천", "광주", "대전", "울산", "제주"] and
              all(isinstance(c.get("temp"), (int, float)) for c in w.get("cities", [])) and all(c.get("emoji") for c in w.get("cities", [])),
              [f"{c.get('name')} {c.get('temp')}° {c.get('txt')}" for c in w.get("cities", [])][:9])
        note("날씨 9도시", ", ".join(f"{c.get('name')} {c.get('temp')}°" for c in w.get("cities", [])))
        hit = False
        for _ in range(3):
            st2, w2 = http_json(WORKER + "/weather/kr")
            if st2 == 200 and w2.get("cached") is True:
                hit = True; break
        check("[워커] /weather/kr 재호출 = Edge Cache 히트(cached)", hit)
    except Exception as e:
        check("[워커] /weather/kr", False, str(e))

    try:
        q = urllib.parse.quote("온도파이낸스 하락")
        st, n = http_json(WORKER + "/ai/search?q=" + q + "&limit=5")
        items = n.get("items", [])
        check("[워커] /ai/search — Bing News RSS 1~5건 · 제목·날짜(YYYY-MM-DD)·출처 · 5분 Edge Cache",
              st == 200 and n.get("ok") is True and 1 <= len(items) <= 5 and n.get("src") == "bing" and
              all(x.get("title") and re.match(r"\d{4}-\d{2}-\d{2}$", x.get("date", "")) and x.get("source") for x in items) and
              any(("온도" in x.get("title", "")) for x in items), [(x.get("date"), x.get("source"), x.get("title", "")[:40]) for x in items[:3]])
        hit = False
        for _ in range(3):
            st2, n2 = http_json(WORKER + "/ai/search?q=" + q + "&limit=5")
            if st2 == 200 and n2.get("cached") is True:
                hit = True; break
        check("[워커] /ai/search 재호출 = 캐시 히트(cached) · KV 0회 경로", hit)
        st3, n3 = http_json(WORKER + "/ai/search?q=")
        check("[워커] /ai/search q 없음 → 400", st3 == 400 and n3.get("ok") is False)
    except Exception as e:
        check("[워커] /ai/search", False, str(e))

    try:
        st, r = http_post_json(WORKER + "/ai/chat", {
            "query": "온도파이낸스 하락이유 알려줘", "lang": "ko", "searchQ": "온도파이낸스 하락",
            "contextData": {"종목": {"이름": "온도파이낸스", "코드": "ONDO", "시장": "COIN"}, "시세": {"현재가": "213.00원", "등락률": "-17.12%"}},
        })
        t = r.get("text") or ""
        check("[워커] /ai/chat RAG — Gemini 3.1/3.5 flash-lite · 뉴스 근거(경영권 분쟁·상속세·법원) 인용 · 근거 출처 줄 · news 5건",
              st == 200 and r.get("ok") is True and str(r.get("model", "")).startswith("gemini:gemini-3.") and
              any(k in t for k in ("경영권", "분쟁")) and any(k in t for k in ("상속", "법원", "창업자")) and "근거" in t and
              len(r.get("news", [])) >= 1, {"model": r.get("model"), "ms": r.get("ms"), "news": len(r.get("news", [])), "head": t[:120]})
    except Exception as e:
        check("[워커] /ai/chat RAG", False, str(e))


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
                                    "ERR_", "THREE.WebGLProgram", "Shader Error", "upbit.com", "youtube")):
                return
            errs.append("console:" + t)
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", on_console)

    def on_resp(r):
        if IGNORE_AI_BAD[0] and "/ai/chat" in r.url:
            return
        if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url or "workers.dev" in r.url):
            bad.append((r.status, r.url))
    pg.on("response", on_resp)


async def open_home(pg, base):
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.24'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(2500)
    await dismiss_transient(pg)
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} const m = document.querySelector('#main'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); }")
    await pg.wait_for_timeout(800)
    await dismiss_transient(pg)
    return await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")


ROUTER_JS = r"""() => {
  const t = ML_V480._test;
  const mt = (q) => t.matchTarget(q);
  const r = (q) => { const tg = mt(q); return t.routeAsk(q, tg, t.askIntent(q)); };
  return {
    quoteSamsung: r('삼성전자 현재가'),
    samsungHow: r('삼성전자 어때?'),
    ondoWhy: r('온도파이낸스 하락이유 알려줘'),
    nasdaq100: (mt('나스닥 100 어때?') || {}).code || '',
    nasdaq: (mt('나스닥 이제 24시간이야?') || {}).code || '',
    candAni: t.askCandidates('아니 거래시간 바뀐다는 이야기 있었잖아'),
    candGeugeo: t.askCandidates('그거 좋아 보이더라'),
    candUri: t.askCandidates('우리 오늘 뭐 먹지?'),
    candBirthday: t.askCandidates('생일 선물 뭐가 좋아?'),
    intentBirthday: t.askIntent('생일 선물 뭐가 좋아?'),
    intentUri: t.askIntent('우리 오늘 뭐 먹지?'),
    intentUrgent: t.askIntent('카카오 어때?'),
    routeBirthday: r('생일 선물 뭐가 좋아?'),
    routeGeugeo: r('그거 좋아 보이더라'),
    searchQ24: t.buildAskSearchQ('나스닥 이제 24시간이야?', '나스닥'),
    searchQOndo: t.buildAskSearchQ('온도파이낸스 하락이유 알려줘', '온도파이낸스'),
    newsWanted: t.needNewsFor('온도파이낸스 하락이유 알려줘', null),
    glossaryCount: ML_V480.GLOSSARY.terms.length,
  };
}"""


WEATHER_JS = r"""() => {
  const c = document.getElementById('wxChip');
  if (!c) return { miss: true };
  const r = c.getBoundingClientRect();
  const sb = document.getElementById('statusBar').getBoundingClientRect();
  const stx = document.getElementById('statusText').getBoundingClientRect();
  const scd = document.getElementById('countdown').getBoundingClientRect();
  return { hidden: c.hidden, txt: c.innerText.replace(/\n/g, ' '), w: r.width, h: r.height,
    l: r.left, r: r.right, top: r.top, bottom: r.bottom, sbL: sb.left, sbR: sb.right, sbT: sb.top, sbB: sb.bottom,
    stxR: stx.right, scdL: scd.left, overlap: (r.left < stx.right - 0.5) || (r.right > scd.left + 0.5),
    inBar: r.top >= sb.top - 1 && r.bottom <= sb.bottom + 2, lines: Math.round(r.height) };
}"""


async def weather_checks(pg, tag, is_live):
    wx = await pg.evaluate(WEATHER_JS)
    check(f"[{tag}] 🌤️ 미니 날씨 칩 — 보임 · 작음(높이≤26px) · 상태표 줄 안 · 옆 글자와 겹침 0",
          (not wx.get("miss")) and not wx.get("hidden") and wx["w"] > 30 and wx["h"] <= 26 and wx["inBar"] and not wx["overlap"],
          {k: wx.get(k) for k in ("txt", "w", "h", "l", "r", "stxR", "scdL", "overlap", "inBar")})
    t1 = wx.get("txt", "")
    await pg.wait_for_timeout(4200)
    t2 = (await pg.evaluate(WEATHER_JS)).get("txt", "")
    check(f"[{tag}] 날씨 칩 3.5초 페이드 전환 — 도시 변경", bool(t2) and t2 != t1, f"{t1} → {t2}")
    await pg.click("#wxChip")
    await pg.wait_for_timeout(700)
    cells = await pg.evaluate("() => Array.from(document.querySelectorAll('#wxGrid .wxcell')).map(e => e.innerText.replace(/\\n/g, ' '))")
    names = [c.split(" ")[1] if len(c.split(" ")) > 1 else c for c in cells]
    joined = " | ".join(cells)
    check(f"[{tag}] 날씨 팝업 — 9개 도시(서울·부산·대구·창원·인천·광주·대전·울산·제주) · 창원 포함 · 현재 기온",
          len(cells) == 9 and all(n in joined for n in ("서울", "부산", "대구", "창원", "인천", "광주", "대전", "울산", "제주")) and "°" in joined, cells)
    if is_live:
        await shot(pg, os.path.join(OUT, "v41224-live-weather-modal.png"))
    else:
        await shot(pg, os.path.join(OUT, "v41224-local-weather-modal.png"))
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(250)


async def glossary_checks(pg, tag, is_live):
    await pg.evaluate("() => { try { setNav('tools'); } catch (_) {} }")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { const b = document.getElementById('glossaryBtn'); if (b) { b.scrollIntoView({ block: 'center' }); b.click(); } }")
    await pg.wait_for_timeout(600)
    g = await pg.evaluate("""() => ({
      open: !!document.getElementById('mlGloModal'),
      terms: document.querySelectorAll('#gloList .gloterm').length,
      tabs: document.querySelectorAll('#gloTabs button').length,
      rows: document.querySelectorAll('.glocomp tbody tr').length,
      compText: (document.querySelector('.glocomp') || {}).innerText || '',
      first: Array.from(document.querySelectorAll('#gloList .gloterm b')).slice(0, 3).map(e => e.textContent),
    })""")
    check(f"[{tag}] 설정 → 📖 용어 정리 — 24개 용어 · 5탭(전체+4분류) · 현물 vs 선물 vs CFD 비교표",
          g["open"] and g["terms"] == 24 and g["tabs"] == 5 and g["rows"] == 5 and all(k in g["compText"] for k in ("현물", "선물", "CFD", "레버리지")), g)
    await pg.fill("#gloSearch", "CFD")
    await pg.wait_for_timeout(250)
    s1 = await pg.evaluate("() => Array.from(document.querySelectorAll('#gloList .gloterm b')).map(e => e.textContent)")
    await pg.fill("#gloSearch", "김프")
    await pg.wait_for_timeout(250)
    s2 = await pg.evaluate("() => Array.from(document.querySelectorAll('#gloList .gloterm b')).map(e => e.textContent)")
    check(f"[{tag}] 용어 검색 필터 — 'CFD' → CFD 1건 · '김프' → 김치프리미엄(김프/역프)", s1 == ["CFD"] and len(s2) == 1 and "김프" in s2[0], {"CFD": s1, "김프": s2})
    await pg.click("#gloTabs button[data-gcat=coin]")
    await pg.fill("#gloSearch", "")
    await pg.wait_for_timeout(250)
    c = await pg.evaluate("() => Array.from(document.querySelectorAll('#gloList .gloterm')).map(e => e.getAttribute('data-cat'))")
    check(f"[{tag}] 용어 분류 탭 — 코인·파생 7개", len(c) == 7 and all(x == "coin" for x in c), len(c))
    await pg.click("#gloTabs button[data-gcat=all]")
    await pg.wait_for_timeout(250)
    if is_live:
        await shot(pg, os.path.join(OUT, "v41224-live-glossary.png"))
    else:
        await shot(pg, os.path.join(OUT, "v41224-local-glossary.png"))
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(250)
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} }")
    await pg.wait_for_timeout(400)


BUBBLES_JS = "() => { const b = Array.from(document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub')); const ai = b.filter(x => x.classList.contains('ai')); const l = ai[ai.length-1]; return { n: b.length, me: b[b.length-2] ? b[b.length-2].innerText : '', ai: l ? l.innerText : '', html: l ? l.innerHTML : '', busy: !!document.querySelector('#v480HomeTopSlot .w480-form button.w480-stop') }; }"


async def wait_idle(pg, timeout=30000):
    await pg.wait_for_function("() => { const ai = document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub.ai'); const btn = document.querySelector('#v480HomeTopSlot .w480-form button'); return ai.length > 0 && btn && !btn.classList.contains('w480-stop'); }", timeout=timeout)
    await pg.wait_for_timeout(350)


async def type_and_submit(pg, q):
    await pg.evaluate("(q) => { const i = document.querySelector('#v480HomeTopSlot .w480-form input'); i.value = q; i.dispatchEvent(new Event('input', { bubbles: true })); }", q)
    await pg.click('#v480HomeTopSlot .w480-form button')


async def ux_checks(pg, tag, live_mode=False):
    """0ms 클리어 · ■ 취소 · 실패(500) 자동 1회 재시도 → 사유+[다시 시도] → 클릭 성공 — /ai/chat 가로채기로 결정적 검증"""
    state = {"mode": "delay"}
    async def handler(route):
        if state["mode"] == "delay":
            await asyncio.sleep(2.5)
            try:
                await route.fulfill(status=500, content_type="application/json", body=json.dumps({"ok": False, "code": "ai", "error": "test"}))
            except Exception:
                pass
        elif state["mode"] == "fail":
            await route.fulfill(status=500, content_type="application/json", body=json.dumps({"ok": False, "code": "ai", "error": "test"}))
        else:
            await route.continue_()
    IGNORE_AI_BAD[0] = True
    await pg.route("**/ai/chat", handler)

    # 1) 0ms 클리어 + ■ 취소
    await pg.evaluate("() => { const l = document.querySelector('#v480HomeTopSlot .w480-log'); if (l) l.innerHTML = ''; }")
    clr = await pg.evaluate("""() => { const i = document.querySelector('#v480HomeTopSlot .w480-form input'); const btn = document.querySelector('#v480HomeTopSlot .w480-form button'); i.value = '코스피 오늘 어때?'; const t = performance.now(); btn.click(); return { ms: performance.now() - t, val: i.value, btn: btn.textContent }; }""")
    check(f"[{tag}] ⚡ 전송 클릭 직후(50ms 이내) 입력창 클리어 · 버튼 ■(취소)", clr["ms"] <= 50 and clr["val"] == "" and clr["btn"] == "■", clr)
    await pg.wait_for_timeout(250)
    b1 = await pg.evaluate(BUBBLES_JS)
    check(f"[{tag}] 내 말풍선 + 타이핑 점 3개 즉시 표시", b1["me"].strip() == "코스피 오늘 어때?" and ("w480-dots" in b1["html"] or "분석 중" in b1["ai"]), {"me": b1["me"], "ai": b1["ai"][:40]})
    await pg.click('#v480HomeTopSlot .w480-form button')   # ■ 취소
    await wait_idle(pg, 15000)
    b2 = await pg.evaluate(BUBBLES_JS)
    check(f"[{tag}] ■ 취소 → '중지했어요' 말풍선 + [다시 시도] 버튼", "중지했어요" in b2["ai"] and "다시 시도" in b2["ai"], b2["ai"][:120])

    # 2) 실패(500) → 자동 재시도 1회 → 사유 + [다시 시도]
    state["mode"] = "fail"
    await pg.evaluate("() => { const l = document.querySelector('#v480HomeTopSlot .w480-log'); if (l) l.innerHTML = ''; }")
    await type_and_submit(pg, "오늘 주요 일정")
    await wait_idle(pg, 30000)
    await pg.wait_for_timeout(1200)
    b3 = await pg.evaluate(BUBBLES_JS)
    check(f"[{tag}] AI 실패 → 사유 한 줄 + [다시 시도] 버튼 + 숨김 없는 실패 표시(팩트/일정 카드 유지)",
          "다시 시도" in b3["ai"] and ("AI가 잠깐 쉬는 중" in b3["ai"] or "응답이 늦어" in b3["ai"]) and ("일정" in b3["ai"] or "경제지표" in b3["ai"] or "오늘" in b3["ai"]),
          b3["ai"][:160])
    # 3) 다시 시도 클릭 → 실제 워커 호출 성공
    state["mode"] = "pass"
    await pg.click('#v480HomeTopSlot .w480-log .w480-bub.ai:last-child [data-retryq]')
    await wait_idle(pg, 30000)
    await pg.wait_for_timeout(600)
    b4 = await pg.evaluate(BUBBLES_JS)
    ok_retry = ("다시 시도" not in b4["ai"]) and ("AI" in b4["ai"] or "일정" in b4["ai"]) and ("AI가 잠깐 쉬는 중" not in b4["ai"])
    check(f"[{tag}] [다시 시도] 클릭 → 같은 질문 재전송 → 정상 답변(실패 문구 사라짐)", ok_retry, b4["ai"][:200])
    await pg.unroute("**/ai/chat", handler)
    IGNORE_AI_BAD[0] = False
    note(f"{tag} 재시도 응답", b4["ai"][:120].replace("\n", " "))


async def quote_only_check(pg, tag):
    await pg.evaluate("() => { const l = document.querySelector('#v480HomeTopSlot .w480-log'); if (l) l.innerHTML = ''; }")
    t0 = time.time()
    await type_and_submit(pg, "삼성전자 현재가")
    await wait_idle(pg, 20000)
    dt = time.time() - t0
    b = await pg.evaluate(BUBBLES_JS)
    ok = ("RSI(14)" in b["ai"]) and ("왜?" in b["ai"]) and ("전망은?" in b["ai"]) and ("실시간 팩트" in b["ai"]) and not b["busy"]
    check(f"[{tag}] 단순 현재가 단답('삼성전자 현재가') → 초고속 팩트 카드 + '왜?'·'전망은?' 칩 ({dt:.1f}s)",
          ok and dt <= 8.0, {"dt": round(dt, 2), "ai": b["ai"][:160]})


async def ai_live_qa(pg, tag, is_live):
    """라이브 실전 QA 5건 — 워커 IP 쿨타임 10초를 지켜 가며 질문"""
    await pg.evaluate("() => { const l = document.querySelector('#v480HomeTopSlot .w480-log'); if (l) l.innerHTML = ''; try { ML_V480._test.histClear(); } catch (_) {} }")
    q = await pg.wait_for_timeout(10500)

    # 1) 온도파이낸스 하락 이유
    await type_and_submit(pg, "온도파이낸스 하락이유 알려줘")
    await wait_idle(pg, 28000)
    await pg.wait_for_timeout(400)
    b = await pg.evaluate(BUBBLES_JS)
    ok1 = any(k in b["ai"] for k in ("경영권", "분쟁")) and any(k in b["ai"] for k in ("상속", "법원", "창업자")) and ("근거" in b["ai"] or "📰" in b["ai"]) and "AI 없이" not in b["ai"]
    check(f"[{tag}] QA1 '온도파이낸스 하락이유 알려줘' → 실제 뉴스 근거(경영권 분쟁·상속세·법원)로 이유 설명 · AI 없이 0%", ok1, b["ai"][:220])
    note(f"{tag} QA1 답변", b["ai"][:160].replace("\n", " "))
    if is_live:
        await shot(pg, os.path.join(OUT, "v41224-live-ai-ondo.png"))
    else:
        await shot(pg, os.path.join(OUT, "v41224-local-ai-ondo.png"))

    # 2) 멀티턴 — 나스닥 24시간? → 아니 거래시간 바뀐다는 이야기 있었잖아
    await pg.wait_for_timeout(10500)
    await type_and_submit(pg, "나스닥 이제 24시간이야?")
    await wait_idle(pg, 28000)
    b2 = await pg.evaluate(BUBBLES_JS)
    ok2 = ("23시간" in b2["ai"]) and any(k in b2["ai"] for k in ("12월 7일", "12월 7", "12/7", "7일부터", "12-07")) and ("24시간" in b2["ai"])
    check(f"[{tag}] QA2 '나스닥 이제 24시간이야?' → 23시간(주5일)·12/7 시행 정확 답변", ok2, b2["ai"][:220])
    await pg.wait_for_timeout(10500)
    await type_and_submit(pg, "아니 거래시간 바뀐다는 이야기 있었잖아")
    await wait_idle(pg, 28000)
    await pg.wait_for_timeout(400)
    b3 = await pg.evaluate(BUBBLES_JS)
    no_anik = ("ANIK" not in b3["ai"]) and ("아니카" not in b3["ai"]) and ("ANIK" not in b3["html"])
    ok3 = ("23시간" in b3["ai"]) and no_anik
    card_line = await pg.evaluate("() => { const l = document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub.ai'); const e = l[l.length-1]; const t = e.querySelector('.w480-a-top'); return t ? t.innerText.replace(/\\n/g, ' ') : ''; }")
    check(f"[{tag}] QA3 (2턴) '아니 거래시간 바뀐다는 이야기 있었잖아' → 23시간 거래 이어서 답변 · ANIK 오탐 0건",
          ok3 and ("나스닥" in (card_line + b3["ai"])), {"card": card_line, "ai": b3["ai"][:180]})
    hist = await pg.evaluate("() => { try { return ML_V480._test.histLoad().length; } catch (_) { return 0; } }")
    check(f"[{tag}] 멀티턴 대화 기억 — sessionStorage ml_ai_hist_v1 에 6턴 이내 누적", 4 <= hist <= 12, hist)
    if is_live:
        await shot(pg, os.path.join(OUT, "v41224-live-ai-multiturn.png"))
    else:
        await shot(pg, os.path.join(OUT, "v41224-local-ai-multiturn.png"))

    # 3) 카카오 → 코코아 선물 오탐 0
    await pg.wait_for_timeout(10500)
    await type_and_submit(pg, "카카오 어때?")
    await wait_idle(pg, 28000)
    b4 = await pg.evaluate(BUBBLES_JS)
    ok4 = ("카카오" in b4["ai"]) and ("코코아" not in b4["ai"]) and ("035720" in b4["ai"]) and ("CC" not in (b4["ai"][:60]))
    check(f"[{tag}] QA4 '카카오 어때?' → 카카오(035720)만 · 코코아 선물 오탐 0건", ok4, b4["ai"][:160])

    # 4) 우리 오늘 뭐 먹지? → 우리금융 오탐 0
    await pg.wait_for_timeout(10500)
    await type_and_submit(pg, "우리 오늘 뭐 먹지?")
    await wait_idle(pg, 28000)
    b5 = await pg.evaluate(BUBBLES_JS)
    ok5 = ("우리금융" not in b5["ai"]) and ("우리금융" not in b5["html"]) and any(k in b5["ai"] for k in ("점심", "저녁", "메뉴", "먹", "추천", "찌개", "밥", "면")) and ("AI" in b5["ai"])
    check(f"[{tag}] QA5 '우리 오늘 뭐 먹지?' → 우리금융지주 오탐 0건 · 일반 답변", ok5, b5["ai"][:180])


async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                              user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}·모바일] 390×844 로드 — VERSION v4.12.24 · JS 예외 0", ver == "v4.12.24" and not errs, {"ver": ver, "errs": errs[:3]})

    rt = await pg.evaluate(ROUTER_JS)
    check(f"[{tag}·모바일] 라우터 — '삼성전자 현재가'만 스킵(quoteOnly) · '어때?'·이유·일반대화는 AI 호출",
          rt["quoteSamsung"]["quoteOnly"] is True and rt["samsungHow"]["quoteOnly"] is False and rt["ondoWhy"]["intent"] == "explain", rt["quoteSamsung"])
    check(f"[{tag}·모바일] TARGETS — '나스닥 100'=^NDX(ndx 우선) · '나스닥'=^IXIC", rt["nasdaq100"] == "^NDX" and rt["nasdaq"] == "^IXIC", (rt["nasdaq100"], rt["nasdaq"]))
    check(f"[{tag}·모바일] 오탐 차단 — '아니…있었잖아' 후보 0~1개(불용어·어미 제거)·'그거 좋아 보이더라' 0개·'우리 오늘 뭐 먹지?' 0개 · 우리금융 0",
          len(rt["candAni"]) <= 1 and all(c not in ("아니", "이야기", "바뀐다는", "있었잖아") and not c.endswith(("다는", "잖아")) for c in rt["candAni"]) and
          rt["candGeugeo"] == [] and rt["candUri"] == [] and rt["intentBirthday"] == "general" and rt["intentUri"] == "general" and
          rt["routeBirthday"]["intent"] == "general" and rt["routeGeugeo"]["intent"] == "general", rt["candAni"])
    check(f"[{tag}·모바일] 뉴스 검색어 보정 — 24시간→'나스닥 23시간 거래' · 온도파이낸스→'온도파이낸스 하락'",
          rt["searchQ24"] == "나스닥 23시간 거래" and "온도파이낸스" in rt["searchQOndo"] and "하락" in rt["searchQOndo"], (rt["searchQ24"], rt["searchQOndo"]))
    check(f"[{tag}·모바일] 용어 사전 데이터 24개", rt["glossaryCount"] == 24, rt["glossaryCount"])

    await weather_checks(pg, tag + "·모바일", is_live)
    if is_live:
        await dismiss_transient(pg)
        await shot(pg, os.path.join(OUT, "v41224-live-home-weather-mob.png"))
    else:
        await shot(pg, os.path.join(OUT, "v41224-local-home-weather-mob.png"))

    await glossary_checks(pg, tag + "·모바일", is_live)

    await quote_only_check(pg, tag + "·모바일")
    await ux_checks(pg, tag + "·모바일", live_mode=is_live)

    if is_live:
        await ai_live_qa(pg, tag + "·모바일", is_live)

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
    check(f"[{tag}·PC] 1280×800 로드 — VERSION v4.12.24", ver == "v4.12.24", ver)
    wx = await pg.evaluate(WEATHER_JS)
    check(f"[{tag}·PC] 🌤️ 날씨 칩 — 상태표 오른쪽 안착 · 겹침 0", (not wx.get("miss")) and not wx.get("hidden") and wx["inBar"] and not wx["overlap"], {k: wx.get(k) for k in ("txt", "w", "overlap")})
    hd = await pg.evaluate("""() => {
      const ids = ['langBtn', 'alertBtn', 'searchBtn', 'capBtn', 'refreshBtn'];
      const out = ids.map(id => { const e = document.getElementById(id); if (!e) return { id, miss: true }; const r = e.getBoundingClientRect(); return { id, l: r.left, r: r.right, vis: r.width > 0 }; });
      const s = out.slice().sort((a, b) => a.l - b.l); let overlap = 0;
      for (let i = 1; i < s.length; i++) if (s[i].vis && s[i - 1].vis && s[i].l < s[i - 1].r - 0.5) overlap++;
      return { overlap, outOfView: out.filter(x => x.vis && x.r > window.innerWidth + 0.5).length, noticeBtn: !!document.getElementById('noticeBtn') };
    }""")
    check(f"[{tag}·PC] 헤더 도구 버튼 정렬·겹침 0 · 확성기 없음", hd["overlap"] == 0 and hd["outOfView"] == 0 and not hd["noticeBtn"], hd)
    await pg.click("#wxChip")
    await pg.wait_for_timeout(500)
    cells = await pg.evaluate("() => document.querySelectorAll('#wxGrid .wxcell').length")
    check(f"[{tag}·PC] 날씨 팝업 9개 도시", cells == 9, cells)
    await shot(pg, os.path.join(OUT, f"v41224-{'live' if is_live else 'local'}-home-pc.png"))
    await pg.keyboard.press("Escape")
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

    print(f"\n===== v4.12.24 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if NOTES:
        print("NOTES:")
        for n in NOTES:
            print("  *", n)
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41224-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "notes": NOTES, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

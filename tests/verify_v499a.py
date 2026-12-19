#!/usr/bin/env python3
"""v4.9.9a 검수 — 🔌 OKX 브라우저 직결 · 📲 홈 상단 앱 설치 배너 · 🔔 알림 권한 먹통/문구 수정

  · 정적: 버전(v4.9.9a) · OKX 직결 코드(티커·캔들·타임아웃 3.5초·Gate 전용 6종) · 출처 표기
          · 홈 상단 #hInstWrap 배너(4개국어·7일 쿨다운·10초 가이드 모달·beforeinstallprompt)
          · 알림 권한 requestPermission(콜백+Promise·3초 타임아웃) · 문구 '허용 전 (버튼을 눌러 켜세요)'
  · 브라우저 라이브(390×844 모바일 · 1440×900 PC):
      홈 상단 배너 노출 → 앱 설치 클릭 → 10초 가이드 모달(탭 전환) → 닫기 · ✕ 7일 쿨다운 · standalone 자동 숨김
      → beforeinstallprompt 즉시 prompt() 호출 · 해외 추정가 OKX 직결(타일 ex·출처 요약·캐시)
      → 금(XAU)·삼성전자(005930) OKX 직결 차트 · 나스닥100(NAS100) Gate 폴백 차트 · 캡처 카드 출처
      → 알림 설정 모달 '허용 전 (버튼을 눌러 켜세요)' → 버튼 클릭 '요청 중…' → 3초 타임아웃 → 토스트+3단계 안내 펼침
      → JS 예외 0 · 콘솔 에러 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499a.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499a.py            # 라이브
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

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8894

PASS, FAIL = [], []
T0 = time.time()

KR_CODES = ["005930", "000660", "005380", "009150", "035420", "066570", "KR200", "EWY", "CSOPSAMSUNG2L", "CSOPSKHYNIX2L"]
IDX_CODES = ["NAS100", "SPX500", "QQQ", "SPY", "TQQQ", "SQQQ", "TLT"]
CMD_CODES = ["XAU", "XAG", "CL", "NG"]
US_CODES = ["NVDA", "TSLA", "AAPL", "MSFT", "AMZN", "GOOGL", "META", "AMD", "AVGO", "MU", "TSM", "PLTR", "COIN", "MSTR", "IONQ", "ORCL", "CPNG"]
FX_CODES = ["EURUSD", "GBPUSD"]
ALL_CODES = KR_CODES + IDX_CODES + CMD_CODES + US_CODES + FX_CODES
GATE_ONLY = ["009150", "NAS100", "SPX500", "CPNG", "EURUSD", "GBPUSD"]
OKX_CODES = [c for c in ALL_CODES if c not in GATE_ONLY]


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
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


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(n):
        with open(os.path.join(ROOT, n), encoding="utf-8") as f:
            return f.read()
    js, css, idx, sw, w480 = rd("app.js"), rd("styles.css"), rd("index.html"), rd("sw.js"), rd("v480_widgets.js")

    check("버전 — app.js v4.9.9a · v480_widgets 4.9.9a · sw.js ml-v4.9.9a · index.html ?v=4.9.9a (15곳, 4.9.9 구버전 없음)",
          "const VERSION = 'v4.9.9a';" in js and "const VERSION = '4.9.9a';" in w480
          and "const VERSION = 'ml-v4.9.9a';" in sw and idx.count("?v=4.9.9a") >= 15
          and not re.search(r"\?v=4\.9\.9(?!a)", idx))

    # 1) OKX 직결
    check("OKX 직결 — 티커 1방(tickers?instType=SWAP) · 캔들 1방(candles?instId=…&limit=300) · 타임아웃 3.5초 · AbortController",
          "https://www.okx.com/api/v5/market/tickers?instType=SWAP" in js
          and "https://www.okx.com/api/v5/market/candles?instId=" in js and "&limit=300" in js
          and "3500" in js and "AbortController" in js and "async function ovOkxTickers" in js
          and "async function ovOkxCandles" in js)
    check("OKX 직결 — Gate 전용 6종(009150·NAS100·SPX500·CPNG·EURUSD·GBPUSD) 제외 · 국내 sym 매핑(SAMSUNG·SKHYNIX·HYUNDAI·LGELECTRONICS …)",
          "const OV_GATE_ONLY = ['009150', 'NAS100', 'SPX500', 'CPNG', 'EURUSD', 'GBPUSD'];" in js
          and "'005930': 'SAMSUNG', '000660': 'SKHYNIX', '005380': 'HYUNDAI'" in js
          and "'009150': 'SAMSUNGEM'" in js and "'066570': 'LGELECTRONICS'" in js)
    check("OKX 직결 — applyOvOkx: 원화 환산(×usdkrw) · 국내 종가 기준 등락 유지 · 해외 sodUtc0(UTC 0시) · src:'OKX' · 실패 시 워커 폴백 유지",
          "function applyOvOkx(m)" in js and "price = Math.round(e.last * fx);" in js
          and "if (isKr && prevRaw > 0)" in js and "row.basis = 'utc0';" in js
          and "row.ex = 'OKX';" in js and "ovOkxTickers().catch(() => null)" in js
          and "if (my !== OV.seq) return OV.items;" in js)
    check("OKX 직결 — 캔들 KR200·지수·달러·환율은 환율 미적용(×1), 국내 주식·ETF(원화)만 ×usdkrw · exchange:'OKX' · 실패 시 /kr/overseas-candles 폴백",
          "const mul = unit === 'krw' ? fx : 1;" in js and "exchange: 'OKX', source: 'direct'" in js
          and "j = await mlApiJSON('/kr/overseas-candles?id=' + encodeURIComponent(it.key) + '&tf=' + apiTf, 15000);" in js
          and "if (!OV_GATE_ONLY.includes(String(it.key || '').toUpperCase()))" in js)
    check("출처 표기 — ovSrcSummary(OKX · Gate · KuCoin) · 카드 부제·캡처 카드 부제에 '출처 {s}' 4개국어 · 타일 ex 배지",
          "function ovSrcSummary()" in js and "srcLbl: '출처 {s}'" in js and "srcLbl: 'source {s}'" in js
          and "srcLbl: '来源 {s}'" in js and "srcLbl: '出典 {s}'" in js
          and js.count("srcSum ? ovS('srcLbl', { s: srcSum }) : ''") >= 2)

    # 2) 홈 상단 앱 설치 배너
    check("앱 설치 배너 — #view-home 맨 위 #hInstWrap (v480HomeTopSlot·리포트 카드 위) · 4개국어 INST_SAY",
          '<div class="instb" id="hInstWrap" hidden></div>' in idx
          and idx.index('id="hInstWrap"') < idx.index('id="v480HomeTopSlot"')
          and "const INST_SAY = {" in js and "installBannerPaint" in js and "data-instgo" in js and "data-instx" in js)
    check("앱 설치 배너 — standalone 자동 숨김 · ✕ 7일 쿨다운(ml.install.banner.cd.1) · 10초 설치 가이드 모달 · beforeinstallprompt 즉시 prompt()",
          "if (isStandalone() || instCooling()) { host.hidden = true;" in js
          and "ml.install.banner.cd.1" in js and "Date.now() + 7 * 24 * 3600 * 1000" in js
          and "openInstallGuide" in js and "closeInstallGuide" in js and "setTimeout(closeInstallGuide, 10000)" in js
          and "if (bip && bip.prompt) {" in js and "bip.prompt();" in js)
    check("앱 설치 가이드 모달 — 아이폰 공유(↗)→홈 화면에 추가 · 삼성 인터넷 하단 메뉴(≡)→현재 페이지 추가→홈 화면 · 크롬 ⋮ · 4개국어",
          "gIphone2: '홈 화면에 추가 선택'" in js and "gSamsung2: '현재 페이지 추가 → 홈 화면'" in js
          and "gChrome2: '홈 화면에 추가 · 앱 설치 선택'" in js and "instg-back" in css and "instg-modal" in css
          and ".instb-in{" in css and "linear-gradient(135deg,#f7cf5c,#e0a32c)" in css)

    # 3) 알림 권한
    check("알림 권한 — 문구 alDefault '허용 전 (버튼을 눌러 켜세요)' 4개국어 · alDefaultToast · alAsking 4개국어",
          "alDefault: ['허용 전 (버튼을 눌러 켜세요)', 'Not enabled yet (tap to allow)', '尚未开启（点击允许）', '未設定（タップして許可）']" in w480
          and "alDefaultToast: ['브라우저가 알림 창을 열지 않았어요." in w480
          and "alAsking: ['요청 중…', 'Asking…', '请求中…', '確認中…']" in w480
          and "alDefault: ['아직 허용 안 됨'" not in w480)
    check("알림 권한 — requestPermission 콜백+Promise 동시 호환 · 3초 타임아웃 · granted/denied/default/unsupported 분기 분리 · '요청 중…' 피드백",
          "ret = N.requestPermission((v) => finish(v));" in w480 and "typeof ret.then === 'function'" in w480
          and "setTimeout(() => finish('default'), 3000)" in w480
          and "r === 'unsupported'" in w480 and "else {\n        const fix = root.querySelector('.w480-al-fix');\n        if (fix) fix.hidden = false;\n        toast(T('alDefaultToast'), { ms: 6000 });" in w480
          and "pbtn.textContent = T('alAsking');" in w480)


# ══════════════════════════════════════════════════════════════════════
# B) 브라우저 검사
# ══════════════════════════════════════════════════════════════════════
CARD_STATE = """() => {
  const w = document.querySelector('#hOvWrap');
  const q = (s) => { const e = w && w.querySelector(s); return e ? e.textContent.replace(/\\s+/g, ' ').trim() : null; };
  const tiles = w ? [...w.querySelectorAll('.ov-t')] : [];
  return {
    n: (typeof OV !== 'undefined' && OV.items) ? OV.items.length : 0,
    sub: q('.ov-sub'), tiles: tiles.map((b) => b.dataset.ovopen),
    ex: tiles.map((b) => ((b.querySelector('.ov-n em') || {}).textContent || '').trim()),
    prices: tiles.map((b) => ((b.querySelector('.ov-k') || {}).textContent || '').trim()),
    pcts: tiles.map((b) => ((b.querySelector('.ov-p') || {}).textContent || '').trim()),
    ls: (() => { try { const c = JSON.parse(localStorage.getItem('ml.ov.cache.2') || 'null'); return c ? c.items.map((x) => x.code + ':' + x.ex) : null; } catch (e) { return null; } })(),
  };
}"""

SHEET_STATE = """() => {
  const q = (s) => { const e = document.querySelector(s); return e ? e.textContent.replace(/\\s+/g, ' ').trim() : null; };
  const d = (typeof OVSH !== 'undefined' && OVSH.data) || null;
  const c = (CH && CH.candles) || [];
  return {
    open: !!sheetOpen, cat: CH.item && CH.item.cat, key: CH.item && CH.item.key,
    exch: d && d.exchange, source: d && d.source, dcandles: d && (d.candles || []).length,
    n: c.length, busy: !!CH.busy, exTxt: q('#ovsEx'), src: q('#chartSrc'), price: q('#ovsPrice .d-px'),
    meta: q('#ovsMeta'),
  };
}"""

BANNER_STATE = """() => {
  const h = document.querySelector('#hInstWrap');
  if (!h) return { missing: true };
  const r = h.getBoundingClientRect();
  const rep = document.querySelector('#reportBanner');
  const rr = rep ? rep.getBoundingClientRect() : null;
  return {
    hidden: h.hidden, h: r.height, top: r.top, bottom: r.bottom,
    txt: h.innerText.replace(/\\s+/g, ' ').trim(),
    reportTop: rr ? rr.top : null,
    cd: (() => { try { return JSON.parse(localStorage.getItem('ml.install.banner.cd.1') || '0'); } catch (e) { return 0; } })(),
  };
}"""


async def wait_until(pg, expr, ms=20000):
    try:
        await pg.wait_for_function(expr, timeout=ms)
        return True
    except Exception:
        return False


def foreign_err(e):
    """외부 서비스(업비트 공개 API 429·소켓 등) 제한 — 앱 자체 예외와 구분한다."""
    s = (e or "").lower()
    return any(k in s for k in ("favicon", "net::err_", "upbit", "websocket", "failed to load resource"))


async def bust_routes(pg):
    async def bust(route):
        await route.continue_(url=route.request.url.split("?")[0] + f"?v=499a&t={int(time.time())}")
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app|i18n-data)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"),
                   lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))


async def dismiss_banner(pg):
    try:
        for _ in range(3):
            ok = await pg.evaluate("""() => { const b = document.querySelector('.w480-albanner'); const x = b && b.querySelector('.w480-albanner-x'); if (!b || !x) return false; const r = b.getBoundingClientRect(); if (r.height < 4) return false; x.click(); return true; }""")
            if not ok:
                break
            await pg.wait_for_timeout(200)
    except Exception:
        pass


async def wait_chart(pg, ms=30000):
    ok = await wait_until(pg, "() => CH.candles && CH.candles.length > 2 && !CH.busy", ms)
    await pg.wait_for_timeout(400)
    return ok


async def open_tile(pg, code, ms=30000):
    ok = await wait_until(pg, f"() => !!document.querySelector('#hOvWrap [data-ovopen=\"{code}\"]')", 25000)
    if not ok:
        return False, False, False
    await pg.evaluate("""(code) => { const b = document.querySelector('#hOvWrap [data-ovopen="' + code + '"]'); if (b) b.scrollIntoView({block:'center'}); }""", code)
    await pg.wait_for_timeout(250)
    await pg.click(f'#hOvWrap [data-ovopen="{code}"]')
    ok2 = await wait_until(pg, f"() => typeof sheetOpen !== 'undefined' && sheetOpen && CH.item && CH.item.cat === 'ovref' && CH.item.key === '{code}'", 6000)
    ok3 = await wait_chart(pg, ms)
    await pg.wait_for_timeout(500)
    return ok, ok2, ok3


async def close_sheet(pg):
    try:
        await pg.click('#sheetClose')
    except Exception:
        pass
    return await wait_until(pg, "() => !sheetOpen && document.querySelector('#sheet').hidden", 6000)


async def load_home(pg, base):
    await pg.goto(base, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1800)


async def run_mobile(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:300]))
    await bust_routes(pg)
    await load_home(pg, base)
    await dismiss_banner(pg)

    # ── 1) 홈 상단 앱 설치 배너
    b = await pg.evaluate(BANNER_STATE)
    check(f"[{tag}] 홈 맨 위 #hInstWrap 앱 설치 배너 노출 — '마켓라이브 앱 설치' · 시황 리포트 카드보다 위 · 44px↑ 가시 영역",
          not b.get("hidden") and b.get("h", 0) >= 44 and "마켓라이브 앱 설치" in (b.get("txt") or "")
          and "앱 설치" in (b.get("txt") or "")
          and (b.get("reportTop") is None or b.get("bottom", 0) <= b.get("reportTop", 0) + 1),
          {"h": b.get("h"), "top": b.get("top"), "bottom": b.get("bottom"), "reportTop": b.get("reportTop"), "txt": b.get("txt")})
    await pg.screenshot(path=os.path.join(OUT, f"v499a-{tag}-home-install.png"))

    # 클릭 → 10초 설치 가이드 모달
    await pg.click("#hInstWrap [data-instgo]")
    await pg.wait_for_timeout(350)
    g = await pg.evaluate("""() => {
      const g = document.querySelector('#instGuide');
      if (!g) return null;
      const r = g.querySelector('.instg-modal').getBoundingClientRect();
      return { txt: g.innerText.replace(/\\s+/g, ' ').trim(), cls: g.className,
               modal: { w: r.width, h: r.height, top: r.top, bottom: r.bottom }, tabs: [...g.querySelectorAll('.instg-tab')].map((b) => b.textContent.trim() + (b.classList.contains('on') ? '*' : '')) };
    }""")
    check(f"[{tag}] 배너 클릭 → 10초 설치 가이드 모달 오픈 — 2단계 안내 · 탭 3개(아이폰·삼성 인터넷·크롬) · '10초 뒤 자동으로 닫혀요' · 화면 안에 표시",
          bool(g) and "10초면 끝나요" in g["txt"] and "10초 뒤 자동으로 닫혀요" in g["txt"]
          and len(g["tabs"]) == 3 and "아이폰" in g["tabs"][0] and "삼성 인터넷" in g["tabs"][1] and "크롬" in g["tabs"][2]
          and g["modal"]["h"] > 150 and g["modal"]["top"] > 0 and g["modal"]["bottom"] < 844,
          {"tabs": g["tabs"] if g else None, "modal": g["modal"] if g else None})
    await pg.screenshot(path=os.path.join(OUT, f"v499a-{tag}-install-guide.png"))
    # 탭 전환 — 삼성 인터넷
    await pg.click('#instGuide [data-igt="samsung"]')
    await pg.wait_for_timeout(150)
    s_txt = await pg.evaluate("() => document.querySelector('#instGuide .instg-steps').innerText.replace(/\\s+/g, ' ').trim()")
    check(f"[{tag}] 설치 가이드 탭 전환 — 삼성 인터넷 '하단 메뉴(≡) 누르기 → 현재 페이지 추가 → 홈 화면'",
          "삼성 인터넷" in s_txt or ("하단 메뉴(≡)" in s_txt and "현재 페이지 추가 → 홈 화면" in s_txt), s_txt)
    await pg.click('#instGuide [data-igt="iphone"]')
    await pg.wait_for_timeout(150)
    i_txt = await pg.evaluate("() => document.querySelector('#instGuide .instg-steps').innerText.replace(/\\s+/g, ' ').trim()")
    check(f"[{tag}] 설치 가이드 탭 전환 — 아이폰 '공유(↗) → 홈 화면에 추가'",
          "공유(↗)" in i_txt and "홈 화면에 추가" in i_txt, i_txt)
    await pg.click('#instGuide .instg-x')
    await pg.wait_for_timeout(200)
    check(f"[{tag}] 설치 가이드 ✕ 닫기 → 모달 제거",
          await pg.evaluate("() => !document.querySelector('#instGuide')"))

    # beforeinstallprompt 경로 — 가짜 이벤트로 prompt() 즉시 호출 확인
    await pg.evaluate("""() => { window.__prompted = 0; window.__bip = { prompt(){ window.__prompted = 1; }, userChoice: Promise.resolve({ outcome: 'accepted' }) }; }""")
    await pg.click("#hInstWrap [data-instgo]")
    await pg.wait_for_timeout(250)
    pr = await pg.evaluate("() => ({ p: window.__prompted, g: !!document.querySelector('#instGuide') })")
    check(f"[{tag}] beforeinstallprompt 있을 때 배너 클릭 → 네이티브 prompt() 즉시 호출 · 가이드 모달 안 열림",
          pr["p"] == 1 and not pr["g"], pr)
    await pg.wait_for_timeout(300)

    # ✕ 닫기 → 7일 쿨다운
    await dismiss_banner(pg)
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1200)
    await dismiss_banner(pg)
    b2 = await pg.evaluate(BANNER_STATE)
    if b2.get("hidden"):
        print(f"[{tag}] (안내) 배너가 이미 숨김 — 쿨다운 테스트를 위해 초기화 후 진행")
        await pg.evaluate("() => localStorage.removeItem('ml.install.banner.cd.1')")
        await pg.reload(wait_until="domcontentloaded")
        await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
        await pg.wait_for_timeout(1200)
    await pg.click("#hInstWrap [data-instx]")
    await pg.wait_for_timeout(200)
    b3 = await pg.evaluate(BANNER_STATE)
    now = time.time() * 1000
    check(f"[{tag}] 배너 ✕ 닫기 → 숨김 · localStorage 쿨다운 ≈ 7일(ml.install.banner.cd.1)",
          b3["hidden"] and 6.9 * 86400 * 1000 < (b3["cd"] - now) < 7.1 * 86400 * 1000,
          {"hidden": b3["hidden"], "days": round((b3["cd"] - now) / 86400000, 2)})
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1000)
    check(f"[{tag}] 닫은 뒤 새로고침해도 배너 숨김 유지(쿨다운)", (await pg.evaluate(BANNER_STATE))["hidden"])
    await pg.evaluate("() => localStorage.removeItem('ml.install.banner.cd.1')")

    # ── 2) 해외 추정가 OKX 브라우저 직결
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1500)
    await dismiss_banner(pg)
    okp = await wait_until(pg, "() => { const c = document.querySelector('#hOvWrap .ovcard'); return !!c && (typeof OV !== 'undefined' && OV.items.length === 40); }", 30000)
    await pg.wait_for_timeout(1200)
    # 전체 보기로 40종 ex 확인
    await pg.click('#hOvWrap [data-ovmore]')
    await pg.wait_for_timeout(600)
    s = await pg.evaluate(CARD_STATE)
    exmap = dict(zip(s["tiles"], s["ex"]))
    n_okx = sum(1 for c in OKX_CODES if exmap.get(c) == "OKX")
    n_gate = sum(1 for c in GATE_ONLY if exmap.get(c) == "Gate")
    check(f"[{tag}] 해외 추정가 40종 — OKX 직결 {len(OKX_CODES)}종 src='OKX' · Gate 전용 6종 src='Gate' (혼합)",
          okp and s["n"] == 40 and s["tiles"] == ALL_CODES and n_okx == len(OKX_CODES) and n_gate == len(GATE_ONLY),
          {"ex": s["ex"], "okx": n_okx, "gate": n_gate})
    check(f"[{tag}] 카드 부제에 실제 출처 '출처 OKX · Gate' 표시",
          "출처 OKX · Gate" in (s["sub"] or ""), s["sub"])
    check(f"[{tag}] OKX 직결 — 금(XAU) '$' 달러 가격 · 삼성전자 '원' 환산 · 코스피200 'pt' · 등락률 %",
          re.match(r"^\$[\d,]+\.\d{2}$", exmap and s["prices"][s["tiles"].index("XAU")] or "")
          and re.match(r"^[\d,]+원$", s["prices"][s["tiles"].index("005930")])
          and re.match(r"^[\d,]+\.\d{2} pt$", s["prices"][s["tiles"].index("KR200")])
          and all(re.match(r"^[+-]?\d+\.\d{2}%$", x) for x in s["pcts"]),
          {"xau": s["prices"][s["tiles"].index("XAU")], "ss": s["prices"][s["tiles"].index("005930")], "kr200": s["prices"][s["tiles"].index("KR200")]})
    check(f"[{tag}] 캐시 저장본에도 OKX 직결 반영(005930:OKX · XAU:OKX · NAS100:Gate)",
          bool(s["ls"]) and all(x in s["ls"] for x in ("005930:OKX", "XAU:OKX", "NVDA:OKX", "NAS100:Gate", "EURUSD:Gate")),
          {"ls": (s["ls"] or [])[:12]})
    # 카드 화면 스크롤 + 스크린샷
    await pg.evaluate("() => { const w = document.querySelector('#hOvWrap'); if (w) w.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(400)
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v499a-{tag}-ovref-okx.png"))
    await pg.click('#hOvWrap [data-ovmore]')
    await pg.wait_for_timeout(400)

    # 금(XAU) OKX 직결 차트
    o1, o2, o3 = await open_tile(pg, "XAU")
    st = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 금(XAU) 차트 → OKX 브라우저 직결(source:'direct') · 거래소 OKX · {st.get('dcandles')}봉 · 출처 '해외 추정가 · OKX'",
          o1 and o2 and o3 and st.get("exch") == "OKX" and st.get("source") == "direct"
          and (st.get("dcandles") or 0) > 30 and st.get("n", 0) > 30 and st.get("exTxt") == "OKX"
          and "OKX" in (st.get("src") or "") and re.match(r"^\$[\d,]+\.\d{2}$", st.get("price") or ""),
          {"exch": st.get("exch"), "source": st.get("source"), "n": st.get("n"), "src": st.get("src"), "exTxt": st.get("exTxt")})
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v499a-{tag}-ovref-okx-chart.png"))
    await close_sheet(pg)

    # 삼성전자(005930) OKX 직결 차트 — 원화 환산
    o1, o2, o3 = await open_tile(pg, "005930")
    st2 = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 삼성전자(005930) 차트 → OKX 직결 · 원화 '원' 가격 · 거래소 OKX",
          o1 and o2 and o3 and st2.get("exch") == "OKX" and st2.get("source") == "direct"
          and st2.get("n", 0) > 30 and re.match(r"^[\d,]+원$", st2.get("price") or ""),
          {"exch": st2.get("exch"), "price": st2.get("price"), "n": st2.get("n")})
    await close_sheet(pg)

    # 나스닥100(NAS100) — Gate 전용 폴백(워커) 확인
    o1, o2, o3 = await open_tile(pg, "NAS100")
    st3 = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] 나스닥100(NAS100) 차트 → Gate 전용은 워커 폴백(OKX 직결 안 함) · 거래소 Gate · pt 가격",
          o1 and o2 and o3 and st3.get("exch") == "Gate" and st3.get("source") != "direct"
          and st3.get("n", 0) > 30 and re.match(r"^[\d,]+\.\d pt$", st3.get("price") or ""),
          {"exch": st3.get("exch"), "source": st3.get("source"), "n": st3.get("n"), "price": st3.get("price")})
    await close_sheet(pg)

    # ── 3) 알림 권한 모달 — 허용 전 문구 · 요청 중… · 3초 타임아웃 → 토스트 + 3단계 안내 펼침
    ctx2 = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                     has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                     timezone_id="Asia/Seoul")
    pg2 = await ctx2.new_page()
    errs2, perr2 = [], []
    pg2.on("console", lambda m: errs2.append(m.text[:200]) if m.type == "error" else None)
    pg2.on("pageerror", lambda e: perr2.append(str(e)[:300]))
    await pg2.add_init_script("""
      try {
        Object.defineProperty(Notification, 'permission', { configurable: true, get() { return 'default'; } });
        Notification.requestPermission = function (cb) { window.__permCalls = (window.__permCalls || 0) + 1; return new Promise(function () {}); };
      } catch (_) {}
    """)
    await bust_routes(pg2)
    await pg2.goto((base.split("?")[0] + "?nav=tools") if "?" not in base else base.replace(base.split("?")[1], "nav=tools"), wait_until="domcontentloaded")
    await pg2.wait_for_function("typeof VERSION !== 'undefined'", timeout=30000)
    await pg2.wait_for_timeout(1500)
    await pg2.click("#alertSetBtn")
    await pg2.wait_for_timeout(500)
    a0 = await pg2.evaluate("""() => ({
      pstat: (document.querySelector('.w480-al-pstat') || {}).textContent,
      btn: (document.querySelector('.w480-alset [data-perm]') || {}).textContent,
      btnHidden: (document.querySelector('.w480-alset [data-perm]') || {}).hidden === true,
      fixHidden: (document.querySelector('.w480-al-fix') || {}).hidden,
    })""")
    check(f"[{tag}] 알림 설정 모달 — 권한 '허용 전 (버튼을 눌러 켜세요)' · '알림 허용' 버튼 보임 · 3단계 안내 접힘",
          a0["pstat"] == "허용 전 (버튼을 눌러 켜세요)" and a0["btn"] == "알림 허용" and not a0["btnHidden"] and a0["fixHidden"] is True,
          a0)
    await pg2.click('.w480-alset [data-perm="1"]')
    await pg2.wait_for_timeout(400)
    mid = await pg2.evaluate("""() => ({
      btn: (document.querySelector('.w480-alset [data-perm]') || {}).textContent,
      dis: (document.querySelector('.w480-alset [data-perm]') || {}).disabled === true,
      calls: window.__permCalls || 0,
    })""")
    check(f"[{tag}] '알림 허용' 클릭 즉시 피드백 — '요청 중…' · 버튼 비활성 · requestPermission 1회 호출",
          mid["btn"] == "요청 중…" and mid["dis"] and mid["calls"] == 1, mid)
    await pg2.wait_for_timeout(3200)
    a1 = await pg2.evaluate("""() => ({
      pstat: (document.querySelector('.w480-al-pstat') || {}).textContent,
      btn: (document.querySelector('.w480-alset [data-perm]') || {}).textContent,
      dis: (document.querySelector('.w480-alset [data-perm]') || {}).disabled === true,
      fixHidden: (document.querySelector('.w480-al-fix') || {}).hidden,
      fixTxt: (document.querySelector('.w480-al-fix') || {}).innerText || '',
      toast: [...document.querySelectorAll('.toast')].map((t) => t.textContent).filter((x) => x && x.trim()).pop() || '',
    })""")
    check(f"[{tag}] 3초 타임아웃 후 무반응 아님 — 버튼 복구 · 3단계 안내 펼침 · 기본 안내 토스트 표시",
          a1["btn"] == "알림 허용" and not a1["dis"] and a1["fixHidden"] is False
          and "1)" in a1["fixTxt"] and "알림" in a1["fixTxt"]
          and "브라우저가 알림 창을 열지 않았어요" in a1["toast"],
          {"pstat": a1["pstat"], "fixHidden": a1["fixHidden"], "toast": a1["toast"][:80]})
    await pg2.screenshot(path=os.path.join(OUT, f"v499a-{tag}-alert-perm.png"))
    # granted 분기 — 허용되면 토스트 + 3단계 안내 접힘
    gr = await pg2.evaluate("""async () => {
      Object.defineProperty(Notification, 'permission', { configurable: true, get() { return 'granted'; } });
      Notification.requestPermission = function () { return Promise.resolve('granted'); };
      document.querySelector('.w480-alset [data-perm]').click();
      await new Promise((r) => setTimeout(r, 500));
      return {
        pstat: (document.querySelector('.w480-al-pstat') || {}).textContent,
        btnHidden: (document.querySelector('.w480-alset [data-perm]') || {}).hidden === true,
        fixHidden: (document.querySelector('.w480-al-fix') || {}).hidden,
        toast: [...document.querySelectorAll('.toast')].map((t) => t.textContent).filter((x) => x && x.trim()).pop() || '',
      };
    }""")
    check(f"[{tag}] 권한 '허용' 분기 — '허용됨' · 버튼 숨김 · 토스트 '알림이 허용됐어요!'",
          gr["pstat"] == "허용됨" and gr["btnHidden"] and gr["fixHidden"] is True and "알림이 허용됐어요" in gr["toast"], gr)
    await ctx2.close()

    # ── 4) standalone(이미 설치된 PWA)이면 배너 자동 숨김
    ctx3 = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                     locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg3 = await ctx3.new_page()
    await pg3.add_init_script("""
      const om = window.matchMedia.bind(window);
      window.matchMedia = (q) => /display-mode:\\s*standalone/.test(q)
        ? { matches: true, media: q, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){} }
        : om(q);
    """)
    await bust_routes(pg3)
    await pg3.goto(base, wait_until="domcontentloaded")
    await pg3.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg3.wait_for_timeout(1200)
    bst = await pg3.evaluate(BANNER_STATE)
    check(f"[{tag}] 이미 설치된 PWA(display-mode: standalone)에서는 홈 상단 앱 설치 배너 자동 숨김",
          bst.get("hidden") is True, {"hidden": bst.get("hidden")})
    await ctx3.close()

    # 오류 집계 (업비트 공개 API 429·웹소켓 같은 외부 제한은 제외 — 앱 JS 예외/콘솔 에러만)
    ferr = [e for e in errs if not foreign_err(e)]
    ferr2 = [e for e in errs2 if not foreign_err(e)]
    check(f"[{tag}] JS 페이지 예외 0 · 콘솔 에러 0 (모바일 · 외부 업비트 429 제외)",
          len(perr) == 0 and len(perr2) == 0 and len(ferr) == 0 and len(ferr2) == 0,
          {"pageerror": perr[:3], "console": ferr[:5], "p2": perr2[:2], "c2": ferr2[:3]})
    await ctx.close()


async def run_pc(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR",
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:300]))
    await bust_routes(pg)
    await load_home(pg, base)
    await dismiss_banner(pg)
    b = await pg.evaluate(BANNER_STATE)
    check(f"[{tag}] PC(1440×900) 홈 상단 앱 설치 배너 — 좌우 24px 여백 · 가로형 1줄 · 리포트 카드보다 위",
          not b.get("hidden") and b.get("h", 0) >= 50 and b.get("h", 0) <= 110 and "마켓라이브 앱 설치" in (b.get("txt") or "")
          and (b.get("reportTop") is None or b.get("bottom", 0) <= b.get("reportTop", 0) + 1),
          {"h": b.get("h"), "txt": b.get("txt")})
    await pg.screenshot(path=os.path.join(OUT, f"v499a-{tag}-home-install-pc.png"))
    # OKX 직결 카드
    await wait_until(pg, "() => { const c = document.querySelector('#hOvWrap .ovcard'); return !!c && (typeof OV !== 'undefined' && OV.items.length === 40); }", 30000)
    await pg.wait_for_timeout(1500)
    s = await pg.evaluate(CARD_STATE)
    check(f"[{tag}] PC 해외 추정가 카드 — 부제 '출처 OKX · Gate' · 삼성전자 타일 OKX",
          "출처 OKX · Gate" in (s["sub"] or "")
          and s["ex"][s["tiles"].index("005930")] == "OKX" and s["ex"][s["tiles"].index("XAU")] == "OKX",
          {"sub": s["sub"], "ex": s["ex"][:6]})
    await pg.evaluate("() => { const w = document.querySelector('#hOvWrap'); if (w) w.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(400)
    await pg.screenshot(path=os.path.join(OUT, f"v499a-{tag}-ovref-okx-pc.png"))
    # 금 차트 OKX
    o1, o2, o3 = await open_tile(pg, "XAU")
    st = await pg.evaluate(SHEET_STATE)
    check(f"[{tag}] PC 금(XAU) 차트 — OKX 직결 · 거래소 OKX · {st.get('dcandles')}봉",
          o1 and o2 and o3 and st.get("exch") == "OKX" and st.get("source") == "direct" and (st.get("dcandles") or 0) > 30,
          {"exch": st.get("exch"), "source": st.get("source"), "n": st.get("n")})
    await pg.screenshot(path=os.path.join(OUT, f"v499a-{tag}-ovref-okx-chart-pc.png"))
    await close_sheet(pg)
    ferr = [e for e in errs if not foreign_err(e)]
    check(f"[{tag}] PC JS 페이지 예외 0 · 콘솔 에러 0 (외부 업비트 429 제외)", len(perr) == 0 and len(ferr) == 0,
          {"pageerror": perr[:3], "console": ferr[:5]})
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    try:
        if not args.skip_static:
            static_checks()
        base = LIVE + "?t=" + str(int(time.time()))
        if args.local:
            httpd = serve(ROOT)
            base = f"http://127.0.0.1:{PORT}/index.html?t={int(time.time())}"
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader"])
            try:
                if args.only != "pc":
                    await run_mobile(b, base, tag)
                if args.only != "mobile":
                    await run_pc(b, base, tag)
            finally:
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.9a", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v499a-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

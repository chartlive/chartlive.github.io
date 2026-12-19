#!/usr/bin/env python3
"""v4.9.9c 검수 — 💬 카톡 설치안내 탭(3단계 미니 장면) · 상단 ✕ 배지 겹침 수정 · 홈 설치 배너 5초 자동 숨김

  · 정적: 버전(v4.9.9c) · INST_SAY 4개국어 카톡 문구 · UA 기본 탭(kakao) · instPhoneHTML 카톡 장면
          · 탭 4종 2×2 그리드 · 배지/경고 ✕ 여백 · 배너 5초 자동 숨김(INST_BANNER_MS·페이드아웃·진행바·세션 잠금)
  · 브라우저 라이브(390×844):
      크롬 UA — 첫 진입 배너 노출·진행 바 → 약 5.8초 뒤 자동 숨김 → 시장↔홈 왕복에도 숨김 유지
      KAKAOTALK UA — 배너 → 앱 설치 클릭(타이머 취소) → 모달 · 경고 배지·✕ 비겹침 · 💬 카톡 탭 자동 선택
        → 1단계 하단 ⋮ 반짝임 → 2단계 [다른 브라우저로 열기] → 3단계 [홈 화면에 추가/앱 설치] → 확인 → 배너 숨김 고정
      standalone 에뮬레이트 — 초록 배지·✕ 비겹침 · 배너 5초 자동 숨김
      ✕ 5초 안 클릭 → 즉시 숨김 + 7일 쿨다운

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499c.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499c.py            # 라이브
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
UA_KAKAO = ("Mozilla/5.0 (Linux; Android 14; SM-S918N; wv) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Version/4.0 Chrome/126.0.0.0 Mobile Safari/537.36 KAKAOTALK 10.4.0")
UA_IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1")
PORT = 8897

PASS, FAIL = [], []
T0 = time.time()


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

    check("버전 — app.js v4.9.9c · v480_widgets 4.9.9c · sw.js ml-v4.9.9c · index.html ?v=4.9.9c (15곳↑, 4.9.9b 쿼리 없음)",
          "const VERSION = 'v4.9.9c';" in js and "const VERSION = '4.9.9c';" in w480
          and "const VERSION = 'ml-v4.9.9c';" in sw and idx.count("?v=4.9.9c") >= 15
          and not re.search(r"\?v=4\.9\.9b", idx))
    check("CSS·HTML — 탭 4종은 2×2 그리드(390px 4개국어 안 잘림) · 배지/경고 margin-right 40px 로 ✕(30px+10px)와 비겹침 · .instg-hd margin-right 36px",
          "grid-template-columns:repeat(2, minmax(0,1fr))" in css
          and ".instg-badge{ margin:0 40px 8px 0;" in css and ".instg-warn{ margin:0 40px 8px 0;" in css
          and ".instg-hd{ display:flex; align-items:center; gap:8px; margin:0 36px 3px 0; }" in css)

    # 1) 4개국어 카톡 문구
    check("4개국어 — 카톡 탭 이름·3단계 문구·장면 라벨(scOpenOther/scLinkCopy) 4개국어",
          "gKakao: '카톡', gKakao1: '오른쪽 아래/위 더보기(⋮) 누르기', gKakao2: '[다른 브라우저로 열기] 누르기', gKakao3: '열린 브라우저에서 [홈 화면에 추가 / 앱 설치]'" in js
          and js.count("gKakao:") == 4 and js.count("gKakao3:") == 4
          and js.count("scOpenOther:") == 4 and js.count("scLinkCopy:") == 4
          and "scOpenOther: '다른 브라우저로 열기'" in js and "scOpenOther: 'Open in another browser'" in js
          and "scOpenOther: '在浏览器中打开'" in js and "scOpenOther: '別のブラウザで開く'" in js)

    # 2) 탭 4종 + UA 기본 선택
    check("탭 4종 — [💬 카톡 | 🍎 아이폰·사파리 | 🌐 삼성 인터넷 | 🧭 크롬] · KAKAOTALK → kakao · iOS → iphone · SamsungBrowser → samsung · 그 외 chrome",
          "{ k: 'kakao', icon: '💬', label: S.gKakao, steps: [S.gKakao1, S.gKakao2, S.gKakao3] }" in js
          and "let cur = kakao ? 'kakao' : ios ? 'iphone' : samsung ? 'samsung' : 'chrome';" in js
          and "const kakao = /KAKAOTALK/i.test(ua);" in js
          and js.count("steps: [S.g") == 4)

    # 3) 카톡 미니 장면
    check("카톡 장면 — instPhoneHTML kakao 분기: 하단 바 ⋮ 반짝임 → [다른 브라우저로 열기] 시트 → 열린 브라우저 [홈 화면에 추가/앱 설치] 메뉴",
          "if (tab === 'kakao') {" in js and "ig-kbot" in js and "ig-kmore" in js and "ig-ksheet" in js and "ig-kdrop" in js
          and "hit(`<span class=\"ig-srow ig-hot\">${escHtml(S.scOpenOther)}</span>`)" in js
          and "ig-kcol" in js and "escHtml(S.scAddHome)" in js and "escHtml(S.scInstallApp)" in js
          and all(k in css for k in (".ig-kdot{", ".ig-kbot{", ".ig-kdrop{", ".ig-kcol{", ".ig-ksheet .ig-tap{")))

    # 4) 배너 5초 자동 숨김 + 세션 잠금
    check("배너 5초 자동 숨김 — INST_BANNER_MS = 5000 · instb-out 페이드아웃 후 hidden=true · 5초 진행 바(.instb-bar/instbCount)",
          "const INST_BANNER_MS = 5000;" in js and "h.classList.add('instb-out');" in js
          and "h.hidden = true; h.innerHTML = ''; h.classList.remove('instb-out');" in js
          and "class=\"instb-bar\"" in js and ".instb-bar{" in css and "@keyframes instbCount{" in css
          and "animation:instbCount 5s linear forwards" in css and ".instb.instb-out{" in css)
    check("배너 세션 잠금 — instBannerDismissedThisSession: 5초 종료·✕·설치 버튼 처리 뒤 true · paint() 는 true면 무조건 hidden",
          "let instBannerTimer = 0, instBannerArmed = false, instBannerArmedAt = 0, instBannerDismissedThisSession = false" in js
          and "if (instCooling() || instBannerDismissedThisSession) { host.hidden = true; host.innerHTML = '';" in js
          and "if (instBannerArmed || instBannerDismissedThisSession || instBannerHold) return;" in js
          and "instBannerSig = ''; instBannerDismissedThisSession = true;" in js
          and "instBannerDismissedThisSession = true; instBannerHold = false;" in js
          and "if (isStandalone()) { openInstallGuide(); instBannerDismissedThisSession = true; return; }" in js)
    check("배너 — 📲 앱 설치 클릭 시 5초 타이머 취소(instBannerHold·instb-paused) · standalone 표시 유지 · 탭 이동 홈 복귀 시 재무장 없음",
          "instBannerHold = true;\n  installBannerCancel();" in js
          and "if (hb) hb.classList.add('instb-paused');" in js
          and "if (nav === 'home') { try { installBannerArm(); } catch (_) {} }" in js
          and "if (instBannerHold || instBannerDismissedThisSession) return;" in js
          and "if (instCooling() || instBannerDismissedThisSession)" in js)


# ══════════════════════════════════════════════════════════════════════
# B) 브라우저 검사
# ══════════════════════════════════════════════════════════════════════
BANNER_STATE = """() => {
  const h = document.querySelector('#hInstWrap');
  if (!h) return { missing: true };
  const r = h.getBoundingClientRect();
  const bar = h.querySelector('.instb-bar');
  return {
    hidden: h.hidden, h: Math.round(r.height), op: getComputedStyle(h).opacity, cls: h.className,
    txt: h.innerText.replace(/\\s+/g, ' ').trim(),
    barAnim: bar ? getComputedStyle(bar).animationName : null,
    barState: bar ? getComputedStyle(bar).animationPlayState : null,
    dis: (typeof instBannerDismissedThisSession !== 'undefined') ? instBannerDismissedThisSession : null,
    cd: (() => { try { return JSON.parse(localStorage.getItem('ml.install.banner.cd.1') || '0'); } catch (e) { return 0; } })(),
  };
}"""

GUIDE_STATE = """() => {
  const g = document.querySelector('#instGuide');
  if (!g) return null;
  const bx = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return { l: Math.round(r.left), t: Math.round(r.top), r: Math.round(r.right), b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height) }; };
  const m = g.querySelector('.instg-modal').getBoundingClientRect();
  const scr = g.querySelector('#instgScreen');
  return {
    txt: g.innerText.replace(/\\s+/g, ' ').trim(),
    modal: { w: m.width, h: m.height, top: m.top, bottom: m.bottom },
    tabs: [...g.querySelectorAll('.instg-tab')].map((b) => b.textContent.trim() + (b.classList.contains('on') ? '*' : '')),
    tabOverflow: [...g.querySelectorAll('.instg-tab')].filter((b) => b.scrollWidth > b.clientWidth + 1).map((b) => b.textContent.trim()),
    steps: [...g.querySelectorAll('.instg-step')].map((s) => (s.classList.contains('on') ? '*' : '') + s.textContent.replace(/\\s+/g, ' ').trim()),
    curStep: (() => { const s = g.querySelector('.instg-step.on'); return s ? [...g.querySelectorAll('.instg-step')].indexOf(s) : -1; })(),
    nums: [...g.querySelectorAll('.instg-num')].map((b) => b.textContent.trim() + (b.classList.contains('on') ? '*' : '')),
    hits: scr ? scr.querySelectorAll('.ig-hit').length : 0,
    hitTxt: scr ? [...scr.querySelectorAll('.ig-hit')].map((h) => h.textContent.replace(/👆/g, '').replace(/\\s+/g, ' ').trim()) : [],
    screenTxt: scr ? scr.innerText.replace(/\\s+/g, ' ').trim() : '',
    paused: g.classList.contains('ig-paused'),
    badge: (g.querySelector('#instgInstalled') || { textContent: null }).textContent,
    warn: (g.querySelector('#instgWarn') || { textContent: null }).textContent,
    x: bx(g.querySelector('.instg-x')),
    badgeBox: bx(g.querySelector('#instgInstalled')),
    warnBox: bx(g.querySelector('#instgWarn')),
    hdBox: bx(g.querySelector('.instg-hd')),
  };
}"""


def overlap(a, b):
    if not a or not b:
        return 0
    w = min(a["r"], b["r"]) - max(a["l"], b["l"])
    h = min(a["b"], b["b"]) - max(a["t"], b["t"])
    return max(0, w) * max(0, h)


def foreign_err(e):
    s = (e or "").lower()
    return any(k in s for k in ("favicon", "net::err_", "upbit", "websocket", "failed to load resource"))


async def bust_routes(pg):
    async def bust(route):
        await route.continue_(url=route.request.url.split("?")[0] + f"?v=499c&t={int(time.time())}")
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app|i18n-data)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"),
                   lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))


async def load_home(pg, base):
    await pg.goto(base, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(600)


async def new_page(browser, base, tag, ua=UA, standalone=False):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=ua,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:300]))
    if standalone:
        await pg.add_init_script("""
          const om = window.matchMedia.bind(window);
          window.matchMedia = (q) => /display-mode:\\s*standalone/.test(q)
            ? { matches: true, media: q, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){} }
            : om(q);
        """)
    await bust_routes(pg)
    await load_home(pg, base)
    return ctx, pg, errs, perr


async def run_banner_5s(browser, base, tag):
    """크롬 UA — 배너 첫 노출 → 약 5.8초 뒤 자동 숨김 → 시장↔홈 왕복에도 숨김 유지"""
    ctx, pg, errs, perr = await new_page(browser, base, tag)
    t0 = time.time()
    b0 = await pg.evaluate(BANNER_STATE)
    check(f"[{tag}] 홈 첫 진입 직후 #hInstWrap 설치 배너 노출 · 높이 44px↑ · 5초 진행 바(instbCount) 동작",
          not b0.get("hidden") and b0.get("h", 0) >= 44 and "마켓라이브 앱 설치" in (b0.get("txt") or "")
          and b0.get("barAnim") == "instbCount" and b0.get("barState") == "running" and b0.get("dis") is False,
          {"h": b0.get("h"), "bar": b0.get("barAnim"), "dis": b0.get("dis")})
    await pg.screenshot(path=os.path.join(OUT, f"v499c-{tag}-install-5s-on.png"))
    await pg.wait_for_timeout(3200)
    b1 = await pg.evaluate(BANNER_STATE)
    check(f"[{tag}] 5초 전(약 3.8초)에는 배너 그대로 보임 · 진행 바 진행 중",
          not b1.get("hidden") and b1.get("h", 0) >= 44 and b1.get("dis") is False,
          {"h": b1.get("h"), "dis": b1.get("dis")})
    # 5초 경과 + 페이드아웃(0.5s) + 정리(0.56s) 여유 — 약 6.6초까지 대기
    await pg.wait_for_function("() => { const h = document.querySelector('#hInstWrap'); return h && h.hidden; }", timeout=5500)
    d = await pg.evaluate("() => Date.now() - instBannerArmedAt")
    b2 = await pg.evaluate(BANNER_STATE)
    check(f"[{tag}] 약 5초 뒤 자동 숨김 — 아밍(arm) 뒤 {d/1000:.1f}초에 hidden=true · 내용 비움 · instBannerDismissedThisSession=true (5.4~8.0초)",
          b2.get("hidden") and b2.get("h") == 0 and b2.get("dis") is True and 5400 <= d <= 8000,
          {"hidden": b2.get("hidden"), "dis": b2.get("dis"), "sinceArm": round(d / 1000, 2)})
    await pg.screenshot(path=os.path.join(OUT, f"v499c-{tag}-install-5s-off.png"))
    # 시장 → 홈 탭 왕복 — 여전히 숨김
    await pg.click('#tabbar button[data-nav="market"]')
    await pg.wait_for_timeout(350)
    await pg.click('#tabbar button[data-nav="home"]')
    await pg.wait_for_timeout(500)
    b3 = await pg.evaluate(BANNER_STATE)
    check(f"[{tag}] 자동 숨김 뒤 시장 → 홈 탭 왕복에도 배너 숨김 유지(재등장 없음)",
          b3.get("hidden") and b3.get("h") == 0 and b3.get("dis") is True, b3)
    # 새로고침하면 새 페이지 로드 → 다시 5초 동안 보임
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(900)
    b4 = await pg.evaluate(BANNER_STATE)
    check(f"[{tag}] 새로고침(새 페이지 로드)에서는 다시 보임(세션 메모리 플래그라 로드마다 1회)",
          not b4.get("hidden") and b4.get("h", 0) >= 44 and b4.get("dis") is False, {"hidden": b4.get("hidden"), "dis": b4.get("dis")})
    # 5초 안에 ✕ → 즉시 숨김 + 7일 쿨다운
    await pg.click("#hInstWrap [data-instx]")
    await pg.wait_for_timeout(200)
    b5 = await pg.evaluate(BANNER_STATE)
    now = time.time() * 1000
    check(f"[{tag}] 5초 안에 ✕ 클릭 → 즉시 숨김 · 7일 쿨다운 저장 · 세션 잠금",
          b5.get("hidden") and b5.get("dis") is True and 6.9 * 86400 * 1000 < (b5.get("cd", 0) - now) < 7.1 * 86400 * 1000,
          {"hidden": b5.get("hidden"), "days": round((b5.get("cd", 0) - now) / 86400000, 2), "dis": b5.get("dis")})
    ferr = [e for e in errs if not foreign_err(e)]
    check(f"[{tag}] 배너 검수 JS 페이지 예외 0 · 콘솔 에러 0", len(perr) == 0 and len(ferr) == 0,
          {"pageerror": perr[:3], "console": ferr[:5]})
    await ctx.close()


async def run_kakao(browser, base, tag):
    """KAKAOTALK UA — 💬 카톡 탭 자동 선택 + 3단계 장면 + 배지·✕ 비겹침 + 설치 버튼 타이머 취소"""
    ctx, pg, errs, perr = await new_page(browser, base, tag, ua=UA_KAKAO)
    b0 = await pg.evaluate(BANNER_STATE)
    check(f"[{tag}] KAKAOTALK UA 첫 진입 — 설치 배너 노출 · 5초 진행 바 동작",
          not b0.get("hidden") and b0.get("h", 0) >= 44 and b0.get("barAnim") == "instbCount", {"h": b0.get("h")})
    await pg.click("#hInstWrap [data-instgo]")
    await pg.wait_for_timeout(400)
    g = await pg.evaluate(GUIDE_STATE)
    opened_at = time.time()
    tabs_on = [t for t in g["tabs"] if t.endswith("*")] if g else []
    check(f"[{tag}] 모달 오픈 — 💬 카톡 탭 자동 선택 · 탭 4종(카톡·아이폰·삼성·크롬) · 390px에서 잘림 0",
          bool(g) and len(g["tabs"]) == 4 and tabs_on == ["💬 카톡*"] and len(g["tabOverflow"]) == 0
          and g["tabs"][0].startswith("💬 카톡") and any("🍎" in t for t in g["tabs"])
          and any("🌐" in t for t in g["tabs"]) and any("🧭" in t for t in g["tabs"]),
          {"tabs": g["tabs"] if g else None, "overflow": g["tabOverflow"] if g else None})
    check(f"[{tag}] 카톡 3단계 문구 지정 문안 그대로 · 1단계 활성",
          bool(g) and g["steps"][0] == "*1오른쪽 아래/위 더보기(⋮) 누르기"
          and g["steps"][1] == "2[다른 브라우저로 열기] 누르기"
          and g["steps"][2] == "3열린 브라우저에서 [홈 화면에 추가 / 앱 설치]" and g["curStep"] == 0,
          g["steps"] if g else None)
    check(f"[{tag}] 카톡 인앱 경고 배지 계속 표시",
          bool(g) and g["warn"] is not None and "⚠️ 카톡 등 앱 안에서는 설치가 안 돼요" in g["warn"], g["warn"] if g else None)
    ow = overlap(g["x"], g["warnBox"]) if g else -1
    oh = overlap(g["x"], g["hdBox"]) if g else -1
    check(f"[{tag}] 상단 ✕ 버튼 ↔ 주황 경고 배지 바운딩 박스 충돌 0 · 헤더와도 비겹침",
          bool(g) and ow == 0 and oh == 0 and g["warnBox"]["r"] <= g["x"]["l"],
          {"x": g["x"] if g else None, "warn": g["warnBox"] if g else None, "overlap": ow})
    check(f"[{tag}] 카톡 1단계 장면 — 카톡 인앱 브라우저(💬 주소바 · 하단 바) 우측 ⋮ 펄스 링 반짝임",
          bool(g) and "⋮" in g["hitTxt"][-1] and "chartlive.github.io" in g["screenTxt"] and g["hits"] >= 1
          and "‹" in g["screenTxt"], {"hits": g["hitTxt"] if g else None})

    # 2.2초 자동 전환 → 2단계 [다른 브라우저로 열기]
    await pg.wait_for_timeout(2100)
    g2 = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] 2.2초 자동 전환 — 카톡 2단계 · 시트에 [다른 브라우저로 열기] 펄스 링 강조",
          bool(g2) and g2["curStep"] == 1 and "2*" in g2["nums"]
          and g2["hitTxt"] and "다른 브라우저로 열기" in g2["hitTxt"][-1]
          and "링크 복사" in g2["screenTxt"],
          {"step": g2["curStep"] if g2 else None, "hit": g2["hitTxt"] if g2 else None})
    await pg.click('#instGuide [data-igp="1"]')   # 일시정지로 장면 고정
    await pg.wait_for_timeout(150)
    await pg.click('#instGuide [data-ign="2"]')
    await pg.wait_for_timeout(200)
    g2b = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] 카톡 2단계 고정 화면 — [다른 브라우저로 열기] 강조 · 진행바·단계 2 활성",
          g2b["curStep"] == 1 and "2*" in g2b["nums"] and "다른 브라우저로 열기" in g2b["hitTxt"][-1],
          {"hit": g2b["hitTxt"]})
    await pg.screenshot(path=os.path.join(OUT, f"v499c-{tag}-kakao-step2.png"))

    # 3단계
    await pg.click('#instGuide [data-ign="3"]')
    await pg.wait_for_timeout(200)
    g3 = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] 카톡 3단계 — 열린 브라우저 메뉴에서 [홈 화면에 추가]·[앱 설치] 함께 펄스 링 강조",
          g3["curStep"] == 2 and "3*" in g3["nums"] and "홈 화면에 추가" in g3["hitTxt"][-1]
          and "앱 설치" in g3["hitTxt"][-1] and "⋮" in g3["screenTxt"],
          {"hit": g3["hitTxt"], "screen": g3["screenTxt"][:100]})
    await pg.screenshot(path=os.path.join(OUT, f"v499c-{tag}-kakao-step3.png"))

    # 설치 버튼을 눌러 모달을 연 동안에는 5초가 지나도 배너가 사라지지 않는다(타이머 취소)
    await pg.wait_for_timeout(4800)
    gb = await pg.evaluate("() => ({ modal: !!document.querySelector('#instGuide'), banner: (() => { const h = document.querySelector('#hInstWrap'); return { hidden: h.hidden, h: Math.round(h.getBoundingClientRect().height), cls: h.className }; })() })")
    check(f"[{tag}] 📲 앱 설치로 모달을 연 동안 5초가 지나도 배너 유지(타이머 취소 · instb-paused) — 아직 숨김 잠금 전",
          gb["modal"] and not gb["banner"]["hidden"] and gb["banner"]["h"] >= 44 and "instb-paused" in gb["banner"]["cls"],
          gb)
    # 확인으로 닫으면 배너 숨김 고정
    await pg.click("#instGuide .instg-ok")
    await pg.wait_for_timeout(250)
    bb = await pg.evaluate(BANNER_STATE)
    check(f"[{tag}] 안내 모달 [확인] 닫기 → 배너 숨김 · instBannerDismissedThisSession=true",
          bb["hidden"] and bb["dis"] is True, {"hidden": bb["hidden"], "dis": bb["dis"]})
    await pg.click('#tabbar button[data-nav="market"]')
    await pg.wait_for_timeout(300)
    await pg.click('#tabbar button[data-nav="home"]')
    await pg.wait_for_timeout(400)
    bb2 = await pg.evaluate(BANNER_STATE)
    check(f"[{tag}] 설치 처리 뒤 시장 → 홈 탭 왕복에도 배너 재등장 없음", bb2["hidden"] and bb2["h"] == 0, bb2)
    ferr = [e for e in errs if not foreign_err(e)]
    check(f"[{tag}] 카톡 검수 JS 페이지 예외 0 · 콘솔 에러 0", len(perr) == 0 and len(ferr) == 0,
          {"pageerror": perr[:3], "console": ferr[:5]})
    await ctx.close()


async def run_standalone(browser, base, tag):
    """설치된 PWA(standalone) — 초록 배지 + ✕ 비겹침 · 배너 5초 자동 숨김"""
    ctx, pg, errs, perr = await new_page(browser, base, tag, standalone=True)
    st = await pg.evaluate("() => ({ sa: isStandalone(), b: (() => { const h = document.querySelector('#hInstWrap'); const r = h.getBoundingClientRect(); return { hidden: h.hidden, h: Math.round(r.height), txt: h.innerText.replace(/\\s+/g, ' ').trim() }; })() })")
    check(f"[{tag}] standalone 에서도 첫 진입 배너 노출(5초 자동 숨김 대상)",
          st["sa"] is True and st["b"]["hidden"] is False and st["b"]["h"] >= 44 and "마켓라이브 앱 설치" in st["b"]["txt"], st)
    await pg.click("#hInstWrap [data-instgo]")
    await pg.wait_for_timeout(400)
    g = await pg.evaluate(GUIDE_STATE)
    og = overlap(g["x"], g["badgeBox"]) if g else -1
    oh = overlap(g["x"], g["hdBox"]) if g else -1
    check(f"[{tag}] standalone 가이드 — '✅ 이미 앱으로 설치되어 실행 중이에요' 초록 배지 · ✕와 바운딩 박스 충돌 0 · 헤더와도 비겹침",
          bool(g) and g["badge"] == "✅ 이미 앱으로 설치되어 실행 중이에요" and og == 0 and oh == 0
          and g["badgeBox"]["r"] <= g["x"]["l"] and g["x"]["b"] <= g["hdBox"]["t"] + 2,
          {"x": g["x"] if g else None, "badge": g["badgeBox"] if g else None, "overlap": og})
    check(f"[{tag}] standalone 가이드 — 기본 탭 크롬(비카톡 UA) · 탭 4종 · 잘림 0 · 미니 플레이어 정상",
          bool(g) and any(t.endswith("*") and "크롬" in t for t in g["tabs"]) and len(g["tabs"]) == 4
          and len(g["tabOverflow"]) == 0 and g["hits"] >= 1, {"tabs": g["tabs"] if g else None})
    await pg.screenshot(path=os.path.join(OUT, f"v499c-{tag}-standalone-clean.png"))
    await pg.click("#instGuide .instg-ok")
    await pg.wait_for_timeout(250)
    bb = await pg.evaluate(BANNER_STATE)
    check(f"[{tag}] standalone — 가이드 닫으면 배너 숨김 고정(세션 잠금)",
          bb["hidden"] and bb["dis"] is True, {"hidden": bb["hidden"], "dis": bb["dis"]})
    ferr = [e for e in errs if not foreign_err(e)]
    check(f"[{tag}] standalone JS 페이지 예외 0 · 콘솔 에러 0", len(perr) == 0 and len(ferr) == 0,
          {"pageerror": perr[:3], "console": ferr[:5]})
    await ctx.close()


async def run_iphone_ua(browser, base, tag):
    """iPhone Safari UA — 기본 탭 아이폰 유지(회귀)"""
    ctx, pg, errs, perr = await new_page(browser, base, tag, ua=UA_IPHONE)
    await pg.click("#hInstWrap [data-instgo]")
    await pg.wait_for_timeout(350)
    g = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] iPhone UA → 기본 탭 '🍎 아이폰 · 사파리' 자동 선택(회귀) · 카톡 탭도 함께 존재",
          bool(g) and any(t.endswith("*") and "아이폰" in t for t in g["tabs"]) and len(g["tabs"]) == 4
          and any("카톡" in t for t in g["tabs"]), {"tabs": g["tabs"] if g else None})
    await pg.click("#instGuide .instg-x")
    await pg.wait_for_timeout(200)
    check(f"[{tag}] 모달 ✕ 닫기 → 모달 제거 · 배너 숨김 고정",
          await pg.evaluate("() => !document.querySelector('#instGuide') && document.querySelector('#hInstWrap').hidden"))
    ferr = [e for e in errs if not foreign_err(e)]
    check(f"[{tag}] JS 페이지 예외 0 · 콘솔 에러 0", len(perr) == 0 and len(ferr) == 0,
          {"pageerror": perr[:3], "console": ferr[:5]})
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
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
                await run_banner_5s(b, base, tag)
                await run_kakao(b, base, tag)
                await run_standalone(b, base, tag)
                await run_iphone_ua(b, base, tag)
            finally:
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.9c", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v499c-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""v4.9.9b 검수 — 📲 설치 배너 상시노출(standalone 포함) · 설치 안내 미니 애니메이션 플레이어

  · 정적: 버전(v4.9.9b) · installBannerPaint 에서 standalone 숨김 제거(쿨다운만 숨김) · standalone 클릭 시 가이드 모달
          · INST_SAY 4개국어(배지·경고·3단계·일시정지/재생·미니 UI 라벨) · UA 기본 탭(ios/samsung/chrome) · 인앱 경고 정규식
          · 미니 플레이어: instPhoneHTML(폰 목업·펄스 링 .ig-hit·탭 포인터 .ig-tap) · 진행바 · ⏸/▶ · 1·2·3 이동
          · 2.2초 자동 전환(INST_IG_MS) · 자동 닫힘 타이머 제거
  · 브라우저 라이브(390×844):
      홈 배너 노출 → 가이드 모달(크롬 기본 탭) → 폰 목업·펄스링·탭포인터·진행바 → 2.4초 뒤 자동 다음 단계 → 3→1 반복
      → ⏸ 일시정지(단계 멈춤·라벨 ▶ 재생) → ▶ 재생 재개 → 1·2·3 클릭 이동 → 탭 전환(삼성 ≡ / 아이폰 ↗) → 확인 닫기
      → 12초 경과에도 자동 닫힘 없음 → ✕ 닫기 → 배너 ✕ 7일 쿨다운
      → standalone 에뮬레이트: 배너 노출 유지 · 가이드 상단 '✅ 이미 앱으로 설치되어 실행 중이에요' 배지
      → SamsungBrowser UA → 기본 탭 삼성 인터넷 · iPhone Safari UA → 기본 탭 아이폰 · KAKAOTALK UA → 경고 배너
      → JS 예외 0 · 콘솔 에러 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499b.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499b.py            # 라이브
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
UA_SAMSUNG = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
              "(KHTML, like Gecko) SamsungBrowser/25.0 Chrome/121.0.0.0 Mobile Safari/537.36")
UA_IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1")
UA_KAKAO = ("Mozilla/5.0 (Linux; Android 14; SM-S918N; wv) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Version/4.0 Chrome/126.0.0.0 Mobile Safari/537.36 KAKAOTALK 10.4.0")
PORT = 8896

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

    check("버전 — app.js v4.9.9b · v480_widgets 4.9.9b · sw.js ml-v4.9.9b · index.html ?v=4.9.9b (15곳↑, 4.9.9a 쿼리 없음)",
          "const VERSION = 'v4.9.9b';" in js and "const VERSION = '4.9.9b';" in w480
          and "const VERSION = 'ml-v4.9.9b';" in sw and idx.count("?v=4.9.9b") >= 15
          and not re.search(r"\?v=4\.9\.9a", idx))

    # 1) 배너 상시노출
    m = re.search(r"function installBannerPaint\(\) \{(.*?)\n\}", js, re.S)
    fbp = m.group(1) if m else ""
    check("설치 배너 — installBannerPaint 에서 isStandalone() 숨김 제거 · instCooling(7일 쿨다운)일 때만 hidden",
          "instCooling()" in fbp and "isStandalone()" not in fbp and "host.hidden = true; host.innerHTML = ''; return;" in fbp
          and "host.hidden = false;" in fbp and "if (isStandalone() || instCooling())" not in js)
    check("설치 배너 — standalone 에서 탭하면 네이티브 prompt 대신 설치 안내 모달(openInstallGuide)을 연다",
          "if (isStandalone()) { openInstallGuide(); return; }" in js)
    check("설치 배너 — ✕ 닫기 7일 쿨다운 유지(ml.install.banner.cd.1) · beforeinstallprompt 즉시 prompt() 유지",
          "ml.install.banner.cd.1" in js and "Date.now() + 7 * 24 * 3600 * 1000" in js
          and "if (bip && bip.prompt) {" in js and "bip.prompt();" in js)

    # 2) 4개국어 문구
    check("4개국어 — 설치됨 배지(✅ 이미 앱으로 설치되어 실행 중이에요) · 인앱 경고 배너 4개국어",
          "gInstalled: '✅ 이미 앱으로 설치되어 실행 중이에요'" in js
          and "gInstalled: '✅ Already installed and running as an app'" in js
          and "gInstalled: '✅ 已作为应用安装并正在运行'" in js
          and "gInstalled: '✅ すでにアプリとしてインストール済み・実行中です'" in js
          and "gWarn: '⚠️ 카톡 등 앱 안에서는 설치가 안 돼요 → 오른쪽 위/아래 ⋮ → [다른 브라우저로 열기]를 먼저 눌러 주세요'" in js
          and js.count("gWarn:") == 4 and js.count("gInstalled:") == 4)
    check("4개국어 — 3단계 문구(아이폰·삼성 인터넷·크롬) 지정 문안 그대로",
          "gIphone1: '하단 가운데 공유(↗) 버튼 누르기', gIphone2: '메뉴 내려서 [홈 화면에 추가] 선택', gIphone3: '오른쪽 위 [추가] 누르면 끝!'" in js
          and "gSamsung1: '하단 오른쪽 메뉴(≡) 누르기', gSamsung2: '[현재 페이지 추가] → [홈 화면] 선택', gSamsung3: '[추가] 누르면 끝!'" in js
          and "gChrome1: '오른쪽 위 메뉴(⋮) 누르기', gChrome2: '[홈 화면에 추가] 또는 [앱 설치] 선택', gChrome3: '[설치] 누르면 끝!'" in js
          and js.count("gIphone3:") == 4 and js.count("gSamsung3:") == 4 and js.count("gChrome3:") == 4)
    check("4개국어 — 자동 재생 안내(gFoot)·일시정지/재생(gPause/gPlay)·미니 UI 라벨(sc* 11종) 4개국어",
          js.count("gPause:") == 4 and js.count("gPlay:") == 4 and js.count("gFoot:") == 4
          and js.count("scAdd:") == 4 and js.count("scInstallApp:") == 4 and js.count("scAddHome:") == 4
          and "gFoot: '▶ 자동 재생 — 단계 1·2·3을 눌러 바로 볼 수 있어요'" in js)

    # 3) 가이드 모달 구조·로직
    check("설치 가이드 — UA 기본 탭(ios→iphone · SamsungBrowser→samsung · 그 외 chrome) · 인앱 정규식(KAKAOTALK|NAVER|Instagram|FBAN|FBAV|Line/|; wv))",
          "let cur = ios ? 'iphone' : samsung ? 'samsung' : 'chrome';" in js
          and "const samsung = /SamsungBrowser/i.test(ua);" in js
          and "/KAKAOTALK|NAVER|Instagram|FBAN|FBAV|Line\\/|; wv\\)/i.test(ua)" in js)
    check("설치 가이드 — standalone 배지(#instgInstalled)·인앱 경고(#instgWarn) 모달 상단 렌더 · 탭 3개 · 3단계 목록",
          "standalone ? `<div class=\"instg-badge\" id=\"instgInstalled\">${escHtml(S.gInstalled)}</div>` : ''" in js
          and "inapp ? `<div class=\"instg-warn\" id=\"instgWarn\">${escHtml(S.gWarn)}</div>` : ''" in js
          and "steps: [S.gIphone1, S.gIphone2, S.gIphone3]" in js
          and "steps: [S.gSamsung1, S.gSamsung2, S.gSamsung3]" in js
          and "steps: [S.gChrome1, S.gChrome2, S.gChrome3]" in js)
    check("미니 플레이어 — instPhoneHTML: 폰 목업 #instgScreen · 펄스 링 .ig-hit · 탭 포인터 👆 .ig-tap · 탭/단계별 장면 9종",
          "function instPhoneHTML(tab, step, S)" in js
          and "const hit = (inner) => `<span class=\"ig-hit\">${inner}${tap}</span>`;" in js
          and "class=\"ig-tap\" aria-hidden=\"true\">👆</i>" in js
          and '<div class="instg-phone"><div class="instg-screen" id="instgScreen"></div></div>' in js
          and all(k in js for k in ("ig-sheet", "ig-drop", "ig-dlg", "ig-share", "ig-addtx")))
    check("미니 플레이어 — 진행바 #instgProg · ⏸ 일시정지/▶ 재생 토글(data-igp) · 단계 번호 1·2·3 클릭 이동(data-ign) · 2.2초 자동 반복(INST_IG_MS)",
          "const INST_IG_MS = 2200;" in js and "id=\"instgProgBar\"" in js and "id=\"instgProg\"" in js
          and "data-igp=\"1\"" in js and "data-ign=\"${n}\"" in js
          and "if (elapsed >= INST_IG_MS) { elapsed = 0; step = (step + 1) % 3; paintScene(); return; }" in js
          and "if (t.hasAttribute('data-igp')) { playing = !playing; paintPlay(); return; }" in js
          and "if (t.hasAttribute('data-ign')) { step = Math.max(0, Math.min(2," in js)
    check("자동 닫힘 제거 — setTimeout(closeInstallGuide, 10000) 없음 · 확인/✕ 로만 닫힘 · 연출 CSS(igRing·igTap·instg-phone·instg-prog)",
          "setTimeout(closeInstallGuide" not in js and "instGuideLeft = 10" not in js
          and "@keyframes igRing" in css and "@keyframes igTap" in css
          and ".instg-phone{" in css and ".instg-prog{" in css and ".instg-num.on{" in css
          and ".instg-badge{" in css and ".instg-warn{" in css and ".ig-paused .ig-hit::after" in css)


# ══════════════════════════════════════════════════════════════════════
# B) 브라우저 검사
# ══════════════════════════════════════════════════════════════════════
BANNER_STATE = """() => {
  const h = document.querySelector('#hInstWrap');
  if (!h) return { missing: true };
  const r = h.getBoundingClientRect();
  return {
    hidden: h.hidden, h: r.height, top: r.top, bottom: r.bottom,
    txt: h.innerText.replace(/\\s+/g, ' ').trim(),
    cd: (() => { try { return JSON.parse(localStorage.getItem('ml.install.banner.cd.1') || '0'); } catch (e) { return 0; } })(),
  };
}"""

GUIDE_STATE = """() => {
  const g = document.querySelector('#instGuide');
  if (!g) return null;
  const m = g.querySelector('.instg-modal').getBoundingClientRect();
  const scr = g.querySelector('#instgScreen');
  const hit = scr ? scr.querySelector('.ig-hit') : null;
  return {
    txt: g.innerText.replace(/\\s+/g, ' ').trim(),
    modal: { w: m.width, h: m.height, top: m.top, bottom: m.bottom },
    tabs: [...g.querySelectorAll('.instg-tab')].map((b) => b.textContent.trim() + (b.classList.contains('on') ? '*' : '')),
    steps: [...g.querySelectorAll('.instg-step')].map((s) => (s.classList.contains('on') ? '*' : '') + s.textContent.replace(/\\s+/g, ' ').trim()),
    curStep: (() => { const s = g.querySelector('.instg-step.on'); return s ? [...g.querySelectorAll('.instg-step')].indexOf(s) : -1; })(),
    nums: [...g.querySelectorAll('.instg-num')].map((b) => b.textContent.trim() + (b.classList.contains('on') ? '*' : '')),
    play: (g.querySelector('[data-igp]') || {}).textContent,
    progW: (g.querySelector('#instgProg') || { style: {} }).style.width,
    hits: scr ? scr.querySelectorAll('.ig-hit').length : 0,
    taps: scr ? scr.querySelectorAll('.ig-tap').length : 0,
    hitTxt: scr ? [...scr.querySelectorAll('.ig-hit')].map((h) => h.textContent.replace(/👆/g, '').replace(/\\s+/g, ' ').trim()) : [],
    screenTxt: scr ? scr.innerText.replace(/\\s+/g, ' ').trim() : '',
    hasPhone: !!g.querySelector('.instg-phone'),
    paused: g.classList.contains('ig-paused'),
    badge: (g.querySelector('#instgInstalled') || { textContent: null }).textContent,
    warn: (g.querySelector('#instgWarn') || { textContent: null }).textContent,
    ringAnim: hit ? getComputedStyle(hit, '::after').animationName : null,
    tapAnim: scr && scr.querySelector('.ig-tap') ? getComputedStyle(scr.querySelector('.ig-tap')).animationName : null,
  };
}"""


async def wait_until(pg, expr, ms=20000):
    try:
        await pg.wait_for_function(expr, timeout=ms)
        return True
    except Exception:
        return False


def foreign_err(e):
    s = (e or "").lower()
    return any(k in s for k in ("favicon", "net::err_", "upbit", "websocket", "failed to load resource"))


async def bust_routes(pg):
    async def bust(route):
        await route.continue_(url=route.request.url.split("?")[0] + f"?v=499b&t={int(time.time())}")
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


async def load_home(pg, base):
    await pg.goto(base, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1600)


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

    # ── 1) 홈 상단 배너
    b = await pg.evaluate(BANNER_STATE)
    check(f"[{tag}] 홈 상단 #hInstWrap 앱 설치 배너 노출 · '마켓라이브 앱 설치 · 📲 앱 설치'",
          not b.get("hidden") and b.get("h", 0) >= 44 and "마켓라이브 앱 설치" in (b.get("txt") or "")
          and "앱 설치" in (b.get("txt") or ""), {"h": b.get("h"), "txt": b.get("txt")})

    # 클릭 → 가이드 모달 (안드로이드 크롬 UA → 기본 탭 크롬)
    await pg.click("#hInstWrap [data-instgo]")
    await pg.wait_for_timeout(350)
    g = await pg.evaluate(GUIDE_STATE)
    opened_at = time.time()
    check(f"[{tag}] 배너 클릭 → 설치 안내 모달 오픈 · UA(크롬) 기본 탭 자동 선택 · 3단계(오른쪽 위 ⋮ → 홈 화면에 추가/앱 설치 → 설치) · 화면 안에 표시",
          bool(g) and any(t.endswith("*") and "크롬" in t for t in g["tabs"]) and len(g["steps"]) == 3
          and "오른쪽 위 메뉴(⋮) 누르기" in g["steps"][0] and g["steps"][0].startswith("*")
          and "[홈 화면에 추가] 또는 [앱 설치] 선택" in g["steps"][1] and "[설치] 누르면 끝!" in g["steps"][2]
          and g["modal"]["h"] > 400 and g["modal"]["top"] > 0 and g["modal"]["bottom"] < 844,
          {"tabs": g["tabs"] if g else None, "steps": g["steps"] if g else None, "modal": g["modal"] if g else None})
    check(f"[{tag}] 미니 플레이어 — 폰 목업 · 펄스 링(.ig-hit/igRing) · 탭 포인터(👆 .ig-tap/igTap) · 진행바 · 단계 번호 1·2·3 · ⏸ 일시정지 버튼",
          bool(g) and g["hasPhone"] and g["hits"] >= 1 and g["taps"] >= 1 and g["ringAnim"] == "igRing"
          and g["tapAnim"] == "igTap" and "1*" in g["nums"] and g["play"] == "⏸ 일시정지"
          and "⋮" in g["screenTxt"] and re.match(r"^\d+(\.\d+)?%$", g["progW"] or "") is not None,
          {"hits": g["hits"] if g else None, "ring": g["ringAnim"] if g else None, "prog": g["progW"] if g else None})
    pw1 = await pg.evaluate("() => document.querySelector('#instgProg').style.width")
    await pg.wait_for_timeout(700)
    pw2 = await pg.evaluate("() => document.querySelector('#instgProg').style.width")
    check(f"[{tag}] 진행 바가 시간에 따라 채워짐(0→100% 루프) — 0.7초 사이 폭 증가", pw1 != pw2, {"t0": pw1, "t1": pw2})
    await pg.screenshot(path=os.path.join(OUT, f"v499b-{tag}-install-guide.png"))

    # 2.4초 뒤 자동 다음 단계(2단계 — 크롬 드롭다운 [홈 화면에 추가]/[앱 설치] 반짝임)
    await pg.wait_for_timeout(1900)
    g2 = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] 2.2초 자동 전환 — 1단계 → 2단계 · 장면에 드롭다운 메뉴([홈 화면에 추가]·[앱 설치])와 펄스 링",
          bool(g2) and g2["curStep"] == 1 and "홈 화면에 추가" in g2["screenTxt"] and "앱 설치" in g2["screenTxt"]
          and g2["hits"] >= 2 and "2*" in g2["nums"],
          {"step": g2["curStep"] if g2 else None, "hits": g2["hits"] if g2 else None, "screen": (g2["screenTxt"] if g2 else "")[:120]})
    await pg.screenshot(path=os.path.join(OUT, f"v499b-{tag}-install-guide-detail.png"))

    # ⏸ 일시정지 — 단계가 멈춤
    await pg.click('#instGuide [data-igp="1"]')
    await pg.wait_for_timeout(150)
    gp = await pg.evaluate(GUIDE_STATE)
    st_p = gp["curStep"]
    await pg.wait_for_timeout(2600)
    gp2 = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] ⏸ 일시정지 — 라벨 '▶ 재생' · ig-paused · 2.6초 지나도 단계 그대로",
          gp["play"] == "▶ 재생" and gp["paused"] and gp2["curStep"] == st_p and gp2["play"] == "▶ 재생",
          {"step0": st_p, "step1": gp2["curStep"], "play": gp["play"]})
    # ▶ 재생 재개 → 다시 진행
    await pg.click('#instGuide [data-igp="1"]')
    await pg.wait_for_timeout(150)
    gr = await pg.evaluate(GUIDE_STATE)
    await pg.wait_for_timeout(2500)
    gr2 = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] ▶ 재생 — 라벨 '⏸ 일시정지' 복귀 · 다시 다음 단계로 자동 진행",
          gr["play"] == "⏸ 일시정지" and not gr["paused"] and gr2["curStep"] != gr["curStep"],
          {"from": gr["curStep"], "to": gr2["curStep"], "play": gr["play"]})

    # 단계 번호 클릭 이동 — 3단계 [설치] 다이얼로그
    await pg.click('#instGuide [data-ign="3"]')
    await pg.wait_for_timeout(200)
    g3 = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] 단계 번호 3 클릭 → 3단계로 즉시 이동 · '앱 설치' 다이얼로그 [설치] 버튼 반짝임",
          g3["curStep"] == 2 and "3*" in g3["nums"] and "앱 설치" in g3["screenTxt"] and "설치" in g3["hitTxt"][-1],
          {"hit": g3["hitTxt"], "screen": g3["screenTxt"][:100]})
    # 반복 재생 — 3단계 다음은 1단계로
    await pg.wait_for_timeout(2350)
    g4 = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] 반복 재생 — 3단계 다음에 1단계로 되돌아감(루프)", g4["curStep"] == 0 and "1*" in g4["nums"], {"step": g4["curStep"]})

    # 탭 전환 — 삼성 인터넷(하단 ≡) / 아이폰(공유 ↗)
    await pg.click('#instGuide [data-igt="samsung"]')
    await pg.wait_for_timeout(200)
    gs = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] 탭 전환 — 삼성 인터넷: '하단 오른쪽 메뉴(≡) 누르기' · 장면에 ≡·하단 바 · 1단계로 리셋",
          any(t.endswith("*") and "삼성 인터넷" in t for t in gs["tabs"]) and gs["curStep"] == 0 and "하단 오른쪽 메뉴(≡) 누르기" in gs["steps"][0]
          and "≡" in gs["hitTxt"][-1] and "🏠" not in gs["screenTxt"],
          {"steps": gs["steps"], "hit": gs["hitTxt"]})
    await pg.click('#instGuide [data-igt="iphone"]')
    await pg.wait_for_timeout(200)
    gi = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] 탭 전환 — 아이폰·사파리: '하단 가운데 공유(↗) 버튼 누르기' · 장면에 ↗ 공유 버튼 반짝임",
          any(t.endswith("*") and "아이폰 · 사파리" in t for t in gi["tabs"]) and "하단 가운데 공유(↗) 버튼 누르기" in gi["steps"][0]
          and "↗" in gi["hitTxt"][-1], {"hit": gi["hitTxt"], "steps": gi["steps"]})
    await pg.click('#instGuide [data-igt="samsung"]')
    await pg.click('#instGuide [data-ign="2"]')
    await pg.wait_for_timeout(200)
    gs2 = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] 삼성 인터넷 2단계 — 시트에 '현재 페이지 추가 → 홈 화면' 반짝임",
          "현재 페이지 추가" in gs2["screenTxt"] and "홈 화면" in gs2["hitTxt"][-1], {"hit": gs2["hitTxt"]})
    await pg.click('#instGuide [data-igt="iphone"]')
    await pg.click('#instGuide [data-ign="3"]')
    await pg.wait_for_timeout(200)
    gi3 = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] 아이폰 3단계 — 상단 우측 [추가] 반짝임 · '홈 화면에 추가' 확인 화면",
          "추가" in gi3["hitTxt"][-1] and "홈 화면에 추가" in gi3["screenTxt"], {"hit": gi3["hitTxt"], "screen": gi3["screenTxt"][:90]})

    # 자동 닫힘 없음 — 열고 12초 지나도 모달 유지
    left = 12.5 - (time.time() - opened_at)
    if left > 0:
        await pg.wait_for_timeout(int(left * 1000))
    still = await pg.evaluate("() => !!document.querySelector('#instGuide')")
    check(f"[{tag}] 자동 닫힘 없음 — 모달 연 뒤 12.5초 지나도 그대로 열려 있음(확인/✕ 로만 닫힘)", still)

    # 확인 버튼으로 닫기
    await pg.click("#instGuide .instg-ok")
    await pg.wait_for_timeout(200)
    check(f"[{tag}] [확인] 클릭 → 모달 닫힘 · 타이머 정리", await pg.evaluate("() => !document.querySelector('#instGuide')"))

    # 다시 열어 ✕ 닫기
    await pg.click("#hInstWrap [data-instgo]")
    await pg.wait_for_timeout(300)
    await pg.click("#instGuide .instg-x")
    await pg.wait_for_timeout(200)
    check(f"[{tag}] 모달 ✕ 닫기 → 모달 제거", await pg.evaluate("() => !document.querySelector('#instGuide')"))

    # 배너 ✕ → 7일 쿨다운
    await pg.click("#hInstWrap [data-instx]")
    await pg.wait_for_timeout(200)
    b3 = await pg.evaluate(BANNER_STATE)
    now = time.time() * 1000
    check(f"[{tag}] 배너 ✕ 닫기 → 숨김 · 쿨다운 ≈ 7일(ml.install.banner.cd.1)",
          b3["hidden"] and 6.9 * 86400 * 1000 < (b3["cd"] - now) < 7.1 * 86400 * 1000,
          {"hidden": b3["hidden"], "days": round((b3["cd"] - now) / 86400000, 2)})
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1000)
    check(f"[{tag}] 닫은 뒤 새로고침해도 배너 숨김 유지(쿨다운)",
          (await pg.evaluate(BANNER_STATE))["hidden"])

    ferr = [e for e in errs if not foreign_err(e)]
    check(f"[{tag}] JS 페이지 예외 0 · 콘솔 에러 0 (외부 업비트 429 등 제외)", len(perr) == 0 and len(ferr) == 0,
          {"pageerror": perr[:3], "console": ferr[:5]})
    await ctx.close()


async def run_standalone(browser, base, tag):
    """설치된 PWA(display-mode: standalone) — 배너 상시 노출 + 가이드 '이미 설치됨' 배지"""
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:300]))
    await pg.add_init_script("""
      const om = window.matchMedia.bind(window);
      window.matchMedia = (q) => /display-mode:\\s*standalone/.test(q)
        ? { matches: true, media: q, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){} }
        : om(q);
    """)
    await bust_routes(pg)
    await load_home(pg, base)
    await dismiss_banner(pg)
    st = await pg.evaluate("() => ({ sa: isStandalone(), b: (() => { const h = document.querySelector('#hInstWrap'); const r = h.getBoundingClientRect(); return { hidden: h.hidden, h: r.height, txt: h.innerText.replace(/\\s+/g, ' ').trim() }; })() })")
    check(f"[{tag}] 설치된 PWA(display-mode: standalone)에서도 홈 상단 앱 설치 배너가 숨겨지지 않고 노출",
          st["sa"] is True and st["b"]["hidden"] is False and st["b"]["h"] >= 44 and "마켓라이브 앱 설치" in st["b"]["txt"], st)
    await pg.screenshot(path=os.path.join(OUT, f"v499b-{tag}-standalone-install.png"))

    await pg.click("#hInstWrap [data-instgo]")
    await pg.wait_for_timeout(400)
    g = await pg.evaluate(GUIDE_STATE)
    check(f"[{tag}] standalone 에서 배너 클릭 → 가이드 모달 상단에 '✅ 이미 앱으로 설치되어 실행 중이에요' 배지 · 미니 플레이어 정상",
          bool(g) and g["badge"] == "✅ 이미 앱으로 설치되어 실행 중이에요" and g["hasPhone"] and g["hits"] >= 1
          and len(g["steps"]) == 3, {"badge": g["badge"] if g else None})
    await pg.screenshot(path=os.path.join(OUT, f"v499b-{tag}-standalone-guide.png"))
    await pg.click("#instGuide .instg-ok")
    await pg.wait_for_timeout(200)
    check(f"[{tag}] standalone 가이드 [확인] 닫기", await pg.evaluate("() => !document.querySelector('#instGuide')"))
    ferr = [e for e in errs if not foreign_err(e)]
    check(f"[{tag}] standalone JS 페이지 예외 0 · 콘솔 에러 0", len(perr) == 0 and len(ferr) == 0,
          {"pageerror": perr[:3], "console": ferr[:5]})
    await ctx.close()


async def run_ua(browser, base, tag, ua, expect_tab, expect_hit, name):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    locale="ko-KR", user_agent=ua, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:300]))
    await bust_routes(pg)
    await load_home(pg, base)
    await dismiss_banner(pg)
    await pg.evaluate("() => { try { localStorage.removeItem('ml.install.banner.cd.1'); } catch (e) {} }")
    await pg.click("#hInstWrap [data-instgo]")
    await pg.wait_for_timeout(400)
    g = await pg.evaluate(GUIDE_STATE)
    ok = bool(g) and any(t.endswith("*") and expect_tab in t for t in g["tabs"]) and expect_hit in (g["hitTxt"][-1] if g["hitTxt"] else "")
    extra = ""
    if "KAKAOTALK" in name:
        ok = bool(g) and g["warn"] is not None and "⚠️ 카톡 등 앱 안에서는 설치가 안 돼요" in g["warn"] and "다른 브라우저로 열기" in g["warn"]
        extra = g["warn"] if g else ""
        await pg.screenshot(path=os.path.join(OUT, f"v499b-{tag}-inapp-warn.png"))
    check(f"[{tag}] {name}", ok, {"tabs": g["tabs"] if g else None, "hit": g["hitTxt"] if g else None, "warn": extra})
    ferr = [e for e in errs if not foreign_err(e)]
    check(f"[{tag}] {name} — JS 페이지 예외 0 · 콘솔 에러 0", len(perr) == 0 and len(ferr) == 0,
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
                await run_mobile(b, base, tag)
                await run_standalone(b, base, tag)
                await run_ua(b, base, tag, UA_SAMSUNG, "삼성 인터넷", "≡", "SamsungBrowser UA → 기본 탭 삼성 인터넷 · 하단 ≡ 반짝임")
                await run_ua(b, base, tag, UA_IPHONE, "아이폰 · 사파리", "↗", "iPhone Safari UA → 기본 탭 아이폰·사파리 · 하단 ↗ 반짝임")
                await run_ua(b, base, tag, UA_KAKAO, "크롬", "⋮", "KAKAOTALK 인앱 UA → 카톡 경고 배너 표시(다른 브라우저로 열기 안내)")
            finally:
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.9b", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v499b-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

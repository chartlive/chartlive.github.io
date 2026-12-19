#!/usr/bin/env python3
"""v4.10.4 검수 — ① OKX USDT 시세 + 상세 [KRW | USDT] 차트 전환
② 안드로이드 뒤로가기 버그 원복(backGuardRearm 완전 삭제 · 제스처 핸들러 안에서만 pushState)
③ 미니게임 5종 조작 버튼 크게 확대 ④ 법당 목탁 리듬 연꽃(🪷) 겹침 판정 리뉴얼
⑤ 이름표 위 황금 별(★) 1~5개 (텍스트 칭호 제거)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4104.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4104.py            # 라이브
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

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8934
ORDER = ["church", "temple", "trading", "mars", "hangang"]

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:560]) if detail != "" else ""))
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


def static_checks():
    idx = read("index.html")
    sw = read("sw.js")
    app = read("app.js")
    wid = read("v480_widgets.js")
    css = read("v480_widgets.css")
    st = read("styles.css")

    # ── 버전·공지 ──
    check("버전 index.html ?v=4.10.4 (4.10.3 쿼리 잔존 0)", "v=4.10.4" in idx and "?v=4.10.3" not in idx)
    check("버전 sw.js ml-v4.10.4", "const VERSION = 'ml-v4.10.4';" in sw)
    check("버전 app.js v4.10.4", "const VERSION = 'v4.10.4';" in app)
    check("버전 v480_widgets.js 4.10.4", "const VERSION = '4.10.4';" in wid)
    check("공지 최신 4.10.4 타임라인", "NOTICE_LATEST = '4.10.4'" in wid and "ver: 'v4.10.4'" in wid)

    # ── ② 뒤로가기 가드 원복 ──
    check("app.js 내 backGuardRearm 0건 (완전 삭제)", "backGuardRearm" not in app)
    bg = re.search(r"function bindBackGuard\(\)\s*\{.*?\n\}", app, re.S)
    body = bg.group(0) if bg else ""
    check("bindBackGuard 본문 존재", bool(body) and "addEventListener('popstate'" in body)
    check("bindBackGuard 안 pushState( 호출 0건", "pushState(" not in body)
    check("bindBackGuard 안 setTimeout 0건", "setTimeout" not in body)
    check("visibilitychange → backGuardBoot() 만 (재장전 없음)",
          "visibilitychange', () => { if (document.visibilityState === 'visible') backGuardBoot(); }" in body)
    check("pageshow → backGuardBoot 만", "pageshow', backGuardBoot" in body)
    npush = len(re.findall(r"history\.pushState\s*\(", app))
    arm = re.search(r"function backGuardArm\(\)\s*\{.*?\n\}", app, re.S)
    check("history.pushState( 호출은 backGuardArm 1곳뿐", npush == 1 and bool(arm) and "pushState(" in arm.group(0), npush)
    pm = re.search(r"window\.addEventListener\('popstate', \(\) => \{.*?\n  \}\);", app, re.S)
    pbody = pm.group(0) if pm else ""
    check("popstate 핸들러에 pushState·backGuardArm·backGuardRearm 0건",
          bool(pbody) and "pushState" not in pbody and "backGuardArm" not in pbody and "backGuardRearm" not in pbody)
    check("popstate 유지: closeTopOverlay → 탭 home → 홈 2초 재클릭 종료 토스트",
          all(k in pbody for k in ["closeTopOverlay()", "setNav('home')", "<= 2000", "한 번 더 누르면 종료돼요"]))
    check("backGuardBoot 는 replaceState 만 (pushState 금지)", "history.replaceState(null, '', location.pathname + location.search)" in app and
          "replaceState" in (re.search(r"function backGuardBoot\(\)\s*\{.*?\n\}", app, re.S) or type("x", (), {"group": lambda s, i: ""})()).group(0))
    for g in ["window.addEventListener('click', onActivate, true)", "window.addEventListener('keydown', onActivate, true)",
              "e.pointerType === 'mouse'", "window.addEventListener('pointerup', (e) => {"]:
        check(f"진짜 사용자 제스처 핸들러 안 동기 backGuardArm 유지: {g[:52]}", g in body)
    check("로드 직후·타이머 재장전 호출 없음", "backGuardRearm" not in app and "rearmT" not in app and "armedAt" not in app)

    # ── ① OKX USDT ──
    for k in ["https://www.okx.com/api/v5/market/tickers?instType=SPOT",
              "https://www.okx.com/api/v5/market/ticker?instId=",
              "https://www.okx.com/api/v5/market/candles?instId=",
              "const OKX = { spot: {}, at: 0, busy: null };", "function okxSpotCandles(it, range, sig)",
              "function okxQuoteOf(it)", "function loadOkxSpot()", "function ensureOkxQuote(sym)",
              "function setCoinCur(cur)", "coinCur: 'KRW'", "data-cur=\"KRW\"", "data-cur=\"USDT\"",
              "id=\"curTabs\"", "r-usdt", "q-usdt", "OKX_SPOT_URL", "OKX_CANDLE_URL"]:
        check(f"app.js OKX USDT 구현: {k[:56]}", k in app)
    check("상세 [KRW | USDT] 전환 탭 = curtabs (KRW·USDT 버튼)",
          "curtabs" in app and 'data-cur="KRW"' in app and 'data-cur="USDT"' in app)
    check("styles.css curtabs · r-usdt · q-usdt 스타일", ".curtabs{" in st and ".r-usdt{" in st and ".qc .q-usdt{" in st)
    check("OKX USDT 차트 소스 분기 (chartData coin → okxSpotCandles)",
          "out = await tryStep((s) => okxSpotCandles(it, range, s), 'OKX 현물');" in app)
    check("OKX 보조 시세 스케줄러 SRC.okx + tick 호출", "okx:     { last:0, min:30000" in app and "run('okx', () => loadOkxSpot(), force)" in app)
    check("차트 캐시 키에 USDT 구분", "CH.coinCur === 'USDT' ? '|USDT' : ''" in app)

    # ── ③ 미니게임 버튼 확대 ──
    for k in [".w480-minigame-card .w480-actbtn{ height:50px; padding:0 14px; font-size:14.5px;",
              ".w480-ramen-tap{ width:100%; max-width:300px; height:58px;",
              ".w480-guess-acts button{ height:58px; border-radius:15px; font-size:17px;",
              ".w480-rocket-tap{ width:100%; max-width:300px; height:58px;",
              ".w480-rhythm-hit{ height:56px; font-size:17px; }"]:
        check(f"v480_widgets.css 버튼 확대 규칙: {k[:52]}", k in css)
    check("v4.10.3 결과 시 컴팩트 배지(.is-result) 규칙 유지", ".w480-game.is-result{" in css and "height:44px" in css)

    # ── ④ 목탁 리듬 연꽃 겹침 ──
    check("가로줄 타이밍 바 제거 (w480-rhythm-line 0건)", "w480-rhythm-line" not in wid and "w480-rhythm-line" not in css)
    for k in ["w480-rhythm-target", "w480-rhythm-ring", "w480-rhythm-core", "fx-perfect", "fx-good", "fx-miss",
              "RH_HIT = 0.5", "RH_PERFECT = 0.065", "RH_GOOD = 0.12", "rhythmSpawnAt(y)"]:
        check(f"리듬 연꽃 타깃 구현: {k}", k in wid or k in css)
    check("타깃 링 CSS: 중앙(50%/50%) 고정 · Perfect/Good/Miss 키프레임",
          "left:50%; top:50%; width:72px; height:72px" in css and "w480RhythmPerfect" in css and "w480RhythmGood" in css and "w480RhythmMiss" in css)

    # ── ④(개정) 법당 별 획득 = 목탁 리듬 5콤보 달성 (108배 아님) ──
    rh_hits = re.search(r"function rhHits\(add\)\s*\{.*?\n    \}", wid, re.S)
    rh_fin = re.search(r"function rhFinish\(\)\s*\{.*?\n    \}", wid, re.S)
    check("법당 별 조건 = 목탁 리듬 5콤보 (rhHits RHY.combo === 5 → clearSet('rhythm'))",
          bool(rh_hits) and "RHY.combo === 5" in rh_hits.group(0) and "clearSet('rhythm')" in rh_hits.group(0),
          (bool(rh_hits), rh_hits.group(0)[:160] if rh_hits else ""))
    check("리듬 완주(rhFinish)만으로는 별 지급 안 함 (clearSet 0건)", bool(rh_fin) and "clearSet(" not in rh_fin.group(0))
    cd = re.search(r"const CLEAR_DEFS = \[(.*?)\];", wid, re.S)
    check("별 클리어 5종에 108배(bows108) 없음 — 108배 버튼은 재미용", bool(cd) and "bows108" not in cd.group(1) and cd.group(1).count("{ k: '") == 5,
          cd.group(1)[:120] if cd else "")
    check("5콤보 안내 문구 일관 (게임 안내·토스트·도움말·공지)",
          "tpRhythmSub: ['내려오는 연꽃이 가운데 연꽃 타깃과 겹치는 순간 터치! 5콤보 달성 시 ★ 획득'" in wid and
          "tpRhythmStar: ['★ 5콤보 달성! 황금 별 획득'" in wid and
          "법당은 🥁 목탁 리듬 5콤보 달성" in app and "법당은 🥁 목탁 리듬 5콤보 달성" in wid)

    # ── ⑤ 별 1~5개 ──
    for k in ["CLEAR_DEFS", "{ k: 'verse'", "{ k: 'rhythm'", "{ k: 'guess'", "{ k: 'ramen'", "{ k: 'rocket'",
              "ACH_COMPAT = { ramenSSS: 'ramen', marsOrbit: 'rocket', streak3: 'guess' }",
              "function clearLoad()", "function clearSet(k)", "function clearCount()", "function starStr(n)",
              "w480-pr-stars", "function paintStars()", "window.addEventListener('ml-clear', paintStars)"]:
        check(f"v480_widgets.js 별 클리어 구현: {k[:56]}", k in wid)
    check("텍스트 칭호 배지 스타일 제거 (.w480-title-tag 규칙 0건)", ".w480-title-tag{" not in css and ".w480-title-tag b{" not in css)
    check("별 스타일: 이름표 위 중앙(bottom:calc(100% + 2px) · translateX(-50%)) 반짝임",
          ".w480-pr-stars{ position:absolute; left:50%; bottom:calc(100% + 2px); transform:translateX(-50%);" in css and "w480StarTwinkle" in css)
    check("말씀·리듬·급등락·라면·로켓 클리어 훅 5곳",
          all(k in wid for k in ["clearSet('verse')", "clearSet('rhythm')", "clearSet('guess')", "clearSet('ramen')", "clearSet('rocket')"]))


async def wait_until(pg, expr, timeout=10000, step=100):
    t0 = time.time()
    while (time.time() - t0) * 1000 < timeout:
        try:
            if await pg.evaluate(expr):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def shot(pg, name):
    p = os.path.join(OUT, name)
    last = None
    for i in range(3):
        try:
            await pg.screenshot(path=p, full_page=False, timeout=45000)
            return p
        except Exception as e:
            last = e
            await pg.wait_for_timeout(500 + 400 * i)
    raise last


async def focus_stage(pg):
    await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); if (e) e.scrollIntoView({block:'center'}); }")
    await pg.wait_for_timeout(280)


async def stage_shot(pg, name):
    try:
        st = await pg.query_selector(".w480-sp-pane.on .w480-pr-3d")
        if st:
            await st.scroll_into_view_if_needed()
            await pg.wait_for_timeout(350)
    except Exception:
        pass
    return await shot(pg, name)


MEASURE_JS = """([panelSel, resSel]) => {
  const st = document.querySelector('.w480-sp-pane.on .w480-pr-3d');
  const cv = st ? st.querySelector('canvas') : null;
  const panel = document.querySelector(panelSel);
  const res = document.querySelector(resSel);
  if (!st || !cv || !panel || !res) return {err:'missing', st:!!st, cv:!!cv, panel:!!panel, res:!!res};
  const sr = st.getBoundingClientRect(), cr = cv.getBoundingClientRect(), rr = res.getBoundingClientRect();
  const ix = Math.max(0, Math.min(rr.right, cr.right) - Math.max(rr.left, cr.left));
  const iy = Math.max(0, Math.min(rr.bottom, cr.bottom) - Math.max(rr.top, cr.top));
  const cover = (ix * iy) / Math.max(1, cr.width * cr.height);
  const cz = {l: cr.left + cr.width * .25, r: cr.left + cr.width * .75, t: cr.top + cr.height * .25, b: cr.top + cr.height * .75};
  const cix = Math.max(0, Math.min(rr.right, cz.r) - Math.max(rr.left, cz.l));
  const ciy = Math.max(0, Math.min(rr.bottom, cz.b) - Math.max(rr.top, cz.t));
  const centralOverlap = (cix * ciy) / Math.max(1, (cz.r - cz.l) * (cz.b - cz.t));
  const centerPointCovered = cr.left + cr.width / 2 >= rr.left && cr.left + cr.width / 2 <= rr.right && cr.top + cr.height / 2 >= rr.top && cr.top + cr.height / 2 <= rr.bottom;
  const resCs = getComputedStyle(res);
  const otherVisible = [...panel.children].filter((e) => e !== res && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().height > 0).map((e) => e.className);
  const btns = [...res.querySelectorAll('button')].filter((b) => getComputedStyle(b).display !== 'none' && b.getBoundingClientRect().height > 0).map((b) => b.textContent.trim());
  return {
    isResult: panel.classList.contains('is-result'), dataResult: panel.getAttribute('data-result') || '',
    resHidden: res.hidden, resDisplay: resCs.display, resVis: !res.hidden && resCs.display !== 'none' && rr.width > 0 && rr.height > 0,
    stageW: Math.round(sr.width * 100) / 100, stageH: Math.round(sr.height * 100) / 100,
    canvasW: Math.round(cr.width * 100) / 100, canvasH: Math.round(cr.height * 100) / 100,
    resW: Math.round(rr.width * 100) / 100, resH: Math.round(rr.height * 100) / 100,
    topPct: Math.round(((rr.top - cr.top) / cr.height) * 1000) / 10,
    bottomGap: Math.round((cr.bottom - rr.bottom) * 100) / 100,
    coverPct: Math.round(cover * 1000) / 10,
    centralOverlapPct: Math.round(centralOverlap * 1000) / 10,
    centerPointCovered, otherVisible, btns,
    resText: res.textContent.replace(/\\s+/g, ' ').trim().slice(0, 120),
  };
}"""


async def measure(pg, panel_sel, res_sel):
    return await pg.evaluate(MEASURE_JS, [panel_sel, res_sel])


def game_result_checks(label, m, want_hidden_others=True):
    ok = (bool(m) and m.get("isResult") and m.get("resVis") and m.get("resH", 999) <= 48 and
          m.get("bottomGap", 999) <= 10 and m.get("topPct", 0) >= 75 and
          m.get("centralOverlapPct", 100) == 0 and not m.get("centerPointCovered") and
          len(m.get("btns", [])) >= 2)
    if want_hidden_others:
        ok = ok and len(m.get("otherVisible", [])) == 0
    check(f"{label} — 결과 배지 하단 컴팩트(중앙 50% 가림 0 · 높이 ≤48 · 다시하기/닫기)", ok, m)


def norm(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


async def run_browser(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA)
    pg = await ctx.new_page()
    page_errs, con_errs, bad_res = [], [], []
    pg.on("pageerror", lambda e: page_errs.append(str(e)))
    pg.on("console", lambda m: con_errs.append(m.text) if m.type == "error" else None)
    pg.on("response", lambda r: bad_res.append((r.status, r.url)) if r.status >= 400 else None)

    await pg.goto(base + "?lang=ko&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    ver = await pg.evaluate("() => VERSION")
    check("페이지 로드 · VERSION v4.10.4", ver == "v4.10.4", ver)
    await pg.wait_for_timeout(800)

    # ═══ ① 코인 탭 OKX USDT 보조 줄 ═══
    await pg.evaluate("() => selectTab('coin')")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => loadOkxSpot().catch(() => 0)")
    ok_rows = await wait_until(pg, "() => [...document.querySelectorAll('#list .row .r-usdt')].filter((e) => /\\$[0-9]/.test(e.textContent)).length >= 5", 12000, 200)
    sub = await pg.evaluate("""() => {
      const rows = [...document.querySelectorAll('#list .row')].map((r) => ({
        id: r.dataset.id,
        krw: ((r.querySelector('.px') || {}).textContent || '').trim(),
        usdt: ((r.querySelector('.r-usdt') || {}).textContent || '').replace(/\\s+/g, ' ').trim(),
        hasUsdt: !!r.querySelector('.r-usdt'),
      }));
      return { rows: rows.slice(0, 8), n: rows.filter((r) => r.hasUsdt).length,
        btc: rows.find((r) => r.id === 'btc') || null, usdt: rows.find((r) => r.id === 'usdt') || null,
        okx: Object.keys((typeof OKX !== 'undefined' && OKX ? OKX.spot : {}) || {}).length };
    }""")
    check("코인 목록 OKX SPOT 시세 로드(§ 5종 이상)", ok_rows and sub["okx"] >= 100, sub["okx"])
    btc = sub.get("btc") or {}
    usdt_row = sub.get("usdt") or {}
    check("BTC 카드 아래 OKX USDT 보조 줄 = `$47,254.1 · +3.31% OKX` 형식",
          bool(re.search(r"^\$[0-9,]+\.[0-9]+\s*·\s*[+-][0-9]+\.[0-9]+%\s*OKX$", btc.get("usdt", ""))) and btc.get("krw", "") != "", btc)
    check("BTC 카드 기존 업비트 원화 가격은 그대로 크게(₩/원 유지)",
          "원" in btc.get("krw", "") or "₩" in btc.get("krw", "") or re.search(r"[0-9]{1,3},[0-9]{3}", btc.get("krw", "")) is not None, btc.get("krw"))
    check("테더(USDT) 자체는 USDT 보조 줄 없이 기존 KRW 표시 유지", ("hasUsdt" in usdt_row and usdt_row.get("hasUsdt") is False and usdt_row.get("krw", "") != ""), usdt_row)
    ov1 = await pg.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: innerWidth})")
    check("코인 탭 390px 가로 넘침 0", ov1["sw"] <= ov1["iw"] + 1, ov1)
    await pg.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(200)
    await shot(pg, f"v4104-{tag}-coin-usdt.png")

    # 홈 글로벌 마켓 코인 카드(BTC·ETH)에도 USDT 보조 줄
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => loadOkxSpot().catch(() => 0)")
    ok_home = await wait_until(pg, "() => { const b = document.querySelector('.qc[data-hid=\"btc\"] .q-usdt'); const e = document.querySelector('.qc[data-hid=\"eth\"] .q-usdt'); return !!b && !!e && /\\$[0-9]/.test(b.textContent) && /\\$[0-9]/.test(e.textContent); }", 6000, 150)
    home_u = await pg.evaluate("() => ({ btc: ((document.querySelector('.qc[data-hid=\"btc\"] .q-usdt') || {}).textContent || '').replace(/\\s+/g,' ').trim(), eth: ((document.querySelector('.qc[data-hid=\"eth\"] .q-usdt') || {}).textContent || '').replace(/\\s+/g,' ').trim() })")
    check("홈 글로벌 마켓 BTC·ETH 카드에도 OKX USDT 보조 줄", ok_home and "OKX" in home_u.get("btc", "") and "OKX" in home_u.get("eth", ""), home_u)

    # ═══ ① 상세 [KRW | USDT] 차트 전환 ═══
    await pg.evaluate("() => selectTab('coin')")
    await pg.wait_for_timeout(500)
    await wait_until(pg, "() => !!document.querySelector('#list .row[data-id=\"btc\"]')", 5000, 100)
    await pg.click('#list .row[data-id="btc"]')
    await wait_until(pg, "() => { const s = document.querySelector('#sheet'); return !!s && !s.hidden && !!document.querySelector('#curTabs'); }", 6000, 100)
    ok_krw = await wait_until(pg, "() => CH.coinCur === 'KRW' && CH.candles && CH.candles.length > 1 && /업비트|Yahoo/.test(CH.src || '')", 20000, 200)
    krw_state = await pg.evaluate("""() => ({ cur: ((document.querySelector('#curTabs [data-cur=\"KRW\"]') || {}).className || ''),
        cur2: ((document.querySelector('#curTabs [data-cur=\"USDT\"]') || {}).className || ''),
        px: ((document.querySelector('#dPrice .d-px') || {}).textContent || '').trim(),
        unit: ((document.querySelector('#dPrice .d-cur') || {}).textContent || '').trim(),
        src: CH.src, n: CH.candles.length })""")
    check("BTC 상세 KRW 기본 — [KRW] 탭 on · 원화 가격 · 업비트 차트", ok_krw and "on" in krw_state["cur"] and "on" not in krw_state["cur2"] and krw_state["unit"] == "원", krw_state)

    await pg.click('#curTabs [data-cur="USDT"]')
    ok_usdt = await wait_until(pg, "() => CH.coinCur === 'USDT' && CH.candles && CH.candles.length > 1 && /OKX 현물/.test(CH.src || '') && /^\\$[0-9]/.test(((document.querySelector('#dPrice .d-px') || {}).textContent || '').trim())", 20000, 200)
    us = await pg.evaluate("""() => {
      const st = [...document.querySelectorAll('#dStats .stat')].map((d) => [ ((d.querySelector('.k')||{}).textContent||'').trim(), ((d.querySelector('.v')||{}).textContent||'').trim() ]);
      const q = okxQuoteOf(CH.item) || {};
      const last = CH.candles[CH.candles.length - 1] || {};
      return { cur: CH.coinCur, px: ((document.querySelector('#dPrice .d-px')||{}).textContent||'').trim(), unit: ((document.querySelector('#dPrice .d-cur')||{}).textContent||'').trim(),
        chg: ((document.querySelector('#dPrice .d-chg')||{}).textContent||'').replace(/\\s+/g,' ').trim(),
        state: ((document.querySelector('#dPrice .d-state')||{}).textContent||'').trim(),
        onUsdt: ((((document.querySelector('#curTabs [data-cur=\"USDT\"]')||{}).className)||'').indexOf('on') >= 0), press: (document.querySelector('#curTabs [data-cur=\"USDT\"]')||{}).getAttribute('aria-pressed'),
        src: CH.src, n: CH.candles.length, q, last, stats: st,
        note: ((document.querySelector('#dNote')||{}).textContent||'').replace(/\\s+/g,' ').trim(),
        srcFoot: ((document.querySelector('#chartSrc')||{}).textContent||'').trim() };
    }""")
    ok_px = bool(re.match(r"^\$[0-9,]+\.[0-9]+$", us.get("px", "")))
    q = us.get("q") or {}
    lastc = us.get("last") or {}
    near_q = (q.get("p") and lastc.get("c") and abs(lastc["c"] / q["p"] - 1) < 0.08)
    check("USDT 탭 on · 현재가 `$47,254.1` 테더 표시 · OKX 현물 상태", ok_usdt and ok_px and us["unit"] == "USDT" and us["onUsdt"] and us["press"] == "true" and "OKX 현물" in us["state"], us["px"] + " / " + us["state"] + " / " + us["chg"])
    check("USDT 등락률 % 표시", bool(re.search(r"[+-][0-9]+\.[0-9]+%|–", us.get("chg", ""))), us.get("chg"))
    check("OKX 현물 캔들 차트 로드(CH.src OKX 현물 · 마지막 봉 ≈ OKX 현재가)", ("OKX 현물" in us.get("src", "") and near_q and us.get("n", 0) > 10), (us.get("src"), us.get("n"), lastc.get("c"), q.get("p")))
    check("통계 칸: 전일 종가(09:00) · 출처 OKX 현물 · $ 값",
          any(k.startswith("출처") and "OKX 현물" in v for k, v in us.get("stats", [])) and any("$" in v for k, v in us.get("stats", [])), us.get("stats", [])[:6])
    check("상세 노트: OKX 현물(BTC-USDT) 기준 + [KRW | USDT] 안내", "OKX 현물" in us.get("note", "") and "KRW | USDT" in us.get("note", ""), us.get("note", "")[:120])
    check("차트 하단 출처 'OKX 현물 · 일봉'", "OKX 현물" in us.get("srcFoot", ""), us.get("srcFoot"))
    await pg.wait_for_timeout(300)
    await shot(pg, f"v4104-{tag}-coin-sheet-usdt.png")

    # KRW로 되돌리기
    await pg.click('#curTabs [data-cur="KRW"]')
    ok_back = await wait_until(pg, "() => CH.coinCur === 'KRW' && ((document.querySelector('#dPrice .d-cur')||{}).textContent||'').trim() === '원' && /업비트|Yahoo/.test(CH.src || '')", 8000, 150)
    check("다시 [KRW] 탭 → 업비트 원화 가격·차트로 복귀", ok_back)
    await pg.click('#sheetClose')
    await pg.wait_for_timeout(400)

    # ═══ ③④⑤ 3D 메타버스 ═══
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=20000)
    await pg.wait_for_timeout(1000)
    st0 = await pg.evaluate("() => window.__ML_SPACES.getState()")
    check("초기 클리어 0개 · 별 0개 · 텍스트 칭호 태그 0건", st0.get("stars") == 0 and st0.get("starStr") == "" and await pg.evaluate("() => document.querySelectorAll('.w480-title-tag').length") == 0, (st0.get("stars"), st0.get("clears")))

    # 법당 — 목탁 리듬 연꽃 타깃
    await pg.click('.w480-sp-tabs [data-space="temple"]')
    await wait_until(pg, "() => window.__ML_TEMPLE3D && window.__ML_TEMPLE3D.getState().ready === true", 12000, 150)
    await pg.wait_for_timeout(500)
    bsz = await pg.evaluate("""() => { const b = document.querySelector('.w480-sp-pane.on .w480-minigame-card .w480-actbtn'); const r = b.getBoundingClientRect(); const cs = getComputedStyle(b);
        return { w: Math.round(r.width), h: Math.round(r.height), fs: parseFloat(cs.fontSize), txt: b.textContent.replace(/\\s+/g,' ').trim() }; }""")
    check("법당 미니게임 카드 버튼 확대 (높이 ≥46px · 글씨 ≥14px)", bsz["h"] >= 46 and bsz["fs"] >= 14, bsz)
    await pg.click('.w480-act-rhythm')
    await focus_stage(pg)
    await pg.wait_for_timeout(500)
    rh0 = await pg.evaluate("""() => {
      const panel = document.querySelector('.w480-sp-pane.on .w480-rhythm');
      const tr = document.querySelector('.w480-sp-pane.on .w480-rhythm-track');
      const tg = document.querySelector('.w480-sp-pane.on .w480-rhythm-target');
      const ring = document.querySelector('.w480-sp-pane.on .w480-rhythm-ring');
      const core = document.querySelector('.w480-sp-pane.on .w480-rhythm-core');
      const hit = document.querySelector('.w480-sp-pane.on .w480-rhythm-hit');
      const trR = tr.getBoundingClientRect(), tgR = tg.getBoundingClientRect(), hR = hit.getBoundingClientRect();
      return { vis: !!panel && !panel.hidden, line: document.querySelectorAll('.w480-rhythm-line').length,
        target: !!tg, ring: !!ring, core: core ? core.textContent : '', coreFs: core ? parseFloat(getComputedStyle(core).fontSize) : 0,
        tcx: Math.round((tgR.left + tgR.width / 2 - (trR.left + trR.width / 2)) * 10) / 10,
        tcy: Math.round((tgR.top + tgR.height / 2 - (trR.top + trR.height / 2)) * 10) / 10,
        hitH: Math.round(hR.height), hitFs: parseFloat(getComputedStyle(hit).fontSize), scoreTxt: (document.querySelector('.w480-sp-pane.on .w480-rhythm-score') || {}).textContent || '' };
    }""")
    check("🥁 목탁 리듬 — 가로줄 0건 · 중앙 고정 연꽃(🪷) 타깃 링(트랙 정중앙)", rh0["vis"] and rh0["line"] == 0 and rh0["target"] and rh0["ring"] and rh0["core"] == "🪷" and abs(rh0["tcx"]) <= 1 and abs(rh0["tcy"]) <= 1, rh0)
    check("🥁 목탁 리듬 타격 버튼 확대 (높이 ≥54px · 글씨 ≥16px)", rh0["hitH"] >= 54 and rh0["hitFs"] >= 16, (rh0["hitH"], rh0["hitFs"]))

    # 겹침 판정 — Perfect / Good / Miss (동기 스폰으로 위치 고정 후 즉시 판정)
    judge = await pg.evaluate("""() => {
      const api = window.__ML_TEMPLE3D;
      api.rhythmClearNotes(); api.rhythmSpawnAt(0.5);
      const note = document.querySelector('.w480-sp-pane.on .w480-rnote');
      const tgt = document.querySelector('.w480-sp-pane.on .w480-rhythm-target');
      const nr = note.getBoundingClientRect(), tr = tgt.getBoundingClientRect();
      const ix = Math.max(0, Math.min(nr.right, tr.right) - Math.max(nr.left, tr.left));
      const iy = Math.max(0, Math.min(nr.bottom, tr.bottom) - Math.max(nr.top, tr.top));
      const tgtArea = Math.min(nr.width * nr.height, tr.width * tr.height);
      const overlap = (ix * iy) / Math.max(1, tgtArea);
      const geom = { dx: Math.round((nr.left + nr.width/2 - tr.left - tr.width/2) * 10)/10, dy: Math.round((nr.top + nr.height/2 - tr.top - tr.height/2) * 10)/10, overlap: Math.round(overlap*100)/100, noteFs: parseFloat(getComputedStyle(note).fontSize) };
      api.rhythmHit();
      const s = api.getState().rhythm;
      const trk = document.querySelector('.w480-sp-pane.on .w480-rhythm-track');
      const jdg = document.querySelector('.w480-sp-pane.on .w480-rhythm-judge');
      return { geom, s, fx: trk.className, judgeTxt: jdg.textContent, judgeCls: jdg.className };
    }""")
    g = judge.get("geom", {})
    s1 = judge.get("s", {})
    check("연꽃이 중앙 타깃과 정확히 겹침(중심 오차 ≤1px · 겹침률 ≥0.8)", abs(g.get("dx", 9)) <= 1 and abs(g.get("dy", 9)) <= 1 and g.get("overlap", 0) >= 0.8, g)
    check("겹침 순간 타격 → PERFECT! · 점수 +10 · fx-perfect 이펙트",
          s1.get("judge") == "PERFECT!" and s1.get("judgeCls") == "perfect" and s1.get("score", 0) >= 10 and s1.get("combo") == 1 and "fx-perfect" in judge.get("fx", "") and "perfect" in judge.get("judgeCls", ""),
          (s1.get("judge"), judge.get("fx"), s1.get("score")))
    await pg.wait_for_timeout(120)
    await stage_shot(pg, f"v4104-{tag}-lotus-rhythm.png")

    await pg.wait_for_timeout(450)
    good = await pg.evaluate("""() => {
      const api = window.__ML_TEMPLE3D; api.rhythmClearNotes(); api.rhythmSpawnAt(0.58); api.rhythmHit();
      const s = api.getState().rhythm; const trk = document.querySelector('.w480-sp-pane.on .w480-rhythm-track');
      return { s, fx: trk.className };
    }""")
    gs1 = good.get("s", {})
    check("살짝 어긋난 겹침(0.08) → GOOD · 점수 +5 · fx-good", gs1.get("judge") == "GOOD" and gs1.get("score", 0) >= 15 and gs1.get("combo") == 2 and "fx-good" in good.get("fx", ""), (gs1.get("judge"), gs1.get("score"), good.get("fx")))
    await pg.wait_for_timeout(450)
    miss = await pg.evaluate("""() => {
      const api = window.__ML_TEMPLE3D; api.rhythmClearNotes(); api.rhythmSpawnAt(0.2); api.rhythmHit();
      const s = api.getState().rhythm; const trk = document.querySelector('.w480-sp-pane.on .w480-rhythm-track');
      return { s, fx: trk.className };
    }""")
    ms1 = miss.get("s", {})
    check("타깃과 안 겹칠 때 타격(0.2) → MISS · 콤보 0 · fx-miss", ms1.get("judge") == "MISS" and ms1.get("combo") == 0 and ms1.get("misses", 0) >= 1 and "fx-miss" in miss.get("fx", ""), (ms1.get("judge"), ms1.get("combo"), miss.get("fx")))

    # 결과 판정 + v4.10.3 컴팩트 결과 배지 유지
    # ★ 법당 별 조건은 '5콤보 달성' — 지금은 콤보 0(미스 후)이므로 완주해도 별을 주지 않는다
    await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__ML_TEMPLE3D.rhythmFinishNow()")
    await pg.wait_for_timeout(300)
    rm = await measure(pg, '[data-pane="temple"] .w480-rhythm', '[data-pane="temple"] .w480-rhythm-res')
    game_result_checks("🥁 목탁 리듬 결과", rm)
    cl0 = await pg.evaluate("() => window.__ML_SPACES.getState()")
    check("법당 별은 5콤보 달성 시에만 — 5콤보 미달(완주만)은 별 0개 (108배 아님)", (not cl0["clears"].get("rhythm")) and cl0["stars"] == 0 and cl0["starStr"] == "", (cl0["stars"], list(cl0["clears"].keys())))
    # 다시 도전 → 4콤보까지는 그대로, 5번째 연속 PERFECT 순간 ★ 획득
    await pg.evaluate("() => window.__ML_TEMPLE3D.openRhythm()")
    await focus_stage(pg)
    await pg.wait_for_timeout(250)
    c4 = await pg.evaluate("""() => { const api = window.__ML_TEMPLE3D; const out = [];
      for (let i = 0; i < 4; i++) { api.rhythmClearNotes(); api.rhythmSpawnAt(0.5); api.rhythmHit();
        const s = api.getState(); const sp = window.__ML_SPACES.getState();
        out.push({ combo: s.rhythm.combo, cleared: !!sp.clears.rhythm, stars: sp.stars }); }
      return out; }""")
    check("목탁 리듬 1~4콤보까지는 아직 별 없음", [c["combo"] for c in c4] == [1, 2, 3, 4] and all((not c["cleared"]) and c["stars"] == 0 for c in c4), c4)
    fifth = await pg.evaluate("""() => { const api = window.__ML_TEMPLE3D; api.rhythmClearNotes(); api.rhythmSpawnAt(0.5); api.rhythmHit();
      const s = api.getState(); const sp = window.__ML_SPACES.getState(); const el = document.querySelector('.w480-sp-pane.on .w480-pr-tag-me .w480-pr-stars');
      return { combo: s.rhythm.combo, clears: Object.keys(sp.clears), stars: sp.stars, starStr: sp.starStr, tagStar: el ? el.textContent : '',
        toast: (document.body.textContent || '').indexOf('황금 별 획득') >= 0,
        sub: ((document.querySelector('.w480-sp-pane.on .w480-rhythm-sub') || {}).textContent || '') }; }""")
    check("🎯 목탁 리듬 5콤보 달성 → 클리어 'rhythm' · 별 1개(★) · 토스트·이름표 별 ★",
          fifth["combo"] == 5 and "rhythm" in fifth["clears"] and fifth["stars"] == 1 and fifth["starStr"] == "★" and fifth["tagStar"] == "★" and fifth["toast"] and "5콤보" in fifth["sub"], fifth)
    await pg.evaluate("() => window.__ML_TEMPLE3D.rhythmFinishNow()")
    await pg.wait_for_timeout(250)
    await pg.click('.w480-rhythm-close')
    await pg.wait_for_timeout(250)

    # ⛪ 황금 말씀 함 → verse
    await pg.click('.w480-sp-tabs [data-space="church"]')
    await pg.wait_for_timeout(600)
    await pg.click('.w480-act-vbox')
    await focus_stage(pg)
    vcond = "() => { const v = window.__ML_PRAYER3D.getState().vbox; return v && v.card === true; }"
    okv = await wait_until(pg, vcond, 8000)
    for _ in range(4):
        if okv:
            break
        await pg.evaluate("() => window.__ML_PRAYER3D.verseNow()")
        okv = await wait_until(pg, vcond, 7000)
    cl2 = await pg.evaluate("() => window.__ML_SPACES.getState()")
    check("📜 황금 말씀 함 뽑기 성공 → 클리어 'verse' · 별 2개(★★)", okv and bool(cl2["clears"].get("verse")) and cl2["starStr"] == "★★", (okv, cl2["starStr"]))
    await pg.evaluate("() => window.__ML_PRAYER3D.closeVerseBox()")
    await pg.wait_for_timeout(250)

    # 🖥️ 5초 급등/급락 → guess (상승/하락 버튼 크기 확인)
    await pg.click('.w480-sp-tabs [data-space="trading"]')
    await wait_until(pg, "() => window.__ML_TRADING3D && window.__ML_TRADING3D.getState().loaded === true", 12000, 150)
    await pg.wait_for_timeout(400)
    await pg.click('.w480-guess-open')
    await focus_stage(pg)
    await pg.wait_for_timeout(300)
    gb = await pg.evaluate("""() => [...document.querySelectorAll('.w480-sp-pane.on .w480-guess-acts button')].map((b) => { const r = b.getBoundingClientRect(); return { h: Math.round(r.height), fs: parseFloat(getComputedStyle(b).fontSize), txt: b.textContent.trim() }; })""")
    check("📈 5초 급등/급락 상승·하락 버튼 확대 (높이 ≥54px · 글씨 ≥16px)", len(gb) == 2 and all(b["h"] >= 54 and b["fs"] >= 16 for b in gb), gb)
    await pg.click('.w480-guess-up')
    await pg.wait_for_timeout(200)
    await pg.evaluate("() => { const g = window.__ML_TRADING3D.getState().guess; window.__ML_TRADING3D.guessSetCur(g.startP * 1.003); window.__ML_TRADING3D.guessFinishNow(); }")
    await wait_until(pg, "() => window.__ML_TRADING3D.getState().guess.phase === 'result'", 3000, 100)
    await pg.wait_for_timeout(180)
    gm = await measure(pg, '[data-pane="trading"] .w480-guess', '[data-pane="trading"] .w480-guess-res')
    game_result_checks("📈 5초 급등/급락 결과", gm)
    cl3 = await pg.evaluate("() => window.__ML_SPACES.getState()")
    check("📈 5초 급등/급락 정답 성공 → 클리어 'guess' · 별 3개(★★★)", bool(cl3["clears"].get("guess")) and cl3["starStr"] == "★★★", cl3["starStr"])
    await pg.click('.w480-guess-close')
    await pg.wait_for_timeout(250)

    # 🌉 황금 라면 → ramen (타이밍 버튼 크기 확인)
    await pg.click('.w480-sp-tabs [data-space="hangang"]')
    await wait_until(pg, "() => window.__ML_HANGANG3D && window.__ML_HANGANG3D.getState().ready === true", 12000, 150)
    await pg.wait_for_timeout(500)
    await pg.click('.w480-act-ramegame')
    await focus_stage(pg)
    await pg.wait_for_timeout(300)
    rb = await pg.evaluate("""() => { const b = document.querySelector('.w480-sp-pane.on .w480-ramen-tap'); const r = b.getBoundingClientRect(); return { h: Math.round(r.height), w: Math.round(r.width), fs: parseFloat(getComputedStyle(b).fontSize) }; }""")
    check("🍜 황금 라면 타이밍 버튼 확대 (높이 ≥54px · 글씨 ≥16px)", rb["h"] >= 54 and rb["fs"] >= 16, rb)
    await pg.evaluate("() => window.__ML_HANGANG3D.ramenTapAt(0.85)")
    await pg.wait_for_timeout(320)
    rm2 = await measure(pg, '[data-pane="hangang"] .w480-ramen', '[data-pane="hangang"] .w480-ramen-res')
    game_result_checks("🍜 황금 라면 결과", rm2)
    cl4 = await pg.evaluate("() => window.__ML_SPACES.getState()")
    check("🍜 황금 라면 SSS 성공 → 클리어 'ramen' · 별 4개(★★★★)", bool(cl4["clears"].get("ramen")) and cl4["starStr"] == "★★★★", cl4["starStr"])
    await pg.click('.w480-ramen-close')
    await pg.wait_for_timeout(250)

    # 🚀 로켓 발사 → rocket (점화 버튼 크기 확인)
    await pg.click('.w480-sp-tabs [data-space="mars"]')
    okm = await wait_until(pg, "() => window.__ML_MARS3D && window.__ML_MARS3D.getState().ready === true && window.__ML_MARS3D.getState().three === true", 12000, 150)
    await pg.wait_for_timeout(600)
    await pg.click('.w480-mars-launchbtn')
    await focus_stage(pg)
    await pg.wait_for_timeout(250)
    kb = await pg.evaluate("""() => { const b = document.querySelector('.w480-sp-pane.on .w480-rocket-tap'); const r = b.getBoundingClientRect(); return { h: Math.round(r.height), w: Math.round(r.width), fs: parseFloat(getComputedStyle(b).fontSize) }; }""")
    check("🚀 로켓 발사 점화 버튼 확대 (높이 ≥54px · 글씨 ≥16px)", kb["h"] >= 54 and kb["fs"] >= 16, kb)
    await wait_until(pg, "() => window.__ML_MARS3D.getState().rocket.phase === 'gauge'", 15000, 150)
    await pg.evaluate("() => window.__ML_MARS3D.rocketTap(0.77)")
    await pg.wait_for_timeout(120)
    rk = await measure(pg, '[data-pane="mars"] .w480-rocket', '[data-pane="mars"] .w480-rocket-res')
    check("🚀 로켓 발사 결과 즉시 컴팩트 배지(v4.10.3 유지)", rk.get("isResult") and rk.get("resVis") and len(rk.get("otherVisible", [])) == 0, rk.get("resText"))
    cl5 = await pg.evaluate("() => window.__ML_SPACES.getState()")
    check("🚀 로켓 발사 궤도 성공 → 클리어 'rocket' · 별 5개(★★★★★)", bool(cl5["clears"].get("rocket")) and cl5["stars"] == 5 and cl5["starStr"] == "★★★★★", (cl5["stars"], cl5["starStr"]))
    await pg.click('.w480-rocket-close')
    await pg.wait_for_timeout(250)

    # 이름표 위 별 5개 — 위치(중앙)·표시 확인 (법당: 내 자리 기본값 · 내 말풍선 없음)
    await pg.click('.w480-sp-tabs [data-space="temple"]')
    await pg.wait_for_timeout(900)
    await focus_stage(pg)
    await wait_until(pg, """() => { const el = document.querySelector('.w480-sp-pane.on .w480-pr-tag-me .w480-pr-stars');
        if (!el) return false;
        return document.querySelectorAll('.w480-sp-pane.on .w480-pr-bub.on').length === 0; }""", 25000, 200)
    await pg.wait_for_timeout(300)
    star = await pg.evaluate("""() => {
      const tg = document.querySelector('.w480-sp-pane.on .w480-pr-tag-me');
      const el = tg ? tg.querySelector('.w480-pr-stars') : null;
      const name = tg ? tg.querySelector('span') : null;
      const r1 = tg ? tg.getBoundingClientRect() : null, r2 = el ? el.getBoundingClientRect() : null;
      const cs = el ? getComputedStyle(el) : null;
      const paneTxt = (document.querySelector('.w480-sp-pane.on') || {}).textContent || '';
      return { txt: el ? el.textContent : '', hidden: el ? el.hidden : null, vis: el ? (cs.display !== 'none' && r2.width > 0 && r2.height > 0) : false,
        tagVis: tg ? getComputedStyle(tg).visibility : '', dx: (r1 && r2) ? Math.round((r2.left + r2.width/2 - r1.left - r1.width/2) * 10) / 10 : null,
        gapAbove: (r1 && r2) ? Math.round((r1.top - r2.bottom) * 10) / 10 : null,
        color: cs ? cs.color : '', anim: cs ? cs.animationName : '', fs: cs ? parseFloat(cs.fontSize) : 0,
        titleTags: document.querySelectorAll('.w480-title-tag').length,
        bubbles: [...document.querySelectorAll('.w480-sp-pane.on .w480-pr-bub.on')].map((b) => { const r = b.getBoundingClientRect(); return { t: (b.textContent || '').slice(0, 20), ov: (el && r.left < r2.right && r.right > r2.left && r.top < r2.bottom && r.bottom > r2.top) }; }).filter((b) => b.ov),
        titleWords: ['라면장인', '궤도정복', '108배', '예언가'].filter((w) => [...document.querySelectorAll('.w480-pr-tag-me')].some((t) => (t.textContent || '').indexOf(w) >= 0)) };
    }""")
    check("이름표 위 황금 별 5개(★★★★★) 표시 · 중앙 정렬 · 이름표 바로 위",
          star["txt"] == "★★★★★" and star["hidden"] is False and star["vis"] and abs(star["dx"]) <= 1.5 and star["gapAbove"] >= 0 and star["gapAbove"] <= 6 and star["tagVis"] != "hidden", star)
    check("이름표·별을 가리는 말풍선 0", len(star.get("bubbles", [])) == 0, star.get("bubbles"))
    check("별 반짝임 애니메이션 + 황금색", "w480StarTwinkle" in star.get("anim", "") and star.get("color", "") in ("rgb(255, 213, 74)",), (star.get("color"), star.get("anim")))
    check("텍스트 칭호 배지 0건 (🍜 라면장인·🚀 궤도정복·🙏 108배·📈 예언가 제거)", star["titleTags"] == 0 and len(star["titleWords"]) == 0, star["titleWords"])
    # 모든 5대 공간의 내 태그에 별 5개 (숨은 pane 포함 — 데이터상)
    alltags = await pg.evaluate("""() => [...document.querySelectorAll('.w480-pr-tag-me .w480-pr-stars')].map((e) => e.textContent)""")
    check("5대 공간 내 이름표 별 요소 모두 ★★★★★ (6개 태그)", len(alltags) >= 4 and all(t == "★★★★★" for t in alltags), alltags)
    await pg.wait_for_timeout(400)
    await stage_shot(pg, f"v4104-{tag}-avatar-stars.png")

    # ═══ 기존 ml.v480.ach 호환 병합 (새 컨텍스트 로드) ═══
    await pg.evaluate("""() => { localStorage.removeItem('ml.v480.clear'); localStorage.setItem('ml.v480.ach', JSON.stringify({ ramenSSS: Date.now(), marsOrbit: Date.now(), streak3: Date.now(), bows108: Date.now() })); }""")
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=20000)
    await pg.wait_for_timeout(900)
    legacy = await pg.evaluate("""() => { const s = window.__ML_SPACES.getState();
      const el = document.querySelector('.w480-sp-pane.on .w480-pr-tag-me .w480-pr-stars');
      const cs = JSON.parse(localStorage.getItem('ml.v480.clear') || '{}');
      return { clears: Object.keys(s.clears).sort(), stars: s.stars, starStr: s.starStr, txt: el ? el.textContent : '', saved: Object.keys(cs).sort(), ach: Object.keys(s.ach).sort() }; }""")
    check("기존 ml.v480.ach 4개 → 클리어 3개(ramen·rocket·guess, 108배 제외)로 안전 병합 · ★★★",
          legacy["clears"] == ["guess", "ramen", "rocket"] and legacy["stars"] == 3 and legacy["starStr"] == "★★★" and legacy["txt"] == "★★★" and legacy["saved"] == ["guess", "ramen", "rocket"] and legacy["ach"] == ["bows108", "marsOrbit", "ramenSSS", "streak3"], legacy)

    ov = await pg.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: innerWidth, bw: document.body.scrollWidth})")
    check("390px 가로 넘침 0", ov["sw"] <= ov["iw"] + 1 and ov["bw"] <= ov["iw"] + 1, ov)

    check("JS 예외 0", len(page_errs) == 0, page_errs[:3])
    site_bad = [(s, u) for s, u in bad_res if "chartlive.github.io" in u]
    ext_bad = [(s, u) for s, u in bad_res if "chartlive.github.io" not in u]
    other_console = [e for e in con_errs
                     if not e.startswith("Failed to load resource")
                     and not ("api.upbit.com/websocket" in e and "429" in e)]
    check("콘솔 오류 0 (사이트 리소스 오류 0 · 외부 API 429/5xx 제외)",
          len(site_bad) == 0 and len(other_console) == 0, {"site_bad": site_bad[:3], "ext_bad": ext_bad[:6], "console": other_console[:3]})
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    os.makedirs(OUT, exist_ok=True)
    try:
        if not args.skip_static:
            static_checks()
        if not args.skip_browser:
            base = LIVE + "index.html"
            if args.local:
                httpd = serve(args.dir)
                base = f"http://127.0.0.1:{PORT}/index.html"
            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
                try:
                    await run_browser(b, base, tag)
                finally:
                    await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    print("\n==== PASS %d · FAIL %d ====" % (len(PASS), len(FAIL)))
    for x in FAIL:
        print(" -", x)
    with open(os.path.join(OUT, f"v4104-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.10.4", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

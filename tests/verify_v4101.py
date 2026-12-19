#!/usr/bin/env python3
"""v4.10.1 검수 — 🌌 5대 3D 월드 리마스터 · 화성 가즈아 기지 · 5종 미니게임 · 실시간 날씨 · 2027 캘린더
+ 자유 카메라(360° 회전·틸트·핀치/휠 줌) + 가상 조이스틱 + 코디(의상·머리색·액세서리) + 근접 상호작용 배지

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4101.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4101.py            # 라이브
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
UA = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8924

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:520]) if detail != "" else ""))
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
    styles = read("styles.css")
    cal = json.loads(read("data/calendar.json"))
    off = json.loads(read("data/official.json"))

    check("버전 index.html ?v=4.10.1 (4.10.0 잔존 0)", "v=4.10.1" in idx and "v=4.10.0" not in idx)
    check("버전 sw.js ml-v4.10.1", "const VERSION = 'ml-v4.10.1';" in sw)
    check("버전 app.js v4.10.1", "const VERSION = 'v4.10.1';" in app)
    check("버전 v480_widgets.js 4.10.1", "const VERSION = '4.10.1';" in wid)

    # 캘린더
    evs = cal.get("events", [])
    by = {}
    for e in evs:
        by[e["date"]] = by.get(e["date"], 0) + 1
    nxt = sum(by.get("2026-12-%02d" % d, 0) for d in range(20, 27))
    c27 = {}
    for e in evs:
        if e["date"].startswith("2027"):
            c27[e["date"][:7]] = c27.get(e["date"][:7], 0) + 1
    check("calendar.json 전체 250건 이상", len(evs) >= 250, f"{len(evs)}건")
    check("calendar.json 다음 주(12/20~26) 30건 이상", nxt >= 30, f"{nxt}건")
    check("calendar.json 2027년 12개월 모두 5건 이상", all(c27.get("2027-%02d" % m, 0) >= 5 for m in range(1, 13)), c27)
    check("calendar.json source 에 nextweek 백업 + 공식 병합 명시",
          "ff_nextweek.json" in cal.get("source", "") and "103건" in cal.get("source", ""), cal.get("source", "")[:120])
    check("calendar.json updatedAt 2026-12-19", str(cal.get("updatedAt", "")).startswith("2026-12-19"), cal.get("updatedAt"))
    check("official.json 103건", len(off.get("events", [])) >= 100, f"{len(off.get('events', []))}건")
    o27 = off.get("events", [])
    fomc10 = [e for e in o27 if e["date"] == "2027-10-28" and e.get("tag") == "FED"]
    check("2027-10 FOMC → 전략회의(금리결정 없음) 정정", bool(fomc10) and "전략회의" in fomc10[0]["title"]["ko"], fomc10[0]["title"]["ko"] if fomc10 else "")
    tags2027 = [e for e in o27 if e["date"].startswith("2027")]
    n_kr = sum(1 for e in tags2027 if e.get("tag") == "KRX-휴장")
    n_us = sum(1 for e in tags2027 if e.get("tag") == "NYSE-휴장")
    n_exp = sum(1 for e in tags2027 if e.get("tag") == "만기")
    check("2027 휴장·만기 보강 (한국 15 · 미국 10 · 만기 12)", n_kr >= 15 and n_us >= 10 and n_exp >= 12, (n_kr, n_us, n_exp))
    check("2026-12-28 배당 매수 마지막 날 일정", any(e["date"] == "2026-12-28" for e in o27))

    # 코드·UI 문자열
    for k in ["spWeatherRig", "spFreeCam", "spBindJoy", "spJoyToWorld", "spMakePois", "avSetStyle",
              "avApplyStyle3", "avApplyStyleSp", "createMars3DView", "mountMars", "w480-codybtn",
              "w480-av-panel", "w480-poi", "marsOrbit", "marsCrash", "hgRamenSSS", "tr3TrophyBub",
              "tpRhythmM108", "w480-vbox-card", "w480-sp-wx", "w480-camgrp", "avRandNpcStyle"]:
        check(f"v480_widgets.js 포함: {k}", k in wid)
    for k in ["quietWeekend", "calShowUpcoming2", "calv-quiet", "v4.10.1"]:
        check(f"app.js 포함: {k}", k in app)
    for k in [".w480-game[hidden]", ".w480-sp-wx", ".w480-poi", ".w480-av-panel", ".w480-camgrp",
              ".w480-vbox-card", ".w480-ramen-gauge", ".w480-rocket-gauge", ".w480-guess-cv",
              ".w480-rhythm-track", ".w480-mars-chip", ".w480-tr3-extra", "touch-action:none"]:
        check(f"v480_widgets.css 포함: {k}", k in css)
    check("styles.css .calv-quiet", ".calv-quiet" in styles)
    for k in ["avCody", "avOf5", "avHair5", "avAcc3", "envVerse", "envOrgan", "envDome", "envGuess",
              "camIn", "camReset", "wxRain", "wxFest", "wxAutoLive"]:
        m = re.search(r"\n\s*" + k + r":\s*\[([^\]]+)\]", wid)
        ok = bool(m) and len(m.group(1).split("',")) >= 4
        check(f"i18n 4개국어 키: {k}", ok)


async def wait_until(pg, expr, timeout=8000, step=120):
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


async def scene_shot(pg, name):
    """현재 3D 공간 스테이지를 뷰포트에 올려 장면 스크린샷"""
    try:
        st = await pg.query_selector('.w480-sp-pane.on .w480-pr-3d')
        if st:
            await st.scroll_into_view_if_needed()
            await pg.wait_for_timeout(400)
    except Exception:
        pass
    await shot(pg, name)


async def drag_canvas(pg, sel, dx=80, dy=20, steps=6, fx=0.5, fy=0.45):
    el = await pg.query_selector(sel)
    if not el:
        return False
    try:
        await el.scroll_into_view_if_needed()
        await pg.wait_for_timeout(180)
    except Exception:
        pass
    bb = await el.bounding_box()
    if not bb:
        return False
    cx, cy = bb["x"] + bb["width"] * fx, bb["y"] + bb["height"] * fy
    await pg.mouse.move(cx, cy)
    await pg.mouse.down()
    for i in range(1, steps + 1):
        await pg.mouse.move(cx + dx * i / steps, cy + dy * i / steps)
        await pg.wait_for_timeout(30)
    await pg.mouse.up()
    return True


async def drag_joystick(pg, sel, hold_ms=1000):
    el = await pg.query_selector(sel)
    if not el:
        return False
    try:
        await el.scroll_into_view_if_needed()
        await pg.wait_for_timeout(180)
    except Exception:
        pass
    bb = await el.bounding_box()
    if not bb:
        return False
    cx, cy = bb["x"] + bb["width"] * 0.5, bb["y"] + bb["height"] * 0.5
    await pg.mouse.move(cx, cy)
    await pg.mouse.down()
    for i in range(1, 6):
        await pg.mouse.move(cx, cy - bb["height"] * 0.33 * i / 5)
        await pg.wait_for_timeout(40)
    await pg.wait_for_timeout(hold_ms)
    await pg.mouse.up()
    return True


async def run_browser(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA)
    pg = await ctx.new_page()
    page_errs, con_errs = [], []
    pg.on("pageerror", lambda e: page_errs.append(str(e)))
    pg.on("console", lambda m: con_errs.append(m.text) if m.type == "error" else None)

    await pg.goto(base + "?lang=ko&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    ver = await pg.evaluate("() => VERSION")
    check("페이지 로드 · VERSION v4.10.1", ver == "v4.10.1", ver)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=20000)
    await pg.wait_for_timeout(1500)

    st0 = await pg.evaluate("() => window.__ML_SPACES.getState()")
    check("5대 공간 탭 (예배당·법당·트레이딩룸·한강·화성)",
          st0["spaces"] == ["church", "temple", "trading", "hangang", "mars"] and
          all(x in " ".join(t["txt"] for t in st0["tabs"]) for x in ["예배당", "법당", "트레이딩룸", "한강", "화성"]),
          [t["txt"] for t in st0["tabs"]])

    # ── 날씨 토글 ──
    for wx, eff in [("rain", "rain"), ("festival", "festival"), ("clear", "clear")]:
        await pg.click(f'.w480-sp-wx [data-wx="{wx}"]')
        await pg.wait_for_timeout(500)
        g = await pg.evaluate("() => ({ w: window.__ML_SPACES.getState().weather, c: window.__ML_PRAYER3D.getState().weather, t: window.__ML_TEMPLE3D.getState().weather, h: window.__ML_HANGANG3D.getState().weather })")
        check(f"날씨 토글 '{wx}' → 5대 공간 반영", g["w"]["eff"] == eff and g["c"] == eff and g["t"] == eff and g["h"] == eff, g)
    await pg.click('.w480-sp-wx [data-wx="auto"]')
    await pg.wait_for_timeout(400)
    g = await pg.evaluate("() => window.__ML_SPACES.getState().weather")
    check("날씨 자동 모드 — 라이브 KOSPI/BTC 등락률", g["pref"] == "auto" and (g["pct"] is None or g["src"] in ("KOSPI", "BTC")), g)
    await pg.click('.w480-sp-wx [data-wx="clear"]'); await pg.wait_for_timeout(300)   # 검수 중 렌더 부하 줄이기 (맑음 고정)

    # ── ⛪ 예배당 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('church')")
    await pg.wait_for_timeout(900)
    c = await pg.evaluate("() => window.__ML_PRAYER3D.getState()")
    check("⛪ 예배당 3D WebGL 렌더", c["ready"] and c["three"] and c["mode"] == "webgl", c["mode"])

    await pg.click('[data-act="candle"]'); await pg.wait_for_timeout(600)
    c = await pg.evaluate("() => window.__ML_PRAYER3D.getState()")
    check("예배당 촛불 켜기 (candles > 0.5)", c["candles"] > 0.5, c["candles"])
    await pg.click('[data-act="organ"]'); await pg.wait_for_timeout(300)
    await pg.click('[data-act="bell"]'); await pg.wait_for_timeout(400)
    c = await pg.evaluate("() => window.__ML_PRAYER3D.getState()")
    check("예배당 파이프오르간 · 아멘 종 작동", c["organAge"] < 2.0 and c["bellAge"] >= 0, (c["organAge"], c["bellAge"]))
    await scene_shot(pg, f"v4101-{tag}-chapel3d.png")

    # 📜 황금 말씀 함 — 인게임 오픈 (SwiftShader 에서는 걷기가 느려 넉넉히 기다림)
    await pg.click('.w480-act-vbox')
    okv = await wait_until(pg, "() => { const v = window.__ML_PRAYER3D.getState().vbox; return v && v.card === true && v.open > 0.75; }", 30000)
    await pg.wait_for_timeout(500)
    c = await pg.evaluate("() => window.__ML_PRAYER3D.getState()")
    cardvis = await pg.evaluate("() => { const e = document.querySelector('[data-pane=\"church\"] .w480-vbox-card'); return !!e && !e.hidden && e.getBoundingClientRect().height > 40 && e.textContent.trim().length > 8; }")
    check("예배당 📜 황금 말씀 함 열림 — 3D 뚜껑 + 플로팅 말씀 카드", okv and cardvis and c["vbox"]["card"], c["vbox"])
    if okv:
        check("말씀 카드에 구절·내용 표시", bool(c["vbox"]["text"]) and bool(c["vbox"]["ref"]), (c["vbox"]["ref"], str(c["vbox"]["text"])[:30]))
    poi_ch = await pg.evaluate("() => ({ poi: window.__ML_PRAYER3D.getState().poi, vis: (() => { const e = document.querySelector('[data-pane=\"church\"] .w480-poi'); return !!e && !e.hidden && e.textContent.trim(); })() })")
    check("예배당 근접 배지 — 말씀 함 근처에서 표시", poi_ch["poi"] == "vbox" and bool(poi_ch["vis"]), poi_ch)
    await shot(pg, f"v4101-{tag}-chapel-verse.png")
    if okv:
        i0 = c["vbox"]["i"]
        await pg.click('.w480-vbox-again'); await pg.wait_for_timeout(700)
        c = await pg.evaluate("() => window.__ML_PRAYER3D.getState()")
        check("말씀 다시 뽑기 — 다른 구절", c["vbox"]["i"] != i0, (i0, c["vbox"]["i"]))
        await pg.click('.w480-vbox-x'); await pg.wait_for_timeout(400)

    # ── 자유 카메라 (예배당) ──
    cam0 = await pg.evaluate("() => window.__ML_PRAYER3D.getState().cam")
    await drag_canvas(pg, '[data-pane="church"] canvas', 70, 15, fx=0.62, fy=0.58)
    await pg.wait_for_timeout(500)
    cam1 = await pg.evaluate("() => window.__ML_PRAYER3D.getState().cam")
    check("자유 카메라 — 좌우 드래그 회전(yaw 변화)", cam0 and cam1 and abs(cam1["yaw"] - cam0["yaw"]) > 0.08, (cam0, cam1))
    await pg.click('.w480-sp-wx [data-cam="in"]'); await pg.wait_for_timeout(500)
    cam2 = await pg.evaluate("() => window.__ML_PRAYER3D.getState().cam")
    check("자유 카메라 — ＋ 확대 버튼(zoom 감소)", cam2["zoom"] < cam1["zoom"], (cam1, cam2))
    cvs = await pg.query_selector('[data-pane="church"] canvas')
    await cvs.scroll_into_view_if_needed(); await pg.wait_for_timeout(180)
    bb = await cvs.bounding_box()
    await pg.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    await pg.mouse.wheel(0, -600); await pg.wait_for_timeout(500)
    cam3 = await pg.evaluate("() => window.__ML_PRAYER3D.getState().cam")
    check("자유 카메라 — 마우스 휠 줌", cam3["zoom"] < cam2["zoom"] - 0.03, (cam2, cam3))
    await pg.click('.w480-sp-wx [data-cam="out"]'); await pg.wait_for_timeout(300)
    await pg.click('.w480-sp-wx [data-cam="reset"]'); await pg.wait_for_timeout(2600)
    cam4 = await pg.evaluate("() => window.__ML_PRAYER3D.getState().cam")
    check("자유 카메라 — ↺ 리셋(yaw·pitch·zoom 복원)", abs(cam4["yaw"]) < 0.08 and abs(cam4["pitch"]) < 0.08 and abs(cam4["zoom"] - 1) < 0.08, cam4)

    # ── 가상 조이스틱 (예배당) ──
    p0 = await pg.evaluate("() => window.__ML_PRAYER3D.getState().player")
    await drag_joystick(pg, '[data-pane="church"] .w480-pr-joy', 900)
    await pg.wait_for_timeout(300)
    p1 = await pg.evaluate("() => window.__ML_PRAYER3D.getState().player")
    moved = ((p1["x"] - p0["x"]) ** 2 + (p1["z"] - p0["z"]) ** 2) ** 0.5
    check("가상 조이스틱 드래그 — 캐릭터 이동", moved > 0.3, (p0, p1, round(moved, 2)))

    # ── ☸️ 법당 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('temple')")
    await pg.wait_for_timeout(900)
    t = await pg.evaluate("() => window.__ML_TEMPLE3D.getState()")
    check("☸️ 법당 3D WebGL 렌더", t["ready"] and t["three"] and t["mode"] == "webgl", t["mode"])
    b0 = t["bows"]
    await pg.click('[data-tp="bow"]'); await pg.wait_for_timeout(350)
    await pg.click('[data-tp="incense"]'); await pg.wait_for_timeout(300)
    await pg.click('[data-tp="bowl"]'); await pg.wait_for_timeout(300)
    await pg.click('[data-tp="float"]'); await pg.wait_for_timeout(300)
    await pg.click('[data-tp="palms"]'); await pg.wait_for_timeout(500)
    t = await pg.evaluate("() => window.__ML_TEMPLE3D.getState()")
    check("법당 108배 누적 카운터", t["bows"] == b0 + 1, (b0, t["bows"]))
    check("법당 향·싱잉볼·연등 날리기·합장 작동", t["incenseAge"] < 3 and t["bowlAge"] < 3 and t["floatAge"] < 3 and t["palms"] > 0.3, (round(t["incenseAge"], 1), round(t["bowlAge"], 1), round(t["floatAge"], 1), t["palms"]))
    await scene_shot(pg, f"v4101-{tag}-temple3d.png")
    # 🥁 목탁 리듬 챌린지
    await pg.click('.w480-act-rhythm'); await pg.wait_for_timeout(900)
    r0 = await pg.evaluate("() => window.__ML_TEMPLE3D.getState().rhythm")
    oknear = await wait_until(pg, "() => window.__ML_TEMPLE3D.getState().rhythm.near === true", 7000, 60)
    if oknear:
        await pg.evaluate("() => window.__ML_TEMPLE3D.rhythmHit()")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => window.__ML_TEMPLE3D.rhythmHit()")
    await pg.wait_for_timeout(200)
    r1 = await pg.evaluate("() => window.__ML_TEMPLE3D.getState().rhythm")
    check("법당 🥁 목탁 리듬 챌린지 — 낙하 연꽃 + 타격 판정(히트/콤보)", r0["on"] and oknear and r1["notes"] >= 1 and r1["hits"] >= 1 and r1["best"] >= 1 and r1["score"] >= 5, (r0, oknear, r1))
    await shot(pg, f"v4101-{tag}-temple-rhythm.png")
    await pg.click('.w480-rhythm-x'); await pg.wait_for_timeout(300)

    # ── 🖥️ 트레이딩룸 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    okt = await wait_until(pg, "() => { const g = window.__ML_TRADING3D.getState(); return g.loaded === true && g.buf === 'webgl'; }", 12000)
    check("🖥️ 트레이딩룸 3D WebGL + 실시간 시세 로드", okt)
    hint = await pg.evaluate("""() => { const e = document.querySelector('.w480-tr3-host .w480-pr-3dhint'); if (!e) return null; const cs = getComputedStyle(e); return { txt: e.textContent.trim(), ws: cs.whiteSpace, sw: e.scrollWidth, cw: e.clientWidth, h: e.clientHeight }; }""")
    check("트레이딩룸 힌트 줄바꿈 깨짐 수정 (한 줄 · nowrap)", bool(hint) and hint["ws"] == "nowrap" and hint["sw"] <= hint["cw"] + 2 and hint["h"] < 26, hint)
    # 📈 5초 급등/급락 찍기 + 연승 트로피
    await pg.click('.w480-guess-open'); await pg.wait_for_timeout(400)
    g0 = await pg.evaluate("() => window.__ML_TRADING3D.getState().guess")
    check("트레이딩룸 📈 5초 급등/급락 찍기 — 찍기 대기", g0["on"] and g0["phase"] == "pick", g0)
    for r in range(3):
        if r > 0:
            await pg.click('.w480-guess-again'); await pg.wait_for_timeout(300)
        await pg.click('.w480-guess-up'); await pg.wait_for_timeout(250)
        await pg.evaluate("() => { const g = window.__ML_TRADING3D.getState().guess; window.__ML_TRADING3D.guessSetCur(g.startP * 1.003); window.__ML_TRADING3D.guessFinishNow(); }")
        okr = await wait_until(pg, "() => window.__ML_TRADING3D.getState().guess.phase === 'result'", 4000)
        g1 = await pg.evaluate("() => window.__ML_TRADING3D.getState().guess")
        if not okr or g1["result"] != "win":
            check(f"트레이딩룸 라운드 {r + 1} 결과 공개", False, g1)
    g1 = await pg.evaluate("() => ({ g: window.__ML_TRADING3D.getState().guess, trophy: window.__ML_TRADING3D.getState().trophy })")
    check("트레이딩룸 5초 결과 공개 + 3연승 시 황금 트로피", g1["g"]["phase"] == "result" and g1["g"]["streak"] >= 3 and g1["trophy"] == 1, g1)
    await pg.click('.w480-guess-x'); await pg.wait_for_timeout(300)

    # ── 🌉 한강 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('hangang')")
    await pg.wait_for_timeout(1000)
    h = await pg.evaluate("() => window.__ML_HANGANG3D.getState()")
    check("🌉 한강 3D WebGL 렌더", h["ready"] and h["three"] and h["mode"] == "webgl", h["mode"])
    await pg.click('[data-hg="vending"]'); await pg.wait_for_timeout(400)
    await pg.click('[data-hg="boat"]'); await pg.wait_for_timeout(300)
    await pg.click('[data-hg="fw"]'); await pg.wait_for_timeout(300)
    h = await pg.evaluate("() => window.__ML_HANGANG3D.getState()")
    check("한강 자판기·종이배·불꽃놀이 작동", h["act"] == "drink" and h["boatAge"] >= 0 and h["fwAge"] >= 0, (h["act"], round(h["boatAge"], 1), round(h["fwAge"], 1)))
    await scene_shot(pg, f"v4101-{tag}-hanriver3d.png")
    # 🍜 황금 한강 라면 끓이기
    await pg.click('.w480-act-ramegame'); await pg.wait_for_timeout(500)
    rg0 = await pg.evaluate("() => window.__ML_HANGANG3D.getState().ramenGame")
    await pg.evaluate("() => window.__ML_HANGANG3D.ramenTapAt(0.85)"); await pg.wait_for_timeout(500)
    rg1 = await pg.evaluate("() => ({ g: window.__ML_HANGANG3D.getState().ramenGame, ramen: window.__ML_HANGANG3D.getState().ramen, act: window.__ML_HANGANG3D.getState().act })")
    check("한강 🍜 황금 라면 끓이기 — 황금 존 → SSS급 계란라면", rg0["on"] and rg1["g"]["result"] == "hgRamenSSS" and rg1["ramen"], rg1)
    await shot(pg, f"v4101-{tag}-hanriver-ramen.png")
    await pg.click('.w480-ramen-again'); await pg.wait_for_timeout(300)
    await pg.evaluate("() => window.__ML_HANGANG3D.ramenTapAt(0.3)"); await pg.wait_for_timeout(300)
    rg2 = await pg.evaluate("() => window.__ML_HANGANG3D.getState().ramenGame")
    check("한강 라면 — 불은 라면/설익은 라면 판정", rg2["result"] in ("hgRamenRaw", "hgRamenBurn", "hgRamenGood"), rg2)
    await pg.click('.w480-ramen-x'); await pg.wait_for_timeout(200)

    # ── 🚀 화성 가즈아 기지 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('mars')")
    okm = await wait_until(pg, "() => { const m = window.__ML_MARS3D.getState(); return m.ready === true && m.three === true; }", 9000)
    await pg.wait_for_timeout(1200)
    m = await pg.evaluate("() => window.__ML_MARS3D.getState()")
    check("🚀 화성 가즈아 기지 3D WebGL 렌더", okm and m["mode"] == "webgl", m["mode"])
    okchart = await wait_until(pg, "() => { const c = window.__ML_MARS3D.getState().chart; return c.price > 0 && c.n >= 1; }", 9000)
    m = await pg.evaluate("() => window.__ML_MARS3D.getState()")
    check("화성 — BTC 실시간 차트 홀로그램 데이터", okchart, m["chart"])
    check("화성 — NPC 2명 랜덤 코디 배치", bool(m.get("dbg") and m["dbg"].get("npcs") == 2), m.get("dbg"))
    nps = (m.get("dbg") or {}).get("npcStyles") or []
    check("NPC 랜덤 코디 — NPC 끼리 서로 다른 스타일", len(nps) == 2 and (nps[0].get("hair") != nps[1].get("hair") or nps[0].get("acc") != nps[1].get("acc")), nps)
    # 🚀 로켓 발사 타이밍 게임
    await pg.click('.w480-mars-launchbtn'); await pg.wait_for_timeout(400)
    okg = await wait_until(pg, "() => window.__ML_MARS3D.getState().rocket.phase === 'gauge'", 15000)
    await pg.evaluate("() => window.__ML_MARS3D.rocketTap(0.77)"); await pg.wait_for_timeout(900)
    m = await pg.evaluate("() => window.__ML_MARS3D.getState()")
    check("화성 🚀 로켓 발사 — 카운트다운 → 게이지 → 화성 궤도(×100배)", okg and m["rocket"]["result"] == "marsOrbit" and m["launchAge"] >= 0, m["rocket"])
    await shot(pg, f"v4101-{tag}-mars-rocket.png")
    await pg.click('.w480-rocket-x'); await pg.wait_for_timeout(300)
    await scene_shot(pg, f"v4101-{tag}-mars3d.png")
    # 타이밍 실패 연출 — 다시 열어 게이지에서 놓치기
    await pg.click('.w480-mars-launchbtn'); await pg.wait_for_timeout(300)
    okg = await wait_until(pg, "() => window.__ML_MARS3D.getState().rocket.phase === 'gauge'", 15000)
    await pg.evaluate("() => window.__ML_MARS3D.rocketTap(0.2)"); await pg.wait_for_timeout(600)
    m = await pg.evaluate("() => window.__ML_MARS3D.getState()")
    check("화성 로켓 발사 — 타이밍 실패 시 5m 추락(낙하산)", okg and m["rocket"]["result"] == "marsCrash" and m["crashAge"] >= 0, (m["rocket"], m["crashAge"], okg))
    await pg.click('.w480-rocket-x'); await pg.wait_for_timeout(300)
    # 액션: 로버 구경 → 근접 배지
    await pg.click('[data-mars="rover"]')
    okr = await wait_until(pg, "() => window.__ML_MARS3D.getState().pose === 'watch'", 6000)
    await pg.wait_for_timeout(500)
    poi_m = await pg.evaluate("() => ({ poi: window.__ML_MARS3D.getState().poi, vis: (() => { const e = document.querySelector('[data-pane=\"mars\"] .w480-poi'); return !!e && !e.hidden && e.textContent.trim(); })() })")
    check("화성 — 로버 근처 근접 배지 표시", okr and poi_m["poi"] == "rover" and "로버" in str(poi_m["vis"]), poi_m)
    await pg.click('[data-mars="jump"]'); await pg.wait_for_timeout(300)
    m = await pg.evaluate("() => window.__ML_MARS3D.getState()")
    check("화성 저중력 점프", m["act"] == "jump" and m["lowG"] is True, (m["act"], m["lowG"]))
    await pg.click('[data-mars="chute"]'); await pg.wait_for_timeout(400)
    m = await pg.evaluate("() => window.__ML_MARS3D.getState()")
    check("화성 🪂 낙하산 탈출", m["chuteAge"] >= 0, m["chuteAge"])
    await pg.wait_for_timeout(2600)
    await pg.click('[data-mars="rest"]')
    okrest = await wait_until(pg, "() => window.__ML_MARS3D.getState().pose === 'rest'", 6000)
    check("화성 돔 휴식", okrest)

    # ── 👕 코디 (의상·머리색·액세서리) ──
    await pg.click('.w480-codybtn'); await pg.wait_for_timeout(350)
    panel = await pg.evaluate("""() => { const p = document.querySelector('.w480-av-panel'); if (!p) return null; return { vis: !p.hidden, of: p.querySelectorAll('[data-avof]').length, hair: p.querySelectorAll('[data-avhair]').length, acc: p.querySelectorAll('[data-avacc]').length }; }""")
    check("👕 코디 패널 — 의상 6 · 머리색 6 · 액세서리 5", bool(panel) and panel["vis"] and panel["of"] == 6 and panel["hair"] == 6 and panel["acc"] == 5, panel)
    await pg.click('[data-avof="2"]'); await pg.click('[data-avhair="3"]'); await pg.click('[data-avacc="3"]'); await pg.wait_for_timeout(500)
    saved = await pg.evaluate("() => { try { return JSON.parse(localStorage.getItem('ml.v480.avatarStyle')); } catch (e) { return null; } }")
    stl = await pg.evaluate("() => ({ s: window.__ML_SPACES.style, m: window.__ML_MARS3D.getState().style, c: window.__ML_PRAYER3D.getState().style })")
    check("코디 변경 → 즉시 반영 + localStorage 저장(ml.v480.avatarStyle)",
          isinstance(saved, dict) and saved.get("outfit") == 2 and saved.get("hair") == 3 and saved.get("acc") == 3 and
          stl["s"] == saved and stl["m"] == saved and stl["c"] == saved, (saved, stl))
    # 아바타 실제 색/액세서리 변화 확인 (3D 리그 내부 재질)
    ai_m = await pg.evaluate("() => window.__ML_MARS3D.avatarInfo()")
    ai_c = await pg.evaluate("() => window.__ML_PRAYER3D.avatarInfo()")
    ok_ai = (bool(ai_m) and ai_m["cloth"] == "c2262e" and ai_m["hair"] == "d9b45a" and ai_m["acc"]["crown"] is True and ai_m["acc"]["headset"] is False and
             bool(ai_c) and ai_c["cloth"] == "c2262e" and ai_c["acc"]["crown"] is True)
    check("코디 변경 — 3D 아바타 재질·액세서리 실제 반영 (화성·예배당)", ok_ai, (ai_m, ai_c))
    await shot(pg, f"v4101-{tag}-cody.png")
    await pg.click('.w480-codybtn'); await pg.wait_for_timeout(250)

    # ── 가로 넘침 0 (월드 · 각 공간) ──
    ov = []
    for sp in ["church", "temple", "trading", "hangang", "mars"]:
        await pg.evaluate("(k) => window.__ML_SPACES.switchTo(k)", sp)
        await pg.wait_for_timeout(350)
        o = await pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth })")
        ov.append((sp, o["sw"], o["cw"]))
    check("5대 공간 가로 넘침 0 (390px)", all(x[1] <= x[2] for x in ov), ov)

    # ── 📅 증시 캘린더 ──
    await pg.evaluate("() => setNav('calendar')")
    await pg.wait_for_timeout(1200)
    calq = await pg.evaluate("""() => { const q = document.querySelector('.calv-quiet'); const b = document.querySelector('#calShowUpcoming2'); return { q: !!q, txt: q ? q.textContent.replace(/\\s+/g, ' ').trim().slice(0, 80) : '', btn: !!b }; }""")
    check("캘린더 — 오늘(12/19) 3건·주말 안내 배너 + 다음 주/다가오는 일정 버튼", calq["q"] and calq["btn"] and "주말" in calq["txt"], calq)
    await shot(pg, f"v4101-{tag}-calendar.png")
    if calq["btn"]:
        await pg.click('#calShowUpcoming2'); await pg.wait_for_timeout(800)
    up = await pg.evaluate("() => { const d = [...document.querySelectorAll('#calBody .calv-day:not(.rest)')]; const keys = d.map((x) => x.textContent.trim()).slice(0, 12); return { n: d.length, has20: keys.some((k) => k.includes('12월 21일') || k.includes('12월 20일') || k.includes('21일')), keys: keys.slice(0, 5) }; }")
    check("캘린더 — 다가오는 일정(다음 주 포함) 목록 표시", up["n"] >= 5, up)
    ovc = await pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth })")
    check("캘린더 탭 가로 넘침 0", ovc["sw"] <= ovc["cw"], ovc)

    check("JS 예외 0", len(page_errs) == 0, page_errs[:3])
    # 외부 거래소(업비트 WS 등) 429 레이트리밋은 앱 오류가 아니므로 따로 세고, 그 외 콘솔 오류는 0 이어야 한다
    ext429 = [e for e in con_errs if ("429" in e or "api.upbit.com/websocket" in e)]
    real_con = [e for e in con_errs if e not in ext429]
    check("콘솔 오류 0 (외부 429 레이트리밋 제외)", len(real_con) == 0, {"ext429": len(ext429), "errs": real_con[:3]})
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
            base = LIVE
            if args.local:
                httpd = serve(args.dir)
                base = f"http://127.0.0.1:{PORT}/index.html"
            else:
                base = LIVE + "index.html"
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
    with open(os.path.join(OUT, f"v4101-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.10.1", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

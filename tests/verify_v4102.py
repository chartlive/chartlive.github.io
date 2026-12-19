#!/usr/bin/env python3
"""v4.10.2 검수 — 📢 공지사항/패치노트 타임라인(NEW 점) · 💬 3D 말풍선 리액션 · 👣 리플/먼지/셰이크
· 🏅 미니게임 칭호 · 📸 포토모드 스탬프 · 🎮 미니게임 별도 구역 · 예배당 장미창 제거(개신교 스타일)
· 버튼 중복 이모지 정리

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4102.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4102.py            # 라이브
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
PORT = 8932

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

    check("버전 index.html ?v=4.10.2 (4.10.1 잔존 0)", "v=4.10.2" in idx and "v=4.10.1" not in idx)
    check("버전 sw.js ml-v4.10.2", "const VERSION = 'ml-v4.10.2';" in sw)
    check("버전 app.js v4.10.2", "const VERSION = 'v4.10.2';" in app)
    check("버전 v480_widgets.js 4.10.2", "const VERSION = '4.10.2';" in wid)

    # 1) 공지사항 / 패치노트
    check("헤더 📢 공지 버튼 + NEW 점 마크업", 'id="noticeBtn"' in idx and 'id="noticeDot"' in idx)
    check("설정 탭 📢 공지사항 · 패치노트 행", 'id="noticeRowBtn"' in idx and "공지사항 · 패치노트" in idx)
    check("알림 읽음 저장 키 localStorage ml.noticeReadVer", "ml.noticeReadVer" in wid and "NOTICE_LS = 'ml.noticeReadVer'" in wid)
    check("공지 최신 버전 4.10.2", "NOTICE_LATEST = '4.10.2'" in wid)
    vers = re.findall(r"ver: '(v[^']+)'", wid)
    check("실제 버전 히스토리 8~12개 타임라인", 8 <= len(vers) <= 12, vers)
    for v in ["v4.10.2", "v4.10.1", "v4.10.0", "v4.9.9p~q", "v4.9.9a~k", "v4.9.8", "v4.9.0~v4.9.7",
              "v4.8.x", "v4.7.0~v4.7.2", "v4.5.0~v4.6.0", "v4.2.0~v4.4.0"]:
        check(f"타임라인 버전 포함: {v}", v in vers)
    check("공지 모달 타임라인 CSS (.w480-nt-item)", ".w480-nt-item" in css and ".w480-nt::before" in css)
    for k in ["noticeTitle", "noticeRow", "noticeHint", "noticeNew", "sayPh", "saySend", "sayQuickAria",
              "sayGaja", "sayHelp", "sayRamen", "sayAmen", "achRamen", "achOrbit", "ach108", "achSeer",
              "miniGame", "stampLive", "spNameChurch", "spNameTemple", "spNameTrading", "spNameHangang", "spNameMars"]:
        m = re.search(r"\n\s*" + k + r":\s*\[([^\]]+)\]", wid)
        ok = bool(m) and len(m.group(1).split("',")) >= 4
        check(f"i18n 4개국어 키: {k}", ok)

    # 3) 중복 이모지 제거
    for k, want in [("tpRhythm", "목탁 리듬"), ("hgRamenGame", "황금 라면"), ("marsChute", "낙하산 탈출"),
                    ("marsLaunch", "로켓 발사"), ("tr3Guess", "5초 급등/급락")]:
        m = re.search(r"\n\s*" + k + r":\s*\['([^']*)'", wid)
        val = m.group(1) if m else ""
        check(f"버튼 라벨 중복 이모지 제거 [{k}] = '{val}'", bool(m) and val == want, val)

    # 2) 말풍선·손맛·칭호·스탬프
    for k in ["SAY_QUICK", "sendSpeech", "w480-saybar", "spawnRipple", "w480-tapripple", "spawnDust", "w480-dust",
              "dustTick", "w480-shake", "spShake", "achSet('bows108')", "achSet('ramenSSS')", "achSet('marsOrbit')",
              "achSet('streak3')", "paintTitles", "w480-title-tag", "spDrawPhotoStamp", "spEnsureStamp",
              "buildMiniGames", "MINI_SEL", "w480-minigame-card", "w480-minigame-lb"]:
        check(f"v480_widgets.js 구현: {k}", k in wid)
    for k in [".w480-saybar", ".w480-tapripple", ".w480-dust", ".w480-pr-3d.w480-shake", ".w480-title-tag",
              ".w480-minigame-card", "@keyframes w480BubPop", "@keyframes w480Ripple", "@keyframes w480Dust",
              "@keyframes w480Shake", "@keyframes w480TitleShine"]:
        check(f"v480_widgets.css 포함: {k}", k in css)

    # 긴급: 예배당 장미창 제거 → 개신교 아치형 창
    check("장미창(roseTex/원형 스테인드글라스) 완전 제거", "roseTex" not in wid and "roseGlow" not in wid and "roseBeams" not in wid and "CircleGeometry(2.05" not in wid)
    check("분홍 장미 조명(0xff9ad8) 제거", "0xff9ad8" not in wid and "0xff5ea8" not in wid)
    check("개신교 아치형 아이보리 창(centerArchWinTex) + 황금 햇빛", "centerArchWinTex" in wid and "centerWin" in wid and "warmLight" in wid)
    check("예배당 상태 centerWin:true · rose:false", "centerWin: true, rose: false" in wid)

    # 미니게임 버튼 매핑 5종
    for sel in ["'[data-act=\"verse\"]'", "'[data-tp=\"rhythm\"]'", "'.w480-guess-open'", "'[data-hg=\"ramegame\"]'", "'.w480-mars-launchbtn'"]:
        check(f"미니게임 버튼 매핑: {sel}", sel in wid)

    # ❓ 도움말 확대 (v4.10.2)
    for k in ["HELP_WHY", "HELP_UI2", "ML_HELP_ITEMS_V4102", "helpItem", "mlHelpBtn('tabIdx')", "mlHelpBtn('tabStk')", "mlHelpBtn('tabEtf')", "mlHelpBtn('tabCoin')",
              "mlHelpBtn('tabFx')", "mlHelpBtn('tabSemi')", "mlHelpBtn('tabRaw')", "data-help=\"homeMkt\"", "data-help=\"calendar\"", "data-help=\"news\"",
              "data-help=\"setAlert\"", "data-help=\"noticeHelp\"", "data-help=\"metaverse\"", "'data-help', 'minigame'", "data-help=\"prayerBoard\"", "data-help=\"brake\"", "data-help=\"saju\""]:
        check(f"❓ 도움말 확대: {k}", k in app or k in idx or k in wid)
    check("❓ 도움말 신규 항목 20개 이상", len(re.findall(r"helpItem\(", app)) >= 20, len(re.findall(r"helpItem\(", app)))

    # ◀ 뒤로가기 강화 (v4.10.2)
    for k in ["function backGuardRearm", "BACK_GUARD.rearmT", "BACK_GUARD.lastBackAt", "한 번 더 누르면 종료돼요", "backGuardRearm(0)", "w480-sp-pane.on .w480-game:not([hidden])", "w480-av-panel:not([hidden])"]:
        check(f"◀ 뒤로가기 가드 강화: {k}", k in app)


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
    try:
        st = await pg.query_selector('.w480-sp-pane.on .w480-pr-3d')
        if st:
            await st.scroll_into_view_if_needed()
            await pg.wait_for_timeout(400)
    except Exception:
        pass
    await shot(pg, name)


async def drag_joystick(pg, sel, hold_ms=1200):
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
        await pg.mouse.move(cx + bb["width"] * 0.3 * i / 5, cy - bb["height"] * 0.3 * i / 5)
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
    check("페이지 로드 · VERSION v4.10.2", ver == "v4.10.2", ver)
    await pg.wait_for_timeout(1200)

    # ── 1) 📢 공지사항 NEW 점 → 모달 → 읽음 처리 ──
    dot0 = await pg.evaluate("""() => { const d = document.getElementById('noticeDot'); const b = document.getElementById('noticeBtn');
        return d ? { hidden: d.hidden, vis: !!(d.offsetParent), hasnew: b.classList.contains('hasnew'), read: localStorage.getItem('ml.noticeReadVer') } : null; }""")
    check("📢 헤더 공지 버튼 — 안 읽은 빨간 NEW 점 표시", bool(dot0) and dot0["vis"] and not dot0["hidden"] and dot0["hasnew"] and dot0["read"] is None, dot0)
    await pg.click("#noticeBtn")
    await pg.wait_for_timeout(500)
    nt = await pg.evaluate("""() => { const w = document.querySelector('.w480-modal-wrap'); if (!w) return null;
        const items = [...w.querySelectorAll('.w480-nt-item')];
        return { n: items.length, first: items[0] ? items[0].querySelector('.w480-nt-ver').textContent.trim() : '', firstNew: !!(items[0] && items[0].classList.contains('is-new')),
                 len: items[0] ? items[0].textContent.replace(/\\s+/g, ' ').trim().slice(0, 120) : '',
                 title: (w.querySelector('.w480-modal-hd b') || {}).textContent || '', vers: items.map((x) => x.querySelector('.w480-nt-ver').textContent.trim()),
                 overflow: (() => { const b = w.querySelector('.w480-modal'); const r = b.getBoundingClientRect(); return { l: r.left, r: r.right, vw: innerWidth }; })() }; }""")
    check("📢 클릭 → 공지사항·패치노트 모달 오픈 (타임라인 12개 · 최신 v4.10.2 NEW)",
          bool(nt) and nt["n"] == 12 and nt["first"] == "v4.10.2" and nt["firstNew"] and "공지사항" in nt["title"], nt)
    check("📢 타임라인 실제 버전 히스토리 (최신→과거)", bool(nt) and nt["vers"][:4] == ["v4.10.2", "v4.10.1", "v4.10.0", "v4.9.9p~q"] and nt["vers"][-1] == "v4.0~v4.1", nt.get("vers") if nt else None)
    check("📢 모달 390px 가로 넘침 0", bool(nt) and nt["overflow"]["l"] >= 0 and nt["overflow"]["r"] <= nt["overflow"]["vw"] + 1, nt["overflow"] if nt else None)
    await shot(pg, f"v4102-{tag}-notice.png")
    read1 = await pg.evaluate("() => localStorage.getItem('ml.noticeReadVer')")
    dot1 = await pg.evaluate("() => { const d = document.getElementById('noticeDot'); const b = document.getElementById('noticeBtn'); return { hidden: d.hidden, hasnew: b.classList.contains('hasnew') }; }")
    check("📢 모달 열면 즉시 ml.noticeReadVer=4.10.2 저장 · NEW 점 소멸", read1 == "4.10.2" and dot1["hidden"] and not dot1["hasnew"], (read1, dot1))
    await pg.click(".w480-modal-x")
    await pg.wait_for_timeout(300)
    closed = await pg.evaluate("() => !document.querySelector('.w480-modal-wrap')")
    check("📢 모달 닫기", closed)
    # 설정 탭 행
    await pg.evaluate("() => setNav('tools')")
    await pg.wait_for_timeout(700)
    row = await pg.evaluate("""() => { const b = document.getElementById('noticeRowBtn'); const n = document.getElementById('noticeRowNew');
        return b ? { vis: !!b.offsetParent, txt: b.textContent.replace(/\\s+/g, ' ').trim(), newHidden: n ? n.hidden : null } : null; }""")
    check("⚙️ 설정 탭 — 📢 공지사항 · 패치노트 행 (읽은 뒤 NEW 숨김)", bool(row) and row["vis"] and "공지사항 · 패치노트" in row["txt"] and row["newHidden"] is True, row)
    await pg.click("#noticeRowBtn")
    await pg.wait_for_timeout(400)
    reopened = await pg.evaluate("() => !!document.querySelector('.w480-modal-wrap .w480-nt-item')")
    check("⚙️ 설정 행 클릭 → 같은 공지 모달 오픈", reopened)
    await pg.click(".w480-modal-x")
    await pg.wait_for_timeout(250)

    # ── 개미놀이터 5대 3D 월드 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=20000)
    await pg.wait_for_timeout(1200)

    st = await pg.evaluate("() => window.__ML_SPACES.getState()")
    mgs = st.get("minigames") or []
    want_mg = {"church": ("🎮 미니게임", "📜 황금 말씀 함"), "temple": ("🎮 미니게임", "🥁 목탁 리듬"),
               "trading": ("🎮 미니게임", "📈 5초 급등/급락"), "hangang": ("🎮 미니게임", "🍜 황금 라면"),
               "mars": ("🎮 미니게임", "🚀 로켓 발사")}
    okmg = len(mgs) == 5 and all(any(m["space"] == k and m["label"] == v[0] and m["btn"] == v[1] for m in mgs) for k, v in want_mg.items())
    check("🎮 5대 공간 미니게임 별도 구역 — '🎮 미니게임' 라벨 + 강조 카드 + 지정 버튼", okmg, mgs)
    sep = await pg.evaluate("""() => { const out = {};
        ['church', 'temple', 'trading', 'hangang', 'mars'].forEach((k) => {
          const pane = document.querySelector('.w480-sp-pane[data-pane="' + k + '"]');
          const card = pane.querySelector('.w480-minigame-card');
          const btn = card ? card.querySelector('.w480-actbtn, .w480-guess-open') : null;
          const row = pane.querySelector('.w480-sp-ctl:not(.w480-minigame-card):not(.w480-tr3-ctx):not(.w480-tr3-extra), .w480-pr-ctl');
          out[k] = { inCard: !!(btn && card.contains(btn)), notInRow: !!(btn && row && !row.contains(btn)),
                     rowBtns: row ? row.querySelectorAll('button').length : 0,
                     cardTop: card ? Math.round(card.getBoundingClientRect().top) : 0, rowBottom: row ? Math.round(row.getBoundingClientRect().bottom) : 0 };
        }); return out; }""")
    check("🎮 미니게임 버튼 — 일반 행동 버튼 줄과 분리(아래 카드)", all(v["inCard"] and v["rowBtns"] >= 4 for v in sep.values()), sep)

    # ── ⛪ 예배당: 장미창 제거 + 개신교 아치창 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('church')")
    await pg.wait_for_timeout(1200)
    c = await pg.evaluate("() => window.__ML_PRAYER3D.getState()")
    check("⛪ 예배당 — 장미창 제거 · 개신교 아치형 아이보리 창(centerWin)", c.get("centerWin") is True and c.get("rose") is False and c.get("ready") and c.get("mode") == "webgl", (c.get("centerWin"), c.get("rose"), c.get("mode")))
    await scene_shot(pg, f"v4102-{tag}-chapel-clean.png")

    # ── 💬 말풍선 리액션 ──
    q = await pg.evaluate("""() => [...document.querySelectorAll('.w480-sp-pane.on .w480-sayquick button')].map((b) => b.textContent.trim())""")
    check("💬 1초 리액션 4종 (🚀 가즈아! · 😭 살려줘 · 🍜 라면각 · 🙏 아멘)", q == ["🚀 가즈아!", "😭 살려줘", "🍜 라면각", "🙏 아멘"], q)
    await pg.click('.w480-sp-pane.on [data-sayq="sayGaja"]')
    await pg.wait_for_timeout(700)
    bub = await pg.evaluate("""() => { const bs = [...document.querySelectorAll('.w480-sp-pane.on .w480-pr-bub.on')];
        const b = bs.find((x) => x.textContent.trim() === '🚀 가즈아!') || null;
        if (!b) return { none: true, all: bs.map((x) => x.textContent.trim().slice(0, 20)), speech: window.__ML_SPACES.getState().speech };
        const r = b.getBoundingClientRect(); const st = document.querySelector('.w480-sp-pane.on .w480-pr-3d').getBoundingClientRect();
        return { txt: b.textContent, vis: r.width > 0 && r.height > 0, inside: r.left >= st.left - 2 && r.right <= st.right + 2 && r.top >= st.top - 2 && r.bottom <= st.bottom + 2,
                 anim: getComputedStyle(b).animationName, speech: window.__ML_SPACES.getState().speech }; }""")
    check("💬 '🚀 가즈아!' 원탭 → 내 3D 아바타 머리 위 말풍선 표시 (통통 튀는 애니메이션)",
          bool(bub) and bub.get("txt") == "🚀 가즈아!" and bub.get("vis") and bub.get("inside") and "w480BubPop" in (bub.get("anim") or "") and bub["speech"]["txt"] == "🚀 가즈아!", bub)
    await shot(pg, f"v4102-{tag}-bubble.png")
    # 한 줄 입력 + 보내기
    await pg.fill(".w480-sp-pane.on .w480-sayinp", "오늘도 상한가 가자")
    await pg.click(".w480-sp-pane.on .w480-saysend")
    await pg.wait_for_timeout(600)
    bub2 = await pg.evaluate("""() => { const bs = [...document.querySelectorAll('.w480-sp-pane.on .w480-pr-bub.on')];
        const b = bs.find((x) => x.textContent.trim() === '오늘도 상한가 가자'); const inp = document.querySelector('.w480-sp-pane.on .w480-sayinp');
        return { txt: b ? b.textContent : '', inp: inp.value, speech: window.__ML_SPACES.getState().speech.txt }; }""")
    check("💬 한 줄 입력 + 보내기 → 말풍선 표시 · 입력칸 초기화", bub2["txt"] == "오늘도 상한가 가자" and bub2["inp"] == "" and bub2["speech"] == "오늘도 상한가 가자", bub2)

    # ── 👣 바닥 리플 · 발자국 먼지 · 셰이크 ──
    cvs = await pg.query_selector('.w480-sp-pane.on .w480-pr-3d canvas')
    await cvs.scroll_into_view_if_needed()
    await pg.wait_for_timeout(200)
    bb = await cvs.bounding_box()
    r0 = await pg.evaluate("() => window.__ML_SPACES.getState().fx.ripple")
    await pg.mouse.click(bb["x"] + bb["width"] * 0.5, bb["y"] + bb["height"] * 0.7)
    await pg.wait_for_timeout(200)
    rp = await pg.evaluate("""() => ({ n: window.__ML_SPACES.getState().fx.ripple, el: (() => { const e = document.querySelector('.w480-sp-pane.on .w480-tapripple'); return !!e; })(), anim: (() => { const e = document.querySelector('.w480-sp-pane.on .w480-tapripple'); return e ? getComputedStyle(e).animationName : ''; })() })""")
    check("👣 바닥 탭 → 동그란 물결 리플 생성", rp["n"] > r0 and rp["el"] and "w480Ripple" in rp["anim"], rp)
    d0 = await pg.evaluate("() => window.__ML_SPACES.getState().fx.dust")
    await drag_joystick(pg, '.w480-sp-pane.on .w480-pr-joy', 1400)
    okdust = await wait_until(pg, f"() => window.__ML_SPACES.getState().fx.dust > {d0}", 6000, 150)
    d1 = await pg.evaluate("() => window.__ML_SPACES.getState().fx.dust")
    check("👣 걸을 때 발자국 먼지 파티클 생성", okdust and d1 > d0, (d0, d1))

    # ── 🖥️ 트레이딩룸 — 풀매수 셰이크 + 3연승 칭호 + 5초 급등/급락 버튼 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    oktr = await wait_until(pg, "() => { const g = window.__ML_TRADING3D.getState(); return g.loaded === true && g.buf === 'webgl'; }", 12000)
    check("🖥️ 트레이딩룸 로드", oktr)
    trbtn = await pg.evaluate("""() => { const b = document.querySelector('.w480-sp-pane.on .w480-guess-open'); const card = document.querySelector('.w480-sp-pane.on .w480-minigame-card');
        return b ? { txt: b.textContent.replace(/\\s+/g, ' ').trim(), inCard: !!card && card.contains(b), lb: card ? card.querySelector('.w480-minigame-lb').textContent.trim() : '' } : null; }""")
    check("🎮 트레이딩룸 미니게임 — '📈 5초 급등/급락' (중복 이모지 0 · 별도 카드)", bool(trbtn) and trbtn["txt"] == "📈 5초 급등/급락" and trbtn["inCard"] and trbtn["lb"] == "🎮 미니게임", trbtn)
    await pg.click('.w480-sp-pane.on .w480-tr3-zone[data-zone="desk"]')
    oksit = await wait_until(pg, "() => window.__ML_TRADING3D.getState().pose === 'sit'", 12000, 200)
    await pg.wait_for_timeout(1200)
    await pg.click('.w480-sp-pane.on .w480-tr3-ctx [data-act="buy"]')
    shake = await pg.evaluate("() => { const s = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); return s ? { cls: s.classList.contains('w480-shake'), anim: getComputedStyle(s).animationName } : null; }")
    check("👣 풀매수 → 미세 카메라 셰이크", oksit and bool(shake) and shake["cls"] and "w480Shake" in shake["anim"], (oksit, shake))
    # 5초 급등/급락 3연승 → 📈 예언가
    await pg.wait_for_timeout(600)
    await pg.click('.w480-sp-pane.on .w480-guess-open')
    await pg.wait_for_timeout(400)
    for r in range(3):
        if r > 0:
            await pg.click('.w480-sp-pane.on .w480-guess-again')
            await pg.wait_for_timeout(300)
        await pg.click('.w480-sp-pane.on .w480-guess-up')
        await pg.wait_for_timeout(250)
        await pg.evaluate("() => { const g = window.__ML_TRADING3D.getState().guess; window.__ML_TRADING3D.guessSetCur(g.startP * 1.003); window.__ML_TRADING3D.guessFinishNow(); }")
        await wait_until(pg, "() => window.__ML_TRADING3D.getState().guess.phase === 'result'", 4000)
    ach1 = await pg.evaluate("() => ({ a: window.__ML_SPACES.getState().ach, g: window.__ML_TRADING3D.getState().guess })")
    check("🏅 트레이딩룸 3연승 → ach.streak3 저장", bool(ach1["a"].get("streak3")) and ach1["g"]["streak"] >= 3, ach1["a"])
    await pg.click('.w480-sp-pane.on .w480-guess-x')
    await pg.wait_for_timeout(250)

    # ── 🌉 한강 — 황금 라면 SSS → 🍜 라면장인 + 불꽃놀이 셰이크 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('hangang')")
    await pg.wait_for_timeout(1000)
    await pg.click('.w480-sp-pane.on [data-hg="fw"]')
    sh2 = await pg.evaluate("() => { const s = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); return s ? s.classList.contains('w480-shake') : false; }")
    check("👣 불꽃놀이 → 미세 카메라 셰이크", sh2)
    await pg.click('.w480-sp-pane.on .w480-act-ramegame')
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => window.__ML_HANGANG3D.ramenTapAt(0.85)")
    await pg.wait_for_timeout(500)
    ach2 = await pg.evaluate("() => ({ a: window.__ML_SPACES.getState().ach, g: window.__ML_HANGANG3D.getState().ramenGame })")
    check("🏅 한강 황금 라면 SSS → ach.ramenSSS 저장", bool(ach2["a"].get("ramenSSS")) and ach2["g"]["result"] == "hgRamenSSS", ach2["a"])
    await pg.click('.w480-sp-pane.on .w480-ramen-x')
    await pg.wait_for_timeout(200)

    # ── 🚀 화성 — 로켓 궤도 → 🚀 궤도정복 + 셰이크 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('mars')")
    okm = await wait_until(pg, "() => { const m = window.__ML_MARS3D.getState(); return m.ready === true && m.three === true; }", 9000)
    await pg.wait_for_timeout(1000)
    await pg.click('.w480-sp-pane.on .w480-mars-launchbtn')
    okg = await wait_until(pg, "() => window.__ML_MARS3D.getState().rocket.phase === 'gauge'", 15000)
    await pg.evaluate("() => window.__ML_MARS3D.rocketTap(0.77)")
    sh3 = await pg.evaluate("() => { const s = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); return s ? s.classList.contains('w480-shake') : false; }")
    await pg.wait_for_timeout(500)
    ach3 = await pg.evaluate("() => ({ a: window.__ML_SPACES.getState().ach, r: window.__ML_MARS3D.getState().rocket })")
    check("🏅 화성 궤도 성공 → ach.marsOrbit 저장", okm and okg and bool(ach3["a"].get("marsOrbit")) and ach3["r"]["result"] == "marsOrbit", ach3["a"])
    check("👣 로켓 발사 → 미세 카메라 셰이크", sh3)
    await pg.click('.w480-sp-pane.on .w480-rocket-x')
    await pg.wait_for_timeout(250)

    # ── ☸️ 법당 — 108배 → 🙏 108배 · 목탁 리듬 버튼 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('temple')")
    await pg.wait_for_timeout(900)
    await pg.evaluate("""() => { const b = document.querySelector('.w480-sp-pane.on [data-tp="bow"]'); for (let i = 0; i < 108; i++) b.click(); }""")
    await pg.wait_for_timeout(400)
    ach4 = await pg.evaluate("() => ({ a: window.__ML_SPACES.getState().ach, t: window.__ML_TEMPLE3D.getState() })")
    check("🏅 법당 108배 → ach.bows108 저장", bool(ach4["a"].get("bows108")), (ach4["a"], ach4["t"].get("bows")))
    tt = await pg.evaluate("""() => { const b = document.querySelector('.w480-sp-pane.on [data-tp="rhythm"]'); const sp = b.querySelector('span');
        return { txt: b.textContent.replace(/\\s+/g, ' ').trim(), trunc: sp.scrollWidth > sp.clientWidth + 1, inCard: !!b.closest('.w480-minigame-card') }; }""")
    check("☸️ 법당 버튼 '🥁 목탁 리듬' — 중복 이모지 0 · 말줄임 0 · 미니게임 카드", tt["txt"] == "🥁 목탁 리듬" and not tt["trunc"] and tt["inCard"], tt)

    # ── 🏅 칭호 배지 4종 (내 닉네임 옆) ──
    await pg.wait_for_timeout(600)
    titles = await pg.evaluate("""() => { const tg = document.querySelector('.w480-sp-pane.on .w480-pr-tag-me .w480-title-tag');
        const ls = JSON.parse(localStorage.getItem('ml.v480.ach') || '{}');
        window.__ML_SPACES.switchTo('church');
        return { html: tg ? tg.textContent : '', hidden: tg ? tg.hidden : null, keys: Object.keys(ls).sort(), n: tg ? tg.querySelectorAll('b').length : 0,
                 anim: tg ? getComputedStyle(tg.querySelector('b') || tg).animationName : '' }; }""")
    check("🏅 내 닉네임 옆 칭호 태그 4종 (🍜 라면장인 · 🚀 궤도정복 · 🙏 108배 · 📈 예언가) 반짝임",
          titles["n"] == 4 and all(x in titles["html"] for x in ["🍜 라면장인", "🚀 궤도정복", "🙏 108배", "📈 예언가"]) and titles["keys"] == ["bows108", "marsOrbit", "ramenSSS", "streak3"] and "w480TitleShine" in titles["anim"], titles)
    await pg.wait_for_timeout(900)
    await scene_shot(pg, f"v4102-{tag}-titles.png")

    # ── 📸 포토모드 스탬프 (캡처) ──
    stamp0 = await pg.evaluate("() => window.__ML_SPACES.getState().photoStamp")
    await pg.click(".w480-sp-bar .w480-pr-capbtn")
    okcap = await wait_until(pg, "() => /마켓라이브 · .+ · 실시간 시세/.test(window.__ML_SPACES.getState().photoStamp || '')", 10000, 150)
    stamp1 = await pg.evaluate("() => window.__ML_SPACES.getState().photoStamp")
    await wait_until(pg, "() => { const m = document.getElementById('capModal'); const img = document.getElementById('capImg'); return !!m && !m.hidden && !!img && (img.naturalWidth > 50 || (img.src || '').length > 80); }", 8000, 150)
    capm = await pg.evaluate("""() => { const m = document.getElementById('capModal'); const img = document.getElementById('capImg');
        return { open: !!m && !m.hidden && getComputedStyle(m).display !== 'none', hasImg: !!img && (img.naturalWidth > 50 || (img.src || '').length > 80) }; }""")
    check("📸 캡처 → 포토모드 스탬프 합성 ('마켓라이브 · 예배당 · 실시간 시세' + KOSPI/BTC)",
          okcap and "마켓라이브" in (stamp1 or "") and "KOSPI" in (stamp1 or "") and "BTC" in (stamp1 or ""), (stamp0, stamp1))
    check("📸 캡처 공유 모달 열림 (스탬프 합성 이미지)", bool(capm) and capm["open"] and capm["hasImg"], capm)
    await shot(pg, f"v4102-{tag}-stamp.png")
    await pg.evaluate("""() => { const m = document.getElementById('capModal'); if (m && !m.hidden) { const x = document.getElementById('capClose'); if (x) x.click(); } }""")
    await pg.wait_for_timeout(300)

    # ── 한강·화성 버튼 라벨 검증 (중복 이모지 0 · 말줄임 0) ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('hangang')")
    await pg.wait_for_timeout(600)
    hg = await pg.evaluate("""() => { const b = document.querySelector('.w480-sp-pane.on [data-hg="ramegame"]'); const sp = b.querySelector('span');
        return { txt: b.textContent.replace(/\\s+/g, ' ').trim(), trunc: sp.scrollWidth > sp.clientWidth + 1 }; }""")
    check("🌉 한강 버튼 '🍜 황금 라면' — 중복 이모지 0 · 말줄임 0", hg["txt"] == "🍜 황금 라면" and not hg["trunc"], hg)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('mars')")
    await pg.wait_for_timeout(600)
    ms = await pg.evaluate("""() => { const q = (s) => { const b = document.querySelector('.w480-sp-pane.on ' + s); const sp = b.querySelector('span'); return { txt: b.textContent.replace(/\\s+/g, ' ').trim(), trunc: sp.scrollWidth > sp.clientWidth + 1 }; };
        return { chute: q('[data-mars="chute"]'), launch: q('.w480-mars-launchbtn'), dup: [...document.querySelectorAll('.w480-sp-pane.on .w480-actbtn')].filter((b) => /(.)\\1/.test(b.textContent.replace(/\\s/g, '').slice(0, 4))).length }; }""")
    check("🚀 화성 버튼 '🪂 낙하산 탈출' · '🚀 로켓 발사' — 중복 이모지 0 · 말줄임 0",
          ms["chute"]["txt"] == "🪂 낙하산 탈출" and not ms["chute"]["trunc"] and ms["launch"]["txt"] == "🚀 로켓 발사" and not ms["launch"]["trunc"], ms)

    # 5대 공간 전체 중복 이모지 0
    dup = []
    for sp in ["church", "temple", "trading", "hangang", "mars"]:
        await pg.evaluate("(k) => window.__ML_SPACES.switchTo(k)", sp)
        await pg.wait_for_timeout(350)
        d = await pg.evaluate("""() => [...document.querySelectorAll('.w480-sp-pane.on .w480-actbtn, .w480-sp-pane.on .w480-sayquick button')]
            .map((b) => b.textContent.replace(/\\s+/g, ' ').trim()).filter((t) => { const m = t.match(/^([^\\uAC00-\\uD7A3A-Za-z0-9]+)/); return false; })""")
        # 이모지 중복: 첫 토큰이 같은 비한글 기호 2개 반복인지
        dup += await pg.evaluate("""(k) => [...document.querySelectorAll('.w480-sp-pane.on .w480-actbtn')].filter((b) => {
            const t = [...b.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join('').trim();
            const sp = b.querySelector('span'); const s = sp ? sp.textContent.trim() : '';
            return t && s && s.startsWith(t) && t.length <= 3;
          }).map((b) => b.textContent.replace(/\\s+/g, ' ').trim())""", sp)

    # ── 가로 넘침 0 ──
    ov = []
    for sp in ["church", "temple", "trading", "hangang", "mars"]:
        await pg.evaluate("(k) => window.__ML_SPACES.switchTo(k)", sp)
        await pg.wait_for_timeout(350)
        o = await pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth })")
        ov.append((sp, o["sw"], o["cw"]))
    check("5대 공간 가로 넘침 0 (390px)", all(x[1] <= x[2] for x in ov), ov)
    check("버튼 중복 이모지 0건 (전 공간)", len(dup) == 0, dup[:5])

    # ── 📷 스크린샷: 화성/한강/법당 버튼 (중복 이모지 제거) — 3장을 세로로 이어붙임 ──
    try:
        from PIL import Image
        clips = []
        for sp in ["temple", "hangang", "mars"]:
            await pg.evaluate("(k) => window.__ML_SPACES.switchTo(k)", sp)
            await pg.wait_for_timeout(500)
            try:
                await pg.evaluate("""() => { const pane = document.querySelector('.w480-sp-pane.on');
                    const ctl = pane.querySelector('.w480-tr3-zones, .w480-sp-ctl:not(.w480-minigame-card):not(.w480-tr3-ctx):not(.w480-tr3-extra), .w480-pr-ctl');
                    if (ctl) ctl.scrollIntoView({ block: 'center' }); }""")
                await pg.wait_for_timeout(450)
            except Exception:
                pass
            box = await pg.evaluate("""() => { const pane = document.querySelector('.w480-sp-pane.on');
                const ctl = pane.querySelector('.w480-tr3-zones, .w480-sp-ctl:not(.w480-minigame-card):not(.w480-tr3-ctx):not(.w480-tr3-extra), .w480-pr-ctl');
                const mg = pane.querySelector('.w480-minigame-card');
                if (!ctl || !mg) return null; const a = ctl.getBoundingClientRect(), b = mg.getBoundingClientRect();
                const y0 = Math.max(0, Math.floor(a.top - 4)), y1 = Math.min(innerHeight, Math.ceil(b.bottom + 6));
                return { x: 0, y: y0, w: innerWidth, h: Math.max(10, y1 - y0) }; }""")
            if box:
                p = os.path.join(OUT, f".clip-buttons-{tag}-{sp}.png")
                shot_ok = False
                for attempt in range(4):
                    try:
                        await pg.screenshot(path=p, clip={"x": box["x"], "y": box["y"], "width": box["w"], "height": box["h"]}, timeout=20000)
                        shot_ok = True
                        break
                    except Exception:
                        await pg.wait_for_timeout(700 + 500 * attempt)
                if not shot_ok:
                    # 폴백 — 뷰포트 전체를 찍어 잘라 낸다
                    vp = os.path.join(OUT, f".vp-buttons-{tag}-{sp}.png")
                    await pg.screenshot(path=vp, full_page=False, timeout=45000)
                    im = Image.open(vp)
                    sx = im.width / 390.0
                    im.crop((int(box["x"] * sx), int(box["y"] * sx), int((box["x"] + box["w"]) * sx), int((box["y"] + box["h"]) * sx))).save(p)
                    try:
                        os.remove(vp)
                    except Exception:
                        pass
                clips.append(p)
        if clips:
            ims = [Image.open(p) for p in clips]
            W = max(i.width for i in ims)
            H = sum(i.height for i in ims) + 8 * (len(ims) - 1)
            canvas = Image.new("RGB", (W, H), (10, 14, 22))
            yy = 0
            for im in ims:
                canvas.paste(im, (0, yy)); yy += im.height + 8
            canvas.save(os.path.join(OUT, f"v4102-{tag}-buttons.png"))
            for p in clips:
                try:
                    os.remove(p)
                except Exception:
                    pass
            check("📷 저장: v4102-%s-buttons.png (법당·한강·화성 버튼)" % tag, True)
        else:
            check("📷 저장: v4102-%s-buttons.png (법당·한강·화성 버튼)" % tag, False, "clip 실패")
    except Exception as e:
        check("📷 저장: v4102-%s-buttons.png (법당·한강·화성 버튼)" % tag, False, str(e))

    # ── ❓ 도움말 확대 (새 항목 3단 구조 + 기존 11개 의도 한 줄) ──
    items = await pg.evaluate("() => Object.keys(ML_HELP_ITEMS)")
    check("❓ 도움말 항목 확대 (기존 11 + 신규 24 이상)", len(items) >= 34, len(items))
    for hid in ["homeMkt", "homeWatch", "homeCal", "homeNews", "aiBrief", "hotRank", "hangangTemp", "tabIdx", "tabStk", "tabCoin", "tabFx", "tabEtf", "tabSemi", "tabRaw", "calendar", "news", "setLang", "setAlert", "setDisplay", "setRefresh", "setData", "noticeHelp", "prayerBoard", "metaverse", "minigame", "brake", "saju", "bamboo"]:
        check(f"❓ 도움말 항목 존재: {hid}", hid in items)
    for hid in ["metaverse", "minigame", "calendar", "tabCoin"]:
        r = await pg.evaluate("""(id) => { window.mlHelpOpen(id); const w = document.getElementById('mlHelpWrap'); const p = document.getElementById('mlHelpPop');
            const secs = [...p.querySelectorAll('.mlhelp-sec')]; const out = { open: !!w && !w.hidden, n: secs.length, ks: secs.map((s) => (s.querySelector('.mlhelp-k') || {}).textContent || ''), txt: p.textContent.replace(/\\s+/g, ' ').trim().slice(0, 90), ov: p.scrollWidth <= p.clientWidth + 1 }; window.mlHelpClose(); return out; }""", hid)
        check(f"❓ 도움말 3단 구조(왜·쉽게·참고): {hid}", r["open"] and r["n"] == 3 and "왜 만들었나요?" in r["ks"][0] and "쉽게" in r["ks"][1] and "참고" in r["ks"][2] and r["ov"], r)
    fng = await pg.evaluate("""() => { window.mlHelpOpen('fng'); const secs = [...document.querySelectorAll('#mlHelpPop .mlhelp-sec')]; const ks = secs.map((s) => (s.querySelector('.mlhelp-k') || {}).textContent || ''); window.mlHelpClose(); return { n: secs.length, k0: ks[0] }; }""")
    check("❓ 기존 도움말(fng)에도 '왜 만들었나요?' 의도 한 줄 추가", fng["n"] == 4 and "왜 만들었나요?" in fng["k0"], fng)

    # 각 탭에 ? 버튼이 실제로 붙었는지
    await pg.evaluate("() => setNav('home')"); await pg.wait_for_timeout(500)
    hm = await pg.evaluate("() => [...document.querySelectorAll('#view-home .ml-help-btn')].map((b) => b.getAttribute('data-help'))")
    check("❓ 홈 카드 도움말 버튼 (글로벌 마켓·관심종목·일정·속보·AI·랭킹·한강·매매동향)", all(x in hm for x in ["homeMkt", "homeWatch", "homeCal", "homeNews", "aiBrief", "hotRank", "hangangTemp", "trend"]), hm)
    await pg.evaluate("() => setNav('market')"); await pg.wait_for_timeout(700)
    mk = {}
    for tab in ["idx", "fut", "coin", "fx", "semi", "cmd", "bond"]:
        await pg.evaluate("(t) => selectTab(t)", tab); await pg.wait_for_timeout(450)
        mk[tab] = await pg.evaluate("() => [...document.querySelectorAll('#list .ml-help-btn')].map((b) => b.getAttribute('data-help'))")
    await pg.evaluate("() => selectTab('etf')"); await pg.wait_for_timeout(600)
    mk["etf"] = await pg.evaluate("() => [...document.querySelectorAll('#list .ml-help-btn')].map((b) => b.getAttribute('data-help'))")
    await pg.evaluate("() => selectTab('stk')"); await pg.wait_for_timeout(600)
    mk["stk"] = await pg.evaluate("() => [...document.querySelectorAll('#list .ml-help-btn')].map((b) => b.getAttribute('data-help'))")
    check("❓ 시장 탭 9개 지표 도움말 버튼 (지수·선물·주식·코인·환율·ETF·반도체·원자재·채권)",
          mk["idx"] == ["tabIdx"] and "futclose" in mk["fut"] and "tabStk" in mk["stk"] and mk["coin"] == ["tabCoin"] and mk["fx"] == ["tabFx"] and "tabEtf" in mk["etf"] and mk["semi"] == ["tabSemi"] and mk["cmd"] == ["tabRaw"] and mk["bond"] == ["bond"], mk)
    await pg.evaluate("() => setNav('calendar')"); await pg.wait_for_timeout(450)
    calh = await pg.evaluate("() => [...document.querySelectorAll('#view-calendar .ml-help-btn')].map((b) => b.getAttribute('data-help'))")
    await pg.evaluate("() => setNav('news')"); await pg.wait_for_timeout(450)
    nwh = await pg.evaluate("() => [...document.querySelectorAll('#view-news .ml-help-btn')].map((b) => b.getAttribute('data-help'))")
    await pg.evaluate("() => setNav('tools')"); await pg.wait_for_timeout(450)
    th = await pg.evaluate("() => [...document.querySelectorAll('#view-tools .ml-help-btn')].map((b) => b.getAttribute('data-help'))")
    check("❓ 캘린더·뉴스·설정 도움말 버튼", "calendar" in calh and "news" in nwh and all(x in th for x in ["setLang", "setAlert", "setDisplay", "setRefresh", "setData", "noticeHelp"]), (calh, nwh, th))
    await pg.evaluate("() => setNav('extra')"); await pg.wait_for_timeout(500)
    pl = await pg.evaluate("() => [...new Set([...document.querySelectorAll('#view-extra .ml-help-btn')].map((b) => b.getAttribute('data-help')))]")
    check("❓ 개미놀이터·메타버스 도움말 (전광판·5대 3D·미니게임·브레이크·사주)", all(x in pl for x in ["prayerBoard", "metaverse", "minigame", "brake", "saju"]), pl)

    # ── ◀ 뒤로가기 한 번에 종료 방지 강화 ──
    hs0 = await pg.evaluate("() => ({ st: !!(history.state && history.state.ml === 1), h: location.hash })")
    check("◀ 로드 후에도 센티넬 유지 (history.state.ml=1)", hs0["st"] is True, hs0)
    await pg.evaluate("() => setNav('market')"); await pg.wait_for_timeout(400)
    await pg.evaluate("() => history.back()"); await pg.wait_for_timeout(650)
    navb = await pg.evaluate("() => ({ nav: state.nav, st: !!(history.state && history.state.ml === 1) })")
    check("◀ 시장 탭에서 history.back() → 홈 이동 + 센티넬 재장전", navb["nav"] == "home" and navb["st"] is True, navb)
    await pg.evaluate("() => setNav('extra')"); await pg.wait_for_timeout(500)
    await pg.evaluate("() => history.back()"); await pg.wait_for_timeout(650)
    nav2 = await pg.evaluate("() => state.nav")
    check("◀ 개미놀이터 탭에서 history.back() → 홈 이동", nav2 == "home", nav2)
    # 공지 모달 열고 back → 모달만 닫힘
    await pg.click("#noticeBtn"); await pg.wait_for_timeout(400)
    await pg.evaluate("() => history.back()"); await pg.wait_for_timeout(650)
    ovn = await pg.evaluate("() => ({ modal: !!document.querySelector('.w480-modal-wrap'), nav: state.nav, st: !!(history.state && history.state.ml === 1) })")
    check("◀ 공지 모달 열린 채 back → 모달만 닫힘 + 홈 유지 + 재장전", (not ovn["modal"]) and ovn["nav"] == "home" and ovn["st"] is True, ovn)
    # 홈에서 back 1회 → 안내 토스트 + 앱 유지 + 센티넬 재-push
    await pg.evaluate("() => history.back()"); await pg.wait_for_timeout(600)
    hb = await pg.evaluate("""() => { const t = document.getElementById('toast'); return { alive: typeof VERSION !== 'undefined', toast: t ? t.textContent : '', st: !!(history.state && history.state.ml === 1), url: location.pathname + location.hash }; }""")
    check("◀ 홈에서 back 1회 → '한 번 더 누르면 종료돼요' 안내 + 앱 유지 + 센티넬 재-push", hb["alive"] and "한 번 더" in hb["toast"] and hb["st"] is True, hb)
    # 2초 안 재클릭 시뮬레이션 — lastBackAt 확인 (실제 이탈 대신 상태만 검증)
    dbl = await pg.evaluate("() => typeof BACK_GUARD !== 'undefined' && BACK_GUARD.lastBackAt > 0")
    check("◀ 2초 내 재클릭 종료창(첫 back 뒤 lastBackAt 기록)", dbl is True)

    await pg.evaluate("() => setNav('extra')"); await pg.wait_for_timeout(500)

    check("JS 예외 0", len(page_errs) == 0, page_errs[:3])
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
    with open(os.path.join(OUT, f"v4102-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.10.2", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

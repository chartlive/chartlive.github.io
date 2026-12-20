#!/usr/bin/env python3
"""v4.11.5 검수 —
① 🌴 하와이(익절 해변) 3D 월드 — 바다·파도 거품·야자수 5·티키 바 ALOHA·선베드·서핑보드·해먹·캠프파이어
   + NPC 4명 · 6액션 실클릭 픽셀 변화 · 4번째 리액션 `익절!`(떼창 aloha) · 축제 날씨 = 하와이의 밤
② 📦 길바닥(깡통촌) 3D 월드 — 아스팔트·박스 텐트·신문지·가로등 빛 원뿔·웅덩이·드럼통 불·길냥이
   + NPC 4명 · 6액션 실클릭 픽셀 변화 · 4번째 리액션 `복구각!`(떼창 bokgu) · 하락장 폭우(굵은 빗줄기·슬픈 빗소리)
③ 🎮 새 미니게임 2종 — 🏄 서핑 파도 타기 · 🪙 동전 줍기 (열림 · 그만하기 무벌점 · 5콤보 클리어 ★ · 하단 컴팩트 결과 배지)
④ ⭐ 황금 별 7종 확장(clearCount 7 · starStr 최대 7 · 5개 이상 전설 오라 유지) · 🧭 7대 공간 탭 두 줄 정리(390px 잘림 0)
⑤ 버전 4.11.5 · sw ml-v4.11.5 · 공지 최신 4.11.5 · 보존(구글 확인 파일·메타 5개·worker 미수정·chartlive 0건)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4115.py --local --shard a
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4115.py --local --shard b --skip-static
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4115.py --local --merge
  # 라이브(https://marketlive.kr/) 도 동일하게 --shard a / b / --merge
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
import urllib.request

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8979
GVER1 = "280KxIgPgrV_CMbZGUSHEKpP5F1GO1_jxCA7Xiarvxo"
GVER2 = "x2qVDKSuSo72_PQH5TFE1jvaGJhVG52ssd29Gg6q4q0"
GVER3 = "lctvsi9vXzzPxuDHTh2LFUebTonRZz7DiXGZ-uQKKi8"
NAVER1 = "92637ec486feafbbcd0c1fe30344eaabaabf425a"
NAVER2 = "021ea983846ee32fa5528f86e4fbe1ed4fd75675"
RUNTIME = ["index.html", "app.js", "v480_widgets.js", "v483_report.js", "sw.js", "i18n.js", "i18n-data.js",
           "manifest.json", "manifest.webmanifest", "en/index.html", "ja/index.html", "zh/index.html",
           "about.html", "privacy.html", "styles.css", "v480_widgets.css", "v483_report.css", "v486_news_rank.css"]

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


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def meta_contents(html, key):
    out = []
    for m in re.finditer(r"<meta\s+[^>]*>", html):
        tag = m.group(0)
        if ('name="%s"' % key) in tag:
            c = re.search(r'content="([^"]*)"', tag)
            if c:
                out.append(c.group(1))
    return out


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    idx = read("index.html")
    sw = read("sw.js")
    app = read("app.js")
    wid = read("v480_widgets.js")
    rep = read("v483_report.js")
    wcss = read("v480_widgets.css")
    rd = read("README.md")
    man = json.loads(read("manifest.json"))
    man2 = json.loads(read("manifest.webmanifest"))

    # ── 버전 ──
    check("버전 index.html ?v=4.11.5 (4.11.4 쿼리 잔존 0)",
          "?v=4.11.5" in idx and "?v=4.11.4" not in idx)
    check("버전 sw.js ml-v4.11.5 + 캐시 주석 v4.11.5",
          "const VERSION = 'ml-v4.11.5';" in sw and "* v4.11.5:" in sw)
    check("버전 app.js v4.11.5 · v480_widgets.js 4.11.5 · v483_report.js 4.11.5",
          "const VERSION = 'v4.11.5';" in app and "const VERSION = '4.11.5';" in wid and "var VERSION = '4.11.5';" in rep)
    check("공지 최신 4.11.5 타임라인", "const NOTICE_LATEST = '4.11.5';" in wid and "{ ver: 'v4.11.5', date: '2026.12.20'" in wid)
    check("manifest.json/webmanifest 아이콘 쿼리 4.11.5 · 동일 사본",
          man == man2 and all("?v=4.11.5" in i["src"] for i in man["icons"]))
    check("en/ja/zh 페이지 쿼리 4.11.5",
          all("?v=4.11.5" in read(p) and "?v=4.11.4" not in read(p) for p in ["en/index.html", "ja/index.html", "zh/index.html"]))

    # ── 보존 ──
    check("GSC 소유확인 파일 google4c106aeff053445f.html 유지", os.path.exists(os.path.join(ROOT, "google4c106aeff053445f.html")))
    gv = meta_contents(idx, "google-site-verification")
    nv = meta_contents(idx, "naver-site-verification")
    check("google-site-verification 3개 유지(순서 유지)", GVER1 in gv and GVER2 in gv and GVER3 in gv and gv.index(GVER1) < gv.index(GVER2) < gv.index(GVER3), gv)
    check("naver-site-verification 2개 유지", NAVER1 in nv and NAVER2 in nv and nv.index(NAVER1) < nv.index(NAVER2), nv)
    left = [p for p in RUNTIME if "chartlive.github.io" in read(p)]
    check("런타임 HTML·JS·CSS·manifest 에 chartlive.github.io 잔존 0건", left == [], left)
    wrk = read("worker/index.js")
    check("worker/index.js 미수정 — ALLOWED_ORIGINS 4개·SITE_URL marketlive.kr 그대로",
          "const ALLOWED_ORIGINS = ['https://chartlive.github.io', 'https://dannyyoon7.github.io', 'https://marketlive.kr', 'https://www.marketlive.kr'];" in wrk
          and "const SITE_URL = 'https://marketlive.kr/';" in wrk)

    # ── 🌴 하와이 · 📦 길바닥 코드 ──
    check("SP_SPACES 7대 공간 (church·temple·trading·mars·hangang·hawaii·street 순서)",
          "{ key: 'hangang', ic: '🌉', ttl: 'spHangang', ttlLong: 'spHangangTtl' }," in wid
          and "{ key: 'hawaii', ic: '🌴', ttl: 'spHawaii', ttlLong: 'spHawaiiTtl' }," in wid
          and "{ key: 'street', ic: '📦', ttl: 'spStreet', ttlLong: 'spStreetTtl' }," in wid
          and wid.index("key: 'hangang'") < wid.index("key: 'hawaii'") < wid.index("key: 'street'"))
    check("7대 공간 pane + 마운트 + 부제·제목 + 챕터 채널",
          all(s in wid for s in ['data-pane="hawaii"', 'data-pane="street"', 'acts.hawaii = mountHawaii(', 'acts.street = mountStreet(',
                                 "hawaii: 'spHawaiiSub', street: 'spStreetSub'", "hawaii: 'spHawaiiTtl', street: 'spStreetTtl'",
                                 "hawaii: 'ml-space-hawaii', street: 'ml-space-street'"]))
    check("하와이 3D 뷰 구성요소 — 파도·거품·야자수 5·ALOHA 네온·선베드·파라솔·서핑보드·해먹·캠프파이어",
          all(s in wid for s in ["function createHawaiiView(THREE, canvas, W)", "const HW_NPC_DEFS = [", "mkPalm(-5.6, -1.2, 4.6, -0.8, 1);",
                                 "mkPalm(6.4, 1.6, 3.6, -0.7, 5);", "x.fillText('ALOHA', 256, 68);", "const waves = [];", "const shoreFoam =",
                                 "mkLounger(-0.6, M.cushion);", "const para = new THREE.Mesh(CN(1.55, 0.52, 16, 1, true), M.parasol);",
                                 "const surfStand = mkBoard(", "const ham = new THREE.Mesh(hamGeo,", "const flame1 = new THREE.Mesh(CN(0.26, 0.72, 8),"]))
    check("하와이 NPC 4명(익절왕·하와이이민·28478·야자수뷰) + 익절 말풍선",
          all(s in wid for s in ["nick: '익절왕'", "nick: '하와이이민'", "nick: '28478'", "nick: '야자수뷰'",
                                 "'회사 때려쳤다', '망고주스 달다', '코인 고맙다'"]))
    check("하와이 6액션 버튼(data-hw 6종 + surfgame) · 4번째 리액션 sayAloha(익절!)",
          all(('data-hw="%s"' % k) in wid for k in ["cocktail", "bed", "hula", "surfboard", "photo", "camp", "surfgame"])
          and "hawaii: 'sayAloha', street: 'sayBokgu'" in wid and "sayAloha: 'aloha'" in wid and "sayAloha: ['🌴 익절!'" in wid)
    check("하와이의 밤(축제 날씨) — 별 하늘·달·불꽃놀이",
          all(s in wid for s in ["const skyNight = new THREE.Mesh(", "const moon = add(SP(2.1, 20, 14)", "get night() { return nightK > 0.5; }",
                                 "const nTarget = (W.weather === 'festival') ? 1 : 0;"]))
    check("길바닥 3D 뷰 구성요소 — 아스팔트·박스 텐트·가로등 빛 원뿔·웅덩이·드럼통 불·길냥이·컵라면/깡통",
          all(s in wid for s in ["function createStreetView(THREE, canvas, W)", "const ST_NPC_DEFS = [", "cardTex('생존')", "new THREE.PlaneGeometry(1.25, 1.7), M.news",
                                 "const lampCone = new THREE.Mesh(CN(2.0, 4.35, 20, 1, true), coneMat);", "const puddles = [];",
                                 "const drumBody = new THREE.Mesh(C(0.42, 0.4, 0.86, 16), M.drum);", "const catG = new THREE.Group();", "const catTail = new THREE.Group();",
                                 "noodleG.position.set(ST_NOODLE.x, 0, ST_NOODLE.z)", "const binG = new THREE.Group();"]))
    check("길바닥 NPC 4명(깡통1호·ㅁㄴㅇㄹ·영끌사망·박스대장) + 웃픈 말풍선",
          all(s in wid for s in ["nick: '깡통1호'", "nick: 'ㅁㄴㅇㄹ'", "nick: '영끌사망'", "nick: '박스대장'",
                                 "'박스 하나만', '컵라면 물좀', '반등 오겠지', '내일은 떡상'"]))
    check("길바닥 6액션 버튼(data-st 6종 + coingame) · 4번째 리액션 sayBokgu(복구각!)",
          all(('data-st="%s"' % k) in wid for k in ["box", "paper", "noodle", "drum", "cat", "can", "coingame"])
          and "sayBokgu: 'bokgu'" in wid and "sayBokgu: ['📦 복구각!'" in wid)
    check("🌧️ 하락장 폭우 — 굵은 빗줄기(heavyRain) + 슬픈 빗소리 강화(SP_RAIN 940Hz·0.095)",
          all(s in wid for s in ["const heavyRainTex = sp3Tex(THREE, 16, 64,", "get rainHeavy() { return rainK > 0.5; }",
                                 "SP_RAIN.f.frequency.value = 940; SP_RAIN.g.gain.setTargetAtTime(0.095, SP_RAIN.ac.currentTime, 0.6);"]))
    # ── 🎮 미니게임 2종 ──
    check("🎮 MINI_SEL 7종(하와이 surfgame · 길바닥 coingame 추가)",
          "hawaii: '[data-hw=\"surfgame\"]', street: '[data-st=\"coingame\"]' };" in wid)
    check("🏄 서핑 파도 타기 — 게이지·존·포인터·5콤보 클리어·그만하기·결과 배지",
          all(s in wid for s in ["const SURF_NEED = 5, SURF_LIVES = 3, SURF_HALF = 0.085;", "function surfJudge(ptr)", "SURF.cleared = true; surfShowResult('hwSurfClear', 'hwSurfClearSub');",
                                 "function surfQuit()", "w480-surf-quit", "w480-surf-res", "clearSet('surf')", "openSurfGame() { surfOpen(); }", "surfTapAt(v)"]))
    check("🪙 동전 줍기 — 레인·손 존·동전 이동·5콤보 클리어·그만하기·결과 배지",
          all(s in wid for s in ["const COIN_NEED = 5, COIN_LIVES = 3, COIN_ZONE = 0.5, COIN_HALF = 0.085;", "function coinJudge(forceX)", "COIN.cleared = true; coinShowResult('stCoinClear', 'stCoinClearSub');",
                                 "function coinQuit()", "w480-coin-quit", "w480-coin-res", "clearSet('coin')", "openCoinGame() { coinOpen(); }", "coinSetX(v)"]))
    check("⭐ 황금 별 7종 확장 — CLEAR_DEFS surf·coin 추가 · starStr 최대 7 · 오라 setCount 최대 7(레벨은 5+ 전설 유지)",
          "{ k: 'surf',   ic: '🏄', key: 'cgSurf' }," in wid and "{ k: 'coin',   ic: '🪙', key: 'cgCoin' }," in wid
          and "Math.max(0, Math.min(7, n)); return '★'.repeat(k);" in wid and "Math.max(0, Math.min(7, Math.round(Number(n) || 0)))" in wid
          and "function auraLevelOf(n) { return n >= 5 ? 3 : n >= 3 ? 2 : n >= 1 ? 1 : 0; }" in wid)
    check("🧭 7대 공간 탭 390px 4+3 두 줄 정리 CSS · 잘림 방지(overflow visible)",
          ".w480-sp-tabs{ display:grid; grid-template-columns:repeat(12, minmax(0,1fr));" in wcss
          and ".w480-sp-tabs button:nth-child(n+5){ grid-column:span 4; }" in wcss
          and ".w480-sp-tabs button span{ font-size:10px; letter-spacing:-.4px; overflow:visible; text-overflow:clip; }" in wcss)
    check("CSS 서핑·동전 오버레이 스타일 (.w480-surf-tap · .w480-coin-lane · .w480-coin-ico.in · is-result 배지)",
          all(s in wcss for s in [".w480-surf-tap, .w480-coin-tap{", ".w480-coin-lane{", ".w480-coin-ico.in{",
                                  ".w480-game.is-result > .w480-surf-res,", ".w480-game.is-result > .w480-coin-res{ display:flex !important;"]))
    check("효과음 6종 추가(파도·우쿨렐레·카메라·동전·깡통·냥) + chorus 종류 aloha·bokgu",
          all(("function %s()" % f) in wid for f in ["spFxWave", "spFxUkulele", "spFxCamera", "spFxCoin", "spFxCanRattle", "spFxMeow"])
          and "aloha: ['익절! 플렉스! 🌴'" in wid and "bokgu: ['복구각! 📦'" in wid)
    # ── 4개국어 키 ──
    missing = []
    for k in ["spHawaii", "spStreet", "spHawaiiTtl", "spStreetTtl", "spHawaiiSub", "spStreetSub", "hwCocktail", "hwBed", "hwHula", "hwSurf", "hwPhoto", "hwCamp",
              "stBox", "stPaper", "stNoodle", "stDrum", "stCat", "stCan", "hwGameBtn", "hwSurfClear", "hwSurfFail", "stGameBtn", "stCoinClear", "stCoinFail",
              "sayAloha", "sayBokgu", "hwSurfStar", "stCoinStar", "envHwBar", "envStBox"]:
        m = re.search(r"^    %s: \[(.*?)\],\s*$" % k, wid, re.M)
        if not m:
            missing.append(k + ":none")
            continue
        try:
            arr = re.findall(r"'((?:[^'\\]|\\.)*)'", m.group(1))
            if len(arr) != 4 or not all(str(v).strip() for v in arr):
                missing.append(k + ":len" + str(len(arr)))
        except Exception:
            missing.append(k + ":parse")
    check("새 i18n 키 30종 ko/en/zh/ja 4개국어 완비", missing == [], missing)
    # ── 공지 카드 ──
    notice_m = re.search(r"const NOTICES = \[\s*\{ ver: 'v4\.11\.5', date: '[^']+', t: \[(.*?)\],\s*it: \[(.*?)\]\s*\},\s*\{ ver: 'v4\.11\.4'", wid, re.S)
    notice_ok, detail = False, ""
    if notice_m:
        try:
            t_arr = json.loads("[" + notice_m.group(1) + "]")
            it_arr = json.loads("[" + notice_m.group(2) + "]")
            all_txt = " ".join(t_arr) + " " + " ".join(" ".join(x) for x in it_arr)
            notice_ok = (len(t_arr) == 4 and len(it_arr) == 4 and all(isinstance(x, list) and len(x) == 4 for x in it_arr)
                         and all(str(v).strip() for x in it_arr for v in x)
                         and "하와이" in all_txt and "길바닥" in all_txt and "서핑 파도 타기" in all_txt and "동전 줍기" in all_txt
                         and "7대" in all_txt and "그만하기" in all_txt)
            detail = f"t={len(t_arr)}, items={len(it_arr)}"
        except Exception as e:
            detail = str(e)[:120]
    check("공지 최상단 v4.11.5 카드 — 4개국어 · 하와이·길바닥·미니게임 2종·7대 월드", notice_ok, detail)
    # ── 도움말 ──
    check("? 도움말(metaverse·minigame) 7대 월드·7별 반영",
          "['7대 3D 메타버스', 'Seven 3D worlds'" in app and "🌴 하와이 · 📦 길바닥 중 골라요" in app
          and "🌴 하와이 🏄 서핑 파도 타기 · 📦 길바닥 🪙 동전 줍기" in app and "최대 7개" in app)
    # ── README ──
    check("README v4.11.5 섹션 + 필수 스크린샷 4장 링크",
          "## v4.11.5 " in rd and "v4115-live-hawaii3d.png" in rd and "v4115-live-street3d.png" in rd
          and "v4115-live-hawaii-surf.png" in rd and "v4115-live-street-coin.png" in rd)


# ══════════════════════════ HTTP ══════════════════════════
async def http_check(root_url):
    try:
        st, body = fetch(root_url)
        html = body.decode("utf-8", "ignore")
        check(f"HTTP {root_url} 200", st == 200)
        check("라이브 index.html — ?v=4.11.5 로드", "?v=4.11.5" in html)
    except Exception as e:
        check(f"HTTP {root_url}", False, str(e)[:100])


# ══════════════════════════ 브라우저 ══════════════════════════
def img_of(durl):
    return Image.open(io.BytesIO(base64.b64decode(durl.split(",")[1]))).convert("RGB")


def img_blank(im):
    try:
        px = im.resize((24, 18)).convert("L").getdata()
        return (sum(px) / len(px)) < 4
    except Exception:
        return True


def diff_im(ia, ib):
    pa, pb = ia.load(), ib.load()
    w, h = ia.size
    n = 0
    for y in range(h):
        for x in range(w):
            r1, g1, b1 = pa[x, y]
            r2, g2, b2 = pb[x, y]
            if abs(r1 - r2) + abs(g1 - g2) + abs(b1 - b2) > 30:
                n += 1
    return round(n / (w * h) * 100, 2)


async def snap(pg, api):
    u = await pg.evaluate("(api) => { try { const a = window[api]; return a && a.snapData ? a.snapData(240, 180) : null; } catch (e) { return null; } }", api)
    return (img_of(u), u) if u else (None, None)


async def ctx_lost(pg):
    try:
        return await pg.evaluate("""() => { const c = document.querySelector('.w480-sp-pane.on canvas'); if (!c) return false; const g = c.getContext('webgl2') || c.getContext('webgl'); return !!(g && g.isContextLost()); }""")
    except Exception:
        return False


async def overflow_check(pg):
    return await pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")


async def open_space(b, base, sp, dsf=1):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=dsf, has_touch=True,
                              is_mobile=True, user_agent=UA, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 and ("chartlive" in r.url or "marketlive" in r.url or "127.0.0.1" in r.url) else None)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=30000)
    await pg.click('#tabbar button[data-nav="extra"]', timeout=8000)
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=25000)
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('clear')")
    await pg.evaluate("(sp) => window.__ML_SPACES.switchTo(sp)", sp)
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { const e = document.querySelector('.w480-sp-world'); if (e) e.scrollIntoView({block:'start'}); }")
    await pg.wait_for_timeout(200)
    api = {"hawaii": "__ML_HAWAII3D", "street": "__ML_STREET3D"}[sp]
    try:
        await pg.wait_for_function("""(api) => { const a = window[api]; try { const s = a && a.getState ? a.getState() : null; return !!(s && s.mode === 'webgl'); } catch (e) { return false; } }""", arg=api, timeout=30000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    return ctx, pg, errs, bad


async def common_checks(pg, tag):
    """7대 공간 전환 + 탭 잘림 0 + 가로 넘침 0"""
    st = await pg.evaluate("() => window.__ML_SPACES.getState()")
    check(f"[{tag}] 7대 공간 순서 = church·temple·trading·mars·hangang·hawaii·street", st["spaces"] == ["church", "temple", "trading", "mars", "hangang", "hawaii", "street"], st["spaces"])
    check(f"[{tag}] 미니게임 카드 7종(예배당·법당·트레이딩룸·화성·한강·하와이·길바닥)",
          [m["space"] for m in st["minigames"]] == ["church", "temple", "trading", "mars", "hangang", "hawaii", "street"],
          [m["space"] for m in st["minigames"]])
    check(f"[{tag}] 탭 7개 — 라벨 잘림 0 (scrollWidth<=clientWidth, '…' 없음)",
          all(t["txt"] in ("⛪ 예배당", "☸️ 법당", "🖥️ 트레이딩룸", "🚀 화성", "🌉 한강", "🌴 하와이", "📦 길바닥") and "…" not in t["txt"] for t in st["tabs"]),
          [t["txt"] for t in st["tabs"]])
    fit = await pg.evaluate("""() => { const t = document.querySelector('.w480-sp-tabs'); const tr = t.getBoundingClientRect(); return [...t.querySelectorAll('button')].map(b => { const r = b.getBoundingClientRect(); return { txt: b.textContent.trim(), cut: b.scrollWidth > b.clientWidth + 1, inside: r.right <= tr.right + 1 && r.left >= tr.left - 1 }; }); }""")
    check(f"[{tag}] 탭 7개 모두 화면 안에 온전히 (잘림 0)", all((not x["cut"]) and x["inside"] for x in fit), [x["txt"] for x in fit if x["cut"] or not x["inside"]])
    rows = await pg.evaluate("""() => { const t = document.querySelector('.w480-sp-tabs'); return [...t.querySelectorAll('button')].map(b => Math.round(b.getBoundingClientRect().top)); }""")
    check(f"[{tag}] 탭 두 줄(4+3) 정리", len(set(rows)) == 2 and rows.count(sorted(set(rows))[0]) == 4, rows)
    # 7대 공간 전환
    switched, ok = [], True
    for sp in ["church", "temple", "trading", "mars", "hangang", "hawaii", "street"]:
        await pg.evaluate("(s) => window.__ML_SPACES.switchTo(s)", sp)
        await pg.wait_for_timeout(260)
        cur = await pg.evaluate("() => ({ sp: window.__ML_SPACES.space, panes: [...document.querySelectorAll('.w480-sp-pane.on')].map(p => p.getAttribute('data-pane')), tabs: [...document.querySelectorAll('.w480-sp-tabs button.on')].map(b => b.getAttribute('data-space')) })")
        switched.append(cur["sp"])
        if cur["sp"] != sp or cur["panes"] != [sp] or cur["tabs"] != [sp]:
            ok = False
    check(f"[{tag}] 7대 공간 탭 전환 — pane·tab·space 일치", ok and switched == ["church", "temple", "trading", "mars", "hangang", "hawaii", "street"], switched)
    return True


async def hawaii_run(b, base, tag, shots=None):
    sp, api = "hawaii", "__ML_HAWAII3D"
    ctx, pg, errs, bad = await open_space(b, base, sp, dsf=2)
    try:
        st = await pg.evaluate("() => window.__ML_SPACES.getState().hawaii")
        check(f"[{tag}] 🌴 하와이 — Three.js WebGL 뷰 준비", st and st.get("mode") == "webgl", st and st.get("mode"))
        check(f"[{tag}] 🌴 하와이 NPC 4명 (익절왕·하와이이민·28478·야자수뷰)",
              [n["nick"] for n in st["npcs"]] == ["익절왕", "하와이이민", "28478", "야자수뷰"], [n["nick"] for n in st["npcs"]])
        check(f"[{tag}] 🌴 하와이 NPC 별 오라·이름표·내 별 오라",
              len(st.get("npcAuras") or []) == 4 and st.get("aura") is not None and isinstance((st.get("aura") or {}).get("count"), int), st.get("aura"))
        hd = await pg.evaluate("() => { const t = document.querySelector('.w480-pr-churchttl'); const u = document.querySelector('.w480-pr-churchsub'); return (t ? t.textContent : '') + ' | ' + (u ? u.textContent : ''); }")
        check(f"[{tag}] 🌴 하와이 제목·부제 표시", "하와이 익절 해변" in hd and "익절" in hd, hd)
        # 탭·공통
        await common_checks(pg, tag)
        await pg.evaluate("() => window.__ML_SPACES.switchTo('hawaii')")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => { const e = document.querySelector('.w480-sp-world'); if (e) e.scrollIntoView({block:'start'}); }")
        await pg.wait_for_timeout(500)
        # ── 6액션 실클릭 픽셀 변화 ──
        MIN_DIFF = {"cocktail": 8, "bed": 10, "hula": 8, "surfboard": 9, "photo": 10, "camp": 10}
        for k in ["cocktail", "bed", "hula", "surfboard", "photo", "camp"]:
            await pg.evaluate("(k) => document.querySelector('.w480-sp-pane.on [data-hw=\"' + k + '\"]').scrollIntoView({block:'center'})", k)
            await pg.wait_for_timeout(220)
            pre, _ = await snap(pg, api)
            await pg.evaluate("(k) => document.querySelector('.w480-sp-pane.on [data-hw=\"' + k + '\"]').click()", k)
            best = 0.0
            for w in (300, 420):
                await pg.wait_for_timeout(w)
                post, _ = await snap(pg, api)
                if pre is not None and post is not None and not await ctx_lost(pg):
                    d = diff_im(pre, post)
                    if d > best:
                        best = d
            s2 = await pg.evaluate("() => window.__ML_SPACES.getState().hawaii")
            extra = ""
            if k == "cocktail":
                okst = s2["act"] == "drink"
                extra = f"act={s2['act']}"
            elif k == "bed":
                okst = s2["bed"] is True
                extra = f"bed={s2['bed']} · player={s2['player']}"
            elif k == "hula":
                okst = s2["act"] == "hula"
                extra = f"act={s2['act']}"
            elif k == "surfboard":
                okst = s2["act"] == "cheer" and s2["surfAge"] >= 0
                extra = f"surfAge={s2['surfAge']}"
            elif k == "photo":
                okst = s2["act"] == "photo" and s2["photoAge"] >= 0
                extra = f"photoAge={s2['photoAge']}"
            else:
                okst = s2["act"] == "cheer" and s2["campAge"] >= 0 and s2["player"]["x"] > 3.5
                extra = f"campAge={s2['campAge']} · x={s2['player']['x']}"
            check(f"[{tag}] 🌴 하와이 {k:9s} 클릭 → 3D 픽셀 변화 {best:5.2f}% (≥{MIN_DIFF[k]}%) · {extra}", best >= MIN_DIFF[k] and okst, best)
            if k == "bed":
                await pg.evaluate("() => document.querySelector('.w480-sp-pane.on [data-hw=\"bed\"]').click()")
            await pg.wait_for_timeout(350 if k in ("photo", "surfboard", "camp") else 3200 if k in ("cocktail", "hula") else 300)
        # ── 스크린샷 (하와이 해변 + NPC + 행동 버튼) ──
        await pg.evaluate("() => { window.__ML_HAWAII3D.say(''); const e = document.querySelector('.w480-sp-world'); if (e) e.scrollIntoView({block:'start'}); }")
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(OUT, f"v4115-{tag}-hawaii3d.png"))
        check(f"[{tag}] 📸 스크린샷 저장 — v4115-{tag}-hawaii3d.png", os.path.exists(os.path.join(OUT, f"v4115-{tag}-hawaii3d.png")))
        # ── 4번째 리액션 `익절!` → NPC 떼창 aloha ──
        rk = await pg.evaluate("() => window.__ML_SPACES.getState().reaction")
        check(f"[{tag}] 🌴 하와이 4번째 리액션 = sayAloha '익절!'", rk["key"] == "sayAloha" and "익절" in rk["label"] and rk["kind"] == "aloha", rk)
        await pg.evaluate("() => { const b = document.querySelector('.w480-sp-pane.on .w480-sayquick [data-sayq=\"sayAloha\"]'); b.scrollIntoView({block:'center'}); b.click(); }")
        await pg.wait_for_timeout(450)
        rs = await pg.evaluate("() => { const s = window.__ML_SPACES.getState().hawaii; return { chorus: s.chorus, bubbles: s.bubblesOn, npcCh: s.npcs.map(n => n.chorus) }; }")
        check(f"[{tag}] 🌴 하와이 '익절!' → NPC 떼창(aloha) 활성", rs["chorus"]["active"] and rs["chorus"]["kind"] == "aloha" and rs["bubbles"] > 0, rs["chorus"])
        # ── 🏄 서핑 파도 타기 미니게임 ──
        await pg.evaluate("() => { const b = document.querySelector('.w480-sp-pane.on [data-hw=\"surfgame\"]'); b.scrollIntoView({block:'center'}); b.click(); }")
        await pg.wait_for_timeout(450)
        await pg.evaluate("() => { const e = document.querySelector('.w480-sp-world'); if (e) e.scrollIntoView({block:'start'}); }")
        await pg.wait_for_timeout(350)
        gs = await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-surf'); const s = window.__ML_HAWAII3D.surfState(); return { shown: !!(e && !e.hidden), ttl: (document.querySelector('.w480-surf-ttl') || {}).textContent, tap: (document.querySelector('.w480-surf-tap') || {}).textContent, quit: (document.querySelector('.w480-surf-quit') || {}).textContent, running: s.running, combo: s.combo, zone: s.zone, ptr: s.ptr }; }")
        check(f"[{tag}] 🎮 🏄 서핑 파도 타기 — 버튼 → 게임 오버레이 열림(콤보 0·게이지·그만하기)", gs["shown"] and gs["running"] and gs["combo"] == 0 and "그만하기" in (gs["quit"] or "") and "파도 타기" in (gs["tap"] or ""), gs)
        await pg.screenshot(path=os.path.join(OUT, f"v4115-{tag}-hawaii-surf.png"))
        check(f"[{tag}] 📸 스크린샷 저장 — v4115-{tag}-hawaii-surf.png", os.path.exists(os.path.join(OUT, f"v4115-{tag}-hawaii-surf.png")))
        pre_stars = (await pg.evaluate("() => window.__ML_SPACES.getState().stars"))
        await pg.evaluate("() => document.querySelector('.w480-surf-quit').click()")
        await pg.wait_for_timeout(350)
        qs = await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-surf'); return { hidden: !!e.hidden, s: window.__ML_HAWAII3D.surfState(), stars: window.__ML_SPACES.getState().stars }; }")
        check(f"[{tag}] 🚪 서핑 그만하기 — 즉시 닫힘 · 별 오지급 없음", qs["hidden"] and not qs["s"]["running"] and qs["stars"] == pre_stars and not qs["s"]["cleared"], qs)
        await pg.evaluate("() => document.querySelector('.w480-sp-pane.on [data-hw=\"surfgame\"]').click()")
        await pg.wait_for_timeout(350)
        combos = []
        for i in range(5):
            await pg.evaluate("() => { const s = window.__ML_HAWAII3D.surfState(); return window.__ML_HAWAII3D.surfTapAt(s.zone); }")
            await pg.wait_for_timeout(220)
            combos.append((await pg.evaluate("() => window.__ML_HAWAII3D.surfState()"))["combo"])
        await pg.wait_for_timeout(500)
        fs2 = await pg.evaluate("() => { const s = window.__ML_HAWAII3D.surfState(); const e = document.querySelector('.w480-sp-pane.on .w480-surf'); const r = e.querySelector('.w480-surf-res'); const b = r.querySelector('b'); const rc = r.getBoundingClientRect(); const top = window.__ML_SPACES.getState(); const tg = document.querySelector('.w480-sp-pane.on .w480-pr-tag-me .w480-pr-stars'); return { s: s, isRes: e.classList.contains('is-result'), resShown: !r.hidden, resH: Math.round(rc.height), resTxt: b.textContent, stars: top.stars, starStr: top.starStr, clears: top.clears, tagStars: tg ? tg.textContent : '', aura: top.hawaii.aura, waveAge: top.hawaii.waveAge }; }")
        check(f"[{tag}] 🏄 서핑 5콤보 클리어 → hwSurfClear · 점수 100 · cleared", combos == [1, 2, 3, 4, 5] and fs2["s"]["done"] and fs2["s"]["cleared"] and fs2["s"]["result"] == "hwSurfClear" and fs2["s"]["score"] == 100, (combos, fs2["s"]))
        check(f"[{tag}] ⭐ 클리어 → 황금 별 반영 (stars 1 · starStr ★ · clear.surf · 이름표 ★ · 오라 count 1)", fs2["stars"] == 1 and fs2["starStr"] == "★" and "surf" in fs2["clears"] and fs2["tagStars"] == "★" and (fs2["aura"] or {}).get("count") == 1, fs2["starStr"])
        check(f"[{tag}] 🏅 하단 컴팩트 결과 배지 표시 (is-result · 44px · '파도 정복' · 다시·닫기)", fs2["isRes"] and fs2["resShown"] and abs(fs2["resH"] - 44) <= 2 and "파도" in fs2["resTxt"], (fs2["resH"], fs2["resTxt"]))
        check(f"[{tag}] 🏄 클리어 3D 연출 — 큰 파도(waveAge) · 서퍼 환호", fs2["waveAge"] >= 0, fs2["waveAge"])
        # ── 축제 = 하와이의 밤 / 비 / 맑음 ──
        await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('festival')")
        await pg.wait_for_timeout(1700)
        wf = await pg.evaluate("() => { const s = window.__ML_SPACES.getState(); return { wx: s.weather.eff, night: s.hawaii.night, weather: s.hawaii.weather }; }")
        check(f"[{tag}] 🌙 축제 날씨 → 하와이의 밤 (night=true)", wf["wx"] == "festival" and wf["night"] is True, wf)
        await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('clear')")
        await pg.wait_for_timeout(1600)
        wf2 = await pg.evaluate("() => { const s = window.__ML_SPACES.getState(); return { wx: s.weather.eff, night: s.hawaii.night }; }")
        check(f"[{tag}] ☀️ 맑음 복귀 → 석양 해변 (night=false)", wf2["wx"] == "clear" and wf2["night"] is False, wf2)
        ov = await overflow_check(pg)
        await pg.click('#tabbar button[data-nav="home"]', timeout=8000)
        await pg.wait_for_timeout(500)
        ov2 = await overflow_check(pg)
        check(f"[{tag}] 가로 넘침 0 (홈 · 개미놀이터)", ov == 0 and ov2 == 0, (ov, ov2))
        check(f"[{tag}] 하와이 JS 예외 0 · 사이트 리소스 오류 0", len(errs) == 0 and len(bad) == 0, (errs[:3], bad[:3]))
    finally:
        await ctx.close()


async def street_run(b, base, tag):
    sp, api = "street", "__ML_STREET3D"
    ctx, pg, errs, bad = await open_space(b, base, sp, dsf=2)
    try:
        st = await pg.evaluate("() => window.__ML_SPACES.getState().street")
        check(f"[{tag}] 📦 길바닥 — Three.js WebGL 뷰 준비", st and st.get("mode") == "webgl", st and st.get("mode"))
        check(f"[{tag}] 📦 길바닥 NPC 4명 (깡통1호·ㅁㄴㅇㄹ·영끌사망·박스대장)",
              [n["nick"] for n in st["npcs"]] == ["깡통1호", "ㅁㄴㅇㄹ", "영끌사망", "박스대장"], [n["nick"] for n in st["npcs"]])
        check(f"[{tag}] 📦 길바닥 길냥이·별 오라·이름표", st.get("cat") is not None and len(st.get("npcAuras") or []) == 4 and st.get("aura") is not None, st.get("cat"))
        # ── 6액션 실클릭 픽셀 변화 ──
        MIN_DIFF = {"box": 4.5, "paper": 4.5, "noodle": 4.0, "drum": 10, "cat": 4.5, "can": 4.0}
        for k in ["box", "paper", "noodle", "drum", "cat", "can"]:
            await pg.evaluate("(k) => document.querySelector('.w480-sp-pane.on [data-st=\"' + k + '\"]').scrollIntoView({block:'center'})", k)
            await pg.wait_for_timeout(220)
            pre, _ = await snap(pg, api)
            await pg.evaluate("(k) => document.querySelector('.w480-sp-pane.on [data-st=\"' + k + '\"]').click()", k)
            best = 0.0
            for w in (300, 420):
                await pg.wait_for_timeout(w)
                post, _ = await snap(pg, api)
                if pre is not None and post is not None and not await ctx_lost(pg):
                    d = diff_im(pre, post)
                    if d > best:
                        best = d
            s2 = await pg.evaluate("() => window.__ML_SPACES.getState().street")
            extra = ""
            if k == "box":
                okst = s2["box"] is True and abs(s2["player"]["x"] - (-3.3)) < 0.25
                extra = f"box={s2['box']} x={s2['player']['x']}"
            elif k == "paper":
                okst = s2["act"] == "paper" and s2["paperAge"] >= 0
                extra = f"act={s2['act']} paperAge={s2['paperAge']}"
            elif k == "noodle":
                okst = s2["act"] == "eat"
                extra = f"act={s2['act']}"
            elif k == "drum":
                okst = s2["act"] == "warm" and s2["drumAge"] >= 0 and abs(s2["player"]["x"] - 1.55) < 0.25
                extra = f"drumAge={s2['drumAge']} x={s2['player']['x']}"
            elif k == "cat":
                okst = s2["act"] == "pet" and s2["petAge"] >= 0
                extra = f"petAge={s2['petAge']} cat={s2['cat']}"
            else:
                okst = s2["act"] == "can"
                extra = f"act={s2['act']}"
            check(f"[{tag}] 📦 길바닥 {k:7s} 클릭 → 3D 픽셀 변화 {best:5.2f}% (≥{MIN_DIFF[k]}%) · {extra}", best >= MIN_DIFF[k] and okst, best)
            if k == "box":
                await pg.evaluate("() => document.querySelector('.w480-sp-pane.on [data-st=\"box\"]').click()")
            await pg.wait_for_timeout(350 if k in ("drum", "can") else 3100 if k == "paper" else 400)
        # ── 스크린샷 (길바닥 박스촌 + 가로등 + 길냥이 + 드럼통 불) ──
        await pg.evaluate("() => { const e = document.querySelector('.w480-sp-world'); if (e) e.scrollIntoView({block:'start'}); }")
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=os.path.join(OUT, f"v4115-{tag}-street3d.png"))
        check(f"[{tag}] 📸 스크린샷 저장 — v4115-{tag}-street3d.png", os.path.exists(os.path.join(OUT, f"v4115-{tag}-street3d.png")))
        # ── 4번째 리액션 `복구각!` → 떼창 bokgu ──
        rk = await pg.evaluate("() => window.__ML_SPACES.getState().reaction")
        check(f"[{tag}] 📦 길바닥 4번째 리액션 = sayBokgu '복구각!'", rk["key"] == "sayBokgu" and "복구각" in rk["label"] and rk["kind"] == "bokgu", rk)
        await pg.evaluate("() => { const b = document.querySelector('.w480-sp-pane.on .w480-sayquick [data-sayq=\"sayBokgu\"]'); b.scrollIntoView({block:'center'}); b.click(); }")
        await pg.wait_for_timeout(450)
        rs = await pg.evaluate("() => { const s = window.__ML_SPACES.getState().street; return { chorus: s.chorus, bubbles: s.bubblesOn }; }")
        check(f"[{tag}] 📦 길바닥 '복구각!' → NPC 떼창(bokgu) 활성", rs["chorus"]["active"] and rs["chorus"]["kind"] == "bokgu" and rs["bubbles"] > 0, rs["chorus"])
        # ── 🪙 동전 줍기 미니게임 ──
        await pg.evaluate("() => { const b = document.querySelector('.w480-sp-pane.on [data-st=\"coingame\"]'); b.scrollIntoView({block:'center'}); b.click(); }")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => { const e = document.querySelector('.w480-sp-world'); if (e) e.scrollIntoView({block:'start'}); }")
        await pg.wait_for_timeout(250)
        gs = await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-coin'); const s = window.__ML_STREET3D.coinState(); return { shown: !!(e && !e.hidden), tap: (document.querySelector('.w480-coin-tap') || {}).textContent, quit: (document.querySelector('.w480-coin-quit') || {}).textContent, running: s.running, combo: s.combo, x: s.x }; }")
        check(f"[{tag}] 🎮 🪙 동전 줍기 — 버튼 → 게임 오버레이 열림(콤보 0·레인·그만하기)", gs["shown"] and gs["running"] and gs["combo"] == 0 and "그만하기" in (gs["quit"] or "") and "줍기" in (gs["tap"] or ""), gs)
        await pg.screenshot(path=os.path.join(OUT, f"v4115-{tag}-street-coin.png"))
        check(f"[{tag}] 📸 스크린샷 저장 — v4115-{tag}-street-coin.png", os.path.exists(os.path.join(OUT, f"v4115-{tag}-street-coin.png")))
        pre_stars = await pg.evaluate("() => window.__ML_SPACES.getState().stars")
        await pg.evaluate("() => document.querySelector('.w480-coin-quit').click()")
        await pg.wait_for_timeout(300)
        qs = await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-coin'); return { hidden: !!e.hidden, s: window.__ML_STREET3D.coinState(), stars: window.__ML_SPACES.getState().stars }; }")
        check(f"[{tag}] 🚪 동전 그만하기 — 즉시 닫힘 · 별 오지급 없음", qs["hidden"] and not qs["s"]["running"] and qs["stars"] == pre_stars and not qs["s"]["cleared"], qs)
        await pg.evaluate("() => document.querySelector('.w480-sp-pane.on [data-st=\"coingame\"]').click()")
        await pg.wait_for_timeout(250)
        combos = []
        for i in range(5):
            await pg.evaluate("() => window.__ML_STREET3D.coinSetX(0.5)")
            await pg.wait_for_timeout(120)
            await pg.evaluate("() => window.__ML_STREET3D.coinTap()")
            await pg.wait_for_timeout(420)
            combos.append((await pg.evaluate("() => window.__ML_STREET3D.coinState()"))["combo"])
        await pg.wait_for_timeout(450)
        fs2 = await pg.evaluate("() => { const s = window.__ML_STREET3D.coinState(); const e = document.querySelector('.w480-sp-pane.on .w480-coin'); const r = e.querySelector('.w480-coin-res'); const b = r.querySelector('b'); const rc = r.getBoundingClientRect(); const top = window.__ML_SPACES.getState(); const tg = document.querySelector('.w480-sp-pane.on .w480-pr-tag-me .w480-pr-stars'); return { s: s, isRes: e.classList.contains('is-result'), resShown: !r.hidden, resH: Math.round(rc.height), resTxt: b.textContent, stars: top.stars, starStr: top.starStr, clears: top.clears, tagStars: tg ? tg.textContent : '', aura: top.street.aura, coinAge: top.street.coinAge }; }")
        check(f"[{tag}] 🪙 동전 5콤보 클리어 → stCoinClear · 점수 100 · cleared", combos == [1, 2, 3, 4, 5] and fs2["s"]["done"] and fs2["s"]["cleared"] and fs2["s"]["result"] == "stCoinClear" and fs2["s"]["score"] == 100, (combos, fs2["s"]))
        check(f"[{tag}] ⭐ 클리어 → 황금 별 반영 (clear.coin · 이름표 ★ · 오라 count 1)", "coin" in fs2["clears"] and fs2["starStr"] == "★" and fs2["tagStars"] == "★" and (fs2["aura"] or {}).get("count") == 1, (fs2["starStr"], fs2["clears"]))
        check(f"[{tag}] 🏅 하단 컴팩트 결과 배지 표시 (is-result · 44px · '동전 줍기' · 다시·닫기)", fs2["isRes"] and fs2["resShown"] and abs(fs2["resH"] - 44) <= 2 and "동전" in fs2["resTxt"], (fs2["resH"], fs2["resTxt"]))
        check(f"[{tag}] 🪙 클리어 3D 연출 — 동전 샤워(coinAge)", fs2["coinAge"] >= 0, fs2["coinAge"])
        # ── 🌧️ 하락장 폭우: 굵은 빗줄기 + (비 오기 전보다 픽셀 변화) ──
        await pg.wait_for_timeout(2600)
        pre_r, _ = await snap(pg, api)
        await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('rain')")
        await pg.wait_for_timeout(1900)
        rs2 = await pg.evaluate("() => { const s = window.__ML_SPACES.getState(); return { wx: s.weather.eff, heavy: s.street.rainHeavy, weather: s.street.weather }; }")
        post_r, _ = await snap(pg, api)
        dr = diff_im(pre_r, post_r) if pre_r is not None and post_r is not None else 0
        check(f"[{tag}] 🌧️ 비(하락장) → 길바닥 폭우(rainHeavy=true) · 화면 변화 {dr:5.2f}% (≥2%)", rs2["wx"] == "rain" and rs2["heavy"] is True and dr >= 2, rs2)
        heavy = await pg.evaluate("""() => { const w = window.__ML_SPACES.getState(); return !!w; }""")
        await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('clear')")
        await pg.wait_for_timeout(1700)
        rs3 = await pg.evaluate("() => { const s = window.__ML_SPACES.getState(); return { wx: s.weather.eff, heavy: s.street.rainHeavy }; }")
        check(f"[{tag}] ☀️ 맑음 복귀 → 폭우 꺼짐(rainHeavy=false)", rs3["wx"] == "clear" and rs3["heavy"] is False, rs3)
        ov = await overflow_check(pg)
        await pg.click('#tabbar button[data-nav="home"]', timeout=8000)
        await pg.wait_for_timeout(500)
        ov2 = await overflow_check(pg)
        check(f"[{tag}] 가로 넘침 0 (홈 · 개미놀이터)", ov == 0 and ov2 == 0, (ov, ov2))
        check(f"[{tag}] 길바닥 JS 예외 0 · 사이트 리소스 오류 0", len(errs) == 0 and len(bad) == 0, (errs[:3], bad[:3]))
    finally:
        await ctx.close()


async def star7_check(b, base, tag):
    """⭐ 별 7종 확장 — 기존 5종 + 신규 2종 모두 클리어 시 별 7개·전설 오라 유지"""
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, user_agent=UA, locale="ko-KR")
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    try:
        await pg.goto(base, wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=30000)
        await pg.click('#tabbar button[data-nav="extra"]', timeout=8000)
        await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=25000)
        await pg.evaluate("""() => { localStorage.setItem('ml.v480.clear', JSON.stringify({ verse: 1, rhythm: 2, guess: 3, ramen: 4, rocket: 5 })); }""")
        await pg.reload(wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=30000)
        await pg.click('#tabbar button[data-nav="extra"]', timeout=8000)
        await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=25000)
        await pg.wait_for_timeout(500)
        s5 = await pg.evaluate("() => { const s = window.__ML_SPACES.getState(); return { stars: s.stars, starStr: s.starStr, aura: document.querySelector('.w480-sp-pane.on .w480-pr-tag-me .w480-pr-stars') ? 1 : 0 }; }")
        check(f"[{tag}] ⭐ 기존 5종 클리어 = ★★★★★ (5/7)", s5["stars"] == 5 and s5["starStr"] == "★★★★★", s5)
        # 신규 2종 추가 클리어 → 7개
        await pg.evaluate("""() => { localStorage.setItem('ml.v480.clear', JSON.stringify({ verse: 1, rhythm: 2, guess: 3, ramen: 4, rocket: 5, surf: 6, coin: 7 })); }""")
        await pg.reload(wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=30000)
        await pg.click('#tabbar button[data-nav="extra"]', timeout=8000)
        await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=25000)
        await pg.wait_for_timeout(600)
        s7 = await pg.evaluate("() => { const s = window.__ML_SPACES.getState(); return { stars: s.stars, starStr: s.starStr, tag: (document.querySelector('.w480-sp-pane.on .w480-pr-tag-me .w480-pr-stars') || {}).textContent || '' }; }")
        check(f"[{tag}] ⭐ 신규 2종까지 = ★★★★★★★ (7/7) · 이름표 별 7개", s7["stars"] == 7 and s7["starStr"] == "★★★★★★★" and s7["tag"] == "★★★★★★★", s7)
        await pg.evaluate("() => window.__ML_SPACES.switchTo('hawaii')")
        await pg.wait_for_timeout(1200)
        try:
            await pg.wait_for_function("() => { const a=window.__ML_HAWAII3D; const s=a&&a.getState(); return !!(s&&s.mode==='webgl'); }", timeout=20000)
        except Exception:
            pass
        await pg.wait_for_timeout(700)
        au = await pg.evaluate("() => { const s = window.__ML_SPACES.getState().hawaii; return s ? s.aura : null; }")
        check(f"[{tag}] ⭐ 7개 클리어 → 오라 count 7 · 레벨 3(전설 황금 오라 유지)", au and au.get("count") == 7 and au.get("level") == 3, au)
        check(f"[{tag}] 별 7개 검사 JS 예외 0", len(errs) == 0, errs[:2])
    finally:
        await ctx.close()


async def run_browser(base, tag, shard="all"):
    ARGS = ["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"]
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS)
        try:
            if shard in ("a", "all"):
                await hawaii_run(b, base, tag)
            if shard in ("b", "all"):
                await street_run(b, base, tag)
                await star7_check(b, base, tag)
        finally:
            await b.close()


def merge_reports(tag):
    pa = os.path.join(OUT, f"v4115-{tag}-report-a.json")
    pb = os.path.join(OUT, f"v4115-{tag}-report-b.json")
    ps = os.path.join(OUT, f"v4115-{tag}-report-static.json")
    if not (os.path.exists(pa) and os.path.exists(pb)):
        print("merge: shard report missing", pa, pb)
        return 1
    parts = [json.load(open(pa, encoding="utf-8")), json.load(open(pb, encoding="utf-8"))]
    shards = ["a", "b"]
    if os.path.exists(ps):
        parts.append(json.load(open(ps, encoding="utf-8")))
        shards.append("static")
    failed = []
    for x in parts:
        failed += list(x.get("failed", []))
    out = {"version": "v4.11.5", "tag": tag, "shards": shards,
           "pass": sum(x.get("pass", 0) for x in parts), "fail": sum(x.get("fail", 0) for x in parts),
           "failed": failed, "ts": int(time.time())}
    with open(os.path.join(OUT, f"v4115-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("\n==== MERGED PASS %d · FAIL %d ====" % (out["pass"], out["fail"]))
    for x in failed:
        print(" -", x)
    return 1 if out["fail"] else 0


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    ap.add_argument("--shard", default="all", choices=["all", "a", "b"])
    ap.add_argument("--merge", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    os.makedirs(OUT, exist_ok=True)
    if args.merge:
        raise SystemExit(merge_reports(tag))
    try:
        if not args.skip_static:
            static_checks()
        root_url = LIVE
        base = LIVE + "index.html"
        if args.local:
            httpd = serve(args.dir)
            root_url = f"http://127.0.0.1:{PORT}/"
            base = f"http://127.0.0.1:{PORT}/index.html"
        if not args.skip_browser:
            await http_check(root_url)
            await run_browser(base, tag, args.shard)
    finally:
        if httpd:
            httpd.shutdown()
    print("\n==== PASS %d · FAIL %d ====" % (len(PASS), len(FAIL)))
    for x in FAIL:
        print(" -", x)
    sfx = "-static" if args.skip_browser else ("" if args.shard == "all" else f"-{args.shard}")
    with open(os.path.join(OUT, f"v4115-{tag}-report{sfx}.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.11.5", "tag": tag, "shard": args.shard, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

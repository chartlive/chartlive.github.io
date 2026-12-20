#!/usr/bin/env python3
"""v4.11.3 검수 — ① 🎆 한강 불꽃놀이 수정(원인 규명: 날씨=축제일 때만 켜지던 불꽃 입자) + 정면 쇼 업그레이드
② 🎹 예배당 파이프오르간 3D 연주(소리만 나던 버튼) ③ 🔔 아멘 종 파동 3겹·🕯️ 촛불 빛무리
④ ⛵ 종이배 수면 잔물결·🥤 자판기 캔 포물선 ⑤ 5대 공간(예배당·법당·트레이딩룸·화성·한강) 모든 행동 버튼 실클릭·픽셀 diff 전수검수
+ 네이버 서치어드바이저 2번째 소유확인 메타태그

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4113.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4113.py           # 라이브 (https://marketlive.kr/)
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
PORT = 8977
NAVER2 = "021ea983846ee32fa5528f86e4fbe1ed4fd75675"
NAVER1 = "92637ec486feafbbcd0c1fe30344eaabaabf425a"

API = {'church': '__ML_PRAYER3D', 'temple': '__ML_TEMPLE3D', 'trading': '__ML_TRADING3D',
       'mars': '__ML_MARS3D', 'hangang': '__ML_HANGANG3D'}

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


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    idx = read("index.html")
    sw = read("sw.js")
    app = read("app.js")
    wid = read("v480_widgets.js")
    rd = read("README.md")
    man = json.loads(read("manifest.json"))
    man2 = json.loads(read("manifest.webmanifest"))

    # ── 버전 ──
    check("버전 index.html ?v=4.11.3 (4.11.2 쿼리 잔존 0)",
          "?v=4.11.3" in idx and "?v=4.11.2" not in idx)
    check("버전 sw.js ml-v4.11.3 + 캐시 주석 v4.11.3",
          "const VERSION = 'ml-v4.11.3';" in sw and "* v4.11.3:" in sw)
    check("버전 app.js v4.11.3 · v480_widgets.js 4.11.3",
          "const VERSION = 'v4.11.3';" in app and "const VERSION = '4.11.3';" in wid)
    check("공지 최신 4.11.3 타임라인", "const NOTICE_LATEST = '4.11.3';" in wid and "ver: 'v4.11.3'" in wid)
    check("manifest.json/webmanifest 아이콘 쿼리 4.11.3 · 동일 사본",
          man == man2 and all("?v=4.11.3" in i["src"] for i in man["icons"]))
    check("en/ja/zh 페이지 쿼리 4.11.3",
          all("?v=4.11.3" in read(p) and "?v=4.11.2" not in read(p) for p in ["en/index.html", "ja/index.html", "zh/index.html"]))
    check("README v4.11.3 섹션 + 스크린샷 링크",
          "## v4.11.3 " in rd and "v4113-live-hanriver-fireworks.png" in rd
          and "v4113-live-chapel-organ.jpg" in rd and "v4113-live-chapel-bell.jpg" in rd
          and "v4113-live-hangang-boat.jpg" in rd)

    # ── 네이버 서치어드바이저 소유확인 메타 2개 ──
    check("네이버 서치어드바이저 소유확인 메타 2개 (기존 유지 + 신규가 바로 아래)",
          ('<meta name="naver-site-verification" content="%s" />\n<meta name="naver-site-verification" content="%s" />' % (NAVER1, NAVER2)) in idx)

    # ── ① 🎆 불꽃놀이 ──
    k = wid.index("function spWeatherRig")
    wrig = wid[k:k + 26000]
    check("① 불꽃 입자 — 날씨와 무관하게 발사 (fw.visible = festK > 0.02 || fLive > 0)",
          "fw.visible = festK > 0.02 || fLive > 0" in wrig and "let fCursor = 0, fLive = 0;" in wrig)
    check("① 불꽃 연출 — 상승 꼬리(셸)·섬광·강물 반사·2색·깜빡임 페이드",
          all(s in wrig for s in ["function shellTo(", "function flashPush(", "function waterGlow(", "const flashes = []",
                                   "const wglows = []", "Math.pow(lk, 0.62)", "const col2 = PAL["]))
    check("① 한강 쇼 시퀀스 HG_FW_SHOW 12발 · 약 4초 발사",
          "const HG_FW_SHOW = [" in wid and "HG_FW_SHOW.length" not in wid and wid.count("col:") >= 12
          and "{ t: 3.78," in wid)
    check("① 한강 wRig — fwCount 2000 · fwSize 1.3 · mirrorY -1.75",
          "fwCount: 2000, fwSize: 1.3, mirrorY: -1.75" in wid)
    check("① 한강 firework() → wRig.show(HG_FW_SHOW) · fwInfo 노출",
          "wRig.show(HG_FW_SHOW);" in wid and "fwInfo() { try { return wRig.info(); } catch (_) { return null; } }," in wid)

    # ── ② 🎹 예배당 파이프오르간 ──
    check("② 예배당 파이프오르간 3D — 파이프 2뱅크·점등·금빛 음표 파티클",
          all(s in wid for s in ["const organPipes = [];", "organG.position.set(0, 0, -12.15)", "organLight",
                                 "W.organTop = organPipes.map", "op.mat.emissiveIntensity = 0.18 + 2.4 * oOn * wave",
                                 "W.organAcc", "W.particles.push({"]))

    # ── ③ 종·촛불 ──
    check("③ 아멘 종 — 빛무리 + 종소리 파동 링 3겹", all(s in wid for s in ["bellGlowMat", "bellWaves", "new THREE.RingGeometry(0.84, 1.0, 44)"]))
    check("③ 촛불 — 촛불대 빛무리(글로우)", "candleGlowMat.opacity = ck *" in wid)
    check("③ 종 파티클 추가 (종 위치)", "spawnParticles(18, 3.15, -8.4, true);" in wid)

    # ── ④ 종이배·자판기 ──
    check("④ 종이배 — 보이는 수면 밴드 경로 + 잔물결 링 2겹",
          "const boatRings = [];" in wid and "boatG.position.set(2.8 - boatAge * 0.72" in wid and "-11.5 - boatAge * 0.9" in wid)
    check("④ 자판기 캔 — 포물선으로 날아오는 캔 + 자판기 글로우 펄스",
          "const canG = new THREE.Group(); canG.visible = false;" in wid and "const ck = cAge / 1.15;" in wid and "vendPop" in wid)

    # ── ⑤ 검수 브리지 ──
    check("⑤ 5대 공간 snapData 검수 브리지 (spSnapData · 전 세계 api 노출)",
          "function spSnapData(view, w, h)" in wid and wid.count("snapData(w, h) { return spSnapData(view, w, h); }") == 5)


# ══════════════════════════ HTTP 검사 ══════════════════════════
async def http_check(root_url):
    try:
        st, body = fetch(root_url)
        html = body.decode("utf-8", "ignore")
        check("HTTP %s 200" % root_url, st == 200)
        check("라이브 index.html — 네이버 확인 메타 2개", NAVER1 in html and NAVER2 in html)
        check("라이브 index.html — ??v=4.11.3 로드", "?v=4.11.3" in html)
    except Exception as e:
        check("HTTP %s" % root_url, False, str(e)[:100])


# ══════════════════════════ 브라우저 검사 ══════════════════════════
def img_of(durl):
    return Image.open(io.BytesIO(base64.b64decode(durl.split(',')[1]))).convert("RGB")


def img_blank(im):
    """캔버스가 비었는지(컨텍스트 손실 → 검은 화면) — 평균 밝기로 판정."""
    try:
        px = im.resize((24, 18)).convert("L").getdata()
        return (sum(px) / len(px)) < 6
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


SNAP_JS = "(api) => { try { const a = window[api]; return a && a.snapData ? a.snapData(240, 180) : null; } catch (e) { return null; } }"


async def snap(pg, api):
    u = await pg.evaluate(SNAP_JS, api)
    return (img_of(u), u) if u else (None, None)


async def ctx_lost(pg):
    try:
        return await pg.evaluate("""() => { const c = document.querySelector('.w480-sp-pane.on canvas'); if (!c) return false; const g = c.getContext('webgl2') || c.getContext('webgl'); return !!(g && g.isContextLost()); }""")
    except Exception:
        return False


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
    # Three.js(WebGL) 뷰가 준비될 때까지 (CDN 로드가 늦으면 2D 폴백으로 열리므로 반드시 확인)
    try:
        await pg.wait_for_function("""(api) => { const a = window[api]; try { const s = a && a.getState ? a.getState() : null; return !!(s && s.mode === 'webgl'); } catch (e) { return false; } }""", arg=API[sp], timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(300)
    return ctx, pg, errs, bad


ACTION_SEL = {
    'church': '.w480-sp-pane.on [data-act]',
    'temple': '.w480-sp-pane.on [data-tp]',
    'mars': '.w480-sp-pane.on [data-mars]',
    'hangang': '.w480-sp-pane.on [data-hg]',
}
# 행동별 최소 픽셀 변화율(%) — 실측(정적 배경 + 수면/등불 흔들림 노이즈 포함)에서 여유 있게 낮춘 회귀 기준
MIN_DIFF = {
    'church': {'kneel': 9, 'candle': 5.5, 'organ': 12, 'bell': 5.0, 'sit': 10, 'praise': 8, 'sing': 8, 'holy': 18, 'verse': 8},
    'temple': {'bow': 7, 'moktak': 7, 'med': 7, 'lantern': 7, 'incense': 6.5, 'bowl': 7, 'float': 8, 'palms': 8, 'rhythm': 6},
    'mars': {'jump': 10, 'rover': 40, 'chute': 25, 'rest': 35, 'launch': 40},
    'hangang': {'ramen': 7, 'temp': 10, 'stare': 10, 'up': 7, 'drink': 7, 'rail': 10, 'vending': 7, 'boat': 8, 'fw': 14},
}


async def _one_action(pg, api, sel, i, k, sp):
    """행동 1개: 스냅(전) → 클릭 → 스냅 2회(330/470ms) → 최대 픽셀 변화율. 컨텍스트 손실이면 None."""
    await pg.evaluate("""([sel, i]) => { document.querySelectorAll(sel)[i].scrollIntoView({block:'center'}); }""", [sel, i])
    await pg.wait_for_timeout(230)
    pre, _ = await snap(pg, api)
    if pre is None or await ctx_lost(pg) or img_blank(pre):
        return None
    await pg.evaluate("""([sel, i]) => { document.querySelectorAll(sel)[i].click(); }""", [sel, i])
    best, best_u = 0.0, None
    if sp == 'church' and k == 'verse':
        # 말씀 함까지 걷기(3.6초 시뮬)는 SwiftShader 에서 오래 걸림 — 클릭으로 걷기 시작(vbox.walk) 확인 후 도착·열림을 즉시 처리
        await pg.wait_for_timeout(350)
        vwalk = await pg.evaluate("() => { const c = window.__ML_SPACES.getState().church; return { walk: !!(c.vbox && c.vbox.walk) }; }")
        await pg.evaluate("() => { try { window.__ML_PRAYER3D.verseNow(); } catch (e) {} }")
        await pg.wait_for_timeout(1700)
        post, u = await snap(pg, api)
        if post is not None:
            best = diff_im(pre, post); best_u = u
        state_ok = vwalk.get('walk', False)
    else:
        for w in (300, 380):
            await pg.wait_for_timeout(w)
            post, u = await snap(pg, api)
            if post is not None:
                d = diff_im(pre, post)
                if d > best:
                    best, best_u = d, u
        state_ok = True
    if await ctx_lost(pg) or pre is None or best <= 0.01:
        return None
    if sp == 'hangang' and k == 'fw':
        await pg.wait_for_timeout(500)
        post, u = await snap(pg, api)
        if post is not None:
            d = diff_im(pre, post)
            if d > best:
                best, best_u = d, u
    st = await pg.evaluate("() => window.__ML_SPACES.getState()")
    extra = ""
    if sp == 'church' and k == 'organ':
        extra = f" organAge={round(st['church'].get('organAge', 0), 2)}"
    if sp == 'church' and k == 'bell':
        extra = f" bellAge={round(st['church'].get('bellAge', -1), 2)}"
    if sp == 'hangang' and k == 'fw':
        extra = f" fwInfo={st['hangang'].get('fwInfo')}"
    if sp == 'hangang' and k == 'boat':
        extra = f" boatAge={round(st['hangang'].get('boatAge', -1), 1)}"
    # 원상 복구: 모달 닫기 + 같은 버튼 다시 눌러 토글 해제
    await pg.evaluate("""() => { document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); const x = document.querySelector('.w480-sp-pane.on .w480-modal-wrap .w480-modal-x'); if (x) x.click(); }""")
    await pg.wait_for_timeout(120)
    await pg.evaluate("""([sel, i]) => { const e = document.querySelectorAll(sel)[i]; if (e && e.offsetParent) e.click(); }""", [sel, i])
    await pg.wait_for_timeout(200)
    if sp == 'hangang' and k == 'fw':
        # 쇼가 끝날 때까지 기다려 잔상까지 걷힌 뒤 다음 행동
        await pg.wait_for_timeout(5200)
    if await ctx_lost(pg):
        return None
    return round(best, 2), best_u, extra + ('' if state_ok else ' WALK_START_FALSE')


async def space_action_sweep(b, base, tag, sp, shots=None):
    api = API[sp]
    sel = ACTION_SEL[sp]
    ctx, pg, errs, bad = await open_space(b, base, sp)
    results, errs_all, bad_all = {}, [], []
    try:
        btns = await pg.evaluate("""(sel) => [...document.querySelectorAll(sel)].map((b,i) => ({i, k: b.getAttribute('data-act')||b.getAttribute('data-tp')||b.getAttribute('data-mars')||b.getAttribute('data-hg')||''}))""", sel)
        idx = 0
        retries = 0
        fw_measured = False
        while idx < len(btns):
            bt = btns[idx]
            i, k = bt['i'], bt['k']
            if k == 'ramegame':
                await pg.evaluate("""([sel, i]) => { const e = document.querySelectorAll(sel)[i]; e.scrollIntoView({block:'center'}); e.click(); }""", [sel, i])
                await pg.wait_for_timeout(400)
                shown = await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-ramen'); return !!(e && !e.hidden); }")
                check(f"[{tag}] 한강 🍜 황금 라면 미니게임 — 버튼 → 게임 오버레이 열림", shown)
                await pg.evaluate("() => { const q = document.querySelector('.w480-sp-pane.on .w480-ramen-quit'); if (q) q.click(); }")
                await pg.wait_for_timeout(300)
                idx += 1
                continue
            res = await _one_action(pg, api, sel, i, k, sp)
            if res is None:
                # SwiftShader WebGL 컨텍스트 손실 → 페이지 새로 열어 같은 행동 재시도 (기록된 실패 아님)
                retries += 1
                if retries > 8:
                    check(f"[{tag}] {sp} {k} — 컨텍스트 손실 8회 초과로 중단", False)
                    break
                await ctx.close()
                ctx, pg, errs, bad = await open_space(b, base, sp)
                continue
            best, best_u, extra = res
            thr = MIN_DIFF.get(sp, {}).get(k, 6)
            results[k] = best
            check(f"[{tag}] {sp:8s} {k:8s} 실제 클릭 → 3D 픽셀 변화 {best:5.2f}% (≥{thr}%){extra}", best >= thr, best)
            if shots and f"{sp}:{k}" in shots and best_u:
                with open(os.path.join(OUT, shots[f"{sp}:{k}"]), "wb") as f:
                    f.write(base64.b64decode(best_u.split(',')[1]))
            idx += 1
        errs_all.extend(errs)
        bad_all.extend(bad)
        check(f"[{tag}] {sp} JS 예외 0 · 사이트 리소스 오류 0 (컨텍스트 재접속 {retries}회)", len(errs_all) == 0 and len(bad_all) == 0, (errs_all[:3], bad_all[:3]))
        return results
    finally:
        await ctx.close()


async def _trading_run(b, base, tag):
    """트레이딩룸 검수 1회 시도 — 컨텍스트 손실이면 None 반환(재시도)."""
    api = '__ML_TRADING3D'
    ctx, pg, errs, bad = await open_space(b, base, 'trading')
    out = []
    try:
        # 첫 프레임이 그려질 때까지 잠깐 기다린다 (라이브 느린 회선 대비)
        base_img = None
        for _ in range(10):
            base_img, _ = await snap(pg, api)
            if base_img is not None and not img_blank(base_img) and not await ctx_lost(pg):
                break
            await pg.wait_for_timeout(500)
        if base_img is None or img_blank(base_img) or await ctx_lost(pg):
            return None
        # 1) 구역 이동 5곳 — 버튼 클릭(걷기 시작·zone 변경) 확인 → 도착 즉시 처리(zoneNow) → 카메라 이동 대기
        for z in ['desk', 'bed', 'sofa', 'bar', 'window']:
            await pg.evaluate("(z) => document.querySelector('.w480-sp-pane.on .w480-tr3-zone[data-zone=\"' + z + '\"]').click()", z)
            await pg.wait_for_timeout(420)
            st = await pg.evaluate("() => { const g = window.__ML_TRADING3D.getState(); return { pose: g.pose, zone: g.zone, cam: g.camGoal }; }")
            clicked = (st['zone'] == z and st['cam'] == z)
            await pg.evaluate("(z) => window.__ML_TRADING3D.zoneNow(z)", z)
            await pg.wait_for_timeout(2100)
            st2 = await pg.evaluate("() => { const g = window.__ML_TRADING3D.getState(); return { pose: g.pose, zone: g.zone }; }")
            im, _ = await snap(pg, api)
            if im is None or await ctx_lost(pg) or img_blank(im):
                return None
            d = diff_im(base_img, im)
            if d <= 0.01:
                return None
            exp_pose = 'sit' if z == 'desk' else z
            out.append((f"[{tag}] trading  구역 {z:6s} 버튼 클릭 → zone={st['zone']} · 도착 포즈 '{st2['pose']}' · 픽셀·카메라 변화 {d:5.2f}% (≥25%)",
                        bool(clicked and d >= 25 and st2['pose'] == exp_pose), (round(d, 2), st2['pose'])))
        # 2) 데스크 자리에서 문맥 행동 4종
        await pg.evaluate("() => { window.__ML_TRADING3D.zoneNow('desk'); }")
        await pg.wait_for_timeout(2100)
        for a in ['buy', 'sell', 'ramen', 'coffee']:
            pre, _ = await snap(pg, api)
            await pg.evaluate("(a) => document.querySelector('.w480-sp-pane.on .w480-tr3-ctx [data-act=\"' + a + '\"]').click()", a)
            await pg.wait_for_timeout(520)
            post, _ = await snap(pg, api)
            if pre is None or post is None or await ctx_lost(pg) or img_blank(pre) or img_blank(post):
                return None
            d = diff_im(pre, post)
            if d <= 0.01:
                return None
            stt = await pg.evaluate("() => { const g = window.__ML_TRADING3D.getState(); return { pose: g.pose, act: g.act }; }")
            out.append((f"[{tag}] trading  데스크 {a:6s} → pose='{stt['pose']}' · 픽셀 변화 {d:5.2f}% (≥1.5%)", bool(d >= 1.5 and stt['pose'] == a), d))
            await pg.wait_for_timeout(250)
        # 3) TV 전원·모드 (소파)
        await pg.evaluate("() => { window.__ML_TRADING3D.zoneNow('sofa'); }")
        await pg.wait_for_timeout(2100)
        for a in ['tvpow', 'tvcoin', 'tvstock']:
            pre, _ = await snap(pg, api)
            await pg.evaluate("(a) => document.querySelector('.w480-sp-pane.on .w480-tr3-ctx [data-act=\"' + a + '\"]').click()", a)
            await pg.wait_for_timeout(650)
            post, _ = await snap(pg, api)
            if pre is None or post is None or await ctx_lost(pg) or img_blank(pre) or img_blank(post):
                return None
            d = diff_im(pre, post)
            if d <= 0.01:
                return None
            out.append((f"[{tag}] trading  소파 {a:7s} → TV 화면 변화 {d:5.2f}% (≥3%)", bool(d >= 3), d))
        # 4) 바 음료 (컵·증기)
        await pg.evaluate("() => { window.__ML_TRADING3D.zoneNow('bar'); }")
        await pg.wait_for_timeout(2100)
        for a in ['bramen', 'besp', 'bbeer']:
            pre, _ = await snap(pg, api)
            await pg.evaluate("(a) => document.querySelector('.w480-sp-pane.on .w480-tr3-ctx [data-act=\"' + a + '\"]').click()", a)
            await pg.wait_for_timeout(600)
            post, _ = await snap(pg, api)
            if pre is None or post is None or await ctx_lost(pg) or img_blank(pre) or img_blank(post):
                return None
            d = diff_im(pre, post)
            if d <= 0.01:
                return None
            out.append((f"[{tag}] trading  바 {a:6s} → 컵·증기 변화 {d:5.2f}% (≥1%)", bool(d >= 1.0), d))
        # 5) 미니게임(5초 급등/급락) · 모니터 설정 버튼 (DOM 오버레이)
        await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-tr3-guessbtn'); e.scrollIntoView({block:'center'}); e.click(); }")
        await pg.wait_for_timeout(500)
        gs = await pg.evaluate("() => !!document.querySelector('.w480-sp-pane.on .w480-guess:not([hidden])')")
        out.append((f"[{tag}] trading  📈 5초 급등/급락 버튼 → 게임 오버레이 열림", bool(gs), gs))
        await pg.evaluate("() => { const q = document.querySelector('.w480-sp-pane.on .w480-guess .w480-guess-x'); if (q) q.click(); }")
        await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-tr3-monbtn'); e.scrollIntoView({block:'center'}); e.click(); }")
        await pg.wait_for_timeout(500)
        mon = await pg.evaluate("""() => { const els = [...document.querySelectorAll('.w480-sp-pane.on .w480-modal-wrap, .w480-sp-pane.on [class*=mon]')]; return els.some(e => e.offsetParent && !e.hidden); }""")
        out.append((f"[{tag}] trading  🖥️ 모니터 설정 버튼 → 설정 오버레이 열림", bool(mon), mon))
        out.append((f"[{tag}] trading JS 예외 0 · 사이트 리소스 오류 0", bool(len(errs) == 0 and len(bad) == 0), (errs[:3], bad[:3])))
        return out
    finally:
        await ctx.close()


async def trading_sweep(b, base, tag):
    for attempt in range(5):
        res = await _trading_run(b, base, tag)
        if res is not None:
            for name, ok, detail in res:
                check(name, ok, detail)
            return
    check(f"[{tag}] trading  검수 — WebGL 컨텍스트 손실 5회로 실패", False)


async def fireworks_show_check(b, base, tag):
    """① 한강 불꽃놀이 — 맑음(기본) 날씨에서 클릭 → 쇼 지속·픽셀 변화·강물 반사·스크린샷"""
    api = '__ML_HANGANG3D'
    ctx, pg, errs, bad = await open_space(b, base, 'hangang', dsf=2)
    try:
        pre, _ = await snap(pg, api)
        await pg.evaluate("() => { document.querySelector('.w480-sp-pane.on [data-hg=\"fw\"]').scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(300)
        pre, _ = await snap(pg, api)
        wx = await pg.evaluate("() => window.__ML_SPACES.getState().weather.eff")
        check(f"[{tag}] 한강 날씨 = 맑음(clear) — 축제 아님", wx == 'clear', wx)
        await pg.evaluate("() => document.querySelector('.w480-sp-pane.on [data-hg=\"fw\"]').click()")
        await pg.wait_for_timeout(150)
        # 버튼 클릭 직후 3D 무대가 화면에 보이도록 스크롤 복귀 (스크린샷·실제 시청 화면)
        await pg.evaluate("() => { const e = document.querySelector('.w480-sp-world'); if (e) e.scrollIntoView({block:'start'}); }")
        info0 = await pg.evaluate("() => window.__ML_SPACES.getState().hangang.fwInfo")
        check(f"[{tag}] 불꽃놀이 클릭 직후 — 쇼 예약·셸 발사 시작 {info0}", bool(info0) and (info0.get('scheduled', 0) > 0 or info0.get('shells', 0) > 0 or info0.get('live', 0) > 0))
        peak = 0.0
        peak_at = 0
        live_series = []
        t_el = 0
        for i, w in enumerate([350, 350, 350, 450, 500, 700, 900, 1200, 1400, 1400]):
            await pg.wait_for_timeout(w)
            t_el += w
            im, _ = await snap(pg, api)
            info = await pg.evaluate("() => window.__ML_SPACES.getState().hangang.fwInfo")
            live_series.append((t_el, info.get('live', 0) if info else 0))
            if im is not None:
                d = diff_im(pre, im)
                if d > peak:
                    peak = d
                    peak_at = t_el
            if t_el in (1500, 2000, 2700):
                await pg.screenshot(path=os.path.join(OUT, f"v4113-{tag}-hanriver-fireworks.png"))
        check(f"[{tag}] ① 한강 불꽃놀이(맑음) — 픽셀 변화 최대 {peak:5.2f}% (≥15%) @+{peak_at}ms", peak >= 15, peak)
        check(f"[{tag}] ① 불꽃 쇼 지속 — 약 2.5초 뒤에도 입자 생존 (series={live_series})", any(l > 100 for t, l in live_series if t >= 2000) and any(l > 0 for t, l in live_series if t >= 3500))
        lat = [l for t, l in live_series if t >= 7000]
        check(f"[{tag}] ① 불꽃 쇼 길이 — 약 7초 유지 후 잔상이 사라짐 (series={live_series})", len(lat) > 0 and lat[-1] < 80, lat[-1] if lat else None)
        check(f"[{tag}] 📸 스크린샷 저장 — v4113-{tag}-hanriver-fireworks.png", os.path.exists(os.path.join(OUT, f"v4113-{tag}-hanriver-fireworks.png")))
        # 축제 날씨에서도 여전히 자동 발사되는지
        await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('festival')")
        await pg.wait_for_timeout(1200)
        info_f = await pg.evaluate("() => { const s = window.__ML_SPACES.getState(); return { wx: s.weather.eff, info: s.hangang.fwInfo }; }")
        check(f"[{tag}] ① 축제 날씨 — 자동 불꽃 발사 유지 ({info_f})", info_f['wx'] == 'festival' and info_f['info'] and info_f['info'].get('live', 0) > 0)
        await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('clear')")
        ov = await overflow_check(pg)
        await pg.click('#tabbar button[data-nav="home"]', timeout=8000)
        await pg.wait_for_timeout(600)
        ov2 = await overflow_check(pg)
        check(f"[{tag}] 가로 넘침 0 (홈 · 개미놀이터)", ov == 0 and ov2 == 0, (ov, ov2))
        check(f"[{tag}] 한강(불꽃) JS 예외 0 · 사이트 리소스 오류 0", len(errs) == 0 and len(bad) == 0, (errs[:3], bad[:3]))
    finally:
        await ctx.close()


async def overflow_check(pg):
    return await pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")


async def run_browser(base, tag, shard='all'):
    """shard: 'a' = 불꽃놀이+예배당+법당 / 'b' = 화성+한강+트레이딩룸 / 'all' = 전부.
    (이 환경의 셸 호출은 300초 제한이라 로컬·라이브 실측은 a→b 두 조각으로 나눠 돌리고 --merge 로 합친다)"""
    ARGS = ["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"]
    shots = {
        'church:organ': f'v4113-{tag}-chapel-organ.jpg',
        'church:bell': f'v4113-{tag}-chapel-bell.jpg',
        'hangang:boat': f'v4113-{tag}-hangang-boat.jpg',
        'hangang:vending': f'v4113-{tag}-hangang-vending.jpg',
    }
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS)
        try:
            allres = {}
            if shard in ('a', 'all'):
                await fireworks_show_check(b, base, tag)
                for sp in ['church', 'temple']:
                    allres[sp] = await space_action_sweep(b, base, tag, sp, shots)
            if shard in ('b', 'all'):
                for sp in ['mars', 'hangang']:
                    allres[sp] = await space_action_sweep(b, base, tag, sp, shots)
                await trading_sweep(b, base, tag)
            if allres:
                sfx = '' if shard == 'all' else f'-{shard}'
                with open(os.path.join(OUT, f"v4113-{tag}-actions{sfx}.json"), "w", encoding="utf-8") as f:
                    json.dump(allres, f, ensure_ascii=False, indent=1)
        finally:
            await b.close()


def merge_reports(tag):
    pa = os.path.join(OUT, f"v4113-{tag}-report-a.json")
    pb = os.path.join(OUT, f"v4113-{tag}-report-b.json")
    ps = os.path.join(OUT, f"v4113-{tag}-report-static.json")
    if not (os.path.exists(pa) and os.path.exists(pb)):
        print("merge: shard report missing", pa, pb)
        return 1
    a = json.load(open(pa, encoding="utf-8"))
    b = json.load(open(pb, encoding="utf-8"))
    parts = [a, b]
    shards = ["a", "b"]
    if os.path.exists(ps):
        parts.append(json.load(open(ps, encoding="utf-8")))
        shards.append("static")
    failed = []
    for x in parts:
        failed += list(x.get("failed", []))
    out = {"version": "v4.11.3", "tag": tag, "shards": shards,
           "pass": sum(x.get("pass", 0) for x in parts), "fail": sum(x.get("fail", 0) for x in parts),
           "failed": failed, "ts": int(time.time())}
    with open(os.path.join(OUT, f"v4113-{tag}-report.json"), "w", encoding="utf-8") as f:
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
    with open(os.path.join(OUT, f"v4113-{tag}-report{sfx}.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.11.3", "tag": tag, "shard": args.shard, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

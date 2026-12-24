#!/usr/bin/env python3
"""v4.12.56 검수 — 🥊 스트레스 풀기 최신본(물리·연속성·겹겹이 유리창) + 💸 0원 다이어트(CF 체감 0% 낭비 제거)

 1) 정적
    - 버전 범프 v4.12.56 (index.html ?v=4.12.56 · verLine · sw ml-v4.12.56+SHELL · app VERSION · v480 VERSION/ASSET_V)
    - work_stress_game/ml_stress_game.js → projects/chartlive-site/ml_stress_game.js 해시 일치 · 새 기능 마커
    - 0원 다이어트 — 비가격 60→120초(SRC.short/nxt · trend/calendar 타이머 · v483 loadAuto)
                      비선물 30→60초(SRC.coinall · hkfront 스로틀 · 랭킹 위젯)
                      화면 밖 위젯 정지(offscreenGuard · IntersectionObserver + 안전 폴백)
                      모의투자 document.hidden 가드 + visibilitychange 즉시 갱신
                      /kis/futures 중복 2연발 방지(in-flight + 1.5초 공유 락)
    - ⛔ 선물/현물 실시간 주기 미변경 (/kis/futures 5초 · nstk/nidx 10초 · investing/futures 10초 ·
       heatmap quotes 8초 · 모의투자 3초/8초/20초 · 업비트 WS) · 워커 무변경(v1.10.12)
    - Cloudflare zone routes — 52개(no-script 51 + marketlive.kr/* script 1) · 추가 10개 라우트 존재
 2) 로컬 브라우저(390×844)
    - 부팅 v4.12.56 · 개미놀이터 → 🥊 스트레스 풀기 허브 10종
    - g3 고래 좌/우 펀치 방향 실측(왼쪽 탭 → 오른쪽 이동 dx>0 · 오른쪽 탭 → 왼쪽 이동 dx<0)
    - g6 겹겹이 유리창 4겹 · 12연속 탭 3겹 이상 파괴 · DEAD_BLOCK 0 · 콤보 유지
    - JS 예외 0 · 자사 4xx 0
 3) 라이브(https://marketlive.kr)
    - /verLine v4.12.56 · 스트레스 1.0.0 · 라우트 10개 실제 200
    - 라이브 g3 좌/우 펀치 방향 · g6 4겹+12연속 탭 3겹 파괴/DEAD 0
    - 홈 1클라이언트 정상 폴링 실측(60초) — /kis/futures 5초 · investing 10초 · 네이버 10초 유지 +
      다이어트 후 요청/분 + /kis/futures 중복 2연발 0
    - 스크린샷: v41256-live-stress-hub.png · v41256-live-g6-layers.png · v41256-live-g3-punch.png · v41256-live-home-ok.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41256.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41256.py --live
"""
import argparse, asyncio, functools, hashlib, http.server, json, os, re, socketserver, threading, time, urllib.request, urllib.error, urllib.parse
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8991
SITE = "https://marketlive.kr"
CF_ZONE = "8f0a96edd805f9bb29ed1eadeedbe25d"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
ROUTE_ADD = [
    "marketlive.kr/ml_fortune.js*", "marketlive.kr/ml_stress_game.js*", "marketlive.kr/ml_xmas.js*",
    "marketlive.kr/fortune/*", "marketlive.kr/heatmap/*", "marketlive.kr/kimp/*", "marketlive.kr/liquidation/*",
    "marketlive.kr/lotto/*", "marketlive.kr/night-futures/*", "marketlive.kr/paper-trade/*",
]
PASS, FAIL, NOTES = [], [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
    return ok


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def serve(directory):
    if getattr(serve, "_s", None) is not None: return serve._s
    handler = functools.partial(Quiet, directory=directory)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    serve._s = httpd
    return httpd


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f: return f.read()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f: h.update(f.read())
    return h.hexdigest()


def http_get(url, timeout=40):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41256", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def png_size(p):
    try:
        with open(p, "rb") as f:
            b = f.read(24)
            if b[:8] != b"\x89PNG\r\n\x1a\n": return None
            return (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"))
    except Exception:
        return None


async def wait_for(pg, expr, tries=40, gap=300):
    for _ in range(tries):
        try: v = await pg.evaluate(expr)
        except Exception: v = None
        if v: return v
        await pg.wait_for_timeout(gap)
    return None


async def hide_flash(pg):
    try:
        await pg.evaluate("() => { const t = document.getElementById('mlHotToast'); if (t) { t.classList.remove('on'); t.style.display = 'none'; } }")
    except Exception: pass


# ──────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────
def static_checks():
    idx = read("index.html"); sw = read("sw.js")
    check("index.html v4.12.56 — 스크립트 4개 ?v=4.12.56 · verLine v4.12.56 · 남은 4.12.55 0",
          all(f'src="{f}?v=4.12.56"' in idx for f in ("v480_widgets.js", "v483_report.js", "ml_paper_trade.js", "app.js"))
          and 'src="ml_stress_game.js?v=4.12.56"' in idx
          and '<p class="fine dim" id="verLine">v4.12.56</p>' in idx and "4.12.55" not in idx)
    check("sw.js ml-v4.12.56 · SHELL app/v480/v483/paper/stress ?v=4.12.56 · v4.12.56 주석",
          "const VERSION = 'ml-v4.12.56';" in sw and "'./app.js?v=4.12.56'" in sw
          and "'./v480_widgets.js?v=4.12.56'" in sw and "'./v483_report.js?v=4.12.56'" in sw
          and "'./ml_paper_trade.js?v=4.12.56'" in sw and "'./ml_stress_game.js?v=4.12.56'" in sw
          and " * v4.12.56:" in sw)
    app = read("app.js"); v4 = read("v480_widgets.js"); rpt = read("v483_report.js")
    paper = read("ml_paper_trade.js"); wr = read("worker/index.js"); sg = read("ml_stress_game.js")
    check("버전 — app v4.12.56 · v480 4.12.56 · ASSET_V 4.12.56 · 워커 무변경(v1.10.12 · site 4.12.54b)",
          "const VERSION = 'v4.12.56';" in app and "const VERSION = '4.12.56';" in v4
          and "const ASSET_V = '4.12.56';" in v4 and "v: '1.10.12', site: '4.12.54b'" in wr)

    # 스트레스 최신본
    src_sg = os.path.join(os.path.dirname(ROOT), "..", "work_stress_game", "ml_stress_game.js")
    same = os.path.exists(src_sg) and sha256(src_sg) == sha256(os.path.join(ROOT, "ml_stress_game.js"))
    check("ml_stress_game.js = work_stress_game 최신본 해시 일치 · 겹겹이 유리창·연속성·물리 _test API 포함",
          same and "out.destroyed = g.destroyed; out.layers = g.stack ? g.stack.length : 0;" in sg
          and "out.squashSide = g.squashSide; out.lastSide = g.lastSide || 0;" in sg
          and "var _test = {" in sg and "window.MLStressGame = {" in sg and "version: VERSION" in sg,
          {"site": sha256(os.path.join(ROOT, "ml_stress_game.js"))[:16], "work": (sha256(src_sg)[:16] if os.path.exists(src_sg) else None)})

    # 0원 다이어트 #5 비가격 60→120초
    check("#5 비가격 60→120초 — SRC.short/nxt 120000 · nxt floor 120000 · trend·calendar setInterval 120000 ×2 · v483 loadAuto 120e3",
          "short:   { last:0, min:120000," in app and "nxt:     { last:0, min:120000," in app
          and "nxtFeedOpen() ? Math.max(120000, refreshMs()) : 180000)" in app
          and app.count("}, 120000);") == 2 and "}, 60000);" not in app
          and "if (!document.hidden) loadAuto(); }, 120e3);" in rpt and "loadAuto(); }, 60e3);" not in rpt)
    # #6 비선물 30→60초
    check("#6 비선물 30→60초 — SRC.coinall 60000 · hkfront 스로틀 60000 · 랭킹 위젯 30e3→60e3",
          "coinall: { last:0, min:60000," in app
          and "const KIS_OS_MIN_MS = 60000;" in app and "if (__osNow - kisOsAt < KIS_OS_MIN_MS) return;" in app
          and "}, 30e3);" not in v4 and "랭킹 30 → 60초" in v4)
    # #7 화면 밖 위젯 정지
    check("#7 화면 밖 위젯 정지 — offscreenGuard + IntersectionObserver + 미지원 폴백 · 랭킹/섹터·테마/투표 3위젯 __guard.tick",
          "function offscreenGuard(el, intervalMs, fn)" in v4 and "new IntersectionObserver((ents) => {" in v4
          and "if (typeof IntersectionObserver === 'function' && el)" in v4
          and v4.count("__guard.tick()") == 3 and v4.count("offscreenGuard(root, 60e3,") == 3 and v4.count("__guard.destroy()") == 3
          and "if (!visible) return;" in v4 and "Date.now() - lastRun >= intervalMs" in v4)
    # #8 모의투자 hidden 가드
    check("#8 모의투자 document.hidden 가드 — startFeeds 3콜백 + 차트 갱신 루프 · visibilitychange 즉시 1회 · 포그라운드 주기 그대로",
          paper.count("if (!ui.open || document.hidden) return;") >= 4
          and "visHandler = function () {" in paper and "document.addEventListener('visibilitychange', visHandler);" in paper
          and "if (document.hidden || !ui.open) return;" in paper
          and "setInterval(tick, 3000)" in paper and "setInterval(coinTick, 8000)" in paper and "}, 20000);" in paper)
    # #10 /kis/futures 중복 2연발 방지
    check("#10 /kis/futures 중복 2연발 방지 — in-flight + 1.5초 공유 락(같은 키 묶음만 skip) · fastTick 5초 유지",
          "const KIS_FUT_DEDUP_MS = 1500;" in app and "const kisFutDedup = { at: 0, keys: null, busy: 0 };" in app
          and "if (__kfCovered && (kisFutDedup.busy > 0 || (__kfNow - kisFutDedup.at) < KIS_FUT_DEDUP_MS)) return;" in app
          and "fast.kisBusy = true; fast.kisNext = now + 5000;" in app)
    # ⛔ 절대 건드리지 말 것 — 실시간 주기 미변경
    check("⛔ 실시간 주기 미변경 — /kis/futures 5초 · nstk/nidx 10초 · investing/futures 10초 · heatmap quotes 8초 · 업비트 WS",
          "inv:     { last:0, min:10000," in app and "nstk:    { last:0, min:10000," in app and "nidx:    { last:0, min:10000," in app
          and "heatState.qTtl[mkt] = Math.max(4000, Math.min(600000, num(d.ttl) || 8000));" in app
          and "heatState.qNext[mkt] = now + (heatState.qTtl[mkt] || 8000);" in app
          and "heatState.timer = setInterval(heatQuickTick, 1000);" in app
          and "new WebSocket('wss://api.upbit.com/websocket/v1')" in paper
          and "loadKisFutures(need.map(it => it.key))" in app)
    # 워커 무변경(v1.10.12)
    check("워커 파일 무변경 — worker/index.js 해시가 git HEAD와 동일",
          worker_unchanged())


def worker_unchanged():
    import subprocess
    try:
        r = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "worker/index.js"], cwd=ROOT, timeout=15)
        return r.returncode == 0
    except Exception:
        return False


def cf_routes_check():
    tok = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not tok:
        NOTES.append("CLOUDFLARE_API_TOKEN 없음 — 라우트 검증 생략")
        return
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/zones/{CF_ZONE}/workers/routes",
                                 headers={"Authorization": "Bearer " + tok})
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            d = json.load(f)
    except Exception as e:
        check("CF 라우트 조회", False, str(e)[:200]); return
    routes = d.get("result", [])
    pats = {x["pattern"] for x in routes}
    scripted = [(x["pattern"], x.get("script")) for x in routes if x.get("script")]
    nulls = [x for x in routes if not x.get("script")]
    check("Cloudflare routes 52개 = no-script 51 + marketlive.kr/*(marketlive-short-route) 1 · 기존 라우트 유지",
          d.get("success") and len(routes) == 52 and len(nulls) == 51
          and scripted == [("marketlive.kr/*", "marketlive-short-route")],
          {"count": len(routes), "null": len(nulls), "scripted": scripted})
    missing = [p for p in ROUTE_ADD if p not in pats]
    check("CF #3 short-route no-script 10개 라우트 추가 확인 (ml_fortune·ml_stress_game·ml_xmas·fortune·heatmap·kimp·liquidation·lotto·night-futures·paper-trade)",
          not missing, {"missing": missing})
    # 실제 경로 200
    paths = ["ml_fortune.js", "ml_stress_game.js", "ml_xmas.js", "fortune/", "heatmap/", "kimp/",
             "liquidation/", "lotto/", "night-futures/", "paper-trade/"]
    sts = {}
    for pth in paths:
        st, _ = http_get(SITE + "/" + pth, timeout=30)
        sts[pth] = st
    check("CF #3 추가 경로 10개 라이브 실제 200 응답", all(v == 200 for v in sts.values()), sts)


# ──────────────────────────────────────────────
# 2) 브라우저 공용 — 스트레스 g3 / g6
# ──────────────────────────────────────────────
async def canvas_box(pg):
    return await pg.locator("#mlsCanvas").bounding_box()


async def tap_xy(pg, box, x, y):
    await pg.mouse.move(box["x"] + x, box["y"] + y)
    await pg.mouse.down()
    await pg.mouse.up()


async def stress_open(pg, key, wait=480):
    await pg.evaluate("k => { MLStressGame.resetState(); MLStressGame.open({game: k}); }", key)
    await pg.wait_for_timeout(wait)
    return await canvas_box(pg)


async def stress_restart(pg, key, wait=460):
    await pg.evaluate("k => MLStressGame.openGame(k)", key)
    await pg.wait_for_timeout(wait)
    return await canvas_box(pg)


async def g3_check(pg, tag, shot=None):
    box = await stress_open(pg, "g3")
    tg = await pg.evaluate("() => MLStressGame._test.targets()")
    left, right, whale = tg["left"], tg["right"], tg["whale"]
    st = await pg.evaluate("() => MLStressGame._test.state()")
    W, H = st["W"], st["H"]
    sx, sy = box["width"] / W, box["height"] / H

    async def tap(t):
        await tap_xy(pg, box, t["x"] * sx, t["y"] * sy)

    # ── 왼쪽 펀치 → 고래 오른쪽(+x)
    await tap(left)
    await pg.wait_for_timeout(80)
    p1 = await pg.evaluate("() => MLStressGame._test.physics()")
    g1 = p1.get("glove") or {}
    await pg.wait_for_timeout(100)
    p2 = await pg.evaluate("() => MLStressGame._test.physics()")
    if shot:
        await pg.screenshot(path=os.path.join(OUT, shot))
    await pg.wait_for_timeout(250)
    p3 = await pg.evaluate("() => MLStressGame._test.physics()")
    bendL = max(p1["dx"], p2["dx"], p3["dx"])
    check(f"[{tag}] g3 왼쪽 탭 → 고래 오른쪽(+x) 이동 — +80ms dx>0 · 최대 변위 >15px · 주먹 side=+1(왼쪽 출발) · 반동 kickX<0",
          g1.get("side") == 1 and g1.get("fromX", 999) < 0 and p1["dx"] > 2 and bendL > 15 and p1["kickX"] < 0,
          {"side": g1.get("side"), "fromX": g1.get("fromX"), "dx80": p1["dx"], "dx180": p2["dx"], "bend": round(bendL, 1), "kickX": p1["kickX"]})

    # ── 오른쪽 펀치 → 고래 왼쪽(-x)
    box = await stress_restart(pg, "g3")
    tg = await pg.evaluate("() => MLStressGame._test.targets()")
    right = tg["right"]
    await tap(right)
    await pg.wait_for_timeout(80)
    q1 = await pg.evaluate("() => MLStressGame._test.physics()")
    g2 = q1.get("glove") or {}
    await pg.wait_for_timeout(100)
    q2 = await pg.evaluate("() => MLStressGame._test.physics()")
    await pg.wait_for_timeout(250)
    q3 = await pg.evaluate("() => MLStressGame._test.physics()")
    bendR = min(q1["dx"], q2["dx"], q3["dx"])
    check(f"[{tag}] g3 오른쪽 탭 → 고래 왼쪽(-x) 이동 — +80ms dx<0 · 최대 변위 <-15px · 주먹 side=-1(오른쪽 출발) · 반동 kickX>0",
          g2.get("side") == -1 and g2.get("fromX", -999) > W and q1["dx"] < -2 and bendR < -15 and q1["kickX"] > 0,
          {"side": g2.get("side"), "fromX": g2.get("fromX"), "W": W, "dx80": q1["dx"], "dx180": q2["dx"], "bend": round(bendR, 1), "kickX": q1["kickX"]})
    return {"left_dx": [p1["dx"], p2["dx"], p3["dx"]], "right_dx": [q1["dx"], q2["dx"], q3["dx"]]}


async def g6_check(pg, tag, shot=None):
    box = await stress_open(pg, "g6")
    st = await pg.evaluate("() => MLStressGame._test.state()")
    W, H = st["W"], st["H"]
    sx, sy = box["width"] / W, box["height"] / H
    t0 = (await pg.evaluate("() => MLStressGame._test.targets()"))["targets"][0]
    layers0 = t0["layers"]
    cx, cy = t0["x"], t0["y"]
    prev_hits = st["hits"]
    dead = 0
    destroyed_at = []
    lat = []
    for i in range(12):
        ts = time.time()
        await tap_xy(pg, box, (cx + ((i * 37) % 120 - 60)) * sx, (cy + ((i * 53) % 100 - 50)) * sy)
        ok = False
        while (time.time() - ts) * 1000 < 450:
            s2 = await pg.evaluate("() => MLStressGame._test.state()")
            if s2["hits"] > prev_hits:
                ok = True; prev_hits = s2["hits"]; lat.append(round((time.time() - ts) * 1000, 1)); break
            await pg.wait_for_timeout(6)
        if not ok:
            dead += 1
        if i == 4 and shot:
            await pg.screenshot(path=os.path.join(OUT, shot))
        rem = 0.120 - (time.time() - ts)
        if rem > 0:
            await pg.wait_for_timeout(int(rem * 1000))
        ph = await pg.evaluate("() => MLStressGame._test.physics()")
        destroyed_at.append(ph.get("destroyed"))
    ph = await pg.evaluate("() => MLStressGame._test.physics()")
    st = await pg.evaluate("() => MLStressGame._test.state()")
    tg = (await pg.evaluate("() => MLStressGame._test.targets()"))["targets"][0]
    if shot:
        await pg.screenshot(path=os.path.join(OUT, shot))
    check(f"[{tag}] g6 겹겹이 유리창 — 처음부터 layers=4(앞 1겹 + 뒤 3겹)",
          layers0 == 4 and tg.get("layers") in (1, 2, 3, 4), {"layers0": layers0, "layers_end": tg.get("layers")})
    check(f"[{tag}] g6 12연속 탭(120ms) → 3겹 이상 연속 파괴 · DEAD_BLOCK 0 · 콤보 유지",
          (ph.get("destroyed") or 0) >= 3 and dead == 0 and (st.get("bestCombo") or 0) >= 12,
          {"destroyed": ph.get("destroyed"), "destroyed_timeline": destroyed_at, "dead": dead,
           "bestCombo": st.get("bestCombo"), "hits": st.get("hits"), "avgLatMs": (round(sum(lat) / len(lat), 1) if lat else None),
           "layers_end": tg.get("layers"), "frontEnter": ph.get("frontEnter")})
    return {"layers0": layers0, "destroyed": ph.get("destroyed"), "dead": dead, "bestCombo": st.get("bestCombo")}


async def hub_entry(pg, shot=None):
    await pg.evaluate("() => { try { setNav('extra'); } catch(_){} }")
    await pg.wait_for_timeout(1100)
    await pg.evaluate("() => { const b = document.querySelector('#mgStressBtn'); if (b) b.click(); }")
    await pg.wait_for_timeout(900)
    st = await pg.evaluate("() => ({open: MLStressGame.isOpen(), view: MLStressGame._test.state().view, cards: document.querySelectorAll('#mlsRoot .mls-card').length, stack: (window.mlOverlayTokens ? mlOverlayTokens().map(t => t.key) : [])})")
    await hide_flash(pg)
    if shot:
        await pg.screenshot(path=os.path.join(OUT, shot))
    return st


# ──────────────────────────────────────────────
# 3) 로컬 검증
# ──────────────────────────────────────────────
async def local_checks():
    serve(ROOT)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page()
        errs, bad = [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-80:])) if r.status >= 400 and r.url.startswith(f"http://127.0.0.1:{PORT}") else None)
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.MLStressGame && window.__ml)", tries=70, gap=400)
        await pg.wait_for_timeout(1200)
        await hide_flash(pg)
        boot = await pg.evaluate("() => ({app: VERSION, sv: MLStressGame.version, sgVer: document.querySelector('script[src*=\"ml_stress_game\"]').src})")
        check("[local] 부팅 — app v4.12.56 · 스트레스 1.0.0 · ml_stress_game.js?v=4.12.56",
              boot["app"] == "v4.12.56" and boot["sv"] == "1.0.0" and "4.12.56" in boot["sgVer"], boot)

        hs = await hub_entry(pg, shot=None)
        check("[local] 개미놀이터 → 🥊 스트레스 풀기 허브 10종 카드 · 'stress' 스택",
              hs["open"] and hs["view"] == "hub" and hs["cards"] == 10 and hs["stack"] == ["stress"], hs)

        r3 = await g3_check(pg, "local")
        r6 = await g6_check(pg, "local")

        await hide_flash(pg)
        check("[local] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:4], "bad": bad[:4]})
        await b.close()
    return r3, r6


# ──────────────────────────────────────────────
# 4) 라이브 검증
# ──────────────────────────────────────────────
async def live_checks():
    ist, ihtml = http_get(SITE + "/index.html", timeout=40)
    check("[live] index.html — ?v=4.12.56 전면 · verLine v4.12.56 · ml_stress_game ?v=4.12.56 · 4.12.55 0",
          ist == 200 and "?v=4.12.56" in ihtml and 'src="ml_stress_game.js?v=4.12.56"' in ihtml
          and 'id="verLine">v4.12.56<' in ihtml and "4.12.55" not in ihtml, {"st": ist})

    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page()
        errs, bad = [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:160]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-80:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        reqs = []
        def on_req(r):
            try:
                u = r.url
                if u.startswith(SITE) or "chartlive-proxy" in u:
                    reqs.append((time.time(), u))
            except Exception: pass
        pg.on("request", on_req)

        await pg.goto(SITE + "/index.html", wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg, "() => !!(window.MLStressGame && window.__ml)", tries=80, gap=400)
        await pg.wait_for_timeout(1500)
        await hide_flash(pg)
        ver = await pg.evaluate("""() => ({
          app: (document.querySelector('script[src*="app.js"]')||{}).src||'',
          sg: (document.querySelector('script[src*="ml_stress_game"]')||{}).src||'',
          vl: (document.getElementById('verLine')||{}).textContent||'',
          sv: window.MLStressGame.version })""")
        check("[live] 라이브 사이트 — app.js/ml_stress_game.js ?v=4.12.56 · verLine v4.12.56 · 스트레스 1.0.0",
              "4.12.56" in ver.get("app", "") and "4.12.56" in ver.get("sg", "") and ver.get("vl", "").startswith("v4.12.56")
              and ver.get("sv") == "1.0.0", ver)

        # ── 홈 1클라이언트 정상 폴링 실측(60초) — 요청/분 + 실시간 주기 유지 + 중복 2연발 0
        await hide_flash(pg)
        try: await pg.screenshot(path=os.path.join(OUT, "v41256-live-home-ok.png"))
        except Exception: pass
        await pg.wait_for_timeout(8000)     # 초기 버스트 진정
        t_a = time.time(); reqs.clear()
        await pg.wait_for_timeout(60000)
        t_b = time.time()
        win = [(t, u) for (t, u) in reqs if t_a <= t <= t_b]

        def cnt(sub):
            return sum(1 for (_, u) in win if sub in u)
        kis_fut_times = [t for (t, u) in win if "/kis/futures" in u]
        kis_fut_urls = [u for (t, u) in win if "/kis/futures" in u]
        inv_times = [t for (t, u) in win if "/investing/futures" in u]
        nv_times = [t for (t, u) in win if "polling.finance.naver.com" in u]

        def ids_of(u):
            m = re.search(r"ids=([^&]+)", u)
            return set(urllib.parse.unquote(m.group(1)).split(",")) if m else set()

        # 중복 2연발 = 직전 1.5초 이내에 '이미 받은 묶음(부분집합)'을 또 부른 경우만. loadKisAll 안의 2배치(3종→나머지)는 정상.
        dbl = 0
        for i in range(1, len(kis_fut_times)):
            if (kis_fut_times[i] - kis_fut_times[i - 1]) < 1.5 and ids_of(kis_fut_urls[i]) <= ids_of(kis_fut_urls[i - 1]):
                dbl += 1
        gaps_f = [round(kis_fut_times[i] - kis_fut_times[i - 1], 2) for i in range(1, len(kis_fut_times))]
        gaps_i = [round(inv_times[i] - inv_times[i - 1], 2) for i in range(1, len(inv_times))]
        per_min = len(win) * 60.0 / (t_b - t_a)
        path_cnt = {}
        for (_, u) in win:
            key = re.sub(r"^https?://[^/]+", "", u).split("?")[0]
            path_cnt[key] = path_cnt.get(key, 0) + 1
        NOTES.append("live 60s window reqs=" + json.dumps(path_cnt, ensure_ascii=False))
        check("[live] 홈 폴링 — /kis/futures 5초 주기 유지(60초에 10회 이상) · 중복 2연발(같은 묶음 1.5초 내 재요청) 0",
              len(kis_fut_times) >= 10 and dbl == 0, {"n": len(kis_fut_times), "double": dbl, "gaps": gaps_f[:14]})
        check("[live] 홈 폴링 — /investing/futures 10초 주기 유지(60초에 5회 이상) · 네이버 주식·지수 10초 유지",
              len(inv_times) >= 5 and cnt("polling.finance.naver.com") >= 8,
              {"inv_n": len(inv_times), "inv_gaps": gaps_i[:8], "naver_n": cnt("polling.finance.naver.com")})
        check("[live] 0원 다이어트 — 비가격 60→120초 묶음 60초 창에서 각 1회 이하 · 30→60초 묶음 2회 이하",
              cnt("/kis/trend/market") <= 4 and cnt("/investing/calendar") <= 1 and cnt("/report/daily") <= 1
              and cnt("/short/top") <= 1 and cnt("/nxt/market") <= 1
              and cnt("/coin/tickers") <= 2 and cnt("/ranking/kr") <= 2 and cnt("/kis/hkfront") <= 2,
              {"trend": cnt("/kis/trend/market"), "cal": cnt("/investing/calendar"), "rpt": cnt("/report/daily"),
               "short": cnt("/short/top"), "nxt": cnt("/nxt/market"), "coin": cnt("/coin/tickers"),
               "rank": cnt("/ranking/kr"), "hk": cnt("/kis/hkfront")})
        NOTES.append(f"live 60s req/min = {per_min:.1f} (v4.12.55 실측 기준 52.6/분)")
        check(f"[live] 요청/분 실측 — {per_min:.1f}건/분 (다이어트 전 실측 52.6건/분 대비 감소)",
              per_min < 48, {"req_per_min": round(per_min, 1), "total": len(win)})

        # ── 스트레스 허브·g3·g6
        await pg.evaluate("() => { try { setNav('home'); } catch(_){} }")
        await pg.wait_for_timeout(400)
        hs = await hub_entry(pg, shot="v41256-live-stress-hub.png")
        check("[live] 🥊 스트레스 풀기 허브 — 10종 카드 · 'stress' 스택 · 스크린샷 v41256-live-stress-hub.png",
              hs["open"] and hs["view"] == "hub" and hs["cards"] == 10 and hs["stack"] == ["stress"]
              and png_size(os.path.join(OUT, "v41256-live-stress-hub.png")) is not None, hs)

        r3 = await g3_check(pg, "live", shot="v41256-live-g3-punch.png")
        check("[live] 스크린샷 v41256-live-g3-punch.png", png_size(os.path.join(OUT, "v41256-live-g3-punch.png")) is not None,
              png_size(os.path.join(OUT, "v41256-live-g3-punch.png")))
        r6 = await g6_check(pg, "live", shot="v41256-live-g6-layers.png")
        check("[live] 스크린샷 v41256-live-g6-layers.png", png_size(os.path.join(OUT, "v41256-live-g6-layers.png")) is not None,
              png_size(os.path.join(OUT, "v41256-live-g6-layers.png")))

        # 정리(오버레이 닫기)
        await pg.evaluate("() => { try { if (MLStressGame.isOpen()) MLStressGame.close(); } catch(_){} }")
        await hide_flash(pg)
        bad_own = [x for x in bad if not any(k in x[1] for k in ("favicon", ".well-known"))]
        check("[live] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad_own) == 0, {"errs": errs[:4], "bad": bad_own[:4]})
        await b.close()
    return r3, r6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--static-only", action="store_true")
    args = ap.parse_args()
    r3 = r6 = None
    if not args.live:
        static_checks()
        cf_routes_check()
        if not args.static_only:
            r3, r6 = asyncio.run(local_checks())
    else:
        r3, r6 = asyncio.run(live_checks())
    tag = "live" if args.live else "local"
    print(f"\n=== {tag}: PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED:", FAIL)
    with open(os.path.join(ROOT, f"v41256-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"tag": tag, "pass": PASS, "fail": FAIL, "notes": NOTES,
                   "g3": r3, "g6": r6, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())

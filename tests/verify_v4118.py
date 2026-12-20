#!/usr/bin/env python3
"""v4.11.8 검수 —
① 🕹 트레이딩룸 조이스틱·카메라 안정화 — 조이스틱 좌/우/뒤로 밀어도 카메라 heading/yaw 휘둘림 0
   · 이동은 카메라 현재 수평 방향 기준 · 캐릭터 회전 완만(5.5/s) · 드래그 회전 감도 0.0045 rad/px(기존의 60%)
   · 카메라 위치 추격·실내 클램프·🌃 창밖 뷰 유지
② 🖥️ 낮 트레이딩룸 모니터 잔상 제거 — 말풍선 페이드 잔상(transition) 제거, 버블 종료 즉시 opacity 0
③ 📰 길바닥 `신문지 덮기` = 길바닥에 눕기(lying pose + 신문지 이불 + 오들오들) · 🙏 `구걸하기`(큰절 + 앞 깡통)
   · 컵라면 버튼 제거 · 390px 6버튼 2줄 정리 · 걷기 시작하면 자연스럽게 일어섬
④ ⛶ 전체화면 모바일 게임형 레이아웃 — 3D 무대가 화면 대부분 · 조이스틱 엄지 아래쪽(하단 좌측)
   · 하단 독 [💬 말풍선][✨ 행동][🎮 미니게임] 한 번 탭으로 드로어 시트(모든 공간 공통)
⑤ 🗓 KST 주말(토·일) NPC 말풍선·기도 시드 주말 멘트 필터(클라이언트 + 워커 v1.9.17)
⑥ 버전 4.11.8 · 공지사항 · sw 캐시 ml-v4.11.8 · ?v=4.11.8

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4118.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4118.py --live
"""
import argparse
import asyncio
import functools
import http.server
import json
import math
import os
import re
import socketserver
import threading
import time
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8998
WORKER = "https://chartlive-proxy.chartlive.workers.dev"

PASS, FAIL = [], []
T0 = time.time()

GL_COUNT_JS = r"""
(() => {
  window.__GL = { created: 0, live: 0, lost: 0, n: 0, ids: new WeakMap() };
  const orig = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function(type, attrs) {
    const ctx = orig.call(this, type, attrs);
    try {
      if (ctx && typeof type === 'string' && type.indexOf('webgl') === 0 && !window.__GL.ids.has(ctx)) {
        const id = ++window.__GL.n; window.__GL.ids.set(ctx, id);
        window.__GL.created++; window.__GL.live++;
        const rec = { alive: true }; ctx.__glRec = rec;
        const mark = () => { if (rec.alive) { rec.alive = false; window.__GL.live = Math.max(0, window.__GL.live - 1); window.__GL.lost++; } };
        try { ctx.canvas.addEventListener('webglcontextlost', mark, true); } catch (_) {}
        try {
          const og = ctx.getExtension.bind(ctx);
          ctx.getExtension = function(name) {
            const ext = og(name);
            if (ext && name === 'WEBGL_lose_context' && !ext.__wrapped) {
              try {
                const ol = ext.loseContext.bind(ext);
                ext.loseContext = function() { mark(); return ol(); };
                ext.__wrapped = true;
              } catch (_) {}
            }
            return ext;
          };
        } catch (_) {}
      }
    } catch (_) {}
    return ctx;
  };
})();
"""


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


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Origin": "https://marketlive.kr", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def i18n_4(wid, key):
    m = re.search(r"^\s*" + re.escape(key) + r":\s*\[(.+)\],\s*$", wid, re.M)
    if not m:
        return None
    body = m.group(1)
    return len(re.findall(r"'(?:[^'\\]|\\.)*'", body))


def angdiff(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi


# ══════════════════════════ 정적 검사 (로컬 파일) ══════════════════════════
def static_checks():
    wid = read("v480_widgets.js")
    wcss = read("v480_widgets.css")
    sw = read("sw.js")
    idx = read("index.html")
    wrk = read("worker/index.js")
    about = read("about.html")

    check("버전 4.11.8 — v480_widgets VERSION · sw 캐시 ml-v4.11.8 · index ?v=4.11.8",
          "const VERSION = '4.11.8';" in wid and "const VERSION = 'ml-v4.11.8';" in sw
          and 'v480_widgets.js?v=4.11.8' in idx and 'v480_widgets.css?v=4.11.8' in idx
          and "?v=4.11.7" not in idx and "?v=4.11.8" in about and "?v=4.11.7" not in about,
          {"w": "const VERSION = '4.11.8';" in wid, "sw": "ml-v4.11.8" in sw, "idx": "?v=4.11.8" in idx and "?v=4.11.7" not in idx})
    check("sw.js v4.11.8 주석 · 전 ?v= 쿼리 4.11.8",
          "* v4.11.8:" in sw and "전 ?v= 쿼리 4.11.8" in sw and "캐시 ml-v4.11.8" in sw)
    check("공지사항 최상단 v4.11.8(2026.12.20) · NOTICE_LATEST 4.11.8",
          "const NOTICE_LATEST = '4.11.8';" in wid
          and wid.index("ver: 'v4.11.8'") < wid.index("ver: 'v4.11.7'")
          and re.search(r"ver: 'v4\.11\.8', date: '\d{4}\.\d{2}\.\d{2}'", wid) is not None,
          re.search(r"ver: 'v4\.11\.8', date: '[^']+'", wid).group(0) if re.search(r"ver: 'v4\.11\.8'", wid) else None)
    check("i18n 4개국어 — stBeg · stBegBub · stPaperBub(춥다) · fsDockSay/Act/Game",
          all(i18n_4(wid, k) == 4 for k in ["stBeg", "stBegBub", "stPaperBub", "fsDockSay", "fsDockAct", "fsDockGame"])
          and "춥다" in re.search(r"stPaperBub: \[(.*)\]", wid).group(1),
          {k: i18n_4(wid, k) for k in ["stBeg", "stBegBub", "stPaperBub", "fsDockSay", "fsDockAct", "fsDockGame"]})
    check("길바닥 버튼 — 구걸하기(data-st=\"beg\") 추가 · 컵라면(data-st=\"noodle\") 제거",
          'data-st="beg"' in wid and 'data-st="noodle"' not in wid and "stNoodle" in wid,
          {"beg": 'data-st="beg"' in wid, "noodle": 'data-st="noodle"' in wid})
    check("CSS — 트레이딩룸 말풍선 페이드 잔상 제거(.w480-tr3-bub transition:none) + 전체화면 독/시트 규칙",
          ".w480-tr3-bub{ transition:none !important; }" in wcss and ".w480-fs-dock" in wcss
          and ".w480-sp-world.fs .w480-fs-sheet" in wcss and ".w480-sp-world.fs .w480-sp-tabs{ display:none; }" in wcss)
    check("카메라·조이스틱 코드 — camHead 고정·getHeading·TR3_TURN 5.5 · 드래그 감도 yawK 0.0045",
          "let camHead = TR3_ZONE.free.dir;" in wid and "getHeading() {" in wid
          and "const TR3_TURN = 5.5;" in wid and "yawK: 0.0045, pitchK: 0.003" in wid
          and "fcCam.tYaw += (0 - fcCam.tYaw)" not in wid)
    check("주말 KST 필터 — isWeekendKST · WEEKEND_ONLY_NPC_SAY · CH_FALLBACK_PRAYERS_WKND · pickNpcSay",
          "function isWeekendKST(" in wid and "WEEKEND_ONLY_NPC_SAY" in wid and "CH_FALLBACK_PRAYERS_WKND" in wid
          and "function pickNpcSay(" in wid and "월요일 갭상 제발" in wid and "주말이라 코인만 보네" in wid)
    check("워커 — PRAYER_SEED_WEEKEND · prayerSeedDOW · v1.9.17",
          "const PRAYER_SEED_WEEKEND" in wrk and "function prayerSeedDOW(" in wrk and "v: '1.9.17'" in wrk
          and "주말이라 코인만 보네" in wrk and "내일 장 열리기 전에 기도함" in wrk)


# ══════════════════════════ 브라우저 런타임 검사 ══════════════════════════
async def open_ctx(b, base):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True,
                              is_mobile=True, user_agent=UA, locale="ko-KR")
    await ctx.add_init_script(GL_COUNT_JS)
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", lambda m: errs.append("console:" + m.text) if (m.type == "error" and not any(
        k in m.text for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR", "ERR_"))) else None)
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url) else None)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row') || !!document.querySelector('.home')", timeout=35000)
    return ctx, pg, errs, bad


async def shot_stage(pg, name, sel=".w480-sp-pane.on .w480-pr-3d"):
    box = await pg.evaluate("(sel) => { const el = document.querySelector(sel); if (!el) return null; const r = el.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }", sel)
    p = os.path.join(OUT, name)
    await pg.screenshot(path=p, clip={"x": box["x"], "y": max(0, box["y"]), "width": box["w"], "height": box["h"]})
    return p


async def runtime(b, base, tag, is_live):
    ctx, pg, errs, bad = await open_ctx(b, base)
    await pg.wait_for_timeout(3800)
    await pg.click('#tabbar button[data-nav="extra"]', timeout=9000)
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=30000)
    await pg.wait_for_timeout(900)

    # 커버리지: 혹시 남아 있는 옛 Service Worker(이전 버전) 캐시가 있으면 한 번 새로고침
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.wait_for_function("() => { try { return window.__ML_TRADING3D.getState().ready && window.__ML_TRADING3D.getState().three; } catch (e) { return false; } }", timeout=30000)
    await pg.wait_for_timeout(1600)
    st0 = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    vflag = await pg.evaluate("() => ({ v8: document.documentElement.innerHTML.indexOf('?v=4.11.8') >= 0, v7: document.documentElement.innerHTML.indexOf('?v=4.11.7') >= 0 })")
    check(f"[{tag}] 트레이딩룸 3D 웹글 ready · 페이지가 ?v=4.11.8 리소스로 로드됨",
          st0["ready"] and st0["three"] and vflag["v8"] and not vflag["v7"], {"ready": st0["ready"], "three": st0["three"], **vflag})

    # ══ ② 낮 모드 모니터 잔상 제거 ══
    await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('clear')")
    # 낮 테마로 전환 → tr3DayBub 말풍선이 뜬다
    await pg.evaluate("() => { const b = document.querySelector('.w480-sp-pane.on .w480-tr3-quickbar [data-tr3theme=\"day\"]'); if (b) b.click(); }")
    await pg.wait_for_timeout(250)
    bub_on = await pg.evaluate("""() => { const el = document.querySelector('.w480-sp-pane.on .w480-tr3-bub'); const s = window.__ML_TRADING3D.getState(); return { on: el.classList.contains('on'), op: parseFloat(getComputedStyle(el).opacity), td: getComputedStyle(el).transitionDuration, bubOn: s.bubOn, txt: (el.textContent || '').trim() }; }""")
    # 말풍선이 끝날 때까지 기다렸다가 '즉시' opacity 0 인지(페이드 잔상 0)
    #  (헤드리스 소프트웨어 GL 은 프레임이 느려 S.time 이 실시간보다 천천히 흐르므로 상태로 기다린다)
    gone = None
    deadline = time.time() + 25
    while time.time() < deadline:
        await pg.wait_for_timeout(80)
        g = await pg.evaluate("""() => { const el = document.querySelector('.w480-sp-pane.on .w480-tr3-bub'); const s = window.__ML_TRADING3D.getState(); return { on: el.classList.contains('on'), op: parseFloat(getComputedStyle(el).opacity), bubOn: s.bubOn }; }""")
        if not g["bubOn"] and not g["on"]:
            gone = g
            break
    check(f"[{tag}] 🖥️ 낮 전환 말풍선 — 페이드 없음(transition 0s) · 종료 즉시 opacity 0 (반투명 잔상 0)",
          bub_on["on"] and bub_on["op"] > 0.9 and bub_on["td"] in ("0s", "0s, 0s") and gone is not None and gone["op"] <= 0.02,
          {"bub": bub_on, "gone": gone})
    for _ in range(30):
        if await pg.evaluate("() => window.__ML_TRADING3D.getState().themeK >= 0.995"):
            break
        await pg.wait_for_timeout(200)
    await pg.wait_for_timeout(700)
    bubs_now = await pg.evaluate("""() => Array.from(document.querySelectorAll('.w480-sp-pane.on .w480-pr-bub')).map((e) => ({ on: e.classList.contains('on'), op: parseFloat(getComputedStyle(e).opacity), vis: getComputedStyle(e).visibility, txt: (e.textContent || '').trim().slice(0, 20) }))""")
    check(f"[{tag}] 🖥️ 낮 트레이딩룸 — 무대 위 반투명 말풍선 0 (모니터를 가리는 잔상 없음; bubbles={len(bubs_now)})",
          all((not x["on"]) and x["op"] <= 0.02 for x in bubs_now), bubs_now)
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(300)
    await pg.screenshot(path=os.path.join(OUT, f"v4118-{tag}-tr-day-clean.png"))
    await shot_stage(pg, f"v4118-{tag}-stage-tr-day-clean.png", ".w480-sp-pane.on .w480-tr3-stage")

    # ══ ① 조이스틱·카메라 안정화 ══
    await pg.evaluate("() => { const el = document.querySelector('.w480-sp-pane.on .w480-tr3-stage'); el.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(500)
    jb = await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-pr-joy'); const r = e.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }")
    cx, cy = jb["x"] + jb["w"] / 2, jb["y"] + jb["h"] / 2
    s0 = await pg.evaluate("() => { const s = window.__ML_TRADING3D.getState(); return { cam: s.cam, p: s.player }; }")
    heading0 = s0["cam"]["heading"]
    check(f"[{tag}] 조이스틱 시작 — 카메라 heading ≈ π(정면 -Z) · yaw 0",
          abs(angdiff(heading0, math.pi)) < 0.05 and abs(s0["cam"]["yaw"]) < 0.01, {"heading": heading0, "yaw": s0["cam"]["yaw"]})

    async def push_joy(dx, dy, n=12, ms=110):
        await pg.mouse.move(cx, cy)
        await pg.mouse.down()
        await pg.mouse.move(cx + dx * jb["w"] * 0.42, cy + dy * jb["h"] * 0.42, steps=4)
        samples = []
        for _ in range(n):
            await pg.wait_for_timeout(ms)
            samples.append(await pg.evaluate("() => { const s = window.__ML_TRADING3D.getState(); return { cam: s.cam, p: s.player }; }"))
        await pg.mouse.up()
        await pg.wait_for_timeout(180)
        return samples

    # 왼쪽
    sl = await push_joy(-1, 0)
    max_dh_l = max(abs(angdiff(s["cam"]["heading"], heading0)) for s in sl)
    max_dy_l = max(abs(s["cam"]["yaw"] - s0["cam"]["yaw"]) for s in sl)
    max_dc_l = max(abs(s["cam"]["camHead"] - s0["cam"]["camHead"]) for s in sl)
    dxl = sl[-1]["p"]["x"] - s0["p"]["x"]; dzl = sl[-1]["p"]["z"] - s0["p"]["z"]
    dir_l = sl[-1]["p"]["dir"]
    check(f"[{tag}] 🕹 조이스틱 왼쪽 — 카메라 heading·yaw·camHead 휘둘림 0 · 왼쪽(-X) 이동 · 캐릭터 좌향(≈4.71) 완만 회전",
          max_dh_l < 0.02 and max_dy_l < 0.02 and max_dc_l < 0.02 and dxl < -0.8 and abs(dzl) < 0.35
          and abs(angdiff(dir_l, 3 * math.pi / 2)) < 0.4 and sl[-1]["p"]["drive"] == "joy",
          {"maxΔheading": round(max_dh_l, 4), "maxΔyaw": round(max_dy_l, 4), "dx": round(dxl, 2), "dz": round(dzl, 2), "dir": dir_l, "drive": sl[-1]["p"]["drive"]})
    p_after_l = sl[-1]["p"]

    # 오른쪽
    sr = await push_joy(1, 0, n=10)
    max_dh_r = max(abs(angdiff(s["cam"]["heading"], heading0)) for s in sr)
    dxr = sr[-1]["p"]["x"] - p_after_l["x"]; dzr = sr[-1]["p"]["z"] - p_after_l["z"]
    dir_r = sr[-1]["p"]["dir"]
    check(f"[{tag}] 🕹 조이스틱 오른쪽 — 카메라 휘둘림 0 · 오른쪽(+X) 이동 · 캐릭터 우향(≈1.57)",
          max_dh_r < 0.02 and dxr > 0.8 and abs(dzr) < 0.35 and abs(angdiff(dir_r, math.pi / 2)) < 0.4,
          {"maxΔheading": round(max_dh_r, 4), "dx": round(dxr, 2), "dz": round(dzr, 2), "dir": dir_r})
    p_after_r = sr[-1]["p"]

    # 뒤로(아래)
    sb = await push_joy(0, 1, n=10)
    max_dh_b = max(abs(angdiff(s["cam"]["heading"], heading0)) for s in sb)
    dzb = sb[-1]["p"]["z"] - p_after_r["z"]
    dir_b = sb[-1]["p"]["dir"]
    d_back = abs(angdiff(dir_b, 0)) if abs(dir_b) < 1 else abs(angdiff(dir_b, 0))
    check(f"[{tag}] 🕹 조이스틱 뒤로 — 카메라 휘둘림 0 · 뒤(+Z) 이동 · 캐릭터 카메라 쪽(≈0) — 180° 휙 꺾임 없이 완만",
          max_dh_b < 0.02 and dzb > 0.25 and abs(angdiff(dir_b, 0)) < 0.45,
          {"maxΔheading": round(max_dh_b, 4), "dz": round(dzb, 2), "dir": dir_b})

    # 드래그 회전 감도 (100px → 0.45rad = 기존 0.75의 60%)
    await pg.wait_for_timeout(300)
    stg = await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-tr3-stage'); const r = e.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }")
    y0 = await pg.evaluate("() => window.__ML_TRADING3D.getState().cam.yaw")
    h_before = await pg.evaluate("() => window.__ML_TRADING3D.getState().cam.heading")
    sx, sy = stg["x"] + stg["w"] * 0.5, stg["y"] + stg["h"] * 0.3
    await pg.mouse.move(sx, sy); await pg.mouse.down()
    await pg.mouse.move(sx + 100, sy, steps=10)
    await pg.mouse.up()
    await pg.wait_for_timeout(450)
    y1 = await pg.evaluate("() => window.__ML_TRADING3D.getState().cam.yaw")
    h_after = await pg.evaluate("() => window.__ML_TRADING3D.getState().cam.heading")
    dyaw = y1 - y0
    check(f"[{tag}] 🖐 터치 드래그 회전 감도 — 100px → {abs(dyaw):.3f}rad (≈0.45 = 기존 0.75의 60%) · 카메라 heading 도 같이 회전",
          -0.56 <= dyaw <= -0.34 and abs(angdiff(h_after - h_before, dyaw)) < 0.03,
          {"dyaw": round(dyaw, 4), "radPerPx": round(abs(dyaw) / 100, 5), "dHeading": round(h_after - h_before, 4)})

    # 드래그 후 조이스틱 앞으로 → 새 카메라 방향 기준으로 이동
    pA = await pg.evaluate("() => window.__ML_TRADING3D.getState().player")
    su = await push_joy(0, -1, n=10)
    pB = su[-1]["p"]
    mvx, mvz = pB["x"] - pA["x"], pB["z"] - pA["z"]
    mlen = math.hypot(mvx, mvz) or 1e-6
    fx, fz = math.sin(h_after), math.cos(h_after)
    dot = (mvx * fx + mvz * fz) / mlen
    check(f"[{tag}] 🕹 드래그로 카메라를 돌린 뒤 조이스틱 앞 — 이동 방향이 '현재 카메라 정면'과 일치(dot≥0.9)",
          dot >= 0.9 and mlen > 0.5, {"dot": round(dot, 3), "moved": round(mlen, 2), "heading": round(h_after, 3), "dir": pB["dir"]})

    # 카메라 추격 + 실내 클램프
    await pg.wait_for_timeout(1300)
    sf = await pg.evaluate("() => { const s = window.__ML_TRADING3D.getState(); return { cam: s.cam, p: s.player }; }")
    terr = math.hypot(sf["cam"]["tgt"][0] - sf["p"]["x"], sf["cam"]["tgt"][2] - sf["p"]["z"])
    cpos = sf["cam"]["pos"]
    clamp_ok = (cpos[0] >= -8.15 and cpos[2] >= -8.15 and 0.5 <= cpos[1] <= 4.3)
    check(f"[{tag}] 🎥 카메라 위치 추격 — 타깃이 캐릭터 XZ 와 일치(err<0.3) · 실내 클램프 유지",
          terr < 0.3 and clamp_ok, {"err": round(terr, 3), "camPos": cpos})

    # 🌃 창밖 뷰 보기
    await pg.evaluate("() => window.__ML_TRADING3D.setOutside(true)")
    for _ in range(30):
        await pg.wait_for_timeout(250)
        try:
            if await pg.evaluate("() => Math.abs(window.__ML_TRADING3D.getState().cam.tgt[2] + 8.2) < 0.35"):
                break
        except Exception:
            pass
    outside = await pg.evaluate("() => { const s = window.__ML_TRADING3D.getState(); return { outside: s.outside, cam: s.cam }; }")
    await pg.evaluate("() => window.__ML_TRADING3D.setOutside(false)")
    await pg.wait_for_timeout(900)
    outoff = await pg.evaluate("() => window.__ML_TRADING3D.getState().outside")
    check(f"[{tag}] 🌃 창밖 뷰 보기 — outside 고정 카메라(tgt z≈-8.2) → 복귀",
          outside["outside"] and abs(outside["cam"]["tgt"][2] + 8.2) < 0.4 and not outoff, {"tgt": outside["cam"]["tgt"]})

    # ══ ③ 길바닥 깡통촌 ══
    await pg.evaluate("() => window.__ML_SPACES.switchTo('street')")
    await pg.wait_for_function("() => { try { return window.__ML_STREET3D.getState().ready && window.__ML_STREET3D.getState().three; } catch (e) { return false; } }", timeout=30000)
    await pg.wait_for_timeout(1300)
    smeta = await pg.evaluate("""() => {
      const pane = document.querySelector('.w480-sp-pane.on');
      const acts = Array.from(pane.querySelectorAll('[data-st]')).map((b) => ({ k: b.getAttribute('data-st'), t: b.textContent.trim(), r: b.getBoundingClientRect() }));
      const btns = acts.filter((b) => b.k !== 'coingame');
      const rows = Array.from(new Set(btns.map((b) => Math.round(b.r.top))));
      const stage = pane.querySelector('.w480-pr-3d').getBoundingClientRect();
      const pr = pane.getBoundingClientRect();
      const outside = btns.filter((b) => b.r.left < pr.left - 1 || b.r.right > pr.right + 1 || b.r.width < 30);
      return { acts, rows: rows.length, n: btns.length, outside: outside.length, paneTxt: pane.innerText, overflow: document.documentElement.scrollWidth - innerWidth };
    }""")
    keys = [a["k"] for a in smeta["acts"]]
    check(f"[{tag}] 📦 길바닥 버튼 — `신문지 덮기`·`구걸하기` 있음 · `컵라면`/noodle 버튼 없음",
          "paper" in keys and "beg" in keys and "noodle" not in keys
          and any("신문지 덮기" in a["t"] for a in smeta["acts"]) and any("구걸하기" in a["t"] for a in smeta["acts"])
          and not any("컵라면" in a["t"] for a in smeta["acts"]) and "컵라면 불기" not in smeta["paneTxt"],
          {"keys": keys, "labels": [a["t"] for a in smeta["acts"]]})
    check(f"[{tag}] 📦 길바닥 390px 레이아웃 — 행동 6버튼이 3열×2줄 · 가로 넘침 0 · 잘린 버튼 0",
          smeta["n"] == 6 and smeta["rows"] == 2 and smeta["overflow"] <= 0 and smeta["outside"] == 0,
          {"n": smeta["n"], "rows": smeta["rows"], "overflow": smeta["overflow"], "outside": smeta["outside"]})

    await pg.evaluate("() => { const el = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); el.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(400)
    # 📰 신문지 덮기 → 눕기
    await pg.evaluate("() => { const b = document.querySelector('.w480-sp-pane.on [data-st=\"paper\"]'); b.click(); }")
    pose_p = None
    for _ in range(30):
        await pg.wait_for_timeout(80)
        pose_p = await pg.evaluate("() => { const s = window.__ML_STREET3D.getState(); return { pose: s.pose3d, act: s.act, bub: s.bub, paperAge: s.paperAge, p: s.player }; }")
        if pose_p["pose"] and pose_p["pose"]["lying"] and pose_p["pose"]["paperVisible"] and pose_p["pose"]["paperY"] <= 0.02:
            break
    # 오들오들 떨림 — bodyRotZ 진폭
    zs = []
    for _ in range(8):
        await pg.wait_for_timeout(90)
        z = await pg.evaluate("() => window.__ML_STREET3D.getState().pose3d.bodyRotZ")
        zs.append(z)
    shiver = (max(zs) - min(zs))
    check(f"[{tag}] 📰 신문지 덮기 — 길바닥에 눕기(lying·gRotX≈-1.57) · 신문지 이불 표시(paperY≈0) · 오들오들(bodyRotZ 진폭>0.004) · '춥다' 말풍선",
          pose_p["act"] == "paper" and pose_p["pose"]["lying"] and pose_p["pose"]["gRotX"] <= -1.45
          and pose_p["pose"]["paperVisible"] and pose_p["pose"]["paperY"] <= 0.02 and shiver > 0.004
          and ("춥다" in (pose_p["bub"] or "") or "cold" in (pose_p["bub"] or "") or "冷" in (pose_p["bub"] or "")),
          {"act": pose_p["act"], "pose": pose_p["pose"], "shiver": round(shiver, 4), "bub": pose_p["bub"]})
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(200)
    await pg.screenshot(path=os.path.join(OUT, f"v4118-{tag}-street-newspaper.png"))
    await pg.evaluate("() => { const el = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); el.scrollIntoView({ block: 'center' }); }")

    # 🙏 구걸하기 → 큰절
    await pg.evaluate("() => { const b = document.querySelector('.w480-sp-pane.on [data-st=\"beg\"]'); b.click(); }")
    bow = None
    for _ in range(50):
        await pg.wait_for_timeout(55)
        q = await pg.evaluate("() => { const s = window.__ML_STREET3D.getState(); return { pose: s.pose3d, act: s.act, bub: s.bub }; }")
        if q["pose"] and q["pose"]["bodyRotX"] > 1.2:
            bow = q
            break
    can_ys, can_zs = [], []
    if bow:
        for _ in range(6):
            await pg.evaluate("() => 0")
            c = await pg.evaluate("() => window.__ML_STREET3D.getState().pose3d")
            can_ys.append(c["begCanY"]); can_zs.append(c["begCanRotZ"])
            await pg.wait_for_timeout(60)
        await pg.screenshot(path=os.path.join(OUT, f"v4118-{tag}-street-beg-bow.png"))
    can_amp = (max(can_ys) - min(can_ys)) + (max(can_zs) - min(can_zs))
    check(f"[{tag}] 🙏 구걸하기 — 큰절(몸통 1.35rad·머리 숙임·팔 앞으로 뻗음) · 앞 깡통 짤랑짤랑(hop/rot 변동>0.02) · 말풍선",
          bow is not None and bow["act"] == "beg" and bow["pose"]["bodyRotX"] > 1.2 and bow["pose"]["headRotX"] > 0.4
          and bow["pose"]["armLx"] < -2.0 and bow["pose"]["begCanVisible"] and can_amp > 0.02,
          {"bow": bow, "canAmp": round(can_amp, 3)})
    # 잠시 일어났다 다시 절하는지
    rose = False
    for _ in range(45):
        await pg.wait_for_timeout(60)
        q = await pg.evaluate("() => window.__ML_STREET3D.getState()")
        if q["act"] == "beg" and q["pose3d"] and q["pose3d"]["bodyRotX"] < 0.45:
            rose = True
            break
    bowed2 = False
    if rose:
        for _ in range(45):
            await pg.wait_for_timeout(60)
            q = await pg.evaluate("() => window.__ML_STREET3D.getState()")
            if q["act"] == "beg" and q["pose3d"] and q["pose3d"]["bodyRotX"] > 1.1:
                bowed2 = True
                break
    check(f"[{tag}] 🙏 구걸하기 리듬 — 잠시 일어났다(몸통<0.45rad) 다시 큰절(>1.1rad)",
          rose and bowed2, {"rose": rose, "bowedAgain": bowed2})

    # 걷기 시작 → 동작 해제 + 자연스럽게 일어섬
    await pg.keyboard.down("KeyA")
    await pg.wait_for_timeout(600)
    await pg.keyboard.up("KeyA")
    await pg.wait_for_timeout(800)
    stand = await pg.evaluate("() => { const s = window.__ML_STREET3D.getState(); return { act: s.act, pose: s.pose3d, moving: s.player.moving }; }")
    check(f"[{tag}] 🚶 구걸 중 이동 — 동작 해제(act='') · 깡통 사라짐 · 서 있는 자세 복귀(bodyRotX<0.25 · gRotX≈0)",
          stand["act"] == "" and stand["pose"] and (not stand["pose"]["begCanVisible"]) and stand["pose"]["bodyRotX"] < 0.25 and abs(stand["pose"]["gRotX"]) < 0.05,
          stand)
    # 신문지 누운 뒤 걷기 → 일어섬 확인
    await pg.evaluate("() => { const b = document.querySelector('.w480-sp-pane.on [data-st=\"paper\"]'); b.click(); }")
    await pg.wait_for_timeout(700)
    await pg.keyboard.down("KeyD")
    await pg.wait_for_timeout(500)
    await pg.keyboard.up("KeyD")
    await pg.wait_for_timeout(800)
    stand2 = await pg.evaluate("() => { const s = window.__ML_STREET3D.getState(); return { act: s.act, pose: s.pose3d }; }")
    check(f"[{tag}] 📰 눕기 중 이동 — 동작 해제 · 신문지 이불 사라짐 · 일어서기(gRotX≈0)",
          stand2["act"] == "" and stand2["pose"] and (not stand2["pose"]["paperVisible"]) and abs(stand2["pose"]["gRotX"]) < 0.05,
          stand2)

    # ══ ④ ⛶ 전체화면 = 모바일 게임형 레이아웃 ══
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.wait_for_function("() => { try { return window.__ML_TRADING3D.getState().ready && window.__ML_TRADING3D.getState().three; } catch (e) { return false; } }", timeout=30000)
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => window.__ML_SPACES.setFull(true)")
    await pg.wait_for_timeout(1300)
    fs = await pg.evaluate("""() => {
      const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); const cs = getComputedStyle(e); return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), disp: cs.display }; };
      const pane = document.querySelector('.w480-sp-pane.on');
      const dock = pane.querySelector('.w480-fs-dock');
      return {
        H: innerHeight, W: innerWidth, fs: document.querySelector('.w480-sp-world').classList.contains('fs'),
        bar: r('.w480-sp-world.fs .w480-sp-bar'), stage: r('.w480-sp-pane.on .w480-pr-3d'), joy: r('.w480-sp-pane.on .w480-pr-joy'),
        dock: r('.w480-sp-pane.on .w480-fs-dock'), sheet: r('.w480-sp-pane.on .w480-fs-sheet'), tabs: r('.w480-sp-world.fs .w480-sp-tabs'),
        quickbar: r('.w480-sp-pane.on .w480-tr3-quickbar'),
        dockBtns: dock ? Array.from(dock.querySelectorAll('.w480-fs-dockbtn')).map((b) => b.textContent.trim()) : [],
        sheetOpen: pane.querySelector('.w480-fs-sheet') ? pane.querySelector('.w480-fs-sheet').classList.contains('on') : null,
        sheetDisp: pane.querySelector('.w480-fs-sheet') ? getComputedStyle(pane.querySelector('.w480-fs-sheet')).display : null,
        overflow: document.documentElement.scrollWidth - innerWidth,
      };
    }""")
    stage_ratio = fs["stage"]["h"] / fs["H"]
    joy = fs["joy"]; dock = fs["dock"]
    joy_in_thumb = (joy["y"] + joy["h"] / 2) > fs["H"] * 0.72 and (joy["x"] + joy["w"] / 2) < fs["W"] * 0.4 and (joy["y"] + joy["h"]) <= fs["H"]
    dock_joy_overlap = not (dock["x"] >= joy["x"] + joy["w"] or dock["x"] + dock["w"] <= joy["x"] or dock["y"] >= joy["y"] + joy["h"] or dock["y"] + dock["h"] <= joy["y"])
    check(f"[{tag}] ⛶ 전체화면 트레이딩룸 — 3D 무대가 화면 대부분({stage_ratio*100:.0f}% ≥65%) · 조이스틱이 화면 아래 엄지존 · 390px 넘침 0",
          fs["fs"] and stage_ratio >= 0.65 and joy_in_thumb and fs["overflow"] <= 0,
          {"stageH": fs["stage"]["h"], "H": fs["H"], "ratio": round(stage_ratio, 3), "joy": joy, "bar": fs["bar"]})
    check(f"[{tag}] ⛶ 전체화면 상단 바 컴팩트 — 장소 탭 숨김 · 상단 바 ≤ 110px",
          fs["tabs"]["disp"] == "none" and fs["bar"]["h"] <= 110, {"bar": fs["bar"], "tabs": fs["tabs"]})
    check(f"[{tag}] ⛶ 전체화면 하단 독 — [💬 말풍선][✨ 행동][🎮 미니게임] 3버튼 · 조이스틱과 겹침 0 · 시트 닫힌 상태",
          len(fs["dockBtns"]) == 3 and all(any(k in t for t in fs["dockBtns"]) for k in ("말풍선", "행동", "미니게임"))
          and not dock_joy_overlap and fs["dock"]["disp"] == "flex" and fs["sheetOpen"] is False and fs["sheetDisp"] == "none",
          {"btns": fs["dockBtns"], "dock": dock, "overlap": dock_joy_overlap})
    # 전체화면 썸네일(드로어 닫힌 깔끔한 상태 — 조이스틱이 엄지 아래쪽에 보인다)
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.screenshot(path=os.path.join(OUT, f"v4118-{tag}-tr-fullscreen-thumb.png"))
    # 드로어 열기/닫기
    await pg.click('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd="act"]')
    await pg.wait_for_timeout(500)
    sh_act = await pg.evaluate("""() => { const pane = document.querySelector('.w480-sp-pane.on'); const sh = pane.querySelector('.w480-fs-sheet'); const sec = pane.querySelector('.w480-fs-sec[data-fs-sec="act"]'); const btns = Array.from(sec.querySelectorAll('button')).filter((b) => b.offsetParent !== null).map((b) => b.textContent.trim()); const r = sh.getBoundingClientRect(); return { open: sh.classList.contains('on'), disp: getComputedStyle(sh).display, h: Math.round(r.height), visBtns: btns.length, sample: btns.slice(0, 4), aria: pane.querySelector('.w480-fs-dockbtn[data-fsd="act"]').getAttribute('aria-expanded') }; }""")
    check(f"[{tag}] ⛶ 드로어 [✨ 행동] 탭 — 시트 열림(행동 버튼 {sh_act['visBtns']}개 노출 · aria-expanded) · 무대 위로 올라옴",
          sh_act["open"] and sh_act["disp"] != "none" and sh_act["visBtns"] >= 4 and sh_act["aria"] == "true" and sh_act["h"] > 60, sh_act)
    await pg.click('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd="act"]')
    await pg.wait_for_timeout(300)
    sh_closed = await pg.evaluate("() => document.querySelector('.w480-sp-pane.on .w480-fs-sheet').classList.contains('on')")
    await pg.click('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd="say"]')
    await pg.wait_for_timeout(400)
    sh_say = await pg.evaluate("""() => { const pane = document.querySelector('.w480-sp-pane.on'); const sec = pane.querySelector('.w480-fs-sec[data-fs-sec="say"]'); const inp = sec.querySelector('.w480-sayinp'); const r = inp ? inp.getBoundingClientRect() : null; return { open: pane.querySelector('.w480-fs-sheet').classList.contains('on'), inpVis: !!inp && inp.offsetParent !== null && r.height > 20, quick: sec.querySelectorAll('.w480-sayquick button').length }; }""")
    check(f"[{tag}] ⛶ 드로어 [💬 말풍선] — 같은 버튼 다시 탭하면 닫힘 · 말풍선 입력·빠른 리액션 4개 노출",
          (not sh_closed) and sh_say["open"] and sh_say["inpVis"] and sh_say["quick"] == 4, {"openAfterToggle": sh_closed, "say": sh_say})
    await pg.click('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd="game"]')
    await pg.wait_for_timeout(400)
    sh_game = await pg.evaluate("""() => { const pane = document.querySelector('.w480-sp-pane.on'); const sec = pane.querySelector('.w480-fs-sec[data-fs-sec="game"]'); const b = sec.querySelector('.w480-actbtn'); return { open: pane.querySelector('.w480-fs-sheet').classList.contains('on'), has: !!b && b.offsetParent !== null, txt: b ? b.textContent.trim() : '' }; }""")
    check(f"[{tag}] ⛶ 드로어 [🎮 미니게임] — 미니게임 버튼 노출", sh_game["open"] and sh_game["has"], sh_game)
    await pg.click('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd="game"]')
    await pg.wait_for_timeout(250)

    # 전체화면 다른 공간(길바닥·예배당)
    other = {}
    for sp in ["street", "church"]:
        await pg.evaluate(f"() => window.__ML_SPACES.switchTo('{sp}')")
        await pg.wait_for_timeout(1500)
        m = await pg.evaluate("""() => {
          const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), disp: getComputedStyle(e).display }; };
          const pane = document.querySelector('.w480-sp-pane.on');
          const dock = pane.querySelector('.w480-fs-dock');
          return { H: innerHeight, W: innerWidth, stage: r('.w480-sp-pane.on .w480-pr-3d'), joy: r('.w480-sp-pane.on .w480-pr-joy'), dock: dock ? { ...r('.w480-sp-pane.on .w480-fs-dock'), btns: dock.querySelectorAll('.w480-fs-dockbtn').length } : null, overflow: document.documentElement.scrollWidth - innerWidth };
        }""")
        ratio = m["stage"]["h"] / m["H"]
        j = m["joy"]
        other[sp] = {"ratio": round(ratio, 3), "joyCenterY": round((j["y"] + j["h"] / 2) / m["H"], 3), "dock": m["dock"], "overflow": m["overflow"]}
        check(f"[{tag}] ⛶ 전체화면 '{sp}' — 3D 무대 {ratio*100:.0f}%(≥60%) · 조이스틱 엄지존(y {other[sp]['joyCenterY']}) · 독 3버튼 · 넘침 0",
              ratio >= 0.60 and other[sp]["joyCenterY"] > 0.72 and m["dock"] and m["dock"]["btns"] == 3 and m["overflow"] <= 0, other[sp])
    await pg.evaluate("() => window.__ML_SPACES.setFull(false)")
    await pg.wait_for_timeout(700)
    unfull = await pg.evaluate("""() => { const w = document.querySelector('.w480-sp-world'); const dock = document.querySelector('.w480-sp-pane.on .w480-fs-dock'); const sh = document.querySelector('.w480-sp-pane.on .w480-fs-sheet'); return { fs: w.classList.contains('fs'), dockDisp: dock ? getComputedStyle(dock).display : null, sheetOpen: sh.classList.contains('on'), sheetDisp: getComputedStyle(sh).display }; }""")
    check(f"[{tag}] ⛶ 전체화면 종료 — fs 해제 · 독 숨김 · 시트 닫고 하단 패널 복귀", (not unfull["fs"]) and unfull["dockDisp"] == "none" and unfull["sheetOpen"] is False and unfull["sheetDisp"] == "block", unfull)

    # ══ ⑤ 주말 KST 필터 ══
    wk = await pg.evaluate("""() => {
      const S = window.__ML_SPACES;
      const sun = Date.UTC(2026, 11, 20, 9, 0);     // 2026-12-20(일) 18:00 KST
      const sat = Date.UTC(2026, 11, 19, 0, 0);     // 2026-12-19(토) 09:00 KST
      const wed = Date.UTC(2026, 11, 16, 3, 0);     // 2026-12-16(수) 12:00 KST
      const mon = Date.UTC(2026, 11, 21, 0, 0);     // 2026-12-21(월) 09:00 KST
      const sample = ['외인들 밥 먹었어?', '아 월요일 오지마', '점심 제육'];
      const wkPool = S.npcSayPool(sample, sun);
      const wdPool = S.npcSayPool(sample, wed);
      return { now: S.isWeekendKST(), sun: S.isWeekendKST(sun), sat: S.isWeekendKST(sat), wed: S.isWeekendKST(wed), mon: S.isWeekendKST(mon),
               wkPool: wkPool, wdPool: wdPool, sameWd: JSON.stringify(wdPool) === JSON.stringify(sample),
               wkHasWeekend: wkPool.indexOf('월요일 갭상 제발') >= 0 || wkPool.indexOf('주말이라 코인만 보네') >= 0,
               wkNoWeekday: wkPool.indexOf('외인들 밥 먹었어?') < 0 && wkPool.indexOf('아 월요일 오지마') < 0 };
    }""")
    check(f"[{tag}] 🗓 isWeekendKST — 일(12/20)·토(12/19) true · 수(12/16)·월(12/21) false · 지금(일) true",
          wk["sun"] and wk["sat"] and (not wk["wed"]) and (not wk["mon"]) and wk["now"], wk)
    check(f"[{tag}] 🗓 npcSayPool — 주말엔 평일 전용 멘트 제외 + 주말 멘트 추가 · 평일은 원본 그대로",
          wk["sameWd"] and wk["wkHasWeekend"] and wk["wkNoWeekday"], {k: wk[k] for k in ("wkHasWeekend", "wkNoWeekday", "sameWd")})

    # ══ 마무리: 예외 0 · WebGL 컨텍스트 1개 · 넘침 0 ══
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.wait_for_timeout(1600)
    gl = await pg.evaluate("() => ({ ...window.__GL })")
    ovf = await pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    check(f"[{tag}] 공간 전환 후 WebGL 컨텍스트 누수 0 (live ≤ 1 · created {gl['created']} · lost {gl['lost']})",
          gl["live"] <= 1 and gl["lost"] >= 1, gl)
    check(f"[{tag}] JS 예외 0 · 390px 가로 넘침 0 · 4xx 리소스 0", len(errs) == 0 and ovf <= 0 and len(bad) == 0, {"errs": errs[:5], "overflow": ovf, "bad": bad[:3]})
    await ctx.close()


async def live_worker_checks():
    """워커 v1.9.17 + 지금(일요일 저녁 KST) 시드 기도가 주말 멘트인지 라이브 확인"""
    try:
        st, body = fetch(WORKER + "/health")
        h = json.loads(body)
        check(f"[live] 워커 헬스 — v {h.get('v')} (기대 1.9.17)", st == 200 and h.get("v") == "1.9.17", {"v": h.get("v"), "keys": h.get("keys")})
    except Exception as e:
        check("[live] 워커 헬스 조회", False, str(e))
    try:
        st, body = fetch(WORKER + "/prayer/list?clientId=verify-v4118")
        d = json.loads(body)
        items = d.get("items") or []
        seeds = [it for it in items if str(it.get("id", "")).startswith("ps")]
        weekday_bad = ["출근", "오후장", "개장", "장 마감하니까", "외인들", "기관들", "퇴근", "점심 제육 먹으러", "미장 열기 전에"] 
        badseeds = [it for it in seeds if any(k in str(it.get("text", "")) for k in weekday_bad)]
        # KST 주말(일요일) 오늘 시드 문구에 주말 감성 단어가 하나 이상 섞여 있는지
        wk_words = ["주말", "월요일", "코인", "치킨", "갭상", "일요일", "토요일", "가족", "낮잠", "숏/롱", "비트코인", "월요병", "미장"]
        wk_seed_n = sum(1 for it in seeds if any(w in str(it.get("text", "")) for w in wk_words))
        check(f"[live] 🗓 기도 시드(주말) — 시드 {len(seeds)}개 중 평일 장중 멘트 0 · 주말 감성 문구 {wk_seed_n}개",
              len(seeds) >= 3 and len(badseeds) == 0 and wk_seed_n >= 3,
              {"seeds": len(seeds), "bad": [b["text"] for b in badseeds][:4], "weekendish": wk_seed_n, "sample": [s["text"] for s in seeds[:6]]})
    except Exception as e:
        check("[live] 기도 시드 조회", False, str(e))


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    a = ap.parse_args()
    if not a.local and not a.live:
        a.local = True
    tags = []
    if a.local:
        httpd = serve(ROOT)
        tags.append(("local", f"http://127.0.0.1:{PORT}/"))
    if a.live:
        tags.append(("live", LIVE))
    if not a.skip_static and a.local:
        static_checks()
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        for tag, base in tags:
            await runtime(b, base, tag, tag == "live")
            if tag == "live":
                await live_worker_checks()
        await b.close()
    print("\n==== v4.11.8 검수 결과 ====")
    print(f"PASS {len(PASS)} · FAIL {len(FAIL)}")
    for f in FAIL:
        print("  FAIL:", f)
    rep = {"version": "4.11.8", "pass": len(PASS), "fail": len(FAIL), "failed": FAIL, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    for tag, _ in tags:
        with open(os.path.join(OUT, f"v4118-{tag}-report.json"), "w", encoding="utf-8") as fp:
            json.dump(rep, fp, ensure_ascii=False)
    raise SystemExit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

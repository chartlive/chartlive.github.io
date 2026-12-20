#!/usr/bin/env python3
"""v4.12.0 검수 —
① 🌍 전 7맵 GTA 3인칭 추격 카메라 통일 (트레이딩룸 v4.11.8 표준 → 예배당·법당·화성·한강·하와이·길바닥)
   · 조이스틱 좌/우/뒤로 밀어도 카메라 heading/yaw/camHead 휘둘림 0 · 캐릭터 완만 회전(5.5)
② 🔍 두 손가락 핀치줌(가까이 ~ 멀리 maxDist 26~34)·마우스 휠 · ⛰️ 위로 끌면 항공뷰(maxEl ≈ 81°)
   · 수직 피치와 거리(dist) 분리 — 트레이딩룸 천장(4.25) 클램프로 항공뷰 시 카메라가 끌려와 확대되던 버그 수정
   · 항공뷰에서도 avatar·방이 화면 안에 선명하게 보임(픽셀 분산·캔버스 내 투영)
③ 🗺️ 6개 맵 2× 확장 (예배당·법당·한강·하와이·길바닥·화성) — 외곽 마당·가로수·가로등·원경 실루엣
④ 🪙 길바닥 동전 줍기 결과 시 중복 흰색 토스트 제거 — 결과 바·[다시 시도] 버튼 가리지 않음
   · 📰 신문지 덮기(눕기)·🙏 구걸하기(큰절) 그대로 동작
⑤ 버전 4.12.0 · 공지사항 · sw 캐시 ml-v4.12.0 · ?v=4.12.0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4120.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4120.py --live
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

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8998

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

# 방별: (space key, 전역 3D 이름, 최대 줌아웃 거리, 스크린샷 파일 접미사, 드래그 횟수)
SPACES = [
    ("church", "PRAYER3D", 34.0, "chapel-aerial", 4),
    ("temple", "TEMPLE3D", 32.0, None, 4),
    ("trading", "TRADING3D", 26.0, None, 4),
    ("mars", "MARS3D", 32.0, "mars-wide", 4),
    ("hangang", "HANGANG3D", 33.0, "hanriver-wide", 4),
    ("hawaii", "HAWAII3D", 34.0, "hawaii-aerial", 4),
    ("street", "STREET3D", 30.0, "street-aerial", 4),
]

PINCH_JS = r"""
(args) => {
  const cvs = Array.from(document.querySelectorAll('.w480-sp-pane.on .w480-pr-cv'));
  const cv = cvs[0];
  if (!cv) return { err: 'no canvas', n: 0 };
  const r = cv.getBoundingClientRect();
  const cx = r.left + r.width / 2, cy = r.top + r.height * 0.42;
  const ev = (type, id, x, y) => cv.dispatchEvent(new PointerEvent(type, {
    pointerId: id, pointerType: 'touch', clientX: x, clientY: y, bubbles: true, cancelable: true, isPrimary: id === args.id1
  }));
  const fire = (type, d) => { ev(type, args.id1, cx - d, cy); ev(type, args.id2, cx + d, cy); };
  fire('pointerdown', args.d0);
  const steps = args.steps || 10;
  for (let i = 1; i <= steps; i++) fire('pointermove', args.d0 + (args.d1 - args.d0) * i / steps);
  fire('pointerup', args.d1);
  return { n: cvs.length, touchAction: getComputedStyle(cv).touchAction, vvScale: window.visualViewport ? window.visualViewport.scale : 1 };
}
"""

CANVAS_STATS_JS = r"""
() => {
  const cv = document.querySelector('.w480-sp-pane.on .w480-pr-cv');
  if (!cv) return null;
  const c2 = document.createElement('canvas'); c2.width = 96; c2.height = 96;
  const g = c2.getContext('2d');
  g.drawImage(cv, 0, 0, 96, 96);
  const d = g.getImageData(0, 0, 96, 96).data;
  const n = 96 * 96; let sum = 0, sum2 = 0, dark = 0;
  for (let i = 0; i < d.length; i += 4) {
    const l = d[i] * 0.3 + d[i + 1] * 0.6 + d[i + 2] * 0.1;
    sum += l; sum2 += l * l; if (l < 8) dark++;
  }
  const mean = sum / n, std = Math.sqrt(Math.max(0, sum2 / n - mean * mean));
  return { mean: Math.round(mean * 10) / 10, std: Math.round(std * 10) / 10, darkRatio: Math.round(dark / n * 100) / 100 };
}
"""


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:2600]) if detail != "" else ""))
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


def angdiff(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi


# ══════════════════════════ 정적 검사 (로컬 파일) ══════════════════════════
def static_checks():
    wid = read("v480_widgets.js")
    sw = read("sw.js")
    idx = read("index.html")
    app = read("app.js")
    rep = read("v483_report.js")
    about = read("about.html")
    man = read("manifest.json")

    check("버전 4.12.0 — v480_widgets VERSION · sw 캐시 ml-v4.12.0 · index/app/v483_report ?v=4.12.0",
          "const VERSION = '4.12.0';" in wid and "const VERSION = 'ml-v4.12.0';" in sw
          and 'v480_widgets.js?v=4.12.0' in idx and 'v480_widgets.css?v=4.12.0' in idx
          and "?v=4.11.9" not in idx and "?v=4.12.0" in about and "?v=4.11.9" not in about
          and "const VERSION = 'v4.12.0';" in app and "var VERSION = '4.12.0';" in rep
          and "?v=4.12.0" in man and "?v=4.11.9" not in man,
          {"wid": "const VERSION = '4.12.0';" in wid, "sw": "ml-v4.12.0" in sw, "idx": "?v=4.12.0" in idx and "?v=4.11.9" not in idx,
           "app": "v4.12.0" in app, "rep": "4.12.0" in rep})
    check("sw.js v4.12.0 주석 · 전 ?v= 쿼리 4.12.0 · 캐시 ml-v4.12.0",
          "* v4.12.0:" in sw and "전 ?v= 쿼리 4.12.0" in sw and "캐시 ml-v4.12.0" in sw)
    check("공지사항 최상단 v4.12.0(2026.12.20) · NOTICE_LATEST 4.12.0 · 4개국어 요약",
          "const NOTICE_LATEST = '4.12.0';" in wid
          and wid.index("ver: 'v4.12.0'") < wid.index("ver: 'v4.11.9'")
          and re.search(r"ver: 'v4\.12\.0', date: '2026\.12\.20'", wid) is not None
          and "🌍 전 7맵 GTA 팔로우캠 통일" in wid and "GTA follow cam across all 7 worlds" in wid
          and "7大世界统一GTA跟随镜头" in wid and "全7マップでGTA追従カメラを統一" in wid,
          re.search(r"ver: 'v4\.12\.0', date: '[^']+'", wid).group(0) if re.search(r"ver: 'v4\.12\.0'", wid) else None)

    # ── 카메라 표준 ──
    check("공용 GTA 추격캠 spGtaFollow — yawK 0.0045·pitchK 0.003 · minPolar 0.16(maxEl≈81°) · maxPolar 1.44(minEl≈0.13rad) · 피치/거리 분리",
          "function spGtaFollow(THREE, canvas, o)" in wid
          and "yawK: 0.0045, pitchK: 0.003" in wid
          and "minPolar: opt.minPolar !== undefined ? opt.minPolar : 0.16" in wid
          and "maxPolar: opt.maxPolar !== undefined ? opt.maxPolar : 1.44" in wid
          and "수직 드래그(피치)와 카메라 거리(dist)는 완전히 분리" in wid,
          {"fn": "function spGtaFollow(" in wid, "yawK": "yawK: 0.0045, pitchK: 0.003" in wid,
           "minPolar": "minPolar: opt.minPolar !== undefined ? opt.minPolar : 0.16" in wid})
    n_gta = wid.count("const gta = spGtaFollow(THREE, canvas,")
    check("전 7맵 통일 — 6개 방 spGtaFollow 적용(예배당·법당·화성·한강·하와이·길바닥) + 트레이딩룸 v4.11.8 추격캠 유지(핀치 최대 26 · minPolar 0.16)",
          n_gta == 6 and "minAbs: 3.0, maxAbs: 26, minPolar: 0.16, maxPolar: 1.46, yawK: 0.0045, pitchK: 0.003" in wid,
          {"n_gta": n_gta})
    check("조이스틱 — 6개 방 모두 getHeading 기준 이동(spJoyToWorld ix,iz head-π) · 캐릭터 회전 5.5 · old cyaw=getYaw 제거",
          wid.count("const head = (view && view.getHeading) ? view.getHeading()") >= 6
          and wid.count("head - Math.PI") >= 6
          and wid.count("dt * 5.5") >= 6 and "const cyaw = (view && view.getYaw) ? view.getYaw() : 0;" not in wid,
          {"getHeading": wid.count("? view.getHeading()"), "head-mpi": wid.count("head - Math.PI"), "turn55": wid.count("dt * 5.5")})

    # ── 트레이딩룸 실내 클램프 버그 수정 ──
    check("트레이딩룸 항공뷰 확대버그 수정 — y>4.25 천장 클램프 제거 · 지상(4.1m 미만)에서만 XZ 클램프 · 거리 유지",
          "camera.position.y > 4.25" not in wid and "camera.position.y < 4.1" in wid
          and "거리(dist)는 피치와 무관하게 사용자가 고른 값을 절대 유지한다" in wid)

    # ── 2× 확장 ──
    exp = {
        "chapel": "const CH_BOUNDS = { xMin: -11.0, xMax: 11.0, zMin: -6.35, zMax: 19.2 };",
        "temple": "const TP_BOUNDS = { xMin: -11.0, xMax: 11.0, zMin: -4.0, zMax: 18.5 };",
        "hangang": "const HG_BOUNDS = { xMin: -15.0, xMax: 15.0, zMin: -0.5, zMax: 8.2 };",
        "hawaii": "const HW_BOUNDS = { xMin: -13.0, xMax: 13.0, zMin: -0.6, zMax: 14.4 };",
        "street": "const ST_BOUNDS = { xMin: -12.0, xMax: 12.0, zMin: -1.6, zMax: 18.5 };",
        "mars": "const MARS_BOUNDS = { xMin: -8.8, xMax: 8.8, zMin: -5.8, zMax: 8.6 };",
    }
    bad_b = [k for k, v in exp.items() if v not in wid]
    check("6개 방 2× 확장 경계 — 예배당 22×25.5 · 법당 22×22.5 · 한강 30×8.7 · 하와이 26×15 · 길바닥 24×20.1 · 화성 17.6×14.4 (+트레이딩룸 17×17 유지)",
          not bad_b and "const CH_PEW_COLS = [{ cx: -8.3, key: '-2' }, { cx: -3.1, key: '-1' }, { cx: 3.1, key: '1' }, { cx: 8.3, key: '2' }];" in wid
          and "const CH_PEW_ROWS = [-3.2, -1.0, 1.2, 3.4, 5.6, 7.8, 10.0, 12.2, 14.4, 16.6];" in wid
          and "WL = 8.5" in wid, {"missing": bad_b})
    ext = ["2× 확장 예배당 외곽", "2× 확장 법당 외곽", "한강 강변공원", "2× 확장 하와이 해변 소품", "2× 확장 길바닥 깡통촌 외곽", "2× 확장 화성 기지 외곽"]
    miss_e = [k for k in ext if k not in wid]
    check("확장 외곽 — 마당·담장·가로등·가로수·원경 실루엣·하늘(항공뷰에서 검은 허공 방지) 6개 방 모두 추가",
          not miss_e and "요트 3척" in wid and "원경 산맥 실루엣" in wid, {"missing": miss_e})

    # ── 길바닥 동전 결과 토스트 제거 ──
    coin_block = wid[wid.index("function coinShowResult("):wid.index("function coinJudge(")] if "function coinShowResult(" in wid else ""
    check("길바닥 동전 줍기 결과 — 중복 흰색 토스트 제거(coinShowResult 안에 toast 0 · stCoinStar 토스트 삭제) · 결과 바·문구는 유지",
          coin_block != "" and "toast(" not in coin_block and "toast(T('stCoinStar'" not in wid
          and "coinRes.hidden = false" in coin_block and "say(T(key), 3.2)" in wid, {"toastInBlock": coin_block.count("toast(")})
    check("기존 기능 보존 — 신문지 덮기(data-st=\"paper\") · 구걸하기(data-st=\"beg\") · poseInfo · 미니게임 API",
          'data-st="paper"' in wid and 'data-st="beg"' in wid and "poseInfo() {" in wid
          and "paperG.visible" in wid and "begCanG.visible" in wid and "coinTapAt(v)" in wid)


# ══════════════════════════ 브라우저 런타임 검사 ══════════════════════════
async def open_ctx(b, base):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True,
                              is_mobile=True, user_agent=UA, locale="ko-KR")
    await ctx.add_init_script(GL_COUNT_JS)
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", lambda m: errs.append("console:" + m.text) if (m.type == "error" and not any(
        k in m.text for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR", "ERR_",
                              "THREE.WebGLProgram: Shader Error 0 - VALIDATE_STATUS false"))) else None)
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url) else None)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row') || !!document.querySelector('.home')", timeout=35000)
    return ctx, pg, errs, bad


async def goto_space(pg, key, gname, errs=None):
    await pg.evaluate("(s) => window.__ML_SPACES.switchTo(s)", key)
    try:
        await pg.wait_for_function(
            f"() => {{ try {{ const s = window.__ML_{gname}.getState(); return !!(s && s.ready && s.three); }} catch (e) {{ return false; }} }}",
            timeout=60000, polling=250)
    except Exception:
        diag = await pg.evaluate(f"() => {{ try {{ const s = window.__ML_{gname}.getState(); const gl = window.__GL ? {{ created: window.__GL.created, live: window.__GL.live, lost: window.__GL.lost }} : null; return {{ ready: s.ready, three: s.three, mode: s.mode, gl: gl, cur: window.__ML_SPACES.getState().space }}; }} catch (e) {{ return String(e); }} }}")
        print("DEBUG goto_space timeout", key, diag, "errs:", (errs or [])[-6:])
        raise
    await pg.wait_for_timeout(800)


async def cam_of(pg, gname):
    return await pg.evaluate(
        f"() => {{ try {{ const v = window.__ML_{gname}; const c = v.getCam ? v.getCam() : null; let info = (c && c.pos) ? c : null; if (!info) {{ try {{ const s = v.getState(); if (s && s.cam && s.cam.pos) info = s.cam; }} catch (_) {{}} }} return {{ cam: c, info: info }}; }} catch (e) {{ return {{ err: String(e) }}; }} }}")


async def get_cam(pg, gname):
    return (await cam_of(pg, gname)).get("cam") or {}


async def wait_cam(pg, gname, expr, timeout=12000):
    try:
        await pg.wait_for_function(
            f"() => {{ try {{ const c = window.__ML_{gname}.getCam(); return !!(c && ({expr})); }} catch (e) {{ return false; }} }}",
            timeout=timeout, polling=250)
        return True
    except Exception:
        return False


async def stage_rect(pg):
    return await pg.evaluate("""() => {
      const cv = document.querySelector('.w480-sp-pane.on .w480-pr-cv');
      if (!cv) return null;
      cv.scrollIntoView({ block: 'center' });
      const r = cv.getBoundingClientRect();
      return { x: r.x, y: r.y, w: r.width, h: r.height };
    }""")


DRAG_JS = r"""
(args) => {
  const cv = document.querySelector('.w480-sp-pane.on .w480-pr-cv');
  if (!cv) return { ok: false, why: 'no canvas' };
  const r = cv.getBoundingClientRect();
  const cx = r.left + r.width * 0.5;
  const y0 = r.top + r.height * (args.fy0 !== undefined ? args.fy0 : 0.18);
  const y1 = Math.max(r.top + 2, Math.min(r.top + r.height - 2, y0 + args.dy));
  const hit = document.elementFromPoint(cx, y0);
  const ev = (type, y) => cv.dispatchEvent(new PointerEvent(type, {
    pointerId: args.pid, pointerType: 'touch', clientX: cx, clientY: y, bubbles: true, cancelable: true, isPrimary: true
  }));
  for (let s = 0; s < args.strokes; s++) {
    ev('pointerdown', y0);
    const steps = 8;
    for (let i = 1; i <= steps; i++) ev('pointermove', y0 + (y1 - y0) * i / steps);
    ev('pointerup', y1);
  }
  return { ok: true, rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)], hit: { canvas: hit === cv, tag: hit ? (hit.tagName + '.' + String(hit.className || '').slice(0, 30)) : 'none' }, y0: Math.round(y0), y1: Math.round(y1) };
}
"""


async def drag_down(pg, strokes=4, dist=120, pid=21):
    """캔버스 위에서 한 손가락(터치 포인터 이벤트)으로 아래로 끌어 피치를 누적한다."""
    await stage_rect(pg)
    await pg.wait_for_timeout(100)
    await stage_rect(pg)
    await pg.wait_for_timeout(60)
    return await pg.evaluate(DRAG_JS, {"dy": dist, "strokes": strokes, "pid": pid})


async def drag_vertical(pg, dy, strokes=1, fy0=0.8, pid=22):
    await stage_rect(pg)
    await pg.wait_for_timeout(80)
    return await pg.evaluate(DRAG_JS, {"dy": dy, "strokes": strokes, "pid": pid, "fy0": fy0})


async def shot(pg, path, tries=4):
    for _ in range(tries):
        try:
            await pg.screenshot(path=path, timeout=15000)
            return True
        except Exception:
            await pg.wait_for_timeout(800)
    return False


async def pinch_js(pg, d0, d1, id1=11, id2=12):
    return await pg.evaluate(PINCH_JS, {"d0": d0, "d1": d1, "id1": id1, "id2": id2, "steps": 10})


async def avatar_projected(pg, gname):
    return await pg.evaluate("""(gname) => {
      const v = window['__ML_' + gname];
      const s = v.getState();
      const p = s.player || {};
      const pr = v.project ? v.project(p.x, 1.15, p.z) : null;
      const cv = document.querySelector('.w480-sp-pane.on .w480-pr-cv');
      const r = cv ? cv.getBoundingClientRect() : null;
      let inside = false;
      if (pr && r) inside = pr.visible && pr.x >= 4 && pr.x <= r.width - 4 && pr.y >= 4 && pr.y <= r.height - 4;
      return { pr: pr ? { x: Math.round(pr.x), y: Math.round(pr.y), visible: !!pr.visible } : null, inside: inside, cw: r ? Math.round(r.width) : 0, ch: r ? Math.round(r.height) : 0, px: p.x, pz: p.z };
    }""", gname)


async def pinch_then_aerial(pg, gname, maxd, strokes=4, pinch_out=True):
    """카메라 리셋 → (핀치 줌아웃) → 아래로 드래그 항공뷰. 측정값 반환."""
    await pg.evaluate(f"() => {{ try {{ window.__ML_{gname}.camReset(); }} catch (_) {{}} }}")
    await pg.wait_for_timeout(350)
    await stage_rect(pg)
    await pg.wait_for_timeout(60)
    c0 = await get_cam(pg, gname)
    pr = {}
    if pinch_out:
        pr = await pinch_js(pg, 90, 22)
        await wait_cam(pg, gname, f"c.zoom >= 3.4 || c.dist >= {maxd} * 0.9", 14000)
        await pg.wait_for_timeout(220)
    cP = await get_cam(pg, gname)
    di = await drag_down(pg, strokes=strokes, dist=120)
    okw = await wait_cam(pg, gname, "c.el >= 1.3" if strokes >= 4 else "c.el >= 1.0", 5000)
    if not okw:
        # 헤드리스 소프트웨어 GL 환경에서 입력이 한 번 빠지는 경우 대비 1회 재시도
        di2 = await drag_down(pg, strokes=strokes, dist=120)
        await wait_cam(pg, gname, "c.el >= 1.3" if strokes >= 4 else "c.el >= 1.0", 5000)
        di = {"first": di, "retry": di2}
    await pg.wait_for_timeout(250)
    cA = await get_cam(pg, gname)
    infoA = (await cam_of(pg, gname)).get("info") or {}
    av = await avatar_projected(pg, gname)
    for _ in range(3):
        if av.get("inside"):
            break
        await pg.wait_for_timeout(500)
        av = await avatar_projected(pg, gname)
    cs = await pg.evaluate(CANVAS_STATS_JS) or {}
    for _ in range(3):
        if (cs.get("std") or 0) > 1:
            break
        await pg.wait_for_timeout(700)
        cs = await pg.evaluate(CANVAS_STATS_JS) or {}
    return {"c0": c0, "pr": pr, "cP": cP, "cA": cA, "infoA": infoA, "av": av, "cs": cs, "di": di}


async def boot(pg, base):
    """앱 첫 진입 — 홈 로드 → [더보기] 탭 → 공간 월드 마운트 → 맑음 날씨."""
    await pg.goto(base, wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row') || !!document.querySelector('.home')", timeout=35000)
    await pg.wait_for_timeout(1500)
    await pg.click('#tabbar button[data-nav="extra"]', timeout=9000)
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=30000)
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { try { window.__ML_SPACES.setWeatherPref('clear'); } catch (_) {} }")


async def runtime(p, base, tag, is_live, spaces=None):
    spaces = spaces or SPACES
    room_rows, zoom_rows, shot_rows, gl_rows, ovf_rows = [], [], [], [], []
    ok_rooms = ok_joy = ok_gest = True
    shot_paths = {}
    all_errs, all_bad = [], []
    vflag = None
    exp_shots = sum(1 for x in spaces if x[3])

    # 방마다 새 브라우저 컨텍스트(새 렌더러 = 새 WebGL 컨텍스트 예산)로 들어간다.
    # (한 페이지에서 방을 계속 옮기며 forceContextLoss 를 6번 넘게 하면 Chrome 이 'Web page caused context loss and was blocked'
    #  로 새 컨텍스트 생성을 잠시 막아 다음 방이 2D 폴백이 될 수 있음 — v4.11.7 컨텍스트 수명 관리의 Chrome 한도)
    for key, gname, maxd, shot_suffix, strokes in spaces:
        print(f"  .. room {key} @ {time.time()-T0:.1f}s", flush=True)
        # 방마다 새 브라우저(새 GPU 프로세스·새 컨텍스트 예산) — 헤드리스 SwiftShader 메모리 누적으로 인한 GL 컨텍스트 유실 방지
        bb = await p.chromium.launch(headless=True, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        ctx, pg, errs, bad = await open_ctx(bb, base)
        await boot(pg, base)
        if vflag is None:
            vflag = await pg.evaluate("() => ({ v12: document.documentElement.innerHTML.indexOf('?v=4.12.0') >= 0, v11: document.documentElement.innerHTML.indexOf('?v=4.11.9') >= 0, notice: window.__ML_SPACES.getState().notice })")
            check(f"[{tag}] 페이지가 ?v=4.12.0 리소스로 로드 · 공지 최신 4.12.0",
                  vflag["v12"] and not vflag["v11"] and vflag["notice"]["latest"] == "4.12.0", vflag)
        await goto_space(pg, key, gname, errs)
        await pg.wait_for_timeout(100)
        st = await pg.evaluate(f"() => {{ const s = window.__ML_{gname}.getState(); return {{ ready: s.ready, three: s.three, mode: s.mode, gl: {{ ...window.__GL }} }}; }}")
        c0 = await get_cam(pg, gname)
        ok = bool(st["ready"] and st["three"] and st["mode"] == "webgl" and st["gl"]["live"] <= 1 and st["gl"]["live"] >= 1
                  and c0.get("dist") is not None and c0.get("el") is not None)
        ok_rooms = ok_rooms and ok
        room_rows.append({"sp": key, "ready": st["ready"], "three": st["three"], "live": st["gl"]["live"], "dist": c0.get("dist"), "el": c0.get("el")})

        # ══ 조이스틱 좌/우/뒤 — 카메라 휘둘림 0 ══
        jb = await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-pr-joy'); e.scrollIntoView({ block: 'center' }); const r = e.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }")
        await pg.wait_for_timeout(200)
        jb = await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-pr-joy'); const r = e.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }")
        cx, cy = jb["x"] + jb["w"] / 2, jb["y"] + jb["h"] / 2
        jc0 = await get_cam(pg, gname)
        p0 = await pg.evaluate(f"() => window.__ML_{gname}.getState().player")
        h0 = jc0.get("heading", 0)
        jy0 = jc0.get("yaw", 0); jch0 = jc0.get("camHead", 0)

        async def push(dx, dy, n=9, ms=100):
            await pg.mouse.move(cx, cy); await pg.mouse.down()
            await pg.mouse.move(cx + dx * jb["w"] * 0.42, cy + dy * jb["h"] * 0.42, steps=3)
            base = p0
            raws = []
            for i in range(n):
                await pg.wait_for_timeout(ms)
                raws.append(await cam_of(pg, gname))
                if i >= 2 and (i % 2 == 0):
                    pc = await pg.evaluate(f"() => window.__ML_{gname}.getState().player")
                    if abs(pc["x"] - base["x"]) + abs(pc["z"] - base["z"]) > 0.45:
                        break
            await pg.mouse.up(); await pg.wait_for_timeout(120)
            return raws

        res = {}; badc = []
        for name, dx, dy in (("left", -1, 0), ("right", 1, 0), ("back", 0, 1)):
            raws = []
            p1 = p0
            for attempt in range(3):
                raws += await push(dx, dy)
                p1 = await pg.evaluate(f"() => window.__ML_{gname}.getState().player")
                if abs(p1["x"] - p0["x"]) + abs(p1["z"] - p0["z"]) > 0.15:
                    break
            smp = [r.get("cam") or {} for r in raws]
            badc += [r.get("err") for r in raws if r.get("err")][:2]
            if not any("heading" in s for s in smp):
                res[name] = {"dh": 9.99, "dyaw": 9.99, "dch": 9.99, "dx": 0, "dz": 0, "noCam": len(smp), "raw0": str(raws[0])[:120]}
                continue
            dh = max(abs(angdiff(s["heading"], h0)) for s in smp if "heading" in s)
            dyaw = max(abs(s["yaw"] - jy0) for s in smp if "yaw" in s)
            dch = max(abs(s["camHead"] - jch0) for s in smp if "camHead" in s)
            res[name] = {"dh": round(dh, 4), "dyaw": round(dyaw, 4), "dch": round(dch, 4), "dx": round(p1["x"] - p0["x"], 2), "dz": round(p1["z"] - p0["z"], 2)}
            p0 = p1
        if badc:
            res["badCam"] = badc
        okj = (res["left"]["dh"] < 0.02 and res["right"]["dh"] < 0.02 and res["back"]["dh"] < 0.02
               and res["left"]["dyaw"] < 0.02 and res["right"]["dyaw"] < 0.02 and res["back"]["dyaw"] < 0.02
               and res["left"]["dx"] < -0.2 and res["right"]["dx"] > 0.2 and res["back"]["dz"] > 0.15)
        ok_joy = ok_joy and okj
        room_rows[-1].update({"joyDh": max(res[s]["dh"] for s in ("left", "right", "back")), "joyOk": okj, "joy": res})

        # ══ 트레이딩룸 전용(사용자 실폰 버그) — 핀치 없이 아래로만 드래그 ══
        if key == "trading":
            g2 = await pinch_then_aerial(pg, "TRADING3D", maxd, strokes=4, pinch_out=False)
            c0t, cAt, iAt, avt, cst = g2["c0"], g2["cA"], g2["infoA"], g2["av"], g2["cs"]
            d0t, dAt = c0t.get("dist") or 0, cAt.get("dist") or 0
            posA = iAt.get("pos") or [0, 0, 0]; tgtA = iAt.get("tgt") or [0, 0, 0]
            pnow = await pg.evaluate("() => window.__ML_TRADING3D.getState().player")
            ratio = abs(dAt - d0t) / max(0.001, d0t)
            tgt_err = math.hypot(tgtA[0] - pnow["x"], tgtA[2] - pnow["z"])
            ok_t = (cAt.get("el") or 0) >= 1.22 and ratio <= 0.05 and posA[1] > 4.25 and tgt_err < 0.6 and avt["inside"] \
                and (cst.get("std") or 0) >= 6 and (cst.get("darkRatio") if cst.get("darkRatio") is not None else 1) <= 0.85
            check(f"[{tag}] 🏰 트레이딩룸 항공뷰 버그픽스 — 핀치 없이 아래로만 끌어도 dist 유지({round(d0t,2)}→{round(dAt,2)} · Δ{ratio*100:.1f}% ≤ 5%) · 카메라 y {posA[1]}m > 4.25m 천장 위로 통과 · el {cAt.get('el')}rad · 아바타·방 화면 안",
                  ok_t, {"el0": c0t.get("el"), "elA": cAt.get("el"), "pitch": cAt.get("pitch"), "dist0": d0t, "distA": dAt, "camY": posA[1], "tgtErr": round(tgt_err, 2),
                         "avatarIn": avt["inside"], "std": cst.get("std"), "dark": cst.get("darkRatio"), "pos": posA, "tgt": tgtA})
            await pg.evaluate("() => window.__ML_TRADING3D.camReset()")
            await pg.wait_for_timeout(300)

        # ══ 핀치 줌아웃 + 아래로 드래그 항공뷰 (스크린샷 대상 5개 방은 전체화면에서 한 번에 측정+촬영) ══
        if shot_suffix:
            await pg.evaluate("() => window.__ML_SPACES.setFull(true)")
            await pg.wait_for_timeout(450)
        g = await pinch_then_aerial(pg, gname, maxd, strokes=strokes)
        c0g, cP, cA, pr, av, cs = g["c0"], g["cP"], g["cA"], g["pr"], g["av"], g["cs"]
        dist0, distP, distA = c0g.get("dist") or 0, cP.get("dist") or 0, cA.get("dist") or 0
        zoomP, elA = cP.get("zoom") or 0, cA.get("el") or 0
        zoom_ok = (dist0 > 0 and distP > dist0 * 1.45 and distP >= maxd * 0.72 and zoomP > 1.4
                   and pr.get("vvScale", 1) == 1 and pr.get("touchAction") == "none")
        dist_keep = distP > 0 and distA >= distP * 0.92 and abs(distA - distP) / distP <= 0.15
        aerial_ok = elA >= 1.22 and dist_keep and av["inside"] and (cs.get("std") or 0) >= 6 and (cs.get("darkRatio") if cs.get("darkRatio") is not None else 1) <= 0.85
        ok_gest = ok_gest and zoom_ok and aerial_ok
        zr = {"sp": key, "d0": round(dist0, 2), "dPinch": round(distP, 2), "zoom": round(zoomP, 2), "zoomA": round(cA.get("zoom") or 0, 2), "maxDist": maxd, "el": round(elA, 3),
              "dAfter": round(distA, 2), "keep": dist_keep, "av": av["inside"], "avp": av.get("pr"), "avwh": [av.get("cw"), av.get("ch")], "std": cs.get("std"), "dark": cs.get("darkRatio"),
              "vv": pr.get("vvScale"), "zOk": zoom_ok, "aOk": aerial_ok, "retry": isinstance(g.get("di"), dict) and "retry" in (g.get("di") or {})}
        zoom_rows.append(zr)

        # ══ 스크린샷 (전체화면 항공뷰/와이드) ══
        if shot_suffix:
            if key == "hangang":
                # 한강은 항공뷰 검증 후 한 번 위로 끌어 올려 강변·다리·공원이 함께 보이는 와이드 뷰로
                await drag_vertical(pg, -90, strokes=1, fy0=0.8)
                await pg.wait_for_timeout(500)
            csS = await get_cam(pg, gname)
            ovl = await pg.evaluate("() => { const el = document.querySelector('.w480-sp-pane.on .w480-gl-lost'); return !!(el && !el.hidden); }")
            name = f"v4120-{tag}-{shot_suffix}.png"
            pth = os.path.join(OUT, name)
            okshot = await shot(pg, pth)
            ovl2 = await pg.evaluate("() => { const el = document.querySelector('.w480-sp-pane.on .w480-gl-lost'); return !!(el && !el.hidden); }")
            shot_paths[key] = {"path": pth, "el": round(csS.get("el") or 0, 2), "dist": round(csS.get("dist") or 0, 1), "overlay": bool(ovl or ovl2), "shot": okshot}
            await pg.evaluate("() => window.__ML_SPACES.setFull(false)")
            await pg.wait_for_timeout(350)

        # ══ 길바닥 전용 기능 ══
        if key == "street":
            await pg.evaluate("() => window.__ML_STREET3D.camReset()")
            await pg.wait_for_timeout(300)
            await pg.click('.w480-sp-pane.on [data-st="paper"]')
            ppp = None
            for _ in range(24):
                await pg.wait_for_timeout(130)
                ppp = await pg.evaluate("() => { const s = window.__ML_STREET3D.getState(); return { act: s.act, pose: s.pose3d }; }")
                if ppp["pose"] and ppp["pose"]["lying"] and ppp["pose"]["paperVisible"] and ppp["pose"]["paperY"] <= 0.05:
                    break
            pp = ppp or {}
            po = pp.get("pose") or {}
            check(f"[{tag}] 📰 길바닥 신문지 덮기 — 바닥에 눕기(rotation.x {po.get('gRotX')}≈-π/2 · 신문지 이불 보임 paperY {po.get('paperY')}) 동작 유지",
                  pp.get("act") == "paper" and bool(po.get("paperVisible")) and bool(po.get("lying")) and (po.get("gRotX") or 0) <= -1.45,
                  {"act": pp.get("act"), "gRotX": po.get("gRotX"), "paper": po.get("paperVisible"), "lying": po.get("lying"), "paperY": po.get("paperY")})

            await pg.click('.w480-sp-pane.on [data-st="beg"]')
            bow_max = 0.0; can_on = False; beg_act = ""; can_ys = []
            for _ in range(30):
                await pg.wait_for_timeout(120)
                q = await pg.evaluate("() => { const s = window.__ML_STREET3D.getState(); return { act: s.act, pose: s.pose3d }; }")
                po2 = q.get("pose") or {}
                beg_act = q.get("act"); bow_max = max(bow_max, po2.get("bodyRotX") or 0); can_on = can_on or bool(po2.get("begCanVisible"))
                if po2.get("begCanVisible"):
                    can_ys.append(po2.get("begCanY") or 0)
                if bow_max > 0.9 and can_on and len(can_ys) >= 2:
                    break
            can_amp = (max(can_ys) - min(can_ys)) if can_ys else 0
            check(f"[{tag}] 🙏 길바닥 구걸하기 — 큰절(bodyRotX 최대 {bow_max:.2f}rad) + 앞 찍통 짤랑(진폭 {can_amp:.3f}) 동작 유지",
                  beg_act == "beg" and bow_max > 0.8 and can_on and can_amp > 0.005,
                  {"act": beg_act, "bowMax": round(bow_max, 2), "can": can_on, "canAmp": round(can_amp, 3)})

            await pg.evaluate("() => window.__ML_STREET3D.openCoinGame()")
            await pg.wait_for_function("() => window.__ML_STREET3D.coinState().running", timeout=6000)
            stc = None
            for _ in range(160):
                stc = await pg.evaluate("() => { const s = window.__ML_STREET3D.coinState(); if (s.running && !s.done && s.x >= 0) window.__ML_STREET3D.coinTapAt(0); return window.__ML_STREET3D.coinState(); }")
                if stc["done"]:
                    break
                await pg.wait_for_timeout(90)
            await pg.wait_for_timeout(550)
            coil = await pg.evaluate("""() => {
              const pane = document.querySelector('.w480-sp-pane.on');
              const coin = pane.querySelector('.w480-coin'); const res = pane.querySelector('.w480-coin-res'); const rb = res ? res.querySelector('b') : null;
              const again = coin.querySelector('.w480-coin-again');
              const vis = (el) => { if (!el) return false; const cs = getComputedStyle(el); const r = el.getBoundingClientRect(); return cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0.05 && r.width > 0 && r.height > 0; };
              const R = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), b: Math.round(r.bottom) }; };
              const appToast = document.querySelector('#toast'); const modToast = Array.from(document.querySelectorAll('.w480-toast')).find(vis);
              const toastOn = ((appToast && (appToast.classList.contains('on') || vis(appToast)) && (appToast.textContent || '').includes('동전')) ? appToast : null) || modToast || null;
              let againHit = null;
              if (again) { try { again.scrollIntoView({ block: 'center', inline: 'center' }); } catch (_) {} }
              if (again) { const r = again.getBoundingClientRect(); const el = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); againHit = !!el && (again === el || again.contains(el)); }
              return { isResult: coin.classList.contains('is-result'), hidden: coin.hidden, resVis: vis(res), txt: rb ? rb.textContent.trim() : '',
                toastOn: !!toastOn, toastTxt: toastOn ? (toastOn.textContent || '').trim().slice(0, 40) : '', toastRect: toastOn ? R(toastOn) : null,
                againHit: againHit, againRect: again ? R(again) : null, overflow: document.documentElement.scrollWidth - innerWidth };
            }""")
            check(f"[{tag}] 🪙 길바닥 동전 줍기 결과 — 결과 바(문구·[다시 시도])만 보이고 중복 흰색 토스트 0 · [다시 시도] 버튼 가려지지 않음",
                  bool(stc and stc["done"] and coil["isResult"] and coil["resVis"] and "동전" in coil["txt"] and (not coil["toastOn"]) and coil["againHit"] and coil["overflow"] <= 0),
                  {"st": {"done": stc["done"] if stc else None, "result": stc.get("result") if stc else None}, "isResult": coil["isResult"], "resVis": coil["resVis"], "txt": coil["txt"],
                   "toastOn": coil["toastOn"], "toastTxt": coil["toastTxt"], "againHit": coil["againHit"]})
            await pg.evaluate("() => { try { window.__ML_STREET3D.quitCoinGame(); } catch (_) {} }")
            await pg.wait_for_timeout(250)

        await pg.evaluate(f"() => {{ try {{ window.__ML_{gname}.camReset(); }} catch (_) {{}} }}")
        await pg.wait_for_timeout(150)
        # 방별 컨텍스트 마무리 — 이 페이지의 WebGL 컨텍스트 누수·넘침·예외 기록 후 닫기
        gl = await pg.evaluate("() => ({ created: window.__GL.created, live: window.__GL.live, lost: window.__GL.lost })")
        ovf = await pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")
        gl_rows.append({"sp": key, **gl, "ovf": ovf})
        ovf_rows.append(ovf)
        all_errs += [f"[{key}] {e}" for e in errs]
        all_bad += bad
        await ctx.close()
        try:
            await bb.close()
        except Exception:
            pass

    # ══ 종합 판정 ══
    check(f"[{tag}] 7개 방 전환 — 방마다 3D WebGL ready · live WebGL 컨텍스트 1 유지 (방별 새 페이지로 검사 · {len(spaces)}방)", ok_rooms, room_rows)
    check(f"[{tag}] 🕹 7개 방 조이스틱 좌/우/뒤 — 카메라 heading Δ 0(휘둘림 0) · 이동 좌우뒤 정상", ok_joy,
          [{k: v for k, v in r.items() if k in ("sp", "joyDh", "joyOk", "joy")} for r in room_rows])
    check(f"[{tag}] 🔍⛰️ 7맵 두 손가락 핀치 줌아웃(최대 거리 26~34 도달 · 페이지 확대 아님) + 아래로 끌면 항공뷰(el ≥ 1.22rad) · 드래그 중 거리 유지 · avatar 화면 안", ok_gest, zoom_rows)

    # 스크린샷 품질
    qok = True
    for key, sp in shot_paths.items():
        if not sp.get("shot"):
            qok = False
            shot_rows.append({"sp": key, "file": os.path.basename(sp["path"]), "shot": False, "ok": False})
            continue
        im = Image.open(sp["path"]).convert("RGB")
        g2 = im.resize((64, 138)).convert("L")
        px = list(g2.getdata())
        mean = sum(px) / len(px)
        std = (sum((v - mean) ** 2 for v in px) / len(px)) ** 0.5
        dark = sum(1 for v in px if v < 6) / len(px)
        ok = std >= 12 and dark <= 0.55 and (not sp.get("overlay")) and bool(sp.get("shot"))
        qok = qok and ok
        shot_rows.append({"sp": key, "file": os.path.basename(sp["path"]), "mean": round(mean, 1), "std": round(std, 1), "dark": round(dark, 2), "overlay": sp.get("overlay"), "shot": sp.get("shot"), "el": sp["el"], "dist": sp["dist"], "ok": ok})
    check(f"[{tag}] 📸 항공뷰/와이드 스크린샷 {exp_shots}종 — 화면이 검게 비지 않고(GL-lost 안내 오버레이 없음) 색·구조가 살아 있음(표준편차 ≥ 12)",
          qok and len(shot_paths) == exp_shots, shot_rows)

    # 마무리: 예외 0 · WebGL 누수 0 · 넘침 0
    check(f"[{tag}] WebGL 컨텍스트 누수 0 — 7개 방 모두 live ≤ 1 (방별 created/lost: {[(r['sp'], r['created'], r['live'], r['lost']) for r in gl_rows]})",
          all(r["live"] <= 1 for r in gl_rows), gl_rows)
    check(f"[{tag}] JS 예외 0 · 390px 가로 넘침 0 · 4xx 리소스 0", len(all_errs) == 0 and all(o <= 0 for o in ovf_rows) and len(all_bad) == 0,
          {"errs": all_errs[:5], "overflow": ovf_rows, "bad": all_bad[:3]})
    return shot_paths


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--rooms", default="")
    a = ap.parse_args()
    if not a.local and not a.live:
        a.local = True
    spaces = SPACES
    if a.rooms:
        keys = set(x.strip() for x in a.rooms.split(",") if x.strip())
        spaces = [s for s in SPACES if s[0] in keys]
    tags = []
    if a.local:
        httpd = serve(ROOT)
        tags.append(("local", f"http://127.0.0.1:{PORT}/"))
    if a.live:
        tags.append(("live", LIVE))
    if not a.skip_static and a.local:
        static_checks()
    async with async_playwright() as p:
        for tag, base in tags:
            await runtime(p, base, tag, tag == "live", spaces)
    print("\n==== v4.12.0 검수 결과 ====")
    print(f"PASS {len(PASS)} · FAIL {len(FAIL)}")
    for f in FAIL:
        print("  FAIL:", f)
    rep = {"version": "4.12.0", "pass": len(PASS), "fail": len(FAIL), "failed": FAIL, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    for tag, _ in tags:
        with open(os.path.join(OUT, f"v4120-{tag}-report.json"), "w", encoding="utf-8") as fp:
            json.dump(rep, fp, ensure_ascii=False)
    raise SystemExit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

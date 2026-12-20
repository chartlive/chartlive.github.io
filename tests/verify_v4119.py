#!/usr/bin/env python3
"""v4.11.9 검수 —
① ⛶ 전체화면 미니게임·하단 독 겹침 수정 — 무대 → 드로어 시트 → 독 한 줄기 flex 흐름
   · 동전 줍기 결과 바(`💸 동전을 다 놓쳤어요`)·힌트가 [💬 말풍선][✨ 행동][🎮 미니게임] 뒤에 가리지 않는다(겹침 0)
   · 미니게임 진행 중엔 조이스틱·힌트가 비켜나고(무대 안), 시트를 닫으면 조이스틱 즉시 보임
② 📍 장소 ▾ — 전체화면에서 장소 탭 7개 오버레이 토글(다시 탭 닫힘 · 장소 선택 시 닫힘 · 7개 방 모두)
③ 길바닥 깡통촌 — 빈 검은 하늘 → 밤하늘 그라데이션·별·원경 실루엣·먼 가로등 불빛 + 카메라 구도 미세 조정
   · 컵라면 소품 상자(noodleG/ST_NOODLE) 제거
④ 버전 4.11.9 · 공지사항 최상단 v4.11.9(2026.12.20) · sw 캐시 ml-v4.11.9 · 전 ?v=4.11.9

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4119.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4119.py --live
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

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8996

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


def i18n_4(wid, key):
    m = re.search(r"^\s*" + re.escape(key) + r":\s*\[(.+)\],\s*$", wid, re.M)
    if not m:
        return None
    return len(re.findall(r"'(?:[^'\\]|\\.)*'", m.group(1)))


# ══════════════════════════ 정적 검사 (로컬 파일) ══════════════════════════
def static_checks():
    wid = read("v480_widgets.js")
    wcss = read("v480_widgets.css")
    sw = read("sw.js")
    idx = read("index.html")
    about = read("about.html")
    app = read("app.js")
    rep = read("v483_report.js")

    check("버전 4.11.9 — v480_widgets VERSION · sw 캐시 ml-v4.11.9 · index ?v=4.11.9 · app/리포트 4.11.9",
          "const VERSION = '4.11.9';" in wid and "const VERSION = 'ml-v4.11.9';" in sw
          and 'v480_widgets.js?v=4.11.9' in idx and 'v480_widgets.css?v=4.11.9' in idx
          and "?v=4.11.8" not in idx and "?v=4.11.9" in about and "?v=4.11.8" not in about
          and "const VERSION = 'v4.11.9';" in app and "var VERSION = '4.11.9';" in rep,
          {"w": "const VERSION = '4.11.9';" in wid, "sw": "ml-v4.11.9" in sw, "idx": "?v=4.11.9" in idx})
    check("sw.js v4.11.9 주석 · 전 ?v= 쿼리 4.11.9 · 캐시 ml-v4.11.9",
          "* v4.11.9:" in sw and "전 ?v= 쿼리 4.11.9" in sw and "캐시 ml-v4.11.9" in sw)
    check("공지사항 최상단 v4.11.9(2026.12.20) · NOTICE_LATEST 4.11.9",
          "const NOTICE_LATEST = '4.11.9';" in wid
          and wid.index("ver: 'v4.11.9'") < wid.index("ver: 'v4.11.8'")
          and re.search(r"ver: 'v4\.11\.9', date: '2026\.12\.20'", wid) is not None,
          re.search(r"ver: 'v4\.11\.9', date: '[^']+'", wid).group(0) if "ver: 'v4.11.9'" in wid else None)

    # ① 전체화면 하단 스택 — 시트·독이 absolute 오버레이가 아니라 흐름(flex) 아이템
    m_sheet = re.search(r"\.w480-sp-world\.fs \.w480-fs-sheet\{([^}]*)\}", wcss.split("v4.11.9 · ⛶")[-1])
    m_dock = re.search(r"\.w480-sp-world\.fs \.w480-fs-dock\{([^}]*)\}", wcss.split("v4.11.9 · ⛶")[-1])
    sheet_css = m_sheet.group(1) if m_sheet else ""
    dock_css = m_dock.group(1) if m_dock else ""
    check("CSS ① 전체화면 시트·독 = 흐름(flex:0 0 auto · position:relative) — 독 뒤 겹침 원천 차단",
          "flex:0 0 auto" in sheet_css and "position:relative" in sheet_css and "bottom:auto" in sheet_css
          and "flex:0 0 auto" in dock_css and "position:relative" in dock_css and "bottom:auto" in dock_css
          and "justify-content:flex-end" in dock_css,
          {"sheet": sheet_css[:160], "dock": dock_css[:160]})
    check("CSS ① 미니게임 중 조이스틱·힌트 비켜남(.st-coin-on) · 힌트/조이스틱은 무대 안 하단",
          ".w480-sp-world.fs .w480-pr-3d.st-coin-on .w480-pr-joy," in wcss
          and ".w480-sp-world.fs .w480-pr-3d.st-coin-on .w480-pr-3dhint{ display:none !important; }" in wcss
          and ".w480-sp-world.fs .w480-pr-joy{ bottom:14px; }" in wcss
          and ".w480-sp-world.fs .w480-pr-3dhint{ bottom:10px; }" in wcss)
    check("JS ① 동전 줍기 열기/닫기/그만하기 → stageEl.st-coin-on 토글",
          wid.count("stageEl.classList.add('st-coin-on')") == 1
          and wid.count("stageEl.classList.remove('st-coin-on')") == 2)

    # ② 📍 장소 ▾
    check("JS/HTML ② 📍 장소 = 토글 버튼(aria-expanded · aria-controls) + ▾ 캐럿 · 탭 id=w480SpTabs",
          'class="w480-sp-lb w480-sp-placelb"' in wid and 'aria-controls="w480SpTabs"' in wid
          and 'w480-sp-placaret' in wid and 'id="w480SpTabs"' in wid
          and "let spTabsOpen = false;" in wid and "function spTabsSet(on)" in wid
          and "host.classList.toggle('sp-tabs-open', spTabsOpen)" in wid
          and "if (spTabsOpen) spTabsSet(false);" in wid)
    check("CSS ② 전체화면 장소 필 + 탭 오버레이(.sp-tabs-open) 규칙",
          ".w480-sp-world.fs .w480-sp-placelb{" in wcss
          and '.w480-sp-world.fs .w480-sp-placelb[aria-expanded="true"]{' in wcss
          and ".w480-sp-world.fs.sp-tabs-open .w480-sp-tabs{" in wcss
          and "position:absolute" in wcss.split(".w480-sp-world.fs.sp-tabs-open .w480-sp-tabs{")[-1][:260])

    # ③ 길바닥 하늘·컵라면 소품
    check("JS ③ 컵라면 소품 상자 제거 — ST_NOODLE · noodleG 없음 · 컵라면 버튼도 없음",
          "ST_NOODLE" not in wid and "noodleG" not in wid and 'data-st="noodle"' not in wid)
    check("JS ③ 길바닥 하늘 배경 — 그라데이션 스카이 플레인(alleyWallTex·skyTex·skyPlane) · 원경 실루엣 · 먼 가로등 글로우 · 카메라 조정",
          "const skyTex = sp3Tex(THREE, 64, 256" in wid and "const skyPlane = add(new THREE.PlaneGeometry(150, 80)" in wid
          and "function alleyWallTex()" in wid and "원경 골목 건물 2겹 실루엣" in wid
          and "먼 골목 가로등 불빛 글로우" in wid and "const sN = 240;" in wid
          and "camera.fov = 53; camera.position.set(-0.35, 6.4, 15.6); camTarget.set(-0.15, 1.55, -3.0);" in wid)
    check("i18n 4개국어 유지 — spLbPlace · fsDockSay/Act/Game · stCoinFail", all(
        i18n_4(wid, k) == 4 for k in ["spLbPlace", "fsDockSay", "fsDockAct", "fsDockGame", "stCoinFail"]))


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


RECTS_JS = """
() => {
  const R = (el) => { if (!el) return null; const b = el.getBoundingClientRect(); return { x: +b.x.toFixed(1), y: +b.y.toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1), r: +(b.x + b.width).toFixed(1), b: +(b.y + b.height).toFixed(1) }; };
  const pane = document.querySelector('.w480-sp-pane.on');
  const q = (s) => pane.querySelector(s);
  const dock = q('.w480-fs-dock'), sheet = q('.w480-fs-sheet'), stage = q('.w480-pr-3d'), joy = q('.w480-pr-joy'), hint = q('.w480-pr-3dhint');
  const vis = (el) => { if (!el) return false; const cs = getComputedStyle(el); const b = el.getBoundingClientRect(); return cs.display !== 'none' && cs.visibility !== 'hidden' && b.width > 0 && b.height > 0; };
  return {
    H: innerHeight, W: innerWidth,
    fs: document.querySelector('.w480-sp-world').classList.contains('fs'),
    space: window.__ML_SPACES.space, placeTabsOpen: window.__ML_SPACES.placeTabsOpen,
    pane: R(pane), stage: R(stage), joy: R(joy), hint: R(hint), dock: R(dock), sheet: R(sheet),
    joyVis: vis(joy), hintVis: vis(hint), sheetVis: vis(sheet), dockVis: vis(dock),
    dockBtns: Array.from(dock ? dock.querySelectorAll('.w480-fs-dockbtn') : []).map((b) => ({ t: b.textContent.trim(), ...R(b) })),
    dockDisp: dock ? getComputedStyle(dock).display : '', dockPos: dock ? getComputedStyle(dock).position : '',
    sheetDisp: sheet ? getComputedStyle(sheet).display : '', sheetPos: sheet ? getComputedStyle(sheet).position : '',
    overflow: document.documentElement.scrollWidth - innerWidth,
  };
}
"""


def inter(a, b):
    if not a or not b:
        return 0.0
    w = min(a["r"], b["r"]) - max(a["x"], b["x"])
    h = min(a["b"], b["b"]) - max(a["y"], b["y"])
    return max(0.0, w) * max(0.0, h)


async def find_street_coin_game(pg):
    """미니게임 시트의 🪙 동전 줍기 버튼을 실제 사용자 경로로 누르고, 3연속 미스 → 결과 바까지."""
    if not await pg.evaluate("() => window.__ML_SPACES.el.querySelector('.w480-sp-pane.on .w480-fs-sheet').classList.contains('on')"):
        await pg.click('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd="game"]')
        await pg.wait_for_timeout(350)
    await pg.click('.w480-sp-pane.on .w480-fs-sec[data-fs-sec="game"] [data-st="coingame"]')
    await pg.wait_for_function("() => window.__ML_STREET3D.coinState().running", timeout=6000)
    for _ in range(160):
        st = await pg.evaluate("() => { const s = window.__ML_STREET3D.coinState(); if (s.running && !s.done && s.x >= 0) window.__ML_STREET3D.coinTapAt(0); return window.__ML_STREET3D.coinState(); }")
        if st["done"]:
            break
        await pg.wait_for_timeout(90)
    await pg.wait_for_timeout(450)
    return st


async def runtime(b, base, tag, is_live):
    ctx, pg, errs, bad = await open_ctx(b, base)
    await pg.wait_for_timeout(3600)
    await pg.click('#tabbar button[data-nav="extra"]', timeout=9000)
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=30000)
    await pg.wait_for_timeout(900)

    vflag = await pg.evaluate("() => ({ v9: document.documentElement.innerHTML.indexOf('?v=4.11.9') >= 0, v8: document.documentElement.innerHTML.indexOf('?v=4.11.8') >= 0, notice: window.__ML_SPACES.getState().notice })")
    check(f"[{tag}] 페이지가 ?v=4.11.9 리소스로 로드 · 공지 최신 4.11.9",
          vflag["v9"] and not vflag["v8"] and vflag["notice"]["latest"] == "4.11.9",
          vflag)

    # ── 비전체화면 기준 상태 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('street')")
    await pg.wait_for_function("() => { try { return window.__ML_STREET3D.getState().ready && window.__ML_STREET3D.getState().three; } catch (e) { return false; } }", timeout=30000)
    await pg.wait_for_timeout(1100)
    nf = await pg.evaluate("""() => {
      const pl = document.querySelector('.w480-sp-placelb'); const cs = getComputedStyle(pl);
      const tabs = document.querySelector('.w480-sp-tabs');
      return { tag: pl.tagName, txt: pl.textContent.trim(), caret: getComputedStyle(pl.querySelector('.w480-sp-placaret')).display,
               bg: cs.backgroundColor, fs: cs.fontSize, tabsDisp: getComputedStyle(tabs).display, tabsN: tabs.querySelectorAll('button').length,
               aria: pl.getAttribute('aria-expanded') };
    }""")
    check(f"[{tag}] 비전체화면 — 📍 장소는 평소 라벨 모양(캐럿 숨김·배경 없음) · 장소 탭 7개 줄 노출",
          nf["tag"] == "BUTTON" and nf["txt"].startswith("📍 장소") and nf["caret"] == "none"
          and nf["bg"] in ("rgba(0, 0, 0, 0)", "transparent") and nf["tabsDisp"] == "grid" and nf["tabsN"] == 7
          and nf["aria"] == "false", nf)

    # ══ ① ⛶ 전체화면 — 깨끗한 상태 ══
    await pg.evaluate("() => window.__ML_SPACES.setFull(true)")
    await pg.wait_for_timeout(1100)
    r0 = await pg.evaluate(RECTS_JS)
    ratio = r0["stage"]["h"] / r0["H"]
    joy = r0["joy"]
    overlap_dock_joy = inter(r0["dock"], joy)
    joy_in_thumb = (joy["y"] + joy["h"] / 2) > r0["H"] * 0.72 and (joy["x"] + joy["w"] / 2) < r0["W"] * 0.4
    check(f"[{tag}] ⛶ 길바닥 전체화면 깨끗한 상태 — 3D 무대 {ratio*100:.0f}%(≥80%) · 조이스틱 엄지존에 보임 · 넘침 0",
          r0["fs"] and ratio >= 0.80 and r0["joyVis"] and joy_in_thumb and overlap_dock_joy == 0 and r0["overflow"] <= 0,
          {"stageH": r0["stage"]["h"], "H": r0["H"], "ratio": round(ratio, 3), "joy": joy, "dock": r0["dock"]})
    check(f"[{tag}] ⛶ 하단 독이 흐름(relative) 맨 아래 바 — 무대 아래 끝 = 독 위 끝(겹침 0) · 3버튼 · 시트 닫힘",
          r0["dockPos"] == "relative" and r0["sheetPos"] == "relative" and r0["dockDisp"] == "flex"
          and abs(r0["stage"]["b"] - r0["dock"]["y"]) <= 1.5 and r0["dock"]["b"] >= r0["H"] - 1
          and len(r0["dockBtns"]) == 3 and all(any(k in x["t"] for x in r0["dockBtns"]) for k in ("말풍선", "행동", "미니게임"))
          and r0["sheetDisp"] == "none",
          {"stageB": r0["stage"]["b"], "dockY": r0["dock"]["y"], "dockB": r0["dock"]["b"], "H": r0["H"], "pos": r0["dockPos"]})
    hint = r0["hint"]
    check(f"[{tag}] ⛶ 힌트 문구가 무대 안(독 위)에 보임 · 독과 겹침 0",
          r0["hintVis"] and hint["b"] <= r0["stage"]["b"] + 1 and inter(hint, r0["dock"]) == 0,
          {"hint": hint, "stageB": r0["stage"]["b"], "overlap": inter(hint, r0["dock"])})

    # 스크린샷: 깨끗한 전체화면 (로컬은 local, 라이브는 brief 지정 이름)
    clean_path = os.path.join(OUT, "v4119-live-street-fs-clean.png" if is_live else f"v4119-{tag}-street-fs-clean.png")
    await pg.screenshot(path=clean_path)

    # ══ ③ 하늘 배경 픽셀 검사 (빈 검은 하늘 아님) ══
    if is_live or tag == "local":
        im = Image.open(clean_path).convert("RGB")
        sx, sy = int(r0["stage"]["x"] * 2), int(r0["stage"]["y"] * 2)
        sw_, sh_ = int(r0["stage"]["w"] * 2), int(r0["stage"]["h"] * 2)
        top = im.crop((sx, sy, sx + sw_, sy + int(sh_ * 0.55))).resize((195, 200))
        px = list(top.getdata())
        lum = [0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2] for p in px]
        mean = sum(lum) / len(lum)
        var = sum((x - mean) ** 2 for x in lum) / len(lum)
        std = var ** 0.5
        from collections import Counter
        cnt = Counter(px).most_common(1)[0]
        share = cnt[1] / len(px)
        bright = sum(1 for x in lum if x > 45)
        check(f"[{tag}] 🌃 길바닥 위쪽 배경 — 단색 검은 하늘 아님(표준편차 {std:.1f} · 최대휘도 {max(lum):.0f} · 밝은 픽셀 {bright}개 · 최다색 점유 {share*100:.0f}%)",
              std > 4.0 and max(lum) > 50 and share < 0.85 and bright > 20,
              {"std": round(std, 1), "max": round(max(lum), 1), "min": round(min(lum), 1), "share": round(share, 3), "bright": bright, "topColor": cnt[0]})

    # ══ ② 📍 장소 ▾ 오버레이 ══
    pill = await pg.evaluate("""() => { const e = document.querySelector('.w480-sp-placelb'); const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); const c = e.querySelector('.w480-sp-placaret'); return { txt: e.textContent.trim(), x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), bg: cs.backgroundColor, border: cs.borderTopWidth, radius: cs.borderRadius, caret: getComputedStyle(c).display, caretTxt: c.textContent.trim(), aria: e.getAttribute('aria-expanded') }; }""")
    check(f"[{tag}] ⛶ 📍 장소 ▾ 필 — 캐럿 ▾ 표시 · 필 모양 · 누를 수 있는 버튼(aria-expanded=false)",
          "📍 장소" in pill["txt"] and "▾" in pill["txt"] and pill["caret"] != "none" and pill["caretTxt"] == "▾"
          and pill["border"] == "1px" and pill["radius"] == "999px" and pill["h"] <= 30 and pill["aria"] == "false",
          pill)
    await pg.click('.w480-sp-placelb')
    await pg.wait_for_timeout(420)
    ov = await pg.evaluate("""() => {
      const t = document.querySelector('.w480-sp-tabs'); const r = t.getBoundingClientRect(); const cs = getComputedStyle(t);
      const bar = document.querySelector('.w480-sp-bar').getBoundingClientRect();
      const pl = document.querySelector('.w480-sp-placelb');
      const btns = Array.from(t.querySelectorAll('button')).map((b) => { const q = b.getBoundingClientRect(); return { t: b.textContent.trim(), x: Math.round(q.x), y: Math.round(q.y), r: Math.round(q.right), b: Math.round(q.bottom), on: b.classList.contains('on') }; });
      return { open: window.__ML_SPACES.placeTabsOpen, aria: pl.getAttribute('aria-expanded'), disp: cs.display, pos: cs.position, z: cs.zIndex, barBottom: Math.round(bar.bottom), tabs: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), b: Math.round(r.bottom) }, n: btns.length, btns,
               overflow: document.documentElement.scrollWidth - innerWidth };
    }""")
    inside = all(x["x"] >= 0 and x["r"] <= ov["tabs"]["x"] + ov["tabs"]["w"] and x["b"] <= ov["tabs"]["b"] and x["t"].strip() for x in ov["btns"])
    await pg.screenshot(path=os.path.join(OUT, "v4119-live-street-fs-places.png" if is_live else f"v4119-{tag}-street-fs-places.png"))
    check(f"[{tag}] ⛶ 📍 장소 ▾ 탭 → 장소 탭 7개 오버레이(상단 바 아래 · absolute · z {ov['z']} · 잘림 0) · 현재 방 강조 · 넘침 0",
          ov["open"] and ov["aria"] == "true" and ov["disp"] == "grid" and ov["pos"] == "absolute"
          and ov["n"] == 7 and inside and ov["tabs"]["y"] >= ov["barBottom"] and ov["tabs"]["b"] < r0["H"] * 0.4
          and any(x["on"] and "길바닥" in x["t"] for x in ov["btns"]) and ov["overflow"] <= 0,
          {"open": ov["open"], "tabs": ov["tabs"], "barBottom": ov["barBottom"], "n": ov["n"], "inside": inside, "labels": [x["t"] for x in ov["btns"]]})
    # 다시 탭 → 닫힘
    await pg.click('.w480-sp-placelb')
    await pg.wait_for_timeout(320)
    cl = await pg.evaluate("() => ({ open: window.__ML_SPACES.placeTabsOpen, aria: document.querySelector('.w480-sp-placelb').getAttribute('aria-expanded'), disp: getComputedStyle(document.querySelector('.w480-sp-tabs')).display })")
    check(f"[{tag}] ⛶ 📍 장소 ▾ 다시 탭 → 닫힘(display none · aria-expanded=false)",
          (not cl["open"]) and cl["aria"] == "false" and cl["disp"] == "none", cl)
    # 열고 → 다른 장소 선택 → 전환 + 자동 닫힘
    await pg.click('.w480-sp-placelb')
    await pg.wait_for_timeout(320)
    await pg.click('.w480-sp-tabs [data-space="temple"]')
    await pg.wait_for_timeout(700)
    sl = await pg.evaluate("() => ({ space: window.__ML_SPACES.space, open: window.__ML_SPACES.placeTabsOpen, aria: document.querySelector('.w480-sp-placelb').getAttribute('aria-expanded'), disp: getComputedStyle(document.querySelector('.w480-sp-tabs')).display, pane: document.querySelector('.w480-sp-pane.on').getAttribute('data-pane') })")
    check(f"[{tag}] ⛶ 오버레이에서 '법당' 선택 → 그 방으로 전환 + 오버레이 자동 닫힘",
          sl["space"] == "temple" and sl["pane"] == "temple" and (not sl["open"]) and sl["aria"] == "false" and sl["disp"] == "none", sl)

    # ══ 7개 방 전체: 전체화면 하단 스택 + 장소 필 + 조이스틱 ══
    rooms = ["church", "temple", "trading", "mars", "hangang", "hawaii", "street"]
    room_rows = []
    ok_rooms = True
    for sp in rooms:
        await pg.evaluate("(s) => window.__ML_SPACES.switchTo(s)", sp)
        await pg.wait_for_timeout(900)
        rr = await pg.evaluate(RECTS_JS)
        pill_ok = await pg.evaluate("() => { const e = document.querySelector('.w480-sp-placelb'); const c = getComputedStyle(e); return c.borderTopWidth === '1px' && getComputedStyle(e.querySelector('.w480-sp-placaret')).display !== 'none'; }")
        st_ratio = rr["stage"]["h"] / rr["H"]
        dock_ok = rr["dockPos"] == "relative" and rr["stage"]["b"] <= rr["dock"]["y"] + 1.5 and abs(rr["dock"]["b"] - rr["H"]) <= 2
        joy_ok = rr["joyVis"] and rr["joy"]["y"] + rr["joy"]["h"] / 2 > rr["H"] * 0.72 and inter(rr["dock"], rr["joy"]) == 0 and rr["joy"]["b"] <= rr["stage"]["b"] + 1
        ok = rr["fs"] and st_ratio >= 0.60 and dock_ok and joy_ok and pill_ok and rr["overflow"] <= 0 and len(rr["dockBtns"]) == 3
        ok_rooms = ok_rooms and ok
        room_rows.append({"sp": sp, "ratio": round(st_ratio, 3), "dockY": rr["dock"]["y"], "stageB": rr["stage"]["b"], "joyB": rr["joy"]["b"], "pill": pill_ok, "ok": ok})
    check(f"[{tag}] ⛶ 7개 방 전체 — 무대 → 독 흐름(겹침 0) · 조이스틱 엄지존 표시 · 📍 장소 ▾ 필 · 넘침 0",
          ok_rooms, room_rows)

    # ══ ① 미니게임 시트 + 동전 줍기 결과(사용자 불만 재현 경로) ══
    await pg.evaluate("() => window.__ML_SPACES.switchTo('street')")
    await pg.wait_for_function("() => { try { return window.__ML_STREET3D.getState().ready && window.__ML_STREET3D.getState().three; } catch (e) { return false; } }", timeout=30000)
    await pg.wait_for_timeout(1100)
    await pg.click('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd="game"]')
    await pg.wait_for_timeout(420)
    rs = await pg.evaluate(RECTS_JS)
    check(f"[{tag}] ⛶ [🎮 미니게임] 시트 — 무대 아래 · 독 위에 차례로 쌓임(무대 끝 {rs['stage']['b']} = 시트 위 {rs['sheet']['y']} · 시트 끝 {rs['sheet']['b']} = 독 위 {rs['dock']['y']}) · 조이스틱 시트와 겹침 0",
          rs["sheetVis"] and abs(rs["stage"]["b"] - rs["sheet"]["y"]) <= 1.5 and abs(rs["sheet"]["b"] - rs["dock"]["y"]) <= 1.5
          and inter(rs["sheet"], rs["dock"]) == 0 and inter(rs["sheet"], rs["joy"]) == 0 and rs["joyVis"]
          and rs["sheet"]["h"] <= rs["H"] * 0.45,
          {"stageB": rs["stage"]["b"], "sheet": rs["sheet"], "dockY": rs["dock"]["y"], "joy": rs["joy"]})
    # 게임 진행(패널이 무대 아래를 차지) → 결과(3연속 미스)
    st = await find_street_coin_game(pg)
    check(f"[{tag}] 🪙 동전 줍기 3연속 미스 → 결과 상태('stCoinFail')",
          st["done"] and st["result"] == "stCoinFail" and st["miss"] >= 3, st)
    await pg.wait_for_timeout(350)
    res = await pg.evaluate("""() => {
      const pane = document.querySelector('.w480-sp-pane.on');
      const game = pane.querySelector('.w480-coin'); const res = pane.querySelector('.w480-coin-res'); const b = res ? res.querySelector('b') : null;
      const R = (el) => { if (!el) return null; const x = el.getBoundingClientRect(); return { x: +x.x.toFixed(1), y: +x.y.toFixed(1), w: +x.width.toFixed(1), h: +x.height.toFixed(1), r: +(x.x + x.width).toFixed(1), b: +(x.y + x.height).toFixed(1) }; };
      const dock = pane.querySelector('.w480-fs-dock'); const sheet = pane.querySelector('.w480-fs-sheet'); const stage = pane.querySelector('.w480-pr-3d'); const joy = pane.querySelector('.w480-pr-joy'); const hint = pane.querySelector('.w480-pr-3dhint');
      const vis = (el) => { const cs = getComputedStyle(el); const r = el.getBoundingClientRect(); return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0; };
      const cs = (el) => getComputedStyle(el);
      return { isResult: game.classList.contains('is-result'), hidden: game.hidden, txt: b ? b.textContent.trim() : '',
        game: R(game), res: R(res), resB: R(b), dock: R(dock), sheet: R(sheet), stage: R(stage), joy: R(joy), hint: R(hint),
        joyVis: vis(joy), hintVis: vis(hint), resVis: vis(res), zGame: cs(game).zIndex, zDock: cs(dock).zIndex, zSheet: cs(sheet).zIndex,
        btns: Array.from(dock.querySelectorAll('.w480-fs-dockbtn')).map((x) => R(x)),
        stageClass: stage.className, overflow: document.documentElement.scrollWidth - innerWidth };
    }""")
    btns = res["btns"]
    ov_dock = max(inter(res["res"], x) for x in btns)
    ov_text = max(inter(res["resB"], x) for x in btns)
    ov_sheet = inter(res["res"], res["sheet"])
    inner_txt = (res["txt"] or "").replace(" ", "")
    check(f"[{tag}] 🪙 결과 바 `{res['txt']}` — 하단 독 [말풍선][행동][미니게임]과 **겹침 0** (바×버튼 {ov_dock:.0f}px² · 글자×버튼 {ov_text:.0f}px²) · 시트와도 겹침 0",
          res["isResult"] and res["resVis"] and "동전을 다 놓쳤어요" in res["txt"]
          and ov_dock == 0 and ov_text == 0 and ov_sheet == 0 and res["res"]["b"] <= res["sheet"]["y"] + 1.5,
          {"res": res["res"], "resB": res["resB"], "dock": res["dock"], "sheet": res["sheet"], "ovDock": ov_dock, "ovText": ov_text, "ovSheet": ov_sheet})
    check(f"[{tag}] 🪙 미니게임 중 조이스틱·힌트 비켜남(st-coin-on) · 결과 바는 무대 안(무대 {res['stage']['b']} 아래) · 시트·독은 그대로 보임",
          "st-coin-on" in res["stageClass"] and (not res["joyVis"]) and (not res["hintVis"])
          and res["res"]["b"] <= res["stage"]["b"] + 1 and res["res"]["y"] >= res["stage"]["y"]
          and res["overflow"] <= 0,
          {"stageClass": res["stageClass"], "joyVis": res["joyVis"], "hintVis": res["hintVis"], "resB": res["res"]["b"], "stageB": res["stage"]["b"]})
    await pg.screenshot(path=os.path.join(OUT, "v4119-live-street-fs-minigame.png" if is_live else f"v4119-{tag}-street-fs-minigame.png"))

    # 결과 닫기 → 시트 닫기 → 조이스틱 즉시 복귀
    await pg.click('.w480-sp-pane.on .w480-coin-close')
    await pg.wait_for_timeout(320)
    await pg.click('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd="game"]')
    await pg.wait_for_timeout(380)
    back = await pg.evaluate(RECTS_JS)
    check(f"[{tag}] 🪙 결과 닫고 시트 닫으면 — 게임 클래스 해제 · 조이스틱·힌트 즉시 복귀 · 무대 85% 회복",
          back["joyVis"] and back["hintVis"] and back["sheetDisp"] == "none" and back["stage"]["h"] / back["H"] >= 0.80
          and (await pg.evaluate("() => document.querySelector('.w480-sp-pane.on .w480-pr-3d').classList.contains('st-coin-on')")) is False,
          {"joyVis": back["joyVis"], "hintVis": back["hintVis"], "sheetDisp": back["sheetDisp"], "stageRatio": round(back["stage"]["h"] / back["H"], 3)})

    # [✨ 행동] 시트 — 흐름 안에 있고 넘침 없음
    await pg.click('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd="act"]')
    await pg.wait_for_timeout(420)
    act = await pg.evaluate(RECTS_JS)
    await pg.screenshot(path=os.path.join(OUT, f"v4119-{tag}-street-fs-actions.png"))
    check(f"[{tag}] ⛶ [✨ 행동] 시트 — 무대·독 사이 흐름 안 · 화면 안 · 높이 ≤ 42vh · 독과 겹침 0",
          act["sheetVis"] and abs(act["sheet"]["b"] - act["dock"]["y"]) <= 1.5 and act["sheet"]["y"] >= act["stage"]["y"]
          and act["sheet"]["h"] <= act["H"] * 0.45 and inter(act["sheet"], act["dock"]) == 0 and act["overflow"] <= 0,
          {"sheet": act["sheet"], "dockY": act["dock"]["y"], "stageB": act["stage"]["b"]})
    await pg.click('.w480-sp-pane.on .w480-fs-dockbtn[data-fsd="act"]')
    await pg.wait_for_timeout(250)

    # ══ 전체화면 종료 — 원래 비전체화면 레이아웃 복귀 ══
    await pg.evaluate("() => window.__ML_SPACES.setFull(false)")
    await pg.wait_for_timeout(650)
    unf = await pg.evaluate("""() => { const w = document.querySelector('.w480-sp-world'); const pane = document.querySelector('.w480-sp-pane.on'); const dock = pane.querySelector('.w480-fs-dock'); const sh = pane.querySelector('.w480-fs-sheet'); const pl = document.querySelector('.w480-sp-placelb'); const tabs = document.querySelector('.w480-sp-tabs'); const cs = getComputedStyle(pl); return { fs: w.classList.contains('fs'), dockDisp: getComputedStyle(dock).display, sheetOpen: sh.classList.contains('on'), sheetDisp: getComputedStyle(sh).display, tabsDisp: getComputedStyle(tabs).display, pillBg: cs.backgroundColor, caret: getComputedStyle(pl.querySelector('.w480-sp-placaret')).display, placeTabsOpen: window.__ML_SPACES.placeTabsOpen }; }""")
    check(f"[{tag}] ⛶ 전체화면 종료 — fs 해제 · 독 숨김 · 하단 패널 복귀 · 장소 탭 줄 다시 표시 · 📍 장소 라벨 모양 복귀",
          (not unf["fs"]) and unf["dockDisp"] == "none" and unf["sheetOpen"] is False and unf["sheetDisp"] == "block"
          and unf["tabsDisp"] == "grid" and unf["pillBg"] in ("rgba(0, 0, 0, 0)", "transparent") and unf["caret"] == "none"
          and (not unf["placeTabsOpen"]),
          unf)

    # ══ 마무리: 예외 0 · WebGL 누수 0 · 넘침 0 ══
    gl = await pg.evaluate("() => ({ ...window.__GL })")
    ovf = await pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    check(f"[{tag}] WebGL 컨텍스트 누수 0 (live ≤ 1 · created {gl['created']} · lost {gl['lost']})", gl["live"] <= 1 and gl["lost"] >= 1, gl)
    check(f"[{tag}] JS 예외 0 · 390px 가로 넘침 0 · 4xx 리소스 0", len(errs) == 0 and ovf <= 0 and len(bad) == 0,
          {"errs": errs[:5], "overflow": ovf, "bad": bad[:3]})
    await ctx.close()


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
        await b.close()
    print("\n==== v4.11.9 검수 결과 ====")
    print(f"PASS {len(PASS)} · FAIL {len(FAIL)}")
    for f in FAIL:
        print("  FAIL:", f)
    rep = {"version": "4.11.9", "pass": len(PASS), "fail": len(FAIL), "failed": FAIL, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    for tag, _ in tags:
        with open(os.path.join(OUT, f"v4119-{tag}-report.json"), "w", encoding="utf-8") as fp:
            json.dump(rep, fp, ensure_ascii=False)
    raise SystemExit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

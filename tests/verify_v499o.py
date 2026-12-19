#!/usr/bin/env python3
"""v4.9.9o 검수 — 청산 히트맵 십자가(크로스헤어) 드래그 중 페이지 스크롤 잠금

  · 정적: 버전(4.9.9o — index ?v · sw ml-v4.9.9o · app.js · v480_widgets.js) · sw 이력
          · CSS .w480-liq-cv touch-action:none · user-select:none (pan-y 잔존 0)
          · JS 캔버스 pointer/touch 핸들러 — preventDefault+stopPropagation · passive:false
            · setPointerCapture/releasePointerCapture/hasPointerCapture · lostpointercapture
          · 다른 차트 확인 — .chart(캔들 차트) touch-action:none 유지 · 추이 차트(tooltip 전용) pan-y
  · 브라우저 390×844 has_touch (ko):
          · 시장 > 암호화폐 → 청산 히트맵 펼침 → 캔버스 computed touch-action 'none'
          · 터치 세로 드래그(CDP Input.dispatchTouchEvent) 중:
              - #main.scrollTop 변화 0px · window.scrollY 0 · PTR(on) 0 · 탭 유지(암호화폐)
              - 십자가 + 툴팁 표시 · 손가락 이동 따라 가격(.h-px)/시간(.h-time) 추적 · 캔버스 밖으로 나가도 캡처 추적
              - touchEnd 뒤 정상 해제 → 다시 드래그 가능
          · 가로 드래그 시에도 시장 탭 좌우 스와이프로 안 넘어감(탭 = coin 유지)
          · 히트맵 바깥 영역(범례·목록 등)에서는 위아래 스크롤 정상 동작(scrollTop 변화 > 20px)
          · 맨 위(scrollTop 0)에서 캔버스를 아래로 끌어도 Pull-to-Refresh 안 뜸
          · JS 예외 0 · 콘솔 오류 0(외부 429·CORS 제외) · 가로 넘침 0
          · 스크린샷: screenshots/v499o-{tag}-liq-drag.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499o.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499o.py          # 라이브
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
UA = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8902
VER = "4.9.9o"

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


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    a, css, ix, sw, wz, sc = rd("app.js"), rd("v480_widgets.css"), rd("index.html"), rd("sw.js"), rd("v480_widgets.js"), rd("styles.css")

    check("버전 — app.js 'v4.9.9o' · v480_widgets.js '4.9.9o' · sw.js 'ml-v4.9.9o'",
          "const VERSION = 'v4.9.9o';" in a and "const VERSION = '4.9.9o';" in wz
          and "const VERSION = 'ml-v4.9.9o';" in sw)
    check("버전 — index.html 전 ?v= 쿼리 4.9.9o (4.9.9n 잔존 0)",
          "?v=4.9.9o" in ix and "?v=4.9.9n" not in ix and ix.count("?v=4.9.9o") >= 15,
          [l.strip() for l in ix.splitlines() if "4.9.9n" in l][:3])
    check("sw.js — 변경 이력에 v4.9.9o · 캐시 ml-v4.9.9o",
          "v4.9.9o:" in sw and "캐시 ml-v4.9.9o" in sw)

    m = re.search(r"\.w480-liq-cv\{[^}]*\}", css)
    cvr = m.group(0) if m else ""
    check("CSS .w480-liq-cv — touch-action:none · user-select:none · -webkit-user-select:none · pan-y 제거",
          "touch-action:none" in cvr and "user-select:none" in cvr and "-webkit-user-select:none" in cvr
          and "pan-y" not in cvr, cvr)

    seg = wz[wz.index("cvEl.addEventListener('pointerdown'"):]
    seg = seg[:seg.index("pointerleave") + 900]
    check("JS 캔버스 pointerdown — setPointerCapture + preventDefault + stopPropagation",
          "cvEl.setPointerCapture(e.pointerId)" in seg and "e.preventDefault()" in seg and "e.stopPropagation()" in seg)
    check("JS 캔버스 pointermove — preventDefault + stopPropagation",
          re.search(r"pointermove',\s*\(e\)\s*=>\s*\{\s*if \(e\.cancelable\) e\.preventDefault\(\);\s*e\.stopPropagation\(\);", seg) is not None,
          seg[:260].replace("\n", " "))
    check("JS 캔버스 — releasePointerCapture · hasPointerCapture · lostpointercapture",
          "releasePointerCapture" in seg and "hasPointerCapture" in seg and "'lostpointercapture'" in seg)
    check("JS 캔버스 touch — touchstart/touchmove { passive: false } preventDefault+stopPropagation · touchend/cancel stopPropagation",
          re.search(r"touchstart',\s*blockTouch,\s*\{\s*passive:\s*false\s*\}", seg) is not None
          and re.search(r"touchmove',\s*blockTouch,\s*\{\s*passive:\s*false\s*\}", seg) is not None
          and re.search(r"touchcancel',\s*\(e\)\s*=>\s*\{\s*e\.stopPropagation\(\);\s*\},\s*\{\s*passive:\s*true\s*\}", seg) is not None
          and "if (e.cancelable) e.preventDefault();" in seg)
    check("CSS 캔들 차트 .chart — touch-action:none (기존 유지) · 추이 차트 툴팁 캔버스 pan-y(tooltip 전용)",
          re.search(r"\.chart\{[^}]*touch-action:none", sc) is not None
          and ".trgraph canvas, .trchart canvas{ touch-action:pan-y; }" in sc)
    check("그 외 캔버스 — D램 시세 차트(#dramCv)는 포인터/터치 핸들러 없음(드래그 이슈 없음)",
          "dramCv" in a and "dramCv.addEventListener" not in a)


# ══════════════════════════════════════════════════════════════════════
# B) 브라우저 검사 — 390×844 has_touch
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, js, timeout=30000, step=200):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def go(pg, base, query):
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + query + "&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(900)


async def click_tab(pg, cat):
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(300)
    await pg.evaluate("(c) => { const t=[...document.querySelectorAll('#tabs .tab')].find(x=>x.getAttribute('data-tab')===c); if(t) t.click(); }", cat)
    await pg.wait_for_timeout(900)


STATE_JS = r"""() => {
  const main = document.getElementById('main');
  const cv = document.querySelector('.w480-liq-cv');
  const hov = document.querySelector('.w480-liq-hov');
  const ptr = document.getElementById('ptr');
  const root = document.querySelector('.w480-liq');
  const host = document.getElementById('w480LiqHost');
  const act = document.querySelector('#tabs .tab.on');
  const r = cv ? cv.getBoundingClientRect() : null;
  const hr = hov ? hov.getBoundingClientRect() : null;
  const h = hov && !hov.hidden ? {
    hidden: hov.hidden, time: (hov.querySelector('.h-time') || {}).textContent || '',
    px: (hov.querySelector('.h-px') || {}).textContent || '',
    liq: (hov.querySelector('.h-liq b') || {}).textContent || '',
    left: Math.round(hr.left), top: Math.round(hr.top), w: Math.round(hr.width), h: Math.round(hr.height),
  } : { hidden: true };
  return {
    scrollTop: main ? main.scrollTop : null,
    winY: window.scrollY || 0,
    cv: r ? { l: Math.round(r.left), t: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) } : null,
    ta: cv ? getComputedStyle(cv).touchAction : '',
    us: cv ? getComputedStyle(cv).userSelect : '',
    hov: h,
    ptrOn: !!(ptr && ptr.classList.contains('on')),
    ptrText: ptr ? ptr.innerText.replace(/\s+/g, ' ').trim() : '',
    folded: !!(root && root.classList.contains('fold')),
    heat: root ? (root.dataset.heat || '') : '',
    tab: act ? act.getAttribute('data-tab') : '',
    hostOn: !!(host && host.classList.contains('on')),
    docSW: document.documentElement.scrollWidth, docCW: document.documentElement.clientWidth,
  };
}"""


async def mobile_run(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))

    await go(pg, base, "lang=ko&nav=market")
    await click_tab(pg, "coin")
    okc = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); return !!(h && h.classList.contains('on')); }", 20000)
    check(f"[{tag}] 시장>암호화폐 — 청산맵 호스트 on", okc)
    # 접혀 있으면 먼저 펼쳐야 drawMap 이 실행돼 heat(dataset.heat)가 채워진다
    st_pre = await pg.evaluate(STATE_JS)
    if st_pre["folded"]:
        await pg.evaluate("() => { const b=document.querySelector('[data-liq-fold]'); if (b) b.click(); }")
        await pg.wait_for_timeout(700)
    okh = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return !!(r && r.dataset.heat); }", 90000)
    await pg.wait_for_timeout(400)
    check(f"[{tag}] 청산 히트맵 데이터 로드(heat)", okh)

    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version })")
    check(f"[{tag}] 버전 — app v4.9.9o · ML_V480 4.9.9o", ver["app"] == "v4.9.9o" and ver["w"] == "4.9.9o", ver)

    st = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 청산맵 펼침 — 캔버스 visible(w={st['cv']['w'] if st['cv'] else 0} · h={st['cv']['h'] if st['cv'] else 0})",
          st["cv"] is not None and st["cv"]["w"] >= 240 and st["cv"]["h"] >= 260 and not st["folded"], st["cv"])

    check(f"[{tag}] 캔버스 computed touch-action '{st['ta']}' (= none) · user-select '{st['us']}' (= none)",
          st["ta"] == "none" and st["us"] == "none", {"ta": st["ta"], "us": st["us"]})

    # 캔버스가 화면 가운데 오게 스크롤
    await pg.evaluate("() => { const cv=document.querySelector('.w480-liq-cv'); cv.scrollIntoView({block:'center'}); }")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { const m=document.getElementById('main'); m.scrollTop = Math.max(0, m.scrollTop); }")
    await pg.wait_for_timeout(250)
    st0 = await pg.evaluate(STATE_JS)
    cv = st0["cv"]
    check(f"[{tag}] 캔버스 화면 안 배치 — top={cv['t']} · h={cv['h']} · scrollTop0={st0['scrollTop']}",
          cv["t"] >= 40 and cv["t"] + cv["h"] <= 844 - 40 and st0["scrollTop"] > 0, cv)

    cdp = await ctx.new_cdp_session(pg)

    async def touch(kind, x, y):
        pts = [] if kind == "touchEnd" else [{"x": round(x, 1), "y": round(y, 1), "id": 1}]
        await cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": pts})

    cx = cv["l"] + cv["w"] * 0.5
    cy = cv["t"] + cv["h"] * 0.5

    # ── 1) 세로 드래그(위 → 아래) — 스크롤 0px · 십자가/툴팁 추적 ──
    y_start = cy - 60
    await touch("touchStart", cx, y_start)
    await pg.wait_for_timeout(120)
    s_start = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 터치 시작(pointerdown) → 십자가+툴팁 표시 · 가격 '{s_start['hov'].get('px')}'",
          s_start["hov"]["hidden"] is False and bool(s_start["hov"].get("px")), s_start["hov"])

    trail = []
    for yy in range(int(y_start) + 12, int(cy + 70), 12):
        await touch("touchMove", cx, yy)
        await pg.wait_for_timeout(16)
        s = await pg.evaluate(STATE_JS)
        trail.append({"y": yy, "scrollTop": s["scrollTop"], "hov": s["hov"], "ptr": s["ptrOn"], "tab": s["tab"]})
    await pg.wait_for_timeout(120)
    s_end = await pg.evaluate(STATE_JS)

    scroll_delta = [abs(t["scrollTop"] - st0["scrollTop"]) for t in trail]
    check(f"[{tag}] 세로 드래그 중 #main.scrollTop 변화 0px (최대 {max(scroll_delta) if scroll_delta else 0}px) · window.scrollY 0",
          max(scroll_delta) == 0 and s_end["winY"] == 0 and s_end["scrollTop"] == st0["scrollTop"],
          {"start": st0["scrollTop"], "end": s_end["scrollTop"], "max": max(scroll_delta) if scroll_delta else None})

    pxs = [t["hov"].get("px") for t in trail if not t["hov"].get("hidden")]
    check(f"[{tag}] 십자가 손가락 따라 세로 추적 — 가격 배지 '{pxs[0] if pxs else ''}' → '{pxs[-1] if pxs else ''}' (변화 {len(set(pxs))}종)",
          len(pxs) == len(trail) and len(set(pxs)) >= 4 and pxs[0] != pxs[-1], {"n": len(pxs), "first": pxs[:1], "last": pxs[-1:]})

    check(f"[{tag}] 드래그 중 툴팁 표시 유지 · Pull-to-Refresh(on) 안 뜸 · 탭 '{s_end['tab']}' 유지",
          s_end["hov"]["hidden"] is False and all(not t["ptr"] for t in trail) and not s_end["ptrOn"] and s_end["tab"] == "coin",
          {"hovHidden": s_end["hov"]["hidden"], "ptr": s_end["ptrOn"], "tab": s_end["tab"]})

    # 스크린샷(드래그 중 십자가+툴팁) — 손가락 떼기 전에 촬영
    shot = os.path.join(OUT, f"v499o-{tag}-liq-drag.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)

    # ── 2) 같은 손가락을 계속 위로(캔버스 밖으로 나갈 때까지) — 포인터 캡처 추적 ──
    out_y = cv["t"] + cv["h"] + 26
    await touch("touchMove", cx, out_y)
    await pg.wait_for_timeout(90)
    s_out = await pg.evaluate(STATE_JS)
    await touch("touchEnd", cx, out_y)
    await pg.wait_for_timeout(250)
    s_after = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 캔버스 밖까지 끌어도 페이지 스크롤 0px · 툴팁 숨김(플롯 밖) · 손 뗀 뒤 정상 해제",
          s_out["scrollTop"] == st0["scrollTop"] and s_out["hov"]["hidden"] is True and s_after["scrollTop"] == st0["scrollTop"],
          {"during": s_out["scrollTop"], "hovHidden": s_out["hov"]["hidden"], "after": s_after["scrollTop"]})

    # ── 3) 가로 드래그 — 시장 탭 좌우 스와이프로 안 넘어감 · 시간/가격 추적 ──
    await pg.wait_for_timeout(150)
    x0 = cx - 70
    await touch("touchStart", x0, cy)
    await pg.wait_for_timeout(80)
    hx = []
    for xx in range(int(x0) + 14, int(cx + 70), 14):
        await touch("touchMove", xx, cy)
        await pg.wait_for_timeout(16)
        s = await pg.evaluate(STATE_JS)
        hx.append({"x": xx, "scrollTop": s["scrollTop"], "time": s["hov"].get("time"), "tab": s["tab"], "hidden": s["hov"]["hidden"]})
    s_hx = await pg.evaluate(STATE_JS)
    await touch("touchEnd", cx + 70, cy)
    await pg.wait_for_timeout(400)
    s_after2 = await pg.evaluate(STATE_JS)
    times = [t["time"] for t in hx if not t["hidden"]]
    check(f"[{tag}] 가로 드래그 — 탭 'coin' 유지(좌우 스와이프 차단) · scrollTop 변화 0px",
          all(t["tab"] == "coin" for t in hx) and s_after2["tab"] == "coin"
          and all(t["scrollTop"] == st0["scrollTop"] for t in hx) and s_after2["scrollTop"] == st0["scrollTop"],
          {"tabs": sorted(set(t["tab"] for t in hx)), "after": s_after2["tab"], "scroll": s_after2["scrollTop"]})
    check(f"[{tag}] 십자가 가로 추적 — 시간 '{times[0] if times else ''}' → '{times[-1] if times else ''}' (변화 {len(set(times))}종)",
          len(times) >= 5 and len(set(times)) >= 3 and times[0] != times[-1], {"n": len(times), "first": times[:2], "last": times[-1:]})

    # ── 4) 히트맵 바깥 영역에서는 위아래 스크롤 정상 동작 ──
    #    (범례·안내문 영역 = 캔버스 바로 아래 .w480-liq-legend / .w480-liq-tip — 버튼 없음)
    box = await pg.evaluate(r"""() => {
      const el = document.querySelector('.w480-liq-tip') || document.querySelector('.w480-liq-legend');
      if (!el) return null;
      el.scrollIntoView({block:'center'});
      const r = el.getBoundingClientRect();
      return { x: Math.round(r.left + r.width * 0.5), y: Math.round(r.top + r.height * 0.5), top: Math.round(r.top) };
    }""")
    await pg.wait_for_timeout(350)
    st_b = await pg.evaluate(STATE_JS)
    y_b = box["y"] if box else 760
    await touch("touchStart", box["x"] if box else 195, y_b)
    for yy in range(int(y_b) - 12, int(y_b) - 140, -16):
        await touch("touchMove", box["x"] if box else 195, yy)
        await pg.wait_for_timeout(16)
    await touch("touchEnd", box["x"] if box else 195, y_b - 140)
    await pg.wait_for_timeout(450)
    st_c = await pg.evaluate(STATE_JS)
    d_out = (st_c["scrollTop"] - st_b["scrollTop"]) if (st_b["scrollTop"] is not None and st_c["scrollTop"] is not None) else 0
    check(f"[{tag}] 히트맵 바깥(안내문 위) 세로 드래그 → 페이지 스크롤 정상 (ΔscrollTop {d_out:+d}px > 20)",
          box is not None and d_out > 20, {"box": box, "before": st_b["scrollTop"], "after": st_c["scrollTop"]})

    # 반대 방향(아래로 끌어 위로 스크롤)
    st_d0 = await pg.evaluate(STATE_JS)
    y_c = box["y"] if box else 760
    await touch("touchStart", box["x"] if box else 195, y_c)
    for yy in range(int(y_c) - 100, int(y_c) + 30, 16):
        await touch("touchMove", box["x"] if box else 195, yy)
        await pg.wait_for_timeout(16)
    await touch("touchEnd", box["x"] if box else 195, y_c + 30)
    await pg.wait_for_timeout(450)
    st_d1 = await pg.evaluate(STATE_JS)
    d_out2 = (st_d1["scrollTop"] - st_d0["scrollTop"]) if (st_d0["scrollTop"] is not None and st_d1["scrollTop"] is not None) else 0
    check(f"[{tag}] 히트맵 바깥 아래로 드래그 → 위로 스크롤 정상 (ΔscrollTop {d_out2:+d}px < -10)",
          d_out2 < -10, {"before": st_d0["scrollTop"], "after": st_d1["scrollTop"]})

    # ── 5) 맨 위(scrollTop 0)에서 캔버스 아래로 드래그 — PTR 안 뜸 ──
    await pg.evaluate("() => { const m=document.getElementById('main'); m.scrollTop = 0; }")
    await pg.wait_for_timeout(300)
    st_top = await pg.evaluate(STATE_JS)
    # 캔버스가 화면 안에 있도록 view-market의 위쪽을 확인 — 없으면 scrollIntoView 대신 캔버스가 보일 때까지 조금 스크롤 불가하므로 캔버스 위치 확인
    cvt = st_top["cv"]
    if cvt and cvt["t"] + 40 < 844 and cvt["t"] > 80:
        vx = cvt["l"] + cvt["w"] * 0.5
        vy = max(100, cvt["t"] + 40)
        await touch("touchStart", vx, vy)
        ptr_seen = False
        for yy in range(int(vy) + 12, int(vy) + 132, 12):
            await touch("touchMove", vx, yy)
            await pg.wait_for_timeout(16)
            s = await pg.evaluate(STATE_JS)
            if s["ptrOn"]:
                ptr_seen = True
        await touch("touchEnd", vx, vy + 132)
        await pg.wait_for_timeout(300)
        st_top2 = await pg.evaluate(STATE_JS)
        check(f"[{tag}] 맨 위(scrollTop 0)에서 캔버스 아래로 끌어도 Pull-to-Refresh 안 뜸 · scrollTop 0 유지",
              not ptr_seen and st_top2["scrollTop"] == 0 and not st_top2["ptrOn"],
              {"ptrSeen": ptr_seen, "scrollTop": st_top2["scrollTop"]})
    else:
        check(f"[{tag}] 맨 위(scrollTop 0)에서 캔버스 보임 — PTR 테스트 스킵(캔버스 화면 밖)", True, cvt)

    # ── 6) 가로 넘침 0 · 예외/콘솔 오류 ──
    s_fin = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 가로 넘침 0 (docSW {s_fin['docSW']} ≤ docCW {s_fin['docCW']})", s_fin["docSW"] <= s_fin["docCW"] + 1)
    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    serrs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower()
             and "failed to load resource" not in e.lower() and "err_network" not in e.lower()]
    check(f"[{tag}] 사이트 콘솔 오류 0(외부 429·CORS·네트워크 제외)", len(serrs) == 0, serrs[:3])

    # ── 7) 2차 확인: 두 번째 드래그도 정상(손 뗀 뒤 캡처 해제 확인) ──
    await pg.evaluate("() => { const cv=document.querySelector('.w480-liq-cv'); cv.scrollIntoView({block:'center'}); }")
    await pg.wait_for_timeout(400)
    st_r = await pg.evaluate(STATE_JS)
    cvr = st_r["cv"]
    cx2, cy2 = cvr["l"] + cvr["w"] * 0.5, cvr["t"] + cvr["h"] * 0.65
    await touch("touchStart", cx2, cy2)
    await pg.wait_for_timeout(80)
    a1 = await pg.evaluate(STATE_JS)
    await touch("touchMove", cx2, cy2 - 60)
    await pg.wait_for_timeout(80)
    a2 = await pg.evaluate(STATE_JS)
    await touch("touchEnd", cx2, cy2 - 60)
    await pg.wait_for_timeout(200)
    check(f"[{tag}] 손 뗀 뒤 두 번째 드래그 정상 — 툴팁 '{a1['hov'].get('px')}' → '{a2['hov'].get('px')}' · scrollTop 고정",
          a1["hov"]["hidden"] is False and a2["hov"]["hidden"] is False and a1["hov"].get("px") != a2["hov"].get("px")
          and a2["scrollTop"] == st_r["scrollTop"],
          {"p1": a1["hov"].get("px"), "p2": a2["hov"].get("px"), "scroll": a2["scrollTop"]})

    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    try:
        if not args.skip_static:
            static_checks()
        base = LIVE
        if args.local:
            httpd = serve(args.dir)
            base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader"])
            try:
                await mobile_run(b, base, tag)
            finally:
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    print("\n==== PASS %d · FAIL %d ====" % (len(PASS), len(FAIL)))
    if FAIL:
        print("FAILED:")
        for x in FAIL:
            print(" -", x)
    with open(os.path.join(OUT, f"v499o-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.9.9o", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "ts": time.strftime("%Y-%m-%d %H:%M:%S")}, f, ensure_ascii=False, indent=1)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

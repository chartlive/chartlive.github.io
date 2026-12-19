#!/usr/bin/env python3
"""v4.9.9j 검수 — ❓ 청산 히트맵 보는 법 2동그라미 심플판

  · 정적: 버전(4.9.9j — index ?v · sw ml-v4.9.9j · app.js · v480_widgets.js)
          · i18n 키(배지 2 + 2줄 설명 + 주의문) 4개국어 · 옛 3줄/옛 라벨 키 제거
          · SVG 320×140 · 점선 타원(ring) 2개 · 배지 2개 · 시간축 과거→현재
  · 브라우저 390×844: ❓ 보는 법 기본 접힘 → 펼침 · 박스/그림 넘침 0
          · SVG 글자 겹침 0 · 글자↔도형 겹침 0 · 배지 글자 배지 안 · 뷰박스 밖 0
          · 동그라미 2개가 ① 옛날 띠 · ② 지금 띠(현재가 위·아래 + 현재가 배지)를 감쌈
          · 설명 딱 2줄(+주의문) · 옛 문구(꺼짐·대기·색깔·가로축·실전 팁) 0
          · 4개국어(ko/en/zh/ja)
          · 회귀: 히트맵 24h · ETH 전환 · 📷 캡처 카드
  · 브라우저 1440×900: 가이드 펼침 넘침 0 · 겹침 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499j.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499j.py          # 라이브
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
import sys
import threading
import time

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8871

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
    wjs, wcss, app, sw, idx = rd("v480_widgets.js"), rd("v480_widgets.css"), rd("app.js"), rd("sw.js"), rd("index.html")

    check("버전 — v480_widgets.js '4.9.9j' · app.js 'v4.9.9j' · sw.js ml-v4.9.9j",
          "const VERSION = '4.9.9j';" in wjs and "const VERSION = 'v4.9.9j';" in app
          and "const VERSION = 'ml-v4.9.9j';" in sw)
    check("버전 — index.html 전 ?v= 쿼리 4.9.9j (4.9.9i 잔존 0)",
          "?v=4.9.9j" in idx and "?v=4.9.9i" not in idx, [l.strip() for l in idx.splitlines() if "4.9.9i" in l][:3])
    check("sw.js — 변경 이력에 v4.9.9j 한 줄", "v4.9.9j:" in sw)

    # i18n
    new_keys = ["liqExN1", "liqExN2", "liqExCur", "liqExPast", "liqExNow", "liqExWarn",
                "liqHelpL1K", "liqHelpL1", "liqHelpL1P", "liqHelpL2K", "liqHelpL2", "liqHelpL2P"]
    miss = [k for k in new_keys if not re.search(r"\b" + k + r":\s*\[", wjs)]
    check("i18n — 배지 2 + 2줄 설명 + 주의문 12키 4개국어 배열 수록", not miss, miss)
    gone = [k for k in ("liqHelpKColor", "liqHelpColor", "liqHelpKAxis", "liqHelpAxis", "liqHelpKTip",
                        "liqHelpTip", "liqEx1", "liqEx2", "liqEx3", "liqExWait", "liqExGone", "liqExTime")
            if re.search(r"\b" + k + r":\s*\[", wjs)]
    check("i18n — 옛 3줄·옛 라벨 키 12개 제거", gone == [], gone)

    check("배지(한국어) — ① 옛날 물량(청산됨) · ② 지금 남은 물량",
          "'① 옛날 물량(청산됨)'" in wjs and "'② 지금 남은 물량'" in wjs)
    check("설명(한국어) 1줄 — ① 왼쪽 밝은 띠 · 옛날에 쌓여 있던 물량 · (그 뒤 캔들이 뚫었으면 이미 청산됨!)",
          "'① 왼쪽 밝은 띠'" in wjs and "'옛날에 쌓여 있던 물량'" in wjs and "'(그 뒤 캔들이 뚫었으면 이미 청산됨!)'" in wjs)
    check("설명(한국어) 2줄 — ② 맨 오른쪽 밝은 띠 · 지금도 남아 있는 물량 · (앞으로 닿으면 터질 곳!)",
          "'② 맨 오른쪽 밝은 띠'" in wjs and "'지금도 남아 있는 물량'" in wjs and "'(앞으로 닿으면 터질 곳!)'" in wjs)
    check("주의문 — ※ 거래소 종합 추정 모델이라 참고 가격대로 보세요.",
          "'※ 거래소 종합 추정 모델이라 참고 가격대로 보세요.'" in wjs and "무조건 간다" not in wjs)

    # SVG 구조
    m = re.search(r'<svg class="w480-liq-help-svg" viewBox="0 0 320 140".*?</svg>', wjs, re.S)
    svg = m.group(0) if m else ""
    check("SVG — 320×140 뷰박스 · 그라데이션 hlY/hlBg", bool(svg) and 'id="hlY"' in svg and 'id="hlBg"' in svg)
    check("SVG — 옛 띠(x22 y44 w74 h7) · 오른쪽 위·아래 밝은 띠(x242 y58/86 w62 h8)",
          'x="22" y="44" width="74" height="7"' in svg and 'x="242" y="58" width="62" height="8"' in svg
          and 'x="242" y="86" width="62" height="8"' in svg)
    check("SVG — 점선 타원(ellipse.ring) 2개 · 동그라미(circle) 0 · ③ 번호 원 제거",
          svg.count('<ellipse class="ring"') == 2 and '<circle' not in svg
          and 'stroke-dasharray="5 3"' in svg and "cy=\"108\"" not in svg)
    check("SVG — 배지 2개(높이 16 · rx 8) + 가운데 글씨(exN1/exN2 ← liqExN1/liqExN2)",
          svg.count('height="16" rx="8" fill="#fde047"') == 2 and "${esc(exN1)}" in svg and "${esc(exN2)}" in svg
          and "exN1 = T('liqExN1')" in wjs and "exN2 = T('liqExN2')" in wjs)
    check("SVG — 현재가 노란 배지 + 점선(현재가 선) · 옛 꺼짐/대기/시간 라벨 제거",
          'width="${exCurW}" height="11"' in svg and 'stroke-dasharray="4 3"' in svg
          and "liqExGone" not in svg and "liqExWait" not in svg and "liqExTime" not in svg)
    check("SVG — 하단 시간축 과거 ────▶ 현재 (선 14→290 · 화살표 path 1 · liqExPast/liqExNow)",
          'x1="14" y1="125" x2="290" y2="125"' in svg and 'M290 121.6 L300 125 L290 128.4 Z' in svg
          and "T('liqExPast')" in svg and "T('liqExNow')" in svg)
    check("SVG — 캔들 12개 생성 코드 · 배지·현재가 폭 언어별 계산(exTw)",
          "const exCandles = [[28, 104, 112, 100, 115, 1]" in wjs and "const exTw = (s, fs)" in wjs
          and "exP1W = exTw(exN1, 9)" in wjs and "exP2W = exTw(exN2, 9)" in wjs)

    # 2줄 + 2동그라미 마크업
    check("가이드 2줄 마크업 — p.hl-old(b.k ①) · p.hl-now(b.k ②) · em 괄호 설명",
          '<p class="hl-old"><b class="k">' in wjs and '<p class="hl-now"><b class="k">' in wjs
          and '<em>${esc(T(\'liqHelpL1P\'))}</em>' in wjs and '<em>${esc(T(\'liqHelpL2P\'))}</em>' in wjs)
    check("가이드 2줄 다음 마지막 줄이 주의문(.w480-liq-help-warn) · 범례 ul 제거",
          re.search(r'hl-now".*?</p>\s*<p class="w480-liq-help-warn">', wjs, re.S) is not None
          and "w480-liq-help-ex-legend" not in wjs)
    check("옛 3줄 마크업(hl-color/기울기 막대/hl-axis/hl-tip) 제거",
          'hl-color' not in wjs and 'hl-axis' not in wjs and 'hl-tip' not in wjs and 'w480-liq-help-grad' not in wjs)

    # CSS
    check("CSS — .hl-old/.hl-now 여백 · em 괄호 스타일 · .k 굵은 키워드 유지",
          ".w480-liq-help p.hl-old{ margin-top:7px; }" in wcss and ".w480-liq-help p.hl-now{ margin-top:4px; }" in wcss
          and ".w480-liq-help em{ font-style:normal; font-size:9.5px; font-weight:750; color:#d8c8f5; }" in wcss
          and ".w480-liq-help .k{ display:inline; margin:0 4px 0 0; font-size:10px; font-weight:850; color:#fde68a; }" in wcss)
    check("CSS — 옛 규칙(.hl-color/.hl-axis/.hl-tip/그라데이션 막대/범례) 제거",
          all(x not in wcss for x in (".hl-color", ".hl-axis", ".hl-tip{", "w480-liq-help-grad", "w480-liq-help-ex-legend")))
    check("CSS — 가이드 박스/예시 그림/주의문 규칙 유지",
          ".w480-liq-help[hidden]{ display:none; }" in wcss and ".w480-liq-help-svg{ display:block; width:100%; height:auto;" in wcss
          and ".w480-liq-help .w480-liq-help-warn{" in wcss)


# ══════════════════════════════════════════════════════════════════════
# B) 브라우저 검사
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, js, timeout=20000, step=200):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


GUIDE_GEO_JS = """() => {
  const help = document.querySelector('#w480LiqHelp');
  const svg = help.querySelector('svg');
  const vb = svg.viewBox.baseVal;
  const cl = (s) => (s || '').replace(/\\s+/g, ' ').trim();
  const bb = (e) => { const b = e.getBBox(); return { x: b.x, y: b.y, w: b.width, h: b.height }; };
  const rects = [...svg.querySelectorAll('rect')].map((r) => Object.assign(bb(r), { fill: r.getAttribute('fill') || '', dashed: !!r.getAttribute('stroke-dasharray') }));
  const ellipses = [...svg.querySelectorAll('ellipse')].map((e) => ({ cx: +e.getAttribute('cx'), cy: +e.getAttribute('cy'), rx: +e.getAttribute('rx'), ry: +e.getAttribute('ry'), dash: !!e.getAttribute('stroke-dasharray'), stroke: e.getAttribute('stroke') || '', cls: e.getAttribute('class') || '' }));
  const circles = [...svg.querySelectorAll('circle')].map((c) => Object.assign(bb(c), { r: +c.getAttribute('r') }));
  const texts = [...svg.querySelectorAll('text')].map((t) => { const b = bb(t); b.t = cl(t.textContent); b.cls = t.getAttribute('class') || ''; b.cx = b.x + b.w / 2; return b; });
  const lines = [...svg.querySelectorAll('line')].map((l) => ({ x1: +l.getAttribute('x1'), y1: +l.getAttribute('y1'), x2: +l.getAttribute('x2'), y2: +l.getAttribute('y2'), dash: !!l.getAttribute('stroke-dasharray') }));
  const hr = help.getBoundingClientRect(), cr = document.querySelector('.w480-liq-card').getBoundingClientRect();
  const sr = svg.getBoundingClientRect();
  const ps = [...help.children].filter((e) => e.tagName === 'P');
  const kws = ps.map((p) => { const b = p.querySelector('b.k'); return b ? { txt: cl(b.textContent), w: getComputedStyle(b).fontWeight, disp: getComputedStyle(b).display, col: getComputedStyle(b).color } : null; }).filter(Boolean);
  const ems = ps.map((p) => { const e = p.querySelector('em'); return e ? { txt: cl(e.textContent), fst: getComputedStyle(e).fontStyle, col: getComputedStyle(e).color } : null; }).filter(Boolean);
  const sp = ps.map((p) => { const s = p.querySelector('span'); return s ? cl(s.innerText) : ''; });
  return {
    vb: [vb.x, vb.y, vb.width, vb.height], rects, ellipses, circles, texts, lines, paths: svg.querySelectorAll('path').length,
    box: { l: Math.round(hr.left), r: Math.round(hr.right), w: Math.round(hr.width), h: Math.round(hr.height), sw: help.scrollWidth, cw: help.clientWidth },
    card: { l: Math.round(cr.left), r: Math.round(cr.right) },
    svg: { w: Math.round(sr.width), h: Math.round(sr.height), l: Math.round(sr.left), r: Math.round(sr.right) },
    ps: ps.length, pcls: ps.map((p) => p.className), spans: sp,
    lastP: ps.length ? cl(ps[ps.length - 1].textContent) : '', lastCls: ps.length ? ps[ps.length - 1].className : '',
    kws, ems, text: cl(help.innerText), html: help.innerHTML
  };
}"""


def inter(a, b, minw=0.6, minh=0.6):
    ix = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    iy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
    return ix > minw and iy > minh, round(max(0, ix), 2), round(max(0, iy), 2)


def inside(a, b, tol=1.2):
    return (a["x"] >= b["x"] - tol and a["y"] >= b["y"] - tol
            and a["x"] + a["w"] <= b["x"] + b["w"] + tol and a["y"] + a["h"] <= b["y"] + b["h"] + tol)


def ring_covers(el, r, tol=1.0):
    """타원(el)이 사각형(r)의 네 모서리를 모두 품는가"""
    for px in (r["x"], r["x"] + r["w"]):
        for py in (r["y"], r["y"] + r["h"]):
            if ((px - el["cx"]) / (el["rx"] + tol)) ** 2 + ((py - el["cy"]) / (el["ry"] + tol)) ** 2 > 1.0:
                return False
    return True


def svg_audit(g):
    """SVG 안 겹침 검사 — 글자↔글자 0 · 글자↔도형(배지 글자는 배지 안) · 라벨 배지 안 · 뷰박스 밖 0"""
    texts, rects, ellipses = g["texts"], g["rects"], g["ellipses"]
    vw, vh = g["vb"][2], g["vb"][3]
    tt = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            ok, ix, iy = inter(texts[i], texts[j])
            if ok:
                tt.append([texts[i]["t"], texts[j]["t"], ix, iy])
    bad_shape = []
    small_rects = [r for r in rects if not (r["w"] > vw * 0.9 and r["h"] > vh * 0.9)]
    for t in texts:
        if t["cls"] == "lbl":
            continue
        for r in small_rects:
            ok, ix, iy = inter(t, r)
            if ok:
                bad_shape.append([t["t"], "rect", r["fill"], ix, iy])
        for e in ellipses:
            # 글자 네 모서리가 타원 안이면 겹침으로 본다
            if ring_covers(e, t, tol=0.0):
                bad_shape.append([t["t"], "ellipse"])
    lbl_out = [t["t"] for t in texts if t["cls"] == "lbl" and not any(inside(t, r) for r in small_rects)]
    oob = [t["t"] for t in texts if t["x"] < -0.5 or t["y"] < -0.5 or t["x"] + t["w"] > vw + 0.5 or t["y"] + t["h"] > vh + 0.5]
    # 글자가 배지 밖으로 삐져나왔는지: lbl 글자가 속한 사각형과의 좌우 여백
    pad = []
    for t in texts:
        if t["cls"] == "lbl":
            hosts = [r for r in small_rects if inside(t, r)]
            if hosts:
                h = hosts[0]
                pad.append(round(min(t["x"] - h["x"], h["x"] + h["w"] - (t["x"] + t["w"])), 2))
    return {"tt": tt, "shape": bad_shape, "lbl_out": lbl_out, "oob": oob, "pad": pad,
            "n_text": len(texts), "n_rect": len(rects), "n_ellipse": len(ellipses), "small_rects": small_rects}


async def open_coin_tab(pg):
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => { const t=[...document.querySelectorAll('#tabs .tab')].find(x=>x.getAttribute('data-tab')==='coin'); if(t) t.click(); }")
    return await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); const p=document.querySelector('.w480-liq-price'); return !!(h && h.classList.contains('on') && p && p.textContent.trim().startsWith('$')); }", 30000)


async def open_guide(pg):
    await wait_until(pg, "() => { const h=document.querySelector('[data-liq-help]'); return !!h; }", 8000)
    await pg.locator("[data-liq-help]").click()
    await pg.wait_for_timeout(450)


def svg_struct_checks(tag, g, a, lang="ko"):
    """그림 구조 — 타원 2개 · ①이 옛 띠를 감싸고 · ②가 오른쪽 위·아래 띠 + 현재가 배지를 감싼다"""
    el = g["ellipses"]
    sr = a["small_rects"]
    old_band = [r for r in sr if r["y"] <= 46 < r["y"] + r["h"] and r["x"] < 40 and r["w"] >= 60]
    up_band = [r for r in sr if r["y"] <= 60 < r["y"] + r["h"] and r["x"] >= 200]
    lo_band = [r for r in sr if r["y"] <= 88 < r["y"] + r["h"] and r["x"] >= 200]
    badge = [r for r in sr if r["h"] == 11 and r["x"] >= 250]
    pills = [r for r in sr if r["h"] == 16 and r["w"] >= 60]
    ok = (len(el) == 2 and all(e["dash"] for e in el) and len(old_band) == 1 and len(up_band) == 1
          and len(lo_band) == 1 and len(badge) == 1 and len(pills) == 2)
    r1, r2 = (sorted(el, key=lambda e: e["cx"]) + [{}, {}])[:2]
    ok = ok and ring_covers(r1, old_band[0]) and ring_covers(r2, up_band[0]) and ring_covers(r2, lo_band[0]) and ring_covers(r2, badge[0])
    check(f"[{tag}] 그림 구조 — 점선 타원 2개 · ①({r1.get('cx')},{r1.get('cy')}) 가 옛 띠 감쌈 · ②({r2.get('cx')},{r2.get('cy')}) 가 오른쪽 위·아래 띠 + 현재가 배지 감쌈 · 배지 2개",
          ok, {"el": el, "old": old_band, "up": up_band, "lo": lo_band, "badge": badge, "pills": len(pills)})
    return ok


async def mobile_run(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(800)

    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version })")
    check(f"[{tag}] 버전 — app {ver['app']} · ML_V480 {ver['w']}", ver["app"] == "v4.9.9j" and ver["w"] == "4.9.9j", ver)
    bad = await pg.evaluate("""() => { const L = window.ML_V480 && window.ML_V480._test && window.ML_V480._test.L; if (!L) return 'noL';
      return Object.keys(L).filter(k => !Array.isArray(L[k]) || L[k].length !== 4 || L[k].some(x => !String(x || '').trim())); }""")
    nk = await pg.evaluate("() => Object.keys(window.ML_V480._test.L).length")
    check(f"[{tag}] i18n 4개국어 무결성 — 전 {nk}키 4언어 완비(빈 항목 0)", bad == [], bad)

    okl = await open_coin_tab(pg)
    st0 = await pg.evaluate("""() => { const h=document.getElementById('w480LiqHost'); const help=h.querySelector('#w480LiqHelp'); const hb=h.querySelector('[data-liq-help]');
      return { on: h.classList.contains('on'), hidden: help.hidden, aria: hb.getAttribute('aria-expanded'),
               tf: [...h.querySelectorAll('.w480-liq-tfseg [data-tf]')].map(b=>b.textContent.trim()) }; }""")
    check(f"[{tag}] ❓ 보는 법 — 카드 표시 · 기본 접힘(가이드 hidden · aria-expanded=false) · 타임프레임 6칩",
          okl and st0["hidden"] is True and st0["aria"] == "false" and len(st0["tf"]) == 6, st0)

    await open_guide(pg)
    g = await pg.evaluate(GUIDE_GEO_JS)
    a = svg_audit(g)
    check(f"[{tag}] 가이드 펼침 — 박스 {g['box']['w']}×{g['box']['h']}px · 카드 안({g['box']['l']}~{g['box']['r']} ⊆ {g['card']['l']}~{g['card']['r']}) · 가로 넘침 0(sw {g['box']['sw']} ≤ cw {g['box']['cw']})",
          g["box"]["h"] >= 120 and g["box"]["l"] >= g["card"]["l"] and g["box"]["r"] <= g["card"]["r"]
          and g["box"]["sw"] <= g["box"]["cw"] + 1, g["box"])
    check(f"[{tag}] 예시 그림 — SVG {g['svg']['w']}×{g['svg']['h']}px(비율 {round(g['svg']['w'] / max(1, g['svg']['h']), 2)}:1 ≈ 320:140) · 박스 안 · 요소 {a['n_text']}글자·{a['n_rect']}사각형·타원 {a['n_ellipse']}·화살표 {g['paths']}",
          g["svg"]["w"] >= 230 and g["svg"]["l"] >= g["box"]["l"] and g["svg"]["r"] <= g["box"]["r"]
          and abs(g["svg"]["w"] / g["svg"]["h"] - 320 / 140) < 0.06 and g["paths"] == 1
          and a["n_ellipse"] == 2 and g["vb"] == [0, 0, 320, 140], {"svg": g["svg"], "vb": g["vb"]})
    check(f"[{tag}] 겹침 0 — 글자↔글자 {len(a['tt'])}건 · 글자↔도형 {len(a['shape'])}건 · 배지 밖 글자 {a['lbl_out']} · 뷰박스 밖 {a['oob']} · 배지 글자 좌우 여백 {a['pad']}",
          a["tt"] == [] and a["shape"] == [] and a["lbl_out"] == [] and a["oob"] == [] and all(p >= 1.5 for p in a["pad"]), a)
    svg_struct_checks(tag, g, a)

    svg_texts = [t["t"] for t in g["texts"]]
    check(f"[{tag}] 그림 글자 — 배지 '① 옛날 물량(청산됨)' · '② 지금 남은 물량' · 현재가 · 과거 · 현재 (총 {len(svg_texts)}개)",
          "① 옛날 물량(청산됨)" in svg_texts and "② 지금 남은 물량" in svg_texts and "현재가" in svg_texts
          and "과거" in svg_texts and "현재" in svg_texts and len(svg_texts) == 5, svg_texts)
    check(f"[{tag}] 시간축 — 과거·현재 두 글자뿐(가운데 '시간' 라벨 없음) · 화살표 path 1",
          svg_texts.count("과거") == 1 and svg_texts.count("현재") == 1 and "시간" not in svg_texts)

    kw = [k["txt"] for k in g["kws"]]
    check(f"[{tag}] 설명 딱 2줄 — 굵은 키워드 {kw}(인라인·앰버) · <p> {g['ps']}개(old/now/warn) · em 괄호 {len(g['ems'])}개",
          len(g["kws"]) == 2 and kw == ["① 왼쪽 밝은 띠", "② 맨 오른쪽 밝은 띠"]
          and all(k["w"] in ("850", "800", "900") and k["disp"] == "inline" and k["col"] == "rgb(253, 230, 138)" for k in g["kws"])
          and g["ps"] == 3 and g["pcls"] == ["hl-old", "hl-now", "w480-liq-help-warn"], g["kws"])
    check(f"[{tag}] 2줄 문구 — ① 옛날에 쌓여 있던 물량 · (그 뒤 캔들이 뚫었으면 이미 청산됨!) / ② 지금도 남아 있는 물량 · (앞으로 닿으면 터질 곳!)",
          "옛날에 쌓여 있던 물량" in g["spans"][0] and "(그 뒤 캔들이 뚫었으면 이미 청산됨!)" in g["spans"][0]
          and "지금도 남아 있는 물량" in g["spans"][1] and "(앞으로 닿으면 터질 곳!)" in g["spans"][1], g["spans"])
    check(f"[{tag}] em 괄호 — 기울임 없음(font-style normal) · 연보라색",
          all(e["fst"] == "normal" and e["col"] == "rgb(216, 200, 245)" for e in g["ems"]), g["ems"])
    check(f"[{tag}] 주의문 마지막 줄 — '{g['lastP']}'",
          g["lastP"] == "※ 거래소 종합 추정 모델이라 참고 가격대로 보세요." and "w480-liq-help-warn" in g["lastCls"])
    old_words = [w for w in ("꺼짐", "대기", "색깔", "가로축", "실전 팁", "뚫리면", "스윕", "무조건 간다") if w in g["text"]]
    check(f"[{tag}] 옛 문구·범례 잔존 0 (꺼짐·대기·색깔·가로축·실전 팁·뚫리면·스윕·무조건 간다)", old_words == [], old_words)

    await pg.evaluate("() => document.querySelector('.w480-liq-help').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(300)
    sp = os.path.join(OUT, f"v499j-{tag}-liq-guide.png")
    await pg.screenshot(path=sp)
    print("SHOT=" + sp)
    sp2 = os.path.join(OUT, f"v499j-{tag}-liq-guide-box.png")
    await pg.locator("#w480LiqHelp").screenshot(path=sp2)
    print("SHOT=" + sp2)
    sp3 = os.path.join(OUT, f"v499j-{tag}-liq-guide-svg.png")
    await pg.locator("#w480LiqHelp svg").screenshot(path=sp3)
    print("SHOT=" + sp3)

    # 회귀 — 가이드 펼친 상태에서 히트맵 24h → ETH → 캡처
    okh = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('BTC|24h|') === 0 && r.dataset.yticks; }", 70000)
    st = await pg.evaluate("""() => { const r=document.querySelector('.w480-liq'); const c=document.querySelector('.w480-liq-cv');
      return { heat: r.dataset.heat || '', yticks: r.dataset.yticks || '', xticks: r.dataset.xticks || '', badge: r.dataset.badge || '',
               cw: c ? c.width : 0, ch: c ? c.height : 0 }; }""") if okh else {}
    check(f"[{tag}] 회귀 히트맵 — {st.get('heat', '-')} · Y축 {st.get('yticks', 0)}눈금 · X축 {st.get('xticks', 0)} · 캔버스 {st.get('cw', 0)}×{st.get('ch', 0)}",
          okh and 10 <= int(st.get("yticks") or 0) <= 14 and int(st.get("xticks") or 0) >= 2 and st.get("cw", 0) > 300, st)
    await pg.locator('.w480-liq-seg [data-sym="ETH"]').click()
    oke = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return r && r.dataset.heat && r.dataset.heat.indexOf('ETH|') === 0; }", 70000)
    check(f"[{tag}] 회귀 ETH 전환 — {await pg.evaluate('() => document.querySelector(\".w480-liq\").dataset.heat')} · 가이드 유지({await pg.evaluate('() => !document.querySelector(\"#w480LiqHelp\").hidden')})",
          oke and await pg.evaluate("() => !document.querySelector('#w480LiqHelp').hidden"))
    await pg.locator("[data-liq-cap]").click()
    okc = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); const i=document.querySelector('#capImg'); return !!(m && !m.hidden && i && i.naturalWidth>0); }", 15000)
    cinfo = await pg.evaluate("() => ({ name: (typeof CAP !== 'undefined' ? CAP.name : ''), text: (typeof CAP !== 'undefined' ? CAP.text : '') })") if okc else {}
    check(f"[{tag}] 회귀 📷 캡처 카드 — '{cinfo.get('name', '-')}' · ETH/USDT", okc and "ETH/USDT" in cinfo.get("text", ""), cinfo)
    await pg.evaluate("() => { const c=document.querySelector('#capClose'); if(c) c.click(); }")
    await pg.wait_for_timeout(300)

    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    serrs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check(f"[{tag}] 사이트 콘솔 오류 0(외부 429·CORS 제외)", len(serrs) == 0, serrs[:3])
    await ctx.close()


LANG_EXPECT = {
    "en": {"n1": "① Old volume (closed)", "n2": "② Volume left now", "kw": ["① Left bright band", "② Far-right bright band"],
           "axis": ["past", "now"], "cur": "Last", "l1": "Volume that piled up back then", "l2": "Volume still sitting there now"},
    "zh": {"n1": "① 以前的量(已清算)", "n2": "② 现在剩下的量", "kw": ["① 左侧亮带", "② 最右侧亮带"],
           "axis": ["过去", "现在"], "cur": "现价", "l1": "以前累积的量", "l2": "现在仍然剩下的量"},
    "ja": {"n1": "① 昔の量(清算済み)", "n2": "② 今残っている量", "kw": ["① 左の明るい帯", "② 一番右の明るい帯"],
           "axis": ["過去", "現在"], "cur": "現在値", "l1": "昔積み上がっていた量", "l2": "今も残っている量"},
}


async def lang_run(browser, base_url, tag, lang):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    sep = "&" if "?" in base_url else "?"
    await pg.goto(base_url + sep + "lang=" + lang + "&nav=market&tab=coin&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(700)
    okl = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); return !!(h && h.classList.contains('on')); }", 25000)
    if not okl:
        okl = await open_coin_tab(pg)
    await open_guide(pg)
    g = await pg.evaluate(GUIDE_GEO_JS)
    a = svg_audit(g)
    exp = LANG_EXPECT[lang]
    svg_texts = [t["t"] for t in g["texts"]]
    kw = [k["txt"] for k in g["kws"]]
    check(f"[{tag}/{lang}] 가이드 — 박스 {g['box']['w']}×{g['box']['h']} · 넘침 0 · 글자 겹침 {len(a['tt'])} · 도형 겹침 {len(a['shape'])} · 밖 글자 {a['lbl_out']} · 뷰박스 밖 {a['oob']}",
          okl and g["box"]["sw"] <= g["box"]["cw"] + 1 and g["box"]["r"] <= g["card"]["r"] + 1
          and a["tt"] == [] and a["shape"] == [] and a["lbl_out"] == [] and a["oob"] == []
          and all(p >= 1.5 for p in a["pad"]), {"a": a, "box": g["box"]})
    check(f"[{tag}/{lang}] 그림 글자 {svg_texts}",
          exp["n1"] in svg_texts and exp["n2"] in svg_texts and exp["cur"] in svg_texts
          and exp["axis"][0] in svg_texts and exp["axis"][1] in svg_texts, svg_texts)
    check(f"[{tag}/{lang}] 2줄 키워드 {kw} · 문장 '{g['spans'][0][:34]}…' / '{g['spans'][1][:34]}…'",
          kw == exp["kw"] and exp["l1"] in g["spans"][0] and exp["l2"] in g["spans"][1] and g["ps"] == 3, g["spans"])
    svg_struct_checks(f"{tag}/{lang}", g, a)
    sp = os.path.join(OUT, f"v499j-{tag}-liq-guide-{lang}.png")
    await pg.evaluate("() => document.querySelector('.w480-liq-help').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(250)
    await pg.screenshot(path=sp)
    print("SHOT=" + sp)
    check(f"[{tag}/{lang}] JS 예외 0", len(perr) == 0, perr[:2])
    await ctx.close()


async def pc_run(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1,
                                    has_touch=False, is_mobile=False, locale="ko-KR", timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    sep = "&" if "?" in base_url else "?"
    await pg.goto(base_url + sep + "nav=market&tab=coin&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(700)
    okl = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); return !!(h && h.classList.contains('on')); }", 25000)
    if not okl:
        okl = await open_coin_tab(pg)
    await open_guide(pg)
    g = await pg.evaluate(GUIDE_GEO_JS)
    a = svg_audit(g)
    check(f"[{tag}] PC 가이드 — 박스 {g['box']['w']}×{g['box']['h']} · 그림 {g['svg']['w']}×{g['svg']['h']} · 넘침 0 · 글자 겹침 {len(a['tt'])} · 도형 겹침 {len(a['shape'])} · 밖 글자 {a['lbl_out']}",
          okl and g["box"]["sw"] <= g["box"]["cw"] + 1 and g["box"]["r"] <= g["card"]["r"] + 1
          and a["tt"] == [] and a["shape"] == [] and a["lbl_out"] == [] and a["oob"] == [] and g["svg"]["w"] >= 400, a)
    svg_struct_checks(f"{tag}/pc", g, a)
    await pg.evaluate("() => document.querySelector('#w480LiqHost').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(300)
    sp = os.path.join(OUT, f"v499j-{tag}-pc-liq-guide.png")
    await pg.screenshot(path=sp)
    print("SHOT=" + sp)
    check(f"[{tag}] JS 예외 0", len(perr) == 0, perr[:2])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--only", default="")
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
                if args.only in ("", "mobile"):
                    await mobile_run(b, base, tag)
                    for lg in ("en", "zh", "ja"):
                        await lang_run(b, base, tag, lg)
                if args.only in ("", "pc"):
                    await pc_run(b, base, tag)
            finally:
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.9j", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v499j-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

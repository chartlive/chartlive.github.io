#!/usr/bin/env python3
"""v4.9.9i 검수 — ❓ 청산 히트맵 보는 법 리뉴얼 (초보자 3초 이해 버전)

  · 정적: 버전(4.9.9i — index ?v · sw ml-v4.9.9i · app.js · v480_widgets.js)
          · i18n 키(보는 법 3줄 + 그림 라벨 · 시간축 과거/시간/현재 · 대기/꺼짐) 4개국어
          · SVG 320×152 · 시간축 화살표 · 꺼짐 점선 띠 · 3줄(.k 굵은 키워드)
  · 브라우저 390×844: ❓ 보는 법 기본 접힘 → 펼침 · 박스/그림 넘침 0
          · SVG 글자 겹침 0(글자↔글자) · 띠·원 밖 글자 겹침 0 · 글자는 도형 안
          · 범례 3줄 · 색깔/가로축/실전 팁 3줄 + 주의문 마지막 · 4개국어(ko/en/zh/ja)
          · 회귀: 히트맵 24h · ETH 전환 · 📷 캡처 카드
  · 브라우저 1440×900: 가이드 펼침 넘침 0 · 겹침 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499i.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499i.py          # 라이브
"""
import argparse
import asyncio
import base64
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

    check("버전 — v480_widgets.js '4.9.9i' · app.js 'v4.9.9i' · sw.js ml-v4.9.9i",
          "const VERSION = '4.9.9i';" in wjs and "const VERSION = 'v4.9.9i';" in app
          and "const VERSION = 'ml-v4.9.9i';" in sw)
    check("버전 — index.html 전 ?v= 쿼리 4.9.9i (4.9.9h 잔존 0)",
          "?v=4.9.9i" in idx and "?v=4.9.9h" not in idx, [l.strip() for l in idx.splitlines() if "4.9.9h" in l][:3])

    # i18n
    new_keys = ["liqHelpKColor", "liqHelpColor", "liqHelpKAxis", "liqHelpAxis", "liqHelpKTip", "liqHelpTip",
                "liqEx1", "liqEx2", "liqEx3", "liqExWait", "liqExGone", "liqExCur", "liqExPast", "liqExTime",
                "liqExNow", "liqExWarn"]
    miss = [k for k in new_keys if not re.search(r"\b" + k + r":\s*\[", wjs)]
    check("i18n — 보는 법 3줄 + 그림 라벨 16키 4개국어 배열 수록", not miss, miss)
    gone = [k for k in ("liqHelpPast", "liqHelpBand", "liqEx3a", "liqEx3b") if re.search(r"\b" + k + r":\s*\[", wjs)]
    check("i18n — 옛 4줄 문구 키(liqHelpPast·liqHelpBand·liqEx3a·liqEx3b) 제거", gone == [], gone)

    check("문구(한국어) — 색깔: 보라(적음)→초록→노랑(많음) · 좌우 색 의미 같음",
          "보라(적음) → 초록 → 노랑(많음)" in wjs and "왼쪽이든 오른쪽이든 색 의미는 같아요" in wjs)
    check("문구(한국어) — 가로축: 과거→현재 시간순 · 왼쪽 기록 / 맨 오른쪽이 지금",
          "과거 → 현재 시간순이에요" in wjs and "왼쪽은 그때 쌓였던 기록, 맨 오른쪽 끝이 지금!" in wjs)
    check("문구(한국어) — 실전 팁: 노란 띠 두꺼운 쪽으로 끌리는(스윕) 경우가 많아요",
          "노란 띠가 더 두꺼운 쪽으로 가격이 끌리는(스윕) 경우가 많아요" in wjs)
    check("범례 — ① 뚫리면 꺼짐 · ② 위: 숏 청산 대기 · ③ 아래: 얇음 · 주의문 유지(참고 가격대)",
          "① 뚫리면 꺼짐" in wjs and "② 위: 숏 청산 대기" in wjs and "③ 아래: 얇음" in wjs
          and "참고 가격대로 보세요" in wjs and "무조건 간다" in wjs)

    # SVG 구조
    m = re.search(r'<svg class="w480-liq-help-svg" viewBox="0 0 320 152".*?</svg>', wjs, re.S)
    svg = m.group(0) if m else ""
    check("SVG — 320×152 뷰박스 · 그라데이션 hlY/hlY2/hlBg", bool(svg) and 'id="hlY"' in svg and 'id="hlY2"' in svg and 'id="hlBg"' in svg)
    check("SVG — ① 대기 띠(형광 노랑, x16 w106) → ② 뚫린 자리 어두운 점선 띠(x132 w168 · stroke-dasharray)",
          'x="16" y="38" width="106" height="9"' in svg
          and 'x="132" y="38" width="168" height="9"' in svg and 'stroke-dasharray="3 3"' in svg)
    check("SVG — 현재가 기준 위 두꺼운 띠(h11) · 아래 얇은 띠(h4) · 현재가 점선 + 배지(언어별 폭 exCurW)",
          'x="204" y="62" width="100" height="11"' in svg and 'x="204" y="106" width="100" height="4"' in svg
          and 'stroke-dasharray="4 3"' in svg and 'width="${exCurW}"' in svg and "exCurW / 2" in svg)
    check("SVG — 하단 시간축: 선 + 오른쪽 화살표 삼각형 + 과거/시간/현재 라벨",
          'x1="14" y1="136" x2="292" y2="136"' in svg and 'M292 132.4 L300 136 L292 139.6 Z' in svg
          and "T('liqExPast')" in svg and "T('liqExTime')" in svg and "T('liqExNow')" in svg)
    check("SVG — ① ② ③ 번호 원(겹침 없게 띠 밖) · 띠 위 대기/꺼짐 글자(lbl)",
          svg.count('<circle cx=') == 3 and 'class="lbl"' in svg and "T('liqExWait')" in svg and "T('liqExGone')" in svg)
    check("SVG — 캔들 12개(초록 8 · 빨강 4) 생성 코드 · 띠를 뚫고 올라간 뒤 현재가로 내려옴",
          "const exCandles = [[26, 112, 121" in wjs and "].map((c) => {" in wjs
          and wjs.count("#22c55e") + wjs.count("#ef4444") >= 2)

    # 3줄 + CSS
    check("가이드 3줄 마크업 — hl-color(grad + 🎨) · hl-axis(⏳) · hl-tip(🧲) + b.k 굵은 키워드",
          '<p class="hl-color"><i class="w480-liq-help-grad"></i><b class="k">🎨 ' in wjs
          and '<p class="hl-axis"><b class="k">⏳ ' in wjs and '<p class="hl-tip"><b class="k">🧲 ' in wjs)
    check("가이드 3줄 다음 마지막 줄이 주의문(.w480-liq-help-warn)",
          re.search(r'hl-tip".*?</p>\s*<p class="w480-liq-help-warn">', wjs, re.S) is not None)
    check("CSS — .k 인라인 굵은 키워드(font-weight 850 · 앰버) · p 블록 흐름",
          ".w480-liq-help .k{ display:inline; margin:0 4px 0 0; font-size:10px; font-weight:850;" in wcss
          and ".w480-liq-help p{ margin:3px 0 0; display:block;" in wcss)
    check("CSS — 가이드 박스/예시 그림/범례/주의문 규칙 유지",
          ".w480-liq-help[hidden]{ display:none; }" in wcss and ".w480-liq-help-svg{ display:block; width:100%; height:auto;" in wcss
          and ".w480-liq-help-ex-legend{" in wcss and ".w480-liq-help .w480-liq-help-warn{" in wcss)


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
  const circles = [...svg.querySelectorAll('circle')].map((c) => Object.assign(bb(c), { r: +c.getAttribute('r') }));
  const texts = [...svg.querySelectorAll('text')].map((t) => Object.assign(bb(t), { t: cl(t.textContent), cls: t.getAttribute('class') || '', fs: +t.getAttribute('font-size') || 0 }));
  const lines = [...svg.querySelectorAll('line')].map((l) => ({ x1: +l.getAttribute('x1'), y1: +l.getAttribute('y1'), x2: +l.getAttribute('x2'), y2: +l.getAttribute('y2'), dash: !!l.getAttribute('stroke-dasharray') }));
  const hr = help.getBoundingClientRect(), cr = document.querySelector('.w480-liq-card').getBoundingClientRect();
  const sr = svg.getBoundingClientRect();
  const ps = [...help.children].filter((e) => e.tagName === 'P');
  const kws = ps.map((p) => { const b = p.querySelector('b.k'); return b ? { txt: cl(b.textContent), w: getComputedStyle(b).fontWeight, disp: getComputedStyle(b).display, col: getComputedStyle(b).color } : null; }).filter(Boolean);
  const legend = [...help.querySelectorAll('.w480-liq-help-ex-legend li')].map((li) => cl(li.innerText));
  return {
    vb: [vb.x, vb.y, vb.width, vb.height], rects, circles, texts, lines, paths: svg.querySelectorAll('path').length,
    box: { l: Math.round(hr.left), r: Math.round(hr.right), w: Math.round(hr.width), h: Math.round(hr.height), sw: help.scrollWidth, cw: help.clientWidth },
    card: { l: Math.round(cr.left), r: Math.round(cr.right) },
    svg: { w: Math.round(sr.width), h: Math.round(sr.height), l: Math.round(sr.left), r: Math.round(sr.right) },
    ps: ps.length, lastP: ps.length ? cl(ps[ps.length - 1].textContent) : '',
    lastCls: ps.length ? ps[ps.length - 1].className : '', kws, legend,
    text: cl(help.innerText)
  };
}"""


def inter(a, b, minw=0.6, minh=0.6):
    ix = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    iy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
    return ix > minw and iy > minh, round(max(0, ix), 2), round(max(0, iy), 2)


def inside(a, b, tol=1.2):
    return (a["x"] >= b["x"] - tol and a["y"] >= b["y"] - tol
            and a["x"] + a["w"] <= b["x"] + b["w"] + tol and a["y"] + a["h"] <= b["y"] + b["h"] + tol)


def svg_audit(g):
    """SVG 안 겹침 검사 — 글자↔글자 0 · 띠/원 밖 글자 겹침 0 · lbl 은 띠 안, num 은 원 안 · 뷰박스 밖 0"""
    texts, rects, circles = g["texts"], g["rects"], g["circles"]
    vw, vh = g["vb"][2], g["vb"][3]
    tt = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            ok, ix, iy = inter(texts[i], texts[j])
            if ok:
                tt.append([texts[i]["t"], texts[j]["t"], ix, iy])
    bad_shape = []
    for t in texts:
        if t["cls"] in ("lbl", "num"):
            continue
        for r in rects:
            if r["w"] > vw * 0.9 and r["h"] > vh * 0.9:
                continue  # 배경 사각형은 글자를 품는 게 정상
            ok, ix, iy = inter(t, r)
            if ok:
                bad_shape.append([t["t"], "rect", r["fill"], ix, iy])
        for c in circles:
            ok, ix, iy = inter(t, c)
            if ok:
                bad_shape.append([t["t"], "circle", ix, iy])
    lbl_out = [t["t"] for t in texts if t["cls"] == "lbl" and not any(inside(t, r) for r in rects)]
    num_out = [t["t"] for t in texts if t["cls"] == "num" and not any(inside(t, c) for c in circles)]
    oob = [t["t"] for t in texts if t["x"] < -0.5 or t["y"] < -0.5 or t["x"] + t["w"] > vw + 0.5 or t["y"] + t["h"] > vh + 0.5]
    return {"tt": tt, "shape": bad_shape, "lbl_out": lbl_out, "num_out": num_out, "oob": oob,
            "n_text": len(texts), "n_rect": len(rects), "n_circle": len(circles)}


async def open_coin_tab(pg, lang_note=""):
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => { const t=[...document.querySelectorAll('#tabs .tab')].find(x=>x.getAttribute('data-tab')==='coin'); if(t) t.click(); }")
    ok = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); const p=document.querySelector('.w480-liq-price'); return !!(h && h.classList.contains('on') && p && p.textContent.trim().startsWith('$')); }", 30000)
    return ok


async def open_guide(pg):
    if await wait_until(pg, "() => { const h=document.querySelector('[data-liq-help]'); return !!h; }", 8000):
        pass
    await pg.locator("[data-liq-help]").click()
    await pg.wait_for_timeout(450)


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

    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version, sw: (navigator.serviceWorker && navigator.serviceWorker.controller) ? 1 : 0 })")
    check(f"[{tag}] 버전 — app {ver['app']} · ML_V480 {ver['w']}", ver["app"] == "v4.9.9i" and ver["w"] == "4.9.9i", ver)
    bad = await pg.evaluate("""() => { const L = window.ML_V480 && window.ML_V480._test && window.ML_V480._test.L; if (!L) return 'noL';
      return Object.keys(L).filter(k => !Array.isArray(L[k]) || L[k].length !== 4 || L[k].some(x => !String(x || '').trim())); }""")
    nk = await pg.evaluate("() => Object.keys(window.ML_V480._test.L).length")
    check(f"[{tag}] i18n 4개국어 무결성 — 전 {nk}키 4언어 완비(빈 항목 0)", bad == [], bad)

    okl = await open_coin_tab(pg)
    st0 = await pg.evaluate("""() => { const h=document.getElementById('w480LiqHost'); const help=h.querySelector('#w480LiqHelp'); const hb=h.querySelector('[data-liq-help]');
      return { on: h.classList.contains('on'), hidden: help.hidden, aria: hb.getAttribute('aria-expanded'),
               tf: [...h.querySelectorAll('.w480-liq-tfseg [data-tf]')].map(b=>b.textContent.trim()) }; }""")
    check(f"[{tag}] ❓ 보는 법 — 카드 표시 · 기본 접힘(가이드 hidden · aria-expanded=false) · 타임프레임 6칩 {st0['tf']}",
          okl and st0["hidden"] is True and st0["aria"] == "false" and len(st0["tf"]) == 6, st0)

    await open_guide(pg)
    g = await pg.evaluate(GUIDE_GEO_JS)
    a = svg_audit(g)
    check(f"[{tag}] 가이드 펼침 — 박스 {g['box']['w']}×{g['box']['h']}px · 카드 안({g['box']['l']}~{g['box']['r']} ⊆ {g['card']['l']}~{g['card']['r']}) · 가로 넘침 0(sw {g['box']['sw']} ≤ cw {g['box']['cw']})",
          g["box"]["h"] >= 200 and g["box"]["l"] >= g["card"]["l"] and g["box"]["r"] <= g["card"]["r"]
          and g["box"]["sw"] <= g["box"]["cw"] + 1, g["box"])
    check(f"[{tag}] 미니 그림 — SVG {g['svg']['w']}×{g['svg']['h']}px(비율 {round(g['svg']['w'] / max(1, g['svg']['h']), 2)}:1 ≈ 320:152) · 박스 안 · 요소 {a['n_text']}글자·{a['n_rect']}띠·{a['n_circle']}원·화살표 {g['paths']}",
          g["svg"]["w"] >= 230 and g["svg"]["l"] >= g["box"]["l"] and g["svg"]["r"] <= g["box"]["r"]
          and abs(g["svg"]["w"] / g["svg"]["h"] - 320 / 152) < 0.06 and g["paths"] == 1
          and a["n_circle"] == 3 and a["n_text"] >= 9, {"svg": g["svg"], "audit": {k: a[k] for k in ("n_text", "n_rect", "n_circle")}})
    check(f"[{tag}] 겹침 0 — 글자↔글자 {len(a['tt'])}건 · 띠/원 밖 글자 겹침 {len(a['shape'])}건 · 띠 안 라벨 이탈 {a['lbl_out']} · 원 안 숫자 이탈 {a['num_out']} · 뷰박스 밖 {a['oob']}",
          a["tt"] == [] and a["shape"] == [] and a["lbl_out"] == [] and a["num_out"] == [] and a["oob"] == [], a)
    dash_bands = [r for r in g["rects"] if r["dashed"]]
    thick = [r for r in g["rects"] if r["h"] >= 9]
    check(f"[{tag}] 그림 구조 — 점선 꺼짐 띠 {len(dash_bands)}개 · 두꺼운 띠 {len(thick)}개(① 대기·② 위) · 현재가 배지 안 글자 = '{[t['t'] for t in g['texts'] if t['cls'] == 'lbl'][-1] if [t for t in g['texts'] if t['cls'] == 'lbl'] else '-'}'",
          len(dash_bands) == 1 and len(thick) >= 2)
    want = ["① 뚫리면 꺼짐", "② 위: 숏 청산 대기", "③ 아래: 얇음"]
    check(f"[{tag}] 범례 3줄 — {' | '.join(g['legend'])}",
          len(g["legend"]) == 3 and all(w in g["legend"][i] for i, w in enumerate(want)), g["legend"])
    kw = [k["txt"] for k in g["kws"]]
    check(f"[{tag}] 설명 3줄 — 굵은 키워드 {kw}(인라인·앰버) · <p> {g['ps']}개 · 마지막 줄 주의문({g['lastCls']})",
          len(g["kws"]) == 3 and all(k["w"] in ("850", "800", "900") and k["disp"] == "inline" and k["col"] == "rgb(253, 230, 138)" for k in g["kws"])
          and g["ps"] == 4 and "w480-liq-help-warn" in g["lastCls"], g["kws"])
    check(f"[{tag}] 3줄 문구 — 색깔(보라→초록→노랑) · 가로축(과거→현재) · 팁(스윕) · 주의문 마지막",
          "보라(적음)" in g["text"] and "과거 → 현재" in g["text"] and "스윕" in g["text"]
          and "참고 가격대" in g["lastP"], g["text"][:120])
    axis = [t["t"] for t in g["texts"] if t["y"] > 138]
    check(f"[{tag}] 하단 시간축 — 과거·시간·현재 라벨 {axis} · 화살표 path 1",
          "과거" in axis and "시간" in axis and "현재" in axis and g["paths"] == 1, axis)

    await pg.evaluate("() => document.querySelector('.w480-liq-help').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(300)
    sp = os.path.join(OUT, f"v499i-{tag}-liq-guide.png")
    await pg.screenshot(path=sp)
    print("SHOT=" + sp)
    sp2 = os.path.join(OUT, f"v499i-{tag}-liq-guide-box.png")
    await pg.locator("#w480LiqHelp").screenshot(path=sp2)
    print("SHOT=" + sp2)
    sp3 = os.path.join(OUT, f"v499i-{tag}-liq-guide-svg.png")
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
    "en": {"kw": ["🎨 Colour", "⏳ Time axis", "🧲 Tip"], "axis": ["past", "time", "now"], "legend": "Broken through"},
    "zh": {"kw": ["🎨 颜色", "⏳ 横轴", "🧲 实战技巧"], "axis": ["过去", "时间", "现在"], "legend": "被突破"},
    "ja": {"kw": ["🎨 色", "⏳ 横軸", "🧲 実戦のコツ"], "axis": ["過去", "時間", "現在"], "legend": "突破されると消灯"},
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
    axis = [t["t"] for t in g["texts"] if t["y"] > 138]
    kw = [k["txt"] for k in g["kws"]]
    check(f"[{tag}/{lang}] 가이드 — 박스 {g['box']['w']}×{g['box']['h']} · 넘침 0 · 글자 겹침 {len(a['tt'])} · 도형 겹침 {len(a['shape'])} · 뷰박스 밖 {a['oob']}",
          okl and g["box"]["sw"] <= g["box"]["cw"] + 1 and g["box"]["r"] <= g["card"]["r"] + 1
          and a["tt"] == [] and a["shape"] == [] and a["lbl_out"] == [] and a["num_out"] == [] and a["oob"] == [], a)
    check(f"[{tag}/{lang}] 3줄 키워드 {kw} · 시간축 {axis} · 범례 '{exp['legend']}'",
          all(e in kw for e in exp["kw"]) and all(e in axis for e in exp["axis"]) and exp["legend"] in " ".join(g["legend"]),
          {"kw": kw, "axis": axis, "legend": g["legend"]})
    sp = os.path.join(OUT, f"v499i-{tag}-liq-guide-{lang}.png")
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
    check(f"[{tag}] PC 가이드 — 박스 {g['box']['w']}×{g['box']['h']} · 그림 {g['svg']['w']}×{g['svg']['h']} · 넘침 0 · 글자 겹침 {len(a['tt'])} · 도형 겹침 {len(a['shape'])}",
          okl and g["box"]["sw"] <= g["box"]["cw"] + 1 and g["box"]["r"] <= g["card"]["r"] + 1
          and a["tt"] == [] and a["shape"] == [] and a["oob"] == [] and g["svg"]["w"] >= 400, a)
    await pg.evaluate("() => document.querySelector('#w480LiqHost').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(300)
    sp = os.path.join(OUT, f"v499i-{tag}-pc-liq-guide.png")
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
    rep = {"version": "v4.9.9i", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v499i-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

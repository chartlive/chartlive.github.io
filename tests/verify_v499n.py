#!/usr/bin/env python3
"""v4.9.9n 검수 — ❓ 초보자용 ? 도움말 팝오버 (주요 지표·기능 일괄) + 청산맵 '보는 법' 정리

  · 정적: 버전(4.9.9n — index ?v · sw ml-v4.9.9n · app.js · v480_widgets.js) · sw 이력
          · ML_HELP_UI 4개국어 · ML_HELP_ITEMS 11개 항목(ko/en/zh/ja 모두 t/one/dir/tip 비어있지 않음)
          · index.html — trend·heat 정적 ? 버튼 · 청산맵 제목 옆 ? 버튼(liqmap) · 보는 법 ❓ 제거
          · 청산맵 보는 법 박스 — 데이터 출처 블록 제거(제목 옆 ? 팝오버로 이동) · paintSrc → window.ML_LIQ_SRC
  · 브라우저 390×844 (ko):
          · 홈 — 공포·탐욕 / VIX / 투자자 매매동향 / 해외 추정가 / 김치프리미엄 ? 버튼 · 클릭 → 팝오버 오픈
            · 3단 카드(① 한 줄 뜻 ② 오르면/내리면? ③ 실전 팁) · 넘침/겹침 0 · 닫기(버튼/바깥/ESC) 정상
          · 시장>암호화폐 — 청산맵 제목 옆 ? · 제목+? 줄바꿈/겹침 0 · 팝오버에 실제 exchanges/realExchanges
            데이터 출처(모델/실청산/Bitget 자동 합류 안내) · '보는 법' ❓ 없음 · 보는 법 박스에 출처 없음
          · 시장>암호화폐 — OKX 롱숏비율·OI ? 버튼 · 클릭 → 팝오버
          · 시장>선물 — 선물 야간/주간 마감 ? · 시장>반도체 — D램 현물가 ? · 시장>채권 — 채권·국채 금리 ?
          · 미장 히트맵 모달 — 제목 옆 ? (모달 위로 팝오버)
          · JS 예외 0 · 콘솔 오류 0 · 가로 넘침 0
  · 4개국어(en/zh/ja) — 홈 공포·탐욕 팝오버 · 해외 추정가 팝오버 · 청산맵 제목+? 줄바꿈/겹침 0 ·
          liqmap 팝오버 데이터 출처 라벨 · 보는 법 버튼/박스 제목(❓ 없음)
  · PC 1440 — 홈 ? · 팝오버 · 청산맵 제목+?

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499n.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499n.py          # 라이브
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
PORT = 8901
VER = "4.9.9n"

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
HELP_IDS = ["fng", "vix", "trend", "futclose", "ovref", "heat", "dram", "kimchi", "liqoi", "bond", "liqmap"]


def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    a, css, ix, sw, wz = rd("app.js"), rd("styles.css"), rd("index.html"), rd("sw.js"), rd("v480_widgets.js")

    check("버전 — app.js 'v4.9.9n' · v480_widgets.js '4.9.9n' · sw.js 'ml-v4.9.9n'",
          "const VERSION = 'v4.9.9n';" in a and "const VERSION = '4.9.9n';" in wz
          and "const VERSION = 'ml-v4.9.9n';" in sw)
    check("버전 — index.html 전 ?v= 쿼리 4.9.9n (4.9.9m 잔존 0)",
          "?v=4.9.9n" in ix and "?v=4.9.9m" not in ix and ix.count("?v=4.9.9n") >= 15,
          [l.strip() for l in ix.splitlines() if "4.9.9m" in l][:3])
    check("sw.js — 변경 이력에 v4.9.9n · 캐시 ml-v4.9.9n",
          "v4.9.9n:" in sw and "캐시 ml-v4.9.9n" in sw)

    # ML_HELP 사전 구조
    m = re.search(r"const ML_HELP_UI = (\{.*?\n\});\n", a, re.S)
    ok_ui = False
    ui = None
    if m:
        try:
            ui = json.loads(m.group(1))
            ok_ui = all(k in ui and all(x in ui[k] and ui[k][x] for x in ("one", "dir", "tip", "src", "close", "help", "modelLbl", "realLbl", "bitgetNote")) for k in ("ko", "en", "zh", "ja"))
        except Exception as e:
            ok_ui = False
    check("ML_HELP_UI — 4개국어(ko/en/zh/ja) 라벨 9종 모두 존재", ok_ui, list(ui.keys()) if ui else None)

    m2 = re.search(r"const ML_HELP_ITEMS = (\{.*?\n\});\n", a, re.S)
    ok_it = False
    miss = []
    if m2:
        try:
            items = json.loads(m2.group(1))
            for hid in HELP_IDS:
                if hid not in items:
                    miss.append(hid + ":missing")
                    continue
                for lg in ("ko", "en", "zh", "ja"):
                    d = items[hid].get(lg) or {}
                    for k in ("t", "one", "dir", "tip"):
                        if not str(d.get(k, "")).strip():
                            miss.append(hid + "/" + lg + "/" + k)
            ok_it = (len(miss) == 0)
        except Exception as e:
            miss.append(str(e))
    check("ML_HELP_ITEMS — 11개 항목(fng·vix·trend·futclose·ovref·heat·dram·kimchi·liqoi·bond·liqmap) × 4개국어 t/one/dir/tip 완비",
          ok_it, miss[:8])

    check("app.js — mlHelpBtn/mlHelpInit/mlHelpOpen/mlHelpClose · document 캡처 단계 클릭 · ESC 닫기 · 바깥 탭 닫기",
          "function mlHelpBtn(id)" in a and "function mlHelpInit()" in a and "function mlHelpOpen(id, from)" in a
          and "function mlHelpClose()" in a and ".closest('.ml-help-btn')" in a
          and "e.preventDefault(); e.stopPropagation();" in a and "e.key === 'Escape'" in a
          and "mlHelpInit();" in a)
    check("app.js — ? 버튼 배치: fng·vix(공포·탐욕/VIX) · ovref(ovCardHtml) · dram(D램 현물가) · 지수 선물(futclose) · 채권(bond)",
          "${mlHelpBtn('fng')}" in a and "${mlHelpBtn('vix')}" in a and "${mlHelpBtn('ovref')}" in a
          and "mlHelpBtn('dram')" in a and "mlHelpBtn('futclose')" in a and "mlHelpBtn('bond')" in a)
    check("index.html — static ? 버튼: 실시간 투자자 매매동향(trend) · 미장 히트맵(heat) + heat-ttl-row",
          'data-help="trend"' in ix and 'data-help="heat"' in ix and 'class="heat-ttl-row"' in ix)

    # 청산맵 변경 (v4.9.9n 스티어링)
    check("청산맵 — 제목 옆 ? 버튼(liqmap) + w480-hd-b 래퍼",
          "class=\"w480-hd-b\"><b>${esc(T('liqTitle'))}</b><button type=\"button\" class=\"ml-help-btn\" data-help=\"liqmap\"" in wz)
    check("청산맵 — 보는 법 버튼 ❓ 제거(마크업·applyHelp 둘 다) · 박스 제목 ❓ 제거",
          ">${esc(T('liqHelpBtn'))} ▾</button>" in wz
          and "❓ ${esc(T('liqHelpBtn'))}" not in wz
          and "helpBtn.innerHTML = esc(T('liqHelpBtn')) + (helpOpen ? ' ▴' : ' ▾');" in wz
          and "'❓ ' + esc(T('liqHelpBtn'))" not in wz
          and "<b>❓ ${esc(T('liqHelpTitle'))}</b>" not in wz
          and "<b>${esc(T('liqHelpTitle'))}</b>" in wz)
    check("청산맵 — 보는 법 박스 안 📊 데이터 출처 블록 제거(2동그라미+2줄+주의문만) · paintSrc → window.ML_LIQ_SRC",
          "w480-liq-help-src" not in wz and "window.ML_LIQ_SRC = { model: m.slice(), real: r.slice() }" in wz)
    check("청산맵 — OKX 롱숏비율·OI 메타에 ? 버튼(liqoi) · i18n helpAria 4개국어",
          "data-help=\"liqoi\"" in wz and "helpAria: ['도움말', 'Help', '帮助', 'ヘルプ']," in wz)
    check("김치프리미엄 카드 — 제목 옆 ? 버튼(kimchi) + w480-hd-b",
          "class=\"w480-hd-b\"><b>${esc(T('kcTitle'))}</b><button type=\"button\" class=\"ml-help-btn\" data-help=\"kimchi\"" in wz)
    check("CSS — .ml-help-btn(18px 동그라미·터치영역 확대) · #mlHelpPop 공용 바텀시트(.mlhelp) · 4개국어 라벨과 별개",
          ".ml-help-btn{" in css and ".ml-help-btn::after{" in css and ".mlhelp{" in css
          and ".mlhelp-back{" in css and "#mlHelpWrap.on .mlhelp{" in css and ".heat-ttl-row{" in css)


# ══════════════════════════════════════════════════════════════════════
# B) 브라우저 검사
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


POP_JS = r"""() => {
  const wrap = document.getElementById('mlHelpWrap'), pop = document.getElementById('mlHelpPop');
  if (!wrap || !pop) return null;
  const body = document.getElementById('mlHelpBody');
  const ttl = document.getElementById('mlHelpTitle');
  const x = document.getElementById('mlHelpClose'), ok = document.getElementById('mlHelpOk');
  const rel = pop.getBoundingClientRect();
  const secs = [...body.querySelectorAll('.mlhelp-sec')].map(e => {
    const r = e.getBoundingClientRect();
    return { k: (e.querySelector('.mlhelp-k')||{}).textContent || '', t: (e.querySelector('p')||{}).textContent || '',
             top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right),
             sw: e.scrollWidth, cw: e.clientWidth };
  });
  const tr = ttl.getBoundingClientRect(), xr = x.getBoundingClientRect(), orr = ok.getBoundingClientRect();
  const sr = body.querySelector('.mlhelp-src');
  const srr = sr ? sr.getBoundingClientRect() : null;
  return {
    hidden: wrap.hidden, on: wrap.classList.contains('on'),
    title: ttl.textContent, bodyText: body.innerText.replace(/\s+/g, ' ').slice(0, 900),
    secs, nsec: secs.length,
    src: sr ? sr.innerText.replace(/\s+/g, ' ').trim() : '',
    srcLines: sr ? [...sr.querySelectorAll('p')].map(p => p.textContent.replace(/\s+/g, ' ').trim()) : [],
    pop: { l: Math.round(rel.left), r: Math.round(rel.right), t: Math.round(rel.top), b: Math.round(rel.bottom), w: Math.round(rel.width), h: Math.round(rel.height),
           sw: pop.scrollWidth, cw: pop.clientWidth },
    titleX: { tlr: Math.round(tr.right), xl: Math.round(xr.left) },
    okRect: { t: Math.round(orr.top), b: Math.round(orr.bottom) },
    bodyOverflow: body.scrollWidth - body.clientWidth,
    vw: window.innerWidth, vh: window.innerHeight,
    closeLabel: x.getAttribute('aria-label'), okTxt: ok.textContent.trim(),
  };
}"""

HELP_BTN_JS = r"""(id) => {
  const b = document.querySelector('.ml-help-btn[data-help="' + id + '"]');
  if (!b) return null;
  const r = b.getBoundingClientRect();
  return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
           vis: !!(b.offsetWidth || b.offsetHeight), txt: b.textContent.trim(), aria: b.getAttribute('aria-label'),
           sw: b.scrollWidth, cw: b.clientWidth };
}"""


async def open_help(pg, help_id):
    await pg.evaluate("(id) => { const b = document.querySelector('.ml-help-btn[data-help=\"' + id + '\"]'); if (b) b.click(); }", help_id)
    await wait_until(pg, "() => { const w=document.getElementById('mlHelpWrap'); return !!(w && !w.hidden && w.classList.contains('on')); }", 4000)
    await pg.wait_for_timeout(240)
    return await pg.evaluate(POP_JS)


async def close_help(pg, how="ok"):
    if how == "ok":
        await pg.evaluate("() => document.getElementById('mlHelpOk').click()")
    elif how == "x":
        await pg.evaluate("() => document.getElementById('mlHelpClose').click()")
    elif how == "back":
        await pg.evaluate("() => document.getElementById('mlHelpBack').click()")
    elif how == "esc":
        await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(320)
    return await pg.evaluate("() => document.getElementById('mlHelpWrap').hidden")


def pop_ok(p, title, nsec=3, label_one="① 한 줄 뜻"):
    if not p:
        return False
    return (p["hidden"] is False and p["title"] == title and p["nsec"] == nsec
            and p["secs"][0]["k"] == label_one
            and p["pop"]["sw"] <= p["pop"]["cw"] + 1
            and p["bodyOverflow"] <= 1
            and p["pop"]["l"] >= -1 and p["pop"]["r"] <= p["vw"] + 1
            and p["pop"]["t"] >= -1 and p["pop"]["b"] <= p["vh"] + 1
            and p["titleX"]["tlr"] <= p["titleX"]["xl"] + 1
            and all(s["sw"] <= s["cw"] + 1 for s in p["secs"]))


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


async def mobile_ko(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))

    await go(pg, base, "lang=ko&nav=home")
    await wait_until(pg, "() => { const f=document.getElementById('fngBox'); return !!(f && f.querySelector('.sg-h')); }", 25000)
    await pg.wait_for_timeout(1000)

    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version })")
    check(f"[{tag}] 버전 — app v4.9.9n · ML_V480 4.9.9n", ver["app"] == "v4.9.9n" and ver["w"] == "4.9.9n", ver)

    # 홈 ? 버튼 존재
    hb = {}
    for hid in ("fng", "vix", "trend", "ovref", "kimchi"):
        hb[hid] = await pg.evaluate(HELP_BTN_JS, hid)
    check(f"[{tag}] 홈 ? 버튼 5종 — 공포·탐욕·VIX·매매동향·해외 추정가·김치프리미엄 (18/16px · 보임 · '?')",
          all(hb[h] and hb[h]["vis"] and hb[h]["txt"] == "?" and hb[h]["aria"] == "도움말" and hb[h]["w"] <= 18 and hb[h]["h"] <= 18 for h in hb),
          {k: (v and {kk: v[kk] for kk in ("vis", "w", "h", "aria")}) for k, v in hb.items()})

    # 홈 ? 버튼 모두 보이게 스크롤 → v499n-{tag}-home-help.png
    await pg.evaluate("() => document.getElementById('hSentSec').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(350)
    p1 = os.path.join(OUT, f"v499n-{tag}-home-help.png")
    await pg.screenshot(path=p1)
    print("SHOT=" + p1)

    # ① 공포·탐욕 → 팝오버
    p = await open_help(pg, "fng")
    check(f"[{tag}] 팝오버(공포·탐욕) — 열림 · 제목 '{p['title'] if p else ''}' · 3단 카드(한줄뜻/오르면·내리면?/실전 팁)",
          pop_ok(p, "크립토 공포·탐욕 지수", 3, "① 한 줄 뜻") and p["secs"][1]["k"] == "② 오르면 / 내리면?" and p["secs"][2]["k"] == "③ 실전 팁",
          p and {"title": p["title"], "keys": [s["k"] for s in p["secs"]]})
    check(f"[{tag}] 팝오버(공포·탐욕) — 초보자 문구 반영(25/75 · 0~100) · 넘침 0",
          p and ("0~100" in p["secs"][0]["t"]) and ("25 이하" in p["secs"][1]["t"]) and ("75 이상" in p["secs"][1]["t"])
          and ("예:" in p["secs"][2]["t"]),
          p and p["secs"][0]["t"][:60])
    shot = os.path.join(OUT, f"v499n-{tag}-pop-fear.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    hid1 = await close_help(pg, "ok")
    check(f"[{tag}] 닫기(닫기 버튼) → 숨김", hid1 is True)

    # ② VIX
    p = await open_help(pg, "vix")
    check(f"[{tag}] 팝오버(VIX) — '{p['title'] if p else ''}' · 20 이하/30 이상 문구",
          pop_ok(p, "증시 변동성 (VIX)") and "20 이하" in p["secs"][1]["t"] and "30 이상" in p["secs"][1]["t"],
          p and p["title"])
    hid2 = await close_help(pg, "esc")
    check(f"[{tag}] 닫기(ESC) → 숨김", hid2 is True)

    # ③ 매매동향
    p = await open_help(pg, "trend")
    check(f"[{tag}] 팝오버(매매동향) — '{p['title'] if p else ''}' · 개인·외국인·기관 문구",
          pop_ok(p, "투자자 매매동향") and ("개인·외국인·기관" in p["secs"][0]["t"]) and ("외국인" in p["secs"][1]["t"]),
          p and p["title"])
    hid3 = await close_help(pg, "back")
    check(f"[{tag}] 닫기(바깥 탭) → 숨김", hid3 is True)

    # ④ 해외 추정가 → 팝오버 (스크린샷)
    await pg.evaluate("() => document.getElementById('hOvWrap').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(400)
    p = await open_help(pg, "ovref")
    check(f"[{tag}] 팝오버(해외 추정가) — '{p['title'] if p else ''}' · 공식 시세 아님 강조 · 배지 기준 안내",
          pop_ok(p, "주말·야간 해외 추정가") and ("정규장 공식 시세가 아니" in p["secs"][1]["t"]) and ("종가" in p["secs"][1]["t"]) and ("24h" in p["secs"][1]["t"]),
          p and p["title"])
    shot = os.path.join(OUT, f"v499n-{tag}-pop-ovref.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await close_help(pg, "ok")

    # ⑤ 김치프리미엄
    p = await open_help(pg, "kimchi")
    check(f"[{tag}] 팝오버(김치프리미엄) — '{p['title'] if p else ''}' · 업비트/환율/역프리미엄 문구",
          pop_ok(p, "김치프리미엄 (김프)") and ("업비트" in p["secs"][0]["t"]) and ("역프리미엄" in p["secs"][1]["t"]),
          p and p["title"])
    await close_help(pg, "ok")

    # ⑥ 미장 히트맵 모달
    await pg.evaluate("() => { const b=document.getElementById('homeHeatBtn'); if (b) b.click(); }")
    okh = await wait_until(pg, "() => { const m=document.getElementById('heatModal'); return !!(m && !m.hidden); }", 8000)
    hbtn = await pg.evaluate(HELP_BTN_JS, "heat")
    check(f"[{tag}] 미장 히트맵 모달 — 제목 옆 ? 버튼 보임", okh and hbtn and hbtn["vis"] and hbtn["txt"] == "?", hbtn)
    await pg.wait_for_timeout(300)
    p = await open_help(pg, "heat")
    check(f"[{tag}] 팝오버(히트맵) — 모달 위로 열림 · '{p['title'] if p else ''}' · 네모 크기/빨강·파랑 문구",
          pop_ok(p, "미장 시총별 섹터 히트맵") and ("네모가 클수록" in p["secs"][1]["t"]) and ("빨강" in p["secs"][1]["t"]),
          p and p["title"])
    await close_help(pg, "ok")
    await pg.evaluate("() => { const c=document.getElementById('heatClose'); if (c) c.click(); }")
    await pg.wait_for_timeout(300)

    # ⑦ 시장>암호화폐 — 청산맵
    await click_tab(pg, "coin")
    okc = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); return !!(h && h.classList.contains('on')); }", 20000)
    check(f"[{tag}] 시장>암호화폐 — 청산맵 카드 표시", okc)
    await wait_until(pg, "() => (window.ML_LIQ_SRC && window.ML_LIQ_SRC.model && window.ML_LIQ_SRC.model.length) || (document.querySelector('.w480-liq') && document.querySelector('.w480-liq').dataset.heat)", 70000)
    await pg.wait_for_timeout(400)

    liq = await pg.evaluate(r"""() => {
      const host = document.getElementById('w480LiqHost');
      const title = host.querySelector('.w480-hd-b b');
      const hb = host.querySelector('.w480-hd-b .ml-help-btn[data-help="liqmap"]');
      const helpBtn = host.querySelector('[data-liq-help]');
      const box = host.querySelector('#w480LiqHelp');
      const tr = title ? title.getBoundingClientRect() : null, hr = hb ? hb.getBoundingClientRect() : null;
      return {
        title: title ? title.textContent : '', titleSW: title ? title.scrollWidth : 0, titleCW: title ? title.clientWidth : 0,
        tr: tr ? { l: tr.left, r: tr.right, t: tr.top, b: tr.bottom, h: tr.height } : null,
        hr: hr ? { l: hr.left, r: hr.right, t: hr.top, b: hr.bottom, w: hr.width, h: hr.height } : null,
        btnTxt: hb ? hb.textContent.trim() : '', btnAria: hb ? hb.getAttribute('aria-label') : '',
        helpBtnTxt: helpBtn ? helpBtn.textContent.trim() : '',
        helpBoxHasSrc: !!(box && box.querySelector('.w480-liq-help-src')),
        helpBoxTitle: box ? (box.querySelector('b') || {}).textContent : '',
        metaHelp: !!(host.querySelector('.w480-liq-m2 .ml-help-btn[data-help="liqoi"]')),
        src: window.ML_LIQ_SRC || null,
        docSW: document.documentElement.scrollWidth, docCW: document.documentElement.clientWidth,
      };
    }""")
    sameLine = (liq["tr"] and liq["hr"] and liq["hr"]["l"] >= liq["tr"]["r"] - 0.5
                and abs(((liq["hr"]["t"] + liq["hr"]["b"]) / 2) - ((liq["tr"]["t"] + liq["tr"]["b"]) / 2)) <= 4)
    check(f"[{tag}] 청산맵 제목 '{liq['title']}' 바로 옆 ? 아이콘 — 같은 줄 · 겹침 0 · 줄바꿈 0 · 제목 잘림 0",
          liq["title"] == "거래소 종합 청산맵" and liq["btnTxt"] == "?" and liq["btnAria"] == "도움말"
          and liq["titleSW"] <= liq["titleCW"] + 1 and sameLine
          and liq["hr"]["w"] >= 16 and liq["hr"]["h"] >= 16,
          {"tr": liq["tr"], "hr": liq["hr"], "sw": liq["titleSW"], "cw": liq["titleCW"]})
    check(f"[{tag}] 청산맵 — '보는 법' 버튼 ❓ 없음('{liq['helpBtnTxt']}') · 보는 법 박스에 데이터 출처 없음 · 박스 제목 '{liq['helpBoxTitle']}'",
          liq["helpBtnTxt"].startswith("보는 법") and "❓" not in liq["helpBtnTxt"]
          and liq["helpBoxHasSrc"] is False and liq["helpBoxTitle"] == "거래소 종합 청산맵 보는 법"
          and liq["docSW"] <= liq["docCW"] + 1, liq["helpBtnTxt"])
    check(f"[{tag}] 청산맵 — OKX 롱숏비율·OI 메타 ? 버튼(liqoi) 존재", liq["metaHelp"] is True)

    # 청산맵 ? 팝오버 — 데이터 출처 동적
    p = await open_help(pg, "liqmap")
    src = liq["src"] or {}
    m_ex = " · ".join(src.get("model") or ["OKX", "Gate"])
    r_ex = " · ".join(src.get("real") or ["Binance", "Bybit", "OKX", "Bitget"])
    bitget_need = "Bitget" not in (src.get("model") or [])
    lines = p["srcLines"] if p else []
    check(f"[{tag}] 팝오버(청산맵) — '{p['title'] if p else ''}' · 한줄 설명 + 데이터 출처(모델 '{m_ex}' · 실청산 '{r_ex}' · liquidation.lol)",
          pop_ok(p, "거래소 종합 청산맵", 3) and p["secs"][1]["k"] == "② 어떻게 읽어요?"
          and any(m_ex in ln for ln in lines) and any(r_ex in ln for ln in lines)
          and any("liquidation.lol" in ln for ln in lines)
          and (not bitget_need or any("Bitget" in ln for ln in lines))
          and "📊 데이터 출처" in p["src"],
          {"lines": lines, "src": src})
    check(f"[{tag}] 팝오버(청산맵) — 모델 줄 = 응답 exchanges 그대로 · 실청산 줄 = 응답 realExchanges 그대로",
          any(("모델" in ln and m_ex in ln) for ln in lines) and any(("실청산" in ln and r_ex in ln) for ln in lines)
          and (not bitget_need or any(("자동으로 합쳐" in ln) for ln in lines)),
          lines)
    shot = os.path.join(OUT, f"v499n-{tag}-coin-liqpop.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await close_help(pg, "ok")

    # 보는 법 박스 열어서 확인 (❓ 여전히 없음 · 데이터 출처 없음)
    await pg.evaluate("() => { const b=document.querySelector('[data-liq-help]'); if (b) b.click(); }")
    await pg.wait_for_timeout(500)
    box = await pg.evaluate(r"""() => { const b=document.querySelector('#w480LiqHelp'); if (!b) return null;
      return { hidden: b.hidden, title: (b.querySelector('b')||{}).textContent||'', hasSrc: !!b.querySelector('.w480-liq-help-src'),
               warn: (b.querySelector('.w480-liq-help-warn')||{}).textContent||'', nlines: b.querySelectorAll('.hl-old,.hl-now').length,
               btn: (document.querySelector('[data-liq-help]')||{}).textContent||'' }; }""")
    check(f"[{tag}] 보는 법 박스 — 열림 · 제목 '거래소 종합 청산맵 보는 법' · 2줄 설명+주의문만(데이터 출처 0) · 버튼 '{box['btn'] if box else ''}'",
          box and box["hidden"] is False and box["title"] == "거래소 종합 청산맵 보는 법"
          and box["hasSrc"] is False and box["nlines"] == 2 and box["warn"].startswith("※")
          and "❓" not in box["btn"] and box["btn"].startswith("보는 법"), box)
    await pg.evaluate("() => { const b=document.querySelector('[data-liq-help]'); if (b) b.click(); }")
    await pg.wait_for_timeout(300)

    # OKX 롱숏비율·OI 팝오버
    p = await open_help(pg, "liqoi")
    check(f"[{tag}] 팝오버(롱숏비율·OI) — '{p['title'] if p else ''}' · 롱숏비율/미결제약정(OI) 설명",
          pop_ok(p, "OKX 롱숏비율 · OI (미결제약정)") and ("롱숏비율" in p["secs"][0]["t"]) and ("OI" in p["secs"][0]["t"]),
          p and p["title"])
    await close_help(pg, "ok")

    # ⑧ 시장>선물
    await click_tab(pg, "fut")
    await pg.wait_for_timeout(600)
    fb = await pg.evaluate(HELP_BTN_JS, "futclose")
    check(f"[{tag}] 시장>선물 — '📈 지수 선물' 섹션 ? 버튼 보임", fb and fb["vis"] and fb["txt"] == "?", fb)
    p = await open_help(pg, "futclose")
    check(f"[{tag}] 팝오버(선물 야간/주간 마감) — '{p['title'] if p else ''}' · 야간선물/주간 비교 문구",
          pop_ok(p, "선물 야간/주간 마감") and ("야간선물" in p["secs"][0]["t"]) and ("주간 마감" in p["secs"][1]["t"]),
          p and p["title"])
    shot = os.path.join(OUT, f"v499n-{tag}-fut-pop.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await close_help(pg, "ok")

    # ⑨ 시장>반도체 — D램 현물가
    await click_tab(pg, "semi")
    okd = await wait_until(pg, "() => { const d=document.getElementById('semiDram'); return !!(d && d.querySelector('.dram-r')); }", 30000)
    await pg.wait_for_timeout(500)
    db = await pg.evaluate(HELP_BTN_JS, "dram")
    check(f"[{tag}] 시장>반도체 — D램 현물가 헤더 ? 버튼 보임", okd and db and db["vis"] and db["txt"] == "?", db)
    p = await open_help(pg, "dram")
    check(f"[{tag}] 팝오버(D램 현물가) — '{p['title'] if p else ''}' · DXI·삼성전자/SK하이닉스 문구",
          pop_ok(p, "D램 현물가 (DXI)") and ("DXI" in p["title"]) and ("삼성전자" in p["secs"][1]["t"]) and ("SK하이닉스" in p["secs"][1]["t"]),
          p and p["title"])
    shot = os.path.join(OUT, f"v499n-{tag}-dram-pop.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await close_help(pg, "ok")

    # ⑩ 시장>채권
    await click_tab(pg, "bond")
    await pg.wait_for_timeout(500)
    bb = await pg.evaluate(HELP_BTN_JS, "bond")
    check(f"[{tag}] 시장>채권 — 섹션 ? 버튼 보임", bb and bb["vis"] and bb["txt"] == "?", bb)
    p = await open_help(pg, "bond")
    check(f"[{tag}] 팝오버(채권·국채 금리) — '{p['title'] if p else ''}' · 금리 오르면 주식 부담 문구",
          pop_ok(p, "채권 · 국채 금리") and ("국채 금리가 오르면" in p["secs"][1]["t"]),
          p and p["title"])
    shot = os.path.join(OUT, f"v499n-{tag}-bond-pop.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await close_help(pg, "ok")

    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    serrs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check(f"[{tag}] 사이트 콘솔 오류 0(외부 429·CORS 제외)", len(serrs) == 0, serrs[:3])
    await ctx.close()


LANG = {
    "en": {"one": "① In one line", "dir": "② If it rises / falls?", "tip": "③ Quick tip", "close": "Close", "help": "Help",
           "src": "📊 Data source", "model": "Model", "real": "Real liqs", "bitget": "Bitget joins automatically when its data arrives",
           "fng": "Crypto Fear & Greed Index", "ovref": "Weekend / night overseas estimate", "liqmap": "All-exchange liquidation map",
           "liqTitle": "All-exchange liq map", "helpBox": "How to read the all-exchange map", "watch": "How to read"},
    "zh": {"one": "① 一句话意思", "dir": "② 上涨 / 下跌时?", "tip": "③ 实战提示", "close": "关闭", "help": "帮助",
           "src": "📊 数据来源", "model": "模型", "real": "实清算", "bitget": "Bitget 有响应时会自动合并",
           "fng": "加密恐惧与贪婪指数", "ovref": "周末·夜间海外推算价", "liqmap": "交易所综合清算图",
           "liqTitle": "交易所综合清算图", "helpBox": "交易所综合清算图怎么看", "watch": "怎么看"},
    "ja": {"one": "① ひとことで", "dir": "② 上がる / 下がると?", "tip": "③ 実践ヒント", "close": "閉じる", "help": "ヘルプ",
           "src": "📊 データ出典", "model": "モデル", "real": "実清算", "bitget": "Bitget は応答があれば自動で合算",
           "fng": "暗号資産の恐怖・強欲指数", "ovref": "週末・夜間の海外推定価格", "liqmap": "取引所総合清算マップ",
           "liqTitle": "取引所総合清算マップ", "helpBox": "取引所総合清算マップの見方", "watch": "見方"},
}


async def lang_run(browser, base, tag, lang):
    e = LANG[lang]
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    perr = []
    pg.on("pageerror", lambda ev: perr.append(str(ev)[:220]))
    await go(pg, base, f"lang={lang}&nav=home")
    await wait_until(pg, "() => { const f=document.getElementById('fngBox'); return !!(f && f.querySelector('.sg-h')); }", 25000)
    await pg.wait_for_timeout(800)

    fb = await pg.evaluate(HELP_BTN_JS, "fng")
    check(f"[{tag}/{lang}] ? 버튼 aria '{fb['aria'] if fb else ''}' (= '{e['help']}')", fb and fb["aria"] == e["help"], fb and fb["aria"])
    p = await open_help(pg, "fng")
    check(f"[{tag}/{lang}] 공포·탐욕 팝오버 — 제목 '{p['title'] if p else ''}' · 라벨 '{p['secs'][0]['k'] if p else ''}' · 닫기 '{p['okTxt'] if p else ''}'",
          pop_ok(p, e["fng"], 3, e["one"]) and p["secs"][1]["k"] == e["dir"] and p["secs"][2]["k"] == e["tip"]
          and p["okTxt"] == e["close"], p and {"title": p["title"], "k": [s["k"] for s in p["secs"]]})
    await close_help(pg, "ok")

    p = await open_help(pg, "ovref")
    check(f"[{tag}/{lang}] 해외 추정가 팝오버 — 제목 '{p['title'] if p else ''}' · 넘침 0",
          pop_ok(p, e["ovref"], 3, e["one"]), p and p["title"])
    await close_help(pg, "ok")

    # 시장>암호화폐
    await click_tab(pg, "coin")
    okl = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); return !!(h && h.classList.contains('on')); }", 20000)
    await wait_until(pg, "() => (window.ML_LIQ_SRC && window.ML_LIQ_SRC.model && window.ML_LIQ_SRC.model.length) || (document.querySelector('.w480-liq') && document.querySelector('.w480-liq').dataset.heat)", 70000)
    await pg.wait_for_timeout(500)
    liq = await pg.evaluate(r"""() => {
      const host = document.getElementById('w480LiqHost');
      const title = host.querySelector('.w480-hd-b b');
      const hb = host.querySelector('.w480-hd-b .ml-help-btn[data-help="liqmap"]');
      const helpBtn = host.querySelector('[data-liq-help]');
      const box = host.querySelector('#w480LiqHelp');
      const tr = title ? title.getBoundingClientRect() : null, hr = hb ? hb.getBoundingClientRect() : null;
      return { title: title ? title.textContent : '', sw: title ? title.scrollWidth : 0, cw: title ? title.clientWidth : 0,
        tr: tr ? { l: tr.left, r: tr.right, t: tr.top, b: tr.bottom } : null,
        hr: hr ? { l: hr.left, r: hr.right, t: hr.top, b: hr.bottom, w: hr.width, h: hr.height } : null,
        btnTxt: hb ? hb.textContent.trim() : '', aria: hb ? hb.getAttribute('aria-label') : '',
        helpBtnTxt: helpBtn ? helpBtn.textContent.trim() : '', helpBoxTitle: box ? (box.querySelector('b')||{}).textContent : '',
        docSW: document.documentElement.scrollWidth, docCW: document.documentElement.clientWidth,
        src: window.ML_LIQ_SRC || null };
    }""")
    sameLine = (liq["tr"] and liq["hr"] and liq["hr"]["l"] >= liq["tr"]["r"] - 0.5
                and abs(((liq["hr"]["t"] + liq["hr"]["b"]) / 2) - ((liq["tr"]["t"] + liq["tr"]["b"]) / 2)) <= 4)
    check(f"[{tag}/{lang}] 청산맵 제목 '{liq['title']}' + ? — 같은 줄 · 겹침 0 · 줄바꿈 0 · 잘림 0 (doc {liq['docSW']}≤{liq['docCW']})",
          okl and liq["title"] == e["liqTitle"] and liq["btnTxt"] == "?" and liq["aria"] == e["help"]
          and sameLine and liq["sw"] <= liq["cw"] + 1 and liq["docSW"] <= liq["docCW"] + 1,
          {"title": liq["title"], "sw": liq["sw"], "cw": liq["cw"], "tr": liq["tr"], "hr": liq["hr"]})
    check(f"[{tag}/{lang}] 보는 법 버튼 '{liq['helpBtnTxt']}' (❓ 없음) · 박스 제목 '{liq['helpBoxTitle']}'",
          liq["helpBtnTxt"].startswith(e["watch"]) and "❓" not in liq["helpBtnTxt"]
          and liq["helpBoxTitle"] == e["helpBox"], {"btn": liq["helpBtnTxt"], "box": liq["helpBoxTitle"]})

    p = await open_help(pg, "liqmap")
    src = liq["src"] or {}
    m_ex = " · ".join(src.get("model") or ["OKX", "Gate"])
    r_ex = " · ".join(src.get("real") or ["Binance", "Bybit", "OKX", "Bitget"])
    lines = p["srcLines"] if p else []
    bitget_need = "Bitget" not in (src.get("model") or [])
    check(f"[{tag}/{lang}] 청산맵 ? 팝오버 — 제목 '{p['title'] if p else ''}' · '{p['secs'][0]['k'] if p else ''}' · 데이터 출처 라벨 '{e['src']}'",
          pop_ok(p, e["liqmap"], 3, e["one"]) and e["src"] in p["src"]
          and any(m_ex in ln for ln in lines) and any(r_ex in ln for ln in lines)
          and any("liquidation.lol" in ln for ln in lines)
          and (not bitget_need or any(e["bitget"] in ln for ln in lines)),
          {"lines": lines})
    shot = os.path.join(OUT, f"v499n-{tag}-liqmap-{lang}.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await close_help(pg, "ok")
    check(f"[{tag}/{lang}] JS 예외 0", len(perr) == 0, perr[:2])
    await ctx.close()


async def pc_run(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1,
                                    has_touch=False, is_mobile=False, locale="ko-KR", timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    await go(pg, base, "lang=ko&nav=home")
    await wait_until(pg, "() => { const f=document.getElementById('fngBox'); return !!(f && f.querySelector('.sg-h')); }", 25000)
    await pg.wait_for_timeout(800)
    f = await pg.evaluate(HELP_BTN_JS, "fng")
    p = await open_help(pg, "fng")
    check(f"[{tag}] PC — 홈 공포·탐욕 ? 보임 · 팝오버 열림 '{p['title'] if p else ''}' · 460px 카드 · 넘침 0",
          f and f["vis"] and pop_ok(p, "크립토 공포·탐욕 지수") and p["pop"]["w"] <= 460,
          p and p["pop"])
    shot = os.path.join(OUT, f"v499n-{tag}-pc-home-pop.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await close_help(pg, "esc")

    await click_tab(pg, "coin")
    okc = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); return !!(h && h.classList.contains('on')); }", 20000)
    await wait_until(pg, "() => (window.ML_LIQ_SRC && window.ML_LIQ_SRC.model && window.ML_LIQ_SRC.model.length) || (document.querySelector('.w480-liq') && document.querySelector('.w480-liq').dataset.heat)", 70000)
    await pg.wait_for_timeout(400)
    liq = await pg.evaluate(r"""() => {
      const host = document.getElementById('w480LiqHost');
      const title = host.querySelector('.w480-hd-b b'), hb = host.querySelector('.w480-hd-b .ml-help-btn[data-help="liqmap"]');
      const tr = title.getBoundingClientRect(), hr = hb.getBoundingClientRect();
      return { title: title.textContent, tr: { l: tr.left, r: tr.right, t: tr.top, b: tr.bottom }, hr: { l: hr.left, r: hr.right, t: hr.top, b: hr.bottom },
               sw: title.scrollWidth, cw: title.clientWidth, docSW: document.documentElement.scrollWidth, docCW: document.documentElement.clientWidth };
    }""")
    sameLine = liq["hr"]["l"] >= liq["tr"]["r"] - 0.5 and abs(((liq["hr"]["t"] + liq["hr"]["b"]) / 2) - ((liq["tr"]["t"] + liq["tr"]["b"]) / 2)) <= 4
    check(f"[{tag}] PC — 청산맵 제목 + ? 같은 줄 · 겹침 0 · 가로 넘침 0",
          okc and liq["title"] == "거래소 종합 청산맵" and sameLine and liq["sw"] <= liq["cw"] + 1 and liq["docSW"] <= liq["docCW"] + 1, liq)
    p = await open_help(pg, "liqmap")
    check(f"[{tag}] PC — 청산맵 ? 팝오버 · 데이터 출처 포함 · 460px 카드",
          pop_ok(p, "거래소 종합 청산맵", 3) and "📊 데이터 출처" in p["src"] and any("liquidation.lol" in ln for ln in p["srcLines"]),
          p and p["pop"])
    shot = os.path.join(OUT, f"v499n-{tag}-pc-liqmap-pop.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await close_help(pg, "ok")
    check(f"[{tag}] JS 예외 0", len(perr) == 0, perr[:2])
    serrs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check(f"[{tag}] 콘솔 오류 0(외부 429·CORS 제외)", len(serrs) == 0, serrs[:3])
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
                    await mobile_ko(b, base, tag)
                    for lg in ("en", "zh", "ja"):
                        await lang_run(b, base, tag, lg)
                if args.only in ("", "pc"):
                    await pc_run(b, base, tag)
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
    with open(os.path.join(OUT, f"v499n-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.9.9n", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "ts": time.strftime("%Y-%m-%d %H:%M:%S")}, f, ensure_ascii=False, indent=1)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

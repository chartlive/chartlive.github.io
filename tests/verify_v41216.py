#!/usr/bin/env python3
"""v4.12.16 검수 — 📈 미국 지수 CFD 4종 목록 제목에 인베스팅닷컴 괄호 티커 복원 (1줄 고정)

  [1] 시장 → 선물 미국 지수 CFD 4종 목록 제목
    · S&P500 (US 500) · 나스닥100 (US TECH 100) · 다우 (US 30) · 러셀2000 (US 2000) (4개국어 listName)
    · 무조건 1줄: white-space:nowrap + .fit(폰트 미세조정) — 말줄임·줄바꿈 0, 스파크라인·가격 겹침 0px²
    · 390×844 실측: 제목 높이 ~21px(1줄), 오른쪽 여유 ≥ 2px, 글자 13.5px 선(계산값 13.48px)
  [2] 목록 부제 — [CFD] 배지 + 실시간/마감 상태만 (제목 괄호와 중복되는 US 500 등 코드 제거 · 1줄)
    · 카드 높이는 코스피200 선물 카드와 동일(2줄 60.44px)
  [3] 상세 시트 헤더/통계/차트 푸터/AI/리포트 — 기존 정식 이름(S&P500 (US 500 · CFD)) +
      '인베스팅닷컴 CFD 기준 · HH:MM:SS' 그대로
  [4] 버전 동기화 4.12.16 · 공지 4개국어 2줄 · 워커 v1.9.24 무변경 · SEO/SVG/루나·레오 루프/기도 자리 유지
  [5] 로컬·라이브 모바일 390×844 실측 + 4개국어(ko·en·ja·zh) 1줄 확인 · 스크린샷 v41216-{local|live}-fut-list.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41216.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41216.py --live
"""
import argparse
import asyncio
import functools
import http.server
import json
import os
import re
import socketserver
import subprocess
import threading
import time

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8994
BASE_COMMIT = "c03f1d5"   # v4.12.15 라이브 기준 (무변경 비교)
SEAMLESS = {"luna-seamless.mp4": 472430, "leo-seamless.mp4": 360003}

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:700]) if detail != "" else ""))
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


def qcount(s):
    return len(re.findall(r'"(?:[^"\\]|\\.)*"', s))


def git_unchanged(paths):
    try:
        r = subprocess.run(["git", "diff", "--name-only", BASE_COMMIT, "--"] + paths,
                           cwd=ROOT, capture_output=True, text=True, timeout=20)
        if r.returncode != 0:
            return None
        return not r.stdout.strip()
    except Exception:
        return None


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    wid = read("v480_widgets.js")
    rep = read("v483_report.js")
    sw = read("sw.js")
    idx = read("index.html")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")
    css = read("styles.css")

    # ── 버전 동기화 4.12.16 ──
    check("버전 4.12.16 — app·v480_widgets·v483_report·sw ml-v4.12.16·?v=4.12.16·manifest",
          "const VERSION = 'v4.12.16';" in app and "const VERSION = '4.12.16';" in wid
          and "var VERSION = '4.12.16';" in rep and "const VERSION = 'ml-v4.12.16';" in sw
          and 'app.js?v=4.12.16' in idx and '?v=4.12.15' not in idx
          and '?v=4.12.16' in man and '?v=4.12.16' in wman
          and '4.12.15' not in man and '4.12.15' not in wman,
          {"app": "const VERSION = 'v4.12.16';" in app, "wid": "const VERSION = '4.12.16';" in wid,
           "rep": "var VERSION = '4.12.16';" in rep, "sw": "ml-v4.12.16" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.16 쿼리 · 이전 4.12.15 없음",
              "?v=4.12.16" in s and "?v=4.12.15" not in s)
    check("sw.js v4.12.16 주석 · 캐시 ml-v4.12.16 · SHELL 유지(seamless/talk/poster)",
          "* v4.12.16:" in sw and "캐시 ml-v4.12.16" in sw
          and all(f in sw for f in ("./assets/luna-seamless.mp4", "./assets/leo-seamless.mp4",
                                    "./assets/luna-talk.mp4", "./assets/leo-talk.mp4",
                                    "./assets/luna-poster.webp", "./assets/leo-poster.webp")))

    # ── 공지사항 ──
    check("공지사항 NOTICE_LATEST 4.12.16", "const NOTICE_LATEST = '4.12.16';" in wid)
    i16 = wid.find('{ ver: "v4.12.16"')
    i15 = wid.find('{ ver: "v4.12.15"')
    blk = wid[i16:i15] if 0 <= i16 < i15 else ""
    mt = re.search(r't: \[(.*?)\], it: \[', blk, re.S)
    t_q = qcount(mt.group(1)) if mt else 0
    it_lines = [ln for ln in blk[blk.find("it: ["):].splitlines() if ln.strip().startswith('["')] if blk else []
    it_ok = len(it_lines) == 2 and all(qcount(ln) == 4 for ln in it_lines)
    check(f"[공지] v4.12.16 항목 최신 등록 — 제목 4개국어({t_q}개) · 본문 2줄 × 4개국어 {len(it_lines)}줄",
          bool(blk) and t_q == 4 and it_ok, {"t_q": t_q, "it": [qcount(x) for x in it_lines]})
    check("[공지] v4.12.16 문구 — 인베스팅 코드 괄호 · 한 줄 · 4개국어 · 두부글자 ⛶/🤖 없음",
          "S&P500" in blk and "US 500" in blk and "US TECH 100" in blk and "US 30" in blk and "US 2000" in blk
          and "Investing.com" in blk and "インベスティング" in blk and "Investing.com 代码" in blk
          and "한 줄" in blk and "one line" in blk
          and "⛶" not in blk and "🤖" not in blk)

    # ── [1] ITEMS listName — 괄호 티커 4개국어 ──
    exp_list = {
        "esf": "listName:{ko:'S&P500 (US 500)',en:'S&P 500 (US 500)',zh:'标普500 (US 500)',ja:'S&P500 (US 500)'}",
        "nqf": "listName:{ko:'나스닥100 (US TECH 100)',en:'Nasdaq 100 (US TECH 100)',zh:'纳斯达克100 (US TECH 100)',ja:'ナスダック100 (US TECH 100)'}",
        "ymf": "listName:{ko:'다우 (US 30)',en:'Dow (US 30)',zh:'道琼斯 (US 30)',ja:'ダウ (US 30)'}",
        "rtyf": "listName:{ko:'러셀2000 (US 2000)',en:'Russell 2000 (US 2000)',zh:'罗素2000 (US 2000)',ja:'ラッセル2000 (US 2000)'}",
    }
    check("[카드] ITEMS 4종 listName — 인베스팅 괄호 티커 4개국어 (S&P500 (US 500)·나스닥100 (US TECH 100)·다우 (US 30)·러셀2000 (US 2000))",
          all(v in app for v in exp_list.values())
          and "const nmList = (it) => {" in app and "return ln[L] || ln.ko || nm(it);" in app,
          {k: (v in app) for k, v in exp_list.items()})
    check("[카드] listName 값에 '· CFD' 접미사 없음 (상세 정식 이름과 분리)",
          not re.search(r"listName:\{[^}]*CFD", app))
    check("[카드] ITEMS 정식 이름 유지 — 'S&P500 (US 500 · CFD)'·'나스닥100 (US TECH 100 · CFD)'·'다우 (US 30 · CFD)'·'러셀2000 (US 2000 · CFD)' (상세 헤더용 ko/en)",
          all(s in app for s in ("ko:'S&P500 (US 500 · CFD)'", "ko:'나스닥100 (US TECH 100 · CFD)'",
                                 "ko:'다우 (US 30 · CFD)'", "ko:'러셀2000 (US 2000 · CFD)'",
                                 "en:'S&P 500 (US 500 · CFD)'", "en:'Nasdaq 100 (US TECH 100 · CFD)'",
                                 "en:'Dow (US 30 · CFD)'", "en:'Russell 2000 (US 2000 · CFD)'")))

    rowblk = app[app.find("function rowHtml(it, reorder) {"):]
    rowblk = rowblk[:rowblk.find("function pricePlainHTML")]
    check("[카드] rowHtml — 제목 nmList · CFD 는 .fit(1줄 고정)·wrap 제외 · 부제 r-tk 는 CFD 가 아닐 때만 · r-cfd/노란 출처 배지 없음",
          "const nmTxt = nmList(it);" in rowblk
          and "const longName = !it.cfd && nmTxt.length > 15;" in rowblk
          and "const fitName = !!it.cfd;" in rowblk
          and "<div class=\"r-name${longName ? ' wrap' : ''}${fitName ? ' fit' : ''}\"><span>${nmHtml}</span></div>" in rowblk
          and "${it.cfd ? '' : `<span class=\"r-tk\">${it.tk}</span>`}" in rowblk
          and "r-cfd" not in rowblk and "data-cfd" not in rowblk and "cfdSrcTxt(q)" not in rowblk,
          "rowHtml 조각 확인")
    check("[CSS] .r-name.fit — 1줄 고정(white-space:nowrap · overflow:visible · text-overflow:clip) · 폰트 미세조정 12.6px(실측 13.48px 선) · line-height 21px · 언어별(en 11/zh 10.8/ja 10.4)",
          ".r-name.fit{ font-size:12.6px; line-height:21px; }" in css
          and ".r-name.fit span{ overflow:visible; text-overflow:clip; white-space:nowrap; }" in css
          and ":lang(en) .r-name.fit{ font-size:11px; }" in css
          and ":lang(zh) .r-name.fit{ font-size:10.8px; }" in css
          and ":lang(ja) .r-name.fit{ font-size:10.4px; }" in css
          and ".r-name.wrap span{" in css)
    check("[카드] 상세 헤더·통계·차트 푸터·AI 컨텍스트·리포트 — '인베스팅닷컴 CFD 기준 · HH:MM:SS' 유지",
          'class="d-cfd" id="dCfd"' in app and "cfdSrcTxt(q)" in app and "escHtml(it.short || it.tk)" in app
          and "if (it.cfd) {\n      /* v4.12.10 · CFD" in app and "add('기준', CFD_TXT());" in app
          and "cfd ? ' · ' + cfdSrcTxt(cfd) : ''" in app
          and "미국 지수 CFD는 인베스팅닷컴 CFD 기준" in app
          and "간밤 미 증시 & 미국 지수 CFD" in rep)

    # ── [4] 유지 ──
    check("[유지] 워커 v1.9.24 무변경", "v: '1.9.24'" in read("worker/index.js")
          and git_unchanged(["worker/index.js"]) is True)
    seo = ["robots.txt", "sitemap.xml", "icons/og-share.png", "cbdf27cb493d4bba9fa615091a4a63c5.txt"]
    for f in seo:
        check(f"[유지] SEO 자산 {f} 존재", os.path.isfile(os.path.join(ROOT, f)))
    check("[유지] v4.12.15(c03f1d5) 대비 SEO 자산·v480_widgets.css·v483_report.css diff 0",
          git_unchanged(seo) is True
          and git_unchanged(["v480_widgets.css", "v483_report.css"]) is True)
    check("[유지] v4.12.13 SVG 아이콘 통일 — window.__ML_ICONS·ML_SVG · stroke 1.8 · 3D 도구 ICO()",
          "window.__ML_ICONS = {" in wid and 'stroke-width="1.8"' in wid
          and "ICO('help')" in wid and "ICO('cam')" in wid and "ICO('full')" in wid and "ICO('close')" in wid)
    check("[유지] v4.12.14 루나·레오 19.9초 심리스 루프 — 자산 용량·AI_SEAMLESS·SHELL 유지",
          all(os.path.isfile(os.path.join(ROOT, "assets", f))
              and os.path.getsize(os.path.join(ROOT, "assets", f)) == sz for f, sz in SEAMLESS.items())
          and "luna: 'assets/luna-seamless.mp4'" in wid and "leo: 'assets/leo-seamless.mp4'" in wid
          and "./assets/luna-seamless.mp4" in sw and "./assets/leo-seamless.mp4" in sw)
    check("[유지] v4.12.15 기도 제출 자리 유지 — ceremony() 예배당만 연출 · 다른 공간 prDoneBub 말풍선 · switchTo('church') 잔존 0",
          "if (W.cur === 'church')" in wid and "const msg = T('prDoneBub');" in wid
          and "prDoneBub: ['기도가 등록됐어요 🙏'" in wid
          and "switchTo('church')" not in wid and "switchTo('church')" not in app)


# ══════════════════════════ 브라우저 도우미 ══════════════════════════
async def shot(pg, path, tries=3):
    for _ in range(tries):
        try:
            await pg.screenshot(path=path)
            im = Image.open(path).convert("RGB")
            g = im.convert("L").resize((64, 64))
            px = list(g.getdata())
            if sum(px) / len(px) > 6:
                return path
        except Exception:
            await pg.wait_for_timeout(400)
    return path


async def dismiss_transient(pg):
    try:
        await pg.evaluate("() => { document.querySelectorAll('.w480-toasts,.w480-pr-fx').forEach(e => e.remove()); }")
        await pg.wait_for_timeout(120)
    except Exception:
        pass


def new_listeners(pg, errs, bad):
    def on_console(m):
        if m.type == "error":
            t = m.text
            if any(k in t for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR",
                                    "ERR_", "THREE.WebGLProgram", "Shader Error", "upbit.com")):
                return
            errs.append("console:" + t)

    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", on_console)

    def on_resp(r):
        if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url):
            bad.append((r.status, r.url))
    pg.on("response", on_resp)


ROWS_JS = """() => [...document.querySelectorAll('#list .row')].map(el => {
  const R = (e) => { if (!e) return { x: 0, y: 0, w: 0, h: 0, r: 0, b: 0 }; const b = e.getBoundingClientRect();
    return { x: +b.x.toFixed(2), y: +b.y.toFixed(2), w: +b.width.toFixed(2), h: +b.height.toFixed(2), r: +b.right.toFixed(2), b: +b.bottom.toFixed(2) }; };
  const inter = (a, b) => { const w = Math.max(0, Math.min(a.r, b.r) - Math.max(a.x, b.x)); const h = Math.max(0, Math.min(a.b, b.b) - Math.max(a.y, b.y)); return +(w * h).toFixed(2); };
  const nm = el.querySelector('.r-name'); const sp = nm ? nm.querySelector('span') : null;
  const main = el.querySelector('.r-main'); const spark = el.querySelector('.r-spark'); const price = el.querySelector('.r-price');
  const meta = el.querySelector('.r-meta'); const tk = el.querySelector('.r-tk');
  const badge = meta ? meta.querySelector('.badge') : null; const st = meta ? meta.querySelector('.r-state') : null;
  const cs = nm ? getComputedStyle(nm) : null; const spcs = sp ? getComputedStyle(sp) : null;
  const sr = R(sp), mr = R(main);
  return { id: el.dataset.id || '', name: sp ? sp.textContent.replace(/\\u200b/g, '').trim() : '',
    meta: meta ? meta.innerText.replace(/\\s+/g, ' ').trim() : '', full: el.innerText.replace(/\\s+/g, ' ').trim(),
    rowH: R(el).h, nameH: R(nm).h, nameCls: nm ? nm.className : '', metaH: R(meta).h,
    spanRects: sp ? sp.getClientRects().length : 0, spanH: R(sp).h, spanW: sr.w,
    gap: main ? +(mr.r - sr.r).toFixed(2) : null, overSpark: inter(sr, R(spark)), overPrice: inter(sr, R(price)),
    scrollW: sp ? sp.scrollWidth : 0, clientW: sp ? sp.clientWidth : 0,
    fs: cs ? cs.fontSize : '', lh: cs ? cs.lineHeight : '', ws: spcs ? spcs.whiteSpace : '',
    to: spcs ? spcs.textOverflow : '', ov: spcs ? spcs.overflowX : '',
    hasFit: nm ? nm.classList.contains('fit') : false, hasWrap: nm ? nm.classList.contains('wrap') : false,
    hasCfdEl: !!el.querySelector('.r-cfd'), hasInvTxt: /인베스팅닷컴 CFD 기준/.test(el.innerText),
    tk: tk ? tk.textContent.trim() : '', badge: badge ? badge.textContent.trim() : '',
    state: st ? st.textContent.trim() : '', stateCls: st ? st.className : '' };
})"""

SHEET_JS = """() => {
  const q = (s) => document.querySelector(s);
  const tx = (e) => e ? e.innerText.replace(/\\s+/g, ' ').trim() : '';
  return { title: tx(q('#sheetScroll .d-name')), sub: tx(q('#sheetScroll .d-sub')),
    stats: tx(q('#dStats')), foot: tx(q('#chartSrc')), note: tx(q('#dNote')).slice(0, 800) };
}"""

LANG_EXP = {
    "ko": {"esf": "S&P500 (US 500)", "nqf": "나스닥100 (US TECH 100)", "ymf": "다우 (US 30)", "rtyf": "러셀2000 (US 2000)"},
    "en": {"esf": "S&P 500 (US 500)", "nqf": "Nasdaq 100 (US TECH 100)", "ymf": "Dow (US 30)", "rtyf": "Russell 2000 (US 2000)"},
    "ja": {"esf": "S&P500 (US 500)", "nqf": "ナスダック100 (US TECH 100)", "ymf": "ダウ (US 30)", "rtyf": "ラッセル2000 (US 2000)"},
    "zh": {"esf": "标普500 (US 500)", "nqf": "纳斯达克100 (US TECH 100)", "ymf": "道琼斯 (US 30)", "rtyf": "罗素2000 (US 2000)"},
}
CODE_RE = re.compile(r"US\s?(?:30|500|2000)\b|US\s?TECH|TECH\s?100", re.I)


async def open_fut(pg, base, url_suffix=""):
    await pg.goto(base + url_suffix, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.16'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(2200)
    await dismiss_transient(pg)
    await pg.evaluate("() => { setNav('market'); selectTab('fut'); const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    try:
        await pg.wait_for_function("() => !!document.querySelector('#list .row[data-id=\"esf\"]') && !!document.querySelector('#list .row[data-id=\"kospi200f\"]')", timeout=20000)
    except Exception:
        pass
    await pg.wait_for_timeout(1600)
    return await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")


def row_quality(r, kp, lang="ko"):
    """1줄 제목 품질 — 이름 일치 외의 공통 기하 검사"""
    if not r or not kp:
        return False
    return (r["spanRects"] <= 1 and not r["hasWrap"] and r["hasFit"]
            and r["spanH"] >= 19.5 and r["spanH"] <= 22.5
            and r["ws"] == "nowrap" and r["to"] == "clip" and r["ov"] == "visible"
            and r["scrollW"] <= r["clientW"] + 1
            and r["gap"] is not None and r["gap"] >= 2.0
            and r["overSpark"] == 0 and r["overPrice"] == 0
            and r["overSpark"] == 0 and r["overPrice"] == 0)


# ══════════════════════════ 모바일 런타임 (390×844) ══════════════════════════
async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M,
                              device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)

    ver = await open_fut(pg, base)
    check(f"[{tag}] 모바일 페이지 로드 — VERSION {ver}", ver == "v4.12.16")

    rows = await pg.evaluate(ROWS_JS)
    by = {r["id"]: r for r in rows}
    kp, es, nq, ym, ry = by.get("kospi200f"), by.get("esf"), by.get("nqf"), by.get("ymf"), by.get("rtyf")
    exp = LANG_EXP["ko"]
    open_now = await pg.evaluate("() => { try { return futOpenNow(); } catch (_) { return null; } }")
    st_want = "실시간" if open_now else "마감"

    # ── [1] 제목 — 괄호 티커 + 1줄 고정 ──
    det = {k: {"name": (by.get(k) or {}).get("name"), "spanW": (by.get(k) or {}).get("spanW"),
               "spanH": (by.get(k) or {}).get("spanH"), "gap": (by.get(k) or {}).get("gap"),
               "rects": (by.get(k) or {}).get("spanRects"), "fs": (by.get(k) or {}).get("fs"),
               "overSpark": (by.get(k) or {}).get("overSpark"), "overPrice": (by.get(k) or {}).get("overPrice")}
           for k in exp}
    check(f"[{tag}] 시장→선물 미국 지수 4종 제목 — 'S&P500 (US 500)'·'나스닥100 (US TECH 100)'·'다우 (US 30)'·'러셀2000 (US 2000)' 정확히 표시",
          all(r and r["name"] == exp[k] for k, r in (("esf", es), ("nqf", nq), ("ymf", ym), ("rtyf", ry))),
          {k: (by.get(k) or {}).get("name") for k in exp})
    check(f"[{tag}] 4종 제목 1줄 고정 — 줄바꿈 0(rects≤1)·말줄임 0(text-overflow clip)·nowrap·overflow visible · 높이 19.5~22.5px",
          bool(kp) and all(row_quality(by.get(k), kp) for k in exp) and (kp and kp["spanRects"] == 1),
          det)
    check(f"[{tag}] 제목 높이 ~21px — 코스피200 선물 제목(21.7px)과 같은 한 줄 리듬 (차이 ≤ 2.5px)",
          bool(kp) and all(abs((by.get(k) or {}).get("spanH", 0) - kp["spanH"]) <= 2.5 for k in exp),
          {"kospi200f": kp["spanH"] if kp else None, **{k: (by.get(k) or {}).get("spanH") for k in exp}})
    check(f"[{tag}] 가장 긴 '나스닥100 (US TECH 100)' 글자 13.3~13.6px(λ) · 오른쪽 여유 ≥ 2px · 스파크라인/가격 겹침 0px²",
          bool(nq) and 13.3 <= float(nq["fs"].replace("px", "")) <= 13.6 and nq["gap"] >= 2.0
          and nq["overSpark"] == 0 and nq["overPrice"] == 0,
          {"fs": nq["fs"] if nq else None, "lh": nq["lh"] if nq else None, "gap": nq["gap"] if nq else None,
           "spanW": nq["spanW"] if nq else None, "overSpark": nq["overSpark"] if nq else None,
           "overPrice": nq["overPrice"] if nq else None})
    check(f"[{tag}] 4종 제목 모두 스파크라인·가격 칸과 겹침 0px² · 잘림 0(scrollW≤clientW · gap ≥ 2px)",
          all((by.get(k) or {}).get("overSpark") == 0 and (by.get(k) or {}).get("overPrice") == 0
              and (by.get(k) or {}).get("gap", -1) >= 2.0
              and (by.get(k) or {}).get("scrollW", 1) <= (by.get(k) or {}).get("clientW", 0) + 1 for k in exp),
          {k: {"gap": (by.get(k) or {}).get("gap"), "scrollW": (by.get(k) or {}).get("scrollW"),
               "clientW": (by.get(k) or {}).get("clientW")} for k in exp})

    # ── [2] 부제 — [CFD] + 상태만 (중복 코드 제거) ──
    ok_meta = all(r and r["badge"] == "CFD" and r["state"] == st_want and r["tk"] == ""
                  and not r["hasCfdEl"] and not r["hasInvTxt"] and "CFD" in r["meta"]
                  and not CODE_RE.search(r["meta"]) and "인베스팅닷컴" not in r["meta"]
                  and abs(r["metaH"] - kp["metaH"]) <= 1.01
                  for r in (es, nq, ym, ry) if r)
    check(f"[{tag}] 4종 부제 1줄 — [CFD] + {st_want} 만 표시 · 제목과 중복되는 코드(US 500 등) 0 · 노란 출처 배지 0",
          bool(kp) and ok_meta and all(r for r in (es, nq, ym, ry)),
          {k: {"meta": (by.get(k) or {}).get("meta"), "metaH": (by.get(k) or {}).get("metaH"),
               "kpMetaH": kp["metaH"] if kp else None, "tk": (by.get(k) or {}).get("tk")} for k in exp})
    check(f"[{tag}] 코스피200 선물 등 다른 선물 카드는 기존 그대로 — r-tk 있음 · fit/wrap 없음",
          bool(kp) and kp["tk"] == "K2F" and not kp["hasFit"] and not kp["hasWrap"],
          {"tk": kp["tk"] if kp else None, "cls": kp["nameCls"] if kp else None})
    h_diff = {k: round((by.get(k) or {}).get("rowH", 0) - (kp["rowH"] if kp else 0), 2) for k in exp}
    check(f"[{tag}] 4종 카드 높이 = 코스피200 선물 카드 높이와 동일 (2줄 60px대 · 차이 ±2px)",
          bool(kp) and all(abs(v) <= 2.0 for v in h_diff.values()),
          {"kospi200f": kp["rowH"] if kp else None,
           **{k: (by.get(k) or {}).get("rowH") for k in exp}, "diff": h_diff})
    check(f"[{tag}] 선물 목록 전체에 '인베스팅닷컴 CFD 기준' 텍스트 0건 · .r-cfd 0개",
          all(not r["hasInvTxt"] and not r["hasCfdEl"] for r in rows)
          and "인베스팅닷컴 CFD 기준" not in await pg.evaluate("() => document.querySelector('#list').innerText"))
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41216-{'live' if is_live else 'local'}-fut-list.png"))

    # ── [3] 상세 시트 — 기존 정식 이름 + 인베스팅닷컴 CFD 기준 HH:MM:SS ──
    re_cfd = re.compile(r"인베스팅닷컴 CFD 기준 · \d\d:\d\d:\d\d")
    await pg.evaluate("() => openSheet('esf')")
    try:
        await pg.wait_for_function("() => { const e = document.querySelector('#sheetScroll .d-name'); return !!e && /US 500 · CFD/.test(e.innerText); }", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(1100)
    sh = await pg.evaluate(SHEET_JS)
    check(f"[{tag}] 상세 시트(esf) 헤더 — 'S&P500 (US 500 · CFD)' · 부제 'US 500 · CFD · 인베스팅닷컴 CFD 기준 · HH:MM:SS'",
          "S&P500 (US 500 · CFD)" in sh["title"] and "CFD" in sh["title"]
          and "US 500 · CFD" in sh["sub"] and bool(re_cfd.search(sh["sub"])), sh["title"] + " | " + sh["sub"])
    check(f"[{tag}] 상세 시트 통계 — 기준(인베스팅닷컴 CFD 기준)·출처·갱신(HH:MM:SS) · 계약·만기 없음",
          "인베스팅닷컴 CFD 기준" in sh["stats"] and "출처" in sh["stats"]
          and bool(re.search(r"갱신\s*\d\d:\d\d:\d\d", sh["stats"]))
          and "계약" not in sh["stats"] and "만기" not in sh["stats"], sh["stats"][:220])
    check(f"[{tag}] 차트 푸터·안내문 — '인베스팅닷컴 CFD' 유지",
          "인베스팅닷컴 CFD" in sh["foot"] and "인베스팅닷컴 CFD" in sh["note"], (sh["foot"] or "")[:120])
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(250)

    det_titles = {"nqf": "나스닥100 (US TECH 100 · CFD)", "ymf": "다우 (US 30 · CFD)", "rtyf": "러셀2000 (US 2000 · CFD)"}
    for sid, want in det_titles.items():
        await pg.evaluate("(id) => openSheet(id)", sid)
        try:
            await pg.wait_for_function("(w) => { const e = document.querySelector('#sheetScroll .d-name'); return !!e && e.innerText.includes(w); }", arg=want, timeout=12000)
        except Exception:
            pass
        await pg.wait_for_timeout(650)
        s2 = await pg.evaluate(SHEET_JS)
        check(f"[{tag}] 상세 시트({sid}) 헤더 — '{want}' + 인베스팅닷컴 CFD 기준 · HH:MM:SS 유지",
              want in s2["title"] and "인베스팅닷컴 CFD 기준" in s2["sub"] and bool(re_cfd.search(s2["sub"])),
              s2["title"] + " | " + s2["sub"])
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(220)

    check(f"[{tag}] 모바일 JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad,
          {"errs": errs[:5], "bad": bad[:5]})
    await ctx.close()

    # ── 4개국어(en·ja·zh) 1줄 확인 ──
    for lang in ("en", "ja", "zh"):
        lctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M,
                                   device_scale_factor=2, has_touch=True, is_mobile=True)
        lpg = await lctx.new_page()
        lerrs, lbad = [], []
        new_listeners(lpg, lerrs, lbad)
        await open_fut(lpg, base, f"?lang={lang}")
        lrows = {r["id"]: r for r in await lpg.evaluate(ROWS_JS)}
        lkp = lrows.get("kospi200f")
        lexp = LANG_EXP[lang]
        ldet = {k: {"name": (lrows.get(k) or {}).get("name"), "fs": (lrows.get(k) or {}).get("fs"),
                    "spanW": (lrows.get(k) or {}).get("spanW"), "gap": (lrows.get(k) or {}).get("gap"),
                    "overSpark": (lrows.get(k) or {}).get("overSpark"), "meta": (lrows.get(k) or {}).get("meta")}
                for k in lexp}
        check(f"[{tag}·{lang}] 4개국어 목록 제목 — 괄호 티커 표시 · 1줄 고정 · 겹침 0px² · 여유 ≥ 2px · 부제 중복 코드 0",
              bool(lkp) and all(
                  r and r["name"] == lexp[k] and row_quality(r, lkp)
                  and r["badge"] == "CFD" and r["tk"] == "" and not CODE_RE.search(r["meta"])
                  and not r["hasInvTxt"] and not r["hasCfdEl"]
                  for k, r in ((k, lrows.get(k)) for k in lexp))
              and not lerrs and not lbad,
              ldet)
        await lctx.close()

    await b.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    if not args.local and not args.live:
        args.local = True

    static_checks()

    if args.local:
        httpd = serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            await mobile_runtime(p, base, "local", False)
        httpd.shutdown()

    if args.live:
        async with async_playwright() as p:
            await mobile_runtime(p, LIVE, "live", True)

    print(f"\n===== v4.12.16 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41216-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

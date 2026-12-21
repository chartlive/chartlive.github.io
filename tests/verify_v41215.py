#!/usr/bin/env python3
"""v4.12.15 검수 — 🙏 기도 제출 예배당 강제 순간이동 버그 수정 + 📈 미국 지수 CFD 4종 카드 2줄 다이어트

  [1] 버그 수정 — 기도 제출 시 현재 공간 유지
    · 원인: 개미놀이터 기도매매 전광판의 send() → church.ceremony() → switchTo('church') 무조건 순간이동
    · 수정: W.cur === 'church' 일 때만 예배당 기도 연출, 다른 공간(트레이딩룸·법당·한강·하와이·길바닥·화성)은
      switchTo 없이 그 자리 캐릭터 말풍선 '기도가 등록됐어요 🙏' (prDoneBub 4개국어)
    · 소스에 switchTo('church')·setSpace('church') 잔존 0
  [2] 시장 → 선물 목록 카드 2줄 다이어트
    · 목록 제목(1줄): S&P500 · 나스닥100 · 다우 · 러셀2000 (배지 [CFD]와 중복이라 CFD 표기 생략 · listName)
    · 목록 부제(1줄): [CFD] + US 500/US TECH 100/US 30/US 2000 + 실시간/마감
    · 노란 '인베스팅닷컴 CFD 기준 · HH:MM:SS' 배지는 목록에서 제거 → 상세 헤더·통계·차트 푸터·AI 컨텍스트·리포트에만 유지
    · 상세 헤더 정식 이름 'S&P500 (US 500 · CFD)' 그대로
  [3] 버전 동기화 4.12.15
    · app.js v4.12.15 · v480_widgets.js 4.12.15 · v483_report.js 4.12.15 · sw.js ml-v4.12.15 + 이력 주석
    · index/en/ja/zh/about/privacy · manifest.json · manifest.webmanifest ?v=4.12.15
    · 공지사항 NOTICE_LATEST 4.12.15 · 제목 4개국어 · 본문 2줄 × 4개국어
  [4] 유지
    · 워커 v1.9.24 무변경 · v4.12.8 SEO 자산 diff 0 · v4.12.13 CSS 3파일 diff 0 + SVG 아이콘 통일
    · v4.12.14 루나·레오 19.9초 심리스 루프 자산(용량·SHELL) 유지
  [5] 라이브/로컬 실측 (모바일 390×844)
    · 시장 → 선물: esf/nqf/ymf/rtyf 제목 1줄(S&P500·나스닥100·다우·러셀2000) · 부제 [CFD] US 500 실시간 1줄
      · 카드 높이 ≈ 코스피200 선물 카드 높이 · 목록에 '인베스팅닷컴 CFD 기준' 0 · r-cfd 0
      · 상세 시트 헤더 'S&P500 (US 500 · CFD) · US 500 · CFD · 인베스팅닷컴 CFD 기준 · HH:MM:SS' 유지
    · 개미놀이터: 트레이딩룸에서 기도 폼 제출(요청은 가짜 응답으로 대체해 공개 글 오염 0)
      → 공간 trading 그대로 · 예배당 praying false · 트레이딩룸 캐릭터 말풍선 '기도가 등록됐어요 🙏' · 카메라/스크롤 그대로
    · 법당·한강·화성·하와이·길바닥: ceremony() 후에도 공간 유지 + 말풍선 + 예배당 praying false
    · 예배당: ceremony() → praying true (기존 기도 연출 정상)
    · JS 예외 0 · 자사 4xx/5xx 0
    · 스크린샷 v41215-{local|live}-trading-stay.png · v41215-{local|live}-fut-list.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41215.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41215.py --live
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
UA_M = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8993
BASE_COMMIT = "d3030aa"   # v4.12.14 라이브 기준 (무변경 비교)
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

    # ── 버전 동기화 4.12.15 ──
    check("버전 4.12.15 — app·v480_widgets·v483_report·sw ml-v4.12.15·?v=4.12.15·manifest",
          "const VERSION = 'v4.12.15';" in app and "const VERSION = '4.12.15';" in wid
          and "var VERSION = '4.12.15';" in rep and "const VERSION = 'ml-v4.12.15';" in sw
          and 'app.js?v=4.12.15' in idx and '?v=4.12.14' not in idx
          and '?v=4.12.15' in man and '?v=4.12.15' in wman
          and '4.12.14' not in man and '4.12.14' not in wman,
          {"app": "const VERSION = 'v4.12.15';" in app, "wid": "const VERSION = '4.12.15';" in wid,
           "rep": "var VERSION = '4.12.15';" in rep, "sw": "ml-v4.12.15" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.15 쿼리 · 이전 4.12.14 없음",
              "?v=4.12.15" in s and "?v=4.12.14" not in s)
    check("sw.js v4.12.15 주석 · 캐시 ml-v4.12.15 · SHELL 유지(seamless/talk/poster)",
          "* v4.12.15:" in sw and "캐시 ml-v4.12.15" in sw
          and all(f in sw for f in ("./assets/luna-seamless.mp4", "./assets/leo-seamless.mp4",
                                    "./assets/luna-talk.mp4", "./assets/leo-talk.mp4",
                                    "./assets/luna-poster.webp", "./assets/leo-poster.webp")))

    # ── 공지사항 ──
    check("공지사항 NOTICE_LATEST 4.12.15", "const NOTICE_LATEST = '4.12.15';" in wid)
    i15 = wid.find('{ ver: "v4.12.15"')
    i14 = wid.find('{ ver: "v4.12.14"')
    blk = wid[i15:i14] if 0 <= i15 < i14 else ""
    mt = re.search(r't: \[(.*?)\], it: \[', blk, re.S)
    t_q = qcount(mt.group(1)) if mt else 0
    it_lines = [ln for ln in blk[blk.find("it: ["):].splitlines() if ln.strip().startswith('["')] if blk else []
    it_ok = len(it_lines) == 2 and all(qcount(ln) == 4 for ln in it_lines)
    check(f"[공지] v4.12.15 항목 최신 등록 — 제목 4개국어({t_q}개) · 본문 2줄 × 4개국어 {len(it_lines)}줄",
          bool(blk) and t_q == 4 and it_ok, {"t_q": t_q, "it": [qcount(x) for x in it_lines]})
    check("[공지] v4.12.15 문구 — 기도 순간이동 수정 · 미국 지수 카드(4개국어) · 두부글자 ⛶/🤖 없음",
          "기도" in blk and "예배당" in blk and "순간이동" in blk
          and "Prayer" in blk and "祈祷" in blk and "祈り" in blk
          and "CFD" in blk and "S&P500" in blk and "⛶" not in blk and "🤖" not in blk)

    # ── [1] 기도 순간이동 버그 수정 ──
    check("[버그] 소스에 switchTo('church') · setSpace('church') 잔존 0 (app.js·v480_widgets.js)",
          "switchTo('church')" not in wid and 'switchTo("church")' not in wid
          and "setSpace('church')" not in wid and "switchTo('church')" not in app
          and "setSpace('church')" not in app)
    ci = wid.find("ceremony() {\n        if (!acts.church) return;")
    cblk = wid[ci:ci + 900] if ci >= 0 else ""
    cend = cblk.find("\n      },")
    if cend > 0:
        cblk = cblk[:cend]
    check("[버그] __ML_SPACES.ceremony() — 예배당이면 기존 예배당 연출 · 다른 공간이면 switchTo 없이 prDoneBub 말풍선",
          bool(cblk) and "switchTo" not in cblk and "acts.church.ceremony()" in cblk
          and "if (W.cur === 'church')" in cblk and "const msg = T('prDoneBub');" in cblk
          and "acts[W.cur]" in cblk and "a.say(msg, 3.4)" in cblk and "SPEECH.space = W.cur" in cblk,
          cblk[:280])
    check("[버그] prDoneBub 4개국어 i18n — '기도가 등록됐어요 🙏'",
          bool(re.search(r"prDoneBub: \['기도가 등록됐어요 🙏', '[^']+', '[^']+', '[^']+'\],", wid)))
    # 기도 제출 흐름: send() → church.ceremony() 그대로 호출(수정은 ceremony 안에서 분기) · 스크롤/카메라 리셋 없음
    ai = wid.find("plazaReq('POST', '/prayer/add'")
    si = wid.rfind("async function send() {", 0, ai) if ai > 0 else -1
    sub = wid[si:wid.find("/* 🛡️ 관리자 로그인", si)] if si >= 0 else ""
    check("[버그] 기도 제출 send() — 변경 없이 church.ceremony() 호출 · scrollIntoView/camReset 없음",
          "if (church) church.ceremony();" in sub and "prayerBurst(sendBtn);" in sub
          and "scrollIntoView" not in sub and "camReset" not in sub and "window.scrollTo" not in sub)

    # ── [2] 미국 지수 CFD 4종 목록 카드 2줄 다이어트 ──
    check("[카드] ITEMS 4종 listName — S&P500 · 나스닥100 · 다우 · 러셀2000 (4개국어 · CFD 표기 없음)",
          all(f in app for f in (
              "listName:{ko:'S&P500',en:'S&P 500',zh:'标普500',ja:'S&P500'}",
              "listName:{ko:'나스닥100',en:'Nasdaq 100',zh:'纳斯达克100',ja:'ナスダック100'}",
              "listName:{ko:'다우',en:'Dow',zh:'道琼斯',ja:'ダウ'}",
              "listName:{ko:'러셀2000',en:'Russell 2000',zh:'罗素2000',ja:'ラッセル2000'}"))
          and "const nmList = (it) => {" in app and "return ln[L] || ln.ko || nm(it);" in app)
    rowblk = app[app.find("function rowHtml(it, reorder) {"):]
    rowblk = rowblk[:rowblk.find("function pricePlainHTML")]
    check("[카드] rowHtml — 목록 제목 nmList(1줄) · 부제 r-tk 항상 표시 · r-cfd/노란 출처 배지 제거 · 정식 이름은 nm 유지(상세)",
          "const nmTxt = nmList(it);" in rowblk and '<span class="r-tk">${it.tk}</span>' in rowblk
          and "r-cfd" not in rowblk and "data-cfd" not in rowblk and "cfdSrcTxt(q)" not in rowblk
          and "const nmHtml = longName ? nmTxt.replace" in rowblk
          and "longName ? ' wrap' : ''" in rowblk)
    check("[카드] 상세 헤더·통계·차트 푸터·AI 컨텍스트·리포트 — '인베스팅닷컴 CFD 기준 · HH:MM:SS' 유지",
          'class="d-cfd" id="dCfd"' in app and "cfdSrcTxt(q)" in app and "escHtml(it.short || it.tk)" in app
          and "if (it.cfd) {\n      /* v4.12.10 · CFD" in app and "add('기준', CFD_TXT());" in app
          and "cfd ? ' · ' + cfdSrcTxt(cfd) : ''" in app
          and "미국 지수 CFD는 인베스팅닷컴 CFD 기준" in app
          and "간밤 미 증시 & 미국 지수 CFD" in rep)
    check("[카드] 목록 제목에 'CFD' 접미사 없음 — listName 값 4종에 CFD 미포함",
          all(x in app for x in ("ko:'S&P500'", "ko:'나스닥100'", "ko:'다우'", "ko:'러셀2000'"))
          and not re.search(r"listName:\{[^}]*CFD", app))

    # ── [4] 유지 ──
    check("[유지] 워커 v1.9.24 무변경", "v: '1.9.24'" in read("worker/index.js")
          and git_unchanged(["worker/index.js"]) is True)
    seo = ["robots.txt", "sitemap.xml", "icons/og-share.png", "cbdf27cb493d4bba9fa615091a4a63c5.txt"]
    for f in seo:
        check(f"[유지] SEO 자산 {f} 존재", os.path.isfile(os.path.join(ROOT, f)))
    check("[유지] v4.12.14(d3030aa) 대비 SEO 자산·CSS 3파일 diff 0",
          git_unchanged(seo) is True
          and git_unchanged(["styles.css", "v480_widgets.css", "v483_report.css"]) is True)
    check("[유지] v4.12.13 SVG 아이콘 통일 — window.__ML_ICONS·ML_SVG · stroke 1.8 · 3D 도구 ICO()",
          "window.__ML_ICONS = {" in wid and 'stroke-width="1.8"' in wid
          and "ICO('help')" in wid and "ICO('cam')" in wid and "ICO('full')" in wid and "ICO('close')" in wid)
    check("[유지] v4.12.14 루나·레오 19.9초 심리스 루프 — 자산 용량·AI_SEAMLESS·SHELL 유지",
          all(os.path.isfile(os.path.join(ROOT, "assets", f))
              and os.path.getsize(os.path.join(ROOT, "assets", f)) == sz for f, sz in SEAMLESS.items())
          and "luna: 'assets/luna-seamless.mp4'" in wid and "leo: 'assets/leo-seamless.mp4'" in wid
          and "./assets/luna-seamless.mp4" in sw and "./assets/leo-seamless.mp4" in sw)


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
  const R = (e) => { if (!e) return { w: 0, h: 0 }; const b = e.getBoundingClientRect(); return { w: +b.width.toFixed(2), h: +b.height.toFixed(2) }; };
  const nm = el.querySelector('.r-name'); const sp = nm ? nm.querySelector('span') : null;
  const meta = el.querySelector('.r-meta'); const tk = el.querySelector('.r-tk');
  const badge = meta ? meta.querySelector('.badge') : null; const st = meta ? meta.querySelector('.r-state') : null;
  return { id: el.dataset.id || '', name: nm ? nm.innerText.replace(/\\u200b/g, '').trim() : '',
    meta: meta ? meta.innerText.replace(/\\s+/g, ' ').trim() : '', full: el.innerText.replace(/\\s+/g, ' ').trim(),
    rowH: R(el).h, nameH: R(nm).h, nameCls: nm ? nm.className : '', metaH: R(meta).h,
    spanRects: sp ? sp.getClientRects().length : 0, spanH: sp ? +sp.getBoundingClientRect().height.toFixed(2) : 0,
    hasCfdEl: !!el.querySelector('.r-cfd'), hasInvTxt: /인베스팅닷컴 CFD 기준/.test(el.innerText),
    tk: tk ? tk.textContent.trim() : '', badge: badge ? badge.textContent.trim() : '',
    state: st ? st.textContent.trim() : '', stateCls: st ? st.className : '',
    wrap: nm ? nm.classList.contains('wrap') : false };
})"""

SHEET_JS = """() => {
  const q = (s) => document.querySelector(s);
  const tx = (e) => e ? e.innerText.replace(/\\s+/g, ' ').trim() : '';
  return { title: tx(q('#sheetScroll .d-name')), sub: tx(q('#sheetScroll .d-sub')),
    stats: tx(q('#dStats')), foot: tx(q('#chartSrc')), note: tx(q('#dNote')).slice(0, 600) };
}"""

SPACE_JS = """(k) => {
  const S = window.__ML_SPACES; if (!S) return { none: true };
  const g = S.getState();
  const HS = { temple: window.__ML_TEMPLE3D, trading: window.__ML_TRADING3D, mars: window.__ML_MARS3D,
    hangang: window.__ML_HANGANG3D, hawaii: window.__ML_HAWAII3D, street: window.__ML_STREET3D };
  let h = null; let A = null; try { A = HS[k] || null; h = A && A.getState ? A.getState() : null; } catch (_) {}
  let church = null; try { church = window.__ML_PRAYER3D ? window.__ML_PRAYER3D.getState() : null; } catch (_) {}
  return { space: S.space, stSpace: g.space, speech: g.speech, tabs: g.tabs.map(t => ({ key: t.key, on: t.on, txt: t.txt })),
    cam: (() => { try { return A && A.getCam ? A.getCam() : null; } catch (_) { return null; } })(),
    scroll: (() => { const m = document.querySelector('#main'); return m ? Math.round(m.scrollTop) : -1; })(),
    toast: (() => { const t = document.querySelector('#toast'); return t ? t.textContent : ''; })(),
    bub: h ? (h.bub || '') : '', bubOn: h ? !!h.bubOn : false,
    churchPraying: church ? !!church.praying : null, churchPrayT: church ? church.prayT : null,
    churchBub: church ? (church.bub || '') : '', churchBubOn: church ? !!church.bubOn : false };
}"""


# ══════════════════════════ 모바일 런타임 (390×844) ══════════════════════════
async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M,
                              device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)

    # ── 기도 전광판 요청은 가짜 응답으로 — 실제 공개 글을 남기지 않는다 ──
    posted = []

    async def on_prayer_add(route):
        try:
            body = json.loads(route.request.post_data or "{}")
        except Exception:
            body = {}
        it = {"id": "v41215-verify-%d" % (len(posted) + 1), "text": body.get("text", ""),
              "nick": body.get("nick", "검수"), "amen": 0, "ts": int(time.time() * 1000), "mine": True}
        posted.append(it)
        await route.fulfill(status=200, content_type="application/json",
                            body=json.dumps({"ok": True, "item": it}, ensure_ascii=False))

    async def on_prayer_list(route):
        await route.fulfill(status=200, content_type="application/json",
                            body=json.dumps({"ok": True, "items": posted[:]}, ensure_ascii=False))

    await pg.route("**/prayer/add", on_prayer_add)
    await pg.route("**/prayer/list*", on_prayer_list)

    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.15'", timeout=45000)
    except Exception:
        pass
    ver = await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")
    check(f"[{tag}] 모바일 페이지 로드 — VERSION {ver}", ver == "v4.12.15")

    # ══════════ [2] 시장 → 선물 목록 카드 2줄 다이어트 ══════════
    await pg.wait_for_timeout(2200)
    await dismiss_transient(pg)
    await pg.evaluate("() => { setNav('market'); selectTab('fut'); const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    try:
        await pg.wait_for_function("() => !!document.querySelector('#list .row[data-id=\"esf\"]') && !!document.querySelector('#list .row[data-id=\"kospi200f\"]')", timeout=20000)
    except Exception:
        pass
    await pg.wait_for_timeout(1800)
    rows = await pg.evaluate(ROWS_JS)
    by = {r["id"]: r for r in rows}
    kp, es, nq, ym, ry = by.get("kospi200f"), by.get("esf"), by.get("nqf"), by.get("ymf"), by.get("rtyf")
    exp = {"esf": ("S&P500", "US 500"), "nqf": ("나스닥100", "US TECH 100"),
           "ymf": ("다우", "US 30"), "rtyf": ("러셀2000", "US 2000")}
    open_now = await pg.evaluate("() => { try { return futOpenNow(); } catch (_) { return null; } }")
    st_want = "실시간" if open_now else "마감"
    ok_names = all(r and r["name"] == nm and not r["wrap"] and not r["hasCfdEl"] and not r["hasInvTxt"]
                   and r["spanRects"] <= 1 and abs(r["nameH"] - kp["nameH"]) <= 1.01
                   for k, (nm, _) in exp.items() for r in [by.get(k)])
    check(f"[{tag}] 시장→선물 미국 4종 목록 제목 — S&P500·나스닥100·다우·러셀2000 1줄 고정(줄바꿈 0) · CFD 접미사 0",
          bool(kp) and ok_names,
          {k: {"name": (by.get(k) or {}).get("name"), "nameH": (by.get(k) or {}).get("nameH"),
               "kpNameH": kp["nameH"] if kp else None, "wrap": (by.get(k) or {}).get("wrap"),
               "spanRects": (by.get(k) or {}).get("spanRects")} for k in exp})
    ok_meta = all(r and r["badge"] == "CFD" and r["tk"] == tk and r["state"] == st_want
                  and not r["hasCfdEl"] and not r["hasInvTxt"] and "CFD" in r["meta"]
                  and tk in r["meta"] and "인베스팅닷컴" not in r["meta"]
                  and abs(r["metaH"] - kp["metaH"]) <= 1.01
                  for k, (_, tk) in exp.items() for r in [by.get(k)])
    check(f"[{tag}] 미국 4종 목록 부제 1줄 — [CFD] + 코드(US 500/US TECH 100/US 30/US 2000) + {st_want} · 노란 출처 배지 0",
          ok_meta and bool(kp),
          {k: {"meta": (by.get(k) or {}).get("meta"), "metaH": (by.get(k) or {}).get("metaH"),
               "kpMetaH": kp["metaH"] if kp else None} for k in exp})
    h_diff = {k: round((by.get(k) or {}).get("rowH", 0) - (kp["rowH"] if kp else 0), 2) for k in exp}
    check(f"[{tag}] 미국 4종 카드 높이 = 코스피200 선물 카드 높이와 거의 동일 (2줄 깔끔 · 차이 ±2px)",
          bool(kp) and all(abs(v) <= 2.0 for v in h_diff.values()),
          {"kospi200f": kp["rowH"] if kp else None,
           "esf": (es or {}).get("rowH"), "nqf": (nq or {}).get("rowH"), "ymf": (ym or {}).get("rowH"),
           "rtyf": (ry or {}).get("rowH"), "diff": h_diff})
    check(f"[{tag}] 선물 목록 전체에 '인베스팅닷컴 CFD 기준' 텍스트 0건 · .r-cfd 0개",
          all(not r["hasInvTxt"] and not r["hasCfdEl"] for r in rows)
          and "인베스팅닷컴 CFD 기준" not in await pg.evaluate("() => document.querySelector('#list').innerText"))
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41215-{'live' if is_live else 'local'}-fut-list.png"))

    # 상세 시트 헤더는 정식 이름 + 출처·기준 시각 유지
    await pg.evaluate("() => openSheet('esf')")
    try:
        await pg.wait_for_function("() => { const e = document.querySelector('#sheetScroll .d-name'); return !!e && /US 500 · CFD/.test(e.innerText); }", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(1200)
    sh = await pg.evaluate(SHEET_JS)
    re_cfd = re.compile(r"인베스팅닷컴 CFD 기준 · \d\d:\d\d:\d\d")
    check(f"[{tag}] 상세 시트(esf) 헤더 — 'S&P500 (US 500 · CFD) · CFD 배지' · 부제 'US 500 · CFD · 인베스팅닷컴 CFD 기준 · HH:MM:SS'",
          "S&P500 (US 500 · CFD)" in sh["title"] and "CFD" in sh["title"]
          and "US 500 · CFD" in sh["sub"] and bool(re_cfd.search(sh["sub"])), sh["title"] + " | " + sh["sub"])
    check(f"[{tag}] 상세 시트 통계 — 기준(인베스팅닷컴 CFD 기준)·출처·갱신(HH:MM:SS) · 계약·만기 없음",
          "인베스팅닷컴 CFD 기준" in sh["stats"] and "출처" in sh["stats"]
          and bool(re.search(r"갱신\s*\d\d:\d\d:\d\d", sh["stats"]))
          and "계약" not in sh["stats"] and "만기" not in sh["stats"], sh["stats"][:220])
    check(f"[{tag}] 차트 푸터·안내문 — '인베스팅닷컴 CFD' 유지", "인베스팅닷컴 CFD" in sh["foot"]
          and "인베스팅닷컴 CFD" in sh["note"], (sh["foot"] or "")[:120])
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => openSheet('nqf')")
    try:
        await pg.wait_for_function("() => { const e = document.querySelector('#sheetScroll .d-name'); return !!e && /US TECH 100 · CFD/.test(e.innerText); }", timeout=12000)
    except Exception:
        pass
    await pg.wait_for_timeout(700)
    sh2 = await pg.evaluate(SHEET_JS)
    check(f"[{tag}] 상세 시트(nqf) 헤더 — '나스닥100 (US TECH 100 · CFD)' · 부제 'US TECH 100 · CFD · 인베스팅닷컴 CFD 기준 · HH:MM:SS'",
          "나스닥100 (US TECH 100 · CFD)" in sh2["title"] and "US TECH 100 · CFD" in sh2["sub"]
          and bool(re_cfd.search(sh2["sub"])), sh2["title"] + " | " + sh2["sub"])
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(250)

    # ══════════ [1] 기도 제출 — 공간 유지 ══════════
    await pg.evaluate("() => { setNav('extra'); const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    try:
        await pg.wait_for_function("() => !!window.__ML_SPACES && !!window.__ML_PRAYER3D && !!document.querySelector('.w480-pr-text')", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    try:
        await pg.wait_for_function("() => { try { const t = window.__ML_TRADING3D; const s = t && t.getState ? t.getState() : null; return !!(s && s.ready); } catch (_) { return false; } }", timeout=35000)
    except Exception:
        pass
    await pg.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(900)
    # 3D 무대(트레이딩룸)가 화면에 보이게 스크롤한 뒤, 입력값은 JS로 채워(자동 스크롤 없이) 제출 전 상태를 기록
    await pg.evaluate("""() => { const w = document.querySelector('.w480-sp-world');
        if (w) { const m = document.querySelector('#main'); const r = w.getBoundingClientRect(); const mr = m.getBoundingClientRect();
          m.scrollTop += (r.top - mr.top) - 4; } }""")
    await pg.wait_for_timeout(500)
    txt = "v4.12.15 검수 — 지금 있는 공간 그대로 기도 올려요"
    await pg.evaluate("""(t) => { const e = document.querySelector('.w480-pr-text');
        if (e) { e.value = t; e.dispatchEvent(new Event('input', { bubbles: true })); } }""", txt)
    await pg.wait_for_timeout(200)
    before = await pg.evaluate(SPACE_JS, "trading")
    check(f"[{tag}] 트레이딩룸 진입 — 공간 '{before.get('space')}' · 예배당 praying {before.get('churchPraying')}",
          before.get("space") == "trading" and before.get("churchPraying") is False, before.get("space"))

    await pg.evaluate("() => { const b = document.querySelector('.w480-pr-send'); if (b) b.click(); }")
    try:
        await pg.wait_for_function("() => document.querySelectorAll('.w480-pr-item').length > 0", timeout=8000)
    except Exception:
        pass
    await pg.wait_for_timeout(350)
    after = await pg.evaluate(SPACE_JS, "trading")
    tabs_on = [t["key"] for t in after.get("tabs", []) if t.get("on")]
    check(f"[{tag}] 기도 제출 직후 — 공간 '{after.get('space')}' 그대로 유지 (예배당 이동 0건) · 예배당 praying {after.get('churchPraying')}",
          len(posted) == 1 and after.get("space") == "trading" and after.get("stSpace") == "trading"
          and tabs_on == ["trading"] and after.get("churchPraying") is False,
          {"posted": len(posted), "space": after.get("space"), "tabsOn": tabs_on,
           "churchPraying": after.get("churchPraying")})
    check(f"[{tag}] 그 자리 축하 — 트레이딩룸 캐릭터 말풍선 '{after.get('bub')}' · 기존 토스트 '{after.get('toast')}'",
          "기도가 등록됐어요" in (after.get("bub") or "") and after.get("bubOn") is True
          and "기도가 하늘로" in (after.get("toast") or "")
          and after.get("speech", {}).get("space") == "trading"
          and "기도가 등록됐어요" in (after.get("speech", {}).get("txt") or ""),
          {"bub": after.get("bub"), "bubOn": after.get("bubOn"), "toast": after.get("toast"),
           "speech": after.get("speech")})
    check(f"[{tag}] 기도 제출로 카메라·스크롤 리셋 0 — cam 동일 {after.get('cam') == before.get('cam')} {before.get('cam')} · scroll {before.get('scroll')}→{after.get('scroll')}",
          before.get("cam") is not None and after.get("cam") == before.get("cam") and after.get("scroll") == before.get("scroll"),
          {"camBefore": before.get("cam"), "camAfter": after.get("cam"),
           "scrollBefore": before.get("scroll"), "scrollAfter": after.get("scroll")})
    # 말풍선 보이는 순간 스크린샷 (기도 이펙트 캔버스가 사라진 뒤 · 말풍선 3.4초 유지)
    await pg.wait_for_timeout(1900)
    try:
        await pg.evaluate("() => document.querySelectorAll('.w480-pr-fx').forEach(e => e.remove())")
    except Exception:
        pass
    st_shot = await pg.evaluate(SPACE_JS, "trading")
    await shot(pg, os.path.join(OUT, f"v41215-{'live' if is_live else 'local'}-trading-stay.png"))
    check(f"[{tag}] 스크린샷 순간에도 공간 trading 유지 · 말풍선 '{st_shot.get('bub')}' ({st_shot.get('bubOn')})",
          st_shot.get("space") == "trading" and "기도가 등록됐어요" in (st_shot.get("bub") or ""),
          {"space": st_shot.get("space"), "bub": st_shot.get("bub"), "bubOn": st_shot.get("bubOn")})

    # ceremony() 직접 호출 — 트레이딩룸 유지
    await pg.evaluate("() => window.__ML_SPACES.ceremony()")
    await pg.wait_for_timeout(250)
    d = await pg.evaluate(SPACE_JS, "trading")
    check(f"[{tag}] 트레이딩룸에서 ceremony() 직접 호출 — 공간 '{d.get('space')}' 유지 · 예배당 praying {d.get('churchPraying')}",
          d.get("space") == "trading" and d.get("churchPraying") is False and "기도가 등록됐어요" in (d.get("bub") or ""),
          {"space": d.get("space"), "bub": d.get("bub"), "churchPraying": d.get("churchPraying")})

    # 법당·한강·화성·하와이·길바닥 — 모두 그 자리 유지
    for k in ("temple", "hangang", "mars", "hawaii", "street"):
        await pg.evaluate("(k) => window.__ML_SPACES.switchTo(k)", k)
        await pg.wait_for_timeout(450)
        pre = await pg.evaluate(SPACE_JS, k)
        await pg.evaluate("() => window.__ML_SPACES.ceremony()")
        await pg.wait_for_timeout(300)
        po = await pg.evaluate(SPACE_JS, k)
        ok_k = (pre.get("space") == k and po.get("space") == k and po.get("stSpace") == k
                and po.get("churchPraying") is False
                and po.get("speech", {}).get("space") == k
                and "기도가 등록됐어요" in (po.get("speech", {}).get("txt") or "")
                and ("기도가 등록됐어요" in (po.get("bub") or "")))
        check(f"[{tag}] {k}에서 ceremony() — 공간 '{po.get('space')}' 유지 · 말풍선 '{po.get('bub')}' · 예배당 praying {po.get('churchPraying')}",
              ok_k, {"pre": pre.get("space"), "space": po.get("space"), "bub": po.get("bub"),
                     "speech": po.get("speech"), "churchPraying": po.get("churchPraying")})

    # 예배당 — 기존 그대로 기도 연출
    await pg.evaluate("() => window.__ML_SPACES.switchTo('church')")
    await pg.wait_for_timeout(600)
    c0 = await pg.evaluate(SPACE_JS, "church")
    await pg.evaluate("() => window.__ML_SPACES.ceremony()")
    await pg.wait_for_timeout(350)
    c1 = await pg.evaluate(SPACE_JS, "church")
    check(f"[{tag}] 예배당에서 ceremony() — 공간 'church' · praying {c0.get('churchPraying')}→{c1.get('churchPraying')} · prayT {c1.get('churchPrayT')} (기존 기도 연출 정상)",
          c1.get("space") == "church" and c0.get("churchPraying") is False and c1.get("churchPraying") is True
          and (c1.get("churchPrayT") or 0) > 0,
          {"space": c1.get("space"), "praying0": c0.get("churchPraying"), "praying1": c1.get("churchPraying"),
           "prayT": c1.get("churchPrayT")})

    check(f"[{tag}] 모바일 JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad,
          {"errs": errs[:5], "bad": bad[:5]})
    await ctx.close()
    await b.close()


async def runtime(p, base, tag, is_live):
    await mobile_runtime(p, base, tag, is_live)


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
            await runtime(p, base, "local", False)
        httpd.shutdown()

    if args.live:
        async with async_playwright() as p:
            await runtime(p, LIVE, "live", True)

    print(f"\n===== v4.12.15 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41215-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

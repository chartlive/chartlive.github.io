#!/usr/bin/env python3
"""v4.12.44 검수 — 📉 공매도 더보기 캡처 복구 + 📊 공매도 현황 한눈에 종합 카드 + 📷 캡처·더보기 버튼 전면 통일
                              + 상단 'N초 후 갱신' 카운트다운 제거 + 🎟️ 로또 사러 가기(공식 동행복권)

  1) [P0] 공매도 더보기(시장 탭 short) 상단 📷 캡처 → 이전엔 '캡처할 시세가 없어요' → 이제 종합 공매도 카드 생성
  2) [P0] 홈 공매도 캡처 → 1080px 종합 카드(헤더·기준일 / 코스피·코스닥 요약 바 / 대금순·비중순 TOP 10 2열 /
          3색 절대 게이지 + 등락률 / 3색 범례 / 출처(KIS·KRX) + marketlive.kr 워터마크)
  3) [P1] 홈·시장 모든 카드 캡처·더보기 버튼 통일 — 공용 .ml-capbtn(헤더 우측 상단 28px 알약)
          · .ml-morebtn(카드 맨 아래 36px 풀폭) · 헤더 마지막 = 캡처
  4) [P1] 상단 상태 바 'N초 후 갱신' 카운트다운 제거(폴링은 유지) · '● HH:MM:SS 갱신 · 자동' 유지
  5) [P2] 로또 게임 🎟️ 로또 사러 가기 → 공식 동행복권 https://www.dhlottery.co.kr/ (target=_blank · rel=noopener noreferrer)
  6) [P2] 기타 홈 미니 캡처 — 공포·탐욕(0~100)·VIX(0~40) 구간 눈금 바 추가

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41244.py          # 로컬
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41244.py --live   # 라이브

  산출물(live): screenshots/v41244-live-short-home-cap.png
                screenshots/v41244-live-short-more-cap.png
                screenshots/v41244-live-home-buttons.png
                screenshots/v41244-live-lotto-buy.png
                screenshots/v41244-{local|live}-report.json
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
PORT = 8997
SITE = "https://marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL, NOTES = [], [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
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


def save_dataurl(src, path):
    m = re.match(r"data:image/png;base64,(.*)$", src or "")
    if not m:
        return 0
    data = base64.b64decode(m.group(1))
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def png_size(path):
    """PNG IHDR 에서 (w, h) 읽기 — PIL 없이."""
    try:
        with open(path, "rb") as f:
            b = f.read(24)
        if b[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        return (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"))
    except Exception:
        return None


# ──────────────────────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────────────────────
def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.44 전면 반영 · ?v=4.12.43 잔존 0",
          "?v=4.12.43" not in idx and idx.count("?v=4.12.44") >= 25, idx.count("?v=4.12.44"))
    check("en/ja/zh 랜딩 · manifest ?v=4.12.44",
          all("?v=4.12.44" in read(p) and "?v=4.12.43" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html"))
          and "?v=4.12.44" in read("manifest.json") and "?v=4.12.44" in read("manifest.webmanifest"))
    sw = read("sw.js")
    check("sw.js VERSION ml-v4.12.44 · SHELL app.js/ml_lotto_game/ml_paper_trade/ml_nickname ?v=4.12.44",
          "const VERSION = 'ml-v4.12.44';" in sw and "'./app.js?v=4.12.44'" in sw
          and "'./ml_lotto_game.js?v=4.12.44'" in sw and "'./ml_paper_trade.js?v=4.12.44'" in sw
          and "'./ml_nickname.js?v=4.12.44'" in sw and "app.js?v=4.12.44" in idx
          and "'./assets/luna-seamless.mp4?v=4.12.42b'" in sw)
    app = read("app.js")
    check("app.js VERSION v4.12.44 · v480_widgets 4.12.44 · v483_report 4.12.44",
          "const VERSION = 'v4.12.44';" in app and "const VERSION = '4.12.44';" in read("v480_widgets.js")
          and "var VERSION = '4.12.44';" in read("v483_report.js"))

    # [P0] 공매도 더보기 → 상단 캡처 라우팅
    check("[P0] app.js — doCapture: 시장 탭 short → shortTab · flow → flowTab 라우팅 + ensureShortBoth()",
          "if (kind === 'market' && state.tab === 'short') kind = 'shortTab';" in app
          and "if (kind === 'market' && state.tab === 'flow') kind = 'flowTab';" in app
          and "function ensureShortBoth()" in app
          and "if (kind === 'shortHome' || kind === 'shortTab') { try { await ensureShortBoth(); } catch (_) {} }" in app)

    # [P0] 종합 공매도 카드
    i0 = app.index("function capShortOverviewImage() {")
    i1 = app.index("function capFlowTabImage() {")
    ov = app[i0:i1]
    check("[P0] capShortOverviewImage — 432×2.5(1080px) · 제목 '📊 공매도 현황 한눈에' · 기준일·종가 · 코스피/코스닥 요약",
          "function capShortOverviewImage()" in app and "function shortOvFrame(W, H)" in app and "const S = 2.5;" in app
          and "📊 공매도 현황 한눈에" in ov and " 기준 · " in ov and "종가" in ov and "function shortOvMktSum(rows)" in app
          and "● 코스피" in ov and "● 코스닥" in ov and "평균 비중 " in ov and "최고 비중 " in ov and "최대 대금 " in ov)
    check("[P0] 공매도 종합 카드 — 대금순 TOP 10 · 비중순 TOP 10 2열 · 3색 절대 게이지(10/20) · 등락률 · 3색 범례 · 출처(KIS)·KRX · marketlive.kr",
          "💰 대금순 TOP 10" in ov and "📊 비중순 TOP 10" in ov and "shortOvGauge(g, nameX" in ov
          and "shortChgTxt(r)" in ov and "20%↑ 과열" in ov and "10~20% 주의" in ov and "<10% 보통" in ov
          and "한국투자증권(KIS)" in ov and "marketlive.kr" in ov and "market-live-short-overview-" in ov
          and "shortBarCol(rl) === 'hi' ? UP" in ov)
    check("[P0] 홈·더보기 캡처 모두 같은 종합 카드 — capShortHomeImage / capShortTabImage → capShortOverviewImage",
          "function capShortHomeImage() { return capShortOverviewImage(); }" in app
          and "function capShortTabImage() { return capShortOverviewImage(); }" in app)

    # [P1] 버튼 통일 CSS
    css = read("styles.css")
    check("[P1] styles.css — .ml-capbtn(28px · 999px · 11.5px Bold · 1px rgba(255,255,255,.12) · rgba(255,255,255,.04)) · .ml-morebtn(36px · 12px · 풀폭)",
          ".ml-capbtn{" in css and "height:28px; padding:0 10px; border-radius:999px;" in css
          and "border:1px solid rgba(255,255,255,.12); background:rgba(255,255,255,.04);" in css
          and "font-size:11.5px; font-weight:700; line-height:1;" in css
          and ".ml-morebtn{" in css and "width:100%; height:36px;" in css and "font-weight:800" in css
          and ".hm-h > .ml-capbtn{ margin-left:auto; }" in css)
    wcss = read("v480_widgets.css")
    check("[P1] v480_widgets.css — 위젯 카드 .ml-capbtn 여백 0 · 모달 ⛶ → 📷 순서 · .w480-rk-more 36px 통일",
          ".w480-hd .ml-capbtn{ margin-left:0; }" in wcss and ".w480-modal-hd .w480-fsbtn{ margin-left:auto; }" in wcss
          and "height:36px; border-radius:12px; background:rgba(255,255,255,.04);" in wcss)

    # [P1] index.html 마크업 — 캡처 = 헤더 우측 끝, 더보기 = 카드 맨 아래
    def last_in(sec_id, cls):
        a = idx.index('id="%s"' % sec_id)
        b = idx.find('<div class="hm-sec"', a + 10)
        chunk = idx[a:b if b > 0 else None]
        return chunk.rfind(cls) > chunk.find('id="%s"' % sec_id) and cls in chunk

    hdr_more = []
    for sec in ("hMktSec", "hShortSec", "hWatchSec", "hCalSec", "hNewsSec"):
        a = idx.index('id="%s"' % sec)
        chunk = idx[a:idx.find('<div class="hm-sec"', a + 10) if idx.find('<div class="hm-sec"', a + 10) > 0 else len(idx)]
        hmh = chunk[chunk.index('class="hm-h"'):chunk.index('</div>', chunk.index('class="hm-h"'))]
        if 'ml-morebtn' in hmh:
            hdr_more.append(sec)
    check("[P1] index.html — 홈 5개 카드(글로벌·공매도·관심·일정·속보) 더보기 = 헤더가 아니라 카드 맨 아래 .ml-morebtn",
          len(hdr_more) == 0
          and all(('class="hm-more ml-morebtn" id="%s"' % i) in idx for i in ("hMktMore", "hShortMore", "hWatchMore", "hCalMore", "hNewsMore"))
          and idx.index('id="hMktMore"') > idx.index('id="hQuick"')
          and idx.index('id="hShortMore"') > idx.index('id="hShort"')
          and idx.index('id="hWatchMore"') > idx.index('id="hWatch"')
          and idx.index('id="hCalMore"') > idx.index('id="hCal"')
          and idx.index('id="hNewsMore"') > idx.index('id="hNews"'), hdr_more)
    hmh_mkt = idx[idx.index('id="hMktSec"'):idx.index('id="hQuick"')]
    check("[P1] index.html — 캡처 버튼 = .ml-capbtn · 헤더 우측 끝(히트맵 다음=마지막) · 매매동향/공매도 '📷 캡처' 텍스트 포함",
          'class="ml-capbtn" id="capHome"' in idx
          and 'data-minicap="trend" aria-label="투자자 매매동향 캡처"' in idx
          and 'class="ml-capbtn" data-minicap="trend"' in idx
          and 'class="ml-capbtn" data-minicap="short"' in idx
          and hmh_mkt.rfind('class="ml-capbtn"') > hmh_mkt.rfind('hm-heat')
          and 'class="capbtn mini' not in idx)

    wj = read("v480_widgets.js")
    check("[P1] v480_widgets.js — 위젯 카드 캡처 6곳+모달 2곳 .ml-capbtn(+텍스트) · 더보기 .ml-morebtn 3곳 · 구 w480-ai-cap 잔존 0",
          wj.count('ml-capbtn') >= 8 and wj.count('ml-morebtn') >= 3
          and 'w480-ai-cap' not in wj
          and wj.count('class="ml-capbtn') >= 6)
    check("[P1] app.js — sg-cap(공포·탐욕/VIX) .ml-capbtn ic · trsec 캡처 .ml-capbtn trcap · 24H .ml-capbtn ov-cap + .ml-morebtn",
          'class="ml-capbtn ic sg-cap"' in app and 'class="ml-capbtn trcap"' in app and app.count('class="ml-capbtn trcap"') >= 3
          and 'class="ml-capbtn ov-cap"' in app and 'class="ov-more ml-morebtn"' in app)

    # [P1] 카운트다운 제거
    check("[P1] app.js — 'N초 후 갱신' 카운트다운 표시 제거(폴링·nextTickAt 유지) · 상태 텍스트 '갱신 · 자동' 유지",
          "`${left}초 후 갱신`" not in app and "cd.textContent = '수동 모드'" not in app
          and "cd.hidden = true; cd.textContent = '';" in app
          and "갱신 · ${state.settings.refresh === 0 ? '수동 갱신' : '자동'}" in app
          and "nextTickAt = Date.now() + ms;" in app)

    # [P2] 로또 사러 가기
    lotto = read("ml_lotto_game.js")
    check("[P2] ml_lotto_game.js — 🎟️ 로또 사러 가기 → https://www.dhlottery.co.kr/ · target=_blank · rel=noopener noreferrer",
          'id="mllBuy"' in lotto and 'href="https://www.dhlottery.co.kr/"' in lotto
          and 'target="_blank" rel="noopener noreferrer"' in lotto and "🎟️ 로또 사러 가기" in lotto
          and "공식 동행복권" in lotto)
    check("[P2] v480_widgets.js — 공포·탐욕/VIX 미니 캡처에 구간 눈금 바(zoneG) 추가",
          "let zoneG = null;" in wj and "zoneG.ticks.forEach" in wj and "kind === 'fng' && isNum(d.v)" in wj)


# ──────────────────────────────────────────────────────────────
# 공통 브라우저 헬퍼
# ──────────────────────────────────────────────────────────────
async def wait_for(pg, expr, tries=40, gap=400):
    for _ in range(tries):
        try:
            v = await pg.evaluate(expr)
        except Exception:
            v = None
        if v:
            return v
        await pg.wait_for_timeout(gap)
    return None


CLOSE_CAP_JS = "() => { const b = document.querySelector('#capClose'); if (b) b.click(); }"


async def modal_state(pg):
    return await pg.evaluate("""() => {
        const m = document.querySelector('#capModal');
        const it = (typeof CAP !== 'undefined' && CAP.items && CAP.items[0]) || null;
        const cv = it && it.canvas;
        const open = !!(m && !m.hidden && m.classList.contains('on') || (m && getComputedStyle(m).display !== 'none' && m.className.indexOf('capmodal') >= 0));
        return { cls: m ? m.className : '', open: open, items: (typeof CAP !== 'undefined' && CAP.items) ? CAP.items.length : 0,
                 w: cv ? cv.width : 0, h: cv ? cv.height : 0, name: (typeof CAP !== 'undefined' && CAP.name) || '',
                 toast: (document.querySelector('#toast') || {}).textContent || '' };
    }""")


async def button_report(pg):
    return await pg.evaluate("""() => {
        const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
        const caps = [...document.querySelectorAll('.ml-capbtn, .capbtn')].filter(vis).map((e) => {
            const s = getComputedStyle(e), r = e.getBoundingClientRect();
            const hd = e.closest('.hm-h,.sg-h,.ov-h,.w480-hd,.trsec-h,.w480-modal-hd');
            return { cls: e.className, txt: (e.innerText || '').trim().slice(0, 12), h: Math.round(r.height), w: Math.round(r.width),
                     br: s.borderRadius, fs: parseFloat(s.fontSize), fw: s.fontWeight, bw: s.borderTopWidth, bc: s.borderTopColor, bg: s.backgroundColor,
                     inHd: !!hd, last: hd ? (hd.children[hd.children.length - 1] === e) : null,
                     rightGap: hd ? Math.round(hd.getBoundingClientRect().right - r.right) : null,
                     cardRightGap: (() => { const c = e.closest('.hm-sec, .w480-card, .ovcard, .trsec, .sg-item'); return c ? Math.round(c.getBoundingClientRect().right - r.right) : null; })() };
        });
        const mores = [...document.querySelectorAll('.ml-morebtn')].filter(vis).map((e) => {
            const s = getComputedStyle(e), r = e.getBoundingClientRect();
            const prev = e.previousElementSibling;
            const pr = prev ? prev.getBoundingClientRect() : null;
            const c = e.parentElement ? e.parentElement.getBoundingClientRect() : null;
            return { cls: e.className, txt: (e.innerText || '').trim().slice(0, 14), h: Math.round(r.height), w: Math.round(r.width),
                     br: s.borderRadius, fs: parseFloat(s.fontSize), fw: s.fontWeight, bw: s.borderTopWidth, bc: s.borderTopColor, bg: s.backgroundColor,
                     afterPrev: pr ? (r.top >= pr.bottom - 1) : null, fullW: c ? Math.abs(r.width - (c.width - 0)) <= 26 : null };
        });
        return { caps, mores };
    }""")


def buttons_consistent(rep):
    caps, mores = rep["caps"], rep["mores"]
    if len(caps) < 8 or len(mores) < 6:
        return False, {"nCaps": len(caps), "nMores": len(mores)}
    bad_h = [c for c in caps if c["h"] != 28]
    bad_br = [c for c in caps if c["br"] not in ("999px", "9999px")]
    fs = sorted(set(round(c["fs"], 2) for c in caps))
    fw = sorted(set(c["fw"] for c in caps))
    last_ok = [c for c in caps if c["inHd"] and c["last"] is not True]
    edges = [c for c in caps if (c["cardRightGap"] is not None and c["cardRightGap"] > 26)]
    mh = [m for m in mores if m["h"] != 36]
    mbr = [m for m in mores if m["br"] != "12px"]
    mfs = sorted(set(round(m["fs"], 2) for m in mores))
    mpos = [m for m in mores if m["afterPrev"] is not True]
    ok = (not bad_h and not bad_br and len(fs) == 1 and fw == ["700"] and not last_ok and not edges
          and not mh and not mbr and len(mfs) == 1 and not mpos)
    return ok, {"nCaps": len(caps), "nMores": len(mores), "capH": sorted(set(c["h"] for c in caps)), "capFs": fs, "capFw": fw,
                "badLast": [(c["cls"][:24], c["txt"]) for c in last_ok][:4], "badEdge": [(c["cls"][:24], c["cardRightGap"]) for c in edges][:4],
                "moreH": sorted(set(m["h"] for m in mores)), "moreFs": mfs, "moreBr": sorted(set(m["br"] for m in mores)),
                "morePosBad": [m["cls"][:30] for m in mpos][:4]}


# ──────────────────────────────────────────────────────────────
# 2) 로컬 브라우저 검증
# ──────────────────────────────────────────────────────────────
async def local_flow(p):
    httpd = serve(ROOT)
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, locale="ko-KR")
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(7000)

    # [P1] 상태 바 — 카운트다운 제거
    st = await pg.evaluate("""() => { const cd = document.querySelector('#countdown'), tx = document.querySelector('#statusText'), wv = document.querySelector('#wxChip');
        const sr = document.querySelector('#statusBar').getBoundingClientRect(), wr = wv ? wv.getBoundingClientRect() : null, tr = tx.getBoundingClientRect();
        return { cdHidden: !cd || cd.hidden, cdTxt: cd ? cd.textContent : '', cdH: cd ? Math.round(cd.getBoundingClientRect().height) : 0,
                 stx: tx.textContent, hasCount: /초 후 갱신/.test(document.querySelector('#statusBar').innerText),
                 wxRightGap: wr && wr.width ? Math.round(sr.right - wr.right) : null, stxW: Math.round(tr.width),
                 refreshBtn: !!document.querySelector('#refreshBtn') }; }""")
    check("[local] 상단 상태 바 — 'N초 후 갱신' 카운트다운 없음(#countdown hidden·빈 값) · '갱신 · 자동' 유지 · 날씨 칩 우측 끝 · ↻ 버튼",
          st["cdHidden"] and st["cdTxt"] == "" and "갱신 ·" in st["stx"] and not st["hasCount"]
          and st["wxRightGap"] is not None and st["wxRightGap"] <= 6 and st["refreshBtn"], st)

    # [P1] 홈 버튼 통일
    rep = await button_report(pg)
    ok, det = buttons_consistent(rep)
    check("[local] 홈 카드 캡처 버튼 전부 .ml-capbtn — 높이 28 · 알약 999px · 같은 글자크기(11.5px×폰트배율) · Bold · 헤더 마지막(우측 끝)",
          ok, det)

    # [P0] 홈 공매도 캡처 → 종합 카드
    await pg.evaluate("() => { const b = document.querySelector('[data-minicap=\"short\"]'); b && b.click(); }")
    await wait_for(pg, "() => (typeof CAP !== 'undefined' && CAP.items && CAP.items.length === 1)", tries=30, gap=400)
    m = await modal_state(pg)
    src = await pg.evaluate("() => (document.querySelector('#capImg') || {}).src || ''")
    lp = os.path.join(OUT, "v41244-local-short-home-cap.png")
    n = save_dataurl(src, lp)
    txt = await pg.evaluate("() => (typeof CAP !== 'undefined' && CAP.text) || ''")
    wh = png_size(lp)
    check("[P0] 홈 공매도 캡처 → 1080px 종합 카드(대금순·비중순 TOP 10 · 코스피·코스닥 요약 · 범례 · KIS/KRX · marketlive.kr)",
          m["items"] == 1 and m["w"] == 1080 and m["h"] >= 1400 and wh is not None and wh[0] == 1080 and n > 100000
          and "short-overview" in m["name"] and "공매도 현황 한눈에" in txt and "대금순 TOP 10" in txt and "비중순 TOP 10" in txt
          and "코스피" in txt and "코스닥" in txt and "marketlive.kr" in txt, {"m": m, "wh": wh, "bytes": n, "txt": txt[:160]})
    await pg.screenshot(path=os.path.join(OUT, "v41244-local-short-home-cap-modal.png"))
    await pg.evaluate(CLOSE_CAP_JS)
    await pg.wait_for_timeout(500)

    # [P0] 더보기 → 시장 공매도 뷰 → 상단 📷 캡처 (이전: '캡처할 시세가 없어요')
    await pg.evaluate("() => { const el = document.querySelector('#hShortMore'); el && el.click(); }")
    await wait_for(pg, "() => state.nav === 'market' && state.tab === 'short' && !!document.querySelector('#shList .shrow')", tries=30, gap=400)
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => { const b = document.querySelector('#capMarket'); b && b.click(); }")
    await wait_for(pg, "() => (typeof CAP !== 'undefined' && CAP.items && CAP.items.length === 1)", tries=30, gap=400)
    m2 = await modal_state(pg)
    src2 = await pg.evaluate("() => (document.querySelector('#capImg') || {}).src || ''")
    lp2 = os.path.join(OUT, "v41244-local-short-more-cap.png")
    n2 = save_dataurl(src2, lp2)
    wh2 = png_size(lp2)
    check("[P0] 공매도 더보기(시장 탭 short) 상단 📷 캡처(#capMarket) → 정상 생성(1080×1500+) · '캡처할 시세가 없어요' 토스트 0",
          m2["items"] == 1 and m2["w"] == 1080 and m2["h"] >= 1400 and wh2 is not None and wh2[0] == 1080 and n2 > 100000
          and "캡처할 시세가 없어요" not in (m2["toast"] or "") and "short-overview" in m2["name"], {"m": m2, "wh": wh2, "bytes": n2})
    await pg.evaluate(CLOSE_CAP_JS)
    await pg.wait_for_timeout(500)
    # trsec 헤더 버튼도 같은 카드 + 버튼 스펙
    tb = await pg.evaluate("""() => { const b = document.querySelector('[data-trcap="shortTab"]'); if (!b) return null; const r = b.getBoundingClientRect(), s = getComputedStyle(b);
        return { h: Math.round(r.height), br: s.borderRadius, cls: b.className, last: b.parentElement.lastElementChild === b, gapRight: Math.round(document.querySelector('#shSec').getBoundingClientRect().right - r.right) }; }""")
    await pg.evaluate("() => { const b = document.querySelector('[data-trcap=\"shortTab\"]'); b && b.click(); }")
    await wait_for(pg, "() => (typeof CAP !== 'undefined' && CAP.items && CAP.items.length === 1)", tries=20, gap=300)
    m3 = await modal_state(pg)
    check("[P0] 공매도 상위 30 헤더 [📷 캡처] — .ml-capbtn(28px 알약) · 헤더 마지막 · 같은 종합 카드 생성",
          tb is not None and tb["h"] == 28 and tb["br"] == "999px" and "ml-capbtn" in tb["cls"] and tb["last"] and tb["gapRight"] <= 26
          and m3["items"] == 1 and m3["w"] == 1080, {"tb": tb, "m3": m3})
    await pg.evaluate(CLOSE_CAP_JS)
    await pg.wait_for_timeout(400)

    # [P2] 로또 사러 가기
    await pg.evaluate("() => { try { window.openLottoGame && window.openLottoGame(); } catch (_) {} }")
    await pg.wait_for_timeout(1200)
    lot = await pg.evaluate("""() => { const a = document.querySelector('#mllBuy'); if (!a) return null; const r = a.getBoundingClientRect();
        const cx = r.left + r.width / 2, cy = r.top + r.height / 2; const hit = document.elementFromPoint(cx, cy);
        return { href: a.getAttribute('href'), target: a.target, rel: a.rel, txt: a.innerText.replace(/\\s+/g, ' ').trim(),
                 w: Math.round(r.width), h: Math.round(r.height), inFoot: !!a.closest('#mllFoot'),
                 hitSelf: !!(hit && (hit === a || a.contains(hit))), afterDraw: a.previousElementSibling && a.previousElementSibling.id === 'mllDraw' }; }""")
    check("[P2] 로또 게임 — 🎟️ 로또 사러 가기 버튼(메인 CTA 바로 아래) · href=https://www.dhlottery.co.kr/ · target=_blank · rel=noopener noreferrer · 가려짐 없음",
          lot is not None and lot["href"] == "https://www.dhlottery.co.kr/" and lot["target"] == "_blank"
          and "noopener" in lot["rel"] and "noreferrer" in lot["rel"] and "로또 사러 가기" in lot["txt"]
          and "공식 동행복권" in lot["txt"] and lot["w"] > 200 and lot["h"] >= 36 and lot["inFoot"] and lot["hitSelf"] and lot["afterDraw"], lot)
    await pg.screenshot(path=os.path.join(OUT, "v41244-local-lotto-buy.png"))

    check("[local] JS 페이지 예외 0", len(errs) == 0, errs[:3])
    await b.close()
    httpd.shutdown()
    return {"errs": errs, "status": st, "buttons": det, "homeCap": m, "moreCap": m2, "trcap": tb, "lotto": lot}


# ──────────────────────────────────────────────────────────────
# 3) 라이브 검증 (marketlive.kr)
# ──────────────────────────────────────────────────────────────
async def live_flow(p):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, resps = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    pg.on("response", lambda r: resps.append((r.url, r.status)))
    sep = "?cb=" + str(int(time.time()))
    await pg.goto(SITE + "/" + sep, wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(4000)
    ver = await pg.evaluate("() => (typeof VERSION !== 'undefined') ? VERSION : ''")
    check("[live] marketlive.kr VERSION v4.12.44 (캐시버스팅 ?v=4.12.44)", ver == "v4.12.44", ver)

    await wait_for(pg, "() => document.querySelectorAll('#hShort .shrow').length >= 3 && (SHORT.top.kospi && SHORT.top.kospi.rows || []).length > 0", tries=40, gap=500)

    # [P1] 상태 바 카운트다운 제거
    st = await pg.evaluate("""() => { const cd = document.querySelector('#countdown'), tx = document.querySelector('#statusText'), bar = document.querySelector('#statusBar');
        return { cdHidden: !cd || cd.hidden, cdTxt: cd ? cd.textContent : '', stx: tx ? tx.textContent : '', barTxt: bar ? bar.innerText.replace(/\\n/g, ' | ') : '',
                 hasCount: /초 후 갱신/.test(bar ? bar.innerText : '') || /\\d+초 후 갱신/.test(document.body.innerText.slice(0, 2000)) }; }""")
    check("[live] 상단 상태 바 — 'N초 후 갱신' 카운트다운 표시 없음 · '● HH:MM:SS 갱신 · 자동' 유지",
          st["cdHidden"] and st["cdTxt"] == "" and "갱신 ·" in st["stx"] and not st["hasCount"], st)

    # [P1] 홈 버튼 통일 + 스크린샷
    rep = await button_report(pg)
    ok, det = buttons_consistent(rep)
    check("[live] 홈 카드 캡처·더보기 버튼 통일 — 캡처=헤더 우측 끝 28px 알약 · 더보기=카드 맨 아래 36px 풀폭",
          ok, det)
    # 여러 카드가 한 화면에 보이도록 세로 긴 뷰포트로 한 장에
    await pg.set_viewport_size({"width": 390, "height": 1500})
    await pg.wait_for_timeout(500)
    await pg.evaluate("""() => { const el = document.querySelector('#hShortSec'); el.scrollIntoView({ block: 'start' }); const m = document.querySelector('#main'); m.scrollBy(0, -84); }""")
    await pg.wait_for_timeout(700)
    await pg.screenshot(path=os.path.join(OUT, "v41244-live-home-buttons.png"))
    await pg.set_viewport_size({"width": 390, "height": 844})
    await pg.wait_for_timeout(500)

    # [P0] 홈 공매도 캡처 → PNG 저장
    await pg.evaluate("() => { const el = document.querySelector('#hShortSec'); el && el.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { const b = document.querySelector('[data-minicap=\"short\"]'); b && b.click(); }")
    await wait_for(pg, "() => (typeof CAP !== 'undefined' && CAP.items && CAP.items.length === 1)", tries=30, gap=400)
    m = await modal_state(pg)
    src = await pg.evaluate("() => (document.querySelector('#capImg') || {}).src || ''")
    lp = os.path.join(OUT, "v41244-live-short-home-cap.png")
    n = save_dataurl(src, lp)
    wh = png_size(lp)
    txt = await pg.evaluate("() => (typeof CAP !== 'undefined' && CAP.text) || ''")
    check("[P0] 라이브 홈 공매도 캡처 → 1080px 종합 카드 PNG 저장(v41244-live-short-home-cap.png · 1500+px) · 대금순/비중순 TOP 10 텍스트 포함",
          m["items"] == 1 and m["w"] == 1080 and m["h"] >= 1400 and wh is not None and wh[0] == 1080 and n > 100000
          and "short-overview" in m["name"] and "공매도 현황 한눈에" in txt and "대금순 TOP 10" in txt and "비중순 TOP 10" in txt
          and "marketlive.kr" in txt, {"m": m, "wh": wh, "bytes": n})
    await pg.evaluate(CLOSE_CAP_JS)
    await pg.wait_for_timeout(600)

    # [P0] 공매도 더보기 → 상단 📷 캡처 → PNG 저장
    await pg.evaluate("() => { const b = [...document.querySelectorAll('#tabs .tab, #tabs button')].find(x => x.textContent.includes('공매도')); if (b) b.click(); }")
    await wait_for(pg, "() => state.nav === 'market' && state.tab === 'short' && !!document.querySelector('#shList .shrow')", tries=30, gap=400)
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => { const b = document.querySelector('#capMarket'); b && b.click(); }")
    await wait_for(pg, "() => (typeof CAP !== 'undefined' && CAP.items && CAP.items.length === 1)", tries=30, gap=400)
    m2 = await modal_state(pg)
    src2 = await pg.evaluate("() => (document.querySelector('#capImg') || {}).src || ''")
    lp2 = os.path.join(OUT, "v41244-live-short-more-cap.png")
    n2 = save_dataurl(src2, lp2)
    wh2 = png_size(lp2)
    check("[P0] 라이브 공매도 더보기(시장 탭 공매도) 📷 캡처 → 정상 생성(1080×1500+) · PNG 저장(v41244-live-short-more-cap.png) · 토스트 오류 0",
          m2["items"] == 1 and m2["w"] == 1080 and m2["h"] >= 1400 and wh2 is not None and wh2[0] == 1080 and n2 > 100000
          and "캡처할 시세가 없어요" not in (m2["toast"] or "") and "short-overview" in m2["name"], {"m": m2, "wh": wh2, "bytes": n2})
    await pg.evaluate(CLOSE_CAP_JS)
    await pg.wait_for_timeout(500)
    tb = await pg.evaluate("""() => { const b = document.querySelector('[data-trcap="shortTab"]'); if (!b) return null; const r = b.getBoundingClientRect(), s = getComputedStyle(b);
        return { h: Math.round(r.height), br: s.borderRadius, cls: b.className, gapRight: Math.round(document.querySelector('#shSec').getBoundingClientRect().right - r.right) }; }""")
    check("[live] 공매도 상위 30 헤더 [📷 캡처] — .ml-capbtn 28px 알약 · 우측 끝", tb is not None and tb["h"] == 28 and tb["br"] == "999px" and "ml-capbtn" in tb["cls"] and tb["gapRight"] <= 26, tb)

    # [P2] 로또 사러 가기 (라이브)
    await pg.evaluate("() => { try { window.openLottoGame && window.openLottoGame(); } catch (_) {} }")
    await pg.wait_for_timeout(1500)
    lot = await pg.evaluate("""() => { const a = document.querySelector('#mllBuy'); if (!a) return null; const r = a.getBoundingClientRect();
        const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        return { href: a.getAttribute('href'), target: a.target, rel: a.rel, txt: a.innerText.replace(/\\s+/g, ' ').trim(), w: Math.round(r.width), h: Math.round(r.height),
                 hitSelf: !!(hit && (hit === a || a.contains(hit))), afterDraw: a.previousElementSibling && a.previousElementSibling.id === 'mllDraw' }; }""")
    check("[live] 로또 게임 — 🎟️ 로또 사러 가기 · https://www.dhlottery.co.kr/ · _blank · noopener noreferrer · 클릭 가능(가림 없음)",
          lot is not None and lot["href"] == "https://www.dhlottery.co.kr/" and lot["target"] == "_blank"
          and "noopener" in lot["rel"] and "noreferrer" in lot["rel"] and "로또 사러 가기" in lot["txt"] and "공식 동행복권" in lot["txt"]
          and lot["w"] > 200 and lot["h"] >= 36 and lot["hitSelf"] and lot["afterDraw"], lot)
    await pg.screenshot(path=os.path.join(OUT, "v41244-live-lotto-buy.png"))

    check("[live] JS 페이지 예외 0", len(errs) == 0, errs[:3])
    bad = [x for x in resps if x[1] >= 400 and ("marketlive.kr" in x[0] or "workers.dev" in x[0])]
    check("[live] 주요 요청 4xx/5xx 0", len(bad) == 0, bad[:5])
    await b.close()
    return {"errs": errs, "ver": ver, "status": st, "buttons": det, "homeCap": m, "moreCap": m2, "trcap": tb, "lotto": lot}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    tag = "live" if args.live else "local"
    static_checks()
    report = {"tag": tag, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}

    async def run():
        async with async_playwright() as p:
            return await (live_flow(p) if args.live else local_flow(p))

    r = asyncio.run(run())
    report.update(r)
    report["pass"] = len(PASS)
    report["fail"] = len(FAIL)
    report["failed"] = FAIL
    with open(os.path.join(OUT, f"v41244-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"\n==== v4.12.44 [{tag}] PASS {len(PASS)} · FAIL {len(FAIL)} ====")
    for f_ in FAIL:
        print("  FAIL:", f_)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()

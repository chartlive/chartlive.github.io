#!/usr/bin/env python3
"""v4.12.39 검수 — 🎮 통합 모의투자 '🔍 종목 검색' 버튼을 선택 종목·현재가 카드 오른쪽으로 이동.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41239.py          # 로컬
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41239.py --live   # 라이브

  산출물: screenshots/v41239-{local|live}-paper-search-btn.png
          screenshots/v41239-{local|live}-report.json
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
import urllib.error
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8995
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
SITE = "https://marketlive.kr"
PASS, FAIL, NOTES = [], [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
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


def http_req(url, timeout=25, headers=None):
    h = {"user-agent": UA_M, "accept": "*/*", "origin": "https://marketlive.kr", "referer": "https://marketlive.kr/"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, ""


def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.39 전면 반영 (4.12.38 잔존 0)", "4.12.39" in idx and "4.12.38" not in idx, idx.count("4.12.39"))
    check("en/ja/zh 랜딩 ?v=4.12.39", all("4.12.39" in read(p) and "4.12.38" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html")))
    check("manifest ?v=4.12.39", "4.12.39" in read("manifest.json") and "4.12.39" in read("manifest.webmanifest"))
    check("index.html ml_nickname.js ?v=4.12.39b", 'src="ml_nickname.js?v=4.12.39b"' in idx)
    check("index.html ml_paper_trade.js ?v=4.12.39", 'src="ml_paper_trade.js?v=4.12.39" defer' in idx)
    app = read("app.js"); w480 = read("v480_widgets.js"); r483 = read("v483_report.js"); sw = read("sw.js")
    check("app.js VERSION v4.12.39", "const VERSION = 'v4.12.39';" in app)
    check("v480_widgets VERSION 4.12.39 · NOTICE_LATEST 4.12.39", "const VERSION = '4.12.39';" in w480 and "const NOTICE_LATEST = '4.12.39';" in w480)
    check("v483_report VERSION 4.12.39", "var VERSION = '4.12.39';" in r483)
    check("sw.js VERSION ml-v4.12.39 · SHELL ml_nickname ?v=4.12.39b", "const VERSION = 'ml-v4.12.39';" in sw and "'./ml_nickname.js?v=4.12.39b'" in sw)
    m = re.search(r'ver: "v4\.12\.39".*?\n    \] \},', w480, re.S)
    check("공지 NOTICES v4.12.39 4개국어 항목", bool(m) and all(k in (m.group(0) if m else "") for k in ("종목 검색", "Search", "搜索", "銘柄検索")))

    pt = read("ml_paper_trade.js")
    check("ml_paper_trade v1.3.1", "var VERSION = '1.3.1';" in pt)
    check("버튼 문구 '🔍 종목 검색' (구 '전 종목 검색' 버튼 제거)", '>🔍 종목 검색</button>' in pt and '>🔍 전 종목 검색</button>' not in pt and "<b>🔍 종목 검색</b>" in pt)
    check("검색 오버레이 제목 '🔍 종목 검색' · 입력 aria-label '종목 검색'", "<b>🔍 종목 검색</b>" in pt and 'aria-label="종목 검색"></div>' in pt)
    check("칩 바 옆 버튼 제거(.mlp-symrow 폐지) — 칩 바 단독 100% 폭", ".mlp-symrow" not in pt and 'class="mlp-syms" id="mlpStockSyms"' in pt and 'class="mlp-syms" id="mlpCoinSyms"' in pt)
    check("선택 종목·현재가 카드 flex(좌 종목정보 / 우 버튼) CSS", ".mlp-quote{display:flex;align-items:center;justify-content:space-between;" in pt and ".mlp-q-main{flex:1 1 auto;min-width:0;" in pt and "white-space:nowrap;" in pt)
    check("버튼이 시세 헤더 innerHTML 에 포함(주식·코인 공통)", 'class="mlp-q-main"' in pt and pt.count('id="mlpStockSearch"') == 1 and pt.count('id="mlpCoinSearch"') == 1)
    check("워커 무변경(worker/index.js 에 4.12.39 없음 · site 4.12.38 유지)", "4.12.39" not in read("worker/index.js") and "site: '4.12.38'" in read("worker/index.js"))


async def flow_browser(p, base, tag, live):
    b = await p.chromium.launch(headless=True, args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"] if live else [])
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "nav=extra&cb=" + str(int(time.time())), wait_until="load")
    await pg.wait_for_timeout(3200 if live else 2500)
    await pg.evaluate("window.openPaperTrade()")
    await pg.wait_for_timeout(1500)
    # 전체화면(390×844) — 브리프 지정 스크린샷 구도
    await pg.click("#mlpFs")
    await pg.wait_for_timeout(650)
    fs = await pg.evaluate("MLPaperTrade.getState().fs")
    box = await pg.locator("#mlpModal").bounding_box()
    check(f"[{tag}] 모의투자 전체화면 390×844", fs and box and abs(box["width"] - 390) <= 1 and abs(box["height"] - 844) <= 1, box)

    MEASURE = """() => {
      const q = document.getElementById('mlpStockQuote'), b = document.getElementById('mlpStockSearch'),
            s = document.getElementById('mlpStockSyms'), mod = document.getElementById('mlpModal'),
            body = document.getElementById('mlpBody');
      const m = q ? q.querySelector('.mlp-q-main') : null, nm = q ? q.querySelector('.mlp-q-nm') : null;
      const r = e => { const x = e.getBoundingClientRect(); return {x:+x.x.toFixed(1), y:+x.y.toFixed(1), w:+x.width.toFixed(1), h:+x.height.toFixed(1), r:+x.right.toFixed(1), b:+x.bottom.toFixed(1)}; };
      if (!q || !b || !m || !s) return null;
      const rb = r(b), rq = r(q), rm = r(m), rs = r(s);
      return {btnText: b.innerText.trim(), aria: b.getAttribute('aria-label'), quote: rq, btn: rb, main: rm, syms: rs,
        btnInQuote: q.contains(b), symsHasBtn: s.contains(b) || !!document.querySelector('#mlpStockSyms .mlp-searchbtn'),
        gapMainBtn: +(rb.x - rm.r).toFixed(1), centerDiff: +((rb.y + rb.h / 2) - (rq.y + rq.h / 2)).toFixed(1),
        rightPad: +(rq.r - rb.r).toFixed(1), symsWidthDiff: +(rs.w - rq.w).toFixed(1),
        btnWS: getComputedStyle(b).whiteSpace, btnH: Math.round(rb.h), btnW: Math.round(rb.w),
        nmText: nm ? nm.innerText : '', nmClipped: nm ? (nm.scrollWidth > nm.clientWidth) : null,
        modalOverflow: mod.scrollWidth - mod.clientWidth, bodyOverflow: body.scrollWidth - body.clientWidth,
        quoteH: Math.round(rq.h)};
    }"""

    def stock_ok(v, label):
        ok = (v and v["btnText"] == "🔍 종목 검색" and v["aria"] == "종목 검색" and v["btnInQuote"]
              and not v["symsHasBtn"] and v["gapMainBtn"] >= 0 and v["centerDiff"] == 0
              and 6 <= v["rightPad"] <= 16 and abs(v["symsWidthDiff"]) <= 1 and v["btnWS"] == "nowrap"
              and v["btnH"] <= 34 and v["modalOverflow"] <= 0 and v["bodyOverflow"] <= 0)
        check(f"[{tag}] {label} — '🔍 종목 검색' 버튼이 선택 종목·현재가 카드 오른쪽에 세로 중앙 정렬 · 좌측 정보와 안 겹침 · 칩 바 100% 폭 · 넘침 0", ok, v)
        return v

    v0 = stock_ok(await pg.evaluate(MEASURE), "국장 삼성전자")
    # 차트가 실제로 그려진 화면으로 대표 컷을 찍는다(라이브 지연 대비 최대 8초 대기)
    for _ in range(16):
        try:
            lv = (await pg.locator("#mlpStockLive").inner_text()).strip()
        except Exception:
            lv = ""
        if lv and "불러오는" not in lv and "대기" not in lv and "연결" not in lv:
            break
        await pg.wait_for_timeout(500)
    await pg.wait_for_timeout(350)
    await pg.screenshot(path=os.path.join(OUT, f"v41239-{tag}-paper-search-btn.png"))

    # 버튼 클릭 → 검색 오버레이 (제목 '🔍 종목 검색' · 국장 4,345종)
    await pg.click("#mlpStockSearch")
    await pg.wait_for_timeout(1600)
    title = (await pg.locator(".mlp-search-hd b").inner_text()).strip()
    meta0 = await pg.locator("#mlpSearchMeta").inner_text()
    check(f"[{tag}] '🔍 종목 검색' 클릭 → 오버레이 열림 · 제목 '🔍 종목 검색' · 국장 4,345종", await pg.locator("#mlpSearch").is_visible() and title == "🔍 종목 검색" and "4,345종" in meta0, f"{title} | {meta0}")
    await pg.fill("#mlpSearchInp", "ㅅㅅㅈㅈ")
    await pg.wait_for_timeout(600)
    rows = await pg.locator(".mlp-srow").count()
    first = (await pg.locator(".mlp-srow").first.inner_text()) if rows else ""
    check(f"[{tag}] 검색 동작(초성 'ㅅㅅㅈㅈ' → 삼성전자)", rows >= 1 and "삼성전자" in first, first.replace("\n", " | "))
    # 긴 종목명(ETN 37자) 선택 → 말줄임 · 버튼 위치 고정
    await pg.fill("#mlpSearchInp", "하나 Solactive")
    await pg.wait_for_timeout(600)
    if await pg.locator(".mlp-srow").count():
        await pg.locator(".mlp-srow").first.click()
        await pg.wait_for_timeout(1800)
        vlong = stock_ok(await pg.evaluate(MEASURE), "국장 긴 종목명(ETN)")
        check(f"[{tag}] 국장 긴 종목명 말줄임 처리(버튼 밀림 없음) · 버튼 위치 동일", bool(vlong) and vlong["nmClipped"] is True and abs(vlong["btn"]["x"] - v0["btn"]["x"]) <= 1 and abs(vlong["btn"]["w"] - v0["btn"]["w"]) <= 1, f"clip={vlong and vlong['nmClipped']} btnX={vlong and vlong['btn']['x']} vs {v0['btn']['x']}")
    # 미장 검색 → Netflix 긴 영문명
    await pg.click("#mlpStockSearch")
    await pg.wait_for_timeout(500)
    await pg.click('[data-mlp-smkt="US"]')
    await pg.wait_for_timeout(350)
    await pg.fill("#mlpSearchInp", "NFLX")
    await pg.wait_for_timeout(1500)
    if await pg.locator(".mlp-srow").count():
        await pg.locator(".mlp-srow").first.click()
        await pg.wait_for_timeout(2200)
        vus = stock_ok(await pg.evaluate(MEASURE), "미장 Netflix")
        check(f"[{tag}] 미장 종목도 '🔍 종목 검색' 버튼 동일 위치(우측 중앙)", bool(vus) and abs(vus["btn"]["x"] - v0["btn"]["x"]) <= 1 and vus["btn"]["w"] == v0["btn"]["w"], vus and vus["btn"])
    else:
        check(f"[{tag}] 미장 검색 NFLX 결과 표시", False, "0 rows")

    # 코인 탭
    await pg.click('[data-mlp-tab="coin"]')
    await pg.wait_for_timeout(900)
    vc = await pg.evaluate("""() => { const q = document.getElementById('mlpCoinQuote'), b = document.getElementById('mlpCoinSearch'),
        s = document.getElementById('mlpCoinSyms'), mod = document.getElementById('mlpModal'), m = q ? q.querySelector('.mlp-q-main') : null;
        const r = e => { const x = e.getBoundingClientRect(); return {x:+x.x.toFixed(1), y:+x.y.toFixed(1), w:+x.width.toFixed(1), h:+x.height.toFixed(1), r:+x.right.toFixed(1)}; };
        if (!q || !b || !m || !s) return null; const rb=r(b), rq=r(q), rm=r(m), rs=r(s);
        return {btnText:b.innerText.trim(), btnInQuote:q.contains(b), symsHasBtn: s.contains(b) || !!document.querySelector('#mlpCoinSyms .mlp-searchbtn'),
          gapMainBtn:+(rb.x-rm.r).toFixed(1), centerDiff:+((rb.y+rb.h/2)-(rq.y+rq.h/2)).toFixed(1), rightPad:+(rq.r-rb.r).toFixed(1),
          symsWidthDiff:+(rs.w-rq.w).toFixed(1), btnWS:getComputedStyle(b).whiteSpace, modalOverflow:mod.scrollWidth-mod.clientWidth}; }""")
    check(f"[{tag}] 코인 탭 — '🔍 종목 검색' 버튼이 비트코인·현재가 카드 오른쪽에 세로 중앙 정렬 · 칩 바 100% 폭",
          bool(vc) and vc["btnText"] == "🔍 종목 검색" and vc["btnInQuote"] and not vc["symsHasBtn"] and vc["gapMainBtn"] >= 0
          and vc["centerDiff"] == 0 and 6 <= vc["rightPad"] <= 16 and abs(vc["symsWidthDiff"]) <= 1 and vc["btnWS"] == "nowrap" and vc["modalOverflow"] <= 0, vc)
    await pg.click("#mlpCoinSearch")
    await pg.wait_for_timeout(1200)
    ctitle = (await pg.locator(".mlp-search-hd b").inner_text()).strip()
    cmkt = await pg.evaluate("MLPaperTrade._test.searchState().mkt")
    check(f"[{tag}] 코인 '🔍 종목 검색' 클릭 → 오버레이 · 제목 '🔍 종목 검색' · 코인 탭 선택", await pg.locator("#mlpSearch").is_visible() and ctitle == "🔍 종목 검색" and cmkt == "COIN", f"{ctitle} mkt={cmkt}")

    check(f"[{tag}] JS 페이지 예외 0", len(errs) == 0, errs[:4])
    await ctx.close()
    await b.close()


def live_static_checks():
    for p, must, notmust in (("/index.html", "4.12.39", "4.12.38"),
                             ("/ml_paper_trade.js", "var VERSION = '1.3.1';", "🔍 전 종목 검색</button>"),
                             ("/sw.js", "const VERSION = 'ml-v4.12.39';", "const VERSION = 'ml-v4.12.38';")):
        st, hd, body = http_req(SITE + p + "?cb=v41239chk" + str(int(time.time())))
        check(f"라이브 정적 {p} 200 · 4.12.39", st == 200 and must in body and notmust not in body, f"status={st}")


def save_report(tag, mode):
    rep = {"tag": tag, "mode": mode, "at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "pass": len(PASS), "fail": len(FAIL), "failed": FAIL, "passed": PASS, "notes": NOTES}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"v41239-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    print(f"\n=== v4.12.39 [{tag}] PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED:", FAIL)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--url", default="")
    args = ap.parse_args()
    tag = "live" if args.live else "local"
    static_checks()
    if args.live:
        live_static_checks()
        base = args.url or SITE + "/"
    else:
        serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        await flow_browser(p, base, tag, args.live)
    save_report(tag, tag)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

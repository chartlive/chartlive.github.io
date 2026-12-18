#!/usr/bin/env python3
"""v4.9.2b 검수 — 🗺️ 미장 시총별 섹터 히트맵 (Finviz 스타일 Squarified Treemap).

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v492b.py            # 라이브
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v492b.py --local    # 로컬

검수 항목
  A) 정적 — app.js VERSION v4.9.2 · HEAT_SECTORS 6섹터 44종 · 기준 시총 44 · heatSquarify · 글씨 자동 스케일
            styles.css 히트맵 스타일(미국식 #16A34A/#15803D · #DC2626/#B91C1C ↔ 한국식 빨강↑/파랑↓)
            index.html ?v=4.9.2 전환 · 히트맵 모달·홈 버튼 · sw.js ml-v4.9.2
  B) 브라우저 PC(1440×900) — 홈 🗺️ 미장 히트맵 버튼 → 와이드 모달 · 44타일/6섹터 · 면적=시총 비례 ·
            큰 글씨 자동 스케일(>=30px) · 미국식 초록↑/빨강↓ → 한국식 빨강↑/파랑↓ 토글 · 글자 잘림 0 ·
            타일 클릭 → 상세 차트(openSheet) · 주식(미장) 상단 버튼 진입
  C) 브라우저 모바일(390×844) — 꽉 찬 전체 화면(390×844) · 44타일 · 가로 넘침 0 · 글자 잘림 0 ·
            한국식 토글 · 타일 탭 → 상세 차트
스크린샷: screenshots/v492b-live-heatmap-pc.png · v492b-live-heatmap-m.png · 리포트 screenshots/v492b-live-report.json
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
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8872

PASS, FAIL = [], []
T0 = time.time()

HEAT_IDS = ("aapl msft googl meta amzn orcl crm adbe nflx pltr "
            "nvda avgo amd mu tsm qcom txn intc asml arm "
            "brkb jpm v ma bac gs lly unh jnj abbv mrk "
            "tsla wmt cost hd mcd ko pep nke xom cvx cat ge ba").split()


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


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    app, css, idx, sw = rd("app.js"), rd("styles.css"), rd("index.html"), rd("sw.js")

    check("app.js VERSION = v4.9.2", "const VERSION = 'v4.9.2';" in app)
    check("index.html 전 ?v=4.9.2 (styles·v480 위젯·app 등) · 구버전 ?v=4.9.0 없음",
          "styles.css?v=4.9.2" in idx and "v480_widgets.js?v=4.9.2" in idx
          and "v480_widgets.css?v=4.9.2" in idx and "app.js?v=4.9.2" in idx
          and "?v=4.9.0" not in idx)
    check("sw.js ml-v4.9.2 · v4.9.2 주석", "const VERSION = 'ml-v4.9.2';" in sw and "v4.9.2:" in sw)

    # 6섹터 · 44종 (종목 id 가 ITEMS 에 모두 있어야 상세 시트가 열린다)
    sec_ids = re.findall(r"\{ id:'(big|semi|finance|health|consumer|energy)',\s*label:'([^']+)',\s*items:\[([^\]]+)\]", app)
    check("HEAT_SECTORS — 6개 섹터(빅테크·소프트웨어/반도체·AI/금융/헬스케어/소비재·자동차/에너지·산업)",
          len(sec_ids) == 6 and [x[0] for x in sec_ids] == ["big", "semi", "finance", "health", "consumer", "energy"]
          and "빅테크·소프트웨어" in app and "반도체·AI" in app and "헬스케어" in app
          and "소비재·자동차" in app and "에너지·산업" in app, [x[1] for x in sec_ids])
    hit_ids = []
    for _, _, arr in sec_ids:
        hit_ids += re.findall(r"'([a-z0-9]+)'", arr)
    check("히트맵 종목 44종 = 요청 목록과 정확히 일치 (40~48 범위 · 중복 0)",
          len(hit_ids) == 44 and len(set(hit_ids)) == 44 and set(hit_ids) == set(HEAT_IDS),
          {"n": len(hit_ids), "diff": sorted(set(hit_ids) ^ set(HEAT_IDS))})
    items_block = app[app.index("const ITEMS = ["):app.index("/* Yahoo 심볼")]
    item_id_set = set(re.findall(r"\{ id:'([a-z0-9]+)'", items_block))
    check("44종 모두 ITEMS 카탈로그에 존재(타일 클릭 → openSheet 가능) · BRK.B 추가",
          all(i in item_id_set for i in HEAT_IDS) and "id:'brkb'" in app and "key:'BRK.B'" in app)
    base = app[app.index("const HEAT_BASE_CAP = {"):app.index("const HEAT_IDS")]
    base_keys = re.findall(r"([a-z]+):[\d.]+e(?:9|12)", base)
    check("HEAT_BASE_CAP — 44종 기준 시가총액 가중치 모두 존재", set(base_keys) == set(HEAT_IDS), len(base_keys))

    check("Squarified Treemap — heatSquarify(최악 가로세로비 비교 · 짧은 변 기준 스트립 배치)",
          "function heatSquarify(items, x, y, w, h)" in app and "worstOf" in app
          and "if (pw >= ph)" in app and "const stripW" in app and "const stripH" in app)
    check("시총 비례 — 실시간 mktcap 우선, 없으면 기준 시총 / 섹터 헤더 평균 등락률",
          "function heatCapOf(id)" in app and "q.mktcap" in app and "HEAT_BASE_CAP[id]" in app
          and "avg: wn > 0 ? wp / wn : NaN" in app)
    check("글씨 자동 스케일 — 타일 면적(sqrt(w*h)) 비례 · 티커>한글명>등락률 · 잘림 없는 최소크기",
          "Math.sqrt(w * h) * (narrow ? 0.165 : 0.16)" in app and "const fitW = iw / (0.70 * Math.max(2, tk.length));" in app
          and "const fitH = ih / 1.16;" in app and "fs = Math.min(fs, 44, fitW, fitH);" in app
          and "const showTk = fs >= 7.4;" in app and "const showPct = showTk && pf >= 7.5" in app
          and "const showName = showPct" in app)
    check("색 등급 — heatDirCls flat/up0~2/dn0~2 (0.03% 보합 · 0.8% · 2.5% 경계)",
          "function heatDirCls(p)" in app and "Math.abs(p) < 0.03" in app
          and "a >= 2.5 ? 2 : a >= 0.8 ? 1 : 0" in app)

    check("styles.css — 미국식 기본 #16A34A/#15803D · #DC2626/#B91C1C · 보합 #475569",
          "--ht-up1:#16A34A; --ht-up2:#15803D; --ht-dn1:#DC2626; --ht-dn2:#B91C1C; --ht-flat:#475569;" in css)
    check("styles.css — 한국식 토글 [data-heatcol=kr] 상승 빨강 / 하락 파랑",
          '.heatmodal[data-heatcol="kr"]{ --ht-up1:#DC2626; --ht-up2:#B91C1C; --ht-dn1:#2563EB; --ht-dn2:#1D4ED8; }' in css)
    check("styles.css — PC(>=1024px) 와이드 모달 · 모바일 전체 화면",
          "@media (min-width:1024px){" in css and "width:min(96vw, 1380px)" in css
          and "position:fixed; inset:0; z-index:75;" in css)
    check("index.html — 히트맵 모달 마크업 · 홈 글로벌 마켓 헤더 🗺️ 미장 히트맵 버튼 · 색 토글 2종",
          'id="heatModal"' in idx and 'id="heatBoard"' in idx and 'id="heatColorSeg"' in idx
          and 'id="homeHeatBtn"' in idx and "🗺️ 미장 히트맵" in idx
          and "🟢🔴 미국식" in idx and "🔴🔵 한국식" in idx)
    check("app.js — 열기/닫기/색 토글/타일 클릭 → openSheet · 뒤로가기 가드 · 44종 빠른 폴링 연결",
          "function openHeat()" in app and "function closeHeat()" in app and "function bindHeat()" in app
          and "closeHeat();\n      if (id) openSheet(id);" in app
          and "if (heatState.open) { closeHeat(); return true; }" in app
          and "if (heatState.open) for (const id of HEAT_IDS)" in app
          and "if (heatState.open) heatTick();" in app)
    check("index.html — 주식(미장) 상단 🗺️ 미장 히트맵 칩 (stkHeatBtn)",
          "stkHeatBtn" in app and "🗺️ 미장 히트맵</button>" in app)


# ══════════════════════════════════════════════════════════════════════
# B/C) 브라우저 검사
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, js, timeout=15000, step=150):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def dismiss_banner(pg):
    try:
        await pg.evaluate("""() => { const x = document.querySelector('.w480-albanner.on .w480-albanner-x'); if (x) x.click(); }""")
        await pg.wait_for_timeout(250)
    except Exception:
        pass


async def read_heat(pg):
    return await pg.evaluate("""() => {
      const m = document.querySelector('#heatModal');
      if (!m || m.hidden) return null;
      const mr = m.getBoundingClientRect();
      const board = document.querySelector('#heatBoard').getBoundingClientRect();
      const tiles = Array.from(document.querySelectorAll('.ht-tile'));
      const secs = Array.from(document.querySelectorAll('.ht-sector'));
      const rows = tiles.map((t) => {
        const r = t.getBoundingClientRect();
        const tk = t.querySelector('.ht-tk');
        const nm = t.querySelector('.ht-nm');
        const pc = t.querySelector('.ht-pc');
        const st = getComputedStyle(t);
        return {
          id: t.dataset.id, cls: t.className.replace('ht-tile ', ''),
          x: r.x, y: r.y, w: r.width, h: r.height,
          fs: tk ? parseFloat(getComputedStyle(tk).fontSize) : 0,
          tk: tk ? tk.textContent : '', nm: nm ? nm.textContent : '', pc: pc ? pc.textContent : '',
          bg: st.backgroundColor,
          clip: Array.from(t.children).some((sp) => sp.scrollWidth > sp.clientWidth + 1),
        };
      });
      return {
        modal: { w: mr.width, h: mr.height, x: mr.x, y: mr.y },
        board: { w: board.width, h: board.height },
        n: tiles.length, nSec: secs.length,
        secLabels: secs.map((s) => (s.querySelector('.ht-sh b') || {}).textContent || ''),
        secAvg: secs.map((s) => (s.querySelector('.ht-sh em') || {}).textContent || ''),
        tiles: rows,
        col: m.dataset.heatcol,
        title: (document.querySelector('#heatTitle') || {}).textContent || '',
        time: (document.querySelector('#heatTime') || {}).textContent || '',
        overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      };
    }""")


def rgb(s):
    m = re.findall(r"[\d.]+", s or "")
    if not m:
        return None
    if s.startswith("color("):   # color(srgb r g b) — 0~1
        return tuple(float(x) * 255 for x in m[:3])
    return tuple(float(x) for x in m[:3])


def is_green(c):
    return bool(c) and c[1] > c[0] + 30 and c[1] > c[2] + 20


def is_red(c):
    return bool(c) and c[0] > c[1] + 40 and c[0] > c[2] + 30


def is_blue(c):
    return bool(c) and c[2] > c[0] + 40 and c[2] > c[1] + 15


def cap_of(tid):
    base = {"aapl": 4.826, "msft": 3.319, "googl": 3.333, "meta": 1.855, "amzn": 2.844, "orcl": .375258, "crm": .126723, "adbe": .079177, "nflx": .250691, "pltr": .490333,
            "nvda": 3.24, "avgo": 1.834, "amd": .81286, "mu": .98810, "tsm": 1.81, "qcom": .176229, "txn": .262435, "intc": .298587, "asml": .53857, "arm": .201518,
            "brkb": 1.234, "jpm": .805553, "v": .795166, "ma": .57116, "bac": .320308, "gs": .23692,
            "lly": 1.222, "unh": .31445, "jnj": .609049, "abbv": .503755, "mrk": .336457,
            "tsla": 1.536, "wmt": .962965, "cost": .457375, "hd": .331478, "mcd": .198389, "ko": .400765, "pep": .189292, "nke": .048005,
            "xom": .621551, "cvx": .390647, "cat": .26049, "ge": .344669, "ba": .122354}
    return base.get(tid, 1)


SECTORS = {
    "big": ["aapl", "msft", "googl", "meta", "amzn", "orcl", "crm", "adbe", "nflx", "pltr"],
    "semi": ["nvda", "avgo", "amd", "mu", "tsm", "qcom", "txn", "intc", "asml", "arm"],
    "finance": ["brkb", "jpm", "v", "ma", "bac", "gs"],
    "health": ["lly", "unh", "jnj", "abbv", "mrk"],
    "consumer": ["tsla", "wmt", "cost", "hd", "mcd", "ko", "pep", "nke"],
    "energy": ["xom", "cvx", "cat", "ge", "ba"],
}


async def open_from_home(pg, tag):
    await wait_until(pg, "() => typeof VERSION !== 'undefined' && document.getElementById('view-home') && !document.getElementById('view-home').hidden", 20000)
    check(f"[{tag}] 데스크톱/모바일 버전 = v4.9.2", (await pg.evaluate("() => VERSION")) == "v4.9.2", await pg.evaluate("() => VERSION"))
    await dismiss_banner(pg)
    btn = await pg.evaluate("""() => { const b = document.getElementById('homeHeatBtn'); if (!b) return null; const r = b.getBoundingClientRect(); return { txt: b.textContent.trim(), w: Math.round(r.width), h: Math.round(r.height), vis: r.width > 0 && r.top >= 0 }; }""")
    check(f"[{tag}] 홈 > 🌐 글로벌 마켓 헤더에 🗺️ 미장 히트맵 버튼", bool(btn) and "미장 히트맵" in btn["txt"] and btn["vis"], btn)
    await pg.click("#homeHeatBtn")
    ok = await wait_until(pg, "() => { const m = document.getElementById('heatModal'); return m && !m.hidden && document.querySelectorAll('.ht-tile').length === 44; }", 8000)
    await pg.wait_for_timeout(900)
    return ok


async def run_pc(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2, locale="ko-KR", timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    if tag == "live":
        await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?v=4.9.2&t={int(time.time())}"))
        await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))
    await pg.goto(base, wait_until="domcontentloaded")
    ok = await open_from_home(pg, "PC")
    check("[PC] 홈 버튼 → 히트맵 모달 열림 · 44타일", ok)

    d = await read_heat(pg)
    check("[PC] 히트맵 전용 와이드 모달 (1440px 화면에서 1300px+ 캔버스 · 시원한 와이드)",
          d and d["modal"]["w"] >= 1300 and d["modal"]["h"] >= 700 and d["board"]["w"] >= 1250 and d["board"]["h"] >= 560,
          d["modal"] if d else None)
    check("[PC] 6개 섹터 라벨 · 44종 타일 · 섹터 평균 등락률 표시",
          d["nSec"] == 6 and d["n"] == 44 and all(x for x in d["secLabels"])
          and all(l in d["secLabels"] for l in ("빅테크·소프트웨어", "반도체·AI", "금융", "헬스케어", "소비재·자동차", "에너지·산업"))
          and sum(1 for x in d["secAvg"] if x.endswith("%")) >= 5, {"sec": d["secLabels"], "avg": d["secAvg"]})

    # 면적 = 시가총액 비례 (섹터 안에서 타일 면적 점유율 ≈ 기준 시총 점유율)
    tiles = {t["id"]: t for t in d["tiles"]}
    worst = 0.0
    for sk, ids in SECTORS.items():
        area = sum(tiles[i]["w"] * tiles[i]["h"] for i in ids if i in tiles)
        capsum = sum(cap_of(i) for i in ids)
        for i in ids:
            if i not in tiles:
                continue
            a_share = tiles[i]["w"] * tiles[i]["h"] / area
            c_share = cap_of(i) / capsum
            worst = max(worst, abs(a_share - c_share) / c_share)
    check("[PC] 타일 면적 ∝ 시가총액 (섹터 내 면적 점유율 vs 시총 점유율 최대 오차 6% 이내)",
          worst < 0.06, round(worst * 100, 2))
    big4 = sorted(d["tiles"], key=lambda t: -t["w"] * t["h"])[:4]
    check("[PC] 최상위 시총 타일(AAPL·NVDA·MSFT·GOOGL 등)이 가장 큰 면적 & 티커·한글명·등락률 모두 표시",
          all(t["id"] in ("aapl", "nvda", "msft", "googl", "amzn") for t in big4)
          and all(t["tk"] and t["nm"] and t["pc"].endswith("%") for t in big4),
          [(t["id"], t["tk"], t["nm"], t["pc"], round(t["w"]), round(t["h"])) for t in big4])

    fs = [t["fs"] for t in d["tiles"] if t["fs"] > 0]
    check("[PC] 시총 크기별 큰 글씨 자동 스케일 — 최대 티커 30px 이상 · 최소 7.5px 이상",
          max(fs) >= 30 and min(fs) >= 7.5 and max(fs) - min(fs) >= 20 and len(fs) >= 40,
          {"max": max(fs), "min": min(fs), "withTicker": len(fs)})
    check("[PC] 글자 잘림 0 (타일 밖으로 반쯤 잘린 글자 없음)", sum(1 for t in d["tiles"] if t["clip"]) == 0,
          [t["id"] for t in d["tiles"] if t["clip"]][:6])

    # 미국식 기본 색: 상승 초록(rgb 22,163,74 / 21,128,61) · 하락 빨강(rgb 220,38,38 / 185,28,28)
    up_t = [t for t in d["tiles"] if t["cls"].startswith("up")]
    dn_t = [t for t in d["tiles"] if t["cls"].startswith("dn")]
    fl_t = [t for t in d["tiles"] if t["cls"] == "flat"]
    check("[PC] 미국식 기본 색 — 상승 타일 초록 · 하락 타일 빨강 (보합 회색 규칙)",
          len(up_t) >= 5 and len(dn_t) >= 5 and all(is_green(rgb(t["bg"])) for t in up_t) and all(is_red(rgb(t["bg"])) for t in dn_t)
          and all(abs(rgb(t["bg"])[0] - 71) < 6 and abs(rgb(t["bg"])[2] - 105) < 6 for t in fl_t),
          {"up": rgb(up_t[0]["bg"]) if up_t else None, "dn": rgb(dn_t[0]["bg"]) if dn_t else None})
    exact = set(t["bg"] for t in d["tiles"])
    check("[PC] 진한 초록/빨강 팔레트(#16A34A/#15803D · #DC2626/#B91C1C) 사용",
          any(t["bg"] == "rgb(22, 163, 74)" for t in d["tiles"]) or any(t["bg"] == "rgb(21, 128, 61)" for t in d["tiles"])
          or any(t["bg"] == "rgb(220, 38, 38)" for t in d["tiles"]) or any(t["bg"] == "rgb(185, 28, 28)" for t in d["tiles"]),
          list(exact)[:6])
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v492b-{tag}-heatmap-pc.png"))
    print("SHOT=" + os.path.join(OUT, f"v492b-{tag}-heatmap-pc.png"))

    # 한국식 토글 — 상승 빨강 · 하락 파랑
    await pg.click("#heatColorSeg [data-heatcol=kr]")
    await pg.wait_for_timeout(350)
    d2 = await read_heat(pg)
    up2 = [t for t in d2["tiles"] if t["cls"].startswith("up")]
    dn2 = [t for t in d2["tiles"] if t["cls"].startswith("dn")]
    pressed = await pg.evaluate("""() => ({ kr: document.querySelector('#heatColorSeg [data-heatcol=kr]').getAttribute('aria-pressed'), us: document.querySelector('#heatColorSeg [data-heatcol=us]').getAttribute('aria-pressed'), col: document.querySelector('#heatModal').dataset.heatcol, ls: localStorage.getItem('ml.heat.col') })""")
    check("[PC] 🔴🔵 한국식 토글 — 상승 빨강 · 하락 파랑 · 토글 상태/저장 반영",
          d2["col"] == "kr" and pressed["kr"] == "true" and pressed["us"] == "false" and pressed["ls"] in ("kr", '"kr"')
          and all(is_red(rgb(t["bg"])) for t in up2) and all(is_blue(rgb(t["bg"])) for t in dn2),
          {"up": rgb(up2[0]["bg"]) if up2 else None, "dn": rgb(dn2[0]["bg"]) if dn2 else None, "p": pressed})
    await pg.screenshot(path=os.path.join(OUT, f"v492b-{tag}-heatmap-pc-kr.png"))
    await pg.click("#heatColorSeg [data-heatcol=us]")
    await pg.wait_for_timeout(250)

    # 타일 클릭 → 상세 차트 시트
    pick = "nvda" if "nvda" in tiles else d["tiles"][0]["id"]
    await pg.click(f".ht-tile[data-id='{pick}']")
    ok = await wait_until(pg, "() => document.querySelector('#heatModal').hidden && document.querySelector('#sheet').classList.contains('open') && !document.querySelector('#sheet').hidden", 6000)
    await pg.wait_for_timeout(1100)
    sh = await pg.evaluate("""() => ({ name: (document.querySelector('#sheetScroll .d-nm') || {}).textContent || '', price: (document.querySelector('#dPrice') || {}).textContent || '', sheet: !document.querySelector('#sheet').hidden })""")
    check(f"[PC] 타일 {pick.upper()} 클릭 → 히트맵 닫힘 + 기존 상세 차트 시트(openSheet) 열림",
          ok and sh["sheet"] and sh["name"] in ("엔비디아", "NVIDIA") and "$" in sh["price"], {"name": sh["name"], "price": sh["price"].replace("\n", " ")[:60]})
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(500)

    # 시장 > 주식(미장) 상단 버튼으로 진입
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(300)
    await pg.evaluate("""() => { const t = document.querySelector('.tab[data-cat=stk]') || Array.from(document.querySelectorAll('#tabs .tab')).find((x) => x.textContent.includes('주식')); if (t) t.click(); }""")
    await pg.wait_for_timeout(500)
    await pg.evaluate("""() => { const b = document.querySelector('[data-stkmkt=US]'); if (b && !b.classList.contains('on')) b.click(); }""")
    await pg.wait_for_timeout(700)
    btn2 = await pg.evaluate("""() => { const b = document.querySelector('#stkHeatBtn'); if (!b) return null; const r = b.getBoundingClientRect(); return { txt: b.textContent.trim(), vis: r.width > 0, brkbRow: !!document.querySelector('#stkRows .stkrow[data-id=brkb]') }; }""")
    check("[PC] 시장 > 주식(미장) 상단 🗺️ 미장 히트맵 칩 + BRK.B 미장 목록 표시", bool(btn2) and btn2["vis"] and "미장 히트맵" in btn2["txt"] and btn2["brkbRow"], btn2)
    if btn2:
        await pg.click("#stkHeatBtn")
        ok2 = await wait_until(pg, "() => !document.querySelector('#heatModal').hidden && document.querySelectorAll('.ht-tile').length === 44", 6000)
        check("[PC] 주식(미장) 상단 칩 → 히트맵 열림", ok2)
        await pg.keyboard.press("Escape")
        await pg.wait_for_timeout(300)
        check("[PC] Esc → 히트맵 닫힘", await pg.evaluate("() => document.querySelector('#heatModal').hidden"))

    await pg.evaluate("() => { try { localStorage.removeItem('ml.heat.col'); } catch (_) {} }")
    check("[PC] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    site_errs = [e for e in errs if "429" not in e and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check("[PC] 사이트 콘솔 오류 0(429·외부 CORS 제외)", len(site_errs) == 0, site_errs[:3])
    await ctx.close()


async def run_m(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA_M, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    if tag == "live":
        await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?v=4.9.2&t={int(time.time())}"))
        await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))
    await pg.goto(base, wait_until="domcontentloaded")
    ok = await open_from_home(pg, "모바일")
    check("[모바일] 홈 버튼 → 히트맵 열림 · 44타일", ok)
    await pg.wait_for_timeout(600)
    d = await read_heat(pg)
    check("[모바일] 화면 꽉 찬 전체 화면 (390×844) · 가로 넘침 0",
          d and abs(d["modal"]["w"] - 390) <= 1 and abs(d["modal"]["h"] - 844) <= 1 and d["overflowX"] <= 0
          and d["board"]["w"] >= 360 and d["board"]["h"] >= 600,
          {"modal": d["modal"] if d else None, "board": d["board"] if d else None})
    check("[모바일] 6섹터 · 44타일 · 섹터 라벨",
          d["nSec"] == 6 and d["n"] == 44 and all(x for x in d["secLabels"]), d["secLabels"])
    fs = [t["fs"] for t in d["tiles"] if t["fs"] > 0]
    check("[모바일] 시총 비례 글씨 — 최대 20px 이상 · 최소 7.5px · 표시 타일 30종 이상",
          max(fs) >= 20 and min(fs) >= 7.5 and len(fs) >= 30, {"max": max(fs), "min": min(fs), "n": len(fs)})
    check("[모바일] 글자 잘림 0", sum(1 for t in d["tiles"] if t["clip"]) == 0, [t["id"] for t in d["tiles"] if t["clip"]][:6])
    up_t = [t for t in d["tiles"] if t["cls"].startswith("up")]
    dn_t = [t for t in d["tiles"] if t["cls"].startswith("dn")]
    check("[모바일] 미국식 색 — 상승 초록 · 하락 빨강",
          len(up_t) >= 5 and len(dn_t) >= 5 and all(is_green(rgb(t["bg"])) for t in up_t) and all(is_red(rgb(t["bg"])) for t in dn_t))
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v492b-{tag}-heatmap-m.png"))
    print("SHOT=" + os.path.join(OUT, f"v492b-{tag}-heatmap-m.png"))

    await pg.tap("#heatColorSeg [data-heatcol=kr]")
    await pg.wait_for_timeout(350)
    d2 = await read_heat(pg)
    up2 = [t for t in d2["tiles"] if t["cls"].startswith("up")]
    dn2 = [t for t in d2["tiles"] if t["cls"].startswith("dn")]
    check("[모바일] 한국식 색 토글 — 상승 빨강 · 하락 파랑",
          d2["col"] == "kr" and all(is_red(rgb(t["bg"])) for t in up2) and all(is_blue(rgb(t["bg"])) for t in dn2),
          {"up": rgb(up2[0]["bg"]) if up2 else None, "dn": rgb(dn2[0]["bg"]) if dn2 else None})
    await pg.screenshot(path=os.path.join(OUT, f"v492b-{tag}-heatmap-m-kr.png"))
    await pg.tap("#heatColorSeg [data-heatcol=us]")
    await pg.wait_for_timeout(250)

    pick = "nvda" if any(t["id"] == "nvda" for t in d["tiles"]) else d["tiles"][0]["id"]
    await pg.tap(f".ht-tile[data-id='{pick}']")
    ok2 = await wait_until(pg, "() => document.querySelector('#heatModal').hidden && document.querySelector('#sheet').classList.contains('open')", 6000)
    await pg.wait_for_timeout(1000)
    sh = await pg.evaluate("""() => ({ name: (document.querySelector('#sheetScroll .d-nm') || {}).textContent || '', price: (document.querySelector('#sheetScroll #dPrice') || document.querySelector('#dPrice') || {}).textContent || '' })""")
    check(f"[모바일] 타일 {pick.upper()} 탭 → 상세 차트 시트 열림",
          ok2 and sh["name"] in ("엔비디아", "NVIDIA") and "$" in sh["price"], {"name": sh["name"], "price": sh["price"].replace("\n", " ")[:50]})
    await pg.evaluate("() => { try { closeSheet(); localStorage.removeItem('ml.heat.col'); } catch (_) {} }")
    check("[모바일] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    site_errs = [e for e in errs if "429" not in e and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check("[모바일] 사이트 콘솔 오류 0(429·외부 CORS 제외)", len(site_errs) == 0, site_errs[:3])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
        if not args.skip_static:
            static_checks()
        tag = "local" if args.local else "live"
        base = LIVE
        if args.local:
            httpd = serve(args.dir)
            base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--no-sandbox"])
            await run_pc(b, base, tag)
            await run_m(b, base, tag)
            await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.2b", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v492b-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:14]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

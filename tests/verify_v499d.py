#!/usr/bin/env python3
"""v4.9.9d 검수 — 📊 매매동향 막대 K 라벨 · 📷 캡처 카드 스파크라인

  · 정적: 버전(v4.9.9d) · trBarK 포맷터 · trDrawBars barFmt(라벨 자리 +26px · 겹침 회피) ·
          홈·선물 막대 호출에만 trBarK(꺾은선·종목·CFTC 미전달) · capSpark 도트 · 캡처 3곳 스파크 확장 · 코인 스파크
  · 브라우저(모바일 390×844):
      - trBarK 단위 검사 · 홈 일별 막대에 K 라벨(양수/음수·겹침 0·잘림 0·X축 라벨 비겹침·주체 색)
      - 오늘 보기: 막대면 3개 라벨 / 꺾은선이면 K 라벨 0(기존 그대로)
      - 코스피200 선물 상세 시트 일별 막대에도 K 라벨
  · 브라우저(PC 1440×900):
      - 홈 일별 막대 K 라벨(폭 넓어 더 많이 표시 · 겹침 0)
      - 📷 캡처 카드: 지수·관심종목·코인 목록에서 종목명~가격 사이 스파크라인 폭 60px+ · 코인도 스파크 채워짐
  · 스크린샷: v499d-live-trend-bar-m.png · v499d-live-trend-bar-pc.png · v499d-live-cap-spark.png (+ watch/coin)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499d.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499d.py            # 라이브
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
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8894

PASS, FAIL = [], []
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


async def wait_until(pg, js, timeout=20000, step=250):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def local_worker_route(ctx, port):
    origin = "https://chartlive.github.io"
    local = f"http://127.0.0.1:{port}"

    async def handler(route):
        try:
            req = route.request
            headers = dict(req.headers)
            headers["origin"] = origin
            resp = await route.fetch(headers=headers)
            body = await resp.body()
            hdrs = dict(resp.headers)
            hdrs["access-control-allow-origin"] = local
            await route.fulfill(status=resp.status, headers=hdrs, body=body)
        except Exception:
            try:
                await route.continue_()
            except Exception:
                pass
    await ctx.route("**/chartlive-proxy.chartlive.workers.dev/**", handler)


# ══════════════════════════════════════════════════════════════════════
# JS 도우미 — 캔버스 fillText 기록(라벨 텍스트·위치·폰트·색·정렬)
# ══════════════════════════════════════════════════════════════════════
HOOK_JS = r"""
window.__ftHook = function (sel) {
  if (!window.__ftOrig) window.__ftOrig = CanvasRenderingContext2D.prototype.fillText;
  window.__ft = [];
  CanvasRenderingContext2D.prototype.fillText = function (t, x, y) {
    if (this.canvas && this.canvas.id === sel) {
      const m = String(this.font).match(/(\d+(?:\.\d+)?)px/);
      const fs = m ? parseFloat(m[1]) : 10;
      window.__ft.push({ t: String(t), x: x, y: y, w: this.measureText(String(t)).width, fs: fs,
        align: this.textAlign, bl: this.textBaseline, font: String(this.font), fill: String(this.fillStyle) });
    }
    return window.__ftOrig.apply(this, arguments);
  };
};
"""

K_RE = re.compile(r"^-?\d+\.\dK$")
INVESTOR_COLS = {"#FBBF24", "#F6465D", "#38BDF8", "#D97706", "#E11D48", "#0284C7"}


def box_of(lab):
    w, fs, x, y = lab["w"], lab["fs"], lab["x"], lab["y"]
    if lab.get("align") == "center":
        x0, x1 = x - w / 2, x + w / 2
    elif lab.get("align") == "right":
        x0, x1 = x - w, x
    else:
        x0, x1 = x, x + w
    if lab.get("bl") == "top":
        y0, y1 = y, y + fs
    elif lab.get("bl") == "middle":
        y0, y1 = y - fs / 2, y + fs / 2
    elif lab.get("bl") == "bottom":
        y0, y1 = y - fs, y
    else:
        y0, y1 = y - fs * 0.82, y + fs * 0.18
    return x0, y0, x1, y1


def overlap(a, b, pad=0.0):
    return a[0] < b[2] - pad and a[2] > b[0] + pad and a[1] < b[3] - pad and a[3] > b[1] + pad


def analyze_bar_labels(labels, slots, cw, ch, unit_k=True):
    """slots: [[label, p, f, o], ...] → 막대 K 라벨 검증용 요약."""
    k = [l for l in labels if K_RE.match(l["t"])]
    boxes = [box_of(l) for l in k]
    overlaps = []
    for i in range(len(k)):
        for j in range(i + 1, len(k)):
            if overlap(boxes[i], boxes[j], 0.4):
                overlaps.append((k[i]["t"], k[j]["t"]))
    vals = set()
    for s in slots:
        for v in s[1:4]:
            if isinstance(v, (int, float)):
                vals.add(v)
    bad_txt = []
    for l in k:
        if not any(abs(abs(v) - abs(float(l["t"].rstrip("K"))) * 1000) <= 60 for v in vals):
            bad_txt.append(l["t"])
    out_of = [l["t"] for l, b in zip(k, boxes) if b[0] < -0.5 or b[2] > cw + 0.5 or b[1] < -0.5 or b[3] > ch + 0.5]
    # X축 날짜 라벨(작은 글씨 · K 아님)과 겹침
    xlabs = [l for l in labels if not K_RE.match(l["t"]) and len(l["t"]) <= 6 and l["fs"] < 10 and re.match(r"^\d", l["t"])]
    xboxes = [box_of(l) for l in xlabs]
    xclash = [l["t"] for l, b in zip(k, boxes) if any(overlap(b, xb, 0.4) for xb in xboxes)]
    ylabs = [l for l in labels if "," in l["t"]]
    pos_bad = [l["t"] for l in k if l["t"].startswith("-") and l.get("bl") != "top"]
    neg_bad = [l["t"] for l in k if not l["t"].startswith("-") and l.get("bl") != "alphabetic"]
    cols_bad = [l["t"] for l in k if l["fill"].upper() not in {c.upper() for c in INVESTOR_COLS}]
    return {
        "n": len(k), "texts": [l["t"] for l in k], "overlaps": overlaps, "bad_txt": bad_txt,
        "out_of": out_of, "xclash": xclash, "n_y": len(ylabs), "n_x": len(xlabs),
        "pos_bad": pos_bad, "neg_bad": neg_bad, "cols_bad": cols_bad,
        "has_neg": any(l["t"].startswith("-") for l in k), "has_pos": any(not l["t"].startswith("-") for l in k),
        "zero": [l["t"] for l in k if l["t"] in ("0.0K", "-0.0K")], "font": k[0]["font"] if k else "",
    }


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(n):
        with open(os.path.join(ROOT, n), encoding="utf-8") as f:
            return f.read()
    app, idx, sw, w480 = rd("app.js"), rd("index.html"), rd("sw.js"), rd("v480_widgets.js")

    check("버전 — app.js v4.9.9d · v480_widgets 4.9.9d · sw.js ml-v4.9.9d · index.html ?v=4.9.9d (15곳↑, 4.9.9c 쿼리 없음)",
          "const VERSION = 'v4.9.9d';" in app and "const VERSION = '4.9.9d';" in w480
          and "const VERSION = 'ml-v4.9.9d';" in sw and idx.count("?v=4.9.9d") >= 15
          and not re.search(r"\?v=4\.9\.9c", idx), idx.count("?v=4.9.9d"))
    check("sw.js 변경 이력에 v4.9.9d 주석", "v4.9.9d:" in sw and "캐시 ml-v4.9.9d" in sw)

    m = re.search(r"function trBarK\(v\) \{.*?\n\}", app, re.S)
    check("trBarK 포맷터 — |v|<50 생략 · (|v|/1000).toFixed(1)+'K' · 음수 '-'",
          bool(m) and "Math.abs(v) < 50" in m.group(0) and "toFixed(1)" in m.group(0)
          and "(v < 0 ? '-' : '')" in m.group(0), (m.group(0)[:160] if m else "없음"))
    check("trDrawBars — 6번째 인자 barFmt · 라벨 자리 캔버스 +26px(cssH + hasLab ? 26) · top 22/bottom 30",
          "function trDrawBars(cv, groups, cssH = 128, sel, axisFmt, barFmt)" in app
          and "const g = trCv(cv, cssH + (hasLab ? 26 : 0))" in app
          and "const top = hasLab ? 22 : 8, bottom = hasLab ? 30 : 18;" in app)
    check("막대 K 라벨 — 양수 위 4px/음수 아래 4px · 큰 값부터 겹침 회피(라벨·막대·X축·잘림)",
          "const y = v > 0 ? zero - h - 4 : zero + h + 4;" in app
          and "cands.sort((a, b) => b.mag - a.mag)" in app
          and "barRects.some((b) => R.x0 < b.x1 + 1" in app
          and "placed.some((p) => R.x0 < p.x1" in app
          and "R.y1 > H - 13" in app)
    check("억원 막대에만 trBarK — 홈 오늘 1 · 홈 일별/주별/월별 1 · 선물 시트 2 (꺾은선·종목 trQty·CFTC 는 그대로)",
          app.count("trDrawBars(cv, groups, 116, keep, null, trBarK)") == 1
          and app.count("trDrawBars(cv, trAgg(rows, MKT_TREND.view), 116, keep, null, trBarK)") == 1
          and app.count("trDrawBars(cv, futGroups(rows), 116, keep, null, trBarK)") == 2
          and "trDrawBars(cv, cftcGroups(a), 158, keep)" in app
          and "trDrawBars(cv, groups, 108, keep, (v) => trQty(v))" in app
          and "trDrawCum(cv, futGroups(rows), 124, keep, fmt)" in app
          and "trDrawIntraday(cv, pts, phase, keep, FUT_AXIS)" in app)
    check("capSpark — 굵은 선(lw 옵션)·둥근 이음·마지막 점 도트(arc) · 그라데이션 채움",
          "function capSpark(ctx, vals, cls, T, x, y, w, h, opt)" in app
          and "ctx.arc(last[0], last[1], Math.max(1.5, lw * 0.78)" in app
          and "ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke();" in app)
    check("캡처 3곳 스파크 확장 — 시장 목록(28px)·반도체(24px)·홈 2열 칸(20px) 모두 이름 끝~가격 왼쪽까지",
          "capSpark(ctx, spark, ch.cls, T, sx, ty + 11, ex - sx, 28, { lw: 2.2, r: 3 })" in app
          and "capSpark(ctx, spark, ch.cls, T, sx, ty + 8, ex - sx, 24, { lw: 2.2, r: 3 })" in app
          and "capSpark(ctx, spark, ch.cls, T, sx, y + 8, ex - sx, 20)" in app
          and "const sx = nameX + ctx.measureText(nf.text).width + 12, ex = priceX0 - 10;" in app)
    check("코인 스파크 — 업비트 15분봉 96개(24시간) → state.sparks · tick 에서 보이는 코인·홈 보드 코인 채움",
          "function queueCoinSpark(item)" in app and "async function pumpCoinSpark()" in app
          and "candles/minutes/15?market=KRW-${coinSym(job.item)}&count=96" in app
          and "coinList.slice(0, 12).forEach(it => queueCoinSpark(it))" in app)
    check("Yahoo 스파크 — 같은 심볼 여러 종목(gold/goldf·silver/silverf) 모두 받음",
          "const ids = Object.keys(YSYM).filter(k => YSYM[k] === row.symbol);" in app
          and "ids.forEach((k) => { state.sparks[k] = closes; })" in app)
    # v4.9.9d 추가 — 기본 탭 순서 · 미장 탭 해외 추정가 카드
    mcat = re.search(r"const CATS = \[(.*?)\n\];", app, re.S)
    cat_ids = re.findall(r"id:\s*'(\w+)'", mcat.group(1)) if mcat else []
    check("기본 탭 순서 — ⭐관심종목 뒤 지수·선물·주식·암호화폐·환율·국내ETF·반도체·원자재·채권",
          cat_ids == ["watch", "idx", "fut", "stk", "coin", "fx", "etf", "semi", "cmd", "bond"], cat_ids)
    check("탭 순서 저장 키 v2(ml.catorder.2) — 기존 기기에도 새 기본 순서 적용",
          "catorder: 'ml.catorder.2'" in app)
    check("주식 탭 — 국장·미장 모두 #stkOvWrap 렌더 · 미장은 기본 필터 'us'(17종) · 국장은 기존(OV.cat)",
          "if (stkView.market === 'KR' ? '<div class=\"ovwrap ovwrap-stk\" id=\"stkOvWrap\"></div>' : '')" not in app
          and '<div class="ovwrap ovwrap-stk" id="stkOvWrap"></div>' in app
          and "usCat: (() => { const c = LS.get(OV_KEY.uscat, 'us'); return OV_CAT_KEYS.includes(c) ? c : 'us'; })()" in app
          and "function ovCur() { return OV.scope === 'us' ? OV.usCat : OV.cat; }" in app
          and "OV.scope = (state.tab === 'stk' && stkView.market === 'US') ? 'us' : '';" in app
          and "OV.scope = (stkView.market === 'US') ? 'us' : '';" in app)


# ══════════════════════════════════════════════════════════════════════
# B) 모바일 390×844
# ══════════════════════════════════════════════════════════════════════
async def run_mobile(b, base, tag, port):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, user_agent=UA_M, locale="ko-KR")
    if port:
        await local_worker_route(ctx, port)
    pg = await ctx.new_page()
    errs, cerrs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: cerrs.append(m.text[:160]) if m.type == "error" else None)
    await pg.goto(base, wait_until="load")
    await wait_until(pg, "() => typeof VERSION !== 'undefined' && document.getElementById('hTrCv') && document.getElementById('hTrCv').width > 10", 25000)
    await pg.wait_for_timeout(1800)

    check(f"{tag} 모바일 버전 = v4.9.9d", (await pg.evaluate("() => VERSION")) == "v4.9.9d")
    unit = await pg.evaluate("() => [trBarK(1500), trBarK(500), trBarK(-1230), trBarK(10000), trBarK(49), trBarK(-49), trBarK(0), trBarK(NaN), trBarK(999)]")
    check(f"{tag} trBarK 단위 — 1500→1.5K · 500→0.5K · -1230→-1.2K · 10000→10.0K · |v|<50 생략",
          unit == ["1.5K", "0.5K", "-1.2K", "10.0K", "", "", "", "", "1.0K"], unit)

    # ── 홈 매매동향 · 일별 막대 ──
    await pg.evaluate("() => { const el = document.getElementById('hTrendSec'); if (el) el.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(400)
    await pg.click("#hTrend [data-trvw='day']")
    await wait_until(pg, "() => MKT_TREND.view === 'day' && (MKT_TREND.rows[MKT_TREND.sel] || []).length > 0", 20000)
    await pg.wait_for_timeout(2200)
    await pg.evaluate(HOOK_JS + "() => { __ftHook('hTrCv'); paintHomeTrend(); }")
    await pg.wait_for_timeout(300)
    rd = await pg.evaluate("""() => {
        const cv = document.getElementById('hTrCv');
        const r = cv.getBoundingClientRect();
        return { labels: window.__ft, cw: r.width, ch: r.height, styleH: cv.style.height,
                 slots: (cv.__trSlots || []).map(s => [s.label, s.p, s.f, s.o]), n: (cv.__trSlots || []).length };
    }""")
    a = analyze_bar_labels(rd["labels"], rd["slots"], rd["cw"], rd["ch"])
    print("   mobile day:", a["n"], a["texts"])
    check(f"{tag} 홈 일별 막대(390px) — K 라벨 8개↑ · 양수·음수 모두 · 0.0K 없음",
          a["n"] >= 8 and a["has_neg"] and a["has_pos"] and not a["zero"], (a["n"], a["texts"][:12]))
    check(f"{tag} 홈 일별 막대(390px) — 라벨끼리 겹침 0 · 막대/차트 밖 잘림 0 · X축 날짜 라벨과 겹침 0",
          not a["overlaps"] and not a["out_of"] and not a["xclash"], {"ov": a["overlaps"][:4], "out": a["out_of"][:4], "x": a["xclash"][:4]})
    check(f"{tag} 홈 일별 막대(390px) — 라벨 값 = 막대 값(trBarK) · 양수 위(alphabetic)/음수 아래(top) · 주체 색",
          not a["bad_txt"] and not a["pos_bad"] and not a["neg_bad"] and not a["cols_bad"] and a["n_x"] >= 5 and a["n_y"] >= 3,
          {"bad": a["bad_txt"][:4], "pb": a["pos_bad"][:3], "nb": a["neg_bad"][:3], "cb": a["cols_bad"][:3], "nx": a["n_x"], "ny": a["n_y"]})
    check(f"{tag} 홈 막대 차트 높이 — 라벨 자리 포함 142px(116+26, Y축 눈금·막대 영역 유지)",
          rd["styleH"] == "142px" and abs(rd["ch"] - 142) < 1.5, {"styleH": rd["styleH"], "ch": rd["ch"]})
    await shot(pg, f"v499d-{tag}-trend-bar-m.png")

    # ── 오늘 보기: 막대면 3개 라벨 / 꺾은선이면 K 라벨 0 ──
    await pg.click("#hTrend [data-trvw='today']")
    await wait_until(pg, "() => MKT_TREND.view === 'today'", 10000)
    await pg.wait_for_timeout(2500)
    td = await pg.evaluate(HOOK_JS + """() => {
        __ftHook('hTrCv'); paintHomeTrend();
        const it = MKT_TREND.intra[MKT_TREND.sel];
        const line = !!(it && it.pts && it.pts.length && (MKT_TREND.sel !== 'fut' || it.pts.length >= 2));
        const cv = document.getElementById('hTrCv'); const r = cv.getBoundingClientRect();
        return { line: line, labels: window.__ft, cw: r.width, ch: r.height, styleH: cv.style.height,
                 slots: (cv.__trSlots || []).map(s => [s.label, s.p, s.f, s.o]) };
    }""")
    ta = analyze_bar_labels(td["labels"], td["slots"], td["cw"], td["ch"])
    if td["line"]:
        check(f"{tag} 홈 오늘 보기 — 장중 꺾은선이면 K 라벨 0(기존 꺾은선 그대로)",
              ta["n"] == 0 and td["styleH"] == "116px", {"n": ta["n"], "styleH": td["styleH"]})
    else:
        exp = [tr for tr in (await pg.evaluate("() => [trBarK((document.getElementById('hTrCv').__trSlots[0]||{}).p), trBarK((document.getElementById('hTrCv').__trSlots[0]||{}).f), trBarK((document.getElementById('hTrCv').__trSlots[0]||{}).o)]")) if tr]
        check(f"{tag} 홈 오늘 보기 — 막대 1세트(3주체)에 K 라벨 · 값 일치 · 겹침 0",
              ta["n"] >= 2 and len(ta["texts"]) == len(exp) and not ta["overlaps"] and not ta["out_of"] and td["styleH"] == "142px",
              {"got": ta["texts"], "exp": exp, "ov": ta["overlaps"]})

    # ── v4.9.9d · 기본 탭 순서(지수·선물·주식·암호화폐·환율·국내ETF·반도체·원자재·채권) ──
    await pg.evaluate("() => selectTab('idx')")
    await wait_until(pg, "() => state.nav === 'market' && state.tab === 'idx'", 8000)
    await pg.wait_for_timeout(1200)
    tabs = await pg.evaluate("() => [...document.querySelectorAll('#tabs .tab')].map(b => b.innerText.replace(/\\s+/g, ' ').trim())")
    want = ["관심종목", "지수", "선물", "주식", "암호화폐", "환율", "국내 ETF", "반도체", "원자재", "채권"]
    got = [re.sub(r"^[^\w가-힣]+\s*", "", t).strip() for t in tabs]
    check(f"{tag} 기본 탭 순서 — 관심종목 뒤 지수·선물·주식·암호화폐·환율·국내ETF·반도체·원자재·채권",
          got == want, got)
    await pg.evaluate("() => { const m = document.getElementById('main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(400)
    await shot(pg, f"v499d-{tag}-market-order.png")

    # ── v4.9.9d · 🏦 주식 > 🇺🇸 미장 탭 해외 추정가 카드(기본 필터 미장 17종) ──
    await pg.evaluate("() => selectTab('stk')")
    await wait_until(pg, "() => document.querySelectorAll('#stkOvWrap .ov-t').length > 0", 18000)
    await pg.wait_for_timeout(900)
    ovjs = """() => ({ n: document.querySelectorAll('#stkOvWrap .ov-t').length,
        on: (document.querySelector('#stkOvWrap .ov-cat.on') || {}).innerText || '',
        names: [...document.querySelectorAll('#stkOvWrap .ov-t .ov-n b')].map(e => e.innerText) })"""
    kr_t = await pg.evaluate(ovjs)
    check(f"{tag} 주식 > 국장 — 해외 추정가 카드는 기존 그대로(전체 대표 12종)",
          kr_t["n"] == 12 and "전체" in kr_t["on"], {"n": kr_t["n"], "on": kr_t["on"], "names": kr_t["names"][:4]})
    await pg.click("#list [data-stkmkt='US']")
    await wait_until(pg, "() => stkView.market === 'US' && document.querySelectorAll('#stkOvWrap .ov-t').length > 0", 15000)
    await pg.wait_for_timeout(1200)
    us_t = await pg.evaluate(ovjs)
    check(f"{tag} 주식 > 미장 — 해외 추정가 카드 표시 · 기본 필터 🇺🇸 미장(17종) · 엔비디아·테슬라·애플 포함",
          us_t["n"] == 17 and "미장" in us_t["on"] and all(x in us_t["names"] for x in ("엔비디아", "테슬라", "애플")),
          {"n": us_t["n"], "on": us_t["on"], "names": us_t["names"][:5]})
    await pg.click("#stkOvWrap [data-ovcat='kr']")
    await pg.wait_for_timeout(700)
    kr2 = await pg.evaluate(ovjs)
    check(f"{tag} 주식 > 미장 — 칩을 누르면 다른 그룹(🇰🇷 국내 10종)도 선택 가능",
          kr2["n"] == 10 and "국내" in kr2["on"], {"n": kr2["n"], "on": kr2["on"]})
    await pg.click("#stkOvWrap [data-ovcat='us']")
    await pg.wait_for_timeout(700)
    us_t2 = await pg.evaluate(ovjs)
    check(f"{tag} 주식 > 미장 — 🇺🇸 칩으로 돌아오면 다시 17종", us_t2["n"] == 17 and "미장" in us_t2["on"], {"n": us_t2["n"], "on": us_t2["on"]})
    await pg.evaluate("() => { const m = document.getElementById('main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(400)
    await shot(pg, f"v499d-{tag}-us-ovref.png")

    # ── 코스피200 선물 상세 시트 · 일별 막대 ──
    await pg.evaluate("() => openSheet('kospi200f')")
    await wait_until(pg, "() => document.getElementById('sheet').classList.contains('open') && !!document.querySelector('#dTrendCv')", 15000)
    await pg.wait_for_timeout(1500)
    ok_fut = await pg.evaluate(HOOK_JS + """() => {
        if (!(MKT_TREND.rows && MKT_TREND.rows.fut && MKT_TREND.rows.fut.length)) return false;
        FUT_VIEW.sess = 'day'; FUT_VIEW.view = 'day'; FUT_VIEW.mode = 'bar';
        __ftHook('dTrendCv');
        renderFutTrend(CH.item || itemById('kospi200f'), MKT_TREND.data && MKT_TREND.data.fut);
        return true;
    }""")
    await pg.wait_for_timeout(900)
    fd = await pg.evaluate("""() => {
        const cv = document.getElementById('dTrendCv'); if (!cv) return null;
        const r = cv.getBoundingClientRect();
        return { labels: window.__ft || [], cw: r.width, ch: r.height, styleH: cv.style.height,
                 slots: (cv.__trSlots || []).map(s => [s.label, s.p, s.f, s.o]) };
    }""")
    fa = analyze_bar_labels(fd["labels"], fd["slots"], fd["cw"], fd["ch"]) if fd else {"n": 0, "texts": []}
    print("   fut sheet:", fa["n"], fa["texts"][:12])
    check(f"{tag} 선물 상세 시트(일별 막대) — K 라벨(주체별) · 값 일치 · 겹침 0 · 잘림 0 · 142px",
          bool(ok_fut) and bool(fd) and fa["n"] >= 2 and not fa["overlaps"] and not fa["out_of"] and not fa["bad_txt"] and fd["styleH"] == "142px",
          {"n": fa["n"], "txt": fa["texts"], "ov": fa.get("overlaps", [])[:3], "out": fa.get("out_of", [])[:3], "h": fd and fd["styleH"]})
    await pg.evaluate("() => { const el = document.getElementById('dTrend'); if (el) el.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(500)
    await shot(pg, f"v499d-{tag}-trend-fut-m.png")

    real = [c for c in cerrs if "429" not in c]   # 429 = 업비트 직접 호출 레이트리밋(앱이 워커 폴백, WS 포함) · 기존 ticker 호출도 동일
    check(f"{tag} 모바일 pageerror 0 · 콘솔 error 0 (429 레이트리밋 제외)", len(errs) == 0 and len(real) == 0,
          {"err": errs[:2], "con": real[:2], "rate429": len(cerrs) - len(real)})
    await ctx.close()


# ══════════════════════════════════════════════════════════════════════
# C) PC 1440×900 + 캡처 카드 스파크라인
# ══════════════════════════════════════════════════════════════════════
CAP_HOOK_JS = r"""
window.__capRec = function (make) {
  window.__sp = [];
  const o = window.capSpark;
  window.capSpark = function (ctx, vals, cls, T, x, y, w, h, opt) {
    window.__sp.push({ x: Math.round(x), w: Math.round(w), y: Math.round(y), h: Math.round(h), n: vals.length, cls: cls });
    return o.apply(this, arguments);
  };
  let out = null;
  try { out = make(); } finally { window.capSpark = o; }
  if (!out) return null;
  const items = visibleItems().slice(0, 12);
  return { url: out.cv.toDataURL('image/png'), sp: window.__sp, ids: items.map(it => it.id),
           sl: items.map(it => (state.sparks[it.id] || []).length) };
};
"""


async def save_dataurl(url, name):
    p = os.path.join(OUT, name)
    with open(p, "wb") as f:
        f.write(base64.b64decode(url.split(",", 1)[1]))
    print(f"   shot -> screenshots/{name}")
    return p


async def run_desktop(b, base, tag, port):
    ctx = await b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, locale="ko-KR")
    if port:
        await local_worker_route(ctx, port)
    pg = await ctx.new_page()
    errs, cerrs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: cerrs.append(m.text[:160]) if m.type == "error" else None)
    await pg.goto(base + ("&cb=pc" if "?" in base else "?cb=pc"), wait_until="load")
    await wait_until(pg, "() => typeof VERSION !== 'undefined' && document.getElementById('hTrCv') && document.getElementById('hTrCv').width > 10", 25000)
    await pg.wait_for_timeout(1800)
    check(f"{tag} PC 버전 = v4.9.9d · body 1440", (await pg.evaluate("() => VERSION")) == "v4.9.9d"
          and (await pg.evaluate("() => Math.round(document.body.getBoundingClientRect().width)")) == 1440)

    await pg.click("#hTrend [data-trvw='day']")
    await wait_until(pg, "() => MKT_TREND.view === 'day' && (MKT_TREND.rows[MKT_TREND.sel] || []).length > 0", 20000)
    await pg.wait_for_timeout(2200)
    await pg.evaluate(HOOK_JS + "() => { __ftHook('hTrCv'); paintHomeTrend(); }")
    await pg.wait_for_timeout(300)
    rd = await pg.evaluate("""() => {
        const cv = document.getElementById('hTrCv'); const r = cv.getBoundingClientRect();
        return { labels: window.__ft, cw: r.width, ch: r.height,
                 slots: (cv.__trSlots || []).map(s => [s.label, s.p, s.f, s.o]) };
    }""")
    a = analyze_bar_labels(rd["labels"], rd["slots"], rd["cw"], rd["ch"])
    print("   pc day:", a["n"], a["texts"])
    check(f"{tag} PC 일별 막대(1440px) — K 라벨 20개↑ · 겹침 0 · 잘림 0 · X축 비겹침",
          a["n"] >= 20 and not a["overlaps"] and not a["out_of"] and not a["xclash"] and not a["bad_txt"],
          {"n": a["n"], "ov": a["overlaps"][:3], "out": a["out_of"][:3], "bad": a["bad_txt"][:3]})
    await pg.evaluate("() => { const el = document.getElementById('hTrendSec'); if (el) el.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(500)
    await pg.screenshot(path=os.path.join(OUT, f"v499d-{tag}-trend-bar-pc.png"))
    print(f"   shot -> screenshots/v499d-{tag}-trend-bar-pc.png")

    # ── 📷 캡처 카드 — 지수(글로벌 마켓) ──
    await wait_until(pg, "() => Object.keys(state.sparks).length > 40", 25000)
    await pg.wait_for_timeout(2500)
    cap = await pg.evaluate(CAP_HOOK_JS + "() => window.__capRec(() => capMarketImage())")
    if cap:
        await save_dataurl(cap["url"], f"v499d-{tag}-cap-spark.png")
        ws = [s["w"] for s in cap["sp"]]
        check(f"{tag} 📷 지수 목록 캡처 — 10행 중 8행↑ 스파크라인 · 폭 60px↑(이전 44px) · 높이 28px",
              len(cap["sp"]) >= 8 and min(ws) >= 60 and max(ws) >= 100 and all(s["h"] == 28 for s in cap["sp"]),
              {"rows": len(cap["sp"]), "w": ws, "ids": cap["ids"][:6]})
    else:
        check(f"{tag} 📷 지수 목록 캡처 렌더", False, "capMarketImage() null")

    # ── 📷 캡처 카드 — 관심종목(코인·국내주식·지수·환율·금) ──
    await pg.evaluate("() => selectTab('watch')")
    await pg.wait_for_timeout(9000)
    cap2 = await pg.evaluate(CAP_HOOK_JS + "() => window.__capRec(() => capMarketImage())")
    if cap2:
        await save_dataurl(cap2["url"], f"v499d-{tag}-cap-spark-watch.png")
        ws = [s["w"] for s in cap2["sp"]]
        sls = dict(zip(cap2["ids"], cap2["sl"]))
        check(f"{tag} 📷 관심종목 캡처 — 코인 스파크(btc) 포함 6행↑ · 폭 60px↑",
              len(cap2["sp"]) >= 6 and min(ws) >= 60 and sls.get("btc", 0) > 2,
              {"rows": len(cap2["sp"]), "w": ws, "sl": sls})

    # ── 📷 캡처 카드 — 코인 탭(새 코인 스파크) ──
    await pg.evaluate("() => selectTab('coin')")
    await pg.wait_for_timeout(9000)
    cap3 = await pg.evaluate(CAP_HOOK_JS + "() => window.__capRec(() => capMarketImage())")
    if cap3:
        await save_dataurl(cap3["url"], f"v499d-{tag}-cap-spark-coin.png")
        ws = [s["w"] for s in cap3["sp"]]
        check(f"{tag} 📷 코인 목록 캡처 — 업비트 15분봉 스파크 5행↑ · 폭 60px↑",
              len(cap3["sp"]) >= 5 and min(ws) >= 60, {"rows": len(cap3["sp"]), "w": ws, "sl": cap3["sl"]})

    # ── 📷 홈(글로벌 증시 요약) 캡처 — 코인·금 칸 스파크 ──
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(7000)
    cap4 = await pg.evaluate(CAP_HOOK_JS + """() => {
        const r = window.__capRec(() => capHomeImage());
        if (r) r.sl = HOME_BOARD.map(id => [id, (state.sparks[id] || []).length]);
        return r;
    }""")
    if cap4:
        await save_dataurl(cap4["url"], f"v499d-{tag}-cap-spark-home.png")
        sls = dict(cap4["sl"])
        check(f"{tag} 📷 홈 캡처 — 10칸 중 8칸↑ 스파크(비트코인·이더리움·금 포함) · 폭 44px↑",
              len(cap4["sp"]) >= 8 and sls.get("btc", 0) > 2 and sls.get("gold", 0) > 2 and min(s["w"] for s in cap4["sp"]) >= 44,
              {"n": len(cap4["sp"]), "sl": cap4["sl"], "w": [s["w"] for s in cap4["sp"]]})

    real = [c for c in cerrs if "429" not in c]   # 429 = 업비트 직접 호출 레이트리밋(앱이 워커 폴백)
    check(f"{tag} PC pageerror 0 · 콘솔 error 0 (429 레이트리밋 제외)", len(errs) == 0 and len(real) == 0,
          {"err": errs[:2], "con": real[:2], "rate429": len(cerrs) - len(real)})
    await ctx.close()


async def shot(pg, name):
    p = os.path.join(OUT, name)
    await pg.screenshot(path=p)
    print(f"   shot -> screenshots/{name}")
    return p


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    try:
        if not args.skip_static:
            static_checks()
        base = LIVE + "?t=" + str(int(time.time()))
        if args.local:
            httpd = serve(ROOT)
            base = f"http://127.0.0.1:{PORT}/index.html?t={int(time.time())}"
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader"])
            try:
                await run_mobile(b, base, tag, PORT if args.local else 0)
                await run_desktop(b, base, tag, PORT if args.local else 0)
            finally:
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.9d", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v499d-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

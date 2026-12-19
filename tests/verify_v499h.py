#!/usr/bin/env python3
"""v4.9.9h 검수 — 🌙 해외 추정가 화면 타일 스파크라인 + 항셍 선물(hsif) 참고 스파크라인(Yahoo ^HSI)

  · 정적: 프론트 — ovTileHtml 타일 안 .ov-sp(data-ovsp·data-ovdir) · ovSparkSvg(그라데이션+끝점 도트) ·
          ovTileSparkSync/ovSparkStart(동시 4·5분 캐시·가시 타일만) · loadKisOverseas 가 d.spark 저장
          워커 — hsiRefSpark(Yahoo ^HSI range=5d&interval=1h → 최근 32점 · Edge Cache 5분) · /kis/hkfront 응답에 spark
          CSS — .ov-sp 24px(PC 26px) · 버전 — app v4.9.9h · widgets 4.9.9h · index ?v=4.9.9h · sw ml-v4.9.9h
  · 워커 라이브: /health v 1.9.8 · site 4.9.9h · feats hk_spark · /kis/hkfront?id=HSI — 가격 22,055 유지 + spark 24~32점
  · 브라우저 라이브(390×844): 홈 🌙 해외 추정가 12종 타일 전부 스파크라인(높이 24px·끝점 도트·방향 색) · 카테고리 칩(지수)
          · 🏦 주식>미장 탭 카드 · 시장>선물 항셍 선물 행 스파크(22,055 유지) · 📷 선물 캡처 카드 항셍 선물 스파크 포함
          · JS 예외 0 · 콘솔 오류 0
      스크린샷: screenshots/v499h-{tag}-ov-tiles.png · v499h-{tag}-cap-fut.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499h.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499h.py            # 라이브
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
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8877
VER = "4.9.9h"

PASS, FAIL = [], []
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


def http_get(url, timeout=45):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify/499h"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, dict(f.headers), f.read().decode("utf-8", "replace")


def http_json(url, timeout=60):
    st, hd, txt = http_get(url, timeout)
    return st, hd, json.loads(txt)


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    w = open(os.path.join(ROOT, "worker/index.js"), encoding="utf-8").read()
    a = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    css = open(os.path.join(ROOT, "styles.css"), encoding="utf-8").read()
    ix = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    wz = open(os.path.join(ROOT, "v480_widgets.js"), encoding="utf-8").read()

    check("프론트 — 해외 추정가 타일(ovTileHtml) 안에 .ov-sp(data-ovsp·data-ovdir) 스파크 컨테이너",
          '<span class="ov-sp" data-ovsp="${escAttr(x.code)}" data-ovdir="${cls}" aria-hidden="true"></span>' in a
          and 'function ovTileHtml(x)' in a)
    check("프론트 — ovSparkSvg 미니 스파크라인(그라데이션 linearGradient + 선 path + 끝점 circle 도트 · var(--up/down/flat))",
          "function ovSparkSvg(vals, cls, w, h)" in a and "<linearGradient id=" in a
          and "stop-opacity:.26" in a and '<circle cx=' in a and 'r="2.4"' in a
          and "const col = cls === 'up' ? 'var(--up)' : cls === 'down' ? 'var(--down)' : 'var(--flat)';" in a)
    check("프론트 — 타일 스파크 동시 4개 제한(OV_SPK.busy < 4) · 5분 메모리 캐시(ovSparkIsFresh) · 중복 요청 공유(OV_SPK.inf) · 보이는 타일만(ovTileSparkSync)",
          "const OV_SPK = { map: {}, inf: {}, q: [], pend: {}, busy: 0 };" in a
          and "function ovSparkIsFresh(code)" in a and "Date.now() - e.t < 5 * 60 * 1000" in a
          and "if (OV_SPK.inf[up]) return OV_SPK.inf[up];" in a and "while (OV_SPK.busy < 4 && OV_SPK.q.length)" in a
          and "function ovTileSparkSync()" in a and "if (el.clientWidth < 24) return;" in a
          and "function ovSparkPaintTiles()" in a and "ovTileSparkSync();" in a)
    check("프론트 — ovPaintAll · renderHome · renderStkList 에서 ovTileSparkSync 호출 · ovEnsureSparks 뒤 타일 다시 그리기 · 워커 폴백 3회 재시도 · 실패는 20초만 기억",
          a.count("ovTileSparkSync();") >= 3 and "await Promise.all([work(), work(), work(), work()]);\n  ovSparkPaintTiles();" in a
          and "for (let attempt = 0; attempt < 3 && closes.length < 3; attempt++)" in a
          and "OV_SPK.map[up] = { t: Date.now(), vals, neg: !(vals.length > 2) };" in a
          and "if (e.neg) return Date.now() - e.t < 20 * 1000;" in a)
    check("프론트 — loadKisOverseas 가 워커 /kis/hkfront 의 d.spark 를 state.sparks[hsif] 에 저장(가격·등락률은 KIS 유지)",
          "Array.isArray(d.spark) && d.spark.length > 2" in a
          and "state.sparks[it.id] = downsample(sv, 40);" in a
          and "src: '한투 KIS', delayed: false, mst: ''," in a)
    check("CSS — .ov-sp 24px · PC 26px · svg width 100%",
          ".ov-sp{ display:block; width:100%; height:24px; margin-top:2px; pointer-events:none; }" in css
          and ".ov-sp svg{ display:block; width:100%; height:100%; overflow:visible; }" in css
          and ".ov-sp{ height:26px; }" in css)
    check("워커 — hsiRefSpark(Yahoo ^HSI range=5d&interval=1h · 최근 32점 · Edge Cache 5분 · 실패 시 직전 성공본)",
          "async function hsiRefSpark()" in w
          and "https://query1.finance.yahoo.com/v8/finance/chart/%5EHSI?range=5d&interval=1h&includePrePost=false" in w
          and "closes.slice(-32).map((v) => Math.round(v * 100) / 100)" in w
          and "edgeGetJson(ck, 5 * 60 * 1000)" in w and "edgePutJson(ck, { ts: Date.now(), spark }, 300)" in w
          and "const old = await edgeGetJsonAny(ck)" in w)
    check("워커 — /kis/hkfront 가 시세(가격 그대로)와 함께 spark 를 실어 준다(stale 폴백 포함) · /health v 1.9.8 · site 4.9.9h · hk_spark",
          "const sparkP = (base === 'HSI') ? hsiRefSpark().catch(() => null) : Promise.resolve(null);" in w
          and "const q = (spark && spark.length > 2) ? Object.assign({}, r, { spark }) : r;" in w
          and "Object.assign({}, c.q, { spark })" in w
          and "v: '1.9.8', site: '4.9.9h'" in w and "'hk_spark'" in w)
    check("버전 — app v4.9.9h · widgets 4.9.9h · index ?v=4.9.9h(15곳) · sw ml-v4.9.9h",
          "const VERSION = 'v4.9.9h';" in a and "const VERSION = '4.9.9h';" in wz
          and ix.count("?v=4.9.9h") == 15 and "?v=4.9.9g" not in ix and "4.9.9g" not in ix
          and "app.js?v=4.9.9h" in ix and "styles.css?v=4.9.9h" in ix and "v480_widgets.js?v=4.9.9h" in ix
          and "const VERSION = 'ml-v4.9.9h';" in sw)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브
# ══════════════════════════════════════════════════════════════════════
def worker_checks():
    try:
        st, _, h = http_json(WORKER + "/health")
        check("워커 /health — v 1.9.8 · site 4.9.9h · feats hk_spark",
              st == 200 and h.get("v") == "1.9.8" and h.get("site") == "4.9.9h" and "hk_spark" in (h.get("feats") or []),
              {k: h.get(k) for k in ("v", "site")})
    except Exception as e:
        check("워커 /health", False, e)

    try:
        st, _, j = http_json(WORKER + "/kis/hkfront?id=HSI")
        sp = j.get("spark") or []
        check("워커 /kis/hkfront?id=HSI — KIS 항셍 선물 가격 22,055 유지 + Yahoo ^HSI 참고 spark 24~32점",
              st == 200 and j.get("ok") is True and j.get("price") == 22055
              and 24 <= len(sp) <= 32 and all(isinstance(v, (int, float)) and v > 0 for v in sp)
              and 21000 < sp[-1] < 23000,
              {"price": j.get("price"), "pct": j.get("changePct"), "n": len(sp), "head": sp[:2], "tail": sp[-2:]})
    except Exception as e:
        check("워커 /kis/hkfront", False, e)


# ══════════════════════════════════════════════════════════════════════
# C) 브라우저 라이브 (390×844 모바일)
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, js, timeout=20000, step=250):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def bust_routes(pg, ver=VER):
    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v={ver}&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))


async def save_dataurl(url, name):
    p = os.path.join(OUT, name)
    with open(p, "wb") as f:
        f.write(base64.b64decode(url.split(",", 1)[1]))
    print(f"   shot -> screenshots/{name}")
    return p


CAP_MARKET_JS = r"""() => {
  window.__cs = [];
  const o = window.capSpark;
  const hs = state.sparks.hsif;
  window.capSpark = function (ctx, vals, cls, T, x, y, w, h, opt) {
    window.__cs.push({ w: Math.round(w), h: Math.round(h), n: vals.length, cls: cls, hsif: vals === hs });
    return o.apply(this, arguments);
  };
  const items = visibleItems().slice(0, 10).map(it => it.id);
  let out = null;
  try { out = capMarketImage(); } finally { window.capSpark = o; }
  if (!out) return null;
  return { url: out.cv.toDataURL('image/png'), sp: window.__cs, items: items,
           hsIdx: items.indexOf('hsif'), hsVals: (state.sparks.hsif || []).length,
           hsPrice: (state.quotes.hsif || {}).p };
}"""

OV_TILES_JS = r"""() => {
  const tiles = [...document.querySelectorAll('#hOvWrap .ov-t')];
  const rows = tiles.slice(0, 12).map(t => {
    const sp = t.querySelector('.ov-sp');
    const svg = sp ? sp.querySelector('svg') : null;
    const paths = svg ? svg.querySelectorAll('path') : [];
    const circ = svg ? svg.querySelector('circle') : null;
    const line = paths[1] || null;
    const rect = t.getBoundingClientRect();
    const sr = sp ? sp.getBoundingClientRect() : null;
    return {
      code: t.dataset.ovopen,
      name: (t.querySelector('.ov-n b') || {}).textContent || '',
      tileH: Math.round(rect.height),
      spH: sr ? Math.round(sr.height) : 0,
      spW: sr ? Math.round(sr.width) : 0,
      svg: !!svg,
      vb: svg ? svg.getAttribute('viewBox') : '',
      paths: paths.length,
      grad: svg ? !!svg.querySelector('linearGradient') : false,
      dotR: circ ? circ.getAttribute('r') : '',
      dotFill: circ ? circ.getAttribute('fill') : '',
      stroke: line ? line.getAttribute('stroke') : '',
      dir: sp ? sp.getAttribute('data-ovdir') : '',
      dLen: line ? (line.getAttribute('d') || '').length : 0,
    };
  });
  const card = document.querySelector('#hOvWrap .ovcard');
  return { n: tiles.length, rows: rows, open: !!card && !card.classList.contains('closed') };
}"""


async def run_mobile(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:240]))
    await bust_routes(pg)
    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(800)

    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version })")
    check(f"[{tag}] 버전 — app v4.9.9h · 위젯 4.9.9h", ver["app"] == "v4.9.9h" and ver["w"] == "4.9.9h", ver)

    # ── 🌙 홈 해외 추정가 카드 — 타일 12종 스파크라인 ──
    await pg.evaluate("() => setNav('home')")
    okov = await wait_until(pg, "() => (OV.items || []).length === 40 && document.querySelectorAll('#hOvWrap .ov-t').length >= 12", 30000)
    oksp = okov and await wait_until(
        pg,
        "() => { const s = [...document.querySelectorAll('#hOvWrap .ov-t .ov-sp')]; return s.length >= 12 && s.filter(x => x.querySelector('svg')).length >= 12; }",
        40000)
    ov = await pg.evaluate(OV_TILES_JS) if oksp else None
    if ov:
        rows = ov["rows"]
        good = [r for r in rows if r["svg"] and r["paths"] == 2 and r["grad"] and r["dotR"] == "2.4"
                and 22 <= r["spH"] <= 28 and r["spW"] >= 60 and r["dLen"] >= 20
                and r["stroke"] == {"up": "var(--up)", "down": "var(--down)", "flat": "var(--flat)"}.get(r["dir"])]
        maxH = max(r["tileH"] for r in rows)
        dirs = sorted(set(r["dir"] for r in rows))
        check(f"[{tag}] 🏠 🌙 해외 추정가 화면 타일 12종 — 전부 미니 스파크라인(높이 24px · 그라데이션 · 끝점 도트 r2.4 · 방향 색)",
              ov["open"] and len(good) == 12 and len(rows) == 12, {"good": len(good), "dirs": dirs, "rows": rows[:3]})
        check(f"[{tag}] 타일 높이 컴팩트 — 최대 {maxH}px (스파크 24px 포함, ≤ 118px) · 스파크 폭 ≥ 60px",
              maxH <= 118 and all(22 <= r["spH"] <= 28 and r["spW"] >= 60 for r in rows),
              {"maxH": maxH, "heights": [r["tileH"] for r in rows]})
    else:
        check(f"[{tag}] 🌙 해외 추정가 화면 타일 12종 스파크라인", False, "OV.items!=40 또는 타일 svg 12개 미달")

    await pg.evaluate("() => { const el = document.querySelector('#hOvWrap'); if (el) el.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(600)
    shot = os.path.join(OUT, f"v499h-{tag}-ov-tiles.png")
    await pg.locator('#hOvWrap').screenshot(path=shot)   # 카드 전체(12종 타일) 한 장
    print("SHOT=" + shot)

    # ── 카테고리 칩(지수) — 선택 카테고리 타일도 스파크 채움 ──
    await pg.evaluate("() => { const c = document.querySelector('#hOvWrap .ov-cat[data-ovcat=\"idx\"]'); if (c) c.click(); }")
    okcat = await wait_until(
        pg,
        "() => { const s = [...document.querySelectorAll('#hOvWrap .ov-t .ov-sp')]; return s.length >= 3 && s.filter(x => x.querySelector('svg')).length === s.length; }",
        35000)
    catn = await pg.evaluate("() => ({ n: document.querySelectorAll('#hOvWrap .ov-t').length, svg: document.querySelectorAll('#hOvWrap .ov-t .ov-sp svg').length, on: (document.querySelector('#hOvWrap .ov-cat.on') || {}).textContent || '' })")
    check(f"[{tag}] 🌙 해외 추정가 카테고리 칩 '지수' — 선택된 카테고리 타일 전부 스파크라인({catn['svg']}/{catn['n']})",
          okcat and catn["n"] >= 3 and catn["svg"] == catn["n"] and "지수" in catn["on"], catn)
    await pg.evaluate("() => { const c = document.querySelector('#hOvWrap .ov-cat[data-ovcat=\"all\"]'); if (c) c.click(); }")
    await pg.wait_for_timeout(400)

    # ── 🏦 주식 > 🇺🇸 미장 탭 카드 — 타일 스파크라인 ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { const t = [...document.querySelectorAll('#tabs .tab')].find(x => x.getAttribute('data-tab') === 'stk'); if (t) t.click(); }")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => { const b = document.querySelector('[data-stkmkt=\"US\"]'); if (b) b.click(); }")
    okus = await wait_until(
        pg,
        "() => { const s = [...document.querySelectorAll('#stkOvWrap .ov-t .ov-sp')]; return s.length >= 12 && s.filter(x => x.querySelector('svg')).length >= 12; }",
        40000)
    usn = await pg.evaluate("() => ({ n: document.querySelectorAll('#stkOvWrap .ov-t').length, svg: document.querySelectorAll('#stkOvWrap .ov-t .ov-sp svg').length, dots: document.querySelectorAll('#stkOvWrap .ov-t .ov-sp circle').length })")
    check(f"[{tag}] 🏦 주식 > 🇺🇸 미장 탭 카드 — 타일 전부 스파크라인({usn['svg']}/{usn['n']}) · 끝점 도트",
          okus and usn["n"] == 12 and usn["svg"] == 12 and usn["dots"] == 12, usn)

    # ── 시장 > 선물 — 항셍 선물(hsif) 스파크라인 ──
    await pg.evaluate("() => { const t = [...document.querySelectorAll('#tabs .tab')].find(x => x.getAttribute('data-tab') === 'fut'); if (t) t.click(); }")
    okh = await wait_until(
        pg,
        "() => { const r = document.querySelector('#list .row[data-id=\"hsif\"]'); return !!(r && r.querySelector('[data-spark] svg')); }",
        25000)
    hs = await pg.evaluate(r"""() => {
      const r = document.querySelector('#list .row[data-id="hsif"]');
      const sp = r ? r.querySelector('[data-spark] svg') : null;
      const q = state.quotes.hsif || {};
      const vals = state.sparks.hsif || [];
      return r ? {
        txt: r.innerText.replace(/\n/g, ' | '),
        svg: !!sp, paths: sp ? sp.querySelectorAll('path').length : 0,
        stroke: sp ? ((sp.querySelectorAll('path')[1] || {}).getAttribute('stroke') || '') : '',
        p: q.p, pc: q.pc, src: q.src, cm: q.cm,
        n: vals.length, head: vals.slice(0, 2), tail: vals.slice(-2),
      } : null;
    }""")
    check(f"[{tag}] 시장>선물 '항셍 선물' 행 — 빈칸 사라지고 스파크라인 · 가격 22,055 유지 · spark 24~32점",
          okh and hs and "항셍 선물" in hs["txt"] and "22,055" in hs["txt"] and hs["svg"] and hs["paths"] >= 2
          and hs["p"] == 22055 and 24 <= hs["n"] <= 32,
          hs)
    await pg.evaluate("() => { const r = document.querySelector('#list .row[data-id=\"hsif\"]'); if (r) r.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(500)
    shot2 = os.path.join(OUT, f"v499h-{tag}-fut-list.png")
    await pg.screenshot(path=shot2)
    print("SHOT=" + shot2)

    # ── 📷 선물 캡처 카드 — 항셍 선물 스파크 포함 ──
    cap = await pg.evaluate(CAP_MARKET_JS)
    if cap:
        await save_dataurl(cap["url"], f"v499h-{tag}-cap-fut.png")
        hs_calls = [s for s in cap["sp"] if s["hsif"]]
        ws = [s["w"] for s in cap["sp"]]
        check(f"[{tag}] 📷 선물 캡처 카드 — 상위 10종 중 8행↑ 스파크 · 항셍 선물 스파크 포함(폭 24px↑ · {cap['hsVals']}점)",
              cap["hsIdx"] >= 0 and len(hs_calls) == 1 and hs_calls[0]["w"] >= 24 and hs_calls[0]["n"] == cap["hsVals"]
              and cap["hsVals"] >= 24 and len(cap["sp"]) >= 8 and min(ws) >= 24,
              {"items": cap["items"], "hsIdx": cap["hsIdx"], "hs": hs_calls, "rows": len(cap["sp"]), "w": ws})
    else:
        check(f"[{tag}] 📷 선물 캡처 카드", False, "capMarketImage() null")

    # ── 반복 렌더(ovPaintAll 30초) 후에도 스파크 유지 — 캐시 즉시 표시 ──
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(900)
    await wait_until(pg, "() => document.querySelectorAll('#hOvWrap .ov-t .ov-sp svg').length >= 12", 40000)
    await pg.evaluate("() => { ovPaintAll(); }")
    await pg.wait_for_timeout(150)
    re = await pg.evaluate("() => document.querySelectorAll('#hOvWrap .ov-t .ov-sp svg').length")
    check(f"[{tag}] ovPaintAll 재렌더 직후에도 12종 스파크라인 즉시 복원(5분 캐시)", re == 12, re)

    # ── 기존 캡처 경로(ovCapture→ovEnsureSparks) 정상 ──
    await pg.evaluate("() => { const b = document.querySelector('#hOvWrap [data-ovcap]'); if (b) b.click(); }")
    okm = await wait_until(pg, "() => { const i = document.querySelector('#capModal #capImg'); const m = document.getElementById('capModal'); return !!(m && !m.hidden && i && i.src && i.src.indexOf('data:image/png') === 0 && i.src.length > 5000); }", 12000)
    check(f"[{tag}] 🌙 해외 추정가 📷 버튼 → 캡처 모달 이미지 열림(캐시 재사용)", okm)
    await pg.evaluate("() => { const b = document.querySelector('#capModal .cap-close, #capModal [data-capclose], #capClose'); if (b) b.click(); }")
    await pg.wait_for_timeout(300)

    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    site_errs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check(f"[{tag}] 사이트 콘솔 오류 0(외부 429·CORS 제외)", len(site_errs) == 0, site_errs[:3])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-worker", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    try:
        if not args.skip_static:
            static_checks()
        if not args.skip_worker:
            worker_checks()
        base = LIVE
        if args.local:
            httpd = serve(args.dir)
            base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader"])
            try:
                await run_mobile(b, base, tag)
            finally:
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.9h", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v499h-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

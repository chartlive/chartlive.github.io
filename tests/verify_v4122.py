#!/usr/bin/env python3
"""v4.12.2 검수 — 미국 지수 선물 4종 차트 = 인베스팅닷컴 CFD 통일 (390×844 모바일)
① 워커 /investing/candles — 인베스팅 CFD 차트 OHLC(pairId 1175151·1175153·1175152·1174944) 200 응답
   · 상단 /investing/futures(인베스팅 실시간 CFD)의 고가·저가·전일종가와 일봉 캔들 h/l/전일종가 일치
② 브라우저: 나스닥100 선물(nqf) 일봉·15분봉 — 차트 출처 '인베스팅 · …' · 위(현재가·고가·저가)와 아래(시가·고가·저가·종가) 같은 숫자
   · 가짜 폭락 장대음봉(단일 봉 -1% 이상) 0 · 현재가 점선·배지 = 차트 마지막 종가 = 상단 현재가
③ S&P500(esf)·다우(ymf)·러셀2000(rtyf)도 동일 검증 + 스크린샷
④ JS 예외 0 · 가로 넘침 0 · 버전 4.12.2 · 워커 v1.9.21

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4122.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4122.py --live
"""
import argparse
import asyncio
import functools
import http.server
import json
import os
import re
import socketserver
import threading
import time
import urllib.request

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8988

PASS, FAIL = [], []
T0 = time.time()
FUTS = [("nqf", "1175151", "나스닥100"), ("esf", "1175153", "S&P500"), ("ymf", "1175152", "다우"), ("rtyf", "1174944", "러셀2000")]


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:2000]) if detail != "" else ""))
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


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    wid = read("v480_widgets.js")
    sw = read("sw.js")
    idx = read("index.html")
    app = read("app.js")
    rep = read("v483_report.js")
    about = read("about.html")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")
    wrk = read("worker/index.js")

    check("버전 4.12.2 — 위젯 VERSION · sw 캐시 ml-v4.12.2 · ?v=4.12.2 · app v4.12.2 · v483_report 4.12.2",
          "const VERSION = '4.12.2';" in wid and "const VERSION = 'ml-v4.12.2';" in sw
          and 'app.js?v=4.12.2' in idx and "?v=4.12.1" not in idx
          and "?v=4.12.2" in about and "?v=4.12.1" not in about
          and "const VERSION = 'v4.12.2';" in app and "var VERSION = '4.12.2';" in rep
          and "?v=4.12.2" in man and "?v=4.12.1" not in man and "?v=4.12.2" in wman and "?v=4.12.1" not in wman,
          {"wid": "const VERSION = '4.12.2';" in wid, "sw": "ml-v4.12.2" in sw, "app": "const VERSION = 'v4.12.2';" in app})
    check("sw.js v4.12.2 주석 · 전 ?v= 쿼리 4.12.2 · 캐시 ml-v4.12.2",
          "* v4.12.2:" in sw and "전 ?v= 쿼리 4.12.2" in sw and "캐시 ml-v4.12.2" in sw)

    m_latest = re.search(r"const NOTICE_LATEST = '([^']+)';", wid)
    check("공지사항 최상단 v4.12.2(2026.12.21) · NOTICE_LATEST 4.12.2 · 4개국어",
          m_latest is not None and m_latest.group(1) == "4.12.2"
          and re.search(r'ver: "v4\.12\.2", date: "2026\.12\.21"', wid) is not None
          and wid.index('ver: "v4.12.2"') < wid.index('ver: "v4.12.1"')
          and "Futures charts now match Investing.com" in wid and "指数期货图表与Investing.com一致" in wid
          and "指数先物チャートをInvesting.comと一致" in wid,
          m_latest.group(0) if m_latest else None)

    # 워커
    check("워커 v1.9.21 — /investing/candles 라우트 · investingCandles() · INV_PAIR 4종 · endpoints.investing.com",
          "v: '1.9.21'" in wrk and "p === '/investing/candles'" in wrk and "async function investingCandles(" in wrk
          and "'1175151'" in wrk and "'1175153'" in wrk and "'1175152'" in wrk and "'1174944'" in wrk
          and "endpoints.investing.com/pd-instruments/v1/instruments/" in wrk
          and "'investing/candles'" in wrk)
    # 앱
    check("app.js invCandles — inv 4종은 인베스팅 차트만(CNBC·Yahoo·선 폴백 금지) · 인베스팅 CFD 상세/15분/일봉 매핑",
          "async function invCandles(it, range, sig)" in app and "it.src === 'inv') {\n    /* v4.12.2" in app
          and "it.src === 'cnbc' || it.src === 'gold' || it.src === 'inv'" not in app
          and "if (!out && it.src !== 'inv') out = await lineFallback(it, range, s);" in app
          and "'15m':'pt15m'" in app and "'D':'p1d'" in app and "src: `인베스팅 · ${tfLabel(range)}`" in app
          and "qsrc: 'inv'" in app)
    check("app.js 가드 — maybeLiveTick: it.src==='inv' && CH.qsrc!=='inv' 이면 봉 패치 금지 · applyChart/quietRefresh 에서 CH.qsrc 반영",
          "if (it.src === 'inv' && CH.qsrc !== 'inv') return;" in app
          and "CH.qsrc = data.qsrc || '';" in app and app.count("CH.qsrc = data.qsrc || '';") >= 2)


# ══════════════════════════ 워커 라이브 데이터 ══════════════════════════
def worker_checks():
    try:
        h = fetch_json(WORKER + "/health")
        check("[worker] /health — v 1.9.21 · feats 에 investing/candles",
              h.get("v") == "1.9.21" and "investing/candles" in (h.get("feats") or []), {"v": h.get("v"), "ok": h.get("ok")})
    except Exception as e:
        check("[worker] /health", False, str(e))
    try:
        f = fetch_json(WORKER + "/investing/futures")
        items = f.get("items") or {}
        check("[worker] /investing/futures — 인베스팅 실시간 CFD 4종(US30·US500·USTECH·US2000) 정상",
              f.get("ok") and all(k in items and items[k].get("last", 0) > 0 for k in ("us30", "us500", "ustech100", "us2000")),
              {k: round(items[k]["last"], 2) for k in items if k in ("us30", "us500", "ustech100", "us2000")})
        inv_key = {"nqf": "ustech100", "esf": "us500", "ymf": "us30", "rtyf": "us2000"}
        for sid, pid, nm in FUTS:
            q = items[inv_key[sid]]
            d = fetch_json(WORKER + f"/investing/candles?id={sid}&tf=p1d&limit=10")
            cs = d.get("candles") or []
            last = cs[-1] if cs else {}
            prevc = cs[-2]["c"] if len(cs) > 1 else None
            dh = abs(last.get("h", 0) - q["high"]); dl = abs(last.get("l", 0) - q["low"])
            tolh = max(0.02, q["high"] * 2e-5)
            gapc = abs(last.get("c", 0) - q["last"]) / q["last"] * 100
            inr = q["low"] - 0.01 <= last.get("o", 0) <= q["high"] + 0.01
            check(f"[worker] {sid} 일봉 캔들 — 고가 {last.get('h')} = 상단 고가 {q['high']} · 저가 {last.get('l')} = 상단 저가 {q['low']} · 시가 {last.get('o')} 가 당일 범위 안 · 종가 {last.get('c')} ≈ 상단 현재가 {q['last']} ({gapc:.3f}%) · (참고: 전일 캔들 종가 {prevc} / 상단 전일 종가 {round(q.get('prev', 0), 2)})",
                  d.get("ok") and d.get("pair") == pid and len(cs) >= 2 and dh <= tolh and dl <= tolh and inr and gapc < 0.15,
                  {"pair": d.get("pair"), "candle": last, "top": {"last": q["last"], "high": q["high"], "low": q["low"], "prev": round(q.get("prev", 0), 2)}, "prevCandle": prevc})
            m = fetch_json(WORKER + f"/investing/candles?id={sid}&tf=pt15m&limit=500")
            mc = m.get("candles") or []
            body_drop = max(((1 - c["c"] / c["o"]) for c in mc if c["o"] > 0), default=0)
            gap = abs(mc[-1]["c"] - q["last"]) / q["last"] * 100 if mc else 999
            check(f"[worker] {sid} 15분봉 500개 — 200 OK · 최대 단일 봉 하락 {body_drop * 100:.2f}% (<1%) · 마지막 종가 {mc[-1]['c'] if mc else None} ≈ 상단 현재가 {q['last']} ({gap:.3f}%)",
                  bool(m.get("ok")) and len(mc) == 500 and body_drop < 0.01 and gap < 0.15, {"n": len(mc), "drop%": round(body_drop * 100, 3), "gap%": round(gap, 3)})
        # 여러 주기 200 확인
        ivs = ["pt1m", "pt3m", "pt5m", "pt15m", "pt30m", "pt1h", "pt2h", "pt4h", "p1d", "p1w", "p1m"]
        bad = []
        for iv in ivs:
            d = fetch_json(WORKER + f"/investing/candles?id=nqf&tf={iv}&limit=50")
            if not (d.get("ok") and len(d.get("candles") or []) > 2):
                bad.append(iv)
        check(f"[worker] nqf 전 주기(1m·3m·5m·15m·30m·60m·120m·240m·일·주·월) — 200 OK · 캔들 2개 이상", not bad, {"bad": bad})
        badd = fetch_json(WORKER + "/investing/candles?id=xxx&tf=pt15m&limit=10")
        check("[worker] 잘못된 id 거부 — ok false", badd.get("ok") is False and badd.get("error") == "bad id", badd)
    except Exception as e:
        check("[worker] 인베스팅 차트 API", False, repr(e))


# ══════════════════════════ 브라우저 런타임 ══════════════════════════
async def new_ctx(b):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True,
                              is_mobile=True, user_agent=UA, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", lambda m: errs.append("console:" + m.text) if (m.type == "error" and not any(
        k in m.text for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR", "ERR_",
                              "THREE.WebGLProgram: Shader Error 0 - VALIDATE_STATUS false"))) else None)
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url) else None)
    return ctx, pg, errs, bad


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
            await pg.wait_for_timeout(450)
    return path


async def dismiss_transient(pg):
    try:
        await pg.evaluate("() => { document.querySelectorAll('.w480-ci-toast').forEach(e => e.remove()); }")
    except Exception:
        pass


STATE_JS = r"""
(id) => {
  const it = CH.item, q = state.quotes[id] || {}, cs = CH.candles || [];
  const last = cs[cs.length - 1] || null;
  const dp = (it && typeof dpOf === 'function') ? dpOf(it, q.p) : 2;
  const fm = (v) => (typeof fmt === 'function' && isNum(v)) ? fmt(v, dp) : '';
  const norm = (el) => el ? el.textContent.replace(/\s+/g, '') : '';
  const legendEl = document.querySelector('#chartLegend'), drEl = document.querySelector('#dRange'),
        dpEl = document.querySelector('#dPrice'), dsEl = document.querySelector('#dStats'), msgEl = document.querySelector('#chartMsg');
  const n = cs.length;
  let crash = 0, worst = 0, worstAt = null, joinGap = 0;
  for (let i = 0; i < n; i++) {
    const c = cs[i];
    if (!(c.o > 0)) continue;
    const drop = 1 - c.c / c.o;
    if (drop > worst) { worst = drop; worstAt = { i, t: c.t, o: c.o, h: c.h, l: c.l, c: c.c }; }
    if (drop > 0.01) crash++;
    if (i > 0 && cs[i - 1].c > 0) { const g = Math.abs(c.c / cs[i - 1].c - 1); if (g > joinGap) joinGap = g; }
  }
  const lt = last || {};
  const lastDrop = (lt.o > 0 && isNum(lt.c)) ? (1 - lt.c / lt.o) : 0;
  const prevC = n > 1 ? cs[n - 2].c : NaN;
  const openGap = (n > 1 && prevC > 0 && lt.o > 0) ? Math.abs(lt.o / prevC - 1) : 0;
  let recentWorst = 0;
  for (let i = Math.max(0, n - 20); i < n; i++) { const c = cs[i]; if (c.o > 0) recentWorst = Math.max(recentWorst, 1 - c.c / c.o); }
  return {
    id: it && it.id, range: CH.range, src: CH.src, qsrc: CH.qsrc, n, busy: !!CH.busy, lineOnly: !!CH.lineOnly,
    last, worst, worstAt, crash, joinGap, lastDrop, openGap, recentWorst, prevC,
    msg: msgEl ? msgEl.textContent.trim() : '', msgHidden: !!(msgEl && msgEl.hidden),
    legend: legendEl ? legendEl.textContent.replace(/\s+/g, ' ') : '',
    legendNorm: norm(legendEl), dRangeNorm: norm(drEl), dPriceNorm: norm(dpEl), dStatsNorm: norm(dsEl),
    chartSrc: norm(document.querySelector('#chartSrc')), chartRange: norm(document.querySelector('#chartRange')),
    q: { p: q.p, high: q.high, low: q.low, prev: q.prev, open: q.open, ts: q.ts, src: q.src, stale: !!q.stale },
    top: { p: fm(q.p), high: fm(q.high), low: fm(q.low) },
    ovf: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}
"""


async def wait_chart(pg, id, range, ms=25000):
    try:
        await pg.wait_for_function(
            """([id, range]) => typeof CH !== 'undefined' && CH.item && CH.item.id === id && CH.range === range
                 && !CH.busy && CH.candles && CH.candles.length > 2 && CH.qsrc === 'inv'""",
            arg=[id, range], timeout=ms)
        # maybeLiveTick 은 다음 시세 틱의 paint 에서 마지막 봉·범례를 상단 현재가로 맞춘다 — 최대 9초 기다려 확인
        try:
            await pg.wait_for_function(
                """(id) => { const q = state.quotes[id], cs = CH.candles || [], l = cs[cs.length - 1];
                     if (!(q && l && Math.abs(l.c - q.p) <= Math.max(0.02, q.p * 2e-5))) return false;
                     const s = fmt(q.p, dpOf(CH.item, q.p));
                     const lg = document.querySelector('#chartLegend'), dp = document.querySelector('#dPrice');
                     return !!(lg && dp && lg.textContent.replace(/\\s+/g, '').includes(s)
                               && dp.textContent.replace(/\\s+/g, '').includes(s)); }""",
                arg=id, timeout=9000)
        except Exception:
            pass
        return True
    except Exception:
        return False


async def runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx, pg, errs, bad = await new_ctx(b)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row') || !!document.querySelector('.home')", timeout=35000)
    await pg.wait_for_function("() => typeof state !== 'undefined' && state.quotes && ['nqf','esf','ymf','rtyf'].every(k => state.quotes[k] && state.quotes[k].p > 0)", timeout=25000)
    await pg.wait_for_timeout(1200)
    await dismiss_transient(pg)
    # 배경 토스트/배너 제거
    await pg.evaluate("() => { document.querySelectorAll('.w480-ci-toast,[id^=\"evb\"],.evb').forEach(e => e.remove()); }")

    for sid, pid, nm in FUTS:
        # ── 일봉 ──
        await pg.evaluate("(id) => openSheet(id)", sid)
        await pg.evaluate("() => setRange('D')")
        ok = await wait_chart(pg, sid, "D")
        s = await pg.evaluate(STATE_JS, sid)
        q, last = s["q"], s["last"] or {}
        tol = 0.03
        check(f"[{tag}] {nm}({sid}) 일봉 — 차트 출처 '{s['src']}' (qsrc={s['qsrc']}) · 캔들 {s['n']}개 · 오류 0",
              ok and s["src"].startswith("인베스팅 · 일봉") and s["qsrc"] == "inv" and s["n"] > 100 and not s["msg"] and s["msgHidden"],
              {"src": s["src"], "n": s["n"], "msg": s["msg"]})
        check(f"[{tag}] {nm} 일봉 위=아래 일치 — 봉 고가 {last.get('h')} = 상단 고가 {q['high']} · 봉 저가 {last.get('l')} = 상단 저가 {q['low']} · 봉 종가 {last.get('c')} = 상단 현재가 {q['p']}",
              abs(last.get("h", 0) - q["high"]) <= tol and abs(last.get("l", 0) - q["low"]) <= tol and abs(last.get("c", 0) - q["p"]) <= tol,
              {"candle": last, "top": q})
        check(f"[{tag}] {nm} 일봉 화면 글자 — 상단 현재가 {s['top']['p']}·고가 {s['top']['high']}·저가 {s['top']['low']} 가 범례·범위바·가격에 모두 표시",
              s["top"]["p"] in s["dPriceNorm"] and s["top"]["high"] in s["dRangeNorm"] and s["top"]["low"] in s["dRangeNorm"]
              and all(x in s["legendNorm"] for x in [s["top"]["p"], s["top"]["high"], s["top"]["low"]]),
              {"top": s["top"], "legend": s["legend"], "dRange": s["dRangeNorm"][:120]})
        check(f"[{tag}] {nm} 일봉 — 가짜 폭락 봉 없음 · 마지막 봉 하락 {s['lastDrop'] * 100:.2f}% (<2%) · 전일(12/18) 종가 {s['prevC']} → 시가 갭 {s['openGap'] * 100:.2f}% (<3%) · 최근 20봉 최대 하락 {s['recentWorst'] * 100:.2f}% (<8%)",
              s["lastDrop"] < 0.02 and s["openGap"] < 0.03 and s["recentWorst"] < 0.08,
              {"lastDrop": round(s["lastDrop"] * 100, 2), "openGap": round(s["openGap"] * 100, 2), "recentWorst": round(s["recentWorst"] * 100, 2), "prevC": s["prevC"], "last": last})
        if sid == "nqf":
            sp = await shot(pg, os.path.join(OUT, f"v4122-{tag}-nqf-day.png"))
            check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp), sp)

        # ── 15분봉 ──
        await pg.evaluate("() => setRange('15m')")
        ok2 = await wait_chart(pg, sid, "15m")
        s2 = await pg.evaluate(STATE_JS, sid)
        q2, last2 = s2["q"], s2["last"] or {}
        check(f"[{tag}] {nm} 15분봉 — 차트 출처 '{s2['src']}' · 캔들 {s2['n']}개 · 오류 0",
              ok2 and s2["src"].startswith("인베스팅 · 15분") and s2["qsrc"] == "inv" and s2["n"] > 100 and not s2["msg"] and s2["msgHidden"],
              {"src": s2["src"], "n": s2["n"], "msg": s2["msg"]})
        check(f"[{tag}] {nm} 15분봉 — 마지막 봉 종가 {last2.get('c')} = 상단 현재가 {q2['p']} · 봉 시가 {last2.get('o')} · 봉 고가 {last2.get('h')} · 봉 저가 {last2.get('l')} (봉 하락 {((1 - (last2.get('c', 0) / last2.get('o', 1))) * 100):.2f}%)",
              abs(last2.get("c", 0) - q2["p"]) <= 0.03
              and last2.get("h", 0) <= q2["high"] + tol and last2.get("l", 0) >= q2["low"] - tol
              and last2.get("c", 0) >= last2.get("o", 0) * 0.99,
              {"candle": last2, "top": q2})
        check(f"[{tag}] {nm} 15분봉 — 가짜 폭락 봉 0 (단일 봉 -1% 이상 {s2['crash']}개 · 최대 하락 {s2['worst'] * 100:.2f}% · 최대 점프 {s2['joinGap'] * 100:.2f}%)",
              s2["crash"] == 0 and s2["worst"] < 0.01 and s2["joinGap"] < 0.05,
              {"worstAt": s2["worstAt"], "joinGap": round(s2["joinGap"], 4)})
        check(f"[{tag}] {nm} 15분봉 — 범례 숫자와 상단 현재가 일치 · 현재가 점선/배지용 상단 가격이 봉 범위 안",
              s2["top"]["p"] in s2["legendNorm"] and q2["low"] <= q2["p"] <= q2["high"],
              {"legend": s2["legend"], "p": q2["p"], "hi": q2["high"], "lo": q2["low"]})
        if sid in ("nqf", "esf", "ymf"):
            sp2 = await shot(pg, os.path.join(OUT, f"v4122-{tag}-{sid}-15m.png"))
            if sid == "nqf":
                check(f"[{tag}] 스크린샷 — {os.path.basename(sp2)}", os.path.exists(sp2), sp2)
        await pg.evaluate("() => { const b = document.querySelector('#sheetClose'); if (b) b.click(); }")
        await pg.wait_for_timeout(500)

    ovf = await pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check(f"[{tag}] JS 예외 0 · 4xx 리소스 0 · 가로 넘침 0 · 마지막 CH.qsrc={await pg.evaluate('() => CH.qsrc')}",
          len(errs) == 0 and len(bad) == 0 and ovf <= 0, {"errs": errs[:4], "bad": bad[:3], "ovf": ovf})
    await ctx.close()
    await b.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    a = ap.parse_args()
    if not a.local and not a.live:
        a.local = True
    tags = []
    if a.local:
        serve(ROOT)
        tags.append(("local", f"http://127.0.0.1:{PORT}/index.html"))
    if a.live:
        tags.append(("live", LIVE))
    if not a.skip_static:
        static_checks()
        worker_checks()
    async with async_playwright() as p:
        for tag, base in tags:
            await runtime(p, base, tag, tag == "live")
    print("\n==== v4.12.2 검수 결과 ====")
    print(f"PASS {len(PASS)} · FAIL {len(FAIL)}")
    for f in FAIL:
        print("  FAIL:", f)
    rep = {"version": "4.12.2", "pass": len(PASS), "fail": len(FAIL), "failed": FAIL, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    for tag, _ in tags:
        with open(os.path.join(OUT, f"v4122-{tag}-report.json"), "w", encoding="utf-8") as fp:
            json.dump(rep, fp, ensure_ascii=False, indent=1)
    raise SystemExit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

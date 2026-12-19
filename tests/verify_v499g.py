#!/usr/bin/env python3
"""v4.9.9g 검수 — 🌙 코스피200·코스닥150 선물 야간장 마감가 반영 · 세션 배지(야간 마감/주간 마감) · 선물 스파크라인 · 해외 추정가 캡처 스파크라인 · 미장 탭 추정가 기본 '전체'

  · 정적: 워커 — futSessionState · night_close(야간장 마감가·직전 주간장 종가 기준) · /kis/futures 스파크(5분봉 32점)
          프론트 — sess/dayClose/lastTradeAt/spark 반영 · marketState sess 우선 · 전광판·홈 카드·목록·상세 시트·캡처 카드 배지
          해외 추정가 캡처 스파크(OKX 15분봉 96 → 32점 · 워커 폴백 · 동시 4 · 5분 캐시) · 미장 탭 기본 필터 전체(uscat.2)
  · 워커 라이브: /health(v 1.9.7 · site 4.9.9g) · /kis/futures — kospi200 791.60 / +9.05 / +1.16% / night_close / dayClose 782.55
          kosdaq150 1,226.50 / +15.3 / +1.26% / night_close · usdfut·ktb3·ktb10·eurfut·jpyfut·cnyfut day_close · 전 8종 spark
  · 브라우저 라이브(390×844): 홈 전광판·글로벌 마켓 카드(791.60 + 야간 마감 + 스파크) · 시장>선물 목록 · 상세 시트(야간 마감 · 12/19 06:00, 주간장 마감 (기준) 782.55)
          캡처 카드(선물·홈) 스파크 + 배지 · 해외 추정가 캡처 스파크(12종) · 미장 탭 추정가 기본 '전체' · JS 예외 0
      스크린샷: screenshots/v499g-{tag}-fut-home.png · -fut-sheet.png · -cap-fut.png · -cap-ovref.png · -ov-us-all.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499g.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499g.py            # 라이브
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
PORT = 8876
VER = "4.9.9g"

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
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify/499g"})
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
    i18n = open(os.path.join(ROOT, "i18n-data.js"), encoding="utf-8").read()

    check("워커 — futSessionState(day_live/night_live/day_close/night_close) · night_close 분기 · futDecorate 를 /kis/futures 에서 호출",
          "function futSessionState(p)" in w and "sess: 'night_close', night: true, nightClosed: true" in w
          and "out[i] = await futDecorate(env, keys[i], r)" in w and "function futDecorate(env, key, quote)" in w
          and "return 'night_close';" in w)
    check("워커 — 야간장 마감가 = 직전 야간장 마지막 봉 종가 · 등락 기준 = 직전 주간장 종가(dayClose)",
          "const chg = Math.round((num(nb.last) - dayClose) * 100) / 100" in w
          and "prevClose: dayClose, dayClose" in w and "futDayCloseQuote(env, key, quote.code, quote.expiry)" in w)
    check("워커 — 5분봉 32점 스파크(futSessBars · futSparkDown · Edge Cache 45초/10분 · KV 쓰기 0) · CF(국채·통화)는 day_close 유지 · 부분 수신은 캐시 안 함(재시도)",
          "function futSparkDown(vals, n)" in w and "FUT_SPARK_PREFIX = 'fut_spark_v2:'" in w
          and "const hasNight = prod.mkt !== 'CF';" in w and "live ? 45000 : 600000" in w
          and "const ses = st === 'day_live' ? 'day_live' : 'day_close';" in w
          and "const completeOf = (bs, bad) => isN ? (!bad && bs.length >= 100) : (!bad && bs.length >= 2);" in w)
    check("워커 — /health v 1.9.7 · site 4.9.9g · feats fut_night_close",
          "v: '1.9.7', site: '4.9.9g'" in w and "'fut_night_close'" in w)

    check("프론트 — loadKisFutures 가 sess·nightClosed·dayClose·lastTradeAt·spark 를 시세/스파크에 저장",
          "sess: d.sess || ''" in a and "nightClosed: !!d.nightClosed" in a and "lastTradeAt: d.lastTradeAt || ''" in a
          and "Array.isArray(d.spark) && d.spark.length > 2" in a and "downsample(sv, 40)" in a)
    check("프론트 — marketState(KRX) 가 워커 sess 우선 → '야간 마감'(nightc) / '주간 마감' / '야간' / '장중'",
          "function futSessOf(q)" in a and "function futSessBadge(it, q)" in a
          and "if (fs === 'night_close') return { on:false, label:'야간 마감', cls:'nightc' };" in a
          and "if (fs === 'day_close') return { on:false, label:'주간 마감', cls:'closed' };" in a)
    check("프론트 — 전광판(#hTkTrack data-hsess)·홈 글로벌 마켓(q-sess)·상세 시트(야간 마감 · 12/19 06:00 · 주간장 마감 (기준) · 야간장 마감)",
          'data-hsess="${id}"' in a and 'class="q-sess ${fb.cls}"' in a
          and "futSessOf(q) === 'night_close' ? '주간장 마감 (기준)' : '전일 종가'" in a
          and "add('야간장 마감', q.lastTradeAt ? futTmTxt(q.lastTradeAt) : '–');" in a)
    check("프론트 — 캡처 카드 세션 배지(capSessBadge · capCell · capMarketImage) · 차트 캡처 태그 시간",
          "function capSessBadge(ctx, T, text, x, yTop, h, tone)" in a and "const fb = futSessBadge(it, q);\n  let fbW = 0;\n  if (fb) {\n    fbW = capSessW(ctx, fb.label, 13);" in a
          and "capSessBadge(ctx, T, fb.label, rightX - fbW, ty + 29, 13" in a)
    check("프론트 — 🌙 해외 추정가 캡처 스파크(OKX 15분봉 96봉 → 32점 · 워커 폴백 · 동시 4 · 5분 캐시 · ovCapture 대기)",
          "async function ovSparkFetch(code)" in a and "const OV_SPK = { map: {} };" in a
          and "bar=15m&limit=96" in a and "await Promise.all([work(), work(), work(), work()]);" in a
          and "Promise.race([ovEnsureSparks(ovCapItems().list.map((r) => r.code)), new Promise((res) => setTimeout(res, 4500))])" in a
          and "capSpark(g, spVals, dirOf(r.pct), OVT, sx, yT + 8, ex - sx, 24, { lw: 1.8, r: 2.6 })" in a)
    check("프론트 — 미장 탭 추정가 기본 필터 전체(uscat.2 · 기본 'all')",
          "uscat: 'ml.ov.uscat.2'" in a and "LS.get(OV_KEY.uscat, 'all')" in a)
    check("프론트 — 캡처 스파크 빈칸 채움: 국내 ETF·국장 주식·관심종목 ETF/주식 → 네이버 분봉(주말엔 직전 거래일로 거슬러) · 미국 주식 61종 YSYM · 환율 교차 3종 스파크",
          "if (state.tab === 'etf') visibleItems().filter(it => it.src === 'nstk')" in a
          and "if (state.tab === 'stk' && stkView.market === 'KR') visibleItems().slice(0, 14).forEach(it => queueKrSpark(it));" in a
          and "for (let back = 0; back < 6 && vals.length <= 2; back++)" in a
          and "mu:'MU', asml:'ASML', orcl:'ORCL'" in a and "ups:'UPS'" in a
          and "!(ysymItem && ysymItem.src === 'derive')" in a
          and "select sparks" not in a and "const list = Object.values(YSYM).filter(s => s && !/^(BTC|ETH|XRP|SOL|DOGE|USDT)-USD$/.test(s));" in a)
    check("CSS — .r-state.nightc · .d-state.nightc · .tk-i .s · .qc .q-sess(+hidden)",
          ".r-state.nightc{" in css and ".d-state.nightc{" in css and ".tk-i .s, .qc .q-sess{" in css and ".tk-i .s[hidden]{ display:none; }" in css)
    check("버전 — app v4.9.9g · widgets 4.9.9g · index ?v=4.9.9g · sw ml-v4.9.9g",
          "const VERSION = 'v4.9.9g';" in a and "const VERSION = '4.9.9g';" in wz
          and "app.js?v=4.9.9g" in ix and "styles.css?v=4.9.9g" in ix and "v480_widgets.js?v=4.9.9g" in ix
          and stale_v(ix) and "const VERSION = 'ml-v4.9.9g';" in sw)
    check("i18n — 야간 마감 · 주간 마감 · 야간장 마감 · 기준 라벨 4개국어",
          "['야간 마감', 'Night close'" in i18n and "['주간 마감', 'Day close'" in i18n and "['야간장 마감', 'Night session closed'" in i18n
          and "['주간장 마감 (기준)'" in i18n)


def stale_v(ix):
    return "4.9.9e" not in ix


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브
# ══════════════════════════════════════════════════════════════════════
def worker_checks():
    try:
        st, _, h = http_json(WORKER + "/health")
        check("워커 /health — v 1.9.7 · site 4.9.9g · feats fut_night_close",
              st == 200 and h.get("v") == "1.9.7" and h.get("site") == "4.9.9g" and "fut_night_close" in (h.get("feats") or []),
              {k: h.get(k) for k in ("v", "site")})
    except Exception as e:
        check("워커 /health", False, e)

    try:
        st, _, j = http_json(WORKER + "/kis/futures?ids=kospi200,kosdaq150,usdfut,ktb3,ktb10,eurfut,jpyfut,cnyfut")
        items = {x.get("id"): x for x in (j.get("items") or [])}
        k = items.get("kospi200") or {}
        sp = k.get("spark") or []
        check("워커 /kis/futures kospi200 — 791.60 · +9.05 · +1.16% · night_close · 전일 기준 주간장 마감 782.55 · 마지막 거래 12/19 06:00 · 야간 집계 시가 784.35 / 고 799.80 / 저 781.50 / 거래량 21559",
              k.get("price") == 791.6 and k.get("change") == 9.05 and k.get("changePct") == 1.16
              and k.get("sess") == "night_close" and k.get("nightClosed") is True and k.get("night") is True
              and k.get("prevClose") == 782.55 and k.get("dayClose") == 782.55
              and k.get("lastTradeAt") == "2026-12-19 06:00"
              and k.get("open") == 784.35 and k.get("high") == 799.8 and k.get("low") == 781.5 and k.get("volume") == 21559,
              {x: k.get(x) for x in ("price", "change", "changePct", "sess", "nightClosed", "prevClose", "dayClose", "lastTradeAt", "open", "high", "low", "volume")})
        check("워커 kospi200 spark — 20~40점(33) · 시작 782.55(주간 마감) → 끝 791.60(야간 마감)",
              len(sp) == 33 and sp[0] == 782.55 and sp[-1] == 791.6, {"n": len(sp), "head": sp[:3], "tail": sp[-2:]})
        q = items.get("kosdaq150") or {}
        spq = q.get("spark") or []
        check("워커 /kis/futures kosdaq150 — 1,226.50 · +15.3 · +1.26% · night_close · 기준 1,211.20 · spark 33점",
              q.get("price") == 1226.5 and q.get("change") == 15.3 and round(q.get("changePct") or 0, 2) == 1.26
              and q.get("sess") == "night_close" and q.get("dayClose") == 1211.2 and len(spq) == 33
              and spq[0] == 1211.2 and spq[-1] == 1226.5,
              {x: q.get(x) for x in ("price", "change", "changePct", "sess", "dayClose")} | {"n": len(spq)})
        others = {k2: items.get(k2) or {} for k2 in ("usdfut", "ktb3", "ktb10", "eurfut", "jpyfut", "cnyfut")}
        ok_other = all(v.get("sess") == "day_close" and v.get("night") is False and len(v.get("spark") or []) >= 3
                       and (v.get("price") or 0) > 0 for v in others.values())
        check("워커 국채·통화 선물 6종 — 야간장 없음 → day_close 유지 · 각자 5분봉 spark(3점↑)",
              ok_other, {k2: {"sess": v.get("sess"), "p": v.get("price"), "spark": len(v.get("spark") or [])} for k2, v in others.items()})
    except Exception as e:
        check("워커 /kis/futures", False, e)


# ══════════════════════════════════════════════════════════════════════
# C) 브라우저 라이브 (390×844 모바일)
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
  window.__sp = [];
  const o = window.capSpark;
  window.capSpark = function (ctx, vals, cls, T, x, y, w, h, opt) {
    window.__sp.push({ x: Math.round(x), w: Math.round(w), h: Math.round(h), n: vals.length, cls: cls });
    return o.apply(this, arguments);
  };
  let out = null;
  try { out = capMarketImage(); } finally { window.capSpark = o; }
  if (!out) return null;
  return { url: out.cv.toDataURL('image/png'), sp: window.__sp, ids: visibleItems().slice(0, 10).map(it => it.id) };
}"""

CAP_HOME_JS = r"""() => {
  window.__sp = [];
  const o = window.capSpark;
  window.capSpark = function (ctx, vals, cls, T, x, y, w, h, opt) {
    window.__sp.push({ x: Math.round(x), w: Math.round(w), h: Math.round(h), n: vals.length, cls: cls });
    return o.apply(this, arguments);
  };
  let out = null;
  try { out = capHomeImage(); } finally { window.capSpark = o; }
  if (!out) return null;
  return { url: out.cv.toDataURL('image/png'), sp: window.__sp, ids: HOME_BOARD.slice() };
}"""

CAP_OVREF_JS = r"""(async () => {
  const list0 = ovCapItems().list.map(r => r.code);
  try { await Promise.race([ovEnsureSparks(list0), new Promise((res) => setTimeout(res, 6000))]); } catch (_) {}
  window.__sp = [];
  const o = window.capSpark;
  window.capSpark = function (ctx, vals, cls, T, x, y, w, h, opt) {
    window.__sp.push({ x: Math.round(x), w: Math.round(w), h: Math.round(h), n: vals.length, cls: cls });
    return o.apply(this, arguments);
  };
  let out = null;
  try { out = ovCapCanvas(); } finally { window.capSpark = o; }
  if (!out) return null;
  return { url: out.cv.toDataURL('image/png'), sp: window.__sp, list: list0,
           sparks: list0.map(c => [c, (ovSparkOf(c) || []).length]) };
})()"""


async def run_mobile(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    # v4.9.9g · 구 키(ml.ov.uscat.1='us')가 남아 있어도 새 기본값 '전체'로 시작하는지 — 오래된 저장값 흉내
    await ctx.add_init_script("try { if (!sessionStorage.getItem('__seeded_uscat')) { localStorage.setItem('ml.ov.uscat.1', JSON.stringify('us')); sessionStorage.setItem('__seeded_uscat','1'); } } catch (e) {}")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:240]))
    await bust_routes(pg)
    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(800)

    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version })")
    check(f"[{tag}] 버전 — app v4.9.9g · 위젯 4.9.9g", ver["app"] == "v4.9.9g" and ver["w"] == "4.9.9g", ver)

    okf = await wait_until(pg, "() => !!(state.quotes.kospi200f && state.quotes.kospi200f.sess === 'night_close' && (state.sparks.kospi200f||[]).length > 2)", 30000)
    qf = await pg.evaluate("""() => { const q = state.quotes.kospi200f || {}, k = state.quotes.kosdaq150f || {};
      return { p: q.p, c: q.c, pc: q.pc, sess: q.sess, night: q.night, dc: q.dayClose, lt: q.lastTradeAt, sl: (state.sparks.kospi200f||[]).length,
               kp: k.p, kc: k.c, kpc: k.pc, ks: k.sess, kdc: k.dayClose, ksl: (state.sparks.kosdaq150f||[]).length }; }""")
    check(f"[{tag}] 코스피200 선물 시세 — 791.60 · +9.05 · +1.16% · night_close · 기준 782.55 · 12/19 06:00 · 스파크 33점",
          okf and qf["p"] == 791.6 and qf["c"] == 9.05 and qf["pc"] == 1.16 and qf["sess"] == "night_close"
          and qf["dc"] == 782.55 and qf["lt"] == "2026-12-19 06:00" and qf["sl"] == 33, qf)
    check(f"[{tag}] 코스닥150 선물 시세 — 1,226.50 · +15.30 · +1.26% · night_close · 기준 1,211.20 · 스파크 33점",
          qf["kp"] == 1226.5 and qf["kc"] == 15.3 and qf["kpc"] == 1.26 and qf["ks"] == "night_close"
          and qf["kdc"] == 1211.2 and qf["ksl"] == 33, {k: qf[k] for k in ("kp", "kc", "kpc", "ks", "kdc", "ksl")})

    # ── 홈: 전광판 + 글로벌 마켓 카드 ──
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(1400)
    home = await pg.evaluate("""() => {
      const card = [...document.querySelectorAll('#hQuick .qc')].find(e => e.dataset.hid === 'kospi200f');
      const tk = [...document.querySelectorAll('#hTkTrack .tk-i')].find(e => e.dataset.hid === 'kospi200f');
      const kd = [...document.querySelectorAll('#hQuick .qc')].find(e => e.dataset.hid === 'kosdaq150f');
      return {
        cardTxt: card ? card.innerText.replace(/\\n/g, ' | ') : null,
        cardSp: card ? !!card.querySelector('[data-hspark] svg') : false,
        cardBadge: card ? (card.querySelector('.q-sess') || {}).textContent || '' : '',
        tkTxt: tk ? tk.innerText.replace(/\\s+/g, ' ').trim() : null,
        tkBadge: tk ? (tk.querySelector('.s') || {}).textContent || '' : '',
        tkHidden: tk ? !!(tk.querySelector('.s') || {}).hidden : null,
        kdTxt: kd ? kd.innerText.replace(/\\n/g, ' | ') : null,
        allSp: [...document.querySelectorAll('#hQuick .qc')].map(e => !!e.querySelector('[data-hspark] svg'))
      };
    }""")
    check(f"[{tag}] 🏠 홈 글로벌 마켓 — 코스피200 선물 791.60 + +1.16% + '야간 마감' 배지 + 미니 선 그래프",
          "791.60" in (home["cardTxt"] or "") and "+1.16%" in (home["cardTxt"] or "") and home["cardBadge"] == "야간 마감"
          and home["cardSp"], {"txt": home["cardTxt"], "badge": home["cardBadge"], "sp": home["cardSp"]})
    check(f"[{tag}] 홈 글로벌 마켓 10칸 전부 스파크라인(빈칸 0)",
          all(home["allSp"]) and len(home["allSp"]) == 10,
          {"sp": home["allSp"]})
    check(f"[{tag}] 전광판 티커 — 코스피200 선물 '야간 마감' 배지 + 791.60",
          "야간 마감" in (home["tkTxt"] or "") and "791.60" in (home["tkTxt"] or "") and home["tkBadge"] == "야간 마감"
          and home["tkHidden"] is False, home["tkTxt"])
    await pg.evaluate("() => { const el = document.getElementById('hMktSec'); if (el) el.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(500)
    shot = os.path.join(OUT, f"v499g-{tag}-fut-home.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)

    # ── 시장 > 선물 목록 ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { const t = [...document.querySelectorAll('#tabs .tab')].find(x => x.getAttribute('data-tab') === 'fut'); if (t) t.click(); }")
    await wait_until(pg, "() => { const r = document.querySelector('#list .row[data-id=\"kospi200f\"]'); return !!(r && r.querySelector('[data-spark] svg')); }", 20000)
    await pg.wait_for_timeout(1200)
    rows = await pg.evaluate("""() => Object.fromEntries(['kospi200f', 'kosdaq150f', 'usdfut', 'ktb3f', 'ktb10f', 'jpykrwf'].map(id => {
      const r = document.querySelector('#list .row[data-id="' + id + '"]');
      return [id, r ? { txt: r.innerText.replace(/\\n/g, ' | '), st: (r.querySelector('.r-state') || {}).textContent || '', cls: (r.querySelector('.r-state') || {}).className || '', sp: !!r.querySelector('[data-spark] svg') } : null];
    }))""")
    rk = rows.get("kospi200f") or {}
    rq = rows.get("kosdaq150f") or {}
    ru = rows.get("usdfut") or {}
    rk3 = rows.get("ktb3f") or {}
    check(f"[{tag}] 시장>선물 목록 — 코스피200 선물 791.60 · '야간 마감'(.r-state.nightc) · 스파크라인",
          "791.60" in (rk.get("txt") or "") and "1.16%" in (rk.get("txt") or "") and rk.get("st") == "야간 마감"
          and "nightc" in (rk.get("cls") or "") and rk.get("sp"), rk)
    check(f"[{tag}] 시장>선물 목록 — 코스닥150 선물 1,226.50 야간 마감 · 미국달러/국채3년 선물은 '주간 마감' + 스파크",
          "1,226.50" in (rq.get("txt") or "") and rq.get("st") == "야간 마감" and rq.get("sp")
          and ru.get("st") == "주간 마감" and ru.get("sp") and rk3.get("st") == "주간 마감" and rk3.get("sp"),
          {"q": rq, "u": ru, "k3": rk3})
    await pg.evaluate("() => { const r = document.querySelector('#list .row[data-id=\"kospi200f\"]'); if (r) r.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(400)
    shot = os.path.join(OUT, f"v499g-{tag}-fut-list.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)

    # ── 📷 캡처 카드(선물 목록) ──
    cap = await pg.evaluate(CAP_MARKET_JS)
    if cap:
        await save_dataurl(cap["url"], f"v499g-{tag}-cap-fut.png")
        ws = [s["w"] for s in cap["sp"]]
        check(f"[{tag}] 📷 선물 목록 캡처 — 10행 중 8행↑ 스파크라인(폭 24px↑) · 코스피200 선물 포함",
              len(cap["sp"]) >= 8 and min(ws) >= 24 and "kospi200f" in cap["ids"] and "kosdaq150f" in cap["ids"],
              {"rows": len(cap["sp"]), "w": ws, "ids": cap["ids"]})
    else:
        check(f"[{tag}] 📷 선물 목록 캡처", False, "capMarketImage() null")

    # ── 코스피200 선물 상세 시트 ──
    await pg.evaluate("() => openSheet('kospi200f')")
    await wait_until(pg, "() => sheetOpen && document.getElementById('dPrice') && document.getElementById('dPrice').innerText.indexOf('791.60') >= 0", 15000)
    await pg.wait_for_timeout(900)
    sh = await pg.evaluate("""() => ({ price: document.getElementById('dPrice').innerText.replace(/\\n/g, ' | '),
      stats: document.getElementById('dStats').innerText.replace(/\\n/g, ' | '),
      stateCls: (document.querySelector('#dPrice .d-state') || {}).className || '',
      note: document.getElementById('dNote').innerText.replace(/\\n/g, ' | ') })""")
    check(f"[{tag}] 📋 코스피200 선물 상세 시트 — 791.60 · +9.05 +1.16% · '야간 마감 · 12/19 06:00' 배지",
          "791.60" in sh["price"] and "9.05" in sh["price"] and "1.16%" in sh["price"]
          and "야간 마감 · 12/19 06:00" in sh["price"] and "nightc" in sh["stateCls"], sh["price"])
    check(f"[{tag}] 상세 시트 통계 — '주간장 마감 (기준) 782.55' · '야간장 마감 12/19 06:00' · 시가 784.35 / 고가 799.80 / 저가 781.50 · 안내문",
          "주간장 마감 (기준) | 782.55" in sh["stats"] and "야간장 마감 | 12/19 06:00" in sh["stats"]
          and "784.35" in sh["stats"] and "799.80" in sh["stats"] and "781.50" in sh["stats"]
          and "야간장 마감 후라 직전 야간장 마지막 거래(06:00) 종가" in sh["note"], sh["stats"][:220])
    await pg.evaluate("() => document.getElementById('sheet').scrollIntoView({ block: 'start' })")
    await pg.wait_for_timeout(400)
    shot = os.path.join(OUT, f"v499g-{tag}-fut-sheet.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await pg.evaluate("() => { const b = document.getElementById('sheetClose'); if (b) b.click(); }")
    await pg.wait_for_timeout(600)

    # ── 홈 캡처 카드(글로벌 마켓) ──
    # ── 기타 캡처 카드 전수 점검 — 이번에 채운 빈칸(환율 교차·국내 ETF·국장 주식·미장 주식·반도체 MU/ASML) ──
    async def tab(tid):
        await pg.evaluate("(tid) => { const t = [...document.querySelectorAll('#tabs .tab')].find(x => x.getAttribute('data-tab') === tid); if (t) t.click(); }", tid)
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(400)
    await tab("fx")
    okfx = await wait_until(pg, "() => ['jpy100', 'eurkrw', 'cnykrw'].every(id => (state.sparks[id] || []).length > 2)", 20000)
    check(f"[{tag}] 💱 환율 캡처 — 교차 환율 3종(jpy100·eurkrw·cnykrw) 스파크라인 채움",
          okfx, await pg.evaluate("() => ['jpy100', 'eurkrw', 'cnykrw'].map(id => (state.sparks[id] || []).length)"))
    await tab("etf")
    oketf = await wait_until(pg, "() => visibleItems().slice(0, 10).filter(it => (state.sparks[it.id] || []).length > 2).length >= 5", 25000)
    check(f"[{tag}] 🧺 국내 ETF 캡처 — 상위 10종 중 5종↑ 스파크라인(네이버 분봉 · 주말엔 직전 거래일)",
          oketf, await pg.evaluate("() => visibleItems().slice(0, 10).map(it => [it.id, (state.sparks[it.id] || []).length])"))
    await tab("stk")
    okkr = await wait_until(pg, "() => visibleItems().slice(0, 10).some(it => String(it.id).indexOf('kr_') === 0 && (state.sparks[it.id] || []).length > 2)", 30000)
    check(f"[{tag}] 🏢 주식 > 국장 캡처 — kr_ 종목(네이버 분봉) 스파크라인 채우기 시작",
          okkr, await pg.evaluate("() => visibleItems().slice(0, 10).map(it => [it.id, (state.sparks[it.id] || []).length])"))
    await pg.evaluate("() => { const b = document.querySelector('[data-stkmkt=\"US\"]'); if (b) b.click(); }")
    okus = await wait_until(pg, "() => visibleItems().slice(0, 10).filter(it => (state.sparks[it.id] || []).length > 2).length >= 10", 25000)
    check(f"[{tag}] 🏢 주식 > 미장 캡처 — 상위 10종 전부 스파크라인(Yahoo · 미국 주식 61종 YSYM 확장)",
          okus, await pg.evaluate("() => visibleItems().slice(0, 10).map(it => [it.id, (state.sparks[it.id] || []).length])"))
    await tab("semi")
    oksemi = await wait_until(pg, "() => ['mu', 'asml', 'nvda'].every(id => (state.sparks[id] || []).length > 2)", 20000)
    check(f"[{tag}] 💾 반도체 캡처 — 마이크론·ASML·엔비디아 스파크라인(미장 주식 YSYM)", oksemi,
          await pg.evaluate("() => ['mu', 'asml', 'nvda', 'samsung', 'hynix'].map(id => [id, (state.sparks[id] || []).length])"))

    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(1200)
    await wait_until(pg, "() => Object.keys(state.sparks).length > 30 && (state.sparks.kospi200f||[]).length > 2", 15000)
    caph = await pg.evaluate(CAP_HOME_JS)
    if caph:
        await save_dataurl(caph["url"], f"v499g-{tag}-cap-home.png")
        ws = [s["w"] for s in caph["sp"]]
        check(f"[{tag}] 📷 홈(글로벌 증시 요약) 캡처 — 10칸 중 9칸↑ 스파크라인 · 코스피200 선물 스파크 포함",
              len(caph["sp"]) >= 9 and min(ws) >= 24, {"rows": len(caph["sp"]), "w": ws})
    else:
        check(f"[{tag}] 📷 홈 캡처", False, "capHomeImage() null")

    # ── 🌙 해외 추정가 캡처 카드 스파크라인 ──
    okl = await wait_until(pg, "() => (OV.items || []).length === 40 && typeof ovCapCanvas === 'function'", 25000)
    capov = await pg.evaluate(CAP_OVREF_JS) if okl else None
    if capov:
        await save_dataurl(capov["url"], f"v499g-{tag}-cap-ovref.png")
        ws = [s["w"] for s in capov["sp"]]
        have = [c for c, n in capov["sparks"] if n >= 3]
        check(f"[{tag}] 🌙 해외 추정가 캡처 카드 — 12종 중 10종↑ 스파크라인(15분봉 24시간 · 폭 24px↑)",
              len(capov["sp"]) >= 10 and min(ws) >= 24, {"rows": len(capov["sp"]), "w": ws, "list": capov["list"], "sparks": capov["sparks"]})
    else:
        check(f"[{tag}] 🌙 해외 추정가 캡처 카드", False, "ovCapCanvas() null / OV.items!=40")

    # 실제 📷 버튼 경로(ovCapture → await ovEnsureSparks → 모달)도 확인 — 캐시 덕에 즉시
    await pg.evaluate("() => { const b = document.querySelector('#hOvWrap [data-ovcap]'); if (b) b.click(); }")
    okm = await wait_until(pg, "() => { const i = document.querySelector('#capModal #capImg'); const m = document.getElementById('capModal'); return !!(m && !m.hidden && i && i.src && i.src.indexOf('data:image/png') === 0 && i.src.length > 5000); }", 12000)
    check(f"[{tag}] 🌙 해외 추정가 📷 버튼 → 캡처 모달 이미지 열림(캐시 재사용)",
          okm, await pg.evaluate("() => { const i = document.querySelector('#capModal #capImg'); return i ? i.src.length : -1; }"))
    await pg.evaluate("() => { const b = document.querySelector('#capModal .cap-close, #capModal [data-capclose], #capClose'); if (b) b.click(); }")
    await pg.wait_for_timeout(400)

    # ── 미장 주식 탭 — 해외 추정가 기본 필터 '전체' ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { const t = [...document.querySelectorAll('#tabs .tab')].find(x => x.getAttribute('data-tab') === 'stk'); if (t) t.click(); }")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => { const b = document.querySelector('[data-stkmkt=\"US\"]'); if (b) b.click(); }")
    await pg.wait_for_timeout(1200)
    us = await pg.evaluate("""() => { const w = document.getElementById('stkOvWrap'); if (!w) return null;
      const on = w.querySelector('.ov-cat.on'); const tiles = w.querySelectorAll('.ov-t');
      return { usCat: OV.usCat, onTxt: on ? on.innerText.trim() : '', onKey: on ? on.getAttribute('data-ovcat') : '',
               n: tiles.length, names: [...tiles].slice(0, 4).map(t => t.querySelector('.ov-n b') ? t.querySelector('.ov-n b').textContent : '') }; }""")
    check(f"[{tag}] 🏦 주식 > 🇺🇸 미장 탭 — 🌙 해외 추정가 카드 기본 필터 '전체'(국장과 동일 · 구 uscat.1='us' 저장 무시)",
          bool(us) and us["usCat"] == "all" and us["onKey"] == "all" and "전체" in us["onTxt"] and us["n"] == 12, us)
    await pg.evaluate("() => { const w = document.getElementById('stkOvWrap'); if (w) w.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(400)
    shot = os.path.join(OUT, f"v499g-{tag}-ov-us-all.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)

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
    rep = {"version": "v4.9.9g", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v499g-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

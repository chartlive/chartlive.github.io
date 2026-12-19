#!/usr/bin/env python3
"""v4.9.9m 검수 — 💥 '거래소 종합 청산맵' (OKX·Gate·Bitget 캔들 거래대금 합산 + 4대 실청산 보정)

  · 정적: 버전(4.9.9m — index ?v · sw ml-v4.9.9m · app.js · v480_widgets.js) · sw 이력
          · 워커 — lhCandlesAll · lhSumVolumes · exchanges · src '종합 (…)'.join('·') · 캐시 v4 · v1.9.10 / 4.9.9m
          · i18n 4개국어 — liqTitle '거래소 종합 청산맵' · liqSub · liqExAll · liqSrcT/Model/Real · liqSrc {m}/{r}
          · 카드 헤더/❓ 보는 법 📊 데이터 출처 블록 · 캡처 캔들 범례 exNameOf ·
            CSS .w480-liq-help-src
  · 워커 API(라이브): /health v1.9.10 site 4.9.9m
          · /crypto/liq-heatmap?sym=BTC&tf=24h — exchanges 배열(2~3곳, 최대 90초 대기) · src == '종합 (' + join('·') + ')'
            · realExchanges == Binance·Bybit·OKX·Bitget · limit 96 bins 160 · matrix 디코드
            · 합산 검증: 응답 캔들 거래대금 v == OKX + Gate 같은 버킷 합(마감 봉 ±2%)
  · 브라우저 라이브 390×844 (ko):
          · 카드 제목 '거래소 종합 청산맵' · 부제 'BTC/USDT · 청산 추정 · 갱신 …' — 잘림 0 · 거래소 이름 없음
          · 히트맵 로드 BTC|24h|종합 (…) · 범례 '캔들 (거래소 종합)'(성공 1곳이면 그 이름)
          · ❓ 보는 법 — ‘📊 데이터 출처’ + '모델 <실제 성공 거래소>' + '실청산 Binance · Bybit · OKX · Bitget (liquidation.lol)'
            줄마다 한 줄 · 넘침 0 · 겹침 0
          · 📷 캡처 카드 — '💥 거래소 종합 청산맵' · '캔들 (거래소 종합)' · 거래소 이름 나열 없음
          · ETH 전환 · JS 예외 0 · 콘솔 오류 0 · 가로 넘침 0
  · 4개국어(en/zh/ja) 제목·부제·데이터 출처 · PC 1440

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499m.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499m.py          # 라이브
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
UA = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8883
VER = "4.9.9m"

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


def http_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"user-agent": UA, "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return json.load(f)


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    a, css, ix, sw, wz, wk = rd("app.js"), rd("v480_widgets.css"), rd("index.html"), rd("sw.js"), rd("v480_widgets.js"), rd("worker/index.js")

    check("버전 — app.js 'v4.9.9m' · v480_widgets.js '4.9.9m' · sw.js 'ml-v4.9.9m'",
          "const VERSION = 'v4.9.9m';" in a and "const VERSION = '4.9.9m';" in wz
          and "const VERSION = 'ml-v4.9.9m';" in sw)
    check("버전 — index.html 전 ?v= 쿼리 4.9.9m (4.9.9k 잔존 0)",
          "?v=4.9.9m" in ix and "?v=4.9.9k" not in ix and ix.count("?v=4.9.9m") >= 15,
          [l.strip() for l in ix.splitlines() if "4.9.9k" in l][:3])
    check("sw.js — 변경 이력에 v4.9.9m", "v4.9.9m:" in sw and "캐시 ml-v4.9.9m" in sw)

    # 워커
    check("워커 — lhCandlesAll · lhSumVolumes · LH_ALL_TIMEOUT 5000 · Promise.allSettled 3곳(OKX·Gate·Bitget)",
          "async function lhCandlesAll(sym, tf)" in wk and "function lhSumVolumes(ref, others, stepMs, now)" in wk
          and "const LH_ALL_TIMEOUT = 5000;" in wk and "lhOkxAny(sym, tf)," in wk and "lhGateAny(sym, tf)" in wk
          and "lhOneEx('bitget', 'lh_cd_bitget', () => lhBitgetCandles(sym, tf))" in wk)
    check("워커 — 응답 exchanges · src = '종합 (' + exchanges.join('·') + ')' · realExchanges · 캐시 v4 · v 4.9.9m",
          "const src = '종합 (' + exchanges.join('·') + ')';" in wk
          and "out.exchanges = got.exchanges;" in wk and "out.realExchanges = realExchanges;" in wk
          and "liq:heatmap:' + sym + ':' + tf + ':v4'" in wk
          and "ok: true, v: '4.9.9m', sym: '', tf, src: src || 'OKX'," in wk)
    check("워커 — 기준 캔들 OKX → Gate → Bitget · 실청산 4대 순서 Binance·Bybit·OKX·Bitget · 버전 1.9.10 / 4.9.9m",
          "const LH_REAL_EX_ORDER = ['Binance', 'Bybit', 'OKX', 'Bitget'];" in wk
          and "const ref = ok[0];" in wk
          and "v: '1.9.10', site: '4.9.9m'" in wk)

    # i18n 4개국어
    keys = ["liqTitle", "liqSub", "liqExAll", "liqSrcT", "liqSrcModel", "liqSrcReal", "liqHelpTitle", "liqMapT"]
    cnt = {k: len(re.findall(r"\b" + k + r":\s*\[", wz)) for k in keys}
    check("i18n 키 8종 — 4개국어(ko/en/zh/ja) 모두 존재", all(v == 1 for v in cnt.values()), cnt)
    check("i18n liqTitle — '거래소 종합 청산맵' 4개국어",
          "liqTitle: ['거래소 종합 청산맵', 'All-exchange liq map', '交易所综合清算图', '取引所総合清算マップ']," in wz)
    check("i18n liqSub·liqExAll — '청산 추정' · '거래소 종합' 4개국어",
          "liqSub: ['청산 추정', 'Liq estimate', '清算估算', '清算推定']," in wz
          and "liqExAll: ['거래소 종합', 'All exchanges', '交易所综合', '取引所総合']," in wz)
    check("i18n 데이터 출처 — liqSrcT/Model/Real 4개국어",
          "liqSrcT: ['데이터 출처', 'Data source', '数据来源', 'データ出典']," in wz
          and "liqSrcModel: ['모델 {ex}', 'Model {ex}', '模型 {ex}', 'モデル {ex}']," in wz
          and "liqSrcReal: ['실청산 {ex}', 'Real liqs {ex}', '实清算 {ex}', '実清算 {ex}']," in wz)
    m = re.search(r"liqSrc: \[(.*?)\],\n", wz, re.S)
    src_line = m.group(1) if m else ""
    check("i18n liqSrc — 4개국어 모두 {m}·{r} 자리표시자 (모델·실청산 거래소 동적)",
          src_line.count("{m}") == 4 and src_line.count("{r}") == 4 and "Coinbase" not in src_line, src_line[:120])

    # HTML/JS 구조
    check("헤더 — liqTitle('거래소 종합 청산맵') + liqSub · 거래소 이름 나열 없음",
          "<b>${esc(T('liqTitle'))}</b>" in wz and "esc(T('liqSub'))" in wz
          and "OKX·Gate·Bitget 종합" not in wz)
    check("❓ 보는 법 — 📊 데이터 출처 블록(liqSrcT + hsrc-m + hsrc-r + liquidation.lol) · 주의문(warn) 앞",
          "w480-liq-help-src" in wz and "esc(T('liqSrcT'))" in wz
          and "w480-liq-hsrc-m" in wz and "w480-liq-hsrc-r" in wz
          and re.search(r'w480-liq-help-src.*?</p>\s*<p class="w480-liq-help-warn">', wz, re.S) is not None)
    check("JS paintSrc — 모델 {ex}=데이터 exchanges · 실청산 {ex}=realExchanges · 없으면 기본 OKX·Gate·Bitget / 4대",
          "function paintSrc()" in wz and "T('liqSrcModel', { ex: m.join(' · ') })" in wz
          and "T('liqSrcReal', { ex: r.join(' · ') })" in wz
          and "const DEF_MODEL_EX = ['OKX', 'Gate', 'Bitget'];" in wz
          and "const DEF_REAL_EX = ['Binance', 'Bybit', 'OKX', 'Bitget'];" in wz
          and "T('liqSrc', { m: m.join('·'), r: r.join('·') })" in wz)
    check("범례·캡처 — exNameOf(거래소 종합 / 성공 1곳이면 그 이름) · 범례 기본 '캔들 (거래소 종합)'",
          "function exNameOf(h)" in wz and "ex.length > 1 ? T('liqExAll') : (ex[0] || T('liqExAll'))" in wz
          and "T('liqLegendCandle', { src: exNameOf(hdat) })" in wz
          and "src: hdat ? exNameOf(hdat) : T('liqExAll')" in wz
          and "T('liqLegendCandle', { src: T('liqExAll') })" in wz)
    check("CSS — .w480-liq-help-src(3줄 블록: b.k · .w480-liq-hsrc · hsrc-w)",
          ".w480-liq-help .w480-liq-help-src{" in css and ".w480-liq-help .w480-liq-help-src b.k{ display:block;" in css
          and ".w480-liq-help .w480-liq-help-src .w480-liq-hsrc{ display:block;" in css
          and ".w480-liq-help .w480-liq-help-src .w480-liq-hsrc-w{" in css)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 API (라이브)
# ══════════════════════════════════════════════════════════════════════
def api_checks():
    h = http_json(WORKER + "/health")
    check("API /health — v 1.9.10 · site 4.9.9m", h.get("v") == "1.9.10" and h.get("site") == "4.9.9m",
          {"v": h.get("v"), "site": h.get("site")})

    j = None
    ex = []
    for i in range(18):   # Gate 429 가 간헐적 — 캐시(30초)가 새로 만들어질 때까지 최대 90초 대기
        j = http_json(WORKER + "/crypto/liq-heatmap?sym=BTC&tf=24h")
        ex = j.get("exchanges") if isinstance(j.get("exchanges"), list) else []
        if j.get("ok") and len(ex) >= 2:
            break
        time.sleep(5)
    src = j.get("src") or ""
    expect_src = "종합 (" + "·".join(ex) + ")"
    check("API BTC 24h — ok · v 4.9.9m · exchanges 배열 2~3곳(최대 90초 대기) · OKX 포함",
          bool(j.get("ok")) and j.get("v") == "4.9.9m" and 2 <= len(ex) <= 3 and "OKX" in ex, ex)
    check("API BTC 24h — src == '종합 (' + exchanges.join('·') + ')' · realExchanges 4대",
          src == expect_src and j.get("realExchanges") == ["Binance", "Bybit", "OKX", "Bitget"],
          {"src": src, "realExchanges": j.get("realExchanges")})
    mat = j.get("matrix") or ""
    try:
        raw = base64.b64decode(mat)
    except Exception:
        raw = b""
    check("API BTC 24h — limit 96 · bins 160 · matrix 디코드 15360바이트 · ref ∈ exchanges",
          j.get("limit") == 96 and j.get("bins") == 160 and len(raw) == 96 * 160 and j.get("ref") in ex,
          {"limit": j.get("limit"), "bins": j.get("bins"), "raw": len(raw), "ref": j.get("ref")})

    # 합산 검증 — 응답 캔들의 거래대금 v == OKX + Gate (같은 버킷)
    if len(ex) >= 2 and j.get("ref") == "OKX" and "Gate" in ex:
        try:
            o = http_json("https://us.okx.com/api/v5/market/candles?instId=BTC-USDT-SWAP&bar=15m&limit=96").get("data") or []
            g = http_json("https://api.gateio.ws/api/v4/futures/usdt/candlesticks?contract=BTC_USDT&interval=15m&limit=96")
            okxv = {int(r[0]): (float(r[7]) if float(r[7]) > 0 else float(r[6]) * float(r[4])) for r in o}
            gav = {int(x["t"]) * 1000: (float(x["sum"]) if float(x["sum"]) > 0 else float(x["v"])) for x in g}
            resp = {int(c[0]): c[5] for c in j.get("candles", [])}
            ts = sorted(resp.keys())
            checked = bad = 0
            for t in ts[:-1]:   # 진행 중인 마지막 봉은 계속 변하므로 제외
                exp = okxv.get(t, 0) + gav.get(t, 0)
                if exp > 0:
                    checked += 1
                    if abs(resp[t] - exp) / exp > 0.02:
                        bad += 1
            tot_resp = sum(resp.values())
            tot_src = sum(okxv.get(t, 0) + gav.get(t, 0) for t in ts)
            check("API 합산 — 마감 봉 거래대금 v == OKX + Gate 같은 버킷 합(±2%) · 전체 합산 > OKX 단독",
                  checked >= 90 and bad == 0 and tot_resp > tot_src * 0.95 and tot_resp > sum(okxv.get(t, 0) for t in ts) * 1.3,
                  {"checked": checked, "bad": bad, "respB": round(tot_resp / 1e9, 2), "srcB": round(tot_src / 1e9, 2)})
        except Exception as e:
            check("API 합산 — OKX + Gate 거래대금 검증", False, str(e))
    else:
        check("API 합산 — OKX + Gate 거래대금 검증", False, {"ex": ex, "ref": j.get("ref")})

    e = http_json(WORKER + "/crypto/liq-heatmap?sym=ETH&tf=24h")
    ex2 = e.get("exchanges") or []
    check("API ETH 24h — ok · exchanges 1~3곳 · src == '종합 (' + join('·') + ')'",
          bool(e.get("ok")) and 1 <= len(ex2) <= 3 and e.get("src") == "종합 (" + "·".join(ex2) + ")",
          {"exchanges": ex2, "src": e.get("src")})
    return j


# ══════════════════════════════════════════════════════════════════════
# C) 브라우저 검사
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


async def bust_routes(pg, ver=VER):
    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v={ver}&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|app)\.(js|css)(\?.*)?$"), bust)


CARD_JS = r"""() => {
  const host = document.getElementById('w480LiqHost');
  if (!host) return null;
  const card = host.querySelector('.w480-liq-card');
  const tb = card.querySelector('.w480-hd-t b'), sm = card.querySelector('.w480-hd-t small');
  const sub = card.querySelector('.w480-liq-sub b'), mapDesc = card.querySelector('.w480-liq-mapdesc');
  const leg = card.querySelector('.w480-liq-candleTxt');
  const root = host.querySelector('.w480-liq'); const cv = card.querySelector('.w480-liq-cv');
  const note = card.querySelector('.w480-liq-src');
  return {
    on: host.classList.contains('on'),
    title: tb ? tb.textContent.trim() : '', titleSW: tb ? tb.scrollWidth : 0, titleCW: tb ? tb.clientWidth : 0,
    sub: sm ? sm.textContent.trim() : '', subSW: sm ? sm.scrollWidth : 0, subCW: sm ? sm.clientWidth : 0,
    mapT: sub ? sub.textContent.trim() : '', mapS: mapDesc ? mapDesc.textContent.trim() : '',
    legend: leg ? leg.textContent.trim() : '', heat: root ? (root.dataset.heat || '') : '',
    yticks: root ? (root.dataset.yticks || '') : '', xticks: root ? (root.dataset.xticks || '') : '',
    cw: cv ? cv.width : 0, ch: cv ? cv.height : 0, note: note ? note.textContent : '',
    docSW: document.documentElement.scrollWidth, docCW: document.documentElement.clientWidth,
  };
}"""

GUIDE_JS = r"""() => {
  const box = document.querySelector('#w480LiqHelp');
  const card = document.querySelector('.w480-liq-card');
  const src = box.querySelector('.w480-liq-help-src');
  const warn = box.querySelector('.w480-liq-help-warn');
  const lines = [...box.querySelectorAll('.w480-liq-help-src .w480-liq-hsrc')].map(e => {
    const r = e.getBoundingClientRect();
    return { txt: e.textContent.replace(/\s+/g, ' ').trim(), h: Math.round(r.height), w: Math.round(r.width), sw: e.scrollWidth, cw: e.clientWidth };
  });
  const lb = box.querySelector('.w480-liq-help-src b.k');
  const lr = lb ? lb.getBoundingClientRect() : null;
  const sr = src ? src.getBoundingClientRect() : null, wr = warn ? warn.getBoundingClientRect() : null;
  const br = box.getBoundingClientRect(), cr = card.getBoundingClientRect();
  return {
    hidden: box.hidden, box: { l: br.left, r: br.right, w: Math.round(br.width), h: Math.round(br.height), sw: box.scrollWidth, cw: box.clientWidth },
    card: { l: cr.left, r: cr.right },
    src: src ? { txt: src.textContent.replace(/\s+/g, ' ').trim(), h: Math.round(sr.height), w: Math.round(sr.width), sw: src.scrollWidth, cw: src.clientWidth,
                 top: sr.top, bottom: sr.bottom } : null,
    warn: warn ? { txt: warn.textContent.trim(), top: wr.top, bottom: wr.bottom } : null,
    label: lb ? { txt: lb.textContent.trim(), h: Math.round(lr.height), disp: getComputedStyle(lb).display, col: getComputedStyle(lb).color } : null,
    lines,
    helpTitle: (box.querySelector('b') || {}).textContent || '',
  };
}"""

CAP_HOOK_JS = r"""() => {
  if (window.__mlftHooked) { window.__mlft = []; return true; }
  window.__mlftHooked = true; window.__mlft = [];
  const of = CanvasRenderingContext2D.prototype.fillText;
  CanvasRenderingContext2D.prototype.fillText = function (t, x, y, m) {
    try { window.__mlft.push({ t: String(t), x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, align: this.textAlign, font: this.font }); } catch (_) {}
    return of.apply(this, arguments);
  };
  return true;
}"""


async def open_coin(pg, base_url, lang="ko"):
    sep = "&" if "?" in base_url else "?"
    await pg.goto(base_url + sep + f"lang={lang}&nav=market&cat=coin&t={int(time.time())}", wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(700)
    ok = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); const p=document.querySelector('.w480-liq-price'); return !!(h && h.classList.contains('on') && p && p.textContent.trim().startsWith('$')); }", 30000)
    if not ok:
        await pg.evaluate("() => setNav('market')")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => { const t=[...document.querySelectorAll('#tabs .tab')].find(x=>x.getAttribute('data-tab')==='coin'); if(t) t.click(); }")
        ok = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); const p=document.querySelector('.w480-liq-price'); return !!(h && h.classList.contains('on') && p && p.textContent.trim().startsWith('$')); }", 30000)
    return ok


async def open_guide(pg):
    await wait_until(pg, "() => { const b=document.querySelector('[data-liq-help]'); return !!(b && b.getAttribute('aria-expanded') === 'false'); }", 8000)
    await pg.locator("[data-liq-help]").click()
    await pg.wait_for_timeout(450)


def ex_from_heat(heat):
    m = re.match(r"^[A-Z]+\|[^|]+\|종합 \((.+)\)$", heat or "")
    return m.group(1).split("·") if m else []


async def mobile_run(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    if tag == "local":
        await bust_routes(pg)

    okl = await open_coin(pg, base_url)
    check(f"[{tag}] 코인 탭 — 청산맵 카드 표시 · 가격 로드", okl)

    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version })")
    check(f"[{tag}] 버전 — app v4.9.9m · ML_V480 4.9.9m", ver["app"] == "v4.9.9m" and ver["w"] == "4.9.9m", ver)
    bad = await pg.evaluate("""() => { const L = window.ML_V480 && window.ML_V480._test && window.ML_V480._test.L; if (!L) return 'noL';
      return Object.keys(L).filter(k => !Array.isArray(L[k]) || L[k].length !== 4 || L[k].some(x => !String(x || '').trim())); }""")
    nk = await pg.evaluate("() => Object.keys(window.ML_V480._test.L).length")
    check(f"[{tag}] i18n 4개국어 무결성 — 전 {nk}키 4언어 완비(빈 항목 0)", bad == [], bad)

    await open_guide(pg)   # 보는 법을 누르면 카드가 펼쳐지며 히트맵이 그려진다
    okh = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return !!(r && r.dataset.heat && r.dataset.yticks); }", 70000)
    c = await pg.evaluate(CARD_JS)
    ex = ex_from_heat(c["heat"]) if c else []
    check(f"[{tag}] 히트맵 — {c['heat'] if c else '-'} · {len(ex)}곳 ({'·'.join(ex)}) · Y축 {c['yticks'] if c else 0} · 캔버스 {c['cw'] if c else 0}×{c['ch'] if c else 0}",
          okh and len(ex) >= 1 and "OKX" in ex and int(c["yticks"] or 0) >= 10 and c["cw"] > 300,
          {"heat": c and c["heat"], "ex": ex})

    check(f"[{tag}] 카드 제목 '거래소 종합 청산맵' · 부제 '{c['sub'][:40]}…' — 잘림 0 · 헤더에 거래소 이름 없음",
          c["title"] == "거래소 종합 청산맵" and re.match(r"^BTC/USDT · 청산 추정 · \d{2}:\d{2}:\d{2}$", c["sub"]) is not None
          and c["subSW"] <= c["subCW"] + 1 and c["titleSW"] <= c["titleCW"] + 1
          and "OKX" not in c["title"] + c["sub"] and "Gate" not in c["title"] + c["sub"] and "Bitget" not in c["title"] + c["sub"],
          {"title": c["title"], "sub": c["sub"], "subSW": c["subSW"], "subCW": c["subCW"]})

    exp_leg = ("캔들 (거래소 종합)" if len(ex) > 1 else f"캔들 ({ex[0]})") if ex else ""
    check(f"[{tag}] 히트맵 소제목 '청산 히트맵' · 범례 '{c['legend']}' (성공 {len(ex)}곳 기준 '{exp_leg}') · 거래소 나열 없음",
          c["mapT"] == "청산 히트맵" and c["legend"] == exp_leg and "OKX·Gate" not in c["legend"],
          {"mapT": c["mapT"], "legend": c["legend"]})
    check(f"[{tag}] 가로 넘침 0 (doc {c['docSW']} ≤ {c['docCW']})", c["docSW"] <= c["docCW"] + 1, {"sw": c["docSW"], "cw": c["docCW"]})

    g = await pg.evaluate(GUIDE_JS)
    model_line = "모델 " + " · ".join(ex)
    real_line = "실청산 Binance · Bybit · OKX · Bitget (liquidation.lol)"
    lines = g["lines"]
    check(f"[{tag}] ❓ 보는 법 — 📊 데이터 출처 블록 · '{g['label']['txt']}' · '{lines[0]['txt'] if lines else ''}' · '{lines[1]['txt'] if lines else ''}'",
          g["hidden"] is False and g["label"] and g["label"]["txt"] == "📊 데이터 출처" and g["label"]["disp"] == "block"
          and len(lines) == 2 and lines[0]["txt"] == model_line and lines[1]["txt"] == real_line,
          {"label": g["label"], "lines": lines, "model_line": model_line})
    check(f"[{tag}] 데이터 출처 줄마다 한 줄 · 박스 가로 넘침 0 · 주의문과 겹침 0 · 카드 안",
          all(l["h"] <= 17 and l["sw"] <= l["cw"] + 1 for l in lines)
          and g["src"]["h"] <= 70 and g["src"]["sw"] <= g["src"]["cw"] + 1
          and g["box"]["sw"] <= g["box"]["cw"] + 1 and g["box"]["r"] <= g["card"]["r"] + 1
          and g["src"]["bottom"] <= g["warn"]["top"] + 1,
          {"lines": lines, "srcH": g["src"]["h"], "boxSW": g["box"]["sw"], "boxCW": g["box"]["cw"],
           "srcB": g["src"]["bottom"], "warnT": g["warn"]["top"]})
    check(f"[{tag}] 주의문 그대로 — '{g['warn']['txt']}'",
          g["warn"]["txt"] == "※ 거래소 종합 추정 모델이라 참고 가격대로 보세요.", g["warn"]["txt"])
    check(f"[{tag}] i18n liqSrc 동적 — 본문에 모델 {'·'.join(ex)} · 실청산 4대 반영",
          ("청산 히트맵은 " + "·".join(ex) + " 무기한 선물 캔들 거래대금") in c["note"]
          and ("Binance·Bybit·OKX·Bitget 실제 강제청산") in c["note"], c["note"][:180])

    await pg.evaluate("() => document.querySelector('#w480LiqHost').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(350)
    shot = os.path.join(OUT, f"v499m-{tag}-liqmap-btc.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await pg.evaluate("() => document.querySelector('#w480LiqHelp').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(300)
    shot_g = os.path.join(OUT, f"v499m-{tag}-liqmap-guide.png")
    await pg.screenshot(path=shot_g)
    print("SHOT=" + shot_g)

    # 📷 캡처 카드
    await pg.evaluate(CAP_HOOK_JS)
    await pg.evaluate("() => document.querySelector('#w480LiqHost').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(250)
    await pg.locator("[data-liq-cap]").click()
    okc = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); return !!(m && !m.hidden && typeof CAP !== 'undefined' && CAP.dataUrl && CAP.dataUrl.length > 1000); }", 15000)
    cap = await pg.evaluate("""() => ({ name: (typeof CAP !== 'undefined' ? CAP.name : ''), text: (typeof CAP !== 'undefined' ? CAP.text : ''),
                                       url: (typeof CAP !== 'undefined' ? CAP.dataUrl : ''), ft: window.__mlft || [] })""") if okc else {}
    if okc:
        p = os.path.join(OUT, f"v499m-{tag}-liqmap-cap.png")
        with open(p, "wb") as f:
            f.write(base64.b64decode(cap["url"].split(",", 1)[1]))
        print("SHOT=" + p)
        texts = [t["t"] for t in cap["ft"]]
        exp_leg_cap = ("캔들 (거래소 종합)" if len(ex) > 1 else (f"캔들 ({ex[0]})" if ex else "캔들 (거래소 종합)"))
        has = lambda s: any(s == t for t in texts)
        joined = " | ".join(texts)
        check(f"[{tag}] 📷 캡처 카드 — '💥 거래소 종합 청산맵' · 부제 'BTC/USDT · 24시간 · 청산 추정' · 지도 제목 'BTC/USDT · 24시간 · 청산 히트맵'",
              has("💥 거래소 종합 청산맵") and has("BTC/USDT · 24시간 · 청산 추정") and has("BTC/USDT · 24시간 · 청산 히트맵"),
              [t for t in texts if "청산" in t][:8])
        check(f"[{tag}] 📷 캡처 범례 '{exp_leg_cap}' · 거래소 이름 나열 없음(OKX·Gate·Bitget 조합 0) · 공유문 '거래소 종합 청산맵'",
              has(exp_leg_cap) and ("거래소 종합 청산맵" in cap["text"]) and ("OKX·Gate" not in joined) and ("OKX · Gate" not in joined),
              {"leg": [t for t in texts if t.startswith("캔들")], "text": cap["text"][:80]})
        await pg.wait_for_timeout(400)
        shot_cap = os.path.join(OUT, f"v499m-{tag}-liqmap-cap-modal.png")
        await pg.screenshot(path=shot_cap)
        print("SHOT=" + shot_cap)
        await pg.evaluate("() => { const c=document.querySelector('#capClose'); if(c) c.click(); }")
        await pg.wait_for_timeout(300)
    else:
        check(f"[{tag}] 📷 캡처 카드", False, "capModal/CAP.dataUrl 없음")

    # ETH 전환
    await pg.locator('.w480-liq-seg [data-sym="ETH"]').click()
    oke = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return !!(r && r.dataset.heat && r.dataset.heat.indexOf('ETH|') === 0); }", 70000)
    h2 = await pg.evaluate("() => document.querySelector('.w480-liq').dataset.heat")
    c2 = await pg.evaluate(CARD_JS)
    ex2 = ex_from_heat(h2)
    g2 = await pg.evaluate(GUIDE_JS)
    check(f"[{tag}] ETH 전환 — {h2} · 제목 '{c2['title']}' 유지 · 데이터 출처 '모델 {' · '.join(ex2)}' 로 갱신",
          oke and c2["title"] == "거래소 종합 청산맵" and g2["lines"] and g2["lines"][0]["txt"] == "모델 " + " · ".join(ex2),
          {"heat": h2, "line0": g2["lines"][0]["txt"] if g2["lines"] else ""})

    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    serrs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check(f"[{tag}] 사이트 콘솔 오류 0(외부 429·CORS 제외)", len(serrs) == 0, serrs[:3])
    await ctx.close()


LANG_EXPECT = {
    "en": {"title": "All-exchange liq map", "sub": "BTC/USDT · Liq estimate · ",
           "model": "Model ", "real": "Real liqs Binance · Bybit · OKX · Bitget (liquidation.lol)",
           "label": "📊 Data source", "help": "How to read the all-exchange map"},
    "zh": {"title": "交易所综合清算图", "sub": "BTC/USDT · 清算估算 · ",
           "model": "模型 ", "real": "实清算 Binance · Bybit · OKX · Bitget (liquidation.lol)",
           "label": "📊 数据来源", "help": "交易所综合清算图怎么看"},
    "ja": {"title": "取引所総合清算マップ", "sub": "BTC/USDT · 清算推定 · ",
           "model": "モデル ", "real": "実清算 Binance · Bybit · OKX · Bitget (liquidation.lol)",
           "label": "📊 データ出典", "help": "取引所総合清算マップの見方"},
}


async def lang_run(browser, base_url, tag, lang):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    okl = await open_coin(pg, base_url, lang)
    await open_guide(pg)
    okh = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return !!(r && r.dataset.heat && r.dataset.yticks); }", 70000)
    c = await pg.evaluate(CARD_JS)
    ex = ex_from_heat(c["heat"]) if c else []
    exp = LANG_EXPECT[lang]
    check(f"[{tag}/{lang}] 제목 '{c['title']}' · 부제 '{c['sub']}' — 잘림 0",
          okl and okh and c["title"] == exp["title"] and c["sub"].startswith(exp["sub"])
          and c["subSW"] <= c["subCW"] + 1 and c["titleSW"] <= c["titleCW"] + 1 and c["docSW"] <= c["docCW"] + 1,
          {"title": c["title"], "sub": c["sub"], "subSW": c["subSW"], "subCW": c["subCW"]})
    g = await pg.evaluate(GUIDE_JS)
    lines = g["lines"]
    check(f"[{tag}/{lang}] 데이터 출처 — '{g['label']['txt'] if g['label'] else ''}' · '{lines[0]['txt'] if lines else ''}' · '{lines[1]['txt'] if lines else ''}'",
          g["label"] and g["label"]["txt"] == exp["label"] and len(lines) == 2
          and lines[0]["txt"] == exp["model"] + " · ".join(ex) and lines[1]["txt"] == exp["real"]
          and all(l["h"] <= 17 and l["sw"] <= l["cw"] + 1 for l in lines)
          and g["box"]["sw"] <= g["box"]["cw"] + 1 and g["box"]["r"] <= g["card"]["r"] + 1,
          {"label": g["label"], "lines": lines})
    check(f"[{tag}/{lang}] 보는 법 제목 '{g['helpTitle']}'", g["helpTitle"] == "❓ " + exp["help"], g["helpTitle"])
    shot = os.path.join(OUT, f"v499m-{tag}-liqmap-guide-{lang}.png")
    await pg.evaluate("() => document.querySelector('#w480LiqHelp').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(250)
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    check(f"[{tag}/{lang}] JS 예외 0", len(perr) == 0, perr[:2])
    await ctx.close()


async def pc_run(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1,
                                    has_touch=False, is_mobile=False, locale="ko-KR", timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    okl = await open_coin(pg, base_url)
    await open_guide(pg)
    okh = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return !!(r && r.dataset.heat && r.dataset.yticks); }", 70000)
    g = await pg.evaluate(GUIDE_JS)
    c = await pg.evaluate(CARD_JS)
    lines = g["lines"]
    check(f"[{tag}] PC 카드 — 제목 '{c['title']}' · 부제 '{c['sub']}' · 가로 넘침 0",
          okl and okh and c["title"] == "거래소 종합 청산맵" and c["docSW"] <= c["docCW"] + 1
          and c["subSW"] <= c["subCW"] + 1, {"sub": c["sub"], "docSW": c["docSW"], "docCW": c["docCW"]})
    check(f"[{tag}] PC 데이터 출처 — '{lines[0]['txt'] if lines else ''}' · '{lines[1]['txt'] if lines else ''}' · 넘침 0",
          len(lines) == 2 and lines[0]["txt"].startswith("모델 ")
          and lines[1]["txt"] == "실청산 Binance · Bybit · OKX · Bitget (liquidation.lol)"
          and all(l["sw"] <= l["cw"] + 1 for l in lines) and g["box"]["sw"] <= g["box"]["cw"] + 1
          and g["src"]["bottom"] <= g["warn"]["top"] + 1, lines)
    shot = os.path.join(OUT, f"v499m-{tag}-pc-liqmap.png")
    await pg.evaluate("() => document.querySelector('#w480LiqHost').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(300)
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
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
            if args.only in ("", "api"):
                api_checks()
        base = LIVE
        if args.local:
            httpd = serve(args.dir)
            base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader"])
            try:
                if args.only in ("", "mobile"):
                    await mobile_run(b, base, tag)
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
    with open(os.path.join(OUT, f"v499m-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.9.9m", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "ts": time.strftime("%Y-%m-%d %H:%M:%S")}, f, ensure_ascii=False, indent=1)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

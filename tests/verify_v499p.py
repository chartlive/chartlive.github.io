#!/usr/bin/env python3
"""v4.9.9p 검수 — 거래소 종합 청산맵 분봉(5m·15m·1h) + 가로 시간축 확대·축소(1×~4×)

  · 정적: 버전(4.9.9p — index ?v · sw ml-v4.9.9p · app.js · v480_widgets.js) · 워커(v1.9.11 · site 4.9.9p · LH_TF 5m/15m/1h)
          · CSS 타임프레임 9칩 가로 스크롤(overflow-x:auto) · 줌 버튼바/배율/힌트 · .w480-liq-cv touch-action:none 유지
          · JS TF_KEYS 9종 · ZMAX=4 · 핀치(startPinch/movePinch) · wheel passive:false · dblclick · panBy/setZoomTo
          · i18n 4개국어 신규 키
  · 브라우저 390×844 has_touch (ko):
          · 기본 선택 24시간 유지 · 칩 9개 라벨/순서 · 칩 줄 가로 스크롤 가능(문서 가로 넘침 0)
          · 5분·15분·1시간 탭 전환 → 워커 응답 tf/stepMs/봉 96개 · 정상 렌더
          · ＋ 2회 → 2.25× · 보이는 봉 감소(96 → 43) · Y축 눈금 유지 · ↺ 리셋 복구
          · ←/→ 버튼 가로 이동 · 핀치 줌·두 손가락 팬 · 확대 상태 한 손가락 가로 드래그 팬
          · 더블탭 1× 리셋 · 1× 십자가 드래그 스크롤 잠금(scrollTop 0px) 회귀 유지
          · 캡처 카드(📷)에 선택 기간(5분)과 배율 반영
          · JS 예외 0 · 콘솔 오류 0(외부 429·CORS 제외) · 가로 넘침 0
  · 브라우저 1440×900 (PC 마우스): 휠 줌 · 더블클릭 1× 리셋 · ＋ 버튼
  · 스크린샷: screenshots/v499p-{tag}-liq-5m.png · v499p-{tag}-liq-zoom.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499p.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499p.py          # 라이브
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

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8905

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


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    a, css, ix, sw, wz, wk = rd("app.js"), rd("v480_widgets.css"), rd("index.html"), rd("sw.js"), rd("v480_widgets.js"), rd("worker/index.js")

    check("버전 — app.js 'v4.9.9p' · v480_widgets.js '4.9.9p' · sw.js 'ml-v4.9.9p'",
          "const VERSION = 'v4.9.9p';" in a and "const VERSION = '4.9.9p';" in wz
          and "const VERSION = 'ml-v4.9.9p';" in sw)
    check("버전 — index.html 전 ?v= 쿼리 4.9.9p (4.9.9o 잔존 0)",
          "?v=4.9.9p" in ix and "?v=4.9.9o" not in ix and ix.count("?v=4.9.9p") >= 15,
          [l.strip() for l in ix.splitlines() if "4.9.9o" in l][:3])
    check("sw.js — 변경 이력에 v4.9.9p · 캐시 ml-v4.9.9p",
          "v4.9.9p:" in sw and "캐시 ml-v4.9.9p" in sw)
    check("워커 — v1.9.11 · site 4.9.9p · lhBuild v 4.9.9p",
          "v: '1.9.11'" in wk and "site: '4.9.9p'" in wk and "ok: true, v: '4.9.9p'" in wk)
    check("워커 LH_TF — 5m(5m×96·ttl 30초) · 15m(15m×96·ttl 30초) · 1h(1H×96·ttl 60초)",
          "'5m':  { bar: '5m',  bg: '5m',  gate: '5m',  cb: 300," in wk
          and "'15m': { bar: '15m', bg: '15m', gate: '15m', cb: 900," in wk
          and "'1h':  { bar: '1H',  bg: '1H',  gate: '1h',  cb: 3600," in wk
          and "ttl: 60000,  keep: 900  }," in wk)

    m = re.search(r"\.w480-liq-cv\{[^}]*\}", css)
    cvr = m.group(0) if m else ""
    check("CSS .w480-liq-cv — touch-action:none 유지(스크롤 잠금 회귀 없음) · user-select:none",
          "touch-action:none" in cvr and "user-select:none" in cvr, cvr)
    check("CSS .w480-liq-tfseg — 가로 스크롤(overflow-x:auto · flex-wrap:nowrap · scrollbar 숨김)",
          "overflow-x:auto" in css and "flex-wrap:nowrap" in css and ".w480-liq-tfseg::-webkit-scrollbar{ display:none; }" in css)
    check("CSS 줌 UI — .w480-liq-zoombar / zbtn / zval / zoomhint / zoomed 정의",
          all(s in css for s in [".w480-liq-zoombar{", ".w480-liq-zbtn{", ".w480-liq-zbtn:disabled{", ".w480-liq-zval{", ".w480-liq-zoomhint{", ".w480-liq.zoomed .w480-liq-mapwrap{"]))

    seg = wz[wz.index("function mountLiqMap("):]
    seg = seg[:seg.index("function bindAlertButton")]
    check("JS TF_KEYS 9종 — 5m·15m·1h·24h·3d·7d·1d·1w·1m · 기본 24h",
          "const TF_KEYS = ['5m', '15m', '1h', '24h', '3d', '7d', '1d', '1w', '1m'];" in seg
          and "TF_KEYS.indexOf(tfSaved) >= 0 ? tfSaved : '24h'" in seg)
    check("JS 타임프레임 칩 9버튼 — data-tf 5m/15m/1h 추가 · 24h class on",
          all(f'data-tf="{t}"' in seg for t in ["5m", "15m", "1h", "24h", "3d", "7d", "1d", "1w", "1m"])
          and 'data-tf="24h" class="on"' in seg)
    check("JS 줌 — ZMAX=4 · setZoomTo·resetZoom·panBy·updateZoomUi · 버튼/휠/더블탭/더블클릭/핀치",
          "const ZMAX = 4;" in seg and "function setZoomTo(nz, anchorX)" in seg and "function panBy(frac)" in seg
          and "function updateZoomUi()" in seg and "function startPinch()" in seg and "function movePinch()" in seg
          and "addEventListener('wheel'" in seg and "{ passive: false });" in seg
          and "addEventListener('dblclick'" in seg and "data-liq-zdir" in seg and "data-liq-zact" in seg)
    check("JS 줌 — 핀치 두 손가락(1×~4× 클램프) · 두 손가락 이동 팬 · 확대 시 한 손가락 가로 팬 · 1× 십자가 유지",
          "Math.max(1, Math.min(ZMAX, pinch.z0 * (dist / pinch.d0)))" in seg
          and "const nl = pinch.idxA - ((mid - G.x0) / colW1);" in seg
          and "panDrag.moved = true" in seg and "panDrag.l0 - dx" in seg
          and "if (zoomZ > 1.0001 && geo && curHeat()) {" in seg)
    check("JS 줌 — 보이는 구간 [f0,f1) · 보이는 봉 고저로 Y축 재스케일 · 히트맵 크롭 drawImage",
          "const f0 = zoomL, f1 = Math.min(NT, f0 + spanIdx);" in seg
          and "pMin = Math.max(hdat.pMin, vLo - padV);" in seg and "pMax = Math.min(hdat.pMax, vHi + padV);" in seg
          and "g.drawImage(hdat._cv, f0, srcY, Math.min(NT - f0, visN), srcH, x0, y0, pw, ph);" in seg)
    check("JS 십자가 툴팁 — 보이는 구간 인덱스·원본 160버킷 환산(bOrig) 정렬",
          "const bOrig = clamp(Math.floor(((hpx - hdat.pMin) / fullSpan) * hdat.bins), 0, hdat.bins - 1);" in seg
          and "const cx = G.x0 + (i - G.f0 + 0.5) * colW;" in seg)
    check("JS 캡처 카드 — 선택 기간 + 배율(tfLabel + zTxt) 반영",
          "const zTxt = zoomZ > 1.0001 ? (' · ' + zoomZ.toFixed(1) + '×') : '';" in seg
          and "tfLabel: tfLabel + zTxt" in seg and "liqShareText(data, sym, tfLabel + zTxt)" in seg)
    check("i18n — liqTf5m/15m/1h · liqZoomIn/Out/Reset/Left/Right/State/Hint (4개국어)",
          all(k in wz for k in ["liqTf5m: ['5분'", "liqTf15m: ['15분'", "liqTf1h: ['1시간'",
                                "liqZoomIn: ['확대'", "liqZoomOut: ['축소'", "liqZoomReset:", "liqZoomLeft:", "liqZoomRight:",
                                "liqZoomState:", "liqZoomHint:"]))
    check("JS 스크롤 잠금 유지 — touchstart/touchmove blockTouch passive:false · preventDefault",
          re.search(r"touchstart',\s*blockTouch,\s*\{\s*passive:\s*false\s*\}", seg) is not None
          and re.search(r"touchmove',\s*blockTouch,\s*\{\s*passive:\s*false\s*\}", seg) is not None)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 응답
# ══════════════════════════════════════════════════════════════════════
def worker_live_checks():
    for tf, step in [("5m", 300000), ("15m", 900000), ("1h", 3600000)]:
        try:
            req = urllib.request.Request(f"{WORKER}/crypto/liq-heatmap?sym=BTC&tf={tf}",
                                         headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/126 Mobile Safari/537.36", "Origin": "https://chartlive.github.io"})
            with urllib.request.urlopen(req, timeout=45) as r:
                j = json.loads(r.read().decode("utf-8", "replace"))
            cs = j.get("candles") or []
            span = (cs[-1][0] - cs[0][0]) if len(cs) >= 2 else 0
            check(f"워커 /crypto/liq-heatmap tf={tf} — ok · limit={j.get('limit')} · stepMs={j.get('stepMs')} · candles={len(cs)} · matrix {len(j.get('matrix',''))}",
                  bool(j.get("ok")) and j.get("tf") == tf and j.get("stepMs") == step and len(cs) == 96
                  and span == 95 * step and j.get("limit") == 96 and j.get("bins") == 160 and len(j.get("matrix", "")) > 8000,
                  {"tf": j.get("tf"), "stepMs": j.get("stepMs"), "n": len(cs), "span": span, "src": j.get("src"), "ex": j.get("exchanges")})
        except Exception as e:
            check(f"워커 /crypto/liq-heatmap tf={tf}", False, repr(e)[:200])


# ══════════════════════════════════════════════════════════════════════
# C) 브라우저 공통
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


async def go(pg, base, query):
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + query + "&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(900)


async def open_liq(pg):
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(300)
    await pg.evaluate("(c) => { const t=[...document.querySelectorAll('#tabs .tab')].find(x=>x.getAttribute('data-tab')===c); if(t) t.click(); }", "coin")
    okc = await wait_until(pg, "() => { const h=document.getElementById('w480LiqHost'); return !!(h && h.classList.contains('on')); }", 20000)
    folded = await pg.evaluate("() => { const r=document.querySelector('.w480-liq'); return !!(r && r.classList.contains('fold')); }")
    if folded:
        await pg.evaluate("() => { const b=document.querySelector('[data-liq-fold]'); if (b) b.click(); }")
        await pg.wait_for_timeout(700)
    okh = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return !!(r && r.dataset.heat); }", 90000)
    await pg.wait_for_timeout(400)
    return okc, okh


STATE_JS = r"""() => {
  const main = document.getElementById('main');
  const cv = document.querySelector('.w480-liq-cv');
  const hov = document.querySelector('.w480-liq-hov');
  const root = document.querySelector('.w480-liq');
  const host = document.getElementById('w480LiqHost');
  const act = document.querySelector('#tabs .tab.on');
  const r = cv ? cv.getBoundingClientRect() : null;
  const hr = hov ? hov.getBoundingClientRect() : null;
  const h = hov && !hov.hidden ? {
    hidden: hov.hidden, time: (hov.querySelector('.h-time') || {}).textContent || '',
    px: (hov.querySelector('.h-px') || {}).textContent || '',
    liq: (hov.querySelector('.h-liq b') || {}).textContent || '',
  } : { hidden: true };
  const zval = document.querySelector('[data-liq-zval]');
  const zhint = document.querySelector('[data-liq-zoomhint]');
  const chips = [...document.querySelectorAll('.w480-liq-tfseg [data-tf]')];
  const tfseg = document.querySelector('.w480-liq-tfseg');
  const zbtns = [...document.querySelectorAll('.w480-liq-zbtn')].map(b => ({
    k: (b.getAttribute('data-liq-zact') || ('dir' + b.getAttribute('data-liq-zdir'))), dis: !!b.disabled,
    w: Math.round(b.getBoundingClientRect().width), h: Math.round(b.getBoundingClientRect().height),
  }));
  return {
    scrollTop: main ? main.scrollTop : null, winY: window.scrollY || 0,
    cv: r ? { l: Math.round(r.left), t: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) } : null,
    ta: cv ? getComputedStyle(cv).touchAction : '',
    hov: h,
    folded: !!(root && root.classList.contains('fold')),
    heat: root ? (root.dataset.heat || '') : '',
    zoom: root ? (root.dataset.zoom || '') : '',
    zooml: root ? (root.dataset.zooml || '') : '',
    zoomvis: root ? (root.dataset.zoomvis || '') : '',
    zoomed: !!(root && root.classList.contains('zoomed')),
    yticks: root ? (root.dataset.yticks || '') : '',
    xticks: root ? (root.dataset.xticks || '') : '',
    zval: zval ? zval.textContent : '',
    zhintHidden: zhint ? !!zhint.hidden : true, zhintText: zhint ? zhint.textContent : '',
    chips: chips.map(b => b.textContent.trim()),
    chipOn: chips.filter(b => b.classList.contains('on')).map(b => b.getAttribute('data-tf')),
    tfseg: tfseg ? { sw: tfseg.scrollWidth, cw: tfseg.clientWidth } : null,
    zbtns: zbtns,
    tab: act ? act.getAttribute('data-tab') : '',
    hostOn: !!(host && host.classList.contains('on')),
    docSW: document.documentElement.scrollWidth, docCW: document.documentElement.clientWidth,
  };
}"""


async def mobile_run(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))

    await go(pg, base, "lang=ko&nav=market")
    okc, okh = await open_liq(pg)
    check(f"[{tag}] 시장>암호화폐 — 청산맵 호스트 on · 히트맵 로드", okc and okh)

    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version })")
    check(f"[{tag}] 버전 — app v4.9.9p · ML_V480 4.9.9p", ver["app"] == "v4.9.9p" and ver["w"] == "4.9.9p", ver)

    st = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 타임프레임 칩 9개 라벨/순서 — 5분·15분·1시간·24시간·3일·1주·일봉·주봉·월봉",
          st["chips"] == ["5분", "15분", "1시간", "24시간", "3일", "1주", "일봉", "주봉", "월봉"], st["chips"])
    check(f"[{tag}] 기본 선택 24시간 유지 (data-tf='24h' on · heat '{st['heat'][:24]}')",
          st["chipOn"] == ["24h"] and st["heat"].startswith("BTC|24h|"), {"on": st["chipOn"], "heat": st["heat"]})
    check(f"[{tag}] 칩 줄 가로 스크롤 가능 (scrollWidth {st['tfseg']['sw']} > clientWidth {st['tfseg']['cw']}) · 문서 가로 넘침 0 ({st['docSW']}≤{st['docCW']})",
          st["tfseg"]["sw"] > st["tfseg"]["cw"] + 4 and st["docSW"] <= st["docCW"] + 1, st["tfseg"])
    check(f"[{tag}] 줌 버튼 5개(← → − ＋ ↺) 보임 — 크기 ≥ 22×22 · 초기 ↺/−/←/→ disabled · 배율 '{st['zval']}'",
          len(st["zbtns"]) == 5 and all(b["w"] >= 22 and b["h"] >= 22 for b in st["zbtns"])
          and st["zval"] == "1.0×" and not st["zoomed"]
          and all(b["dis"] for b in st["zbtns"] if b["k"] in ("out", "reset", "dir-1", "dir1")), st["zbtns"])

    # ── 5분 탭 ─────────────────────────────────────────────
    await pg.evaluate("() => { const b=document.querySelector('.w480-liq-tfseg [data-tf=\"5m\"]'); b.click(); }")
    ok5 = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return !!(r && (r.dataset.heat||'').startsWith('BTC|5m|')); }", 60000)
    await pg.wait_for_timeout(500)
    st5 = await pg.evaluate(STATE_JS)
    info5 = await pg.evaluate("""() => { const L = window.ML_V480.mountLiqMap(); const h = L && L.heat ? L.heat() : null;
      return h ? { tf: h.tf, stepMs: h.stepMs, limit: h.limit, bins: h.bins, n: h.candles.length,
        span: h.candles[h.candles.length-1][0] - h.candles[0][0], tfNow: L.tf() } : null; }""")
    check(f"[{tag}] 5분 탭 전환 — heat '{st5['heat'][:26]}' · stepMs {info5['stepMs'] if info5 else '–'} · 봉 {info5['n'] if info5 else 0} · 8시간 구간",
          ok5 and st5["chipOn"] == ["5m"] and info5 and info5["tf"] == "5m" and info5["stepMs"] == 300000
          and info5["n"] == 96 and info5["span"] == 95 * 300000, info5)
    check(f"[{tag}] 5분 차트 렌더 — X·Y축 눈금 표시 (xticks {st5['xticks']} · yticks {st5['yticks']}) · 배율 '{st5['zval']}' 1× · 힌트 숨김",
          int(st5["xticks"] or 0) >= 2 and int(st5["yticks"] or 0) >= 5 and st5["zoom"] == "1.00" and st5["zhintHidden"], st5["xticks"] + "/" + st5["yticks"])

    # 캔버스 화면 가운데로
    await pg.evaluate("() => { const cv=document.querySelector('.w480-liq-cv'); cv.scrollIntoView({block:'center'}); }")
    await pg.wait_for_timeout(500)
    st0 = await pg.evaluate(STATE_JS)
    cv = st0["cv"]
    check(f"[{tag}] 캔버스 화면 안 배치 — top={cv['t']} · h={cv['h']} · scrollTop0={st0['scrollTop']}",
          cv["t"] >= 40 and cv["t"] + cv["h"] <= 844 - 40 and st0["scrollTop"] > 0, cv)
    shot = os.path.join(OUT, f"v499p-{tag}-liq-5m.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)

    # ── ＋ 2회 → 2.25× ────────────────────────────────────
    await pg.evaluate("() => { document.querySelector('[data-liq-zact=\"in\"]').click(); }")
    await pg.wait_for_timeout(250)
    await pg.evaluate("() => { document.querySelector('[data-liq-zact=\"in\"]').click(); }")
    await pg.wait_for_timeout(350)
    sz1 = await pg.evaluate(STATE_JS)
    z1 = float(sz1["zoom"])
    check(f"[{tag}] ＋ 2회 → 배율 {sz1['zval']} ({z1}×) · 보이는 봉 {sz1['zoomvis']}/96 (1× 96 → 감소) · Y축 눈금 {sz1['yticks']} 유지",
          abs(z1 - 2.25) < 0.02 and sz1["zval"] == "2.3×" and sz1["zoomvis"] == "43"
          and sz1["zoomed"] and int(sz1["yticks"] or 0) >= 5 and int(sz1["xticks"] or 0) >= 2,
          {"zoom": sz1["zoom"], "zval": sz1["zval"], "vis": sz1["zoomvis"], "yticks": sz1["yticks"], "xticks": sz1["xticks"]})
    check(f"[{tag}] 확대 상태 표시 — 힌트 노출 '{sz1['zhintText'][:44]}…' · ↺/− 활성 · ←/→ 상태 반영",
          (not sz1["zhintHidden"]) and "2.3×" in sz1["zhintText"] and "43/96" in sz1["zhintText"]
          and all((not b["dis"]) for b in sz1["zbtns"] if b["k"] in ("out", "reset")))
    shot2 = os.path.join(OUT, f"v499p-{tag}-liq-zoom.png")
    await pg.screenshot(path=shot2)
    print("SHOT=" + shot2)

    # 확대 상태 렌더 변화: 캔버스 픽셀에 캔들 외곽선 색(초록/빨강)이 1×보다 넓은 면적으로 등장하는지 간단 확인
    px = await pg.evaluate(r"""() => {
      const cv = document.querySelector('.w480-liq-cv');
      const g = cv.getContext('2d');
      const d = g.getImageData(0, 0, cv.width, cv.height).data;
      let green = 0, red = 0, heat = 0;
      for (let i = 0; i < d.length; i += 4) {
        const r = d[i], gg = d[i+1], b = d[i+2];
        if (gg > 180 && r < 80 && b < 110) green++;
        if (r > 200 && gg < 110 && b < 100) red++;
        if (gg > 150 && b > 120 && r < 140) heat++;
      }
      return { green, red, heat };
    }""")
    check(f"[{tag}] 확대 캔버스에 캔들·히트맵 렌더됨 (green {px['green']} · red {px['red']} · heat {px['heat']} px)",
          px["green"] > 200 and px["red"] > 200 and px["heat"] > 500, px)

    # ── ←/→ 버튼 가로 이동 ────────────────────────────────
    l_before = float(sz1["zooml"])
    await pg.evaluate("() => { document.querySelector('[data-liq-zdir=\"-1\"]').click(); }")
    await pg.wait_for_timeout(250)
    sa = await pg.evaluate(STATE_JS)
    await pg.evaluate("() => { document.querySelector('[data-liq-zdir=\"1\"]').click(); }")
    await pg.wait_for_timeout(250)
    sb = await pg.evaluate(STATE_JS)
    check(f"[{tag}] ←/→ 버튼 가로 이동 — zoomL {l_before:.1f} → ← {float(sa['zooml']):.1f} → → {float(sb['zooml']):.1f} (배율 {sa['zoom']} 유지)",
          float(sa["zooml"]) < l_before - 3 and float(sb["zooml"]) > float(sa["zooml"]) + 3
          and sa["zoom"] == sz1["zoom"] and sb["zoom"] == sz1["zoom"],
          {"l0": l_before, "left": sa["zooml"], "right": sb["zooml"]})

    # ── ↺ 리셋 복구 ───────────────────────────────────────
    await pg.evaluate("() => { document.querySelector('[data-liq-zact=\"reset\"]').click(); }")
    await pg.wait_for_timeout(300)
    sr = await pg.evaluate(STATE_JS)
    check(f"[{tag}] ↺ 리셋 — 배율 '{sr['zval']}' (1.00×) · 보이는 봉 96 복구 · 힌트 숨김 · zoomed 해제",
          sr["zoom"] == "1.00" and sr["zoomvis"] == "96" and sr["zval"] == "1.0×" and sr["zhintHidden"] and not sr["zoomed"]
          and sr["zooml"] == "0.00", {"zoom": sr["zoom"], "vis": sr["zoomvis"], "zval": sr["zval"]})

    # ── 15분 · 1시간 탭 ───────────────────────────────────
    await pg.evaluate("() => { document.querySelector('.w480-liq-tfseg [data-tf=\"15m\"]').click(); }")
    ok15 = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return !!(r && (r.dataset.heat||'').startsWith('BTC|15m|')); }", 60000)
    info15 = await pg.evaluate("() => { const h = window.ML_V480.mountLiqMap().heat(); return h ? { tf: h.tf, stepMs: h.stepMs, n: h.candles.length } : null; }")
    check(f"[{tag}] 15분 탭 전환 — heat BTC|15m · stepMs {info15['stepMs'] if info15 else '–'} · 봉 {info15['n'] if info15 else 0}",
          ok15 and info15 and info15["tf"] == "15m" and info15["stepMs"] == 900000 and info15["n"] == 96, info15)
    await pg.evaluate("() => { document.querySelector('.w480-liq-tfseg [data-tf=\"1h\"]').click(); }")
    ok1h = await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return !!(r && (r.dataset.heat||'').startsWith('BTC|1h|')); }", 60000)
    info1h = await pg.evaluate("() => { const h = window.ML_V480.mountLiqMap().heat(); return h ? { tf: h.tf, stepMs: h.stepMs, n: h.candles.length } : null; }")
    check(f"[{tag}] 1시간 탭 전환 — heat BTC|1h · stepMs {info1h['stepMs'] if info1h else '–'} · 봉 {info1h['n'] if info1h else 0}",
          ok1h and info1h and info1h["tf"] == "1h" and info1h["stepMs"] == 3600000 and info1h["n"] == 96, info1h)

    # 5분으로 돌아가 제스처 검사
    await pg.evaluate("() => { document.querySelector('.w480-liq-tfseg [data-tf=\"5m\"]').click(); }")
    await wait_until(pg, "() => { const r=document.querySelector('.w480-liq'); return !!(r && (r.dataset.heat||'').startsWith('BTC|5m|')); }", 60000)
    await pg.evaluate("() => { const cv=document.querySelector('.w480-liq-cv'); cv.scrollIntoView({block:'center'}); }")
    await pg.wait_for_timeout(500)
    stg = await pg.evaluate(STATE_JS)
    cv = stg["cv"]
    cx = cv["l"] + cv["w"] * 0.5
    cy = cv["t"] + cv["h"] * 0.5
    cdp = await ctx.new_cdp_session(pg)

    async def touch(kind, pts):
        tp = [{"x": round(x, 1), "y": round(y, 1), "id": i} for (i, x, y) in pts]
        await cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": tp})

    # ── 1) 1× 십자가 드래그 스크롤 잠금 회귀 (99o) ─────────
    y_start = cy - 50
    await touch("touchStart", [(1, cx, y_start)])
    await pg.wait_for_timeout(90)
    h0 = await pg.evaluate(STATE_JS)
    trail = []
    for yy in range(int(y_start) + 12, int(cy + 50), 12):
        await touch("touchMove", [(1, cx, yy)])
        await pg.wait_for_timeout(16)
        s = await pg.evaluate(STATE_JS)
        trail.append({"y": yy, "scrollTop": s["scrollTop"], "px": s["hov"].get("px"), "hidden": s["hov"]["hidden"]})
    await touch("touchEnd", [])
    await pg.wait_for_timeout(200)
    s_end = await pg.evaluate(STATE_JS)
    pxs = [t["px"] for t in trail if not t["hidden"]]
    check(f"[{tag}] 1× 한 손가락 십자가 드래그 — scrollTop 변화 0px ({stg['scrollTop']}→{s_end['scrollTop']}) · 툴팁 가격 추적 '{pxs[0] if pxs else ''}'→'{pxs[-1] if pxs else ''}'",
          h0["hov"]["hidden"] is False and all(t["scrollTop"] == stg["scrollTop"] for t in trail)
          and s_end["scrollTop"] == stg["scrollTop"] and len(pxs) >= 4 and pxs[0] != pxs[-1],
          {"n": len(pxs), "first": pxs[:1], "last": pxs[-1:]})

    # ── 2) 핀치 줌 (두 손가락 벌리기) ─────────────────────
    await touch("touchStart", [(1, cx - 30, cy), (2, cx + 30, cy)])
    await pg.wait_for_timeout(60)
    for d in (44, 60, 78, 96):
        await touch("touchMove", [(1, cx - d, cy), (2, cx + d, cy)])
        await pg.wait_for_timeout(24)
    sp1 = await pg.evaluate(STATE_JS)
    await touch("touchEnd", [])
    await pg.wait_for_timeout(250)
    z_pinch = float(sp1["zoom"])
    check(f"[{tag}] 두 손가락 핀치 벌리기 → 배율 {sp1['zval']} ({z_pinch}× > 1) · scrollTop 고정({sp1['scrollTop']}=={stg['scrollTop']}) · 페이지 스크롤 0",
          z_pinch > 1.5 and sp1["zoomed"] and sp1["scrollTop"] == stg["scrollTop"] and sp1["winY"] == 0,
          {"zoom": sp1["zoom"], "vis": sp1["zoomvis"], "scrollTop": sp1["scrollTop"]})

    # ── 3) 두 손가락 이동 팬 ──────────────────────────────
    l_p0 = float(sp1["zooml"])
    await touch("touchStart", [(1, cx - 50, cy), (2, cx + 10, cy)])
    await pg.wait_for_timeout(60)
    for shift in (14, 30, 46):
        await touch("touchMove", [(1, cx - 50 + shift, cy), (2, cx + 10 + shift, cy)])
        await pg.wait_for_timeout(24)
    sp2 = await pg.evaluate(STATE_JS)
    await touch("touchEnd", [])
    await pg.wait_for_timeout(200)
    check(f"[{tag}] 두 손가락 이동 팬 — zoomL {l_p0:.1f} → {float(sp2['zooml']):.1f} (배율 {sp2['zoom']} 유지) · scrollTop 고정",
          float(sp2["zooml"]) < l_p0 - 1 and sp2["zoom"] == sp1["zoom"] and sp2["scrollTop"] == stg["scrollTop"],
          {"l0": l_p0, "l1": sp2["zooml"], "zoom": sp2["zoom"]})

    # ── 4) 확대 상태 한 손가락 가로 드래그 팬 ─────────────
    stp = await pg.evaluate(STATE_JS)
    l_s0 = float(stp["zooml"])
    await touch("touchStart", [(1, cx, cy)])
    await pg.wait_for_timeout(60)
    for dx in (10, 24, 40, 56, 72):
        await touch("touchMove", [(1, cx + dx, cy)])
        await pg.wait_for_timeout(24)
    sp3 = await pg.evaluate(STATE_JS)
    await touch("touchEnd", [])
    await pg.wait_for_timeout(200)
    check(f"[{tag}] 확대 상태 한 손가락 가로 드래그 = 가로 팬 — zoomL {l_s0:.1f} → {float(sp3['zooml']):.1f} · scrollTop 고정 · 배율 유지",
          float(sp3["zooml"]) < l_s0 - 1 and sp3["zoom"] == stp["zoom"] and sp3["scrollTop"] == stg["scrollTop"],
          {"l0": l_s0, "l1": sp3["zooml"]})

    # ── 5) 더블탭 1× 리셋 ─────────────────────────────────
    await touch("touchStart", [(1, cx, cy)])
    await pg.wait_for_timeout(30)
    await touch("touchEnd", [])
    await pg.wait_for_timeout(70)
    await touch("touchStart", [(1, cx, cy)])
    await pg.wait_for_timeout(30)
    await touch("touchEnd", [])
    await pg.wait_for_timeout(300)
    sd = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 더블탭 → 1× 리셋 복구 — 배율 '{sd['zval']}' (zoom {sd['zoom']}) · 보이는 봉 {sd['zoomvis']} · 힌트 숨김",
          sd["zoom"] == "1.00" and sd["zoomvis"] == "96" and sd["zhintHidden"], {"zoom": sd["zoom"], "zval": sd["zval"]})

    # ── 6) 핀치 오므리기 → 1× 아래로 안 내려감(클램프) ───
    await pg.evaluate("() => { document.querySelector('[data-liq-zact=\"in\"]').click(); document.querySelector('[data-liq-zact=\"in\"]').click(); }")
    await pg.wait_for_timeout(300)
    sz_in = await pg.evaluate(STATE_JS)
    await touch("touchStart", [(1, cx - 90, cy), (2, cx + 90, cy)])
    await pg.wait_for_timeout(60)
    for d in (60, 30, 8):
        await touch("touchMove", [(1, cx - d, cy), (2, cx + d, cy)])
        await pg.wait_for_timeout(24)
    spc = await pg.evaluate(STATE_JS)
    await touch("touchEnd", [])
    await pg.wait_for_timeout(200)
    check(f"[{tag}] 핀치 오므리기 → 1× 클램프 (배율 {sz_in['zoom']}× → {spc['zoom']}×) · 0 아래로 안 내려감 · 보이는 봉 96",
          float(sz_in["zoom"]) > 1.5 and spc["zoom"] == "1.00" and spc["zoomvis"] == "96", {"before": sz_in["zoom"], "after": spc["zoom"]})

    # ── 7) 캡처 카드(📷) — 5분 + 배율 반영 ────────────────
    await pg.evaluate("""() => { window.__capArg = null; window.openCapModal = (blob, name, text, cv) => { window.__capArg = { name, text, w: cv.width, h: cv.height }; }; }""")
    await pg.evaluate("() => { document.querySelector('[data-liq-zact=\"in\"]').click(); }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => { const b=document.querySelector('[data-liq-cap]'); b.click(); }")
    await pg.wait_for_timeout(900)
    cap = await pg.evaluate("() => window.__capArg")
    check(f"[{tag}] 📷 캡처 카드 — 파일명에 5m · 공유문에 '5분' 및 배율 '1.5×' 반영",
          bool(cap) and "-5m-" in cap["name"] and "5분" in cap["text"] and "1.5×" in cap["text"],
          {"name": cap["name"] if cap else None, "text": cap["text"][:80] if cap else None, "size": (cap["w"], cap["h"]) if cap else None})
    await pg.evaluate("() => { document.querySelector('[data-liq-zact=\"reset\"]').click(); }")
    await pg.wait_for_timeout(250)

    # ── 8) 문서 가로 넘침 0 · 예외/콘솔 ───────────────────
    s_fin = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 가로 넘침 0 (docSW {s_fin['docSW']} ≤ docCW {s_fin['docCW']})", s_fin["docSW"] <= s_fin["docCW"] + 1)
    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    serrs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower()
             and "failed to load resource" not in e.lower() and "err_network" not in e.lower()]
    check(f"[{tag}] 사이트 콘솔 오류 0(외부 429·CORS·네트워크 제외)", len(serrs) == 0, serrs[:3])

    await ctx.close()


async def desktop_run(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    await go(pg, base, "lang=ko&nav=market")
    okc, okh = await open_liq(pg)
    check(f"[{tag}] PC 시장>암호화폐 — 청산맵 로드", okc and okh)
    await pg.evaluate("() => { const cv=document.querySelector('.w480-liq-cv'); cv.scrollIntoView({block:'center'}); }")
    await pg.wait_for_timeout(500)
    st = await pg.evaluate(STATE_JS)
    cv = st["cv"]
    check(f"[{tag}] PC 칩 9개 한 줄 표시 · 가로 넘침 0", len(st["chips"]) == 9 and st["docSW"] <= st["docCW"] + 1, st["chips"])
    cx, cy = cv["l"] + cv["w"] * 0.5, cv["t"] + cv["h"] * 0.5
    await pg.mouse.move(cx, cy)
    await pg.mouse.wheel(0, -320)
    await pg.wait_for_timeout(350)
    sw1 = await pg.evaluate(STATE_JS)
    check(f"[{tag}] PC 마우스 휠 줌 — 배율 {sw1['zval']} ({sw1['zoom']}×) > 1 · 보이는 봉 {sw1['zoomvis']}/96 · page scroll 안 튐",
          float(sw1["zoom"]) > 1.2 and float(sw1["zoom"]) <= 4.001 and int(sw1["zoomvis"]) < 96 and sw1["scrollTop"] == st["scrollTop"],
          {"zoom": sw1["zoom"], "vis": sw1["zoomvis"], "scroll": sw1["scrollTop"]})
    await pg.mouse.dblclick(cx, cy)
    await pg.wait_for_timeout(350)
    sw2 = await pg.evaluate(STATE_JS)
    check(f"[{tag}] PC 더블클릭 → 1× 리셋 (zoom '{sw2['zoom']}' · vis {sw2['zoomvis']})",
          sw2["zoom"] == "1.00" and sw2["zoomvis"] == "96", {"zoom": sw2["zoom"]})
    await pg.evaluate("() => { document.querySelector('[data-liq-zact=\"in\"]').click(); }")
    await pg.wait_for_timeout(250)
    sw3 = await pg.evaluate(STATE_JS)
    check(f"[{tag}] PC ＋ 버튼 → 1.5× ({sw3['zval']} · vis {sw3['zoomvis']})", abs(float(sw3["zoom"]) - 1.5) < 0.02 and sw3["zoomvis"] == "64", sw3["zoomvis"])
    await pg.evaluate("() => { document.querySelector('[data-liq-zact=\"reset\"]').click(); }")
    await pg.wait_for_timeout(200)
    dserrs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower()
              and "failed to load resource" not in e.lower() and "err_network" not in e.lower()]
    check(f"[{tag}] PC JS 예외 0 · 콘솔 오류 0(외부 429·CORS·네트워크 제외)", len(perr) == 0 and len(dserrs) == 0, (perr[:2], dserrs[:2]))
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
            worker_live_checks()
        base = LIVE
        if args.local:
            httpd = serve(args.dir)
            base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader"])
            try:
                await mobile_run(b, base, tag)
                await desktop_run(b, base, tag)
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
    with open(os.path.join(OUT, f"v499p-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.9.9p", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

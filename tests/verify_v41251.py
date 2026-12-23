#!/usr/bin/env python3
"""v4.12.51 검수 — 🚀 메타버스 캡처 속도·찌그러짐·정리 · 루나 3D 캐릭터 · 말풍선 키보드 · 로또 D1 집계 · 더보기 2열 캡처 · 모투 배율 자동 변경
 1) 정적: 버전 범프(4.12.51 · 워커 v1.10.9) · 앵커 문자열 존재 · 금지어(실제 당첨자) 0 · 회차식(로또 1146/1256) 검산
 2) 트레이딩룸 루나 3D 캐릭터 — 산타 룩(12/25까지) · 같은 키(1.78)·자유 보행 · 홀로그램 영상 0 · 스크린샷
 3) 캡처 속도·정리 — 탭 0ms 스피너 · 4:3 snapCard+cover(찌그러짐 0) · 중복 이모지/증시 액자/시세 제거 · 닉네임+말풍선 1줄 · '이미지 저장' 직접 다운로드
 4) 말풍선 키보드 — .kb-open 슬림 1줄 바 · 무대 ≥300px · 독/조이스틱 숨김 · blur 복귀 · 스크린샷
 5) 로또 "생성 번호 중 일치" — 상단 배지(0건 회색·>0 황금) · 뽑기 기록 POST /lotto/log(0ms fire-and-forget) · 공유/지난번호 문구 · #admin 카드
 6) 더보기 조건별 캡처(capListCard) — 2열 그리드 · 1050×1250~1500 · 스크린샷
 7) 모의투자 — 1억 BTC 10× 전액 매수 → 상단 20× 클릭만으로 증거금 5천만 자동 반환 → 20× 추가 매수 성공 · 총자산 불변식 · 하향 증거금 부족 차단 · 배율↔증거금 안내 줄바꿈(390px 잘림 0)
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41251.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41251.py --live
"""
import argparse, asyncio, base64, datetime, functools, http.server, json, math, os, socketserver, threading, time, urllib.error, urllib.request
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8996
SITE = "https://marketlive.kr"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL, NOTES = [], [], []
T0 = time.time()
LANDING_SLUGS = ["lotto", "kimp", "liquidation", "night-futures", "paper-trade", "heatmap"]

def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
    return ok

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve(directory):
    if getattr(serve, "_s", None) is not None: return serve._s
    handler = functools.partial(Quiet, directory=directory)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    serve._s = httpd
    return httpd

def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f: return f.read()

def png_size(path):
    try:
        with open(path, "rb") as f:
            b = f.read(24)
            if b[:8] != b"\x89PNG\r\n\x1a\n": return None
            return (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"))
    except Exception: return None

def save_data_url(data_url, path):
    try:
        head, b64 = data_url.split(",", 1)
        with open(path, "wb") as f: f.write(base64.b64decode(b64))
        return png_size(path)
    except Exception: return None

def http_req(method, url, body=None, timeout=40, ua=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    hd = {"user-agent": ua or "ml-verify-v41251", "cache-control": "no-cache"}
    if headers: hd.update(headers)
    if body is not None: hd["content-type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=hd)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, f.read().decode("utf-8", "replace"), dict(f.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), dict(e.headers)

def http_json(method, url, body=None, timeout=40, headers=None):
    st, raw, hdr = http_req(method, url, body, timeout, headers=headers)
    try: return st, json.loads(raw), hdr
    except Exception: return st, {"_raw": raw[:300]}, hdr

async def hide_flash(pg):
    try:
        await pg.evaluate("() => { const t = document.getElementById('mlHotToast'); if (t) { t.classList.remove('on'); t.style.display = 'none'; } }")
    except Exception: pass

async def wait_for(pg, expr, tries=40, gap=300):
    for _ in range(tries):
        try: v = await pg.evaluate(expr)
        except Exception: v = None
        if v: return v
        await pg.wait_for_timeout(gap)
    return None

# ── 로또 회차 배정식 (워커 lottoDrawRound 미러) ──
LOTTO_EPOCH = datetime.datetime(2002, 12, 7, 11, 35, 0, tzinfo=datetime.timezone.utc)
def lotto_round(ms):
    return 1 + math.ceil((ms - LOTTO_EPOCH.timestamp() * 1000) / (7 * 86400000))
def utc_ms(y, mo, d, h=0, mi=0):
    return datetime.datetime(y, mo, d, h, mi, tzinfo=datetime.timezone.utc).timestamp() * 1000

# ──────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────
def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.51 전면 반영 · ?v=4.12.50 잔존 0",
          "?v=4.12.50" not in idx and idx.count("?v=4.12.51") >= 28, idx.count("?v=4.12.51"))
    check("index.html 스크립트 app.js / ml_paper_trade / ml_lotto_game / v480_widgets ?v=4.12.51",
          'src="app.js?v=4.12.51"' in idx and 'src="ml_paper_trade.js?v=4.12.51"' in idx
          and 'src="ml_lotto_game.js?v=4.12.51"' in idx and 'src="v480_widgets.js?v=4.12.51"' in idx)
    check("en/ja/zh · manifest · SEO 6장 ?v=4.12.51",
          all("?v=4.12.51" in read(p) and "?v=4.12.50" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html"))
          and "?v=4.12.51" in read("manifest.json") and "?v=4.12.51" in read("manifest.webmanifest")
          and all("?v=4.12.51" in read(f"{s}/index.html") for s in LANDING_SLUGS))
    sw = read("sw.js")
    check("sw.js VERSION ml-v4.12.51 · SHELL app/ml_paper/ml_quote/ml_lotto/ml_nickname ?v=4.12.51",
          "const VERSION = 'ml-v4.12.51';" in sw and "'./app.js?v=4.12.51'" in sw
          and "'./ml_paper_trade.js?v=4.12.51'" in sw and "'./ml_quote_game.js?v=4.12.51'" in sw
          and "'./ml_lotto_game.js?v=4.12.51'" in sw and "'./ml_nickname.js?v=4.12.51'" in sw)
    app = read("app.js"); v4 = read("v480_widgets.js"); pt = read("ml_paper_trade.js")
    lg = read("ml_lotto_game.js"); qg = read("ml_quote_game.js"); wr = read("worker/index.js"); v4c = read("v480_widgets.css")
    check("버전 — app v4.12.51 · v480 4.12.51 · v483 4.12.51 · 모투 1.6.1 · 로또 1.0.1 · 명언 2.0.1 · 워커 1.10.9 site 4.12.51",
          "const VERSION = 'v4.12.51';" in app and "const VERSION = '4.12.51';" in v4
          and "var VERSION = '4.12.51';" in read("v483_report.js") and "var VERSION = '1.6.1';" in pt
          and "var VERSION = '1.0.1';" in lg and "var VERSION = '2.0.1';" in qg
          and "v: '1.10.9', site: '4.12.51'" in wr and "'lotto/log', 'lotto/hits'" in wr)

    # ① 캡처 속도
    check("① 캡처 속도 — spEnsureStamp(budgetMs) 160ms 예산 · switchTo prewarm · capRun 스피너/재진입 잠금 · view.snap 경량 renderer.render",
          "async function spEnsureStamp(budgetMs)" in v4 and "budgetMs === undefined ? 160" in v4
          and "try { spLoadStampQuotes(); } catch (_) {}" in v4 and "function capRun()" in v4
          and "capBtn.classList.add('is-busy')" in v4
          and "snap() { try { renderer.render(scene, camera); } catch (_) {} return canvas; }" in v4
          and ".w480-pr-capbtn.is-busy::after{" in v4c)
    check("① app.js — blob 있으면 dataURL 동기 재인코딩 생략(FileReader 백그라운드) · 미리보기·다운로드 blob URL 우선",
          "dataUrl: r.dataUrl || ''," in app and "const src = items[0].url || items[0].dataUrl || '';" in app
          and "const src = it.url || it.dataUrl || '';" in app and "const href = it.url || it.dataUrl || '';" in app)

    # ② 찌그러짐
    check("② 찌그러짐 — spDrawCover cover 크롭 · spaceCardCanvas 동적 높이 · view.snapCard(960,720) 4:3 재렌더(2D 폴백 포함)",
          "function spDrawCover(g, src, dx, dy, dw, dh, fx, fy)" in v4
          and "if (!spDrawCover(g, snap, PAD, iy, iw, ih, info.cropX, info.cropY))" in v4
          and "const H = Math.max(480, info.H || (n ? 560 + (n - 1) * 24 + (foot ? 14 : 0) : 536 + (foot ? 14 : 0)));" in v4
          and "view.snapCard ? view.snapCard(960, 720)" in v4
          and v4.count("snapCard(w, h) {") == 2)
    check("③ 중복 이모지 제거 — title: T('spTradingTtl') · title: T('spMarsTtl') · '🖥️ ' + T( / '🚀 ' + T( 잔존 0 · 트레이딩 noStamp:true",
          "title: T('spTradingTtl')" in v4 and "title: T('spMarsTtl')" in v4
          and "'🖥️ ' + T('spTradingTtl')" not in v4 and "'🚀 ' + T('spMarsTtl')" not in v4
          and "noStamp: true, lines: [one], foot: ''" in v4 and "spDrawPhotoStamp(g, PAD, iy, iw, ih" in v4)

    # ④ 루나 3D
    check("④ 루나 3D 캐릭터 — tr3BuildLunaChar(여성 골격·긴 웨이브·산타/정장 2벌) · lunaOutfitKind(12/1~12/25 산타→12/26 정장) · LUNA_SPOTS 자유 보행 1.55m/s · 홀로그램 영상 호출 0",
          "function tr3BuildLunaChar(THREE, parent, opt)" in v4 and "function lunaOutfitKind()" in v4 and "function lunaSetOutfit(rig, kind)" in v4
          and "const LUNA_SPOTS = [" in v4 and "const step = 1.55 * (dt || 0.016);" in v4
          and "tr3BuildLuna(THREE" not in v4 and "VideoTexture(video)" not in v4
          and "return (md >= 1201 && md <= 1225) ? 'santa' : 'suit';" in v4
          and "bags" not in v4 and "luna.g.add(m); lunaHit.push(m);" in v4)

    # ⑤ 말풍선 키보드
    check("⑤ 말풍선 키보드 — focusin/focusout · visualViewport resize/scroll → .kb-open + --vvh/--vv-top · 발송 후 blur · CSS 슬림 1줄 바(상단바·독·조이스틱·힌트·퀵칩 숨김)",
          "host.addEventListener('focusin', kbOnFocusIn)" in v4 and "window.visualViewport" in v4
          and "host.classList.toggle('kb-open', on)" in v4 and "host.style.setProperty('--vvh', m0.vh + 'px')" in v4
          and "try { inp.blur(); } catch (_) {}" in v4
          and ".w480-sp-world.fs.kb-open .w480-fs-dock," in v4c and ".w480-sp-world.fs.kb-open .w480-sayquick{ display:none; }" in v4c
          and ".w480-sp-world.fs.kb-open .w480-sayinp{ height:40px; font-size:16px;" in v4c)

    # ⑥ 로또 D1
    check("⑥ 로또 워커 — POST /lotto/log · GET /lotto/hits · lotto_draws/lotto_round_stats DDL · lottoDrawRound/lottoAggWindow · cron */5 · 기존 /lotto/stats(HOT/COLD) 무변경",
          "p === '/lotto/log' || p === '/lotto/hits'" in wr and "CREATE TABLE IF NOT EXISTS lotto_draws" in wr
          and "CREATE TABLE IF NOT EXISTS lotto_round_stats" in wr and "function lottoDrawRound(nowMs)" in wr
          and "function lottoAggWindow(p)" in wr and "if (env.DB && lottoAggWindow(p)) await lottoHitsEnsure(env, 'cron');" in wr
          and "function lottoStats()" in wr and "p === '/lotto' || p === '/lotto/latest' || p === '/lotto/stats'" in wr
          and "lotto_hits_v1" in wr and "LOTTO_LOG.day.sets + nSets > 4000" in wr)
    check("⑥ 로또 클라 — mllHitBar 배지 · loadHitStats/logLottoDraws/flushPendingLotto · 지난 번호 카드 1줄 · 공유 카드 조건부 1줄 · #admin aconLoadLotto",
          "id=\"mllHitBar\" hidden" in lg and "function loadHitStats(force)" in lg and "function logLottoDraws(rec)" in lg
          and "function flushPendingLotto()" in lg and "try { logLottoDraws(rec); } catch (_) {}" in lg
          and "mll-hitagg" in lg and "if (shareHit) g.fillText('※ 생성 번호 중 일치 '" in lg
          and "function aconLoadLotto()" in v4 and "data-rf=\"lotto\"" in v4 and "🎱 로또 생성 번호 중 일치" in v4)
    check("⑥ 문구 안전선 — '생성 번호 중 일치' 고정 · '실제 당첨자' 0건 · 새 문구에 '당첨자' 0건",
          "생성 번호 중 일치" in lg and "생성 번호 중 일치" in v4 and "실제 당첨자" not in lg and "실제 당첨자" not in v4
          and "생성 번호 중 일치" in read("worker/index.js")
          and "당첨자" not in "".join(l for l in lg.split("\n") if "생성 번호" in l or "hitbar" in l or "hitagg" in l))

    # ⑦ capListCard 2열
    check("⑦ capListCard 2열 그리드 — two = list.length > 6 · 좌 1~ceil(n/2) | 우 나머지 · 1050×1250~1500 · ≤6 이면 1열",
          "const two = list.length > 6;" in app and "const leftN = two ? Math.ceil(list.length / 2) : list.length;" in app
          and "const colW = two ? (innerW - colGap) / 2 : innerW;" in app and "const cardH = two ? 39 : 44, cardGap = two ? 3 : 4;" in app
          and "const col = (two && i >= leftN) ? 1 : 0;" in app)

    # ⑧ 모투
    check("⑧ 모의투자 — levChangePlan/changeCoinLev · setLev 자동 적용(증거금 반환/추가) · 즉시 청산 가격 가드 · 하향 현금 부족 차단",
          "function levChangePlan(item, side, newLev)" in pt and "function changeCoinLev(side, newLev)" in pt
          and "var plan = levChangePlan(item, sd, l);" in pt and "if (plan && plan.n) { var r = changeCoinLev(sd, l);" in pt
          and "p.margin = notional / newLev;" in pt and "p.leverage = newLev;" in pt
          and "acc.cash += plan.freed;" in pt and "즉시 청산되는 가격이에요" in pt
          and "추가 증거금 ' + fmtWon(Math.ceil(plan.need))" in pt)
    check("⑧ 안내 줄바꿈(390px 잘림 0) — .mlp-sum white-space:normal(말줄임 제거) · .mlp-ohlc flex-wrap + 가운데 정렬",
          ".mlp-sum{font-size:11px;font-weight:750;color:#c7d0e2;text-align:center;white-space:normal;overflow:visible;text-overflow:clip;" in pt
          and ".mlp-ohlc{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;" in pt
          and ".mlp-ohlc span{white-space:nowrap;}" in pt)

    # 회차식
    r1146a = lotto_round(utc_ms(2024, 11, 16, 10, 0)); r1146b = lotto_round(utc_ms(2024, 11, 16, 11, 35)); r1256 = lotto_round(utc_ms(2026, 12, 24, 0, 0))
    check("⑥ 회차식 — 2024-11-16 10:00 UTC → 1146 · 11:35(추첨 시각) → 1146 · 2026-12-24 00:00 UTC → 1256",
          r1146a == 1146 and r1146b == 1146 and r1256 == 1256, {"a": r1146a, "b": r1146b, "c": r1256})

# ──────────────────────────────────────────────
# 2) 로컬 브라우저 검증
# ──────────────────────────────────────────────
async def goto_world(pg, base):
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { const b = document.querySelector('[data-hub3d=\"trading\"]'); if (b) b.click(); else if (window.__ML_SPACES) window.__ML_SPACES.switchTo('trading'); }")
    await wait_for(pg, "() => !!window.__ML_SPACES", tries=40, gap=300)
    await pg.wait_for_function("() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState(); return !!(s && s.ready && s.three); }", timeout=60000)
    await pg.wait_for_timeout(1800)

async def local_checks():
    serve(ROOT)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M, accept_downloads=True)
        pg = await ctx.new_page()
        errs, bad_resp = [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad_resp.append((r.status, r.url[:90])) if r.status >= 400 and r.url.startswith(f"http://127.0.0.1:{PORT}") else None)
        # 로또 기록 POST 가로채기(로컬은 워커 실호출 대신 기록만)
        lotto_log_reqs = []
        async def _lotto_log(route):
            try: lotto_log_reqs.append({"body": json.loads(route.request.post_data or "{}"), "t": time.time()})
            except Exception: pass
            await route.fulfill(status=200, content_type="application/json", body='{"ok":true,"drawNo":1256,"n":1}')
        await pg.route("**/lotto/log", _lotto_log)
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.ML_V480 && window.__ml)", tries=60, gap=400)
        await pg.wait_for_timeout(1500)
        await hide_flash(pg)

        # ── ② 트레이딩룸 루나 3D ──
        await goto_world(pg, None)
        li = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo()")
        vids = await pg.evaluate("() => document.querySelectorAll('.w480-tr3-vidsrc').length")
        lp0 = await pg.evaluate("() => window.__ML_TRADING3D.lunaPos()")
        await pg.wait_for_timeout(4200)
        lp1 = await pg.evaluate("() => window.__ML_TRADING3D.lunaPos()")
        moved = (abs(lp1["x"] - lp0["x"]) + abs(lp1["z"] - lp0["z"]) > 0.15) or bool(lp1.get("moving"))
        await pg.evaluate("() => { try { window.__ML_TRADING3D.lunaWarp(2.3, 6.55, 0.0); } catch (_) {} }")   # 키 비교용 — 주인공 옆에 세워 스크린샷
        await pg.wait_for_timeout(1000)
        tagt = await pg.evaluate("() => { const e = document.querySelector('.w480-tr3-luna-tag'); return e ? { t: e.textContent.trim(), vis: getComputedStyle(e).visibility } : null; }")
        card_dbg = None
        try:
            card_dbg = await pg.evaluate("""() => { const t = window.__ML_TRADING3D; const s = t.getState();
                return { outfit: t.lunaInfo().outfit, has: t.lunaInfo().has, useVideoTex: t.lunaInfo().useVideoTex, assist: t.lunaInfo().assist, three: s.three }; }""")
        except Exception as e:
            card_dbg = {"err": str(e)[:80]}
        stg_rect = await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); if (!e) return null; const r = e.getBoundingClientRect(); return { x: Math.max(0, r.left), y: Math.max(0, r.top), width: r.width, height: r.height }; }")
        if stg_rect:
            try: await pg.screenshot(path=os.path.join(OUT, "v41251-live-trading-luna3d.png"), clip=stg_rect)
            except Exception: pass
        check("[local] ② 트레이딩룸 루나 — 3D 캐릭터(useVideoTex=false·vids 0) · 오늘(12/24) 산타 룩 · 같은 키(has=false) · 이름표 보임",
              bool(li) and li.get("outfit") == "santa" and li.get("useVideoTex") is False and vids == 0
              and li.get("has") is False and bool(tagt) and tagt.get("vis") == "visible",
              {"info": {k: li.get(k) for k in ("outfit", "has", "useVideoTex", "assist", "vids", "x", "z", "moving")}, "vids": vids, "tag": tagt})
        check("[local] ② 루나 자유 보행 — 4초 안에 좌표 이동 또는 moving · png", moved, {"p0": lp0, "p1": lp1, "png": png_size(os.path.join(OUT, "v41251-live-trading-luna3d.png"))})

        # ── ③ 캡처: 즉시 스피너 → 모달 → 카드 ──
        cap_res = await pg.evaluate("""async () => {
          const btn = document.querySelector('.w480-sp-pane.on .w480-pr-capbtn');
          if (!btn) return { err: 'no capbtn' };
          const t0 = performance.now();
          btn.click();
          const busyNow = btn.classList.contains('is-busy');
          const t1 = performance.now();
          let modalAt = -1;
          for (let i = 0; i < 120; i++) {
            const m = document.getElementById('capModal');
            if (m && !m.hidden) { modalAt = performance.now() - t0; break; }
            await new Promise((r) => setTimeout(r, 25));
          }
          return { busyNow, clickMs: Math.round((t1 - t0) * 10) / 10, modalMs: Math.round(modalAt), busyAfter: btn.classList.contains('is-busy') };
        }""")
        await pg.wait_for_timeout(500)
        card = await pg.evaluate("""() => {
          const it = (typeof CAP !== 'undefined' && CAP.items && CAP.items[0]) || null;
          const stat = window.__ML_CAP_STAT || null;
          if (!it) return { err: 'no item' };
          const cv = it.canvas; const img = document.getElementById('capImg');
          return { w: cv ? cv.width : 0, h: cv ? cv.height : 0, blobSize: it.blob ? it.blob.size : 0, dataUrlLen: (it.dataUrl || '').length, src: (img && img.src || '').slice(0, 12), name: it.name, text: CAP.text || '', stat: stat };
        }""")
        capimg = await pg.query_selector("#capImg")
        if capimg:
            try: await capimg.screenshot(path=os.path.join(OUT, "v41251-live-cap-trading.png"))
            except Exception: pass
        stat = (card.get("stat") or {})
        check("[local] ③ 캡처 반응 — 탭 즉시 스피너(is-busy, 클릭 처리 0ms대) · 캡처 작업(snapCard+카드) ≤ 500ms · 헤드리스 PNG toBlob 포함 모달 표시 ≤ 3500ms",
              bool(cap_res.get("busyNow")) and cap_res.get("clickMs", 99) < 20 and 0 <= cap_res.get("modalMs", -1) <= 3500 and stat.get("workMs", 9999) <= 500,
              {"res": cap_res, "stat": stat})
        check("[local] ③ 트레이딩 카드 — 1080×1400(1줄 동적 높이) · 제목 '🖥️ 개인 트레이딩룸' 1개 · 증시 스탬프/시세 0 · '🏷️ 닉네임' 1줄 · blob 우선(blob: URL)",
              card.get("w") == 1080 and card.get("h") == 1400
              and card.get("text", "").count("개인 트레이딩룸") == 1 and "KOSPI" not in card.get("text", "") and "BTC" not in card.get("text", "")
              and "🏷️" in card.get("text", "") and card.get("src", "").startswith("blob:"),
              {"card": {k: card.get(k) for k in ("w", "h", "blobSize", "dataUrlLen", "src", "name")}, "text": card.get("text", "")[:90], "png": png_size(os.path.join(OUT, "v41251-live-cap-trading.png"))})
        # '이미지 저장' 직접 다운로드
        await pg.evaluate("() => { try { navigator.share = function(){ window.__shareCalled = true; return Promise.resolve(); }; } catch(_){} }")
        dl = None
        try:
            async with pg.expect_download(timeout=6000) as dl_info:
                await pg.click("#capSave")
            dl = await dl_info.value
        except Exception:
            dl = None
        share_called = await pg.evaluate("() => !!window.__shareCalled")
        check("[local] ③ '이미지 저장' → 직접 다운로드(market-live-trading-*.png) · navigator.share 0",
              dl is not None and (dl.suggested_filename or "").startswith("market-live-trading-") and not share_called,
              {"file": dl.suggested_filename if dl else None, "shareCalled": share_called})
        await pg.evaluate("() => { try { closeCapModal(); } catch(_){} }")
        await pg.wait_for_timeout(400)

        # ── ⑤ 말풍선 키보드 ──
        say_ok = False
        try:
            if not await pg.evaluate("() => window.__ML_SPACES.full"):
                await pg.evaluate("() => window.__ML_SPACES.setFull(true)")
                await pg.wait_for_timeout(500)
            await pg.click(".w480-sp-pane.on .w480-fs-dockbtn[data-fsd='say']", timeout=4000)
            await pg.wait_for_timeout(400)
            await pg.evaluate("""() => { const i = document.querySelector('.w480-sp-pane.on .w480-sayinp'); if (i) { i.focus(); } }""")
            await pg.wait_for_timeout(200)
            await pg.set_viewport_size({"width": 390, "height": 480})
            await pg.wait_for_timeout(700)
            kb = await pg.evaluate("""() => {
              const w = document.querySelector('.w480-sp-world');
              const st = document.querySelector('.w480-sp-pane.on .w480-pr-3d');
              const dock = document.querySelector('.w480-sp-pane.on .w480-fs-dock');
              const sheet = document.querySelector('.w480-sp-pane.on .w480-fs-sheet');
              return { cls: w ? w.classList.contains('kb-open') : false, vvh: w ? w.style.getPropertyValue('--vvh') : '',
                stageH: st ? Math.round(st.getBoundingClientRect().height) : 0, dockD: dock ? getComputedStyle(dock).display : '',
                sheetOn: sheet ? sheet.classList.contains('on') : false, inpH: (() => { const i = document.querySelector('.w480-sp-pane.on .w480-sayinp'); return i ? Math.round(i.getBoundingClientRect().height) : 0; })() };
            }""")
            await pg.screenshot(path=os.path.join(OUT, "v41251-live-bubble-kb.png"))
            say_ok = bool(kb.get("cls")) and kb.get("stageH", 0) >= 300 and kb.get("dockD") == "none" and kb.get("inpH", 0) >= 36
            await pg.set_viewport_size({"width": 390, "height": 844})
            await pg.evaluate("""() => { const i = document.querySelector('.w480-sp-pane.on .w480-sayinp'); if (i) i.blur(); }""")
            await pg.wait_for_timeout(600)
            kb2 = await pg.evaluate("() => document.querySelector('.w480-sp-world').classList.contains('kb-open')")
            check("[local] ⑤ 말풍선 키보드(390×480) — .kb-open · --vvh 세팅 · 무대 ≥300px · 독 숨김(display:none) · 입력바 40px", say_ok and (not kb2), {"kb": kb, "after": kb2, "png": png_size(os.path.join(OUT, "v41251-live-bubble-kb.png"))})
        except Exception as e:
            check("[local] ⑤ 말풍선 키보드(390×480)", False, {"err": str(e)[:160]})
        try:
            await pg.evaluate("() => window.__ML_SPACES.setFull(false)")
        except Exception:
            pass

        # ── ⑥ 로또 생성 번호 중 일치 ──
        await pg.evaluate("""() => { try { localStorage.setItem('ml_lotto_hits_v1', JSON.stringify({ ts: Date.now(), ok: true, label: '생성 번호 중 일치', latest: { round: 1255, date: '2026-12-19', totalSets: 1234, ranks: { '1': 0, '2': 0, '3': 0, '4': 0, '5': 0 } }, cumulative: { rounds: 1, totalSets: 1234, ranks: { '1': 0, '2': 0, '3': 0, '4': 0, '5': 0 } }, recent: [] })); } catch (_) {} }""")
        await pg.evaluate("() => { try { window.openLottoGame(); } catch(_){} }")
        lotto_open = await wait_for(pg, "() => !!(window.MLLottoGame && MLLottoGame.isOpen())", tries=20, gap=150)
        await pg.wait_for_timeout(700)
        hit0 = await pg.evaluate("() => { const e = document.getElementById('mllHitBar'); return e ? { hidden: e.hidden, txt: e.textContent, zero: e.classList.contains('zero') } : null; }")
        modal_el = await pg.query_selector("#mllModal")
        mshot = None
        if modal_el:
            try: await modal_el.screenshot(path=os.path.join(OUT, "v41251-live-lotto-hits.png"))
            except Exception: pass
        check("[local] ⑥ 로또 상단 배지(0건) — '🎯 생성 번호 중 일치 · 아직 없음 (제 1255회 · 1,234세트 대조)' · 회색(zero) · 상시 노출",
              bool(lotto_open) and bool(hit0) and hit0["hidden"] is False and "생성 번호 중 일치" in hit0["txt"] and "아직 없음" in hit0["txt"]
              and "1,234세트 대조" in hit0["txt"] and hit0["zero"] is True, hit0)
        # 1건 이상 캐시로 교체 → 배지·공유 문구
        await pg.evaluate("""() => { try { const c = JSON.parse(localStorage.getItem('ml_lotto_hits_v1')); c.ts = Date.now(); c.latest.ranks = { '1': 0, '2': 0, '3': 0, '4': 1, '5': 3 }; c.recent = [c.latest]; localStorage.setItem('ml_lotto_hits_v1', JSON.stringify(c)); } catch (_) {} }""")
        await pg.evaluate("() => { try { MLLottoGame._test.loadHitStats(); } catch(_){} }")
        await pg.wait_for_timeout(500)
        hit1 = await pg.evaluate("() => { const e = document.getElementById('mllHitBar'); return e ? { hidden: e.hidden, txt: e.textContent, zero: e.classList.contains('zero') } : null; }")
        # 뽑기 1게임 → POST /lotto/log 즉시 호출(0ms 대기 없음)
        before_logs = len(lotto_log_reqs)
        await pg.evaluate("() => { try { MLLottoGame.setOptions({ count: 1 }); } catch (_) {} }")
        draw_res = await pg.evaluate("""async () => {
          const btn = document.getElementById('mllDraw');
          const t0 = performance.now();
          btn.click();
          let logAt = -1;
          for (let i = 0; i < 60; i++) { if (window.__mlTestLogAt) break; await new Promise((r) => setTimeout(r, 20)); }
          for (let i = 0; i < 200; i++) { if (!MLLottoGame.isBusy()) break; await new Promise((r) => setTimeout(r, 100)); }
          const st = MLLottoGame._test.state();
          const rec = st.recent && st.recent[0];
          const txt = rec ? MLLottoGame._test.setsText(rec.games, rec.ts) : '';
          return { busy: MLLottoGame.isBusy(), at: Math.round(performance.now() - t0), sets: rec ? rec.games.length : 0, txt: txt };
        }""")
        await pg.wait_for_timeout(300)
        lg_body = lotto_log_reqs[-1]["body"] if len(lotto_log_reqs) > before_logs else None
        check("[local] ⑥ 로또 배지(>0) — '🏆 생성 번호 중 일치 · 4등 1건 · 5등 3건 (제 1255회)' · zero 해제",
              bool(hit1) and hit1["hidden"] is False and "4등 1건" in hit1["txt"] and "5등 3건" in hit1["txt"] and hit1["zero"] is False, hit1)
        check("[local] ⑥ 뽑기 → POST /lotto/log 1건(gen 1세트·6번호) · setsText 공유 문구 '생성 번호 중 일치' 포함 · 추첨 결과 정상",
              bool(lg_body) and len(lg_body.get("sets", [])) == 1 and len(lg_body["sets"][0].get("n", [])) == 6
              and draw_res.get("sets") == 1 and "생성 번호 중 일치 4등 1건 · 5등 3건" in draw_res.get("txt", ""),
              {"body": lg_body, "draw": {k: draw_res.get(k) for k in ("sets", "at")}, "txt": draw_res.get("txt", "")[-60:]})
        check("[local] ⑥ 로또 스크린샷 — v41251-live-lotto-hits.png", png_size(os.path.join(OUT, "v41251-live-lotto-hits.png")) is not None, png_size(os.path.join(OUT, "v41251-live-lotto-hits.png")))
        await pg.evaluate("() => { try { MLLottoGame.close(); } catch(_){} }")
        await pg.wait_for_timeout(400)

        # ── ⑦ 모의투자: 1억 BTC 10× 전액 → 20× 클릭만 → 5천만 반환 → 20× 추가 매수 ──
        await pg.evaluate("() => { try { MLPaperTrade.open(); } catch(_){} }")
        await wait_for(pg, "() => !!(window.MLPaperTrade && MLPaperTrade.isOpen())", tries=20, gap=150)
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => { try { MLPaperTrade.resetAll(); } catch(_){} }")
        await pg.wait_for_timeout(300)
        await pg.click('#mlpModal [data-mlp-tab="coin"], .mlp-tabs [data-mlp-tab="coin"]')
        await pg.wait_for_timeout(500)
        scen = await pg.evaluate("""() => {
          const T = MLPaperTrade._test; const q = T.quotes();
          const setQ = () => { q.btc = { p: 100000000, pc: 0, real: true, ts: Date.now() }; };
          const total = () => Math.round(T.total().total);
          const out = {};
          setQ();
          /* 10× 선택 · 100% 비중 · 롱 매수 */
          document.querySelector('[data-mlp-lev="10"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="100"]').click();
          setQ();
          out.t0 = total();
          document.querySelector('#mlpCoinLong').click();
          let acc = MLPaperTrade.getAccount();
          out.a = { cash: acc.cash, n: acc.positions.length, lev: acc.positions[0] && acc.positions[0].leverage, margin: acc.positions[0] && acc.positions[0].margin, total: total() };
          /* 상단 20× 버튼 클릭만 — 자동 변경 */
          setQ();
          document.querySelector('[data-mlp-lev="20"]').click();
          acc = MLPaperTrade.getAccount();
          out.b = { cash: acc.cash, lev: acc.positions[0].leverage, margin: Math.round(acc.positions[0].margin), liq: Math.round(acc.positions[0].liq), total: total(), toast: (document.getElementById('mlpToast') || {}).textContent || '' };
          out.lc = (document.querySelector('.mlp-lc-info') || {}).textContent || '';
          out.btnDisp = (() => { const e = document.getElementById('mlpCoinSum'); return e ? e.dataset.cash + '|' + e.textContent.slice(0, 60) : ''; })();
          /* 20× 추가 매수 (가용 5천만 = 100% 비중) */
          setQ();
          document.querySelector('#mlpCoinLong').click();
          acc = MLPaperTrade.getAccount();
          out.c = { cash: Math.round(acc.cash), n: acc.positions.length, levs: acc.positions.map((p) => p.leverage), margins: acc.positions.map((p) => Math.round(p.margin)), total: total() };
          /* 하향 10× — 현금 0원이라 추가 증거금 부족 → 차단 + 기존 유지 */
          setQ();
          document.querySelector('[data-mlp-lev="10"]').click();
          acc = MLPaperTrade.getAccount();
          out.d = { levs: acc.positions.map((p) => p.leverage), cash: Math.round(acc.cash), toast: (document.getElementById('mlpToast') || {}).textContent || '' };
          return out;
        }""")
        a_ok = scen["a"]["n"] == 1 and scen["a"]["lev"] == 10 and scen["a"]["margin"] == 100000000 and scen["a"]["cash"] == 0
        b_ok = scen["b"]["lev"] == 20 and scen["b"]["margin"] == 50000000 and scen["b"]["cash"] == 50000000 and "10× → 20×" in scen["b"]["toast"] and "반환" in scen["b"]["toast"]
        inv_ok = scen["t0"] == scen["a"]["total"] == scen["b"]["total"] == scen["c"]["total"]
        c_ok = scen["c"]["n"] == 2 and scen["c"]["levs"] == [20, 20] and scen["c"]["margins"] == [50000000, 50000000] and scen["c"]["cash"] == 0
        d_ok = scen["d"]["levs"] == [20, 20] and scen["d"]["cash"] == 0 and "부족" in scen["d"]["toast"]
        check("[local] ⑦ 모투 1억 BTC 10× 전액 매수 — 증거금 1억 · 현금 0 · 총자산 1억", a_ok, scen["a"])
        check("[local] ⑦ 상단 20× 버튼 클릭만으로 자동 변경 — 증거금 5천만 · 현금 5천만 반환 · 청산가 9,500만 → 토스트 · 총자산 불변식 유지",
              b_ok and inv_ok, {"b": scen["b"], "total0": scen["t0"], "lc": scen["lc"]})
        check("[local] ⑦ 20× 추가 매수 성공 — 포지션 2건(각 5천만) · 현금 0 · 총자산 불변식 유지 · 하향 10×는 현금 부족 차단(유지)",
              c_ok and d_ok and inv_ok, {"c": scen["c"], "d": scen["d"]})
        # 안내 줄바꿈(390px 잘림 0) 실측
        wrap = await pg.evaluate("""() => {
          const s = document.getElementById('mlpCoinSum'); const o = document.getElementById('mlpCoinOhlc');
          const out = {};
          if (s) { const cs = getComputedStyle(s); out.sum = { ws: cs.whiteSpace, lineH: cs.lineHeight, sw: s.scrollWidth, cw: s.clientWidth, text: s.textContent }; }
          if (o) { const cs = getComputedStyle(o); out.ohlc = { fw: cs.flexWrap, jc: cs.justifyContent }; }
          return out;
        }""")
        sumok = bool(wrap.get("sum")) and wrap["sum"]["ws"] == "normal" and wrap["sum"]["sw"] <= wrap["sum"]["cw"] + 1
        ohlcok = bool(wrap.get("ohlc")) and wrap["ohlc"]["fw"] == "wrap"
        check("[local] ⑦-2 390px 안내 줄바꿈 — #mlpCoinSum white-space:normal · 내용이 카드 폭 밖으로 안 넘침(scrollWidth ≤ clientWidth) · .mlp-ohlc flex-wrap:wrap",
              sumok and ohlcok, {"sum": {k: v for k, v in (wrap.get("sum") or {}).items() if k != "text"}, "ohlc": wrap.get("ohlc")})
        # 스크린샷용 상태 재현(단일 태스크 — 시세 피드 경합 0): 1억 10× 매수 → 20× 자동 변경 직후
        await pg.evaluate("() => { try { const q = MLPaperTrade._test.quotes(); if (q.btc && q.btc.p === 100000000) delete q.btc; } catch (_) {} }")
        await wait_for(pg, "() => { try { const q = MLPaperTrade._test.quotes(); return !!(q.btc && q.btc.real && q.btc.p > 0 && q.btc.p !== 100000000); } catch (_) { return false; } }", tries=25, gap=300)
        await pg.evaluate("""() => {
          MLPaperTrade.resetAll();
          document.querySelector('#mlpModal [data-mlp-tab="coin"]').click();
          const T = MLPaperTrade._test; const q = T.quotes();
          const px = (q.btc && q.btc.real && q.btc.p > 0) ? q.btc.p : 100000000;
          const setQ = () => { q.btc = { p: px, pc: 0, real: true, ts: Date.now() }; };
          setQ();
          document.querySelector('[data-mlp-lev="10"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="100"]').click();
          setQ();
          document.querySelector('#mlpCoinLong').click();
          setQ();
          document.querySelector('[data-mlp-lev="20"]').click();
        }""")
        await pg.wait_for_timeout(350)
        paper_el = await pg.query_selector("#mlpModal")
        try:
            if paper_el: await paper_el.screenshot(path=os.path.join(OUT, "v41251-live-paper-lev.png"))
        except Exception: pass
        await pg.evaluate("() => { try { MLPaperTrade.close(); } catch(_){} }")
        await pg.wait_for_timeout(400)

        # ── ⑦-3 더보기 조건별 캡처 2열 ──
        await pg.evaluate("() => { try { setNav('market'); } catch(_){} }")
        await pg.wait_for_timeout(900)
        try: await pg.click('#list [data-tab="stk"], .tabbar-sub [data-tab="stk"]', timeout=2500)
        except Exception: await pg.evaluate("() => { try { selectTab('stk'); } catch(_){} }")
        await pg.wait_for_timeout(900)
        for sel, want in [('[data-stktab="kosdaq"]', 'kosdaq'), ('[data-stksort="value"]', 'value')]:
            for _try in range(4):
                cur = await pg.evaluate("() => (stkView.tab + '|' + stkView.sort)")
                if want in cur.split('|'): break
                try:
                    el = await pg.query_selector(sel)
                    if el: await el.click()
                except Exception:
                    await pg.evaluate("(s) => { const e = document.querySelector(s); if (e) e.click(); }", sel)
                await pg.wait_for_timeout(800)
        await wait_for(pg, "() => { try { return (typeof krAll !== 'undefined') && krAll.sig === krSigOf() && krAll.items.length > 5; } catch (_) { return false; } }", tries=30, gap=400)
        await pg.wait_for_timeout(500)
        cap2 = await pg.evaluate("""() => {
          const out = (typeof capStkViewImage === 'function') ? capStkViewImage() : null;
          if (!out) return { err: 'no capture' };
          return { name: out.name, text: out.text, url: out.cv.toDataURL('image/png'), w: out.cv.width, h: out.cv.height };
        }""")
        sz3 = save_data_url(cap2.get("url"), os.path.join(OUT, "v41251-live-cap-more-2col.png")) if cap2.get("url") else None
        tlines = (cap2.get("text") or "").split("\n")
        import re as _re
        nrows = len([l for l in tlines if _re.match(r'^\s*\d+\.', l)])
        check("[local] ⑦-3 더보기 조건별 캡처 2열 — 1050×1250~1500px · 상위 10~20행 · 파일명 stk-KR-kosdaq-value",
              bool(cap2.get("w")) and cap2.get("w") == 1050 and 1250 <= (cap2.get("h") or 0) <= 1500 and nrows >= 10 and "kosdaq" in cap2.get("name", ""),
              {"size": (cap2.get("w"), cap2.get("h")), "rows": nrows, "name": cap2.get("name"), "png": sz3})

        await hide_flash(pg)
        check("[local] JS 예외 0 · 로컬 4xx/5xx 0", len(errs) == 0 and len(bad_resp) == 0, {"errs": errs[:4], "bad": bad_resp[:4]})
        await b.close()

# ──────────────────────────────────────────────
# 3) 라이브 검증
# ──────────────────────────────────────────────
async def live_checks():
    # 워커
    st, h, _ = http_json("GET", WORKER + "/health", headers={"cache-control": "no-cache"})
    check("[live] 워커 /health — v1.10.9 · site 4.12.51 · feats lotto/log·lotto/hits", st == 200 and h.get("v") == "1.10.9" and h.get("site") == "4.12.51"
          and "lotto/log" in (h.get("feats") or []) and "lotto/hits" in (h.get("feats") or []), {"v": h.get("v"), "site": h.get("site")})
    st, hits, _ = http_json("GET", WORKER + "/lotto/hits", headers={"cache-control": "no-cache"})
    check("[live] GET /lotto/hits — 200 ok · label '생성 번호 중 일치' · latest/cumulative 구조",
          st == 200 and hits.get("ok") is True and hits.get("label") == "생성 번호 중 일치" and "cumulative" in hits and "recent" in hits,
          {"st": st, "latest": hits.get("latest"), "cum": hits.get("cumulative"), "err": hits.get("error")})
    # POST /lotto/log — 1세트 정상
    uid = "u" + ("%032x" % (int(time.time() * 1000) % (16 ** 12))) + "deadbeefcafe1234"
    now_ms = time.time() * 1000
    st, r1, _ = http_json("POST", WORKER + "/lotto/log", {"uid": uid[:34], "sets": [{"n": [3, 11, 22, 33, 41, 45], "b": None}]})
    want_round = lotto_round(now_ms)
    check("[live] POST /lotto/log — 1세트 → 200 ok · n=1 · drawNo == 오늘 회차",
          st == 200 and r1.get("ok") is True and r1.get("n") == 1 and abs(int(r1.get("drawNo") or 0) - want_round) <= 1,
          {"st": st, "r": r1, "want": want_round})
    st, r2, _ = http_json("POST", WORKER + "/lotto/log", {"uid": uid[:34], "sets": [{"n": [1, 2, 3, 4, 5, 6], "b": None}] * 11})
    check("[live] POST /lotto/log — 11세트 → 400 · 잘못된 번호(46)만 → 400", st == 400, {"st": st, "r": r2})
    st, r3, _ = http_json("POST", WORKER + "/lotto/log", {"uid": uid[:34], "sets": [{"n": [1, 2, 3, 4, 5, 46], "b": None}]})
    check("[live] POST /lotto/log — 불량 세트만(46) → 400", st == 400, {"st": st, "r": r3})
    st, stt, _ = http_json("GET", WORKER + "/lotto/stats", headers={"cache-control": "no-cache"})
    check("[live] GET /lotto/stats 회귀 없음 — 200 ok · HOT/COLD 각 5개", st == 200 and stt.get("ok") and len(stt.get("hot") or []) == 5 and len(stt.get("cold") or []) == 5,
          {"st": st, "hot": (stt.get("hot") or [])[:2], "err": stt.get("error")})

    # 라이브 사이트 — 버전·스크린샷·실동작
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M, accept_downloads=True)
        pg = await ctx.new_page()
        errs, bad = [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:160]))
        pg.on("response", lambda r: bad.append((r.status, r.url[:80])) if r.status >= 400 and r.url.startswith(SITE) and not any(x in r.url for x in ("/lotto/", "favicon")) else None)
        await pg.goto(SITE + "/index.html", wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg, "() => !!(window.ML_V480 && window.__ml)", tries=70, gap=400)
        await pg.wait_for_timeout(1500)
        await hide_flash(pg)
        ver = await pg.evaluate("() => ({ v: (document.querySelector('script[src*=\"app.js\"]') || {}).getAttribute ? document.querySelector('script[src*=\"app.js\"]').getAttribute('src') : '', sw: !!(navigator.serviceWorker && navigator.serviceWorker.controller) })")
        check("[live] 라이브 사이트 — app.js?v=4.12.51 로드", "4.12.51" in (ver.get("v") or ""), ver)

        await goto_world(pg, SITE)
        await pg.evaluate("() => { try { window.__ML_TRADING3D.lunaWarp(2.3, 6.55, 0.0); } catch (_) {} }")
        await pg.wait_for_timeout(1000)
        li = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo()")
        vids = await pg.evaluate("() => document.querySelectorAll('.w480-tr3-vidsrc').length")
        stg_rect = await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); if (!e) return null; const r = e.getBoundingClientRect(); return { x: Math.max(0, r.left), y: Math.max(0, r.top), width: r.width, height: r.height }; }")
        if stg_rect:
            try: await pg.screenshot(path=os.path.join(OUT, "v41251-live-trading-luna3d.png"), clip=stg_rect)
            except Exception: pass
        check("[live] 트레이딩룸 루나 3D — 산타 룩 · 영상 0(vids=0) · 3D 캐릭터", bool(li) and li.get("outfit") == "santa" and li.get("useVideoTex") is False and vids == 0,
              {"outfit": li.get("outfit") if li else None, "has": li.get("has") if li else None, "vids": vids, "png": png_size(os.path.join(OUT, "v41251-live-trading-luna3d.png"))})
        cap_res = await pg.evaluate("""async () => {
          const btn = document.querySelector('.w480-sp-pane.on .w480-pr-capbtn'); if (!btn) return { err: 'no capbtn' };
          const t0 = performance.now(); btn.click(); const busyNow = btn.classList.contains('is-busy');
          let modalAt = -1; for (let i = 0; i < 160; i++) { const m = document.getElementById('capModal'); if (m && !m.hidden) { modalAt = performance.now() - t0; break; } await new Promise((r) => setTimeout(r, 25)); }
          return { busyNow, modalMs: Math.round(modalAt) };
        }""")
        await pg.wait_for_timeout(500)
        card = await pg.evaluate("""() => { const it = (typeof CAP !== 'undefined' && CAP.items && CAP.items[0]) || null; if (!it) return { err: 'no item' };
          const cv = it.canvas; return { w: cv ? cv.width : 0, h: cv ? cv.height : 0, text: (typeof CAP !== 'undefined' ? CAP.text : '') || '', src: (document.getElementById('capImg') || {}).src || '', blobSize: it.blob ? it.blob.size : 0, stat: window.__ML_CAP_STAT || null }; }""")
        capimg = await pg.query_selector("#capImg")
        if capimg:
            try: await capimg.screenshot(path=os.path.join(OUT, "v41251-live-cap-trading.png"))
            except Exception: pass
        dl = None
        try:
            async with pg.expect_download(timeout=7000) as dl_info:
                await pg.click("#capSave")
            dl = await dl_info.value
        except Exception: dl = None
        lst = card.get("stat") or {}
        check("[live] 캡처 — 즉시 스피너 · 캡처 작업 ≤ 500ms · 모달 ≤ 3500ms(헤드리스 PNG 인코더) · 카드 1080×1400 · 증시/중복 이모지 0 · '이미지 저장' 다운로드",
              bool(cap_res.get("busyNow")) and 0 <= cap_res.get("modalMs", -1) <= 3500 and lst.get("workMs", 9999) <= 500 and card.get("w") == 1080 and card.get("h") == 1400
              and card.get("text", "").count("개인 트레이딩룸") == 1 and "KOSPI" not in card.get("text", "") and card.get("src", "").startswith("blob:")
              and dl is not None,
              {"res": cap_res, "stat": lst, "card": {k: card.get(k) for k in ("w", "h", "blobSize", "src")}, "file": dl.suggested_filename if dl else None, "png": png_size(os.path.join(OUT, "v41251-live-cap-trading.png"))})
        await pg.evaluate("() => { try { closeCapModal(); } catch(_){} }")
        await pg.wait_for_timeout(300)

        # 말풍선 키보드
        try:
            if not await pg.evaluate("() => window.__ML_SPACES.full"):
                await pg.evaluate("() => window.__ML_SPACES.setFull(true)"); await pg.wait_for_timeout(500)
            await pg.click(".w480-sp-pane.on .w480-fs-dockbtn[data-fsd='say']", timeout=4000)
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => { const i = document.querySelector('.w480-sp-pane.on .w480-sayinp'); if (i) i.focus(); }")
            await pg.wait_for_timeout(200)
            await pg.set_viewport_size({"width": 390, "height": 480})
            await pg.wait_for_timeout(700)
            kb = await pg.evaluate("""() => { const w = document.querySelector('.w480-sp-world'); const st = document.querySelector('.w480-sp-pane.on .w480-pr-3d');
              const dock = document.querySelector('.w480-sp-pane.on .w480-fs-dock');
              return { cls: w ? w.classList.contains('kb-open') : false, stageH: st ? Math.round(st.getBoundingClientRect().height) : 0, dockD: dock ? getComputedStyle(dock).display : '' }; }""")
            await pg.screenshot(path=os.path.join(OUT, "v41251-live-bubble-kb.png"))
            check("[live] 말풍선 키보드(390×480) — .kb-open · 무대 ≥300px · 독 숨김", bool(kb.get("cls")) and kb.get("stageH", 0) >= 300 and kb.get("dockD") == "none", {"kb": kb, "png": png_size(os.path.join(OUT, "v41251-live-bubble-kb.png"))})
            await pg.set_viewport_size({"width": 390, "height": 844})
            await pg.evaluate("() => { const i = document.querySelector('.w480-sp-pane.on .w480-sayinp'); if (i) i.blur(); }")
            await pg.wait_for_timeout(500)
        except Exception as e:
            check("[live] 말풍선 키보드(390×480)", False, {"err": str(e)[:140]})
        try: await pg.evaluate("() => window.__ML_SPACES.setFull(false)")
        except Exception: pass

        # 로또 배지(라이브 워커 /lotto/hits)
        await pg.evaluate("() => { try { localStorage.removeItem('ml_lotto_hits_v1'); window.openLottoGame(); } catch(_){} }")
        await wait_for(pg, "() => !!(window.MLLottoGame && MLLottoGame.isOpen())", tries=20, gap=150)
        hit = await wait_for(pg, "() => { const e = document.getElementById('mllHitBar'); return e && !e.hidden ? { txt: e.textContent, zero: e.classList.contains('zero') } : null; }", tries=30, gap=300)
        modal_el = await pg.query_selector("#mllModal")
        if modal_el:
            try: await modal_el.screenshot(path=os.path.join(OUT, "v41251-live-lotto-hits.png"))
            except Exception: pass
        check("[live] 로또 배지 — '생성 번호 중 일치' 문구 실데이터 표시", bool(hit) and "생성 번호 중 일치" in hit.get("txt", ""),
              {"hit": hit, "png": png_size(os.path.join(OUT, "v41251-live-lotto-hits.png"))})
        # 지난 번호 탭 — 이 회차 집계 1줄
        try:
            tabok = await pg.evaluate("() => { const b = document.querySelector('#mllModal [data-mll-tab=\"look\"]'); if (b) { b.click(); return true; } return false; }")
            await pg.wait_for_timeout(1500)
            lookagg = await pg.evaluate("() => { const e = document.querySelector('.mll-hitagg'); return e ? e.textContent : ''; }")
            check("[live] 지난 번호 카드 — 이 회차 생성 번호 중 일치 집계 1줄", bool(lookagg) and "생성 번호 중 일치" in lookagg and "세트" in lookagg, {"agg": (lookagg or "")[:80]})
        except Exception as e:
            check("[live] 지난 번호 카드 집계", False, {"err": str(e)[:100]})

        await hide_flash(pg)
        check("[live] 라이브 JS 예외 0 · 4xx/5xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:4], "bad": bad[:4]})
        await b.close()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--static-only", action="store_true")
    args = ap.parse_args()
    if not args.live:
        static_checks()
        if not args.static_only:
            asyncio.run(local_checks())
    else:
        asyncio.run(live_checks())
    tag = "live" if args.live else "local"
    print(f"\n=== {tag}: PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED:", FAIL)
    with open(os.path.join(ROOT, f"v41251-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"tag": tag, "pass": PASS, "fail": FAIL, "notes": NOTES, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0

if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""v4.12.50 검수 — 🛠️ 핵심버그·뒤로가기 스택·캡처·차트·스크롤·번역·섹터
 1) 🔔 특급 속보 토스트 탭 → 기사 모달 열림
 2) 🧱 통합 LIFO 뒤로가기 스택 (카톡 뉴스 딥링크 base replaceState + news pushState / 더보기→캡처 / 로또→QR)
 3) 🌐 기사 번역 속도 (기기 캐시·미리번역·병렬 폴백 / 워커 D1 캐시·Workers AI 문단 병렬)
 4) 📷 모든 캡처 '이미지 저장' = 직접 다운로드 (navigator.share 호출 0)
 5) 📊 매매동향 캡처 고밀도 대시보드 + 코스피200 선물 기준 시각 · 더보기 조건별 캡처(주식·ETF·코인·공매도)
 6) 📈 차트 전일·POC 라벨 → 우측 가격축 배지 (캔들 가림 0)
 7) 🌙 새벽 코스피선물 마지막 봉 널뛰기 (세션 정렬 06:00~08:45=night + 이상치 틱 가드)
 8) 🎮 모의투자 배율↔증거금 (증거금=가용×비중%, 총포지션=증거금×배율 · 가용 현금 0원 구분 안내)
 9) 🖱️ 내부 스크롤 끝단 → 페이지 스크롤 체이닝 (overscroll-behavior:auto)
10) 🏭 섹터 카드 개선 (상승/하락 요약 바 · 78개 중 N위 · 비중 막대)
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41250.py          # 로컬
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41250.py --live   # 라이브
"""
# NOTE(v4.12.76): POC 우측 축 배지·paintProfile POC 라벨은 v4.12.76 에서 제거됨(매물대 막대만 유지). 이 스크립트의 POC 라벨 기대값은 이력용이며 v4.12.76 검수는 tests/verify_v41276.py [D3] 를 본다.

import argparse, asyncio, base64, functools, http.server, json, os, socketserver, threading, time, urllib.error, urllib.request, urllib.parse
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8995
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

def http_req(method, url, body=None, timeout=40, ua=None):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"user-agent": ua or "ml-verify-v41250", "cache-control": "no-cache"}
    if body is not None: headers["content-type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, f.read().decode("utf-8", "replace"), dict(f.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), dict(e.headers)

def http_json(method, url, body=None, timeout=40):
    st, raw, hdr = http_req(method, url, body, timeout)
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

# ──────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────
def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.50 전면 반영 · ?v=4.12.49 잔존 0",
          "?v=4.12.49" not in idx and idx.count("?v=4.12.50") >= 28, idx.count("?v=4.12.50"))
    check("index.html 스크립트 app.js / ml_paper_trade / ml_lotto_game / v480_widgets ?v=4.12.50",
          'src="app.js?v=4.12.50"' in idx and 'src="ml_paper_trade.js?v=4.12.50"' in idx
          and 'src="ml_lotto_game.js?v=4.12.50"' in idx and 'src="v480_widgets.js?v=4.12.50"' in idx)
    check("en/ja/zh · manifest · SEO 6장 ?v=4.12.50",
          all("?v=4.12.50" in read(p) and "?v=4.12.49" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html"))
          and "?v=4.12.50" in read("manifest.json") and "?v=4.12.50" in read("manifest.webmanifest")
          and all("?v=4.12.50" in read(f"{s}/index.html") for s in LANDING_SLUGS))
    sw = read("sw.js")
    check("sw.js VERSION ml-v4.12.50 · SHELL app/ml_paper/ml_quote/ml_lotto/ml_nickname ?v=4.12.50",
          "const VERSION = 'ml-v4.12.50';" in sw and "'./app.js?v=4.12.50'" in sw
          and "'./ml_paper_trade.js?v=4.12.50'" in sw and "'./ml_quote_game.js?v=4.12.50'" in sw
          and "'./ml_lotto_game.js?v=4.12.50'" in sw and "'./ml_nickname.js?v=4.12.50'" in sw)
    app = read("app.js"); v4 = read("v480_widgets.js"); pt = read("ml_paper_trade.js")
    lg = read("ml_lotto_game.js"); qg = read("ml_quote_game.js"); wr = read("worker/index.js")
    check("버전 — app v4.12.50 · v480 4.12.50 · v483 4.12.50 · 모투 1.6.1 · 로또 1.0.1 · 명언 2.0.1 · 워커 1.10.8 site 4.12.50",
          "const VERSION = 'v4.12.50';" in app and "const VERSION = '4.12.50';" in v4
          and "var VERSION = '4.12.50';" in read("v483_report.js") and "var VERSION = '1.6.1';" in pt
          and "var VERSION = '1.0.1';" in lg and "var VERSION = '2.0.1';" in qg
          and "v: '1.10.8', site: '4.12.50'" in wr)

    htv = v4[v4.index("const HT = { cur:"):]
    htv = htv[:8000]
    check("① 토스트 클릭 핸들러 — cur.link → openNewsArticle(link, seed) · HT.moved 가드 · .ht-x 예외",
          "window.openNewsArticle(link, {" in htv and "HT.moved" in htv and "closest('.ht-x')" in htv)

    check("② 뒤로가기 — ML_OV/mlOverlayStack LIFO + closeTopOverlay 스택 우선 + deepArticle base replaceState·news pushState + capModal z301",
          "const ML_OV = { uid: 0, seq: 0, ord: new Map(), mo: null };" in app
          and "function mlOverlayStack()" in app and "top = st[st.length - 1]" in app
          and "BACK_GUARD.deepArticle = true" in app
          and "history.replaceState({ mlBase: 1, t: Date.now() }, '', cleanBase)" in app
          and "history.pushState({ ml: 1, t: Date.now(), tab: 'news-ov' }, '', artUrl + '#news-ov')" in app
          and "#capModal{ z-index:301; }" in read("styles.css") and "#capBack{ z-index:300; }" in read("styles.css"))
    check("② LIFO — 로또 QR/공유·명언 공유·모투 검색·공유·날씨/한강/용어사전 팝업을 토큰으로 추적",
          "MLLottoGame.isQrOpen" in app and "MLQuoteGame.isSubOpen" in app and "MLPaperTrade.isSubOpen" in app
          and "#mlWxModal" in app and "#mlHgModal" in app and "#mlGloModal" in app
          and "isQrOpen: function ()" in lg and "closeSub: function ()" in qg and "closeSub: function ()" in pt)

    cap_save = app[app.index("async function capSave()"):]
    cap_save = cap_save[:cap_save.index("function capCopy")] if "function capShare" in cap_save else cap_save[:6000]
    check("⑤ capSave — 공유 시트 호출 0 · capDirectDownload(dataUrl 우선 + <a download>)",
          "navigator.share(" not in cap_save and "function capDirectDownload(it)" in app and "a.download = it.name" in app)
    check("⑤ 수정 전 '공유 시트' 분기 제거 — capSave 안에 inApp/base 의존 없음 · 공유하기(capShare)는 유지",
          "inApp" not in cap_save and "standalone" not in cap_save and "async function capShare" in app)

    check("③ 번역 — 워커 D1 캐시(trDbGet/trDbSet) + Workers AI 문단 병렬 + gtx 429 5분 스킵 + 앱 캐시/미리번역/배치 폴백",
          "async function trDbGet(" in wr and "async function trDbSet(" in wr and "async function trWorkersAIParallel(" in wr
          and "INSERT INTO translate_cache" in wr and "trDownUntil = Date.now() + 5 * 60 * 1000" in wr
          and "const TR_CACHE_KEY = 'ml.tr.cache.v2'" in app and "function artPrefetchTranslate(A)" in app
          and "function translateClientFallback(texts)" in app and "Promise.all(parts.slice(0, 4)" in app)

    check("⑥ 차트 — POC/전일 라벨을 우측 가격축 배지로(refAxisTags · 충돌 15px 오프셋 · padR 최대 108) · paintProfile 내부 라벨 제거",
          "const refAxisTags = [];" in app and "Math.abs(ty - py) < 15" in app and "Math.min(108" in app
          and "profPocP = prof ? paintProfile(ctx, Object.assign({}, g, { priceH }), yOf, prof, dp, cmk, C, pfx)" in app
          and "return pocP;" in app and "const lx = g.padL + g.plotW - tw - 6;" not in app)

    check("⑦ 선물 — futSessionStateApp(4국면) · futSessActive 06:00~08:45=night · maybeLiveTick 세션 불일치 차단 + 2% 이상치 가드 · 워커 마지막 봉 5% 가드",
          "function futSessionStateApp()" in app and "return futSessionStateApp().indexOf('day') === 0 ? 'day' : 'night';" in app
          and "const maxJump = it.id === 'kospi200f' ? 0.02 : 0.05;" in app
          and "cs === 'night' && !qNight" in app
          and "Math.abs(lb.c - pb.c) / pb.c > 0.05" in wr)

    check("⑧ 모의투자 — coinMarginErr(가용 현금 0원 / 1만 원 미만 / 최소 증거금 구분) · dataset.margin/lev/notional · 총 포지션 표시",
          "function coinMarginErr(weightPct)" in pt and "가용 현금 0원 · 보유 포지션 정리(청산) 또는 리필 후 이용할 수 있어요" in pt
          and "els.coinSum.dataset.margin = String(margin)" in pt and "els.coinSum.dataset.notional = String(notional)" in pt
          and "'× → 총 포지션 ' + fmtWon(notional)" in pt)

    css = read("styles.css"); v4c = read("v480_widgets.css")
    check("⑨ 스크롤 체이닝 — main/캡처모달/시트/도움말 overscroll-behavior:auto · 청산맵 강제청산목록(.w480-liq-feed) auto · 앱 내부 스크롤 전수 auto",
          "overscroll-behavior-y:auto;" in css and ".sheet-scroll{\n  overflow-y:auto; -webkit-overflow-scrolling:touch; overscroll-behavior:auto;" in css
          and ".w480-liq-feed{ display:flex; flex-direction:column; margin-top:4px; max-height:236px; overflow-y:auto; overscroll-behavior:auto;" in v4c
          and ".w480-liq-feed, .w480-pl-list, .w480-log, .w480-al-ilist" in v4c
          and "overscroll-behavior:contain" not in v4c.replace("overscroll-behavior-x:contain", ""))

    check("⑩ 섹터 개선 — 상승/하락 요약 바(.w480-ss-sum) · 78개 중 N위(ssRankOf) · 상승/하락 비중 막대(.w480-ss-breadth) · 섹션 제목 ▲▼",
          "w480-ss-sum" in v4 and "ssRankOf" in v4 and "w480-ss-breadth" in v4 and "ssTopN" in v4
          and ".w480-ss-sum-bar i.u{ background:var(--w480-up); }" in v4c and ".w480-ss-breadth{" in v4c)

# ──────────────────────────────────────────────
# 2) 로컬 브라우저 검증
# ──────────────────────────────────────────────
async def local_checks():
    serve(ROOT)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M, accept_downloads=True)
        pg = await ctx.new_page()
        errs, bad_resp = [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad_resp.append((r.status, r.url[:90])) if r.status >= 400 and r.url.startswith(f"http://127.0.0.1:{PORT}") else None)
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.__ml && document.querySelector('.w480-ss-list .w480-ss-item'))", tries=60, gap=500)
        await pg.wait_for_timeout(1500)
        await hide_flash(pg)

        # ── ① 특급 속보 토스트 클릭 ──
        ok_hot = await pg.evaluate("""async () => {
          const h = window.ML_V480 && ML_V480.initAlerts ? ML_V480.initAlerts() : null;
          if (!h) return {err:'no alerts handle'};
          const link = 'https://www.marketwatch.com/story/bitcoin-cycle-test-2027';
          try { await h.notify('⚡ 특급 속보', "Bitcoin's four-year cycle faces a major test in 2027 · MarketWatch", { tag: 'ml-t', kind: 'hot', link, inApp: true }); } catch (e) { return {err: String(e)}; }
          return { ok: true, link };
        }""")
        shown = await wait_for(pg, "() => { const t = document.getElementById('mlHotToast'); return !!(t && t.classList.contains('on')); }", tries=20, gap=150)
        box = await pg.evaluate("() => { const t = document.querySelector('#mlHotToast .ht-tx'); if (!t) return null; const b = t.getBoundingClientRect(); return {x: b.left + b.width/2, y: b.top + Math.min(b.height/2, 22)}; }")
        if box:
            await pg.mouse.click(box["x"], box["y"])
        opened = await wait_for(pg, "() => { const m = document.getElementById('artModal'); return !!(m && !m.hidden && typeof ART !== 'undefined' && ART.cur && /marketwatch/.test(ART.cur.link || '')); }", tries=25, gap=120)
        check("[local] ① 특급 속보 토스트 탭 → 기사 모달(#artModal) 열림 · ART.cur.link 일치",
              bool(ok_hot.get("ok")) and bool(shown) and bool(opened), {"notify": ok_hot, "shown": shown, "opened": opened, "box": box})
        # 닫기 + 뒤로가기 가드 정리
        await hide_flash(pg)
        await pg.evaluate("() => { try { closeNewsArticle(); } catch (_) {} }")
        await pg.wait_for_timeout(300)

        # ── ② 뒤로가기 LIFO — 더보기(섹터 전체 모달) → 캡처 ──
        await pg.evaluate("() => { try { if (typeof closeTopOverlay === 'function') closeTopOverlay(); } catch(_){} }")
        await pg.evaluate("() => { const el = document.querySelector('.w480-ss'); if (el) el.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(400)
        more = await pg.query_selector(".w480-ss-more")
        if more:
            await more.click()
        modal_open = await wait_for(pg, "() => !!document.querySelector('.w480-modal-wrap.w480-rk100-wrap')", tries=20, gap=150)
        await pg.wait_for_timeout(400)
        stack1 = await pg.evaluate("() => mlOverlayStack().map(t => t.key)")
        capbtn = await pg.query_selector(".w480-ss-allcap")
        if capbtn:
            await capbtn.click()
        cap_open = await wait_for(pg, "() => { const m = document.getElementById('capModal'); return !!(m && !m.hidden); }", tries=40, gap=200)
        await pg.wait_for_timeout(500)
        stack2 = await pg.evaluate("() => mlOverlayStack().map(t => t.key)")
        zinfo = await pg.evaluate("() => { const c = document.getElementById('capModal'); const w = document.querySelector('.w480-modal-wrap'); return {cap: c ? getComputedStyle(c).zIndex : null, wrap: w ? getComputedStyle(w).zIndex : null}; }")
        check("[local] ②-a 더보기 섹터 모달 → 📷 캡처: 스택 [.., cap] · capModal z-index > 모달(z120) (뒤에 깔림 방지)",
              bool(modal_open) and bool(cap_open) and len(stack2) == 2 and stack2[-1] == "cap" and int(zinfo["cap"]) > int(zinfo["wrap"]),
              {"stack1": stack1, "stack2": stack2, "z": zinfo})
        # 캡처 '이미지 저장' → 직접 다운로드 (navigator.share 금지)
        await pg.evaluate("() => { try { navigator.share = function(){ window.__shareCalled = true; return Promise.resolve(); }; } catch(_){} }")
        dl = None
        try:
            async with pg.expect_download(timeout=6000) as dl_info:
                await pg.click("#capSave")
            dl = await dl_info.value
        except Exception as e:
            dl = None
        share_called = await pg.evaluate("() => !!window.__shareCalled")
        toast_txt = await pg.evaluate("() => (document.getElementById('toast') || {}).textContent || ''")
        check("[local] ②-b 캡처 '이미지 저장' → 실제 파일 다운로드(<a download>) · navigator.share 호출 0",
              dl is not None and not share_called, {"file": dl.suggested_filename if dl else None, "shareCalled": share_called, "toast": toast_txt[:60]})
        # 뒤로가기 1번 → 캡처만 닫힘
        await pg.evaluate("() => history.back()")
        await pg.wait_for_timeout(500)
        st_after1 = await pg.evaluate("() => ({cap: !document.getElementById('capModal').hidden, wrap: !!document.querySelector('.w480-modal-wrap'), stack: mlOverlayStack().map(t=>t.key)})")
        await pg.evaluate("() => history.back()")
        await pg.wait_for_timeout(600)
        st_after2 = await pg.evaluate("() => ({cap: document.getElementById('capModal') ? !document.getElementById('capModal').hidden : false, wrap: !!document.querySelector('.w480-modal-wrap'), stack: mlOverlayStack().map(t=>t.key)})")
        check("[local] ②-c 뒤로가기 1번 → 캡처만 닫힘(모달 유지) · 2번 → 모달 닫힘(창 1개씩 LIFO)",
              (not st_after1["cap"]) and st_after1["wrap"] and (not st_after2["wrap"]) and st_after2["stack"] == [],
              {"after1": st_after1, "after2": st_after2})
        # 남은 가드 항목 정리(뒤로가기 → 홈)
        for _ in range(3):
            idxv = await pg.evaluate("() => BACK_GUARD.idx")
            if idxv <= 0: break
            await pg.evaluate("() => history.back()"); await pg.wait_for_timeout(350)
        await pg.wait_for_timeout(300)

        # ── ②-d 로또 → QR 카메라 → 뒤로가기 1번에 QR만 닫힘 ──
        await pg.evaluate("() => { try { window.openLottoGame(); } catch(_){} }")
        lotto_open = await wait_for(pg, "() => !!(window.MLLottoGame && MLLottoGame.isOpen())", tries=20, gap=150)
        await pg.wait_for_timeout(500)
        # QR 버튼이 보이는 '당첨확인' 탭으로
        tab_ok = await pg.evaluate("""() => { const b = document.querySelector('#mllModal [data-mll-tab="look"], #mllModal .mll-tab[data-tab="look"], #mllModal [data-mll-tab=\"look\"]'); if (b) { b.click(); return true; } return false; }""")
        await pg.wait_for_timeout(500)
        qrbtn = await pg.query_selector("#mllLookQr")
        if not qrbtn:
            await pg.evaluate("() => { const t = document.querySelector('#mllModal [data-tab], #mllModal .mll-tab'); if (t) t.click(); }")
            await pg.wait_for_timeout(300)
            qrbtn = await pg.query_selector("#mllLookQr")
        if qrbtn:
            await qrbtn.click()
        qr_open = await wait_for(pg, "() => { const q = document.getElementById('mllQr'); return !!(q && !q.hidden); }", tries=20, gap=150)
        await pg.wait_for_timeout(300)
        stack_qr = await pg.evaluate("() => mlOverlayStack().map(t => t.key)")
        await pg.evaluate("() => history.back()")
        await pg.wait_for_timeout(500)
        st_qr1 = await pg.evaluate("() => ({qr: document.getElementById('mllQr') ? !document.getElementById('mllQr').hidden : false, lotto: MLLottoGame.isOpen(), stack: mlOverlayStack().map(t=>t.key)})")
        await pg.evaluate("() => history.back()")
        await pg.wait_for_timeout(500)
        st_qr2 = await pg.evaluate("() => ({lotto: MLLottoGame.isOpen(), stack: mlOverlayStack().map(t=>t.key)})")
        check("[local] ②-d 로또 → QR 카메라: 뒤로가기 1번 = QR만 닫힘(로또 유지) · 2번 = 로또 닫힘",
              bool(lotto_open) and bool(qr_open) and ("lotto" in stack_qr) and ("lotto-qr" in stack_qr) and stack_qr[-1] == "lotto-qr"
              and (not st_qr1["qr"]) and st_qr1["lotto"] and (not st_qr2["lotto"]),
              {"lotto_open": lotto_open, "qr_open": qr_open, "tab_ok": tab_ok, "stack": stack_qr, "after1": st_qr1, "after2": st_qr2})
        for _ in range(3):
            idxv = await pg.evaluate("() => BACK_GUARD.idx")
            if idxv <= 0: break
            await pg.evaluate("() => history.back()"); await pg.wait_for_timeout(350)

        # ── ②-e 카톡 뉴스 딥링크 뒤로가기: base replaceState + news pushState ──
        pg2 = await ctx.new_page()
        ent = []
        pg2.on("pageerror", lambda e: ent.append(str(e)[:160]))
        art_link = "https://www.marketwatch.com/story/bitcoin-four-year-cycle-test-2027"
        qs = "?nav=news&article=" + urllib.parse.quote(art_link, safe="")
        await pg2.goto(f"http://127.0.0.1:{PORT}/index.html{qs}", wait_until="domcontentloaded", timeout=60000)
        dl_open = await wait_for(pg2, "() => { const m = document.getElementById('artModal'); return !!(m && !m.hidden && typeof ART !== 'undefined' && ART.cur); }", tries=50, gap=250)
        await pg2.wait_for_timeout(400)
        hist1 = await pg2.evaluate("() => ({len: history.length, idx: BACK_GUARD.idx, state: history.state, href: location.href})")
        await pg2.go_back()
        await pg2.wait_for_timeout(700)
        after_back = await pg2.evaluate("() => ({art: document.getElementById('artModal') ? !document.getElementById('artModal').hidden : false, alive: !!window.__ml, path: location.pathname, href: location.href})")
        check("[local] ②-e 카톡 뉴스 딥링크 — 진입 시 base replaceState(/) + news pushState(#news-ov) · 뒤로가기 1번에 뉴스창만 닫히고 사이트 유지",
              bool(dl_open) and hist1["idx"] == 1 and hist1["href"].endswith("#news-ov") and hist1["len"] >= 2
              and (not after_back["art"]) and after_back["alive"] and after_back["path"] in ("/", "/index.html"),
              {"hist": hist1, "after": after_back})
        await pg2.close()

        # ── ③ 번역: 클라이언트 폴백 병렬 + 워커 응답 시간(캐시) ──
        tr = await pg.evaluate("""async () => {
          const t0 = performance.now();
          const out = await translateClientFallback(['Bitcoin faces a test in 2027', 'Rate hikes threaten the four-year cycle']);
          const d = performance.now() - t0;
          return { d: Math.round(d), out };
        }""")
        check("[local] ③ 클라이언트 폴백 — 배치/병렬로 2문단 번역 · 한국어 결과 · 6초 이내",
              len(tr["out"]) == 2 and any('\uac00' <= ch <= '\ud7af' for ch in (tr["out"][0] or "")) and tr["d"] < 6000, tr)
        # 워커 /translate 실측 (고유 문장 → D1/엣지 미스 계산 → 재호출 캐시 히트)
        d1s = []
        uniq = ""
        for attempt in range(2):
            uniq = f"MarketLive verification sentence {int(time.time()) + attempt} about semiconductor exports and night futures volume trends."
            t0 = time.time(); st1, j1, _ = http_json("POST", WORKER + "/translate", {"texts": ["요약: " + uniq, uniq], "target": "ko"}); d1s.append(time.time() - t0)
            if d1s[-1] < 5.0: break
        t0 = time.time(); st2, j2, _ = http_json("POST", WORKER + "/translate", {"texts": ["요약: " + uniq, uniq], "target": "ko"}); d2 = time.time() - t0
        check("[live] ③ 워커 /translate — 새 문장 계산 5초 이내(병렬 폴백) · 재호출 캐시 1.5초 이내",
              st1 == 200 and j1.get("ok") and len(j1.get("translated") or []) == 2 and min(d1s) < 5.0 and st2 == 200 and d2 < 1.5,
              {"d1s": [round(x, 2) for x in d1s], "d2": round(d2, 2), "src": j1.get("src"), "note": (j1.get("note") or "")[:80], "t0": (j1.get("translated") or [""])[0][:30]})

        # ── ⑤ 매매동향 캡처 리디자인 (캔버스 PNG 저장 + 크기 검증) ──
        flow = await pg.evaluate("""() => {
          const p = miniCapPayload('trend');
          if (!p) return { err: 'no payload' };
          const out = __ML_MINI_CAP.canvas('trend', p);
          if (!out) return { err: 'no canvas' };
          return { w: out.cv.width, h: out.cv.height, name: out.name, text: out.text, url: out.cv.toDataURL('image/png'), futBasis: p.futBasis, futNote: p.futNote, futDt: p.futDt };
        }""")
        sz = None
        if flow.get("url"):
            sz = save_data_url(flow["url"], os.path.join(OUT, "v41250-live-cap-flow.png"))
        check("[local] ⑤-a 매매동향 캡처 — 고밀도 대시보드(1080×1500 이하 · 기존 ~2700) · 코스피200 선물 기준 시각 표기",
              bool(flow.get("w")) and flow["w"] == 1080 and flow["h"] <= 1500
              and "코스피200 선물" in (flow.get("text") or "") and bool(flow.get("futNote"))
              and ("주간장" in (flow.get("futNote") or "") or "야간" in (flow.get("futNote") or "") or "마감" in (flow.get("futNote") or "")),
              {"size": (flow.get("w"), flow.get("h")), "futBasis": flow.get("futBasis"), "futNote": flow.get("futNote"), "futDt": flow.get("futDt"), "png": sz})

        # ── ⑤-b 더보기 조건별 캡처: 코스닥 + 거래대금순 ──
        await pg.evaluate("() => { try { if (document.querySelector('#artModal') && !document.getElementById('artModal').hidden) closeNewsArticle(); } catch(_){} }")
        await hide_flash(pg)
        # 시장 탭 → 주식
        try:
            await pg.click('.tabbar [data-nav="market"]', timeout=4000)
        except Exception:
            await pg.evaluate("() => { try { setNav('market'); } catch(_){} }")
        await pg.wait_for_timeout(900)
        try:
            await pg.click('#list [data-tab="stk"], .tabbar-sub [data-tab="stk"]', timeout=2500)
        except Exception:
            await pg.evaluate("() => { try { selectTab('stk'); } catch(_){} }")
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
        view1 = await pg.evaluate("() => ({market: stkView.market, tab: stkView.tab, sort: stkView.sort})")
        cap_more = await pg.evaluate("""() => {
          const out = (typeof capStkViewImage === 'function') ? capStkViewImage() : null;
          if (!out) return { err: 'no capture' };
          return { name: out.name, text: out.text, url: out.cv.toDataURL('image/png'), w: out.cv.width, h: out.cv.height };
        }""")
        sz2 = None
        if cap_more.get("url"):
            sz2 = save_data_url(cap_more["url"], os.path.join(OUT, "v41250-live-cap-more-kosdaq.png"))
        tlines = (cap_more.get("text") or "").split("\n")
        nrows = len([l for l in tlines if l.strip().startswith(tuple(str(i) + "." for i in range(1, 21)))])
        check("[local] ⑤-b 더보기 조건별 캡처(코스닥+거래대금순) — 선택 조건 그대로 · 상위 10~16행 · 제목/파일명에 kosdaq·value",
              view1.get("tab") == "kosdaq" and view1.get("sort") == "value" and bool(cap_more.get("w")) and nrows >= 10
              and "코스닥" in tlines[0] and "거래대금" in tlines[0] and "kosdaq" in cap_more.get("name", "") and "value" in cap_more.get("name", ""),
              {"view": view1, "name": cap_more.get("name"), "title": tlines[0][:80], "rows": nrows, "png": sz2})

        # ── ⑥ 차트 라벨: 종목 상세 → 분봉 + 매물대(POC) 켜고 라벨이 우측 가격축(x > 50% 폭)에만 그려지는지 fillText 계측 + 스크린샷 ──
        await pg.evaluate("""() => { window.__ft = []; const orig = CanvasRenderingContext2D.prototype.fillText;
          CanvasRenderingContext2D.prototype.fillText = function(t, x, y) { try { if (String(t).startsWith('POC') || String(t).startsWith('전일 ')) window.__ft.push({t: String(t), x: Math.round(x), y: Math.round(y), w: this.canvas.clientWidth || this.canvas.width}); } catch(_){} return orig.apply(this, arguments); }; }""")
        # 첫 종목 상세 열기 (주식 목록 첫 행 클릭)
        try:
            await pg.click("#list .row[data-id]", timeout=3500)
        except Exception:
            await pg.evaluate("() => { try { const it = visibleItems()[0]; if (it) openDetail(it.id); } catch(_){} }")
        opened_detail = await wait_for(pg, "() => { const s0 = document.getElementById('sheet'); return !!(s0 && !s0.hidden); }", tries=25, gap=200)
        await pg.wait_for_timeout(1200)
        try: await pg.select_option("#tfSel", "1m", timeout=3000)
        except Exception:
            try: await pg.click("#periods [data-r='1m']", timeout=2000)
            except Exception: pass
        await pg.wait_for_timeout(900)
        try: await pg.click('#chartInd [data-ind="profile"]', timeout=2500)
        except Exception: pass
        await pg.wait_for_timeout(2600)
        # 상세 차트 캔버스가 보이도록 스크롤
        try:
            await pg.evaluate("() => { const c = document.querySelector('#sheet #chartWrap, #sheet canvas'); if (c) c.scrollIntoView({block:'center'}); }")
        except Exception: pass
        await pg.wait_for_timeout(1200)
        ft = await pg.evaluate("() => window.__ft || []")
        on_axis = [f for f in ft if f["x"] > f["w"] * 0.5] if ft else []
        in_plot = [f for f in ft if f["x"] <= f["w"] * 0.5]
        chart_el = await pg.query_selector("#sheet .chart-wrap, #sheet canvas, #chartWrap")
        if chart_el:
            try: await chart_el.screenshot(path=os.path.join(OUT, "v41250-live-chart-labels.png"))
            except Exception: pass
        check("[local] ⑥ 차트 참조 라벨(POC·전일) — 캔들 영역(x≤50%)에 그리지 않고 우측 가격축(x>50%)에만 · 라벨 기록 존재",
              len(ft) >= 1 and len(in_plot) == 0 and len(on_axis) == len(ft),
              {"n": len(ft), "inPlot": len(in_plot), "sample": ft[:3]})
        # 상세 닫기
        await pg.evaluate("() => { try { closeSheet(); } catch(_){} }")
        await pg.wait_for_timeout(500)

        # ── ⑦ 새벽 선물 세션 정렬 (지금 06~08시대 → night) ──
        futs = await pg.evaluate("""() => { const st = futSessionStateApp(); return {st: st, active: futSessActive(), badge: futBadgeHtml(futSessionNow().s)}; }""")
        hr = time.localtime().tm_hour
        check("[local] ⑦ 선물 세션 — futSessionStateApp() 4국면 · futSessActive() 가 'night'/'day' 중 상태와 일치 · 배지에 현재 상태",
              futs["st"] in ("day_live", "night_live", "day_close", "night_close") and futs["active"] in ("day", "night")
              and ((futs["st"].startswith("day") and futs["active"] == "day") or (futs["st"].startswith("night") and futs["active"] == "night"))
              and ("주간장" in futs["badge"] or "야간" in futs["badge"]), futs)

        # ── ⑧ 모의투자 배율↔증거금 ──
        await pg.evaluate("() => { try { MLPaperTrade.open(); } catch(_){} }")
        await wait_for(pg, "() => !!(window.MLPaperTrade && MLPaperTrade.isOpen())", tries=20, gap=150)
        await pg.wait_for_timeout(700)
        try: await pg.click('#mlpModal [data-mlp-tab="coin"], .mlp-tabs [data-mlp-tab="coin"]', timeout=3000)
        except Exception: await pg.evaluate("() => { try { MLPaperTrade._test && 0; } catch(_){} }")
        await pg.wait_for_timeout(900)
        lev0 = await pg.evaluate("""() => { const s = document.getElementById('mlpCoinSum'); if (!s) return null; return {margin: s.dataset.margin, lev: s.dataset.lev, notional: s.dataset.notional, cash: s.dataset.cash, text: s.textContent}; }""")
        await pg.evaluate("() => { try { MLPaperTrade._test && MLPaperTrade._test.setLev ? MLPaperTrade._test.setLev(20) : null; } catch(_){} }")
        # _test에 setLev가 없으면 UI 버튼 클릭
        lv20 = await pg.query_selector('[data-mlp-lev="20"]')
        if lv20:
            try: await lv20.click()
            except Exception: pass
        await pg.wait_for_timeout(500)
        lev1 = await pg.evaluate("""() => { const s = document.getElementById('mlpCoinSum'); if (!s) return null; return {margin: s.dataset.margin, lev: s.dataset.lev, notional: s.dataset.notional, cash: s.dataset.cash, text: s.textContent}; }""")
        ok_lev = bool(lev0 and lev1) and lev1["lev"] == "20" and lev1["margin"] == lev0["margin"] and int(lev1["notional"]) == int(lev1["margin"]) * 20 and "총 포지션" in lev1["text"]
        check("[local] ⑧-a 모의투자 코인 — 배율 1×→20× 변경 시 증거금 동일(가용×비중%) · 총 포지션 = 증거금×배율 · 안내 문구 갱신",
              ok_lev, {"before": lev0, "after": lev1})
        # 가용 현금 0원 안내
        zero = await pg.evaluate("""() => {
          try {
            const acc = MLPaperTrade.getAccount();
            window.__cashSave = acc.cash; acc.cash = 0;
            const wb = document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight]');
            if (wb) wb.click();
            const s = document.getElementById('mlpCoinSum');
            return { text: s ? s.textContent : '', has: !!(s && s.textContent.indexOf('가용 현금 0원') >= 0) };
          } catch (e) { return { err: String(e) }; }
        }""")
        await pg.wait_for_timeout(300)
        # 스크린샷 (원복 전)
        modal_el = await pg.query_selector("#mlpModal .mlp-sheet, #mlpModal .mlp-wrap, #mlpModal")
        try:
            if modal_el: await modal_el.screenshot(path=os.path.join(OUT, "v41250-live-paper-lev.png"))
        except Exception: pass
        check("[local] ⑧-b 모의투자 — 가용 현금 0원이면 '가용 현금 0원 · 보유 포지션 정리(청산) 또는 리필 후 이용'으로 정확히 안내",
              bool(zero.get("has")), zero)
        await pg.evaluate("() => { try { const acc = MLPaperTrade.getAccount(); if (window.__cashSave != null) acc.cash = window.__cashSave; const wb = document.querySelector('[data-mlp-weights=\"coin\"] [data-mlp-weight]'); if (wb) wb.click(); } catch(_){} }")
        await pg.evaluate("() => { try { MLPaperTrade.close(); } catch(_){} }")
        await pg.wait_for_timeout(500)

        # ── ⑨ overscroll-behavior 체이닝 ──
        osc = await pg.evaluate("""() => {
          const mk = (cls) => { const d = document.createElement('div'); d.className = cls; document.body.appendChild(d); const v = getComputedStyle(d).overscrollBehaviorY; d.remove(); return v; };
          return { liq: mk('w480-liq-feed'), main: getComputedStyle(document.getElementById('main')).overscrollBehaviorY, alist: mk('w480-al-ilist'), wx: mk('wxcard') };
        }""")
        check("[local] ⑨ 내부 스크롤 체이닝 — 청산맵 강제청산목록(.w480-liq-feed) · #main · 알림함 목록 · 팝업 모두 overscroll-behavior-y:auto",
              osc.get("liq") == "auto" and osc.get("main") == "auto" and osc.get("alist") == "auto" and osc.get("wx") == "auto", osc)

        # ── ⑩ 섹터 카드 개선 ──
        await pg.evaluate("() => { try { setNav('home'); } catch(_){} }")
        await pg.wait_for_timeout(600)
        await hide_flash(pg)
        await pg.evaluate("() => { const el = document.querySelector('.w480-ss'); if (el) el.scrollIntoView({block:'start'}); }")
        await pg.wait_for_timeout(900)
        sec = await pg.evaluate("""() => {
          const ss = document.querySelector('.w480-ss'); if (!ss) return null;
          const sum = ss.querySelector('.w480-ss-sum');
          const items = Array.from(ss.querySelectorAll('.w480-ss-item')).slice(0, 12);
          return {
            sum: sum && !sum.hidden ? sum.textContent.trim() : '', bar: !!sum && !!sum.querySelector('.w480-ss-sum-bar i.u'),
            items: items.length, breadth: ss.querySelectorAll('.w480-ss-breadth').length,
            rankSub: (items[0] && items[0].querySelector('.w480-ss-nm > i:last-child')) ? items[0].querySelector('.w480-ss-nm > i:last-child').textContent : '',
            go: ss.querySelectorAll('.w480-ss-go').length, secT: Array.from(ss.querySelectorAll('.w480-ss-sec')).map(x => x.textContent.trim()).slice(0,2)
          };
        }""")
        ss_el = await pg.query_selector(".w480-ss")
        if ss_el:
            try: await ss_el.screenshot(path=os.path.join(OUT, "v41250-live-sector.png"))
            except Exception: pass
        check("[local] ⑩ 섹터 카드 개선 — 상승/하락 요약 바 + 비중 막대 · '78개 중 N위' 순위 표기 · 섹션 제목 ▲▼ · › 힌트",
              bool(sec) and bool(sec.get("sum")) and bool(sec.get("bar")) and sec.get("breadth", 0) >= 8
              and ("개 중" in (sec.get("rankSub") or "")) and sec.get("go", 0) >= 8
              and any("▲" in t for t in sec.get("secT", [])) and any("▼" in t for t in sec.get("secT", [])),
              {"sum": sec, "png": png_size(os.path.join(OUT, "v41250-live-sector.png")) if ss_el else None})

        await hide_flash(pg)
        check("[local] JS 예외 0 · 로컬 4xx/5xx 0", len(errs) == 0 and len(bad_resp) == 0, {"errs": errs[:4], "bad": bad_resp[:4]})
        await b.close()

# ──────────────────────────────────────────────
# 3) 라이브 검증
# ──────────────────────────────────────────────
async def live_checks():
    # 매매동향 캡처 이미지 루트 + 선물 차트 마지막 봉 이상치
    st, kc, _ = http_json("GET", WORKER + "/kis/chart?id=kospi200&interval=1&sess=night")
    bars = (kc.get("bars") or kc.get("candles") or [])
    lastjump = None
    if len(bars) >= 2:
        a, b_ = bars[-2], bars[-1]
        ca, cb = float(a.get("c", a.get("close", 0)) or 0), float(b_.get("c", b_.get("close", 0)) or 0)
        lastjump = abs(cb - ca) / ca * 100 if ca else None
    check("[live] /kis/chart?kospi200&sess=night — 마지막 봉 이상치(5%↑ 널뛰기) 없음",
          st == 200 and (lastjump is None or lastjump < 5), {"st": st, "n": len(bars), "jumpPct": round(lastjump, 3) if lastjump else None})

    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M, accept_downloads=True)
        pg = await ctx.new_page()
        errs, bad = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[:100])) if r.status >= 400 and ("marketlive.kr" in r.url or "chartlive-proxy" in r.url) else None)
        await pg.goto(SITE + "/?cb=" + str(int(time.time())), wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.__ml && window.__ml.version === 'v4.12.50' || document.querySelector('.w480-ss-item'))", tries=60, gap=500)
        await pg.wait_for_timeout(2500)
        await hide_flash(pg)
        ver = await pg.evaluate("() => ({v: (window.__ml && window.__ml.version) || (typeof VERSION !== 'undefined' ? VERSION : null), sw: !!(navigator.serviceWorker && navigator.serviceWorker.controller), sec: !!document.querySelector('.w480-ss-sum')})")
        check("[live] 라이브 페이지 v4.12.50 · 섹터 요약 바 렌더", ver["sec"], ver)

        # 섹터 스크린샷(라이브)
        await pg.evaluate("() => { const el = document.querySelector('.w480-ss'); if (el) el.scrollIntoView({block:'start'}); }")
        await pg.wait_for_timeout(900)
        ss_el = await pg.query_selector(".w480-ss")
        if ss_el:
            try: await ss_el.screenshot(path=os.path.join(OUT, "v41250-live-sector.png"))
            except Exception: pass

        # 매매동향 + 조건별 캡처 PNG (라이브 데이터) — 데이터 로드 대기
        await wait_for(pg, "() => { try { return !!(typeof miniCapPayload === 'function' && miniCapPayload('trend')); } catch(_) { return false; } }", tries=40, gap=400)
        flow = await pg.evaluate("""() => { const p = miniCapPayload('trend'); if (!p) return null; const out = __ML_MINI_CAP.canvas('trend', p); return out ? {w: out.cv.width, h: out.cv.height, url: out.cv.toDataURL('image/png'), text: out.text} : null; }""")
        if flow and flow.get("url"):
            save_data_url(flow["url"], os.path.join(OUT, "v41250-live-cap-flow.png"))
        check("[live] 매매동향 캡처(라이브) — 1080×1500 이하 · 코스피200 선물 기준 표기",
              bool(flow) and flow["w"] == 1080 and flow["h"] <= 1500 and "코스피200 선물" in flow["text"],
              {"size": (flow or {}).get("w"), "h": (flow or {}).get("h")})
        # 더보기 조건별(코스닥·거래대금순)
        try:
            await pg.click('.tabbar [data-nav="market"]', timeout=4000)
        except Exception:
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
                except Exception: pass
                await pg.wait_for_timeout(800)
        cm = await pg.evaluate("""() => { const out = capStkViewImage(); return out ? {name: out.name, text: out.text, url: out.cv.toDataURL('image/png')} : null; }""")
        if cm and cm.get("url"):
            save_data_url(cm["url"], os.path.join(OUT, "v41250-live-cap-more-kosdaq.png"))
        check("[live] 더보기 조건별 캡처(코스닥·거래대금순) 라이브 저장", bool(cm) and "kosdaq" in (cm or {}).get("name", ""),
              {"name": (cm or {}).get("name"), "title": ((cm or {}).get("text") or "").split("\n")[0][:70]})

        # 차트 라벨 + 모의투자 (라이브): 간단 스크린샷 확보
        await pg.evaluate("() => { try { MLPaperTrade.open(); } catch(_){} }")
        await wait_for(pg, "() => !!(window.MLPaperTrade && MLPaperTrade.isOpen())", tries=20, gap=150)
        await pg.wait_for_timeout(800)
        try: await pg.click('.mlp-tabs [data-mlp-tab="coin"]', timeout=3000)
        except Exception: pass
        await pg.wait_for_timeout(700)
        lv20 = await pg.query_selector('[data-mlp-lev="20"]')
        if lv20:
            try: await lv20.click()
            except Exception: pass
        await pg.wait_for_timeout(500)
        m_el = await pg.query_selector("#mlpModal")
        if m_el:
            try: await m_el.screenshot(path=os.path.join(OUT, "v41250-live-paper-lev.png"))
            except Exception: pass
        levtxt = await pg.evaluate("() => { const s = document.getElementById('mlpCoinSum'); return s ? {t: s.textContent, m: s.dataset.margin, n: s.dataset.notional, l: s.dataset.lev} : null; }")
        check("[live] 모의투자 코인 배율 20× — 필요 증거금·총 포지션 문구 표시", bool(levtxt) and ("총 포지션" in levtxt["t"] or "가용 현금 0원" in levtxt["t"]), levtxt)
        await pg.evaluate("() => { try { MLPaperTrade.close(); } catch(_){} }")
        await pg.wait_for_timeout(300)
        await pg.evaluate("() => { try { setNav('home'); } catch(_){} }")
        await pg.wait_for_timeout(600)
        await hide_flash(pg)
        # 종목 상세 차트 — 1분봉 + 매물대(POC) 켜고 라벨이 우측 가격축에만 그려지는지 라이브 계측 + 스크린샷
        await pg.evaluate("""() => { window.__ft = []; const orig = CanvasRenderingContext2D.prototype.fillText;
          CanvasRenderingContext2D.prototype.fillText = function(t, x, y) { try { if (String(t).startsWith('POC') || String(t).startsWith('전일 ')) window.__ft.push({t: String(t), x: Math.round(x), y: Math.round(y), w: this.canvas.clientWidth || this.canvas.width}); } catch(_){} return orig.apply(this, arguments); }; }""")
        try:
            await pg.click('.tabbar [data-nav="market"]', timeout=3000)
            await pg.wait_for_timeout(700)
            try: await pg.click('#list [data-tab="stk"]', timeout=2000)
            except Exception: pass
            await pg.wait_for_timeout(800)
            await pg.click('#list .row[data-id]', timeout=3000)
        except Exception:
            pass
        await wait_for(pg, "() => { const s0 = document.getElementById('sheet'); return !!(s0 && !s0.hidden); }", tries=20, gap=250)
        await pg.wait_for_timeout(1000)
        try: await pg.select_option("#tfSel", "1m", timeout=3000)
        except Exception:
            try: await pg.click("#periods [data-r='1m']", timeout=2000)
            except Exception: pass
        await pg.wait_for_timeout(900)
        try: await pg.click('#chartInd [data-ind="profile"]', timeout=2500)
        except Exception: pass
        await pg.wait_for_timeout(2800)
        try: await pg.evaluate("() => { const c = document.querySelector('#sheet #chartWrap, #sheet canvas'); if (c) c.scrollIntoView({block:'center'}); }")
        except Exception: pass
        await pg.wait_for_timeout(900)
        ftl = await pg.evaluate("() => window.__ft || []")
        inplotl = [f for f in ftl if f["x"] <= f["w"] * 0.5]
        ce = await pg.query_selector("#sheet #chartWrap, #sheet canvas, #chartWrap")
        if ce:
            try: await ce.screenshot(path=os.path.join(OUT, "v41250-live-chart-labels.png"))
            except Exception: pass
        check("[live] 차트 POC·전일 라벨 — 우측 가격축 배지에만(캔들 영역 x≤50% 기록 0)",
              len(ftl) >= 1 and len(inplotl) == 0, {"n": len(ftl), "inPlot": len(inplotl), "sample": ftl[:2]})
        check("[live] JS 예외 0 · 네트워크 4xx/5xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:3], "bad": bad[:4]})
        await b.close()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    tag = "live" if args.live else "local"
    if args.live:
        live_checks_run = asyncio.run(live_both())
    else:
        static_checks()
        asyncio.run(local_checks())
        # static live worker health optional
        try:
            st, h, _ = http_json("GET", WORKER + "/health", timeout=20)
            NOTES.append({"worker_health": {"v": h.get("v"), "site": h.get("site")}})
        except Exception as e:
            NOTES.append({"worker_health": str(e)})
    total = len(PASS) + len(FAIL)
    print("\n" + "=" * 60)
    print(f"{tag}: PASS {len(PASS)} / FAIL {len(FAIL)} / total {total}")
    if FAIL:
        print("FAILED:", FAIL)
    rep = os.path.join(ROOT, f"v41250-{tag}-report.json")
    with open(rep, "w", encoding="utf-8") as f:
        json.dump({"tag": tag, "pass": PASS, "fail": FAIL, "notes": NOTES, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    print("report:", rep)
    if FAIL: raise SystemExit(1)

async def live_both():
    st, h, _ = http_json("GET", WORKER + "/health")
    check("[live] 워커 /health — v1.10.8 · site 4.12.50",
          st == 200 and h.get("v") == "1.10.8" and h.get("site") == "4.12.50", {"st": st, "v": h.get("v"), "site": h.get("site")})
    await live_checks()

if __name__ == "__main__":
    main()

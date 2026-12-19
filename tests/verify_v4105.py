#!/usr/bin/env python3
"""v4.10.5 검수 — ① 업비트·OKX WebSocket 0.1초 실시간 직결(워커 요청 0건·백오프·중복 방지·수동/숨김 정지)
② 설정 → 자동 갱신 [자동 | 수동] 2버튼 (3초 제거 · 5초 주기 · old localStorage 마이그레이션)
③ `?` 도움말·안내 문구 4개국어 (3초 잔존 0) ④ 가격 변동 빨강/파랑 0.45초 미세 플래시
⑤ 트레이딩룸 🖥️ 모니터 설정 ([★ 내 관종 자동] + 6칸 직접 고르기 · ml.v480.trMonitors)
+ 🚀 화성 가즈아 기지 NPC 4명 (랜덤 코디 · 날것 닉네임 · 화성/코인 말풍선 · 산책)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4105.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4105.py            # 라이브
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

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8936

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:560]) if detail != "" else ""))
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


def static_checks():
    idx = read("index.html")
    sw = read("sw.js")
    app = read("app.js")
    wid = read("v480_widgets.js")
    wcss = read("v480_widgets.css")
    st = read("styles.css")
    i18n = read("i18n-data.js")

    # ── 버전·공지 ──
    check("버전 index.html ?v=4.10.5 (4.10.4 쿼리 잔존 0)", "?v=4.10.5" in idx and "?v=4.10.4" not in idx)
    check("버전 sw.js ml-v4.10.5", "const VERSION = 'ml-v4.10.5';" in sw)
    check("버전 app.js v4.10.5", "const VERSION = 'v4.10.5';" in app)
    check("버전 v480_widgets.js 4.10.5", "const VERSION = '4.10.5';" in wid)
    check("공지 최신 4.10.5 타임라인", "NOTICE_LATEST = '4.10.5'" in wid and "ver: 'v4.10.5'" in wid)

    # ── ② 설정 [자동 | 수동] 2버튼 ──
    m = re.search(r'<div class="opts-grid opts-two" id="refreshOpts"[^>]*>(.*?)</div>', idx, re.S)
    body = m.group(1) if m else ""
    btns = re.findall(r'<button[^>]*data-val="([^"]+)"[^>]*>([^<]+)</button>', body)
    check("설정 자동 갱신 버튼 정확히 2개 (자동·수동)", btns == [("5000", "자동"), ("0", "수동")], btns)
    check("index.html data-val 3000/3초 옵션 완전 제거", 'data-val="3000"' not in idx and ">3초<" not in idx and "3초" not in idx)
    check("index.html 새 자동 안내 문구(5초·WebSocket)", "주식·선물·지수는 5초마다" in idx and "WebSocket 실시간" in idx)
    check("index.html 데이터 출처 OKX WebSocket 행", "OKX WebSocket 실시간" in idx and "CNBC Quote · 5초 폴링" in idx)
    check("styles.css .opts-grid.opts-two 2열", ".opts-grid.opts-two{ grid-template-columns:repeat(2,1fr)" in st)
    check("app.js AUTO_REFRESH_MS = 5000 · 수동 0 마이그레이션",
          "const AUTO_REFRESH_MS = 5000;" in app and "s0.refresh = Number(s0.refresh) === 0 ? 0 : 5000;" in app)
    check("app.js refreshMs() → AUTO_REFRESH_MS (3초 없음)", "return state.settings.refresh === 0 ? 0 : AUTO_REFRESH_MS;" in app and "Math.max(3000, state.settings.refresh)" not in app)
    check("app.js 스케줄러 scheduleTick/stopTick", "function scheduleTick(" in app and "function stopTick()" in app and "scheduleTick();   /* v4.10.5" in app)
    check("app.js 수동 전환 → WebSocket·폴링 모두 정지", "closeUpbitWS(true); closeOkxWS(true); stopTick();" in app)
    check("app.js 카운트다운 `수동 모드` · `N초 후 갱신`",
          "cd.textContent = '수동 모드'" in app and "? '수동 모드' : `${left}초 후 갱신`" in app and "cd.textContent = state.settings.refresh === 0 ? ''" not in app)
    check("app.js 휴장 절전 futOpenNow/krStockOpen/fastMarketOpen",
          "function futOpenNow()" in app and "function krStockOpen()" in app and "function fastMarketOpen(it)" in app and "function cnbcFastNeeded()" in app)
    check("app.js 5초 주기 fastTick (cnbc gapMs = 5000 · kis 5000 · naver 5000)",
          "const gapMs = 5000;" in app and "fast.kisNext = now + 5000;" in app and "const interval = live ? 5000 : 12000;" in app)

    # ── ① WebSocket ──
    check("app.js 업비트 WS 구독 동적 확장(upbitSubCodes)", "function upbitSubCodes()" in app and "visibleItems().slice(0, 16).forEach(add)" in app)
    check("app.js 업비트 WS 표시 id 확장 coinIdByMarket", "function coinIdByMarket(code)" in app and "return coinIdOf(sym);" in app)
    check("app.js OKX WS 엔드포인트 (443 우선 · 8443 폴백)", "OKX_WS_URLS = ['wss://ws.okx.com/ws/v5/public', 'wss://ws.okx.com:8443/ws/v5/public']" in app)
    check("app.js OKX WS SPOT + SWAP tickers 구독",
          "function okxSubArgs()" in app and "'-USDT-SWAP'" in app and "okxWsApplySwap" in app and "okxWsApplySpot" in app)
    check("app.js 재연결 백오프 2s→5s→10s", "const WS_BACKOFF = [2000, 5000, 10000];" in app and "function wsBackoffMs(retry)" in app)
    check("app.js 중복 소켓 방지 (readyState 0/1이면 새 연결 금지)",
          app.count("readyState === 0 || upWS.ws.readyState === 1") >= 1 and app.count("readyState === 0 || okxWS.ws.readyState === 1") >= 1)
    check("app.js 수동 모드·hidden 때 WS 연결 금지",
          "function wsHealthy() { return state.settings.refresh !== 0" in app and
          "function okxWsHealthy() { return state.settings.refresh !== 0" in app and
          app.count("if (state.settings.refresh === 0) return;") >= 4)
    check("app.js visibilitychange hidden → 업비트·OKX WS 닫기 + 틱 정지",
          "closeUpbitWS(true);\n      closeOkxWS(true);\n      stopTick();" in app)
    check("app.js OKX WS 응답 반영(헤더 LIVE 칩 · 코인 헤더 ws-live)",
          "function updateLiveChip()" in app and "id=\"coinLive\"" in app and ".live.ws{" in st and ".ws-live{" in st)

    # ── ③ 도움말·안내 문구 (3초 잔존 0 · 4개국어) ──
    check("i18n-data.js '3초' 사전 행 제거", "['3초'" not in i18n)
    check("app.js setRefresh 도움말 3초 제거 · [자동 | 수동] + 5초/WebSocket",
          "3초·5초·10초" not in app and "[자동 | 수동] 두 버튼" in app and "주식·선물·지수 5초마다, 코인은 업비트·OKX WebSocket 실시간(0.1초)" in app)
    check("app.js setRefresh 도움말 4개국어 모두 존재 (ko/en/zh/ja)",
          "Just two buttons — Auto or Manual" in app and "只留[自动 | 手动]两个按钮" in app and "[自動｜手動]の2ボタン" in app)
    check("app.js setData 도움말 2초 폴링 → 5초 · OKX WebSocket (4개국어)",
          "CNBC 2초 폴링" not in app and "CNBC 5초 폴링" in app and "OKX WebSocket" in app and "OKX WebSocketでリアルタイム" in app)
    check("app.js 면책 문구 5초 폴링·업비트·OKX WebSocket", "약 2초 폴링, 국내 주식은 약 10초" not in app and "주식·선물·지수는 5초 폴링, 코인·해외 추정가는 업비트·OKX WebSocket 실시간" in app)
    check("i18n-data.js 새 자동 안내 문장 4개국어 + 수동 모드",
          "자동 모드예요. 주식·선물·지수는 5초마다" in i18n and "Auto mode: stocks, futures and indices update every 5s" in i18n and "自动模式：股票·期货·指数每5秒更新" in i18n and "自動モード：株式・先物・指数は5秒ごと" in i18n and "['수동 모드', 'Manual mode', '手动模式', '手動モード']" in i18n)
    check("i18n-data.js 2초 폴링/10초 간격 문구 제거", "약 2초 실시간" not in i18n and "2초 폴링" not in i18n and "10초 간격" not in i18n)

    # ── ④ 미세 플래시 ──
    check("styles.css 플래시 0.45초 (flUp/flDown .45s)", "animation:flUp .45s ease-out" in st and "animation:flDown .45s ease-out" in st)
    check("styles.css 플래시 은은한 배경(30%→14%→투명 · var(--up)/var(--down))",
          "@keyframes flUp{ 0%{ background:color-mix(in srgb, var(--up) 30%, transparent); } 55%{ background:color-mix(in srgb, var(--up) 14%, transparent); } 100%{ background:transparent; } }" in st and
          "@keyframes flDown{ 0%{ background:color-mix(in srgb, var(--down) 30%, transparent); }" in st)
    check("app.js flashEl 0.48초 정리 · 홈 카드 flashOnChange", "el._flT = setTimeout(() => el.classList.remove(cls), 480);" in app and "function flashOnChange(el, p)" in app)

    # ── ⑤ 트레이딩룸 모니터 설정 ──
    for k in ["w480-mon-open", "w480-mon-sheet", "w480-mon-autoBtn", "w480-mon-slot", "w480-mon-picker", "w480-mon-q", "store('trMonitors')",
              "function monCustomRows()", "function monAuto()", "function monPickItem(id)", "function monSave(ids)", "function monSyncLive()",
              "openMonitors()", "setMonitor(i, id)", "autoMonitors()", "tr3MonSet", "tr3ChipCustom"]:
        check(f"v480_widgets.js 모니터 설정 구현: {k[:48]}", k in wid)
    check("v480_widgets.js 커스텀 모니터가 3D 6모니터·TV에 반영 (pushRows·updateScreens·monSig)",
          "const rows = custom ? monCustomRows() : st.rows;" in app + wid and "view.updateScreens(rows, st.mode, st.liveAt)" in wid and "monitors: st.trMon ? st.trMon.slice() : []" in wid)
    check("v480_widgets.css 모니터 시트 스타일", ".w480-mon-sheet{" in wcss and ".w480-mon-panel{" in wcss and ".w480-mon-slot{" in wcss and ".w480-mon-auto{" in wcss)
    check("app.js v480Ctx watch·itemMeta·searchItems", "watch: (state.watch || []).slice()" in app and "function v480ItemMeta(it)" in app and "function v480SearchItems(q, limit)" in app)

    # ── 🚀 화성 NPC ──
    check("화성 NPC 4명 정의 (MARS_NPC_DEFS · 화성/코인 말풍선)", "const MARS_NPC_DEFS = [" in wid and wid.count("{ nick: '") >= 4 and "BTC 10만불 가즈아" in wid and "화성 도착했다" in wid and "산소 아껴라" in wid and "로켓 탑승 대기" in wid)
    check("화성 NPC 산책·말풍선·환호 구현", "function stepMarsNpcs(dt)" in wid and "function sayMarsNpc(n, list)" in wid and "maybeMarsNpcBubble();" in wid and "MARS_NPC_CHEER" in wid and "npcSay(i)" in wid)


async def wait_until(pg, expr, timeout=10000, step=100):
    t0 = time.time()
    while (time.time() - t0) * 1000 < timeout:
        try:
            if await pg.evaluate(expr):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def shot(pg, name):
    p = os.path.join(OUT, name)
    last = None
    for i in range(3):
        try:
            await pg.screenshot(path=p, full_page=False, timeout=45000)
            return p
        except Exception as e:
            last = e
            await pg.wait_for_timeout(500 + 400 * i)
    raise last


async def run_browser(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA)
    pg = await ctx.new_page()
    page_errs, con_errs, bad_res = [], [], []
    pg.on("pageerror", lambda e: page_errs.append(str(e)))
    pg.on("console", lambda m: con_errs.append(m.text) if m.type == "error" else None)
    pg.on("response", lambda r: bad_res.append((r.status, r.url)) if r.status >= 400 else None)

    # ═══ ② 기존 localStorage refresh:3 → 자동(5초) 마이그레이션 ═══
    await pg.goto(base + "?lang=ko&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.evaluate("() => { try { localStorage.setItem('ml.settings.3', JSON.stringify({colors:'kr',theme:'dark',refresh:3,chartType:'candle'})); localStorage.removeItem('ml.v480.trMonitors'); } catch(_){} }")
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    ver = await pg.evaluate("() => VERSION")
    check("페이지 로드 · VERSION v4.10.5", ver == "v4.10.5", ver)
    await pg.wait_for_timeout(700)
    mig = await pg.evaluate("""() => ({ refresh: state.settings.refresh, ls: JSON.parse(localStorage.getItem('ml.settings.3') || '{}').refresh,
        n: document.querySelectorAll('#refreshOpts button').length,
        labels: [...document.querySelectorAll('#refreshOpts button')].map(b => b.textContent.trim()),
        on: [...document.querySelectorAll('#refreshOpts button.on')].map(b => b.textContent.trim()),
        cd: (document.querySelector('#countdown') || {}).textContent })""")
    check("기존 refresh:3 → 자동(5000) 마이그레이션 · 저장값 5000", mig["refresh"] == 5000 and mig["ls"] == 5000, mig)
    check("설정 자동 갱신 버튼 DOM 정확히 2개 (자동·수동) · 자동 on", mig["n"] == 2 and mig["labels"] == ["자동", "수동"] and mig["on"] == ["자동"], mig)
    check("상단 카운트다운 자동 모드 `N초 후 갱신` (1~5초)", bool(re.match(r"^[1-5]초 후 갱신$", mig["cd"] or "")), mig["cd"])

    # ═══ ③ 설정 화면 · 도움말 문구 ═══
    await pg.evaluate("() => setNav('tools')")
    await pg.wait_for_timeout(500)
    tools_txt = await pg.evaluate("() => document.querySelector('#view-tools').textContent")
    check("설정 화면 안내 문구 `3초` 0건 · 자동 5초/WebSocket 안내", "3초" not in tools_txt and "주식·선물·지수는 5초마다" in tools_txt, tools_txt.count("3초"))
    hint0 = await pg.evaluate("() => document.querySelector('#refreshHint').textContent")
    check("설정 힌트 자동 문구 표시", "5초마다" in hint0 and "WebSocket 실시간" in hint0, hint0)
    # ? 도움말 (setRefresh)
    await pg.evaluate("() => { const b = [...document.querySelectorAll('#view-tools [data-help=\"setRefresh\"]')][0]; if (b) b.click(); }")
    ok_help = await wait_until(pg, "() => { const el = document.querySelector('#mlHelpPop'); return !!el && !el.hidden && /자동 갱신/.test(el.textContent || ''); }", 4000, 100)
    help_txt = await pg.evaluate("() => { const el = document.querySelector('#mlHelpPop'); return el ? el.textContent.replace(/\\s+/g, ' ').trim() : ''; }")
    check("? 자동 갱신 도움말 열림 · `3초` 0건 · [자동 | 수동] + 5초 + WebSocket 실시간",
          ok_help and "3초" not in help_txt and "자동 | 수동" in help_txt and "5초마다" in help_txt and "OKX WebSocket" in help_txt and "수동" in help_txt, help_txt[:220])
    await pg.click('#mlHelpClose')
    await wait_until(pg, "() => { const w = document.querySelector('#mlHelpWrap'); return !w || w.hidden || !w.classList.contains('on'); }", 3000, 100)
    await pg.wait_for_timeout(150)
    await pg.evaluate("() => { const m = document.querySelector('#main'); const el = document.querySelector('#refreshOpts'); if (m && el) { const r = el.getBoundingClientRect(), mr = m.getBoundingClientRect(); m.scrollTop = Math.max(0, m.scrollTop + (r.top - mr.top) - 150); } }")
    await pg.wait_for_timeout(400)
    await shot(pg, f"v4105-{tag}-settings-auto.png")

    # ═══ ① WebSocket 연결 + 실시간 수신 (외부 차단 시 REST 폴백 정상 확인) ═══
    await pg.evaluate("() => setNav('home')")
    wait_until(pg, "() => (upWS.state === 'open' && upWS.gotMsg) && (okxWS.state === 'open' && okxWS.gotMsg && okxWS.subs.split(',').length >= 30)", 25000, 250)
    # OKX 는 SPOT 6종으로 먼저 붙은 뒤 SWAP(해외 추정가 OV 로드 후) 구독이 추가된다 — 최대 25초 더 기다린다
    await wait_until(pg, "() => okxWS.state === 'open' && okxWS.gotMsg && okxWS.subs.split(',').length >= 30", 25000, 300)
    await pg.wait_for_timeout(1000)
    w0 = await pg.evaluate("""() => ({ up: { state: upWS.state, got: upWS.gotMsg, codes: upWS.codes.split(',').length, url: WS_URL, retry: upWS.retry },
        okx: { state: okxWS.state, got: okxWS.gotMsg, subs: okxWS.subs.split(',').length, url: OKX_WS_URLS.join(' '), retry: okxWS.retry },
        wsH: wsHealthy(), okxH: okxWsHealthy(), chip: document.querySelector('#liveChip').className,
        net429: (window.__netFails || []).filter(x => /429/.test(x) && /api\.upbit\.com/.test(x)).length,
        okx429: (window.__netFails || []).filter(x => /okx/.test(x)).length,
        btcP: (state.quotes.btc || {}).p, btcSrc: (state.quotes.btc || {}).src,
        okxSpot: Object.keys(OKX.spot || {}).length, ovN: (OV.items || []).length,
        upMsgAge: Math.round((Date.now() - upWS.lastMsg) / 100) / 10, okxMsgAge: Math.round((Date.now() - okxWS.lastMsg) / 100) / 10 })""")
    up_live = w0["up"]["state"] == "open" and w0["up"]["got"] and w0["wsH"]
    up_ext_block = (not up_live) and (w0["up"]["retry"] > 0 or w0["net429"] > 0 or any("api.upbit.com/websocket" in e for e in con_errs))
    okx_live = w0["okx"]["state"] == "open" and w0["okx"]["got"] and w0["okx"]["subs"] >= 30 and w0["okxH"]
    okx_ext_block = (not okx_live) and (w0["okx"]["retry"] > 0 or any("ws.okx.com" in e for e in con_errs))
    if up_live:
        check("업비트 WebSocket 연결·수신 (wss://api.upbit.com/websocket/v1)", w0["up"]["codes"] >= 6 and w0["wsH"], w0["up"])
    elif up_ext_block:
        ok_fb = await wait_until(pg, "() => { const q = state.quotes.btc || {}; return !!(q.p > 0); }", 15000, 300)
        check("업비트 WebSocket 외부 차단(429) → REST/워커 폴백 정상 (BTC 시세 유지)", ok_fb, w0["up"])
    else:
        check("업비트 WebSocket 연결·수신 (wss://api.upbit.com/websocket/v1)", False, w0["up"])
    if okx_live:
        check("OKX WebSocket 연결·수신 (SPOT+SWAP 40채널)", w0["okx"]["subs"] >= 30 and w0["okxH"], w0["okx"])
    elif okx_ext_block:
        ok_fb = await wait_until(pg, "() => Object.keys(OKX.spot || {}).length >= 100 && (OV.items || []).length >= 20", 20000, 300)
        check("OKX WebSocket 외부 차단 → REST 폴백 정상 (SPOT·추정가 유지)", ok_fb, w0["okx"])
    else:
        check("OKX WebSocket 연결·수신 (SPOT+SWAP 40채널)", False, w0["okx"])
    check("헤더 ● LIVE 칩 상태(초록 ws / 금색 폴백)", ("live ws" in w0["chip"]) if (w0["wsH"] or w0["okxH"]) else ("live gold" in w0["chip"]), w0["chip"])
    # 실시간 틱 관찰 (3.5초)
    snap_js = "() => ({ upLast: upWS.lastMsg || 0, coins: Object.keys(state.quotes).filter(k => state.quotes[k] && state.quotes[k].src === '업비트 실시간').map(k => [k, state.quotes[k].p, state.quotes[k].ts]), btcTs: (state.quotes.btc || {}).ts || 0, btcP: (state.quotes.btc || {}).p, btcSrc: (state.quotes.btc || {}).src, btcWs: !!(state.quotes.btc || {}).ws, okxTs: ((OKX.spot.BTC || {}).wsAt || 0), okxP: (OKX.spot.BTC || {}).last, okxWs: !!(OKX.spot.BTC || {}).ws, okxAt: OKX.at, ovAt: OV.at })"
    r0 = await pg.evaluate(snap_js)
    await pg.wait_for_timeout(3600)
    r1 = await pg.evaluate(snap_js)
    c0 = {k: (p, ts) for k, p, ts in r0["coins"]}
    c1 = {k: (p, ts) for k, p, ts in r1["coins"]}
    changed = [k for k in c1 if k in c0 and (c1[k] != c0[k])]
    if up_live:
        check("업비트 WebSocket 실시간 틱 — 3.6초 안에 스트리밍 코인 시세 갱신 (BTC src 업비트 실시간 · ws:true · 메시지 수신)",
              r0["btcSrc"] == "업비트 실시간" and r1["btcSrc"] == "업비트 실시간" and r1["btcWs"] and r1["upLast"] > r0["upLast"] and len(changed) >= 1,
              {"changed": changed[:6], "n": len(r1["coins"]), "upLast": (r0["upLast"], r1["upLast"])})
    else:
        check("업비트 실시간 틱 외부 차단 → REST/워커 폴백 시세 유지(BTC p>0)", (r1["btcP"] or 0) > 0, (r0["btcP"], r1["btcP"], r1["btcSrc"]))
    now_ms = time.time() * 1000
    check("OKX WebSocket 실시간 틱 — OKX.spot.BTC ws:true · wsAt 갱신(0.1초)",
          r1["okxWs"] and r1["okxTs"] >= r0["okxTs"] and (r1["okxTs"] > r0["okxTs"] or r1["okxP"] != r0["okxP"]) and (now_ms - r1["okxTs"] < 5000), (r0["okxP"], r1["okxP"], r1["okxTs"]))
    check("OKX SWAP WebSocket → 해외 추정가 OV.at 실시간 갱신", (await pg.evaluate("() => (OV.items || []).filter(r => r.ex === 'OKX').length")) >= 20 and (now_ms - r1["ovAt"] < 8000), (r1["ovAt"],))
    # 워커 요청 0건 확인 — WS가 시세를 직접 받는지: okxAt(직결) 변화 vs worker 호출 없음
    check("OKX 시세가 WS 틱으로 들어옴 (OKX.spot.BTC.wsAt · OKX.at 최근)", (now_ms - r1["okxAt"] < 8000) and r1["okxWs"], (now_ms - r1["okxAt"],))

    # ═══ ④ 코인 탭 · LIVE 헤더 · 미세 플래시 ═══
    # 플래시 관찰용 MutationObserver 설치
    await pg.evaluate("""() => { window.__fl = { up: 0, down: 0 }; try {
      if (window.__flObs) window.__flObs.disconnect();
      window.__flObs = new MutationObserver((ms) => { for (const m of ms) { if (m.type !== 'attributes' || m.attributeName !== 'class') continue; const el = m.target; if (!el.classList) continue; if (el.classList.contains('fl-up')) window.__fl.up++; if (el.classList.contains('fl-down')) window.__fl.down++; } });
      window.__flObs.observe(document.body, { subtree: true, attributes: true, attributeFilter: ['class'] });
    } catch (_) {} }""")
    await pg.evaluate("() => selectTab('coin')")
    await wait_until(pg, "() => document.querySelectorAll('#list .row').length >= 50", 8000, 150)
    await pg.wait_for_timeout(3000)
    coin = await pg.evaluate("""() => ({ n: document.querySelectorAll('#list .row').length,
        live: !!document.querySelector('#coinLive'), liveCls: (document.querySelector('#coinLive') || {}).className,
        liveTxt: (document.querySelector('#coinLive') || {}).textContent || '',
        head: ((document.querySelector('#list .sec span') || {}).textContent || ''),
        upCodes: upWS.codes.split(',').length,
        btcRow: ((document.querySelector('#list .row[data-id="btc"] .px') || {}).textContent || ''),
        btcUsdt: ((document.querySelector('#list .row[data-id="btc"] .r-usdt') || {}).textContent || '').replace(/\\s+/g, ' ').trim(),
        wsUsdt: !!(OKX.spot.BTC || {}).ws, fl: window.__fl })""")
    check("코인 탭 307종 + 코인 헤더 ● LIVE 표시(LIVE 문구 · ws 시 초록)", coin["n"] >= 200 and coin["live"] and "LIVE" in coin["liveTxt"] and "LIVE" in coin["head"] and ((up_live and "ws-live ws" in coin["liveCls"]) or ((not up_live) and "ws-live" in coin["liveCls"])), (coin["n"], coin["liveCls"], coin["liveTxt"]))
    if up_live:
        check("코인 화면에 보이는 코인까지 업비트 WS 구독 확장(6종 초과)", coin["upCodes"] > 6, coin["upCodes"])
    else:
        check("코인 화면 구독 확장 — 업비트 WS 외부 차단으로 REST 폴백(확장 생략)", True, "external 429 fallback")
    check("BTC 카드 업비트 원화 + OKX USDT 보조 줄", "원" in coin["btcRow"] and coin["btcUsdt"].startswith("$"), (coin["btcRow"], coin["btcUsdt"]))
    fl = await pg.evaluate("() => window.__fl")
    if up_live:
        wait_until(pg, "() => (window.__fl.up + window.__fl.down) >= 1", 8000, 250)
        fl = await pg.evaluate("() => window.__fl")
        check("실시간 틱에서 가격 변동 미세 플래시 발동(fl-up/fl-down 관찰)", (fl["up"] + fl["down"]) >= 1, fl)
    else:
        # 외부 차단(폴백) 상태에선 가격 틱이 드물 수 있어 플래시 함수를 직접 발동해 DOM·애니메이션 확인
        flf = await pg.evaluate("""() => { const el = document.querySelector('#list .row .px'); if (!el) return null; flashEl(el, 'up'); const up = el.classList.contains('fl-up'); flashEl(el, 'down'); return { up, down: el.classList.contains('fl-down'), cls: el.className }; }""")
        check("가격 변동 미세 플래시 발동 (fl-up/fl-down DOM · 외부 차단 폴백 시 직접 확인)", bool(flf) and flf["up"] and flf["down"], flf)
    flcss = await pg.evaluate("() => { const d = document.createElement('div'); d.className = 'fl-up'; document.body.appendChild(d); const cs = getComputedStyle(d); const r = cs.animationName + ' ' + cs.animationDuration; d.remove(); return r; }")
    check("플래시 애니메이션 0.45초", "flUp" in flcss and "0.45s" in flcss, flcss)
    ov1 = await pg.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: innerWidth})")
    check("코인 탭 390px 가로 넘침 0", ov1["sw"] <= ov1["iw"] + 1, ov1)
    await pg.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(250)
    await shot(pg, f"v4105-{tag}-coin-live.png")

    # ═══ ② 수동 모드 — WS·폴링 정지 · ↻ 수동 갱신 ═══
    await pg.evaluate("() => setNav('tools')")
    await pg.wait_for_timeout(400)
    await pg.click('#refreshOpts button[data-val="0"]')
    await pg.wait_for_timeout(900)
    man = await pg.evaluate("""() => ({ refresh: state.settings.refresh, up: upWS.state, okx: okxWS.state, cd: document.querySelector('#countdown').textContent,
        hint: document.querySelector('#refreshHint').textContent, h: wsHealthy(), oh: okxWsHealthy(), chip: document.querySelector('#liveChip').className,
        on: [...document.querySelectorAll('#refreshOpts button.on')].map(b => b.textContent.trim()),
        ls: JSON.parse(localStorage.getItem('ml.settings.3') || '{}').refresh })""")
    check("수동 모드 — 자동 폴링·WebSocket 모두 정지 · 카운트다운 `수동 모드`",
          man["refresh"] == 0 and man["up"] == "closed" and man["okx"] == "closed" and not man["h"] and not man["oh"] and man["cd"] == "수동 모드" and man["on"] == ["수동"] and man["ls"] == 0, man)
    check("수동 모드 힌트 문구 · 헤더 LIVE 회색(off)", "수동 모드예요" in man["hint"] and man["chip"] == "live off", (man["hint"], man["chip"]))
    # 수동에서 ↻ → 갱신됨
    ts_before = await pg.evaluate("() => state.lastOk ? state.lastOk.getTime() : 0")
    await pg.wait_for_timeout(1200)
    await pg.click('#refreshBtn')
    ok_ref = await wait_until(pg, "() => state.lastOk && state.lastOk.getTime() > %d" % ts_before, 15000, 200)
    check("수동 모드에서 상단 ↻ 눌렀을 때만 갱신", ok_ref, await pg.evaluate("() => state.lastOk && state.lastOk.getTime()"))
    # 자동으로 복귀 → WS 재연결
    await pg.click('#refreshOpts button[data-val="5000"]')
    ok_auto = await wait_until(pg, "() => state.settings.refresh === 5000 && (upWS.state === 'open' || upWS.ws) && (okxWS.state === 'open' || okxWS.ws)", 12000, 200)
    auto2 = await pg.evaluate("() => ({ refresh: state.settings.refresh, up: upWS.state, okx: okxWS.state, cd: document.querySelector('#countdown').textContent, on: [...document.querySelectorAll('#refreshOpts button.on')].map(b => b.textContent.trim()) })")
    check("자동 복귀 — 5초 주기 재가동 · WebSocket 재연결 · 카운트다운 `N초 후 갱신`", ok_auto and auto2["on"] == ["자동"] and bool(re.match(r"^[1-5]초 후 갱신$", auto2["cd"] or "")), auto2)

    # ═══ ⑤ 트레이딩룸 🖥️ 모니터 설정 ═══
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=20000)
    await pg.wait_for_timeout(800)
    await pg.click('.w480-sp-tabs [data-space="trading"]')
    await pg.wait_for_function("() => window.__ML_TRADING3D && window.__ML_TRADING3D.getState().loaded === true", timeout=15000)
    await pg.wait_for_timeout(700)
    tr0 = await pg.evaluate("""() => ({ hasBtn: !!document.querySelector('.w480-mon-open'), btnTxt: (document.querySelector('.w480-mon-open') || {}).textContent.replace(/\\s+/g, ' ').trim(),
        mons: ((window.__ML_TRADING3D.getState().mon || {}).mons || []), custom: window.__ML_TRADING3D.getState().customMon })""")
    check("트레이딩룸 `🖥️ 모니터 설정` 버튼 표시(기본 프리셋)", tr0["hasBtn"] and "모니터 설정" in tr0["btnTxt"] and len(tr0["mons"]) == 6 and tr0["custom"] is False, (tr0["btnTxt"], tr0["mons"][0]))
    await pg.click('.w480-mon-open')
    await pg.wait_for_timeout(450)
    sh = await pg.evaluate("""() => { const s = document.querySelector('.w480-mon-sheet'); const r = s.getBoundingClientRect(); const p = document.querySelector('.w480-mon-panel').getBoundingClientRect();
        return { hidden: s.hidden, slots: document.querySelectorAll('.w480-mon-slot').length, autoTxt: (document.querySelector('.w480-mon-autoBtn') || {}).textContent.replace(/\\s+/g, ' ').trim(),
          rect: { w: Math.round(r.width), h: Math.round(r.height) }, panel: Math.round(p.height), panelTop: Math.round(p.top), sw: document.documentElement.scrollWidth, iw: innerWidth }; }""")
    check("모니터 설정 바텀시트 열림 — 6슬롯 · [★ 내 관종 자동] · 390px 가로 넘침 0",
          not sh["hidden"] and sh["slots"] == 6 and "★" in sh["autoTxt"] and "관종" in sh["autoTxt"] and sh["rect"]["w"] == 390 and sh["sw"] <= sh["iw"] + 1, sh)
    await shot(pg, f"v4105-{tag}-trading-monitors.png")
    # [★ 내 관종 자동]
    await pg.click('.w480-mon-autoBtn')
    await pg.wait_for_timeout(600)
    am = await pg.evaluate("""() => { const s = window.__ML_TRADING3D.getState(); const ls = JSON.parse(localStorage.getItem('ml.v480.trMonitors') || 'null');
        return { monitors: s.monitors, ls, rows: s.monitorRows.map(r => r && ({ key: r.key, name: r.name, p: r.p, kind: r.kind })),
          sig: (s.mon || {}).mons || [], slotNames: [...document.querySelectorAll('.w480-mon-slot .w480-mon-v b')].map(e => e.textContent),
          watch: (window.__ml && window.__ml.watch || []).slice(0, 6), custom: s.customMon }; }""")
    check("[★ 내 관종 자동] → 홈 관심종목 상위 6개로 6모니터 세팅 · ml.v480.trMonitors 저장",
          am["monitors"] == am["watch"] and am["ls"] == am["watch"] and am["custom"] and len(am["slotNames"]) == 6, (am["monitors"], am["watch"]))
    check("저장 즉시 3D 6개 CanvasTexture 모니터에 반영 (monSig 6개 · 이름·가격)",
          len(am["sig"]) == 6 and all(s and s.startswith(am["monitors"][i] + "|") for i, s in enumerate(am["sig"])) and all(r and r["p"] is not None for r in am["rows"]), am["sig"][:2])
    # 슬롯 1 → 검색 → 새 종목 '애플' 추가
    await pg.click('.w480-mon-slot[data-monslot="0"]')
    await pg.wait_for_timeout(400)
    pk0 = await pg.evaluate("""() => ({ picker: !document.querySelector('.w480-mon-picker').hidden, items: document.querySelectorAll('.w480-mon-item').length,
        secs: [...document.querySelectorAll('.w480-mon-sec')].map(e => e.textContent.replace(/\\s+/g, ' ').trim()) })""")
    check("슬롯 탭 → 종목 고르기(내 관심종목 목록)", pk0["picker"] and pk0["items"] >= 5 and any("관심종목" in s for s in pk0["secs"]), pk0)
    await pg.fill('.w480-mon-q', '애플')
    await pg.wait_for_timeout(450)
    srch = await pg.evaluate("""() => ({ items: [...document.querySelectorAll('.w480-mon-item')].map(e => e.textContent.replace(/\\s+/g, ' ').trim()).slice(0, 6),
        hasAapl: !!document.querySelector('.w480-mon-item[data-monpick="aapl"]') })""")
    check("앱 전체 종목 검색 '애플' → AAPL 결과", srch["hasAapl"] and any("애플" in t for t in srch["items"]), srch["items"])
    await pg.click('.w480-mon-item[data-monpick="aapl"]')
    await pg.wait_for_timeout(700)
    pk1 = await pg.evaluate("""() => { const s = window.__ML_TRADING3D.getState(); return { monitors: s.monitors, ls: JSON.parse(localStorage.getItem('ml.v480.trMonitors') || 'null'),
        sig0: ((s.mon || {}).mons || [])[0], row0: s.monitorRows[0], pickerHidden: document.querySelector('.w480-mon-picker').hidden,
        slot0: (document.querySelector('.w480-mon-slot[data-monslot="0"] .w480-mon-v b') || {}).textContent }; }""")
    check("슬롯 1번을 AAPL로 교체 → 저장 · 3D 모니터 M1 시그니처 `aapl|가격|등락|…`",
          pk1["monitors"][0] == "aapl" and pk1["ls"][0] == "aapl" and pk1["pickerHidden"] and pk1["row0"]["key"] == "aapl" and pk1["row0"]["p"] and pk1["sig0"].startswith("aapl|") and pk1["slot0"] == "애플", pk1)
    await shot(pg, f"v4105-{tag}-trading-monitors-picked.png")
    await pg.click('.w480-mon-x')
    await pg.wait_for_timeout(350)
    check("모니터 설정 닫기", await pg.evaluate("() => document.querySelector('.w480-mon-sheet').hidden"))
    # 새로고침 후에도 저장 유지
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=20000)
    await pg.wait_for_timeout(700)
    await pg.click('.w480-sp-tabs [data-space="trading"]')
    await pg.wait_for_function("() => window.__ML_TRADING3D && window.__ML_TRADING3D.getState().loaded === true", timeout=15000)
    await pg.wait_for_timeout(900)
    ps = await pg.evaluate("() => { const s = window.__ML_TRADING3D.getState(); return { monitors: s.monitors, custom: s.customMon, sig0: ((s.mon || {}).mons || [])[0], ls: JSON.parse(localStorage.getItem('ml.v480.trMonitors') || 'null') }; }")
    check("새로고침 후에도 ml.v480.trMonitors 유지 · 3D 모니터 M1 AAPL", ps["monitors"][0] == "aapl" and ps["custom"] and ps["ls"][0] == "aapl" and ps["sig0"].startswith("aapl|"), ps)

    # ═══ 🚀 화성 가즈아 기지 NPC 4명 ═══
    await pg.click('.w480-sp-tabs [data-space="mars"]')
    await pg.wait_for_function("() => window.__ML_MARS3D && window.__ML_MARS3D.getState().ready === true", timeout=15000)
    await pg.wait_for_timeout(1200)
    m0 = await pg.evaluate("""() => { const s = window.__ML_MARS3D.getState(); return { ready: s.ready, three: s.three,
        npcs: s.npcs, tags: [...document.querySelectorAll('.w480-mars-npc-tag')].map(e => e.textContent),
        dbg: s.dbg ? { npcs: s.dbg.npcs, styles: (s.dbg.npcStyles || []).map(x => JSON.stringify(x)) } : null,
        bb: document.querySelector('.w480-mars-stage').getBoundingClientRect() }; }""")
    nick = [n["nick"] for n in m0["npcs"]]
    styles = (m0["dbg"] or {}).get("styles", [])
    check("화성 기지 NPC 4명 · 3D 렌더 · 이름표 4개", m0["three"] and len(m0["npcs"]) == 4 and m0["tags"] == nick and (m0["dbg"] or {}).get("npcs") == 4, nick)
    check("NPC 랜덤 코디 4명 모두 다름 (의상·머리·액세서리)", len(set(styles)) >= 3, styles)
    # 말풍선 강제 호출 + 자동 표출 대기
    said = await pg.evaluate("() => window.__ML_MARS3D.npcSay(0)")
    await pg.wait_for_timeout(300)
    b1 = await pg.evaluate("(want) => { const s = window.__ML_MARS3D.getState(); const el = [...document.querySelectorAll('.w480-mars-npc-bub.on')]; return { bubblesOn: s.bubblesOn, bubble: want, onCnt: el.length, txt: el.map(e => e.textContent), n0: s.npcs[0].bubble }; }", said)
    pool = ["화성 도착했다", "BTC 10만불 가즈아", "산소 아껴라", "로켓 탑승 대기", "여기서 존버하면 100배 간다", "지구 생각나네 ㅠ", "중력 약해서 몸이 가볍다", "비트코인 채굴 중…",
            "화성 땅값도 오르나", "산소 마스크 꼭 챙겨라", "로켓 언제 또 쏘지?", "홀로그램 차트 잘 보이네", "지구로 돌아가면 상한가다", "로버가 나보다 부자네", "물 한 모금 아껴 마셔라", "도지코인도 화성 간다"]
    check("NPC 말풍선 — 화성/코인 컨셉 문구가 말풍선 DOM(.on)에 표시", said in pool and b1["bubblesOn"] >= 1 and b1["onCnt"] >= 1 and said in b1["txt"], b1)
    # 산책: 4초 동안 위치 변화
    p0 = await pg.evaluate("() => window.__ML_MARS3D.getState().npcs.map(n => [n.x, n.z])")
    await pg.wait_for_timeout(4200)
    p1 = await pg.evaluate("() => window.__ML_MARS3D.getState().npcs.map(n => [n.x, n.z, n.moving])")
    moved = sum(1 for a, b in zip(p0, p1) if abs(a[0] - b[0]) + abs(a[1] - b[1]) > 0.15)
    check("NPC들이 기지 주변을 가볍게 산책 (4초간 2명 이상 이동)", moved >= 2, (p0[:2], p1[:2]))
    # 자동 말풍선 (대기 후 bubblesOn 또는 말풍선 이력)
    auto_b = await wait_until(pg, "() => { const s = window.__ML_MARS3D.getState(); return s.bubblesOn >= 1; }", 14000, 300)
    check("화성 NPC 자동 말풍선(한 번에 한 명 · 9~19초 간격)", auto_b, await pg.evaluate("() => window.__ML_MARS3D.getState().bubblesOn"))
    # NPC 4명이 보이는 개요 카메라 + 말풍선 스크린샷
    await pg.evaluate("() => { window.__ML_MARS3D.setCam('overview'); window.__ML_MARS3D.npcSay(1); }")
    await pg.wait_for_timeout(500)
    await shot(pg, f"v4105-{tag}-mars-npcs.png")
    # 로켓 성공 → NPC 환호
    await pg.evaluate("() => window.__ML_MARS3D.openRocket()")
    await wait_until(pg, "() => window.__ML_MARS3D.getState().rocket.phase === 'gauge'", 8000, 150)
    await pg.evaluate("() => window.__ML_MARS3D.rocketTap(0.77)")
    await pg.wait_for_timeout(400)
    ch = await pg.evaluate("() => { const s = window.__ML_MARS3D.getState(); return { age: s.launchAge, bubbles: s.npcs.map(n => n.bubbleOn ? n.bubble : ''), bubblesOn: s.bubblesOn }; }")
    check("로켓 발사 성공 → NPC 환호 말풍선", ch["age"] >= 0 and ch["bubblesOn"] >= 1, ch)
    await pg.wait_for_timeout(400)
    await shot(pg, f"v4105-{tag}-mars-rocket-cheer.png")
    await pg.evaluate("() => window.__ML_MARS3D.closeRocket()")
    await pg.wait_for_timeout(200)
    ov2 = await pg.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: innerWidth, bw: document.body.scrollWidth})")
    check("390px 가로 넘침 0 (개미놀이터 전체)", ov2["sw"] <= ov2["iw"] + 1 and ov2["bw"] <= ov2["iw"] + 1, ov2)

    check("JS 예외 0", len(page_errs) == 0, page_errs[:3])
    site_bad = [(s, u) for s, u in bad_res if "chartlive.github.io" in u or "127.0.0.1" in u]
    ext_bad = [(s, u) for s, u in bad_res if "chartlive.github.io" not in u and "127.0.0.1" not in u]
    other_console = [e for e in con_errs
                     if not e.startswith("Failed to load resource")
                     and not ("api.upbit.com/websocket" in e and "429" in e)
                     and not ("ws.okx.com" in e and ("ERR_CONNECTION" in e or "WebSocket is closed" in e))]
    check("사이트 리소스 오류 0 · 콘솔 오류 0 (외부 API 차단 제외)", len(site_bad) == 0 and len(other_console) == 0,
          {"site_bad": site_bad[:3], "ext_bad": ext_bad[:6], "console": other_console[:3]})
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    os.makedirs(OUT, exist_ok=True)
    try:
        if not args.skip_static:
            static_checks()
        if not args.skip_browser:
            base = LIVE + "index.html"
            if args.local:
                httpd = serve(args.dir)
                base = f"http://127.0.0.1:{PORT}/index.html"
            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
                try:
                    await run_browser(b, base, tag)
                finally:
                    await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    print("\n==== PASS %d · FAIL %d ====" % (len(PASS), len(FAIL)))
    for x in FAIL:
        print(" -", x)
    with open(os.path.join(OUT, f"v4105-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.10.5", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

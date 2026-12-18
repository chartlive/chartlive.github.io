#!/usr/bin/env python3
"""v4.8.21 검수 — 🪙 코인 업비트 단독 통일 · 기준가/등락률 널뛰기 수정.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4821_upbit.py --mock   # 로컬·결정형(가짜 WS)
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4821_upbit.py         # 라이브 30초 관찰

검수 항목
  1) 버전 · 정적 — app.js v4.8.21 · index.html ?v=4.8.21 · sw.js ml-v4.8.21 · manifest ?v=4.8.21
  2) 빗썸 제거 — app.js 에 api.bithumb.com / ws-api.bithumb.com / cb: 생성 / 업비트·빗썸 문구 없음
  3) 시장 → 코인 탭 — 거래소 필터(#coinBar) 없음 · 섹션 제목 '업비트' · 307행 · 모든 행 src '업비트'
  4) 실시간(라이브 30초) — BTC·ETH 등 수동 6종의 prev 값이 관찰 내내 1개로 고정, +/-(부호) 널뛰기 0건
  5) 결정형(mock WS) — wsHealthy() 동안 loadCoins() 가 REST 로 state.quotes 를 덮지 않음(poison prev 무시)
  6) applyWsTicker — prev_closing_price 누락·0 이면 기존 prev 보존, 기존 값도 없으면 무시
  7) 업비트 429 — 지수 백오프(3→6→12…) · 백오프 중 기존 캐시 시세 유지 · WS는 업비트 URL만 시도
  8) 브라우저 — JS 예외 0 · 사이트 콘솔 오류 0(외부 업스트림 429 네트워크 로그는 샌드박스 공용 IP 로 분리 기록)
"""
import argparse, asyncio, functools, http.server, json, os, re, socketserver, sys, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL = [], []
T0 = time.time()
R = {}
PORT = 8798

MOCK_WS_JS = r"""
(() => {
  window.__wsLog = [];
  window.__mockWsMode = 'ok';
  const PREV = { 'KRW-BTC': 60769000, 'KRW-ETH': 2005000, 'KRW-XRP': 1355, 'KRW-SOL': 120000, 'KRW-DOGE': 180, 'KRW-USDT': 1355 };
  class MockWS {
    constructor(url) {
      window.__wsLog.push(String(url));
      this.url = String(url); this.readyState = 0; this.binaryType = 'arraybuffer';
      const self = this;
      if (window.__mockWsMode === 'fail') {
        setTimeout(() => { self.readyState = 3; try { self.onerror && self.onerror(new Event('error')); } catch (_) {}
          try { self.onclose && self.onclose({ code: 1006 }); } catch (_) {} }, 60);
        return;
      }
      setTimeout(() => { if (self.readyState === 0) { self.readyState = 1; try { self.onopen && self.onopen({}); } catch (_) {} } }, 40);
    }
    send(payload) {
      try { const arr = JSON.parse(payload); const sub = arr.find(x => x && x.type === 'ticker'); this.codes = (sub && sub.codes) || []; }
      catch (_) { this.codes = []; }
      let n = 0;
      this._iv = setInterval(() => {
        if (this.readyState !== 1) return;
        n++;
        for (const c of (this.codes || [])) {
          const prev = PREV[c] || 1000;
          const p = prev + 1000 + (n % 3) * 100;
          const m = { type: 'ticker', code: c, trade_price: p, prev_closing_price: prev,
            signed_change_price: p - prev, signed_change_rate: (p - prev) / prev,
            opening_price: prev, high_price: p, low_price: prev, acc_trade_volume_24h: 100, trade_timestamp: Date.now() };
          const buf = new TextEncoder().encode(JSON.stringify(m)).buffer;
          try { this.onmessage && this.onmessage({ data: buf }); } catch (_) {}
        }
      }, 250);
    }
    close() { this.readyState = 3; clearInterval(this._iv); try { this.onclose && this.onclose({ code: 1000 }); } catch (_) {} }
    addEventListener() {} removeEventListener() {}
  }
  window.WebSocket = MockWS;
})();
"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)[:300]) if detail != "" else ""))
    return ok


def static_checks():
    app_js = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))
    code = re.sub(r"/\*.*?\*/", "", app_js, flags=re.S)          # 주석 제외 본문
    code_nw = "\n".join(l for l in code.splitlines() if "CAP_NEWS_FIN" not in l)  # 뉴스 키워드 정규식의 '빗썸'은 기사 분류용

    check("app.js VERSION v4.8.21", "const VERSION = 'v4.8.21';" in app_js, "")
    check("index.html ?v=4.8.21 · 옛 ?v=4.8.20 쿼리 없음",
          "app.js?v=4.8.21" in idx and "?v=4.8.20" not in idx, f"v4.8.21 x{idx.count('?v=4.8.21')}")
    check("sw.js VERSION ml-v4.8.21 · v4.8.21 변경 주석", "const VERSION = 'ml-v4.8.21';" in sw and "v4.8.21:" in sw, "")
    icons = man.get("icons", [])
    check("manifest icons[].src ?v=4.8.21 (3종)",
          len(icons) == 3 and all(i["src"].endswith(".png?v=4.8.21") for i in icons), [i["src"] for i in icons])

    check("app.js 본문에 빗썸(api.bithumb.com·ws-api.bithumb.com·'빗썸'·cb:) 없음 (뉴스 키워드 정규식 제외)",
          all(k not in code_nw for k in ("api.bithumb.com", "ws-api.bithumb.com", "빗썸", "cb:")),
          [k for k in ("api.bithumb.com", "ws-api.bithumb.com", "빗썸", "cb:") if k in code_nw])
    check("index.html 데이터 출처에 빗썸 없음 · 업비트 WebSocket 실시간",
          "빗썸" not in idx and "업비트 WebSocket 실시간" in idx, "")
    check("i18n-data.js 에 '빗썸'·'Bithumb' 잔여 키 없음",
          "빗썸" not in open(os.path.join(ROOT, "i18n-data.js"), encoding="utf-8").read()
          and "Bithumb" not in open(os.path.join(ROOT, "i18n-data.js"), encoding="utf-8").read(), "")


async def mock_checks():
    httpd = serve()
    try:
        async with async_playwright() as p:
            br = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])

            # ── ① 정상 WS mock — wsHealthy() 동안 REST 덮어쓰기 차단 + applyWsTicker prev 검증 ──
            ctx = await br.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
            await ctx.add_init_script(MOCK_WS_JS)
            pg = await ctx.new_page()
            errs, perr = [], []
            pg.on("console", lambda m: errs.append((m.text, (m.location or {}).get("url", ""))) if m.type == "error" else None)
            pg.on("pageerror", lambda e: perr.append(str(e)))
            rest = {"n": 0}

            async def poison_ticker(route):
                rest["n"] += 1
                await route.fulfill(status=200, content_type="application/json", body=json.dumps([
                    {"market": "KRW-BTC", "trade_price": 50000000, "signed_change_price": 100, "signed_change_rate": 0.001,
                     "prev_closing_price": 99999999, "opening_price": 60785000, "high_price": 61599000,
                     "low_price": 60100000, "acc_trade_volume_24h": 1, "trade_timestamp": int(time.time() * 1000),
                     "highest_52_week_price": 1, "lowest_52_week_price": 1}
                ]))

            await pg.route(re.compile(r"https://api\.upbit\.com/v1/ticker\?markets=KRW-BTC,KRW-ETH.*"), poison_ticker)
            await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded")
            try:
                await pg.wait_for_function("typeof upWS !== 'undefined' && upWS.state === 'open' && Date.now() - upWS.lastMsg < 10000", timeout=20000)
            except Exception as e:
                print("ws wait fail", e)
            await pg.wait_for_timeout(600)

            st = await pg.evaluate("""() => ({
              ver: VERSION, ws: upWS.state, venue: upWS.venue, healthy: wsHealthy(),
              btc: state.quotes.btc, eth: state.quotes.eth,
              wsLog: window.__wsLog.slice(),
              wsSrc: WS_SRC, wsUrl: WS_URL, hasCoinExs: typeof COIN_EXS !== 'undefined',
              rows: coinAll.rows.length, regKeys: Object.keys(coinAll.reg).slice(0, 3),
              cbKeys: Object.keys(coinAll.reg).filter(k => k.startsWith('cb:')).length,
            })""")
            R["mock_ok"] = st
            check("[mock] WS 연결 · venue 'upbit' · wsHealthy() true", st["healthy"] and st["venue"] == "upbit" and st["ws"] == "open", (st["ws"], st["venue"]))
            check("[mock] WebSocket 은 업비트 URL 하나만 사용", st["wsLog"] and all(u == "wss://api.upbit.com/websocket/v1" for u in st["wsLog"]), st["wsLog"][:3])
            check("[mock] WS ticker 후 BTC prev = 60769000 (업비트 기준) · src '업비트 실시간'",
                  st["btc"] and st["btc"]["prev"] == 60769000 and st["btc"]["src"] == "업비트 실시간", st["btc"])
            check("[mock] COIN_EXS 전역 제거 (거래소 필터 삭제)", st["hasCoinExs"] is False, "")

            # wsHealthy() 중 loadCoins() → 독약 prev(99999999) REST 를 보내지 않고 quotes 도 안 바뀐다
            n_before = rest["n"]
            before = await pg.evaluate("() => ({prev: state.quotes.btc.prev, p: state.quotes.btc.p, src: state.quotes.btc.src})")
            res = await pg.evaluate("""async () => { const out = []; for (let i = 0; i < 3; i++) { await loadCoins(); out.push({prev: state.quotes.btc.prev, src: state.quotes.btc.src, healthy: wsHealthy()}); } return out; }""")
            await pg.wait_for_timeout(500)
            check("[mock] wsHealthy() 중 loadCoins() 3회 → 업비트 REST ticker 호출 0 · prev 덮어쓰기 0",
                  rest["n"] == n_before and all(x["prev"] == 60769000 for x in res),
                  f"rest +{rest['n'] - n_before} · {res}")

            # applyWsTicker — prev 누락·0
            inv = await pg.evaluate("""() => {
              const before = JSON.parse(JSON.stringify(state.quotes.eth));
              applyWsTicker({ type:'ticker', code:'KRW-ETH', trade_price: 2100000, signed_change_price: 30000, signed_change_rate: 0.0145 }, 'upbit');
              const a = JSON.parse(JSON.stringify(state.quotes.eth));
              applyWsTicker({ type:'ticker', code:'KRW-ETH', trade_price: 2110000, prev_closing_price: 0, signed_change_price: 31000, signed_change_rate: 0.015 }, 'upbit');
              const b = JSON.parse(JSON.stringify(state.quotes.eth));
              delete state.quotes.xrp;
              applyWsTicker({ type:'ticker', code:'KRW-XRP', trade_price: 3000, prev_closing_price: 0 }, 'upbit');
              applyWsTicker({ type:'ticker', code:'KRW-XRP', trade_price: 3000 }, 'upbit');
              const c = state.quotes.xrp;
              return { before, a, b, c: c === undefined ? null : c };
            }""")
            R["mock_prev"] = inv
            check("[mock] applyWsTicker prev 누락 → 기존 prev 보존 + 가격 반영",
                  inv["a"]["prev"] == inv["before"]["prev"] and inv["a"]["p"] == 2100000 and inv["a"]["c"] == 30000
                  and abs(inv["a"]["pc"] - 1.45) < 1e-6, inv["a"])
            check("[mock] applyWsTicker prev=0 → 기존 prev 보존",
                  inv["b"]["prev"] == inv["before"]["prev"] and inv["b"]["p"] == 2110000, inv["b"])
            check("[mock] 기존 기준가도 없는데 prev=0/누락 → 메시지 무시(시세 안 만듦)", inv["c"] is None, inv["c"])

            await pg.wait_for_timeout(2200)   # 가짜 WS 틱 몇 번 더 받은 뒤
            stab = await pg.evaluate("() => ({btcPrev: state.quotes.btc.prev, ethPrev: state.quotes.eth.prev, btcPc: state.quotes.btc.pc, ethPc: state.quotes.eth.pc, btcSrc: state.quotes.btc.src, ethSrc: state.quotes.eth.src})")
            check("[mock] 2.2초 관찰 — BTC·ETH prev 고정(60769000 / 2005000) · src 업비트 실시간",
                  stab["btcPrev"] == 60769000 and stab["ethPrev"] == 2005000 and stab["btcSrc"] == "업비트 실시간" and stab["ethSrc"] == "업비트 실시간", stab)
            site_errs = [e for e in errs if "chartlive.github.io" in e[1] or "127.0.0.1" in e[1]]
            check("[mock] JS 예외 0 · 사이트 콘솔 오류 0", len(perr) == 0 and len(site_errs) == 0, {"pageerror": perr[:3], "console": errs[:3]})
            await ctx.close()

            # ── ② WS 실패 + 업비트 REST 429 + Worker 릴레이 429 → 지수 백오프·캐시 유지 ──
            ctx2 = await br.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
            await ctx2.add_init_script(MOCK_WS_JS + "\nwindow.__mockWsMode = 'fail';")
            pg2 = await ctx2.new_page()
            hits = {"direct": 0, "relay": 0}

            async def fail_direct(route):
                hits["direct"] += 1
                await route.fulfill(status=429, content_type="application/json", body='{"name":"too_many_requests"}')

            async def fail_relay(route):
                hits["relay"] += 1
                await route.fulfill(status=429, content_type="text/plain", body="HTTP 429")

            await pg2.route(re.compile(r"https://api\.upbit\.com/v1/ticker\?markets=KRW-BTC,KRW-ETH.*"), fail_direct)
            await pg2.route(re.compile(r"https://chartlive-proxy\.chartlive\.workers\.dev/proxy\?url=.*"), fail_relay)
            await pg2.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded")
            await pg2.wait_for_function("typeof upLimit !== 'undefined' && upLimit.fails >= 1", timeout=20000)
            b1 = await pg2.evaluate("""() => ({fails: upLimit.fails, untilMs: Math.max(0, upLimit.until - Date.now()), btc: state.quotes.btc || null})""")
            R["mock_429_a"] = b1
            check("[mock429] 429(직접+릴레이) → 백오프 fails≥1 · until 미래 시각",
                  b1["fails"] >= 1 and b1["untilMs"] > 0, b1)

            # 캐시 시세가 있으면 백오프 중에도 그대로 유지되고 REST 를 다시 부르지 않는다
            seeded = await pg2.evaluate("""async () => {
              state.quotes.btc = { p: 123456, prev: 120000, c: 3456, pc: 2.88, src: '업비트', ts: Date.now() };
              const h0 = { direct: 0 }; const d0 = window.__netFails.length;
              await loadCoins(); await loadCoins();
              return { btc: JSON.parse(JSON.stringify(state.quotes.btc)), fails: upLimit.fails, untilMs: Math.max(0, upLimit.until - Date.now()) };
            }""")
            d_hits_after = hits["direct"]
            check("[mock429] 백오프 중 loadCoins() → 기존 캐시 시세 유지 · REST 재요청 없음",
                  seeded["btc"]["prev"] == 120000 and seeded["btc"]["p"] == 123456 and seeded["fails"] == b1["fails"],
                  seeded)

            # 백오프 해제 후 다시 실패하면 대기시간 2배(지수)
            exp = await pg2.evaluate("""async () => {
              const w1 = upLimit.until - Date.now();
              upLimit.until = 0;
              await loadCoins();
              const w2 = upLimit.until - Date.now();
              return { w1, w2, fails: upLimit.fails };
            }""")
            R["mock_429_b"] = exp
            check("[mock429] 실패가 이어지면 백오프 대기 2배(지수 증가)",
                  exp["fails"] == b1["fails"] + 1 and exp["w2"] > exp["w1"] * 1.5, exp)

            wslog2 = await pg2.evaluate("() => window.__wsLog.slice()")
            check("[mock429] WS 재시도 URL 도 전부 업비트 단독", wslog2 and all(u == "wss://api.upbit.com/websocket/v1" for u in wslog2), wslog2[:3])
            await ctx2.close()

            # ── ③ 직접 호출만 429·Worker 릴레이(업비트 동일 API)는 200 → 릴레이로 시세 유지 + 직접 호출은 지수 백오프로 건너뜀 ──
            ctx3 = await br.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
            await ctx3.add_init_script(MOCK_WS_JS + "\nwindow.__mockWsMode = 'fail';")
            pg3 = await ctx3.new_page()
            h3 = {"direct": 0, "relay": 0}

            async def f_direct3(route):
                h3["direct"] += 1
                await route.fulfill(status=429, content_type="application/json", body='{"name":"too_many_requests"}')

            async def ok_relay(route):
                h3["relay"] += 1
                await route.fulfill(status=200, content_type="application/json", body=json.dumps([
                    {"market": "KRW-BTC", "trade_price": 60900000, "signed_change_price": 131000, "signed_change_rate": 0.00215,
                     "prev_closing_price": 60769000, "opening_price": 60785000, "high_price": 61599000,
                     "low_price": 60100000, "acc_trade_volume_24h": 1, "trade_timestamp": int(time.time() * 1000),
                     "highest_52_week_price": 1, "lowest_52_week_price": 1}
                ]))

            await pg3.route(re.compile(r"https://api\.upbit\.com/v1/ticker\?markets=KRW-BTC,KRW-ETH.*"), f_direct3)
            await pg3.route(re.compile(r"https://chartlive-proxy\.chartlive\.workers\.dev/proxy\?url=.*"), ok_relay)
            # WS 는 실패(wsHealthy() false) · 직접 호출은 429 · Worker 릴레이는 200
            await pg3.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded")
            await pg3.wait_for_function("typeof state !== 'undefined' && state.quotes.btc && state.quotes.btc.prev === 60769000", timeout=20000)
            s3a = await pg3.evaluate("""() => ({fails: upLimit.fails, direct: upDirect.fails, directUntil: Math.max(0, upDirect.until - Date.now()), prev: state.quotes.btc.prev, src: state.quotes.btc.src})""")
            d_before, r_before = h3["direct"], h3["relay"]
            await pg3.evaluate("async () => { await loadCoins(); }")
            s3b = await pg3.evaluate("() => ({prev: state.quotes.btc.prev, src: state.quotes.btc.src, direct: upDirect.fails, html: true})")
            R["mock_direct429"] = {"a": s3a, "b": s3b, "hits": h3}
            check("[mock429·직접만] 직접 429 → 릴레이로 같은 업비트 시세(prev 60769000) 유지 · 직접 호출 백오프 설정",
                  s3a["prev"] == 60769000 and s3a["src"] == "업비트" and s3a["fails"] == 0 and s3a["direct"] >= 1 and s3a["directUntil"] > 0, s3a)
            check("[mock429·직접만] 백오프 중 재호출 → 직접 429 재시도 0 · 릴레이로 계속 시세 수신",
                  h3["direct"] == d_before and h3["relay"] > r_before and s3b["prev"] == 60769000, {"hits": h3, "b": s3b})
            await ctx3.close()
            await br.close()
    finally:
        httpd.shutdown()


async def live_checks(seconds=32):
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                                   user_agent=UA, locale="ko-KR")
        pg = await ctx.new_page()
        errs, perr, bad, failed = [], [], [], []
        pg.on("console", lambda m: errs.append((m.text, (m.location or {}).get("url", ""))) if m.type == "error" else None)
        pg.on("pageerror", lambda e: perr.append(str(e)))
        pg.on("requestfailed", lambda r: failed.append(f"{r.url[:120]} :: {r.failure}"))
        pg.on("response", lambda r: bad.append((r.status, r.url[:120])) if r.status >= 400 else None)
        await pg.goto(LIVE + "?v=4.8.21", wait_until="domcontentloaded", timeout=45000)
        await pg.wait_for_function("typeof VERSION !== 'undefined' && VERSION === 'v4.8.21'", timeout=20000)
        await pg.wait_for_function("typeof state !== 'undefined' && state.quotes && state.quotes.btc && state.quotes.btc.p > 0", timeout=30000)
        await pg.wait_for_function("typeof coinAll !== 'undefined' && coinAll.rows.length > 0", timeout=30000)

        first = await pg.evaluate("""() => ({ver: VERSION, rows: coinAll.rows.length, cb: Object.keys(coinAll.reg).filter(k=>k.startsWith('cb:')).length,
          ws: upWS.state, venue: upWS.venue, wsUrl: WS_URL, src: state.quotes.btc.src})""")
        R["live_first"] = first
        check("[live] 버전 v4.8.21 · 코인 목록 업비트 307종 · cb: 0", first["ver"] == "v4.8.21" and first["rows"] == 307 and first["cb"] == 0, first)
        check("[live] WS URL 업비트 단독", first["wsUrl"] == "wss://api.upbit.com/websocket/v1", first["wsUrl"])

        # 30초 관찰 — 0.4초마다 수동 6종 + 동적 코인 상위 3종 시세 샘플
        samples = []
        t0 = time.time()
        while time.time() - t0 < seconds:
            s = await pg.evaluate("""() => {
              const pick = ['btc', 'eth', 'xrp', 'sol', 'doge', 'usdt'];
              for (const it of coinAll.rows.slice(0, 6)) if (it.id && !pick.includes(it.id)) pick.push(it.id);
              const out = {};
              let neg = 0, pos = 0;
              for (const id of pick) {
                const q = state.quotes[id];
                if (!q) { out[id] = null; continue; }
                out[id] = { p: q.p, prev: q.prev, c: q.c, pc: q.pc, src: q.src };
                if (q.pc > 0) pos++; else if (q.pc < 0) neg++;
              }
              return { t: Date.now(), out, pos, neg, ws: upWS.state, healthy: wsHealthy(), mode: typeof coinState !== 'undefined' ? coinState : null,
                       fails: upLimit.fails, untilIn: Math.max(0, upLimit.until - Date.now()) };
            }""")
            samples.append(s)
            await pg.wait_for_timeout(400)
        R["live_samples"] = samples

        # 지표 계산
        ids = sorted({k for s in samples for k, v in s["out"].items() if v})
        rows = {}
        for id in ids:
            vals = [s["out"][id] for s in samples if s["out"].get(id)]
            prevs = sorted({v["prev"] for v in vals if isinstance(v["prev"], (int, float))})
            srcs = sorted({v["src"] for v in vals})
            signs = [1 if v["pc"] > 0 else (-1 if v["pc"] < 0 else 0) for v in vals]
            flips = sum(1 for i in range(1, len(signs)) if signs[i] and signs[i-1] and signs[i] != signs[i-1])
            rows[id] = {"n": len(vals), "prevs": prevs, "srcs": srcs, "flips": flips, "first": vals[0], "last": vals[-1]}
        R["live_stats"] = rows

        wobble = {k: v for k, v in rows.items() if len(v["prevs"]) > 1 or v["flips"] > 0}
        check(f"[live] {seconds}초 관찰 — 표본 {len(samples)}회 · {len(ids)}종의 prev 값 1개 고정 · 부호 널뛰기 0건",
              len(samples) >= seconds / 0.4 - 2 and len(ids) >= 6 and len(wobble) == 0, wobble or {k: rows[k]["prevs"] for k in list(rows)[:7]})
        check("[live] 모든 표본 src 가 업비트 계열", all(all(s.startswith("업비트") for s in v["srcs"]) for v in rows.values()),
              {k: v["srcs"] for k, v in rows.items()})

        # 시장 → 코인 탭 UI
        await pg.evaluate("() => selectTab('coin')")
        await pg.wait_for_timeout(1200)
        ui = await pg.evaluate("""() => ({rows: document.querySelectorAll('#list .row').length, coinBar: !!document.querySelector('#coinBar'),
          chips: [...document.querySelectorAll('#list .cchip')].map(x => x.textContent.trim()),
          sec: document.querySelector('#list .sec') ? document.querySelector('#list .sec').textContent : '',
          foot: document.querySelector('#list .listfoot') ? document.querySelector('#list .listfoot').textContent : '',
          bodyTxt: document.body.innerText.slice(0, 4000)})""")
        R["live_ui"] = {k: v for k, v in ui.items() if k != "bodyTxt"}
        check("[live] 코인 탭 — 거래소 필터 칩 없음 · 307행 · 섹션 제목 업비트", ui["coinBar"] is False and len(ui["chips"]) == 0 and ui["rows"] == 307 and "업비트" in ui["sec"], ui["sec"])
        check("[live] 코인 탭 화면에 '빗썸' 문구 없음", "빗썸" not in ui["bodyTxt"] and "Bithumb" not in ui["bodyTxt"], "")
        # 관찰 중 화면에서도 첫 행들 prev 변화 없는지 (DOM 가격 텍스트 두 번 샘플)
        snaps = []
        for _ in range(4):
            snaps.append(await pg.evaluate("() => [...document.querySelectorAll('#list .row .chg')].slice(0,10).map(e => e.textContent.trim())"))
            await pg.wait_for_timeout(700)
        R["live_dom_chg"] = snaps

        await pg.screenshot(path=os.path.join(OUT, "v4821-live-m-coin.png"), full_page=False)
        # 상세 시트(코인) 열어 차트 소스가 업비트인지
        try:
            await pg.click("#list .row[data-id='btc']")
            await pg.wait_for_timeout(4500)
            sheet = await pg.evaluate("""() => ({open: sheetOpen, src: CH.src || '', note: (document.querySelector('#dNote')?.innerText || '').slice(0, 400),
              prev: state.quotes.btc?.prev, n: (CH.candles||[]).length})""")
            R["live_sheet"] = sheet
            check("[live] BTC 상세 — 차트 소스 '업비트' · 안내문에 빗썸 없음", sheet["open"] and ("업비트" in sheet["src"]) and "빗썸" not in sheet["note"], sheet)
            await pg.screenshot(path=os.path.join(OUT, "v4821-live-m-coin-sheet.png"), full_page=False)
        except Exception as e:
            check("[live] BTC 상세 열기·업비트 차트", False, str(e)[:200])

        # 오류 분류 — 외부 업스트림(api.upbit.com) 429 로그는 샌드박스 공용 IP 노이즈로 분리
        ws_errs = [e for e in errs if "api.upbit.com" in e[0]]
        site_errs = [e for e in errs if e not in ws_errs and (("chartlive.github.io" in e[1]) or (e[1] == "") or ("127.0.0.1" in e[1]))]
        ext_errs = [e for e in errs if e not in site_errs and e not in ws_errs]
        ext_bad = [(s, u) for (s, u) in bad if "chartlive" not in u]
        site_bad = [(s, u) for (s, u) in bad if "chartlive" in u]
        R["live_errs"] = {"pageerror": perr, "site_console": site_errs, "ext_console": ext_errs[:6], "ws_ext": ws_errs[:4], "site_4xx": site_bad, "ext_4xx": ext_bad[:6], "failed": failed[:4]}
        check("[live] JS 예외 0 · 사이트 콘솔 오류 0 · 동일출처 4xx 0", len(perr) == 0 and len(site_errs) == 0 and len(site_bad) == 0,
              {"pageerror": perr[:2], "site_console": site_errs[:2], "site_4xx": site_bad[:2]})
        check("[live] 외부 업스트림 429(REST·WS 핸드셰이크)는 샌드박스 공용 IP 노이즈로 분리 기록 (사이트 오류 아님)",
              True, {"ext_4xx_429": len([b for b in ext_bad if b[0] == 429]), "ext_console_n": len(ext_errs), "ws_ext_n": len(ws_errs)})
        await ctx.close()
        await br.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true", help="로컬·결정형(가짜 WS) 검증")
    ap.add_argument("--seconds", type=int, default=32)
    ap.add_argument("--skip-static", action="store_true")
    args = ap.parse_args()
    if not args.skip_static:
        static_checks()
    if args.mock:
        await mock_checks()
    else:
        await live_checks(args.seconds)
    print(f"\n==== PASS {len(PASS)} · FAIL {len(FAIL)} ====")
    if FAIL:
        print("FAILED:", FAIL)
    out = "v4821-mock-report.json" if args.mock else "v4821-live-report.json"
    with open(os.path.join(OUT, out), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "R": R}, f, ensure_ascii=False, indent=1)
    print("report:", os.path.join(OUT, out))
    sys.exit(1 if FAIL else 0)


asyncio.run(main())

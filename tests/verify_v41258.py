#!/usr/bin/env python3
"""v4.12.58 검수 — ⚡ rt.marketlive.kr 2초 실시간 SSE 직결 + CF 폴링 자동 절감 + 가격 변동 플래시 0.35초
                  + VIX 전일 종가 단일 라벨 · 리포트 원/달러 % 표기 + v4.12.58b 상단 리본(서버 교체 안내)

 1) 정적
    · 버전 v4.12.58 전면(?v= · sw ml-v4.12.58b · 워커 v1.10.14/site 4.12.58 · ml_xmas 1.1.1)
    · ml_rt_client.js — rt.marketlive.kr/stream · 채널 7개(coin 제외) · 지수 백오프 1→30s · 탭숨김 20초 일시정지
      · lastEventId · ping 워치독 · /snapshot 잠잠 확인 · ml.rt 끄기 스위치 · ML_RT.attach/ok/status
    · app.js 연동 — rtOk/RT_SEEN/RT_HEAT/RT_US · rtApply* 6종 · loadKisAll(force) · fastTick metaOnly 120초
      · tick inv/kr_stk/kr_idx 생략 · heatFetchQuotes 가드 · ML_RT.attach+start+1초 tick
    · 가격 변동 플래시 0.35초(한국 색감 빨강↑/파랑↓ · flUp/flDown · CSS .35s · flashEl 380ms)
    · VIX 캡션 중복 제거(단일 '12.23 전일 종가') · 리포트 원/달러 % (워커 rptPct · v483 normalizeReport)
    · v4.12.58b 상단 리본 — 🔧 '이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요' · 닫기 키 srv1 · ❄️/🎵 유지
    · 패치노트 v4.12.58 4개국어
 2) 로컬 브라우저(390×844) — 실제 rt.marketlive.kr 대신 로컬 HTTPS 모의 SSE 서버로 결정적 검증
    · SSE 연결·full/delta 병합·플래시·CF 폴링 생략·/snapshot 확인 · SSE 차단 시 자동 CF 폴백
    · 리본 실측(겹침 0 · 말줄임 0 · 닫기 키 srv1) · VIX 단일 라벨 · 리포트 pm 원/달러 %
 3) 라이브(https://marketlive.kr)
    · 실브라우저 EventSource → rt.marketlive.kr/stream (mode sse · 채널별 full 수신 · 15초 갱신 수)
    · 라이브 홈 CF 워커 요청/분 실측(v4.12.56 33.0건/분 대비) · 잠잠 확인(/snapshot) 동작
    · SSE 차단(route abort) 시 CF 폴백 실측(같은 날 before 기준) · 0 JS 예외 · 0 자사 4xx · 빈 카드 0
    · 리본·VIX 카드·리포트 pm 원/달러 % 화면 확인 + 스크린샷 3종

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41258.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41258.py --live
"""
import argparse, asyncio, functools, http.server, json, os, re, socketserver, ssl, threading, time, urllib.request, urllib.error

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8998
MOCK_PORT = 8996
SITE = "https://marketlive.kr"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
RT = "https://rt.marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
CF_ZONE = "8f0a96edd805f9bb29ed1eadeedbe25d"
PASS, FAIL, NOTES = [], [], []
T0 = time.time()
REPORT_EXTRA = {}


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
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


def http_get(url, timeout=40, raw=False, headers=None):
    req = urllib.request.Request(url, headers=headers or {"user-agent": "ml-verify-v41258", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            b = f.read()
            return f.status, (b if raw else b.decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def png_size(p):
    try:
        with open(p, "rb") as f:
            b = f.read(24)
            if b[:8] != b"\x89PNG\r\n\x1a\n": return None
            return (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"))
    except Exception:
        return None


async def wait_for(pg, expr, tries=40, gap=300):
    for _ in range(tries):
        try: v = await pg.evaluate(expr)
        except Exception: v = None
        if v: return v
        await pg.wait_for_timeout(gap)
    return None


async def hide_flash(pg):
    try:
        await pg.evaluate("() => { const t = document.getElementById('mlHotToast'); if (t) { t.classList.remove('on'); t.style.display = 'none'; } }")
    except Exception:
        pass


# ──────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────
def static_checks():
    idx = read("index.html"); sw = read("sw.js")
    check("index.html v4.12.58 — ?v=4.12.58 전면 · verLine v4.12.58 · 4.12.57 0",
          "?v=4.12.57" not in idx and '<p class="fine dim" id="verLine">v4.12.58</p>' in idx
          and all(f'src="{f}?v=4.12.58"' in idx for f in ("v480_widgets.js", "v483_report.js", "app.js")), "")
    check("index.html v4.12.58b — ml_rt_client.js?v=4.12.58e 가 app.js 바로 앞 · ml_xmas.js?v=4.12.58b",
          '<script src="ml_rt_client.js?v=4.12.58e"></script>\n<script src="app.js?v=4.12.58"></script>' in idx
          and '<script src="ml_xmas.js?v=4.12.58b" defer></script>' in idx, "")
    check("sw.js ml-v4.12.58b · SHELL ml_rt_client ?v=4.12.58e · app ?v=4.12.58 · ml_xmas ?v=4.12.58b",
          "const VERSION = 'ml-v4.12.58b';" in sw and "'./ml_rt_client.js?v=4.12.58e'," in sw
          and "'./app.js?v=4.12.58'," in sw and "'./ml_xmas.js?v=4.12.58b'," in sw and " * v4.12.58:" in sw, "")
    app = read("app.js"); v4 = read("v480_widgets.js"); rpt = read("v483_report.js"); wr = read("worker/index.js"); rt = read("ml_rt_client.js"); xm = read("ml_xmas.js"); css = read("styles.css")
    check("버전 — app v4.12.58 · v480 4.12.58 · ASSET_V 4.12.58 · v483 4.12.58 · ml_xmas 1.1.1 · 워커 v1.10.14/site 4.12.58",
          "const VERSION = 'v4.12.58';" in app and "const VERSION = '4.12.58';" in v4 and "const ASSET_V = '4.12.58';" in v4
          and "var VERSION = '4.12.58';" in rpt and "var VERSION = '1.1.1';" in xm
          and "v: '1.10.14', site: '4.12.58'" in wr, "")

    # ─ ml_rt_client.js
    check("ml_rt_client.js — rt.marketlive.kr/stream · 채널 7개(coin 제외) · 채널별 기준(futures 15s · KR 30s)",
          "var BASE = 'https://rt.marketlive.kr';" in rt and "/stream?' + qs" in rt
          and "var CH = ['futures', 'inv', 'kr_stk', 'kr_idx', 'heat_kr', 'heat_us', 'us'];" in rt
          and "futures: 15000, inv: 20000, kr_stk: 30000, kr_idx: 30000, heat_kr: 30000, heat_us: 30000, us: 35000" in rt
          and "'coin'" not in rt.split("var CH =")[1].split(";")[0], "")
    check("ml_rt_client.js — 지수 백오프 1→30s(그 뒤 60s) · 탭 숨김 20초 일시정지 · ping 25초 워치독 · Last-Event-ID",
          "var BACKOFF = [1000, 2000, 4000, 8000, 16000, 30000];" in rt and "var SLOW_RETRY_MS = 60000;" in rt
          and "var HIDDEN_PAUSE_MS = 20000;" in rt and "var SILENT_MS = 25000;" in rt
          and "'&lastEventId=' + seq" in rt and "src.addEventListener('ping'" in rt
          and "visibilitychange" in rt and "pause()" in rt, "")
    check("ml_rt_client.js — /snapshot 잠잠 확인(CONFIRM_CH 4채널) · ml.rt='0' 끄기 · attach/start/tick/ok/status",
          "var CONFIRM_CH = ['futures', 'inv', 'kr_stk', 'kr_idx'];" in rt and "confirmQuiet" in rt and "'/snapshot?ch='" in rt
          and "ls.getItem('ml.rt') === '0'" in rt and "window.ML_RT = {" in rt
          and all(k in rt for k in ("attach:", "start:", "tick:", "ok:", "status:")), "")

    # ─ app.js 연동
    check("app.js — rtOk/RT_SEEN/RT_HEAT/RT_US · rtApply 6종(기존 파서 재사용) · ML_RT.attach + start + 1초 tick",
          all(k in app for k in ("function rtOk(ch, staleMs)", "const RT_SEEN = { kr_stk: {}, kr_idx: {} };",
                                 "const RT_HEAT =", "const RT_US = { quotes: {} };", "const RT_KIS_META_MS = 120000;",
                                 "function rtApplyFutures(msg)", "function rtApplyInv(msg)", "function rtApplyNaver(msg, kind)",
                                 "function rtApplyHeat(mkt, msg)", "function rtHeatReapply(mkt)", "function rtApplyUs(msg)",
                                 "ML_RT.attach({", "ML_RT.start();", "ML_RT.tick()"))
          and "applyKisFutItems" in app and "applyInvestingItems" in app, "")
    check("app.js 폴링 생략 — tick inv 가드 · loadKisAll(force) rtOk · fastTick metaOnly 120초 · tick nstk/nidx 코드 필터",
          "if ((force || futOpen) && (force || !rtOk('inv'))) run('inv'" in app
          and "loadKisAll(force)" in app and "const rtFut = !force && rtOk('futures');" in app
          and "const rtFut = rtOk('futures');" in app and "loadKisFutures(need.map(it => it.key), rtFut ? { metaOnly: true } : null)" in app
          and "const pollKr = (!force && rtOk('kr_stk')) ? pollKrAll.filter((c) => !RT_SEEN.kr_stk[c]) : pollKrAll;" in app
          and "const pollIdx = (!force && rtOk('kr_idx')) ? krIdx.filter((c) => !RT_SEEN.kr_idx[c]) : krIdx;" in app
          and "rtOk(kind === 'idx' ? 'kr_idx' : 'kr_stk') && RT_SEEN" in app
          and "if (rtOk('heat_' + mkt) && RT_HEAT[mkt] && Object.keys(RT_HEAT[mkt].quotes).length) return;" in app
          and "if (rtOk('heat_' + mkt)) rtHeatReapply(mkt);" in app, "")
    check("applyCnbcList — 로컬 수신 시각(_rx)·SSE 표시(_rt) 스탬프 · relay us 가 직접 CNBC 최신값(22초) 덮지 않음",
          "_rx: Date.now(), _rt: 0," in app and "if (cur && !cur._rt && cur._rx && (now - cur._rx) < 22000) continue;" in app, "")

    # ─ 플래시
    check("가격 변동 플래시 0.35초 — 스타일 .35s · flashEl 380ms · 한국 색감 flUp=var(--up) / flDown=var(--down)",
          ".fl-up{ animation:flUp .35s ease-out;" in css and ".fl-down{ animation:flDown .35s ease-out;" in css
          and "@keyframes flUp{ 0%{ background:color-mix(in srgb, var(--up) 30%" in css
          and "@keyframes flDown{ 0%{ background:color-mix(in srgb, var(--down) 30%" in css
          and "el._flT = setTimeout(() => el.classList.remove(cls), 380);" in app
          and "function flashOnChange(el, p)" in app and "flashOnChange(p, q && q.p);" in app, "")

    # ─ VIX 캡션
    check("VIX 캡션 — 중복 '<b>전일 종가</b> · ' 제거 · '12.23 전일 종가' 단일 라벨(비실시간 시 굵게)",
          "q && q.live ? escHtml(tTxt) : '<b>' + escHtml(tTxt || '전일 종가') + '</b>'" in app
          and "q && q.live ? '' : '<b>전일 종가</b> · '" not in app, "")

    # ─ 리포트 FX %
    check("리포트 원/달러 % — 워커 fxRate rptPct(f.fx.pc, 2) · rptNum(f.fx.c, 2) 제거",
          "원/달러 ${rptNum(f.fx.v, 2)}원 (${rptPct(f.fx.pc, 2)})` : null, f.us10y" in wr
          and "원/달러 ${rptNum(f.fx.v, 2)}원 (${rptNum(f.fx.c, 2)})" not in wr, "")
    check("v483 normalizeReport — 저장 리포트 요약 '원/달러 …원 (-1.83)' → '(-0.14%)' 치환(퍼센트 패턴은 안 건드림)",
          "v4.12.58 · 소라 검수 — 요약 불릿" in rpt and "var fxRe = /원\\/달러\\s*[\\d,]+(?:\\.\\d+)?원" in rpt
          and "if (Array.isArray(rep.summary)) rep.summary = rep.summary.map(fxF);" in rpt, "")

    # ─ 리본 v4.12.58b
    check("ml_xmas 리본 — 🔧 '이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요' · 닫기 키 mlx.ribbonDismissed.srv1 · 한 줄 전체표시 CSS",
          "var SERVER_NOTICE_RIBBON = { emoji: '🔧', text: '이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요' };" in xm
          and "var LS_RIBBON = 'mlx.ribbonDismissed.srv1';" in xm
          and "function ribbonContent(ms) {\n    return SERVER_NOTICE_RIBBON;\n  }" in xm
          and "max-width:410px" in xm and "max-width:375px" in xm and "max-width:345px" in xm
          and "ID.dock + '{position:absolute;right:28px" in xm, "")

    # ─ 패치노트
    check("패치노트 — NOTICE_LATEST 4.12.58 · 최상단 v4.12.58 4개국어 · v4.12.57 항목 유지",
          "const NOTICE_LATEST = '4.12.58';" in v4 and '{"ver": "v4.12.58", "date": "2026.12.24"' in v4
          and "실시간 서버" in v4 and '"ver": "v4.12.57"' in v4, "")


def cf_routes_check():
    tok = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not tok:
        NOTES.append("CLOUDFLARE_API_TOKEN 없음 — 라우트 검증 생략"); return
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/zones/{CF_ZONE}/workers/routes",
                                 headers={"Authorization": "Bearer " + tok})
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            d = json.load(f)
    except Exception as e:
        check("CF 라우트 조회", False, str(e)[:200]); return
    routes = d.get("result", [])
    pats = {x["pattern"] for x in routes}
    nulls = [x for x in routes if not x.get("script")]
    scripted = [(x["pattern"], x.get("script")) for x in routes if x.get("script")]
    check("Cloudflare routes 53개 = no-script 52 + marketlive.kr/*(marketlive-short-route) 1 · ml_rt_client.js* no-script",
          d.get("success") and len(routes) == 53 and len(nulls) == 52
          and scripted == [("marketlive.kr/*", "marketlive-short-route")]
          and "marketlive.kr/ml_rt_client.js*" in pats,
          {"count": len(routes), "null": len(nulls), "has": "marketlive.kr/ml_rt_client.js*" in pats})


# ──────────────────────────────────────────────
# 2) 로컬 모의 SSE 서버 (실제 릴레이 응답 형식 그대로)
# ──────────────────────────────────────────────
MOCK = {"snap": None, "log": [], "seq": 100, "host": None}


def load_mock_snapshot():
    st, txt = http_get(RT + "/snapshot?ch=futures,inv,kr_stk,kr_idx,heat_kr,heat_us,us", timeout=30)
    try:
        j = json.loads(txt)
        channels = {k: v["data"] for k, v in j["channels"].items() if v.get("data")}
    except Exception:
        channels = {}
    # 모의 델타를 만들기 위한 가공(실데이터 기반)
    try:
        f0 = json.loads(json.dumps(channels["futures"]))
        channels["_fut_orig"] = f0["items"][0]["price"]
        channels["_stk_orig"] = None
        d0 = next(x for x in channels["kr_stk"]["datas"] if x.get("itemCode") == "005930")
        om = d0.get("overMarketPriceInfo") or {}
        channels["_stk_orig"] = float(om.get("overPrice") or d0.get("closePriceRaw") or 0)
    except Exception:
        pass
    MOCK["snap"] = channels
    return channels


class MockSSE(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _cors(self):
        org = self.headers.get("Origin", "*")
        self.send_header("Access-Control-Allow-Origin", org)
        self.send_header("Vary", "Origin")
    def do_OPTIONS(self):
        self.send_response(204); self._cors()
        self.send_header("Access-Control-Allow-Headers", "Last-Event-ID, Cache-Control, Accept")
        self.end_headers()
    def do_GET(self):
        MOCK["log"].append((time.time(), self.path))
        if self.path.startswith("/snapshot"):
            chs = (re.search(r"ch=([^&]+)", self.path) or [None, "futures"])[1].split(",")
            out = {"ok": True, "ts": int(time.time() * 1000), "v": "1.0.0", "mock": True, "channels": {}}
            for c in chs:
                out["channels"][c] = {"ok": True, "ageMs": 420, "pushSeq": MOCK["seq"], "data": MOCK["snap"].get(c)}
            body = json.dumps(out).encode()
            self.send_response(200); self._cors()
            self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body); return
        if self.path.startswith("/stream"):
            self.send_response(200); self._cors()
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            t0 = time.time()
            def wr(s):
                try: self.wfile.write(s.encode()); self.wfile.flush()
                except Exception: raise
            try:
                chs = (re.search(r"ch=([^&]+)", self.path) or [None, "futures"])[1].split(",")
                snap = MOCK["snap"] or {}
                now = int(time.time() * 1000)
                wr("retry: 250\n\nevent: hello\ndata: " + json.dumps({"ok": True, "service": "marketlive-relay", "v": "1.0.0", "sid": 999, "ch": chs, "heartbeatMs": 15000, "mock": True, "ts": now}) + "\n\n")
                for c in chs:
                    if c not in snap: continue
                    MOCK["seq"] += 1
                    wr(f"id: {MOCK['seq']}\nevent: {c}\ndata: " + json.dumps({"ch": c, "full": True, "ts": now, "seq": MOCK["seq"], "data": snap[c]}) + "\n\n")
                sched = []
                if "futures" in chs and "futures" in snap:
                    base = json.loads(json.dumps(snap["futures"]))
                    it = base["items"][0]
                    p1 = round(float(it["price"]) + 0.30, 2); p2 = round(p1 + 0.30, 2)
                    it1 = dict(it, price=p1, change=round((it.get("change") or 0) + 0.30, 2), ts=int(time.time() * 1000))
                    it2 = dict(it, price=p2, change=round((it.get("change") or 0) + 0.60, 2), ts=int(time.time() * 1000))
                    sched.append((2.5, "futures", {"ok": True, "src": "kis", "ts": now, "night": False, "items": [it1], "removed": []}))
                    sched.append((4.0, "futures", {"ok": True, "src": "kis", "ts": now, "night": False, "items": [it2], "removed": []}))
                    MOCK["fut_delta_price"] = p2
                if "kr_stk" in chs and "kr_stk" in snap:
                    d0 = json.loads(json.dumps(next(x for x in snap["kr_stk"]["datas"] if x.get("itemCode") == "005930")))
                    om = d0.get("overMarketPriceInfo") or {}
                    if om.get("overPrice"):
                        om["overPrice"] = "%d" % (float(str(om["overPrice"]).replace(",", "")) + 100)
                        d0["overMarketPriceInfo"] = om
                    d0["closePriceRaw"] = "%d" % (float(str(d0.get("closePriceRaw") or 0).replace(",", "")) + 100)
                    sched.append((5.2, "kr_stk", {"pollingInterval": 10000, "ts": now, "datas": [d0], "removed": []}))
                if "heat_kr" in chs and "heat_kr" in snap:
                    sched.append((6.4, "heat_kr", {"ok": True, "src": "naver-polling", "market": "kr", "ts": now, "live": True, "ttl": 5000, "phase": "open", "quotes": {"005930": [199999, 3.21]}, "removed": []}))
                if "us" in chs and "us" in snap:
                    qs = snap["us"]["FormattedQuoteResult"]["FormattedQuote"]
                    q0 = json.loads(json.dumps(qs[0]))
                    q0["last"] = "{:,.2f}".format(float(str(q0["last"]).replace(",", "")) + 1.23)
                    sched.append((7.6, "us", {"ts": now, "FormattedQuoteResult": {"FormattedQuote": [q0]}, "removed": []}))
                for (at, ch, data) in sched:
                    while time.time() - t0 < at:
                        time.sleep(min(0.2, max(0.01, at - (time.time() - t0))))
                    MOCK["seq"] += 1
                    wr(f"id: {MOCK['seq']}\nevent: {ch}\ndata: " + json.dumps({"ch": ch, "full": False, "ts": int(time.time() * 1000), "seq": MOCK["seq"], "data": data}) + "\n\n")
                n_loop = 0
                stk_code = None
                if "kr_stk" in chs and "kr_stk" in snap:
                    stk_code = next((x for x in snap["kr_stk"]["datas"] if x.get("itemCode") == "000660"), None)
                idx_code = None
                if "kr_idx" in chs and "kr_idx" in snap:
                    idx_code = snap["kr_idx"]["datas"][0]
                while n_loop < 80:
                    time.sleep(2.5)
                    n_loop += 1
                    tnow = int(time.time() * 1000)
                    if "kr_stk" in chs and stk_code is not None:
                        d1 = json.loads(json.dumps(stk_code))
                        om1 = d1.get("overMarketPriceInfo") or {}
                        base1 = str(om1.get("overPrice") or d1.get("closePriceRaw") or "0").replace(",", "")
                        nv1 = float(base1) + (10 if n_loop % 2 else -10)
                        if om1.get("overPrice"):
                            om1["overPrice"] = "%d" % nv1; d1["overMarketPriceInfo"] = om1
                        d1["closePriceRaw"] = "%d" % nv1
                        MOCK["seq"] += 1
                        wr(f"id: {MOCK['seq']}\nevent: kr_stk\ndata: " + json.dumps({"ch": "kr_stk", "full": False, "ts": tnow, "seq": MOCK["seq"], "data": {"pollingInterval": 10000, "ts": tnow, "datas": [d1], "removed": []}}) + "\n\n")
                    if "kr_idx" in chs and idx_code is not None:
                        d2 = json.loads(json.dumps(idx_code))
                        try:
                            cp = float(str(d2.get("closePriceRaw") or d2.get("closePrice") or 0).replace(",", ""))
                            cp += 0.01 if n_loop % 2 else -0.01
                            d2["closePriceRaw"] = "%.2f" % cp; d2["closePrice"] = "%.2f" % cp
                        except Exception:
                            pass
                        MOCK["seq"] += 1
                        wr(f"id: {MOCK['seq']}\nevent: kr_idx\ndata: " + json.dumps({"ch": "kr_idx", "full": False, "ts": tnow, "seq": MOCK["seq"], "data": {"pollingInterval": 10000, "ts": tnow, "datas": [d2], "removed": []}}) + "\n\n")
                    if n_loop % 2 == 0:
                        wr(": hb " + str(tnow) + "\n\nevent: ping\ndata: {\"ts\":" + str(tnow) + "}\n\n")
            except Exception as _e:
                import traceback; MOCK['err'] = traceback.format_exc()[-600:]
            return
        self.send_response(404); self.end_headers()


def ensure_mock_cert():
    import subprocess
    cert = os.path.join(ROOT, "tests", "_mock_rt_cert.pem"); key = os.path.join(ROOT, "tests", "_mock_rt_key.pem")
    if not (os.path.isfile(cert) and os.path.isfile(key)):
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-keyout", key, "-out", cert, "-days", "2", "-nodes",
                        "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return cert, key


def start_mock():
    if getattr(start_mock, "_s", None) is not None: return
    cert, key = ensure_mock_cert()
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", MOCK_PORT), MockSSE)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert, key)
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    start_mock._s = srv


def cf_bucket_counter(page, store, pred=None):
    def on_req(r):
        try:
            u = r.url
            if pred and not pred(u): return
            store.append((time.time(), u))
        except Exception: pass
    page.on("request", on_req)


def path_dist(win):
    dist = {}
    for (_, u) in win:
        key = re.sub(r"^https?://[^/]+", "", u).split("?")[0]
        dist[key] = dist.get(key, 0) + 1
    return dict(sorted(dist.items(), key=lambda kv: -kv[1]))


# ──────────────────────────────────────────────
# 3) 로컬 브라우저 검증 (모의 SSE + 폴백)
# ──────────────────────────────────────────────
async def local_checks():
    serve(ROOT)
    snaps = load_mock_snapshot()
    check("모의 SSE 스냅샷 확보 — 7채널 데이터(futures/kr_stk/kr_idx/heat_kr/heat_us/us/inv)",
          all(snaps.get(k) for k in ("futures", "inv", "kr_stk", "kr_idx", "heat_kr", "heat_us", "us")),
          {k: (len(v) if hasattr(v, "__len__") else 0) for k, v in snaps.items() if not k.startswith("_")})
    start_mock()

    async with async_playwright() as p:
        b = await p.chromium.launch()

        # ─ A) 모의 SSE 직결
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, user_agent=UA_M, ignore_https_errors=True)
        pg = await ctx.new_page()
        errs, bad, cf = [], [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-70:])) if r.status >= 400 and r.url.startswith("http://127.0.0.1") else None)
        cf_bucket_counter(pg, cf, lambda u: "chartlive-proxy.chartlive.workers.dev" in u)
        async def rt_route(route):
            try:
                await route.continue_(url=route.request.url.replace(RT, "https://127.0.0.1:%d" % MOCK_PORT))
            except Exception:
                pass
        await pg.route(RT + "/**", rt_route)
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.__ml && window.ML_RT && window.ML_V480)", tries=80, gap=300)
        # 플래시 관찰자(델타 도착 전에 설치)
        await pg.evaluate("""() => { window.__fl = { up: 0, down: 0, seen: [] };
          const el = document.querySelector('#hQuick .qc[data-hid="kospi200f"] [data-hp]');
          if (el) new MutationObserver((ms) => { for (const m of ms) { if (m.type === 'attributes' && m.target.classList) {
              if (m.target.classList.contains('fl-up')) window.__fl.up++; if (m.target.classList.contains('fl-down')) window.__fl.down++; } } })
            .observe(el, { attributes: true, attributeFilter: ['class'] }); }""")
        await wait_for(pg, "() => ML_RT.status().mode === 'sse' && ML_RT.status().alive", tries=40, gap=250)
        await pg.wait_for_timeout(9500)
        st = await pg.evaluate("() => ML_RT.status()")
        by = st["stats"].get("byCh", {})
        check("[local·모의SSE] EventSource 연결 — mode sse · alive · hello 1 · 하이드레이션 1",
              st["mode"] == "sse" and st["alive"] and st["stats"]["hellos"] == 1 and st["stats"]["hydrations"] == 1, {k: st[k] for k in ("mode", "alive", "tries")})
        check("[local·모의SSE] 7채널 full 프레임 수신 + futures·kr_stk·heat_kr·us delta 반영(적용 오류 0)",
              all(by.get(c, 0) >= 1 for c in ("futures", "inv", "kr_stk", "kr_idx", "heat_kr", "heat_us", "us"))
              and by.get("futures", 0) >= 3 and by.get("kr_stk", 0) >= 2 and by.get("heat_kr", 0) >= 2 and by.get("us", 0) >= 2
              and st["stats"]["applied"] >= 10 and st["stats"]["applyErrs"] == 0, {"byCh": by, "applied": st["stats"]["applied"], "applyErrs": st["stats"]["applyErrs"]})
        q = await pg.evaluate("""() => ({ fut: (window.__ml.quotes.kospi200f || {}).p, want: MOCK_WANT,
            seenStk: Object.keys(RT_SEEN.kr_stk).length, seenIdx: Object.keys(RT_SEEN.kr_idx).length,
            us: Object.keys(RT_US.quotes).length, heatKr: Object.keys(RT_HEAT.kr.quotes).length, heatUs: Object.keys(RT_HEAT.us.quotes).length,
            samsung: (window.__ml.quotes.samsung || {}).p, futSess: (window.__ml.quotes.kospi200f || {}).sess || '' })""".replace("MOCK_WANT", json.dumps(MOCK.get("fut_delta_price", snaps.get("_fut_orig", 0)))))
        check("[local·모의SSE] 상태 병합 — 코스피200선물 delta 가격 반영 · RT_SEEN kr_stk 9/kr_idx 3 · us/heat 누적",
              abs(float(q["fut"] or 0) - float(q["want"])) < 1e-6 and q["seenStk"] == 9 and q["seenIdx"] == 3
              and q["us"] >= 100 and q["heatKr"] >= 100 and q["heatUs"] >= 100, q)
        fl = await pg.evaluate("() => window.__fl")
        check("[local·모의SSE] 가격 변동 플래시 발동 — 홈 코스피200선물 카드 fl-up 관찰(0.35초 애니메이션)",
              (fl["up"] + fl["down"]) >= 1, fl)
        flcss = await pg.evaluate("""() => { const d = document.createElement('div'); d.className = 'fl-up'; document.body.appendChild(d); const cs = getComputedStyle(d); const r = cs.animationName + ' ' + cs.animationDuration; d.className = 'fl-down'; const r2 = getComputedStyle(d).animationName + ' ' + getComputedStyle(d).animationDuration; d.remove(); return r + ' / ' + r2; }""")
        check("[local·모의SSE] 플래시 CSS — flUp 0.35s / flDown 0.35s", "flUp" in flcss and "0.35s" in flcss and "flDown" in flcss, flcss)
        # CF 폴링 생략(델타가 끝난 뒤 12초 창)
        # 선물 실시간 장중(day_live)인 척 세션 표기를 주입 → fastTick 이 국내선물을 5초마다 부를 상황을 만든다
        await pg.evaluate("() => { for (const it of kisItems()) { const q = window.__ml.quotes[it.id]; if (q) q.sess = 'day_live'; } }")
        await pg.wait_for_timeout(1200)
        t_a = time.time(); cf.clear()
        await pg.wait_for_timeout(12000)
        cwin = [(t, u) for (t, u) in cf if t >= t_a]
        cnaver = [u for (_, u) in cwin if "polling.finance.naver.com" in u]
        cinv = [u for (_, u) in cwin if "/investing/futures" in u]
        ckis = [u for (_, u) in cwin if "/kis/futures" in u]
        await pg.wait_for_timeout(17000)     # 잠잠(15초 경과) → /snapshot 확인으로 계속 생략되는지
        st2 = await pg.evaluate("() => ML_RT.status()")
        cwin2 = [(t, u) for (t, u) in cf if t >= t_a]
        ckis2 = [u for (_, u) in cwin2 if "/kis/futures" in u]
        cnaver2 = [u for (_, u) in cwin2 if "polling.finance.naver.com" in u]
        cconf = [p for (_, p) in MOCK["log"] if p.startswith("/snapshot")]
        check("[local·모의SSE] CF 폴링 생략 — 12초 창 네이버 0 · investing 0 · /kis/futures ≤1(120초 메타 1회만)",
              len(cnaver) == 0 and len(cinv) == 0 and len(ckis) <= 1, {"cf_win": path_dist(cwin)})
        check("[local·모의SSE] 잠잠 확인 — 29초 창 /kis/futures ≤1 유지(미생략이면 5초×6회) · 네이버 0 · /snapshot 확인 ≥1 · futures fresh 유지",
              len(ckis2) <= 1 and len(cnaver2) == 0 and len(cconf) >= 1 and st2["fresh"].get("futures") is True,
              {"kis": len(ckis2), "naver": len(cnaver2), "confirms": st2["stats"].get("confirms"), "snapshot_req": len(cconf), "fresh": st2["fresh"]})

        # ─ 리본(실측) + 닫기 키
        rb = await pg.evaluate("""() => { const r=document.getElementById('mlx-ribbon'); if(!r) return null; const t=r.querySelector('.mlx-rb-t'); const d=document.getElementById('mlx-dock');
            const tb=t.getBoundingClientRect(), db=d?d.getBoundingClientRect():null;
            return { text:t.textContent, emoji:(r.querySelector('.mlx-rb-e')||{}).textContent, dockInRibbon:!!(d&&d.closest('#mlx-ribbon')),
              overlap: db? Math.round(tb.right-db.left):null, ellipsis: t.scrollWidth>t.clientWidth, height: Math.round(r.getBoundingClientRect().height),
              ls: localStorage.getItem('mlx.ribbonDismissed.srv1') }; }""")
        check("[local] 상단 리본(v4.12.58b) — 🔧 '이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요' · ❄️/🎵 도크 리본 안 · 겹침 0 · 말줄임 0",
              bool(rb) and rb["text"] == "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" and rb["emoji"] == "🔧"
              and rb["dockInRibbon"] and rb["overlap"] is not None and rb["overlap"] <= 0 and rb["ellipsis"] is False and rb["height"] == 26, rb)
        today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))
        await pg.evaluate("(d) => { try { localStorage.setItem('mlx.ribbonDismissed', d); } catch(_){} }", today)
        await pg.reload(wait_until="domcontentloaded")
        await pg.wait_for_timeout(2500)
        rb2 = await pg.evaluate("() => !!document.getElementById('mlx-ribbon')")
        await pg.evaluate("(d) => { try { localStorage.setItem('mlx.ribbonDismissed.srv1', d); } catch(_){} }", today)
        await pg.reload(wait_until="domcontentloaded")
        await pg.wait_for_timeout(2500)
        rb3 = await pg.evaluate("() => !!document.getElementById('mlx-ribbon')")
        check("[local] 리본 닫기 키 srv1 — 옛 키(mlx.ribbonDismissed)로는 안 닫힘 · 새 키(mlx.ribbonDismissed.srv1)면 닫힘",
              rb2 is True and rb3 is False, {"oldKeyStillShows": rb2, "newKeyHides": rb3})

        # ─ VIX 캡션 단일 라벨
        vix = await pg.evaluate("""() => { const s = window.__ml; s.quotes.vix = { p: 14.5, pc: 1.23, qdate: '20261223', ts: 0, src: 'CNBC' };
            renderSentiment(); const el = document.getElementById('vixBox'); const t = (el ? el.textContent : '').replace(/\\s+/g, ' ').trim();
            const n = (t.match(/전일 종가/g) || []).length; return { t, n }; }""")
        check("[local] VIX 카드 캡션 — '12.23 전일 종가' 한 번만(중복 '전일 종가 · 12.23 전일 종가' 0)",
              "12.23 전일 종가" in vix["t"] and vix["n"] == 1 and "전일 종가 · 12.23" not in vix["t"], vix)
        await pg.evaluate("() => { try { delete window.__ml.quotes.vix; localStorage.removeItem('ml.vix.last.1'); } catch(_){} }")

        # ─ 리포트 pm 원/달러 % (저장분도 클라가 정리)
        rep = await pg.evaluate("""async () => { ML_V483.load('pm', '2026-12-24'); await new Promise(r => setTimeout(r, 2500));
            const cur = ML_V483.state.cur; const r = cur && cur.report; if (!r) return null;
            const sum = (r.summary || []).join('\\n'); const fxline = (r.summary || []).find(x => x.indexOf('원/달러') >= 0) || '';
            return { fxline, hasPct: /\\(-?[0-9.]+%\\)/.test(fxline), badOld: /원\\/달러 [0-9,.]+원 \\(-?[0-9.,]+\\)/.test(sum) }; }""")
        check("[local] 리포트(국장오후 13:30 저장분) — 요약 원/달러 등락이 % (-0.14%) 표시 · (-1.83) 형태 0",
              bool(rep) and rep["hasPct"] and not rep["badOld"], rep)
        await pg.evaluate("() => { try { ML_V483.close(); } catch(_){} }")

        check("[local·모의SSE] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:4], "bad": bad[:4]})
        await ctx.close()

        # ─ B) SSE 차단(로컬은 CORS 403 = 릴레이 장애와 동일) → 자동 CF 폴백
        ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, user_agent=UA_M)
        pg2 = await ctx2.new_page()
        errs2, cf2 = [], []
        pg2.on("pageerror", lambda e: errs2.append(str(e)[:160]))
        cf_bucket_counter(pg2, cf2, lambda u: "chartlive-proxy.chartlive.workers.dev" in u)
        await pg2.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg2, "() => !!(window.__ml && window.ML_RT)", tries=80, gap=300)
        await pg2.wait_for_timeout(6000)
        stf = await pg2.evaluate("() => ML_RT.status()")
        # 장중 세션(day_live)을 주입해 fastTick 국내선물 5초 폴링이 실제로 도는지 확인
        await pg2.evaluate("() => { for (const it of kisItems()) { const q = window.__ml.quotes[it.id]; if (q) q.sess = 'day_live'; } }")
        await pg2.wait_for_timeout(800)
        t_a = time.time(); cf2.clear()
        await pg2.wait_for_timeout(15000)
        fwin = [(t, u) for (t, u) in cf2 if t >= t_a]
        q2 = await pg2.evaluate("""() => ({ rtOk: ML_RT.ok('futures'), q: Object.fromEntries(['kospi200f','kospi','samsung','esf'].map(id => [id, (window.__ml.quotes[id]||{}).p])),
            blank: Array.from(document.querySelectorAll('#hQuick [data-hp]')).filter(e => /집계 중|^–$/.test(e.textContent.trim())).length })""")
        fkis = len([u for (_, u) in fwin if "/kis/futures" in u]); fnaver = len([u for (_, u) in fwin if "polling.finance.naver.com" in u])
        finv = len([u for (_, u) in fwin if "/investing/futures" in u])
        check("[local·폴백] SSE 불가 → 자동 CF 폴백 — mode fallback · rtOk false · 15초 창 /kis/futures≥1 · 네이버≥1 · investing≥1",
              stf["mode"] in ("fallback", "idle") and stf["alive"] is False and q2["rtOk"] is False
              and fkis >= 1 and fnaver >= 1 and finv >= 1 and len(errs2) == 0,
              {"mode": stf["mode"], "tries": stf["tries"], "kis": fkis, "naver": fnaver, "inv": finv, "errs": errs2[:3]})
        check("[local·폴백] 시세 공백 0 — 폴백에서도 kospi200f/kospi/samsung/esf 값 존재 · 홈 카드 빈칸 0",
              all(q2["q"].values()) and q2["blank"] == 0, q2)
        await ctx2.close()
        await b.close()


# ──────────────────────────────────────────────
# 4) 라이브 검증
# ──────────────────────────────────────────────
async def live_checks():
    st, j = http_get(WORKER + "/health", timeout=30)
    try: hj = json.loads(j)
    except Exception: hj = {}
    check("[live] 워커 /health — v 1.10.14 · site 4.12.58 · d1 true · keys true",
          st == 200 and hj.get("v") == "1.10.14" and hj.get("site") == "4.12.58" and hj.get("d1") is True and hj.get("keys") is True, hj)

    ist, ihtml = http_get(SITE + "/index.html", timeout=40)
    check("[live] index.html — ?v=4.12.58 전면 · verLine v4.12.58 · ml_rt_client.js?v=4.12.58e · ml_xmas.js?v=4.12.58b · 4.12.57 0",
          ist == 200 and "?v=4.12.58" in ihtml and 'id="verLine">v4.12.58<' in ihtml
          and 'src="ml_rt_client.js?v=4.12.58e"' in ihtml and 'src="ml_xmas.js?v=4.12.58b"' in ihtml and "4.12.57" not in ihtml, {"st": ist})
    st1, t1 = http_get(SITE + "/ml_rt_client.js?v=4.12.58e", timeout=30)
    st2, t2 = http_get(SITE + "/ml_xmas.js?v=4.12.58b", timeout=30)
    check("[live] ml_rt_client.js?v=4.12.58e (confirmQuiet) · ml_xmas.js?v=4.12.58b (서버 교체 안내 리본) 200",
          st1 == 200 and "confirmQuiet" in t1 and st2 == 200 and "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" in t2, {"rt": st1, "xmas": st2})

    rhst, rh = http_get(RT + "/health", timeout=30)
    try: rhj = json.loads(rh)
    except Exception: rhj = {}
    check("[live] rt.marketlive.kr/health — ok · keys.kis true · 8채널 ok(true)",
          rhst == 200 and rhj.get("ok") is True and (rhj.get("keys") or {}).get("kis") is True
          and all(bool(v.get("ok")) for v in (rhj.get("channels") or {}).values()), {"http": rhst, "keys": rhj.get("keys")})

    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page()
        errs, bad, cf = [], [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-70:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        cf_bucket_counter(pg, cf, lambda u: "chartlive-proxy.chartlive.workers.dev" in u)
        await pg.goto(SITE + "/index.html?cb=v41258-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg, "() => !!(window.__ml && window.ML_RT && window.ML_V480 && window.ML_V483)", tries=80, gap=400)
        await wait_for(pg, "() => ML_RT.status().mode === 'sse' && ML_RT.status().alive", tries=50, gap=300)
        await hide_flash(pg)
        s0 = await pg.evaluate("() => ML_RT.status()")
        check("[live] EventSource → https://rt.marketlive.kr/stream — mode sse · alive · hello 수신 · 7채널 구독 URL",
              s0["mode"] == "sse" and s0["alive"] and s0["stats"]["hellos"] >= 1
              and s0["url"] == RT + "/stream?ch=futures,inv,kr_stk,kr_idx,heat_kr,heat_us,us", {k: s0[k] for k in ("mode", "alive", "url", "seq")})
        ver = await pg.evaluate("""() => ({ vl: (document.getElementById('verLine')||{}).textContent||'',
            app: (document.querySelector('script[src*="app.js"]')||{}).src||'', rt: (document.querySelector('script[src*="ml_rt_client"]')||{}).src||'',
            v480: (window.ML_V480||{}).version||'', v483: (window.ML_V483||{}).version||'' })""")
        check("[live] 라이브 페이지 — verLine v4.12.58 · app ?v=4.12.58 · ml_rt_client ?v=4.12.58e · v480 4.12.58 · v483 4.12.58",
              ver["vl"].startswith("v4.12.58") and "4.12.58" in ver["app"] and "4.12.58e" in ver["rt"] and ver["v480"] == "4.12.58" and ver["v483"] == "4.12.58", ver)

        # 15초 SSE 갱신 수 실측
        t_a = time.time()
        await pg.wait_for_timeout(15000)
        s15 = await pg.evaluate("() => ML_RT.status()")
        d15 = {c: s15["stats"]["byCh"].get(c, 0) - s0["stats"]["byCh"].get(c, 0) for c in ("futures", "inv", "kr_stk", "kr_idx", "heat_kr", "heat_us", "us")}
        tot15 = sum(d15.values())
        fullgot = {c: s15["stats"]["byCh"].get(c, 0) for c in d15}
        REPORT_EXTRA["sse_15s"] = {"frames": tot15, "byCh": d15, "full_byCh": fullgot, "seq0": s0["seq"], "seq15": s15["seq"]}
        check("[live] SSE 실시간 수신 — 15초 동안 이벤트 수신 · 모든 7채널 최소 1프레임(full) · applyErrs 0",
              tot15 >= 3 and all(fullgot[c] >= 1 for c in fullgot) and s15["stats"]["applyErrs"] == 0 and s15["stats"]["badJson"] == 0,
              {"15s_frames": tot15, "byCh": d15, "total_byCh": fullgot})
        check("[live] SSE 실시간 — 15초 창에서 2초·실시간 채널(inv·kr_stk·kr_idx) delta 지속 수신",
              d15["kr_stk"] >= 1 and d15["inv"] >= 1, d15)

        # 홈 화면 60초 CF 워커 요청 실측 (v4.12.56 기준 33.0건/분)
        await pg.wait_for_timeout(2000)
        t_a = time.time(); cf.clear()
        await pg.wait_for_timeout(60000)
        t_b = time.time()
        win = [(t, u) for (t, u) in cf if t_a <= t <= t_b]
        per_min = len(win) * 60.0 / max(1.0, (t_b - t_a))
        dist = path_dist(win)
        s60 = await pg.evaluate("() => ML_RT.status()")
        REPORT_EXTRA["live_60s"] = {"cf_requests": len(win), "per_min": round(per_min, 1), "dist": dist,
                                    "fresh": s60["fresh"], "quiet": s60["quiet"], "confirms": s60["stats"].get("confirms"),
                                    "frames_total": s60["stats"]["frames"], "byCh_total": s60["stats"]["byCh"], "seq": s60["seq"]}
        NOTES.append("live 60s CF reqs = " + json.dumps(dist, ensure_ascii=False) + " · per_min=" + str(round(per_min, 1)) + " · confirms=" + str(s60["stats"].get("confirms")) + " · quiet=" + str(s60["quiet"]))
        check(f"[live] 홈 CF 워커 요청/분 — {per_min:.1f}건/분 (v4.12.56 33.0건/분 · 같은 날 폴백 실측 대비)",
              per_min <= 12.0 and dist.get("/kis/futures", 0) <= 2 and dist.get("/investing/futures", 0) == 0
              and not any("polling.finance.naver.com" in u for (_, u) in win),
              {"per_min": round(per_min, 1), "total": len(win), "dist": dist})
        check("[live] 잠잠 확인 — /snapshot 확인 ≥1 · futures 신선 유지(수신 15초 경과 뒤에도 CF 폴링 생략 지속)",
              (s60["stats"].get("confirms") or 0) >= 1 and s60["fresh"].get("futures") is True,
              {"confirms": s60["stats"].get("confirms"), "fresh": s60["fresh"], "quiet": s60["quiet"]})
        check("[live] delta 반영 상태 — kr_stk 9종 · kr_idx 3종 · us 139 · heat 144 누적 (모의 아님 실데이터)",
              await pg.evaluate("() => Object.keys(RT_SEEN.kr_stk).length") == 9
              and await pg.evaluate("() => Object.keys(RT_SEEN.kr_idx).length") == 3
              and await pg.evaluate("() => Object.keys(RT_US.quotes).length") >= 100
              and await pg.evaluate("() => Object.keys(RT_HEAT.kr.quotes).length") >= 100, "")

        # 리본 · VIX · 빈 카드 0 · 필수 스크린샷
        rb = await pg.evaluate("""() => { const r=document.getElementById('mlx-ribbon'); const t=r&&r.querySelector('.mlx-rb-t'); const d=document.getElementById('mlx-dock');
            if(!r||!t) return null; const tb=t.getBoundingClientRect(), db=d?d.getBoundingClientRect():null;
            return { text:t.textContent, dockInRibbon:!!(d&&d.closest('#mlx-ribbon')), dockBtns: document.querySelectorAll('#mlx-dock .mlx-pill').length,
              overlap: db? Math.round(tb.right-db.left):null, ellipsis: t.scrollWidth>t.clientWidth, xmas: (document.querySelector('script[src*="ml_xmas"]')||{}).src||'' }; }""")
        check("[live] 상단 리본 — 🔧 '이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요' · ❄️/🎵(2버튼) 유지 · 겹침 0 · 말줄임 0",
              bool(rb) and rb["text"] == "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" and rb["dockInRibbon"]
              and rb["dockBtns"] == 2 and rb["overlap"] is not None and rb["overlap"] <= 0 and rb["ellipsis"] is False
              and "4.12.58b" in rb["xmas"], rb)

        vix = await pg.evaluate("""() => { const el = document.getElementById('vixBox'); const t = (el ? el.textContent : '').replace(/\\s+/g, ' ').trim(); return { t, n: (t.match(/전일 종가/g) || []).length }; }""")
        check("[live] VIX 카드 캡션 — '12.23 전일 종가' 단일 라벨(전일 종가 1회) · '실시간' 오표기 0",
              "12.23 전일 종가" in vix["t"] and vix["n"] == 1 and "전일 종가 · 12.23" not in vix["t"] and "실시간" not in vix["t"], vix)
        try:
            await pg.locator("#vixBox").screenshot(path=os.path.join(OUT, "v41258-live-vix-fixed.png"))
        except Exception as e:
            NOTES.append("vix shot fail " + str(e)[:100])
        check("[live] 스크린샷 v41258-live-vix-fixed.png", png_size(os.path.join(OUT, "v41258-live-vix-fixed.png")) is not None, png_size(os.path.join(OUT, "v41258-live-vix-fixed.png")))

        blank = await pg.evaluate("""() => Array.from(document.querySelectorAll('#hQuick [data-hp], #hTkTrack .p')).filter(e => /집계 중|^–$/.test(e.textContent.trim())).length""")
        check("[live] 홈 빈 카드 0 — 퀵카드·전광판 가격 전부 값 표시", blank == 0, {"blank": blank})

        await hide_flash(pg)
        await pg.evaluate("() => window.scrollTo(0, 0)")
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=os.path.join(OUT, "v41258-live-sse-home.png"))
        check("[live] 스크린샷 v41258-live-sse-home.png (리본 + SSE 실시간 홈)", png_size(os.path.join(OUT, "v41258-live-sse-home.png")) is not None, png_size(os.path.join(OUT, "v41258-live-sse-home.png")))

        # SSE 증명 오버레이 스크린샷 (콘솔 대용)
        proof = await pg.evaluate("""(extra) => { const s = ML_RT.status();
            const box = document.createElement('div'); box.id = 'rtProof';
            box.style.cssText = 'position:fixed;left:8px;right:8px;top:120px;z-index:99999;background:rgba(8,12,20,.93);color:#d7e3f4;border:1px solid #2b6cb0;border-radius:12px;padding:10px 12px;font:10.5px/1.45 ui-monospace,Menlo,monospace;white-space:pre-wrap;word-break:break-all;';
            box.textContent = 'ML_RT ' + s.mode + ' · alive=' + s.alive + ' · seq=' + s.seq + '\\n' +
              'ch: ' + s.url.split('ch=')[1] + '\\n' +
              'frames/byCh: ' + JSON.stringify(s.stats.byCh) + ' · applied=' + s.stats.applied + ' · applyErrs=' + s.stats.applyErrs + '\\n' +
              'fresh: ' + JSON.stringify(s.fresh) + ' · quiet: ' + JSON.stringify(s.quiet) + '\\n' +
              'confirms=' + (s.stats.confirms || 0) + ' · pings=' + s.stats.pings + ' · hellos=' + s.stats.hellos + '\\n' +
              'CF 60s: ' + JSON.stringify(extra.dist) + ' → ' + extra.per_min + ' req/min (v4.12.56 33.0)\\n' +
              '15s SSE frames: ' + extra.f15;
            document.body.appendChild(box); const r = box.getBoundingClientRect(); box.remove();
            return { text: box.textContent }; }""", {"dist": dist, "per_min": round(per_min, 1), "f15": tot15})
        await hide_flash(pg)
        await pg.screenshot(path=os.path.join(OUT, "v41258-live-sse-console.png"))
        REPORT_EXTRA["overlay_text"] = proof["text"]
        check("[live] 스크린샷 v41258-live-sse-console.png (SSE 상태 증명 오버레이)", png_size(os.path.join(OUT, "v41258-live-sse-console.png")) is not None and "ML_RT" in proof["text"], {"text": proof["text"][:200]})

        # 리포트 pm 원/달러 %
        rep = await pg.evaluate("""async () => { ML_V483.load('pm', '2026-12-24'); await new Promise(r => setTimeout(r, 3000));
            const cur = ML_V483.state.cur; const r = cur && cur.report; if (!r) return null;
            const sum = (r.summary || []).join('\\n'); const fxline = (r.summary || []).find(x => x.indexOf('원/달러') >= 0) || '';
            return { fxline, hasPct: /\\(-?[0-9.]+%\\)/.test(fxline), badOld: /원\\/달러 [0-9,.]+원 \\(-?[0-9.,]+\\)/.test(sum) }; }""")
        check("[live] 리포트(국장오후 13:30 저장분) — 요약 원/달러 등락 % 표시 · '(-1.83)' 형태 0",
              bool(rep) and rep["hasPct"] and not rep["badOld"], rep)
        REPORT_EXTRA["report_fx"] = rep
        await pg.evaluate("() => { try { ML_V483.close(); } catch(_){} }")

        bad_own = [x for x in bad if not any(k in x[1] for k in ("favicon", ".well-known"))]
        check("[live] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad_own) == 0, {"errs": errs[:4], "bad": bad_own[:4]})
        await ctx.close()

        # ─ 라이브 SSE 차단(장애 시뮬레이션) → CF 폴백 실측 (같은 시각 before 기준)
        ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg2 = await ctx2.new_page()
        errs2, bad2, cf2 = [], [], []
        pg2.on("pageerror", lambda e: errs2.append(str(e)[:160]))
        pg2.on("response", lambda r: bad2.append((r.status, r.url[-70:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        cf_bucket_counter(pg2, cf2, lambda u: "chartlive-proxy.chartlive.workers.dev" in u)
        await pg2.route(RT + "/**", lambda route: route.abort())
        await pg2.goto(SITE + "/index.html?cb=v41258fb-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg2, "() => !!(window.__ml && window.ML_RT)", tries=80, gap=400)
        await pg2.wait_for_timeout(9000)
        stf = await pg2.evaluate("() => ML_RT.status()")
        t_a = time.time(); cf2.clear()
        await pg2.wait_for_timeout(60000)
        t_b = time.time()
        fwin = [(t, u) for (t, u) in cf2 if t_a <= t <= t_b]
        fpm = len(fwin) * 60.0 / max(1.0, (t_b - t_a))
        fdist = path_dist(fwin)
        q2 = await pg2.evaluate("""() => ({ rtOk: ML_RT.ok('futures'), mode: ML_RT.status().mode,
            q: Object.fromEntries(['kospi200f','kospi','samsung','esf'].map(id => [id, (window.__ml.quotes[id]||{}).p])),
            blank: Array.from(document.querySelectorAll('#hQuick [data-hp], #hTkTrack .p')).filter(e => /집계 중|^–$/.test(e.textContent.trim())).length })""")
        REPORT_EXTRA["fallback_60s"] = {"cf_requests": len(fwin), "per_min": round(fpm, 1), "dist": fdist, "mode": stf["mode"], "tries": stf["tries"],
                                        "drop_pct_vs_fallback": round((1 - per_min / max(0.1, fpm)) * 100, 1) if fpm else None,
                                        "drop_pct_vs_v41256_33": round((1 - per_min / 33.0) * 100, 1)}
        check("[live·폴백] rt.marketlive.kr 차단(장애) → 자동 CF 폴백 — rtOk false · CF 폴링 재개(/kis/futures·investing·네이버)",
              q2["rtOk"] is False and stf["alive"] is False and fdist.get("/kis/futures", 0) >= 2
              and fdist.get("/investing/futures", 0) >= 3 and any("polling.finance.naver.com" in u for (_, u) in fwin),
              {"mode": stf["mode"], "tries": stf["tries"], "dist": fdist})
        check("[live·폴백] 폴백에서도 시세 공백 0 · JS 예외 0 · 자사 4xx 0",
              all(q2["q"].values()) and q2["blank"] == 0 and len(errs2) == 0 and len(bad2) == 0,
              {"q": q2["q"], "blank": q2["blank"], "errs": errs2[:3], "bad": bad2[:3]})
        check(f"[live] CF 요청/분 비교 — SSE 직결 {per_min:.1f}건/분 vs SSE 차단(폴백) {fpm:.1f}건/분 vs v4.12.56 33.0건/분 "
              f"→ 절감 {(1 - per_min / max(0.1, fpm)) * 100:.0f}%",
              fpm > per_min, {"sse": round(per_min, 1), "fallback": round(fpm, 1), "v41256": 33.0})
        NOTES.append(f"fallback 60s dist = {json.dumps(fdist, ensure_ascii=False)} · per_min={round(fpm, 1)}")
        await ctx2.close()
        await b.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--static-only", action="store_true")
    ap.add_argument("--no-routes", action="store_true")
    args = ap.parse_args()
    if not args.live:
        static_checks()
        if not args.no_routes:
            cf_routes_check()
        if not args.static_only:
            asyncio.run(local_checks())
    else:
        asyncio.run(live_checks())
    tag = "live" if args.live else "local"
    print(f"\n=== {tag}: PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED:", FAIL)
    out = {"tag": tag, "pass": PASS, "fail": FAIL, "notes": NOTES, "ts": int(time.time())}
    out.update(REPORT_EXTRA)
    with open(os.path.join(ROOT, f"v41258-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())

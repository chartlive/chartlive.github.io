#!/usr/bin/env python3
"""v4.10.0 검수 — 🏰 3D 초호화 펜트하우스 트레이딩룸

  · 정적: 버전(4.10.0 — index ?v · sw ml-v4.10.0 · app.js v4.10.0 · v480_widgets.js 4.10.0)
          · 3D 뷰(createTrading3DView · tr3BuildAvatar · tr3FindPath · tr3DrawMonitor · tr3DrawTV)
          · 2D 폴백 유지(drawTrading · createTrading2DView) · SP_LIVE_MS 4000 · 실시간 시세 함수 유지
          · 구성요소 문자열(양면 통유리·스카이라인·남산타워·헤링본·6모니터·킹사이즈 침대·L자 소파·TV·미니바·화분·LED)
          · 버튼(구역 5 · 컨텍스트 11 · 모드 2 · 낮/밤 2) · i18n tr3* 4개국어
          · CSS .w480-tr3-* (칩 · LIVE · zones · ctx[hidden]) · localStorage 'tr3Theme'
  · 브라우저 390×844 (ko):
          1) 밤 전체 뷰 — 3D WebGL · LIVE 배지 ● LIVE · HH:MM:SS · 주식 6모니터 실시간 값 = 네이버·CNBC 실제 시세
             4초 자동 갱신(liveN 증가) · 모니터 텍스처 시그니처에 실시간 숫자 반영 · 가로 넘침 0
          2) ☀️ 낮 전환 — themeK→1 · localStorage 저장 · 새로고침 후에도 낮 유지 → 밤 복귀
          3) 🖥️ 책상 앉기 — A* 경로로 걸어가 의자에 앉음 · 카메라 줌인(camGoal desk · dist≈5) · 6모니터 실시간 숫자 · 스크린샷
             📈 풀매수!(pose buy · act cheer · 말풍선) · 📉 손절!(pose sell · act slump)
             🍜 라면먹기(pose ramen · act eat · ramen) · ☕ 커피(pose coffee · act drink) · 타이머 종료 후 sit 복귀
          4) 🛏️ 침대 눕기 — pose bed · sleep · 디밍(dimK↑) · Zzz 말풍선 · 스크린샷
          5) 🛋️ 소파·TV — pose sofa · TV 끄기(검은 TV · bub) · 켜기 · 채널 코인(6모니터 = 업비트 실제 시세 · 4초 갱신) → 주식 복귀
          6) 🍜 미니바 — 컵라면 · 🍺 맥주(act drink · 홍조 blush↑) · ☕ 에스프레소
          7) 🪟 창가 뷰 — pose window
          8) 바닥 탭 이동(캔버스 탭 → A* 걸어감) · 드래그 오빗(카메라 위치 변화)
          9) 여자/남자 캐릭터 전환 — 성별 버튼 → 여자(긴 웨이브 헤어) 저장 · 스크린샷(여자) · 남자 복귀
         10) ⛶ 전체화면 · 🔊 음소거 · 📷 캡처(1080px 카드 모달) 100% 유지
         11) JS 예외 0 · 콘솔 오류 0 · 가로 넘침 0
  · 스크린샷: screenshots/v4100-{tag}-tr3d-night.png · -day · -desk · -bed · -female (+ buy/sell/sofa/tvoff/bar/window/male)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4100.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4100.py            # 라이브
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
import urllib.parse
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8923

PASS, FAIL = [], []
T0 = time.time()
PART = 'all'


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


def http_json(url, timeout=45, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v4100"})
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return json.loads(f.read().decode("utf-8"))
        except Exception as e:
            last = e
            time.sleep(1.0 + i)
    raise last


def proxy_json(target, ct=0):
    u = WORKER + "/proxy?url=" + urllib.parse.quote(target, safe="") + "&ct=" + str(ct)
    return http_json(u)


def live_truth():
    """네이버·CNBC·업비트에서 지금 값을 직접 받아 화면 숫자와 대조"""
    out = {}
    try:
        idx = proxy_json("https://polling.finance.naver.com/api/realtime/domestic/index/KOSPI,KOSDAQ")
        for d in (idx.get("datas") or []):
            out[("kospi" if d.get("itemCode") == "KOSPI" else "kosdaq")] = float(str(d.get("closePrice")).replace(",", ""))
        stk = proxy_json("https://polling.finance.naver.com/api/realtime/domestic/stock/005930,000660")
        for d in (stk.get("datas") or []):
            out[("samsung" if d.get("itemCode") == "005930" else "hynix")] = float(str(d.get("closePrice")).replace(",", ""))
    except Exception as e:
        out["err_idx"] = repr(e)[:80]
    try:
        u = ("https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=" +
             urllib.parse.quote(".NDX|KRW=", safe="") +
             "&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1")
        j = proxy_json(u)
        for d in (j.get("FormattedQuoteResult", {}).get("FormattedQuote") or []):
            if d.get("symbol") == ".NDX":
                out["ndx"] = float(str(d.get("last")).replace(",", ""))
            if d.get("symbol") == "KRW=":
                out["usdkrw"] = float(str(d.get("last")).replace(",", ""))
    except Exception as e:
        out["err_cnbc"] = repr(e)[:80]
    try:
        up = proxy_json("https://api.upbit.com/v1/ticker?markets=" + urllib.parse.quote("KRW-BTC,KRW-ETH,KRW-SOL,KRW-XRP,KRW-DOGE"))
        for d in up:
            out[d["market"].split("-")[1].lower()] = float(d["trade_price"])
    except Exception as e:
        out["err_upbit"] = repr(e)[:80]
    try:
        y = proxy_json("https://query1.finance.yahoo.com/v8/finance/chart/BTC-USD?range=1d&interval=5m")
        out["gd_btc"] = float(y["chart"]["result"][0]["meta"]["regularMarketPrice"])
    except Exception as e:
        out["err_gd"] = repr(e)[:80]
    return out


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    app = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    js = open(os.path.join(ROOT, "v480_widgets.js"), encoding="utf-8").read()
    css = open(os.path.join(ROOT, "v480_widgets.css"), encoding="utf-8").read()
    check("버전 — index ?v=4.10.0 · sw ml-v4.10.0 · app v4.10.0 · widgets 4.10.0",
          "?v=4.10.0" in idx and idx.count("?v=4.10.0") >= 12 and "const VERSION = 'ml-v4.10.0';" in sw
          and "const VERSION = 'v4.10.0';" in app and "const VERSION = '4.10.0';" in js
          and "?v=4.9." not in idx)
    check("JS — 3D 뷰·아바타·경로탐색·모니터·TV 그리기",
          all(x in js for x in ("function createTrading3DView", "function tr3BuildAvatar", "function tr3FindPath",
                                "function tr3DrawMonitor", "function tr3DrawTV", "function createTrading2DView",
                                "function tr3SkyTex", "function tr3WoodTex", "function tr3SlatTex")))
    check("3D 구성 — 양면 통유리·스카이라인·남산타워·헤링본·킹사이즈 침대·L자 소파·TV·미니바·화분·LED·6모니터·CanvasTexture",
          all(x in js for x in ("tr3SkyTex(THREE, false, 'back')", "tr3SkyTex(THREE, false, 'left')", "N서울타워",
                                "tr3WoodTex", "buildBed", "buildLiving", "buildBar", "buildDecor", "buildDesk",
                                "CanvasTexture", "M.ledA", "M.ledB", "M.ledC", "RingGeometry", "ConeGeometry")) and
          js.count("monTex.push") == 1 and "cv.width = 512; cv.height = 320" in js)
    check("구성요소 — 통유리 창틀 머리언 6개 · 6모니터 배열(MDEF 6) · 컵라면 선반 2단 · 에스프레소 머신 · 바 스툴 2",
          js.count("-6.0, -4.55, -3.1, -1.65, -0.2, 1.3") == 1 and "const MDEF = [" in js
          and "컵라면 진열 선반" in js and "에스프레소 머신" in js and "바 스툴 2개" in js)
    check("아바타 — 남(차콜 후드·골드 지퍼·조거) / 여(크림 카디건·플리츠 스커트) · 목 헤드셋 · 흰 스니커즈 · 눈 깜빡임",
          all(x in js for x in ("charcoal", "gold", "cream", "skirt", "headset", "sock", "blink", "tr3SetSex",
                                "hoodie", "cardigan")) and "avatar.eyes" in js)
    check("액션 DOM — 구역 5종 · 컨텍스트 11종 · 모드 2 · 낮/밤 2",
          all(x in js for x in ('data-zone="desk"', 'data-zone="bed"', 'data-zone="sofa"', 'data-zone="bar"', 'data-zone="window"',
                                'data-act="buy"', 'data-act="sell"', 'data-act="ramen"', 'data-act="coffee"',
                                'data-act="tvpow"', 'data-act="tvstock"', 'data-act="tvcoin"', 'data-act="bramen"',
                                'data-act="besp"', 'data-act="bbeer"', 'data-act="stand"',
                                'data-tr3theme="night"', 'data-tr3theme="day"', 'data-mode="stock"', 'data-mode="coin"')))
    check("실시간 시세 유지 — SP_LIVE_MS 4000 · spTradeQuotes · spTradeRows · refreshQuotes · ● LIVE · HH:MM:SS",
          "const SP_LIVE_MS = 4000;" in js and "function spTradeQuotes" in js and "async function refreshQuotes" in js
          and "● LIVE · " in js and "kstHMS(st.liveAt)" in js)
    check("기존 기능 유지 — 전체화면(⛶)·음소거(🔊)·캡처(📷)는 mountWorld 공통 바 · capture() 구현",
          "w480-pr-fsbtn" in js and "w480-pr-mutebtn" in js and "w480-pr-capbtn" in js and "function capture()" in js)
    check("낮/밤 저장 — localStorage 'tr3Theme'",
          "store('tr3Theme'" in js and "tr3Theme" in js and "savedTheme" in js)
    keys = ["tr3Desk", "tr3Bed", "tr3Sofa", "tr3Bar", "tr3Window", "tr3Day", "tr3Night", "tr3Buy", "tr3Sell",
            "tr3Ramen", "tr3Coffee", "tr3Stand", "tr3TvOn", "tr3TvOff", "tr3BarRamen", "tr3BarEsp", "tr3BarBeer",
            "tr3Hint", "tr3Loading", "tr3Fail", "tr3ChipStock", "tr3ChipCoin", "tr3BuyBub", "tr3SellBub",
            "tr3RamenBub", "tr3CoffeeBub", "tr3SleepBub", "tr3SofaBub", "tr3TvOnBub", "tr3TvOffBub", "tr3BarBub",
            "tr3WindowBub", "tr3DayBub", "tr3NightBub", "tr3TvCoinBub", "tr3TvStockBub", "tr3EspBub", "tr3BeerBub"]
    miss = []
    for k in keys:
        m = re.search(r"\n\s*" + k + r":\s*\[([^\]]*)\],", js)
        if not m:
            miss.append(k); continue
        parts = re.findall(r"'((?:[^'\\]|\\.)*)'", m.group(1))
        if len(parts) != 4 or any(not p.strip() for p in parts):
            miss.append(k + ":4lang")
    check(f"i18n tr3* {len(keys)}키 × 4개국어(ko·en·zh·ja)", not miss, miss[:6])
    check("CSS — .w480-tr3-* (칩 · LIVE 점멸 · zones 5열 · ctx[hidden] · 테마 버튼)",
          all(x in css for x in (".w480-tr3-stage", ".w480-tr3-chip", ".w480-tr3-live", "w480-tr3-blink",
                                 ".w480-tr3-zones", ".w480-tr3-ctx[hidden]", ".w480-tr3-ctx .w480-actbtn[hidden]",
                                 ".w480-tr3-theme")))
    check("2D 폴백 유지 — drawTrading + WebGL 실패 시 createTrading2DView",
          "function drawTrading" in js and "if (!view) { try { view = createTrading2DView(cv, S); }" in js)


# ══════════════════════════════════════════════════════════════════════
# B) 브라우저 (390×844)
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, expr, ms=15000, step=200):
    for _ in range(max(1, int(ms / step))):
        try:
            if await pg.evaluate(expr):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def run_browser(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))

    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v=4.10.0&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app|i18n-data|i18n)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "lang=ko&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(600)
    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version })")
    check(f"[{tag}] 버전 — app {ver['app']} · widgets {ver['w']}", ver["app"] == "v4.10.0" and ver["w"] == "4.10.0", ver)

    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=20000)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.evaluate("() => document.querySelector('.w480-tr3-host').scrollIntoView({ block: 'center' })")
    ok3d = await wait_until(pg, "() => window.__ML_TRADING3D && window.__ML_TRADING3D.getState().three === true", 45000)
    okld = await wait_until(pg, "() => { const s = window.__ML_TRADING3D && window.__ML_TRADING3D.getState(); return !!(s && s.loaded); }", 60000)
    await pg.wait_for_timeout(1200)
    st0 = await pg.evaluate("() => window.__ML_TRADING3D.getState()")

    async def S():
        return await pg.evaluate("() => window.__ML_TRADING3D.getState()")

    async def wait_pose(pose, tmo=60000):
        return await wait_until(pg, f"() => {{ const s = window.__ML_TRADING3D.getState(); return s.pose === '{pose}' && !s.player.walking; }}", tmo, 250)

    async def click(sel):
        await pg.evaluate(f"() => document.querySelector('{sel}').click()")

    async def shot(name):
        pth = os.path.join(OUT, name)
        await pg.evaluate("() => window.scrollTo(0, 0)")
        await pg.evaluate("() => document.querySelector('.w480-tr3-host').scrollIntoView({ block: 'center' })")
        await pg.wait_for_timeout(350)
        for attempt in range(4):
            try:
                await pg.screenshot(path=pth, timeout=20000)
                break
            except Exception:
                await pg.wait_for_timeout(700)
        ok = os.path.exists(pth) and os.path.getsize(pth) > 30000
        check(f"[{tag}] 스크린샷 — {name} ({os.path.getsize(pth) if os.path.exists(pth) else 0} bytes)", ok)
        return ok

    if PART in ('all', 'a'):
        # ══ 1) 밤 전체 뷰 ══
        check(f"[{tag}] 3D 트레이딩룸 로드 — three=webgl · mode {st0['mode']} · zone {st0['zone']} · theme {st0['theme']}",
              ok3d and okld and st0["mode"] == "webgl" and st0["zone"] == "free" and st0["theme"] == "night", {"three": st0["mode"]})
        cv = await pg.evaluate("""() => { const c = document.querySelector('.w480-tr3-host canvas'); const r = c.getBoundingClientRect();
            return { w: Math.round(r.width), h: Math.round(r.height), cw: c.width, ch: c.height, dpr: window.devicePixelRatio }; }""")
        check(f"[{tag}] 캔버스 390×844 — 4:3 {cv['w']}×{cv['h']} CSS · 백킹 {cv['cw']}×{cv['ch']} (pixelRatio ≤ 2)",
              cv["w"] >= 300 and abs(cv["w"] / cv["h"] - 4 / 3) < 0.06 and cv["cw"] <= cv["w"] * 2 + 2, cv)
        live1 = await pg.evaluate("() => ({ txt: document.querySelector('.w480-tr3-live span').textContent, chip: document.querySelector('.w480-tr3-chip span').textContent })")
        check(f"[{tag}] LIVE 배지 — “{live1['txt']}” · 칩 “{live1['chip']}”",
              re.match(r"^● LIVE · \d\d:\d\d:\d\d$", live1["txt"]) and "주식" in live1["chip"], live1)
        st1 = await S()
        names = [r["name"] for r in st1["rows"]]
        check(f"[{tag}] 주식 6모니터 — {names}",
              names == ["코스피", "코스닥", "삼성전자", "SK하이닉스", "나스닥100", "원/달러"], names)
        truth = live_truth()
        vals = {r["key"]: r["p"] for r in st1["rows"]}
        match = {}
        for k in ["kospi", "kosdaq", "samsung", "hynix", "ndx", "usdkrw"]:
            tv, sv = truth.get(k), vals.get(k)
            match[k] = (sv, tv, tv is not None and sv is not None and abs(sv - tv) <= max(abs(tv) * 0.002, 0.01))
        check(f"[{tag}] 6모니터 숫자 = 실제 시세(네이버·CNBC) — " + ", ".join(f"{k}:{v[0]}/{v[1]}" for k, v in match.items()),
              all(v[2] for v in match.values()), {k: v for k, v in match.items() if not v[2]})
        mon = st1.get("mon") or {}
        mons = mon.get("mons") or []
        okm = len(mons) == 6 and all(str(st1["rows"][i]["p"])[:5] in (mons[i] or "") for i in range(6))
        check(f"[{tag}] 6개 모니터 CanvasTexture 6장에 실시간 숫자 반영 (512×320)", okm, [m[:34] for m in mons[:2]])
        check(f"[{tag}] 대형 TV — 켜짐({st1['tvOn']}) · 주식 채널 텍스처 갱신", st1["tvOn"] and (mon.get("tv") or "").startswith("on|stock"), (mon.get("tv") or "")[:60])
        await shot(f"v4100-{tag}-tr3d-night.png")

        # 4초 자동 갱신
        t0, n0 = st1["liveAt"], st1["liveN"]
        okt = await wait_until(pg, f"() => {{ const s = window.__ML_TRADING3D.getState(); return s.liveN >= {n0 + 2} && s.liveAt > {t0}; }}", 16000, 250)
        st2 = await S()
        cad = (st2["liveAt"] - t0) / 1000.0
        check(f"[{tag}] 4초 자동 갱신 — liveN {n0}→{st2['liveN']} · {st2['liveN'] - n0}회 갱신에 liveAt +{cad:.1f}s (주기 ≈ {cad / max(1, st2['liveN'] - n0):.1f}s)",
              okt and 2.0 <= cad / max(1, st2["liveN"] - n0) <= 9.0, {"dt": st2["liveAt"] - t0})

        # ══ 2) 낮/밤 전환 ══
        await click('.w480-tr3-modes [data-tr3theme="day"]')
        okday = await wait_until(pg, "() => window.__ML_TRADING3D.getState().themeK > 0.9 && window.__ML_TRADING3D.getState().theme === 'day'", 8000, 250)
        saved = await pg.evaluate("() => localStorage.getItem('ml.v480.tr3Theme')")
        check(f"[{tag}] ☀️ 낮 전환 — themeK→{ (await S())['themeK'] } · localStorage {saved}", okday and saved == '"day"', saved)
        await pg.wait_for_timeout(700)
        await shot(f"v4100-{tag}-tr3d-day.png")
        await click('.w480-tr3-modes [data-tr3theme="night"]')
        oknight = await wait_until(pg, "() => window.__ML_TRADING3D.getState().themeK < 0.1 && window.__ML_TRADING3D.getState().theme === 'night'", 8000, 250)
        check(f"[{tag}] 🌙 밤 복귀 — themeK→{(await S())['themeK']}", oknight)

        # ══ 3) 책상 앉기 + 액션 ══
        await click('.w480-tr3-zone[data-zone="desk"]')
        oksit = await wait_pose("sit")
        await pg.wait_for_timeout(2600)
        sd = await S()
        cam = sd.get("cam") or {}
        check(f"[{tag}] 🖥️ 책상 앉기 — A* 걸어가 의자 착석(zone {sd['zone']} · pose {sd['pose']} · sit {sd['sit']})",
              oksit and sd["zone"] == "desk" and sd["sit"], {"x": sd["player"]["x"], "z": sd["player"]["z"]})
        dist, pos = cam.get("dist", 0), cam.get("pos", [0, 0, 0])
        check(f"[{tag}] 카메라 줌인 — camGoal {sd['camGoal']} · dist {dist:.1f}(전체 24.6 대비) · 위치 ({pos[0]:.1f},{pos[1]:.1f},{pos[2]:.1f})",
              sd["camGoal"] == "desk" and dist < 8.5 and pos[2] > 4.5, {"dist": round(dist, 2)})
        mon2 = (sd.get("mon") or {}).get("mons") or []
        okm2 = len(mon2) == 6 and all(str(sd["rows"][i]["p"])[:5] in (mon2[i] or "") for i in range(6))
        check(f"[{tag}] 줌인 화면 6모니터 실시간 숫자 — {[ (sd['rows'][i]['name'], sd['rows'][i]['p']) for i in range(3) ]} …",
              okm2 and all(isinstance(sd["rows"][i]["p"], (int, float)) for i in range(6)))
        await pg.wait_for_timeout(500)
        await shot(f"v4100-{tag}-tr3d-desk.png")

        await click('.w480-tr3-ctx [data-act="buy"]')
        await pg.wait_for_timeout(1400)
        sb = await S()
        check(f"[{tag}] 📈 풀매수! — pose {sb['pose']} · act {sb['act']} · flash {sb['flash']} · 말풍선 “{sb['bub']}”",
              sb["pose"] == "buy" and sb["act"] == "cheer" and sb["flash"] > 0.4 and "풀매수" in sb["bub"])
        await shot(f"v4100-{tag}-tr3d-buy.png")
        await click('.w480-tr3-ctx [data-act="sell"]')
        await pg.wait_for_timeout(1500)
        ss = await S()
        av = (ss.get("dbg") or {}).get("a") or {}
        check(f"[{tag}] 📉 손절! — pose {ss['pose']} · act {ss['act']} · 엎드림 lean {av.get('lean')} (≥0.45) · 말풍선 “{ss['bub']}”",
              ss["pose"] == "sell" and ss["act"] == "slump" and av.get("lean", 0) > 0.45 and "손절" in ss["bub"], av.get("lean"))
        await shot(f"v4100-{tag}-tr3d-sell.png")
        await click('.w480-tr3-ctx [data-act="ramen"]')
        await pg.wait_for_timeout(1500)
        sr = await S()
        check(f"[{tag}] 🍜 라면먹기 — pose {sr['pose']} · act {sr['act']} · 말풍선 “{sr['bub']}”",
              sr["pose"] == "ramen" and sr["act"] == "eat" and "라면" in sr["bub"])
        await click('.w480-tr3-ctx [data-act="coffee"]')
        await pg.wait_for_timeout(1500)
        sc = await S()
        check(f"[{tag}] ☕ 커피 — pose {sc['pose']} · act {sc['act']} · 말풍선 “{sc['bub']}”",
              sc["pose"] == "coffee" and sc["act"] == "drink" and "커피" in sc["bub"])
        # 타이머 종료 후 의자 착석 복귀
        okback = await wait_pose("sit", 40000)
        check(f"[{tag}] 액션 종료 후 기본 착석 복귀 — pose {(await S())['pose']}", okback)

        # ══ 4) 침대 눕기 ══
        await click('.w480-tr3-zone[data-zone="bed"]')
        okbed = await wait_pose("bed")
        await pg.wait_for_timeout(3200)
        sbed = await S()
        dbg = sbed.get("dbg") or {}
        gpos = dbg.get("g") or [0, 0, 0]
        check(f"[{tag}] 🛏️ 침대 눕기 — pose {sbed['pose']} · sleep {sbed['sleep']} · camGoal {sbed['camGoal']}",
              okbed and sbed["sleep"] and sbed["camGoal"] == "bed")
        check(f"[{tag}] 침대 위 눕기 — 위치 ({gpos[0]},{gpos[1]},{gpos[2]}) · 회전 z {dbg.get('rot', [0,0,0])[2]} (π/2) · 눈감음 {dbg.get('a', {}).get('eye')}",
              abs(gpos[1] - 0.86) < 0.05 and -5.0 < gpos[0] < -3.0 and abs((dbg.get("rot") or [0, 0, 0])[2] - 1.57) < 0.1 and dbg.get("a", {}).get("eye", 1) < 0.1, gpos)
        check(f"[{tag}] 방 조명 디밍 — dimK {sbed['dim']} (≥0.6) · Zzz 말풍선 “{sbed['bub']}”",
              sbed["dim"] >= 0.6 and sbed["bubOn"] and "Zzz" in sbed["bub"], {"dim": sbed["dim"]})
        await shot(f"v4100-{tag}-tr3d-bed.png")

        # ══ 5) 소파 · TV ══
        await click('.w480-tr3-zone[data-zone="sofa"]')
        oksofa = await wait_pose("sofa")
        await pg.wait_for_timeout(2400)
        sso = await S()
        check(f"[{tag}] 🛋️ 소파·TV — pose {sso['pose']} · camGoal {sso['camGoal']} · TV {sso['tvOn']} · 말풍선 “{sso['bub']}”",
              oksofa and sso["zone"] == "sofa" and sso["camGoal"] == "sofa" and sso["tvOn"], sso["bub"])
        await shot(f"v4100-{tag}-tr3d-sofa.png")
        await click('.w480-tr3-ctx [data-act="tvpow"]')
        await pg.wait_for_timeout(900)
        so2 = await S()
        tv_sig_off = (so2.get("mon") or {}).get("tv") or ""
        check(f"[{tag}] 📺 TV 끄기 — tvOn {so2['tvOn']} · TV 텍스처 'off' · 말풍선 “{so2['bub']}”",
              so2["tvOn"] is False and tv_sig_off.startswith("off") and "TV" in so2["bub"], tv_sig_off[:40])
        await shot(f"v4100-{tag}-tr3d-tvoff.png")
        await click('.w480-tr3-ctx [data-act="tvpow"]')
        await pg.wait_for_timeout(700)
        so3 = await S()
        check(f"[{tag}] 📺 TV 다시 켜기 — tvOn {so3['tvOn']}", so3["tvOn"] is True)
        # 채널 전환 → 코인
        await click('.w480-tr3-ctx [data-act="tvcoin"]')
        okcoin = await wait_until(pg, "() => { const s = window.__ML_TRADING3D.getState(); return s.market === 'coin' && s.tvCh === 'coin' && s.loaded === true; }", 100000, 400)
        await pg.wait_for_timeout(900)
        co = await S()
        cnames = [r["name"] for r in co["rows"]]
        check(f"[{tag}] 🪙 TV 채널 = 코인 — 6모니터 {cnames}", okcoin and cnames == ["비트코인", "이더리움", "솔라나", "리플", "도지코인", "김치프리미엄"], cnames)
        tr2 = live_truth()
        cvls = {r["key"]: r["p"] for r in co["rows"]}
        cm = {}
        for k in ["btc", "eth", "sol", "xrp", "doge"]:
            sv, tv = cvls.get(k), tr2.get(k)
            cm[k] = (sv, tv, tv is not None and sv is not None and abs(sv - tv) <= abs(tv) * 0.01)
        check(f"[{tag}] 코인 5종 = 업비트 실제 시세 — " + ", ".join(f"{k}:{v[0]}/{v[1]}" for k, v in cm.items()), all(v[2] for v in cm.values()), {k: v for k, v in cm.items() if not v[2]})
        cmon = (co.get("mon") or {}).get("mons") or []
        ctv = (co.get("mon") or {}).get("tv") or ""
        check(f"[{tag}] 코인 모니터·TV 텍스처 갱신 — 6장 + TV 코인 채널",
              len(cmon) == 6 and all(str(co["rows"][i]["p"])[:4] in (cmon[i] or "") for i in range(5)) and "coin" in ctv, ctv[:50])
        cn0, ct0 = co["liveN"], co["liveAt"]
        okct = await wait_until(pg, f"() => {{ const s = window.__ML_TRADING3D.getState(); return s.market === 'coin' && s.liveN > {cn0} && s.liveAt > {ct0}; }}", 30000, 300)
        co2 = await S()
        check(f"[{tag}] 코인 4초 자동 갱신 — liveN {cn0}→{co2['liveN']} · liveAt +{(co2['liveAt'] - ct0) / 1000:.1f}s · 차트 꼬리==현재가",
              okct and all(abs(r["last"] - r["p"]) < max(abs(r["p"]) * 1e-6, 1e-6) for r in co2["rows"] if r["n"] > 0))
        await shot(f"v4100-{tag}-tr3d-tvcoin.png")
        await click('.w480-tr3-ctx [data-act="tvstock"]')
        okbk = await wait_until(pg, "() => { const s = window.__ML_TRADING3D.getState(); return s.market === 'stock' && s.tvCh === 'stock' && s.rows[0] && s.rows[0].name === '코스피'; }", 20000, 300)
        sk = await S()
        check(f"[{tag}] 📈 TV 채널 주식 복귀 — market {sk['market']} · rows[0] {sk['rows'][0]['name'] if sk['rows'] else '-'}", okbk)


    if PART in ('all', 'b'):
        # ══ 6) 미니바 ══
        await click('.w480-tr3-zone[data-zone="bar"]')
        okbar = await wait_pose("bar")
        await pg.wait_for_timeout(1800)
        sba = await S()
        check(f"[{tag}] 🍜 미니바 — pose {sba['pose']} · 컵라면 {sba['player']['cup']} · act {sba['act']} · 말풍선 “{sba['bub']}”",
              okbar and sba["zone"] == "bar" and sba["player"]["cup"] == "ramen" and sba["act"] == "eat")
        await shot(f"v4100-{tag}-tr3d-bar.png")
        await click('.w480-tr3-ctx [data-act="bbeer"]')
        await pg.wait_for_timeout(1500)
        sbe = await S()
        bav = (sbe.get("dbg") or {}).get("a") or {}
        check(f"[{tag}] 🍺 맥주 한잔 — cup {sbe['player']['cup']} · act {sbe['act']} · 홍조 blush {bav.get('blush')} (≥0.6) · 말풍선 “{sbe['bub']}”",
              sbe["player"]["cup"] == "beer" and sbe["act"] == "drink" and bav.get("blush", 0) >= 0.6 and "짠" in sbe["bub"], bav.get("blush"))
        await click('.w480-tr3-ctx [data-act="besp"]')
        await pg.wait_for_timeout(1500)
        ses = await S()
        check(f"[{tag}] ☕ 에스프레소 — cup {ses['player']['cup']} · 말풍선 “{ses['bub']}”",
              ses["player"]["cup"] == "espresso" and "에스프레소" in ses["bub"])

        # ══ 7) 창가 뷰 ══
        await click('.w480-tr3-zone[data-zone="window"]')
        okwin = await wait_pose("window")
        await pg.wait_for_timeout(1800)
        sw = await S()
        check(f"[{tag}] 🪟 창가 뷰 — pose {sw['pose']} · camGoal {sw['camGoal']} · 위치 ({sw['player']['x']},{sw['player']['z']}) · 말풍선 “{sw['bub']}”",
              okwin and sw["zone"] == "window" and sw["camGoal"] == "window" and sw["player"]["z"] < -4.5 and "한강" in sw["bub"])
        await shot(f"v4100-{tag}-tr3d-window.png")

        # ══ 8) 여자/남자 캐릭터 ══
        await pg.locator('.w480-sp-sex [data-sex="female"]').click()
        await pg.wait_for_timeout(1300)
        sf = await S()
        stored_sex = await pg.evaluate("() => localStorage.getItem('ml.v480.charSex')")
        check(f"[{tag}] 👩 여자 캐릭터 전환 — sex {sf['sex']} · 저장 {stored_sex} · 렌더 유지(three {sf['three']})",
              sf["sex"] == "female" and stored_sex == '"female"' and sf["three"], stored_sex)
        # 창가 여자 캐릭터 (정면 클로즈업은 qa 카메라로 추가 확인)
        await shot(f"v4100-{tag}-tr3d-female.png")
        await pg.evaluate("() => window.__ML_TRADING3D.qa({ tx: -2.9, ty: 0.92, tz: -5.15, az: 2.88, el: 0.06, dist: 2.65, fov: 30 })")
        await pg.wait_for_timeout(1900)
        await pg.locator('.w480-tr3-stage').screenshot(path=os.path.join(OUT, f"v4100-{tag}-tr3d-female-close.png"))
        fe = await pg.evaluate("""() => { const s = window.__ML_TRADING3D.getState(); const d = s.dbg || {}; return { sex: s.sex, pose: s.pose }; }""")
        check(f"[{tag}] 여자 캐릭터 클로즈업 — v4100-{tag}-tr3d-female-close.png ({os.path.getsize(os.path.join(OUT, f'v4100-{tag}-tr3d-female-close.png'))} bytes)", fe["sex"] == "female")
        await pg.evaluate("() => window.__ML_TRADING3D.qa(null)")
        await pg.locator('.w480-sp-sex [data-sex="male"]').click()
        await pg.wait_for_timeout(900)
        sm = await S()
        check(f"[{tag}] 👨 남자 캐릭터 복귀 — sex {sm['sex']}", sm["sex"] == "male")
        await pg.locator('.w480-sp-sex [data-sex="female"]').click()
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => window.__ML_TRADING3D.qa({ tx: -2.9, ty: 0.92, tz: -5.15, az: 2.88, el: 0.06, dist: 2.65, fov: 30 })")
        await pg.wait_for_timeout(1700)
        await pg.locator('.w480-tr3-stage').screenshot(path=os.path.join(OUT, f"v4100-{tag}-tr3d-female-close.png"))
        await pg.locator('.w480-sp-sex [data-sex="male"]').click(); await pg.wait_for_timeout(700)
        await pg.locator('.w480-tr3-stage').screenshot(path=os.path.join(OUT, f"v4100-{tag}-tr3d-male-close.png"))
        await pg.evaluate("() => window.__ML_TRADING3D.qa(null)")
        await pg.wait_for_timeout(400)

        # ══ 9) 바닥 탭 이동 · 드래그 오빗 · 일어나기 ══
        await click('.w480-tr3-ctx [data-act="stand"]')
        okfree = await wait_pose("idle", 60000)
        await pg.wait_for_timeout(900)
        sfr = await S()
        check(f"[{tag}] 🚶 일어나기 — zone {sfr['zone']} · pose {sfr['pose']} · camGoal {sfr['camGoal']}", okfree and sfr["zone"] == "free" and sfr["camGoal"] == "overview")
        # 바닥 탭: 캔버스 60%·72% 지점 탭
        box = await pg.evaluate("() => { const r = document.querySelector('.w480-tr3-stage canvas').getBoundingClientRect(); return { l: r.left, t: r.top, w: r.width, h: r.height }; }")
        tx, ty = box["l"] + box["w"] * 0.35, box["t"] + box["h"] * 0.78
        before = await S()
        await pg.mouse.move(tx, ty); await pg.mouse.down(); await pg.mouse.up()
        await pg.wait_for_timeout(900)
        sdrag = await S()
        walked = sdrag["player"]["x"] != before["player"]["x"] or sdrag["player"]["z"] != before["player"]["z"] or sdrag["player"].get("walking") or sdrag["player"].get("moving")
        okland = await wait_pose("idle", 30000)
        sland = await S()
        moved = abs(sland["player"]["x"] - before["player"]["x"]) + abs(sland["player"]["z"] - before["player"]["z"])
        check(f"[{tag}] 바닥 탭 이동 — 탭 지점으로 걸어감 · 이동거리 {moved:.2f} (zone {sland['zone']} · ({sland['player']['x']},{sland['player']['z']}))",
              walked and okland and moved > 0.3, {"from": [before["player"]["x"], before["player"]["z"]], "to": [sland["player"]["x"], sland["player"]["z"]]})
        # 드래그 오빗
        pos0 = (await S()).get("cam", {}).get("pos", [0, 0, 0])
        await pg.mouse.move(box["l"] + box["w"] * 0.3, box["t"] + box["h"] * 0.5)
        await pg.mouse.down()
        await pg.mouse.move(box["l"] + box["w"] * 0.6, box["t"] + box["h"] * 0.5, steps=8)
        await pg.mouse.up()
        await pg.wait_for_timeout(1100)
        pos1 = (await S()).get("cam", {}).get("pos", [0, 0, 0])
        dpos = abs(pos1[0] - pos0[0]) + abs(pos1[2] - pos0[2])
        check(f"[{tag}] 드래그 오빗 — 카메라 회전 (위치 이동 {dpos:.2f})", dpos > 0.3, {"p0": [round(v, 2) for v in pos0], "p1": [round(v, 2) for v in pos1]})

        # ══ 10) 전체화면 · 음소거 · 캡처 ══
        await pg.locator('.w480-sp-bar .w480-pr-fsbtn').click()
        okfs = await wait_until(pg, "() => window.__ML_SPACES.full === true", 5000, 200)
        await pg.wait_for_timeout(900)
        fsinfo = await pg.evaluate("""() => { const w = document.querySelector('.w480-sp-world'); const r = document.querySelector('.w480-tr3-stage canvas').getBoundingClientRect();
            return { full: window.__ML_SPACES.full, cls: w.classList.contains('fs'), cw: Math.round(r.width), ch: Math.round(r.height) }; }""")
        check(f"[{tag}] ⛶ 전체화면 — full {fsinfo['full']} · 캔버스 {fsinfo['cw']}×{fsinfo['ch']}", okfs and fsinfo["cls"] and fsinfo["cw"] >= 380 and fsinfo["ch"] > 400, fsinfo)
        await pg.locator('.w480-sp-bar .w480-pr-fsbtn').click()
        okfs2 = await wait_until(pg, "() => window.__ML_SPACES.full === false", 5000, 200)
        check(f"[{tag}] ⛶ 전체화면 종료", okfs2)
        m0 = await pg.evaluate("() => document.querySelector('.w480-sp-bar .w480-pr-mutebtn').getAttribute('aria-pressed')")
        await pg.locator('.w480-sp-bar .w480-pr-mutebtn').click(); await pg.wait_for_timeout(200)
        m1 = await pg.evaluate("() => document.querySelector('.w480-sp-bar .w480-pr-mutebtn').getAttribute('aria-pressed')")
        await pg.locator('.w480-sp-bar .w480-pr-mutebtn').click(); await pg.wait_for_timeout(200)
        m2 = await pg.evaluate("() => document.querySelector('.w480-sp-bar .w480-pr-mutebtn').getAttribute('aria-pressed')")
        check(f"[{tag}] 🔊 음소거 토글 — {m0}→{m1}→{m2}", m1 != m0 and m2 == m0)
        await pg.locator('.w480-sp-bar .w480-pr-capbtn').click()
        okcap = await wait_until(pg, "() => { const m = document.getElementById('capModal'); return !!(m && !m.hidden); }", 10000, 300)
        capinfo = await pg.evaluate(r"""() => { const m = document.getElementById('capModal'); const i = m ? m.querySelector('img') : null; const html = m ? m.innerHTML : ''; const mm = html.match(/market-live-trading-[0-9-]+[.]png/); return { img: !!i, w: i ? i.naturalWidth : 0, name: mm ? mm[0] : '' }; }""")
        check(f"[{tag}] 📷 캡처 — 1080px 카드 모달 · 이미지 {capinfo['w']}px · 파일 {capinfo['name']}",
              okcap and capinfo["img"] and capinfo["w"] >= 1000 and capinfo["name"].startswith("market-live-trading-"), capinfo)
        await pg.evaluate("() => { const b = document.getElementById('capBack'); if (b) b.click(); const x = document.querySelector('#capModal .modal-x, #capModal [data-close]'); if (x) x.click(); }")
        await pg.wait_for_timeout(400)

        # ══ 11) 4개국어 ══
        i18n = await pg.evaluate("""() => { const T = window.ML_V480._test.T; const S = window.ML_V480._test.setLang; const out = {};
          ['ko','en','zh','ja'].forEach(l => { S(l); out[l] = [T('tr3Desk'), T('tr3Buy'), T('tr3Bed'), T('tr3Day')]; }); S('ko'); return out; }""")
        check(f"[{tag}] 4개국어 tr3* — ko {i18n['ko']} · en {i18n['en']} · zh {i18n['zh']} · ja {i18n['ja']}",
              i18n["ko"][0] == "책상 앉기" and i18n["en"][0] == "Desk" and i18n["zh"][0] == "坐书桌" and i18n["ja"][0] == "デスクに座る"
              and len(set(i18n["en"])) == 4 and len(set(i18n["ja"])) == 4)

        # ══ 12) 낮 저장 유지(새로고침) ══
        await click('.w480-tr3-modes [data-tr3theme="day"]')
        await pg.wait_for_timeout(700)
        await pg.reload(wait_until="domcontentloaded")
        await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
        await pg.evaluate("() => setNav('extra')")
        await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=20000)
        await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
        ok3d2 = await wait_until(pg, "() => window.__ML_TRADING3D && window.__ML_TRADING3D.getState().three === true", 45000)
        await pg.wait_for_timeout(1500)
        stp = await S()
        check(f"[{tag}] 새로고침 후에도 ☀️ 낮 유지 — theme {stp['theme']} · themeK {stp['themeK']} (localStorage)", ok3d2 and stp["theme"] == "day" and stp["themeK"] > 0.8)
        await click('.w480-tr3-modes [data-tr3theme="night"]')
        await pg.wait_for_timeout(600)


    # ══ 13) 가로 넘침 · 오류 ══
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(300)
    doc = await pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth })")
    check(f"[{tag}] 가로 넘침 0 ({doc['sw']} ≤ {doc['cw']})", doc["sw"] <= doc["cw"] + 1, doc)
    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    noise = ("CORS", "ERR_", "WebSocket", "429", "upbit", "net::", "Failed to load resource")
    serrs = [e for e in errs if not any(n in e for n in noise)]
    check(f"[{tag}] 콘솔 오류 0(외부 429·CORS·네트워크 제외)", len(serrs) == 0, serrs[:3])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    ap.add_argument("--part", default="all", choices=["all", "a", "b"])
    args = ap.parse_args()
    global PART
    PART = args.part
    httpd = None
    tag = "local" if args.local else "live"
    try:
        if not args.skip_static:
            static_checks()
        if not args.skip_browser:
            base = LIVE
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
    if FAIL:
        print("FAILED:")
        for x in FAIL:
            print(" -", x)
    suf = "" if PART == "all" else ("-" + PART)
    with open(os.path.join(OUT, f"v4100-{tag}{suf}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.10.0", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""🎮 개미놀이터 · 통합 모의투자 1단계 MVP 독립 모듈 (ml_paper_trade.js) 검수.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_paper_trade.py

  · 하니스: tests/paper_trade_harness.html (기존 app.js/index.html 미사용 — 모듈 단독 검수)
  · 모바일 390×844 · PC 1280×800
  · 산출물:
      downloads/paper-trade-stock.png  (주식 탭 · 실시간 차트 · 지표 · 작도)
      downloads/paper-trade-coin.png   (코인 탭 · 5× 레버리지 · 위험 안내 · RSI/MACD)
      downloads/paper-trade-share.png  (성적표 공유 카드 PNG 1080×1350)
      screenshots/paper-trade-account.png · paper-trade-pc.png · paper-trade-share-open.png
      screenshots/v41236-paper-chips-limit.png   (v1.1.0 ① 보유 칩 바 + 지정가 입력창)
      screenshots/v41236-paper-pending-acct.png  (v1.1.0 ② 미체결 주문 · 내 계좌)
      screenshots/paper-trade-report.json
"""
import argparse, asyncio, base64, functools, http.server, json, os, re, socketserver, struct, sys, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SHOTS = os.path.join(ROOT, "screenshots")
DL = os.path.abspath(os.path.join(ROOT, "..", "..", "downloads"))
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL = [], []
T0 = time.time()
R = {}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(port):
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)[:320]) if detail != "" else ""))
    return ok


async def wait_until(pg, js, timeout=15000, step=150):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


def save_data_url(url, path):
    with open(path, "wb") as f:
        f.write(base64.b64decode(url.split(",", 1)[1]))


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    w, h = struct.unpack(">II", head[16:24])
    return w, h


def commas(n):
    return f"{int(round(n)):,}"


CANVAS_PIXELS_JS = """(sel) => {
  const cv = document.querySelector(sel);
  const ctx = cv.getContext('2d');
  const d = ctx.getImageData(0, 0, cv.width, cv.height).data;
  let n = 0, bright = 0;
  for (let i = 0; i < d.length; i += 16) {
    const r = d[i], g = d[i+1], b = d[i+2];
    if (r + g + b > 120) n++;
    if (r + g + b > 360) bright++;
  }
  return { n, bright, w: cv.width, h: cv.height };
}"""


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8987)
    a = ap.parse_args()
    os.makedirs(SHOTS, exist_ok=True)
    os.makedirs(DL, exist_ok=True)
    serve(a.port)
    base = f"http://127.0.0.1:{a.port}/tests/paper_trade_harness.html"
    R["base"] = base

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                  permissions=["clipboard-read", "clipboard-write"])
        pg = await ctx.new_page()
        errs, con = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        pg.on("console", lambda m: con.append(m.text[:300]) if m.type == "error" else None)
        await pg.goto(base, wait_until="domcontentloaded")
        await pg.wait_for_timeout(400)

        # ── 0) 정적 API ──
        api = await pg.evaluate("""() => {
          const M = window.MLPaperTrade || null;
          if (!M) return null;
          return { v: M.version, hasOpen: typeof window.openPaperTrade === 'function',
                   hasClose: typeof window.closePaperTrade === 'function',
                   seed: M.SEED, store: M.STORE_KEY, drawKey: M.DRAW_KEY,
                   levs: M.LEVERAGES, weights: M.WEIGHTS, tfs: M.TIMEFRAMES.map(t => t.k),
                   hasCard: typeof M.buildShareCanvas === 'function', hasRefill: typeof M.refill === 'function',
                   tests: Object.keys(M._test).length };
        }""")
        R["api"] = api
        check("모듈 로드 · window.openPaperTrade/closePaperTrade · MLPaperTrade API 노출",
              bool(api) and api.get("hasOpen") and api.get("hasClose") and api.get("hasCard") and api.get("v") == "1.2.0", api)
        check("기본 시드 1억 원(100,000,000) · localStorage 키 ml.paper.v1 · 작도 ml.paper.draw.v1",
              bool(api) and api.get("seed") == 100000000 and api.get("store") == "ml.paper.v1" and api.get("drawKey") == "ml.paper.draw.v1", api and {k: api[k] for k in ("seed", "store", "drawKey")})
        check("레버리지 1×~20× 6종 · 비중 25/50/75/전액 · 타임프레임 1분/5분/15분/1시간/일봉",
              bool(api) and api.get("levs") == [1, 2, 3, 5, 10, 20] and api.get("weights") == [25, 50, 75, 100]
              and api.get("tfs") == ["1m", "5m", "15m", "1h", "1d"], api and (api.get("levs"), api.get("weights"), api.get("tfs")))

        # ── 1) 모달 열기 ──
        await pg.click("#openBtn")
        ok = await wait_until(pg, "() => { const m = document.querySelector('#mlpModal'); return m && m.classList.contains('on'); }", 4000)
        await pg.wait_for_timeout(500)
        info = await pg.evaluate("""() => {
          const m = document.querySelector('#mlpModal'), body = document.querySelector('#mlpBody');
          const r = m.getBoundingClientRect();
          const safety = document.querySelector('#mlpSafety');
          const tabs = [...m.querySelectorAll('[data-mlp-tab]')].map(b => b.textContent.trim());
          const st = MLPaperTrade.getState();
          return { open: MLPaperTrade.isOpen(), rect: { w: Math.round(r.width), h: Math.round(r.height) },
                   overflowX: body.scrollWidth - body.clientWidth,
                   lock: document.documentElement.classList.contains('mlp-open'),
                   safety: safety ? safety.textContent.trim() : '',
                   safetyVisible: safety ? (safety.getBoundingClientRect().height > 0) : false,
                   tabs, cash: st.cash, total: st.total, seed: st.seed };
        }""")
        R["open"] = info
        check("모달 열림 · 스크롤 잠금(html.mlp-open) · 390px 가로 넘침 0", ok and info["open"] and info["lock"] and info["overflowX"] <= 0, info)
        check("안전 배지 고정 — '🎮 재미용 가상 머니 · 현금화 불가 · 투자 권유 아님'",
              "재미용 가상 머니" in info["safety"] and "현금화 불가" in info["safety"] and "투자 권유 아님" in info["safety"] and info["safetyVisible"], info["safety"])
        check("탭 3종(📈 주식 · 🪙 코인 · 📊 내 계좌) · 초기 현금/총자산 = 1억 원",
              len(info["tabs"]) == 3 and info["cash"] == 100000000 and info["total"] == 100000000 and info["seed"] == 100000000, info["tabs"])

        # ── 2) 주식 탭 — 실시간 시세/차트 로드 ──
        loaded = await wait_until(pg, """() => { const t = MLPaperTrade._test;
            const c = t.chart('stock'); const q = t.quotes().samsung;
            return c && c.n >= 60 && !c.loading && !c.demo && c.src.indexOf('네이버') >= 0 && q && q.live && q.src === '네이버' && q.p > 0; }""", 30000)
        await pg.wait_for_timeout(400)
        st0 = await pg.evaluate("""() => { const t = MLPaperTrade._test; const c = t.chart('stock'); const q = t.quotes().samsung; const st = t.ui();
            return { chart: c, q: q, market: st.stockMarket, sym: st.stockSymId,
                     note: document.querySelector('.mlp-mknote').textContent.trim(),
                     name: document.querySelector('#mlpStockQuote .mlp-q-name').textContent.trim(),
                     price: document.querySelector('#mlpStockPrice').textContent.trim(),
                     sum: document.querySelector('#mlpStockSum').textContent.trim(),
                     hasLev: !!document.querySelector('#mlpPaneStock [data-mlp-lev]'),
                     lead: document.querySelector('#mlpStockLive b').textContent.trim() }; }""")
        R["stock_init"] = st0
        check("주식 탭 — 삼성전자 실시간 시세(네이버) + 1분 캔들 로드 · DEMO 아님",
              loaded and st0["sym"] == "samsung" and st0["q"]["live"] and st0["q"]["src"] == "네이버"
              and st0["chart"]["n"] >= 60 and not st0["chart"]["demo"] and "네이버" in st0["chart"]["src"],
              {"q": st0["q"], "src": st0["chart"]["src"], "n": st0["chart"]["n"], "lead": st0["lead"]})
        check("주식은 현물 1× 전용(레버리지 칩 없음) · 안내 문구 · 가격/주문 요약 표시",
              st0["hasLev"] is False and "레버리지 없음" in st0["note"] and "1×" in st0["name"]
              and commas(st0["q"]["p"]) in st0["price"] and "25,000,000원어치 주문" in st0["sum"], {"note": st0["note"], "sum": st0["sum"]})
        px = await pg.evaluate(CANVAS_PIXELS_JS, "#mlpStockCv")
        R["stock_pixels"] = px
        check("주식 캔들 차트 실제 렌더(캔들·격자 픽셀 다수)", px["n"] > 400 and px["h"] > 300, px)

        # ── 3) 타임프레임 · 지표 · 작도 ──
        await pg.click('[data-mlp-tfs="stock"] [data-mlp-tf="5m"]')
        tf5 = await wait_until(pg, "() => { const c = MLPaperTrade._test.chart('stock'); return c.tf === '5m' && c.n >= 20 && !c.loading; }", 15000)
        c5 = await pg.evaluate("() => MLPaperTrade._test.chart('stock')")
        await pg.click('[data-mlp-tfs="stock"] [data-mlp-tf="1d"]')
        tf1d = await wait_until(pg, "() => { const c = MLPaperTrade._test.chart('stock'); return c.tf === '1d' && c.n >= 60 && !c.loading; }", 15000)
        c1d = await pg.evaluate("() => MLPaperTrade._test.chart('stock')")
        check("타임프레임 전환 — 5분(네이버 분봉 집계) · 일봉(네이버 일봉) 로드",
              tf5 and tf1d and "5분" in c5["src"] and "일봉" in c1d["src"] and c5["n"] >= 20 and c1d["n"] >= 60,
              {"5m": (c5["src"], c5["n"]), "1d": (c1d["src"], c1d["n"])})
        await pg.click('[data-mlp-tfs="stock"] [data-mlp-tf="1m"]')
        await wait_until(pg, "() => { const c = MLPaperTrade._test.chart('stock'); return c.tf === '1m' && c.n >= 60 && !c.loading; }", 15000)
        await pg.wait_for_timeout(300)

        h0 = await pg.evaluate("() => MLPaperTrade._test.chart('stock').canvasH")
        for k in ("bb", "rsi", "macd"):
            await pg.click(f'[data-mlp-inds="stock"] [data-mlp-ind="{k}"]')
            await pg.wait_for_timeout(120)
        await pg.wait_for_timeout(350)
        ind_on = await pg.evaluate("() => ({ flags: MLPaperTrade._test.chart('stock').flags, ind: MLPaperTrade._test.indicators('stock'), canvasH: MLPaperTrade._test.chart('stock').canvasH, on: [...document.querySelectorAll('[data-mlp-inds=\"stock\"] button.on')].map(b => b.textContent) })")
        ind_ok = all(isinstance(v, (int, float)) and v == v for v in [ind_on["ind"]["ma5"], ind_on["ind"]["bbUp"], ind_on["ind"]["bbLo"], ind_on["ind"]["rsi"], ind_on["ind"]["macd"], ind_on["ind"]["hist"]])
        check("보조지표 토글 — 볼린저밴드 · RSI(14) · MACD(12,26,9) 계산값 유효 · 캔버스 높이 증가",
              all(ind_on["flags"][k] for k in ("ma", "bb", "vol", "rsi", "macd")) and ind_ok and ind_on["canvasH"] > h0
              and 0 <= ind_on["ind"]["rsi"] <= 100 and set(["MA", "볼린저", "거래량", "RSI", "MACD"]).issubset(set(ind_on["on"])),
              {"ind": ind_on["ind"], "h": (h0, ind_on["canvasH"]), "on": ind_on["on"]})
        # 주식 스크린샷용으로는 MA+거래량만 남긴다
        for k in ("bb", "rsi", "macd"):
            await pg.click(f'[data-mlp-inds="stock"] [data-mlp-ind="{k}"]')
            await pg.wait_for_timeout(100)

        # 작도: 추세선 드래그
        box = await pg.locator("#mlpStockCv").bounding_box()
        W, H = box["width"], box["height"]
        ax, ay = box["x"] + W * 0.30, box["y"] + 58
        bx, by = box["x"] + W * 0.66, box["y"] + 104
        await pg.click('[data-mlp-tools="stock"] [data-mlp-tool="trend"]')
        await pg.mouse.move(ax, ay); await pg.mouse.down()
        await pg.mouse.move((ax + bx) / 2, (ay + by) / 2, steps=6)
        await pg.mouse.move(bx, by, steps=6); await pg.mouse.up()
        await pg.wait_for_timeout(250)
        d1 = await pg.evaluate("() => MLPaperTrade._test.chart('stock').drawings")
        store1 = await pg.evaluate("() => JSON.parse(localStorage.getItem('ml.paper.draw.v1') || '{}')")
        # 수평선 클릭
        await pg.click('[data-mlp-tools="stock"] [data-mlp-tool="hline"]')
        await pg.mouse.click(box["x"] + W * 0.5, box["y"] + 128)
        await pg.wait_for_timeout(200)
        d2 = await pg.evaluate("() => MLPaperTrade._test.chart('stock').drawings")
        store2 = await pg.evaluate("() => JSON.parse(localStorage.getItem('ml.paper.draw.v1') || '{}')")
        check("그리기 도구 — 추세선 드래그 · 수평선 탭 → 작도 2개 · localStorage 'samsung|1m' 자동 저장",
              len(d1) == 1 and d1[0]["type"] == "trend" and len(d2) == 2 and d2[1]["type"] == "hline"
              and len(store1.get("samsung|1m", [])) == 1 and len(store2.get("samsung|1m", [])) == 2,
              {"d1": d1[:1], "d2": d2, "keys": list(store2.keys())})
        # 도구 해제 후 선택/해제
        await pg.click('[data-mlp-tools="stock"] [data-mlp-tool="hline"]')
        await pg.wait_for_timeout(120)
        await pg.mouse.click(box["x"] + W * 0.48, box["y"] + 82)
        await pg.wait_for_timeout(150)
        sel1 = await pg.evaluate("() => MLPaperTrade._test.chart('stock').sel")
        await pg.mouse.click(box["x"] + W * 0.12, box["y"] + 152)
        await pg.wait_for_timeout(150)
        sel2 = await pg.evaluate("() => MLPaperTrade._test.chart('stock').sel")
        check("작도 선택 — 선을 탭하면 선택 · 빈 화면을 탭하면 선택 해제",
              sel1 is not None and sel1 == d2[0]["id"] and sel2 is None, {"sel1": sel1, "sel2": sel2})
        # 기간별 분리 저장 — 5분으로 가면 작도 0개, 1분으로 돌아오면 2개 복원
        await pg.click('[data-mlp-tfs="stock"] [data-mlp-tf="5m"]')
        await wait_until(pg, "() => { const c = MLPaperTrade._test.chart('stock'); return c.tf === '5m' && !c.loading && c.n >= 20; }", 15000)
        n_5m = await pg.evaluate("() => MLPaperTrade._test.chart('stock').drawings.length")
        await pg.click('[data-mlp-tfs="stock"] [data-mlp-tf="1m"]')
        await wait_until(pg, "() => { const c = MLPaperTrade._test.chart('stock'); return c.tf === '1m' && !c.loading && c.n >= 60; }", 15000)
        n_1m = await pg.evaluate("() => MLPaperTrade._test.chart('stock').drawings.length")
        check("작도 종목·기간별 저장 — 5분은 0개 · 1분으로 복귀하면 2개 복원",
              n_5m == 0 and n_1m == 2, {"5m": n_5m, "1m": n_1m})
        # 실행취소 → 1개, 다시 추가 → 전체지우기 → 0개
        await pg.click('[data-mlp-tools="stock"] [data-mlp-undo="1"]')
        await pg.wait_for_timeout(150)
        n_undo = await pg.evaluate("() => MLPaperTrade._test.chart('stock').drawings.length")
        await pg.click('[data-mlp-tools="stock"] [data-mlp-tool="hline"]')
        await pg.mouse.click(box["x"] + W * 0.5, box["y"] + 96)
        await pg.wait_for_timeout(150)
        await pg.click('[data-mlp-tools="stock"] [data-mlp-tool="hline"]')
        await pg.click('[data-mlp-tools="stock"] [data-mlp-clear="1"]')
        await pg.wait_for_timeout(150)
        n_clear = await pg.evaluate("() => MLPaperTrade._test.chart('stock').drawings.length")
        check("작도 실행취소 · 전체지우기", n_undo == 1 and n_clear == 0, {"undo": n_undo, "clear": n_clear})
        # 스크린샷용 추세선+수평선 하나씩 다시 그려 둔다
        await pg.click('[data-mlp-tools="stock"] [data-mlp-tool="trend"]')
        await pg.mouse.move(ax, ay); await pg.mouse.down(); await pg.mouse.move(bx, by, steps=8); await pg.mouse.up()
        await pg.wait_for_timeout(150)
        await pg.click('[data-mlp-tools="stock"] [data-mlp-tool="hline"]')
        await pg.mouse.click(box["x"] + W * 0.5, box["y"] + 122)
        await pg.wait_for_timeout(120)
        await pg.click('[data-mlp-tools="stock"] [data-mlp-tool="hline"]')
        await pg.wait_for_timeout(150)

        # ── 4) 주식 매수/매도 (현물 1×) ──
        await pg.click('[data-mlp-weights="stock"] [data-mlp-weight="25"]')
        await pg.wait_for_timeout(120)
        s_before = await pg.evaluate("() => MLPaperTrade.getState()")
        qb = await pg.evaluate("() => MLPaperTrade._test.quotes().samsung")
        await pg.click("#mlpStockBuy")
        await pg.wait_for_timeout(350)
        s_after = await pg.evaluate("() => MLPaperTrade.getState()")
        pos = s_after["positions"][0] if s_after["positions"] else None
        check("주식 매수 — 25% 비중(2,500만 원) → 현금 7,500만 원 · 삼성전자 포지션 생성(평단=현재가)",
              pos is not None and pos["kind"] == "stock" and pos["symId"] == "samsung" and s_after["cash"] == 75000000
              and abs(pos["cost"] - 25000000) < 1.5 and abs(pos["entry"] - qb["p"]) < 1e-6
              and s_after["trades"] == 1, {"cash": s_after["cash"], "pos": pos and {k: pos[k] for k in ("kind", "symId", "qty", "entry", "cost", "leverage")}})
        # 50% 매도
        await pg.click('[data-mlp-weights="stock"] [data-mlp-weight="50"]')
        s_pre = await pg.evaluate("() => MLPaperTrade.getState()")
        p_pre = s_pre["positions"][0]
        q_sell = await pg.evaluate("() => MLPaperTrade._test.quotes().samsung")
        await pg.click("#mlpStockSell")
        await pg.wait_for_timeout(350)
        s_mid = await pg.evaluate("() => MLPaperTrade.getState()")
        p_mid = s_mid["positions"][0] if s_mid["positions"] else None
        exp_cash = s_pre["cash"] + (p_pre["qty"] * 0.5) * q_sell["p"]
        check("주식 매도 — 50% 비중 → 수량 절반 · 현금 = 매도대금만큼 증가(수수료 0)",
              p_mid is not None and abs(p_mid["qty"] - p_pre["qty"] * 0.5) < 1e-6 and abs(s_mid["cash"] - exp_cash) < 2
              and s_mid["trades"] == 2, {"cash": s_mid["cash"], "exp": exp_cash, "qty": p_mid and p_mid["qty"]})
        # 전액 매도 → 포지션 종료
        await pg.click('[data-mlp-weights="stock"] [data-mlp-weight="100"]')
        await pg.click("#mlpStockSell")
        await pg.wait_for_timeout(350)
        s_flat = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), acc: MLPaperTrade._test.account() })")
        last_tr = s_flat["acc"]["trades"][-1]
        check("주식 전액 매도 — 보유 0건 · 현금 ≈ 1억 원 복귀 · 실현손익 거래 기록(pnl 필드)",
              len(s_flat["st"]["positions"]) == 0 and abs(s_flat["st"]["cash"] - 100000000) < 50 and "pnl" in last_tr and last_tr["type"] == "sell",
              {"cash": s_flat["st"]["cash"], "realized": s_flat["st"]["realized"], "last": {k: last_tr.get(k) for k in ("type", "name", "qty", "pnl", "pnlPct")}})
        # 계좌 화면용으로 삼성전자 25% 다시 매수
        await pg.click('[data-mlp-weights="stock"] [data-mlp-weight="25"]')
        await pg.click("#mlpStockBuy")
        await pg.wait_for_timeout(300)
        # 미장 — 환율 반영 확인
        await pg.click('[data-mlp-mkt="US"]')
        await wait_until(pg, "() => { const c = MLPaperTrade._test.chart('stock'); const q = MLPaperTrade._test.quotes().nvda; return MLPaperTrade._test.ui().stockMarket === 'US' && c.symId === 'nvda' && c.n >= 20 && !c.loading && q.live && q.src === 'CNBC'; }", 25000)
        us = await pg.evaluate("""() => { const t = MLPaperTrade._test; const st = t.ui(); const q = t.quotes().nvda; const fx = MLPaperTrade.getState().fx;
            return { market: st.stockMarket, sym: st.stockSymId, q: q, fx: fx,
                     head: document.querySelector('#mlpStockQuote').textContent,
                     sum: document.querySelector('#mlpStockSum').textContent,
                     chart: t.chart('stock') }; }""")
        exp_krw = commas(us["q"]["p"] * us["fx"])
        check("미장 전환 — NVDA 실시간(CNBC) · 원/달러 환율 반영 원화 환산 표시",
              us["market"] == "US" and us["sym"] == "nvda" and us["q"]["src"] == "CNBC" and us["fx"] > 1000
              and "원화 환산" in us["head"] and exp_krw[:4] in us["head"].replace(" ", ""), {"fx": us["fx"], "head": us["head"][:140], "exp": exp_krw})
        cash_us = (await pg.evaluate("() => MLPaperTrade.getState()"))["cash"]
        await pg.click('[data-mlp-weights="stock"] [data-mlp-weight="25"]')
        await pg.click("#mlpStockBuy")
        await pg.wait_for_timeout(350)
        us_pos = await pg.evaluate("() => MLPaperTrade.getState().positions.find(p => p.symId === 'nvda')")
        check("미장 매수 — 원화 잔고 차감 · 수량 = 투입 원화 ÷ (달러가 × 환율)",
              us_pos is not None and abs(us_pos["cost"] - int(cash_us * 0.25)) < 1.5 and us_pos["qty"] > 0
              and abs(us_pos["qty"] * us_pos["entry"] * us_pos["fxAtOpen"] - us_pos["cost"]) < 2,
              us_pos and {k: us_pos[k] for k in ("qty", "entry", "cost", "fxAtOpen")})
        await pg.click('[data-mlp-weights="stock"] [data-mlp-weight="100"]')
        await pg.click("#mlpStockSell")
        await pg.wait_for_timeout(350)
        us_after = await pg.evaluate("() => MLPaperTrade.getState()")
        check("미장 전량 매도 — NVDA 포지션 종료 · 현금 복귀", not any(p["symId"] == "nvda" for p in us_after["positions"]),
              {"cash": us_after["cash"], "positions": [p["symId"] for p in us_after["positions"]]})
        # 국장/삼성전자로 복귀
        await pg.click('[data-mlp-mkt="KR"]')
        await wait_until(pg, "() => { const c = MLPaperTrade._test.chart('stock'); return MLPaperTrade._test.ui().stockSymId === 'samsung' && c.n >= 60 && !c.loading; }", 20000)
        await pg.wait_for_timeout(400)

        # ── 5) 코인 탭 — 실시간 WS · 레버리지 · 청산가 ──
        await pg.click('[data-mlp-tab="coin"]')
        coin_ready = await wait_until(pg, """() => { const t = MLPaperTrade._test; const c = t.chart('coin'); const q = t.quotes().btc; const rt = t.realtime();
            return c.symId === 'btc' && c.n >= 30 && !c.loading && q.live && ['binance-ws','upbit-ws','poll'].includes(rt.mode); }""", 25000)
        await pg.wait_for_timeout(400)
        c0 = await pg.evaluate("""() => { const t = MLPaperTrade._test; return { chart: t.chart('coin'), rt: t.realtime(), q: t.quotes().btc, lev: t.ui().coinLev,
            riskHidden: document.querySelector('#mlpCoinRisk').hidden, lead: document.querySelector('#mlpCoinLive b').textContent.trim(),
            onLev: document.querySelector('#mlpCoinLev button.on, [data-mlp-levs] button.on')?.textContent || '',
            liq: document.querySelector('#mlpCoinLiq').textContent.trim(), sum: document.querySelector('#mlpCoinSum').textContent.trim() }; }""")
        R["coin_init"] = c0
        check("코인 탭 — BTC 업비트 원화 캔들 + 실시간 체결(바이낸스 WS 1순위 → 업비트 WS 폴백)",
              coin_ready and c0["chart"]["n"] >= 30 and not c0["chart"]["demo"] and "업비트" in c0["chart"]["src"]
              and c0["rt"]["mode"] in ("binance-ws", "upbit-ws", "poll") and c0["lead"].startswith("LIVE"), {"rt": c0["rt"], "lead": c0["lead"], "src": c0["chart"]["src"]})
        t0 = await pg.evaluate("() => MLPaperTrade._test.realtime().ticks")
        tick_ok = await wait_until(pg, f"() => MLPaperTrade._test.realtime().ticks > {t0}", 12000, 250)
        t1 = await pg.evaluate("() => MLPaperTrade._test.realtime().ticks")
        q1 = await pg.evaluate("() => MLPaperTrade._test.quotes().btc")
        check("코인 실시간 틱 수신 — 체결 틱 증가(WS 체결 + 3초 무체결 시 2초 보충 갱신)", tick_ok and t1 > t0, {"ticks": (t0, t1), "p": q1["p"], "ts": q1["ts"]})
        check("코인 기본 레버리지 1× · 1× 선택 · 5배 미만 위험 안내 숨김",
              c0["lev"] == 1 and "1×" in c0["onLev"] and c0["riskHidden"] is True, {"lev": c0["lev"], "on": c0["onLev"]})
        await pg.click('[data-mlp-levs="coin"] [data-mlp-lev="5"]')
        await pg.wait_for_timeout(200)
        c5x = await pg.evaluate("""() => { const t = MLPaperTrade._test; const q = t.quotes().btc; const el = document.querySelector('#mlpCoinRisk');
            return { lev: t.ui().coinLev, riskHidden: el.hidden, risk: el.textContent.trim(), liq: document.querySelector('#mlpCoinLiq').textContent.trim(),
                     sum: document.querySelector('#mlpCoinSum').textContent.trim(), price: q.p, cash: MLPaperTrade.getState().cash,
                     weights: MLPaperTrade.getState().weights,
                     calcL: t.calcLiq('long', q.p, 5), calcS: t.calcLiq('short', q.p, 5) }; }""")
        exp_coin_sum = "증거금 " + commas(int(c5x["cash"] * 0.25)) + "원 · 5배 · 총 " + commas(int(c5x["cash"] * 0.25) * 5) + "원어치 베팅"
        liq_nums = [int(x.replace(",", "").replace("원", "")) for x in re.findall(r"[\d,]{5,}원", c5x["liq"])]
        liq_ok = (len(liq_nums) >= 2 and abs(liq_nums[0] / liq_nums[1] - (0.8 / 1.2)) < 2e-3
                  and abs(liq_nums[0] / c5x["price"] - 0.8) < 0.004 and abs(liq_nums[1] / c5x["price"] - 1.2) < 0.004)
        check("5× 선택 — 빨간 위험 안내 표시 · 예상 청산가 자동 계산(롱 0.8× / 숏 1.2×) · 주문 1줄 요약(별도 증거금 비중 25%)",
              c5x["lev"] == 5 and c5x["riskHidden"] is False and "5배" in c5x["risk"]
              and "예상 청산가" in c5x["liq"] and "−20%" in c5x["liq"] and liq_ok and abs(c5x["calcL"] - c5x["price"] * 0.8) < 1e-6
              and abs(c5x["calcS"] - c5x["price"] * 1.2) < 1e-6 and c5x["sum"] == exp_coin_sum and c5x["weights"] == {"stock": 100, "coin": 25},
              {"liq": c5x["liq"], "nums": liq_nums, "price": c5x["price"], "sum": c5x["sum"], "exp": exp_coin_sum, "weights": c5x["weights"]})
        await pg.click('[data-mlp-levs="coin"] [data-mlp-lev="20"]')
        await pg.wait_for_timeout(120)
        r20 = await pg.evaluate("() => MLPaperTrade._test.ui().coinLev")
        await pg.click('[data-mlp-levs="coin"] [data-mlp-lev="1"]')
        await pg.wait_for_timeout(120)
        r1 = await pg.evaluate("() => ({ lev: MLPaperTrade._test.ui().coinLev, riskHidden: document.querySelector('#mlpCoinRisk').hidden })")
        await pg.click('[data-mlp-levs="coin"] [data-mlp-lev="5"]')
        await pg.wait_for_timeout(120)
        check("20× 선택 가능 · 1×로 돌아오면 위험 안내 숨김", r20 == 20 and r1["lev"] == 1 and r1["riskHidden"] is True, {"r20": r20, "r1": r1})

        # 코인 지표 토글(RSI·MACD·볼린저) + 작도
        hc0 = await pg.evaluate("() => MLPaperTrade._test.chart('coin').canvasH")
        await pg.click('[data-mlp-inds="coin"] [data-mlp-ind="bb"]')
        await pg.click('[data-mlp-inds="coin"] [data-mlp-ind="rsi"]')
        await pg.click('[data-mlp-inds="coin"] [data-mlp-ind="macd"]')
        await pg.wait_for_timeout(400)
        ci = await pg.evaluate("() => ({ flags: MLPaperTrade._test.chart('coin').flags, ind: MLPaperTrade._test.indicators('coin'), canvasH: MLPaperTrade._test.chart('coin').canvasH })")
        ind_c_ok = all(isinstance(v, (int, float)) and v == v for v in [ci["ind"]["rsi"], ci["ind"]["macd"], ci["ind"]["hist"], ci["ind"]["bbUp"], ci["ind"]["bbLo"]])
        check("코인 차트 보조지표 — 볼린저 · RSI · MACD 서브패널 렌더 · 캔버스 높이 증가",
              all(ci["flags"][k] for k in ("ma", "bb", "vol", "rsi", "macd")) and ind_c_ok and ci["canvasH"] > hc0 + 80,
              {"h": (hc0, ci["canvasH"]), "ind": ci["ind"]})
        await pg.click('[data-mlp-tools="coin"] [data-mlp-tool="trend"]')
        await pg.evaluate("() => { const c = document.getElementById('mlpCoinCv'); c.scrollIntoView({ block: 'center' }); }")
        await pg.wait_for_timeout(250)
        cbox = await pg.locator("#mlpCoinCv").bounding_box()
        CW, CH = cbox["width"], cbox["height"]
        cax, cay = cbox["x"] + CW * 0.28, cbox["y"] + 50
        cbx, cby = cbox["x"] + CW * 0.72, cbox["y"] + 108
        await pg.mouse.move(cax, cay); await pg.mouse.down(); await pg.mouse.move(cbx, cby, steps=8); await pg.mouse.up()
        await pg.wait_for_timeout(150)
        await pg.click('[data-mlp-tools="coin"] [data-mlp-tool="hline"]')
        await pg.mouse.click(cbox["x"] + CW * 0.45, cbox["y"] + 138)
        await pg.wait_for_timeout(120)
        await pg.click('[data-mlp-tools="coin"] [data-mlp-tool="hline"]')
        await pg.wait_for_timeout(200)
        cd = await pg.evaluate("() => MLPaperTrade._test.chart('coin').drawings")
        check("코인 차트 작도 — 추세선 + 수평선 (BTC|1m 저장)", len(cd) == 2 and cd[0]["type"] == "trend" and cd[1]["type"] == "hline",
              {"n": len(cd), "keys": list((await pg.evaluate("() => JSON.parse(localStorage.getItem('ml.paper.draw.v1') || '{}')")).keys())})

        # 코인 5× 롱 진입
        pre_coin = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), q: MLPaperTrade._test.quotes().btc })")
        await pg.click('[data-mlp-weights="coin"] [data-mlp-weight="25"]')
        await pg.wait_for_timeout(120)
        await pg.click("#mlpCoinLong")
        await pg.wait_for_timeout(400)
        after_long = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), acc: MLPaperTrade._test.account(), q: MLPaperTrade._test.quotes().btc })")
        lp = [p for p in after_long["st"]["positions"] if p["kind"] == "coin" and p["symId"] == "btc"]
        lp = lp[-1] if lp else None
        exp_margin = int(pre_coin["st"]["cash"] * 0.25)
        check("코인 5× 롱 진입 — 증거금 25% 차감 · 수량 = 증거금×5÷진입가 · 청산가 = 진입가×0.8",
              lp is not None and lp["side"] == "long" and lp["leverage"] == 5 and abs(lp["margin"] - exp_margin) < 1.5
              and abs(lp["qty"] - lp["margin"] * 5 / lp["entry"]) < 1e-6 and abs(lp["liq"] - lp["entry"] * 0.8) < 1e-6
              and abs(pre_coin["st"]["cash"] - lp["margin"] - after_long["st"]["cash"]) < 2,
              lp and {k: lp[k] for k in ("side", "leverage", "margin", "entry", "qty", "liq")})
        # 강제 청산 시뮬레이션
        realized_before = after_long["st"]["realized"]
        liq_price = lp["liq"] if lp else 0
        orig_px = lp["entry"] if lp else 0
        await pg.evaluate(f"() => MLPaperTrade._test.simulatePrice('btc', {liq_price * 0.985})")
        await pg.wait_for_timeout(450)
        after_liq = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), acc: MLPaperTrade._test.account() })")
        has_liq = [p for p in after_liq["st"]["positions"] if p.get("pid") == (lp or {}).get("pid")]
        last_tr = after_liq["acc"]["trades"][-1]
        check("강제 청산 — 실시간 가격이 청산가 이탈 시 포지션 자동 정리 · 증거금 100% 손실 · '강제청산' 기록",
              len(has_liq) == 0 and last_tr.get("type") == "liquidation" and abs(last_tr.get("pnl", 0) + (lp or {}).get("margin", 0)) < 1.5
              and after_liq["st"]["realized"] < realized_before - lp["margin"] * 0.9,
              {"last": {k: last_tr.get(k) for k in ("type", "name", "leverage", "pnl", "pnlPct")}, "realized": after_liq["st"]["realized"]})
        # 청산 시뮬레이션으로 왜곡된 가격을 실제 시세로 되돌린 뒤 다시 5× 롱 진입 (스크린샷·계좌용)
        await pg.evaluate(f"() => MLPaperTrade._test.simulatePrice('btc', {orig_px})")
        await pg.wait_for_timeout(350)
        await pg.click('[data-mlp-levs="coin"] [data-mlp-lev="5"]')
        await pg.click('[data-mlp-weights="coin"] [data-mlp-weight="25"]')
        await pg.wait_for_timeout(120)
        await pg.click("#mlpCoinLong")
        await pg.wait_for_timeout(500)
        # 토스트가 사라질 때까지 기다린 뒤, 차트(RSI·MACD 서브패널 포함)가 주문 패널 위로 온전히 보이게 스크롤
        await pg.wait_for_timeout(2400)
        await pg.evaluate("""() => { const body = document.querySelector('#mlpBody');
            const chart = document.querySelector('#mlpPaneCoin .mlp-chart');
            const target = body.scrollTop + (chart.getBoundingClientRect().top - body.getBoundingClientRect().top) - 2;
            body.scrollTop = Math.max(0, target); }""")
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=os.path.join(DL, "paper-trade-coin.png"))
        R["coin_shot"] = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), chart: MLPaperTrade._test.chart('coin'), rt: MLPaperTrade._test.realtime() })")

        # ── 6) 주식 탭 스크린샷 ──
        await pg.click('[data-mlp-tab="stock"]')
        await pg.wait_for_timeout(2400)
        await pg.evaluate("() => { document.querySelector('#mlpBody').scrollTop = 0; }")
        await pg.wait_for_timeout(450)
        stock_fit = await pg.evaluate("""() => { const body = document.querySelector('#mlpBody');
            const chart = document.querySelector('#mlpPaneStock .mlp-chart').getBoundingClientRect();
            const order = document.querySelector('#mlpPaneStock .mlp-order').getBoundingClientRect();
            const ohlc = document.querySelector('#mlpStockOhlc').getBoundingClientRect();
            return { ohlcBottom: Math.round(ohlc.bottom), orderTop: Math.round(order.top), chartBottom: Math.round(chart.bottom), overflow: Math.round(body.scrollHeight - body.clientHeight) }; }""")
        R["stock_fit"] = stock_fit
        await pg.screenshot(path=os.path.join(DL, "paper-trade-stock.png"))
        R["stock_shot"] = await pg.evaluate("() => ({ chart: MLPaperTrade._test.chart('stock'), total: MLPaperTrade.getState().total })")

        # ── 7) 내 계좌 탭 (영웅문S 스타일) ──
        await pg.click('[data-mlp-tab="acct"]')
        await pg.wait_for_timeout(800)
        acct = await pg.evaluate("""() => { const st = MLPaperTrade.getState();
          const g = id => (document.getElementById(id) || {}).textContent || '';
          const rows = [...document.querySelectorAll('#mlpPosList .mlp-pos')].map(r => ({ txt: r.textContent.replace(/\\s+/g, ' ').trim(), pid: r.getAttribute('data-mlp-pos'), jump: r.getAttribute('data-mlp-jump'), close: (r.querySelector('[data-mlp-close]') || {}).textContent }));
          const trades = [...document.querySelectorAll('#mlpTradeList .mlp-trade')].map(r => r.textContent.replace(/\\s+/g, ' ').trim());
          const w = ['mlpAllocStk', 'mlpAllocCoin', 'mlpAllocCash'].map(id => parseFloat(document.getElementById(id).style.width) || 0);
          return { st, total: g('mlpAcctTotal'), ret: g('mlpAcctRet'), pnl: g('mlpAcctPnl'), cash: g('mlpAcctCash'), cost: g('mlpAcctCost'), eval: g('mlpAcctEval'), real: g('mlpAcctReal'),
                   allocW: w, allocT: [g('mlpAllocStkT'), g('mlpAllocCoinT'), g('mlpAllocCashT')],
                   statN: g('mlpStatN'), statWin: g('mlpStatWin'), statBest: g('mlpStatBest'), statWorst: g('mlpStatWorst'),
                   rows, trades, overflowX: document.querySelector('#mlpBody').scrollWidth - document.querySelector('#mlpBody').clientWidth }; }""")
        R["acct"] = acct
        def won_int(s):
            m = re.sub(r"[^\d-]", "", s or "")
            return int(m) if m not in ("", "-") else 0
        tot_ok = abs(won_int(acct["total"]) - acct["st"]["total"]) <= max(10, abs(acct["st"]["total"]) * 0.003)
        check("내 계좌 상단 그리드 — 추정예탁자산·총 평가손익·총 수익률(1억 대비)·주문가능·총 매입·총 평가·실현손익",
              tot_ok and acct["cash"] == commas(acct["st"]["cash"]) + "원" and acct["cost"] != "-" and acct["eval"] != "-"
              and acct["real"] != "-" and acct["ret"].endswith("%") and acct["pnl"] != "-" and acct["overflowX"] <= 0
              and "원" in acct["total"] and "원" in acct["pnl"] and "원" in acct["eval"], 
              {"total": acct["total"], "st_total": acct["st"]["total"], "ret": acct["ret"], "pnl": acct["pnl"], "cash": acct["cash"], "cost": acct["cost"], "eval": acct["eval"], "real": acct["real"]})
        check("자산 비중 컬러 막대 — 주식/코인/현금 비중 합 ≈ 100% · 라벨 표시",
              abs(sum(acct["allocW"]) - 100) < 0.5 and all("%" in t for t in acct["allocT"]) and acct["allocW"][1] > 0,
              {"w": acct["allocW"], "labels": acct["allocT"]})
        cvpix = await pg.evaluate(CANVAS_PIXELS_JS, "#mlpCurveCv")
        check("누적 수익 곡선 미니 차트 렌더(스냅샷 선 그래프)", cvpix["n"] > 250, cvpix)
        check("보유 종목 리스트 — 2건(주식 1 + 코인 1) · 익숙한 2줄/4열(수량·평단·현재가·비중 / 매입금액·평가금액·청산가·전량버튼)",
              len(acct["rows"]) == 2 and any("현물 1×" in r["txt"] and "전량 매도" in (r["close"] or "") for r in acct["rows"])
              and any("롱 5×" in r["txt"] and "예상 청산가" in r["txt"] and "전량 청산" in (r["close"] or "") for r in acct["rows"])
              and all("매입평균가" in r["txt"] and "평가금액" in r["txt"] and "비중" in r["txt"] for r in acct["rows"]),
              {"rows": [r["txt"][:90] for r in acct["rows"]]})
        check("투자 성적표 통계(총 거래 횟수·승률·최고 수익·최대 손실) + 최근 거래 내역 리스트",
              acct["statN"].endswith("회") and acct["statWin"].endswith("%") and acct["statBest"] != "-" and acct["statWorst"] != "-"
              and len(acct["trades"]) >= 4 and any("강제청산" in t for t in acct["trades"]),
              {"N": acct["statN"], "win": acct["statWin"], "best": acct["statBest"], "worst": acct["statWorst"], "trades": len(acct["trades"])})
        await pg.screenshot(path=os.path.join(SHOTS, "paper-trade-account.png"))
        # 보유 행 탭 → 해당 종목 차트로 즉시 이동
        stock_row_pid = next(r["pid"] for r in acct["rows"] if r["jump"] == "samsung")
        await pg.click(f'[data-mlp-pos="{stock_row_pid}"] .mlp-pos-nm')
        await pg.wait_for_timeout(500)
        jump = await pg.evaluate("() => ({ tab: MLPaperTrade._test.ui().tab, sym: MLPaperTrade._test.ui().stockSymId, market: MLPaperTrade._test.ui().stockMarket, chart: MLPaperTrade._test.chart('stock').symId })")
        check("보유 종목 행 탭 → 해당 종목 차트 탭으로 즉시 이동(삼성전자)", jump["tab"] == "stock" and jump["sym"] == "samsung" and jump["chart"] == "samsung", jump)
        await pg.click('[data-mlp-tab="acct"]')
        await pg.wait_for_timeout(500)

        # ── 8) 성적표 공유 카드 PNG 1080×1350 ──
        await pg.click("#mlpShareBtn")
        await pg.wait_for_timeout(700)
        share = await pg.evaluate("""() => { const M = MLPaperTrade; const cv = M.buildShareCanvas(); const prev = document.getElementById('mlpSharePrev');
          return { open: !document.getElementById('mlpShare').hidden, w: cv.width, h: cv.height, url: cv.toDataURL('image/png'), prevW: prev.width, prevH: prev.height }; }""")
        share_path = os.path.join(DL, "paper-trade-share.png")
        save_data_url(share["url"], share_path)
        sw_, sh_ = png_size(share_path)
        R["share"] = {"w": sw_, "h": sh_, "open": share["open"], "bytes": os.path.getsize(share_path)}
        check("성적표 공유 카드 PNG 생성 — 1080×1350 · 저장(paper-trade-share.png) · 공유 오버레이 열림",
              share["open"] and share["w"] == 1080 and share["h"] == 1350 and sw_ == 1080 and sh_ == 1350
              and os.path.getsize(share_path) > 60000 and share["prevW"] == 1080, R["share"])
        await pg.screenshot(path=os.path.join(SHOTS, "paper-trade-share-open.png"))
        await pg.click("#mlpShareClose")
        await pg.wait_for_timeout(200)

        # ── 9) 1터치 전량 청산 ──
        pre_close = await pg.evaluate("() => MLPaperTrade.getState()")
        coin_row_pid = next(r["pid"] for r in acct["rows"] if r["jump"] == "btc")
        await pg.click(f'[data-mlp-pos="{coin_row_pid}"] [data-mlp-close]')
        await pg.wait_for_timeout(450)
        post_close = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), acc: MLPaperTrade._test.account() })")
        check("보유 코인 1터치 '전량 청산' — 포지션 제거 · 현금 = 증거금+평가손익 반영 · 청산 거래 기록",
              not any(p["pid"] == coin_row_pid for p in post_close["st"]["positions"])
              and post_close["st"]["cash"] > pre_close["cash"]
              and post_close["acc"]["trades"][-1]["type"] == "close",
              {"cash": (pre_close["cash"], post_close["st"]["cash"]), "last": {k: post_close["acc"]["trades"][-1].get(k) for k in ("type", "name", "pnl", "pnlPct")}})

        # ── 10) 하루 1회 무료 리필 (1억 원 복구) ──
        await pg.click('[data-mlp-tab="acct"]')
        await pg.wait_for_timeout(400)
        await pg.click("#mlpRefillBtn")
        await pg.wait_for_timeout(500)
        rf1 = await pg.evaluate("""() => { const M = MLPaperTrade; const st = M.getState(); const acc = M._test.account();
            return { st, refillDate: acc.refillDate, today: new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10),
                     btn: document.querySelector('#mlpRefillBtn').textContent.trim(), disabled: document.querySelector('#mlpRefillBtn').disabled,
                     topDisabled: document.querySelector('#mlpTopRefill').disabled, ls: JSON.parse(localStorage.getItem('ml.paper.v1')).refillDate }; }""")
        check("하루 1회 무료 리필 — 현금 1억 원 복구 · 보유/거래 초기화 · refillDate 저장 · 버튼 잠금",
              rf1["st"]["cash"] == 100000000 and rf1["st"]["total"] == 100000000 and len(rf1["st"]["positions"]) == 0
              and rf1["refillDate"] == rf1["today"] and rf1["ls"] == rf1["today"] and rf1["disabled"] and rf1["topDisabled"]
              and "리필 완료" in rf1["btn"], {"cash": rf1["st"]["cash"], "date": rf1["refillDate"], "btn": rf1["btn"]})
        rf2 = await pg.evaluate("() => MLPaperTrade.refill()")
        check("같은 날 두 번째 리필 차단", isinstance(rf2, dict) and rf2.get("ok") is False, rf2)

        # ── 11) 닫기/열기 API ──
        await pg.keyboard.press("Escape")
        await pg.wait_for_timeout(450)
        esc = await pg.evaluate("() => ({ open: MLPaperTrade.isOpen(), cls: document.documentElement.classList.contains('mlp-open') })")
        opened = await pg.evaluate("() => { window.openPaperTrade(); return MLPaperTrade.isOpen(); }")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => window.closePaperTrade()")
        await pg.wait_for_timeout(400)
        closed = await pg.evaluate("() => MLPaperTrade.isOpen()")
        check("Escape 닫기 · window.openPaperTrade() 재열기 · window.closePaperTrade() 동작",
              esc["open"] is False and esc["cls"] is False and opened is True and closed is False, {"esc": esc, "opened": opened, "closed": closed})

        # ── 11b) v1.1.0 — 고정 보유종목 칩 바 · 시장가/지정가 · 미체결 주문 ──
        await pg.evaluate("() => { MLPaperTrade.resetAll(); window.openPaperTrade(); }")
        await pg.wait_for_timeout(1200)
        hb0 = await pg.evaluate("""() => { const h = document.getElementById('mlpHoldBar'); const r = h.getBoundingClientRect();
            return { exists: !!h, txt: h.textContent.trim(), h: Math.round(r.height), empty: !!h.querySelector('.mlp-hbar-empty'),
                     sum: !!h.querySelector('.mlp-hsum'), chips: h.querySelectorAll('.mlp-hchip').length }; }""")
        check("v1.2.0 보유 칩 바 — 0건이면 '보유 종목 없음 · 아래에서 첫 주문을 넣어보세요' 안내 1줄만(종합 요약·칩 없음)",
              hb0["exists"] and hb0["chips"] == 0 and hb0["empty"] and hb0["sum"] is False
              and "보유 종목 없음" in hb0["txt"] and "첫 주문" in hb0["txt"], hb0)

        await pg.click('#mlpStockBuy'); await pg.wait_for_timeout(400)
        await pg.click('[data-mlp-tab="coin"]'); await pg.wait_for_timeout(700)
        await pg.click('[data-mlp-levs="coin"] [data-mlp-lev="1"]'); await pg.wait_for_timeout(150)
        await pg.click('[data-mlp-weights="coin"] [data-mlp-weight="25"]'); await pg.wait_for_timeout(150)
        await pg.click('#mlpCoinLong'); await pg.wait_for_timeout(450)
        hb1 = await pg.evaluate("""() => { const h = document.getElementById('mlpHoldBar');
            const chips = [...h.querySelectorAll('.mlp-hchip')].map(c => ({ jump: c.getAttribute('data-mlp-hjump'), cur: c.classList.contains('cur'),
              txt: c.textContent.replace(/\\s+/g, ' ').trim(), pct: (c.querySelector('[data-mlp-hpct]') || {}).textContent, cls: (c.querySelector('[data-mlp-hpct]') || {}).className,
              pnl: (c.querySelector('[data-mlp-hpnl]') || {}).textContent }));
            const sc = h.querySelector('.mlp-hchips'); const cs = sc ? getComputedStyle(sc) : null;
            return { chips, n: chips.length, scrollOk: !!cs && cs.overflowX === 'auto' && cs.overflowY === 'hidden',
                     sum: (h.querySelector('.mlp-hsum') || {}).textContent.replace(/\\s+/g, ' ').trim() }; }""")
        stock_chip = next((c for c in hb1["chips"] if c["jump"] == "samsung"), None)
        coin_chip = next((c for c in hb1["chips"] if c["jump"] == "btc"), None)
        def pct_cls_ok(c):
            return ((c["cls"] == "up" and c["pct"].startswith("+")) or (c["cls"] == "down" and c["pct"].startswith("-"))
                    or (c["cls"] == "flat" and c["pct"] == "0.00%"))
        check("v1.2.0 보유 칩 바 — 보유 2건: [현물] 삼성전자 +N% +N원 · [롱 1×] 비트코인 +N% +N원 (수익 빨강 / 손실 파랑) · 현재 보고 있는 코인 칩만 골드 강조 · 종합 1줄 요약",
              hb1["n"] == 2 and stock_chip and coin_chip and "현물" in stock_chip["txt"] and "삼성전자" in stock_chip["txt"]
              and "롱 1×" in coin_chip["txt"] and "비트코인" in coin_chip["txt"]
              and stock_chip["pct"].endswith("%") and coin_chip["pct"].endswith("%")
              and stock_chip["pnl"].endswith("원") and coin_chip["pnl"].endswith("원")
              and "총 평가손익" in hb1["sum"] and "2종목" in hb1["sum"] and "내 계좌" in hb1["sum"]
              and pct_cls_ok(stock_chip) and pct_cls_ok(coin_chip)
              and coin_chip["cur"] is True and stock_chip["cur"] is False and hb1["scrollOk"], hb1)

        # (b) 실시간 틱 갱신 — 시세가 바뀌면 칩 수익률 즉시 갱신(빨강/파랑)
        live_chip = await pg.evaluate("""() => { const t = MLPaperTrade._test; const q = t.quotes().btc;
            const pos = t.account().positions.find(p => p.kind === 'coin');
            const old = q.p; q.p = pos.entry * 1.05; t.refresh();
            const chip = [...document.querySelectorAll('#mlpHoldBar .mlp-hchip')].find(c => c.getAttribute('data-mlp-hjump') === 'btc');
            const up = { txt: chip.querySelector('[data-mlp-hpct]').textContent, cls: chip.querySelector('[data-mlp-hpct]').className };
            q.p = pos.entry * 0.97; t.refresh();
            const dn = { txt: chip.querySelector('[data-mlp-hpct]').textContent, cls: chip.querySelector('[data-mlp-hpct]').className };
            q.p = old; t.refresh(); return { up, dn, entry: pos.entry }; }""")
        check("v1.1.0 칩 실시간 갱신 — +5% → '+5.00%' 빨강(up) · −3% → '-3.00%' 파랑(down)",
              live_chip["up"]["txt"] == "+5.00%" and live_chip["up"]["cls"] == "up"
              and live_chip["dn"]["txt"] == "-3.00%" and live_chip["dn"]["cls"] == "down", live_chip)

        # (c) 1터치 이동 — 다른 종목을 보다가도 칩을 누르면 해당 탭·종목 차트로 즉시 이동
        await pg.click('[data-mlp-tab="stock"]'); await pg.wait_for_timeout(500)
        await pg.click('#mlpStockSyms [data-mlp-sym="hynix"]'); await pg.wait_for_timeout(400)
        cur_h = await pg.evaluate("() => MLPaperTrade._test.ui().stockSymId")
        await pg.click('#mlpHoldBar [data-mlp-hjump="btc"]'); await pg.wait_for_timeout(600)
        j1 = await pg.evaluate("() => ({ tab: MLPaperTrade._test.ui().tab, coin: MLPaperTrade._test.ui().coinSymId, chart: MLPaperTrade._test.chart('coin').symId, scroll: document.querySelector('#mlpBody').scrollTop })")
        await pg.click('#mlpHoldBar [data-mlp-hjump="samsung"]'); await pg.wait_for_timeout(600)
        j2 = await pg.evaluate("""() => ({ tab: MLPaperTrade._test.ui().tab, sym: MLPaperTrade._test.ui().stockSymId, chart: MLPaperTrade._test.chart('stock').symId,
            curSamsung: document.querySelector('#mlpHoldBar [data-mlp-hjump="samsung"]').classList.contains('cur'),
            curBtc: document.querySelector('#mlpHoldBar [data-mlp-hjump="btc"]').classList.contains('cur') })""")
        check("v1.1.0 칩 1터치 이동 — 하이닉스 보는 중 비트코인 칩 → 코인 탭 BTC 차트 · 삼성전자 칩 → 주식 탭 삼성전자 차트 + 골드 강조 이동",
              cur_h == "hynix" and j1["tab"] == "coin" and j1["coin"] == "btc" and j1["chart"] == "btc"
              and j2["tab"] == "stock" and j2["sym"] == "samsung" and j2["chart"] == "samsung"
              and j2["curSamsung"] and not j2["curBtc"], {"cur": cur_h, "j1": j1, "j2": j2})

        # (d) 시장가 | 지정가 토글 · 지정가 입력창 · -1% / 현재가 / +1% 퀵 버튼
        await pg.wait_for_timeout(400)
        ot0 = await pg.evaluate("() => ({ type: MLPaperTrade.getState().orderType, on: document.querySelector('[data-mlp-otype=\"stock\"] button.on').textContent.trim(), hidden: document.getElementById('mlpStockLimitRow').hidden })")
        await pg.click('[data-mlp-otype="stock"] [data-mlp-ot="limit"]'); await pg.wait_for_timeout(200)
        ot1 = await pg.evaluate("""() => { const q = MLPaperTrade._test.quotes().samsung; const inp = document.getElementById('mlpStockLimit');
            return { type: MLPaperTrade.getState().orderType.stock, hidden: document.getElementById('mlpStockLimitRow').hidden, val: inp.value, p: q.p,
                     btns: [...document.querySelectorAll('#mlpStockLimitRow button')].map(b => b.textContent.trim()),
                     sum: document.getElementById('mlpStockSum').textContent.trim() }; }""")
        await pg.click('#mlpStockLimitRow [data-mlp-qp="-1"]'); await pg.wait_for_timeout(150)
        q_m1 = await pg.evaluate("() => ({ val: +document.getElementById('mlpStockLimit').value, p: MLPaperTrade._test.quotes().samsung.p, sum: document.getElementById('mlpStockSum').textContent.trim() })")
        await pg.click('#mlpStockLimitRow [data-mlp-qp="0"]'); await pg.wait_for_timeout(150)
        q_cur = await pg.evaluate("() => +document.getElementById('mlpStockLimit').value")
        await pg.click('#mlpStockLimitRow [data-mlp-qp="1"]'); await pg.wait_for_timeout(150)
        q_p1 = await pg.evaluate("() => +document.getElementById('mlpStockLimit').value")
        check("v1.1.0 주문 유형 토글 — 기본 시장가 · 지정가 선택 시 가격 입력창 + '-1% / 현재가 / +1%' 퀵 버튼 · 현재가 자동 채움",
              ot0["on"] == "시장가" and ot0["hidden"] is True and ot1["type"] == "limit" and ot1["hidden"] is False
              and ot1["btns"] == ["-1%", "현재가", "+1%"] and abs(float(ot1["val"]) - round(ot1["p"])) <= 1, {"ot0": ot0, "ot1": ot1})
        check("v1.1.0 지정가 퀵 버튼 — -1% · 현재가 · +1% (현재가 기준 즉시 채움)",
              abs(q_m1["val"] - round(q_m1["p"] * 0.99)) <= 1 and abs(q_cur - round(q_m1["p"])) <= 1 and abs(q_p1 - round(q_m1["p"] * 1.01)) <= 1,
              {"m1": q_m1["val"], "cur": q_cur, "p1": q_p1, "p": q_m1["p"]})

        # (e) 지정가 매수 — 주문 금액 예약 차감 → 현재가가 지정가 이하로 오면 자동 체결 → 거래 기록
        pre_buy = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), q: MLPaperTrade._test.quotes().samsung, pos: MLPaperTrade.getState().positions.find(p => p.symId === 'samsung') })")
        limit_buy = int(round(pre_buy["q"]["p"] * 0.97))
        await pg.fill("#mlpStockLimit", str(limit_buy)); await pg.wait_for_timeout(150)
        sum_buy = await pg.evaluate("() => document.getElementById('mlpStockSum').textContent.trim()")
        await pg.click("#mlpStockBuy"); await pg.wait_for_timeout(350)
        pend1 = await pg.evaluate("""() => { const st = MLPaperTrade.getState(); const acc = MLPaperTrade._test.account(); const ls = JSON.parse(localStorage.getItem('ml.paper.v1'));
            const mini = document.getElementById('mlpStockPend');
            return { pending: st.pending, pendingCount: st.pendingCount, cash: st.cash, total: st.total, accPending: acc.pending.length, lsPending: (ls.pending || []).length,
                     miniHidden: mini.hidden, miniTxt: mini.textContent.replace(/\\s+/g, ' ').trim(), toast: document.getElementById('mlpToast').textContent }; }""")
        pb = pend1["pending"][0] if pend1["pending"] else None
        exp_reserve = int(pre_buy["st"]["cash"] * 0.25)
        check("v1.1.0 지정가 매수 접수 — 금액 25% 예약 차감 · pending 저장(localStorage) · 주문 패널 컴팩트 미체결 + 취소 버튼",
              pb is not None and pb["kind"] == "stock" and pb["side"] == "buy" and pb["limit"] == limit_buy
              and abs(pb["reserve"] - exp_reserve) <= 1 and abs(pb["qty"] - exp_reserve / limit_buy) < 1e-6
              and pend1["cash"] == pre_buy["st"]["cash"] - exp_reserve and pend1["accPending"] == 1 and pend1["lsPending"] == 1
              and pend1["miniHidden"] is False and "삼성전자" in pend1["miniTxt"] and "지정가" in pend1["miniTxt"] and "취소" in pend1["miniTxt"]
              and "지정가 매수 접수" in pend1["toast"] and "도달 시 자동 체결" in sum_buy,
              {"pb": pb and {k: pb.get(k) for k in ("kind", "side", "limit", "reserve", "qty")}, "cash": (pre_buy["st"]["cash"], pend1["cash"]), "mini": pend1["miniTxt"], "sum": sum_buy})

        await pg.evaluate(f"() => MLPaperTrade._test.simulateQuote('samsung', {limit_buy - 100})")
        await pg.wait_for_timeout(400)
        fill1 = await pg.evaluate("""() => { const st = MLPaperTrade.getState(); const acc = MLPaperTrade._test.account(); const tr = acc.trades[acc.trades.length - 1];
            const pos = st.positions.find(p => p.symId === 'samsung');
            return { pendingCount: st.pendingCount, cash: st.cash, trades: acc.trades.length, tr: { type: tr.type, limit: tr.limit, price: tr.price, amount: tr.amount, qty: tr.qty },
                     pos: { qty: pos.qty, entry: pos.entry, cost: pos.cost }, toast: document.getElementById('mlpToast').textContent,
                     miniHidden: document.getElementById('mlpStockPend').hidden }; }""")
        exp_qty = pre_buy["pos"]["qty"] + exp_reserve / limit_buy
        exp_entry = (pre_buy["pos"]["entry"] * pre_buy["pos"]["qty"] + limit_buy * (exp_reserve / limit_buy)) / exp_qty
        check("v1.1.0 지정가 매수 자동 체결 — 현재가 ≤ 지정가 → 포지션 반영 · 거래 내역(limit:true · 지정가 체결가) · '🎯 지정가 체결!' 토스트",
              fill1["pendingCount"] == 0 and fill1["tr"]["type"] == "buy" and fill1["tr"]["limit"] is True and fill1["tr"]["price"] == limit_buy
              and abs(fill1["tr"]["amount"] - exp_reserve) <= 1 and abs(fill1["pos"]["qty"] - exp_qty) < 1e-6 and abs(fill1["pos"]["entry"] - exp_entry) < 1e-6
              and fill1["cash"] == pre_buy["st"]["cash"] - exp_reserve
              and "🎯 지정가 체결!" in fill1["toast"] and "삼성전자" in fill1["toast"] and f"{limit_buy:,}" in fill1["toast"]
              and fill1["miniHidden"] is True,
              {"tr": fill1["tr"], "pos": fill1["pos"], "exp": (exp_qty, exp_entry), "toast": fill1["toast"]})

        # (f) 지정가 매도 — 수량 예약(보유에서 분리) → 취소 시 100% 환원
        pre_sell = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), q: MLPaperTrade._test.quotes().samsung, pos: MLPaperTrade.getState().positions.find(p => p.symId === 'samsung') })")
        limit_sell = int(round(pre_sell["q"]["p"] * 1.03))
        await pg.fill("#mlpStockLimit", str(limit_sell)); await pg.wait_for_timeout(120)
        await pg.click("#mlpStockSell"); await pg.wait_for_timeout(300)
        ps1 = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), pos: MLPaperTrade.getState().positions.find(p => p.symId === 'samsung') })")
        sp = ps1["st"]["pending"][0] if ps1["st"]["pending"] else None
        check("v1.1.0 지정가 매도 접수 — 보유 수량 25% 예약 분리 · 현금 변동 없음 · pending side=sell",
              sp is not None and sp["side"] == "sell" and sp["limit"] == limit_sell
              and abs(ps1["pos"]["qty"] - pre_sell["pos"]["qty"] * 0.75) < 1e-6 and ps1["st"]["cash"] == pre_sell["st"]["cash"],
              {"sp": sp and {k: sp.get(k) for k in ("side", "limit", "qty", "costPart")}, "qty": (pre_sell["pos"]["qty"], ps1["pos"]["qty"] if ps1["pos"] else None)})
        await pg.click("#mlpStockPend [data-mlp-cancel]"); await pg.wait_for_timeout(350)
        rs1 = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), pos: MLPaperTrade.getState().positions.find(p => p.symId === 'samsung'), toast: document.getElementById('mlpToast').textContent })")
        check("v1.1.0 지정가 매도 취소 — 예약 수량·매입 원금 100% 환원 · '지정가 주문 취소' 토스트",
              rs1["st"]["pendingCount"] == 0 and abs(rs1["pos"]["qty"] - pre_sell["pos"]["qty"]) < 1e-6 and abs(rs1["pos"]["cost"] - pre_sell["pos"]["cost"]) < 1.5
              and "지정가 주문 취소" in rs1["toast"] and "환원" in rs1["toast"], {"qty": rs1["pos"]["qty"], "toast": rs1["toast"]})

        # (g) 지정가 매수 취소 — 예약금 100% 즉시 환불
        pre_c = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), q: MLPaperTrade._test.quotes().samsung })")
        limit_c = int(round(pre_c["q"]["p"] * 0.90))
        await pg.fill("#mlpStockLimit", str(limit_c)); await pg.wait_for_timeout(120)
        await pg.click("#mlpStockBuy"); await pg.wait_for_timeout(300)
        c1 = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), mini: document.getElementById('mlpStockPend').textContent.replace(/\\s+/g, ' ').trim() })")
        await pg.click("#mlpStockPend [data-mlp-cancel]"); await pg.wait_for_timeout(350)
        c2 = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), miniHidden: document.getElementById('mlpStockPend').hidden, toast: document.getElementById('mlpToast').textContent })")
        exp_res2 = int(pre_c["st"]["cash"] * 0.25)
        check("v1.1.0 지정가 취소 환불 — 예약금 100% 즉시 환불 · 미체결 0건 · 목록 숨김 · '지정가 주문 취소 · N원 환불'",
              c1["st"]["pendingCount"] == 1 and c1["st"]["cash"] == pre_c["st"]["cash"] - exp_res2
              and c2["st"]["pendingCount"] == 0 and c2["st"]["cash"] == pre_c["st"]["cash"]
              and c2["miniHidden"] is True and "지정가 주문 취소" in c2["toast"] and "환불" in c2["toast"],
              {"cash": (pre_c["st"]["cash"], c1["st"]["cash"], c2["st"]["cash"]), "mini": c1["mini"], "toast": c2["toast"]})

        # (h) 코인 지정가 롱 — 증거금 예약 → 현재가가 지정가 이하로 오면 자동 체결
        await pg.click('[data-mlp-tab="coin"]'); await pg.wait_for_timeout(700)
        await pg.click('[data-mlp-levs="coin"] [data-mlp-lev="3"]'); await pg.wait_for_timeout(150)
        await pg.click('[data-mlp-otype="coin"] [data-mlp-ot="limit"]'); await pg.wait_for_timeout(200)
        co0 = await pg.evaluate("""() => { const q = MLPaperTrade._test.quotes().btc; const inp = document.getElementById('mlpCoinLimit');
            return { hidden: document.getElementById('mlpCoinLimitRow').hidden, val: inp.value, p: q.p, cash: MLPaperTrade.getState().cash,
                     btns: [...document.querySelectorAll('#mlpCoinLimitRow button')].map(b => b.textContent.trim()),
                     sum: document.getElementById('mlpCoinSum').textContent.trim() }; }""")
        limit_coin = int(round(co0["p"] * 0.98))
        await pg.fill("#mlpCoinLimit", str(limit_coin)); await pg.wait_for_timeout(150)
        sum_coin = await pg.evaluate("() => document.getElementById('mlpCoinSum').textContent.trim()")
        await pg.click("#mlpCoinLong"); await pg.wait_for_timeout(350)
        pc1 = await pg.evaluate("""() => { const st = MLPaperTrade.getState(); const p = st.pending[0] || null;
            return { pending: p, pendingCount: st.pendingCount, cash: st.cash, miniHidden: document.getElementById('mlpCoinPend').hidden,
                     mini: document.getElementById('mlpCoinPend').textContent.replace(/\\s+/g, ' ').trim(), toast: document.getElementById('mlpToast').textContent }; }""")
        exp_margin = int(co0["cash"] * 0.25)
        cp = pc1["pending"]
        check("v1.1.0 코인 지정가 롱 접수 — 증거금 25% 예약 차감 · 수량=증거금×3÷지정가 · 청산가=지정가×(1−1/3) · 컴팩트 미체결",
              co0["hidden"] is False and "지정가" in sum_coin and "도달 시 자동 체결" in sum_coin
              and cp is not None and cp["kind"] == "coin" and cp["side"] == "long" and cp["leverage"] == 3 and cp["limit"] == limit_coin
              and abs(cp["margin"] - exp_margin) <= 1 and abs(cp["qty"] - exp_margin * 3 / limit_coin) < 1e-9
              and abs(cp["liq"] - limit_coin * (1 - 1 / 3)) < 1e-6 and pc1["cash"] == co0["cash"] - exp_margin
              and pc1["miniHidden"] is False and "롱 3×" in pc1["mini"] and "비트코인" in pc1["mini"] and "취소" in pc1["mini"],
              {"cp": cp and {k: cp.get(k) for k in ("side", "leverage", "limit", "margin", "qty", "liq")}, "sum": sum_coin, "mini": pc1["mini"]})
        await pg.evaluate(f"() => MLPaperTrade._test.simulateQuote('btc', {limit_coin - 1000})")
        await pg.wait_for_timeout(450)
        cf1 = await pg.evaluate("""() => { const st = MLPaperTrade.getState(); const acc = MLPaperTrade._test.account(); const tr = acc.trades[acc.trades.length - 1];
            const p = st.positions.filter(x => x.kind === 'coin' && x.leverage === 3).pop() || null;
            return { pendingCount: st.pendingCount, tr: { type: tr.type, limit: tr.limit, price: tr.price, amount: tr.amount, qty: tr.qty, side: tr.side, leverage: tr.leverage },
                     pos: p && { entry: p.entry, leverage: p.leverage, margin: p.margin, qty: p.qty, liq: p.liq, side: p.side }, toast: document.getElementById('mlpToast').textContent }; }""")
        check("v1.1.0 코인 지정가 자동 체결 — 현재가 ≤ 지정가 → 롱 3× 포지션 생성(지정가 진입) · 거래 내역 open(limit:true) · '🎯 지정가 체결!' 토스트",
              cf1["pendingCount"] == 0 and cf1["pos"] is not None and cf1["pos"]["side"] == "long" and cf1["pos"]["entry"] == limit_coin
              and cf1["pos"]["leverage"] == 3 and abs(cf1["pos"]["margin"] - exp_margin) <= 1 and abs(cf1["pos"]["qty"] - exp_margin * 3 / limit_coin) < 1e-9
              and abs(cf1["pos"]["liq"] - limit_coin * (1 - 1 / 3)) < 1e-6
              and cf1["tr"]["type"] == "open" and cf1["tr"]["limit"] is True and cf1["tr"]["price"] == limit_coin and cf1["tr"]["leverage"] == 3
              and "🎯 지정가 체결!" in cf1["toast"] and "롱 3×" in cf1["toast"],
              {"pos": cf1["pos"], "tr": cf1["tr"], "toast": cf1["toast"]})

        # (i) 내 계좌 탭 '미체결 주문' 섹션 → 취소 · 스크린샷 ② ('미체결 · 내 계좌')
        await pg.click('[data-mlp-tab="stock"]'); await pg.wait_for_timeout(500)
        pre_p = await pg.evaluate("() => ({ st: MLPaperTrade.getState(), q: MLPaperTrade._test.quotes().samsung })")
        limit_p = int(round(pre_p["q"]["p"] * 0.85))
        await pg.fill("#mlpStockLimit", str(limit_p)); await pg.wait_for_timeout(120)
        await pg.click("#mlpStockBuy"); await pg.wait_for_timeout(300)
        await pg.click('[data-mlp-tab="acct"]'); await pg.wait_for_timeout(800)
        ap1 = await pg.evaluate("""() => { const list = document.getElementById('mlpPendList');
            const rows = [...list.querySelectorAll('.mlp-prow')].map(r => r.textContent.replace(/\\s+/g, ' ').trim());
            return { count: document.getElementById('mlpPendCount').textContent.trim(), rows, hasCancel: !!list.querySelector('[data-mlp-cancel]'),
                     empty: !!list.querySelector('.mlp-empty'), overflowX: document.querySelector('#mlpBody').scrollWidth - document.querySelector('#mlpBody').clientWidth }; }""")
        check("v1.1.0 내 계좌 '미체결 주문' 섹션 — 1건 · 지정매수·삼성전자·지정가·예약금·시각·취소 버튼 · 가로 넘침 0",
              ap1["count"] == "1건" and len(ap1["rows"]) == 1 and "지정매수" in ap1["rows"][0] and "삼성전자" in ap1["rows"][0]
              and "지정가" in ap1["rows"][0] and "취소" in ap1["rows"][0] and ap1["hasCancel"] and not ap1["empty"] and ap1["overflowX"] <= 0, ap1)
        # 토스트가 사라지고 '미체결 주문' 섹션이 한눈에 보이게 스크롤한 뒤 스크린샷 ②
        await pg.wait_for_timeout(2400)
        await pg.evaluate("""() => { const body = document.querySelector('#mlpBody'); const hd = document.getElementById('mlpPendCount').closest('.mlp-sechd');
            const r = hd.getBoundingClientRect(), br = body.getBoundingClientRect();
            body.scrollTop += Math.round(r.top - br.top) - 250; }""")
        await pg.wait_for_timeout(350)
        await pg.screenshot(path=os.path.join(SHOTS, "v41236-paper-pending-acct.png"))
        await pg.click("#mlpPendList [data-mlp-cancel]"); await pg.wait_for_timeout(450)
        ap2 = await pg.evaluate("""() => { const st = MLPaperTrade.getState(); const list = document.getElementById('mlpPendList');
            return { pendingCount: st.pendingCount, cash: st.cash, count: document.getElementById('mlpPendCount').textContent.trim(),
                     empty: !!list.querySelector('.mlp-empty'), toast: document.getElementById('mlpToast').textContent }; }""")
        check("v1.1.0 내 계좌에서 미체결 취소 — 예약금 즉시 환불 · 0건 · 안내 문구로 전환",
              ap2["pendingCount"] == 0 and ap2["cash"] == pre_p["st"]["cash"] and ap2["count"] == "0건" and ap2["empty"]
              and "지정가 주문 취소" in ap2["toast"], ap2)

        # 스크린샷 ① '보유 칩 바 + 지정가 입력창'
        await pg.click('[data-mlp-tab="stock"]'); await pg.wait_for_timeout(600)
        await pg.click('#mlpStockLimitRow [data-mlp-qp="-1"]'); await pg.wait_for_timeout(200)
        await pg.evaluate("() => { document.querySelector('#mlpBody').scrollTop = 0; }")
        await pg.wait_for_timeout(2600)
        await pg.screenshot(path=os.path.join(SHOTS, "v41236-paper-chips-limit.png"))
        shot1 = await pg.evaluate("""() => { const h = document.getElementById('mlpHoldBar'); const chips = [...h.querySelectorAll('.mlp-hchip')].map(c => c.textContent.replace(/\\s+/g, ' ').trim());
            return { chips, chipsVisible: h.getBoundingClientRect().height > 0, limitVisible: document.getElementById('mlpStockLimitRow').getBoundingClientRect().height > 0,
                     rows: document.querySelectorAll('#mlpPosList .mlp-pos').length }; }""")
        check("v1.1.0 스크린샷 ① 보유 칩 바 + 지정가 입력창 — 칩 " + str(len(shot1["chips"])) + "개(현물+코인) · 입력창 표시",
              len(shot1["chips"]) >= 3 and shot1["chipsVisible"] and shot1["limitVisible"], shot1)

        # (l) 리필 — 미체결 주문도 함께 초기화
        await pg.fill("#mlpStockLimit", "1000"); await pg.wait_for_timeout(120)
        await pg.click("#mlpStockBuy"); await pg.wait_for_timeout(300)
        rp0 = await pg.evaluate("() => MLPaperTrade.getState()")
        rf3 = await pg.evaluate("() => { const r = MLPaperTrade.refill(); const st = MLPaperTrade.getState(); return { r, cash: st.cash, pendingCount: st.pendingCount, positions: st.positions.length }; }")
        check("v1.1.0 무료 리필 — 미체결 지정가 주문도 함께 초기화 · 현금 1억 복구",
              rp0["pendingCount"] == 1 and rf3["r"].get("ok") is True and rf3["cash"] == 100000000 and rf3["pendingCount"] == 0 and rf3["positions"] == 0,
              {"rp0": rp0["pendingCount"], "rf3": rf3})

        compat = await pg.evaluate("""() => { const f = MLPaperTrade._test.normalizeAccount;
            const a = f({ cash: 5000, positions: [], trades: [], realized: 0 });
            const b = f({ cash: 5000, positions: [], trades: [], pending: [{ id: 'x', symId: 'nope', limit: 1, kind: 'stock', side: 'buy', qty: 1 }] });
            return { isArr: Array.isArray(a.pending), pending: a.pending, badFiltered: b.pending.length }; }""")
        check("v1.1.0 기존 계좌 데이터 호환 — pending 없으면 [] 로 보정 · 알 수 없는 종목 미체결은 정리",
              compat["isArr"] and compat["pending"] == [] and compat["badFiltered"] == 0, compat)
        R["v11"] = {"hb0": hb0, "hb1": hb1, "live_chip": live_chip, "ot1": ot1, "pend1": pend1, "fill1": fill1, "shot1": shot1}

        # ── 12) 오류 점검 ──
        net_con = [c for c in con if ("Failed to load resource" in c or "WebSocket connection" in c or "binance" in c.lower() or "ERR_" in c or "chartlive-proxy" in c or "CORS" in c or "Access to fetch" in c)]
        real_con = [c for c in con if c not in net_con]
        R["pageerrors"] = errs[:5]
        R["console_net"] = net_con[:8]
        R["console_other"] = real_con[:8]
        check("JS 예외(pageerror) 0", len(errs) == 0, errs[:3])
        check("콘솔 오류 — 외부 WebSocket/네트워크 실패(바이낸스 접속 차단 등) 외 0", len(real_con) == 0, real_con[:4])

        await pg.close()
        await ctx.close()

        # ── 13) PC 1280×800 ──
        ctx2 = await b.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1, locale="ko-KR")
        pg2 = await ctx2.new_page()
        errs2 = []
        pg2.on("pageerror", lambda e: errs2.append(str(e)[:200]))
        await pg2.goto(base, wait_until="domcontentloaded")
        await pg2.wait_for_timeout(300)
        await pg2.click("#openBtn")
        await pg2.wait_for_timeout(1200)
        pc = await pg2.evaluate("""() => { const m = document.querySelector('#mlpModal'); const r = m.getBoundingClientRect();
            return { w: Math.round(r.width), h: Math.round(r.height), left: Math.round(r.left), top: Math.round(r.top), vw: innerWidth, vh: innerHeight,
                     overflowX: document.querySelector('#mlpBody').scrollWidth - document.querySelector('#mlpBody').clientWidth }; }""")
        check("PC 1280×800 — 모달 480px 센터 정렬 · 가로 넘침 0",
              pc["w"] == 480 and abs(pc["left"] + pc["w"] / 2 - 640) <= 2 and abs(pc["top"] + pc["h"] / 2 - 400) <= 2 and pc["overflowX"] <= 0, pc)
        await pg2.wait_for_timeout(1200)
        await pg2.screenshot(path=os.path.join(SHOTS, "paper-trade-pc.png"))
        check("PC JS 예외 0", len(errs2) == 0, errs2[:2])
        await ctx2.close()
        await b.close()

    with open(os.path.join(SHOTS, "paper-trade-report.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)

    print("\n" + "=" * 60)
    print(f"RESULT  PASS {len(PASS)} · FAIL {len(FAIL)}")
    for f_ in FAIL:
        print("  FAIL:", f_)
    print("share:", json.dumps(R.get("share", {}), ensure_ascii=False))
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

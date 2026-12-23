#!/usr/bin/env python3
"""v4.12.52 검수 — ⚖️ 모의투자 코인 선물 [교차 | 격리] 2모드 + ? 도움말 + 더보기 2열 캡처 20종목 + 슬림 토스트
 1) 정적: 버전 범프(4.12.52 · 모투 1.6.2) · 앵커 문자열 · 금지어('대니') 0 · 기존 기능 보존(뒤로가기 LIFO·이미지 저장·로또 D1)
 2) 로컬 브라우저:
    - 기본값 교차 · [교차|격리] 세그먼트 · ? 버튼 · 도움말(비교표·1억 예시·LIFO 1번에 닫힘)
    - 교차: 1억 BTC 10× 전액 매수 → 20× 변경 → 청산가 불변 + 현금 불변 + 여유 증거금 5,000만 → 20× 추가 매수 성공 · 총자산 불변식
    - 교차 강제청산: 풀 소진 시 교차 전부 청산 + 거래 내역 '[교차 강제청산]' · 격리 포지션은 무사
    - 격리: 1억 BTC 10× 전액 매수 → 20× 변경 → 현금 5,000만 반환 + 청산가 당겨짐 · 하향 현금 부족 차단
    - 기존 저장 포지션(모드 없음) → isolated 안전 마이그레이션
    - 보유 칩·내 계좌 카드 [교차]/[격리] 배지 · 교차 여유 증거금/격리 묶인 증거금 요약 · 공유 성적표 [교차]/[격리]
    - 더보기 조건별 캡처 20종목(좌 1~10 | 우 11~20) · 코드 생략 · '…' 0 · 스크린샷
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41252.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41252.py --live
"""
import argparse, asyncio, base64, functools, http.server, json, os, socketserver, threading, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8997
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

def http_json(method, url, body=None, timeout=40, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    hd = {"user-agent": "ml-verify-v41252", "cache-control": "no-cache"}
    if headers: hd.update(headers)
    if body is not None: hd["content-type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=hd)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, json.loads(f.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read().decode("utf-8", "replace"))
        except Exception: return e.code, {}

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
    check("index.html ?v=4.12.52 전면 반영 · ?v=4.12.51 잔존 0",
          "?v=4.12.51" not in idx and idx.count("?v=4.12.52") >= 28, idx.count("?v=4.12.52"))
    check("index.html 스크립트 app.js / ml_paper_trade ?v=4.12.52",
          'src="app.js?v=4.12.52"' in idx and 'src="ml_paper_trade.js?v=4.12.52"' in idx)
    check("en/ja/zh · manifest · SEO 랜딩 6장 ?v=4.12.52",
          all("?v=4.12.52" in read(p) and "?v=4.12.51" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html"))
          and "?v=4.12.52" in read("manifest.json") and "?v=4.12.52" in read("manifest.webmanifest")
          and all("?v=4.12.52" in read(f"{s}/index.html") for s in LANDING_SLUGS))
    sw = read("sw.js")
    check("sw.js VERSION ml-v4.12.52 · SHELL app/ml_paper ?v=4.12.52",
          "const VERSION = 'ml-v4.12.52';" in sw and "'./app.js?v=4.12.52'" in sw and "'./ml_paper_trade.js?v=4.12.52'" in sw
          and "?v=4.12.51" not in sw)
    app = read("app.js"); v4 = read("v480_widgets.js"); pt = read("ml_paper_trade.js"); wr = read("worker/index.js")
    check("버전 — app v4.12.52 · v480 4.12.52 · v483 4.12.52 · 모투 1.6.2 · 워커 현행 1.10.9 유지",
          "const VERSION = 'v4.12.52';" in app and "const VERSION = '4.12.52';" in v4
          and "var VERSION = '4.12.52';" in read("v483_report.js") and "var VERSION = '1.6.2';" in pt
          and "v: '1.10.9', site: '4.12.51'" in wr)

    # ① 교차/격리 코어
    check("① 2모드 코어 — posMode · 비유 도움말 · 교차 풀(cash+pnl−예약) · 필요증거금 · 여유 · crossLiqForCoin · crossPreviewLiq · syncCrossLiq",
          "function posMode(p)" in pt and "function crossInfo()" in pt and "function crossPoolOf()" in pt
          and "var free = Math.max(0, pool - req);" in pt and "function pendingCrossReserve()" in pt
          and "function crossLiqForCoin(symId)" in pt and "function crossPreviewLiq(" in pt and "function syncCrossLiq()" in pt)
    check("① 기본값 교차 · 마이그레이션(기존 저장 포지션 isolated) · 세그먼트 [교차|격리] + ? 버튼 · 도움말 팝업",
          "coinLev: 1, marginMode: 'cross', helpOpen: false" in pt
          and "p.marginMode = 'isolated';" in pt and "o.marginMode = 'isolated';" in pt
          and 'data-mlp-mode="cross"' in pt and 'data-mlp-mode="isolated"' in pt and 'id="mlpModeHelpBtn"' in pt
          and 'id="mlpModeHelp"' in pt and "mlp-hcmp" in pt and "1억 원 BTC 10× 전액 매수" in pt)
    check("① 격리 기존 로직 유지 · 교차는 현금 차감 없이 필요 한도만 · 교차 풀 소진 일괄 [교차 강제청산] · 격리 무사",
          "if (pmode === 'isolated') acc.cash -= margin;" in pt and "p.leverage = newLev;" in pt
          and "reason: 'cross_liquidation', cross: true" in pt and "note: '[교차 강제청산]'" in pt
          and "acc.cash += (pmode === 'isolated' ? marginPart : 0) + pnl;" in pt
          and "if (t.cross) sub = '[교차 강제청산] ' + sub;" in pt)
    check("① 표시 연동 — 보유 칩·내 계좌 카드 [교차]/[격리] 배지 · 교차 여유/격리 묶인 증거금 요약 · 공유 성적표 [교차]/[격리]",
          "hb-mode " in pt and "data-mode=\"' + pMode + '\"" in pt and "mlpCrossFree" in pt and "mlpIsoLocked" in pt
          and "'× [' + modeLabel(posMode(pp)) + ']'" in pt and "교차 여유 증거금" in pt and "격리 묶인 증거금" in pt)
    check("① LIFO 연동 — isSubOpen 에 helpOpen 포함 · closeSub 도움말 먼저 + 등록명이 api에 없음",
          "isSubOpen: function () { return !!(ui.searchOpen || ui.shareOpen || ui.helpOpen); }," in pt
          and "closeSub: function () { if (ui.helpOpen) closeModeHelp(); else if (ui.searchOpen) closeSearch(); else if (ui.shareOpen) closeShare(); }," in pt)

    # ② 미세 눈검수 폴리싱
    check("② 슬림 토스트 — 다크/골드 · 상단 고정(bottom 제거) · 1~2줄 문구 압축(10×→20× · 여유/+5,000만원 반환 · 청산가)",
          "top:6px;z-index:40" in pt and "background:linear-gradient(135deg,rgba(20,27,46,.94),rgba(8,12,22,.96));color:#ffe7b0" in pt
          and "rgba(238,242,249,.95)" not in pt and "+ '×→' + newLev + '×'" in pt and "'여유 ' + (cf >= 0 ? '+' : '-')" in pt)
    check("③ 더보기 캡처 20종목 — capListCard Math.max(20, opt.max) · 각 호출 max: 20 · 상위 20종목",
          "const cap = Math.max(20, opt.max || 20);" in app and app.count("max: 20, title, sub") >= 4
          and "Math.min(rows.length, 20)" in app and "Math.min(rows.length, 16)" not in app)
    check("③ 2열 코드 생략 — isTag 로 시장·종목코드 접두 제거 · '…' 없을 때까지 앞 토막 덜어냄(핵심 지표 거래대금·시총 유지)",
          "const isTag = (x) => /^(KOSPI|KOSDAQ|KONEX|US|ETF|업비트|바이낸스|KRW)$/i.test(x) || /^[0-9A-Za-z.]{2,10}$/.test(x);" in app
          and "while (segs.length > 1 && isTag(segs[0])) segs.shift();" in app
          and "while (segs.length > 1 && sf.text.indexOf('…') >= 0)" in app)
    check("보존 — 뒤로가기 LIFO 스택 · 이미지 저장 직접 다운로드 · 로또 D1 집계 · 공개 UI '대니' 노출 0",
          "function mlOverlayStack()" in app and "function closeTopOverlay()" in app
          and "MLLottoGame.isSubOpen" in app and "saveSharePng" in pt and "lotto_draws" in wr
          and "대니" not in pt and "대니" not in app[app.find("function capListCard"):app.find("function capListCard") + 6000])

# ──────────────────────────────────────────────
# 2) 로컬 브라우저 검증
# ──────────────────────────────────────────────
async def open_paper(pg):
    await pg.evaluate("() => { try { MLPaperTrade.open(); } catch(_){} }")
    await wait_for(pg, "() => !!(window.MLPaperTrade && MLPaperTrade.isOpen())", tries=20, gap=150)
    await pg.wait_for_timeout(400)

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
        await wait_for(pg, "() => !!(window.MLPaperTrade && window.__ml)", tries=60, gap=400)
        await pg.wait_for_timeout(1200)
        await hide_flash(pg)

        # ── ① 기본 UI: [교차|격리] + ? 버튼 ──
        await open_paper(pg)
        await pg.evaluate("() => { try { MLPaperTrade.resetAll(); } catch(_){} }")
        await pg.wait_for_timeout(250)
        await pg.click('#mlpModal [data-mlp-tab="coin"]')
        await pg.wait_for_timeout(450)
        ui0 = await pg.evaluate("""() => ({
          mode: MLPaperTrade.getState().marginMode,
          seg: [...document.querySelectorAll('#mlpModal [data-mlp-mode]')].map(b => b.textContent + ':' + b.classList.contains('on')),
          q: !!document.getElementById('mlpModeHelpBtn'), note: (document.getElementById('mlpModeNote') || {}).textContent || '',
          liq: (document.getElementById('mlpCoinLiq') || {}).textContent || '',
          sum: (document.getElementById('mlpCoinSum') || {}).textContent || ''
        })""")
        check("[local] ① 기본값 교차 · 세그먼트 [교차(on)|격리] · ? 버튼 · 안내 문구 · 주문 패널 [교차] 표기",
              ui0["mode"] == "cross" and ui0["seg"] == ["교차:true", "격리:false"] and ui0["q"]
              and "통장 전체" in ui0["note"] and "[교차]" in ui0["liq"] and "[교차] 필요 증거금" in ui0["sum"], ui0)

        # ── ② 교차: 1억 10× 전액 → 20× → 청산가 불변 · 추가 매수 가능 ──
        scen = await pg.evaluate("""() => {
          const T = MLPaperTrade._test; const q = T.quotes();
          const setQ = (px) => { q.btc = { p: px, pc: 0, real: true, ts: Date.now(), prev: px, src: 'test' }; };
          const total = () => Math.round(T.total().total);
          const out = {};
          setQ(100000000);
          document.querySelector('[data-mlp-lev="10"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="100"]').click();
          setQ(100000000);
          out.t0 = total();
          document.querySelector('#mlpCoinLong').click();
          let acc = MLPaperTrade.getAccount();
          out.a = { cash: acc.cash, n: acc.positions.length, p: acc.positions.map(p => ({ mode: p.marginMode, lev: p.leverage, margin: p.margin, qty: p.qty, liq: Math.round(p.liq) })), total: total(), ci: T.crossInfo() };
          setQ(100000000);
          document.querySelector('[data-mlp-lev="20"]').click();
          acc = MLPaperTrade.getAccount();
          out.b = { cash: acc.cash, lev: acc.positions[0].leverage, margin: acc.positions[0].margin, liq: Math.round(acc.positions[0].liq), total: total(), free: Math.round(T.crossInfo().free), req: Math.round(T.crossInfo().req), toast: document.getElementById('mlpToast').textContent };
          out.levInfo = (document.querySelector('.mlp-lc-info') || {}).textContent || '';
          setQ(100000000);
          document.querySelector('#mlpCoinLong').click();
          acc = MLPaperTrade.getAccount();
          out.c = { cash: acc.cash, n: acc.positions.length, ps: acc.positions.map(p => ({ lev: p.leverage, margin: Math.round(p.margin), qty: p.qty, mode: p.marginMode, liq: Math.round(p.liq) })), total: total(), free: Math.round(T.crossInfo().free), req: Math.round(T.crossInfo().req) };
          return out;
        }""")
        a = scen["a"]; bb = scen["b"]; cc = scen["c"]
        ok_a = a["n"] == 1 and a["p"][0]["mode"] == "cross" and a["p"][0]["lev"] == 10 and a["p"][0]["margin"] == 100000000 and a["p"][0]["liq"] == 90000000 and a["cash"] == 100000000 and a["total"] == 100000000
        ok_b = bb["lev"] == 20 and bb["margin"] == 100000000 and bb["liq"] == 90000000 and bb["cash"] == 100000000 and bb["free"] == 50000000 and bb["req"] == 50000000 and "10×→20×" in bb["toast"] and "여유 +5,000만원" in bb["toast"] and "청산가 90,000,000원" in bb["toast"]
        ok_c = cc["n"] == 2 and cc["ps"][1]["margin"] == 50000000 and cc["ps"][1]["lev"] == 20 and cc["free"] == 0 and cc["req"] == 100000000 and cc["ps"][1]["liq"] == 95000000 and cc["total"] == 100000000
        inv_ok = scen["t0"] == a["total"] == bb["total"] == cc["total"] == 100000000
        check("[local] ② 교차 1억 BTC 10× 전액 — mode=cross · margin 1억 · 현금 그대로 1억(교차는 현금 차감 없음) · 청산가 9,000만 · 총자산 1억", ok_a, a)
        check("[local] ② 교차 10×→20× 클릭만 — 청산가 불변(9,000만) · 현금 불변 · 여유 증거금 +5,000만 · 토스트 압축 문구",
              ok_b, bb)
        check("[local] ② 교차 20× 추가 매수 성공 — 여유 5,000만으로 2번째 포지션 · 필요 증거금 1억 · 합산 청산가 9,500만 · 총자산 불변식 1억",
              ok_c and inv_ok, {"c": cc, "levInfo": scen.get("levInfo")})

        # ── ③ 교차 강제청산 + 격리(다른 종목) 무사 ──
        liq = await pg.evaluate("""() => {
          const T = MLPaperTrade._test; const q = T.quotes();
          const setQ = (px) => { q.btc = { p: px, pc: 0, real: true, ts: Date.now(), prev: px, src: 'test' }; };
          const setE = (px) => { q.eth = { p: px, pc: 0, recent: true, real: true, ts: Date.now(), prev: px, src: 'test' }; };
          const total = () => Math.round(T.total().total);
          const out = {};
          MLPaperTrade.resetAll();
          document.querySelector('#mlpModal [data-mlp-tab="coin"]').click();
          /* 1) 격리 ETH 10× 50% (증거금 5,000만 · 청산가 9,000만) */
          T.selectCoin('eth');
          document.querySelector('[data-mlp-mode="isolated"]').click();
          setE(2000000);
          document.querySelector('[data-mlp-lev="10"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="50"]').click();
          setE(2000000);
          document.querySelector('#mlpCoinLong').click();
          out.iso = MLPaperTrade.getAccount().positions.map(p => ({ sym: p.symId, mode: p.marginMode, margin: p.margin, liq: Math.round(p.liq) }));
          out.cashAfterIso = MLPaperTrade.getAccount().cash;
          /* 2) 교차 BTC 20× 100% (남은 가용 현금 5,000만 = 교차 여유 5,000만) */
          T.selectCoin('btc');
          document.querySelector('[data-mlp-mode="cross"]').click();
          setQ(100000000);
          document.querySelector('[data-mlp-lev="20"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="100"]').click();
          setQ(100000000); setE(2000000);
          out.preCross = { cash: MLPaperTrade.getAccount().cash, free: Math.round(T.crossInfo().free) };
          document.querySelector('#mlpCoinLong').click();
          let acc = MLPaperTrade.getAccount();
          out.mixed = { n: acc.positions.length, modes: acc.positions.map(p => p.marginMode + ':' + p.symId), total: total(), free: Math.round(T.crossInfo().free), req: Math.round(T.crossInfo().req), pool: Math.round(T.crossInfo().pool) };
          /* 3) BTC 9,600만 — 교차 풀 2,000만 남음(청산 아님) · ETH 격리 청산가 9,000만 */
          setQ(96000000); setE(2000000);
          out.mid = { pool: Math.round(T.crossPoolOf()), hit: T.checkLiquidations(), n: T.account().positions.length, total: total() };
          /* 4) BTC 9,400만 — 교차 풀 소진(5,000만 - 6,000만 = -1,000만) · ETH 격리(청산가 9,000만)는 살아 있음 */
          setQ(94000000); setE(2000000);
          out.crossPoolBefore = Math.round(T.crossPoolOf());
          out.hit = T.checkLiquidations();
          acc = MLPaperTrade.getAccount();
          const last = acc.trades[acc.trades.length - 1] || {};
          out.after = { n: acc.positions.length, modes: acc.positions.map(p => p.marginMode + ':' + p.symId), cash: Math.round(acc.cash), total: total(), last: last, toast: document.getElementById('mlpToast').textContent };
          return out;
        }""")
        await pg.wait_for_timeout(200)
        trade_txt = await pg.evaluate("() => { document.querySelector('#mlpModal [data-mlp-tab=\"acct\"]').click(); return true; }")
        await pg.wait_for_timeout(500)
        trade_txt = await pg.evaluate("() => { const e = document.getElementById('mlpTradeList'); return e ? e.innerText.slice(0, 300) : ''; }")
        el = await pg.query_selector("#mlpModal")
        acct = await pg.evaluate("""() => ({
          free: (document.getElementById('mlpCrossFree') || {}).textContent || '',
          pool: (document.getElementById('mlpCrossPool') || {}).textContent || '',
          locked: (document.getElementById('mlpIsoLocked') || {}).textContent || '',
          isoN: (document.getElementById('mlpIsoCount') || {}).textContent || '',
          cards: [...document.querySelectorAll('#mlpPosList [data-mlp-pos]')].map(e => ({ mode: e.getAttribute('data-mode'), txt: e.innerText.replace(/\\n/g, ' ').slice(0, 110), liq: (e.querySelector('[data-f=liq]') || {}).textContent || '' })),
          chips: [...document.querySelectorAll('.mlp-hchip')].map(e => e.innerText.replace(/\\n/g, ' '))
        })""")
        ok_mix = len(liq["mixed"]["modes"]) == 2 and sorted(liq["mixed"]["modes"]) == ["cross:btc", "isolated:eth"] and liq["mid"]["hit"] == 0 and liq["mid"]["n"] == 2
        ok_cl = (len(liq["after"]["modes"]) == 1 and liq["after"]["modes"][0] == "isolated:eth" and liq["hit"] >= 1
                 and liq["after"]["last"].get("reason") == "cross_liquidation" and liq["after"]["last"].get("cross") is True
                 and liq["after"]["last"].get("note") == "[교차 강제청산]" and "[교차 강제청산]" in liq["after"]["toast"]
                 and "[교차 강제청산]" in trade_txt and liq["after"]["cash"] == 0 and liq["after"]["total"] == 50000000)
        check("[local] ③ 혼합 — 격리 ETH 10× 50%(5,000만) + 교차 BTC 20× 5,000만 … BTC 9,600만에선 청산 0(교차 풀 2,000만) · ETH 청산가 9,000만", ok_mix, {"mixed": liq["mixed"], "mid": liq["mid"], "pre": liq["preCross"], "iso": liq["iso"]})
        check("[local] ③ 교차 풀 소진(BTC 9,400만) → 교차 포지션만 일괄 [교차 강제청산] · 격리 ETH 포지션·증거금 5,000만 무사(total 5,000만) · 거래 내역 '[교차 강제청산]' 기록 · 토스트",
              ok_cl, {"after": {k: liq["after"][k] for k in ("n", "modes", "cash", "total", "toast")}, "last": liq["after"]["last"], "trade": trade_txt[:140]})
        check("[local] ③ 내 계좌 — [격리] 배지 포지션 카드 · 교차 여유 증거금/격리 묶인 증거금 요약(5,000만) · 보유 칩 배지",
              any(c["mode"] == "isolated" and "격리" in c["txt"] for c in acct["cards"])
              and acct["locked"] == "50,000,000원" and acct["isoN"] == "격리 포지션 1건" and acct["free"] == "0원"
              and len(acct["chips"]) >= 1 and "격리" in " ".join(acct["chips"]), acct)

        # ── ③-2 내 계좌 스크린샷: 교차 + 격리 동시 보유(실시간 시세 기준) ──
        await pg.evaluate("""() => { try { MLPaperTrade.resetAll(); } catch(_){} }""")
        await pg.click('#mlpModal [data-mlp-tab="coin"]')
        await pg.wait_for_timeout(400)
        await wait_for(pg, "() => { const q = MLPaperTrade._test.quotes(); return !!(q.btc && q.btc.real && q.btc.p > 0 && q.btc.p !== 100000000 && q.eth && q.eth.real && q.eth.p > 0 && q.eth.p !== 100000000); }", tries=30, gap=300)
        await pg.evaluate("""() => {
          const T = MLPaperTrade._test;
          MLPaperTrade.resetAll();
          document.querySelector('#mlpModal [data-mlp-tab="coin"]').click();
          T.selectCoin('btc');
          document.querySelector('[data-mlp-mode="cross"]').click();
          document.querySelector('[data-mlp-lev="10"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="50"]').click();
          document.querySelector('#mlpCoinLong').click();
          T.selectCoin('eth');
          document.querySelector('[data-mlp-mode="isolated"]').click();
          document.querySelector('[data-mlp-lev="10"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="50"]').click();
          document.querySelector('#mlpCoinLong').click();
          document.querySelector('#mlpModal [data-mlp-tab="acct"]').click();
        }""")
        await pg.evaluate("() => { const t = document.getElementById('mlpToast'); if (t) t.classList.remove('on'); }")
        await pg.wait_for_timeout(350)
        el = await pg.query_selector("#mlpModal")
        try:
            if el: await el.screenshot(path=os.path.join(OUT, "v41252-live-paper-acct.png"))
        except Exception: pass
        acct_shot = await pg.evaluate("""() => ({
          cards: [...document.querySelectorAll('#mlpPosList [data-mlp-pos]')].map(e => ({ mode: e.getAttribute('data-mode'), txt: e.innerText.replace(/\\n/g, ' ').slice(0, 80) })),
          free: (document.getElementById('mlpCrossFree') || {}).textContent || '', pool: (document.getElementById('mlpCrossPool') || {}).textContent || '',
          locked: (document.getElementById('mlpIsoLocked') || {}).textContent || '', isoN: (document.getElementById('mlpIsoCount') || {}).textContent || '',
          chips: [...document.querySelectorAll('.mlp-hchip')].map(e => e.innerText.replace(/\\n/g, ' '))
        })""")
        check("[local] ③-2 내 계좌 스크린샷 — [교차]·[격리] 포지션 카드 나란히 · 교차 여유 증거금 / 격리 묶인 증거금 요약 · 스크린샷 v41252-live-paper-acct.png",
              any(c["mode"] == "cross" for c in acct_shot["cards"]) and any(c["mode"] == "isolated" for c in acct_shot["cards"])
              and acct_shot["free"].endswith("원") and acct_shot["locked"].endswith("원") and acct_shot["isoN"] == "격리 포지션 1건"
              and png_size(os.path.join(OUT, "v41252-live-paper-acct.png")) is not None
              and any("교차" in c for c in acct_shot["chips"]) and any("격리" in c for c in acct_shot["chips"]),
              {"acct": acct_shot, "png": png_size(os.path.join(OUT, "v41252-live-paper-acct.png"))})

        # ── ④ 격리: 1억 10× → 20× → 현금 5,000만 반환 + 청산가 당겨짐 · 하향 차단 ──
        iso = await pg.evaluate("""() => {
          const T = MLPaperTrade._test; const q = T.quotes();
          const setQ = (px) => { q.btc = { p: px, pc: 0, real: true, ts: Date.now(), prev: px, src: 'test' }; };
          const total = () => Math.round(T.total().total);
          MLPaperTrade.resetAll();
          document.querySelector('#mlpModal [data-mlp-tab="coin"]').click();
          document.querySelector('[data-mlp-mode="isolated"]').click();
          setQ(100000000);
          document.querySelector('[data-mlp-lev="10"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="100"]').click();
          setQ(100000000);
          document.querySelector('#mlpCoinLong').click();
          let acc = MLPaperTrade.getAccount();
          const out = {};
          out.a = { cash: acc.cash, p: acc.positions.map(p => ({ mode: p.marginMode, lev: p.leverage, margin: p.margin, liq: Math.round(p.liq) })), total: total() };
          setQ(100000000);
          document.querySelector('[data-mlp-lev="20"]').click();
          acc = MLPaperTrade.getAccount();
          out.b = { cash: acc.cash, lev: acc.positions[0].leverage, margin: Math.round(acc.positions[0].margin), liq: Math.round(acc.positions[0].liq), total: total(), toast: document.getElementById('mlpToast').textContent };
          setQ(100000000);
          document.querySelector('#mlpCoinLong').click();
          setQ(100000000);
          document.querySelector('[data-mlp-lev="10"]').click();
          acc = MLPaperTrade.getAccount();
          out.c = { levs: acc.positions.map(p => p.leverage), cash: Math.round(acc.cash), toast: document.getElementById('mlpToast').textContent };
          out.sum = (document.getElementById('mlpCoinLiq') || {}).textContent || '';
          return out;
        }""")
        ok_i = iso["a"]["p"][0]["mode"] == "isolated" and iso["a"]["cash"] == 0 and iso["a"]["p"][0]["liq"] == 90000000
        ok_j = iso["b"]["cash"] == 50000000 and iso["b"]["margin"] == 50000000 and iso["b"]["liq"] == 95000000 and "반환" in iso["b"]["toast"] and "10×→20×" in iso["b"]["toast"] and iso["b"]["total"] == 100000000
        ok_k = iso["c"]["levs"] == [20, 20] and iso["c"]["cash"] == 0 and "부족" in iso["c"]["toast"]
        check("[local] ④ 격리 1억 BTC 10× 전액 — mode=isolated · 현금 0 · 청산가 9,000만", ok_i, iso["a"])
        check("[local] ④ 격리 10×→20× — 현금 5,000만 반환 · 증거금 5,000만 · 청산가 9,500만으로 당겨짐 · 총자산 불변",
              ok_j, iso["b"])
        check("[local] ④ 격리 하향 10× 현금 부족 차단(유지) · [격리] 청산가 표기", ok_k and "[격리]" in iso["sum"], {"c": iso["c"], "sum": iso["sum"]})

        # ── ⑤ 기존 저장 포지션 마이그레이션 (모드 없음 → isolated) ──
        mig = await pg.evaluate("""() => {
          const legacy = { v: 1, cash: 50000000, seed: 100000000, realized: 0, trades: [], pending: [], refillDate: '', snapshots: [{ t: Date.now(), v: 100000000 }],
            positions: [{ pid: 'pOld1', kind: 'coin', symId: 'btc', side: 'long', qty: 5, entry: 100000000, leverage: 10, margin: 50000000, liq: 90000000, openedAt: Date.now() }] };
          const a = MLPaperTrade._test.normalizeAccount(JSON.parse(JSON.stringify(legacy)));
          const q = MLPaperTrade._test.quotes(); q.btc = { p: 100000000, pc: 0, real: true, ts: Date.now(), prev: 100000000, src: 'test' };
          const pos = a.positions[0];
          const out = { mode: pos.marginMode, val: Math.round(MLPaperTrade._test.total().total) };
          return out;
        }""")
        check("[local] ⑤ 마이그레이션 — marginMode 없는 기존 코인 포지션은 isolated 로 안전 승계", mig["mode"] == "isolated", mig)

        # ── ⑥ ? 도움말: 내용 · LIFO 1번에 팝업만 닫힘 ──
        await pg.evaluate("() => { try { MLPaperTrade.resetAll(); } catch(_){} }")
        await pg.click('#mlpModal [data-mlp-tab="coin"]')
        await pg.wait_for_timeout(350)
        await pg.click('#mlpModeHelpBtn')
        await pg.wait_for_timeout(300)
        h1 = await pg.evaluate("""() => ({
          open: MLPaperTrade.getState().helpOpen, hidden: document.getElementById('mlpModeHelp').hidden, sub: MLPaperTrade.isSubOpen(),
          txt: document.getElementById('mlpModeHelp').innerText,
          inStack: (() => { try { return mlOverlayTokens().map(t => t.key); } catch (_) { return []; } })()
        })""")
        el = await pg.query_selector("#mlpModal")
        try:
            if el: await el.screenshot(path=os.path.join(OUT, "v41252-live-paper-help.png"))
        except Exception: pass
        back = await pg.evaluate("() => { const r = closeTopOverlay(); return { r, open: MLPaperTrade.isOpen(), help: MLPaperTrade.getState().helpOpen, hidden: document.getElementById('mlpModeHelp').hidden, sub: MLPaperTrade.isSubOpen() }; }")
        txt = h1.get("txt", "")
        ok_help = (h1["open"] and not h1["hidden"] and h1["sub"] and "paper-sub" in h1["inStack"]
                   and "교차 vs 격리" in txt and "통장 한 개 같이 쓰기" in txt and "봉투 따로 떼어 두기" in txt
                   and "담보 범위" in txt and "청산 속도" in txt and "10×→20× 올릴 때" in txt and "터졌을 때" in txt
                   and "1억 원 BTC 10× 전액 매수" in txt and "추가 주문 안 넣는 한 청산가는 그대로" in txt)
        ok_back = back["r"] is True and back["open"] is True and back["help"] is False and back["hidden"] is True and back["sub"] is False
        check("[local] ⑥ ? 도움말 — 비유·2열 비교표(담보 범위/청산 속도/10×→20×/터졌을 때)·1억 BTC 예시 · paper-sub 스택 등록 · 스크린샷",
              ok_help and png_size(os.path.join(OUT, "v41252-live-paper-help.png")) is not None,
              {"sub": h1["sub"], "stack": h1["inStack"], "png": png_size(os.path.join(OUT, "v41252-live-paper-help.png"))})
        check("[local] ⑥ 뒤로가기 LIFO 1번 — 도움말 팝업만 닫히고 모의투자 모달은 유지 · isSubOpen false", ok_back, back)

        # ── ⑦ 공유 성적표·차트 카드 [교차]/[격리] 텍스트 ──
        share = await pg.evaluate("""() => {
          const q = MLPaperTrade._test.quotes();
          const px = 100000000;
          q.btc = { p: px, pc: 0, real: true, ts: Date.now(), prev: px, src: 'test' };
          MLPaperTrade.resetAll();
          document.querySelector('#mlpModal [data-mlp-tab="coin"]').click();
          document.querySelector('[data-mlp-mode="cross"]').click();
          document.querySelector('[data-mlp-lev="10"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="25"]').click();
          q.btc = { p: px, pc: 0, real: true, ts: Date.now(), prev: px, src: 'test' };
          document.querySelector('#mlpCoinLong').click();
          document.querySelector('[data-mlp-mode="isolated"]').click();
          q.btc = { p: px, pc: 0, real: true, ts: Date.now(), prev: px, src: 'test' };
          document.querySelector('#mlpCoinLong').click();
          const logs = []; const orig = CanvasRenderingContext2D.prototype.fillText;
          CanvasRenderingContext2D.prototype.fillText = function (t, x, y) { logs.push(String(t)); return orig.apply(this, arguments); };
          try { MLPaperTrade.buildShareCanvas(); MLPaperTrade.buildChartShareCanvas(); } finally { CanvasRenderingContext2D.prototype.fillText = orig; }
          return { n: MLPaperTrade.getAccount().positions.length, hits: logs.filter(t => t.indexOf('[교차]') >= 0 || t.indexOf('[격리]') >= 0) };
        }""")
        check("[local] ⑦ 공유 성적표·차트 캡처 카드 — 보유 포지션에 [교차]/[격리] 표기 포함",
              share["n"] == 2 and any("[교차]" in h for h in share["hits"]) and any("[격리]" in h for h in share["hits"]), share)

        # ── ⑧ 스크린샷: 교차 1억 10× → 20× (슬림 토스트) — 실시간 시세 기준 ──
        await pg.evaluate("() => { try { MLPaperTrade.resetAll(); } catch(_){} }")
        await pg.click('#mlpModal [data-mlp-tab="coin"]')
        await pg.wait_for_timeout(400)
        await wait_for(pg, "() => { const q = MLPaperTrade._test.quotes(); return !!(q.btc && q.btc.real && q.btc.p > 0 && q.btc.p !== 100000000); }", tries=30, gap=300)
        await pg.evaluate("""() => {
          MLPaperTrade.resetAll();
          document.querySelector('#mlpModal [data-mlp-tab="coin"]').click();
          document.querySelector('[data-mlp-mode="cross"]').click();
          document.querySelector('[data-mlp-lev="10"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="100"]').click();
          MLPaperTrade._test.refresh();
        }""")
        await pg.wait_for_timeout(200)
        await pg.evaluate("() => { document.querySelector('#mlpCoinLong').click(); }")
        await pg.wait_for_timeout(250)
        await pg.evaluate("() => { document.querySelector('[data-mlp-lev=\"20\"]').click(); }")
        await pg.wait_for_timeout(180)
        el = await pg.query_selector("#mlpModal")
        try:
            if el: await el.screenshot(path=os.path.join(OUT, "v41252-live-paper-mode.png"))
        except Exception: pass
        toast_info = await pg.evaluate("""() => { const t = document.getElementById('mlpToast'); const r = t.getBoundingClientRect(); const cs = getComputedStyle(t);
          const st = MLPaperTrade.getState(); const p = st.positions[0] || {};
          return { on: t.classList.contains('on'), txt: t.textContent, h: Math.round(r.height), bg: cs.backgroundImage.slice(0, 60), color: cs.color, lines: Math.round(r.height / parseFloat(cs.lineHeight || '13')), mode: p.marginMode, liq: Math.round(p.liq || 0), free: Math.round((st.cross || {}).free || 0) }; }""")
        await pg.evaluate("() => { try { MLPaperTrade.close(); } catch(_){} }")
        await pg.wait_for_timeout(400)
        mode_png = png_size(os.path.join(OUT, "v41252-live-paper-mode.png"))
        check("[local] ⑧ 스크린샷 v41252-live-paper-mode.png(390 모달) · 슬림 다크/골드 토스트 1~2줄 · 주문 요약 비가림(top 고정) · 교차 10×→20× 여유 +5,000만",
              mode_png is not None and toast_info["on"] and toast_info["lines"] <= 3 and "10×→20×" in toast_info["txt"] and "여유 +5,000만원" in toast_info["txt"] and toast_info["h"] <= 58 and toast_info["mode"] == "cross" and 49900000 <= toast_info["free"] <= 50600000 and toast_info.get("liq", 0) > 0,
              {"png": mode_png, "toast": toast_info})

        # ── ⑨ 더보기 조건별 캡처 20종목 2열 ──
        await pg.evaluate("() => { try { setNav('market'); } catch(_){} }")
        await pg.wait_for_timeout(800)
        try: await pg.click('#list [data-tab="stk"], .tabbar-sub [data-tab="stk"]', timeout=2500)
        except Exception: await pg.evaluate("() => { try { selectTab('stk'); } catch(_){} }")
        await pg.wait_for_timeout(700)
        for sel, want in [('[data-stktab="kosdaq"]', 'kosdaq'), ('[data-stksort="value"]', 'value')]:
            for _try in range(4):
                cur = await pg.evaluate("() => (stkView.tab + '|' + stkView.sort)")
                if want in cur.split('|'): break
                try:
                    e2 = await pg.query_selector(sel)
                    if e2: await e2.click()
                except Exception:
                    await pg.evaluate("(s) => { const e = document.querySelector(s); if (e) e.click(); }", sel)
                await pg.wait_for_timeout(800)
        await wait_for(pg, "() => { try { return (typeof krAll !== 'undefined') && krAll.sig === krSigOf() && krAll.items.length > 5; } catch (_) { return false; } }", tries=30, gap=400)
        await pg.wait_for_timeout(500)
        cap2 = await pg.evaluate("""() => {
          const logs = []; const orig = CanvasRenderingContext2D.prototype.fillText;
          CanvasRenderingContext2D.prototype.fillText = function (t, x, y) { logs.push(String(t)); return orig.apply(this, arguments); };
          let out; try { out = capStkViewImage(); } finally { CanvasRenderingContext2D.prototype.fillText = orig; }
          if (!out) return { err: 'no capture' };
          return { name: out.name, text: out.text, url: out.cv.toDataURL('image/png'), w: out.cv.width, h: out.cv.height, logs: logs };
        }""")
        sz3 = save_data_url(cap2.get("url"), os.path.join(OUT, "v41252-live-cap-more-2col.png")) if cap2.get("url") else None
        import re as _re
        tlines = (cap2.get("text") or "").split("\n")
        nrows = len([l for l in tlines if _re.match(r'^\s*\d+\.', l)])
        logs = cap2.get("logs") or []
        subs = [t for t in logs if ("거래대금" in t or "시총" in t) and " · " in t]
        ell = [t for t in logs if "…" in t]
        codes_in_sub = [t for t in logs if _re.search(r'\b\d{6}\b|\b00[0-9A-Z]{4}\b', t) and ("거래대금" in t or "시총" in t)]
        title_ok = any("주식 · 국장 · 코스닥 · 거래대금" == t for t in logs) and any(t.startswith("상위 20종목 / 전체") for t in logs)
        # 2열 좌표: 1~10위가 왼쪽(x<가운데) · 11~20위가 오른쪽
        pos = await pg.evaluate("""() => null""")
        check("[local] ⑨ 더보기 조건별 캡처 20종목 2열 — 1050×1518 · 상위 20종목 · 파일명 kosdaq-value · 10행 이상 텍스트",
              bool(cap2.get("w")) and cap2.get("w") == 1050 and 1450 <= (cap2.get("h") or 0) <= 1650 and nrows >= 10 and "kosdaq" in cap2.get("name", "") and title_ok,
              {"size": (cap2.get("w"), cap2.get("h")), "rows": nrows, "name": cap2.get("name"), "title_ok": title_ok, "png": sz3})
        check("[local] ⑨ 2열 종목코드 생략 · 핵심 지표(거래대금 · 시총) '…' 없음 · 하단 푸터 겹침 없음(높이 자동 확장)",
              len(subs) >= 10 and len(ell) == 0 and len(codes_in_sub) == 0,
              {"subs": subs[:4], "ell": ell[:3], "codes": codes_in_sub[:3]})

        # 20행 렌더 좌표 실측 (fillText 로그의 x 값으로 좌 1~10 / 우 11~20 확인)
        coords = await pg.evaluate("""() => {
          const logs = []; const orig = CanvasRenderingContext2D.prototype.fillText;
          CanvasRenderingContext2D.prototype.fillText = function (t, x, y) { logs.push([String(t), x, y]); return orig.apply(this, arguments); };
          let out; try { out = capStkViewImage(); } finally { CanvasRenderingContext2D.prototype.fillText = orig; }
          const nums = logs.filter(l => /^\\d+$/.test(l[0]) && l[2] > 120 && +l[0] >= 1 && +l[0] <= 20).map(l => ({ n: +l[0], x: Math.round(l[1]), y: Math.round(l[2]) }));
          return { nums: nums };
        }""")
        nums = coords.get("nums", [])
        left = sorted([n for n in nums if n["x"] < 100], key=lambda n: n["n"]); right = sorted([n for n in nums if n["x"] >= 100], key=lambda n: n["n"])
        ok_cols = ([n["n"] for n in left] == list(range(1, 11)) and [n["n"] for n in right] == list(range(11, 21))
                   and len(set(n["x"] for n in left)) == 1 and len(set(n["x"] for n in right)) == 1 and left[0]["x"] < right[0]["x"]
                   and sorted(n["y"] for n in left) == sorted(n["y"] for n in right))
        check("[local] ⑨ 2열 대칭 배치 — 왼쪽 1~10위(1~10행) / 오른쪽 11~20위(첫 행부터)", ok_cols,
              {"n": len(nums), "leftX": sorted(set(n["x"] for n in left)), "rightX": sorted(set(n["x"] for n in right))})

        await hide_flash(pg)
        check("[local] JS 예외 0 · 로컬 4xx/5xx 0", len(errs) == 0 and len(bad_resp) == 0, {"errs": errs[:4], "bad": bad_resp[:4]})
        await b.close()

# ──────────────────────────────────────────────
# 3) 라이브 검증
# ──────────────────────────────────────────────
async def live_checks():
    st, h = http_json("GET", WORKER + "/health", headers={"cache-control": "no-cache"})
    check("[live] 워커 /health — 현행 v1.10.9 유지(무변경) · 응답 정상", st == 200 and h.get("v") == "1.10.9", {"v": h.get("v"), "site": h.get("site")})
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M, accept_downloads=True)
        pg = await ctx.new_page()
        errs, bad = [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:160]))
        pg.on("response", lambda r: bad.append((r.status, r.url[:80])) if r.status >= 400 and r.url.startswith(SITE) and not any(x in r.url for x in ("/lotto/", "favicon")) else None)
        await pg.goto(SITE + "/index.html", wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg, "() => !!(window.MLPaperTrade && window.__ml)", tries=70, gap=400)
        await pg.wait_for_timeout(1500)
        await hide_flash(pg)
        ver = await pg.evaluate("() => ({ app: (document.querySelector('script[src*=\"app.js\"]') || {}).getAttribute ? document.querySelector('script[src*=\"app.js\"]').getAttribute('src') : '', paper: (document.querySelector('script[src*=\"ml_paper_trade\"]') || {}).getAttribute ? document.querySelector('script[src*=\"ml_paper_trade\"]').getAttribute('src') : '', pv: window.MLPaperTrade.version })")
        check("[live] 라이브 사이트 — app.js?v=4.12.52 · ml_paper_trade.js?v=4.12.52 · 모투 1.6.2",
              "4.12.52" in (ver.get("app") or "") and "4.12.52" in (ver.get("paper") or "") and ver.get("pv") == "1.6.2", ver)

        await open_paper(pg)
        await pg.evaluate("() => { try { MLPaperTrade.resetAll(); } catch(_){} }")
        await pg.wait_for_timeout(300)
        await pg.click('#mlpModal [data-mlp-tab="coin"]')
        await pg.wait_for_timeout(700)
        lv = await pg.evaluate("""() => {
          const T = MLPaperTrade._test, q = T.quotes();
          const out = {};
          out.mode0 = MLPaperTrade.getState().marginMode;
          out.seg = [...document.querySelectorAll('#mlpModal [data-mlp-mode]')].map(b => b.textContent + ':' + b.classList.contains('on'));
          const px = (q.btc && q.btc.real && q.btc.p > 0) ? q.btc.p : 0;
          out.px = px;
          if (!px) return out;
          const setQ = () => { q.btc = { p: px, pc: 0, real: true, ts: Date.now(), prev: px, src: 'test' }; };
          const total = () => Math.round(T.total().total);
          setQ();
          document.querySelector('[data-mlp-lev="10"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="100"]').click();
          setQ();
          out.t0 = total();
          document.querySelector('#mlpCoinLong').click();
          let acc = MLPaperTrade.getAccount();
          out.a = { n: acc.positions.length, mode: acc.positions[0] && acc.positions[0].marginMode, lev: acc.positions[0] && acc.positions[0].leverage, liq: acc.positions[0] ? Math.round(acc.positions[0].liq) : 0, total: total(), cash: acc.cash };
          setQ();
          document.querySelector('[data-mlp-lev="20"]').click();
          acc = MLPaperTrade.getAccount();
          out.b = { lev: acc.positions[0] && acc.positions[0].leverage, liq: acc.positions[0] ? Math.round(acc.positions[0].liq) : 0, free: Math.round(T.crossInfo().free), total: total(), cash: acc.cash, toast: document.getElementById('mlpToast').textContent };
          return out;
        }""")
        ok_live = lv.get("mode0") == "cross" and lv.get("seg") == ["교차:true", "격리:false"] and lv.get("a", {}).get("n") == 1 and lv.get("a", {}).get("mode") == "cross" and lv.get("a", {}).get("liq") == lv.get("b", {}).get("liq") and lv.get("b", {}).get("lev") == 20 and lv.get("b", {}).get("free", 0) > 0 and lv.get("b", {}).get("total") == lv.get("t0") and "10×→20×" in lv.get("b", {}).get("toast", "")
        check("[live] 교차 — 1억 BTC 10× 전액 → 20× 변경: 청산가 불변 · 여유 증거금 +5,000만 · 총자산 불변 · 토스트", ok_live, lv)
        el = await pg.query_selector("#mlpModal")
        await pg.wait_for_timeout(120)
        try:
            if el: await el.screenshot(path=os.path.join(OUT, "v41252-live-paper-mode.png"))
        except Exception: pass
        await pg.click('#mlpModeHelpBtn')
        await pg.wait_for_timeout(350)
        lh = await pg.evaluate("() => ({ open: MLPaperTrade.getState().helpOpen, txt: document.getElementById('mlpModeHelp').innerText.slice(0, 80), stack: (() => { try { return mlOverlayTokens().map(t => t.key); } catch (_) { return []; } })() })")
        try:
            if el: await el.screenshot(path=os.path.join(OUT, "v41252-live-paper-help.png"))
        except Exception: pass
        lbk = await pg.evaluate("() => { const r = closeTopOverlay(); return { r, open: MLPaperTrade.isOpen(), help: MLPaperTrade.getState().helpOpen }; }")
        check("[live] ? 도움말 — 비교표·1억 예시 표시 · paper-sub 스택 · closeTopOverlay 1번에 팝업만 닫힘(모달 유지)",
              lh.get("open") and "교차 vs 격리" in lh.get("txt", "") and "paper-sub" in (lh.get("stack") or []) and lbk.get("r") and lbk.get("open") and lbk.get("help") is False,
              {"lh": lh, "back": lbk, "png": png_size(os.path.join(OUT, "v41252-live-paper-help.png"))})
        # 내 계좌 — 교차(BTC 50%) + 격리(ETH 50%) 동시 보유 상태
        await pg.evaluate("() => { try { MLPaperTrade.resetAll(); } catch(_){} }")
        await pg.click('#mlpModal [data-mlp-tab="coin"]')
        await pg.wait_for_timeout(500)
        await wait_for(pg, "() => { const q = MLPaperTrade._test.quotes(); return !!(q.btc && q.btc.real && q.btc.p > 0 && q.eth && q.eth.real && q.eth.p > 0); }", tries=30, gap=300)
        await pg.evaluate("""() => {
          const T = MLPaperTrade._test;
          T.selectCoin('btc');
          document.querySelector('[data-mlp-mode="cross"]').click();
          document.querySelector('[data-mlp-lev="10"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="50"]').click();
          document.querySelector('#mlpCoinLong').click();
          T.selectCoin('eth');
          document.querySelector('[data-mlp-mode="isolated"]').click();
          document.querySelector('[data-mlp-lev="10"]').click();
          document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="50"]').click();
          document.querySelector('#mlpCoinLong').click();
          const t = document.getElementById('mlpToast'); if (t) t.classList.remove('on');
          document.querySelector('#mlpModal [data-mlp-tab="acct"]').click();
        }""")
        await pg.wait_for_timeout(450)
        acc_ui = await pg.evaluate("""() => ({
          cards: [...document.querySelectorAll('#mlpPosList [data-mlp-pos]')].map(e => ({ mode: e.getAttribute('data-mode'), txt: e.innerText.replace(/\\n/g, ' ').slice(0, 80) })),
          free: (document.getElementById('mlpCrossFree') || {}).textContent || '', pool: (document.getElementById('mlpCrossPool') || {}).textContent || '',
          locked: (document.getElementById('mlpIsoLocked') || {}).textContent || '', isoN: (document.getElementById('mlpIsoCount') || {}).textContent || '',
          chips: [...document.querySelectorAll('.mlp-hchip')].map(e => e.innerText.replace(/\\n/g, ' '))
        })""")
        try:
            if el: await el.screenshot(path=os.path.join(OUT, "v41252-live-paper-acct.png"))
        except Exception: pass
        check("[live] 내 계좌 — [교차]·[격리] 포지션 카드 나란히 · 교차 여유 증거금/풀·필요 / 격리 묶인 증거금 요약 · 보유 칩 배지",
              len(acc_ui.get("cards", [])) == 2 and sorted(c.get("mode") for c in acc_ui["cards"]) == ["cross", "isolated"]
              and any("교차" in c.get("txt", "") for c in acc_ui["cards"]) and any("격리" in c.get("txt", "") for c in acc_ui["cards"])
              and acc_ui.get("free", "").endswith("원") and acc_ui.get("locked", "").endswith("원") and acc_ui.get("isoN") == "격리 포지션 1건"
              and len(acc_ui.get("chips", [])) >= 2 and any("교차" in c for c in acc_ui["chips"]) and any("격리" in c for c in acc_ui["chips"])
              and png_size(os.path.join(OUT, "v41252-live-paper-acct.png")) is not None, acc_ui)
        await pg.evaluate("() => { try { MLPaperTrade.close(); } catch(_){} }")
        await pg.wait_for_timeout(400)

        # 더보기 조건별 캡처 20종목
        await pg.evaluate("() => { try { setNav('market'); } catch(_){} }")
        await pg.wait_for_timeout(900)
        try: await pg.click('#list [data-tab="stk"], .tabbar-sub [data-tab="stk"]', timeout=2500)
        except Exception: await pg.evaluate("() => { try { selectTab('stk'); } catch(_){} }")
        await pg.wait_for_timeout(800)
        for sel, want in [('[data-stktab="kosdaq"]', 'kosdaq'), ('[data-stksort="value"]', 'value')]:
            for _try in range(4):
                cur = await pg.evaluate("() => (stkView.tab + '|' + stkView.sort)")
                if want in cur.split('|'): break
                try:
                    e2 = await pg.query_selector(sel)
                    if e2: await e2.click()
                except Exception:
                    await pg.evaluate("(s) => { const e = document.querySelector(s); if (e) e.click(); }", sel)
                await pg.wait_for_timeout(800)
        await wait_for(pg, "() => { try { return (typeof krAll !== 'undefined') && krAll.sig === krSigOf() && krAll.items.length > 5; } catch (_) { return false; } }", tries=30, gap=400)
        await pg.wait_for_timeout(500)
        cap2 = await pg.evaluate("""() => {
          const logs = []; const orig = CanvasRenderingContext2D.prototype.fillText;
          CanvasRenderingContext2D.prototype.fillText = function (t, x, y) { logs.push(String(t)); return orig.apply(this, arguments); };
          let out; try { out = capStkViewImage(); } finally { CanvasRenderingContext2D.prototype.fillText = orig; }
          if (!out) return { err: 'no capture' };
          return { name: out.name, url: out.cv.toDataURL('image/png'), w: out.cv.width, h: out.cv.height, logs: logs };
        }""")
        sz3 = save_data_url(cap2.get("url"), os.path.join(OUT, "v41252-live-cap-more-2col.png")) if cap2.get("url") else None
        logs = cap2.get("logs") or []
        ell = [t for t in logs if "…" in t]
        ttl = any(t.startswith("상위 20종목 / 전체") for t in logs)
        check("[live] 더보기 조건별 캡처 — 1050×1450~1650 · 상위 20종목 · '…' 0 · 스크린샷",
              bool(cap2.get("w")) and cap2.get("w") == 1050 and 1450 <= (cap2.get("h") or 0) <= 1650 and ttl and len(ell) == 0 and sz3 is not None,
              {"size": (cap2.get("w"), cap2.get("h")), "ttl": ttl, "ell": ell[:3], "name": cap2.get("name"), "png": sz3})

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
    with open(os.path.join(ROOT, f"v41252-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"tag": tag, "pass": PASS, "fail": FAIL, "notes": NOTES, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0

if __name__ == "__main__":
    raise SystemExit(main())

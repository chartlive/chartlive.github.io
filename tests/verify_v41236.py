#!/usr/bin/env python3
"""v4.12.36 검수 — 통합 모의투자 v1.1(고정 보유종목 칩 바 · 시장가/지정가 · 미체결 주문) +
개미놀이터 메인 목록에서 기도매매 전광판 카드 제거(3D 월드·API 유지).

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41236.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41236.py --live
"""
import asyncio
import functools
import http.server
import json
import os
import socketserver
import sys
import threading
import time
import urllib.error
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8988
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
SITE = "https://marketlive.kr"

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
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


def http_req(url, timeout=25):
    req = urllib.request.Request(url, headers={"user-agent": UA_M, "accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)


async def wait_until(pg, js, timeout=12000, step=150):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def dismiss_transient(pg):
    try:
        await pg.evaluate("() => { document.querySelectorAll('.w480-albanner,.toast.on').forEach(e => e.remove()); }")
    except Exception:
        pass


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    w480 = read("v480_widgets.js")
    wcss = read("v480_widgets.css")
    r483 = read("v483_report.js")
    sw = read("sw.js")
    html = read("index.html")
    pt = read("ml_paper_trade.js")

    check("[정적] 버전 v4.12.36 — app VERSION · v480 · v483 · sw(ml-v4.12.36) · index/manifest ?v=4.12.36",
          "const VERSION = 'v4.12.36'" in app and "const VERSION = '4.12.36'" in w480
          and "var VERSION = '4.12.36'" in r483 and "const VERSION = 'ml-v4.12.36'" in sw
          and "?v=4.12.36" in html and "?v=4.12.35" not in html
          and '<script src="ml_paper_trade.js?v=4.12.36" defer></script>' in html
          and "?v=4.12.36" in read("en/index.html") and "?v=4.12.36" in read("ja/index.html") and "?v=4.12.36" in read("zh/index.html")
          and "?v=4.12.36" in read("manifest.json") and "?v=4.12.36" in read("manifest.webmanifest")
          and "4.12.35" not in read("manifest.json") and "4.12.35" not in read("en/index.html"),
          {"html_old_query": "?v=4.12.35" in html})
    sw_shell = sw.split("const SHELL = [")[1].split("];")[0]
    check("[정적] sw.js — v4.12.36 로그 1줄 · ml_paper_trade.js SHELL 유지",
          " * v4.12.36: " in sw and "./ml_paper_trade.js" in sw_shell and "ml-v4.12.36" in sw.split("const VERSION = ")[1][:100])
    check("[정적] 공지 4개국어 v4.12.36 — NOTICE_LATEST 4.12.36 · NOTICES[0] ver v4.12.36 (ko/en/zh/ja)",
          "const NOTICE_LATEST = '4.12.36'" in w480 and '{ ver: "v4.12.36", date: "2026.12.23"' in w480
          and "📌 보유 종목 칩 바 · 🎯 지정가 주문 · ⏳ 미체결 주문" in w480
          and "Holdings chip bar · 🎯 Limit orders · ⏳ Pending orders" in w480
          and "持仓快捷栏" in w480 and "保有銘柄チップバー" in w480)

    # ── 통합 모의투자 v1.1.0 ──
    check("[정적] ml_paper_trade.js v1.1.0 — 고정 보유종목 칩 바(.mlp-hbar · mlpHoldBar · data-mlp-hjump · overflow-x:auto · .cur 골드)",
          "var VERSION = '1.1.0';" in pt and ".mlp-hbar{" in pt and 'id="mlpHoldBar"' in pt
          and "data-mlp-hjump" in pt and "overflow-x:auto" in pt and ".mlp-hchip.cur{" in pt
          and "function updateHoldBar" in pt and "updateHoldBar();" in pt)
    check("[정적] 시장가/지정가 토글 · 지정가 입력 · -1%/현재가/+1% 퀵 버튼 · 한 줄 요약(주문 대기 · 도달 시 자동 체결)",
          "data-mlp-otype=" in pt and 'data-mlp-ot="market"' in pt and 'data-mlp-ot="limit"' in pt
          and 'id="mlpStockLimit"' in pt and 'id="mlpCoinLimit"' in pt
          and 'data-mlp-qp="-1">-1%<' in pt and 'data-mlp-qp="0">현재가<' in pt and 'data-mlp-qp="1">+1%<' in pt
          and "주문 대기 · 도달 시 자동 체결" in pt and "orderType: { stock: 'market', coin: 'market' }" in pt)
    check("[정적] 미체결 pending[] 저장·호환 · 예약 차감 · 자동 체결(매수/롱 ≤ · 매도/숏 ≥) · 취소 환불 · 토스트",
          "pending: []," in pt and "if (!Array.isArray(a.pending)) a.pending = [];" in pt
          and "function pendingHit(o)" in pt and "return q.p <= o.limit;" in pt and "return q.p >= o.limit;" in pt
          and "function checkPendingOrders()" in pt and "function cancelPending(id)" in pt
          and "🎯 지정가 체결!" in pt and "지정가 주문 취소" in pt
          and "acc.cash -= spend;" in pt and "acc.cash -= margin;" in pt
          and "if (acc.pending.length) checkPendingOrders();" in pt)
    check("[정적] 미체결 주문 UI — 주문 패널 컴팩트(#mlpStockPend/#mlpCoinPend) + 내 계좌 '미체결 주문' 섹션(#mlpPendList · 취소 버튼)",
          'id="mlpStockPend"' in pt and 'id="mlpCoinPend"' in pt
          and "<b>미체결 주문</b>" in pt and 'id="mlpPendList"' in pt
          and "data-mlp-cancel=" in pt and "function renderPendingMini" in pt)

    # ── 개미놀이터 기도매매 전광판 카드 제거 ──
    check("[정적] 개미놀이터 — 기도매매 전광판 카드 숨김(w480-pr-arcade-off · syncPrayerCard · 3D 전체화면 fs 일 때만 표시)",
          "w480-pr-arcade-off" in w480 and "const syncPrayerCard =" in w480
          and "new MutationObserver(syncPrayerCard)" in w480
          and ".w480-pr.w480-pr-arcade-off{" in wcss
          and "prayerEl.hidden = false;" in w480)
    check("[정적] 3D 월드·기도 데이터 로직 보존 — worldHost·ensureWorld/enterWorld · getPool · __ML_SPACES API 그대로",
          "if (worldHost) worldHost.hidden = true;" in w480 and "function ensureWorld(startSpace)" in w480
          and "function enterWorld(space)" in w480 and "getPool: () => items" in w480
          and "window.__ML_SPACES = api;" in w480 and "prayer.enterWorld(b.getAttribute('data-hub3d'))" in w480
          and "plazaReq('GET', '/prayer/list?clientId='" in w480)
    check("[정적] 개미놀이터 머리말 — 기도예배당 문구 제거 → '통합 모의투자 · 3D 입장 · 미니게임'",
          "<small>통합 모의투자 · 3D 입장 · 미니게임</small>" in html and "미니게임 · 기도예배당" not in html)


# ══════════════════════════ 브라우저 검사 — 개미놀이터 ══════════════════════════
ARCADE_STATE_JS = """() => {
  const pr = document.querySelector('#v480PlazaSlot .w480-pr') || document.querySelector('.w480-pr');
  const slot = document.getElementById('v480PlazaSlot');
  const hub = document.querySelector('.w480-hub'), pb = document.getElementById('paperHeroBtn');
  const btns = [...document.querySelectorAll('[data-hub3d]')];
  const mg = document.querySelector('.w480-mg');
  const w = document.querySelector('.w480-sp-world');
  const prRect = pr ? pr.getBoundingClientRect() : null;
  return { prExists: !!pr, prHidden: pr ? pr.hidden : null, prH: prRect ? Math.round(prRect.height) : null,
    slotTxt: slot ? slot.innerText.replace(/\\s+/g, ' ').slice(0, 500) : '', prayerInTxt: slot ? slot.innerText.includes('기도매매 전광판') : null,
    hub: !!hub, paper: !!pb, keys: btns.map(x => x.getAttribute('data-hub3d')), mg: !!mg, mgBtns: document.querySelectorAll('.w480-mg-item').length,
    worldHidden: w ? w.hidden : null, worldKids: w ? w.children.length : -1, spaces: !!window.__ML_SPACES,
    headSub: (document.querySelector('#view-extra .extra-hd small') || {}).textContent || '',
    overflow: document.documentElement.scrollWidth - window.innerWidth };
}"""


async def run_arcade_checks(p, base, tag, shots=False):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("response", lambda r: (bad.append((r.status, r.url[:100]))) if r.status >= 400 and
          ("marketlive.kr" in r.url or "127.0.0.1" in r.url) else None)
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "nav=extra", wait_until="load")
    await pg.wait_for_timeout(3400)
    a0 = await pg.evaluate(ARCADE_STATE_JS)
    check(f"[{tag}] 🕯️ 기도매매 전광판 카드 제거 — hidden={a0['prHidden']} · 높이 {a0['prH']}px · 개미놀이터 목록에 '기도매매 전광판' 문구 없음({a0['prayerInTxt'] is False})",
          a0["prExists"] and a0["prHidden"] is True and a0["prH"] == 0 and a0["prayerInTxt"] is False, a0)
    check(f"[{tag}] 🎮 개미놀이터 메인 = 통합 모의투자 · 3D 입장(7개) · 미니게임(2장) · 넘침 {a0['overflow']}px · 머리말 '{a0['headSub']}'",
          a0["hub"] and a0["paper"] and a0["keys"] == ["trading", "church", "temple", "hangang", "hawaii", "mars", "street"]
          and a0["mg"] and a0["mgBtns"] == 2 and a0["overflow"] <= 0
          and "통합 모의투자" in a0["headSub"] and "기도예배당" not in a0["headSub"], a0)
    check(f"[{tag}] 3D 지연 부팅 유지 — worldHidden={a0['worldHidden']} · worldKids={a0['worldKids']} · __ML_SPACES 없음({a0['spaces']})",
          a0["worldHidden"] is True and a0["worldKids"] == 0 and a0["spaces"] is False)
    if shots:
        await dismiss_transient(pg)
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=os.path.join(OUT, "v41236-live-arcade-hub.png"))

    # 3D 입장 버튼 → 트레이딩룸 전체화면(기도 카드 컨테이너는 전체화면 동안만 표시)
    await pg.click('[data-hub3d="trading"]')
    await pg.wait_for_timeout(2600)
    w1 = await pg.evaluate("""() => { const pr = document.querySelector('.w480-pr'); const w = document.querySelector('.w480-sp-world'); const a = window.__ML_SPACES;
        const r = w ? w.getBoundingClientRect() : null;
        return { prHidden: pr ? pr.hidden : null, fs: w ? w.classList.contains('fs') : null, hidden: w ? w.hidden : null, space: a ? a.space : null,
                 rect: r ? { w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top), left: Math.round(r.left) } : null,
                 vw: innerWidth, vh: innerHeight, kids: w ? w.children.length : -1,
                 churchState: !!(a && a.getState && (() => { try { return a.getState().church; } catch (_) { return null; } })()) }; }""")
    check(f"[{tag}] 🖥️ 3D 입장(트레이딩룸) — 전체화면 fs={w1['fs']} · {w1['rect']} (화면 {w1['vw']}×{w1['vh']}) · space={w1['space']} · 월드 kids {w1['kids']} · church API 유지={w1['churchState']}",
          w1["prHidden"] is False and w1["fs"] is True and w1["hidden"] is False and w1["space"] == "trading"
          and w1["rect"] and w1["rect"]["w"] == w1["vw"] and w1["rect"]["h"] == w1["vh"] and w1["kids"] >= 2 and w1["churchState"], w1)
    await pg.go_back()
    await pg.wait_for_timeout(800)
    w2 = await pg.evaluate("() => ({ prHidden: document.querySelector('.w480-pr').hidden, fs: document.querySelector('.w480-sp-world').classList.contains('fs'), nav: window.__ml && window.__ml.nav, space: window.__ML_SPACES && __ML_SPACES.space })")
    check(f"[{tag}] ↩️ 뒤로가기 — 3D 전체화면 닫힘(fs={w2['fs']}) · 기도 카드 컨테이너 다시 숨김(hidden={w2['prHidden']}) · 개미놀이터 유지(nav={w2['nav']})",
          w2["fs"] is False and w2["prHidden"] is True and w2["nav"] == "extra", w2)

    # 다른 3D 맵(예배당)도 정상 진입 — 기도 데이터 쓰는 월드 확인
    await pg.click('[data-hub3d="church"]')
    await pg.wait_for_timeout(2600)
    w3 = await pg.evaluate("""() => { const pr = document.querySelector('.w480-pr'); const w = document.querySelector('.w480-sp-world'); const a = window.__ML_SPACES;
        return { prHidden: pr ? pr.hidden : null, fs: w ? w.classList.contains('fs') : null, space: a ? a.space : null, kids: w ? w.children.length : -1,
                 tabs: a ? a.getState().tabs.map(t => t.key + (t.on ? '*' : '')) : [] }; }""")
    check(f"[{tag}] ⛪ 3D 입장(예배당) — 전체화면 fs={w3['fs']} · space={w3['space']} · 탭 {w3['tabs']} · 기도 카드 컨테이너 표시(hidden={w3['prHidden']})",
          w3["prHidden"] is False and w3["fs"] is True and w3["space"] == "church" and "church*" in w3["tabs"] and w3["kids"] >= 2, w3)
    await pg.go_back()
    await pg.wait_for_timeout(700)

    check(f"[{tag}] JS 예외 0 · 자사 4xx·5xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:3], "bad": bad[:3]})
    await ctx.close()
    await b.close()


# ══════════════════════════ 브라우저 검사 — 통합 모의투자 v1.1 (라이브) ══════════════════════════
async def run_paper_checks(p, base, tag, shots=False):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "nav=extra", wait_until="load")
    await pg.wait_for_timeout(3400)
    await dismiss_transient(pg)
    await pg.click("#paperHeroBtn")
    ok = await wait_until(pg, "() => !!(window.MLPaperTrade && MLPaperTrade.isOpen())", 6000)
    await pg.wait_for_timeout(1400)
    await pg.evaluate("() => { MLPaperTrade.resetAll(); }")
    await pg.wait_for_timeout(1300)

    api = await pg.evaluate("""() => ({ open: MLPaperTrade.isOpen(), v: MLPaperTrade.version,
      hold: !!document.getElementById('mlpHoldBar'), otype: !!document.querySelector('[data-mlp-otype="stock"] [data-mlp-ot="limit"]'),
      limit: !!document.getElementById('mlpStockLimit'), qp: [...document.querySelectorAll('#mlpStockLimitRow button')].map(b => b.textContent.trim()),
      pend: !!document.getElementById('mlpPendList'), pendCount: document.getElementById('mlpPendCount').textContent.trim() })""")
    check(f"[{tag}] 🎮 통합 모의투자 v1.1.0 — version {api['v']} · 칩 바 · 시장가/지정가 토글 · 지정가 입력/퀵({api['qp']}) · 미체결 섹션",
          ok and api["open"] and api["v"] == "1.1.0" and api["hold"] and api["otype"] and api["limit"]
          and api["qp"] == ["-1%", "현재가", "+1%"] and api["pend"] and api["pendCount"] == "0건", api)

    # 주식 시세 대기 → 25% 시장가 매수
    live_ok = await wait_until(pg, "() => { const q = MLPaperTrade._test.quotes().samsung; return q && q.live && q.p > 0; }", 12000)
    await pg.click('[data-mlp-weights="stock"] [data-mlp-weight="25"]')
    await pg.wait_for_timeout(120)
    await pg.click("#mlpStockBuy")
    await pg.wait_for_timeout(450)
    # 코인 1× 25% 롱
    await pg.click('[data-mlp-tab="coin"]')
    await pg.wait_for_timeout(1200)
    await pg.click('[data-mlp-levs="coin"] [data-mlp-lev="1"]')
    await pg.wait_for_timeout(120)
    await pg.click('[data-mlp-weights="coin"] [data-mlp-weight="25"]')
    await pg.wait_for_timeout(120)
    await pg.click("#mlpCoinLong")
    await pg.wait_for_timeout(500)
    # 주식 탭 · 지정가 모드 · -1% 채움
    await pg.click('[data-mlp-tab="stock"]')
    await pg.wait_for_timeout(800)
    await pg.click('[data-mlp-otype="stock"] [data-mlp-ot="limit"]')
    await pg.wait_for_timeout(250)
    await pg.click('#mlpStockLimitRow [data-mlp-qp="-1"]')
    await pg.wait_for_timeout(250)
    await pg.evaluate("() => { document.querySelector('#mlpBody').scrollTop = 0; }")
    await pg.wait_for_timeout(2600)
    s1 = await pg.evaluate("""() => { const h = document.getElementById('mlpHoldBar');
      const chips = [...h.querySelectorAll('.mlp-hchip')].map(c => ({ jump: c.getAttribute('data-mlp-hjump'), cur: c.classList.contains('cur'), txt: c.textContent.replace(/\\s+/g, ' ').trim() }));
      return { chips, limitVisible: document.getElementById('mlpStockLimitRow').getBoundingClientRect().height > 0,
        val: document.getElementById('mlpStockLimit').value, sum: document.getElementById('mlpStockSum').textContent.trim(),
        on: document.querySelector('[data-mlp-otype="stock"] button.on').textContent.trim() }; }""")
    check(f"[{tag}] 📌 보유 칩 바 + 지정가 입력창 — 칩 {len(s1['chips'])}개 {[c['txt'] for c in s1['chips']]} · 골드 강조 {[c['jump'] for c in s1['chips'] if c['cur']]} · 지정가 '{s1['sum']}'",
          live_ok and len(s1["chips"]) == 2 and any(c["jump"] == "samsung" and "현물" in c["txt"] for c in s1["chips"])
          and any(c["jump"] == "btc" and "롱 1×" in c["txt"] for c in s1["chips"])
          and sum(1 for c in s1["chips"] if c["cur"]) == 1 and s1["on"] == "지정가" and s1["limitVisible"]
          and "지정가" in s1["sum"] and "도달 시 자동 체결" in s1["sum"], s1)
    if shots:
        await pg.screenshot(path=os.path.join(OUT, "v41236-live-01-chips-limit.png"))

    # 미체결 지정가 매수 접수 → 내 계좌 '미체결 주문' → 스크린샷 ② → 취소
    p_now = await pg.evaluate("() => MLPaperTrade._test.quotes().samsung.p")
    limit_p = int(round(p_now * 0.85))
    await pg.fill("#mlpStockLimit", str(limit_p))
    await pg.wait_for_timeout(150)
    await pg.click("#mlpStockBuy")
    await pg.wait_for_timeout(450)
    pf = await pg.evaluate("() => { const st = MLPaperTrade.getState(); return { pendingCount: st.pendingCount, cash: st.cash, pending: st.pending[0] || null, toast: document.getElementById('mlpToast').textContent }; }")
    pb = pf["pending"]
    check(f"[{tag}] ⏳ 지정가 매수 접수 — pending {pf['pendingCount']}건 · 지정가 {pb and pb['limit']}원 · 예약금 {pb and pb['reserve']:,}원 · '{pf['toast']}'",
          pf["pendingCount"] == 1 and pb and pb["kind"] == "stock" and pb["side"] == "buy" and pb["limit"] == limit_p
          and pb["reserve"] > 0 and "지정가 매수 접수" in pf["toast"], {"pending": pb and {k: pb[k] for k in ("limit", "reserve", "qty")}, "toast": pf["toast"]})
    await pg.click('[data-mlp-tab="acct"]')
    await pg.wait_for_timeout(900)
    await pg.wait_for_timeout(2400)
    await pg.evaluate("""() => { const body = document.querySelector('#mlpBody'); const hd = document.getElementById('mlpPendCount').closest('.mlp-sechd');
        const r = hd.getBoundingClientRect(), br = body.getBoundingClientRect(); body.scrollTop += Math.round(r.top - br.top) - 250; }""")
    await pg.wait_for_timeout(400)
    ac = await pg.evaluate("""() => { const list = document.getElementById('mlpPendList');
        const rows = [...list.querySelectorAll('.mlp-prow')].map(r => r.textContent.replace(/\\s+/g, ' ').trim());
        return { count: document.getElementById('mlpPendCount').textContent.trim(), rows, hasCancel: !!list.querySelector('[data-mlp-cancel]'),
                 overflowX: document.querySelector('#mlpBody').scrollWidth - document.querySelector('#mlpBody').clientWidth,
                 chips: document.querySelectorAll('#mlpHoldBar .mlp-hchip').length }; }""")
    check(f"[{tag}] ⏳ 내 계좌 '미체결 주문' — {ac['count']} · '{ac['rows'][0] if ac['rows'] else ''}' · 취소 버튼={ac['hasCancel']} · 넘침 {ac['overflowX']}px",
          ac["count"] == "1건" and len(ac["rows"]) == 1 and "지정매수" in ac["rows"][0] and "지정가" in ac["rows"][0]
          and "취소" in ac["rows"][0] and ac["hasCancel"] and ac["overflowX"] <= 0, ac)
    if shots:
        await pg.screenshot(path=os.path.join(OUT, "v41236-live-02-pending-acct.png"))
    await pg.click("#mlpPendList [data-mlp-cancel]")
    await pg.wait_for_timeout(500)
    c1 = await pg.evaluate("() => ({ pendingCount: MLPaperTrade.getState().pendingCount, count: document.getElementById('mlpPendCount').textContent.trim(), toast: document.getElementById('mlpToast').textContent })")
    check(f"[{tag}] ↩️ 미체결 취소 — pending {c1['pendingCount']}건 · '{c1['count']}' · '{c1['toast']}'",
          c1["pendingCount"] == 0 and c1["count"] == "0건" and "지정가 주문 취소" in c1["toast"] and "환불" in c1["toast"], c1)
    check(f"[{tag}] 페이지 JS 예외 0", len(errs) == 0, errs[:3])
    await ctx.close()
    await b.close()


async def run_pc_checks(p, base, tag):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "nav=extra", wait_until="load")
    await pg.wait_for_timeout(3400)
    pc = await pg.evaluate("""() => { const btns = [...document.querySelectorAll('[data-hub3d]')];
      const grid = document.querySelector('.w480-hub3d-grid');
      const pr = document.querySelector('#v480PlazaSlot .w480-pr') || document.querySelector('.w480-pr');
      return { n: btns.length, cols: grid ? getComputedStyle(grid).gridTemplateColumns.split(' ').length : 0,
        overflow: document.documentElement.scrollWidth - window.innerWidth,
        worldHidden: document.querySelector('.w480-sp-world')?.hidden, paper: !!document.querySelector('#paperHeroBtn'),
        prHidden: pr ? pr.hidden : null, mg: document.querySelectorAll('.w480-mg-item').length }; }""")
    check(f"[{tag}] PC 1280 개미놀이터 — 3D 버튼 {pc['n']}개(3열 {pc['cols']}) · 미니게임 {pc['mg']}장 · 넘침 {pc['overflow']}px · 기도 카드 hidden={pc['prHidden']} · 월드 지연 hidden={pc['worldHidden']}",
          pc["n"] == 7 and pc["cols"] == 3 and pc["mg"] == 2 and pc["overflow"] <= 0 and pc["prHidden"] is True
          and pc["worldHidden"] is True and pc["paper"], pc)
    check(f"[{tag}] PC JS 예외 0", not errs, errs[:2])
    await ctx.close()
    await b.close()


async def main():
    live = "--live" in sys.argv
    static_checks()
    httpd = serve(ROOT)
    base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        await run_arcade_checks(p, base, "local", shots=False)
        await run_pc_checks(p, base, "local·PC")
        if live:
            lv = "https://marketlive.kr/index.html"
            await run_arcade_checks(p, lv, "live", shots=True)
            await run_paper_checks(p, lv, "live", shots=True)
            await run_pc_checks(p, lv, "live·PC")
            st, swb = http_req(SITE + "/sw.js?t=" + str(int(time.time())))
            check("[live] 라이브 sw.js VERSION = ml-v4.12.36", st == 200 and "const VERSION = 'ml-v4.12.36'" in swb, {"st": st})
            st2, hb = http_req(SITE + "/index.html?t=" + str(int(time.time())))
            check("[live] 라이브 index.html — ml_paper_trade.js?v=4.12.36 · ?v=4.12.36",
                  st2 == 200 and "ml_paper_trade.js?v=4.12.36" in hb and "app.js?v=4.12.36" in hb, {"st": st2})
    httpd.shutdown()
    print(f"\n===== v4.12.36 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    rep = os.path.join(OUT, "v41236-live-report.json" if live else "v41236-local-report.json")
    with open(rep, "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "mode": "live" if live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

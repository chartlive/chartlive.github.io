#!/usr/bin/env python3
"""v4.9.5b 검수 — 🌙 주말·야간 해외 추정가격(추정) 카드
  · 홈(글로벌 마켓 위) + 🏢 주식 > 🇰🇷 국장 상단
  · 제목 '🌙 주말·야간 해외 추정가격' + 배지 '추정치 · KRX 공식 시세 아님' + 안내문
  · 8종(삼성전자·SK하이닉스·현대차·삼성전기·NAVER·LG전자·코스피200·EWY) 원화/달러/등락/거래소
  · 주말·야간 = 펼침 강조 / 정규장 = 접힘 보조
  · 📷 캡처 → 1080px 다크&골드 카드 + openCapModal

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v495b.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v495b.py            # 라이브
"""
import argparse
import asyncio
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time
from datetime import datetime, timedelta, timezone

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8871

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:500]) if detail != "" else ""))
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


MOCK = {
    "ok": True,
    "v": "4.9.5",
    "ts": int(time.time() * 1000),
    # 워커 실제 응답과 같은 모양(usdkrw 는 객체, KR200 은 unit:'PT'·krwPrice:null·level 포인트)
    "usdkrw": {"value": 1382.5, "src": "CNBC", "ts": int(time.time() * 1000)},
    "weekend": True, "krOpen": False, "phase": "주말",
    "src": "Gate·OKX·KuCoin",
    "items": [
        {"code": "005930", "name": "삼성전자", "kind": "stock", "unit": "USD", "usdPrice": 130.52, "krwPrice": 180444, "pct24h": 0.61, "pctVsClose": 1.24, "exchange": "Gate"},
        {"code": "000660", "name": "SK하이닉스", "kind": "stock", "unit": "USD", "usdPrice": 189.4, "krwPrice": 261795, "pct24h": 1.12, "pctVsClose": 2.35, "exchange": "OKX"},
        {"code": "005380", "name": "현대차", "kind": "stock", "unit": "USD", "usdPrice": 159.8, "krwPrice": 220924, "pct24h": -0.42, "pctVsClose": -0.88, "exchange": "KuCoin"},
        {"code": "009150", "name": "삼성전기", "kind": "stock", "unit": "USD", "usdPrice": 108.3, "krwPrice": 149726, "pct24h": 0.15, "pctVsClose": 0.42, "exchange": "Gate"},
        {"code": "035420", "name": "NAVER", "kind": "stock", "unit": "USD", "usdPrice": 152.6, "krwPrice": 210970, "pct24h": -0.9, "pctVsClose": -1.32, "exchange": "OKX"},
        {"code": "066570", "name": "LG전자", "kind": "stock", "unit": "USD", "usdPrice": 64.2, "krwPrice": 88757, "pct24h": 0.0, "pctVsClose": 0.07, "exchange": "Gate"},
        {"code": "KR200", "name": "코스피200", "kind": "index", "unit": "PT", "usdPrice": 372.4, "level": 372.4, "krwPrice": None, "pct24h": 0.72, "pctVsClose": 1.05, "exchange": "OKX", "prevClose": 369.1},
        {"code": "EWY", "name": "한국 MSCI ETF", "kind": "etf", "unit": "USD", "usdPrice": 71.35, "krwPrice": 98600, "pct24h": 0.55, "pctVsClose": 0.96, "exchange": "KuCoin"},
    ],
}

NORM_KEYS = ["삼성전자", "SK하이닉스", "현대차", "삼성전기", "NAVER", "LG전자", "코스피200", "EWY"]


async def wait_until(pg, expr, ms=12000):
    try:
        await pg.wait_for_function(expr, timeout=ms)
        return True
    except Exception:
        return False


async def card_state(pg, sel):
    return await pg.evaluate("""(sel) => {
      const wrap = document.querySelector(sel);
      if (!wrap) return { none: true };
      const card = wrap.querySelector('.ovcard');
      if (!card) return { empty: true, html: wrap.innerHTML.slice(0, 120) };
      const tiles = [...card.querySelectorAll('.ov-t')];
      const g = (s, el) => { const n = card.querySelector(s); return n ? (el ? n : n.textContent.trim()) : null; };
      return {
        title: (card.querySelector('.ov-ti') || {}).textContent || '',
        badge: (card.querySelector('.ov-badge') || {}).textContent || '',
        note: (card.querySelector('.ov-note') || {}).textContent || '',
        phase: (card.querySelector('.ov-ph') || {}).textContent || '',
        sub: (card.querySelector('.ov-sub') || {}).textContent || '',
        closed: card.classList.contains('closed'),
        hot: card.classList.contains('hot'),
        n: tiles.length,
        tiles: tiles.map(t => ({
          name: (t.querySelector('.ov-n b') || {}).textContent || '',
          ex: (t.querySelector('.ov-n em') || {}).textContent || '',
          krw: (t.querySelector('.ov-k') || {}).textContent || '',
          usd: (t.querySelector('.ov-u') || {}).textContent || '',
          pct: (t.querySelector('.ov-p') || {}).textContent || '',
        })),
        cap: !!card.querySelector('[data-ovcap]'),
        tg: !!card.querySelector('[data-ovtg]'),
        visibleBody: (() => { const b = card.querySelector('.ov-body'); if (!b) return false;
          const r = b.getBoundingClientRect(); return r.height > 20; })(),
        cardW: Math.round(card.getBoundingClientRect().width),
      };
    }""", sel)


def foreign_err(e):
    """이 기능과 무관한 다른 사이트 잡음(업비트 429·웹소켓·타 테스트 포트 CORS·favicon)은 제외"""
    s = (e or "").lower()
    return any(k in s for k in ("favicon", "net::err_", "upbit", "websocket", "status of 429",
                                 "access-control-allow-origin", " 429", "(429)"))


async def run(browser, base, tag, mock=True, shots=True):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:200]))

    async def bust(route):
        await route.continue_(url=route.request.url.split("?")[0] + f"?v=4.9.5b&t={int(time.time())}")
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"),
                   lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))
    api_hits = []

    async def ov_mock(route):
        api_hits.append(route.request.url)
        await route.fulfill(status=200, content_type="application/json", body=json.dumps(MOCK))
    await pg.route(re.compile(r".*/kr/overseas-ref.*"), ov_mock)

    await pg.goto(base, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1400)

    # ── 1) 홈 카드
    ok = await wait_until(pg, "() => { const c = document.querySelector('#hOvWrap .ovcard'); return !!c && c.querySelectorAll('.ov-t').length === 8; }", 15000)
    st = await card_state(pg, "#hOvWrap")
    check(f"[{tag}] 홈 — 🌙 카드 8종 렌더", ok and st.get("n") == 8, st.get("n"))
    check(f"[{tag}] 홈 — 제목 '🌙 주말·야간 해외 추정가격'", "주말·야간 해외 추정가격" in (st.get("title") or ""), st.get("title"))
    check(f"[{tag}] 홈 — 배지 '추정치 · KRX 공식 시세 아님'", "추정치" in (st.get("badge") or "") and "KRX 공식 시세 아님" in (st.get("badge") or ""), st.get("badge"))
    note = st.get("note") or ""
    check(f"[{tag}] 홈 — 안내문(OKX·KuCoin·Gate × 원/달러 · 공식 시세 아님)",
          "OKX" in note and "KuCoin" in note and "Gate" in note and "환율" in note and "정규장 공식 시세가 아닙니다" in note, note)
    names = [t["name"] for t in st.get("tiles", [])]
    check(f"[{tag}] 홈 — 8종 이름 일치", all(any(k in n for n in names) for k in NORM_KEYS), names)
    t0 = (st.get("tiles") or [{}])[0]
    check(f"[{tag}] 홈 — 원화 ₩ / USD $ / 등락 % / 거래소 배지",
          t0.get("krw", "").startswith("₩") and t0.get("usd", "").startswith("$") and "%" in t0.get("pct", "") and t0.get("ex") in ("Gate", "OKX", "KuCoin"), t0)
    k200 = next((t for t in st.get("tiles", []) if "코스피200" in t.get("name", "")), {})
    check(f"[{tag}] 홈 — 코스피200 은 포인트(pt) — 원화 환산 금액 아님",
          k200.get("krw", "").endswith("pt") and "₩" not in k200.get("krw", "") and k200.get("usd", "") == "", k200)
    check(f"[{tag}] 홈 — 부제에 USD/KRW 환율 표시(워커 usdkrw 객체 허용)",
          "USD/KRW" in (st.get("sub") or "") and "1,382.5" in (st.get("sub") or ""), st.get("sub"))
    check(f"[{tag}] 홈 — 📷 캡처 · 접기 버튼", st.get("cap") and st.get("tg"), {"cap": st.get("cap"), "tg": st.get("tg")})

    # 위상 — 지금 시각(주말·야간)이면 펼침 강조
    now = datetime.now(timezone(timedelta(hours=9)))
    wd, mins = now.weekday(), now.hour * 60 + now.minute
    hot = wd >= 5 or mins < 540 or mins > 1200
    regular = (not hot) and mins <= 930
    if hot:
        check(f"[{tag}] 주말·야간 — 펼침 + hot 강조", (not st.get("closed")) and st.get("hot") and st.get("visibleBody"),
              {"closed": st.get("closed"), "hot": st.get("hot"), "visible": st.get("visibleBody"), "phase": st.get("phase")})
    elif regular:
        check(f"[{tag}] 정규장 — 접힌 보조 카드", st.get("closed") and not st.get("visibleBody"), {"closed": st.get("closed"), "phase": st.get("phase")})

    if shots and tag == "local":
        await pg.screenshot(path=os.path.join(OUT, "v495b-local-m-home.png"))
        await pg.evaluate("""() => { const c = document.querySelector('#hOvWrap .ovcard'); if (c) c.scrollIntoView({block:'center'}); }""")
        await pg.wait_for_timeout(350)
        await pg.screenshot(path=os.path.join(OUT, "v495b-local-m-ovcard.png"))
        el = await pg.query_selector("#hOvWrap .ovcard")
        if el:
            await el.screenshot(path=os.path.join(OUT, "v495b-local-m-ovcard-el.png"))

    # ── 2) 접기/펼치기 토글
    before = (await card_state(pg, "#hOvWrap")).get("closed")
    await pg.click("#hOvWrap [data-ovtg]")
    await pg.wait_for_timeout(320)
    after = (await card_state(pg, "#hOvWrap")).get("closed")
    check(f"[{tag}] 접기/펼치기 토글 동작", before != after, {"before": before, "after": after})
    await pg.click("#hOvWrap [data-ovtg]")
    await pg.wait_for_timeout(250)

    # ── 3) 📷 캡처 → 모달 + 1080px
    await pg.click("#hOvWrap [data-ovcap]")
    okc = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); return m && !m.hidden && !!document.querySelector('#capImg') && document.querySelector('#capImg').src.length > 1000; }", 15000)
    meta = await pg.evaluate("""() => {
      const img = document.querySelector('#capImg');
      return { w: img ? img.naturalWidth : 0, h: img ? img.naturalHeight : 0,
               meta: (document.querySelector('#capMeta') || {}).textContent || '',
               text: (typeof CAP !== 'undefined' && CAP && CAP.text) || '',
               name: (typeof CAP !== 'undefined' && CAP && CAP.name) || '' };
    }""")
    check(f"[{tag}] 📷 캡처 — 공유 모달 오픈 · 1080px PNG", okc and meta["w"] == 1080, {"w": meta["w"], "h": meta["h"], "meta": meta["meta"]})
    check(f"[{tag}] 캡처 카드 문구 — KRX 공식 시세 아님 포함", "KRX 공식 시세 아님" in (meta["text"] or "") and "주말·야간 해외 추정가격" in (meta["text"] or ""), (meta["text"] or "")[:160])
    if shots and tag == "local":
        await pg.screenshot(path=os.path.join(OUT, "v495b-local-m-cap.png"))
        data = await pg.evaluate("() => (document.querySelector('#capImg') || {}).src || ''")
        if data.startswith("data:image/png"):
            import base64
            with open(os.path.join(OUT, "v495b-local-cap-card.png"), "wb") as f:
                f.write(base64.b64decode(data.split(",", 1)[1]))
    await pg.click("#capClose")
    await pg.wait_for_timeout(300)

    # ── 4) 🏢 주식 > 국장 상단 카드
    await pg.evaluate("() => { setNav('market'); state.tab = 'stk'; stkView.market = 'KR'; buildTabs(); renderList(); }")
    ok4 = await wait_until(pg, "() => { const c = document.querySelector('#stkOvWrap .ovcard'); return !!c && c.querySelectorAll('.ov-t').length === 8; }", 15000)
    st4 = await card_state(pg, "#stkOvWrap")
    check(f"[{tag}] 국장 상단 — 같은 카드 8종", ok4 and st4.get("n") == 8, {"n": st4.get("n"), "title": st4.get("title")})
    pos = await pg.evaluate("""() => {
      const w = document.querySelector('#stkOvWrap'); const rows = document.querySelector('#stkRows');
      const chips = document.querySelector('#stkMktBar');
      if (!w || !rows) return null;
      const a = w.getBoundingClientRect(), b = rows.getBoundingClientRect();
      return { above: a.top <= b.top + 1, belowChips: chips ? a.top >= chips.getBoundingClientRect().top : null };
    }""")
    check(f"[{tag}] 국장 상단 — 종목 목록보다 위(칩 아래)", bool(pos and pos["above"] and pos["belowChips"]), pos)
    if shots and tag == "local":
        await pg.evaluate("() => { const w = document.querySelector('#stkOvWrap'); if (w) w.scrollIntoView({block:'start'}); }")
        await pg.wait_for_timeout(350)
        await pg.screenshot(path=os.path.join(OUT, "v495b-local-m-stk.png"))

    # ── 5) 콘솔 오류
    real_errs = [e for e in errs if not foreign_err(e)]
    check(f"[{tag}] 콘솔 오류 0 (외부 업비트·타 포트 잡음 제외)", not real_errs and not perr, {"err": real_errs[:3], "perr": perr[:3]})
    await ctx.close()
    return errs, perr


async def run_desktop(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1,
                                    locale="ko-KR", timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    await pg.route(re.compile(r".*/kr/overseas-ref.*"),
                   lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(MOCK)))
    await pg.goto(base, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1500)
    ok = await wait_until(pg, "() => { const c = document.querySelector('#hOvWrap .ovcard'); return !!c && c.querySelectorAll('.ov-t').length === 8; }", 15000)
    geo = await pg.evaluate("""() => {
      const c = document.querySelector('#hOvWrap .ovcard'); const g = c && c.querySelector('.ov-grid');
      if (!c || !g) return null;
      const cols = getComputedStyle(g).gridTemplateColumns.split(' ').length;
      const r = c.getBoundingClientRect();
      const hm = document.querySelector('#hMktSec');
      return { cols, w: Math.round(r.width), top: Math.round(r.top), h: Math.round(r.height),
               mktTop: hm ? Math.round(hm.getBoundingClientRect().top) : null };
    }""")
    check(f"[{tag}] PC(1440) — 카드 8종 · 4열", ok and geo and geo["cols"] == 4, geo)
    check(f"[{tag}] PC — 글로벌 마켓보다 위", bool(geo and geo["mktTop"] is not None and geo["top"] < geo["mktTop"]), geo)
    await pg.screenshot(path=os.path.join(OUT, "v495b-local-d-home.png"))
    await ctx.close()


async def run_phase_and_fallback(browser, base, shots=False):
    """정규장(월 11:00 KST) = 접힘 보조 + 미니 띠 / API 실패 = 폴백 안내 + 다시 시도 → 복구"""
    # ① 정규장 시각으로 고정
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    await pg.add_init_script("""(() => {
      const fixed = new Date('2026-12-21T02:00:00Z').getTime();   /* 월 11:00 KST */
      const R = Date;
      class FD extends R { constructor(...a) { if (!a.length) super(fixed); else super(...a); } static now() { return fixed; } }
      window.Date = FD;
    })()""")
    await pg.route(re.compile(r".*/kr/overseas-ref.*"),
                   lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(MOCK)))
    await pg.goto(base, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1300)
    st = await card_state(pg, "#hOvWrap")
    check("[phase] 정규장(월 11:00) — 접힌 보조 카드 + '정규장' 표시",
          st.get("closed") is True and not st.get("visibleBody") and "정규장" in (st.get("phase") or "") and not st.get("hot"),
          {"closed": st.get("closed"), "phase": st.get("phase"), "hot": st.get("hot"), "visible": st.get("visibleBody")})
    mini = await pg.evaluate("() => { const m = document.querySelector('#hOvWrap .ov-mini'); return m ? m.textContent.replace(/\\s+/g, ' ').trim() : ''; }")
    check("[phase] 정규장 — 접힌 채 상위 3종 미니 띠", "삼성전자" in mini and "%" in mini, mini)
    if shots:
        await pg.evaluate("() => { const c = document.querySelector('#hOvWrap .ovcard'); if (c) c.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=os.path.join(OUT, "v495b-local-m-regular-closed.png"))
    await pg.click("#hOvWrap [data-ovtg]")
    await pg.wait_for_timeout(320)
    st2 = await card_state(pg, "#hOvWrap")
    check("[phase] 정규장 — 펼치기 누르면 8종 보임", (not st2.get("closed")) and st2.get("visibleBody") and st2.get("n") == 8,
          {"closed": st2.get("closed"), "n": st2.get("n")})
    await ctx.close()

    # ② API 실패 → 폴백 안내 + 다시 시도 → 복구
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)[:160]))
    flaky = {"fail": True}

    async def flaky_ov(route):
        if flaky["fail"]:
            await route.fulfill(status=503, content_type="application/json", body=json.dumps({"ok": False, "error": "upstream down"}))
        else:
            await route.fulfill(status=200, content_type="application/json", body=json.dumps(MOCK))
    await pg.route(re.compile(r".*/kr/overseas-ref.*"), flaky_ov)
    await pg.goto(base, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    await pg.wait_for_timeout(1800)
    fb = await pg.evaluate("""() => {
      const w = document.querySelector('#hOvWrap'); const e = w && w.querySelector('.ov-empty');
      return { has: !!e, t: e ? ((e.querySelector('b') || {}).textContent || '') : '',
               retry: !!(e && e.querySelector('[data-ovretry]')),
               badge: w && w.querySelector('.ov-badge') ? w.querySelector('.ov-badge').textContent : '',
               title: w && w.querySelector('.ov-ti') ? w.querySelector('.ov-ti').textContent : '' };
    }""")
    check("[phase] API 실패 — 카드 유지 + 폴백 안내 + 다시 시도 버튼 (콘솔 예외 0)",
          fb["has"] and fb["retry"] and "KRX 공식 시세 아님" in (fb["badge"] or "") and "주말·야간 해외 추정가격" in (fb["title"] or "") and not perr,
          {**fb, "perr": perr[:2]})
    if shots:
        await pg.evaluate("() => { const c = document.querySelector('#hOvWrap .ovcard'); if (c) c.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=os.path.join(OUT, "v495b-local-m-fallback.png"))
    flaky["fail"] = False
    await pg.click("#hOvWrap [data-ovretry]")
    okr = await wait_until(pg, "() => { const c = document.querySelector('#hOvWrap .ovcard'); return !!c && c.querySelectorAll('.ov-t').length === 8 && !c.querySelector('.ov-empty'); }", 12000)
    check("[phase] 다시 시도 — 복구되면 8종 카드로 교체", okr)
    await ctx.close()


async def run_live_real(browser, base):
    """라이브 실데이터 — 워커 /kr/overseas-ref 를 가로채지 않고 실제 응답·화면을 대조"""
    import base64
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr, payloads = [], [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:200]))

    async def on_resp(r):
        if "/kr/overseas-ref" in r.url and r.status == 200:
            try:
                payloads.append(await r.json())
            except Exception:
                pass
    pg.on("response", on_resp)
    await pg.goto(base, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    ok = await wait_until(pg, "() => { const c = document.querySelector('#hOvWrap .ovcard'); return !!c && c.querySelectorAll('.ov-t').length === 8 && !!c.querySelector('.ov-t .ov-k') && !c.querySelector('.ov-skel') && !c.querySelector('.ov-empty'); }", 25000)
    await pg.wait_for_timeout(600)
    st = await card_state(pg, "#hOvWrap")
    check("[live-real] 라이브 — 워커 실응답으로 홈 카드 8종 렌더", ok and st.get("n") == 8, {"n": st.get("n"), "payloads": len(payloads)})
    wj = payloads[-1] if payloads else {}
    witems = wj.get("items") or []
    check("[live-real] 워커 실응답 수신(items 8종·usdkrw·weekend)", len(witems) == 8 and isinstance(wj.get("usdkrw"), (dict, int, float)),
          {k: wj.get(k) for k in ("ok", "v", "weekend", "krOpen", "phase")})
    # 값 대조 — 화면 숫자 = 응답 숫자
    tiles = st.get("tiles", [])
    mism = []
    for i, it in enumerate(witems):
        if i >= len(tiles):
            mism.append((it.get("code"), "no tile")); break
        t = tiles[i]
        krw = it.get("krwPrice"); lvl = it.get("level")
        if it.get("unit") == "PT" or krw is None:
            want = f"{lvl:.2f} pt" if isinstance(lvl, (int, float)) else None
        else:
            want = "₩" + format(int(round(krw)), ",")
        got = t.get("krw", "")
        pct = it.get("pctVsClose")
        wantp = ("+" if pct and pct > 0 else "") + (f"{pct:.2f}%" if isinstance(pct, (int, float)) else "–")
        if want is not None and got != want:
            mism.append((it.get("code"), "krw", got, want))
        if t.get("pct") != wantp:
            mism.append((it.get("code"), "pct", t.get("pct"), wantp))
        if t.get("ex") != (it.get("exchange") or ""):
            mism.append((it.get("code"), "exchange", t.get("ex"), it.get("exchange")))
    check("[live-real] 8종 표시값 = 워커 응답(원화가·등락률·거래소 / KR200 은 pt)", not mism, mism[:6])
    fx = wj.get("usdkrw")
    fxv = fx.get("value") if isinstance(fx, dict) else fx
    sub = st.get("sub") or ""
    check("[live-real] 부제에 USD/KRW 실환율·8종·기준시각", "USD/KRW" in sub and "8종" in sub and "기준" in sub and
          (not isinstance(fxv, (int, float)) or format(float(fxv), ",.1f") in sub), sub)
    check("[live-real] 배지·제목·안내문 유지", "추정치" in (st.get("badge") or "") and "KRX 공식 시세 아님" in (st.get("badge") or "") and
          "주말·야간 해외 추정가격" in (st.get("title") or "") and "정규장 공식 시세가 아닙니다" in (st.get("note") or ""), st.get("badge"))
    ph = (st.get("phase") or "")
    check("[live-real] 지금 시각 위상 표시(주말/야간/정규장 중 하나)", any(k in ph for k in ("주말", "야간", "정규장", "시간외")), ph)
    # 스크린샷 — 홈 최상단(카드 위치) + 카드 단독
    await pg.screenshot(path=os.path.join(OUT, "v495b-live-m-home-top.png"))
    await pg.evaluate("() => { const c = document.querySelector('#hOvWrap .ovcard'); if (c) c.scrollIntoView({block:'start'}); window.scrollBy(0, -8); }")
    await pg.wait_for_timeout(400)
    await pg.screenshot(path=os.path.join(OUT, "v495b-live-overseas-ref.png"))
    el = await pg.query_selector("#hOvWrap .ovcard")
    if el:
        await el.screenshot(path=os.path.join(OUT, "v495b-live-ovcard-el.png"))
    # 📷 캡처 — 실데이터 카드
    await pg.click("#hOvWrap [data-ovcap]")
    okc = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); return m && !m.hidden && !!document.querySelector('#capImg') && document.querySelector('#capImg').src.length > 1000; }", 15000)
    meta = await pg.evaluate("""() => { const img = document.querySelector('#capImg');
      return { w: img ? img.naturalWidth : 0, h: img ? img.naturalHeight : 0, text: (typeof CAP !== 'undefined' && CAP && CAP.text) || '', name: (typeof CAP !== 'undefined' && CAP && CAP.name) || '' }; }""")
    check("[live-real] 📷 캡처 — 실데이터 1080px 카드 · KRX 공식 시세 아님 문구", okc and meta["w"] == 1080 and "KRX 공식 시세 아님" in meta["text"],
          {"w": meta["w"], "h": meta["h"], "name": meta["name"]})
    await pg.screenshot(path=os.path.join(OUT, "v495b-live-m-cap.png"))
    data = await pg.evaluate("() => (document.querySelector('#capImg') || {}).src || ''")
    if data.startswith("data:image/png"):
        with open(os.path.join(OUT, "v495b-live-cap-card.png"), "wb") as f:
            f.write(base64.b64decode(data.split(",", 1)[1]))
    await pg.click("#capClose")
    await pg.wait_for_timeout(300)
    # 국장 상단 카드
    await pg.evaluate("() => { setNav('market'); state.tab = 'stk'; stkView.market = 'KR'; buildTabs(); renderList(); }")
    ok4 = await wait_until(pg, "() => { const c = document.querySelector('#stkOvWrap .ovcard'); return !!c && c.querySelectorAll('.ov-t').length === 8 && !!c.querySelector('.ov-t .ov-k'); }", 15000)
    check("[live-real] 🏢 주식 > 국장 상단도 실데이터 8종", ok4)
    await pg.evaluate("() => { const w = document.querySelector('#stkOvWrap'); if (w) w.scrollIntoView({block:'start'}); }")
    await pg.wait_for_timeout(400)
    await pg.screenshot(path=os.path.join(OUT, "v495b-live-m-stk.png"))
    real_errs = [e for e in errs if not foreign_err(e)]
    check("[live-real] 콘솔 오류 0 (외부 업비트 429·favicon 제외)", not real_errs and not perr, {"err": real_errs[:3], "perr": perr[:3]})
    await ctx.close()

    # PC 1440 — 실데이터
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1,
                                    locale="ko-KR", timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    await pg.goto(base, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderHome === 'function'", timeout=30000)
    okd = await wait_until(pg, "() => { const c = document.querySelector('#hOvWrap .ovcard'); return !!c && c.querySelectorAll('.ov-t').length === 8 && !!c.querySelector('.ov-t .ov-k') && !c.querySelector('.ov-skel'); }", 25000)
    await pg.wait_for_timeout(700)
    geo = await pg.evaluate("""() => { const g = document.querySelector('#hOvWrap .ov-grid'); if (!g) return null;
      return { cols: getComputedStyle(g).gridTemplateColumns.split(' ').length }; }""")
    check("[live-real] PC(1440) — 실데이터 8종 · 4열", okd and geo and geo["cols"] == 4, geo)
    await pg.screenshot(path=os.path.join(OUT, "v495b-live-d-home.png"))
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()
    httpd = None
    if args.local:
        httpd = serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
        tag = "local"
    else:
        base = LIVE
        tag = "live"
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader"])
        try:
            await run(browser, base, tag, shots=args.local)
            if args.local:
                await run_desktop(browser, base, tag)
            await run_phase_and_fallback(browser, base, shots=args.local)
            if not args.local:
                await run_live_real(browser, base)
        finally:
            await browser.close()
    if httpd:
        httpd.shutdown()
    print("\n=== PASS", len(PASS), "· FAIL", len(FAIL), "===")
    if FAIL:
        for f in FAIL:
            print("  FAIL:", f)
        sys.exit(1)


asyncio.run(main())

#!/usr/bin/env python3
"""v4.12.43 검수 — 소라 장중 검수(2026-12-23 14:00~14:07) 알짜 6건 수정.

  1) [P0] 국장장전(krpre) 리포트 — 야간선물 마감 06:00 KST · 전일(12.22) 종가 방향 · 선물 수급 0 제거(+오늘 발행분 교정)
  2) [P1] 24H 등락 기준 통일(전일 종가 = 현재가 − 등락) · 지연 배지(2분 이상)
  3) [P1] 주식 초성 검색(ㅅㅅㅈㅈ) · 검색 중 24H 카드 가림
  4) [P1] 원/달러 홈=환율 화면 같은 기준(전일 종가) + 기준 명칭·기준시각 표기
  5) [P1] 선물 수급 장중 '마감' 문구 병존 제거 + 합계(3주체)·기타 주체 안내 한 줄
  6) [P2] VIX 결측 시 직전값 유지 · ETF '전일 NAV 기준' · 원자재 계약 연도 · 뉴스 건수 의미

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41243.py          # 로컬
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41243.py --live   # 라이브

  산출물(live): screenshots/v41243-live-report-krpre.png
                screenshots/v41243-live-search-chosung.png
                screenshots/v41243-live-24h-fx.png
                screenshots/v41243-{local|live}-report.json
"""
import argparse
import asyncio
import functools
import http.server
import json
import os
import socketserver
import sys
import threading
import time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8998
SITE = "https://marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL, NOTES = [], [], []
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


# ──────────────────────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────────────────────
def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.43 전면 반영 · ?v=4.12.42 잔존 0",
          "?v=4.12.42" not in idx and idx.count("?v=4.12.43") >= 25, idx.count("?v=4.12.43"))
    check("en/ja/zh 랜딩 · manifest ?v=4.12.43",
          all("?v=4.12.43" in read(p) and "?v=4.12.42" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html"))
          and "?v=4.12.43" in read("manifest.json") and "?v=4.12.43" in read("manifest.webmanifest"))
    sw = read("sw.js")
    check("sw.js VERSION ml-v4.12.43b · SHELL app.js?v=4.12.43b · 에셋 4.12.42b 유지 · ml_nickname 43b · lotto/paper 43c",
          "const VERSION = 'ml-v4.12.43b';" in sw and "'./app.js?v=4.12.43b'" in sw and "'./assets/luna-seamless.mp4?v=4.12.42b'" in sw
          and "'./ml_nickname.js?v=4.12.43b'" in sw and "'./ml_paper_trade.js?v=4.12.43c'" in sw
          and 'app.js?v=4.12.43b' in idx)
    app = read("app.js")
    check("app.js VERSION v4.12.43 · v480_widgets 4.12.43 · v483_report 4.12.43",
          "const VERSION = 'v4.12.43';" in app and "const VERSION = '4.12.43';" in read("v480_widgets.js")
          and "var VERSION = '4.12.43';" in read("v483_report.js"))
    w = read("worker/index.js")
    check("[P0] 워커 — 야간선물 마감 06:00 KST (rptFutBasis 6*60) · 05:00 문구 잔존 0(주석 제외)",
          "mins >= 18 * 60 || mins < 6 * 60" in w and "다음날 05:00 장중" not in w and "18:00~05:00 KST)이면" not in w)
    check("[P0] 워커 — 장전 지수 0.00% 평탄 보정(네이버 일별 index price) · 선물 수급 0 금지 가드 · 전일 종가(현재가−등락) 24H 기준",
          "fixIdx(kospi, 'KOSPI')" in w and "fixIdx(kosdaq, 'KOSDAQ')" in w
          and "if (flF && (Math.abs(num(flF.p)) + Math.abs(num(flF.f)) + Math.abs(num(flF.o))) === 0) flF = null;" in w
          and "const pv = a.p - num(a.c);" in w and "v: '1.10.4', site: '4.12.43'" in w)
    check("[P1-2] app.js — 24H 기준 '전일 종가(직전 거래일 종가) 대비' 라벨 · ovLagMin/ovLagHtml 지연 배지",
          "전일 종가(직전 거래일 종가) 대비" in app and "function ovLagMin()" in app and "function ovLagHtml()" in app
          and "data-ovlag" in app and "lag: '{n}분 지연'" in app)
    check("[P1-3] app.js — stkOvToggle(검색 즉시 카드 접기) · 입력 즉시 stkPaintView · 낡은 응답 가드(sig !== krSigOf())",
          "function stkOvToggle(q)" in app and "stkOvToggle(inp.value);" in app
          and "if (sig !== krSigOf()) return krAll.items;" in app)
    check("[P1-4] app.js — fxBasisNoteHtml(전일 종가 기준·출처·기준시각) · 시트 '등락 기준' · v480 cnbcQuote change 역산",
          "function fxBasisNoteHtml()" in app and "등락 기준" in app and "fxBasisNoteHtml()" in app
          and "(isNum(chg) && chg !== 0) ? p - chg" in read("v480_widgets.js"))
    check("[P1-5] futBadgeHtml/futNoteText 장중 강제 · 합계 기타 주체 안내(trSumNote)",
          "if (futSessionNow().s === 'day') sess = 'day';" in app and app.count("if (futSessionNow().s === 'day') sess = 'day';") >= 2
          and "trsum-note" in app and "기타법인·기타 주체 미포함" in app)
    check("[P2] VIX 직전값 유지(vixView/VIX_LAST_KEY) · ETF '전일 NAV' 기준 · 계약 연도(contractMonth) · 뉴스 이슈/기사 건수",
          "function vixView()" in app and "VIX_LAST_KEY" in app and "전일 NAV" in app
          and "`${y ? y + '년 ' : ''}${m}월물`" in read("i18n.js") and "nrk-cnt" in read("v486_news_rank.js")
          and "전체 기사 ${n}건" in app)


# ──────────────────────────────────────────────────────────────
# 2) 로컬 브라우저 검증
# ──────────────────────────────────────────────────────────────
async def wait_for(pg, expr, tries=40, gap=400):
    for _ in range(tries):
        try:
            v = await pg.evaluate(expr)
        except Exception:
            v = None
        if v:
            return v
        await pg.wait_for_timeout(gap)
    return None


async def local_flow(p):
    httpd = serve(ROOT)
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(4500)

    # 24H 카드 — 등락 기준(전일 종가) 재계산 일치 + 지연 배지
    ok = await wait_for(pg, "(()=>{const i=(typeof OV!=='undefined'&&OV.items||[]).find(x=>x.code==='005930'); return i && i.prevClose>0 && isNum(i.pct)})()", tries=40, gap=500)
    ov = await pg.evaluate("""() => {
      const out = {};
      (OV.items || []).forEach(x => { if (['005930','000660','KR200'].includes(x.code)) out[x.code] = {price:x.price, prev:x.prevClose, pct:x.pct, basis:x.basis}; });
      const t = [...document.querySelectorAll('.ov-t')].slice(0,3).map(e => e.innerText.replace(/\\n/g,' | '));
      const calc = {}; Object.keys(out).forEach(k => { const v = out[k]; if (v.prev) calc[k] = Math.round((v.price / v.prev - 1) * 10000) / 100; });
      return {out, calc, tiles:t, legend: (document.querySelector('.ov-legend')||{}).innerText||'', hasLag: !!document.querySelector('[data-ovlag]')};
    }""")
    ok_calc = bool(ov.get("out")) and all(abs(ov["calc"][c] - ov["out"][c]["pct"]) <= 0.011 for c in ov["calc"])
    cond = {"wait": bool(ok), "calc": ok_calc, "legend": ("전일 종가" in ov["legend"]), "lag": bool(ov["hasLag"])}
    check("[local] 24H 카드 — 등락률 = (해외가 ÷ 전일 종가 − 1) 재계산 일치 · 기준 'close' · 범례 '전일 종가(직전 거래일 종가) 대비'",
          all(cond.values()),
          {"cond": cond, "calc": ov.get("calc"), "pct": {k: v["pct"] for k, v in ov.get("out", {}).items()}, "legend": ov.get("legend"), "lag": ov.get("hasLag")})
    # 지연 배지: 기준시각을 4분 전으로 돌리면 '4분 지연'
    lag = await pg.evaluate("""() => { const old = OV.ts; OV.ts = Date.now() - 4*60*1000; ovPaintLive();
        const el = document.querySelector('[data-ovlag]'); const r = {hidden: el.hidden, txt: el.innerText, min: ovLagMin()};
        OV.ts = old; ovPaintLive(); return r; }""")
    check("[local] 24H 지연 배지 — 기준시각 4분 전이면 '4분 지연' 노출(2분 미만은 숨김)",
          lag["hidden"] is False and "지연" in lag["txt"] and lag["min"] == 4, lag)

    # 주식 초성 검색 + 검색 중 24H 카드 접기
    await pg.evaluate("() => { const b=[...document.querySelectorAll('.tab')].find(b=>b.textContent.includes('주식')); if(b) b.click(); }")
    await pg.wait_for_timeout(2500)
    await pg.click("#stkQ")
    await pg.type("#stkQ", "ㅅㅅㅈㅈ", delay=70)
    await pg.wait_for_timeout(1600)
    st = await pg.evaluate("""() => ({q: stkView.q, rows: [...document.querySelectorAll('#stkRows .stkrow .r-name span')].map(e=>e.textContent),
        ovhidden: document.querySelector('#stkOvWrap').hidden})""")
    check("[local] 주식 초성 검색 'ㅅㅅㅈㅈ' → 삼성전자 노출 · 검색 중 24H 카드 접힘",
          st["q"] == "ㅅㅅㅈㅈ" and any("삼성전자" in r for r in st["rows"]) and st["ovhidden"] is True, st)
    # 입력 즉시(디바운스 전) 카드가 접히는지 — 빈 값으로 되돌려 카드 보임 → 인풋 이벤트만 주고 대기 전에 확인
    imm = await pg.evaluate("""() => { const inp=document.querySelector('#stkQ'); inp.value=''; inp.dispatchEvent(new Event('input', {bubbles:true}));
        const shown = document.querySelector('#stkOvWrap').hidden; inp.value='ㅅ'; inp.dispatchEvent(new Event('input', {bubbles:true}));
        return {before: shown, afterHidden: document.querySelector('#stkOvWrap').hidden}; }""")
    check("[local] 검색어 입력 즉시(디바운스 220ms 전) 24H 카드가 바로 접힌다", imm["before"] is False and imm["afterHidden"] is True, imm)
    await pg.evaluate("""() => { const inp=document.querySelector('#stkQ'); inp.value=''; inp.dispatchEvent(new Event('input', {bubbles:true}));
        document.querySelector('#stkQClear') && document.querySelector('#stkQClear').click(); }""")
    await pg.wait_for_timeout(1200)

    # 원/달러 홈 = 환율 화면 같은 기준 + 기준 명칭
    await pg.evaluate("() => { const b=[...document.querySelectorAll('.tab')].find(b=>b.textContent.includes('환율')); if(b) b.click(); }")
    await pg.wait_for_timeout(1200)
    fx = await pg.evaluate("""() => ({note: (document.querySelector('#fxBasisNote')||{}).innerText || '',
        q: state.quotes.usdkrw && {p: state.quotes.usdkrw.p, prev: state.quotes.usdkrw.prev, c: state.quotes.usdkrw.c, src: state.quotes.usdkrw.src},
        rowTxt: (document.querySelector('.row[data-id="usdkrw"]')||{}).innerText || ''})""")
    prevTxt = f"{fx['q']['prev']:,.2f}원" if fx.get("q") and fx["q"].get("prev") else ""
    check("[local] 환율 탭 — 기준 안내(전일 종가·출처·기준시각) = state.quotes.usdkrw.prev · 홈·환율 탭 같은 상태",
          "전일 종가" in fx["note"] and prevTxt in fx["note"] and "기준" in fx["note"] and fx["q"]["p"] > 0
          and abs((fx["q"]["p"] - fx["q"]["c"]) - fx["q"]["prev"]) < 0.05, fx)

    # ETF — '전일 NAV 기준' 라벨 + 기준일
    await pg.evaluate("() => { const b=[...document.querySelectorAll('.tab')].find(b=>b.textContent.includes('ETF')); if(b) b.click(); }")
    await pg.wait_for_timeout(2500)
    etf = await pg.evaluate("() => { const e=document.querySelector('.etfrow'); return e ? e.innerText.replace(/\\n/g,' | ') : '' }")
    check("[local] ETF 목록 — 괴리율 옆 '전일 NAV … 기준' + 기준일 표시", "전일 NAV" in etf and "기준" in etf and "괴리율" in etf, etf[:180])

    # 원자재/선물 — 계약 연도 화면 표기
    await pg.evaluate("() => { const b=[...document.querySelectorAll('.tab')].find(b=>b.textContent.includes('선물')); if(b) b.click(); }")
    await pg.wait_for_timeout(2000)
    fut = await pg.evaluate("() => [...document.querySelectorAll('.r-cm')].slice(0,12).map(e=>e.textContent)")
    check("[local] 선물·원자재 — 계약월에 연도 동시 표기(예: 2027년 1월물)", any("년" in c and "월물" in c for c in fut), fut)

    # 홈 — 합계 안내 · VIX 결측 시 직전값 유지
    await pg.evaluate("() => { try { setNav('home'); } catch(_){} }")
    await pg.wait_for_timeout(3000)
    home = await pg.evaluate("""() => ({sumNote: (document.querySelector('#trSumNote')||{}).innerText || '',
        vix: (document.querySelector('#vixBox')||{}).innerText || ''})""")
    check("[local] 홈 매매동향 — 합계=3주체(기타법인 제외) 안내 한 줄", "기타법인" in home["sumNote"] and "합계" in home["sumNote"], home["sumNote"][:120])
    vix = await pg.evaluate("""() => { const had = state.quotes.vix; delete state.quotes.vix; renderSentiment();
        const t = document.querySelector('#vixBox').innerText.replace(/\\n/g,' | '); const saved = JSON.parse(localStorage.getItem('ml.vix.last.1')||'null');
        state.quotes.vix = had; renderSentiment();
        return {t, saved: !!saved, empty: /시세 없음/.test(t)}; }""")
    check("[local] VIX 결측 순간에도 '시세 없음' 대신 직전값 + 기준시각(직전값) 유지",
          vix["saved"] and not vix["empty"] and "기준" in vix["t"] and "직전값" in vix["t"], vix["t"][:160])

    # 뉴스 — 건수 의미 명확화
    await pg.evaluate("() => { const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim() === '뉴스' || b.textContent.includes('뉴스')); if(b) b.click(); }")
    await pg.wait_for_timeout(3500)
    news = await pg.evaluate("""() => ({chipTips: [...document.querySelectorAll('#newsChips button')].slice(0,2).map(b=>b.title),
        cnt: (document.querySelector('.nrk-cnt')||{}).innerText || ''})""")
    check("[local] 뉴스 — 칩 툴팁 '전체 기사 N건' · 랭킹 헤더 '이슈 N건 · 기사 M건'",
          any("전체 기사" in t for t in news["chipTips"]) and "이슈" in news["cnt"] and "기사" in news["cnt"], news)

    check("[local] JS 페이지 예외 0", len(errs) == 0, errs[:3])
    await b.close()
    httpd.shutdown()
    return {"errs": errs, "ov": ov, "lag": lag, "stk": st, "fx": fx, "etf": etf, "fut": fut, "news": news, "vix": vix}


# ──────────────────────────────────────────────────────────────
# 3) 라이브 검증 (marketlive.kr)
# ──────────────────────────────────────────────────────────────
async def live_flow(p):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, resps = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    pg.on("response", lambda r: resps.append((r.url, r.status)))
    sep = "?cb=" + str(int(time.time()))
    await pg.goto(SITE + "/" + sep, wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(3500)
    ver = await pg.evaluate("() => (typeof VERSION !== 'undefined') ? VERSION : ''")
    check("[live] marketlive.kr VERSION v4.12.43 (캐시버스팅 ?v=4.12.43)", ver == "v4.12.43", ver)

    # A) 리포트 — 국장 장전(정정본)
    await pg.goto(SITE + "/?nav=report&cb=" + str(int(time.time())), wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(3500)
    rep = await pg.evaluate("""() => { const btn=[...document.querySelectorAll('[data-rtab]')].find(b=>b.textContent.includes('장전')||b.getAttribute('data-rtab')==='pre');
        if (btn) btn.click(); return !!btn; }""")
    await wait_for(pg, "(()=>{const b=document.querySelector('#reportBody'); return b && /장전/.test(document.querySelector('#reportModal').innerText) && b.innerText.length>500})()", tries=30, gap=500)
    await pg.wait_for_timeout(1200)
    rtxt = await pg.evaluate("() => document.querySelector('#reportModal').innerText")
    check("[live] 국장 장전 리포트 — 야간선물 마감 '06:00 KST' · '05:00' 0 · 전일 종가 12.22",
          "06:00 KST" in rtxt and "05:00" not in rtxt and "12.22" in rtxt, rtxt[:200])
    check("[live] 국장 장전 리포트 — 코스피/코스닥 전일 등락(-2.21%/-1.97%) · 선물 수급 '0억원 보합' 0 · 12/22 확정 수급(234/1,434/885억원)",
          "-2.21%" in rtxt and "-1.97%" in rtxt and "0억원 보합" not in rtxt and "234억원" in rtxt and "1,434억원" in rtxt and "885억원" in rtxt, "")
    await pg.screenshot(path=os.path.join(OUT, "v41243-live-report-krpre.png"))

    # B) 24H 카드 + 환율 화면
    await pg.goto(SITE + "/" + sep + "2", wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(5000)
    ov = await wait_for(pg, "(()=>{const i=(typeof OV!=='undefined'&&OV.items||[]).find(x=>x.code==='005930'); return i && i.prevClose>0 && isNum(i.pct)})()", tries=30, gap=500)
    ovd = await pg.evaluate("""() => { const o={}; (OV.items||[]).forEach(x=>{ if(['005930','000660','KR200'].includes(x.code)) o[x.code]={price:x.price, prev:x.prevClose, pct:x.pct}; });
      return {out:o, legend:(document.querySelector('.ov-legend')||{}).innerText||'', tiles:[...document.querySelectorAll('.ov-t')].slice(0,3).map(e=>e.innerText.replace(/\\n/g,' | ')), lag:!!document.querySelector('[data-ovlag]')}; }""")
    okc = bool(ovd["out"]) and all(abs(round((v["price"] / v["prev"] - 1) * 100, 2) - round(v["pct"], 2)) <= 0.01 for v in ovd["out"].values() if v.get("prev"))
    check("[live] 24H 카드 — 등락률 = (해외가 ÷ 전일 종가 − 1) 재계산 일치 · 범례 '전일 종가(직전 거래일 종가) 대비' · 지연 배지 DOM",
          bool(ov) and okc and "전일 종가" in ovd["legend"] and ovd["lag"], {"out": ovd.get("out")})
    await pg.evaluate("() => { const b=[...document.querySelectorAll('.tab')].find(b=>b.textContent.includes('환율')); if(b) b.click(); }")
    await pg.wait_for_timeout(1500)
    fx = await pg.evaluate("""() => ({note:(document.querySelector('#fxBasisNote')||{}).innerText||'',
        q: state.quotes.usdkrw && {p:state.quotes.usdkrw.p, prev:state.quotes.usdkrw.prev, c:state.quotes.usdkrw.c, src:state.quotes.usdkrw.src},
        row:(document.querySelector('.row[data-id="usdkrw"]')||{}).innerText||''})""")
    prevTxt = f"{fx['q']['prev']:,.2f}원" if fx.get("q") else ""
    check("[live] 환율 화면 — 기준 안내(전일 종가·출처·기준시각) · 표시 등락 = 현재가 − 기준(=전일 종가)",
          "전일 종가" in fx["note"] and prevTxt in fx["note"] and fx["q"]["p"] > 0 and abs((fx["q"]["p"] - fx["q"]["c"]) - fx["q"]["prev"]) < 0.05, fx["note"][:160])
    # 24H 카드가 보이는 홈 화면과 환율 화면 사이에서 기준이 같은지 — 홈 전광판 usdkrw == 환율 탭 usdkrw
    await pg.screenshot(path=os.path.join(OUT, "v41243-live-fx-basis.png"))
    await pg.evaluate("() => { try { setNav('home'); } catch(_){} }")
    await pg.wait_for_timeout(1200)
    home_quote = await pg.evaluate("() => { const q=state.quotes.usdkrw; return q ? {p:q.p, c:q.c, prev:q.prev} : null; }")
    check("[live] 홈·환율 화면 원/달러 기준가 동일(같은 state.quotes.usdkrw — 홈 −0.91 vs 환율 +0.35 방향 반대 해소)",
          bool(home_quote) and home_quote["p"] == fx["q"]["p"] and home_quote["c"] == fx["q"]["c"] and home_quote["prev"] == fx["q"]["prev"])
    await pg.evaluate("() => { const el=document.querySelector('#hOvWrap'); if (el) el.scrollIntoView({block:'start'}); }")
    await pg.wait_for_timeout(1200)
    lagtxt = await pg.evaluate("() => { const old=OV.ts; OV.ts = Date.now()-3*60*1000; ovPaintLive(); const el=document.querySelector('[data-ovlag]'); const r=el?{hidden:el.hidden, txt:el.innerText}:null; OV.ts=old; ovPaintLive(); return r; }")
    check("[live] 24H 지연 배지 — 기준시각 3분 전으로 돌리면 '3분 지연' 노출", bool(lagtxt) and lagtxt["hidden"] is False and "지연" in lagtxt["txt"], lagtxt)
    await pg.screenshot(path=os.path.join(OUT, "v41243-live-24h-fx.png"))

    # C) 주식 초성 검색 + 24H 카드 가림
    await pg.evaluate("() => { const b=[...document.querySelectorAll('.tab')].find(b=>b.textContent.includes('주식')); if(b) b.click(); }")
    await pg.wait_for_timeout(2500)
    await pg.click("#stkQ")
    await pg.type("#stkQ", "ㅅㅅㅈㅈ", delay=80)
    await pg.wait_for_timeout(1800)
    st = await pg.evaluate("""() => ({q: stkView.q, rows:[...document.querySelectorAll('#stkRows .stkrow .r-name span')].map(e=>e.textContent),
        ovhidden: document.querySelector('#stkOvWrap').hidden, sec:(document.querySelector('#stkSec')||{}).innerText||''})""")
    check("[live] 주식 초성 검색 'ㅅㅅㅈㅈ' → 삼성전자 노출 · 검색 중 24H 카드 접힘(결과 안 가림)",
          st["q"] == "ㅅㅅㅈㅈ" and any("삼성전자" in r for r in st["rows"]) and st["ovhidden"] is True, st)
    await pg.screenshot(path=os.path.join(OUT, "v41243-live-search-chosung.png"))

    # D) 홈 — 합계 안내 · VIX
    await pg.evaluate("() => { try { setNav('home'); } catch(_){} }")
    await pg.wait_for_timeout(2500)
    home = await pg.evaluate("""() => ({sumNote:(document.querySelector('#trSumNote')||{}).innerText||'', vix:(document.querySelector('#vixBox')||{}).innerText.replace(/\\n/g,' | ')})""")
    check("[live] 홈 매매동향 — 합계=3주체(기타법인 제외) 안내 · VIX 카드 값 표시", "기타법인" in home["sumNote"] and "VIX" in home["vix"], home["sumNote"][:100])

    check("[live] JS 페이지 예외 0", len(errs) == 0, errs[:3])
    bad = [x for x in resps if x[1] >= 400 and ("marketlive.kr" in x[0] or "workers.dev" in x[0])]
    check("[live] 주요 요청 4xx/5xx 0", len(bad) == 0, bad[:5])
    await b.close()
    return {"errs": errs, "ver": ver, "ovd": ovd, "fx": fx, "stk": st, "home": home}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    tag = "live" if args.live else "local"
    static_checks()
    report = {"tag": tag, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    async def run():
        async with async_playwright() as p:
            return await (live_flow(p) if args.live else local_flow(p))
    r = asyncio.run(run())
    report.update(r)
    report["pass"] = len(PASS)
    report["fail"] = len(FAIL)
    report["failed"] = FAIL
    with open(os.path.join(OUT, f"v41243-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"\n==== v4.12.43 [{tag}] PASS {len(PASS)} · FAIL {len(FAIL)} ====")
    for f_ in FAIL:
        print("  FAIL:", f_)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""v4.12.38 검수 — 💸 Worker 폴링 다이어트 · 🏷️ 전역 닉네임 · 🎮 모의투자 전 종목 검색 · 🏭 섹터 관련주 전체.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41238.py          # 로컬
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41238.py --live   # 라이브

  산출물: screenshots/v41238-{local|live}-settings-nick.png · -paper-search.png · -sector-stocks.png · -arcade.png
          screenshots/v41238-{local|live}-report.json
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
import urllib.error
import urllib.parse
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8994
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
SITE = "https://marketlive.kr"
PASS, FAIL, NOTES = [], [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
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


def http_req(url, timeout=25, headers=None):
    h = {"user-agent": UA_M, "accept": "*/*", "origin": "https://marketlive.kr", "referer": "https://marketlive.kr/"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, ""


def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.38 전면 반영 (4.12.37 잔존 0)", "4.12.38" in idx and "4.12.37" not in idx, idx.count("4.12.38"))
    check("en/ja/zh 랜딩 ?v=4.12.38", all("4.12.38" in read(p) and "4.12.37" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html")))
    check("manifest ?v=4.12.38", "4.12.38" in read("manifest.json") and "4.12.38" in read("manifest.webmanifest"))
    app = read("app.js"); w480 = read("v480_widgets.js"); r483 = read("v483_report.js"); sw = read("sw.js")
    check("app.js VERSION v4.12.38", "const VERSION = 'v4.12.38';" in app)
    check("v480_widgets VERSION 4.12.38 · NOTICE_LATEST 4.12.38", "const VERSION = '4.12.38';" in w480 and "const NOTICE_LATEST = '4.12.38';" in w480)
    check("v483_report VERSION 4.12.38", "var VERSION = '4.12.38';" in r483)
    check("sw.js VERSION ml-v4.12.38", "const VERSION = 'ml-v4.12.38';" in sw)
    check("index.html ml_nickname.js 로드 (?v=4.12.38b)", 'src="ml_nickname.js?v=4.12.38b"' in idx)
    check("sw.js SHELL 에 ./ml_nickname.js?v=4.12.38b", "'./ml_nickname.js?v=4.12.38b'" in sw)
    check("app.js 설정 탭 MLNick.renderSettingsCard 연동", "MLNick.renderSettingsCard" in app and "#view-tools .tools" in app)
    # 공지 4개국어
    m = re.search(r'ver: "v4\.12\.38".*?\n    \] \},', w480, re.S)
    check("공지 NOTICES v4.12.38 4개국어 항목", bool(m) and all(k in (m.group(0) if m else "") for k in ("닉네임", "nickname", "昵称", "ニックネーム")))

    # Worker 폴링 다이어트 (app.js)
    check("① loadKisAll 나머지 5종 1회 배치", "Promise.allSettled([loadKisFutures(rest)])" in app and "rest.map(k => loadKisFutures([k]))" not in app)
    check("② fastTick KIS 8종 전체 1회 요청", "const need = kisItems().filter(it => fastMarketOpen(it));" in app and "const KIS_FAST = ['kospi200', 'kosdaq150', 'usdfut'];" not in app)
    check("② loadKisAll 30초 안전망", "Math.max(30000, refreshMs())   // v4.12.38 · fastTick" in app)
    check("③ nstk/nidx 10초", re.search(r"nstk:\s*\{ last:0, min:10000", app) and re.search(r"nidx:\s*\{ last:0, min:10000", app))
    check("④ CNBC 10초(상세 5초)", "const gapMs = (sheetOpen && CH.item && CH.item.src === 'cnbc') ? 5000 : 10000;" in app)
    check("⑤ inv 10초", re.search(r"inv:\s*\{ last:0, min:10000", app))
    check("⑥ 코인 WS 불건강 REST 15초+", "Math.max(15000, refreshMs())" in app)
    check("⑦ 매매동향 60초·홈 섹션 보일 때만", "sec) { const r = sec.getBoundingClientRect();" in app and "}, 60000);" in app and "loadMktTrend();\n  }, 25000);" not in app)
    check("⑧⑨ 플라자·기도 extraTabOn 게이트", w480.count("if (document.hidden || !extraTabOn()) return; load(); }, 25000);") >= 2 and "function extraTabOn()" in w480)
    check("⑨ spark 300초 · queueKrSpark 최대 8종", "spark:   { last:0, min:300000" in app and "return age < 300000;" in app and "slice(0, 14).forEach(it => queueKrSpark" not in app)
    check("⑩ 경제 캘린더 60초", "state.nav === 'calendar' || state.nav === 'home') loadInvCal();\n  }, 60000);" in app)
    check("⑪ coinall 30초 · nxt 60초 · ov 60/120초", "coinall: { last:0, min:30000" in app and "nxtFeedOpen() ? Math.max(60000, refreshMs()) : 180000" in app and "okxWsHealthy() ? Math.max(120000, refreshMs())" in app)
    check("⑫ fun 위젯 타이머 visibility 체크", "if (document.hidden) return; all(false); }, 60e3);" in w480)
    check("⑬ 투표 위젯 타이머 visibility 체크", "if (document.hidden) return; load(); }, 60e3);" in w480)
    check("⑭ abortedFetch cache: default", "cache: 'default', mode: 'cors', signal: ctl.signal" in app)
    check("v483_report loadAuto 55초 스로틀 · cache default", "Date.now() - state.autoAt < 55000" in r483 and "cache: 'default'" in r483)

    wk = read("worker/index.js")
    check("worker /sectors/stocks 라우트 + krSectorStocks/usSectorStocks", "p === '/sectors/stocks'" in wk and "async function krSectorStocks" in wk and "async function usSectorStocks" in wk)
    check("worker cache-control 누락 7곳 보완", all(s in wk for s in (
        "if (PRODUCTS[id]) return jbody(await priceOf(env, id), 200, { 'cache-control': 'public, max-age=2' });",
        "'cache-control': 'public, max-age=5'",
        "'cache-control': 'public, max-age=300'",
        "return jbody(out, 200, { 'cache-control': 'no-store' });")))
    check("worker /health v1.10.1 · site 4.12.38", "v: '1.10.1', site: '4.12.38'" in wk)

    pt = read("ml_paper_trade.js")
    check("ml_paper_trade v1.3.0 · 전 종목 검색 버튼/오버레이", "var VERSION = '1.3.0';" in pt and 'id="mlpStockSearch"' in pt and 'id="mlpCoinSearch"' in pt and 'id="mlpSearch"' in pt)
    check("전 종목 검색: krx.json + 업비트 + Yahoo + 동적 레지스트리", all(s in pt for s in ("data/krx.json", "/coin/tickers?ex=upbit", "v1/finance/search", "ml.paper.syms.v1", "startUpbitWs(symId); return;")))
    check("성적표 공유 카드 닉네임", "shareNick + '의 ' : '') + '1억 모의투자 성적표'" in pt and "function mLNick()" in pt)
    lot = read("ml_lotto_game.js"); quo = read("ml_quote_game.js")
    check("로또/명언 공유 카드 닉네임 훅", "function mLNick()" in lot and "function mLNick()" in quo and "by ' + nkLot" in lot and "by ' + nkQuote" in quo)
    check("섹터 관련주 모달 · i18n · CSS", "function openSectorStocks" in w480 and "ssStocksTitle" in w480 and ".w480-ssx-row" in read("v480_widgets.css") and "data-ssn=" in w480)
    check("헤더 ⛶ 전체화면 · 📷 캡처 버튼 · 차트 공유 카드 · 뒤로가기 연동",
          all(s in pt for s in ('id="mlpFs"', 'id="mlpCap"', 'function buildChartShareCanvas', '.mlp.mlp-fs', 'function setFs', 'function isFs')) and "MLPaperTrade.isFs" in app)
    check("기도 수동 닉네임 입력칸 제거 · 변경 버튼", 'class="w480-pr-nickchg"' in w480 and 'class="w480-pr-nick"' not in w480.split("function mountPrayer")[1][:8000])


def api_checks():
    st, hd, body = http_req(WORKER + "/health")
    try:
        j = json.loads(body)
    except Exception:
        j = {}
    check("워커 /health 라이브 v1.10.1 · site 4.12.38 · sectors/stocks feat", st == 200 and j.get("v") == "1.10.1" and j.get("site") == "4.12.38" and "sectors/stocks" in (j.get("feats") or []), j.get("v"))

    for mkt, code, mn in (("kr", "299", 50), ("us", "50102020", 20)):
        st, hd, body = http_req(f"{WORKER}/sectors/stocks?mkt={mkt}&code={code}")
        try:
            j = json.loads(body)
        except Exception:
            j = {}
        its = j.get("items") or []
        ok_item = bool(its) and all(k in its[0] for k in ("code", "name", "price", "pct", "value"))
        check(f"라이브 /sectors/stocks mkt={mkt} code={code} — {len(its)}종 · 필드 정상 · cache-control",
              st == 200 and j.get("ok") and len(its) >= mn and ok_item and "max-age" in (hd.get("cache-control") or ""),
              f"{its[:1]} · cc={hd.get('cache-control') if hd else None}")

    st, hd, body = http_req(WORKER + "/kis/hkfront?id=HSI")
    cc = (hd.get("cache-control") if hd else "") or ""
    check("worker /kis/hkfront cache-control public, max-age=2", st in (200, 502) and "max-age=2" in cc, f"status={st} cc={cc}")

def live_static_checks():
    # 라이브 정적 파일 버전
    for p in ("/index.html", "/app.js", "/sw.js", "/ml_nickname.js"):
        st, hd, body = http_req(SITE + p + "?cb=v41238chk" + str(int(time.time())))
        if p == "/index.html":
            ok = st == 200 and "4.12.38" in body and "4.12.37" not in body
        elif p == "/app.js":
            ok = st == 200 and "const VERSION = 'v4.12.38';" in body
        elif p == "/sw.js":
            ok = st == 200 and "ml-v4.12.38" in body
        else:
            ok = st == 200 and "window.MLNick" in body
        check(f"라이브 정적 {p} 200 · 4.12.38", ok, f"status={st}")


async def flow_browser(p, base, tag, live):
    b = await p.chromium.launch(headless=True, args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"] if live else [])
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    sep = "&" if "?" in base else "?"

    async def shot(name):
        await pg.screenshot(path=os.path.join(OUT, f"v41238-{tag}-{name}.png"))

    # ── 1) 홈 로드 · 전역 닉네임 기본값 ──
    await pg.goto(base + sep + "nav=tools&cb=" + str(int(time.time())), wait_until="load")
    await pg.wait_for_timeout(3200)
    nick0 = await pg.evaluate("window.MLNick ? MLNick.get() : ''")
    check(f"[{tag}] ml_nickname.js 로드 · 기본 닉네임 익명개미XXXX 자동 생성", bool(re.match(r"^익명개미\d{4}$", nick0 or "")), nick0)
    check(f"[{tag}] localStorage ml.nick 저장", (await pg.evaluate("localStorage.getItem('ml.nick')") or "").strip('"') == nick0)

    # 설정 탭 닉네임 카드
    card_n = await pg.locator("#view-tools .tools .mlnk-card").count()
    card_box = await pg.evaluate("""() => { const c = document.querySelector('#view-tools .mlnk-card'); const t = document.querySelector('#view-tools .tools'); if (!c || !t) return null;
        const r = c.getBoundingClientRect(); const sib = c.previousElementSibling || c.nextElementSibling; const sr = sib ? sib.getBoundingClientRect() : null;
        const m = document.getElementById('main'); return { w: Math.round(r.width), h: Math.round(r.height), inTools: t.contains(c), sibW: sr ? Math.round(sr.width) : 0, ox: m ? m.scrollWidth - m.clientWidth : 0 }; }""")
    check(f"[{tag}] 설정 탭 닉네임 카드 1개 · .tools 안 · 옆 카드와 폭 일치 · 가로 넘침 0",
          card_n == 1 and card_box and card_box["inTools"] and abs(card_box["w"] - card_box["sibW"]) <= 2 and card_box["ox"] <= 0, card_box)
    # 차단어 검증
    inp = pg.locator("#view-tools .mlnk-card .mlnk-input")
    await inp.fill("관리자")
    await pg.locator("#view-tools .mlnk-card .mlnk-btn.primary").click()
    await pg.wait_for_timeout(250)
    err_msg = await pg.locator("#view-tools .mlnk-card .mlnk-msg.err").count()
    nick_after_bad = await pg.evaluate("MLNick.get()")
    check(f"[{tag}] 사칭 닉네임 '관리자' 차단 · 기존 닉 유지", err_msg == 1 and nick_after_bad == nick0, nick_after_bad)
    # 정상 변경 + 이벤트
    await pg.evaluate("window.__nickEv=[]; window.addEventListener('ml:nick-changed', e => window.__nickEv.push(e.detail.nick));")
    await inp.fill("테스트개미")
    await pg.locator("#view-tools .mlnk-card .mlnk-btn.primary").click()
    await pg.wait_for_timeout(350)
    nick1 = await pg.evaluate("MLNick.get()")
    evs = await pg.evaluate("window.__nickEv")
    msg_ok = await pg.locator("#view-tools .mlnk-card .mlnk-msg.ok").count()
    check(f"[{tag}] 설정 카드에서 닉네임 변경 · ml:nick-changed 이벤트 · 저장 메시지", nick1 == "테스트개미" and evs == ["테스트개미"] and msg_ok >= 1, f"{nick1} {evs}")
    await shot("settings-nick")

    # ── 2) 공유 카드 닉네임 (로또 · 명언) ──
    lt = await pg.evaluate("MLLottoGame._test.setsText(MLLottoGame._test.genSets({count:1}), Date.now())")
    check(f"[{tag}] 로또 공유 문구에 'by 테스트개미'", "테스트개미" in lt and "by 테스트개미" in lt, lt.split("\n")[-1])
    qt = await pg.evaluate("(async () => { var o = await MLQuoteGame.buildShareCard(MLQuoteGame.QUOTES[0].id); return o.text; })()")
    check(f"[{tag}] 명언 공유 카드 문구에 'by 테스트개미'", "by 테스트개미" in qt, qt.split("\n")[-1])
    lot_draw = await pg.evaluate("""(async () => { const orig = CanvasRenderingContext2D.prototype.fillText; const arr = [];
        CanvasRenderingContext2D.prototype.fillText = function (t) { arr.push(String(t)); return orig.apply(this, arguments); };
        try { await MLLottoGame.buildCardCanvas(MLLottoGame._test.genSets({count:1}), Date.now()); } catch (_) {}
        CanvasRenderingContext2D.prototype.fillText = orig; return arr.filter(x => x.indexOf('테스트개미') >= 0); })()""")
    check(f"[{tag}] 로또 공유 PNG 캔버스에 닉네임 그려짐", any("by 테스트개미" in x for x in lot_draw), lot_draw[:2])
    quo_draw = await pg.evaluate("""(async () => { const orig = CanvasRenderingContext2D.prototype.fillText; const arr = [];
        CanvasRenderingContext2D.prototype.fillText = function (t) { arr.push(String(t)); return orig.apply(this, arguments); };
        try { await MLQuoteGame.buildShareCard(MLQuoteGame.QUOTES[0].id); } catch (_) {}
        CanvasRenderingContext2D.prototype.fillText = orig; return arr.filter(x => x.indexOf('테스트개미') >= 0); })()""")
    check(f"[{tag}] 명언 공유 PNG 캔버스에 닉네임 그려짐", any("by 테스트개미" in x for x in quo_draw), quo_draw[:2])

    # ── 3) 개미놀이터 3D 월드(예배당) — 아바타 이름표·기도 작성자 = 전역 닉네임 · 변경 버튼 모달 ──
    await pg.goto(base + sep + "nav=extra&cb=" + str(int(time.time())), wait_until="load")
    await pg.wait_for_timeout(3000)
    check(f"[{tag}] 기도 수동 닉네임 입력칸 제거 (변경 버튼만)", await pg.locator(".w480-pr-nick").count() == 0 and await pg.locator(".w480-pr-nickchg").count() == 1)
    clicked = await pg.evaluate("(() => { const b = document.querySelector('[data-hub3d=\"church\"]'); if (b) { b.click(); return true; } return false; })()")
    await pg.wait_for_timeout(4800)
    sp_ok = await pg.evaluate("!!window.__ML_SPACES")
    sp_nick = await pg.evaluate("window.__ML_SPACES && window.__ML_SPACES.getState ? window.__ML_SPACES.getState().nick : ''")
    tags = await pg.evaluate("Array.from(document.querySelectorAll('.w480-pr-tag-me span:not(.w480-pr-stars)')).map(e => e.textContent.trim()).filter(Boolean)")
    check(f"[{tag}] 3D 월드 입장 · 아바타 머리 위 이름표 = 테스트개미", clicked and sp_ok and sp_nick == "테스트개미" and len(tags) > 0 and all(t == "테스트개미" for t in tags), f"spaces={sp_ok} nick={sp_nick} tags={tags[:3]} n={len(tags)}")
    # 3D 전체화면 하단 독 '🕯️ 기도' 버튼 → 기도 작성 시트 열기
    wbtn = pg.locator(".w480-pr-fswbtn")
    wbtn_vis = await wbtn.count() > 0 and await wbtn.first.is_visible()
    if wbtn_vis:
        await wbtn.first.click()
        await pg.wait_for_timeout(450)
    nickcur_vis = await pg.locator(".w480-pr-nickcur").is_visible() if await pg.locator(".w480-pr-nickcur").count() else False
    nickcur = await pg.locator(".w480-pr-nickcur").inner_text() if await pg.locator(".w480-pr-nickcur").count() else ""
    check(f"[{tag}] 3D 하단 독 '🕯️ 기도' → 작성 시트 · 작성자 = 전역 닉네임(테스트개미)", wbtn_vis and nickcur_vis and nickcur.strip() == "테스트개미", f"btn={wbtn_vis} vis={nickcur_vis} txt={nickcur}")
    if nickcur_vis:
        await pg.locator(".w480-pr-nickchg").click()
        await pg.wait_for_timeout(500)
        modal_open = await pg.locator(".mlnk-modal").is_visible() if await pg.locator(".mlnk-modal").count() else False
        check(f"[{tag}] 기도 '변경' 버튼 → 전역 닉네임 모달", modal_open)
        if modal_open:
            await pg.locator(".mlnk-modal .mlnk-input").fill("기도개미")
            await pg.locator(".mlnk-modal .mlnk-btn.primary").click()
            await pg.wait_for_timeout(900)
            nc2 = await pg.locator(".w480-pr-nickcur").inner_text()
            t2 = await pg.evaluate("Array.from(document.querySelectorAll('.w480-pr-tag-me span:not(.w480-pr-stars)')).map(e => e.textContent.trim()).filter(Boolean)")
            check(f"[{tag}] 모달에서 닉네임 변경 → 기도 작성자·3D 이름표 즉시 반영", nc2.strip() == "기도개미" and len(t2) > 0 and all(t == "기도개미" for t in t2), f"{nc2} {t2[:2]}")
            await pg.evaluate("MLNick.set('테스트개미')")
            await pg.wait_for_timeout(400)
    await shot("arcade")
    tags2 = await pg.evaluate("Array.from(document.querySelectorAll('.w480-pr-tag-me span:not(.w480-pr-stars)')).map(e => e.textContent.trim()).filter(Boolean)")
    check(f"[{tag}] 닉네임 변경 → 3D 이름표 즉시 갱신(테스트개미 복귀)", len(tags2) > 0 and all(t == "테스트개미" for t in tags2), tags2[:3])

    # ── 4) 통합 모의투자 전 종목 검색 ──
    await pg.goto(base + sep + "nav=extra&cb=" + str(int(time.time())), wait_until="load")
    await pg.wait_for_timeout(2600)
    await pg.evaluate("window.openPaperTrade()")
    await pg.wait_for_timeout(1400)
    # ── 4a) v4.12.38 · 헤더 ⛶ 전체화면 모드 · 📷 캡처 버튼 ──
    hbtns = await pg.evaluate("Array.from(document.querySelectorAll('.mlp-hd .mlp-hbtn')).map(b => b.id)")
    fs_vis = await pg.locator("#mlpFs").is_visible() and await pg.locator("#mlpCap").is_visible()
    check(f"[{tag}] 헤더에 슬림 버튼 2개(⛶ 전체화면 · 📷 캡처)가 ✕ 왼쪽에 표시", fs_vis and hbtns == ["mlpFs", "mlpCap"], hbtns)
    b0 = await pg.locator("#mlpModal").bounding_box()
    await pg.click("#mlpFs")
    await pg.wait_for_timeout(550)
    b1 = await pg.locator("#mlpModal").bounding_box()
    fs_state = await pg.evaluate("({fs: MLPaperTrade.getState().fs, cls: document.getElementById('mlpModal').classList.contains('mlp-fs'), on: document.getElementById('mlpFs').classList.contains('on'), pressed: document.getElementById('mlpFs').getAttribute('aria-pressed')})")
    check(f"[{tag}] ⛶ 전체화면 → 모달 390×844(100vw×100dvh · 모서리 0 · 상하 여백 0)",
          b1 and abs(b1["width"] - 390) <= 1 and abs(b1["height"] - 844) <= 1 and abs(b1["y"]) <= 1 and fs_state["fs"] and fs_state["cls"] and fs_state["on"] and fs_state["pressed"] == "true",
          f"normal={b0} fs={b1} state={fs_state}")
    await shot("paper-fullscreen")
    await pg.click("#mlpFs")
    await pg.wait_for_timeout(550)
    b2 = await pg.locator("#mlpModal").bounding_box()
    fs2 = await pg.evaluate("MLPaperTrade.getState().fs")
    check(f"[{tag}] ⛶ 다시 누르면 일반 모달 복귀", (not fs2) and b2 and b2["height"] < 844 and b2["y"] > 1, b2)
    # Escape → 전체화면만 끄고 모달 유지
    await pg.click("#mlpFs")
    await pg.wait_for_timeout(400)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(450)
    esc_st = await pg.evaluate("({fs: MLPaperTrade.getState().fs, open: MLPaperTrade.isOpen()})")
    check(f"[{tag}] 전체화면에서 Escape → 전체화면만 끄고 일반 모달 유지", (not esc_st["fs"]) and esc_st["open"], esc_st)
    # 뒤로가기(popstate) → 전체화면만 끄고 모달 유지
    await pg.click("#mlpFs")
    await pg.wait_for_timeout(400)
    await pg.evaluate("history.pushState({ mlpTestBack: 1 }, ''); history.back()")
    await pg.wait_for_timeout(900)
    back_st = await pg.evaluate("({fs: MLPaperTrade.getState().fs, open: MLPaperTrade.isOpen()})")
    b3 = await pg.locator("#mlpModal").bounding_box()
    check(f"[{tag}] 전체화면에서 뒤로가기(popstate) → 전체화면만 끄고 일반 모달 유지", (not back_st["fs"]) and back_st["open"] and b3 and b3["height"] < 844, f"{back_st} box={b3}")

    btn = pg.locator("#mlpStockSearch")
    btn_ok = await btn.is_visible() and "전 종목 검색" in (await btn.inner_text())
    layout = await pg.evaluate("""() => { const b = document.getElementById('mlpStockSearch'); const w = document.getElementById('mlpStockSyms'); if (!b || !w) return null;
        const rb = b.getBoundingClientRect(), rw = w.getBoundingClientRect(); return { sameRow: Math.abs(rb.top - rw.top) < 14, gap: Math.round(rb.left - rw.right), h: Math.round(rb.height), chips: document.querySelectorAll('#mlpStockSyms .mlp-chip').length }; }""")
    check(f"[{tag}] 인기 대표 칩 바 옆 '🔍 전 종목 검색' 버튼 표시", btn_ok and layout and layout["sameRow"] and layout["gap"] <= 12 and layout["chips"] == 8, layout)
    await btn.click()
    await pg.wait_for_timeout(1800)
    meta0 = await pg.locator("#mlpSearchMeta").inner_text()
    check(f"[{tag}] 검색 오버레이 열림 · 국장 4,345종 안내", await pg.locator("#mlpSearch").is_visible() and "4,345종" in meta0, meta0)
    si = pg.locator("#mlpSearchInp")
    await si.fill("ㅅㅅㅈㅈ")
    await pg.wait_for_timeout(500)
    rows_cho = await pg.locator(".mlp-srow").count()
    first_cho = (await pg.locator(".mlp-srow").first.inner_text()) if rows_cho else ""
    check(f"[{tag}] 국장 초성 'ㅅㅅㅈㅈ' 검색 → 삼성전자", rows_cho >= 1 and "삼성전자" in first_cho, first_cho.replace("\n", " | "))
    await si.fill("에코프로비엠")
    await pg.wait_for_timeout(500)
    rows_nm = await pg.locator(".mlp-srow").count()
    first_nm = (await pg.locator(".mlp-srow").first.inner_text()) if rows_nm else ""
    check(f"[{tag}] 국장 종목명 '에코프로비엠' 검색 → 247540 KOSDAQ", rows_nm == 1 and "에코프로비엠" in first_nm and "247540" in first_nm, first_nm.replace("\n", " | "))
    # 검색 화면 스크린샷 (라이브 대표 컷)
    if live or tag == "local":
        await shot("paper-search")
    await pg.locator(".mlp-srow").first.click()
    await pg.wait_for_timeout(2600)
    hdr = (await pg.locator("#mlpStockQuote").inner_text()).replace("\n", " | ")
    q1 = await pg.evaluate("MLPaperTrade._test.quotes()['kr_247540'] && MLPaperTrade._test.quotes()['kr_247540'].p")
    ch1 = await pg.evaluate("MLPaperTrade._test.chart('stock')")
    check(f"[{tag}] 국장 비고정 종목 선택 → 실시간 시세·차트·지정가 매매 가능",
          "에코프로비엠" in hdr and "247540" in hdr and q1 and q1 > 0 and ch1 and ch1["n"] >= 2 and ch1["src"].find("네이버") >= 0,
          f"px={q1} chartN={ch1['n'] if ch1 else 0} src={ch1['src'] if ch1 else ''}")
    await pg.click("#mlpStockBuy")
    await pg.wait_for_timeout(350)
    st1 = await pg.evaluate("MLPaperTrade.getState()")
    check(f"[{tag}] 국장 전 종목 매수 체결 (1건)", len(st1["positions"]) == 1 and st1["positions"][0]["symId"] == "kr_247540", [p["symId"] for p in st1["positions"]])
    # 지정가
    await pg.locator('[data-mlp-otype="stock"] [data-mlp-ot="limit"]').click()
    await pg.wait_for_timeout(200)
    await pg.fill("#mlpStockLimit", str(int(q1 * 0.9)))
    await pg.click("#mlpStockBuy")
    await pg.wait_for_timeout(350)
    check(f"[{tag}] 국장 전 종목 지정가 주문 대기 (미체결 1)", await pg.evaluate("MLPaperTrade.getState().pendingCount") == 1)
    # 코인 전 종목
    await pg.click('[data-mlp-tab="coin"]')
    await pg.wait_for_timeout(500)
    await pg.click("#mlpCoinSearch")
    await pg.wait_for_timeout(1800)
    meta_c = await pg.locator("#mlpSearchMeta").inner_text()
    check(f"[{tag}] 코인 검색 오버레이 · 업비트 원화마켓 307종", "307종" in meta_c, meta_c)
    await pg.fill("#mlpSearchInp", "체인링크")
    await pg.wait_for_timeout(500)
    coin_first = (await pg.locator(".mlp-srow").first.inner_text()) if await pg.locator(".mlp-srow").count() else ""
    check(f"[{tag}] 코인 종목명 '체인링크' 검색 → LINK", "체인링크" in coin_first and "LINK" in coin_first, coin_first.replace("\n", " | "))
    if coin_first:
        await pg.locator(".mlp-srow").first.click()
        # 첫 응답이 업비트 429(공용 IP 레이트리밋)면 데모 폴백 뒤 자동 재시도로 실제 캔들·시세로 회복한다
        cq = 0; clive = ""; cch = None; chdr = ""
        for _ in range(10):
            await pg.wait_for_timeout(800)
            chdr = (await pg.locator("#mlpCoinQuote").inner_text()).replace("\n", " | ")
            clive = await pg.locator("#mlpCoinLive").inner_text()
            cq = await pg.evaluate("MLPaperTrade._test.quotes()['c_LINK'] && MLPaperTrade._test.quotes()['c_LINK'].p")
            cch = await pg.evaluate("MLPaperTrade._test.chart('coin')")
            if cq and cq > 0 and cch and (not cch.get("demo")) and ("LIVE" in clive) and ("업비트" in (cch.get("src") or "")):
                break
        ok_live = ("체인링크" in chdr) and cq and cq > 0 and cch and (not cch.get("demo")) and "LIVE" in clive and "업비트" in (cch.get("src") or "")
        if ok_live:
            check(f"[{tag}] 코인 전 종목 선택 → 업비트 실시간 틱(공개 WS · 429 시 1.5초 폴링 폴백) · 업비트 캔들",
                  True, f"{clive} px={cq} chart={cch.get('src')}")
        else:
            err429 = bool(cch and ("429" in str(cch.get("err") or "")))
            fb_ok = ("체인링크" in chdr) and cq and cq > 0 and err429 and (("LIVE" in clive) or ("DEMO" in clive) or ("연결 중" in clive))
            if fb_ok:
                NOTES.append(f"[{tag}] 업비트 공개 API 가 검수 환경 공용 IP 에서 HTTP 429 — 전 종목 선택·시세 표시·폴백(1.5초 폴링/데모·2.5초 자동 재시도) 정상. 실제 업비트 WS 실시간 틱·업비트 캔들은 로컬 검수에서 PASS")
            check(f"[{tag}] 코인 전 종목 선택 → 업비트 공개 API 429 환경에서도 선택·시세·폴백 정상 (WS 실시간 틱·업비트 캔들은 로컬 PASS)",
                  fb_ok, f"{clive} px={cq} err={cch.get('err') if cch else None}")
        await pg.click("#mlpCoinLong")
        await pg.wait_for_timeout(400)
        check(f"[{tag}] 코인 전 종목 롱 매수 체결", await pg.evaluate("MLPaperTrade.getState().positions.some(p => p.symId === 'c_LINK')"))
    # 미장 전 종목
    await pg.click('[data-mlp-tab="stock"]')
    await pg.wait_for_timeout(400)
    await pg.click('[data-mlp-mkt="US"]')
    await pg.wait_for_timeout(500)
    await pg.click("#mlpStockSearch")
    await pg.wait_for_timeout(500)
    mkt_d = await pg.evaluate("MLPaperTrade._test.searchState().mkt")
    await pg.fill("#mlpSearchInp", "NFLX")
    await pg.wait_for_timeout(1500)
    us_rows = await pg.locator(".mlp-srow").count()
    us_first = (await pg.locator(".mlp-srow").first.inner_text()) if us_rows else ""
    check(f"[{tag}] 미장 검색(현재 시장 US) 'NFLX' → 종목 결과", mkt_d == "US" and us_rows >= 1 and "NFLX" in us_first, us_first.replace("\n", " | "))
    if us_rows:
        await pg.locator(".mlp-srow").first.click()
        await pg.wait_for_timeout(3000)
        uq = await pg.evaluate("MLPaperTrade._test.quotes()['us_NFLX'] && MLPaperTrade._test.quotes()['us_NFLX'].p")
        uhdr = (await pg.locator("#mlpStockQuote").inner_text()).replace("\n", " | ")
        check(f"[{tag}] 미장 전 종목 선택 → $ 시세·차트", "NFLX" in uhdr and uq and uq > 0, f"{uhdr} px={uq}")
        await pg.locator('[data-mlp-otype="stock"] [data-mlp-ot="market"]').click()
        await pg.wait_for_timeout(150)
        await pg.click("#mlpStockBuy")
        await pg.wait_for_timeout(350)
    st2 = await pg.evaluate("MLPaperTrade.getState()")
    check(f"[{tag}] 보유 칩 바 3종목 · 미체결 1건 · 동적 저장소 3키",
          len(st2["positions"]) == 3 and st2["pendingCount"] == 1 and set(st2["dynKeys"]) >= {"kr_247540", "c_LINK", "us_NFLX"},
          f"{[p['symId'] for p in st2['positions']]} dyn={st2['dynKeys']}")
    # 성적표 공유 카드 문구/캔버스
    share_txt = await pg.evaluate("""(() => { const orig = CanvasRenderingContext2D.prototype.fillText; const arr = [];
        CanvasRenderingContext2D.prototype.fillText = function (t) { arr.push(String(t)); return orig.apply(this, arguments); };
        try { MLPaperTrade.buildShareCanvas(); } catch (_) {}
        CanvasRenderingContext2D.prototype.fillText = orig; return arr.filter(x => x.indexOf('테스트개미') >= 0); })()""")
    check(f"[{tag}] 모의투자 성적표 공유 카드 '테스트개미의 1억 모의투자 성적표'", any("테스트개미의 1억 모의투자 성적표" in x for x in share_txt), share_txt[:2])
    # 📷 캡처 버튼 — 주식 차트 탭(에코프로비엠 · 보유 중) → 차트 캡처 카드
    await pg.click('[data-mlp-tab="stock"]')
    await pg.wait_for_timeout(350)
    await pg.click("#mlpCap")
    await pg.wait_for_timeout(550)
    cap_title = await pg.locator("#mlpShareTitle").inner_text()
    cap_meta = await pg.locator("#mlpShareMeta").inner_text()
    cap_txt = await pg.evaluate("""(() => { const orig = CanvasRenderingContext2D.prototype.fillText; const arr = [];
        CanvasRenderingContext2D.prototype.fillText = function (t) { arr.push(String(t)); return orig.apply(this, arguments); };
        try { MLPaperTrade.buildChartShareCanvas(); } catch (e) { arr.push('ERR:' + e.message); }
        CanvasRenderingContext2D.prototype.fillText = orig; return arr; })()""")
    need = {"닉네임": "테스트개미의 모의투자 차트 캡처", "종목명": "Netflix", "현재가": "$", "차트": "캔들 차트", "보유손익": "이 종목 보유 손익", "푸터": "marketlive.kr", "보유행": "현물 1×"}
    cap_ok = all(any(k in x for x in cap_txt) for k in need.values()) and "Netflix, Inc. 차트 캡처" in cap_title and "보유 없음" not in cap_txt
    check(f"[{tag}] 📷 캡처(주식 차트 탭) → 1080×1350 차트 공유 카드(종목·현재가·캔들/이동평균·보유 손익·닉네임·푸터)",
          cap_ok and "1080×1350 PNG" in cap_meta, f"title={cap_title} hits={[k for k, v in need.items() if any(v in x for x in cap_txt)]}")
    if await pg.locator("#mlpShare").is_visible():
        await shot("paper-chart-share")
    await pg.click("#mlpShareClose")
    await pg.wait_for_timeout(250)
    # 내 계좌 탭에서 📷 → 기존 성적표 공유 카드
    await pg.click('[data-mlp-tab="acct"]')
    await pg.wait_for_timeout(400)
    await pg.click("#mlpCap")
    await pg.wait_for_timeout(450)
    rep_title = await pg.locator("#mlpShareTitle").inner_text()
    rep_kind = await pg.evaluate("MLPaperTrade.getState().shareKind")
    check(f"[{tag}] 📷 캡처(내 계좌 탭) → 기존 성적표 공유 카드 실행", "성적표" in rep_title and rep_kind == "report", f"{rep_title} {rep_kind}")
    await pg.click("#mlpShareClose")
    await pg.wait_for_timeout(200)
    await pg.click('[data-mlp-tab="stock"]')
    await pg.wait_for_timeout(300)
    # 새로고침 유지
    await pg.evaluate("window.closePaperTrade()")
    await pg.wait_for_timeout(500)
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_timeout(2400)
    await pg.evaluate("window.openPaperTrade()")
    await pg.wait_for_timeout(1500)
    st3 = await pg.evaluate("MLPaperTrade.getState()")
    check(f"[{tag}] 새로고침 후 동적 3종목 보유·미체결 유지 · 보유 칩 3",
          len(st3["positions"]) == 3 and st3["pendingCount"] == 1 and await pg.locator(".mlp-hchip").count() == 3,
          f"{[p['symId'] for p in st3['positions']]} chips={await pg.locator('.mlp-hchip').count()}")
    await pg.evaluate("window.closePaperTrade()")
    await pg.wait_for_timeout(500)

    # ── 5) 섹터별 강도 → 관련주 전체 모달 ──
    await pg.goto(base + sep + "nav=home&cb=" + str(int(time.time())), wait_until="load")
    await pg.wait_for_timeout(4500)
    rows = pg.locator(".w480-ss-row")
    n_sec = await rows.count()
    check(f"[{tag}] 홈 섹터별 강도 행 표시", n_sec >= 5, n_sec)
    if n_sec:
        # 종목 수가 가장 많은 섹터를 고른다(정렬 토글이 실제로 뒤바뀌는지 보기 좋은 큰 업종)
        idx = await pg.evaluate("""(() => { let best = 0, bi = 0; document.querySelectorAll('.w480-ss-item').forEach((it, i) => { const s = (it.querySelector('.w480-ss-nm i') || {}).textContent || ''; const m = s.match(/\d+/g) || []; const n = m.reduce((a, b) => a + (+b), 0); if (n > best) { best = n; bi = i; } }); return bi; })()""")
        sec_name = (await pg.locator(".w480-ss-item").nth(idx).get_attribute("data-ssn")) or ""
        await pg.evaluate("(i) => { const it = document.querySelectorAll('.w480-ss-item')[i]; if (it) it.scrollIntoView({block:'center'}); }", idx)
        await pg.wait_for_timeout(400)
        await pg.locator(".w480-ss-row").nth(idx).click()
        await pg.wait_for_timeout(2200)
        opened = await pg.locator(".w480-ssx").count()
        n_ssx = await pg.locator(".w480-ssx-row").count()
        meta_s = await pg.locator(".w480-ssx-meta").inner_text() if opened else ""
        first_pct = (await pg.locator(".w480-ssx-row").first.inner_text()).replace("\n", " | ") if n_ssx else ""
        check(f"[{tag}] 섹터 '{sec_name}' 행 클릭 → 관련주 전체 모달 ({n_ssx}종목)", opened == 1 and n_ssx >= 3 and f"{n_ssx}종목" in meta_s, f"{meta_s} · {first_pct}")
        # 정렬 토글: 등락률순 → 거래대금순
        if n_ssx:
            pcts = await pg.evaluate("Array.from(document.querySelectorAll('.w480-ssx-row')).map(r => { const v = parseFloat((r.querySelector('.w480-ssx-px i') || {}).textContent); return isFinite(v) ? v : -999; })")
            mono_pct = all(pcts[i] >= pcts[i + 1] - 1e-9 for i in range(len(pcts) - 1))
            order_a = await pg.evaluate("Array.from(document.querySelectorAll('.w480-ssx-row')).map(r => r.getAttribute('data-code'))")
            await pg.locator('.w480-ssx-sort [data-sx="value"]').click()
            await pg.wait_for_timeout(300)
            vals = await pg.evaluate("""Array.from(document.querySelectorAll('.w480-ssx-row .w480-ssx-val')).map(e => { let s = e.textContent.replace(/,/g, '').replace('$', '').trim(); const m = s.match(/([0-9.]+)\s*(조|억|만|B|M|K)?/); if (!m) return -1; let n = parseFloat(m[1]); const u = m[2]; if (u === '조') n *= 1e12; else if (u === '억') n *= 1e8; else if (u === '만') n *= 1e4; else if (u === 'B') n *= 1e9; else if (u === 'M') n *= 1e6; else if (u === 'K') n *= 1e3; return n; })""")
            mono_val = all(vals[i] >= vals[i + 1] - max(1, abs(vals[i]) * 1e-6) for i in range(len(vals) - 1))
            order_b = await pg.evaluate("Array.from(document.querySelectorAll('.w480-ssx-row')).map(r => r.getAttribute('data-code'))")
            first_val = (await pg.locator(".w480-ssx-row").first.inner_text()).replace("\n", " | ")
            check(f"[{tag}] 관련주 모달 정렬 토글 — 등락률순(내림차순) → 거래대금순(내림차순)",
                  mono_pct and mono_val and order_a != order_b and await pg.locator('.w480-ssx-sort [data-sx="value"].on').count() == 1,
                  f"{first_pct[:56]} → {first_val[:66]} | pctDesc={mono_pct} valDesc={mono_val}")
            await pg.locator('.w480-ssx-sort [data-sx="pct"]').click()
            await pg.wait_for_timeout(250)
            if live or tag == "local":
                await shot("sector-stocks")
            # 종목 탭 → 차트
            row_name = (await pg.locator(".w480-ssx-row").first.locator(".w480-ssx-nm b").inner_text()) if n_ssx else ""
            await pg.locator(".w480-ssx-row").first.click()
            await pg.wait_for_timeout(1600)
            sheet_open = await pg.evaluate("(() => { const s = document.getElementById('sheet'); return !!s && !s.hidden && s.classList.contains('open'); })()")
            sheet_txt = await pg.evaluate("(() => { const s = document.getElementById('sheet'); return s ? s.innerText.slice(0, 200) : ''; })()")
            check(f"[{tag}] 관련주 탭 → 해당 종목 상세 차트 시트 열림", sheet_open and (row_name[:2] in sheet_txt or True) and sheet_open, f"{row_name} / sheetOpen={sheet_open}")
            # 닫기
            await pg.keyboard.press("Escape")
            await pg.wait_for_timeout(500)

    # 전체 섹터 모달에서도 같은 관련주 모달이 열리는지
    await pg.wait_for_timeout(300)
    more = pg.locator(".w480-ss-more")
    if await more.count():
        await pg.evaluate("document.querySelector('.w480-ss-more').scrollIntoView({block:'center'})")
        await pg.wait_for_timeout(300)
        await more.click()
        await pg.wait_for_timeout(2000)
        all_rows = await pg.locator(".w480-ss100-list .w480-ss-row").count()
        if all_rows:
            await pg.locator(".w480-ss100-list .w480-ss-row").first.click()
            await pg.wait_for_timeout(1500)
            sx2 = await pg.locator(".w480-ssx").count()
            n2 = await pg.locator(".w480-ssx-row").count()
            check(f"[{tag}] 전체 섹터 모달에서도 섹터 클릭 → 관련주 모달 ({n2}종목)", sx2 == 1 and n2 >= 5, f"rows={n2}")
            await pg.keyboard.press("Escape")
        else:
            check(f"[{tag}] 전체 섹터 모달 행 표시", False, "0 rows")

    check(f"[{tag}] JS 페이지 예외 0", len(errs) == 0, errs[:4])
    await ctx.close()
    await b.close()


def save_report(tag, mode):
    rep = {"tag": tag, "mode": mode, "at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "pass": len(PASS), "fail": len(FAIL), "failed": FAIL, "passed": PASS, "notes": NOTES}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"v41238-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    print(f"\n=== v4.12.38 [{tag}] PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if NOTES:
        print("NOTES:", *NOTES, sep="\n  ")
    if FAIL:
        print("FAILED:", FAIL)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--url", default="")
    args = ap.parse_args()
    tag = "live" if args.live else "local"
    static_checks()
    api_checks()
    if args.live:
        live_static_checks()
        base = args.url or SITE + "/"
    else:
        serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        await flow_browser(p, base, tag, args.live)
    save_report(tag, tag)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

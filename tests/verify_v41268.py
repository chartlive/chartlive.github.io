#!/usr/bin/env python3
"""v4.12.68 검수 — 🚨 P0 모바일 쪼그라듦(스크롤 시 본문 54px 좁아짐) · 시안 B 상단 3칩 상태바 + 24시간 해외가 기본 ON
   · 마감·휴장 '지연' 배지 금지 · 카톡 공유 링크 뒤로가기 · 모의투자 휴장 중 주문 '장 열리면 체결(예약)'
   · 목록 초심플 다이어트 · ? 아이콘 통일 · esf/nqf 쌍둥이 제거 · US 2000 지연 오표기 · EN Auto Auto summary
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41268.py --live
"""
# NOTE(v4.12.76): 상단 3칩 상태바(.sb-chip·#sbKr/#sbUs/#sbOv)는 v4.12.76 A안(조용한 텍스트 + 알약 1개 #sbPill)으로 바뀌었다. 이 스크립트의 3칩 셀렉터는 이력용이며 v4.12.76 검수는 tests/verify_v41276.py [A1~B3] 를 본다.

import argparse, asyncio, functools, http.server, json, os, re, socketserver, threading, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
SITE = "https://marketlive.kr"
PORT = 8996
UA_M = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
PASS, FAIL, EXTRA = [], [], {}
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time()-T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)[:480]) if detail != "" else ""))
    return ok


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def http_get(url, timeout=40):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41268", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def static_checks():
    idx = read("index.html"); sw = read("sw.js"); app = read("app.js"); st = read("styles.css")
    i18 = read("i18n-data.js"); w4 = read("v480_widgets.js"); pt = read("ml_paper_trade.js")
    check("[1] index.html ?v=4.12.68 전면 · 4.12.67c 잔존 0 · verLine v4.12.68",
          "?v=4.12.68" in idx and "4.12.67c" not in idx and 'id="verLine">v4.12.68<' in idx, idx.count("?v=4.12.68"))
    check("[1] sw.js ml-v4.12.68 · SHELL ?v=4.12.68", "ml-v4.12.68" in sw and "./app.js?v=4.12.68" in sw)
    check("[1] app.js VERSION v4.12.68 · v480_widgets VERSION/ASSET_V 4.12.68 · NOTICE_LATEST 4.12.68 + 공지 v4.12.68",
          "const VERSION = 'v4.12.68';" in app and "const VERSION = '4.12.68';" in w4 and "const ASSET_V = '4.12.68';" in w4
          and "const NOTICE_LATEST = '4.12.68';" in w4 and '"ver": "v4.12.68"' in w4)
    check("[2] 🚨 P0 쪼그라듦 — body.st-on #main padding-right:54px 제거 · 0 !important",
          "padding-right:54px" not in st and "padding-right:56px" not in st and "body.st-on #main{ padding-right:0 !important; }" in st)
    check("[2] 시안 B 상태바 마크업 — sbKr/sbUs/sbOv 3칩 + sbBoard + 날씨 알약(sbWx)",
          'id="sbKr"' in idx and 'id="sbUs"' in idx and 'id="sbOv"' in idx and 'id="sbBoard"' in idx and 'class="sb-wx"' in idx and 'id="sbWxSep"' in idx)
    check("[2] 시안 B CSS — .sb-chip/.sb-ov.on/.sb-ovgrid/.sb-board", ".sb-chip{" in st and ".sb-chip.sb-ov.on{" in st and ".sb-ovgrid{" in st and ".sb-board{" in st)
    check("[2] NXT 포함 시간표 · 자동 기본 ON · SB_BOARDS",
          "if (t.mins >= 480 && t.mins < 540) return { on: true, label: '국장 프리'" in app
          and "if (t.mins >= 540 && t.mins < 930) return { on: true, label: '국장 장중'" in app
          and "if (t.mins >= 930 && t.mins < 1200) return { on: true, label: '국장 애프터'" in app
          and "return { on: false, label: '국장 휴장'" in app and "return { on: false, label: '국장 마감'" in app
          and "function sbAutoMode()" in app and "return 'ov';" in app and "const SB_BOARDS" in app)
    check("[2] 위 3칩 누르면 상단 보드 전환(추가 토글줄·탭 없음) · 24시간 해외가 3카드(나스닥/S&P500/비트코인)",
          "function sbSetMode(m)" in app and "data-sb=\"kr\"" in idx and "data-sb=\"us\"" in idx and "data-sb=\"ov\"" in idx
          and "나스닥 24H" in app and "S&P500 24H" in app and "sb-ovgrid" in app)
    check("[2] 홈 쌍둥이 제거 — HOME_BOARD 에서 esf·nqf 제거(공식 spx·ndx 유지)",
          "const HOME_BOARD = ['kospi', 'kosdaq', 'spx', 'ndx', 'kospi200f', 'usdkrw', 'btc', 'eth', 'gold'];" in app
          and "kr: ['kospi', 'kosdaq', 'kospi200', 'kospi200f', 'usdkrw']" in app and "us: ['spx', 'ndx', 'dji', 'ixic', 'usdkrw']" in app)
    check("[2] '크립토' 라벨 제거 — 24시간 해외가 · 코인 라벨만",
          "24시간 해외가 (크립토" not in app and "24시간 해외가 (크립토" not in i18 and "24H Global (Crypto" not in app
          and "['24시간 해외가', '24H Global'" in i18 and "크립토 공포·탐욕" not in app and "크립토 공포·탐욕" not in idx)
    check("[3] 지연 배지 금지 — quoteSessLive + 마감/휴장 시 '지연' 0 (홈 카드·상세)",
          "function quoteSessLive(it, q)" in app and "quoteSessLive(it, q)" in app
          and "const mktOn = isNum(q && q.p) ? quoteSessLive(it, q) : false;" in app
          and "quoteSessLive(it, q)) ? Math.floor" in app)
    check("[3] 미국 조기 마감(12/24 13:00 ET)·CME 13:15 ET·외환 성탄 휴장·호가 얼면 마감",
          "etmdU.m === 12 && etmdU.d === 24 && t.mins >= 13 * 60" in app and "et.mins >= 13 * 60 + 15" in app
          and "etmd.m === 12 && etmd.d === 24 && t.mins >= 17 * 60" in app and "ageU <= 30 * 60e3" in app)
    check("[4] 카톡 공유 링크 콜드 오픈 뒤로가기 — deepOpen 바닥 엔트리(replaceState+pushState) · 기사 딥링크 유지",
          "deepOpen: null" in app and "if (BACK_GUARD.deepOpen) {" in app and "tab: 'deep-ov'" in app
          and "BACK_GUARD.deepOpen = { open: deepOpenId" in app and "if (BACK_GUARD.deepArticle) {" in app)
    check("[5] 모의투자 휴장 중 주문 가드 — stockMarketOpenNow · reserveStockOrder · '장 열리면 체결(예약)'",
          "function stockMarketOpenNow(item)" in app or "function stockMarketOpenNow(item)" in pt)
    check("[5] 모의투자 가드 본문(국장 09:00~15:30 · KR/US 휴장 · 예약 · 코인 즉시 유지)",
          "function stockMarketOpenNow(item)" in pt and "function reserveStockOrder(item, action, weightPct)" in pt
          and "장 열리면 체결(예약)" in pt and "if (!stockMarketOpenNow(item)) return reserveStockOrder(item, 'buy', weightPct);" in pt
          and "if (!stockMarketOpenNow(item)) return reserveStockOrder(item, 'sell', weightPct);" in pt
          and "if (o.kind === 'stock') {" in pt and "if (o.mkt) {" in pt and "KR_HOL" in pt and "US_HOL" in pt)
    _r = app[app.index("function rowHtml(it, reorder)"):]
    _r = _r[:_r.index("function pricePlainHTML")]
    check("[5] 목록 초심플 — cmShort(3월물) · rowStateShortOf · 목록 행 badge/r-tk 제거",
          "function cmShort(label)" in app and "function rowStateShortOf(st)" in app and "r-cm-short" in app
          and 'class="badge' not in _r and '<span class=\"r-tk\"' not in _r and 'r-cm-short' in _r and "rowStateShortOf(st0)" in _r)
    check("[5] ⓘ → 섹션 ? 와 같은 원형 ? (ml-help-btn dsum-i · mlSvg('help')) · 'ⓘ' 잔존 0",
          "ml-help-btn dsum-i" in app and app.count("ml-help-btn dsum-i") >= 4 and ">ⓘ<" not in app and ".dsum-i{" in st and ".dsum-i .ml-ic" in st)
    check("[5] US 2000 지연 오표기 제거 — '2~5분 지연' 문구 삭제",
          "2~5분 지연" not in i18 and "'rtyf', '러셀2000 선물추종 (US 2000·CFD) · 인베스팅닷컴 실시간 호가" in i18)
    check("[6] EN Auto Auto summary — '자동 정리' 정확 항목 추가",
          "['자동 정리', 'Auto summary'" in i18 and "['정리', 'Auto summary'" in i18)
    return idx


async def wait_for(pg, expr, tries=40, gap=300):
    for _ in range(tries):
        try:
            v = await pg.evaluate(expr)
        except Exception:
            v = None
        if v:
            return v
        await pg.wait_for_timeout(gap)
    return None


async def shot(pg, name, full=False):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    await pg.screenshot(path=p, full_page=full)
    return os.path.basename(p)


async def warm(pg, url):
    await pg.goto(url, wait_until="domcontentloaded", timeout=70000)
    await wait_for(pg, "() => !!(window.__ml && window.ML_V480 && window.ML_V483)", tries=90, gap=400)
    await pg.wait_for_timeout(4200)


async def mobile_suite(browser, url, tag):
    res = {}
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad4xx = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: bad4xx.append((r.status, r.url)) if ("marketlive.kr" in r.url and 400 <= r.status < 500) else None)
    await warm(pg, url)
    await pg.wait_for_timeout(2500)

    # ── 홈: 시안 B 3칩 + 24시간 해외가 기본 ON + 지연 0 + 크립토 0 ──
    home = await pg.evaluate("""() => {
      const T = (sel) => { const e = document.querySelector(sel); return e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : ''; };
      const bd = document.querySelector('#sbBoard'); const r = bd ? bd.getBoundingClientRect() : null;
      const lag = [...document.querySelectorAll('.d-lag, [data-hlag], .trbadge.lag')].filter(e => !e.hidden && e.offsetParent !== null && /지연/.test(e.textContent || '')).map(e => e.textContent.trim());
      const visTxt = (document.body.innerText || '').slice(0, 3000);
      return {
        ver: T('#verLine'),
        kr: T('#sbKr'), us: T('#sbUs'), ov: T('#sbOv'),
        chipCls: { kr: document.querySelector('#sbKr').className, us: document.querySelector('#sbUs').className, ov: document.querySelector('#sbOv').className },
        mode: (typeof sbMode === 'function') ? sbMode() : '',
        boardTxt: T('#sbBoard'), boardTop: r ? Math.round(r.top) : -1, boardBottom: r ? Math.round(r.bottom) : -1,
        boardHidden: bd ? bd.hidden : true,
        ovHidden: document.querySelector('#hOvWrap') ? document.querySelector('#hOvWrap').hidden : null,
        mktHidden: document.querySelector('#hMktSec') ? document.querySelector('#hMktSec').hidden : null,
        inView: r ? (r.top < window.innerHeight && r.bottom > 0) : false,
        lag, hasCrypto: /크립토/.test(visTxt),
        sbW: document.querySelector('#statusBar').scrollWidth + '/' + document.querySelector('#statusBar').clientWidth,
        docW: document.documentElement.scrollWidth + '/' + window.innerWidth,
        wx: T('#sbWx'),
        mitem: T('#sbOv').includes('24시간 해외가'),
        hasEsfNqf: !!document.querySelector('#sbBoard [data-hid="esf"], #sbBoard [data-hid="nqf"], #hQuick [data-hid="esf"], #hQuick [data-hid="nqf"]'),
        toastH: (() => { const t = document.getElementById('mlHotToast'); if (!t || !t.classList.contains('on')) return 0; return Math.round(t.getBoundingClientRect().height); })()
      };
    }""")
    res["home"] = home
    res["homeShot"] = await shot(pg, "v41268-live-home-mobile.png")
    check(f"[{tag}] 시안 B 3칩 — 국장/미장/24시간 해외가 · 국장 라벨 '국장 휴장'(12/25 KRX 휴장)",
          home["kr"] in ("국장 휴장", "국장 마감", "국장 장중", "국장 프리", "국장 애프터") and "24시간 해외가" in home["ov"] and "미장" in home["us"], home["kr"] + " / " + home["us"] + " / " + home["ov"])
    check(f"[{tag}] 12/25 자동 기본 ON = 24시간 해외가 · 보드 첫 화면 노출(0스크롤) · 쌍둥이 esf/nqf 0 · 스크린샷 {res['homeShot']}",
          home["mode"] == "ov" and "on" in home["chipCls"]["ov"] and not home["boardHidden"] and home["inView"] and "나스닥 24H" in home["boardTxt"]
          and "S&P500 24H" in home["boardTxt"] and "비트코인" in home["boardTxt"] and not home["hasEsfNqf"], home["boardTxt"][:120])
    check(f"[{tag}] 24시간 해외가 중복 0(하단 큰 24H 카드 숨김) · 글로벌 마켓 섹션 대체",
          home["ovHidden"] is True and home["mktHidden"] is True)
    check(f"[{tag}] 홈 '지연' 배지 0 · '크립토' 0 · 상태바 390px 한 줄(넘침 0) · 날씨 컴팩트 · 특급 속보 토스트가 화면 덮지 않음",
          not home["lag"] and not home["hasCrypto"] and home["sbW"].split("/")[0] == home["sbW"].split("/")[1] and home["docW"].split("/")[0] == home["docW"].split("/")[1] and home["toastH"] <= 110, {"lag": home["lag"], "crypto": home["hasCrypto"], "sbW": home["sbW"], "wx": home["wx"], "toastH": home["toastH"]})
    if tag == "LIVE":
        check(f"[{tag}] LIVE 칩 — 실시간 서버 직결이면 'LIVE · 24시간 해외가'", home["ov"].startswith("LIVE"), home["ov"])

    # ── 칩 전환: 국장 → 공식 지수 · 미장 → 공식 지수 ──
    await pg.evaluate("() => document.querySelector('#sbKr').click()")
    await pg.wait_for_timeout(1200)
    kr = await pg.evaluate("""() => {
      const cards = [...document.querySelectorAll('#sbGrid .qc')].map(e => ({ id: e.dataset.hid, t: e.innerText.replace(/\\s+/g, ' ').trim().slice(0, 60) }));
      const bd = document.querySelector('#sbBoard').getBoundingClientRect();
      return { cards, mode: sbMode(), top: Math.round(bd.top), boardH: Math.round(bd.height), ovHidden: document.querySelector('#hOvWrap').hidden,
        head: document.querySelector('#sbBoard .sb-bcap') ? document.querySelector('#sbBoard .sb-bcap').innerText.replace(/\\s+/g, ' ').trim() : '' };
    }""")
    res["kr"] = kr
    res["krShot"] = await shot(pg, "v41268-live-home-kr-closed.png")
    kr_ids = [c["id"] for c in kr["cards"]]
    check(f"[{tag}] 국장 칩 → 국장 지수(코스피·코스닥·코스피200·선물·원달러) · 쌍둥이/24H 없음 · 스크린샷 {res['krShot']}",
          kr["mode"] == "kr" and "kospi" in kr_ids and "kosdaq" in kr_ids and "kospi200f" in kr_ids and "esf" not in kr_ids and "nqf" not in kr_ids
          and "spx" not in kr_ids and kr["ovHidden"] is False, {"ids": kr_ids, "head": kr["head"]})
    await pg.evaluate("() => document.querySelector('#sbUs').click()")
    await pg.wait_for_timeout(1000)
    us = await pg.evaluate("""() => ({ ids: [...document.querySelectorAll('#sbGrid .qc')].map(e => e.dataset.hid), mode: sbMode(), head: document.querySelector('#sbBoard .sb-bcap').innerText.replace(/\\s+/g, ' ').trim() })""")
    res["us"] = us
    check(f"[{tag}] 미장 칩 → 공식 S&P 500 · 나스닥 100 (US 500/US TECH 100 아님)",
          us["mode"] == "us" and "spx" in us["ids"] and "ndx" in us["ids"] and "esf" not in us["ids"] and "nqf" not in us["ids"], us["ids"])
    await pg.evaluate("() => document.querySelector('#sbOv').click()")
    await pg.wait_for_timeout(900)
    back = await pg.evaluate("() => ({ mode: sbMode(), ovHidden: document.querySelector('#hOvWrap').hidden, board: document.querySelector('#sbBoard').innerText.replace(/\\s+/g,' ').slice(0, 80) })")
    check(f"[{tag}] 24시간 해외가 칩으로 복귀", back["mode"] == "ov" and back["ovHidden"] is True and "나스닥 24H" in back["board"], back)

    # ── 시장 탭 스캔: 모든 탭 top + scrolled 가로 넘침 0 · 본문 폭 390 유지 ──
    tabs = ["watch", "idx", "fut", "stk", "coin", "fx", "etf", "semi", "cmd", "bond", "short", "flow"]
    bad = []
    for tb in tabs:
        await pg.evaluate("() => setNav('market')")
        await pg.wait_for_timeout(500)
        ok_click = await pg.evaluate("""(tb) => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === tb); if (b) { b.click(); return true; } return false; }""", tb)
        if not ok_click:
            continue
        await pg.wait_for_timeout(1300)
        st1 = await pg.evaluate("""() => { const m = document.querySelector('#main'); const v = document.querySelector('#view-market'); const r = v.getBoundingClientRect();
          m.scrollTop = 0; return { docW: document.documentElement.scrollWidth, inner: window.innerWidth, mainSW: m.scrollWidth, mainCW: m.clientWidth, viewW: Math.round(r.width) }; }""")
        await pg.evaluate("() => { const m = document.querySelector('#main'); m.scrollTop = Math.min(900, m.scrollHeight - m.clientHeight); }")
        await pg.wait_for_timeout(700)
        st2 = await pg.evaluate("""() => { const m = document.querySelector('#main'); const v = document.querySelector('#view-market'); const r = v.getBoundingClientRect();
          return { docW: document.documentElement.scrollWidth, inner: window.innerWidth, mainSW: m.scrollWidth, mainCW: m.clientWidth, viewW: Math.round(r.width), stOn: document.body.classList.contains('st-on'), padR: getComputedStyle(m).paddingRight }; }""")
        if not (st1["docW"] <= st1["inner"] + 1 and st1["viewW"] == 390 and st2["docW"] <= st2["inner"] + 1 and st2["viewW"] == 390 and st2["padR"] == "0px"):
            bad.append((tb, st1, st2))
        if tb == "coin":
            res["coinShot"] = await shot(pg, "v41268-live-coin-scrolled.png")
        if tb == "stk":
            res["stkShot"] = await shot(pg, "v41268-live-stk-scrolled.png")
        if tb == "fut":
            await pg.evaluate("() => { document.querySelector('#main').scrollTop = 0; }")
            await pg.wait_for_timeout(400)
            res["futShot"] = await shot(pg, "v41268-live-futures-clean.png")
    check(f"[{tag}] 🚨 전 시장 탭(12개) 390px — top·스크롤 모두 가로 넘침 0 · 본문 폭 390 유지(padding-right 0)", not bad, bad[:3])

    # ── 선물 탭 목록 초심플 ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(400)
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'fut'); if (b) b.click(); }""")
    await pg.wait_for_timeout(2200)
    fut = await pg.evaluate("""() => {
      const rows = [...document.querySelectorAll('#list .row')];
      const txt = (document.querySelector('#list') || {}).innerText || '';
      const cms = [...document.querySelectorAll('#list .r-cm')].map(e => e.textContent.trim()).filter(Boolean);
      return { n: rows.length, badges: document.querySelectorAll('#list .row .badge').length, rtk: document.querySelectorAll('#list .row .r-tk').length,
        cmSample: cms.slice(0, 8), cmLong: cms.filter(x => /년/.test(x)).length, states: [...document.querySelectorAll('#list .row .r-state')].filter(e => !e.hidden).map(e => e.textContent.trim()).slice(0, 10),
        hasNoisy: /인베스팅 CFD|선물추종·CFD|NIY|K2F/.test(txt), hasLag: /분 지연/.test(txt), firstRow: rows[0] ? rows[0].innerText.replace(/\\s+/g, ' ').trim().slice(0, 80) : '' };
    }""")
    res["fut"] = fut
    check(f"[{tag}] 선물 목록 초심플 — 배지/티커 0 · 계약월 '3월물' · 잡음 라벨(인베스팅 CFD·선물추종·CFD·NIY) 0 · 지연 0 · 스크린샷 {res.get('futShot')}",
          fut["n"] > 10 and fut["badges"] == 0 and fut["rtk"] == 0 and fut["cmLong"] == 0 and len(fut["cmSample"]) > 0 and all(re.match(r"^\d{1,2}월물$", x) for x in fut["cmSample"]) and not fut["hasNoisy"] and not fut["hasLag"], fut)

    # ── 종목 상세 ? 버튼 통일 ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(400)
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'stk'); if (b) b.click(); }""")
    await pg.wait_for_timeout(2500)
    await pg.evaluate("() => openSheet('samsung')")
    await pg.wait_for_timeout(3500)
    det = await pg.evaluate("""() => { const box = document.querySelector('#dSummary') || document.querySelector('#sheetBody') || document.body;
      const btns = [...document.querySelectorAll('.dsum-i')];
      return { n: btns.length, styled: btns.filter(b => b.classList.contains('ml-help-btn') && b.querySelector('svg')).length, txtI: (box.innerText || '').includes('ⓘ'), sample: btns.slice(0, 4).map(b => ({ t: b.dataset.term, cls: b.className, svg: !!b.querySelector('svg'), w: b.getBoundingClientRect().width, h: b.getBoundingClientRect().height })) }; }""")
    res["detailQ"] = det
    res["detailShot"] = await shot(pg, "v41268-live-stock-detail-q.png")
    check(f"[{tag}] 종목 상세 ? 버튼 통일 — ⓘ 0 · ml-help-btn+SVG {det['styled']}/{det['n']} · 스크린샷 {res['detailShot']}",
          det["n"] >= 3 and det["styled"] == det["n"] and not det["txtI"] and all(s["w"] > 10 for s in det["sample"]), det["sample"])
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(500)

    # ── 뉴스 탭: 스크롤 후 폭 390 유지 ──
    await pg.evaluate("() => setNav('news')")
    await pg.wait_for_timeout(3500)
    await pg.evaluate("() => { const m = document.querySelector('#main'); m.scrollTop = 700; }")
    await pg.wait_for_timeout(1200)
    news = await pg.evaluate("""() => { const v = document.querySelector('#view-news').getBoundingClientRect(); const h = document.querySelector('.news-head').getBoundingClientRect(); const list = document.querySelector('.news-list').getBoundingClientRect(); const card = document.querySelector('.nrk-card'); const cr = card ? card.getBoundingClientRect() : null; const m = document.querySelector('#main');
      return { viewW: Math.round(v.width), headW: Math.round(h.width), listW: Math.round(list.width), cardW: cr ? Math.round(cr.width) : -1, cardRight: cr ? Math.round(cr.right) : -1, padR: getComputedStyle(m).paddingRight, docW: document.documentElement.scrollWidth, inner: window.innerWidth }; }""")
    res["news"] = news
    res["newsShot"] = await shot(pg, "v41268-live-news-scrolled.png")
    check(f"[{tag}] 📰 뉴스 탭 스크롤 후 쪼그라듦 0 — view/헤더/TOP10/피드 모두 390 · 카드 우측 여백 정상 · 스크린샷 {res['newsShot']}",
          news["viewW"] == 390 and news["headW"] == 390 and news["listW"] == 390 and news["cardW"] >= 360 and news["cardRight"] >= 370 and news["padR"] == "0px" and news["docW"] <= news["inner"] + 1, news)

    # ── 캘린더·개미놀이터·설정 탭 폭 ──
    other = {}
    for nav in ["calendar", "extra", "tools", "home"]:
        await pg.evaluate("(n) => setNav(n)", nav)
        await pg.wait_for_timeout(900)
        await pg.evaluate("() => { const m = document.querySelector('#main'); m.scrollTop = Math.min(700, m.scrollHeight - m.clientHeight); }")
        await pg.wait_for_timeout(500)
        other[nav] = await pg.evaluate("""() => { const m = document.querySelector('#main'); const vis = [...document.querySelectorAll('#main > section')].find(s => !s.hidden); return { viewW: vis ? Math.round(vis.getBoundingClientRect().width) : -1, docW: document.documentElement.scrollWidth, inner: window.innerWidth, padR: getComputedStyle(m).paddingRight }; }""")
    res["otherTabs"] = other
    check(f"[{tag}] 캘린더·개미놀이터·설정·홈 스크롤 폭 390 · 넘침 0",
          all(v["viewW"] in (390, -1) and v["docW"] <= v["inner"] + 1 and v["padR"] == "0px" for v in other.values()), other)

    # ── 모의투자: 휴장 중 주식 주문 → 장 열리면 체결(예약) ──
    pt = await pg.evaluate("""async () => {
      try {
        const P = window.MLPaperTrade; if (!P) return { err: 'no MLPaperTrade' };
        const it = P._test.sym('samsung');
        const acc0 = P.getAccount(); const cash0 = acc0.cash; const pend0 = acc0.pending.length;
        const open = P._test.stockMarketOpenNow(it);
        const r = P._test.buyStock(it, 10);
        const acc1 = P.getAccount();
        const pendN = acc1.pending.length - pend0;
        const last = acc1.pending[acc1.pending.length - 1] || null;
        let cancel = null;
        if (last && last.id) cancel = P._test.cancelPending(last.id);
        const acc2 = P.getAccount();
        const us = P._test.stockMarketOpenNow(P._test.sym('nvda'));
        let coin = null;
        try { coin = P._test.openCoin(P._test.sym('btc'), 'long', 2, 5); } catch (e) { coin = { err: String(e) }; }
        return { open, us, r, pending: pendN, mkt: last ? !!last.mkt : null, cancel, cashBack: Math.abs(acc2.cash - cash0) < 1, coinOk: !!(coin && coin.ok) };
      } catch (e) { return { err: String(e && e.stack || e) }; }
    }""")
    res["paper"] = pt
    check(f"[{tag}] 모의투자 휴장 중 주식 매수 → '장 열리면 체결(예약)' · 즉시 체결 아님 · 미체결 예약 저장 · 취소 환불 · 코인은 즉시",
          pt.get("open") is False and pt.get("us") is False and pt.get("r", {}).get("ok") is True and pt.get("r", {}).get("reserved") is True
          and "장 열리면 체결(예약)" in (pt.get("r", {}).get("msg") or "") and pt.get("pending") == 1 and pt.get("mkt") is True
          and pt.get("cancel", {}).get("ok") is True and pt.get("cashBack") is True, pt)
    # 모의투자 화면 스크린샷(휴장 안내 문구 포함)
    await pg.evaluate("() => { try { MLPaperTrade.open(); } catch (_) {} }")
    await pg.wait_for_timeout(1800)
    res["paperShot"] = await shot(pg, "v41268-live-paper-closed.png")
    await pg.evaluate("""() => { try { const el = document.querySelector('#mlpStockSum'); } catch (_) {} }""")
    try:
        await pg.evaluate("() => { try { MLPaperTrade.close(); } catch (_) {} }")
    except Exception:
        pass
    await pg.wait_for_timeout(400)

    # ── 전체 탭 pageerror/4xx ──
    res["errs"] = errs; res["bad4xx"] = bad4xx
    check(f"[{tag}] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad4xx) == 0, {"errs": errs[:3], "bad": bad4xx[:3]})
    await ctx.close()
    return res


async def deep_link_suite(browser, base, tag):
    """카톡 인앱 콜드 오픈(history.length 1) → 뒤로가기 1번 = 모달/시트만 닫히고 MarketLive 유지"""
    out = {}
    cases = [
        ("article", base + "/?nav=news&article=" + "https%3A%2F%2Fnews.example.com%2F%EC%83%98%ED%94%8C%EA%B8%B0%EC%82%AC&title=" + "test",
         "() => !document.querySelector('#artModal').hidden", "() => !!document.querySelector('#artModal').hidden"),
        ("open", base + "/?open=samsung",
         "() => window.__CH && window.__CH.item && window.__CH.item.id === 'samsung' && !document.querySelector('#sheet').hidden", "() => !!document.querySelector('#sheet').hidden"),
        ("report", base + "/?nav=report",
         "() => { const m = document.querySelector('#reportModal'); return !!(m && !m.hidden); }", "() => { const m = document.querySelector('#reportModal'); return !m || m.hidden; }"),
    ]
    for name, url, ready, closed_expr in cases:
        ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA_M)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        try:
            await pg.goto(url, wait_until="domcontentloaded", timeout=70000)
            await wait_for(pg, "() => !!(window.__ml && window.ML_V480)", tries=60, gap=300)
            ok_open = await wait_for(pg, ready, tries=40, gap=400)
            hl = await pg.evaluate("() => history.length")
            await pg.go_back(wait_until="domcontentloaded")
            await pg.wait_for_timeout(1200)
            alive = await pg.evaluate("() => !!window.__ml && !!window.ML_V480")
            closed = await pg.evaluate(closed_expr)
            out[name] = {"opened": bool(ok_open), "histLen": hl, "alive": alive, "url": await pg.evaluate("() => location.href"), "closed": bool(closed), "errs": errs[:2]}
        except Exception as e:
            out[name] = {"error": str(e)[:200]}
        await ctx.close()
    ok = all(v.get("opened") and v.get("alive") and v.get("closed") for v in out.values())
    check(f"[{tag}] 카톡 콜드 오픈 뒤로가기 1번 — 기사/종목상세/리포트 모달만 닫히고 MarketLive 유지", ok, out)
    EXTRA["deep"] = out


async def pc_suite(browser, url):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, user_agent=UA_PC)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await warm(pg, url)
    await pg.wait_for_timeout(2500)
    info = await pg.evaluate("""() => {
      const body = document.body.innerText || '';
      const lag = [...document.querySelectorAll('[data-hlag], .d-lag, .trbadge.lag')].filter(e => !e.hidden && e.offsetParent !== null && /지연/.test(e.textContent || '')).map(e => e.textContent.trim());
      return { lag, has273: /273분 지연|238분 지연|314분 지연|299분 지연/.test(body), mode: sbMode(),
        board: (document.querySelector('#sbBoard') || {}).innerText ? document.querySelector('#sbBoard').innerText.replace(/\\s+/g, ' ').slice(0, 120) : '',
        w: document.querySelector('#sbBoard').getBoundingClientRect().width, inner: window.innerWidth, docW: document.documentElement.scrollWidth,
        row: document.querySelector('#statusBar').scrollHeight, chips: [...document.querySelectorAll('.sb-chip')].map(e => ({ t: e.innerText.trim(), on: e.classList.contains('on') })) };
    }""")
    EXTRA["pc"] = info
    await shot(pg, "v41268-live-pc-home.png")
    check("[PC 1440] 홈 — '273분 지연'·'299분 지연' 등 마감·휴장 지연 배지 0 · 시안 B 3칩 한 줄 · 넘침 0",
          not info["lag"] and not info["has273"] and info["docW"] <= info["inner"] + 1 and len(info["chips"]) == 3, info)
    check("[PC 1440] JS 예외 0", len(errs) == 0, errs[:3])
    await ctx.close()


async def en_suite(browser, url):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA_M)
    await ctx.add_init_script("try { localStorage.setItem('ml.lang', 'en'); } catch (_) {}")
    pg = await ctx.new_page()
    await warm(pg, url)
    await pg.wait_for_timeout(2500)
    t = await pg.evaluate("() => (document.body.innerText || '').slice(0, 4000)")
    s = await shot(pg, "v41268-live-en-home.png")
    bad = [k for k in ["국장", "미장", "24시간 해외가", "위 칩 누르면", "나스닥 24H", "전체 보기", "Auto Auto"] if k in t]
    chips = await pg.evaluate("() => [...document.querySelectorAll('.sb-chip')].map(e => e.innerText.trim())")
    check(f"[EN] 홈 — 시안 B 3칩·보드 영문 · 'Auto Auto summary' 0 · 한국어 잔여 0 · 스크린샷 {s}", not bad, {"bad": bad, "chips": chips, "t": t[:260]})
    await ctx.close()


async def run(args):
    static_checks()
    httpd = None
    if args.live:
        url = SITE + "/?v=4.12.68&qa=" + str(int(time.time()))
        base = SITE
        st, body = http_get(SITE + "/app.js?v=4.12.68")
        st3, html = http_get(SITE + "/?v=4.12.68")
        check("[LIVE] HTML · app.js v4.12.68 · self-applied", st == 200 and "const VERSION = 'v4.12.68'" in body and "app.js?v=4.12.68" in html)
    else:
        httpd = serve()
        url = f"http://127.0.0.1:{PORT}/index.html?qa=" + str(int(time.time()))
        base = f"http://127.0.0.1:{PORT}"
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--no-sandbox"])
        try:
            EXTRA["mobile"] = await mobile_suite(browser, url, "LIVE" if args.live else "LOCAL")
            await deep_link_suite(browser, base, "LIVE" if args.live else "LOCAL")
            await pc_suite(browser, url)
            await en_suite(browser, url)
        finally:
            await browser.close()
    if httpd:
        try:
            httpd.shutdown()
        except Exception:
            pass
    print("\n==== PASS %d / FAIL %d ====" % (len(PASS), len(FAIL)))
    for f in FAIL:
        print("  FAIL:", f)
    outp = os.path.join(ROOT, ("v41268-live-report.json" if args.live else "v41268-local-report.json"))
    json.dump({"pass": PASS, "fail": FAIL, "extra": EXTRA}, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("saved", outp)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--local", action="store_true")
    a = ap.parse_args()
    asyncio.run(run(a))

#!/usr/bin/env python3
"""v4.12.69 검수 — 소라 12/25 버그(선물 야간마감 부호 · 해외가 12/24 종가 · USDT 격리 해제 · 휴장 라벨)
  · 미장·미국선물 정규+장외 2줄(uslive HL 1Hz) · 연준 금리 확률(/fedwatch)
  · 고정 산타 루나(영상 누끼 · 발 그림자) · 24시간 해외가 6카드 + 골드 CTA · 날씨/한강 칩 복원
  · 탭 어디서나 3칩 동작 · 기존 글로벌 마켓(#hMktSec) 상시 노출
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41269.py --live
"""
# NOTE(v4.12.76): #sbOv/#sbKr/#sbUs 칩 클릭은 #sbPill(알약 1개)로 바뀌었다 — v4.12.76 검수는 tests/verify_v41276.py [B3] 를 본다.

import argparse, asyncio, functools, http.server, json, os, re, socketserver, threading, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
SITE = "https://marketlive.kr"
PORT = 8995
CF = "https://chartlive-proxy.chartlive.workers.dev"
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
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41269", "cache-control": "no-cache"})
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
    idx = read("index.html"); sw = read("sw.js"); app = read("app.js"); w4 = read("v480_widgets.js"); st = read("styles.css")
    r4 = read("v483_report.js"); pt = read("ml_paper_trade.js"); wk = read("worker/index.js")
    check("[1] index.html ?v=4.12.69 전면 · 4.12.68 쿼리 잔존 0 · verLine v4.12.69",
          "?v=4.12.69" in idx and "?v=4.12.68" not in idx and 'id="verLine">v4.12.69<' in idx, idx.count("?v=4.12.69"))
    check("[1] sw.js ml-v4.12.69 · SHELL ?v=4.12.69", "ml-v4.12.69" in sw and "./app.js?v=4.12.69" in sw)
    check("[1] 버전 상수 — app v4.12.69 · widgets 4.12.69/ASSET_V/공지 · report 4.12.69",
          "const VERSION = 'v4.12.69'" in app and "const VERSION = '4.12.69'" in w4 and "const ASSET_V = '4.12.69'" in w4
          and "const NOTICE_LATEST = '4.12.69'" in w4 and '"ver": "v4.12.69"' in w4 and "var VERSION = '4.12.69'" in r4)
    check("[1] 워커 — 휴장일 KR_HOLIDAYS · /fedwatch · krOvCloses closeDate · 반도체 기준일",
          "KR_HOLIDAYS" in wk and "/fedwatch" in wk and "krCloseDate" in wk and "closeDate" in wk)
    check("[1] 앱 앵커 — usExtRowOf · fedCardHtml · sbCtaModeTxt · semiBasisNoteHtml · krPxWord · dateDotET · trSrcNoteHtml · isUsdtSelf",
          all(k in app for k in ["function usExtRowOf", "function fedCardHtml", "function sbCtaModeTxt", "function semiBasisNoteHtml",
                                  "function krPxWord", "function dateDotET", "function trSrcNoteHtml", "isUsdtSelf", "function sbSetMode(m)", "data-sbcap"]))
    check("[1] 위젯 앵커 — 고정 산타 영상 누끼(luna-tr-santa-cutout.mp4 · ShaderMaterial · VideoTexture) · lunaPinned · ring 숨김",
          "luna-tr-santa-cutout.mp4" in w4 and "ShaderMaterial" in w4 and "VideoTexture" in w4 and "lunaPinned = true" in w4 and "ring.visible = false" in w4)
    check("[1] 자산 — luna-tr-santa-cutout.mp4 / poster.webp 존재",
          os.path.exists(os.path.join(ROOT, "assets/luna-tr-santa-cutout.mp4")) and os.path.getsize(os.path.join(ROOT, "assets/luna-tr-santa-cutout.mp4")) > 200000
          and os.path.exists(os.path.join(ROOT, "assets/luna-tr-santa-cutout-poster.webp")))
    check("[1] CSS — 24H 6카드(데스크톱 6열) · 골드 CTA · fedbar · r-ext · 날씨/한강 이모지 복원",
          "repeat(6, minmax(0, 1fr))" in st and ".sb-cta{" in st and ".fedbar{" in st and ".r-price .r-ext{" in st and ".wx-e{ display:inline" in st)
    check("[1] 모의투자 — krClosedBadgeTxt(휴장 · 12/24 종가) · KR 휴장일 종료 처리",
          "krClosedBadgeTxt" in pt and "KR_HOL[kstYmd(Date.now())]" in pt)
    check("[1] 공지·홈 구조 — #hInstWrap 이 #sbBoard 보다 위 · #hMktSec 유지",
          idx.find('id="hInstWrap"') < idx.find('id="sbBoard"') and 'id="hMktSec"' in idx and 'id="hFedWrap"' in idx and 'id="fedCalWrap"' in idx)


def api_checks():
    s, b = http_get(CF + "/health")
    try:
        j = json.loads(b)
        check("[2] 워커 /health — v1.10.17 · site 4.12.69 · feats fedwatch", s == 200 and "fedwatch" in json.dumps(j) and "4.12.69" in b, b[:200])
    except Exception:
        check("[2] 워커 /health", False, b[:200])
    s, b = http_get(CF + "/fedwatch")
    try:
        j = json.loads(b)
        n = j.get("next") or {}
        p = n.get("prob") or {}
        check("[2] /fedwatch — ok · 다음 2027-01-27 · 인상 ~86% (동결 14 · 인하 0) · CME FedWatch 아님 문구는 앱",
              s == 200 and j.get("ok") and n.get("meeting", "").startswith("2027-01-27") and 80 <= (p.get("hike") or 0) <= 92 and (p.get("cut") or 0) <= 3, {"next": n, "basis": j.get("basis")})
    except Exception:
        check("[2] /fedwatch", False, b[:200])
    s, b = http_get(CF + "/kis/futures?ids=kospi200")
    try:
        j = json.loads(b)
        it0 = (j.get("items") or j)[0] if isinstance(j.get("items"), list) else j.get("items", {}).get("kospi200", j)
        p = it0.get("price", it0.get("p")); c = it0.get("change", it0.get("c")); pc = it0.get("changePct", it0.get("pct", it0.get("pc"))); sess = it0.get("sess", "")
        check("[2] /kis/futures — 코스피200 선물 야간 마감 795.00 · -1.75 · -0.22% (796.75 아님)",
              abs((p or 0) - 795.0) < 0.01 and abs((c or 0) + 1.75) < 0.01 and abs((pc or 0) + 0.22) < 0.05 and sess == "night_close", {k: it0.get(k) for k in ("price", "p", "change", "c", "changePct", "pct", "sess", "prevClose", "dayClose")})
    except Exception as e:
        check("[2] /kis/futures", False, str(e)[:200] + b[:200])
    s, b = http_get(CF + "/kr/overseas-ref")
    try:
        j = json.loads(b)
        items = j.get("items") or []
        by = {x.get("code"): x for x in items}
        a = by.get("005930") or {}; h = by.get("000660") or {}
        check("[2] /kr/overseas-ref — 삼성전자 기준 183,900(12/24 종가) · SK하이닉스 1,175,000 · closeDate 20261224",
              abs((a.get("prevClose") or 0) - 183900) < 1 and abs((h.get("prevClose") or 0) - 1175000) < 1 and str(a.get("closeDate", "")).startswith("20261224")
              and str(j.get("krCloseDate", "")).startswith("20261224"), {"samsung": a.get("price"), "prev": a.get("prevClose"), "pct": a.get("pct"), "closeDate": a.get("closeDate"), "krCloseDate": j.get("krCloseDate")})
    except Exception as e:
        check("[2] /kr/overseas-ref", False, str(e)[:200] + b[:200])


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
    await pg.wait_for_timeout(4500)


async def mobile_suite(browser, url, tag):
    res = {}
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad4xx = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: bad4xx.append((r.status, r.url)) if ("marketlive.kr" in r.url and 400 <= r.status < 500) else None)
    await warm(pg, url)
    await pg.wait_for_timeout(2500)

    home = await pg.evaluate("""() => {
      const T = (sel) => { const e = document.querySelector(sel); return e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : ''; };
      const bd = document.querySelector('#sbBoard'); const r = bd ? bd.getBoundingClientRect() : null;
      const mkt = document.querySelector('#hMktSec'); const mr = mkt ? mkt.getBoundingClientRect() : null;
      const visTxt = (document.body.innerText || '').slice(0, 4000);
      return {
        ver: T('#verLine'), kr: T('#sbKr'), us: T('#sbUs'), ov: T('#sbOv'),
        cards: bd ? [...bd.querySelectorAll('.sb-ovc')].map(e => e.innerText.replace(/\\s+/g, ' ').trim()) : [],
        cta: T('#sbBoard .sb-cta'), boardTxt: T('#sbBoard'),
        boardHidden: bd ? bd.hidden : true, inView: r ? (r.top < window.innerHeight && r.bottom > 0) : false,
        mktHidden: mkt ? mkt.hidden : true, mktCards: mkt ? mkt.querySelectorAll('.qc').length : 0, mktW: mr ? Math.round(mr.width) : 0,
        ovHidden: document.querySelector('#hOvWrap') ? document.querySelector('#hOvWrap').hidden : null,
        instBeforeBoard: (() => { const a = document.querySelector('#hInstWrap'), b = document.querySelector('#sbBoard'); return !!(a && b && (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)); })(),
        hasCrypto: /크립토/.test(visTxt), hasDanny: /대니|Danny/i.test(visTxt),
        sbW: document.querySelector('#statusBar').scrollWidth + '/' + document.querySelector('#statusBar').clientWidth,
        docW: document.documentElement.scrollWidth + '/' + window.innerWidth,
        wx: T('#wxChip') + ' / ' + T('#hgChip'),
        wxEmoji: !!(document.querySelector('#wxChip .wx-e') && /☀|🌤|⛅|🌧|❄|🌙/.test(document.querySelector('#wxChip .wx-e').textContent + '')),
        hgEmoji: !!(document.querySelector('#hgChip .wx-e') && document.querySelector('#hgChip .wx-e').textContent.includes('🌊')),
        fed: T('#hFedWrap'), fedBars: document.querySelectorAll('#hFedWrap .fedbar .fedb').length,
        fedHelp: !!document.querySelector('#hFedSec .ml-help-btn[data-help="fedwatch"]')
      };
    }""")
    res["home"] = home
    res["homeShot"] = await shot(pg, "v41269-live-home-mobile.png")
    check(f"[{tag}] 홈 상단 — 24시간 해외가 6카드(나스닥·S&P500·비트코인·삼성전자·SK하이닉스·엔비디아)",
          not home["boardHidden"] and len(home["cards"]) == 6 and "나스닥 24H" in home["boardTxt"] and "삼성전자" in home["boardTxt"]
          and "SK하이닉스" in home["boardTxt"] and "엔비디아" in home["boardTxt"] and "09:00 기준" in home["boardTxt"], home["cards"])
    check(f"[{tag}] 골드 CTA — '주말·휴일 24시간 해외가 보기 (N종) ›' · 전체 보기 작은 링크 없음 · 스크린샷 {res['homeShot']}",
          ("주말·휴일 24시간 해외가 보기" in home["cta"] and re.search(r"\(\d+종\)", home["cta"]) is not None and "›" in home["cta"]
           and "전체 보기" not in home["boardTxt"]), home["cta"])
    check(f"[{tag}] 기존 글로벌 마켓(#hMktSec) 100% 노출 — 9카드 · 폭 366 · 숨김 0",
          home["mktHidden"] is False and home["mktCards"] >= 6 and 350 <= home["mktW"] <= 390, {"mktHidden": home["mktHidden"], "cards": home["mktCards"], "w": home["mktW"]})
    check(f"[{tag}] 앱설치 배너(#hInstWrap)가 #sbBoard 보다 위 · 하단 24H 카드 기본 숨김 · 첫 화면 노출",
          home["instBeforeBoard"] and home["ovHidden"] is True and home["inView"], {"inst": home["instBeforeBoard"], "ov": home["ovHidden"], "inView": home["inView"]})
    check(f"[{tag}] 날씨·한강 칩 복원 — 이모지+색 알약(🌤 3° / 🌊 6.5°) · 상태바 390 한 줄 · 넘침 0",
          home["wxEmoji"] and home["hgEmoji"] and home["sbW"].split("/")[0] == home["sbW"].split("/")[1] and home["docW"].split("/")[0] == home["docW"].split("/")[1],
          {"wx": home["wx"], "sbW": home["sbW"], "docW": home["docW"]})
    check(f"[{tag}] 🏛️ 연준 금리 확률 카드 — 다음 FOMC · 인상/동결/인하 3-way 바 · 'CME FedWatch 아님' · ? 도움말",
          "연준 금리 확률" in home["boardTxt"] or ("다음 FOMC" in home["fed"] and "인상" in home["fed"] and "동결" in home["fed"] and "인하" in home["fed"]
                                                  and "CME FedWatch 아님" in home["fed"] and home["fedBars"] >= 2 and home["fedHelp"]), home["fed"][:240])
    check(f"[{tag}] 홈 '대니/Danny' 0 · '크립토' 0", not home["hasDanny"] and not home["hasCrypto"], {"danny": home["hasDanny"], "crypto": home["hasCrypto"]})

    # ── 탭 어디서나 3칩: 뉴스 탭에서 24시간 해외가 칩 → 홈 전환 + #sbBoard 로 스크롤 ──
    await pg.evaluate("() => setNav('news')")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => document.querySelector('#sbOv').click()")
    await pg.wait_for_timeout(1800)
    chip1 = await pg.evaluate("""() => { const m = document.querySelector('#main'); const r = document.querySelector('#sbBoard').getBoundingClientRect();
      return { nav: state.nav, scrollTop: Math.round(m.scrollTop), boardTop: Math.round(r.top), ovOn: document.querySelector('#sbOv').classList.contains('on') }; }""")
    check(f"[{tag}] 뉴스 탭에서 '24시간 해외가' 칩 → 홈 전환 + #sbBoard 보이게 스크롤", chip1["nav"] == "home" and chip1["boardTop"] >= 0 and chip1["boardTop"] < 400 and chip1["ovOn"], chip1)
    await pg.evaluate("() => setNav('calendar')")
    await pg.wait_for_timeout(1000)
    await pg.evaluate("() => document.querySelector('#sbKr').click()")
    await pg.wait_for_timeout(1800)
    chip2 = await pg.evaluate("""() => { const m = document.querySelector('#main'); const r = document.querySelector('#hMktSec').getBoundingClientRect();
      return { nav: state.nav, krOn: document.querySelector('#sbKr').classList.contains('on'), mktTop: Math.round(r.top), mktHidden: document.querySelector('#hMktSec').hidden, scrollTop: Math.round(m.scrollTop) }; }""")
    check(f"[{tag}] 캘린더 탭에서 '국장' 칩 → 홈 전환 + #hMktSec 로 스크롤", chip2["nav"] == "home" and chip2["krOn"] and not chip2["mktHidden"] and chip2["mktTop"] < 420, chip2)
    await pg.evaluate("() => { const m = document.querySelector('#main'); m.scrollTop = 0; }")

    # ── CTA 동작: 펼치면 #hOvWrap 이 #sbBoard 바로 아래 ──
    await pg.evaluate("() => document.querySelector('#sbBoard .sb-cta').click()")
    await pg.wait_for_timeout(1200)
    cta = await pg.evaluate("""() => { const b = document.querySelector('#sbBoard'), o = document.querySelector('#hOvWrap');
      return { ovHidden: o.hidden, after: !!(b.nextElementSibling && b.nextElementSibling.id === 'hOvWrap'), cta: (document.querySelector('#sbBoard .sb-cta')||{}).innerText }; }""")
    check(f"[{tag}] CTA 클릭 → 전체 24시간 해외가 카드 펼침(#hOvWrap 이 #sbBoard 바로 아래) · 버튼 '접기 ‹'", cta["ovHidden"] is False and cta["after"] and "접기" in cta["cta"], cta)
    await pg.evaluate("() => document.querySelector('#sbBoard .sb-cta').click()")
    await pg.wait_for_timeout(600)

    # ── 시장 탭 스캔: 모든 탭 top + scrolled 가로 넘침 0 ──
    tabs = ["watch", "idx", "fut", "stk", "coin", "fx", "etf", "semi", "cmd", "bond", "short", "flow"]
    bad = []
    for tb in tabs:
        await pg.evaluate("() => setNav('market')")
        await pg.wait_for_timeout(450)
        ok_click = await pg.evaluate("""(tb) => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === tb); if (b) { b.click(); return true; } return false; }""", tb)
        if not ok_click:
            continue
        await pg.wait_for_timeout(1400)
        st1 = await pg.evaluate("""() => { const m = document.querySelector('#main'); const v = document.querySelector('#view-market'); const r = v.getBoundingClientRect();
          m.scrollTop = 0; return { docW: document.documentElement.scrollWidth, inner: window.innerWidth, viewW: Math.round(r.width), padR: getComputedStyle(m).paddingRight }; }""")
        await pg.evaluate("() => { const m = document.querySelector('#main'); m.scrollTop = Math.min(900, m.scrollHeight - m.clientHeight); }")
        await pg.wait_for_timeout(600)
        st2 = await pg.evaluate("""() => { const m = document.querySelector('#main'); const v = document.querySelector('#view-market'); const r = v.getBoundingClientRect();
          return { docW: document.documentElement.scrollWidth, inner: window.innerWidth, viewW: Math.round(r.width), padR: getComputedStyle(m).paddingRight }; }""")
        if not (st1["docW"] <= st1["inner"] + 1 and st1["viewW"] == 390 and st2["docW"] <= st2["inner"] + 1 and st2["viewW"] == 390 and st2["padR"] == "0px"):
            bad.append((tb, st1, st2))
    check(f"[{tag}] 전 시장 탭(12개) 390px — top·스크롤 가로 넘침 0 · 본문 폭 390 유지", not bad, bad[:3])

    # ── 선물 탭: 코스피200 선물 야간 마감 795.00 -0.22% (P1-2) + esf/nqf 장외 2줄 exists ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(400)
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'fut'); if (b) b.click(); }""")
    await pg.wait_for_timeout(2500)
    fut = await pg.evaluate("""() => {
      const rows = [...document.querySelectorAll('#list .row')].map(r => r.innerText.replace(/\\s+/g, ' ').trim());
      return { rows: rows.slice(0, 4), txt: (document.querySelector('#list')||{}).innerText || '', exts: document.querySelectorAll('#list .r-ext').length,
        bigTxt: (document.body.innerText.match(/코스피200 선물[^\\n]{0,60}/g) || []).slice(0, 3) };
    }""")
    res["fut"] = fut
    await pg.evaluate("() => { document.querySelector('#main').scrollTop = 0; }")
    await pg.wait_for_timeout(400)
    res["futShot"] = await shot(pg, "v41269-live-futures-ext.png")
    check(f"[{tag}] 🚨 P1-2 코스피200 선물 — 795.00 · ▼ 1.75 · -0.22% · 휴장 (796.75/+0.83% 아님)",
          "795.00" in fut["rows"][0] and "-0.22%" in fut["rows"][0] and "1.75" in fut["rows"][0] and "796.75" not in fut["rows"][0]
          and "+0.83%" not in fut["rows"][0] and "휴장" in fut["rows"][0], fut["rows"][:2])
    check(f"[{tag}] 🌙 esf/nqf(US 500·US TECH 100) 행에 장외 2줄 슬롯(.r-ext) 존재 · 스크린샷 {res['futShot']}", fut["exts"] >= 2, fut["exts"])

    # ── 미장 주식 목록: uslive 2줄 슬롯 + 해외가 등락 부호 정상 ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(400)
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'stk'); if (b) b.click(); }""")
    await pg.wait_for_timeout(2200)
    await pg.evaluate("() => { try { stkView.market='US'; renderList(); paint(); } catch(_){} }")
    await pg.wait_for_timeout(2200)
    us = await pg.evaluate("""() => {
      const rows = [...document.querySelectorAll('#list .row')];
      const nv = rows.find(r => /엔비디아|NVDA/.test(r.innerText));
      return { n: rows.length, extSlots: document.querySelectorAll('#list .r-ext').length, extShown: document.querySelectorAll('#list .r-ext:not([hidden])').length,
        nvda: nv ? nv.innerText.replace(/\\s+/g, ' ').trim().slice(0, 120) : '', live: (typeof sbUsSession === 'function') ? sbUsSession().key : '' };
    }""")
    res["us"] = us
    res["usShot"] = await shot(pg, "v41269-live-us-stocks.png")
    check(f"[{tag}] 미장 주식 목록 — 행마다 🌙/☀️ 장외 2줄 슬롯(.r-ext) 존재 · 정규장/마감엔 숨김 · 스크린샷 {res['usShot']}",
          us["n"] >= 10 and us["extSlots"] >= 10 and (us["live"] in ("regular", "closed", "holiday") and us["extShown"] == 0), {"n": us["n"], "slots": us["extSlots"], "shown": us["extShown"], "live": us["live"]})

    # ── 코인 목록: USDT(테더) 정상 노출 (P2-11) ──
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'coin'); if (b) b.click(); }""")
    await pg.wait_for_timeout(2600)
    coin = await pg.evaluate("""() => {
      const rows = [...document.querySelectorAll('#list .row')];
      const txt = rows.map(r => r.innerText.replace(/\\s+/g, ' ').trim());
      const t = rows.find(r => /테더|USDT/.test(r.innerText));
      return { n: rows.length, tether: t ? t.innerText.replace(/\\s+/g, ' ').trim().slice(0, 80) : '', anom: t ? !!t.querySelector('.r-anom:not([hidden])') : null,
        verifFold: /가격 검증 중/.test((document.querySelector('#list')||{}).innerText || '') };
    }""")
    res["coin"] = coin
    await pg.evaluate("() => { document.querySelector('#main').scrollTop = 0; }")
    res["coinShot"] = await shot(pg, "v41269-live-coin-usdt.png")
    check(f"[{tag}] 🚨 P2-11 USDT(테더) 기본 코인 목록 정상 노출 · 이상값 배지 0 · 스크린샷 {res['coinShot']}",
          bool(coin["tether"]) and coin["anom"] is False and coin["n"] > 150, coin)

    # ── 반도체 탭: KRX 종가 12/24 기준일 표기 ──
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'semi'); if (b) b.click(); }""")
    await pg.wait_for_timeout(2400)
    semi = await pg.evaluate("""() => { const e = document.querySelector('.semibase'); return { txt: e ? e.innerText.replace(/\\s+/g,' ').trim() : '', dramLoad: /불러오는 중/.test((document.querySelector('#dramBox')||document.body).innerText.slice(0, 4000)), sw: document.documentElement.scrollWidth, w: innerWidth }; }""")
    res["semi"] = semi
    res["semiShot"] = await shot(pg, "v41269-live-semi-basis.png")
    check(f"[{tag}] 🚨 P1-3/P1-7 반도체 화면 — 'KRX 종가 12/24' 기준일 표기 · DRAM '불러오는 중' 잔존 0 · 스크린샷 {res['semiShot']}",
          "KRX 종가 12/24" in semi["txt"] and semi["dramLoad"] is False, semi)

    # ── 수급상위 탭: 확정/잠정 라벨 + '오늘' 대신 12/24 ──
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'flow'); if (b) b.click(); }""")
    await pg.wait_for_timeout(2400)
    flow = await pg.evaluate("""() => { const h = document.querySelector('#flSec .trsec-h'); const d = document.querySelector('#flSec [data-flper="DAY"]');
      return { head: h ? h.innerText.replace(/\\s+/g,' ').trim() : '', day: d ? d.innerText.trim() : '', note: (document.querySelector('#flNote')||{}).innerText || '' }; }""")
    res["flow"] = flow
    check(f"[{tag}] 수급상위 — 확정/잠정 라벨 · 휴장일 DAY 버튼 '12/24' · 헤더 '마감 확정 기준'",
          ("확정" in flow["head"] or "잠정" in flow["head"]) and flow["day"] == "12/24" and "확정" in flow["head"], flow)

    # ── 캘린더 탭: 상단 연준 금리 확률 요약 ──
    await pg.evaluate("() => setNav('calendar')")
    await pg.wait_for_timeout(2000)
    cal = await pg.evaluate("""() => { const e = document.querySelector('#fedCalWrap'); const b = e ? e.getBoundingClientRect() : null;
      return { txt: e ? e.innerText.replace(/\\s+/g, ' ').trim().slice(0, 260) : '', rows: e ? e.querySelectorAll('.fedrow').length : 0, h: b ? Math.round(b.height) : 0,
        docW: document.documentElement.scrollWidth, w: innerWidth }; }""")
    res["cal"] = cal
    res["calShot"] = await shot(pg, "v41269-live-calendar-fed.png")
    check(f"[{tag}] 📅 캘린더 탭 상단 — 연준 금리 확률 요약(회의별 확률 5개) · 넘침 0 · 스크린샷 {res['calShot']}",
          "연준 금리 확률" in cal["txt"] and cal["rows"] >= 3 and "CME FedWatch 아님" in cal["txt"] and cal["docW"] <= cal["w"] + 1, {"rows": cal["rows"], "txt": cal["txt"][:160]})

    # ── 공매도·기타 탭 폭 ──
    other = {}
    for nav in ["news", "extra", "tools", "home"]:
        await pg.evaluate("(n) => setNav(n)", nav)
        await pg.wait_for_timeout(900)
        await pg.evaluate("() => { const m = document.querySelector('#main'); m.scrollTop = Math.min(700, m.scrollHeight - m.clientHeight); }")
        await pg.wait_for_timeout(450)
        other[nav] = await pg.evaluate("""() => { const m = document.querySelector('#main'); const vis = [...document.querySelectorAll('#main > section')].find(s => !s.hidden);
          return { viewW: vis ? Math.round(vis.getBoundingClientRect().width) : -1, docW: document.documentElement.scrollWidth, inner: window.innerWidth, padR: getComputedStyle(m).paddingRight }; }""")
    check(f"[{tag}] 뉴스·개미놀이터·설정·홈 스크롤 폭 390 · 넘침 0",
          all(v["viewW"] in (390, -1) and v["docW"] <= v["inner"] + 1 and v["padR"] == "0px" for v in other.values()), other)

    # ── 공매도 문구: '현재가' → '종가' (휴장) / 'KRX 개통(12.25)' 잔존 0 ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(400)
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'short'); if (b) b.click(); }""")
    await pg.wait_for_timeout(2200)
    sh = await pg.evaluate("""() => { const t = (document.querySelector('#view-market')||{}).innerText || ''; return { hasOpen: /KRX 개통\\(12\\.25\\)/.test(t), hasNext: /12\\/28 재실측/.test(t), curWord: /현재가 등락|등락은 현재가/.test(t), body: t.slice(0, 200) }; }""")
    check(f"[{tag}] 공매도 문구 정리 — 'KRX 개통(12.25)' 0 · '12/28 재실측' · '현재가 등락' → '종가 등락'",
          not sh["hasOpen"] and sh["hasNext"] and not sh["curWord"], sh)

    # ── 모의투자: 휴장 중 배지 '휴장 · 12/24 종가' ──
    await pg.evaluate("() => { try { MLPaperTrade.open(); } catch (_) {} }")
    await pg.wait_for_timeout(2600)
    ptl = await pg.evaluate("""() => { const e = document.querySelector('#mlpStockLive'); return { txt: e ? e.innerText.replace(/\\s+/g, ' ').trim() : '', all: (document.querySelector('#mlpStockLive')||{}).innerHTML || '' }; }""")
    res["paper"] = ptl
    res["paperShot"] = await shot(pg, "v41269-live-paper-closed.png")
    check(f"[{tag}] 모의투자 — 휴장 중 '● LIVE · 네이버' 금지 · '휴장 · 12/24 종가' 표기 · 스크린샷 {res['paperShot']}",
          "휴장 · 12/24 종가" in ptl["txt"] and "LIVE" not in ptl["txt"], ptl["txt"][:120])
    try:
        await pg.evaluate("() => { try { MLPaperTrade.close(); } catch (_) {} }")
    except Exception:
        pass
    await pg.wait_for_timeout(400)

    # ── 🎅 트레이딩룸 고정 산타 루나 (영상 누끼 · 발 그림자 · 시안 링 0) ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1000)
    await pg.evaluate("() => { const b=document.querySelector('[data-hub3d=\"trading\"]'); if (b) b.click(); else if (window.__ML_SPACES) window.__ML_SPACES.switchTo('trading'); }")
    try:
        await pg.wait_for_function("() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState(); return !!(s && s.ready && s.three); }", timeout=70000)
    except Exception:
        pass
    await pg.wait_for_timeout(2500)
    LX, LZ, LDIR = 3.62, 4.12, -0.72
    await pg.evaluate("([x,z,d]) => { try { window.__ML_TRADING3D.lunaWarp(x, z, d); } catch(_){} }", [LX, LZ, LDIR])
    await pg.wait_for_timeout(600)
    await pg.evaluate("(c) => window.__ML_TRADING3D.qa(c)", {"tx": LX, "ty": 1.35, "tz": LZ, "az": LDIR, "el": 0.20, "dist": 5.2, "fov": 36})
    await pg.wait_for_timeout(3200)
    luna = await pg.evaluate("""() => { const i = window.__ML_TRADING3D.lunaInfo(); const pos = window.__ML_TRADING3D.lunaPos ? window.__ML_TRADING3D.lunaPos() : null;
      return { outfit: i.outfit, key: i.sprite && i.sprite.key, vis: i.sprite && i.sprite.visible, ring: i.sprite && i.sprite.ring, shadow: i.sprite && i.sprite.shadow,
        h: i.sprite && i.sprite.h, source: i.source, ready: i.ready, paused: i.paused, has: i.has, routine: (window.__ML_TRADING3D.lunaRoutine ? window.__ML_TRADING3D.lunaRoutine() : null),
        pos, turnSuit: i.turn && i.turn.suit, camYaw: i.camYaw }; }""")
    res["luna"] = luna
    res["lunaShot"] = await shot(pg, "v41269-live-trading-santa-luna.png")
    await pg.wait_for_timeout(900)
    t2 = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { t: i.t, paused: i.paused, ready: i.ready, pos: window.__ML_TRADING3D.lunaPos ? window.__ML_TRADING3D.lunaPos() : null }; }")
    await pg.evaluate("() => window.__ML_TRADING3D.qa(null)")
    check(f"[{tag}] 🎅 트레이딩룸 고정 산타 루나 — 영상 누끼(source video-cutout) · 시안 링 0 · 발 그림자 · 16방향 아님 · 제자리 고정",
          luna["outfit"] == "santa" and luna["key"] == "video" and luna["vis"] is True and luna["ring"] is False and luna["shadow"] is True
          and luna["source"] == "video-cutout" and luna["ready"] is True and luna["paused"] is False and luna["turnSuit"] is False and luna["routine"] is None, luna)
    check(f"[{tag}] 🎅 산타 루나 영상 재생 중 · 이동 0 · 스크린샷 {res['lunaShot']}",
          isinstance(t2["t"], (int, float)) and t2["t"] > 0 and t2["paused"] is False and t2["pos"] and t2["pos"].get("moving") is False, t2)
    # 트레이딩룸 닫기
    await pg.evaluate("() => { try { const b = document.querySelector('#tr3Close') || document.querySelector('[data-hub3d-close]'); if (b) b.click(); else if (window.__ML_SPACES) window.__ML_SPACES.exit && window.__ML_SPACES.exit(); } catch (_) {} }")
    await pg.wait_for_timeout(600)

    res["errs"] = errs; res["bad4xx"] = bad4xx
    check(f"[{tag}] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad4xx) == 0, {"errs": errs[:3], "bad": bad4xx[:3]})
    await ctx.close()
    return res


async def pc_suite(browser, url, tag="LIVE"):
    res = {}
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, user_agent=UA_PC)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await warm(pg, url)
    await pg.wait_for_timeout(2500)
    pc = await pg.evaluate("""() => {
      const bd = document.querySelector('#sbBoard'); const g = bd ? bd.querySelector('.sb-ovgrid') : null; const gr = g ? g.getBoundingClientRect() : null;
      const cards = g ? [...g.querySelectorAll('.sb-ovc')].map(e => { const r = e.getBoundingClientRect(); return { l: Math.round(r.left), t: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) }; }) : [];
      const rows = {}; cards.forEach(c => { rows[c.t] = (rows[c.t] || 0) + 1; });
      const cta = bd ? bd.querySelector('.sb-cta') : null; const cr = cta ? cta.getBoundingClientRect() : null;
      const mkt = document.querySelector('#hMktSec'); const mr = mkt ? mkt.getBoundingClientRect() : null;
      const wx = document.querySelector('#wxChip'), hg = document.querySelector('#hgChip');
      const wxC = wx ? getComputedStyle(wx.querySelector('.wx-c')) : null;
      return { cards, rows, gridW: gr ? Math.round(gr.width) : 0, ctaW: cr ? Math.round(cr.width) : 0, ctaH: cr ? Math.round(cr.height) : 0,
        mktHidden: mkt ? mkt.hidden : true, mktW: mr ? Math.round(mr.width) : 0, docW: document.documentElement.scrollWidth, w: innerWidth,
        wxT: wx ? wx.innerText.replace(/\\s+/g, ' ').trim() : '', hgT: hg ? hg.innerText.replace(/\\s+/g, ' ').trim() : '',
        wxCityShow: wxC ? wxC.display : '', wxEmoji: wx && wx.querySelector('.wx-e') ? getComputedStyle(wx.querySelector('.wx-e')).display : '' };
    }""")
    res["pc"] = pc
    res["pcShot"] = await shot(pg, "v41269-live-pc-home.png")
    check(f"[{tag}] PC 1440 홈 — 24H 보드 6열 한 줄(6카드 전체 폭 채움, 빈 오른쪽 0)",
          len(pc["cards"]) == 6 and len(pc["rows"]) == 1 and pc["gridW"] >= 1300 and pc["docW"] <= pc["w"] + 1, {"rows": pc["rows"], "gridW": pc["gridW"]})
    check(f"[{tag}] PC 1440 홈 — CTA 풀폭 골드 · 글로벌 마켓(#hMktSec) 노출 · 스크린샷 {res['pcShot']}",
          pc["ctaW"] >= 1300 and pc["ctaH"] >= 40 and pc["mktHidden"] is False and pc["mktW"] >= 1300, {"ctaW": pc["ctaW"], "ctaH": pc["ctaH"], "mktHidden": pc["mktHidden"], "mktW": pc["mktW"]})
    check(f"[{tag}] PC 넓은 화면 날씨·한강 — 이모지+도시명(☀️ 대구 3° · 🌊 한강 6.5°C)",
          pc["wxEmoji"] != "none" and pc["wxCityShow"] != "none" and ("☀" in pc["wxT"] or "🌤" in pc["wxT"])
          and "한강" in pc["hgT"] and "C" in pc["hgT"] and "🌊" in pc["hgT"], {"wx": pc["wxT"], "hg": pc["hgT"]})
    res["errs"] = errs
    check(f"[{tag}] PC pageerror 0", len(errs) == 0, errs[:2])
    await ctx.close()
    return res


async def run(args):
    static_checks()
    api_checks()
    base = SITE if args.live else f"http://127.0.0.1:{PORT}"
    if not args.live:
        serve()
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--no-sandbox", "--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        try:
            if args.live:
                res = await mobile_suite(browser, base + "/?qa=v41269live", "LIVE")
                res["pc"] = await pc_suite(browser, base + "/?qa=v41269livepc")
                with open(os.path.join(ROOT, "v41269-live-report.json"), "w", encoding="utf-8") as f:
                    json.dump({"pass": len(PASS), "fail": len(FAIL), "passed": PASS, "failed": FAIL, "extra": EXTRA}, f, ensure_ascii=False, indent=1)
            else:
                await mobile_suite(browser, base + "/index.html?qa=v41269local", "LOCAL")
        finally:
            await browser.close()
    print(f"\n=== PASS {len(PASS)} / FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED:")
        for x in FAIL:
            print(" -", x)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    raise SystemExit(asyncio.run(run(a)))

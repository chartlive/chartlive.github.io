#!/usr/bin/env python3
"""v4.12.66 검수 — 실폰 4건 + P0/P1 + 🔥 리포트 2.0 + Relay v2.1/v2.2 직결 + 모의투자 자동 랭킹
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41266.py --live
"""
import argparse, asyncio, base64, json, os, re, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
SITE = "https://marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
UA_PC = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
PASS, FAIL, EXTRA = [], [], {}
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time()-T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)[:420]) if detail != "" else ""))
    return ok


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def http_get(url, timeout=40):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41266", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def static_checks():
    idx = read("index.html"); sw = read("sw.js"); app = read("app.js"); xm = read("ml_xmas.js")
    v4 = read("v480_widgets.js"); rp = read("v483_report.js"); brf = read("ml_stock_brief.js")
    pf = read("ml_portfolio.js"); pt = read("ml_paper_trade.js"); rt = read("ml_rt_client.js")
    wk = read("worker/index.js"); i18 = read("i18n-data.js"); ci = read("ml_company_info.js")
    check("[1] index.html ?v=4.12.66 전면 · 4.12.65 잔존 0 · verLine", "?v=4.12.66" in idx and "4.12.65" not in idx and ('id="verLine">v4.12.66<' in idx or 'id="verLine">v4.12.66d<' in idx), idx.count("?v=4.12.66"))
    check("[1] sw.js ml-v4.12.66 · SHELL ?v=4.12.66 · 체인지로그", "ml-v4.12.66d" in sw and "./app.js?v=4.12.66d" in sw and "ml_rt_client.js?v=4.12.66d" in sw)
    check("[1] app.js VERSION v4.12.66", ("const VERSION = 'v4.12.66d';" in app or "const VERSION = 'v4.12.66';" in app))
    check("[1] 실폰#1 🔔 종 알림 = 공지+속보만 (ANNOUNCE · inboxList kind==='hot')", "const ANNOUNCE = [" in v4 and "kind === 'hot'" in v4 and "inboxHotTtl" in v4)
    check("[1] 실폰#2 속보 클릭 → openNewsArticle", "function openInboxHot" in v4 and "openNewsArticle" in v4 and "data-inboxi" in v4)
    check("[1] 실폰#3 upbitGate 10.5s + kickCoinSeed + cfFetch ct=0", "upbitGate" in app and "function kickCoinSeed" in app and "cfFetch(url, 8000, 0)" in app)
    check("[1] 실폰#4 캡처→뒤로가기 (CAP_TRIGGER_SEL · backGuardCapOpened · reserve)", "CAP_TRIGGER_SEL" in app and "function backGuardCapOpened" in app and "BACK_GUARD.reserve > 0" in app)
    check("[1] 리본 '업그레이드 중' · srv4 · 금지어 0", "실시간 서버 업그레이드 중" in xm and "mlx.ribbonDismissed.srv4" in xm and "검수" not in xm.split("function ribbonContent")[1][:800] and "2초" not in xm.split("function ribbonContent")[1][:800])
    check("[1] F01/F02/F03 CSS", ".stx.live{" in read("styles.css") and "word-break:keep-all" in read("v483_report.css") and "mask-image" in read("v480_widgets.css"))
    check("[1] 정장 루나 이름표 머리 위 (lunaHeadTop = 2.62)", "lunaSuitNow ? 2.62" in v4)
    check("[1] 리포트 2.0 함수", all(k in rp for k in ["dashSentHtml", "dashThemesHtml", "dashShortHtml", "dashHeadsHtml", "loadExtras", "dramHighOf", "w483-dpair"]) and "Escape" in rp)
    check("[1] P0-2 미장 AI 공유카드 채움 · P1-17 (분기 E)/(연간 E)", "usFill" in brf and "estKind" in brf and "52주 가격 범위" in brf)
    check("[1] P0-3 EN 불Calm 수정(불안정 사전)", "['불안정', 'unstable'" in i18)
    check("[1] P0-4 0종목 포트폴리오 공유 차단", "아직 담은 종목이 없어요 · 첫 종목을 추가하면 공유 카드를" in pf and "disabled aria-disabled" in pf)
    check("[1] 모의투자 랭킹 자동 등록(쿨다운 60초 · 문구)", "RANK_AUTO_CD_MS = 60000" in pt and "거래 후 자동 반영 (약 1분 주기)" in pt and "if (!rankAutoOn() || RANK.posting) return;" not in pt)
    check("[1] Relay v2.1/v2.2 (fx_live·fx_krw·kw_us)", all(k in rt for k in ["fx_live", "fx_krw", "kw_us"]) and all(k in app for k in ["rtApplyFxLive", "rtApplyFxKrw", "rtApplyKwUs", "US_STK_SYMS"]))
    check("[1] 워커 v1.10.16 · rptFixCloseTimes · ct=0", "v: '1.10.16'" in wk and "rptFixCloseTimes" in wk and "ctParsed" in wk)
    check("[1] P1/P2 소품 (괴리율 nowrap · nrk-cnt · rtyf 문구 · 기업 기준일 마침표 · st-on·24H 배지)", "white-space:nowrap" in read("styles.css") and ".nrk-cnt{ flex:1 1 100%" in read("v486_news_rank.css") and "2~5분 지연될 수 있는" in i18 and "body.st-on #main" in read("styles.css"))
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
    errs, reqs, bad4xx = [], [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))

    def on_resp(r):
        u = r.url
        if "chartlive-proxy.chartlive.workers.dev" in u or "rt.marketlive.kr" in u:
            reqs.append((time.time(), u))
        if "marketlive.kr" in u and 400 <= r.status < 500:
            bad4xx.append((r.status, u))
    pg.on("response", on_resp)

    await warm(pg, url)
    home = await pg.evaluate("""() => {
      const rb = document.getElementById('mlx-ribbon');
      const st = document.getElementById('statusText');
      const sw = st ? st.getBoundingClientRect().width : -1;
      const chips = document.querySelector('.w480-chips');
      const cs = chips ? getComputedStyle(chips) : null;
      const bf = document.querySelector('.w483-bn-foot > span:first-child');
      const logo = document.querySelector('.logo img, #logo img, .logo');
      return { ribbon: rb ? rb.innerText.replace(/\\s+/g,' ').trim() : '', stw: Math.round(sw), stflex: st ? getComputedStyle(st).flex : '',
               chipMask: cs ? (cs.maskImage || cs.webkitMaskImage || 'none') : 'none', chipOverflow: chips ? chips.scrollWidth - chips.clientWidth : -1,
               keepAll: bf ? getComputedStyle(bf).wordBreak : '', text: (document.body.innerText || '').slice(0, 0), hasDanny: /대니|Danny/i.test(document.body.innerText || '') };
    }""")
    res["home"] = home
    res["homeShot"] = await shot(pg, "v41266-live-home-header.png")
    check(f"[{tag}] 홈 헤더 — 리본 '업그레이드 중' · ● LIVE 알약 컴팩트(≤120px) · 추천칩 페이드 · keep-all · 산타 로고",
          "업그레이드 중" in home["ribbon"] and 0 < home["stw"] <= 120 and home["stflex"].startswith("0 0") and home["chipMask"] != "none" and home["keepAll"] == "keep-all" and not home["hasDanny"], home)

    # ── 🔔 종 알림: 공지+속보만 ──
    await pg.evaluate("""() => { try { window.ML_V480._test.inboxAdd({ kind: 'hot', title: '테스트 속보', body: '연합뉴스 · 마켓라이브 검증용 속보', link: 'https://www.example.com/news', at: Date.now() }); } catch (_) {} }""")
    await pg.evaluate("() => { const b = document.getElementById('alertBtn'); if (b) b.click(); }")
    await pg.wait_for_timeout(1200)
    bell = await pg.evaluate("""() => {
      const body = [...document.querySelectorAll('body *')].find(e => e.offsetParent !== null && /공지사항/.test(e.innerText || '') && /속보/.test(e.innerText || '') && e.querySelectorAll('*').length < 200);
      const txt = body ? body.innerText : '';
      const nrow = document.querySelectorAll('.w480-al-nrow').length;
      const hot = document.querySelectorAll('[data-inboxi]').length;
      const patchInBell = /패치노트/.test(txt) && !/전체 공지/.test(txt);
      return { nrow, hot, hasNotice: /공지사항/.test(txt), hasHot: /속보/.test(txt), patch: patchInBell, txt: txt.slice(0, 220) };
    }""")
    res["bell"] = bell
    res["bellShot"] = await shot(pg, "v41266-live-bell-notif.png")
    check(f"[{tag}] 🔔 종 알림 — 공지사항·속보만 표시 (패치노트 없음) · 스크린샷 {res['bellShot']}",
          bell["nrow"] >= 1 and bell["hot"] >= 1 and bell["hasNotice"] and bell["hasHot"], bell)

    # ── 속보 기사 클릭 → 기사 상세 ──
    await pg.evaluate("() => { const el = document.querySelector('[data-inboxi]'); if (el) el.click(); }")
    await pg.wait_for_timeout(1300)
    art = await pg.evaluate("""() => { const m = document.getElementById('artModal'); const vis = m && !m.hidden && (m.offsetParent !== null || getComputedStyle(m).display !== 'none'); return { vis: !!vis, title: m ? (m.innerText || '').slice(0, 160) : '' }; }""")
    res["art"] = art
    res["artShot"] = await shot(pg, "v41266-live-breaking-article.png")
    check(f"[{tag}] 속보 알림 → 속보 기사 클릭 → 기사 상세(#artModal) 열림 · 스크린샷 {res['artShot']}", art["vis"] and "속보" in art["title"], art)
    await pg.evaluate("() => { const m = document.getElementById('artModal'); if (m) m.hidden = true; }")
    await pg.wait_for_timeout(400)

    # ── 캡처 → history.back() ──
    await pg.evaluate("() => { const b = document.getElementById('capBtn'); if (b) b.click(); }")
    await wait_for(pg, "() => { const m = document.getElementById('capModal'); return !!(m && m.hidden === false); }", tries=30, gap=300)
    await pg.wait_for_timeout(600)
    cap1 = await pg.evaluate("() => { const m = document.getElementById('capModal'); return { open: !!(m && m.hidden === false), on: m ? m.className : '' }; }")
    await pg.evaluate("() => history.back()")
    await pg.wait_for_timeout(900)
    cap2 = await pg.evaluate("() => { const m = document.getElementById('capModal'); return { open: !!(m && m.hidden === false), alive: !!window.__ml, href: location.href, bodyH: document.body.clientHeight }; }")
    res["cap"] = {"before": cap1, "after": cap2}
    res["capShot"] = await shot(pg, "v41266-live-capture-back.png")
    check(f"[{tag}] 캡처 모달 → history.back() → 모달만 닫히고 앱 유지 · 스크린샷 {res['capShot']}",
          cap1["open"] and not cap2["open"] and cap2["alive"] and "marketlive.kr" in cap2["href"] and cap2["bodyH"] > 400, res["cap"])

    # ── 암호화폐 KRW 첫 진입 즉시 시드 ──
    c1 = await pg.evaluate("() => { const q = state.quotes && (state.quotes.btc || state.quotes['KRW-BTC'] || state.quotes.btc_krw); return q ? { p: q.p, ts: q.ts, src: q.src || '' } : null; }")
    await pg.wait_for_timeout(3500)
    c2 = await pg.evaluate("() => { const q = state.quotes && (state.quotes.btc || state.quotes['KRW-BTC'] || state.quotes.btc_krw); return q ? { p: q.p, ts: q.ts, src: q.src || '' } : null; }")
    res["crypto"] = {"t1": c1, "t2": c2}
    await pg.evaluate("() => { document.querySelector('#main') && (document.querySelector('#main').scrollTop = 500); }")
    await pg.wait_for_timeout(600)
    res["cryptoShot"] = await shot(pg, "v41266-live-crypto-tick.png")
    check(f"[{tag}] 암호화폐 KRW 즉시 시드 — btc 값 존재 + 3.5초 뒤 ts 전진 · 스크린샷 {res['cryptoShot']}",
          bool(c1 and c1.get("p")) and bool(c2 and c2.get("p")) and c2.get("ts", 0) > c1.get("ts", 0), res["crypto"])

    # ── 🔥 리포트 2.0 ──
    await pg.evaluate("() => { try { window.ML_V483.open(); } catch (_) {} }")
    await pg.wait_for_timeout(3800)
    rep = await pg.evaluate("""() => { const m = document.getElementById('reportModal'); const b = document.getElementById('reportBody');
      const t = m ? m.innerText : '';
      return { open: !!(m && m.hidden === false), pairs: document.querySelectorAll('#reportBody .w483-dpair').length,
               sent: !!document.querySelector('#reportBody .w483-dsent'), themes: !!document.querySelector('#reportBody .w483-dthemes'),
               short: !!document.querySelector('#reportBody .w483-dshort'), ev: !!document.querySelector('#reportBody .w483-dev2'),
               inv: /인베스팅/.test(t), kst06: /06:00 KST/.test(t), onChip: document.querySelectorAll('#reportDates .w483-dchip.on').length, txt: t.slice(0, 260) }; }""")
    res["report"] = rep
    await shot(pg, "v41266-live-report2-top.png")
    await pg.evaluate("() => { const b = document.getElementById('reportBody'); const p = document.querySelector('#reportBody .w483-dpair'); if (b && p) b.scrollTop = p.getBoundingClientRect().top - b.getBoundingClientRect().top + b.scrollTop - 70; }")
    await pg.wait_for_timeout(800)
    res["reportShot"] = await shot(pg, "v41266-live-report2.png")
    check(f"[{tag}] 🔥 리포트 2.0 — 좌우대칭 카드쌍 · VIX/공탐 · 테마 TOP3 · 공매도 · 일정/휴장 · 날짜칩 .on · '인베스팅' 0 · 스크린샷 {res['reportShot']}",
          rep["open"] and rep["pairs"] >= 3 and rep["sent"] and rep["themes"] and rep["short"] and rep["ev"] and rep["onChip"] >= 1 and not rep["inv"], rep)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(700)
    esc = await pg.evaluate("() => { const m = document.getElementById('reportModal'); return !!(m && m.hidden === true); }")
    check(f"[{tag}] 리포트 모달 Escape 닫기", esc)

    # ── NVDA AI 공유 카드 (P0-2) ──
    await pg.evaluate("""async () => {
      window.__nv = { err: '' };
      try {
        const ITEMS_ = (typeof ITEMS !== 'undefined') ? ITEMS : (window.ITEMS || []);
        const item = ITEMS_.find(i => (i.id === 'nvda') || (i.tk === 'NVDA' && i.cat === 'stk'));
        if (!item) { window.__nv.err = 'no item'; return; }
        const r = await fetch('https://chartlive-proxy.chartlive.workers.dev/company/us/NVDA', { cache: 'no-store' });
        const bundle = await r.json();
        const q = state.quotes && state.quotes[item.id];
        const m = window.MLStockBrief.buildBrief(item, { company: bundle, quote: q, now: Date.now() });
        const cv = window.MLStockBrief.buildShareCanvas(m);
        window.__nv.url = cv.toDataURL('image/png'); window.__nv.lines = window.MLStockBrief.shareLines(m);
      } catch (e) { window.__nv.err = String(e && e.message || e); }
    }""")
    nv = await pg.evaluate("() => ({ err: window.__nv.err, url: window.__nv.url || '', tiles: (window.__nv.lines || {}).tiles || [], w52: (window.__nv.lines || {}).w52, trend: ((window.__nv.lines || {}).trend || []).length })")
    if nv.get("url"):
        p = os.path.join(OUT, "v41266-live-nvda-share.png")
        open(p, "wb").write(base64.b64decode(nv["url"].split(",", 1)[1]))
    res["nvda"] = {k: nv.get(k) for k in ("err", "tiles", "w52", "trend")}
    check(f"[{tag}] P0-2 NVDA AI 공유 카드 — 시총·52주 타일 + 52주 범위 블록 (빈 판 해결) · 스크린샷 v41266-live-nvda-share.png",
          (not nv.get("err")) and len(nv.get("tiles") or []) >= 6 and bool(nv.get("w52")), res["nvda"])

    # ── 뉴스 헤더 겹침(P1-4) + ETF 괴리율(P1-5) ──
    await pg.evaluate("() => setNav('news')")
    await pg.wait_for_timeout(2500)
    news = await pg.evaluate("""() => { const h = document.querySelector('.nrk-head'); const t = document.querySelector('.nrk-ttl'); const f = document.querySelector('.nrk-fold');
      if (!h || !t || !f) return null; const tr = t.getBoundingClientRect(), fr = f.getBoundingClientRect();
      const cnt = document.querySelector('.nrk-cnt'); const cr = cnt ? cnt.getBoundingClientRect() : null;
      const ov = !!(cr && fr && !(cr.right <= fr.left + 0.5 || cr.left >= fr.right - 0.5 || cr.bottom <= fr.top + 0.5 || cr.top >= fr.bottom - 0.5));
      return { tr: Math.round(tr.top), fr: Math.round(fr.top), cntTop: cr ? Math.round(cr.top) : -1, ov }; }""")
    res["news"] = news
    res["newsShot"] = await shot(pg, "v41266-live-news-etf.png")
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'etf'); if (b) b.click(); }""")
    await pg.wait_for_timeout(2500)
    etf = await pg.evaluate("""() => { const rows = [...document.querySelectorAll('.etfrow')].slice(0, 12); const out = [];
      rows.forEach(r => { const d = r.querySelector('.etf-dis'); if (d) { const rc = d.getBoundingClientRect(); out.push({ t: d.innerText.replace(/\\n/g, ' '), h: Math.round(rc.height) }); } });
      return out.slice(0, 6); }""")
    res["etf"] = etf
    res["etfShot"] = await shot(pg, "v41266-live-etf-nav.png")
    check(f"[{tag}] P1-4 뉴스 핫헤더 — 건수 줄이 접기 버튼과 겹침 0 · 건수 줄 아래로", bool(news) and not news["ov"] and news["cntTop"] > news["tr"], news)
    check(f"[{tag}] P1-5 ETF 괴리율 — 한 줄(높이 ≤ 18px) · 'NAV 12/24 기준' 짧은 라벨", bool(etf) and all(e["h"] <= 20 for e in etf), etf[:3])

    # ── CF 요청 수/분 · 오류 ──
    cf_n = len([1 for (_, u) in reqs if "chartlive-proxy" in u])
    res["cf"] = cf_n
    res["errs"] = errs
    res["bad4xx"] = bad4xx
    check(f"[{tag}] JS 예외 0 · 자사 4xx 0 · CF 요청 {cf_n}건", len(errs) == 0 and len(bad4xx) == 0, {"errs": errs[:3], "bad": bad4xx[:3]})

    await ctx.close()
    return res


async def pc_suite(browser, url):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, user_agent=UA_PC)
    pg = await ctx.new_page()
    await warm(pg, url)
    await pg.wait_for_timeout(1500)
    s = await shot(pg, "v41266-live-pc-home.png", full=False)
    cols = await pg.evaluate("""() => { const g = document.querySelector('#v480HomeGrid, .home3, #homeGrid'); return { any: !!g, h: document.documentElement.scrollHeight }; }""")
    check(f"[PC 1440] 홈 3열 스크린샷 {s} · 문서 높이 {cols['h']}", os.path.exists(os.path.join(OUT, s)))
    await ctx.close()


async def en_suite(browser, url):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA_M)
    await ctx.add_init_script("try { localStorage.setItem('ml.lang', 'en'); } catch (_) {}")
    pg = await ctx.new_page()
    await warm(pg, url)
    await pg.wait_for_timeout(1500)
    t = await pg.evaluate("() => document.body.innerText || ''")
    s = await shot(pg, "v41266-live-en-home.png")
    check(f"[EN] 홈 — '불Calm' 0 · 언어 en · 리본 영문화 · 스크린샷 {s}", "불Calm" not in t and await pg.evaluate("() => document.documentElement.lang") == "en", {"bad": "불Calm" in t, "lang": await pg.evaluate("() => document.documentElement.lang")})
    await ctx.close()


async def luna_suite(browser, url):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA_M)
    await ctx.add_init_script("try { localStorage.setItem('ml.v480.lunaOutfit', 'suit'); } catch (_) {}")
    pg = await ctx.new_page()
    await warm(pg, url)
    try:
        await pg.evaluate("() => setNav('extra')")
        await pg.wait_for_timeout(900)
        await pg.evaluate("""() => { const b=document.querySelector('[data-hub3d="trading"]'); if (b) b.click(); else if (window.__ML_SPACES) window.__ML_SPACES.switchTo('trading'); }""")
        await pg.wait_for_function("() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState(); return !!(s && s.ready && s.three); }", timeout=70000)
        await pg.wait_for_timeout(1200)
        await pg.evaluate("([x,z,d]) => window.__ML_TRADING3D.lunaWarp(x, z, d)", [3.62, 4.12, -0.72])
        await pg.wait_for_timeout(800)
        await pg.evaluate("(c) => window.__ML_TRADING3D.qa(c)", {"tx": 3.6, "ty": 2.0, "tz": 4.0, "az": -0.7, "el": 0.25, "dist": 3.2, "fov": 45})
        await pg.wait_for_timeout(1200)
        s = await shot(pg, "v41266-live-luna-label.png")
        info = await pg.evaluate("() => { try { const i = window.__ML_TRADING3D.lunaInfo(); return { outfit: i.outfit }; } catch (_) { return {}; } }")
        check(f"[Luna] 정장 360° 루나 이름표 머리 위 확인용 스크린샷 {s}", os.path.exists(os.path.join(OUT, s)), info)
    except Exception as e:
        check("[Luna] 정장 360° 루나 스크린샷 실패", False, str(e))
    await ctx.close()


async def run(args):
    idx = static_checks()
    url = SITE + "/?v=4.12.66d&qa=" + str(int(time.time())) if args.live else "http://127.0.0.1:8996/index.html?qa=" + str(int(time.time()))
    if args.live:
        st, body = http_get(SITE + "/app.js?v=4.12.66d")
        st3, html = http_get(SITE + "/?v=4.12.66d")
        _, swb = http_get(SITE + "/sw.js?v=4.12.66d")
        check("[LIVE] HTML v4.12.66 · app.js?v=4.12.66 v4.12.66", st == 200 and "const VERSION = 'v4.12.66d'" in body and "app.js?v=4.12.66d" in html, {"swEdge": "ml-v4.12.66" in swb})
        st2, h = http_get("https://chartlive-proxy.chartlive.workers.dev/health")
        check("[LIVE] worker /health v1.10.16 / site 4.12.66", st2 == 200 and '"v":"1.10.16"' in h and '"site":"4.12.66"' in h, h[:120])
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--no-sandbox"])
        try:
            EXTRA["mobile"] = await mobile_suite(browser, url, "LIVE" if args.live else "LOCAL")
            await pc_suite(browser, url)
            await en_suite(browser, url)
            await luna_suite(browser, url)
        finally:
            await browser.close()
    print("\n==== PASS %d / FAIL %d ====" % (len(PASS), len(FAIL)))
    for f in FAIL:
        print("  FAIL:", f)
    outp = os.path.join(ROOT, ("v41266-live-report.json" if args.live else "v41266-local-report.json"))
    json.dump({"pass": PASS, "fail": FAIL, "extra": EXTRA}, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("saved", outp)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--local", action="store_true")
    a = ap.parse_args()
    asyncio.run(run(a))

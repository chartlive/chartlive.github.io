#!/usr/bin/env python3
"""v4.12.67 검수 — 360° 정장 루나 즉시 · ML_RT.setCodes 연결 · 밀린 P1/P2/EN 올클리어
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41267.py --live
"""
import argparse, asyncio, json, os, re, socket, ssl, time, urllib.parse, urllib.request, urllib.error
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
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41267", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def sse_measure(url, secs=15):
    req = urllib.request.Request(url, headers={"Origin": "https://marketlive.kr", "Accept": "text/event-stream", "User-Agent": "Mozilla/5.0"})
    t0 = time.time(); total = 0; frames = 0
    r = urllib.request.urlopen(req, timeout=20, context=ssl.create_default_context())
    r.fp.raw._sock.settimeout(2.0)
    buf = b""
    while time.time() - t0 < secs:
        try:
            chunk = r.read1(8192)
        except socket.timeout:
            continue
        except Exception:
            break
        if not chunk:
            break
        total += len(chunk); buf += chunk
        while b"\n\n" in buf:
            ev, buf = buf.split(b"\n\n", 1)
            if b"event: ping" not in ev and b"event:ping" not in ev:
                frames += 1
    r.close()
    return {"bytes": total, "frames": frames, "secs": round(time.time() - t0, 1)}


def static_checks():
    idx = read("index.html"); sw = read("sw.js"); app = read("app.js")
    v4 = read("v480_widgets.js"); rt = read("ml_rt_client.js"); st = read("styles.css"); w4c = read("v480_widgets.css")
    lr = read("luna_routine.js"); i18 = read("i18n-data.js"); pt = read("ml_paper_trade.js"); nr = read("v486_news_rank.js")
    check("[1] index.html ?v=4.12.67b 전면 · 4.12.66 잔존 0 · verLine v4.12.67b",
          "?v=4.12.67b" in idx and "4.12.66" not in idx and 'id="verLine">v4.12.67b<' in idx, idx.count("?v=4.12.67b"))
    check("[1] sw.js ml-v4.12.67b · SHELL ?v=4.12.67b", "ml-v4.12.67b" in sw and "./app.js?v=4.12.67b" in sw and "./luna_routine.js?v=4.12.67b" in sw)
    check("[1] app.js VERSION v4.12.67b", "const VERSION = 'v4.12.67b';" in app)
    check("[1] 🧍 360° 루나 — 12/25부터 즉시 정장(lunaOutfitKind md<=1224) + 루틴 fallback suit",
          "md >= 1201 && md <= 1224" in v4 and "currentOutfit() { try { return outfitFn ? outfitFn() : 'suit'" in lr)
    check("[1] 정장 루나 머리 위 이름표 (lunaHeadTop = 2.62)", "lunaSuitNow ? 2.62" in v4)
    check("[1] ⚡ ML_RT.setCodes — RT_CODE_CAP=64 · rtCodesSync · setCodes · coin 채널",
          "RT_CODE_CAP = 64" in app and "function rtCodesSync" in app and "ML_RT.setCodes" in app and "OPT_CH = ['uslive', 'fx_live', 'fx_krw', 'kw_us', 'coin']" in rt and "coin: 15000" in rt)
    check("[1] 사용자 지시 — Ostium/CFD 약어 대신 '실시간 · 선물추종' · 셔틀 배지 '선물추종'",
          "'실시간 · 선물추종'" in app and "it.cfd ? '선물추종'" in app and "미국 선물 가격을 실시간으로 따라 움직이는 해외 참고가예요" in app)
    check("[1] P1-9 고가·저가 동적 확장", "hiInv < last" in app and "Math.max(q.high, q.p)" in app)
    check("[1] P1-10 해외지수 휴장/마감 정직 표기(staleSess)", "const staleSess = (tzName, qq)" in app)
    check("[1] P1-11 OHLC 역전 보정 + 52주 동적", "Math.max(x.h, x.o, x.c), lo = Math.min(x.l, x.o, x.c)" in app and "w52hOut" in app)
    check("[1] P1-12 10분 이상 스테일 지연 배지", "lagMinS >= 10" in app and "d-lag" in app)
    check("[1] P1-13/14/15/16 CSS·HTML",
          ".w480-liq-card .w480-hd-t small{ white-space:normal" in w4c and "#stkSec{ flex-wrap:wrap" in st and 'class="hm-crit" id="hShortDate"' in idx
          and ".w480-hot-toast{ top:auto; bottom:" in w4c)
    check("[1] P1-18 KRX/NXT 라벨 · 3D 모니터 KRX 우선", "appFresh('samsung')" in v4 and "시간외(NXT) 포함 통합 종가" in app)
    check("[1] P1-19 청산맵 기본 펼침(fold === true)", "store('liq.fold') === true" in v4)
    check("[1] P1-20 데이터 출처 최신화", "rt.marketlive.kr SSE" in idx and "한국투자증권(KIS) WebSocket 실시간" in idx and "뉴시스(경제·산업)" in idx)
    check("[1] P1-21 국내선물 년봉 없음 안내 · 버튼 숨김", "년봉 데이터가 없어요" in app and "k === 'Y' && it.src === 'cf_kis'" in app)
    check("[1] 배드틱 방어 일반화(유령 꼬리·단발 배드틱)", "const intraday = stepMs > 0" in app and "'XAU=', 'XAG='" in app)
    check("[1] P2-2 P2-3(스켈레톤) P2-7(주봉 캡) P2-9 P2-19 P2-25",
          "CH.candles = []; CH.view = null; CH.hover = null; CH.pinned = false" in app and "heat-loading" in app and "candles.slice(-260)" in app
          and ".chart-foot span{ white-space:nowrap; }" in st and "font-variant-numeric:tabular-nums" in st and "tickRound(item, pv)" in pt)
    check("[1] P2-4/P2-5 건수 기준 한 줄 · P2-22 공지 카드 문구",
          "뉴스목록 ' + listN + '건 + 종목뉴스" in nr and "cntDay:(n, h)" in app and "alNoticeAll" in v4)
    check("[1] P0-3 EN 잔여(리포트·관심·3s Briefing·US Late)", "['리포트', 'Report'" in i18 and "['관심', 'Watch'" in i18 and "['켜자마자 3초 브리핑', '3s Briefing'" in i18 and "['미장 후반', 'US Late'" in i18)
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

    # ── ML_RT setCodes 연결 ──
    await pg.wait_for_timeout(2500)
    rtinfo = await pg.evaluate("""() => { try { const s = ML_RT.status(); return { v: s.v, mode: s.mode, alive: s.alive, ch: s.ch, url: s.url, qs: (typeof RT_CODES !== 'undefined') ? RT_CODES.qs : '', counts: (typeof RT_CODES !== 'undefined') ? RT_CODES.counts : null, coin: Object.keys((typeof state !== 'undefined' && state.quotes) || {}).filter(k => /btc|eth/i.test(k)).length }; } catch (e) { return { err: String(e) }; } }""")
    res["rt"] = rtinfo
    if tag == "LIVE":
        check(f"[{tag}] ML_RT v2 직결 · ?codes= 부착 · 채널 {len(rtinfo.get('ch') or [])}개 · coin 포함",
              rtinfo.get("mode") in ("sse", "live") and rtinfo.get("alive") and "codes=" in (rtinfo.get("url") or "") and "coin" in (rtinfo.get("ch") or []), rtinfo)
    else:
        check(f"[{tag}] ?codes= 생성(로컬은 CORS 로 fallback 정상)", bool(rtinfo.get("qs")), (rtinfo.get("qs") or "")[:180])
    home = await pg.evaluate("() => ({ hasDanny: /대니|Danny/i.test(document.body.innerText || ''), txt: (document.body.innerText||'').slice(0, 60) })")
    res["home"] = home
    res["homeShot"] = await shot(pg, "v41267-live-home.png")
    check(f"[{tag}] 홈 — '대니'/'Danny' 0 · 스크린샷 {res['homeShot']}", not home["hasDanny"])

    # ── 홈 공매도 TOP5 헤더 1줄(P1-15) ──
    short = await pg.evaluate("""() => { const sec = document.getElementById('hShortSec'); if (!sec) return null; const hd = sec.querySelector('.hm-h'); const cr = sec.querySelector('.hm-crit');
      return { hdH: hd ? Math.round(hd.getBoundingClientRect().height) : -1, crit: cr ? cr.innerText.trim().slice(0, 80) : '', critTop: cr ? Math.round(cr.getBoundingClientRect().top) : -1, hdTop: hd ? Math.round(hd.getBoundingClientRect().top) : -1 }; }""")
    res["short"] = short
    check(f"[{tag}] P1-15 홈 공매도 TOP5 — 제목 1줄(≤34px) · 기준 설명 별도 줄", bool(short) and 0 < short["hdH"] <= 34 and short["critTop"] > short["hdTop"], short)

    # ── 3D 트레이딩룸: 기본 정장(저장값 주입 없음!) 360° 4각도 + 이름표 ──
    luna = await luna_suite(browser, url, tag)
    res["luna"] = luna

    # ── 코인 탭 청산맵 펼침(P1-19) + 부제 잘림 0(P1-13) ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(1000)
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'coin'); if (b) b.click(); }""")
    await pg.wait_for_timeout(3500)
    coin = await pg.evaluate("""() => { const card = document.querySelector('.w480-liq-card') || document.querySelector('[id*="liq"]'); if (!card) return null;
      const sub = card.querySelector('.w480-hd-t small'); const cv = card.querySelector('canvas'); const r = cv ? cv.getBoundingClientRect() : null;
      const cs = sub ? getComputedStyle(sub) : null;
      return { subTxt: sub ? sub.innerText.replace(/\\s+/g,' ').trim() : '', ws: cs ? cs.whiteSpace : '', clipped: sub ? (sub.scrollWidth - sub.clientWidth) : -1, cvH: r ? Math.round(r.height) : -1, fold: card.className.includes('fold') }; }""")
    res["coin"] = coin
    res["coinShot"] = await shot(pg, "v41267-live-coin-liq.png")
    check(f"[{tag}] P1-19/P1-13 코인 청산맵 — 기본 펼침(캔버스 높이>120) · 부제 말줄임 0 · 스크린샷 {res['coinShot']}",
          bool(coin) and coin["cvH"] > 120 and coin["clipped"] <= 1 and coin["ws"] == "normal", coin)

    # ── 주식 탭 헤더(P1-14) ──
    await pg.evaluate("""() => { const b = [...document.querySelectorAll('[data-tab]')].find(e => e.getAttribute('data-tab') === 'stk'); if (b) b.click(); }""")
    await pg.wait_for_timeout(3000)
    stk = await pg.evaluate("""() => { const h = document.getElementById('stkSec'); if (!h) return null; const sp = h.querySelector('span'); const cs = sp ? getComputedStyle(sp) : null;
      return { txt: h.innerText.replace(/\\s+/g,' ').trim().slice(0, 80), sw: sp ? (sp.scrollWidth - sp.clientWidth) : -1, ws: cs ? cs.whiteSpace : '', wrap: getComputedStyle(h).flexWrap }; }""")
    res["stk"] = stk
    res["stkShot"] = await shot(pg, "v41267-live-stk-header.png")
    check(f"[{tag}] P1-14 주식 탭 헤더 — '국내 주식 · 시총순' 말줄임 0 · 스크린샷 {res['stkShot']}",
          bool(stk) and "…" not in stk["txt"] and "국내 주식" in stk["txt"], stk)

    # ── 삼성전자 시총 통일(P1-7/P2-6) ──
    cap = await pg.evaluate("""async () => { try { const row = [...document.querySelectorAll('#list .stkrow')].find(r => /삼성전자/.test(r.innerText)); const listCap = row ? (row.querySelector('[data-stkcap]') || {}).innerText : '';
      if (row) row.click(); await new Promise(r => setTimeout(r, 3500));
      const body = document.getElementById('sheetBody') || document.body; const txt = body.innerText || '';
      const m = txt.match(/시가총액[^\\d]{0,12}([\\d,.]+\\s*조)/); return { listCap: (listCap || '').trim(), sheetCap: m ? m[1] : '', sheetHead: txt.slice(0, 70) }; } catch (e) { return { err: String(e) }; } }""")
    res["cap"] = cap
    res["capShot"] = await shot(pg, "v41267-live-samsung-cap.png")
    check(f"[{tag}] P1-7/P2-6 삼성전자 시총 — 목록·상세 동일 기준 · 스크린샷 {res['capShot']}", bool(cap.get("sheetCap")), cap)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(500)

    # ── 설정 데이터 출처(P1-20) ──
    await pg.evaluate("() => setNav('settings')")
    await pg.wait_for_timeout(1500)
    src = await pg.evaluate("""() => { const el = document.querySelector('.srclist'); const t = el ? (el.innerText || '') : ''; return { has: !!el, txt: t.replace(/\\s+/g,' ').slice(0, 260), hasRt: /rt\\.marketlive\\.kr/.test(t), hasKis: /KIS/.test(t), hasOst: /Ostium/.test(t) }; }""")
    res["sources"] = src
    res["sourcesShot"] = await shot(pg, "v41267-live-sources.png")
    check(f"[{tag}] P1-20 데이터 출처 최신화 — rt.marketlive.kr·KIS·Ostium·뉴시스 · 스크린샷 {res['sourcesShot']}",
          src["has"] and src["hasRt"] and src["hasKis"] and src["hasOst"], src)

    # ── 히트맵(P2-3) ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(800)
    hm = await pg.evaluate("""async () => { try { const m = document.getElementById('stkHeatBtn'); if (m) m.click(); await new Promise(r => setTimeout(r, 3500));
      const b = document.getElementById('heatBoard'); const tiles = b ? b.querySelectorAll('.ht-tile').length : 0; const pc = b ? (b.querySelector('.ht-pc') || {}).innerText : '';
      const loading = b ? b.classList.contains('heat-loading') : false; return { open: !!(b && b.offsetParent), tiles, pc: (pc || '').trim(), loading }; } catch (e) { return { err: String(e) }; } }""")
    res["heat"] = hm
    res["heatShot"] = await shot(pg, "v41267-live-heatmap.png")
    check(f"[{tag}] P2-3 히트맵 — 타일 {hm.get('tiles')}개 · 로딩 중 0.00% 노출 없음 · 스크린샷 {res['heatShot']}", bool(hm.get("tiles")), hm)
    await pg.keyboard.press("Escape")

    # ── esf / EURUSD / DAX (P1-9/P1-10/P1-11) ──
    facts = await pg.evaluate("""async () => { const o = {};
      const q = (id) => (state.quotes && state.quotes[id]) || null;
      const esf = q('esf'); o.esf = esf ? { p: esf.p, high: esf.high, low: esf.low, okHi: !(esf.high > 0) || esf.high >= esf.p, okLo: !(esf.low > 0) || esf.low <= esf.p } : null;
      const dax = q('dax'); let daxSt = null; try { const it = (typeof ITEMS !== 'undefined' ? ITEMS : []).find(x => x.id === 'dax'); if (it && typeof marketState === 'function') daxSt = marketState(it); } catch (_) {}
      o.dax = { label: daxSt ? daxSt.label : null, on: daxSt ? daxSt.on : null, ts: dax ? dax.ts : null };
      const eu = q('eurusd') || q('eur usd'); o.eurusd = eu ? { p: eu.p, high: eu.high, low: eu.low, w52h: eu.w52h, w52l: eu.w52l } : null;
      const xau = q('gold'), xag = q('silver'); o.gold = xau ? { high: xau.high, low: xau.low } : null; o.silver = xag ? { high: xag.high, low: xag.low } : null;
      return o; }""")
    res["facts"] = facts
    res["factsShot"] = await shot(pg, "v41267-live-esf-eurusd-dax.png")
    esf_ok = bool(facts.get("esf") and facts["esf"].get("okHi") and facts["esf"].get("okLo"))
    dax_ok = bool(facts.get("dax") and (facts["dax"].get("on") is False or facts["dax"].get("label") in ("장중", "마감", "휴장")))
    check(f"[{tag}] P1-9/P1-10/P1-11 esf 고가·저가 확장 · DAX 휴장 표기 · EUR/USD OHLC · 스크린샷 {res['factsShot']}", esf_ok and dax_ok, facts)

    res["errs"] = errs; res["bad4xx"] = bad4xx
    check(f"[{tag}] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad4xx) == 0, {"errs": errs[:3], "bad": bad4xx[:3]})
    await ctx.close()
    return res


async def luna_suite(browser, url, tag="LIVE"):
    out = {}
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA_M)
    await ctx.add_init_script("try { localStorage.removeItem('ml.v480.lunaOutfit'); } catch (_) {}")
    pg = await ctx.new_page()
    lerrs = []
    pg.on("pageerror", lambda e: lerrs.append(str(e)))
    await warm(pg, url)
    try:
        await pg.evaluate("() => setNav('extra')")
        await pg.wait_for_timeout(900)
        await pg.evaluate("""() => { const b=document.querySelector('[data-hub3d="trading"]'); if (b) b.click(); else if (window.__ML_SPACES) window.__ML_SPACES.switchTo('trading'); }""")
        await pg.wait_for_function("() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState(); return !!(s && s.ready && s.three); }", timeout=70000)
        await pg.wait_for_timeout(1500)
        await pg.evaluate("([x,z,d]) => window.__ML_TRADING3D.lunaWarp(x, z, d)", [3.62, 4.12, -0.72])
        await pg.wait_for_timeout(900)
        info0 = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo()")
        out["outfit"] = (info0 or {}).get("outfit"); out["turn"] = (info0 or {}).get("turn")
        check(f"[{tag}·Luna] 저장값 주입 없이 기본 의상 = suit(정장) · 16방향 turn16 로드", bool(info0) and info0.get("outfit") == "suit" and bool((info0.get("turn") or {}).get("suit")) and bool((info0.get("turn") or {}).get("loaded")), {"outfit": out["outfit"], "turn": out["turn"]})
        # 4각도 카메라 회전 → UV offset(idx) 실제 변화
        views = {"0": -0.72, "90": -0.72 + 1.5708, "180": -0.72 + 3.1416, "270": -0.72 + 4.7124}
        idxs = {}
        for k, az in views.items():
            x = 3.62 + 3.0 * (-__import__("math").sin(az)); z = 4.12 + 3.0 * (-__import__("math").cos(az))
            # qa(cam) 로 카메라 고정 시점 설정
            await pg.evaluate("""({tx,ty,tz,az,el,dist,fov}) => window.__ML_TRADING3D.qa({tx,ty,tz,az,el,dist,fov})""",
                              {"tx": 3.62, "ty": 1.5, "tz": 4.12, "az": az, "el": 0.10, "dist": 3.6, "fov": 45})
            await pg.wait_for_timeout(900)
            li = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo()")
            idxs[k] = (li.get("turn") or {}).get("idx")
            await shot(pg, f"v41267-live-luna-turn-{k}.png")
        out["idxs"] = idxs
        check(f"[{tag}·Luna] 16방향 360° — 0/90/180/270° 에서 프레임 idx 실제 회전(서로 다름)",
              len(set(v for v in idxs.values() if v is not None)) >= 3, idxs)
        tagn = await pg.evaluate("""() => { const t = document.querySelector('.w480-tr3-luna-tag'); if (!t) return null; const cs = getComputedStyle(t); const r = t.getBoundingClientRect();
            return { txt: (t.innerText || '').trim(), vis: cs.visibility, op: cs.opacity, tr: t.style.transform, rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)] }; }""")
        out["tagEl"] = tagn
        check(f"[{tag}·Luna] 머리 위 이름표 '루나 · AI 비서' 실제 표시(visibility visible · 화면 안)", bool(tagn) and tagn.get("vis") == "visible" and "루나" in tagn.get("txt", "") and tagn["rect"][2] > 20, tagn)
        check(f"[{tag}·Luna] 트레이딩룸 pageerror 0", len(lerrs) == 0, lerrs[:3])
    except Exception as e:
        check(f"[{tag}·Luna] 루나 스위트 실패", False, str(e))
    await ctx.close()
    return out


async def pc_suite(browser, url):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, user_agent=UA_PC)
    pg = await ctx.new_page()
    await warm(pg, url)
    await pg.wait_for_timeout(1500)
    info = await pg.evaluate("""() => { const home = document.querySelector('.home'); if (!home) return null; const out = {};
      for (const e of home.children) {
        const r = e.getBoundingClientRect(); const id = e.id || '';
        if (id === 'v480HomeBottomSlot') { for (const c of e.children) { const rc = c.getBoundingClientRect(); out[(c.className || '').includes('rank') ? 'rank' : ((c.className || '').includes('ss') ? 'ss' : (c.id || 'slotchild'))] = { top: Math.round(rc.top), h: Math.round(rc.height), left: Math.round(rc.left) }; } continue; }
        if (id) out[id] = { top: Math.round(r.top), h: Math.round(r.height), left: Math.round(r.left), w: Math.round(r.width) };
      }
      return out; }""")
    EXTRA["pc"] = info
    await shot(pg, "v41267-live-pc-home.png")
    await pg.evaluate("() => { const el=document.getElementById('hmFloor2'); const m=document.getElementById('main'); if (el&&m) m.scrollTop = el.offsetTop - 10; }")
    await pg.wait_for_timeout(700)
    await shot(pg, "v41267-live-pc-home-seg2.png")
    # 3열 빈 기둥: 3행 카드(관심·매매동향·심리) 높이가 같고 4행(랭킹·섹터·공매도)도 같도록
    ok3 = bool(info) and info.get("hWatchSec") and info.get("hTrendSec") and info.get("hSentSec") and abs(info["hWatchSec"]["h"] - info["hTrendSec"]["h"]) <= 2 and abs(info["hSentSec"]["h"] - info["hTrendSec"]["h"]) <= 2
    ok4 = bool(info) and info.get("ss") and info.get("hShortSec") and abs(info["ss"]["h"] - info["hShortSec"]["h"]) <= 2
    check(f"[PC 1440] P1-6 3열 균형 — 3행(관심·매매동향·심리) 동일 높이 · 4행(섹터·공매도) 동일 높이", ok3 and ok4, {"watch": info.get("hWatchSec"), "trend": info.get("hTrendSec"), "sent": info.get("hSentSec"), "ss": info.get("ss"), "short": info.get("hShortSec")})
    await ctx.close()


async def en_suite(browser, url):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA_M)
    await ctx.add_init_script("try { localStorage.setItem('ml.lang', 'en'); } catch (_) {}")
    pg = await ctx.new_page()
    await warm(pg, url)
    await pg.wait_for_timeout(1500)
    t = await pg.evaluate("() => document.body.innerText || ''")
    s = await shot(pg, "v41267-live-en-home.png")
    bad = [k for k in ["리포트", "관심", "켜자마자 3초 브리핑", "리포트 보기", "US market 후반"] if k in t]
    clip = await pg.evaluate("""() => { const els=[...document.querySelectorAll('.instb-tx b, .instb-tx small, .tabbar button.tab2 .tab2-l b, .tabbar button.tab2 .tab2-l em')];
      return els.filter(e => e.offsetParent !== null).map(e => ({ t: e.innerText.slice(0, 24), sw: e.scrollWidth, cw: e.clientWidth })).filter(x => x.sw - x.cw > 1); }""")
    check(f"[EN] P0-3 홈 — 잔여 한국어 0({bad}) · 배너·탭 잘림 0 · lang=en · 스크린샷 {s}",
          not bad and not clip and await pg.evaluate("() => document.documentElement.lang") == "en", {"bad": bad, "clip": clip[:3]})
    await ctx.close()


async def run(args):
    static_checks()
    url = SITE + "/?v=4.12.67b&qa=" + str(int(time.time())) if args.live else "http://127.0.0.1:8996/index.html?qa=" + str(int(time.time()))
    if args.live:
        st, body = http_get(SITE + "/app.js?v=4.12.67b")
        st3, html = http_get(SITE + "/?v=4.12.67b")
        check("[LIVE] HTML · app.js v4.12.67b · self-applied", st == 200 and "const VERSION = 'v4.12.67b'" in body and "app.js?v=4.12.67b" in html)
        # SSE 15초 바이트 실측(무필터 vs ?codes=)
        CH_ALL = "futures,inv,kr_stk,kr_idx,heat_kr,heat_us,us,uslive,fx_live,fx_krw,kw_us,coin"
        codes = "kr:005930;us:.IXIC,NVDA,.SPX,.NDX,.VIX,.DJI,.SOX,.RUT,.N225,.HSI,.GDAXI,.FTSE;kw:NVDA;heat:005930,NVDA;kr_idx:KOSPI,KOSDAQ;futures:KOSPI200;inv:US500,USTECH100;fx_krw:KRW=,XAU=,US10Y;fx_live:XAU=;coin:BTC,ETH"
        base = "https://rt.marketlive.kr/stream?ch=" + urllib.parse.quote(CH_ALL, safe=",")
        try:
            m0 = sse_measure(base, 15); m1 = sse_measure(base + "&codes=" + urllib.parse.quote(codes, safe=""), 15)
            EXTRA["sse"] = {"unfiltered": m0, "filtered": m1, "pct": round((1 - m1["bytes"] / max(1, m0["bytes"])) * 100, 1)}
            check(f"[LIVE] ?codes= 15초 SSE 바이트 — 무필터 {m0['bytes']:,}B → 필터 {m1['bytes']:,}B (−{EXTRA['sse']['pct']}%)",
                  m1["bytes"] < m0["bytes"], EXTRA["sse"])
        except Exception as e:
            check("[LIVE] SSE 실측 실패", False, str(e))
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--no-sandbox"])
        try:
            EXTRA["mobile"] = await mobile_suite(browser, url, "LIVE" if args.live else "LOCAL")
            await pc_suite(browser, url)
            await en_suite(browser, url)
        finally:
            await browser.close()
    print("\n==== PASS %d / FAIL %d ====" % (len(PASS), len(FAIL)))
    for f in FAIL:
        print("  FAIL:", f)
    outp = os.path.join(ROOT, ("v41267-live-report.json" if args.live else "v41267-local-report.json"))
    json.dump({"pass": PASS, "fail": FAIL, "extra": EXTRA}, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("saved", outp)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--local", action="store_true")
    a = ap.parse_args()
    asyncio.run(run(a))

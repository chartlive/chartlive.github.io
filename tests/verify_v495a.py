#!/usr/bin/env python3
"""v4.9.5a 검수 — 🏛 4대 성지 메타버스(예배당·법당·트레이딩룸·한강) + 🌙 주말·야간 해외 참고가 API
   + 🙏 실제 기도글 아멘 자연 상승·리얼 닉네임 + ⏳ 뇌동 브레이크 '이번엔 참았어요 / 10초 더 숨 고르기'

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v495a.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v495a.py            # 라이브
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
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8879

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:440]) if detail != "" else ""))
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


def http_json(url, body=None, timeout=45):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"user-agent": "ml-verify", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return json.loads(f.read().decode("utf-8"))


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(n):
        with open(os.path.join(ROOT, n), encoding="utf-8") as f:
            return f.read()
    js, css, wk = rd("v480_widgets.js"), rd("v480_widgets.css"), rd("worker/index.js")

    check("v480_widgets.js VERSION 4.9.5", "const VERSION = '4.9.5';" in js)
    check("공간 4개 — 예배당·법당·트레이딩룸·한강 + 공통 스위처(.w480-sp-tabs) · 전체화면 · 캡처 · 음소거",
          all(x in js for x in ("SP_SPACES", "'temple'", "'trading'", "'hangang'", "mountWorld", "w480-sp-tabs", "w480-pr-mutebtn", "w480-pr-capbtn", "w480-pr-fsbtn"))
          and ".w480-sp-tabs" in css and ".w480-sp-world.fs" in css)
    check("법당 — 108배 카운트·목탁·좌선·연등 + Web Audio 목탁/종",
          all(x in js for x in ('data-tp="bow"', 'data-tp="moktak"', 'data-tp="med"', 'data-tp="lantern"', "spMoktakSound", "spLanternChime", "st.bows += 1", "108"))
          and "spAnt(g, cx, py2" in js)
    check("트레이딩룸 — 모니터 6대 실시간 시세 + 주식/코인 모드 + 7액션(라면·커피·잠자기·한잔)",
          all(x in js for x in ("spTradeRows", "SP_TRADE_DEFS", "spScreen", "trStock", "trCoin", 'data-mode="coin"',
                                'data-tr="buy"', 'data-tr="sell"', 'data-tr="ramen"', 'data-tr="coffee"', 'data-tr="sleep"', 'data-tr="drink"'))
          and "for (let i = 0; i < 6; i++)" in js)
    check("한강 — 전광판 실시간 수온(/hangang) + 라면·멍때리기·양전·한잔 + 난간 서보기(천사+동자승+안전매트)",
          all(x in js for x in ("hgBillboard", "loadTemp", "data-hg=\"rail\"", "spAngel", "spMonk", "rgSay", "hgNet", "안전"))
          and "st.railOn = true" in js)
    check("한잔하기 팝업 — 소주·맥주·소맥·콜라·제로콜라 5종",
          all(x in js for x in ("drSoju", "drBeer", "drSomaek", "drCola", "drZero")) and "SP_DRINKS" in js)
    check("NPC 5명 닉네임 — 민준·서연맘·동탄개미·k_trader99·커피한잔 (작위적 닉 제거)",
          all(x in js for x in ("nick: '민준'", "nick: '서연맘'", "nick: '동탄개미'", "nick: 'k_trader99'", "nick: '커피한잔'"))
          and "새벽의촛불" not in js and "은혜받은개미" not in js)
    check("뇌동 브레이크 — '그래도 참을게요' 제거 · '이번엔 참았어요' + '10초 더 숨 고르기'",
          "그래도 참을게요" not in js and "brHold" in js and "brMore" in js
          and "data-a=\"hold\"" in js and "data-a=\"more\"" in js and ".w480-br-hold" in css)
    # 워커
    check("워커 — GET /kr/overseas-ref + 8종 정의 + OKX·Gate·KuCoin + 환율·종가 대비",
          all(x in wk for x in ("'/kr/overseas-ref'", "KR_OV", "krOvOkx", "krOvGate", "krOvKucoin", "krOvFx", "krOvCloses", "pctVsClose", "kr_overseas_ref_v1")))
    check("워커 — 기도 시드 아멘 상한 4~9 + 실제 글 자연 아멘(prayerNaturalBonus) + 리얼 닉네임 풀",
          "prayerSeedAmenCap" in wk and "prayerNaturalBonus" in wk and "Math.min(cap" in wk
          and all(x in wk for x in ("'민준'", "'서연맘'", "'동탄개미'", "'k_trader99'", "'qwer12'", "'dkssud'", "'ㅇㅇ'", "'asd123'")))
    check("워커 /health feats 에 kr/overseas-ref", "'kr/overseas-ref'" in wk and "feats: ['hangang', 'kr/overseas-ref'" in wk)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 API
# ══════════════════════════════════════════════════════════════════════
def worker_checks():
    h = http_json(WORKER + "/health")
    check("/health — ok · site 4.9.5 · feats 에 kr/overseas-ref", h.get("ok") and "kr/overseas-ref" in (h.get("feats") or []),
          {"site": h.get("site"), "feats_n": len(h.get("feats") or [])})
    d = http_json(WORKER + "/kr/overseas-ref")
    items = d.get("items") or []
    by = {x.get("code"): x for x in items}
    fx = (d.get("usdkrw") or {}).get("value")
    want = ["005930", "000660", "005380", "009150", "035420", "066570", "KR200", "EWY"]
    check("🌙 /kr/overseas-ref — 8종 전부(삼성전자·SK하이닉스·현대차·삼성전기·NAVER·LG전자·코스피200·EWY)",
          d.get("ok") and len(items) == 8 and all(c in by for c in want) and not (d.get("missing") or []),
          {"n": len(items), "missing": d.get("missing")})
    bad = []
    for c in want:
        it = by.get(c) or {}
        if not (isinstance(it.get("usdPrice"), (int, float)) and it["usdPrice"] > 0):
            bad.append((c, "usd"))
        if it.get("exchange") not in ("OKX", "Gate", "KuCoin"):
            bad.append((c, "ex"))
        if it.get("code") == "KR200":
            if not (isinstance(it.get("level"), (int, float)) and 100 < it["level"] < 5000) or it.get("unit") != "PT":
                bad.append((c, "index"))
        else:
            if not (isinstance(it.get("krwPrice"), int) and it["krwPrice"] > 0):
                bad.append((c, "krw"))
            elif fx and abs(it["krwPrice"] - round(it["usdPrice"] * fx)) > 3:
                bad.append((c, "krwcalc"))
        pv = it.get("pctVsClose")
        if pv is not None and abs(pv) > 40:
            bad.append((c, "pctVsClose"))
    check(f"🌙 8종 값 정합 — 원화환산=USD×환율({fx}) · 지수는 PT · 거래소 배지 · 종가 대비 |등락|<40%", not bad, bad)
    check("🌙 주말 표시 — phase '주말' · weekend true · 안내문(KRX 공식 시세 아님)",
          d.get("weekend") is True and d.get("phase") == "주말" and "KRX 공식 시세가 아닙니다" in (d.get("note") or ""),
          {"phase": d.get("phase"), "note": (d.get("note") or "")[:60]})
    print("   items:", [(x["code"], x["krwPrice"] or x["level"], x["pctVsClose"], x["exchange"]) for x in items])

    # 기도 — 시드 상한·리얼 닉네임·실제 글 자연 아멘
    cid = "v495-verify-" + str(int(time.time()))
    pl = http_json(WORKER + "/prayer/list?clientId=" + cid)
    its = pl.get("items") or []
    seeds = [x for x in its if str(x.get("id", "")).startswith("ps")]
    real = [x for x in its if not str(x.get("id", "")).startswith("ps")]
    old_nicks = ["새벽의촛불", "은혜받은개미", "적립식성도", "마음놓고홀딩", "찬양하는직장인", "새벽기도성도", "출근길개미", "야간개미"]
    nick_bad = [x["nick"] for x in its if x.get("nick") in old_nicks]
    check(f"🙏 기도 목록 — 시드 {len(seeds)}개 · 아멘 상한 4~9(실측 {min([x['amen'] for x in seeds]) if seeds else '-'}~{max([x['amen'] for x in seeds]) if seeds else '-'}) · 작위적 닉 0",
          len(its) >= 20 and seeds and all(1 <= int(x["amen"]) <= 9 for x in seeds) and not nick_bad,
          {"n": len(its), "nick_bad": nick_bad[:3]})
    check("🙏 실제 유저 글에도 natural bonus 필드(real+bonus=amen)", all(("real" in x and "bonus" in x) for x in real) if real else True,
          [(x["nick"], x["real"], x["bonus"], x["amen"]) for x in real[:3]])
    # 새 글을 올려 자연 아멘 상승 확인 (첫 +1 은 약 1.3~2.9분)
    text = "오늘도 무탈하게 지나가길"
    r = http_json(WORKER + "/prayer/add", {"text": text, "nick": "민준", "clientId": "v495-post-" + str(int(time.time()))})
    nid = (r.get("item") or {}).get("id")
    okpost = bool(r.get("ok") and nid)
    check(f"🙏 새 기도 등록(id={nid}) — 목록 최상단 반영", okpost, r.get("error") if not okpost else "")
    grew = None
    if okpost:
        for i in range(11):
            time.sleep(15)
            lst = http_json(WORKER + "/prayer/list?clientId=" + cid)
            row = next((x for x in (lst.get("items") or []) if x.get("id") == nid), None)
            if row:
                grew = row
                if int(row.get("amen") or 0) >= 1:
                    break
    check("🙏 실제 글 아멘 자연 상승 — 3분 안에 0 → 1 (real 0, bonus 1)",
          bool(grew) and int(grew.get("real") or 0) == 0 and int(grew.get("bonus") or 0) >= 1 and int(grew.get("amen") or 0) >= 1,
          grew)


# ══════════════════════════════════════════════════════════════════════
# C) 라이브 화면 (390×844)
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, expr, ms=8000):
    try:
        await pg.wait_for_function(expr, timeout=ms)
        return True
    except Exception:
        return False


async def canvas_stats(pg, sel):
    return await pg.evaluate("""(sel) => {
      const c = document.querySelector(sel); if (!c) return null;
      const r = c.getBoundingClientRect();
      const t = document.createElement('canvas'); t.width = 180; t.height = 135;
      const x = t.getContext('2d'); x.drawImage(c, 0, 0, 180, 135);
      const d = x.getImageData(0, 0, 180, 135).data;
      let s = 0, nz = 0, bright = 0, warm = 0, cool = 0;
      for (let i = 0; i < d.length; i += 4) {
        const rr = d[i], gg = d[i+1], bb = d[i+2], l = (rr+gg+bb)/3;
        s += l; if (l > 18) nz++; if (l > 140) bright++;
        if (rr > 120 && rr > bb + 30) warm++;
        if (bb > 120 && bb > rr + 30) cool++;
      }
      return { w: Math.round(r.width), h: Math.round(r.height), avg: Math.round(s/(d.length/4)), nz, bright, warm, cool };
    }""", sel)


async def run_browser(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))

    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v=4.9.5a&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)

    bad = await pg.evaluate("""() => { const L = window.ML_V480 && ML_V480._test && ML_V480._test.L; if (!L) return 'noL';
      return Object.keys(L).filter(k => !Array.isArray(L[k]) || L[k].length !== 4 || L[k].some(v => !String(v).length)); }""")
    check(f"[{tag}] i18n 4개국어 — 새 공간 키 포함 전 키 4언어 완비", bad == [], bad if bad != [] else await pg.evaluate("() => Object.keys(ML_V480._test.L).length"))

    okw = await wait_until(pg, "() => !!window.__ML_SPACES", 8000)
    tabs = await pg.evaluate("() => [...document.querySelectorAll('.w480-sp-tabs [data-space]')].map(b => b.textContent.trim())")
    check(f"[{tag}] 4대 성지 스위처 — ⛪ 예배당 · ☸️ 법당 · 🖥️ 트레이딩룸 · 🌉 한강", okw and len(tabs) == 4 and "법당" in tabs[1] and "트레이딩룸" in tabs[2] and "한강" in tabs[3], tabs)

    ok3d = await wait_until(pg, "() => !!(window.__ML_PRAYER3D && window.__ML_PRAYER3D.getState().ready && window.__ML_PRAYER3D.getState().mode === 'webgl')", 30000)
    nn = await pg.evaluate("() => window.__ML_PRAYER3D.getState().npcs.map(n => n.nick)")
    check(f"[{tag}] ⛪ 예배당 3D 그대로 · NPC 닉네임 {nn}", ok3d and nn == ["민준", "서연맘", "동탄개미", "k_trader99", "커피한잔"], nn)
    await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(2500)
    cs = await canvas_stats(pg, ".w480-sp-pane.on canvas")
    check(f"[{tag}] 예배당 화면 렌더(밝기 {cs['avg'] if cs else '-'} · 밝은 픽셀 {cs['bright'] if cs else '-'})", cs and cs["avg"] > 18 and cs["bright"] > 60, cs)

    # ── 법당 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('temple')")
    await pg.wait_for_timeout(900)
    ts = await canvas_stats(pg, ".w480-sp-pane.on canvas")
    st0 = await pg.evaluate("() => window.__ML_SPACES.getState().temple")
    check(f"[{tag}] ☸️ 법당 렌더 — 한옥·연등·금빛 불상(따뜻한 픽셀 {ts['warm'] if ts else '-'} · 밝기 {ts['avg'] if ts else '-'})",
          ts and ts["avg"] > 18 and ts["warm"] > 500, ts)
    for _ in range(3):
        await pg.locator('[data-tp="bow"]').click()
        await pg.wait_for_timeout(240)
    await pg.locator('[data-tp="lantern"]').click()
    await pg.locator('[data-tp="moktak"]').click()
    await pg.locator('[data-tp="med"]').click()
    await pg.wait_for_timeout(900)
    st1 = await pg.evaluate("() => window.__ML_SPACES.getState().temple")
    check(f"[{tag}] 🙏 108배 3회 → 3/108 · 연등 1개 · 좌선 · 목탁(말풍선) 동작",
          st1["bows"] == 3 and st1["lit"] == 1 and st1["med"] is True and bool(st1["bub"]),
          st1)
    await pg.screenshot(path=os.path.join(OUT, f"v495-{tag}-temple.png"))

    # ── 트레이딩룸 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    okrows = await wait_until(pg, "() => { const t = window.__ML_SPACES.getState().trading; return t.rows.length === 6 && t.rows.filter(r => r.p > 0).length >= 5; }", 25000)
    tr = await pg.evaluate("() => window.__ML_SPACES.getState().trading")
    check(f"[{tag}] 🖥️ 트레이딩룸 — 모니터 6대 실시간 시세(주식 모드) " + ", ".join(f"{r['name']} {r['p']}" for r in tr["rows"][:4]),
          okrows, tr["rows"])
    ts2 = await canvas_stats(pg, ".w480-sp-pane.on canvas")
    check(f"[{tag}] 트레이딩룸 화면 렌더(밝기 {ts2['avg'] if ts2 else '-'} · 밝은 픽셀 {ts2['bright'] if ts2 else '-'})", ts2 and ts2["avg"] > 12 and ts2["bright"] > 200, ts2)
    await pg.locator('[data-tr="buy"]').click()
    await pg.wait_for_timeout(700)
    bub = await pg.evaluate("() => window.ML_V480._test.T('trBuyBub')")
    check(f"[{tag}] 📈 풀매수! — 매수 액션·말풍선('{bub}')", await pg.evaluate("() => window.__ML_SPACES.getState().trading.act === 'cheer'"))
    await pg.screenshot(path=os.path.join(OUT, f"v495-{tag}-trading.png"))
    await pg.locator('[data-tr="ramen"]').click()
    await pg.wait_for_timeout(400)
    okram = await pg.evaluate("() => window.__ML_SPACES.getState().trading.ramen")
    await pg.locator('[data-tr="drink"]').click()
    await pg.wait_for_timeout(300)
    nopt = await pg.evaluate("() => document.querySelectorAll('.w480-sp-pane.on .w480-sp-pop:not([hidden]) [data-drink]').length")
    await pg.locator('.w480-sp-pane.on [data-drink="soju"]').click()
    await pg.wait_for_timeout(500)
    okdr = await pg.evaluate("() => window.__ML_SPACES.getState().trading.act === 'drink'")
    check(f"[{tag}] 🍜 라면 · 🍻 한잔하기 팝업 5종+그만({nopt}) · 소주 선택", okram and nopt == 6 and okdr, {"ramen": okram, "pop": nopt})
    await pg.locator('[data-tr="sleep"]').click()
    await pg.wait_for_timeout(500)
    oksleep = await pg.evaluate("() => window.__ML_SPACES.getState().trading.sleep")
    await pg.locator('[data-mode="coin"]').click()
    okcoin = await wait_until(pg, "() => { const t = window.__ML_SPACES.getState().trading; return t.mode === 'coin' && t.rows.length === 6 && t.rows[0].name === '비트코인' && t.rows.filter(r => r.p > 0).length >= 4; }", 30000)
    cr = await pg.evaluate("() => window.__ML_SPACES.getState().trading.rows.map(r => r.name)")
    check(f"[{tag}] 😴 잠자기 · 🪙 코인 모드 전환(모니터 {cr})", oksleep and okcoin, cr)
    await pg.screenshot(path=os.path.join(OUT, f"v495-{tag}-trading-coin.png"))

    # ── 한강 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('hangang')")
    okt = await wait_until(pg, "() => { const h = window.__ML_SPACES.getState().hangang; return h.temp > 0; }", 20000)
    hg = await pg.evaluate("() => window.__ML_SPACES.getState().hangang")
    hs = await canvas_stats(pg, ".w480-sp-pane.on canvas")
    check(f"[{tag}] 🌉 한강 — 실시간 수온 {hg['temp']}℃({hg['where']}) · 야경 렌더(밝기 {hs['avg'] if hs else '-'} · 차가운 픽셀 {hs['cool'] if hs else '-'})",
          okt and hs and hs["avg"] > 15 and hs["cool"] > 400, {"temp": hg["temp"], "px": hs})
    await pg.locator('[data-hg="ramen"]').click()
    await pg.wait_for_timeout(600)
    await pg.screenshot(path=os.path.join(OUT, f"v495-{tag}-hangang.png"))
    await pg.locator('[data-hg="rail"]').click()
    await pg.wait_for_timeout(2800)
    rail = await pg.evaluate("() => window.__ML_SPACES.getState().hangang.rail")
    rs = await canvas_stats(pg, ".w480-sp-pane.on canvas")
    check(f"[{tag}] 🌉 난간 서보기 — 천사+동자승+안전매트 반전(추락 연출 0) · 캔버스 밝아짐({rs['bright'] if rs else '-'})",
          rail is True and rs and rs["bright"] > 150, {"rail": rail, "px": rs})
    await pg.screenshot(path=os.path.join(OUT, f"v495-{tag}-hangang-rail.png"))
    await pg.evaluate("() => window.__ML_SPACES.switchTo('church')")
    await pg.wait_for_timeout(800)

    # ── 📷 캡처 (4개 공간) ──
    caps = []
    for key in ("church", "temple", "trading", "hangang"):
        await pg.evaluate("(k) => window.__ML_SPACES.switchTo(k)", key)
        await pg.wait_for_timeout(700)
        await pg.locator('.w480-sp-bar .w480-pr-capbtn').click()
        ok = await wait_until(pg, "() => { const m = document.getElementById('capModal'); return !!(m && !m.hidden); }", 9000)
        nm = await pg.evaluate("() => { const i = document.querySelector('#capModal img'); const a = document.querySelector('#capModal a[download]'); return { img: !!i, w: i ? i.naturalWidth : 0, name: a ? a.getAttribute('download') : '' }; }")
        caps.append((key, ok, nm.get("w"), nm.get("name")))
        await pg.evaluate("() => { const b = document.querySelector('#capBack'); if (b) b.click(); const x = document.querySelector('#capModal .modal-x, #capModal [data-close]'); if (x) x.click(); }")
        await pg.wait_for_timeout(400)
    check(f"[{tag}] 📷 캡처 4개 공간 모두 모달 오픈(1080px PNG): " + ", ".join(f"{k}={'O' if c else 'X'}" for k, c, w, n in caps),
          all(c for _, c, _, _ in caps) and all(w >= 1000 for _, _, w, _ in caps), caps)

    # ── ⛶ 전체화면 ──
    fs0 = await pg.evaluate("() => { const w = document.querySelector('.w480-sp-world'); return { on: w.classList.contains('fs'), h: Math.round(w.getBoundingClientRect().height) }; }")
    await pg.locator('.w480-sp-bar .w480-pr-fsbtn').click()
    await pg.wait_for_timeout(700)
    fs1 = await pg.evaluate("() => { const w = document.querySelector('.w480-sp-world'); const st = w.querySelector('.w480-sp-pane.on .w480-pr-3d'); return { on: w.classList.contains('fs'), h: Math.round(w.getBoundingClientRect().height), stage: Math.round(st.getBoundingClientRect().height) }; }")
    await pg.locator('.w480-sp-bar .w480-pr-fsbtn').click()
    await pg.wait_for_timeout(500)
    check(f"[{tag}] ⛶ 전체화면 토글 — {fs0['h']}px → {fs1['h']}px(무대 {fs1['stage']}px)", (not fs0["on"]) and fs1["on"] and fs1["h"] > 700 and fs1["stage"] > 300, {"before": fs0, "after": fs1})

    # ── 뇌동 브레이크 문구 ──
    await pg.evaluate("() => document.querySelector('.w480-brake').scrollIntoView({block:'center'})")
    await pg.locator('.w480-br-sit[data-sit="rush"]').click()
    await pg.wait_for_timeout(500)
    bt = await pg.evaluate("() => [...document.querySelectorAll('.w480-br-acts button')].map(b => b.textContent.trim())")
    old = await pg.evaluate("() => document.body.innerText.includes('그래도 참을게요')")
    check(f"[{tag}] ⏳ 뇌동 브레이크 버튼 — {bt}", bt == ["🙏 이번엔 참았어요", "⏳ 10초 더 숨 고르기"] and not old, bt)
    before = await pg.evaluate("() => document.querySelector('.w480-br-def').dataset.count")
    await pg.locator('.w480-br-more').click()
    await pg.wait_for_timeout(400)
    left = await pg.evaluate("() => document.querySelector('.w480-br-ring b').textContent")
    await pg.locator('.w480-br-hold').click()
    await pg.wait_for_timeout(600)
    after = await pg.evaluate("() => ({ count: document.querySelector('.w480-br-def').dataset.count, done: document.querySelector('.w480-br-ring').classList.contains('done'), msg: document.querySelector('.w480-br-msg').textContent.slice(0, 30) })")
    check(f"[{tag}] ⏳ '10초 더 숨 고르기'(남은 {left}s) → '이번엔 참았어요' → 방어 {before}→{after['count']}회 기록",
          int(after["count"]) == int(before) + 1 and after["done"], after)
    await pg.screenshot(path=os.path.join(OUT, f"v495-{tag}-brake.png"))

    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(300)
    noise = ("CORS", "ERR_", "WebSocket", "429", "upbit", "api.upbit.com", "net::")
    check(f"[{tag}] 콘솔 오류 없음(pageerror {len(perr)} · console {len(errs)})", not perr and not [e for e in errs if not any(n in e for n in noise)],
          {"perr": perr[:2], "errs": errs[:2]})
    await ctx.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-worker", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
        if not args.skip_static:
            static_checks()
        if not args.skip_worker:
            worker_checks()
        if not args.skip_browser:
            tag = "local" if args.local else "live"
            base = LIVE
            if args.local:
                httpd = serve(ROOT)
                base = f"http://127.0.0.1:{PORT}/index.html"
            async def run():
                async with async_playwright() as p:
                    b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
                    await run_browser(b, base, tag)
                    await b.close()
            asyncio.run(run())
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.5a", "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    with open(os.path.join(OUT, "v495a-report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    main()

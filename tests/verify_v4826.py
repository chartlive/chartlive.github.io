#!/usr/bin/env python3
"""v4.8.26 검수 — ① 급등/거래대금 더보기 → 100위 모달 ② manifest #0D111A·아이콘 여백 0
③ 기사 공유 og:image 원문 사진 우선 ④ 알림 안내 카드·3단계 안내·인앱 배너·진동.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4826.py --mock
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4826.py            # 라이브 실측

검수 항목
  A) 정적 — app.js v4.8.26 · index.html ?v=4.8.26 ×15 · theme-color #0D111A · sw.js ml-v4.8.26 ·
     manifest background/theme #0D111A + icons purpose any/any/maskable 분리 + ?v=4.8.26 ·
     아이콘 3종 가장자리 흰색·투명(여백) 픽셀 0 · 옛 PWA 문구 삭제 · CSS .w480-albanner z-index 230
  B) 워커(라이브) — /s?u= 와 /s/vw3nc4 를 kakaotalk-scrap/1.0 으로 호출 → og:image·twitter:image 가
     기사 원문 사진(imgnews.pstatic.net, /news/img?url=) · /ranking/kr limit=100 → 100행,
     기본 limit → 10행, 시장 필터(코스피/코스닥) 동작
  C) 브라우저(mock·live, 390×844) — 홈 🔥 랭킹 TOP10 → 더보기 → 100위 모달(전체 화면 근접) ·
     코스피/코스닥 필터 · 급등률/거래대금 전환 · 종목명/코드 검색 · 종목 클릭 → 모달 닫힘 + 상세 시트 ·
     알림 설정 모달 안내 카드(옛 PWA 문구 없음) · 차단/미지원 3단계 안내 · 테스트 알림 → 상단 배너(z-index 230) + 진동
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
import urllib.parse
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
MICRON = "https://n.news.naver.com/mnews/article/009/0005779960"
KAKAO_UA = "kakaotalk-scrap/1.0"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8798

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
    return ok


async def wait_until(pg, js, timeout=15000, step=250):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def tap(pg, sel, nth=0, timeout=15000):
    for _ in range(int(timeout / 250)):
        try:
            els = await pg.query_selector_all(sel)
            if len(els) > nth:
                el = els[nth]
                if await el.is_visible():
                    await el.evaluate("e => e.scrollIntoView({ block: 'center', inline: 'center' })")
                    await pg.wait_for_timeout(120)
                    await el.click()
                    return True
        except Exception:
            pass
        await pg.wait_for_timeout(250)
    return False


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def http_get(url, ua=UA, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, f.read().decode("utf-8", "replace")


# ── mock 랭킹 데이터 (100개) ───────────────────────────────────────
MOCK_NAMES = ["다비오", "엠비디", "페스카로", "온타이드", "두산2우B", "한샘", "SK하이닉스", "삼성전자"]


def mock_rank(query):
    typ = (query.get("type") or ["up"])[0]
    mkt = (query.get("market") or ["all"])[0]
    try:
        lim = int((query.get("limit") or ["10"])[0])
    except ValueError:
        lim = 10
    lim = max(1, min(100, lim))
    rows = []
    for i in range(lim):
        mk = {"all": "KOSPI" if i % 2 == 0 else "KOSDAQ", "kospi": "KOSPI", "kosdaq": "KOSDAQ"}.get(mkt, "KOSPI")
        if typ == "value":
            name = ("거래대금" + MOCK_NAMES[i % len(MOCK_NAMES)]) if i >= len(MOCK_NAMES) else MOCK_NAMES[i]
            pct = round((i - 30) * 0.37, 2)
            val = int(9.9e11 - i * 3.1e9)
        else:
            name = MOCK_NAMES[i] if i < len(MOCK_NAMES) else f"급등종목{i + 1}"
            pct = round(29.9 - i * 0.21, 2)
            val = int(2.4e11 - i * 1.3e9)
        rows.append({
            "rank": i + 1, "code": ("0012G0" if name == "다비오" else f"{100000 + i:06d}" if i < 10 else f"{200000 + i:06d}"),
            "name": name, "market": mk, "kind": "stock",
            "price": 27550 - i * 100, "change": 100, "changePct": pct,
            "volume": 1000000, "value": max(val, 1000000),
            "priceText": f"{27550 - i * 100:,}", "valueText": f"{max(val, 1000000) / 1e8:,.0f}억", "valueEok": 1,
        })
    return {"ok": True, "src": "mock", "type": typ, "market": mkt, "limit": lim, "rows": rows}


async def static_checks(fetch):
    app = fetch("app.js")
    check("app.js VERSION v4.8.26", "const VERSION = 'v4.8.26';" in app)
    check("app.js artWarmShort — 이미지 확정 후 재POST(_shortImg/_shortAgain)",
          "_shortImg" in app and "_shortAgain" in app)
    check("app.js 테마 metaTheme 다크 = #0D111A", "'#0D111A'" in app)

    idx = fetch("index.html")
    check("index.html ?v=4.8.26 ×15 · 옛 ?v=4.8.25 없음",
          idx.count("?v=4.8.26") == 15 and "?v=4.8.25" not in idx, idx.count("?v=4.8.26"))
    check("index.html theme-color #0D111A",
          'name="theme-color" content="#0D111A"' in idx)

    sw = fetch("sw.js")
    check("sw.js VERSION ml-v4.8.26", "const VERSION = 'ml-v4.8.26';" in sw)

    man = fetch("manifest.webmanifest")
    mj = json.loads(man)
    check("manifest background_color·theme_color = #0D111A",
          mj.get("background_color") == "#0D111A" and mj.get("theme_color") == "#0D111A",
          [mj.get("background_color"), mj.get("theme_color")])
    icons = mj.get("icons") or []
    pur = [(i.get("sizes"), i.get("purpose"), i.get("src")) for i in icons]
    check("manifest icons — 192 any · 512 any · maskable-512 maskable 분리 + ?v=4.8.26",
          len(icons) == 3
          and icons[0].get("sizes") == "192x192" and icons[0].get("purpose") == "any"
          and icons[1].get("sizes") == "512x512" and icons[1].get("purpose") == "any"
          and icons[2].get("sizes") == "512x512" and icons[2].get("purpose") == "maskable"
          and all("?v=4.8.26" in i.get("src", "") for i in icons)
          and all("maskable" not in " ".join(str(p) for p in str(i.get("purpose")).split() if p != "maskable") for i in icons),
          pur)

    w = fetch("v480_widgets.js")
    check("더보기 버튼 문구 '더보기 (100위까지 보기) →'", "더보기 (100위까지 보기)" in w)
    check("옛 PWA 백그라운드 문구 삭제", "설치형 앱(PWA)으로 열면 백그라운드에서도 옵니다" not in w)
    check("알림 안내 카드 2문장", "화면이 켜져 있는 동안 급등락·지표·목표가를 실시간으로 알려드려요." in w
          and "브라우저 알림이 꺼져 있어도 화면 상단 알림 배너와 진동은 바로 작동해요!" in w)
    check("차단/미지원 3단계 해결 안내", "1) 주소창 왼쪽 아이콘" in w and "삼성 인터넷" in w)
    check("notify → 인앱 배너 + vibrate([100, 50, 100])",
          "navigator.vibrate([100, 50, 100])" in w and "alertBanner(title, body" in w)

    css = fetch("v480_widgets.css")
    m = re.search(r"\.w480-albanner\{\s*position:fixed[^}]*\}", css)
    check("CSS .w480-albanner z-index 230 (모달 120·토스트 220 위)",
          bool(m) and "z-index:230" in m.group(0), (m.group(0)[:120] if m else ""))
    check("CSS 100위 모달 클래스 · 더보기 버튼", ".w480-rk100-wrap" in css and ".w480-rk-more" in css)

    wk = fetch("worker/index.js")
    check("워커 naverRanking limit·index 페이지네이션 · shareImgOk",
          "RANK_LIMIT_MAX = 100" in wk and "function shareImgOk" in wk and "function rankLimit" in wk)

    # 아이콘 가장자리 — 흰색·투명(여백) 픽셀 0
    try:
        from PIL import Image
        from collections import Counter
        for name in ("icon-512.png", "icon-192.png", "icon-maskable-512.png"):
            im = Image.open(os.path.join(ROOT, "icons", name)).convert("RGBA")
            w0, h0 = im.size
            px = im.load()
            edge = ([px[x, 0] for x in range(w0)] + [px[x, h0 - 1] for x in range(w0)] +
                    [px[0, y] for y in range(h0)] + [px[w0 - 1, y] for y in range(h0)])
            bad = sum(1 for r, g, b, a in edge if a < 250 or (r > 235 and g > 235 and b > 235))
            top = Counter(edge).most_common(1)[0]
            check(f"아이콘 {name} 가장자리 흰색·여백 픽셀 0 (배경 #0D111A)",
                  bad == 0 and top[0][:3] == (13, 17, 26), {"size": im.size, "bad": bad, "edge": top})
    except Exception as e:  # pragma: no cover
        check("아이콘 가장자리 검증", False, str(e))


def worker_live_checks():
    # ① 기사 공유 og:image — /s?u= 와 단축링크 /s/vw3nc4
    for label, u in (("/s?u= 마이크론", WORKER + "/s?u=" + urllib.parse.quote(MICRON, safe="")),
                     ("/s/vw3nc4 단축링크", WORKER + "/s/vw3nc4")):
        try:
            st, html = http_get(u, ua=KAKAO_UA)
            og = (re.search(r'property="og:image" content="([^"]*)"', html) or [None, ""])[1]
            tw = (re.search(r'name="twitter:image" content="([^"]*)"', html) or [None, ""])[1]
            check(f"공유 {label} og:image = 기사 원문 사진(imgnews.pstatic.net · /news/img?url=)",
                  st == 200 and "imgnews.pstatic.net" in og and "/news/img?url=" in og and og == tw, og[:130])
        except Exception as e:
            check(f"공유 {label} og:image", False, str(e))
    # ② 랭킹 limit
    try:
        _, t = http_get(WORKER + "/ranking/kr?type=up&limit=100")
        j = json.loads(t)
        rows = j.get("rows", [])
        check("워커 /ranking/kr?type=up&limit=100 → 100행(1~100위)",
              j.get("ok") and len(rows) == 100 and rows[0].get("rank") == 1 and rows[-1].get("rank") == 100,
              {"n": len(rows), "first": rows[0].get("name") if rows else None, "last": rows[-1].get("name") if rows else None})
        check("행 필드 — 순위·종목명·코드·현재가·등락률·거래대금",
              all(k in rows[0] for k in ("rank", "name", "code", "price", "changePct", "value", "valueText")),
              list(rows[0].keys())[:12] if rows else "")
    except Exception as e:
        check("워커 /ranking/kr limit=100", False, str(e))
    try:
        _, t = http_get(WORKER + "/ranking/kr?type=up")
        j = json.loads(t)
        check("워커 /ranking/kr 기본 limit → 10행", j.get("ok") and len(j.get("rows", [])) == 10 and j.get("limit") == 10, j.get("limit"))
    except Exception as e:
        check("워커 /ranking/kr 기본 limit", False, str(e))
    for q, want_mk in (("type=up&market=kospi&limit=100", "KOSPI"), ("type=value&market=kosdaq&limit=100", "KOSDAQ")):
        try:
            _, t = http_get(WORKER + "/ranking/kr?" + q)
            j = json.loads(t)
            rows = j.get("rows", [])
            check(f"워커 /ranking/kr?{q} → 100행 · {want_mk}",
                  j.get("ok") and len(rows) == 100 and all(str(r.get("market")) == want_mk for r in rows),
                  {"n": len(rows), "mkt": sorted(set(str(r.get("market")) for r in rows))})
        except Exception as e:
            check(f"워커 /ranking/kr?{q}", False, str(e))


async def run_browser(browser, base_url, tag, live=False):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
    pg = await ctx.new_page()
    errs, perr, reqs = [], [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:200]))
    pg.on("request", lambda r: reqs.append(r.url))

    async def mock_rank_route(route):
        u = route.request.url
        q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
        payload = mock_rank(q)
        await route.fulfill(status=200, content_type="application/json",
                            headers={"access-control-allow-origin": "*"},
                            body=json.dumps(payload, ensure_ascii=False))
    if not live:
        await pg.route("**/ranking/kr*", mock_rank_route)

    await pg.goto(base_url + "?v=4.8.26", wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(1500)
    ver = await pg.evaluate("() => VERSION")
    check(f"[{tag}] 앱 VERSION v4.8.26", ver == "v4.8.26", ver)

    # ── ① 홈 🔥 랭킹 TOP10 → 더보기 → 100위 모달 ─────────────────────
    home_ok = await wait_until(pg, "() => document.querySelectorAll('.w480-rank .w480-rk').length >= 10", 30000)
    check(f"[{tag}] 홈 랭킹 TOP10 카드 10행 표시", home_ok)
    if not home_ok:
        await ctx.close()
        return
    more = await pg.evaluate("""() => {
      const b = document.querySelector('.w480-rank .w480-rk-more');
      return b ? { text: b.innerText.trim(), visible: b.offsetParent !== null } : null;
    }""")
    check(f"[{tag}] '더보기 (100위까지 보기) →' 버튼 표시",
          bool(more) and more["visible"] and "더보기" in more["text"] and "100위" in more["text"], more)

    await tap(pg, ".w480-rank .w480-rk-more")
    opened = await wait_until(pg, "() => !!document.querySelector('.w480-rk100-wrap .w480-modal')", 6000)
    check(f"[{tag}] 더보기 클릭 → 100위 모달 열림", opened)
    if not opened:
        await ctx.close()
        return
    rows_ok = await wait_until(pg, "() => document.querySelectorAll('.w480-rk100-row').length === 100", 20000)
    st100 = await pg.evaluate("""() => {
      const wrap = document.querySelector('.w480-rk100-wrap');
      const md = wrap.querySelector('.w480-modal');
      const r = md.getBoundingClientRect();
      const rows = [...wrap.querySelectorAll('.w480-rk100-row')];
      const nos = rows.map(x => Number(x.querySelector('.w480-rk100-no').innerText));
      const first = rows[0] ? rows[0].innerText.replace(/\\s+/g, ' ').trim() : '';
      const last = rows[rows.length - 1] ? rows[rows.length - 1].innerText.replace(/\\s+/g, ' ').trim() : '';
      const g = wrap.querySelector('.w480-modal-body').getBoundingClientRect();
      return {
        n: rows.length, first, last, minNo: Math.min(...nos), maxNo: Math.max(...nos),
        modal: { w: Math.round(r.width), h: Math.round(r.height) },
        body: { w: Math.round(g.width), h: Math.round(g.height) },
        hasName: !!(rows[0] && rows[0].querySelector('.w480-rk100-nm') && rows[0].querySelector('.w480-rk100-nm').innerText.trim()),
        hasCode: !!(rows[0] && /\\d|G0/.test(rows[0].querySelector('.w480-rk100-nm i').innerText)),
        hasPrice: !!(rows[0] && rows[0].querySelector('.w480-rk100-px b').innerText.trim()),
        hasPct: !!(rows[0] && /%/.test(rows[0].querySelector('.w480-rk100-px span').innerText)),
        hasValue: !!(rows[0] && rows[0].querySelector('.w480-rk100-val').innerText.trim()),
        title: wrap.querySelector('.w480-modal-hd b').innerText.trim(),
      };
    }""")
    check(f"[{tag}] 100행 렌더 (1~100위 연속)", rows_ok and st100["n"] == 100 and st100["minNo"] == 1 and st100["maxNo"] == 100,
          {"n": st100["n"], "min": st100["minNo"], "max": st100["maxNo"]})
    check(f"[{tag}] 행 필드 — 순위·종목명·코드·현재가·등락률·거래대금",
          st100["hasName"] and st100["hasCode"] and st100["hasPrice"] and st100["hasPct"] and st100["hasValue"],
          {"first": st100["first"][:90], "last": st100["last"][:90]})
    check(f"[{tag}] 100위 모달이 전체 화면에 가까운 큰 모달 (390×844)",
          st100["modal"]["w"] >= 388 and st100["modal"]["h"] >= 800,
          st100["modal"])
    check(f"[{tag}] 모달 제목 '급등·거래대금 100위'", "100위" in st100["title"], st100["title"])
    await pg.screenshot(path=os.path.join(OUT, f"v4826-{tag}-rank100.png"))
    print("SHOT=" + os.path.join(OUT, f"v4826-{tag}-rank100.png"))

    # ── 시장 필터 — 코스피 ──
    nreq0 = len(reqs)
    await tap(pg, '.w480-rk100-m [data-rm="kospi"]')
    got_req = False
    for _ in range(60):
        new = reqs[nreq0:]
        if any("/ranking/kr" in u and "market=kospi" in u and "limit=100" in u for u in new):
            got_req = True
            break
        await pg.wait_for_timeout(200)
    await pg.wait_for_timeout(400)
    k = await pg.evaluate("""() => {
      const rows = [...document.querySelectorAll('.w480-rk100-row')];
      return { n: rows.length, mk: rows.map(r => (r.querySelector('.w480-rk100-nm i').innerText.match(/KOSPI|KOSDAQ/) || [''])[0]),
               uniq: [...new Set(rows.map(r => (r.querySelector('.w480-rk100-nm i').innerText.match(/KOSPI|KOSDAQ/) || [''])[0]))] };
    }""")
    check(f"[{tag}] 코스피 필터 → /ranking/kr?market=kospi&limit=100 호출 · 행 전부 KOSPI",
          got_req and k["n"] >= 50 and k["uniq"] == ["KOSPI"], {"req": got_req, "n": k["n"], "uniq": k["uniq"]})

    # ── 거래대금 전환 ──
    nreq1 = len(reqs)
    await tap(pg, '.w480-rk100-t [data-rt="value"]')
    got_req2 = False
    for _ in range(60):
        if any("/ranking/kr" in u and "type=value" in u and "market=kospi" in u and "limit=100" in u for u in reqs[nreq1:]):
            got_req2 = True
            break
        await pg.wait_for_timeout(200)
    await wait_until(pg, "() => document.querySelectorAll('.w480-rk100-row').length >= 50", 15000)
    await pg.wait_for_timeout(300)
    v = await pg.evaluate("""() => {
      const rows = [...document.querySelectorAll('.w480-rk100-row')];
      return { n: rows.length, first: rows[0] ? rows[0].innerText.replace(/\\s+/g, ' ').trim() : '' };
    }""")
    check(f"[{tag}] 거래대금 전환 → type=value&market=kospi&limit=100 · 50행 이상",
          got_req2 and v["n"] >= 50, {"req": got_req2, "n": v["n"], "first": v["first"][:70]})

    # ── 검색(종목명 → 코드) ──
    sample = await pg.evaluate("""() => {
      const r = document.querySelector('.w480-rk100-row');
      return { name: r.querySelector('.w480-rk100-nm').childNodes[0].textContent.trim(),
               code: r.querySelector('.w480-rk100-nm i').innerText.trim().split(' ')[0] };
    }""")
    q_name = sample["name"][:2]
    await pg.fill(".w480-rk100-search input", q_name)
    await pg.wait_for_timeout(350)
    s1 = await pg.evaluate("""() => {
      const rows = [...document.querySelectorAll('.w480-rk100-row')];
      return { n: rows.length, names: rows.slice(0, 3).map(r => r.querySelector('.w480-rk100-nm').childNodes[0].textContent.trim()),
               nos: rows.slice(0, 3).map(r => Number(r.querySelector('.w480-rk100-no').innerText)) };
    }""")
    check(f"[{tag}] 종목명 검색 '{q_name}' → 일치 행만 표시(원 순위 유지)",
          s1["n"] >= 1 and all(q_name in nm for nm in s1["names"]) and min(s1["nos"]) >= 1, s1)
    await pg.screenshot(path=os.path.join(OUT, f"v4826-{tag}-rank100-search.png"))
    await pg.fill(".w480-rk100-search input", sample["code"])
    await pg.wait_for_timeout(350)
    s2 = await pg.evaluate("""() => {
      const rows = [...document.querySelectorAll('.w480-rk100-row')];
      return { n: rows.length, codes: rows.slice(0, 3).map(r => r.querySelector('.w480-rk100-nm i').innerText.trim().split(' ')[0]) };
    }""")
    check(f"[{tag}] 종목코드 검색 '{sample['code']}' → 코드 일치 행만 표시",
          s2["n"] >= 1 and all(sample["code"] in c for c in s2["codes"]), s2)
    await pg.fill(".w480-rk100-search input", "")
    await pg.wait_for_timeout(350)

    # ── 종목 클릭 → 모달 닫힘 + 상세 차트 시트 ──
    click_code = await pg.evaluate("""() => {
      const r = document.querySelector('.w480-rk100-row');
      r.scrollIntoView({ block: 'center' });
      return r.getAttribute('data-code');
    }""")
    await tap(pg, ".w480-rk100-row")
    detail_ok = await wait_until(pg, "() => !document.querySelector('.w480-rk100-wrap') && (() => { const s = document.querySelector('#sheet'); return s && !s.hidden && s.classList.contains('open'); })()", 8000)
    det = await pg.evaluate("""() => {
      const s = document.querySelector('#sheet');
      return s ? { hidden: s.hidden, open: s.classList.contains('open'), text: (s.innerText || '').replace(/\\s+/g, ' ').slice(0, 120) } : null;
    }""")
    check(f"[{tag}] 종목 클릭 → 모달 닫힘 + 상세 차트 시트 열림 (code {click_code})", detail_ok, det)
    await pg.wait_for_timeout(600)
    await pg.screenshot(path=os.path.join(OUT, f"v4826-{tag}-detail.png"))
    print("SHOT=" + os.path.join(OUT, f"v4826-{tag}-detail.png"))
    # 상세 시트 닫기
    try:
        await pg.evaluate("() => { const b = document.querySelector('#sheetClose'); if (b) b.click(); }")
    except Exception:
        pass
    await pg.wait_for_timeout(400)

    # ── ③ 알림 모달 — 안내 카드 · 3단계 안내 · 테스트 배너 ──
    await tap(pg, '#tabbar [data-nav="tools"]')
    await pg.wait_for_timeout(500)
    # 차단 상태로 가정하고 모달 열기 (mock: window.Notification 교체, live: permission getter 덮어쓰기)
    if not live:
        await pg.evaluate("""() => {
          class FakeNotif { constructor(t, o) { (window.__notified = window.__notified || []).push(t); } }
          FakeNotif.permission = 'denied';
          FakeNotif.requestPermission = async () => 'denied';
          window.Notification = FakeNotif;
          window.__vib = null;
          try { Object.defineProperty(navigator, 'vibrate', { value: (pat) => { window.__vib = pat; return true; }, configurable: true }); } catch (_) {}
        }""")
    else:
        await pg.evaluate("""() => {
          window.__vib = null;
          try { Object.defineProperty(navigator, 'vibrate', { value: (pat) => { window.__vib = pat; return true; }, configurable: true }); } catch (_) {}
          try { Object.defineProperty(Notification, 'permission', { get: () => 'denied', configurable: true }); } catch (_) {}
        }""")
    ok_btn = await tap(pg, "#alertSetBtn")
    opened2 = await wait_until(pg, "() => !!document.querySelector('.w480-modal-wrap .w480-alset')", 6000)
    check(f"[{tag}] 설정 탭 #alertSetBtn → 알림 설정 모달 열림", ok_btn and opened2)
    if opened2:
        al = await pg.evaluate("""() => {
          const root = document.querySelector('.w480-alset');
          const guide = root.querySelector('.w480-al-guide');
          const fix = root.querySelector('.w480-al-fix');
          const txt = root.innerText.replace(/\\s+/g, ' ');
          const pstat = root.querySelector('.w480-al-pstat').innerText.trim();
          const fs = fix ? getComputedStyle(fix) : null;
          return {
            guideT: guide ? guide.querySelector('b').innerText.trim() : '',
            guideB: guide ? guide.querySelector('p').innerText.trim() : '',
            oldPwa: txt.includes('설치형 앱(PWA)으로 열면') || txt.includes('백그라운드에서도 옵니다'),
            pstat,
            fixHidden: fix ? fix.hidden : null,
            fixDisplay: fs ? fs.display : '',
            fixSteps: fix ? [...fix.querySelectorAll('li')].map(x => x.innerText.trim()) : [],
            fixSmall: fix ? (fix.querySelector('small') ? fix.querySelector('small').innerText.trim() : '') : '',
          };
        }""")
        check(f"[{tag}] 상단 안내 카드 2문장 (실시간 · 상단 배너/진동)",
              "화면이 켜져 있는 동안" in al["guideT"] and "급등락" in al["guideT"]
              and "화면 상단 알림 배너와 진동" in al["guideB"], al["guideT"] + " / " + al["guideB"])
        check(f"[{tag}] 옛 '설치형 앱(PWA)으로 열면 백그라운드에서도 옵니다' 문구 없음", not al["oldPwa"], al["oldPwa"])
        check(f"[{tag}] 차단 상태 → 3단계 해결 안내 박스 표시 (안드로이드 크롬·삼성 인터넷)",
              al["fixHidden"] is False and len(al["fixSteps"]) == 3 and "삼성 인터넷" in " ".join(al["fixSteps"])
              and "다른 브라우저" in al["fixSmall"], al["fixSteps"])
        await pg.screenshot(path=os.path.join(OUT, f"v4826-{tag}-alert-guide.png"))
        print("SHOT=" + os.path.join(OUT, f"v4826-{tag}-alert-guide.png"))

        # ── 테스트 알림 → 상단 인앱 배너 + 진동 ──
        await tap(pg, '.w480-alset [data-test="1"]')
        ban_ok = await wait_until(pg, "() => { const b = document.querySelector('.w480-albanner'); return b && b.classList.contains('on'); }", 6000)
        await pg.wait_for_timeout(350)
        bn = await pg.evaluate("""() => {
          const b = document.querySelector('.w480-albanner');
          const w = document.querySelector('.w480-modal-wrap');
          const t = document.querySelector('#toast');
          if (!b) return null;
          const r = b.getBoundingClientRect();
          const cs = getComputedStyle(b);
          return {
            on: b.classList.contains('on'), z: Number(cs.zIndex),
            modalZ: w ? Number(getComputedStyle(w).zIndex) : -1,
            toastZ: t ? Number(getComputedStyle(t).zIndex) : -1,
            title: b.querySelector('.w480-albanner-t').innerText.trim(),
            body: b.querySelector('.w480-albanner-b').innerText.trim(),
            rect: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) },
            opacity: Number(cs.opacity),
            vib: window.__vib,
          };
        }""")
        check(f"[{tag}] 테스트 알림 → 모달 위 최상단 인앱 배너 표시 (z-index 230 > 모달 120 · 토스트 220)",
              ban_ok and bn and bn["on"] and bn["z"] >= 220 and bn["z"] == 230 and bn["z"] > bn["modalZ"] and bn["z"] >= bn["toastZ"],
              bn)
        check(f"[{tag}] 배너 — 화면 상단(y<120) · 제목·내용 표시 · 불투명",
              bn and bn["rect"]["y"] < 120 and bn["rect"]["w"] > 300 and bn["rect"]["h"] > 40
              and bn["title"] and bn["body"] and bn["opacity"] >= 0.99,
              bn and {"rect": bn["rect"], "title": bn["title"], "body": bn["body"][:70], "op": bn["opacity"]})
        check(f"[{tag}] 진동 navigator.vibrate([100, 50, 100]) 호출", bn and bn["vib"] == [100, 50, 100], bn and bn["vib"])
        await pg.screenshot(path=os.path.join(OUT, f"v4826-{tag}-alert-banner.png"))
        print("SHOT=" + os.path.join(OUT, f"v4826-{tag}-alert-banner.png"))

        # ── 미지원 상태 → 해결 안내 표시 · 허용 상태 → 안내 숨김 ──
        if not live:
            await pg.evaluate("() => { window.Notification = undefined; }")
        else:
            await pg.evaluate("() => { try { Object.defineProperty(Notification, 'permission', { get: () => 'unsupported', configurable: true }); } catch (_) {} }")
        await tap(pg, ".w480-modal-x")
        await pg.wait_for_timeout(300)
        await tap(pg, "#alertSetBtn")
        await wait_until(pg, "() => !!document.querySelector('.w480-modal-wrap .w480-alset')", 6000)
        un = await pg.evaluate("""() => {
          const root = document.querySelector('.w480-alset');
          const fix = root.querySelector('.w480-al-fix');
          return { pstat: root.querySelector('.w480-al-pstat').innerText.trim(), fixHidden: fix ? fix.hidden : null };
        }""")
        check(f"[{tag}] 지원 안 됨 상태 → 해결 안내 박스 표시", un["fixHidden"] is False, un)

        if not live:
            await pg.evaluate("""() => {
              class G { constructor(){} }
              G.permission = 'granted';
              G.requestPermission = async () => 'granted';
              window.Notification = G;
            }""")
        else:
            await pg.evaluate("() => { try { Object.defineProperty(Notification, 'permission', { get: () => 'granted', configurable: true }); } catch (_) {} }")
        await tap(pg, ".w480-modal-x")
        await pg.wait_for_timeout(300)
        await tap(pg, "#alertSetBtn")
        await wait_until(pg, "() => !!document.querySelector('.w480-modal-wrap .w480-alset')", 6000)
        gr = await pg.evaluate("""() => {
          const root = document.querySelector('.w480-alset');
          const fix = root.querySelector('.w480-al-fix');
          const btn = root.querySelector('[data-perm]');
          return { pstat: root.querySelector('.w480-al-pstat').innerText.trim(), fixHidden: fix ? fix.hidden : null, btnHidden: btn ? btn.hidden : null };
        }""")
        check(f"[{tag}] 허용 상태 → 해결 안내 숨김 · 허용 버튼 숨김", gr["fixHidden"] is True and gr["btnHidden"] is True, gr)

    check(f"[{tag}] JS 예외 0", len(perr) == 0, perr[:3])
    if live:
        site_errs = [e for e in errs if "127.0.0.1" in e or "chartlive" in e]
        check(f"[{tag}] 사이트 콘솔 오류 0", len(site_errs) == 0, errs[:3])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
        if args.mock:
            httpd = serve()
            base = f"http://127.0.0.1:{PORT}/index.html"

            def fetch(name):
                with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
                    return f.read()
            await static_checks(fetch)

            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox"])
                await run_browser(b, base, "mock", live=False)
                await b.close()
        else:
            def fetch(name):
                return http_get(LIVE + name + "?v=4.8.26")[1]
            await static_checks(fetch)
            worker_live_checks()

            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox"])
                await run_browser(b, LIVE, "live", live=True)
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()

    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:12]))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())

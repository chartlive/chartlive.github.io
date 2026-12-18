#!/usr/bin/env python3
"""v4.9.3a 검수 — 📷 새창·모달 캡처 버튼 (🗺️ 히트맵 · 💾 D램 현물가 · 📅 경제지표 · 📰 기사).

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v493a.py            # 라이브
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v493a.py --local    # 로컬

검수 항목
  A) 정적 — app.js VERSION v4.9.3 · capHeatImage/capDramImage/capCalModalImage/bindModalCaps/modalCapOpen
            styles.css .cap-cam · index.html ?v=4.9.3 전환 + 4개 모달 헤더 📷 버튼 · sw.js ml-v4.9.3
  B) 브라우저 PC(1440×900) — 히트맵 → 📷 → openCapModal 2160×1530 실제 이미지 · 미국식 초록↑/빨강↓ →
            한국식 토글 후 캡처 빨강↑/파랑↓ · D램 현물가 · 경제지표 · 기사 헤더 📷 → openCapModal 정상 오픈
  C) 브라우저 모바일(390×844) — 4개 모달 헤더 📷 버튼 위치(✕ 왼쪽·겹침 0) · 히트맵 캡처 → openCapModal ·
            경제지표 캡처 → openCapModal · JS 예외 0
스크린샷: screenshots/v493a-{tag}-heat-cap.png · -heat-card.png · -dram-cap.png · -cal-cap.png ·
          -art-cap.png · -heat-cap-m.png · 리포트 v493a-{tag}-report.json
"""
import argparse
import asyncio
import base64
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8894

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


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    app, css, idx, sw = rd("app.js"), rd("styles.css"), rd("index.html"), rd("sw.js")

    check("app.js VERSION = v4.9.3", "const VERSION = 'v4.9.3';" in app)
    check("index.html 전 ?v=4.9.3 (styles·위젯·app 등) · 구버전 ?v=4.9.2 없음",
          "styles.css?v=4.9.3" in idx and "v480_widgets.js?v=4.9.3" in idx
          and "v480_widgets.css?v=4.9.3" in idx and "app.js?v=4.9.3" in idx
          and "?v=4.9.2" not in idx)
    check("sw.js ml-v4.9.3 · v4.9.3 주석", "const VERSION = 'ml-v4.9.3';" in sw and "v4.9.3:" in sw)

    check("index.html — #heatModal 헤더 📷(#heatCap) 색상 토글과 ✕ 사이",
          idx.index('id="heatColorSeg"') < idx.index('id="heatCap"') < idx.index('id="heatClose"')
          and 'heat-x heat-cap' in idx and 'id="heatCap"' in idx)
          
    check("index.html — #dramModal·#calModal·#artModal 헤더 📷(dramCap/calModalCap/artCap) ✕ 왼쪽",
          all(s in idx for s in ('id="dramCap"', 'id="calModalCap"', 'id="artCap"'))
          and re.search(r'id="dramCap"[\s\S]{0,140}id="dramClose"', idx) is not None
          and re.search(r'id="calModalCap"[\s\S]{0,140}id="calModalClose"', idx) is not None
          and re.search(r'id="artCap"[\s\S]{0,140}id="artClose"', idx) is not None
          and 'class="art-top has-cap"' in idx and 'class="calm-top has-cap"' in idx)
    check("styles.css — .cap-cam(✕ 왼쪽 절대 배치) · .has-cap 오른쪽 여백 · .heat-x.heat-cap",
          ".cap-cam{" in css and "right:42px" in css and ".art-top.has-cap, .calm-top.has-cap{ padding-right:80px; }" in css
          and ".heat-x.heat-cap" in css)

    check("app.js — capHeatImage · HEAT_CAP 1440×1020 · 1.5배 · heatCapPalette(미국식/한국식)",
          "function capHeatImage()" in app and "const HEAT_CAP = { W: 1440, H: 1020, S: 1.5 };" in app
          and "function heatCapPalette(col)" in app
          and "up1: '#16A34A', up2: '#15803D', dn1: '#DC2626', dn2: '#B91C1C'" in app
          and "up1: '#DC2626', up2: '#B91C1C', dn1: '#2563EB', dn2: '#1D4ED8'" in app
          and "heatSquarify(secs.map((s) => ({ key: s.id, value: s.value }))" in app
          and "market-live-us-heatmap-" in app)
    check("app.js — capDramImage(추이 차트·같은 섹션 시세) · capCalModalImage(이전/예상/실제·시장 영향)",
          "function capDramImage()" in app and "같은 섹션 현물가" in app
          and "function capCalModalImage()" in app and ".calm-nums > div" in app and ".calm-sec" in app)
    check("app.js — modalCapOpen(openCapModal 연결) · bindModalCaps 4종 연결 · init 호출",
          "async function modalCapOpen(fn, failMsg)" in app and "openCapModal(blob, out.name, out.text, out.cv);" in app
          and "function bindModalCaps()" in app
          and "on('#heatCap'," in app and "on('#dramCap'," in app and "on('#calModalCap'," in app and "on('#artCap', artShareCard);" in app
          and "bindModalCaps();   /* v4.9.3" in app)


# ══════════════════════════════════════════════════════════════════════
# B/C) 브라우저 검사
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, js, timeout=15000, step=150):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def dismiss_banner(pg):
    try:
        await pg.evaluate("""() => { const x = document.querySelector('.w480-albanner.on .w480-albanner-x'); if (x) x.click(); }""")
        await pg.wait_for_timeout(200)
    except Exception:
        pass


async def cap_state(pg):
    return await pg.evaluate("""() => {
      const m = document.querySelector('#capModal'), img = document.querySelector('#capImg');
      const meta = document.querySelector('#capMeta');
      return { open: !!m && !m.hidden, nw: img ? img.naturalWidth : 0, nh: img ? img.naturalHeight : 0,
               meta: meta ? meta.textContent : '', src: (img && img.src) ? img.src.slice(0, 24) : '' };
    }""")


async def save_card(pg, path):
    data = await pg.evaluate("() => document.querySelector('#capImg') ? document.querySelector('#capImg').src : ''")
    if not data or "," not in data:
        return 0
    raw = base64.b64decode(data.split(",", 1)[1])
    with open(path, "wb") as f:
        f.write(raw)
    return len(raw)


async def close_cap(pg):
    await pg.click("#capClose")
    await pg.wait_for_timeout(250)


def btn_rect_js(sel):
    return f"""(sel => {{ const el = document.querySelector(sel); if (!el) return null; const r = el.getBoundingClientRect(); return {{ x: r.x, y: r.y, w: r.width, h: r.height, right: r.right, bottom: r.bottom, txt: el.textContent.trim() }}; }})('{sel}')"""


async def rect(pg, sel):
    return await pg.evaluate(btn_rect_js(sel))


HEAT_PIX_JS = """() => {
  const out = capHeatImage();
  if (!out || !out.cv) return null;
  const cv = out.cv, ctx = cv.getContext('2d');
  const d = ctx.getImageData(0, 0, cv.width, cv.height).data;
  let green = 0, red = 0, blue = 0;
  for (let i = 0; i < d.length; i += 4 * 53) {
    const r = d[i], g = d[i + 1], b = d[i + 2];
    if (g > r + 30 && g > b + 20 && g > 90) green++;
    else if (r > g + 60 && r > b + 40 && r > 120) red++;
    else if (b > r + 50 && b > g + 20 && b > 150) blue++;
  }
  return { w: cv.width, h: cv.height, green, red, blue };
}"""


async def run_pc(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2,
                                    locale="ko-KR", timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:240]))
    if tag == "live":
        await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"),
                       lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?v=4.9.3&t={int(time.time())}"))
        await pg.route(re.compile(r"sw\.js(\?.*)?$"),
                       lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))
    await pg.goto(base, wait_until="domcontentloaded")
    await wait_until(pg, "() => typeof VERSION !== 'undefined' && document.getElementById('view-home') && !document.getElementById('view-home').hidden", 20000)
    check(f"[PC-{tag}] 버전 = v4.9.3", (await pg.evaluate("() => VERSION")) == "v4.9.3", await pg.evaluate("() => VERSION"))
    await dismiss_banner(pg)

    # ── 1) 🗺️ 히트맵 캡처
    await pg.click("#homeHeatBtn")
    ok = await wait_until(pg, "() => { const m = document.getElementById('heatModal'); return m && !m.hidden && document.querySelectorAll('.ht-tile').length === 44; }", 8000)
    check(f"[PC-{tag}] 히트맵 모달 열림 · 44타일", ok)
    await pg.wait_for_timeout(1500)
    hcap, hx, hseg = await rect(pg, "#heatCap"), await rect(pg, "#heatClose"), await rect(pg, "#heatColorSeg")
    check(f"[PC-{tag}] 히트맵 헤더 📷(#heatCap) — 색상 토글과 ✕ 사이 · 36px · 겹침 0",
          bool(hcap) and hcap["txt"] == "📷" and hcap["w"] >= 30 and hcap["right"] <= hx["x"] + 1 and hcap["x"] >= hseg["right"] - 1
          and hcap["x"] >= 0 and hcap["right"] <= 1440, {"cap": hcap, "seg": hseg, "close": hx})
    await pg.click("#heatCap")
    ok = await wait_until(pg, "() => !document.querySelector('#capModal').hidden && document.querySelector('#capImg') && document.querySelector('#capImg').naturalWidth > 0", 12000)
    await pg.wait_for_timeout(600)
    st = await cap_state(pg)
    check(f"[PC-{tag}] 🗺️ 히트맵 📷 → openCapModal 열림 · 2160×1530 고화질(1440×1020×1.5) · 1장",
          ok and st["open"] and st["nw"] == 2160 and st["nh"] == 1530 and "2160×1530px" in st["meta"] and "1장 고화질" in st["meta"],
          st)
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v493a-{tag}-heat-cap.png"))
    sz = await save_card(pg, os.path.join(OUT, f"v493a-{tag}-heat-card.png"))
    check(f"[PC-{tag}] 히트맵 캡처 카드 PNG 저장(실제 이미지) · 100KB 이상", sz > 100000, sz)
    await close_cap(pg)

    # 미국식(기본) 색 확인 — 캔버스 재렌더 픽셀 집계
    px_us = await pg.evaluate(HEAT_PIX_JS)
    check(f"[PC-{tag}] 히트맵 캡처 미국식 색 — 초록(상승)·빨강(하락) 타일 픽셀 존재",
          px_us and px_us["green"] > 200 and px_us["red"] > 60, px_us)
    # 한국식 토글 → 캡처: 상승 빨강 · 하락 파랑
    await pg.click("#heatColorSeg [data-heatcol=kr]")
    await pg.wait_for_timeout(350)
    px_kr = await pg.evaluate(HEAT_PIX_JS)
    check(f"[PC-{tag}] 한국식 토글 후 히트맵 캡처 — 빨강·파랑 타일 · 초록 타일 없음",
          px_kr and px_kr["red"] > 200 and px_kr["blue"] > 60 and px_kr["green"] < 10, px_kr)
    await pg.click("#heatCap")
    ok = await wait_until(pg, "() => !document.querySelector('#capModal').hidden && document.querySelector('#capImg').naturalWidth > 0", 10000)
    await pg.wait_for_timeout(500)
    st2 = await cap_state(pg)
    await save_card(pg, os.path.join(OUT, f"v493a-{tag}-heat-card-kr.png"))
    check(f"[PC-{tag}] 한국식 색으로 히트맵 캡처 → openCapModal 정상 · 2160×1530", ok and st2["nw"] == 2160 and st2["nh"] == 1530, st2)
    await close_cap(pg)
    await pg.click("#heatColorSeg [data-heatcol=us]")
    await pg.wait_for_timeout(250)
    await pg.click("#heatClose")
    await pg.wait_for_timeout(300)

    # ── 2) 💾 D램 현물가 모달 캡처
    opened = await pg.evaluate("""async () => { try { const d = await loadDramSpot(true); if (!d || !d.sections) return null;
        const s = d.sections.find(x => x.rows && x.rows.length); if (!s) return null; const row = s.rows[0];
        openDramChart(row.k, row.n, s.sec); return { k: row.k, n: row.n, sec: s.sec }; } catch (e) { return null; } }""")
    check(f"[PC-{tag}] D램 현물가 모달 열기(항목 준비)", bool(opened), opened)
    await pg.wait_for_timeout(1200)
    dcap, dx = await rect(pg, "#dramCap"), await rect(pg, "#dramClose")
    check(f"[PC-{tag}] 현물가 헤더 📷(#dramCap) — ✕ 왼쪽 · 겹침 0",
          bool(dcap) and dcap["txt"] == "📷" and dcap["w"] >= 28 and dcap["right"] <= dx["x"] + 1, {"cap": dcap, "close": dx})
    await pg.click("#dramCap")
    ok = await wait_until(pg, "() => !document.querySelector('#capModal').hidden && document.querySelector('#capImg') && document.querySelector('#capImg').naturalWidth > 0", 12000)
    await pg.wait_for_timeout(500)
    st = await cap_state(pg)
    check(f"[PC-{tag}] 💾 D램 현물가 📷 → openCapModal 정상 오픈 · 1050px 폭 카드",
          ok and st["open"] and st["nw"] == 1050 and st["nh"] > 1050, st)
    await pg.screenshot(path=os.path.join(OUT, f"v493a-{tag}-dram-cap.png"))
    sz = await save_card(pg, os.path.join(OUT, f"v493a-{tag}-dram-card.png"))
    check(f"[PC-{tag}] 현물가 캡처 카드 PNG 저장", sz > 50000, sz)
    await close_cap(pg)
    await pg.click("#dramClose")
    await pg.wait_for_timeout(300)

    # ── 3) 📅 경제지표 모달 캡처
    cal = await pg.evaluate("""async () => { try { await loadCalendar(); const arr = (CAL.data || []);
        const fired = arr.filter(e => e && e.actual != null && String(e.actual).trim() !== '' && e.forecast);
        const withNum = arr.filter(e => e && (e.forecast || e.previous));
        const ev = fired[0] || withNum[0] || arr[0]; if (!ev) return null; openCalModal(ev);
        return { title: calTitle(ev), fired: !!(ev.actual != null && String(ev.actual).trim() !== '') }; } catch (e) { return null; } }""")
    check(f"[PC-{tag}] 경제지표 상세 모달 열기(모달 내용 준비)", bool(cal), cal)
    await pg.wait_for_timeout(400)
    ccap, cx = await rect(pg, "#calModalCap"), await rect(pg, "#calModalClose")
    check(f"[PC-{tag}] 경제지표 헤더 📷(#calModalCap) — ✕ 왼쪽 · 겹침 0",
          bool(ccap) and ccap["txt"] == "📷" and ccap["w"] >= 28 and ccap["right"] <= cx["x"] + 1, {"cap": ccap, "close": cx})
    await pg.click("#calModalCap")
    ok = await wait_until(pg, "() => !document.querySelector('#capModal').hidden && document.querySelector('#capImg') && document.querySelector('#capImg').naturalWidth > 0", 10000)
    await pg.wait_for_timeout(500)
    st = await cap_state(pg)
    check(f"[PC-{tag}] 📅 경제지표 📷 → openCapModal 정상 오픈 · 1050px 폭 카드",
          ok and st["open"] and st["nw"] == 1050 and st["nh"] >= 1050, st)
    await pg.screenshot(path=os.path.join(OUT, f"v493a-{tag}-cal-cap.png"))
    sz = await save_card(pg, os.path.join(OUT, f"v493a-{tag}-cal-card.png"))
    check(f"[PC-{tag}] 경제지표 캡처 카드 PNG 저장", sz > 40000, sz)
    await close_cap(pg)
    await pg.click("#calModalOk")
    await pg.wait_for_timeout(250)

    # ── 4) 📰 뉴스 기사 모달 헤더 캡처
    art = await pg.evaluate("""async () => { try { await loadNews(); if (!NEWS.items || !NEWS.items.length) return null;
        const it = NEWS.items[0]; openNewsArticle(it.link); return { title: (it.title || '').slice(0, 50), link: it.link }; } catch (e) { return null; } }""")
    check(f"[PC-{tag}] 뉴스 기사 모달 열기", bool(art), art)
    await pg.wait_for_timeout(1200)
    acap, ax = await rect(pg, "#artCap"), await rect(pg, "#artClose")
    check(f"[PC-{tag}] 기사 헤더 📷(#artCap) — ✕ 왼쪽 · 겹침 0",
          bool(acap) and acap["txt"] == "📷" and acap["w"] >= 28 and acap["right"] <= ax["x"] + 1, {"cap": acap, "close": ax})
    await pg.click("#artCap")
    ok = await wait_until(pg, "() => !document.querySelector('#capModal').hidden && document.querySelector('#capImg') && document.querySelector('#capImg').naturalWidth > 0", 14000)
    await pg.wait_for_timeout(500)
    st = await cap_state(pg)
    check(f"[PC-{tag}] 📰 기사 헤더 📷 → openCapModal 정상 오픈 · 1050px 폭 카드",
          ok and st["open"] and st["nw"] == 1050 and st["nh"] >= 1050, st)
    await pg.screenshot(path=os.path.join(OUT, f"v493a-{tag}-art-cap.png"))
    await save_card(pg, os.path.join(OUT, f"v493a-{tag}-art-card.png"))
    await close_cap(pg)
    await pg.click("#artClose")
    await pg.wait_for_timeout(200)

    check(f"[PC-{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    site_errs = [e for e in errs if "429" not in e and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check(f"[PC-{tag}] 사이트 콘솔 오류 0(429·외부 CORS 제외)", len(site_errs) == 0, site_errs[:3])
    await ctx.close()


async def run_m(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA_M,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:240]))
    if tag == "live":
        await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"),
                       lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?v=4.9.3&t={int(time.time())}"))
        await pg.route(re.compile(r"sw\.js(\?.*)?$"),
                       lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))
    await pg.goto(base, wait_until="domcontentloaded")
    await wait_until(pg, "() => typeof VERSION !== 'undefined' && document.getElementById('view-home') && !document.getElementById('view-home').hidden", 20000)
    check(f"[모바일-{tag}] 버전 = v4.9.3", (await pg.evaluate("() => VERSION")) == "v4.9.3", await pg.evaluate("() => VERSION"))
    await dismiss_banner(pg)

    # 히트맵 캡처 (모바일)
    await pg.click("#homeHeatBtn")
    ok = await wait_until(pg, "() => { const m = document.getElementById('heatModal'); return m && !m.hidden && document.querySelectorAll('.ht-tile').length === 44; }", 8000)
    await pg.wait_for_timeout(1200)
    hcap, hx, hseg = await rect(pg, "#heatCap"), await rect(pg, "#heatClose"), await rect(pg, "#heatColorSeg")
    check(f"[모바일-{tag}] 히트맵 헤더 📷 — 토글과 ✕ 사이 · 화면 안 · 겹침 0",
          ok and bool(hcap) and hcap["txt"] == "📷" and hcap["right"] <= hx["x"] + 1 and hcap["x"] >= hseg["right"] - 1
          and hcap["x"] >= 0 and hcap["right"] <= 390, {"cap": hcap, "seg": hseg, "close": hx})
    await pg.tap("#heatCap")
    ok = await wait_until(pg, "() => !document.querySelector('#capModal').hidden && document.querySelector('#capImg') && document.querySelector('#capImg').naturalWidth > 0", 12000)
    await pg.wait_for_timeout(600)
    st = await cap_state(pg)
    check(f"[모바일-{tag}] 🗺️ 히트맵 📷 → openCapModal 열림 · 2160×1530 실제 이미지",
          ok and st["open"] and st["nw"] == 2160 and st["nh"] == 1530 and "2160×1530px" in st["meta"], st)
    await dismiss_banner(pg)
    await pg.screenshot(path=os.path.join(OUT, f"v493a-{tag}-heat-cap-m.png"))
    await close_cap(pg)
    await pg.tap("#heatClose")
    await pg.wait_for_timeout(300)

    # D램 · 경제지표 · 기사 모달 헤더 버튼 위치(모바일 390px)
    dram = await pg.evaluate("""async () => { try { const d = await loadDramSpot(true); if (!d || !d.sections) return null;
        const s = d.sections.find(x => x.rows && x.rows.length); if (!s) return null; const row = s.rows[0];
        openDramChart(row.k, row.n, s.sec); return row.n; } catch (e) { return null; } }""")
    await pg.wait_for_timeout(900)
    dcap, dx, dw = await rect(pg, "#dramCap"), await rect(pg, "#dramClose"), await rect(pg, "#dramNow")
    check(f"[모바일-{tag}] 현물가 헤더 📷 — ✕ 왼쪽 · 기준시각과 겹침 0 · 모달 안",
          bool(dram) and bool(dcap) and dcap["txt"] == "📷" and dcap["right"] <= dx["x"] + 1 and dcap["x"] >= dw["right"] - 1
          and dcap["right"] <= 390, {"cap": dcap, "time": dw, "close": dx})
    await pg.tap("#dramCap")
    ok = await wait_until(pg, "() => !document.querySelector('#capModal').hidden && document.querySelector('#capImg').naturalWidth > 0", 10000)
    st = await cap_state(pg)
    check(f"[모바일-{tag}] 💾 현물가 📷 → openCapModal 정상 오픈", ok and st["open"] and st["nw"] == 1050, st)
    await close_cap(pg)
    await pg.tap("#dramClose")
    await pg.wait_for_timeout(300)

    cal = await pg.evaluate("""async () => { try { await loadCalendar(); const arr = (CAL.data || []);
        const fired = arr.filter(e => e && e.actual != null && String(e.actual).trim() !== '' && e.forecast);
        const withNum = arr.filter(e => e && (e.forecast || e.previous));
        const ev = fired[0] || withNum[0] || arr[0]; if (!ev) return null; openCalModal(ev);
        return { title: calTitle(ev) }; } catch (e) { return null; } }""")
    await pg.wait_for_timeout(400)
    ccap, cx, cw = await rect(pg, "#calModalCap"), await rect(pg, "#calModalClose"), await rect(pg, "#calModalWhen")
    check(f"[모바일-{tag}] 경제지표 헤더 📷 — ✕ 왼쪽 · 날짜와 겹침 0",
          bool(cal) and bool(ccap) and ccap["txt"] == "📷" and ccap["right"] <= cx["x"] + 1 and ccap["x"] >= cw["right"] - 1
          and ccap["right"] <= 390, {"cap": ccap, "when": cw, "close": cx})
    await pg.tap("#calModalCap")
    ok = await wait_until(pg, "() => !document.querySelector('#capModal').hidden && document.querySelector('#capImg').naturalWidth > 0", 10000)
    await pg.wait_for_timeout(400)
    st = await cap_state(pg)
    check(f"[모바일-{tag}] 📅 경제지표 📷 → openCapModal 정상 오픈 · 1050px 폭",
          ok and st["open"] and st["nw"] == 1050, st)
    await pg.screenshot(path=os.path.join(OUT, f"v493a-{tag}-cal-cap-m.png"))
    await close_cap(pg)
    await pg.tap("#calModalOk")
    await pg.wait_for_timeout(250)

    art = await pg.evaluate("""async () => { try { await loadNews(); if (!NEWS.items || !NEWS.items.length) return null;
        const it = NEWS.items[0]; openNewsArticle(it.link); return true; } catch (e) { return null; } }""")
    await pg.wait_for_timeout(1000)
    acap, ax, aw = await rect(pg, "#artCap"), await rect(pg, "#artClose"), await rect(pg, "#artTime")
    check(f"[모바일-{tag}] 기사 헤더 📷 — ✕ 왼쪽 · 시각과 겹침 0",
          bool(art) and bool(acap) and acap["txt"] == "📷" and acap["right"] <= ax["x"] + 1 and acap["x"] >= aw["right"] - 1
          and acap["right"] <= 390, {"cap": acap, "time": aw, "close": ax})
    await pg.tap("#artCap")
    ok = await wait_until(pg, "() => !document.querySelector('#capModal').hidden && document.querySelector('#capImg').naturalWidth > 0", 14000)
    st = await cap_state(pg)
    check(f"[모바일-{tag}] 📰 기사 헤더 📷 → openCapModal 정상 오픈", ok and st["open"] and st["nw"] == 1050, st)
    await close_cap(pg)
    await pg.tap("#artClose")
    await pg.wait_for_timeout(200)

    check(f"[모바일-{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    site_errs = [e for e in errs if "429" not in e and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check(f"[모바일-{tag}] 사이트 콘솔 오류 0(429·외부 CORS 제외)", len(site_errs) == 0, site_errs[:3])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    args = ap.parse_args()
    httpd = None
    try:
        static_checks()
        tag = "local" if args.local else "live"
        base = LIVE
        if args.local:
            httpd = serve(args.dir)
            base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--no-sandbox"])
            await run_pc(b, base, tag)
            await run_m(b, base, tag)
            await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.3a", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v493a-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:16]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

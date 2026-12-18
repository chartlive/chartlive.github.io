#!/usr/bin/env python3
"""v4.8.25 검수 — 🔔 알림 설정 모달 위에 토스트가 가려지던 z-index 수정.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4825_alert_toast.py --mock   # 로컬·결정형
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4825_alert_toast.py         # 라이브 실측

검수 항목
  1) 정적 — styles.css `.toast` z-index 220(> 모든 모달 120/90/84/70) · app.js v4.8.25 · index.html ?v=4.8.25 · sw.js ml-v4.8.25 · manifest
  2) 로컬(mock) — 설정 탭 #alertSetBtn → 알림 설정 모달 · #alertBtn → 모달 · 알림 허용(granted/denied/unsupported) 토스트 표시 ·
     스위치 5종 · 목표가 추가/삭제 토스트 · 테스트 알림 토스트 · 토스트 z-index 220 이 모달(120) 위
  3) 라이브(390×844) — 설정 탭 #alertSetBtn → 알림 설정 모달 → 알림 허용 클릭 → 토스트가 모달 위에 보이는 스크린샷
     screenshots/v4825-live-alert-toast.png · 스위치 · 목표가 추가/삭제 · 테스트 · JS 예외 0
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
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8799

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


Z_JS = """() => {
  const t = document.querySelector('#toast');
  const w = document.querySelector('.w480-modal-wrap');
  const cs = t ? getComputedStyle(t) : null;
  return {
    toastZ: cs ? Number(cs.zIndex) : -1,
    modalZ: w ? Number(getComputedStyle(w).zIndex) : -1,
    toastOn: !!(t && t.classList.contains('on')),
    toastText: t ? t.innerText : '',
    toastOpacity: cs ? Number(cs.opacity) : -1,
    toastRect: t ? (() => { const r = t.getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; })() : null,
  };
}"""


async def static_checks(fetch):
    """fetch(name) -> str : 로컬이면 파일, 라이브면 LIVE+name"""
    st = fetch("styles.css")
    check("styles.css `.toast` z-index:220", ".toast{" in st and "z-index:220;" in st, "")
    # .toast 블록의 z-index 가 220 인지 정확히 확인
    m = re.search(r"\.toast\{\s*([^}]*)\}", st)
    check("styles.css .toast 블록 = z-index 220", bool(m) and "z-index:220" in m.group(1), (m.group(1)[:120] if m else ""))

    app = fetch("app.js")
    check("app.js VERSION v4.8.25", "const VERSION = 'v4.8.25';" in app)

    idx = fetch("index.html")
    check("index.html ?v=4.8.25 ×15 · 옛 ?v=4.8.24 없음",
          idx.count("?v=4.8.25") == 15 and "?v=4.8.24" not in idx, idx.count("?v=4.8.25"))

    sw = fetch("sw.js")
    check("sw.js VERSION ml-v4.8.25", "const VERSION = 'ml-v4.8.25';" in sw)

    man = fetch("manifest.webmanifest")
    mj = json.loads(man)
    check("manifest 아이콘 ?v=4.8.25", all(i["src"].endswith("?v=4.8.25") for i in mj["icons"]), [i["src"] for i in mj["icons"]])


async def open_alert_settings_via_settings_tab(pg):
    ok = await tap(pg, '#tabbar [data-nav="tools"]')
    if not ok:
        return False, "설정 탭 버튼 못 누름"
    await pg.wait_for_timeout(500)
    ok2 = await tap(pg, "#alertSetBtn")
    if not ok2:
        return False, "#alertSetBtn 못 누름"
    opened = await wait_until(pg, "() => !!document.querySelector('.w480-modal-wrap .w480-alset')", 6000)
    return opened, ""


async def run_browser(browser, base_url, tag, shot_name, live=False):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:200]))
    await pg.goto(base_url + "?v=4.8.25", wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(2500)
    ver = await pg.evaluate("() => VERSION")
    check(f"[{tag}] 앱 VERSION v4.8.25", ver == "v4.8.25", ver)

    # ── 설정 탭 #alertSetBtn → 알림 설정 모달 ──
    opened, why = await open_alert_settings_via_settings_tab(pg)
    check(f"[{tag}] 설정 탭 #alertSetBtn → 알림 설정 모달 열림", opened, why)
    if not opened:
        await b_close(pg, ctx)
        return

    z0 = await pg.evaluate(Z_JS)
    check(f"[{tag}] 토스트 z-index 220 > 모달 .w480-modal-wrap 120", z0["toastZ"] == 220 and z0["modalZ"] == 120, z0)

    # ── 알림 허용 클릭 (실브라우저 상태 그대로: granted/denied/default 어느 쪽이든 토스트) ──
    if not live:
        await pg.evaluate("""() => {
          window.__notified = [];
          try { navigator.serviceWorker.getRegistration = async () => null; } catch (_) {}
          class FakeNotif { constructor(t, o) { (window.__notified = window.__notified || []).push(t); } }
          FakeNotif.permission = 'default';
          FakeNotif.requestPermission = async () => { FakeNotif.permission = 'denied'; return 'denied'; };
          window.Notification = FakeNotif;
        }""")
    clicked = await tap(pg, ".w480-alset [data-perm]")
    await pg.wait_for_timeout(700)
    z1 = await pg.evaluate(Z_JS)
    check(f"[{tag}] 알림 허용 클릭 → #toast.on 표시 (z-index 220)", clicked and z1["toastOn"] and z1["toastText"].strip() != "", z1)
    check(f"[{tag}] 토스트 불투명도 1 · 모달 위 좌표", z1["toastOpacity"] >= 0.99 and z1["toastRect"] and z1["toastRect"]["w"] > 60, z1)
    await pg.screenshot(path=os.path.join(OUT, shot_name))
    print("SHOT=" + os.path.join(OUT, shot_name))

    # ── 스위치 5종 토글 ──
    sw0 = await pg.evaluate("() => [...document.querySelectorAll('.w480-alset .w480-sw')].map(b => b.getAttribute('aria-checked'))")
    await tap(pg, ".w480-alset .w480-sw", 0)
    await pg.wait_for_timeout(250)
    sw1 = await pg.evaluate("() => [...document.querySelectorAll('.w480-alset .w480-sw')].map(b => b.getAttribute('aria-checked'))")
    check(f"[{tag}] 스위치 5종 · 첫 스위치 클릭 시 상태 반전", len(sw0) == 5 and sw0[0] != sw1[0], {"before": sw0, "after": sw1})
    await tap(pg, ".w480-alset .w480-sw", 0)   # 원복
    await pg.wait_for_timeout(200)

    # ── 목표가 추가 → 토스트 · 목표가 삭제 → 토스트 ──
    await pg.fill('.w480-alset [data-t="code"]', "005930")
    await pg.fill('.w480-alset [data-t="name"]', "삼성전자")
    await pg.fill('.w480-alset [data-t="target"]', "90000")
    await tap(pg, ".w480-alset [data-addt]")
    await pg.wait_for_timeout(500)
    add_state = await pg.evaluate("""() => ({
      rows: [...document.querySelectorAll('.w480-alset .w480-al-trow')].map(r => r.innerText.replace(/\\s+/g,' ').trim()),
      toastOn: document.querySelector('#toast').classList.contains('on'),
      toastText: document.querySelector('#toast').innerText,
    })""")
    check(f"[{tag}] 목표가 추가 → 행 생김 + 토스트 모달 위 표시",
          any("005930" in r for r in add_state["rows"]) and add_state["toastOn"], add_state)

    await tap(pg, ".w480-alset [data-del]", 0)
    await pg.wait_for_timeout(500)
    del_state = await pg.evaluate("""() => ({
      rows: document.querySelectorAll('.w480-alset .w480-al-trow').length,
      toastOn: document.querySelector('#toast').classList.contains('on'),
      toastText: document.querySelector('#toast').innerText,
    })""")
    check(f"[{tag}] 목표가 삭제 → 행 삭제 + 토스트 표시", del_state["rows"] == 0 and del_state["toastOn"], del_state)

    # ── 테스트 알림 버튼 → 토스트 ──
    await tap(pg, '.w480-alset [data-test="1"]')
    await pg.wait_for_timeout(1200)
    t_state = await pg.evaluate(Z_JS)
    check(f"[{tag}] 테스트 알림 클릭 → #toast.on 표시", t_state["toastOn"] and t_state["toastText"].strip() != "", t_state["toastText"][:120])

    # ── 모달 닫고 헤더 #alertBtn 으로 다시 열기 ──
    await tap(pg, ".w480-modal-x")
    await pg.wait_for_timeout(300)
    closed = await pg.evaluate("() => !document.querySelector('.w480-modal-wrap')")
    check(f"[{tag}] 모달 닫힘", closed)
    # 헤더 알림 버튼은 홈 탭 헤더에 있음
    await tap(pg, '#tabbar [data-nav="home"]')
    await pg.wait_for_timeout(500)
    vis = await pg.evaluate("() => { const b = document.querySelector('#alertBtn'); return b && !b.hidden && (b.offsetParent !== null); }")
    opened2 = False
    if vis:
        await tap(pg, "#alertBtn")
        opened2 = await wait_until(pg, "() => !!document.querySelector('.w480-modal-wrap .w480-alset')", 5000)
    check(f"[{tag}] 헤더 #alertBtn → 알림 설정 모달 열림", bool(vis) and opened2, {"visible": vis})

    # 모달 닫기
    await pg.evaluate("() => document.querySelectorAll('.w480-modal-wrap').forEach(e => e.remove())")
    check(f"[{tag}] JS 예외 0", len(perr) == 0, perr[:3])
    if live:
        site_errs = [e for e in errs if "127.0.0.1" in e or "chartlive" in e]
        check(f"[{tag}] 사이트 콘솔 오류 0", len(site_errs) == 0, errs[:3])
    await ctx.close()


async def b_close(pg, ctx):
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
                await run_browser(b, base, "mock", "v4825-local-alert-toast.png", live=False)
                await b.close()
        else:
            def fetch(name):
                req = urllib.request.Request(LIVE + name + "?v=4.8.25", headers={"User-Agent": UA, "Cache-Control": "no-cache"})
                try:
                    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
                except Exception:
                    req = urllib.request.Request(LIVE + name, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
                    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
            await static_checks(fetch)

            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox"])
                await run_browser(b, LIVE, "live", "v4825-live-alert-toast.png", live=True)
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()

    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())

#!/usr/bin/env python3
"""v4.9.9e 검수 — 🧹 시장 탭 구버전 #installBar(파란 앱 설치 줄) 제거

  · 정적: 버전(v4.9.9e) · index/app.js/styles.css 에 installBar·installbar·ib-btn·ib-x·KEY.install 잔재 0
          · 유지: 홈 상단 #hInstWrap(5초 배너 그리기·타이머) · 설정 탭 #installCard/#installBtn · doInstall
  · 브라우저 라이브(390×844):
      첫 진입 홈 — #hInstWrap 노란 배너 보임(높이 44↑ · '마켓라이브 앱 설치') → 약 5초 뒤 자동 숨김
      시장 탭 — #installBar·.installbar·.ib-btn·옛 문구("앱으로 설치하면 더 편하게 볼 수 있어요") 완전히 없음
               · #view-market 첫 보이는 블록이 #listBar (그 위 빈 줄/파란 줄 없음)
               · #list 정상 렌더 · 스크린샷 v499e-live-market-clean.png
      설정 탭 — #installCard·#installBtn 보임 · '앱 설치' · updateInstallUI() 예외 없음
      JS 예외 0 · 콘솔 에러 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499e.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499e.py            # 라이브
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
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8898

PASS, FAIL = [], []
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


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(n):
        with open(os.path.join(ROOT, n), encoding="utf-8") as f:
            return f.read()
    js, css, idx, sw, w480 = rd("app.js"), rd("styles.css"), rd("index.html"), rd("sw.js"), rd("v480_widgets.js")

    check("버전 — app.js v4.9.9e · v480_widgets 4.9.9e · sw.js ml-v4.9.9e · index.html ?v=4.9.9e 15곳(4.9.9d 쿼리 0)",
          "const VERSION = 'v4.9.9e';" in js and "const VERSION = '4.9.9e';" in w480
          and "const VERSION = 'ml-v4.9.9e';" in sw and idx.count("?v=4.9.9e") == 15
          and not ("?v=4.9.9d" in idx))
    check("index.html — #installBar 마크업·ib-ico/ib-tx/ib-btn/ib-x·옛 문구 완전 제거",
          all(k not in idx for k in ("installBar", "installbar", "ib-ico", "ib-tx", "ib-btn", "ib-x",
                                      "앱으로 설치하면 더 편하게 볼 수 있어요")))
    check("app.js — #installBar·installBarBtn·installBarX·KEY.install 참조 0",
          all(k not in js for k in ("installBar", "$('#installBar", "KEY.install")))
    check("styles.css — .installbar·.ib-ico·.ib-tx·.ib-btn·.ib-x 규칙 0",
          all(k not in css for k in (".installbar", ".ib-ico", ".ib-tx", ".ib-btn", ".ib-x")))
    check("유지 — index.html 에 #hInstWrap · #installCard · #installBtn · app.js 에 installBannerPaint/doInstall",
          'id="hInstWrap"' in idx and 'id="installCard"' in idx and 'id="installBtn"' in idx
          and "function installBannerPaint()" in js and "async function doInstall()" in js)
    check("유지 — 홈 5초 배너 상수 INST_BANNER_MS = 5000 · 배너 ✕/설치 버튼은 #hInstWrap 안(data-instgo/data-instx)",
          "const INST_BANNER_MS = 5000;" in js and 'data-instgo="1"' in js and 'data-instx="1"' in js)


# ══════════════════════════════════════════════════════════════════════
# B) 라이브(390×844)
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, js, timeout=20000, step=250):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def local_worker_route(ctx, port):
    origin = "https://chartlive.github.io"
    local = f"http://127.0.0.1:{port}"

    async def handler(route):
        try:
            req = route.request
            headers = dict(req.headers)
            headers["origin"] = origin
            resp = await route.fetch(headers=headers)
            body = await resp.body()
            hdrs = dict(resp.headers)
            hdrs["access-control-allow-origin"] = local
            await route.fulfill(status=resp.status, headers=hdrs, body=body)
        except Exception:
            try:
                await route.continue_()
            except Exception:
                pass
    await ctx.route("**/chartlive-proxy.chartlive.workers.dev/**", handler)


BANNER_STATE = """() => {
  const h = document.querySelector('#hInstWrap');
  if (!h) return { missing: true };
  const r = h.getBoundingClientRect();
  return { hidden: h.hidden, h: Math.round(r.height), w: Math.round(r.width), top: Math.round(r.top),
           text: (h.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 80),
           dis: !!instBannerDismissedThisSession, armed: !!instBannerArmed,
           sinceArm: instBannerArmed ? Math.round(Date.now() - instBannerArmedAt) : null,
           out: h.classList.contains('instb-out') };
}"""


async def run_mobile(b, base, tag, port):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR")
    if port:
        await local_worker_route(ctx, port)
    pg = await ctx.new_page()
    errs, cerrs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: cerrs.append(m.text[:160]) if m.type == "error" else None)
    await pg.goto(base, wait_until="load")
    await wait_until(pg, "() => typeof VERSION !== 'undefined' && document.getElementById('hInstWrap')", 25000)
    await pg.wait_for_timeout(500)

    ver = await pg.evaluate("() => [VERSION, (window.ML_V480 || {}).version || '', (document.querySelector('script[src*=v480_widgets]')||{}).getAttribute('src') || '']")
    check(f"{tag} 모바일 버전 = v4.9.9e · ML_V480.version = 4.9.9e · v480_widgets.js?v=4.9.9e 로드",
          ver[0] == "v4.9.9e" and ver[1] == "4.9.9e" and "v480_widgets.js?v=4.9.9e" in str(ver[2]), ver)

    # ── 홈 첫 진입: 5초 배너(#hInstWrap) 보임 ──
    b0 = await pg.evaluate(BANNER_STATE)
    check(f"{tag} 홈 첫 진입 — #hInstWrap 노란 설치 배너 보임(높이 44↑ · '마켓라이브 앱 설치' · 폭 ≥ 300)",
          not b0.get("hidden") and b0.get("h", 0) >= 44 and b0.get("w", 0) >= 300
          and "마켓라이브 앱 설치" in b0.get("text", ""), b0)
    await pg.screenshot(path=os.path.join(OUT, f"v499e-{tag}-home-banner.png"))
    print(f"   shot -> screenshots/v499e-{tag}-home-banner.png")

    # ── DOM 전역: 구 installBar 잔재 0 ──
    dom = await pg.evaluate("""() => ({
        byId: !!document.getElementById('installBar'),
        bar: document.querySelectorAll('.installbar').length,
        ibb: !!document.getElementById('installBarBtn'), ibx: !!document.getElementById('installBarX'),
        cls: document.querySelectorAll('.ib-ico,.ib-tx,.ib-btn,.ib-x').length,
        hInst: !!document.getElementById('hInstWrap')
    })""")
    check(f"{tag} DOM — #installBar·.installbar·#installBarBtn·#installBarX·.ib-* 요소 0개 (구버전 설치줄 없음)",
          not dom["byId"] and dom["bar"] == 0 and not dom["ibb"] and not dom["ibx"] and dom["cls"] == 0, dom)

    # ── 시장 탭 ──
    await pg.click('#tabbar button[data-nav="market"]')
    ok = await wait_until(pg, "() => state.nav === 'market' && !document.getElementById('view-market').hidden", 8000)
    await pg.wait_for_timeout(1200)
    check(f"{tag} 시장 탭 진입(state.nav === 'market')", ok)
    mkt = await pg.evaluate("""() => {
        const v = document.getElementById('view-market');
        const txt = (v.innerText || '');
        const lb = document.getElementById('listBar');
        const lst = document.getElementById('list');
        const rl = lb.getBoundingClientRect(), rv = v.getBoundingClientRect(), rlist = lst.getBoundingClientRect();
        const notice = document.getElementById('notice');
        // #listBar 위쪽(view-market 안)에 보이는 요소가 있으면 기록
        const above = [...v.querySelectorAll('*')].filter(el => {
            const r = el.getBoundingClientRect();
            if (r.height <= 0 || r.bottom > rl.top + 1) return false;
            const cs = getComputedStyle(el);
            return cs.visibility !== 'hidden' && cs.display !== 'none';
        }).map(el => el.id || el.className || el.tagName).slice(0, 8);
        return {
            hasBar: !!v.querySelector('#installBar,.installbar,.ib-btn'),
            hasOldText: txt.includes('앱으로 설치하면 더 편하게 볼 수 있어요'),
            hasInstallText: txt.includes('앱 설치'),
            listTop: Math.round(rlist.top), lbTop: Math.round(rl.top), vTop: Math.round(rv.top),
            lbH: Math.round(rl.height), rows: lst.querySelectorAll('.row').length,
            above: above,
            noticeHidden: notice ? notice.hidden : true,
            hInstHidden: document.getElementById('hInstWrap').hidden
        };
    }""")
    check(f"{tag} 시장 탭 — #installBar·.installbar·.ib-btn 0개 · 옛 문구('앱으로 설치하면…') 없음 · '앱 설치' 문구도 없음",
          not mkt["hasBar"] and not mkt["hasOldText"] and not mkt["hasInstallText"], mkt)
    check(f"{tag} 시장 탭 — #listBar 위에 보이는 블록 0(빈 줄·파란 줄 없음) · #listBar 가 시장 화면 첫 블록(위 여백 ≤ 16px)",
          len(mkt["above"]) == 0 and (mkt["lbTop"] - mkt["vTop"]) <= 16 and mkt["noticeHidden"], mkt)
    check(f"{tag} 시장 탭 — #listBar 정상 · 종목 행 렌더(행 5↑) · #list 는 #listBar 바로 아래",
          mkt["lbH"] >= 30 and mkt["rows"] >= 5 and 0 < (mkt["listTop"] - mkt["lbTop"]) <= 70, mkt)
    await pg.screenshot(path=os.path.join(OUT, f"v499e-{tag}-market-clean.png"))
    print(f"   shot -> screenshots/v499e-{tag}-market-clean.png")

    # ── 홈 5초 자동 숨김(#hInstWrap) ──
    try:
        await pg.wait_for_function("() => { const h = document.querySelector('#hInstWrap'); return h && h.hidden; }", timeout=9000)
        hid = True
    except Exception:
        hid = False
    b1 = await pg.evaluate(BANNER_STATE)
    check(f"{tag} 5초 배너 자동 숨김 — 아밍 뒤 {b1.get('sinceArm')}ms 에 hidden=true · 내용 비움 · 세션 잠금",
          hid and b1.get("hidden") and b1.get("h") == 0 and b1.get("dis") is True and 4800 <= (b1.get("sinceArm") or 0) <= 9000, b1)

    # ── 홈 복귀: 배너 재등장 없음 ──
    await pg.click('#tabbar button[data-nav="home"]')
    await pg.wait_for_timeout(600)
    b2 = await pg.evaluate(BANNER_STATE)
    check(f"{tag} 홈 복귀 — 자동 숨김 뒤 배너 재등장 없음",
          b2.get("hidden") and b2.get("h") == 0, b2)

    # ── 설정 탭: #installCard / #installBtn 유지 ──
    await pg.click('#tabbar button[data-nav="tools"]')
    await wait_until(pg, "() => state.nav === 'tools' && !document.getElementById('view-tools').hidden", 8000)
    await pg.wait_for_timeout(700)
    st = await pg.evaluate("""() => {
        const c = document.getElementById('installCard'), b = document.getElementById('installBtn');
        if (!c || !b) return { missing: true };
        c.scrollIntoView({ block: 'center' });
        const rc = c.getBoundingClientRect(), rb = b.getBoundingClientRect();
        return { cardHidden: c.hidden, btnHidden: b.hidden, ch: Math.round(rc.height), bh: Math.round(rb.height),
                 bw: Math.round(rb.width), text: (c.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 90),
                 btn: (b.innerText || '').trim(), fn: typeof doInstall === 'function' && typeof updateInstallUI === 'function' };
    }""")
    await pg.wait_for_timeout(300)
    check(f"{tag} 설정 탭 — #installCard·#installBtn 보임 · 카드 높이 80↑ · 버튼 폭 120↑ · '📲 앱 설치'",
          not st.get("missing") and not st.get("cardHidden") and not st.get("btnHidden") and st.get("ch", 0) >= 80
          and st.get("bh", 0) >= 30 and st.get("bw", 0) >= 120 and "앱 설치" in st.get("text", "")
          and "앱 설치" in st.get("btn", ""), st)
    await pg.screenshot(path=os.path.join(OUT, f"v499e-{tag}-settings-install.png"))
    print(f"   shot -> screenshots/v499e-{tag}-settings-install.png")

    # ── updateInstallUI 예외 없음(구 installBar 없이도 동작) · 설치 버튼 클릭 연결 유지 ──
    ui = await pg.evaluate("""() => {
        try { updateInstallUI(); } catch (e) { return { err: String(e) }; }
        const b = document.getElementById('installBtn');
        return { err: '', onclick: !!(b && b.onclick), hidden: b ? b.hidden : null };
    }""")
    check(f"{tag} updateInstallUI() — #installBar 없이 예외 0 · #installBtn hidden=false(미설치 브라우저) · onclick 연결됨",
          ui.get("err") == "" and ui.get("onclick") is True and ui.get("hidden") is False, ui)

    # ── 예외/콘솔 ──
    await pg.wait_for_timeout(800)
    check(f"{tag} JS 예외 0", len(errs) == 0, errs[:3])
    # 429 = 업비트 직접 호출 레이트리밋(검수 IP 공유 · 앱은 워커 폴백) · vibrate = Chromium 사용자 제스처 전 자동 호출 안내(브라우저 정책 로그)
    ext = [c for c in cerrs if ("429" in c or "api.upbit.com" in c or "navigator.vibrate" in c)]
    real = [c for c in cerrs if c not in ext]
    check(f"{tag} 콘솔 에러 0 (앱 자체 오류 0 · 업비트 429 레이트리밋/브라우저 vibrate 안내 {len(ext)}건은 외부)",
          len(real) == 0, {"own": real[:5], "external": len(ext), "sample": cerrs[:3]})

    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    try:
        if not args.skip_static:
            static_checks()
        base = LIVE + "?t=" + str(int(time.time()))
        if args.local:
            httpd = serve(ROOT)
            base = f"http://127.0.0.1:{PORT}/index.html?t={int(time.time())}"
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader"])
            try:
                await run_mobile(b, base, tag, PORT if args.local else 0)
            finally:
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.9e", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v499e-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

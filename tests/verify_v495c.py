#!/usr/bin/env python3
"""v4.9.5c 검수 — 📜 오늘의 말씀 뽑기를 개미놀이터 독립 카드 → ⛪ 예배당 공간 안으로 이동
   + 🌙 /kr/overseas-ref note 문구 '참고가' → '추정가' 통일

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v495c.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v495c.py            # 라이브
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
PORT = 8881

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


def http_json(url, timeout=45):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify"})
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

    m = re.search(r"const VERSES = \[(.*?)\n  \];", js, re.S)
    n_verses = len(re.findall(r"\{ ref: '", m.group(1))) if m else 0
    check("📜 말씀 구절 37선 그대로 보존", n_verses >= 37, f"verses={n_verses}")
    check("📜 예배당 pane 안에 말씀 슬롯(.w480-sp-vs-slot) — 예배당 선택 시에만 표시",
          '<div class="w480-pr-church w480-pr-church-flat"></div><div class="w480-sp-vs-slot"></div>' in js
          and "try { verse = mountVerse(host.querySelector('[data-pane=\"church\"] .w480-sp-vs-slot')); }" in js
          and ".w480-sp-vs-slot .w480-vs{" in css and ".w480-sp-world.fs .w480-sp-vs-slot{ display:none; }" in css)
    check("개미놀이터는 예배당 → 뇌동 브레이크 → 사주 3카드(말씀 카드 제거)",
          "const kids = [mountPrayer(root, ctx), mountBrake(root, ctx), mountSaju(root, ctx)];" in js
          and "mountVerse(root, ctx)" not in js)
    check("말씀 카드 기능 보존 — 📷 말씀 카드 저장/공유 · 다시 뽑기 · 금빛 카드 · verse.last 저장",
          all(x in js for x in ("w480-vs-cap", "w480-vs-again", "function verseCardCanvas(v)",
                                "'market-live-verse-' + kstYmdCompact()", "openWidgetCap(out.cv, out.name, out.text);",
                                "store('verse.last'")))
    check("🌙 워커 /kr/overseas-ref note — '추정가'로 통일('참고가입니다' 0건)",
          "계산한 추정가입니다. KRX 공식 시세가 아닙니다." in wk and "참고가입니다" not in wk)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 API
# ══════════════════════════════════════════════════════════════════════
def worker_checks():
    d = http_json(WORKER + "/kr/overseas-ref")
    note = d.get("note") or ""
    check(f"🌙 라이브 /kr/overseas-ref — 8종·주말 표시 · note(추정가): {note[:56]}…",
          d.get("ok") and len(d.get("items") or []) == 8 and "추정가입니다" in note and "참고가" not in note,
          {"n": len(d.get("items") or []), "note": note})


# ══════════════════════════════════════════════════════════════════════
# C) 화면 (390×844)
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, expr, ms=8000):
    try:
        await pg.wait_for_function(expr, timeout=ms)
        return True
    except Exception:
        return False


VS_STATE = """() => {
  const v = document.querySelector('.w480-vs');
  if (!v) return null;
  const r = v.getBoundingClientRect();
  const pane = v.closest('[data-pane]');
  const paneR = pane ? pane.getBoundingClientRect() : null;
  const draw = v.querySelector('.w480-vs-draw');
  const card = v.querySelector('.w480-vs-card');
  return {
    inPane: pane ? pane.getAttribute('data-pane') : '',
    paneOn: pane ? pane.classList.contains('on') : false,
    w: Math.round(r.width), h: Math.round(r.height),
    painted: !!(v.offsetParent) && r.width > 0 && r.height > 0,
    paneW: paneR ? Math.round(paneR.width) : 0,
    draw: draw ? draw.textContent.trim() : '',
    cardShown: card ? !card.hidden : false,
    ref: (v.querySelector('.w480-vs-ref') || {}).textContent || '',
    scrollW: document.documentElement.scrollWidth, bodyW: document.documentElement.clientWidth,
  };
}"""


async def run_browser(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))

    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v=4.9.5c&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof setNav === 'function'", timeout=30000)
    await pg.evaluate("() => { try { localStorage.removeItem('ml.v480.verse.last'); } catch (_) {} }")
    await pg.evaluate("() => setNav('extra')")
    await wait_until(pg, "() => !!window.__ML_SPACES && !!document.querySelector('.w480-vs')", 12000)
    await pg.wait_for_timeout(900)
    # 헤드리스 소프트웨어 GL 은 컴포지터 프레임이 느려 등장 애니메이션 중간 프레임이 찍히므로,
    # 스크린샷 검수용으로만 애니메이션을 끈다(실기기 동작과 무관).
    if os.environ.get("ML_SHOT_STILL") != "0":
        await pg.add_style_tag(content=".w480 *{ animation:none !important; transition:none !important; }")
        await pg.wait_for_timeout(300)

    cards = await pg.evaluate("() => [...document.querySelectorAll('#v480PlazaSlot .w480-plaza > .w480-card')].map(e => e.className.split(' ').pop())")
    check(f"[{tag}] 개미놀이터 최상위 카드 — {cards}", cards == ["w480-pr", "w480-brake", "w480-saju"], cards)

    vs = await pg.evaluate(VS_STATE)
    check(f"[{tag}] 📜 말씀 뽑기 — 개미놀이터 독립 카드가 아니라 ⛪ 예배당 pane 안(inPane={vs['inPane'] if vs else '-'} · 표시 {vs['painted'] if vs else '-'})",
          bool(vs) and vs["inPane"] == "church" and vs["paneOn"] and vs["painted"] and "말씀" in vs["draw"], vs)
    check(f"[{tag}] 말씀 카드 폭 {vs['w']}px / 예배당 pane {vs['paneW']}px — 넘침 0(문서 {vs['scrollW']} = 화면 {vs['bodyW']})",
          bool(vs) and vs["w"] > 280 and vs["w"] <= vs["paneW"] + 1 and vs["scrollW"] <= vs["bodyW"] + 1, vs)

    await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(1600)
    await pg.screenshot(path=os.path.join(OUT, f"v495c-{tag}-verse-church.png"))

    # ── 📜 뽑기 → 금빛 카드
    await pg.evaluate("() => document.querySelector('.w480-vs').scrollIntoView({block:'center'})")
    await pg.locator('.w480-vs-draw').click()
    okv = await wait_until(pg, "() => { const c = document.querySelector('.w480-vs-card'); return c && !c.hidden && document.querySelector('.w480-vs-ref').textContent.length > 2; }", 4000)
    v1 = await pg.evaluate("""() => { const v = document.querySelector('.w480-vs');
      return { ref: v.querySelector('.w480-vs-ref').textContent, text: v.querySelector('.w480-vs-text').textContent,
               med: v.querySelector('.w480-vs-med').textContent, pane: v.closest('[data-pane]').getAttribute('data-pane'),
               h: Math.round(v.getBoundingClientRect().height) }; }""")
    check(f"[{tag}] 예배당 안에서 뽑기 — 장절·본문·묵상({v1['ref']}) · 카드 높이 {v1['h']}px",
          okv and len(v1["ref"]) >= 5 and len(v1["text"]) >= 15 and "묵상" in v1["med"] and v1["pane"] == "church", v1)
    await pg.evaluate("() => document.querySelector('.w480-vs-card').scrollIntoView({block:'center'})")
    await pg.wait_for_timeout(900)
    await pg.screenshot(path=os.path.join(OUT, f"v495c-{tag}-verse-drawn.png"))

    await pg.locator('.w480-vs-again').click()
    await pg.wait_for_timeout(400)
    v2 = await pg.evaluate("() => { const v = document.querySelector('.w480-vs'); return { ref: v.querySelector('.w480-vs-ref').textContent, text: v.querySelector('.w480-vs-text').textContent }; }")
    check(f"[{tag}] 다시 뽑기 — 이전과 다른 구절({v1['ref']} → {v2['ref']})", v2["ref"] != v1["ref"] or v2["text"] != v1["text"], v2["ref"])

    # ── 📷 말씀 카드 캡처(1080px)
    await pg.locator('.w480-vs-cap').click()
    okc = await wait_until(pg, "() => { const m = document.getElementById('capModal'); const i = document.querySelector('#capModal img'); return m && !m.hidden && i && i.naturalWidth > 0; }", 9000)
    civ = await pg.evaluate("""() => { const i = document.querySelector('#capModal img');
      let nm = ''; try { nm = CAP.name || ''; } catch (_) {} if (!nm) { const a = document.querySelector('#capModal a[download]'); nm = a ? a.getAttribute('download') : ''; }
      const c = document.createElement('canvas'); c.width = 120; c.height = 120;
      const g = c.getContext('2d'); let avg = 0, gold = 0;
      if (i) { g.drawImage(i, 0, 0, 120, 120); const d = g.getImageData(0, 0, 120, 120).data;
        for (let k = 0; k < d.length; k += 4) { const r = d[k], gg = d[k+1], b = d[k+2]; avg += (r+gg+b)/3; if (r > 120 && gg > 90 && b < 110) gold++; } avg = Math.round(avg/(d.length/4)); }
      return { open: !!i, w: i ? i.naturalWidth : 0, h: i ? i.naturalHeight : 0, avg: avg, gold: gold, name: nm }; }""")
    check(f"[{tag}] 📷 말씀 카드 저장/공유 — {civ['w']}×{civ['h']}px 금빛 PNG({civ['name']})",
          okc and civ["w"] == 1080 and 900 < civ["h"] < 2600 and civ["avg"] > 16 and civ["gold"] > 100 and "market-live-verse" in civ["name"], civ)
    await pg.screenshot(path=os.path.join(OUT, f"v495c-{tag}-verse-cap.png"))
    await pg.evaluate("() => { const b = document.querySelector('#capBack'); if (b) b.click(); const x = document.querySelector('#capModal .modal-x, #capModal [data-close]'); if (x) x.click(); }")
    await pg.wait_for_timeout(500)

    # ── 4대 성지 전환 — 법당/트레이딩룸/한강에서 말씀 카드 숨김
    spaces = [("temple", "법당"), ("trading", "트레이딩룸"), ("hangang", "한강")]
    rows = []
    for key, label in spaces:
        await pg.evaluate("(k) => window.__ML_SPACES.switchTo(k)", key)
        await pg.wait_for_timeout(700)
        st = await pg.evaluate(VS_STATE)
        rows.append((label, st["paneOn"] if st else None, st["painted"] if st else None, st["w"] if st else None))
        if key == "temple":
            await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({block:'start'})")
            await pg.wait_for_timeout(1200)
            await pg.screenshot(path=os.path.join(OUT, f"v495c-{tag}-verse-temple-hidden.png"))
    check(f"[{tag}] ☸️ 법당 · 🖥️ 트레이딩룸 · 🌉 한강 — 말씀 카드 전부 숨김(보임 {[r[2] for r in rows]})",
          len(rows) == 3 and all(r[1] is False and r[2] is False for r in rows), rows)

    await pg.evaluate("() => window.__ML_SPACES.switchTo('church')")
    await pg.wait_for_timeout(800)
    back = await pg.evaluate(VS_STATE)
    check(f"[{tag}] ⛪ 예배당으로 돌아오면 말씀 카드 다시 표시(보임 {back['painted']} · 뽑은 구절 {back['ref'] or '-'} 유지)",
          bool(back) and back["painted"] and back["cardShown"] and back["ref"] == v2["ref"], back)

    noise = ("CORS", "ERR_", "WebSocket", "429", "upbit", "api.upbit.com", "net::")
    check(f"[{tag}] 콘솔 오류 없음(pageerror {len(perr)} · console {len(errs)})",
          not perr and not [e for e in errs if not any(n in e for n in noise)], {"perr": perr[:2], "errs": errs[:2]})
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
                    b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader",
                                                      "--use-gl=angle", "--use-angle=swiftshader"])
                    await run_browser(b, base, tag)
                    await b.close()
            asyncio.run(run())
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.5c", "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    with open(os.path.join(OUT, "v495c-report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    main()

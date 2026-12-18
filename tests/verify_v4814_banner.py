#!/usr/bin/env python3
"""v4.8.14 검수 — ✨ 최종 확정 4번 VIP OG 배너(1200×630 · 골드 버튼 '실시간 증시 한눈에 보기').

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4814_banner.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4814_banner.py          # 라이브

검수 항목
  1) 버전 — app.js v4.8.14 · index.html ?v=4.8.14(10곳, 옛 4.8.13 없음) · sw.js ml-v4.8.14
  2) OG 메타 — og:image·twitter:image = https://chartlive.github.io/og-banner.png ·
     og:image:width 1200 · height 630 · twitter:card summary_large_image
  3) og-banner.png — 로컬 1200×630 · downloads/ml_og_vip13_4.png 와 바이트 동일(md5)
  4) sw.js SHELL 에 og-banner.png 포함 · worker SHARE_FALLBACK_IMG = og-banner.png
  5) 브라우저(라이브) — VERSION v4.8.14 · og-banner 실제 로드 1200×630 · 탭/검색 실제 클릭 정상 ·
     JS 예외 0 · 콘솔 오류 0(외부 429 제외) · SW 캐시 ml-v4.8.14 활성 + 셸에 og-banner.png 저장
"""
import argparse, asyncio, functools, hashlib, http.server, json, os, socketserver, sys, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WS = os.path.abspath(os.path.join(ROOT, "..", ".."))
OUT = os.path.join(ROOT, "screenshots")
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL = [], []
T0 = time.time()
R = {}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(port):
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)[:260]) if detail != "" else ""))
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


def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()


def static_checks():
    app_js = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    wk = open(os.path.join(ROOT, "worker", "index.js"), encoding="utf-8").read()

    check("app.js VERSION v4.8.14", "const VERSION = 'v4.8.14';" in app_js, "")
    check("index.html ?v=4.8.14 10곳 · 옛 4.8.13 없음",
          idx.count("?v=4.8.14") == 10 and "?v=4.8.13" not in idx, idx.count("?v=4.8.14"))
    check("sw.js VERSION ml-v4.8.14 · v4.8.14 주석", "const VERSION = 'ml-v4.8.14';" in sw and "v4.8.14:" in sw, "")
    check("sw.js SHELL 에 og-banner.png 포함", "./og-banner.png" in sw, "")

    for k, want in (("og:image", "https://chartlive.github.io/og-banner.png"),
                    ("og:image:width", "1200"), ("og:image:height", "630"),
                    ("twitter:card", "summary_large_image"),
                    ("twitter:image", "https://chartlive.github.io/og-banner.png")):
        attr = "name" if k.startswith("twitter:") else "property"
        ok = f'{attr}="{k}" content="{want}"' in idx
        check(f"index.html {k} = {want}", ok, "")

    check("worker SHARE_FALLBACK_IMG = og-banner.png",
          "const SHARE_FALLBACK_IMG = 'https://chartlive.github.io/og-banner.png';" in wk, "")

    try:
        from PIL import Image
        im = Image.open(os.path.join(ROOT, "og-banner.png"))
        check("og-banner.png 1200×630 PNG", im.size == (1200, 630) and im.format == "PNG", (im.size, im.mode))
        src = os.path.join(WS, "downloads", "ml_og_vip13_4.png")
        same = os.path.exists(src) and md5(src) == md5(os.path.join(ROOT, "og-banner.png"))
        check("og-banner.png = downloads/ml_og_vip13_4.png 최종본과 바이트 동일", same, md5(os.path.join(ROOT, "og-banner.png")))
    except ImportError as e:
        check("PIL 검사", False, str(e))


BANNER_JS = """async () => {
  const res = await fetch('./og-banner.png?t=' + Date.now(), { cache: 'no-store' });
  const blob = await res.blob();
  const bmp = await new Promise((resolve) => { const im = new Image(); im.onload = () => resolve(im); im.onerror = () => resolve(null); im.src = URL.createObjectURL(blob); });
  const meta = {};
  for (const k of ['og:image','og:image:width','og:image:height','og:image:alt']) { const m = document.querySelector('meta[property="' + k + '"]'); meta[k] = m ? m.content : ''; }
  for (const k of ['twitter:card','twitter:image']) { const m = document.querySelector('meta[name="' + k + '"]'); meta[k] = m ? m.content : ''; }
  return { status: res.status, type: blob.type, bytes: blob.size, w: bmp ? bmp.naturalWidth : 0, h: bmp ? bmp.naturalHeight : 0, meta };
}"""


async def runtime(base, live, tag):
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, permissions=[])
        pg = await ctx.new_page()
        errs, con = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("console", lambda m: con.append(m.text[:200]) if m.type == "error" else None)
        await pg.goto(base, wait_until="domcontentloaded")
        await wait_until(pg, "() => !!document.querySelector('#tabs button, #tabs .tab, #tabs [role=tab]')", 30000)
        await pg.wait_for_timeout(1500)

        v = await pg.evaluate("() => ({ app: (typeof VERSION === 'string' ? VERSION : '?'), tabs: document.querySelectorAll('#tabs button, #tabs .tab, #tabs [role=tab]').length, title: document.title, verLine: (document.querySelector('#verLine')||{}).textContent || '' })")
        R[f"{tag}_version"] = v
        check(f"[{tag}] 런타임 app v4.8.14 · 탭 {v['tabs']}개", v["app"] == "v4.8.14" and v["tabs"] >= 5, v)

        bn = await pg.evaluate(BANNER_JS)
        R[f"{tag}_banner"] = bn
        check(f"[{tag}] og-banner.png 실제 로드 200 · 1200×630 · {bn['bytes']}B",
              bn["status"] == 200 and bn["w"] == 1200 and bn["h"] == 630, {k: bn[k] for k in ("status", "type", "bytes", "w", "h")})
        check(f"[{tag}] DOM 메타 og:image·twitter:image = og-banner.png · width/height 1200/630 · summary_large_image",
              bn["meta"].get("og:image") == "https://chartlive.github.io/og-banner.png" and bn["meta"].get("twitter:image") == "https://chartlive.github.io/og-banner.png"
              and bn["meta"].get("og:image:width") == "1200" and bn["meta"].get("og:image:height") == "630"
              and bn["meta"].get("twitter:card") == "summary_large_image", bn["meta"])

        # 실제 클릭 — 하단 '시장' 탭 → 상단 카테고리 탭 전환 · 검색 버튼 열림
        tab_clicked = False
        try:
            await pg.click('#tabbar button[data-nav="market"]')
            await wait_until(pg, "() => { const v=document.querySelector('#view-market'); const r=v && v.getBoundingClientRect(); return v && !v.hidden && r.height>0; }", 6000)
            await pg.wait_for_timeout(400)
            tabs = await pg.query_selector_all("#tabs button[data-tab]")
            R[f"{tag}_tabs"] = [((await t.inner_text()) or "").strip()[:16] for t in tabs]
            before = await pg.evaluate("() => (document.querySelector('#tabs button.on')||{}).dataset?.tab || ''")
            for t in tabs:
                tab = await t.get_attribute("data-tab")
                if tab and tab != before:
                    await t.click()
                    await pg.wait_for_timeout(600)
                    after = await pg.evaluate("() => (document.querySelector('#tabs button.on')||{}).dataset?.tab || ''")
                    if after == tab and after != before:
                        tab_clicked = True
                        R[f"{tag}_tab"] = f"{before} -> {after}"
                    break
        except Exception as e:
            R[f"{tag}_tab_err"] = str(e)[:160]
        check(f"[{tag}] 하단 '시장' 탭 → 상단 카테고리 탭 실제 클릭 전환 정상", tab_clicked, R.get(f"{tag}_tab") or R.get(f"{tag}_tab_err"))
        s_ok = False
        try:
            await pg.click("#searchBtn")
            s_ok = await wait_until(pg, "() => { const v=document.querySelector('#view-search'); const r=v && v.getBoundingClientRect(); return !!v && !v.hidden && r.height>0; }", 6000)
            await pg.wait_for_timeout(300)
        except Exception as e:
            R[f"{tag}_search_err"] = str(e)[:160]
        check(f"[{tag}] 검색 버튼 실제 클릭 → 검색 화면 열림", s_ok, R.get(f"{tag}_search_err"))
        await pg.screenshot(path=os.path.join(OUT, f"{tag}-home.png"))

        errs_js = await pg.evaluate("() => Array.isArray(window.__errs) ? window.__errs.slice(0, 5) : []")
        R[f"{tag}_errs"] = {"pageerror": errs, "console": con[:8], "window.__errs": errs_js}
        real_con = [c for c in con if "429" not in c and "ERR_INTERNET" not in c]
        check(f"[{tag}] JS 예외 0", len(errs) == 0 and len(errs_js) == 0, errs[:3] or errs_js[:3])
        check(f"[{tag}] 콘솔 오류 0 (외부 429 제외)", len(real_con) == 0, real_con[:4])

        if live:
            swkeys = []
            try:
                await pg.evaluate("() => new Promise(res => { try { const t = setTimeout(() => res(false), 5000); navigator.serviceWorker.ready.then(() => { clearTimeout(t); res(true); }).catch(() => res(false)); } catch (e) { res(false); } })")
                await pg.wait_for_timeout(1200)
                swkeys = await pg.evaluate("() => (window.caches ? caches.keys() : [])")
            except Exception:
                pass
            R[f"{tag}_sw"] = swkeys
            check(f"[{tag}] SW 캐시 ml-v4.8.14 활성", "ml-v4.8.14" in swkeys, swkeys)
            sz = await pg.evaluate("""async () => {
              try { const c = await caches.open('ml-v4.8.14'); const r = await c.match('./og-banner.png'); return r ? (await r.blob()).size : 0; } catch (e) { return String(e); }
            }""")
            R[f"{tag}_sw_banner"] = sz
            local_sz = os.path.getsize(os.path.join(ROOT, "og-banner.png"))
            check(f"[{tag}] SW 캐시 ml-v4.8.14 셸에 새 og-banner.png 저장({local_sz}B)", sz == local_sz, sz)
        await b.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8981)
    ap.add_argument("--tag", default="v4814-banner")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    R["base"] = base

    static_checks()
    await runtime(base, not a.local, a.tag + ("-local" if a.local else "-live"))

    print("\n==== RESULT ====")
    print(f"PASS {len(PASS)} · FAIL {len(FAIL)}")
    for f in FAIL:
        print("  FAIL:", f)
    with open(os.path.join(OUT, f"{a.tag}-{'local' if a.local else 'live'}.json"), "w", encoding="utf-8") as fp:
        json.dump({"pass": PASS, "fail": FAIL, "R": R}, fp, ensure_ascii=False, indent=1)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

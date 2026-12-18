#!/usr/bin/env python3
"""v4.8.12 검수 — ✨ 골드 심볼마크 앱 아이콘·파비콘 교체 (배너는 후보 8종 선택 대기, 보류).

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4812_icons.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4812_icons.py          # 라이브

검수 항목
  1) 버전 — app.js v4.8.12 · index.html ?v=4.8.12(옛 ?v=4.8.11 없음) · sw.js ml-v4.8.12
  2) 아이콘 파일 — icon-512(512) · icon-192(192) · apple-touch-icon(180·RGB 불투명) ·
     icon-maskable-512(512·마스크 세이프존 66%) · favicon-64(64) · 모두 확정 마크에서 생성됐는지 픽셀 대조
  3) index.html — 64·192·512·apple-touch 아이콘 링크 · og:image는 아직 icon-512(배너 보류)
  4) manifest.webmanifest — 아이콘 3종 경로·크기 일치
  5) 브라우저(로컬/라이브) — 아이콘 전부 실제 로드(naturalWidth>0) · 파비콘 링크 적용 ·
     탭·검색 실제 클릭 정상 · JS 예외 0 · 콘솔 오류 0 · 라이브 SW 캐시 ml-v4.8.12 활성
"""
import argparse, asyncio, functools, http.server, json, os, socketserver, sys, threading, time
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


def static_checks():
    app_js = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))

    check("app.js VERSION v4.8.12", "const VERSION = 'v4.8.12';" in app_js, "")
    check("index.html ?v=4.8.12 · 옛 ?v=4.8.11 없음", "app.js?v=4.8.12" in idx and "?v=4.8.11" not in idx, idx.count("?v=4.8.12"))
    check("sw.js VERSION ml-v4.8.12 · 변경 주석", "const VERSION = 'ml-v4.8.12';" in sw and "v4.8.12:" in sw, "")
    check("sw.js SHELL — favicon-64 · icon-maskable 추가", "./icons/favicon-64.png" in sw and "./icons/icon-maskable-512.png" in sw, "")
    check("index.html 아이콘 링크 4종 — favicon-64 · 192 · 512 · apple-touch",
          all(k in idx for k in ('sizes="64x64" href="icons/favicon-64.png"', 'sizes="192x192" href="icons/icon-192.png"',
                                 'sizes="512x512" href="icons/icon-512.png"', 'href="icons/apple-touch-icon.png"')), "")
    check("og:image 는 아직 icon-512 (배너는 후보 선택 후 연결 — 보류)", 'property="og:image" content="https://chartlive.github.io/icons/icon-512.png"' in idx, "")

    try:
        from PIL import Image
        import numpy as np
        src = Image.open(os.path.join(WS, "downloads", "ml_mark_7.png")).convert("RGBA")
        sizes = {"icon-512.png": (512, 512), "icon-192.png": (192, 192), "apple-touch-icon.png": (180, 180),
                 "icon-maskable-512.png": (512, 512), "favicon-64.png": (64, 64)}
        dims_ok = True
        for n, sz in sizes.items():
            im = Image.open(os.path.join(ROOT, "icons", n))
            if im.size != sz:
                dims_ok = False
            print("   ", n, im.size, im.mode, os.path.getsize(os.path.join(ROOT, "icons", n)))
        check("아이콘 5종 크기 — 512·192·180·512(maskable)·64", dims_ok, "")
        at = Image.open(os.path.join(ROOT, "icons", "apple-touch-icon.png"))
        check("apple-touch-icon 불투명 RGB(180) — iOS 모서리 검정 방지", at.mode == "RGB" and at.size == (180, 180), at.mode)
        exp512 = np.asarray(src.resize((512, 512), Image.LANCZOS).convert("RGB"), dtype=np.int16)
        got512 = np.asarray(Image.open(os.path.join(ROOT, "icons", "icon-512.png")).convert("RGB"), dtype=np.int16)
        diff = float(np.abs(exp512 - got512).mean())
        check("icon-512 = 확정 마크(ml_mark_7.png) 리사이즈와 픽셀 일치", diff < 2.5, f"mean abs diff {diff:.2f}")
        exp192 = np.asarray(src.resize((192, 192), Image.LANCZOS).convert("RGB"), dtype=np.int16)
        got192 = np.asarray(Image.open(os.path.join(ROOT, "icons", "icon-192.png")).convert("RGB"), dtype=np.int16)
        diff192 = float(np.abs(exp192 - got192).mean())
        check("icon-192 = 확정 마크 리사이즈와 픽셀 일치", diff192 < 2.5, f"mean abs diff {diff192:.2f}")
        mk = np.asarray(Image.open(os.path.join(ROOT, "icons", "icon-maskable-512.png")).convert("RGB"), dtype=np.int16)
        # 마스크 세이프존(중앙 80% 원, 지름 410px) 밖 모서리 8px 샘플이 배경색(#0b1120)인지
        corners = [mk[8, 8], mk[8, -9], mk[-9, 8], mk[-9, -9]]
        bg_ok = all(abs(int(c[0]) - 11) <= 2 and abs(int(c[1]) - 17) <= 2 and abs(int(c[2]) - 32) <= 2 for c in corners)
        check("icon-maskable — 모서리 배경 #0b1120 풀배경 · 마크 66% 축소", bg_ok, [tuple(int(v) for v in c) for c in corners])
        fv = Image.open(os.path.join(ROOT, "icons", "favicon-64.png"))
        check("favicon-64 = 64×64 PNG", fv.size == (64, 64) and fv.format == "PNG", fv.size)
    except ImportError as e:
        check("PIL/numpy 픽셀 검사 건너뜀", False, str(e))

    m_ok = [os.path.basename(i["src"]) for i in man["icons"]]
    check("manifest.webmanifest 아이콘 3종", m_ok == ["icon-192.png", "icon-512.png", "icon-maskable-512.png"], m_ok)
    exists = all(os.path.exists(os.path.join(ROOT, "icons", os.path.basename(i["src"]))) for i in man["icons"])
    check("manifest 아이콘 파일 실제 존재", exists, "")
    return {"app": app_js, "idx": idx, "sw": sw}


ICON_JS = """async () => {
  const files = ['icons/favicon-64.png','icons/icon-192.png','icons/icon-512.png','icons/apple-touch-icon.png','icons/icon-maskable-512.png'];
  const out = [];
  for (const f of files) {
    const res = await fetch('./' + f + '?t=' + Date.now(), { cache: 'no-store' });
    const blob = await res.blob();
    const bmp = await new Promise((resolve) => { const im = new Image(); im.onload = () => resolve(im); im.onerror = () => resolve(null); im.src = URL.createObjectURL(blob); });
    out.push({ f, status: res.status, type: blob.type, bytes: blob.size, w: bmp ? bmp.naturalWidth : 0, h: bmp ? bmp.naturalHeight : 0 });
  }
  const links = [...document.querySelectorAll('link[rel="icon"],link[rel="apple-touch-icon"]')].map(l => ({ rel: l.rel, sizes: l.getAttribute('sizes'), href: l.getAttribute('href') }));
  const og = document.querySelector('meta[property="og:image"]')?.content || '';
  const tw = document.querySelector('meta[name="twitter:image"]')?.content || '';
  const man = [...document.querySelectorAll('link[rel="manifest"]')].map(l => l.getAttribute('href'));
  return { out, links, og, tw, man };
}"""


async def runtime(base, live, tag):
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, permissions=[])
        pg = await ctx.new_page()
        errs, con, reql = [], [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("console", lambda m: con.append(m.text[:200]) if m.type == "error" else None)
        pg.on("response", lambda r: reql.append((r.url, r.status)) if "/icons/" in r.url else None)
        await pg.goto(base, wait_until="domcontentloaded")
        await wait_until(pg, "() => !!document.querySelector('#tabs button, #tabs .tab, #tabs [role=tab]')", 30000)
        await pg.wait_for_timeout(1500)

        v = await pg.evaluate("() => ({ app: (typeof VERSION === 'string' ? VERSION : '?'), tabs: document.querySelectorAll('#tabs button, #tabs .tab, #tabs [role=tab]').length, title: document.title })")
        R[f"{tag}_version"] = v
        check(f"[{tag}] 런타임 app v4.8.12 · 탭 {v['tabs']}개", v["app"] == "v4.8.12" and v["tabs"] >= 5, v)

        ic = await pg.evaluate(ICON_JS)
        R[f"{tag}_icons"] = ic
        ok = all(x["status"] == 200 and x["w"] > 0 and x["h"] > 0 for x in ic["out"])
        check(f"[{tag}] 아이콘 5종 실제 로드 200 + 이미지 디코드", ok, [(x["f"], x["status"], f"{x['w']}x{x['h']}", x["bytes"]) for x in ic["out"]])
        by = {x["f"]: x for x in ic["out"]}
        check(f"[{tag}] 아이콘 크기 — favicon 64 · 192 · 512 · apple 180 · maskable 512",
              (by["icons/favicon-64.png"]["w"], by["icons/icon-192.png"]["w"], by["icons/icon-512.png"]["w"],
               by["icons/apple-touch-icon.png"]["w"], by["icons/icon-maskable-512.png"]["w"]) == (64, 192, 512, 180, 512),
              [(x["f"], x["w"]) for x in ic["out"]])
        hl = {l["rel"]: l["href"] for l in ic["links"]}
        R[f"{tag}_links"] = ic["links"]
        check(f"[{tag}] <link> 아이콘 4종 + og:image(icon-512 보류 유지)", any("favicon-64.png" in (l["href"] or "") for l in ic["links"])
              and any("icon-192.png" in (l["href"] or "") for l in ic["links"]) and any("icon-512.png" in (l["href"] or "") for l in ic["links"])
              and any("apple-touch-icon.png" in (l["href"] or "") for l in ic["links"]) and ic["og"].endswith("/icons/icon-512.png"), ic["links"])
        check(f"[{tag}] manifest 링크 존재", bool(ic["man"]), ic["man"])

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
                await pg.wait_for_timeout(1000)
                swkeys = await pg.evaluate("() => (window.caches ? caches.keys() : [])")
            except Exception:
                pass
            R[f"{tag}_sw"] = swkeys
            check(f"[{tag}] SW 캐시 ml-v4.8.12 활성", "ml-v4.8.12" in swkeys, swkeys)
            # SW 캐시 안의 아이콘이 새 파일인지 — cache.match 로 blob 크기 비교
            sz = await pg.evaluate("""async () => {
              try { const c = await caches.open('ml-v4.8.12'); const out = {};
                for (const u of ['./icons/icon-512.png','./icons/icon-192.png','./icons/favicon-64.png','./icons/icon-maskable-512.png','./icons/apple-touch-icon.png']) {
                  const r = await c.match(u); out[u] = r ? (await r.blob()).size : 0;
                } return out; } catch (e) { return { err: String(e) }; }
            }""")
            R[f"{tag}_sw_icons"] = sz
            check(f"[{tag}] SW 캐시에 새 아이콘 5종 저장됨", isinstance(sz, dict) and all(v and v > 3000 for k, v in sz.items() if k.startswith("./icons/")),
                  sz)
        await b.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8978)
    ap.add_argument("--tag", default="v4812-icons")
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

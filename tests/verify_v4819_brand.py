#!/usr/bin/env python3
"""v4.8.19 검수 — ✨ 상단 헤더 로고 다크&골드 심볼 교체 · OG 배너 안전 여백본 · 아이콘 캐시 버스터.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4819_brand.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4819_brand.py          # 라이브

검수 항목
  1) 버전 — app.js v4.8.19 · index.html ?v=4.8.19(옛 ?v=4.8.18 없음) · sw.js ml-v4.8.19
  2) 헤더 로고 — .brand-mark 안 구 파란 SVG 제거, 다크&골드 벡터(#0b1120·#f59e0b·#fef3c7·#ef4444)·
     30×30px·border-radius 8px
  3) 아이콘 — manifest name "마켓라이브 · 실시간 증시" · icons[].src ?v=4.8.19 ·
     index.html manifest·apple-touch-icon·icon 링크 ?v=4.8.19
  4) OG 배너 — og-banner.png 가 downloads/ml_og_vip13_4.png 와 바이트 동일(로컬) / 라이브 해시 확인
  5) 브라우저 — 모바일 390×844 + 데스크톱 1440×900: 로고 표시·크기·정렬, 아이콘 전부 로드,
     JS 예외 0 · 콘솔 오류 0 · 실패 요청 0 · 라이브 SW 캐시 ml-v4.8.19
"""
import argparse, asyncio, functools, hashlib, http.server, json, os, socketserver, sys, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WS = os.path.abspath(os.path.join(ROOT, "..", ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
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


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def static_checks():
    app_js = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))

    check("app.js VERSION v4.8.19", "const VERSION = 'v4.8.19';" in app_js, "")
    check("index.html ?v=4.8.19 · 옛 ?v=4.8.18 없음",
          "app.js?v=4.8.19" in idx and "?v=4.8.18" not in idx, f"v4.8.19 x{idx.count('?v=4.8.19')}")
    check("sw.js VERSION ml-v4.8.19 · 변경 주석", "const VERSION = 'ml-v4.8.19';" in sw and "v4.8.19:" in sw, "")

    # 헤더 로고
    check("index.html 헤더 로고 다크&골드 벡터",
          all(k in idx for k in ('class="brand-mark"', 'fill="#0b1120"', 'stroke="#f59e0b"', 'stroke="#fef3c7"', 'fill="#ef4444"')),
          "")
    check("구 파란 그라데이션/구 SVG 마크 제거",
          "linear-gradient(145deg,#2547c9,#4f7cff)" not in open(os.path.join(ROOT, "styles.css"), encoding="utf-8").read()
          and 'M3.5 16.5l4.5-5.5' not in idx, "")
    css = open(os.path.join(ROOT, "styles.css"), encoding="utf-8").read()
    check("styles.css .brand-mark 28×28 · border-radius 8px",
          ".brand-mark{\n  width:28px; height:28px; flex:0 0 auto; border-radius:8px;" in css, "")

    # manifest · 아이콘 링크 캐시 버스터
    check("manifest name 최신화", man.get("name") == "마켓라이브 · 실시간 증시", man.get("name"))
    icons = man.get("icons", [])
    check("manifest icons[].src ?v=4.8.19 (3종)",
          len(icons) == 3 and all(i["src"].endswith(".png?v=4.8.19") for i in icons), [i["src"] for i in icons])
    sc_ok = all(i["src"].endswith("?v=4.8.19") for s in man.get("shortcuts", []) for i in s.get("icons", []))
    check("manifest shortcuts icons ?v=4.8.19", sc_ok, "")
    check("index.html manifest 링크 ?v=4.8.19", 'href="manifest.webmanifest?v=4.8.19"' in idx, "")
    check("index.html apple-touch-icon·icon 4종 ?v=4.8.19",
          all(f'href="icons/{f}.png?v=4.8.19"' in idx for f in
              ("apple-touch-icon", "favicon-64", "icon-192", "icon-512")), "")

    # OG 배너
    src = os.path.join(WS, "downloads", "ml_og_vip13_4.png")
    og = os.path.join(ROOT, "og-banner.png")
    if os.path.exists(src):
        ok = sha(src) == sha(og)
        check("og-banner.png == downloads/ml_og_vip13_4.png (바이트 동일)", ok, sha(og)[:16])
        from PIL import Image
        im = Image.open(og)
        check("og-banner.png 1200×630", im.size == (1200, 630), im.size)
        R["og_sha"] = sha(og)
    else:
        print("  (downloads/ml_og_vip13_4.png 없음 — 로컬 바이트 대조 생략)")


async def run_browser(url, tag, live):
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        for mode, vp, dsf, ua in (
            ("m", {"width": 390, "height": 844}, 3, UA),
            ("d", {"width": 1440, "height": 900}, 1, None),
        ):
            kw = dict(viewport=vp, device_scale_factor=dsf, locale="ko-KR")
            if ua: kw["user_agent"] = ua
            ctx = await br.new_context(**kw)
            pg = await ctx.new_page()
            errs, perr, failed, bad = [], [], [], []
            pg.on("console", lambda m: errs.append((m.text, (m.location or {}).get("url", ""))) if m.type == "error" else None)
            pg.on("pageerror", lambda e: perr.append(str(e)))
            pg.on("requestfailed", lambda r: failed.append(f"{r.url} :: {r.failure}"))
            pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
            await pg.goto(url, wait_until="domcontentloaded", timeout=45000)
            await pg.wait_for_timeout(3500)
            try:
                await pg.wait_for_function("window.ML && document.querySelector('.brand-mark svg')", timeout=15000)
            except Exception:
                pass
            await pg.wait_for_timeout(1200)

            info = await pg.evaluate("""() => {
              const bm = document.querySelector('.brand-mark');
              const svg = bm && bm.querySelector('svg');
              const br = bm ? bm.getBoundingClientRect() : null;
              const sr = svg ? svg.getBoundingClientRect() : null;
              const bn = document.querySelector('.brand-name')?.getBoundingClientRect();
              const cs = bm ? getComputedStyle(bm) : null;
              const hdr = document.querySelector('.hdr')?.getBoundingClientRect();
              return {
                hasSvg: !!svg, rects: svg ? [...svg.querySelectorAll('rect')].length : 0,
                polyline: svg ? svg.querySelector('polyline')?.getAttribute('points') : null,
                fillBg: svg?.querySelector('rect')?.getAttribute('fill'),
                w: br?.width, h: br?.height, x: br?.x, y: br?.y,
                svgW: sr?.width, svgH: sr?.height,
                radius: cs?.borderRadius, overflow: cs?.overflow,
                nameX: bn?.x, gap: bn && br ? Math.round((bn.x - (br.x + br.width)) * 10) / 10 : null,
                hdrH: hdr?.height, ver: window.ML?.VERSION || (typeof VERSION !== 'undefined' ? VERSION : null),
                title: document.title, lang: document.documentElement.lang,
                nameText: document.querySelector('.brand-name')?.textContent,
                nameCW: document.querySelector('.brand-name')?.clientWidth,
                nameSW: document.querySelector('.brand-name')?.scrollWidth,
              };
            }""")
            R[f"{tag}_{mode}"] = info
            ok_logo = (info["hasSvg"] and info["rects"] == 6 and abs(info["w"] - 28) < 0.6 and abs(info["h"] - 28) < 0.6
                       and info["radius"] == "8px" and info["fillBg"] == "#0b1120")
            check(f"[{tag}·{mode}] 헤더 로고 다크&골드 벡터 28×28 · radius 8px", ok_logo,
                  f"{info['w']}x{info['h']} r={info['radius']} rects={info['rects']} y={info['y']}")
            check(f"[{tag}·{mode}] 로고·브랜드명 정렬 (헤더 높이 {info['hdrH']})",
                  info["gap"] is not None and 2 <= info["gap"] <= 10 and info["y"] >= 0 and info["y"] + info["h"] <= info["hdrH"],
                  f"logoRight→name gap={info['gap']}px")

            if mode == "m":
                check(f"[{tag}·{mode}] 모바일 390 ko — 브랜드명 '마켓라이브' 말줄임 없이 전체 표시",
                      info["lang"] == "ko" and info["nameText"] == "마켓라이브" and info["nameSW"] <= info["nameCW"],
                      f"lang={info['lang']} text={info['nameText']} cw={info['nameCW']} sw={info['nameSW']}")

            # 아이콘 링크·manifest 실제 로드 확인
            ico = await pg.evaluate("""async () => {
              const out = { links: [], manifest: null, icons: [] };
              document.querySelectorAll('link[rel="icon"], link[rel="apple-touch-icon"]').forEach(l => out.links.push(l.getAttribute('href')));
              const ml = document.querySelector('link[rel="manifest"]').getAttribute('href');
              const mres = await fetch(ml, {cache:'no-store'});
              out.manifestStatus = mres.status;
              const man = await mres.json();
              out.manifest = { name: man.name, icons: man.icons.map(i => i.src) };
              for (const i of man.icons) {
                const im = new Image();
                const done = new Promise(r => { im.onload = () => r(im.naturalWidth); im.onerror = () => r(0); });
                im.src = i.src;
                out.icons.push({ src: i.src, w: await done });
              }
              out.sw = (await caches.keys()).join(',');
              return out;
            }""")
            R[f"{tag}_{mode}_ico"] = ico
            check(f"[{tag}·{mode}] manifest 200 · name 최신 · 아이콘 ?v=4.8.19",
                  ico["manifestStatus"] == 200 and ico["manifest"]["name"] == "마켓라이브 · 실시간 증시"
                  and all(s.endswith("?v=4.8.19") for s in ico["manifest"]["icons"]), ico["manifest"])
            check(f"[{tag}·{mode}] manifest 아이콘 3종 실제 로드 (192·512·maskable)",
                  all(i["w"] in (192, 512) for i in ico["icons"]), [(i["src"].split('/')[-1], i["w"]) for i in ico["icons"]])
            check(f"[{tag}·{mode}] 파비콘·apple-touch 링크 ?v=4.8.19 (4개)",
                  len(ico["links"]) == 4 and all(s.endswith("?v=4.8.19") for s in ico["links"]), ico["links"])

            # 외부 api.upbit.com 429(샌드박스 공유 IP 레이트리밋)는 사이트 오류와 분리해 기록
            ext429 = [e for e in errs if "upbit.com" in e[0] or "upbit.com" in e[1]]
            site_errs = [e for e in errs if e not in ext429]
            same_bad = [b for b in bad if b[1].startswith(url.split("/index.html")[0].split("?")[0].rsplit("/", 0)[0] if live else "http://127.0.0.1")]
            same_bad = [b for b in bad if b[1].startswith(LIVE) or b[1].startswith("http://127.0.0.1")]
            check(f"[{tag}·{mode}] JS 예외 0 · 콘솔 오류 0(사이트) · 실패 요청 0 · 동일출처 4xx 0",
                  len(perr) == 0 and len(site_errs) == 0 and len(failed) == 0 and len(same_bad) == 0,
                  f"pageerror={perr[:3]} console={site_errs[:3]} failed={failed[:3]} same_origin_4xx={same_bad[:3]} · 외부 upbit 429 x{len(ext429)}")

            if live:
                await pg.wait_for_timeout(1500)
                swk = await pg.evaluate("async () => (await caches.keys()).join(',')")
                R[f"{tag}_{mode}_sw"] = swk
                check(f"[{tag}·{mode}] SW 캐시 ml-v4.8.19 활성", "ml-v4.8.19" in swk, swk)

            # 스크린샷 — 헤더 클로즈업 + 홈
            clip = {"x": 0, "y": 0, "width": vp["width"], "height": 64}
            await pg.screenshot(path=os.path.join(OUT, f"v4819-{tag}-{mode}-brand.png"), clip=clip)
            await pg.screenshot(path=os.path.join(OUT, f"v4819-{tag}-{mode}-home.png"))
            await ctx.close()
        await br.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8791)
    a = ap.parse_args()
    static_checks()
    if a.local:
        httpd = serve(a.port)
        url = f"http://127.0.0.1:{a.port}/index.html?nav=market"
        asyncio.run(run_browser(url, "local", False))
        httpd.shutdown()
    else:
        asyncio.run(run_browser(LIVE + "?nav=market", "live", True))
        # 라이브 og-banner 바이트 해시
        try:
            import urllib.request
            b = urllib.request.urlopen("https://chartlive.github.io/og-banner.png?cb=" + str(int(time.time())), timeout=20).read()
            h = hashlib.sha256(b).hexdigest()
            R["live_og_sha"] = h
            want = R.get("og_sha") or sha(os.path.join(ROOT, "og-banner.png"))
            check("라이브 og-banner.png == 로컬 og-banner.png (바이트 동일)", h == want, f"{h[:16]} vs {want[:16]}")
        except Exception as e:
            check("라이브 og-banner.png 조회", False, str(e)[:160])
        # 라이브 manifest·버전 텍스트
        try:
            import urllib.request
            idx = urllib.request.urlopen("https://chartlive.github.io/?cb=" + str(int(time.time())), timeout=20).read().decode("utf-8", "ignore")
            check("라이브 index.html ?v=4.8.19 · 다크&골드 로고 벡터 · 옛 ?v=4.8.18 없음",
                  "?v=4.8.19" in idx and 'fill="#0b1120"' in idx and "?v=4.8.18" not in idx, "")
            man = json.loads(urllib.request.urlopen("https://chartlive.github.io/manifest.webmanifest?cb=" + str(int(time.time())), timeout=20).read().decode("utf-8"))
            check("라이브 manifest name · icons ?v=4.8.19",
                  man.get("name") == "마켓라이브 · 실시간 증시" and all(i["src"].endswith("?v=4.8.19") for i in man.get("icons", [])), man.get("name"))
            swt = urllib.request.urlopen("https://chartlive.github.io/sw.js?cb=" + str(int(time.time())), timeout=20).read().decode("utf-8", "ignore")
            check("라이브 sw.js ml-v4.8.19", "const VERSION = 'ml-v4.8.19';" in swt, "")
        except Exception as e:
            check("라이브 정적 파일 확인", False, str(e)[:160])

    print(f"\n==== {len(PASS)} PASS / {len(FAIL)} FAIL ====")
    if FAIL:
        print("FAILED:", FAIL)
    json.dump(R, open(os.path.join(OUT, "v4819-brand-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()

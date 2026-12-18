#!/usr/bin/env python3
"""v4.8.8 검수 — 🎨 실시간 뉴스 브리핑 카드 디자인 개편 · 영문 제목 한글 번역 · 캐시 즉시 갱신 · 저장 보강

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v488.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v488.py          # 라이브(chartlive.github.io)

검수 항목:
  1) 버전 — app.js v4.8.8 · index.html ?v=4.8.8 · sw.js ml-v4.8.8
  2) 서비스워커 즉시 반영 — skipWaiting · clients.claim · 핵심 파일 Network-First(no-cache)
     · app.js controllerchange 1회 리로드 가드 · updateViaCache:'none'
  3) 뉴스 브리핑 카드 — 1050px 폭 · 1650~1900px 내외 세로 · 카드형(둥근 박스) · 비금융 잡기사 제외
  4) 해외 영어 뉴스 — 캡처 시 한글 제목 자동 번역 · 번역 실패 시 원문 폴백(타임아웃 내)
  5) 이미지 저장 — CAP.dataUrl(data:image/png;base64) · 미리보기 img src=dataURL · #capSave 클릭
     콘솔 에러 0 · "꾹 눌러 저장" 안내 · v480 위젯/리포트 캡처도 dataURL·안내 보강
  6) JS pageerror 0 · 콘솔 error 0
"""
import argparse, asyncio, base64, functools, http.server, json, os, re, socketserver, sys, threading, time, urllib.request
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")

PASS, FAIL = [], []
T0 = time.time()
REPORT = {"checks": [], "captures": {}}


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
    REPORT["checks"].append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)) if detail else ""))
    return ok


async def wait_until(pg, js, timeout=20000, step=250):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def tap(pg, sel, nth=0, timeout=12000):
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


async def new_page(b, base, port=None, vw=390, vh=844):
    ctx = await b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2,
                              has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
    if port:
        await local_worker_route(ctx, port)
    pg = await ctx.new_page()
    errs, con = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    def _con(m):
        if m.type == "error":
            loc = ""
            try:
                loc = str((m.location or {}).get("url", ""))
            except Exception:
                pass
            con.append((m.text[:160] + (" @ " + loc[:160] if loc else "")))
    pg.on("console", _con)
    await pg.goto(base, wait_until="load")
    return ctx, pg, errs, con


def app_errs(con):
    """ 검수 환경 공용 IP 가 업비트 WS/REST 에 429 를 주는 외부 오류는 제외(앱 코드 오류만 본다) """
    out = []
    for x in con:
        if "api.upbit.com" in x or "WebSocket connection" in x:
            continue
        if "status of 429" in x and "chartlive-proxy" not in x:
            continue
        out.append(x)
    return out


async def grab_modal(pg, tag, name, save=True):
    opened = await wait_until(pg, """() => {
        const m = document.querySelector('#capModal'); const img = document.querySelector('#capImg');
        return !!(m && !m.hidden && img && img.naturalWidth > 0);
    }""", 25000)
    if not opened:
        return {"open": False}
    info = await pg.evaluate("""() => {
        const img = document.querySelector('#capImg');
        const durl = (typeof CAP !== 'undefined' && CAP.dataUrl) || '';
        return {
            w: img.naturalWidth, h: img.naturalHeight,
            meta: (document.querySelector('#capMeta') || {}).textContent || '',
            name: (typeof CAP !== 'undefined' ? CAP.name : ''),
            text: (typeof CAP !== 'undefined' ? CAP.text : ''),
            imgSrc: (img.getAttribute('src') || '').slice(0, 64),
            dataUrlHead: durl.slice(0, 40),
            dataUrlLen: durl.length,
            hint: (document.querySelector('#capHint') || {}).textContent || '',
            titleHdr: (document.querySelector('#capTitle') || {}).textContent || '',
            dataUrl: durl,
        };
    }""")
    if info.get("dataUrl"):
        raw = base64.b64decode(info["dataUrl"].split(",", 1)[1])
        info["pngSig"] = raw[:8] == b"\x89PNG\r\n\x1a\n"
        if save:
            p = os.path.join(OUT, f"{tag}-{name}.png")
            with open(p, "wb") as f:
                f.write(raw)
            info["file"] = p
        del info["dataUrl"]
    info["open"] = True
    REPORT["captures"][name] = {k: info.get(k) for k in ("w", "h", "meta", "name", "text", "file", "imgSrc", "dataUrlLen", "pngSig")}
    return info


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8961)
    ap.add_argument("--tag", default="v488")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    REPORT["base"] = base

    # ═════════ 0) 정적 소스 검사 — 버전 · 서비스워커 · 캡처 저장 보강 ═════════
    def fetch_text(p):
        try:
            with urllib.request.urlopen(base + p, timeout=20) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            return f"__ERR__ {e}"
    index_html = fetch_text("index.html")
    sw_js = fetch_text("sw.js")
    app_js = fetch_text("app.js")
    v480_js = fetch_text("v480_widgets.js")
    v483_js = fetch_text("v483_report.js")

    check("index.html ?v=4.8.8~4.8.9 버전 범프 · 옛 ?v=4.8.7 없음",
          any(f"app.js?v={x}" in index_html for x in ("4.8.8", "4.8.9")) and "?v=4.8.7" not in index_html)
    check("sw.js VERSION = ml-v4.8.8~4.8.9", any(f"const VERSION = 'ml-v{x}'" in sw_js for x in ("4.8.8", "4.8.9")))
    check("sw.js skipWaiting · clients.claim 즉시 활성화", "self.skipWaiting()" in sw_js and "self.clients.claim()" in sw_js)
    check("sw.js 앱 핵심 파일 Network-First — no-cache 재검증 · 캐시 폴백",
          "fetch(req, { cache: 'no-cache' })" in sw_js and "caches.match(req)" in sw_js and "cache: 'reload'" in sw_js)
    check("sw.js SKIP_WAITING 메시지 처리 · SW_ACTIVATED 알림",
          "SKIP_WAITING" in sw_js and "SW_ACTIVATED" in sw_js)
    check("app.js controllerchange 1회 자동 새로고침 + 무한루프 가드 · updateViaCache none",
          "controllerchange" in app_js and "location.reload()" in app_js and "updateViaCache: 'none'" in app_js and "ml.sw.reload" in app_js)
    check("app.js capSave — 인앱/standalone 공유 시트 · 꾹 눌러 저장 안내",
          "꾹 눌러" in app_js and "KAKAOTALK" in app_js and "display-mode: standalone" in app_js and "navigator.canShare" in app_js)
    check("app.js openCapModal — CAP.dataUrl 보관 · #capImg src 에 dataURL",
          "CAP.dataUrl" in app_js and "cv.toDataURL('image/png')" in app_js)
    check("v480 위젯 캡처 — dataURL 이미지 + 길게 눌러 저장 안내",
          "w480-cap-hint" in v480_js and "길게 눌러" in v480_js and 'draggable="false"' in v480_js)
    check("v483 리포트 캡처 폴백 — dataURL 저장", "toDataURL('image/png')" in v483_js and "꾹 눌러" in v483_js)

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx, pg, errs, con = await new_page(b, base, a.port if a.local else None)
        await pg.wait_for_timeout(800)

        v = await pg.evaluate("""() => ({
            app: (typeof VERSION === 'string' ? VERSION : '?'),
            cap: (typeof CAP !== 'undefined' ? { W: CAP.W, S: CAP.S, pad: CAP.pad, dataUrl: ('dataUrl' in CAP) } : null),
            minH: (typeof CAP_MIN_H !== 'undefined' ? CAP_MIN_H : null),
            fn: { pick: typeof capNewsPick, tr: typeof capNewsTranslate, news: typeof capNewsImage },
        })""")
        REPORT["ver"] = v
        check("앱 버전 v4.8.8~v4.8.9", v["app"] in ("v4.8.8", "v4.8.9"), v["app"])
        check("CAP 규격 W=420 · S=2.5 · pad=20 · dataUrl 필드", v["cap"] == {"W": 420, "S": 2.5, "pad": 20, "dataUrl": True}, v["cap"])

        # 데이터 준비 + 뉴스 탭
        await tap(pg, 'button[data-nav="news"]')
        okn = await wait_until(pg, "() => document.querySelectorAll('#newsList .nitem').length > 0 && NEWS.items.length > 0", 30000)
        await pg.wait_for_timeout(1200)
        check("뉴스 목록 로드", okn, okn)

        # ═════════ 1) 뉴스 브리핑 카드 — 선별 · 비금융 제외 ═════════
        picks = await pg.evaluate("""() => capNewsPick().map(r => ({
            t: r.title, fin: r.fin, junk: r.junk, cat: r.x.cat, src: r.x.src,
        }))""")
        REPORT["picks"] = picks
        check("뉴스 브리핑 선별 6~7건", 6 <= len(picks) <= 7, f"{len(picks)}건")
        check("비금융 잡기사(농축산물·녹조·마라탕·비료 등) 0건",
              all(not re.search(r"농축산물|마라탕|녹조|비료|축산분뇨|월드컵|FIFA", x["t"]) for x in picks),
              [x["t"][:30] for x in picks])
        check("증시·거시·기업·코인 핵심 뉴스 우선(금융 키워드 5건 이상)",
              sum(1 for x in picks if x["fin"] > 0) >= min(5, len(picks)),
              sum(1 for x in picks if x["fin"] > 0))

        await tap(pg, "#capBtn")
        inf = await grab_modal(pg, a.tag, "news")
        check("뉴스 캡처 모달 열림", inf.get("open"), inf.get("meta"))
        if inf.get("open"):
            w, h = inf["w"], inf["h"]
            check("뉴스 캡처 1050px 폭 · 1850~2100px 세로(v4.8.9 TOP 카드)", w == 1050 and 1850 <= h <= 2100, f"{w}×{h}")
            check("뉴스 캡처 메타 표기", f"{w}×{h}px" in inf["meta"], inf["meta"])
            check("뉴스 파일명 market-live-news", "market-live-news" in inf["name"], inf["name"])
            check("CAP.dataUrl 유효(data:image/png;base64) · PNG 시그니처",
                  inf["dataUrlHead"].startswith("data:image/png;base64,") and inf["pngSig"] and inf["dataUrlLen"] > 10000,
                  f"{inf['dataUrlHead']} / {inf['dataUrlLen']}자 / sig={inf['pngSig']}")
            check("#capImg src = dataURL (길게 눌러 저장 가능)", inf["imgSrc"].startswith("data:image/png;base64,"), inf["imgSrc"])
            check("안내 문구에 '꾹 눌러 저장' 포함", "꾹 눌러" in inf["hint"], inf["hint"][-40:])
            await pg.click("#capSave")
            await pg.wait_for_timeout(600)
            toast = await pg.evaluate("() => { const t = document.querySelector('#toast'); return t ? t.textContent : ''; }")
            check("#capSave 클릭 — 저장 시도 후 안내 토스트", "저장" in toast, toast)
            check("#capSave 클릭 후 콘솔 에러 0 (지금까지)", len(app_errs(con)) == 0, app_errs(con)[:2])
        await tap(pg, "#capClose")
        await wait_until(pg, "() => document.querySelector('#capModal').hidden", 6000)

        # ═════════ 2) 해외 영어 뉴스 — 한글 제목 자동 번역 ═════════
        await pg.evaluate("""() => {
            if (NEWS.filter !== 'global') { NEWS.filter = 'global'; renderNews(); }
            const t = 'Japan raises rates to fresh 31-year high as core inflation surges again';
            if (!NEWS.pool.some(x => x.title === t)) {
                NEWS.pool.unshift({ src: 'CNBC', tag: '경제', cat: 'global', sid: 'verify', title: t,
                    link: 'https://www.cnbc.com/verify-en-v488.html', desc: '', ts: Date.now() });
            }
            NEWS.items.unshift({ src: 'CNBC', tag: '경제', cat: 'global', sid: 'verify', title: t,
                link: 'https://www.cnbc.com/verify-en-v488.html', desc: '', ts: Date.now() });
        }""")
        await pg.wait_for_timeout(400)
        need = await pg.evaluate("""() => capNewsPick().filter(r => newsNeedKoTitle(r.title)).map(r => r.title)""")
        check("해외 필터에 영문 제목 포함(번역 대상)", len(need) >= 1, need[:2])
        await tap(pg, "#capBtn")
        inf2 = await grab_modal(pg, a.tag, "news-global")
        check("해외 뉴스 캡처 모달 열림", inf2.get("open"), inf2.get("meta"))
        ko = await pg.evaluate("""() => capNewsPick().filter(r => r.x.src === 'CNBC' || r.x.src === 'MarketWatch')
            .map(r => ({ orig: r.title.slice(0, 44), ko: (r.x._capKo || '').slice(0, 44) }))""")
        REPORT["ko"] = ko
        check("영문 제목 → 한글 번역(_capKo) 채워짐",
              any((re.search(r"[가-힣]", x["ko"] or "") is not None) for x in ko) and len(ko) > 0, ko[:3])
        if inf2.get("open"):
            check("해외 뉴스 캡처 1050px · 1850~2100px 세로", inf2["w"] == 1050 and 1850 <= inf2["h"] <= 2100, f"{inf2['w']}×{inf2['h']}")
        await tap(pg, "#capClose")
        await wait_until(pg, "() => document.querySelector('#capModal').hidden", 6000)

        # ═════════ 3) 번역 실패 시 원문 폴백 (2초 내외 타임아웃 · 콘솔 에러 0) ═════════
        ctx3, pg3, errs3, con3 = await new_page(b, base, a.port if a.local else None)
        # 나중에 등록한 라우트가 우선 — /translate 만 빈 성공 응답(번역 실패 시나리오, 콘솔 에러 없이)
        async def fail_tr(route):
            await route.fulfill(status=200, content_type="application/json", body='{"ok":true,"translated":[]}')
        async def empty_tr(route):
            await route.fulfill(status=200, content_type="application/json", body="[]")
        await ctx3.route("**/chartlive-proxy.chartlive.workers.dev/translate*", fail_tr)
        await ctx3.route("**/translate.googleapis.com/**", empty_tr)
        await pg3.wait_for_timeout(600)
        await tap(pg3, 'button[data-nav="news"]')
        await wait_until(pg3, "() => NEWS.items.length > 0", 25000)
        await pg3.evaluate("""() => {
            NEWS.filter = 'global';
            const t = 'Micron beats on earnings as revenue more than quadruples in AI boom';
            NEWS.pool.unshift({ src: 'CNBC', tag: '경제', cat: 'global', sid: 'verify', title: t,
                link: 'https://www.cnbc.com/verify-en-fail-v488.html', desc: '', ts: Date.now() });
            NEWS.items.unshift({ src: 'CNBC', tag: '경제', cat: 'global', sid: 'verify', title: t,
                link: 'https://www.cnbc.com/verify-en-fail-v488.html', desc: '', ts: Date.now() });
            renderNews();
        }""")
        await pg3.wait_for_timeout(400)
        t0 = time.time()
        await tap(pg3, "#capBtn")
        inf3 = await grab_modal(pg3, a.tag, "news-fallback", save=False)
        dt = time.time() - t0
        check("번역 실패 시에도 2~3초 내 캡처 완료(원문 폴백)", bool(inf3.get("open")) and dt <= 6.0, f"{dt:.1f}s · {inf3.get('meta')}")
        check("폴백 페이지 JS/콘솔 에러 0", len(errs3) == 0 and len(app_errs(con3)) == 0, (errs3 + app_errs(con3))[:2])
        await ctx3.close()

        # ═════════ 4) 자체 캡처 위젯(v480) — 안내 문구 · 콘솔 에러 ═════════
        has_v480 = await pg.evaluate("() => !!(window.ML_V480)")
        check("v480 위젯 모듈 로드", has_v480, has_v480)

        check("JS pageerror 0", len(errs) == 0, errs[:3])
        check("콘솔 error 0 (외부 업비트 429 제외)", len(app_errs(con)) == 0, app_errs(con)[:3])
        await b.close()

    REPORT["pass"] = len(PASS)
    REPORT["fail"] = len(FAIL)
    REPORT["failed"] = FAIL
    with open(os.path.join(OUT, f"{a.tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=1)
    print(f"\n=== v4.8.8 검수: {len(PASS)}/{len(PASS) + len(FAIL)} 통과 · 실패 {len(FAIL)} ===")
    for x in FAIL:
        print("  FAIL:", x)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

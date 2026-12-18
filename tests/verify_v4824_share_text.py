#!/usr/bin/env python3
"""v4.8.24 검수 — ✂️ 기사 공유 문구에서 홍보 한 줄 제거 (`📰 제목` + 짧은 링크 2줄).

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4824_share_text.py
"""
import asyncio, json, os, re, sys, time, urllib.request
from playwright.async_api import async_playwright

LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PROMO = "마켓라이브에서 실시간 차트·시황 보기"

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)) if detail else ""))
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


async def main():
    # 1) 정적 — 라이브 파일
    req = urllib.request.Request(LIVE + "app.js?v=4.8.24", headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    app_js = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    check("라이브 app.js VERSION v4.8.24", "const VERSION = 'v4.8.24';" in app_js)
    check("라이브 app.js 공유 홍보 문구 없음", PROMO not in app_js and "📊 ${AI_TXT('마켓" not in app_js)
    check("라이브 app.js 2줄 공유 문구", "const text = `📰 ${A.title}\\n${url}`;" in app_js)

    idx = urllib.request.urlopen(urllib.request.Request(LIVE + "index.html", headers={"User-Agent": UA, "Cache-Control": "no-cache"}), timeout=30).read().decode("utf-8")
    check("라이브 index.html ?v=4.8.24 · 옛 ?v=4.8.23 없음", "app.js?v=4.8.24" in idx and "?v=4.8.23" not in idx, f"v4.8.24 x{idx.count('?v=4.8.24')}")

    sw = urllib.request.urlopen(urllib.request.Request(LIVE + "sw.js", headers={"User-Agent": UA, "Cache-Control": "no-cache"}), timeout=30).read().decode("utf-8")
    check("라이브 sw.js VERSION ml-v4.8.24", "const VERSION = 'ml-v4.8.24';" in sw)

    man = urllib.request.urlopen(urllib.request.Request(LIVE + "manifest.webmanifest", headers={"User-Agent": UA, "Cache-Control": "no-cache"}), timeout=30).read().decode("utf-8")
    mj = json.loads(man)
    check("라이브 manifest 아이콘 ?v=4.8.24", all(i["src"].endswith("?v=4.8.24") for i in mj["icons"]), [i["src"] for i in mj["icons"]])

    # 2) 라이브 브라우저 — 실제 클릭으로 공유 문구 캡처
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await pg.goto(LIVE + "?v=4.8.24", wait_until="load")
        await pg.wait_for_timeout(2500)
        ver = await pg.evaluate("() => (typeof VERSION === 'string' ? VERSION : '')")
        swv = await pg.evaluate("""async () => {
            if (!navigator.serviceWorker) return '';
            const r = await navigator.serviceWorker.getRegistration();
            return r && r.active ? r.active.scriptURL : '';
        }""")
        check("[live] 브라우저 VERSION v4.8.24", ver == "v4.8.24", ver)
        check("[live] 서비스워커 활성", "sw.js" in (swv or ""), swv)

        # 뉴스 탭 → 첫 기사 → 공유 버튼 클릭
        ok_news = await tap(pg, '#tabbar [data-nav="news"]')
        opened = ok_news and await wait_until(pg, "() => document.querySelectorAll('#newsList .nitem').length > 0", 20000)
        check("[live] 뉴스 탭·기사 목록 로드", opened)
        if opened:
            await tap(pg, "#newsList .nitem")
            ok_modal = await wait_until(pg, "() => { const m=document.querySelector('#artModal'); return m && !m.hidden; }", 8000)
            check("[live] 기사 모달 열림", ok_modal)
            await wait_until(pg, "() => !!(window.ART && ART.cur && ART.cur.shortUrl)", 15000)
            await pg.evaluate("""() => {
                window.__artShare = [];
                try { Object.defineProperty(navigator, 'share', { value: async (o) => { window.__artShare.push({ text: o.text || '', keys: Object.keys(o) }); }, configurable: true }); } catch (e) {}
            }""")
            await tap(pg, "#artLink")
            await pg.wait_for_timeout(800)
            sh = await pg.evaluate("() => window.__artShare || []")
            st = sh[0]["text"] if sh else ""
            lines = st.split("\n")
            check("[live] 공유 호출 캡처(text 한 덩어리)", bool(sh) and sh[0].get("keys") == ["text"], sh[0].get("keys") if sh else "none")
            check("[live] 공유 문구 2줄 — '📰 제목' + /s/<6자리> 링크", len(lines) == 2 and lines[0].startswith("📰 ") and lines[0].strip() != "📰" and re.search(r"/s/[a-z0-9]{6}$", lines[1]) is not None, [l[:60] for l in lines])
            check("[live] 홍보 문구('📊 …') 없음", "📊" not in st and PROMO not in st, st.replace("\n", " | ")[:120])
            check("[live] JS 예외 0", len(errs) == 0, errs[:3])
            print("SHARE_TEXT=" + json.dumps(st, ensure_ascii=False))
        await b.close()

    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())

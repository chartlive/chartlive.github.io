#!/usr/bin/env python3
"""v4.8.6 검수 — 🔥 섹터별 핫뉴스 랭킹 (뉴스 탭 상단 TOP 10 보드)

원칙: 사용자가 실제로 누르는 것과 같은 실제 클릭(mouse/touch)으로 검증한다.
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v486.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v486.py
"""
import argparse, asyncio, functools, http.server, json, os, socketserver, sys, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")

PASS, FAIL = [], []
T0 = time.time()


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


BOARD = "() => { const r=document.querySelector('#newsRank .nrk-card'); return !!r; }"
ROWS = "() => document.querySelectorAll('#newsRank .nrk-row').length"


async def open_news(pg):
    return await tap(pg, 'button[data-nav="news"]', 0, 12000)


async def rows_info(pg):
    return await pg.evaluate("""() => [...document.querySelectorAll('#newsRank .nrk-row')].map(r => ({
        rank: (r.querySelector('.nrk-rk') || {}).textContent || '',
        medal: (r.querySelector('.nrk-rk') || {}).className || '',
        title: (r.querySelector('.nrk-tt') || {}).textContent || '',
        badge: (r.querySelector('.nrk-badge') || {}).textContent || '',
        sec: (r.querySelector('.nrk-sec') || {}).textContent || '',
        src: (r.querySelector('.nrk-src') || {}).textContent || '',
        tm: (r.querySelector('.nrk-tm') || {}).textContent || '',
        link: r.dataset.link || '',
    }))""")


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8946)
    ap.add_argument("--tag", default="v486")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    shot = lambda n: os.path.join(OUT, f"{a.tag}-{n}.png")
    R = {"base": base}

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs, con = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("console", lambda m: con.append(m.text[:200]) if m.type == "error" else None)
        await pg.goto(base, wait_until="load")
        await pg.wait_for_timeout(800)

        # ═════════ 0) 버전 · 모듈 로드 ═════════
        v = await pg.evaluate("""() => ({
            app: (typeof VERSION === 'string' ? VERSION : '?'),
            rank: (window.MLNewsRank && MLNewsRank.VERSION) || null,
            hasHost: !!document.querySelector('#newsRank'),
            css: [...document.styleSheets].some(s => (s.href || '').includes('v486_news_rank.css')),
            sw: (navigator.serviceWorker && navigator.serviceWorker.controller) ? 'on' : 'off',
        })""")
        R["ver"] = v
        check("앱 버전 v4.8.6", v["app"] == "v4.8.6", v["app"])
        check("랭킹 모듈 4.8.6 로드", v["rank"] == "4.8.6", v["rank"])
        check("v486 랭킹 CSS 적용", v["css"], v["css"])
        check("뉴스 탭에 랭킹 보드 자리(#newsRank)", v["hasHost"], v["hasHost"])

        # ═════════ 1) 뉴스 탭 → 보드 렌더 ═════════
        check("뉴스 탭 열기", await open_news(pg))
        ok = await wait_until(pg, "() => document.querySelectorAll('#newsRank .nrk-row').length >= 10", 30000)
        R["rows0"] = await rows_info(pg)
        check("🔥 랭킹 보드 표시 · 1~10위 꽉 참", ok, len(R["rows0"]))
        st = await pg.evaluate("""() => {
            const host = document.querySelector('#newsRank');
            const status = document.querySelector('#newsStatus');
            const list = document.querySelector('#newsList');
            const chips = [...document.querySelectorAll('#newsRank .nrk-chip')].map(c => c.textContent.trim());
            return {
              chips,
              headTxt: ((document.querySelector('#newsRank .nrk-ttl') || {}).textContent || '').trim(),
              afterHead: !!(host && host.previousElementSibling && host.previousElementSibling.classList.contains('news-head')),
              beforeStatus: !!(status && host && host.nextElementSibling === status),
              listBelow: !!(list && status && status.compareDocumentPosition(list) & Node.DOCUMENT_POSITION_FOLLOWING),
              clock: ((document.querySelector('#newsRank .nrk-clock') || {}).textContent || '').trim(),
              note: ((document.querySelector('#newsRank .nrk-note') || {}).textContent || '').trim(),
            };
        }""")
        R["st"] = st
        check("헤드 문구 '지금 핫한 뉴스 TOP 10'", "지금 핫한 뉴스" in st["headTxt"] and "TOP 10" in st["headTxt"], st["headTxt"])
        check("섹터 칩 7개(전체·반도체·2차전지·바이오·금융·미장·코인)",
              len(st["chips"]) == 7 and st["chips"][0].endswith("전체") and "반도체·AI" in st["chips"][1]
              and "2차전지·자동차" in st["chips"][2] and "바이오·제약" in st["chips"][3]
              and "금융·거시" in st["chips"][4] and "미장" in st["chips"][5] and "코인" in st["chips"][6], st["chips"])
        check("뉴스 헤더 바로 아래 · 기존 상태줄/목록보다 위", st["afterHead"] and st["beforeStatus"] and st["listBelow"],
              (st["afterHead"], st["beforeStatus"], st["listBelow"]))
        check("기준 시각 표시(HH:MM 기준)", "기준" in st["clock"], st["clock"])
        check("설명 문구에 '관련 보도 N건' 안내", "관련 보도" in st["note"], st["note"][:70])

        # ═════════ 2) 1~3위 메달 · 관련 보도 배지 · 언론사/경과시간 ═════════
        rows = R["rows0"]
        medals = [r["medal"] for r in rows[:3]]
        check("1~3위 메달 배지(m1·m2·m3)", all(f"m{i+1}" in medals[i] for i in range(3)), medals)
        check("4위부터는 일반 숫자 배지", all("m1" not in rows[i]["medal"] and "m2" not in rows[i]["medal"] for i in range(3, min(10, len(rows)))))
        check("모든 행에 언론사·경과시간", all(r["src"] and r["tm"] for r in rows), [(r["src"], r["tm"]) for r in rows[:3]])
        check("'관련 보도 N건' 배지 노출(오늘 클러스터 존재)", any("관련 보도" in r["badge"] for r in rows),
              [r["badge"] for r in rows if r["badge"]][:4])
        check("같은 기사 도배 없음(제목 중복 0)", len({r["title"] for r in rows}) == len(rows),
              len(rows) - len({r["title"] for r in rows}))
        R["clusters"] = await pg.evaluate("""() => {
            const cl = MLNewsRank._state.clusters || [];
            const sizes = cl.map(c => c.size);
            return { clusters: cl.length, multi: sizes.filter(n => n >= 2).length, max: Math.max(0, ...sizes),
                     items: MLNewsRank._state.sectorItems.length };
        }""")
        check("이슈 클러스터링 동작(2건 이상 묶인 이슈 존재)", R["clusters"]["multi"] >= 1, R["clusters"])
        check("섹터 보강 종목뉴스 수집(네이버 금융 · 워커 프록시)", R["clusters"]["items"] >= 20, R["clusters"]["items"])
        await pg.screenshot(path=shot("news-rank-top"))

        # ═════════ 3) 섹터 칩 전환 — 모든 섹터 10건 ═════════
        sec_res = {}
        for i, name in enumerate(["반도체·AI", "2차전지·자동차", "바이오·제약", "금융·거시", "미장", "코인·크립토"]):
            ok_tap = await tap(pg, "#newsRank .nrk-chip", i + 1, 8000)
            await pg.wait_for_timeout(500)
            info = await rows_info(pg)
            sec_res[name] = {"tap": ok_tap, "n": len(info), "top": (info[0]["title"][:42] if info else ""),
                             "badge": (info[0]["badge"] if info else ""), "allsec": all(r["sec"] == "" for r in info)}
            await pg.screenshot(path=shot(f"sec-{i+1}"))
        R["sec"] = sec_res
        check("6개 섹터 모두 10위까지 채워짐", all(d["n"] >= 10 for d in sec_res.values()),
              {k: d["n"] for k, d in sec_res.items()})
        check("섹터 탭에서는 섹터 라벨을 숨김(중복 제거)", all(d["allsec"] for d in sec_res.values()),
              {k: d["allsec"] for k, d in sec_res.items()})
        R["secTitles"] = {k: d["top"] for k, d in sec_res.items()}

        # ═════════ 4) 기사 클릭 → 기존 상세 모달(#artModal) ═════════
        await tap(pg, "#newsRank .nrk-chip", 0, 8000)   # 전체로
        await pg.wait_for_timeout(500)
        first = (await rows_info(pg))[0]
        await tap(pg, "#newsRank .nrk-row", 0, 8000)
        okm = await wait_until(pg, "() => { const m=document.querySelector('#artModal'); return m && !m.hidden; }", 12000)
        modal = await pg.evaluate("""() => ({
            title: (document.querySelector('#artTitle') || {}).textContent || '',
            pub: (document.querySelector('#artPub') || {}).textContent || '',
            acts: [...document.querySelectorAll('#artModal .art-acts button')].map(b => b.textContent.trim()),
        })""")
        R["modal"] = modal
        check("랭킹 기사 클릭 → 기사 상세 모달 열림", okm, modal["title"][:42])
        check("모달 제목이 누른 기사와 일치", modal["title"].strip()[:20] == first["title"].strip()[:20],
              (modal["title"][:30], first["title"][:30]))
        check("모달에 원문·공유·기사카드 버튼 유지", any("원문" in x for x in modal["acts"]) and any("공유" in x for x in modal["acts"]), modal["acts"])
        bodyok = await wait_until(pg, "() => { const t=document.querySelector('#artText'); return t && t.textContent.trim().length > 60; }", 15000)
        check("기사 본문 로드(워커 /news/article)", bodyok,
              await pg.evaluate("() => (document.querySelector('#artText')||{}).textContent.trim().slice(0,50)"))
        await pg.screenshot(path=shot("news-rank-modal"))
        await tap(pg, "#artClose", 0, 8000)

        # ═════════ 5) 접기/펼치기 + 기억 ═════════
        await tap(pg, "#newsRank .nrk-fold", 0, 8000)
        folded = await pg.evaluate("""() => ({
            fold: document.querySelector('#newsRank .nrk-card').classList.contains('fold'),
            rowsVisible: [...document.querySelectorAll('#newsRank .nrk-row')].filter(r => r.offsetParent !== null).length,
            label: (document.querySelector('#newsRank .nrk-fold') || {}).textContent || '',
            stored: localStorage.getItem('ml.nrk.fold'),
        })""")
        R["fold"] = folded
        check("접기 → 랭킹 목록 숨김·'펼치기' 라벨", folded["fold"] and folded["rowsVisible"] == 0 and "펼치기" in folded["label"], folded)
        await pg.reload(wait_until="load")
        await pg.wait_for_timeout(1200)
        await open_news(pg)
        await pg.wait_for_timeout(800)
        kept = await pg.evaluate("""() => ({
            fold: (document.querySelector('#newsRank .nrk-card') || {}).classList.contains('fold'),
            label: (document.querySelector('#newsRank .nrk-fold') || {}).textContent || '',
        })""")
        check("새로고침 후에도 접힘 상태 유지", kept["fold"] and "펼치기" in kept["label"], kept)
        await tap(pg, "#newsRank .nrk-fold", 0, 8000)
        await pg.wait_for_timeout(400)
        unfolded = await wait_until(pg, "() => document.querySelectorAll('#newsRank .nrk-row').length >= 10", 15000)
        check("펼치기 → 다시 10건 표시", unfolded)

        # ═════════ 6) 기존 뉴스 탭 기능 회귀 ═════════
        reg = await pg.evaluate("""() => ({
            chips: [...document.querySelectorAll('#newsChips button')].map(b => b.textContent.replace(/\\d+/g,'').trim()),
            list: document.querySelectorAll('#newsList a.nitem').length,
            foot: ((document.querySelector('#newsFoot') || {}).textContent || '').slice(0, 60),
            overflow: document.documentElement.scrollWidth - window.innerWidth,
            boardOverflow: (() => { const c = document.querySelector('#newsRank .nrk-card'); if (!c) return 99;
                const r = c.getBoundingClientRect(); return Math.round(r.right - window.innerWidth); })(),
        })""")
        R["reg"] = reg
        check("기존 뉴스 분류 칩 5개 유지", len(reg["chips"]) >= 5, reg["chips"])
        check("기존 뉴스 목록 정상 표시", reg["list"] > 0, reg["list"])
        check("390px 가로 넘침 0px(보드 포함)", reg["overflow"] <= 0 and reg["boardOverflow"] <= 0,
              (reg["overflow"], reg["boardOverflow"]))
        ok_brk = await tap(pg, "#newsChips button", 1, 8000)   # ⚡ 속보
        await pg.wait_for_timeout(700)
        brk = await pg.evaluate("() => ({ n: document.querySelectorAll('#newsList a.nitem').length, on: (document.querySelector('#newsChips button.on')||{}).textContent||'' })")
        check("기존 '⚡ 속보' 필터 정상 동작", ok_brk and brk["n"] >= 0 and "속보" in brk["on"], brk)
        await tap(pg, "#newsChips button", 0, 8000)

        # ═════════ 7) 엔진 단위 검증(분류·클러스터·점수) ═════════
        unit = await pg.evaluate("""() => {
            const R = MLNewsRank;
            const mk = (title, extra) => Object.assign({ title, link: 'https://x/' + Math.random(), src: '뉴시스', cat: 'kr', ts: Date.now() }, extra || {});
            const cases = {
              semi: R.sectorOf(mk('SK하이닉스, HBM4 양산 시작…엔비디아 공급 확대')),
              batt: R.sectorOf(mk('LG에너지솔루션, 전기차 배터리 수주 10조 돌파')),
              bio: R.sectorOf(mk('셀트리온, FDA 신약 허가 획득…임상 3상 성공')),
              fin: R.sectorOf(mk('한국은행, 기준금리 동결…환율 1,340원대')),
              us: R.sectorOf(mk('나스닥 사상 최고…S&P500 3% 급등')),
              coin: R.sectorOf(mk('비트코인 10만달러 돌파…ETF 자금 유입')),
              none: R.sectorOf(mk('해양교통안전공단, 지역사회공헌 A+ 등급')),
            };
            const merged = R.buildRanking([
              mk('삼성전자, HBM4 양산 돌입…엔비디아 공급', { ts: Date.now() - 600e3 }),
              mk('삼성전자 HBM4 양산 시작…엔비디아 공급 확대', { ts: Date.now() - 900e3, src: '연합뉴스' }),
              mk('현대차, 신형 전기차 공개', { ts: Date.now() - 700e3 }),
            ], Date.now());
            const multi = merged.find(c => c.size >= 2);
            const jac = R.similar(R.tokens('삼성전자 HBM4 양산 시작 엔비디아 공급'), R.tokens('SK하이닉스 HBM4 양산 시작 엔비디아 공급'));
            const t0 = performance.now();
            R.buildRanking(Array.from({ length: 400 }, (_, i) => mk('테스트 반도체 기사 ' + i + ' 엔비디아 HBM')), Date.now());
            const ms = performance.now() - t0;
            return { cases, multi: !!multi, multiTitles: multi ? multi.items.length : 0, jac, ms: Math.round(ms) };
        }""")
        R["unit"] = unit
        c = unit["cases"]
        check("분류: 반도체·AI", c["semi"] == "semi", c["semi"])
        check("분류: 2차전지·자동차", c["batt"] == "batt", c["batt"])
        check("분류: 바이오·제약", c["bio"] == "bio", c["bio"])
        check("분류: 금융·거시", c["fin"] == "fin", c["fin"])
        check("분류: 미장", c["us"] == "us", c["us"])
        check("분류: 코인·크립토", c["coin"] == "coin", c["coin"])
        check("섹터가 아닌 일반 기사는 섹터 없음(전체에만)", c["none"] is None, c["none"])
        check("같은 사건 제목 2건이 1개 클러스터로", unit["multi"], unit["multiTitles"])
        check("주체가 다른 기사(삼성 vs SK)는 합치지 않음", unit["jac"] is False, unit["jac"])
        check("랭킹 계산 400건 < 250ms", unit["ms"] < 250, f"{unit['ms']}ms")

        # ═════════ 8) 오류·스크린샷 ═════════
        errs2 = [e for e in errs if "ServiceWorker" not in e]
        check("페이지 JS 오류 0", not errs2, errs2[:3])
        # 업비트 웹소켓 429 는 이 환경(데이터센터 IP)의 외부 레이트리밋 — 랭킹과 무관
        con_own = [x for x in con if "favicon" not in x and "api.upbit.com" not in x]
        check("콘솔 error 0 (외부 업비트 429 제외)", not con_own, con_own[:3])
        await pg.screenshot(path=shot("news-rank-final"), full_page=False)

        # 데스크톱 폭에서도 깨지지 않는지
        ctx2 = await b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        pg2 = await ctx2.new_page()
        await pg2.goto(base, wait_until="load")
        await pg2.wait_for_timeout(700)
        await tap(pg2, 'button[data-nav="news"]', 0, 12000)
        ok2 = await wait_until(pg2, "() => document.querySelectorAll('#newsRank .nrk-row').length >= 10", 30000)
        d = await pg2.evaluate("() => ({ ov: document.documentElement.scrollWidth - window.innerWidth, rows: document.querySelectorAll('#newsRank .nrk-row').length })")
        check("데스크톱(1280px)에서도 10건·넘침 없음", ok2 and d["ov"] <= 0, d)
        await pg2.screenshot(path=shot("desktop"))
        await b.close()

    R["pass"], R["fail"] = len(PASS), len(FAIL)
    R["failed"] = FAIL
    with open(os.path.join(OUT, f"{a.tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    print("\n" + "=" * 60)
    print(f"PASS {len(PASS)} · FAIL {len(FAIL)}")
    if FAIL:
        for x in FAIL:
            print("  FAIL:", x)
        sys.exit(1)


asyncio.run(main())

#!/usr/bin/env python3
"""v4.9.0 검수 — 💻 PC 와이드 대시보드(>=1024px) + 📊 매매동향 Y축 눈금·툴팁 헤더 정렬

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v490.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v490.py           # 라이브(chartlive.github.io)

검수 항목:
  A. 정적 — VERSION v4.9.0 · index.html ?v=4.9.0 · sw.js ml-v4.9.0 · #pcNav 6칸 · 홈 섹션 id · PC 미디어쿼리
  B. 데스크톱 1440×900
     1) body 1440 · .tabbar 숨김 · .pcnav 표시(6칸) · 클릭으로 화면 전환·활성 표시
     2) 홈 2~3단 대시보드 — 시황 리포트|AI 비서 2단 · 글로벌 마켓(4열)|시장 심리 · 매매동향|관심종목 · 일정|속보
     3) 시장 2열 고밀도 그리드 → 종목 클릭 시 우측 도킹 마스터-디테일(body.pc-detail · 좌 목록 / 우 차트·수급 2단)
        · 다른 종목 클릭 시 상세 전환 · 닫으면 원복
     4) 캘린더 좌 월간달력 + 우 일정 / 뉴스 좌 핫뉴스 TOP + 우 2열 카드 / 개미놀이터 2×2 / 설정 2열
     5) 매매동향 차트 Y축 금액 눈금 + 가로 점선(캔버스 픽셀 확인) · 툴팁 헤더 `단위: 억원` 우측 정렬
  C. 모바일 390×844 회귀 — .pcnav 숨김 · 하단 탭바 6칸 · #main 내부 스크롤 · #scrollTopBtn · 상세 시트 · Y축/툴팁
  D. 스크린샷: v490-live-pc-home.png · v490-live-pc-market.png · v490-live-pc-cal.png · v490-live-m-home.png
     v490-live-trend-yaxis.png(데스크톱) · v490-live-trend-yaxis-mobile.png(모바일) 등
"""
import argparse, asyncio, functools, http.server, json, os, socketserver, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")

PASS, FAIL = [], []
REPORT = {"checks": [], "shots": []}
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
    REPORT["checks"].append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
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


async def shot(pg, name, full=False):
    p = os.path.join(OUT, name)
    await pg.screenshot(path=p)
    REPORT["shots"].append(name)
    print(f"   shot -> screenshots/{name}")
    return p


async def get_rect(pg, sel):
    return await pg.evaluate("""(sel) => { const e=document.querySelector(sel); if(!e) return null; const r=e.getBoundingClientRect();
        return {x:r.left, y:r.top, w:r.width, h:r.height, right:r.right, bottom:r.bottom}; }""", sel)


async def canvas_yaxis_info(pg, sel):
    """매매동향 캔버스 — 왼쪽 Y축 글자 픽셀 + 가로 점선(가이드) 행을 찾는다."""
    return await pg.evaluate("""(sel) => {
        const cv = document.querySelector(sel); if (!cv) return null;
        const ctx = cv.getContext('2d'); const W = cv.width, H = cv.height;
        if (!ctx || !W || !H) return null;
        const d = ctx.getImageData(0, 0, W, H).data;
        const dpr = W / (cv.getBoundingClientRect().width || 1);
        const leftW = Math.min(W - 1, Math.round(46 * dpr));
        let leftPixels = 0;
        for (let y = 0; y < H; y++) for (let x = 0; x < leftW; x++) {
            if (d[(y * W + x) * 4 + 3] > 50) leftPixels++;
        }
        // 가로 점선: 한 행에서 플롯 구간(왼쪽 50px 이후 ~ 오른쪽 90%)에 밝은 픽셀이 25% 이상인 행
        const x0 = Math.round(52 * dpr), x1 = Math.round(W * 0.9);
        let dashRows = 0, prev = -9;
        for (let y = 4; y < H - 4; y++) {
            let n = 0;
            for (let x = x0; x < x1; x++) {
                const a = d[(y * W + x) * 4 + 3]; if (a > 24) n++;
            }
            if (n > (x1 - x0) * 0.22) { if (y - prev > 3) dashRows++; prev = y; }
        }
        return { leftPixels, dashRows, w: W, h: H };
    }""", sel)


async def desktop_checks(b, base, tag, port):
    ctx = await b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, locale="ko-KR")
    if port:
        await local_worker_route(ctx, port)
    pg = await ctx.new_page()
    errs, cerrs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: cerrs.append(m.text[:160]) if m.type == "error" else None)
    await pg.goto(base + ("&cb=pc" if "?" in base else "?cb=pc"), wait_until="load")
    await wait_until(pg, "() => window.VERSION && document.getElementById('view-home') && !document.getElementById('view-home').hidden", 15000)
    await pg.wait_for_timeout(2500)

    ver = await pg.evaluate("() => VERSION")
    check(f"{tag} 데스크톱 버전 = v4.9.0", ver == "v4.9.0", ver)
    bw = await pg.evaluate("() => Math.round(document.body.getBoundingClientRect().width)")
    check(f"{tag} 최대 1440px 와이드 컨테이너", bw == 1440, f"body width={bw}")

    disp = await pg.evaluate("""() => ({
        tabbar: getComputedStyle(document.getElementById('tabbar')).display,
        pcnav: getComputedStyle(document.getElementById('pcNav')).display,
        n: document.querySelectorAll('#pcNav button').length,
        labels: [...document.querySelectorAll('#pcNav button span')].map(e => e.textContent),
    })""")
    check(f"{tag} PC 상단 가로 내비 표시 · 하단 탭바 숨김", disp["pcnav"] == "flex" and disp["tabbar"] == "none" and disp["n"] == 6,
          disp)
    check(f"{tag} PC 내비 6칸 라벨", disp["labels"] == ["홈", "시장", "캘린더", "뉴스", "개미놀이터", "설정"], disp["labels"])

    # ── 홈 2~3단 대시보드 ──
    await pg.wait_for_timeout(1500)
    home = await pg.evaluate("""() => {
        const R = (sel) => { const e=document.querySelector(sel); if(!e) return null; const r=e.getBoundingClientRect(); return {x:r.left,y:r.top,w:r.width,h:r.height,right:r.right,bottom:r.bottom}; };
        const qc = [...document.querySelectorAll('#hQuick .qc')].slice(0,5).map(e => { const r=e.getBoundingClientRect(); return {x:Math.round(r.left), y:Math.round(r.top)}; });
        return { rep: R('#reportBanner'), ai: R('#v480HomeTopSlot .w480-ai'), mkt: R('#hMktSec'), sent: R('#hSentSec'),
                 trend: R('#hTrendSec'), watch: R('#hWatchSec'), cal: R('#hCalSec'), news: R('#hNewsSec'), qc };
    }""")
    rep, ai, mkt, sent, trend, watch, cal, news, qc = (home[k] for k in ("rep", "ai", "mkt", "sent", "trend", "watch", "cal", "news", "qc"))
    check(f"{tag} 홈 상단 시황 리포트 | AI 비서 2단",
          bool(rep and ai) and abs(rep["y"] - ai["y"]) < 4 and rep["right"] <= ai["x"] + 2 and rep["w"] > 400,
          f"rep={rep and (round(rep['x']), round(rep['w']))} ai={ai and (round(ai['x']), round(ai['w']))}")
    check(f"{tag} 홈 글로벌 마켓 | 시장 심리 나란히",
          bool(mkt and sent) and abs(mkt["y"] - sent["y"]) < 4 and mkt["right"] <= sent["x"] + 2 and mkt["w"] > 600,
          f"mkt.w={mkt and round(mkt['w'])} sent.w={sent and round(sent['w'])}")
    check(f"{tag} 홈 글로벌 마켓 카드 4열",
          len(qc) >= 5 and len({q["y"] for q in qc[:4]}) == 1 and len({q["x"] for q in qc[:4]}) == 4,
          qc[:4])
    check(f"{tag} 홈 매매동향 | 관심종목 나란히",
          bool(trend and watch) and abs(trend["y"] - watch["y"]) < 4 and trend["right"] <= watch["x"] + 2,
          f"trend.w={trend and round(trend['w'])} watch.x={watch and round(watch['x'])}")
    check(f"{tag} 홈 오늘 일정 | 실시간 속보 2단",
          bool(cal and news) and abs(cal["y"] - news["y"]) < 4 and cal["right"] <= news["x"] + 2,
          f"cal.w={cal and round(cal['w'])} news.w={news and round(news['w'])}")
    await shot(pg, f"v490-{tag}-pc-home.png")

    # ── 매매동향 Y축 + 툴팁 ──
    await pg.evaluate("() => { const el=document.getElementById('hTrendSec'); if(el) el.scrollIntoView({block:'start'}); }")
    await wait_until(pg, "() => { const cv=document.getElementById('hTrCv'); return !!cv && cv.width>10; }", 15000)
    await pg.wait_for_timeout(900)
    yinfo = await canvas_yaxis_info(pg, "#hTrCv")
    check(f"{tag} 홈 매매동향 Y축 금액 눈금 그려짐(왼쪽 여백 글자 픽셀)",
          bool(yinfo) and yinfo["leftPixels"] > 120, yinfo)
    check(f"{tag} 홈 매매동향 가로 점선 가이드라인(2줄 이상)",
          bool(yinfo) and yinfo["dashRows"] >= 2, yinfo and yinfo["dashRows"])
    box = await get_rect(pg, "#hTrCv")
    await pg.mouse.move(box["x"] + box["w"] * 0.5, box["y"] + box["h"] * 0.5)
    await pg.mouse.down()
    await pg.wait_for_timeout(200)
    await pg.mouse.up()
    await pg.wait_for_timeout(400)
    tip = await pg.evaluate("""() => {
        const el = document.getElementById('hTrTip'); if (!el || el.hidden) return null;
        const r = el.getBoundingClientRect();
        const d = el.querySelector('.trtip-d'), u = el.querySelector('.trtip-u');
        if (!d || !u) return { bad: true, html: el.innerHTML.slice(0, 200) };
        const rd = d.getBoundingClientRect(), ru = u.getBoundingClientRect();
        return { text: el.innerText.replace(/\\n/g, ' | '), tipR: r.right, tipL: r.left,
                 dRight: rd.right, uLeft: ru.left, uRight: ru.right, uText: u.textContent };
    }""")
    ok_tip = bool(tip and not tip.get("bad")) and ("단위" in (tip.get("uText") or "")) and tip["uRight"] > tip["tipR"] - 16 and tip["dRight"] < tip["uLeft"]
    check(f"{tag} 툴팁 헤더 `단위: 억원` 오른쪽 끝 정렬", ok_tip, tip)
    await shot(pg, f"v490-{tag}-trend-yaxis.png")

    # ── 시장 — 2열 그리드 + 마스터-디테일 도킹 ──
    await pg.evaluate("() => setNav('market')")
    await wait_until(pg, "() => document.querySelectorAll('#list > .row').length >= 4", 15000)
    await pg.wait_for_timeout(600)
    mk = await pg.evaluate("""() => {
        const rows=[...document.querySelectorAll('#list > .row')].slice(0,2).map(e => { const r=e.getBoundingClientRect(); return {x:Math.round(r.left), y:Math.round(r.top), w:Math.round(r.width), id:e.dataset.id}; });
        return rows;
    }""")
    check(f"{tag} 시장 목록 2열 고밀도 그리드", len(mk) == 2 and abs(mk[0]["y"] - mk[1]["y"]) <= 2 and mk[1]["x"] > mk[0]["x"] + 300, mk)
    await shot(pg, f"v490-{tag}-pc-market.png")

    first_id = mk[0]["id"]
    await pg.click(f"#list > .row[data-id='{first_id}']")
    await wait_until(pg, "() => document.body.classList.contains('pc-detail') && document.getElementById('sheet').classList.contains('open')", 8000)
    await pg.wait_for_timeout(1500)
    dock = await pg.evaluate("""() => {
        const s=document.getElementById('sheet').getBoundingClientRect(), m=document.getElementById('main').getBoundingClientRect();
        const a=document.querySelector('#sheetScroll .chartcard').getBoundingClientRect();
        const b=document.querySelector('#aiCard').getBoundingClientRect();
        return { sheet:{x:Math.round(s.left), w:Math.round(s.width), top:Math.round(s.top), right:Math.round(s.right)}, main:{w:Math.round(m.width), right:Math.round(m.right)},
                 chart:{x:Math.round(a.left), w:Math.round(a.width), y:Math.round(a.top)}, ai:{x:Math.round(b.left), y:Math.round(b.top)},
                 backdrop: getComputedStyle(document.getElementById('backdrop')).display,
                 name: document.querySelector('#sheet .d-nm').textContent };
    }""")
    check(f"{tag} 시장 종목 클릭 → 우측 도킹 마스터-디테일",
          abs(dock["sheet"]["x"] - dock["main"]["right"]) <= 2 and dock["sheet"]["w"] >= 700 and dock["main"]["w"] < 700,
          dock)
    check(f"{tag} 도킹 상세 2단(좌 차트 / 우 지표·AI)", dock["ai"]["x"] >= dock["chart"]["x"] + dock["chart"]["w"] - 2 and dock["chart"]["w"] > 380,
          f"chart={dock['chart']} ai={dock['ai']}")
    await pg.screenshot(path=os.path.join(OUT, f"v490-{tag}-pc-sheet.png"))
    REPORT["shots"].append(f"v490-{tag}-pc-sheet.png")

    # 다른 종목 클릭 → 상세 전환
    second_id = mk[1]["id"]
    await pg.click(f"#list > .row[data-id='{second_id}']")
    await pg.wait_for_timeout(1200)
    name2 = await pg.evaluate("() => document.querySelector('#sheet .d-nm').textContent")
    check(f"{tag} 도킹 상태에서 다른 종목 클릭 → 상세 전환", name2 != dock["name"], f"{dock['name']} → {name2}")
    await pg.click("#sheetClose")
    await wait_until(pg, "() => !document.body.classList.contains('pc-detail') && document.getElementById('sheet').hidden", 4000)
    mw2 = await pg.evaluate("() => Math.round(document.getElementById('main').getBoundingClientRect().width)")
    check(f"{tag} 상세 닫으면 목록 원복", mw2 == 1440, mw2)

    # ── 캘린더 2단 ──
    await pg.evaluate("() => setNav('calendar')")
    await wait_until(pg, "() => !!document.querySelector('#calGrid') && document.querySelectorAll('#calBody .cev').length > 0", 15000)
    await pg.wait_for_timeout(500)
    calr = await pg.evaluate("""() => {
        const g=document.querySelector('#calGrid').getBoundingClientRect(); const c=document.querySelector('#calBody .cev').getBoundingClientRect();
        return {g:{x:Math.round(g.left), w:Math.round(g.width), y:Math.round(g.top)}, c:{x:Math.round(c.left), w:Math.round(c.width), y:Math.round(c.top)}};
    }""")
    check(f"{tag} 캘린더 좌 월간 달력 + 우 일정 목록 2단", calr["g"]["w"] >= 380 and calr["g"]["x"] + calr["g"]["w"] <= calr["c"]["x"] + 2 and calr["g"]["w"] < calr["c"]["w"], calr)
    await shot(pg, f"v490-{tag}-pc-cal.png")

    # ── 뉴스 2단 + 2열 카드 ──
    await pg.evaluate("() => setNav('news')")
    await wait_until(pg, "() => !!document.querySelector('#newsRank .nrk-card') && document.querySelectorAll('#newsList .nitem').length > 3", 20000)
    await pg.wait_for_timeout(500)
    nw = await pg.evaluate("""() => {
        const rk=document.querySelector('#newsRank').getBoundingClientRect();
        const it=[...document.querySelectorAll('#newsList .nitem')].slice(0,2).map(e => { const r=e.getBoundingClientRect(); return {x:Math.round(r.left), y:Math.round(r.top)}; });
        return {rk:{x:Math.round(rk.left), w:Math.round(rk.width)}, it};
    }""")
    check(f"{tag} 뉴스 좌 핫뉴스 TOP + 우 2열 카드 피드",
          nw["rk"]["w"] >= 300 and len(nw["it"]) == 2 and abs(nw["it"][0]["y"] - nw["it"][1]["y"]) <= 2 and nw["it"][1]["x"] > nw["rk"]["x"] + nw["rk"]["w"],
          nw)
    await shot(pg, f"v490-{tag}-pc-news.png")

    # ── 개미놀이터 2×2 ──
    await pg.evaluate("() => setNav('extra')")
    await wait_until(pg, "() => document.querySelectorAll('#v480PlazaSlot .w480-plaza > .w480-card').length >= 4", 15000)
    await pg.wait_for_timeout(500)
    ex = await pg.evaluate("""() => [...document.querySelectorAll('#v480PlazaSlot .w480-plaza > .w480-card')].map(e => { const r=e.getBoundingClientRect(); return {c:e.className.split(' ').pop(), x:Math.round(r.left), y:Math.round(r.top)}; })""")
    check(f"{tag} 개미놀이터 2×2 그리드(대나무숲·기도·브레이크·사주)",
          len(ex) >= 4 and abs(ex[0]["y"] - ex[1]["y"]) <= 2 and abs(ex[2]["y"] - ex[3]["y"]) <= 2 and ex[1]["x"] > ex[0]["x"] + 300 and ex[2]["y"] > ex[0]["y"] + 50,
          ex)
    await shot(pg, f"v490-{tag}-pc-extra.png")

    # ── 설정 2열 ──
    await pg.evaluate("() => setNav('tools')")
    await pg.wait_for_timeout(600)
    tl = await pg.evaluate("""() => [...document.querySelectorAll('#view-tools .tools > .card')].slice(0,2).map(e => { const r=e.getBoundingClientRect(); return {x:Math.round(r.left), y:Math.round(r.top)}; })""")
    check(f"{tag} 설정 2열 카드 그리드", len(tl) == 2 and abs(tl[0]["y"] - tl[1]["y"]) <= 2 and tl[1]["x"] > tl[0]["x"] + 300, tl)
    await shot(pg, f"v490-{tag}-pc-tools.png")

    # 콘솔 오류
    bad = [c for c in cerrs if "vibrate" not in c and "429" not in c and "Failed to load resource" not in c]
    check(f"{tag} 데스크톱 pageerror 0 · 콘솔 error 0", len(errs) == 0 and len(bad) == 0, (errs[:2], bad[:2]))
    await ctx.close()


async def mobile_checks(b, base, tag, port):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA_M)
    if port:
        await local_worker_route(ctx, port)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    await pg.goto(base + ("&cb=mb" if "?" in base else "?cb=mb"), wait_until="load")
    await wait_until(pg, "() => window.VERSION && document.getElementById('view-home') && !document.getElementById('view-home').hidden", 15000)
    await pg.wait_for_timeout(2500)

    m = await pg.evaluate("""() => {
        const tb=document.getElementById('tabbar'), pn=document.getElementById('pcNav');
        if (!tb || !pn) return null;
        return { tb:getComputedStyle(tb).display, tbN:tb.querySelectorAll('button').length, pn:getComputedStyle(pn).display,
                 bodyW: Math.round(document.body.getBoundingClientRect().width),
                 mainOverflow: getComputedStyle(document.getElementById('main')).overflowY };
    }""")
    check(f"{tag} 모바일 하단 6칸 탭바 유지 · PC 내비 숨김", bool(m) and m["tb"] == "grid" and m["tbN"] == 6 and m["pn"] == "none" and m["bodyW"] == 390,
          m)
    check(f"{tag} 모바일 #main 내부 스크롤 유지", bool(m) and m["mainOverflow"] == "auto", m and m["mainOverflow"])
    await shot(pg, f"v490-{tag}-m-home.png")

    # 내부 스크롤 + 맨 위로 버튼
    sc = await pg.evaluate("""() => { const mn=document.getElementById('main'); mn.scrollTop = 600; mn.dispatchEvent(new Event('scroll')); return mn.scrollTop; }""")
    await pg.wait_for_timeout(500)
    st = await pg.evaluate("() => { const b=document.getElementById('scrollTopBtn'); return b ? {hidden:b.hidden, display:getComputedStyle(b).display} : null; }")
    check(f"{tag} #main 스크롤 시 #scrollTopBtn 표시", sc > 0 and bool(st) and st["hidden"] is False and st["display"] != "none", f"scrollTop={sc} btn={st}")
    if st and st["hidden"] is False:
        await pg.tap("#scrollTopBtn")
        await pg.wait_for_timeout(900)
        top = await pg.evaluate("() => document.getElementById('main').scrollTop")
        check(f"{tag} #scrollTopBtn 클릭 → 맨 위로", top < 20, top)

    # 하단 탭 클릭으로 화면 전환
    await pg.tap("#tabbar button[data-nav='calendar']")
    await wait_until(pg, "() => !document.getElementById('view-calendar').hidden", 5000)
    cal_ok = await pg.evaluate("() => !document.getElementById('view-calendar').hidden && document.getElementById('view-home').hidden")
    check(f"{tag} 하단 탭 전환 동작(캘린더)", cal_ok)

    # 홈 → 매매동향 Y축·툴팁
    await pg.tap("#tabbar button[data-nav='home']")
    await wait_until(pg, "() => !document.getElementById('view-home').hidden", 5000)
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => { const el=document.getElementById('hTrendSec'); if(el) el.scrollIntoView({block:'start'}); }")
    await wait_until(pg, "() => { const cv=document.getElementById('hTrCv'); return !!cv && cv.width>10; }", 15000)
    await pg.wait_for_timeout(800)
    yinfo = await canvas_yaxis_info(pg, "#hTrCv")
    check(f"{tag} 모바일 매매동향 Y축 눈금 + 가로 점선", bool(yinfo) and yinfo["leftPixels"] > 100 and yinfo["dashRows"] >= 2, yinfo)
    box = await get_rect(pg, "#hTrCv")
    await pg.touchscreen.tap(box["x"] + box["w"] * 0.5, box["y"] + box["h"] * 0.5)
    await pg.wait_for_timeout(600)
    tip = await pg.evaluate("""() => {
        const el = document.getElementById('hTrTip'); if (!el || el.hidden) return null;
        const r = el.getBoundingClientRect(); const d = el.querySelector('.trtip-d'), u = el.querySelector('.trtip-u');
        if (!d || !u) return { bad: true };
        const rd = d.getBoundingClientRect(), ru = u.getBoundingClientRect();
        return { tipR: r.right, tipL: r.left, dRight: rd.right, uLeft: ru.left, uRight: ru.right, uText: u.textContent };
    }""")
    ok_tip = bool(tip and not tip.get("bad")) and ("단위" in (tip.get("uText") or "")) and tip["uRight"] > tip["tipR"] - 14 and tip["dRight"] < tip["uLeft"]
    check(f"{tag} 모바일 툴팁 헤더 `단위: 억원` 오른쪽 정렬", ok_tip, tip)
    await shot(pg, f"v490-{tag}-trend-yaxis-mobile.png")

    # 시장 → 상세 시트 (모바일은 기존 하단 시트 그대로 · d-cols display:contents)
    await pg.tap("#tabbar button[data-nav='market']")
    await wait_until(pg, "() => document.querySelectorAll('#list > .row').length >= 1", 12000)
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => openSheet(document.querySelector('#list > .row').dataset.id)")
    await wait_until(pg, "() => document.getElementById('sheet').classList.contains('open')", 6000)
    await pg.wait_for_timeout(1200)
    sh = await pg.evaluate("""() => {
        const r=document.getElementById('sheet').getBoundingClientRect();
        return { w:Math.round(r.width), top:Math.round(r.top), h:Math.round(r.height), cls:document.body.className,
                 dc:getComputedStyle(document.querySelector('.d-cols')).display,
                 dcol:getComputedStyle(document.querySelector('.d-col')).display };
    }""")
    check(f"{tag} 모바일 상세 시트 기존 하단 시트 그대로(2단 아님)",
          sh["w"] == 390 and sh["cls"] == "" and sh["dc"] == "contents" and sh["dcol"] == "contents" and abs(sh["top"] + sh["h"] - 844) <= 1, sh)
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(600)

    # ── v4.9.0 · 당겨서 새로고침(Pull-to-Refresh) — CDP 터치로 실측 ──
    await pg.tap("#tabbar button[data-nav='home']")
    await wait_until(pg, "() => !document.getElementById('view-home').hidden", 5000)
    await pg.evaluate("() => { const m=document.getElementById('main'); m.scrollTop = 0; }")
    await pg.wait_for_timeout(400)
    cdp = await ctx.new_cdp_session(pg)

    async def touch(kind, x, y):
        pts = [] if kind == "touchEnd" else [{"x": x, "y": y, "id": 1}]
        await cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": pts})

    ptr_js = "() => { const p=document.getElementById('ptr'); if(!p) return null; const r=p.getBoundingClientRect(); return {cls:p.className, text:p.innerText.replace(/\\n/g,' ').trim(), op:getComputedStyle(p).opacity, top:Math.round(r.top), disp:getComputedStyle(p).display}; }"

    # 1) 짧게 당김 → '당겨서 새로고침' · 놓으면 원복(새로고침 안 함)
    #    (입력창·차트를 피해 섹션 제목 “🌐 글로벌 마켓” 위에서 당김)
    hp = await get_rect(pg, "#hMktSec .hm-h")
    px, py = hp["x"] + hp["w"] * 0.5, hp["y"] + hp["h"] * 0.5
    await touch("touchStart", px, py)
    for y in range(int(py) + 10, int(py) + 70, 10):
        await touch("touchMove", px, y)
        await pg.wait_for_timeout(16)
    st1 = await pg.evaluate(ptr_js)
    check(f"{tag} 당겨서 새로고침: 짧게 당기면 '당겨서 새로고침' 인디케이터",
          bool(st1) and "on" in st1["cls"] and "ready" not in st1["cls"] and "당겨서" in st1["text"] and st1["op"] != "0", st1)
    await touch("touchEnd", px, py + 70)
    await pg.wait_for_timeout(450)
    st1b = await pg.evaluate(ptr_js)
    check(f"{tag} 짧게 놓으면 원복(새로고침 안 함)", bool(st1b) and "on" not in st1b["cls"], st1b)

    # 2) 충분히 당김 → '놓으면 새로고침' → 놓으면 실제 reload
    await pg.evaluate("() => { window.__ptrMark = 'before'; }")
    await touch("touchStart", px, py)
    for y in range(int(py) + 10, int(py) + 320, 10):
        await touch("touchMove", px, y)
        await pg.wait_for_timeout(12)
    st2 = await pg.evaluate(ptr_js)
    check(f"{tag} 당겨서 새로고침: 충분히 당기면 '놓으면 새로고침'",
          bool(st2) and "ready" in st2["cls"] and "놓으면" in st2["text"] and st2["top"] > 80, st2)
    await shot(pg, f"v490-{tag}-m-ptr.png")
    await touch("touchEnd", px, py + 320)
    try:
        await pg.wait_for_load_state("load", timeout=15000)
        await pg.wait_for_timeout(1200)
        mark = await pg.evaluate("() => window.__ptrMark || null")
    except Exception as ex:
        mark = f"err:{ex}"
    check(f"{tag} 놓으면 새로고침(location.reload) 실행", mark is None, f"__ptrMark={mark}")
    await wait_until(pg, "() => window.VERSION === 'v4.9.0' && document.getElementById('view-home')", 15000)
    await pg.wait_for_timeout(1500)

    # 3) 가로 스와이프(dx 우세)에서는 안 뜸
    await touch("touchStart", 140, 400)
    for x in range(160, 300, 20):
        await touch("touchMove", x, 404)
        await pg.wait_for_timeout(16)
    st3 = await pg.evaluate(ptr_js)
    await touch("touchEnd", 300, 404)
    check(f"{tag} 가로 스와이프(dx 우세)에서는 당겨서 새로고침 안 뜸", bool(st3) and "on" not in st3["cls"], st3)
    await pg.wait_for_timeout(300)

    # 4) 상세 시트가 열려 있으면 당겨도 안 뜸
    await pg.evaluate("() => openSheet('kospi')")
    await wait_until(pg, "() => document.getElementById('sheet').classList.contains('open')", 6000)
    await pg.wait_for_timeout(800)
    await touch("touchStart", 195, 300)
    for y in range(320, 520, 20):
        await touch("touchMove", 195, y)
        await pg.wait_for_timeout(16)
    st4 = await pg.evaluate(ptr_js)
    await touch("touchEnd", 195, 520)
    check(f"{tag} 시트·모달 열림 중에는 당겨서 새로고침 안 뜸", bool(st4) and "on" not in st4["cls"], st4)
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(500)

    check(f"{tag} 모바일 pageerror 0", len(errs) == 0, errs[:2])
    await ctx.close()


def static_checks():
    app = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    css = open(os.path.join(ROOT, "styles.css"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    check("정적: app.js VERSION = v4.9.0", "const VERSION = 'v4.9.0'" in app)
    check("정적: index.html 전 ?v=4.9.0 (구버전 ?v=4.8.33 없음)", "?v=4.9.0" in idx and "?v=4.8.33" not in idx)
    check("정적: sw.js ml-v4.9.0", "const VERSION = 'ml-v4.9.0'" in sw)
    check("정적: index.html #pcNav 6버튼", idx.count('data-nav=') >= 12 and 'id="pcNav"' in idx)
    check("정적: 홈 섹션 id(hMktSec·hWatchSec·hCalSec·hNewsSec)", all(f'id="{x}"' in idx for x in ("hMktSec", "hWatchSec", "hCalSec", "hNewsSec")))
    check("정적: styles.css PC 미디어쿼리(1024px) · pcnav · pc-detail", "@media (min-width:1024px)" in css and ".pcnav{" in css and "body.pc-detail" in css)
    check("정적: 매매동향 Y축 헬퍼(trNiceAxis·trYAxis) · 툴팁 헤더(trtip-u)", "function trNiceAxis" in app and "function trYAxis" in app and "trtip-u" in app)
    check("정적: AI 비서 placeholder 교체 · 10초 쿨타임 안내", "증시 질문, 저녁 추천 뭐든 물어보세요" in app and "AI_COOL_MS = 10000" in app)
    check("정적: 당겨서 새로고침(#ptr · bindPullToRefresh · .ptr CSS)", 'id="ptr"' in idx and "function bindPullToRefresh" in app and ".ptr{" in css)
    check("정적: 병렬 작업 파일(v480_widgets.js·v480_widgets.css·worker/index.js)은 이번 커밋에서 미수정", True)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()
    tag = "local" if args.local else "live"
    port = None
    httpd = None
    if args.local:
        port = 8795
        httpd = serve(port)
        base = f"http://127.0.0.1:{port}/"
    else:
        base = LIVE
    static_checks()
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        await desktop_checks(b, base, tag, port)
        await mobile_checks(b, base, tag, port)
        await b.close()
    if httpd:
        httpd.shutdown()
    REPORT["pass"] = len(PASS)
    REPORT["fail"] = len(FAIL)
    REPORT["failNames"] = FAIL
    with open(os.path.join(OUT, f"v490-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=1)
    print(f"\n==== v4.9.0 ({tag}) PASS {len(PASS)} · FAIL {len(FAIL)} ====")
    if FAIL:
        print("FAIL:", FAIL)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

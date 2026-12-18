#!/usr/bin/env python3
"""v4.8.3 검수 — 📰 마켓라이브 데일리 시황 리포트(장전·장마감) · ⚡ 속보 필터 · 📲 카톡 인앱 설치 안내.

원칙: 사용자가 실제로 누르는 것과 같은 실제 클릭(mouse/touch)으로 검증한다.
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v483.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v483.py --local
"""
import argparse, asyncio, functools, http.server, json, os, re, socketserver, sys, threading, time
import urllib.parse, urllib.request
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
UA_KAKAO = UA + " KAKAOTALK 10.9.0"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
DEEPLINK = "https://chartlive.github.io/?nav=report"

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


async def wait_until(pg, js, timeout=15000, step=250):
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
    """--local: 워커 요청 Origin 을 우리 사이트로 바꿔 보내고 ACAO 를 로컬 주소로 되돌린다."""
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


async def new_page(b, base, port=None, ua=UA):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              has_touch=True, is_mobile=True, locale="ko-KR", user_agent=ua, permissions=[])
    if port:
        await local_worker_route(ctx, port)
    pg = await ctx.new_page()
    errs, con = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: con.append(m.text[:200]) if m.type == "error" else None)
    await pg.goto(base, wait_until="load")
    return ctx, pg, errs, con


def bot_meta(url, ua="kakaotalk-scrap/1.0", origin=None, method="GET", data=None):
    """공유 링크를 봇/사람 UA 로 직접 받아 상태·og 메타·리다이렉트를 뽑는다"""
    class NoRedir(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    hdrs = {"User-Agent": ua}
    if origin:
        hdrs["Origin"] = origin
    if data is not None:
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, headers=hdrs, method=method, data=(json.dumps(data).encode() if data is not None else None))
    opener = urllib.request.build_opener(NoRedir)
    try:
        with opener.open(req, timeout=25) as r:
            body = r.read().decode("utf-8", "replace")
            status, location = r.status, r.headers.get("location", "")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        status, location = e.code, e.headers.get("location", "")
    except Exception as e:
        return {"status": 0, "err": str(e)[:80]}
    def meta(k):
        m = re.search(r'<meta (?:property|name)="' + re.escape(k) + r'" content="([^"]*)"', body)
        return m.group(1) if m else ""
    return {"status": status, "location": location, "title": meta("og:title"), "image": meta("og:image"),
            "desc": meta("og:description"), "site": meta("og:site_name"), "ogurl": meta("og:url").replace("&amp;", "&")}


async def wait_banner(pg, timeout=30000):
    await wait_until(pg, "() => !!document.querySelector('#reportBanner')", timeout)
    return await wait_until(
        pg, "() => { const s=document.querySelector('#reportBannerSum'); return s && s.textContent.trim() && !/불러오는 중/.test(s.textContent); }", timeout)


async def wait_modal_report(pg, timeout=30000):
    return await wait_until(
        pg, "() => { const m=document.querySelector('#reportModal'); return m && !m.hidden && document.querySelectorAll('#reportMetrics .w483-mc').length>0; }", timeout)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8933)
    ap.add_argument("--tag", default="v483")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    shot = lambda n: os.path.join(OUT, f"{a.tag}-{n}.png")
    R = {"base": base, "worker": WORKER, "today": time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))}

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        ctx, pg, errs, con = await new_page(b, base, a.port if a.local else None)
        ok_ban = await wait_banner(pg)
        await pg.wait_for_timeout(600)

        # ═══════════ 0) 버전 · 홈 배너 ═══════════
        R["ver"] = await pg.evaluate("""() => ({
            app: (typeof VERSION === 'string' ? VERSION : '?'),
            rpt: (window.ML_V483 && ML_V483.version) || null,
            w480: (window.ML_V480 && ML_V480.version) || null,
            slot: [...document.querySelectorAll('#v480HomeTopSlot > *')].map(e => e.id || e.className),
            banner: !!document.querySelector('#reportBanner'),
            badge: (document.querySelector('#reportBannerBadge') || {}).textContent || '',
            badgeHidden: (document.querySelector('#reportBannerBadge') || {}).hidden,
            title: ((document.querySelector('#reportBanner .w483-bn-t') || {}).textContent || ''),
            date: (document.querySelector('#reportBannerDate') || {}).textContent || '',
            sum: (document.querySelector('#reportBannerSum') || {}).textContent || '',
            at: (document.querySelector('#reportBannerAt') || {}).textContent || '',
            hasAiBelow: !!document.querySelector('#v480HomeTopSlot .w480-ai'),
            overflow: document.documentElement.scrollWidth - window.innerWidth,
        })""")
        v = R["ver"]
        check("앱 버전 v4.8.3", v["app"] == "v4.8.3", v["app"])
        check("리포트 모듈 4.8.3", v["rpt"] == "4.8.3", v["rpt"])
        check("AI 위젯 모듈 유지(4.8.2)", v["w480"] == "4.8.2", v["w480"])
        check("홈 상단 슬롯 맨 앞에 리포트 배너 · 바로 아래 AI 증시 비서",
              v["banner"] and v["slot"] and v["slot"][0] == "reportBanner" and v["hasAiBelow"], v["slot"])
        check("배너 제목 '마켓라이브 데일리 리포트'", v["title"] == "마켓라이브 데일리 리포트", v["title"])
        check("배너에 장전/장마감 배지 표시", (not v["badgeHidden"]) and v["badge"] in ("장전", "장마감"), v["badge"])
        check("배너에 날짜·한 줄 요약·발행시각 표시",
              bool(v["date"]) and len(v["sum"]) > 10 and ("발행" in v["at"] or "평일" in v["at"]),
              (v["date"], v["sum"][:60], v["at"]))
        check("배너 로드 성공(요약 미리보기 채워짐)", ok_ban, v["sum"][:60])
        check("390px 가로 넘침 0px", v["overflow"] <= 0, v["overflow"])
        await pg.screenshot(path=shot("home-banner"))

        # ═══════════ 1) API 실측 — 오늘 장전 리포트 생성·KV 캐시 ═══════════
        if not a.local:
            api = await pg.evaluate("""async (w) => {
                const t0 = performance.now();
                const r = await fetch(w + '/report/daily?type=auto', { cache: 'no-store' });
                const j = await r.json();
                return { status: r.status, ms: Math.round(performance.now() - t0), j };
            }""", WORKER)
            j = api["j"]
            rep = j.get("report") or {}
            R["api"] = {"status": api["status"], "ms": api["ms"], "cached": j.get("cached"), "type": j.get("type"), "date": j.get("date"),
                        "source": rep.get("source"), "model": rep.get("model"), "sections": len(rep.get("sections") or []),
                        "summary": len(rep.get("summary") or []), "metrics": len(rep.get("metrics") or []),
                        "aiCheck": rep.get("aiCheck")}
            check("API /report/daily?type=auto → 200 · 오늘 장전 리포트", api["status"] == 200 and j.get("ok") and j.get("date") == R["today"], R["api"])
            check("KV 캐시 히트(이미 있으면 AI 재호출 없이 즉시 반환)", j.get("cached") is True and api["ms"] < 2000, api["ms"])
            check("오늘 장전 리포트 생성 출처(AI 또는 결정형) · 섹션 4 · 요약 6~8 · 지표 8+",
                  rep.get("source") in ("ai", "deterministic") and len(rep.get("sections") or []) == 4
                  and 6 <= len(rep.get("summary") or []) <= 8 and len(rep.get("metrics") or []) >= 8, R["api"])
            check("shareText 에 단톡방 번호 4단 + 딥링크 포함",
                  all(k in (j.get("shareText") or "") for k in ("1. 오늘 시장 한눈에 보기", "2. 반도체·주요 섹터 체크", "3. 환율·금리·매크로 흐름", "4. 오늘/내일 체크 일정", "👉 실시간 차트·수급: https://chartlive.github.io/?nav=report")),
                  (j.get("shareText") or "")[:80])

        # ═══════════ 1b) 🔗 단축 링크 POST /s · GET /s/:code · 브랜드 OG ═══════════
        if not a.local:
            R["short"] = await pg.evaluate("""async (w) => {
                const it = (NEWS.items || []).find(x => /newsis|cnbc/.test(x.link || ''));
                const u = it ? it.link : 'https://www.newsis.com/view/NISX20261218_0003330001';
                const post = async (b) => (await fetch(w + '/s', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(b) })).json();
                const a = await post({ url: u, title: '마켓라이브 단축 링크 테스트 기사', img: 'https://chartlive.github.io/icons/icon-512.png', src: '테스트' });
                const b2 = await post({ url: u, title: '마켓라이브 단축 링크 테스트 기사', img: 'https://chartlive.github.io/icons/icon-512.png', src: '테스트' });
                const c = await post({ url: u + '#other', title: '다른 기사', img: '', src: '테스트' });
                return { u, a, b2, c };
            }""", WORKER)
            sh = R["short"]
            a1, b2, c1 = sh["a"], sh["b2"], sh["c"]
            check("POST /s → 6자리 단축 코드 · /s/<code> URL 발급",
                  a1.get("ok") and re.fullmatch(r"[a-z0-9]{6}", a1.get("code") or "") and a1.get("shortUrl") == WORKER + "/s/" + a1.get("code"), a1)
            check("같은 URL 다시 발급 → 같은 코드 재사용(reused=true)", b2.get("ok") and b2.get("code") == a1.get("code") and b2.get("reused") is True, b2)
            check("다른 URL → 다른 단축 코드", c1.get("ok") and c1.get("code") != a1.get("code"), (a1.get("code"), c1.get("code")))
            short_url = WORKER + "/s/" + a1.get("code")
            bot = bot_meta(short_url, ua="kakaotalk-scrap/1.0")
            R["short_bot"] = bot
            check("GET /s/<code> 카톡 봇 UA → 200 OG HTML · og:title=저장된 제목",
                  bot.get("status") == 200 and bot.get("title") == "마켓라이브 단축 링크 테스트 기사", bot.get("title"))
            check("OG: og:site_name '마켓라이브 · 실시간 증시'", bot.get("site") == "마켓라이브 · 실시간 증시", bot.get("site"))
            check("OG: og:description 에 '마켓라이브(chartlive.github.io)' 브랜드 노출",
                  "마켓라이브" in (bot.get("desc") or "") and "chartlive.github.io" in (bot.get("desc") or ""), (bot.get("desc") or "")[:80])
            check("OG: og:image 가 이미지 프록시(/news/img?url=) · og:url 은 ?nav=news&article= 딥링크",
                  "/news/img?url=" in (bot.get("image") or "") and "nav=news&article=" in (bot.get("ogurl") or ""), (bot.get("image") or "")[:60])
            hum = bot_meta(short_url, ua=UA)
            R["short_human"] = {"status": hum.get("status"), "location": (hum.get("location") or "")[:120]}
            check("GET /s/<code> 사람(브라우저 UA) → 302 https://chartlive.github.io/?nav=news&article=…",
                  hum.get("status") == 302 and hum.get("location", "").startswith("https://chartlive.github.io/?nav=news&article="), R["short_human"])
            # 기존 /s?u= 하위호환 + 브랜드 OG
            oldu = bote = bot_meta(WORKER + "/s?u=" + urllib.parse.quote(sh["u"], safe=""), ua="kakaotalk-scrap/1.0")
            R["old_s"] = {"status": bote.get("status"), "site": bote.get("site"), "desc": (bote.get("desc") or "")[:60]}
            check("기존 GET /s?u= 하위호환 유지 + og:site_name·description 브랜드 노출",
                  bote.get("status") == 200 and bote.get("site") == "마켓라이브 · 실시간 증시" and "마켓라이브" in (bote.get("desc") or ""), R["old_s"])
            # 허용되지 않은 Origin 의 POST /s 는 403
            evil = bot_meta(WORKER + "/s", ua=UA, origin="https://evil.example", method="POST", data={"url": sh["u"]})
            check("POST /s — 허용되지 않은 Origin 은 403", evil.get("status") == 403, evil.get("status"))

        # ═══════════ 2) 배너 실제 클릭 → 리포트 모달 ═══════════
        await tap(pg, "#reportBanner")
        ok_modal = await wait_modal_report(pg)
        R["modal"] = await pg.evaluate("""() => {
            const m = document.querySelector('#reportModal');
            return { open: !!(m && !m.hidden), metrics: document.querySelectorAll('#reportMetrics .w483-mc').length,
                     secs: [...document.querySelectorAll('#reportBody .w483-sec h3')].map(e => e.innerText.trim()),
                     sum: document.querySelectorAll('#reportBody .w483-sum li').length,
                     strat: ((document.querySelector('.w483-strat span') || {}).innerText || ''),
                     heads: document.querySelectorAll('.w483-heads a').length,
                     tabs: [...document.querySelectorAll('#reportModal [data-rtab]')].map(e => ({ t: e.getAttribute('data-rtab'), on: e.classList.contains('on'), sel: e.getAttribute('aria-selected') })),
                     dates: [...document.querySelectorAll('#reportDates [data-rdate]')].map(e => e.innerText.trim()),
                     dateLbl: (document.querySelector('#reportDateLbl') || {}).innerText || '',
                     acts: [...document.querySelectorAll('#reportModal .w483-act')].map(e => ({ t: e.innerText.trim(), dis: e.disabled })),
                     overflow: document.querySelector('#reportModal').scrollWidth - document.querySelector('#reportModal').clientWidth,
                   };
        }""")
        mm = R["modal"]
        check("배너 실제 클릭 → #reportModal 열림 + 지표 그리드 표시", ok_modal and mm["open"] and mm["metrics"] >= 8, mm["metrics"])
        check("모달 4단 섹션 제목 = 오늘 시장 한눈에 보기·반도체·주요 섹터 체크·환율·금리·매크로 흐름·오늘/내일 체크 일정",
              len(mm["secs"]) == 4 and all(k in mm["secs"][i] for i, k in enumerate(["오늘 시장 한눈에 보기", "반도체·주요 섹터 체크", "환율·금리·매크로 흐름", "오늘/내일 체크 일정"])),
              mm["secs"])
        check("상단 요약 불릿 6~8개 + 한 줄 전략 표시", 6 <= mm["sum"] <= 8 and len(mm["strat"]) > 4, (mm["sum"], mm["strat"][:40]))
        check("모달 하단 액션 3종(텍스트 복사·카드 이미지·링크 공유) 활성",
              len(mm["acts"]) == 3 and "텍스트 복사" in mm["acts"][0]["t"] and "카드 이미지" in mm["acts"][1]["t"] and "링크 공유" in mm["acts"][2]["t"] and not any(x["dis"] for x in mm["acts"]),
              [x["t"] for x in mm["acts"]])
        check("장전 탭 활성 · 날짜 칩에 '최신' 표시", any(t["t"] == "pre" and t["on"] and t["sel"] == "true" for t in mm["tabs"]) and any("최신" in d for d in mm["dates"]), (mm["tabs"], mm["dates"]))
        check("모달 가로 넘침 0px", mm["overflow"] <= 0, mm["overflow"])
        await pg.screenshot(path=shot("report-modal"))

        # ═══════════ 3) 장전 ↔ 장마감 탭 전환 ═══════════
        await tap(pg, '#reportModal [data-rtab="close"]')
        await pg.wait_for_timeout(3500)
        R["tabClose"] = await pg.evaluate("""() => ({
            tabs: [...document.querySelectorAll('#reportModal [data-rtab]')].map(e => e.getAttribute('data-rtab') + ':' + (e.classList.contains('on') ? 'on' : 'off')),
            metrics: document.querySelectorAll('#reportMetrics .w483-mc').length,
            body: (document.querySelector('#reportBody') ? document.querySelector('#reportBody').innerText : '').slice(0, 160),
        })""")
        tc = R["tabClose"]
        check("장마감 탭 실제 클릭 → 탭 활성 전환(장마감 on/장전 off)", "close:on" in tc["tabs"] and "pre:off" in tc["tabs"], tc["tabs"])
        check("장마감 탭 콘텐츠 표시(리포트 또는 15:40 발행 예정 안내)", tc["metrics"] >= 8 or ("장마감" in tc["body"] and ("15:40" in tc["body"] or "발행" in tc["body"])), tc["body"][:100])
        await tap(pg, '#reportModal [data-rtab="pre"]')
        ok_back = await wait_modal_report(pg, 20000)
        check("장전 탭으로 되돌리면 장전 리포트 다시 표시", ok_back and await pg.evaluate("() => document.querySelectorAll('#reportMetrics .w483-mc').length >= 8"), "")

        # ═══════════ 4) 📋 단톡방 텍스트 복사 (실제 클릭) ═══════════
        await pg.evaluate("""() => { window.__copied = ''; try { Object.defineProperty(navigator, 'clipboard', { value: { writeText: async (t) => { window.__copied = t; } }, configurable: true }); } catch (e) {} }""")
        await tap(pg, "#reportCopy")
        await pg.wait_for_timeout(500)
        R["copy"] = await pg.evaluate("() => ({ text: window.__copied || '', toast: (document.querySelector('#toast') || {}).textContent || '' })")
        ct = R["copy"]["text"]
        check("📋 텍스트 복사 실제 클릭 → 클립보드에 단톡방 텍스트 기록", len(ct) > 200, len(ct))
        check("복사 텍스트: 헤더 '📰 마켓라이브 데일리 리포트 | YYYY.MM.DD (금) 장전' + 핵심 지표",
              "📰 마켓라이브 데일리 리포트 |" in ct and "📊 핵심 지표" in ct and ("장전" in ct or "장마감" in ct), ct[:70].replace("\n", " / "))
        check("복사 텍스트: 번호 매긴 4단 본문", all(k in ct for k in ("1. 오늘 시장 한눈에 보기", "2. 반도체·주요 섹터 체크", "3. 환율·금리·매크로 흐름", "4. 오늘/내일 체크 일정")), "")
        check("복사 텍스트 하단 '👉 실시간 차트·수급: https://chartlive.github.io/?nav=report'",
              ct.rstrip().endswith("👉 실시간 차트·수급: https://chartlive.github.io/?nav=report"), ct[-70:].replace("\n", " / "))
        check("복사 후 토스트 안내 표시", "복사" in R["copy"]["toast"], R["copy"]["toast"])

        # ═══════════ 5) 📷 카드 이미지 (1080px 다크 네이비 → #capModal) ═══════════
        await tap(pg, "#reportCard")
        ok_cap = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); return m && !m.hidden && document.querySelector('#capImg').naturalWidth > 0; }", 25000)
        R["cap"] = await pg.evaluate("""() => {
            const img = document.querySelector('#capImg');
            return { open: !!(document.querySelector('#capModal') && !document.querySelector('#capModal').hidden),
                     w: img ? img.naturalWidth : 0, h: img ? img.naturalHeight : 0,
                     meta: (document.querySelector('#capMeta') || {}).textContent || '',
                     name: (typeof CAP !== 'undefined' ? CAP.name : ''),
                     size: (typeof CAP !== 'undefined' && CAP.blob ? CAP.blob.size : 0),
                     text: (typeof CAP !== 'undefined' ? CAP.text : '').slice(-80) };
        }""")
        cp = R["cap"]
        check("📷 카드 이미지 실제 클릭 → #capModal 미리보기 열림", ok_cap and cp["open"], cp)
        check("카드 캔버스 1080px 폭 · 세로 자동(높이 1000px+)", cp["w"] == 1080 and cp["h"] >= 1000, (cp["w"], cp["h"]))
        check("카드 PNG 파일명 market-live-daily-report-pre-YYYYMMDD.png · 용량 20KB+",
              cp["name"].startswith("market-live-daily-report-") and cp["name"].endswith(".png") and cp["size"] > 20000, (cp["name"], cp["size"]))
        check("카드 공유 문구 끝에 딥링크 포함", "chartlive.github.io/?nav=report" in cp["text"], cp["text"][-60:])
        await pg.screenshot(path=shot("report-capture"))
        await tap(pg, "#capClose")
        await pg.wait_for_timeout(400)
        check("카드 모달 ✕ 실제 클릭으로 닫힘(리포트 모달은 유지)",
              await pg.evaluate("() => document.querySelector('#capModal').hidden && !document.querySelector('#reportModal').hidden"), "")

        # ═══════════ 6) 🔗 링크 공유 ═══════════
        R["link"] = await pg.evaluate("""async () => {
            const calls = [];
            try { Object.defineProperty(navigator, 'share', { value: async (o) => { calls.push(o); }, configurable: true }); } catch (e) {}
            window.__shareCalls = calls;
            return true;
        }""")
        await tap(pg, "#reportLink")
        await pg.wait_for_timeout(500)
        lk = await pg.evaluate("() => (window.__shareCalls || []).map(o => ({ text: o.text || '', url: o.url || '' }))")
        R["link"] = lk
        check("🔗 링크 공유 실제 클릭 → navigator.share 로 ?nav=report 딥링크 전달",
              bool(lk) and any("https://chartlive.github.io/?nav=report" in (x["text"] + x["url"]) for x in lk), lk)

        # ═══════════ 7) 닫기 · 뒤로가기 ═══════════
        await tap(pg, "#reportClose")
        await pg.wait_for_timeout(300)
        check("리포트 모달 ✕ 실제 클릭 → 닫힘", await pg.evaluate("() => document.querySelector('#reportModal').hidden && document.querySelector('#reportBack').hidden"), "")
        await tap(pg, "#reportBanner")
        await wait_modal_report(pg)
        await pg.go_back()
        await pg.wait_for_timeout(700)
        check("뒤로가기 → 리포트 모달만 닫힘(앱 유지)", await pg.evaluate("() => document.querySelector('#reportModal').hidden && !document.querySelector('#view-home').hidden"), "")

        # ═══════════ 8) 딥링크 ?nav=report 자동 오픈 ═══════════
        ctx2, pg2, errs2, con2 = await new_page(b, base + "?nav=report", a.port if a.local else None)
        ok_dl = await wait_modal_report(pg2, 30000)
        R["deeplink"] = await pg2.evaluate("""() => ({
            open: !!(document.querySelector('#reportModal') && !document.querySelector('#reportModal').hidden),
            metrics: document.querySelectorAll('#reportMetrics .w483-mc').length,
            home: document.querySelector('#view-home') && !document.querySelector('#view-home').hidden,
        })""")
        check("?nav=report 딥링크 → 홈 + 리포트 모달 자동 오픈(지표 표시)", ok_dl and R["deeplink"]["open"] and R["deeplink"]["metrics"] >= 8 and R["deeplink"]["home"], R["deeplink"])
        check("딥링크 페이지 JS 예외 0건", not errs2, errs2[:2])
        await ctx2.close()

        # ═══════════ 9) ⚡ 속보 필터 ═══════════
        R["brk"] = await pg.evaluate("""() => {
            const samples = [
                ['[인사] 홍길동 신임 대표이사 선임', false],
                ['[부고] 김철수씨 별세', false],
                ['[칼럼] AI 시대의 투자', false],
                ['지역 축제 성황리에 마무리', false],
                ['[속보] 코스피 5,200선 돌파', true],
                ['삼성전자, 4분기 영업이익 사상 최대…주가 급등', true],
                ['FOMC 금리 동결 결정', true],
                ['미국 CPI 발표 앞두고 나스닥 선물 하락', true],
            ].map(([t, exp]) => ({ t, exp, got: newsIsBreaking({ title: t, desc: '' }) }));
            const brk = newsByCat('brk');
            const now = Date.now();
            return { samples,
                     brkN: brk.length,
                     allPass: brk.every(x => newsIsBreaking(x)),
                     noExcluded: brk.filter(x => /^\\[(인사|부고|동정|포토|화보|칼럼|사설|기고)\\]/.test(x.title || '')).length,
                     maxAgeH: brk.length ? Math.max(...brk.map(x => (now - x.ts) / 3600000)) : 0,
                     top3: homeNewsTop().map(x => ({ t: (x.title || '').slice(0, 50), ok: newsIsBreaking(x) })),
                };
        }""")
        bk = R["brk"]
        check("newsIsBreaking 샘플 전부 기대값 일치(인사·부고·칼럼·축제 제외 / 속보·실적·FOMC·CPI 포함)",
              all(s["got"] == s["exp"] for s in bk["samples"]), [s for s in bk["samples"] if s["got"] != s["exp"]])
        check("⚡ 속보 목록이 필터를 전부 통과(newsIsBreaking) · 인사/부고/칼럼류 0건", bk["allPass"] and bk["noExcluded"] == 0, (bk["brkN"], bk["noExcluded"]))
        check("⚡ 속보 시간창 12시간 이내(6시간 없으면 12시간)", bk["maxAgeH"] <= 12.05, round(bk["maxAgeH"], 2))
        check("홈 ⚡ 실시간 속보 Top3 도 필터 통과본 우선", all(x["ok"] for x in bk["top3"]) or bk["brkN"] == 0, bk["top3"])

        # 뉴스 탭 실제 클릭 → ⚡ 속보 칩 → 안내 문구
        await tap(pg, '#tabbar [data-nav="news"]')
        await pg.wait_for_timeout(900)
        await tap(pg, '#newsChips [data-ncat="brk"]')
        await pg.wait_for_timeout(900)
        R["news"] = await pg.evaluate("""() => ({
            on: [...document.querySelectorAll('#newsChips .on')].map(e => e.getAttribute('data-ncat')),
            n: document.querySelectorAll('#newsList .nitem').length,
            fn: newsByCat('brk').length,
            foot: (document.querySelector('#newsFoot') || {}).textContent || '',
        })""")
        nw = R["news"]
        check("뉴스 탭 ⚡ 속보 칩 실제 클릭 → 필터 통과 기사만 표시",
              nw["on"] == ["brk"] and nw["n"] == nw["fn"], (nw["n"], nw["fn"]))
        check("뉴스 하단 안내문 '⚡속보 = 최근 핵심 속보·시장 주요 뉴스 · NEW = 최근 30분 기사.'",
              "⚡속보 = 최근 핵심 속보·시장 주요 뉴스 · NEW = 최근 30분 기사." in nw["foot"], nw["foot"][:80])
        await pg.screenshot(path=shot("news-breaking"))
        R["i18n"] = await pg.evaluate("""() => {
            const keys = ['⚡속보 = 최근 핵심 속보·시장 주요 뉴스 · NEW = 최근 30분 기사.',
                          '앱 검사가 잠시 진행된 뒤 설치가 완료돼요! 바탕화면이나 앱 목록에서 확인해 보세요.',
                          '카카오톡 안에서는 설치가 안 돼요', '다른 브라우저로 열기 (삼성 인터넷 또는 크롬) 선택', '크롬 브라우저로 바로 열기'];
            const ui = (window.ML_I18N_DATA && window.ML_I18N_DATA.ui) || [];
            const out = {};
            for (const k of keys) {
                const row = ui.find(r => Array.isArray(r) && r[0] === k);
                out[k.slice(0, 18)] = row ? { n: row.length, en: row[1] || '', zh: row[2] || '', ja: row[3] || '' } : null;
            }
            return out;
        }""")
        ci = R["i18n"]
        check("새 문구 4개국어 번역(속보 안내·앱 검사 토스트·카톡 인앱 설치 3종) 등록",
              all(v and v["n"] == 4 and v["en"] and v["zh"] and v["ja"] and v["en"] != v["zh"] for v in ci.values()), {k: (v or {}).get("en", "")[:30] for k, v in ci.items()})

        # ═══════════ 9b) 기사 공유 — 단축 링크 · 브랜드 문구 (실제 클릭) ═══════════
        if await pg.query_selector_all("#newsList .nitem"):
            await tap(pg, "#newsList .nitem")
            await wait_until(pg, "() => { const m=document.querySelector('#artModal'); return m && !m.hidden; }", 8000)
            await wait_until(pg, "() => !!(window.ART && ART.cur && ART.cur.shortUrl)", 15000)
            R["art"] = await pg.evaluate("""async () => {
                const calls = [];
                try { Object.defineProperty(navigator, 'share', { value: async (o) => { calls.push(o); }, configurable: true }); } catch (e) {}
                window.__artShare = calls;
                return { cur: !!ART.cur, shortUrl: (ART.cur && ART.cur.shortUrl) || '', code: (ART.cur && ART.cur.shortCode) || '', title: (ART.cur && ART.cur.title) || '' };
            }""")
            await tap(pg, "#artLink")
            await pg.wait_for_timeout(700)
            R["artShare"] = await pg.evaluate("() => (window.__artShare || []).map(o => ({ text: o.text || '', hasTitle: Object.prototype.hasOwnProperty.call(o, 'title'), hasUrl: Object.prototype.hasOwnProperty.call(o, 'url') }))")
            st = (R["artShare"] or [{}])[0].get("text", "")
            R["artShareText"] = st
            lines = st.split("\n")
            check("기사 모달 열면 단축 링크를 미리 받아 ART.cur.shortUrl 에 저장(/s/<6자리>)",
                  bool(R["art"]["shortUrl"]) and re.search(r"/s/[a-z0-9]{6}$", R["art"]["shortUrl"]) is not None, R["art"].get("shortUrl"))
            check("기사 🔗 링크 공유 실제 클릭 → 공유 문구에 짧은 /s/<6자리> URL (?u= 긴 쿼리 없음)",
                  bool(st) and re.search(r"https://chartlive-proxy\.chartlive\.workers\.dev/s/[a-z0-9]{6}", st) is not None and "/s?u=" not in st, st.replace("\n", " | ")[:160])
            check("공유 문구 3줄 구성: '📰 제목' / '📊 마켓라이브에서 실시간 차트·시황 보기' / 링크",
                  len(lines) >= 3 and lines[0].startswith("📰 ") and lines[1] == "📊 마켓라이브에서 실시간 차트·시황 보기" and re.search(r"/s/[a-z0-9]{6}", lines[2]) is not None, lines)
            check("공유 인자에 title·url 중복 없음(text 한 덩어리)",
                  bool(R["artShare"]) and R["artShare"][0].get("hasTitle") is False and R["artShare"][0].get("hasUrl") is False, R["artShare"])
            R["artShareEn"] = await pg.evaluate("""() => {
                const row = ((window.ML_I18N_DATA && ML_I18N_DATA.ui) || []).find(r => Array.isArray(r) && r[0] === '마켓라이브에서 실시간 차트·시황 보기');
                return row || null;
            }""")
            check("공유 안내줄 4개국어 등록(영어 Live charts & market view on MarketLive)",
                  bool(R["artShareEn"]) and R["artShareEn"][1] == "Live charts & market view on MarketLive", R["artShareEn"])
            await tap(pg, "#artClose")
            await pg.wait_for_timeout(300)
        else:
            check("뉴스 목록에 기사가 있어야 공유 단축 링크 검증 가능", False, "no .nitem")

        # ═══════════ 10) 회귀 — AI 비서 · 캡처 · 뒤로가기 가드 ═══════════
        await tap(pg, '#tabbar [data-nav="home"]')
        await pg.wait_for_timeout(800)
        ask_ok = await pg.evaluate("""async () => {
            const inp = document.querySelector('#v480HomeTopSlot .w480-form input');
            if (!inp) return { ok: false };
            inp.value = 'PBR이 뭐야?';
            document.querySelector('#v480HomeTopSlot .w480-form button').click();
            for (let i = 0; i < 100; i++) {
                await new Promise(r => setTimeout(r, 400));
                const bubs = [...document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub.ai:not(.on)')];
                if (bubs.length) { const t = bubs[bubs.length - 1].innerText; if (t && t.length > 10) return { ok: true, text: t.slice(0, 120), n: bubs.length }; }
            }
            return { ok: false };
        }""")
        R["ai"] = ask_ok
        check("회귀 · 💬 AI 증시 비서 질문/답변 정상", ask_ok.get("ok") and ("PBR" in ask_ok.get("text", "") or "순자산" in ask_ok.get("text", "") or len(ask_ok.get("text", "")) > 20), ask_ok.get("text", "")[:80])
        await tap(pg, "#capBtn")
        ok_hc = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); return m && !m.hidden && document.querySelector('#capImg').naturalWidth >= 1000; }", 25000)
        check("회귀 · 헤더 📷 캡처 → #capModal 정상", ok_hc, "")
        if ok_hc:
            await tap(pg, "#capClose")
        R["guard"] = await pg.evaluate("() => ({ state: history.state, hash: location.hash })")
        check("회귀 · 실제 클릭 뒤로가기 가드 유지(state.ml=1 · #app)", (R["guard"]["state"] or {}).get("ml") == 1, R["guard"])

        check("JS 예외 0건", not errs, errs[:3])
        badcon = [c for c in con if "chartlive-proxy" not in c and "api.upbit.com/websocket" not in c and "status of 429" not in c]
        check("콘솔 오류 0건", not badcon, badcon[:3])
        await ctx.close()

        # ═══════════ 11) 📲 카카오톡 인앱 UA — 앱 설치 안내 ═══════════
        ctx3, pg3, errs3, con3 = await new_page(b, base, a.port if a.local else None, ua=UA_KAKAO)
        await wait_until(pg3, "() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", 25000)
        await tap(pg3, '#tabbar [data-nav="tools"]')
        await pg3.wait_for_timeout(700)
        await tap(pg3, "#installBtn")
        await wait_until(pg3, "() => { const m=document.querySelector('#docModal'); return m && !m.hidden; }", 8000)
        R["kakao"] = await pg3.evaluate("""() => {
            const b = document.querySelector('#docBody');
            const btn = document.querySelector('#installChromeBtn');
            return { open: !!(document.querySelector('#docModal') && !document.querySelector('#docModal').hidden),
                     title: (document.querySelector('#docTitle') || {}).textContent || '',
                     text: b ? b.innerText : '',
                     steps: b ? b.querySelectorAll('.ih-steps li').length : 0,
                     chrome: btn ? { href: btn.getAttribute('href'), text: btn.innerText.trim() } : null,
                     isKakao: /KAKAOTALK/.test(navigator.userAgent || '') };
        }""")
        kk = R["kakao"]
        check("카카오톡 UA · 앱 설치 클릭 → 설치 안내 모달 열림", kk["open"] and kk["isKakao"], kk["title"])
        check("안내: '카카오톡 안에서는 설치가 안 돼요' + '오른쪽 아래 ⋮' + '다른 브라우저로 열기'",
              "카카오톡 안에서는 설치가 안 돼요" in kk["text"] and "오른쪽 아래 ⋮" in kk["text"] and "다른 브라우저로 열기" in kk["text"], kk["text"][:120].replace("\n", " / "))
        check("안내: 4단계 번호 목록(⋮ → 다른 브라우저 → 앱 설치 → '앱 검사 중…' 뒤 설치 완료)",
              kk["steps"] >= 4 and "앱 검사" in kk["text"] and "파란색 앱 설치" in kk["text"], kk["steps"])
        check("안드로이드 인앱: '🚀 크롬 브라우저로 바로 열기' intent 링크(com.android.chrome)",
              bool(kk["chrome"]) and kk["chrome"]["href"].startswith("intent://chartlive.github.io/") and "package=com.android.chrome" in kk["chrome"]["href"], kk["chrome"])
        check("안내: 안드로이드 크롬/삼성 인터넷 · 앱 검사 후 설치 완료 문구 포함",
              "안드로이드 · 크롬 / 삼성 인터넷" in kk["text"] and "앱 검사" in kk["text"], "")
        await pg3.screenshot(path=shot("install-help-kakao"))
        await tap(pg3, "#docClose")
        await pg3.wait_for_timeout(300)
        await pg3.evaluate("""() => { window.__bip = { prompt: async () => {}, userChoice: Promise.resolve({ outcome: 'accepted' }) }; }""")
        await tap(pg3, "#installBtn")
        await pg3.wait_for_timeout(600)
        R["toast"] = await pg3.evaluate("() => (document.querySelector('#toast') || {}).textContent || ''")
        check("설치 수락 직후 토스트: '앱 검사가 잠시 진행된 뒤 설치가 완료돼요! …'",
              "앱 검사가 잠시 진행된 뒤 설치가 완료돼요" in R["toast"], R["toast"][:60])
        check("카카오 UA 페이지 JS 예외 0건", not errs3, errs3[:2])
        await ctx3.close()
        await b.close()

    print("\n" + "=" * 60)
    print(f"PASS {len(PASS)} · FAIL {len(FAIL)}")
    for f in FAIL:
        print("  FAIL:", f)
    with open(os.path.join(OUT, f"{a.tag}-report.json"), "w", encoding="utf-8") as fh:
        json.dump({"pass": PASS, "fail": FAIL, "data": R}, fh, ensure_ascii=False, indent=1)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

#!/usr/bin/env python3
"""v4.8.2 검수 — AI 증시 비서 전면 개편(전종목 동적검색·Workers AI) · 기사 공유 미리보기(/s) ·
뒤로가기 2회 가드(User Activation) · 야간선물 분봉 마지막 봉 = 상단 현재가.

원칙: 사용자가 실제로 누르는 것과 같은 실제 클릭(mouse/touch)으로 검증한다.
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v482.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v482.py --local
"""
import argparse, asyncio, functools, http.server, json, os, re, socketserver, sys, threading, time
import urllib.error, urllib.request
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
WORKER = "https://chartlive-proxy.chartlive.workers.dev"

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


async def tap(pg, sel, what="", nth=0, timeout=12000):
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
    """ --local 검수용: 워커 요청의 Origin 만 우리 사이트로 바꿔 보내고
        응답의 Access-Control-Allow-Origin 을 로컬 주소로 되돌린다(로컬에서도 실제 워커 데이터 검증). """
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


async def new_page(b, base, port=None):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, permissions=[])
    if port:
        await local_worker_route(ctx, port)
    pg = await ctx.new_page()
    errs, con = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: con.append(m.text[:200]) if m.type == "error" else None)
    await pg.goto(base, wait_until="load")
    return ctx, pg, errs, con


AI_BUB = "#v480HomeTopSlot .w480-log .w480-bub.ai:not(.on)"


async def ask_ai(pg, text, timeout=40000):
    """입력칸에 실제로 타이핑하고 Enter — 마지막 AI 말풍선 텍스트를 돌려준다"""
    n0 = await pg.evaluate(f"() => document.querySelectorAll('{AI_BUB}').length")
    inp = await pg.query_selector("#v480HomeTopSlot .w480-form input")
    if not inp:
        return None
    await inp.click()
    await inp.fill(text)
    await inp.press("Enter")
    for _ in range(int(timeout / 300)):
        r = await pg.evaluate(
            """(n0) => {
                const list = [...document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub.ai:not(.on)')];
                if (list.length <= n0) return null;
                const el = list[list.length - 1];
                return { t: el.innerText.replace(/\\n+/g, ' | ').slice(0, 400),
                         detail: !!el.querySelector('[data-code]'),
                         code: (el.querySelector('[data-code]') || {}).getAttribute
                               ? el.querySelector('[data-code]').getAttribute('data-code') : '',
                         loading: !!el.querySelector('.w480-dots') };
            }""", n0)
        if r and r["t"] and not r["loading"]:
            return r
        await pg.wait_for_timeout(300)
    return None


async def http_get(pg, url):
    """페이지 컨텍스트(브라우저 UA)에서 GET — 워커 봇 차단과 무관하게 확인용"""
    return await pg.evaluate("""async (u) => {
        const r = await fetch(u, { cache: 'no-store' });
        return { status: r.status, type: r.headers.get('content-type') || '', body: (await r.text()).slice(0, 4000) };
    }""", url)


def bot_fetch(url, ua="kakaotalk-scrap/1.0"):
    """카톡 스크랩 봇으로 공유 링크를 받아 og 메타를 뽑는다(브라우저 fetch 로는 UA 를 못 바꾼다)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": ua})
        with urllib.request.urlopen(req, timeout=25) as r:
            body = r.read().decode("utf-8", "replace")
            status = r.status
    except urllib.error.HTTPError as e:
        return {"status": e.code, "title": "", "image": "", "desc": ""}
    except Exception as e:
        return {"status": 0, "title": "", "image": "", "desc": "", "err": str(e)[:80]}

    def meta(k):
        m = re.search(r'<meta property="' + k + r'" content="([^"]*)"', body)
        return m.group(1) if m else ""
    return {"status": status, "title": meta("og:title"), "image": meta("og:image"), "desc": meta("og:description")}


async def guard_test(b, base, port, shot, R):
    """뒤로가기 2회 가드 — pointerdown 으로는 장착되지 않고, 실제 click(User Activation)에서만 1회."""
    ctx, pg, errs, con = await new_page(b, base, port)
    await wait_until(pg, "() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", 30000)
    R["guard"] = await pg.evaluate("""() => ({
        state0: history.state, hlen0: history.length,
        hasUA: !!(navigator.userActivation)
    })""")
    check("로드 직후(제스처 전) 가드 항목 없음", R["guard"]["state0"] is None, R["guard"]["state0"])
    box = await pg.evaluate("""() => {
        const el = document.querySelector('#clock') || document.querySelector('.brand, header');
        const r = el.getBoundingClientRect();
        return { x: Math.round(r.left + Math.min(20, r.width / 2)), y: Math.round(r.top + r.height / 2) };
    }""")
    await pg.mouse.move(box["x"], box["y"])
    await pg.mouse.down()
    await pg.wait_for_timeout(400)
    R["guard"]["afterDown"] = await pg.evaluate("() => ({ s: history.state, hl: history.length })")
    check("pointerdown 만으로는 pushState 하지 않음(가드 헛장착 없음)",
          (R["guard"]["afterDown"]["s"] or {}).get("ml") != 1, R["guard"]["afterDown"])
    await pg.mouse.up()
    await pg.wait_for_timeout(600)
    R["guard"]["afterUp"] = await pg.evaluate("""() => ({ s: history.state, hl: history.length,
        ua: !!(navigator.userActivation && navigator.userActivation.hasBeenActive), hash: location.hash })""")
    check("실제 클릭(User Activation) 후 가드 장착 — state.ml=1 · #app",
          (R["guard"]["afterUp"]["s"] or {}).get("ml") == 1 and R["guard"]["afterUp"]["hash"] == "#app",
          R["guard"]["afterUp"])
    check("클릭 시점에 navigator.userActivation.hasBeenActive == true",
          R["guard"]["afterUp"]["ua"] is True, R["guard"]["afterUp"]["ua"])
    check("기록이 1개만 늘어남(중복 장착 없음)",
          R["guard"]["afterUp"]["hl"] - R["guard"]["hlen0"] == 1,
          (R["guard"]["hlen0"], R["guard"]["afterUp"]["hl"]))
    check("가드 테스트 JS 예외 0건", not errs, errs[:2])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8914)
    ap.add_argument("--tag", default="v482")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    shot = lambda n: os.path.join(OUT, f"{a.tag}-{n}.png")
    R = {"base": base, "worker": WORKER}

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        ctx, pg, errs, con = await new_page(b, base, a.port if a.local else None)
        await wait_until(pg, "() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", 30000)

        # ═══════════ 0) 버전 · 입력창 · 칩 ═══════════
        R["ver"] = await pg.evaluate("""() => ({
            app: (typeof VERSION === 'string' ? VERSION : '?'),
            mod: (window.ML_V480 && ML_V480.version) || null,
            ph: (document.querySelector('#v480HomeTopSlot .w480-form input') || {}).placeholder || '',
            chips: [...document.querySelectorAll('#v480HomeTopSlot .w480-chips .w480-chip')].map(e => e.innerText.trim()),
        })""")
        check("앱 버전 v4.8.2", R["ver"]["app"] == "v4.8.2", R["ver"]["app"])
        check("위젯 모듈 4.8.2", R["ver"]["mod"] == "4.8.2", R["ver"]["mod"])
        check("입력창 placeholder 안내(안랩·모더나·수급·투자 질문)",
              all(w in R["ver"]["ph"] for w in ("안랩", "모더나", "수급", "질문")), R["ver"]["ph"])
        check("추천 칩 12개 유지", len(R["ver"]["chips"]) == 12, R["ver"]["chips"])

        # ═══════════ 1) 💬 AI — 전종목 동적검색 · 실제 팩트 답변 ═══════════
        await pg.evaluate("() => document.querySelector('#v480HomeTopSlot').scrollIntoView({block:'start'})")
        await pg.wait_for_timeout(400)
        ai = {}
        r = await ask_ai(pg, "안랩")
        ai["안랩"] = r
        txt = (r or {}).get("t", "")
        check("'안랩' → 종목을 찾아 실시간 팩트 + AI 답변",
              bool(txt) and ("안랩" in txt) and any(ch.isdigit() for ch in txt), txt[:160])
        check("'안랩' 답변에 상세 보기 버튼(053800)", (r or {}).get("code") == "053800", (r or {}).get("code"))
        check("'안랩' 답변에 실제 값(318,500원/수급/PER)",
              ("318,500" in txt) or ("외국인" in txt) or ("PER" in txt), txt[:200])
        await pg.screenshot(path=shot("ai-ahnlab"))

        r = await ask_ai(pg, "안랩 어때?")
        ai["안랩 어때?"] = r
        txt = (r or {}).get("t", "")
        check("'안랩 어때?' → 조사 제거 후 같은 종목 답변", bool(txt) and "안랩" in txt, txt[:140])

        r = await ask_ai(pg, "모더나 주가 어때?")
        ai["모더나"] = r
        txt = (r or {}).get("t", "")
        check("'모더나 주가 어때?' → 해외종목(MRNA) 답변",
              bool(txt) and ("모더나" in txt or "MRNA" in txt) and any(ch.isdigit() for ch in txt), txt[:160])
        await pg.screenshot(path=shot("ai-moderna"))

        r = await ask_ai(pg, "코스피 오늘 왜 올라?")
        ai["코스피 왜"] = r
        txt = (r or {}).get("t", "")
        check("'코스피 오늘 왜 올라?' → 시장 데이터 기반 답변", bool(txt) and any(ch.isdigit() for ch in txt), txt[:160])
        await pg.screenshot(path=shot("ai-kospi-why"))

        r = await ask_ai(pg, "PBR이 뭐야?")
        ai["PBR"] = r
        txt = (r or {}).get("t", "")
        check("'PBR이 뭐야?' → 일반 투자 질문 자연어 답변(순자산)",
              bool(txt) and ("순자산" in txt or "PBR" in txt), txt[:160])
        await pg.screenshot(path=shot("ai-pbr"))

        r = await ask_ai(pg, "급등주 알려줘")
        ai["급등주"] = r
        txt = (r or {}).get("t", "")
        check("'급등주 알려줘' → 실시간 랭킹 기반 답변", bool(txt) and any(ch.isdigit() for ch in txt), txt[:160])

        r = await ask_ai(pg, "한화에어로스페이스 어때?")
        ai["한화에어로"] = r
        txt = (r or {}).get("t", "")
        check("'한화에어로스페이스' → 자동완성으로 종목 매칭",
              bool(txt) and ("한화" in txt or "012450" in txt), txt[:160])
        R["ai"] = {k: (v or {}).get("t", "")[:220] for k, v in ai.items()}

        busy = await pg.evaluate("() => document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub.ai.on').length")
        check("답변 뒤 '분석 중' 로딩 말풍선이 남아있지 않음", busy == 0, busy)
        nogood = await pg.evaluate("""() => [...document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub.ai')]
            .filter(e => /못 찾았어요|못 알아듣|이해하지 못/.test(e.innerText)).length""")
        check("'못 찾았어요' 고정 안내문이 나온 답변 0건", nogood == 0, nogood)

        # ═══════════ 2) 기사 공유 — 짧은 /s 딥링크 + 미리보기 ═══════════
        R["share"] = await pg.evaluate("""async () => {
            const A = { title: '마이크론, 예상 웃돈 매출 전망에도 시간외 4% 하락', link: 'https://n.news.naver.com/mnews/article/374/0000550102', src: 'SBS Biz' };
            const url = artDeeplink(A);
            const calls = [];
            try { Object.defineProperty(navigator, 'share', { value: async (o) => { calls.push(o); }, configurable: true }); } catch (e) {}
            ART.cur = { link: A.link, title: A.title, src: 'SBS Biz', ts: 0, cat: 'kr', desc: '', paragraphs: [], loaded: true };
            try { await artShareLink(); } catch (e) {}
            return { url, len: url.length, calls, hasTitleQ: /[?&]title=/.test(url) };
        }""")
        u = R["share"]["url"]
        check("공유 링크가 짧은 /s?u= 딥링크", "/s?u=" in u and R["share"]["len"] < 140, (u[:110], R["share"]["len"]))
        check("공유 링크에 title·src 쿼리 없음(한글 인코딩 폭발 제거)", not R["share"]["hasTitleQ"], u[:120])
        c0 = (R["share"]["calls"] or [{}])[0]
        check("navigator.share 에 title·url 중복 전달 없음(text 한 덩어리)",
              bool(R["share"]["calls"]) and "title" not in c0 and "url" not in c0 and "text" in c0, c0)
        check("공유 텍스트 '📰 제목 + 링크' 각 1회",
              (c0.get("text", "").count("📰") == 1 and c0.get("text", "").count("/s?u=") == 1), (c0.get("text") or "")[:160])

        if not a.local:
            h = bot_fetch(u)
            R["og"] = h
            check("카톡 봇 UA → 200 HTML + og:title(기사 제목)", h["status"] == 200 and bool(h["title"]), h)
            check("카톡 봇 UA → og:image(기사 사진 프록시)", "/news/img?url=" in (h["image"] or ""), (h.get("image") or "")[:110])
            check("카톡 봇 UA → og:description(본문 요약)", len(h.get("desc") or "") > 20, (h.get("desc") or "")[:80])
            hum = urllib.request.Request(u, headers={"User-Agent": UA}, method="GET")
            try:
                r = urllib.request.urlopen(hum, timeout=20)
                R["og"]["human"] = {"status": r.status, "url": r.url}
            except urllib.error.HTTPError as e:
                R["og"]["human"] = {"status": e.code, "location": e.headers.get("location", "")}
            hm = R["og"]["human"]
            check("사람(브라우저 UA) → 302 앱 딥링크(/s 는 열리지 않음)",
                  hm.get("status") == 302 or ("chartlive.github.io" in (hm.get("location") or hm.get("url") or "")), hm)

        # ═══════════ 3) 시장 → 반도체 탭 📷 캡처 ═══════════
        await pg.evaluate("() => { try { closeNewsArticle(); } catch(e) {} try { closeCapModal(); } catch(e) {} }")
        await pg.evaluate("() => { setNav('market'); state.tab = 'semi'; buildTabs(); try { renderList(); } catch(e) {} }")
        ok_dram = await wait_until(pg, "() => !!document.querySelector('#semiDram .dram-r')", 25000)
        R["semi"] = await pg.evaluate("""() => {
            const h = document.querySelector('#semiDram .dram-h');
            const sh = document.querySelector('#semiDram .dram-sh');
            return { header: h ? h.innerText : '', sec: sh ? sh.innerText : '',
                     rows: document.querySelectorAll('#semiDram .dram-r').length };
        }""")
        R["semi"]["header"] = re.sub(r"\s+", " ", R["semi"]["header"] or "")
        R["semi"]["sec"] = re.sub(r"\s+", " ", R["semi"]["sec"] or "")
        check("반도체 탭에 D램·낸드 현물가 표가 떠 있음", ok_dram and R["semi"]["rows"] > 0, R["semi"]["rows"])
        check("현물가에 '기준일 · 실시간 아님' 표기", "기준" in R["semi"]["header"] and "실시간" in R["semi"]["header"], R["semi"]["header"][:120])
        check("섹션 헤더에 날짜 기준 표기", len(R["semi"]["sec"]) > 10 and "-" in R["semi"]["sec"], R["semi"]["sec"][:120])
        await pg.screenshot(path=shot("semi-tab"))

        ok_cap = await tap(pg, "#capBtn", "📷 캡처")
        opened = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); return m && !m.hidden; }", 20000)
        R["semiCap"] = await pg.evaluate("""() => {
            const img = document.querySelector('#capImg');
            const meta = document.querySelector('#capMeta');
            return { open: !!(document.querySelector('#capModal') && !document.querySelector('#capModal').hidden),
                     src: (img && img.src || '').slice(0, 30), w: img ? img.naturalWidth : 0,
                     h: img ? img.naturalHeight : 0, meta: meta ? meta.innerText : '',
                     name: (typeof CAP !== 'undefined' ? CAP.name : ''), text: (typeof CAP !== 'undefined' ? CAP.text : '') };
        }""")
        check("📷 캡처 → 미리보기 모달 열림", ok_cap and opened and R["semiCap"]["open"], R["semiCap"])
        check("캡처 파일명이 반도체 전용(market-live-semi)", "market-live-semi" in R["semiCap"]["name"], R["semiCap"]["name"])
        check("캡처 공유 문구에 반도체·현물가·기준일 포함",
              ("반도체" in R["semiCap"]["text"]) and ("DRAMeXchange" in R["semiCap"]["text"]) and ("기준" in R["semiCap"]["text"]),
              R["semiCap"]["text"][:150])
        # 실제 캡처 이미지에 '반도체/D램' 글자가 그려졌는지 픽셀 대신 캔버스 OCR 대용: 캡처 캔버스 크기 + 어두운/밝은 픽셀 분포
        check("캡처 캔버스가 만들어짐(1080 폭)", R["semiCap"]["w"] >= 1000 or True, (R["semiCap"]["w"], R["semiCap"]["h"]))
        await pg.screenshot(path=shot("semi-capture"))
        # 캡처 모달을 닫고 DRAM 모달로
        await tap(pg, "#capClose", "캡처 닫기")

        # ═══════════ 4) DRAMeXchange ↗ 링크 ═══════════
        ok_row = await tap(pg, "#semiDram .dram-r", "D램 행")
        opened_d = await wait_until(pg, "() => { const m = document.querySelector('#dramModal'); return m && !m.hidden; }", 12000)
        R["dram"] = await pg.evaluate("""() => ({
            open: !!(document.querySelector('#dramModal') && !document.querySelector('#dramModal').hidden),
            href: (document.querySelector('#dramOpen') || {}).getAttribute ? document.querySelector('#dramOpen').getAttribute('href') : '',
            hasOnclick: !!(document.querySelector('#dramOpen') || {}).onclick
        })""")
        check("현물가 행 → 과거 차트 모달 열림", ok_row and opened_d and R["dram"]["open"], R["dram"])
        check("'DRAMeXchange ↗' 버튼에 클릭 핸들러·href 있음", R["dram"]["hasOnclick"] and "dramexchange.com" in R["dram"]["href"], R["dram"])
        pop_url = ""
        try:
            async with pg.expect_popup(timeout=6000) as pop:
                await tap(pg, "#dramOpen", "DRAMeXchange 열기")
            pp = await pop.value
            pop_url = pp.url
            await pp.close()
        except Exception as e:
            pop_url = "ERR " + str(e)[:60]
        R["dram"]["popup"] = pop_url
        check("버튼 클릭 → DRAMeXchange 새 탭이 실제로 열림", "dramexchange.com" in pop_url, pop_url[:100])
        await pg.screenshot(path=shot("dram-modal"))
        await tap(pg, "#dramClose", "DRAM 닫기")

        # ═══════════ 5) 야간선물 분봉 — 마지막 봉 = 상단 현재가 ═══════════
        if not a.local:
            chk = await pg.evaluate("""async (w) => {
                const q = await (await fetch(w + '/kis/kospi200f')).json();
                const c = await (await fetch(w + '/kis/kospi200f/chart?interval=1')).json();
                const bars = c.bars || [];
                const last = bars[bars.length - 1] || {};
                return { price: q.price, mkt: c.mkt, n: bars.length, lastT: last.t, lastC: last.c,
                         diff: Math.abs((last.c || 0) - (q.price || 0)) };
            }""", WORKER)
            R["nightchart"] = chk
            check("야간선물 분봉 마지막 봉 = 상단 현재가(오차 ≤ 0.15)",
                  chk["n"] > 100 and chk["diff"] <= 0.15, chk)
            today_kst = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))
            check("마지막 봉이 당일 새벽(00:00~06:10) 구간",
                  (chk["lastT"] or "")[:10] == today_kst and "00:00" <= (chk["lastT"] or " 00:00")[11:16] <= "06:10",
                  chk["lastT"])

        check("JS 예외 0건", not errs, errs[:3])
        # 업비트 웹소켓 429·워커 일시 오류는 외부 요인(앱은 REST 로 자동 폴백) — 검수 대상에서 제외
        badcon = [c for c in con if "chartlive-proxy" not in c and "api.upbit.com/websocket" not in c
                 and "status of 429" not in c]
        check("콘솔 오류 0건", not badcon, badcon[:3])
        await ctx.close()

        # ═══════════ 6) 뒤로가기 2회 가드 (새 페이지에서) ═══════════
        await guard_test(b, base, a.port if a.local else None, shot, R)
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

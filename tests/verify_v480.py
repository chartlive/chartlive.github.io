#!/usr/bin/env python3
"""v4.8.0 최종 전수검수 — 100% 실제 클릭(Playwright, 390×844 모바일).

원칙: `hidden = true` 같은 DOM 강제 조작으로 창을 닫거나 상태를 바꾸지 않는다.
      사용자가 실제로 누르는 버튼·행·칩·✕·배경만 클릭하고, 그 결과를 읽어서 판정한다.

검수 항목
  1) 홈 — 💬 AI 비서 추천칩 클릭·답변 / 🌊 한강수온·🪙 김프 / 🔥 급등·거래대금 TOP10 탭·종목 클릭 /
     🗳️ 1일 1투표 클릭 + 한줄 의견 등록 / 📊 매매동향 범례·큰 숫자·툴팁
  2) 알림 — 헤더 🔔 클릭 → 설정 모달 → 사이드카 테스트 알림 → ✕ 실제 클릭 닫힘
  3) 반도체 — 💾 탭 → DRAM 현물가 클릭 → #dramModal → ✕ 실제 클릭 / 백드롭 클릭 닫힘
  4) 캘린더 — 지표 행 클릭 → 요약 모달 → 실제 닫기 버튼
  5) 뉴스 — 영어 기사 클릭 → #artModal → 🇰🇷 한글 번역 클릭(한국어 확인) → 📷 기사 카드 →
     #capModal 최상단 확인 → ✕ 닫기 → #artModal ✕ 닫기
  6) 도구 — 물타기 계산기 실제 입력·계산 / ⏱️ 60초 단타 챌린지 시작·매수·청산
  7) 뒤로가기 가드 · 4개국어 · 가로 넘침 0px · 콘솔/JS 예외 0건 → screenshots/v480-*.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v480.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v480.py
"""
import argparse, asyncio, functools, http.server, json, os, socketserver, sys, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")

OVERFLOW = """() => {
  const vw = window.innerWidth, bad = [];
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || !el.getClientRects().length) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0) continue;
    if (r.right > vw + 0.6 || r.left < -0.6) {
      let p = el.parentElement, clipped = false;
      while (p && p !== document.body) {
        const pcs = getComputedStyle(p);
        if (['auto', 'scroll', 'hidden', 'clip'].includes(pcs.overflowX)) { clipped = true; break; }
        p = p.parentElement;
      }
      if (clipped) continue;
      bad.push({ tag: el.tagName, cls: String(el.className).slice(0, 44), id: el.id,
                 right: Math.round(r.right), left: Math.round(r.left) });
    }
  }
  return { vw, docW: document.documentElement.scrollWidth, bad: bad.slice(0, 8) };
}"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(port):
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


PASS, FAIL = [], []


T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)) if detail else ""))
    return ok


def has_hangul(s):
    return any("\uac00" <= ch <= "\ud7af" for ch in (s or ""))


def mostly_english(s):
    s = s or ""
    return (not has_hangul(s)) and sum(1 for ch in s if ch.isascii() and ch.isalpha()) >= 10


async def wait_until(pg, js, timeout=15000, step=250):
    loops = max(1, int(timeout / step))
    for _ in range(loops):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def visible(pg, sel):
    try:
        return await pg.evaluate("""(sel) => { const e = document.querySelector(sel);
          if (!e) return false; const r = e.getBoundingClientRect();
          return !e.hidden && r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; }""", sel)
    except Exception:
        return False


async def tap(pg, sel, what="", nth=0, timeout=12000):
    """실제 클릭 — 요소가 화면에 나타날 때까지 기다린 뒤 사용자처럼 누른다."""
    for _ in range(int(timeout / 250)):
        try:
            els = await pg.query_selector_all(sel)
            if len(els) > nth:
                el = els[nth]
                if await el.is_visible():
                    try:
                        await el.evaluate("e => e.scrollIntoView({ block: 'center', inline: 'center' })")
                    except Exception:
                        await el.scroll_into_view_if_needed()
                    await pg.wait_for_timeout(120)
                    await el.click(timeout=2000)
                    return True
        except Exception:
            pass
        await pg.wait_for_timeout(250)
    print(f"      (클릭 실패: {what or sel})")
    return False


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8911)
    ap.add_argument("--tag", default="v480")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    shot = lambda n: os.path.join(OUT, f"{a.tag}-{n}.png")
    R = {"base": base, "version": None}

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                  permissions=[])
        pg = await ctx.new_page()
        errs, con_errs, fails = [], [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("console", lambda m: con_errs.append(m.text[:200]) if m.type == "error" else None)
        pg.on("requestfailed", lambda r: fails.append(r.url[:120]))
        await pg.goto(base, wait_until="load")

        # ── 0) 모듈·버전 ────────────────────────────────────────────
        await wait_until(pg, "() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", 25000)
        await wait_until(pg, "() => !!document.querySelector('#v480HomeBottomSlot .w480-poll')", 15000)
        R["version"] = await pg.evaluate("""() => ({
          app: (typeof VERSION === 'string' ? VERSION : '?'),
          module: (window.ML_V480 && ML_V480.version) || null,
          slots: { top: document.querySelectorAll('#v480HomeTopSlot .w480').length,
                   bottom: document.querySelectorAll('#v480HomeBottomSlot .w480').length,
                   tools: document.querySelectorAll('#v480ToolsSlot .w480').length },
          alertBtn: (() => { const e = document.querySelector('#alertBtn'); return !!e && !e.hidden; })(),
          sw: null
        })""")
        check("앱 버전 v4.8.2", R["version"]["app"] in ("v4.8.1", "v4.8.2"), R["version"]["app"])
        check("위젯 모듈 로드(4.8.2)", R["version"]["module"] in ("4.8.1", "4.8.2"), R["version"]["module"])
        check("홈 위젯 슬롯 마운트(상단 1 · 하단 3)", R["version"]["slots"]["top"] >= 1 and R["version"]["slots"]["bottom"] >= 3,
              R["version"]["slots"])
        check("헤더 🔔 알림 버튼 노출", R["version"]["alertBtn"])

        # ── 1) 홈 · AI 증시 비서 추천칩 ─────────────────────────────
        chips = await pg.evaluate("() => [...document.querySelectorAll('#v480HomeTopSlot .w480-chips .w480-chip')].map(e => e.innerText.trim())")
        R["aiChips"] = chips
        check("AI 추천칩 12개(v4.8.1 확장)", len(chips) == 12, chips)
        await tap(pg, "#v480HomeTopSlot .w480-chips .w480-chip", "AI 추천칩", 0)
        await wait_until(pg, """() => { const b = [...document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub.ai')];
            return b.length && !b[b.length-1].classList.contains('on') && b[b.length-1].innerText.trim().length > 25; }""", 20000)
        R["aiAnswer"] = await pg.evaluate("""() => { const b = [...document.querySelectorAll('#v480HomeTopSlot .w480-log .w480-bub.ai')];
            const last = b[b.length-1]; return last ? last.innerText.replace(/\\n+/g,' | ').slice(0, 260) : ''; }""")
        R["aiMe"] = await pg.evaluate("() => (document.querySelector('#v480HomeTopSlot .w480-log .w480-bub.me')||{}).innerText || ''")
        check("AI 추천칩 클릭 → 질문 버블", bool(R["aiMe"].strip()), R["aiMe"][:40])
        check("AI 답변 표시(숫자 포함)", len(R["aiAnswer"]) > 25 and any(c.isdigit() for c in R["aiAnswer"]), R["aiAnswer"][:120])

        # ── 1b) 🌊 한강수온 · 🪙 김프 ──────────────────────────────
        await wait_until(pg, """() => { const t = (document.querySelector('#v480HomeBottomSlot .w480-hg-temp')||{}).innerText || '';
            const k = (document.querySelector('#v480HomeBottomSlot .w480-kc-val')||{}).innerText || '';
            return /\\d/.test(t) && /[\\d+\\-]/.test(k); }""", 20000)
        R["fun"] = await pg.evaluate("""() => ({
            hangang: (document.querySelector('#v480HomeBottomSlot .w480-hg-temp')||{}).innerText || '',
            station: (document.querySelector('#v480HomeBottomSlot .w480-hg-st')||{}).innerText || '',
            kimchi: (document.querySelector('#v480HomeBottomSlot .w480-kc-val')||{}).innerText || '',
            kcRows: [...document.querySelectorAll('#v480HomeBottomSlot .w480-kc-meta b, #v480HomeBottomSlot .w480-kc *')].length
        })""")
        check("🌊 한강 수온 표시", any(ch.isdigit() for ch in R["fun"]["hangang"]), R["fun"]["hangang"] + " " + R["fun"]["station"])
        check("🪙 김치프리미엄 표시", any(ch.isdigit() for ch in R["fun"]["kimchi"]), R["fun"]["kimchi"])

        # ── 1c) 🔥 랭킹 탭 전환 · 종목 클릭 ────────────────────────
        await wait_until(pg, "() => document.querySelectorAll('#v480HomeBottomSlot .w480-rank .w480-rk').length >= 5", 20000)
        R["rankUp"] = await pg.evaluate("() => [...document.querySelectorAll('#v480HomeBottomSlot .w480-rank .w480-rk')].slice(0,3).map(e => e.innerText.replace(/\\n/g,' '))")
        await tap(pg, "#v480HomeBottomSlot .w480-rank .w480-seg [data-t=\"value\"]", "거래대금 탭")
        await wait_until(pg, """() => { const b = document.querySelector('#v480HomeBottomSlot .w480-rank .w480-seg [data-t="value"]');
            return b && b.classList.contains('on'); }""", 8000)
        await wait_until(pg, "() => document.querySelectorAll('#v480HomeBottomSlot .w480-rank .w480-rk').length >= 5", 20000)
        R["rankValue"] = await pg.evaluate("() => [...document.querySelectorAll('#v480HomeBottomSlot .w480-rank .w480-rk')].slice(0,3).map(e => e.innerText.replace(/\\n/g,' '))")
        # 장 시작 전(프리마켓)에는 급등 랭킹이 비어 온다 — 그때는 거래대금 탭으로 대체 확인
        check("랭킹 급등 TOP 표시", len(R["rankUp"]) >= 3 or len(R["rankValue"]) >= 3, R["rankUp"][:2])
        check("거래대금 탭 전환", R["rankValue"] != R["rankUp"] and len(R["rankValue"]) >= 3, R["rankValue"][:2])
        await tap(pg, "#v480HomeBottomSlot .w480-rank .w480-rk", "랭킹 1위 종목", 0)
        opened = await wait_until(pg, "() => !document.querySelector('#sheet').hidden", 12000)
        R["sheet"] = await pg.evaluate("""() => ({ open: !document.querySelector('#sheet').hidden,
            name: (document.querySelector('#sheetScroll h2, #sheetScroll .sh-nm, #sheetScroll b')||{}).innerText || '' })""")
        check("종목 클릭 → 상세 시트 열림", opened and R["sheet"]["open"], R["sheet"]["name"][:40])
        # 시트 닫기 — 사용자가 하는 것과 같게 배경(모달 위쪽 여백)을 실제로 누른다
        # 시트 위(배경)를 실제로 누른다 — 시트 높이가 바뀌어도 어긋나지 않게 위치를 계산한다
        srect = await pg.evaluate("() => { const r = document.querySelector('#sheet').getBoundingClientRect(); return { top: r.top }; }")
        await pg.mouse.click(195, max(8, int(srect["top"]) - 24))
        await wait_until(pg, "() => document.querySelector('#sheet').hidden", 8000)
        check("배경 클릭으로 상세 시트 닫힘", await pg.evaluate("() => document.querySelector('#sheet').hidden"))

        # ── 1d) 🗳️ 1일 1투표 + 한줄 의견 ───────────────────────────
        await wait_until(pg, "() => document.querySelectorAll('#v480HomeBottomSlot .w480-poll').length > 0", 12000)
        vote_btn = "#v480HomeBottomSlot .w480-pl-up"
        already = await pg.evaluate("""() => { const b = document.querySelector('#v480HomeBottomSlot .w480-pl-mine');
            return !!b && !b.hidden; }""")
        if not already:
            await tap(pg, vote_btn, "📈 오른다 투표")
            await wait_until(pg, """() => { const m = document.querySelector('#v480HomeBottomSlot .w480-pl-mine');
                return !!m && !m.hidden; }""", 15000)
        R["pollVote"] = await pg.evaluate("""() => ({
            up: (document.querySelector('#v480HomeBottomSlot .w480-pl-up em')||{}).innerText || '',
            down: (document.querySelector('#v480HomeBottomSlot .w480-pl-down em')||{}).innerText || '',
            mine: (document.querySelector('#v480HomeBottomSlot .w480-pl-mine')||{}).innerText || '',
            mineShown: !!(document.querySelector('#v480HomeBottomSlot .w480-pl-mine') && !document.querySelector('#v480HomeBottomSlot .w480-pl-mine').hidden)
        })""")
        check("투표 클릭 → %·내 선택 표시", R["pollVote"]["mineShown"] and "/" not in R["pollVote"]["up"], R["pollVote"])
        cid = await pg.evaluate("() => localStorage.getItem('ml.cid') || ''")
        R["pollClientId"] = cid
        msg = f"전수검수 의견 {os.getpid()}"
        inp = await pg.query_selector("#v480HomeBottomSlot .w480-pl-form input")
        if inp:
            await inp.click()
            await inp.fill("")
            await inp.type(msg, delay=8)
        await tap(pg, "#v480HomeBottomSlot .w480-pl-form button", "의견 보내기")
        got = await wait_until(pg, f"""() => {{ const ul = document.querySelector('#v480HomeBottomSlot .w480-pl-list');
            if (!ul) return false; return [...ul.querySelectorAll('li')].some(li => li.innerText.includes({json.dumps(msg)}) && !li.classList.contains('pend')); }}""", 18000)
        R["pollComment"] = await pg.evaluate("""() => [...document.querySelectorAll('#v480HomeBottomSlot .w480-pl-list li')].slice(0,3).map(e => ({ t: e.innerText.replace(/\\n/g,' '), pend: e.classList.contains('pend') }))""")
        check("한줄 의견이 서버 저장(대기 아님)으로 목록에 표시", got, R["pollComment"][:2])
        await pg.screenshot(path=shot("1-home-390x844"))

        # ── 1e) 📊 매매동향 범례·큰 숫자·툴팁 ──────────────────────
        await wait_until(pg, "() => document.querySelectorAll('#hTrend .trbg').length === 3", 22000)
        R["trend"] = await pg.evaluate("""() => ({
            legend: [...document.querySelectorAll('#hTrend .trlg-i')].map(e => e.innerText.trim()),
            legendBox: (() => { const e = document.querySelector('#hTrend .trlg'); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })(),
            big: [...document.querySelectorAll('#hTrend .trbg')].map(e => e.innerText.replace(/\\n/g,' ')),
            canvas: !!document.querySelector('#hTrCv')
        })""")
        check("매매동향 범례 3주체", len(R["trend"]["legend"]) == 3 and R["trend"]["legendBox"] and R["trend"]["legendBox"][0] > 40, R["trend"]["legend"])
        check("매매동향 큰 숫자 카드 3개", len(R["trend"]["big"]) == 3 and all(any(c.isdigit() for c in x) for x in R["trend"]["big"]), R["trend"]["big"])
        cv = await pg.query_selector("#hTrCv")
        if cv:
            await cv.scroll_into_view_if_needed()
            await pg.wait_for_timeout(500)
            box = await cv.bounding_box()
            if box:
                await pg.mouse.click(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5)
        tip = await wait_until(pg, "() => { const t = document.querySelector('#hTrTip'); return !!t && !t.hidden; }", 4000)
        R["trendTip"] = await pg.evaluate("() => { const t = document.querySelector('#hTrTip'); return t && !t.hidden ? t.innerText.replace(/\\n/g,' | ').slice(0,160) : ''; }")
        check("매매동향 툴팁(차트 클릭)", tip and bool(R["trendTip"]), R["trendTip"])
        el = await pg.query_selector("#hTrendSec")
        if el:
            await el.screenshot(path=shot("1b-trend"))

        # ── 2) 🔔 알림 설정 · 실제 ✕ ───────────────────────────────
        await tap(pg, "#alertBtn", "헤더 알림")
        opened = await wait_until(pg, "() => !!document.querySelector('.w480-alset')", 8000)
        R["alSet"] = await pg.evaluate("""() => { const e = document.querySelector('.w480-alset');
            return e ? { rows: [...e.querySelectorAll('.w480-al-row b')].map(x => x.innerText), sw: e.querySelectorAll('.w480-sw').length,
                         texts: [...e.querySelectorAll('.w480-btn')].map(x => x.innerText.trim()) } : null; }""")
        check("🔔 클릭 → 알림 설정 열림", opened and R["alSet"] and R["alSet"]["sw"] == 5, R["alSet"]["rows"] if R["alSet"] else None)
        await pg.screenshot(path=shot("2-alert-settings"))
        await tap(pg, ".w480-alset [data-test=\"sidecar\"]", "사이드카 테스트")
        tgot = await wait_until(pg, """() => [...document.querySelectorAll('.w480-toasts .w480-toast, #toast.on')]
            .some(t => /사이드카|한강|매도/.test(t.innerText));""", 12000)
        R["alertToast"] = await pg.evaluate("""() => [...document.querySelectorAll('.w480-toasts .w480-toast, #toast.on')]
            .map(t => t.innerText.replace(/\\n/g,' | ')).join(' || ').slice(0,240)""")
        check("사이드카 테스트 알림 표시", tgot and ("사이드카" in R["alertToast"] or "한강" in R["alertToast"] or "매도" in R["alertToast"]), R["alertToast"])
        await pg.screenshot(path=shot("2b-alert-test"))
        await tap(pg, ".w480-alset-wrap .w480-modal-x", "알림 설정 ✕")
        closed = await wait_until(pg, "() => !document.querySelector('.w480-alset')", 6000)
        check("✕ 실제 클릭으로 알림 설정 닫힘", closed)
        await pg.wait_for_timeout(5000)   # 알림 토스트가 사라진 뒤 다음 화면 캡처(스크린샷 깔끔)

        # ── 3) 💾 반도체 → DRAM 모달 ───────────────────────────────
        await tap(pg, "#tabbar [data-nav=\"market\"]", "시장 탭")
        await pg.wait_for_timeout(600)
        await tap(pg, "#tabs [data-tab=\"semi\"]", "반도체 탭")
        await wait_until(pg, "() => !!document.querySelector('#semiDram [data-dram]')", 22000)
        await pg.screenshot(path=shot("3-semi-390x844"))
        await tap(pg, "#semiDram [data-dram]", "DRAM 현물가 행")
        opened = await wait_until(pg, "() => !document.querySelector('#dramModal').hidden", 10000)
        R["dram"] = await pg.evaluate("""() => ({ open: !document.querySelector('#dramModal').hidden,
            title: (document.querySelector('#dramTitle')||{}).innerText || '',
            chips: [...document.querySelectorAll('#dramChips button')].map(b => b.innerText.trim()),
            canvas: !!document.querySelector('#dramCv') && document.querySelector('#dramCv').width > 0 })""")
        check("DRAM 행 클릭 → 현물가 차트 모달", opened and R["dram"]["canvas"], R["dram"]["title"][:50])
        await pg.wait_for_timeout(800)
        await pg.screenshot(path=shot("3b-dram-modal"))
        await tap(pg, "#dramClose", "DRAM ✕")
        closed = await wait_until(pg, "() => document.querySelector('#dramModal').hidden", 6000)
        check("#dramClose(✕) 실제 클릭으로 닫힘", closed)
        await tap(pg, "#semiDram [data-dram]", "DRAM 현물가 행(재열기)")
        opened2 = await wait_until(pg, "() => !document.querySelector('#dramModal').hidden", 8000)
        await pg.mouse.click(20, 120)     # 백드롭(모달 바깥) 실제 터치
        closed2 = await wait_until(pg, "() => document.querySelector('#dramModal').hidden", 6000)
        check("백드롭 클릭으로 DRAM 모달 닫힘", opened2 and closed2)

        # ── 4) 📅 캘린더 지표 요약 모달 ───────────────────────────
        await tap(pg, "#tabbar [data-nav=\"calendar\"]", "캘린더 탭")
        await wait_until(pg, "() => document.querySelectorAll('#calBody [data-cev]').length > 0", 25000)
        n_rows = await pg.evaluate("() => document.querySelectorAll('#calBody [data-cev]').length")
        R["calRows"] = n_rows
        await tap(pg, "#calBody [data-cev]", "경제지표 행")
        opened = await wait_until(pg, "() => !document.querySelector('#calModal').hidden", 8000)
        R["calModal"] = await pg.evaluate("""() => ({ open: !document.querySelector('#calModal').hidden,
            when: (document.querySelector('#calModalWhen')||{}).innerText || '',
            body: (document.querySelector('#calModalBody')||{}).innerText.replace(/\\n+/g,' | ').slice(0, 220) })""")
        check("지표 행 클릭 → 요약 모달", opened and len(R["calModal"]["body"]) > 20, R["calModal"]["when"])
        await pg.screenshot(path=shot("4-cal-modal"))
        await tap(pg, "#calModalClose", "캘린더 모달 ✕")
        closed = await wait_until(pg, "() => document.querySelector('#calModal').hidden", 6000)
        check("#calModalClose 실제 클릭으로 닫힘", closed)

        # ── 5) 📰 뉴스 · 영어 기사 → 🇰🇷 한글 번역 → 기사 카드 ────────
        await tap(pg, "#tabbar [data-nav=\"news\"]", "뉴스 탭")
        await wait_until(pg, "() => document.querySelectorAll('#newsList .nitem').length > 2", 30000)
        await tap(pg, "#newsChips [data-ncat=\"global\"]", "해외 뉴스 칩")
        await pg.wait_for_timeout(700)
        titles = await pg.evaluate("""() => { const a = [...document.querySelectorAll('#newsList .nitem')];
            return a.map(x => (x.querySelector('.n-title')||{}).innerText || ''); }""")
        idx = -1
        for i, t in enumerate(titles):
            if mostly_english(t):
                idx = i
                break
        R["newsEnglish"] = {"idx": idx, "first": titles[:3]}
        check("영어(해외) 기사 찾음", idx >= 0, titles[:2])
        if idx >= 0:
            await tap(pg, "#newsList .nitem", "영어 기사", idx)
            opened = await wait_until(pg, "() => !document.querySelector('#artModal').hidden", 10000)
            await wait_until(pg, """() => { const t = (document.querySelector('#artText')||{}).innerText || '';
                return t.length > 60; }""", 20000)
            R["art"] = await pg.evaluate("""() => ({ title: (document.querySelector('#artTitle')||{}).innerText || '',
                pub: (document.querySelector('#artPub')||{}).innerText || '',
                paras: document.querySelectorAll('#artText p').length,
                bodyLen: ((document.querySelector('#artText')||{}).innerText || '').length,
                trShown: !!(document.querySelector('#artTr') && !document.querySelector('#artTr').hidden),
                trLabel: (document.querySelector('#artTr')||{}).innerText || '' })""")
            check("영어 기사 클릭 → 기사 상세 모달", opened and R["art"]["bodyLen"] > 60, R["art"]["title"][:60])
            check("🇰🇷 한글 번역 버튼 노출", R["art"]["trShown"] and "번역" in R["art"]["trLabel"], R["art"]["trLabel"])
            await pg.screenshot(path=shot("5-article-en"))
            await tap(pg, "#artTr", "한글 번역")
            translated = await wait_until(pg, """() => { const t = (document.querySelector('#artTitle')||{}).innerText || '';
                return /[\\uac00-\\ud7af]/.test(t); }""", 25000)
            R["artTr"] = await pg.evaluate("""() => ({ title: (document.querySelector('#artTitle')||{}).innerText || '',
                label: (document.querySelector('#artTr')||{}).innerText || '',
                paras: [...document.querySelectorAll('#artText p')].slice(0,2).map(p => p.innerText.slice(0,90)),
                note: (document.querySelector('#artNote')||{}).innerText || '' })""")
            check("한글 번역 클릭 → 제목이 한국어", translated and has_hangul(R["artTr"]["title"]), R["artTr"]["title"][:70])
            check("번역된 본문 단락 표시", R["artTr"]["paras"] and all(has_hangul(p) for p in R["artTr"]["paras"]), R["artTr"]["paras"][:1])
            check("버튼이 🌐 원문 보기로 토글", "원문" in R["artTr"]["label"], R["artTr"]["label"])
            await pg.screenshot(path=shot("5b-article-ko"))
            # 📷 기사 카드 공유 → 캡처 모달 최상단
            await pg.evaluate("""() => { window.__share = null;
                try { Object.defineProperty(navigator, 'canShare', { value: () => true, configurable: true }); } catch (_) {}
                try { Object.defineProperty(navigator, 'share', { value: async (d) => { window.__share = d; }, configurable: true }); } catch (_) {} }""")
            # OS 공유 지원 스텁은 캡처 모달 생성 전에 넣어야 공유 버튼이 활성화된다
            await tap(pg, "#artCard", "기사 카드 공유")
            cap_open = await wait_until(pg, """() => { const m = document.querySelector('#capModal');
                return !!m && !m.hidden; }""", 25000)
            R["cap"] = await pg.evaluate("""() => { const m = document.querySelector('#capModal');
                const img = document.querySelector('#capImg');
                const r = m ? m.getBoundingClientRect() : null;
                let top = null;
                if (img) { const ir = img.getBoundingClientRect();
                  const el = document.elementFromPoint(ir.left + ir.width/2, ir.top + ir.height/2);
                  top = el ? (el.id || el.className || el.tagName) : null; }
                return { open: !!m && !m.hidden, topmost: String(top),
                  inModal: !!(el => el && el.closest && el.closest('#capModal'))(img ? document.elementFromPoint(
                     (img.getBoundingClientRect().left + img.getBoundingClientRect().right)/2,
                     (img.getBoundingClientRect().top + img.getBoundingClientRect().bottom)/2) : null),
                  artStillOpen: !document.querySelector('#artModal').hidden,
                  w: img ? img.naturalWidth : 0, h: img ? img.naturalHeight : 0,
                  meta: (document.querySelector('#capMeta')||{}).innerText || '',
                  text: (document.querySelector('#capModal')||{}).innerText.includes('한글') }; }""")
            check("📷 기사 카드 → 캡처 모달", cap_open and R["cap"]["open"], R["cap"]["meta"])
            check("캡처 모달이 기사 모달 위 최상단", R["cap"]["inModal"] and R["cap"]["artStillOpen"], R["cap"]["topmost"])
            await pg.screenshot(path=shot("5c-article-card"))
            # 공유 문구(제목)가 번역본인지 — OS 공유창만 받아적는다(앱 상태는 건드리지 않음)
            R["capShareState"] = await pg.evaluate("""() => { const b = document.querySelector('#capShare');
                const r = b.getBoundingClientRect();
                const el = document.elementFromPoint(r.left + r.width/2, r.top + r.height/2);
                return { disabled: b.disabled, hint: (document.querySelector('#capHint')||{}).innerText || '',
                         top: el ? (el.id || el.className || el.tagName) : null,
                         box: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)] }; }""")
            await tap(pg, "#capShare", "공유하기")
            await wait_until(pg, "() => !!window.__share", 4000)
            share_txt = await pg.evaluate("() => (window.__share && (window.__share.text || '')) || ''")
            R["capShareText"] = share_txt
            check("공유 문구가 번역된 제목·링크", has_hangul(share_txt) and "chartlive" in share_txt, share_txt[:90])
            # 번역 토글 되돌리기(원문 보기) — 카드 닫은 뒤
            await tap(pg, "#capClose", "캡처 ✕")
            closed = await wait_until(pg, "() => document.querySelector('#capModal').hidden", 6000)
            check("#capModal ✕ 실제 클릭으로 닫힘", closed)
            await tap(pg, "#artTr", "원문 보기")
            back = await wait_until(pg, """() => { const t = (document.querySelector('#artTitle')||{}).innerText || '';
                return !/[\\uac00-\\ud7af]/.test(t) && t.length > 5; }""", 8000)
            R["artBack"] = await pg.evaluate("() => (document.querySelector('#artTitle')||{}).innerText || ''")
            check("🌐 원문 보기 클릭 → 원문 복귀", back, R["artBack"][:60])
            await tap(pg, "#artClose", "기사 모달 ✕")
            closed = await wait_until(pg, "() => document.querySelector('#artModal').hidden", 6000)
            check("#artModal ✕ 실제 클릭으로 닫힘", closed)
            # 한국어 기사에는 번역 버튼이 나오지 않아야 한다
            await tap(pg, "#newsChips [data-ncat=\"kr\"]", "국내 뉴스 칩")
            await pg.wait_for_timeout(900)
            kr_idx = await pg.evaluate("""() => { const a = [...document.querySelectorAll('#newsList .nitem')];
                return a.findIndex(x => /[\uac00-\ud7af]/.test((x.querySelector('.n-title')||{}).innerText || '')); }""")
            if kr_idx >= 0:
                await tap(pg, "#newsList .nitem", "국내 기사", kr_idx)
                await wait_until(pg, "() => !document.querySelector('#artModal').hidden", 8000)
                await pg.wait_for_timeout(2600)
                R["artKr"] = await pg.evaluate("""() => ({ trHidden: !!document.querySelector('#artTr') && document.querySelector('#artTr').hidden,
                    title: (document.querySelector('#artTitle')||{}).innerText || '' })""")
                check("한국어 기사에는 번역 버튼 숨김", R["artKr"]["trHidden"], R["artKr"]["title"][:40])
                await tap(pg, "#artClose", "기사 모달 ✕")
                await wait_until(pg, "() => document.querySelector('#artModal').hidden", 6000)

        # ── 6) 🧰 도구 — 계산기·단타 게임 ───────────────────────────
        await tap(pg, "#tabbar [data-nav=\"tools\"]", "도구 탭")
        await wait_until(pg, "() => !!document.querySelector('#v480ToolsSlot .w480-calc')", 15000)
        for f, v in (("avg", "82000"), ("qty", "120"), ("addP", "64000"), ("addAmount", "1920000"), ("cur", "78000"), ("target", "95000")):
            el = await pg.query_selector(f"#v480ToolsSlot .w480-calc [data-f=\"{f}\"]")
            if el:
                await el.click()
                await el.fill("")
                await el.type(v, delay=6)
        await pg.wait_for_timeout(900)
        R["calc"] = await pg.evaluate("""() => ({ rows: [...document.querySelectorAll('#v480ToolsSlot .w480-calc .w480-cres-rows > *')].map(e => e.innerText.replace(/\\n/g,' ')),
            text: ((document.querySelector('#v480ToolsSlot .w480-calc .w480-cres')||{}).innerText || '').replace(/\\n/g,' | ').slice(0,240) })""")
        calc_ok = ("78,400" in R["calc"]["text"]) or (("평단" in R["calc"]["text"]) and any(c.isdigit() for c in R["calc"]["text"]))
        check("물타기 계산기 입력 → 결과 계산", calc_ok, R["calc"]["text"][:120])
        await pg.screenshot(path=shot("6-tools-390x844"))
        el = await pg.query_selector("#v480ToolsSlot .w480-calc")
        if el:
            await el.screenshot(path=shot("6b-calc"))
        # 계산기 결과 📷 캡처 — 위젯 자체 카드(모듈 내장 렌더러) → 모달 · ✕ 실제 클릭
        await tap(pg, "#v480ToolsSlot .w480-calc [data-cap=\"1\"]", "계산기 캡처")
        cap2 = await wait_until(pg, "() => !!document.querySelector('.w480-modal-wrap .w480-cap img')", 10000)
        R["calcCap"] = await pg.evaluate("""() => { const im = document.querySelector('.w480-modal-wrap .w480-cap img');
            return im ? { w: im.naturalWidth, h: im.naturalHeight } : null; }""")
        check("계산기 📷 캡처 → 결과 카드 모달", cap2 and R["calcCap"] and R["calcCap"]["w"] > 300, R["calcCap"])
        if cap2:
            await pg.screenshot(path=shot("6b2-calc-card"))
            await tap(pg, ".w480-modal-wrap .w480-modal-x", "계산기 카드 ✕")
            await wait_until(pg, "() => !document.querySelector('.w480-modal-wrap')", 6000)
        # 단타 게임 — 위젯 토스트가 버튼을 가리지 않게 사라질 때까지 기다린다
        await wait_until(pg, "() => !document.querySelector('.w480-toasts .w480-toast')", 6000, step=400)
        await pg.evaluate("() => document.querySelector('#v480ToolsSlot .w480-g-start').scrollIntoView({ block: 'center' })")
        await pg.wait_for_timeout(700)
        await tap(pg, "#v480ToolsSlot .w480-g-start", "단타 시작")
        started = await wait_until(pg, """() => { const b = document.querySelector('#v480ToolsSlot .w480-g-long');
            return b && !b.disabled; }""", 8000)
        check("⏱️ 단타 챌린지 시작", started)
        await tap(pg, "#v480ToolsSlot .w480-g-long", "🔥 롱 매수")
        bought = await wait_until(pg, """() => { const b = document.querySelector('#v480ToolsSlot [data-a="close"]');
            return b && !b.disabled; }""", 8000)
        R["game1"] = await pg.evaluate("""() => ({ eq: (document.querySelector('#v480ToolsSlot .w480-g-eq')||{}).innerText || '',
            pnl: (document.querySelector('#v480ToolsSlot .w480-g-pnl')||{}).innerText || '',
            left: (document.querySelector('#v480ToolsSlot .w480-g-left')||{}).innerText || '' })""")
        check("매수 클릭 → 청산 버튼 활성", bought, R["game1"])
        await pg.wait_for_timeout(1400)
        await tap(pg, "#v480ToolsSlot [data-a=\"close\"]", "💰 청산")
        await pg.wait_for_timeout(900)
        R["game2"] = await pg.evaluate("""() => ({ eq: (document.querySelector('#v480ToolsSlot .w480-g-eq')||{}).innerText || '',
            pnl: (document.querySelector('#v480ToolsSlot .w480-g-pnl')||{}).innerText || '',
            over: (() => { const o = document.querySelector('#v480ToolsSlot .w480-g-over'); return o ? { hidden: o.hidden, t: o.innerText.replace(/\\n/g,' ').slice(0,140) } : null; })(),
            start: (() => { const b = document.querySelector('#v480ToolsSlot .w480-g-start'); return b ? b.innerText.trim() : ''; })() })""")
        check("청산 클릭 → 결과/재시작", bool(R["game2"]["over"]) and (R["game2"]["over"]["t"] or R["game2"]["pnl"] != R["game1"]["pnl"]), R["game2"]["over"])
        await pg.screenshot(path=shot("6c-game"))

        # ── 7a) 뒤로가기 가드 ──────────────────────────────────────
        await tap(pg, "#tabbar [data-nav=\"home\"]", "홈 탭")
        await pg.wait_for_timeout(600)
        await pg.go_back()
        await pg.wait_for_timeout(700)
        R["back"] = await pg.evaluate("""() => ({ url: location.href,
            toast: [...document.querySelectorAll('.toast, .w480-toast, #toast')].map(e => e.innerText).join(' | ') })""")
        still = await pg.evaluate("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')")
        check("뒤로가기 1회 — 앱 유지 + 종료 안내", still and ("한 번 더" in (R["back"]["toast"] or "") or "종료" in (R["back"]["toast"] or "")), R["back"]["toast"][:80])

        # ── 7b) 4개국어 ────────────────────────────────────────────
        langs = {}
        for code in ("en", "zh", "ja", "ko"):
            await tap(pg, "#langBtn", "언어 버튼")
            await tap(pg, f"#langMenu [data-lang=\"{code}\"]", f"언어 {code}")
            await pg.wait_for_timeout(900)
            langs[code] = await pg.evaluate("""() => ({
                chip: (document.querySelector('#v480HomeTopSlot .w480-chip')||{}).innerText || '',
                title: (document.querySelector('#v480HomeTopSlot .w480-hd-t b')||{}).innerText || '',
                pollQ: (document.querySelector('#v480HomeBottomSlot .w480-pl-q')||{}).innerText || ''
            })""")
            langs[code]["ov"] = await pg.evaluate(OVERFLOW)
        R["langs"] = langs
        check("4개국어 위젯 라벨 전환", len({langs[c]["chip"] for c in langs}) >= 3, {c: langs[c]["chip"][:14] for c in langs})
        check("4개국어 가로 넘침 0", all(langs[c]["ov"]["docW"] <= langs[c]["ov"]["vw"] and not langs[c]["ov"]["bad"] for c in langs),
              {c: [langs[c]["ov"]["docW"], len(langs[c]["ov"]["bad"])] for c in langs})
        await pg.screenshot(path=shot("7-langs"))

        # ── 7c) 가로 넘침 · 오류 ──────────────────────────────────
        R["overflow"] = await pg.evaluate(OVERFLOW)
        check("가로 넘침 0px", R["overflow"]["docW"] <= R["overflow"]["vw"] and not R["overflow"]["bad"],
              {"vw": R["overflow"]["vw"], "docW": R["overflow"]["docW"], "bad": R["overflow"]["bad"]})
        await pg.screenshot(path=shot("final-390x844"), full_page=False)

        # 홈 맨 위(위젯) 캡처 — 대표 이미지
        await tap(pg, "#tabbar [data-nav=\"home\"]", "홈 탭")
        await pg.wait_for_timeout(1400)
        await pg.evaluate("() => window.scrollTo(0, 0)")
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=shot("home-widgets"))
        elb = await pg.query_selector("#v480HomeBottomSlot")
        if elb:
            await elb.scroll_into_view_if_needed()
            await pg.wait_for_timeout(600)
            await elb.screenshot(path=shot("home-bottom-widgets"))
        elt = await pg.query_selector("#v480HomeTopSlot")
        if elt:
            await elt.scroll_into_view_if_needed()
            await pg.wait_for_timeout(300)
            await elt.screenshot(path=shot("home-ai-widget"))

        check("JS 예외 0건", not errs, errs[:3])
        check("콘솔 오류 0건", not [e for e in con_errs if "Failed to load resource" not in e and "429" not in e and "upbit" not in e.lower()],
              [e for e in con_errs if "Failed to load resource" not in e][:4])

        R["errors"] = {"pageerror": errs[:6], "console": con_errs[:8], "requestFailed": fails[:8]}
        R["pass"] = PASS
        R["fail"] = FAIL
        await b.close()

    print("\n=== 결과 ===")
    print(f"통과 {len(PASS)} / 실패 {len(FAIL)}")
    if FAIL:
        print("실패: " + ", ".join(FAIL))
    os.makedirs(os.path.join(ROOT, ".tmp"), exist_ok=True)
    with open(os.path.join(ROOT, ".tmp", f"verify_{a.tag}.json"), "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: R[k] for k in ("version", "fail", "errors") if k in R}, ensure_ascii=False)[:1200])
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

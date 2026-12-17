#!/usr/bin/env python3
"""v4.8.0 파트3 검증 — 390×844 모바일(로컬 서버).

  1) 📊 매매동향 직관성 개편 — 차트 위 고정 색 범례(개인·외국인·기관), 큰 숫자 요약 카드,
     '오늘(장중 흐름)' 안내 띠(장중 시계열이 없으면 오늘 하루 3주체 막대), 큰 글자 툴팁(누르면 값),
     종목 상세 누적 추세 끝점 축약 표기(+1,760만), 오늘/일별/주별/월별 전환
  2) 📱 안드로이드 뒤로가기 가드 — #app 해시 + 사용자 제스처 재장착(한 번에 꺼지지 않음)
  3) 📅 캘린더 지표 요약 모달 — 무엇을 보는 지표 · 숫자 비교 · 시장 영향, 닫기/배경/뒤로가기
  4) ⚡ 첫 화면 체감 속도 — 스켈레톤 1차 표시 + 무거운 데이터 후속 로드(성능 마크)
  5) 💾 (긴급) DRAM 현물가 차트 — #dramClose·#dramBack 로 닫힘, 누르면 로컬 시드로 즉시 1차 렌더
  6) 가로 넘침 0px · JS 예외 0건 → screenshots/v480p3-*.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v480p3.py --local
"""
import argparse, asyncio, functools, http.server, json, os, socketserver, threading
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
      bad.push({ tag: el.tagName, cls: String(el.className).slice(0, 40), id: el.id,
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


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ✔ " if ok else "  ✘ ") + name + (("  → " + str(detail)) if detail else ""))


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8910)
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    R = {"base": base}

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
        pg = await ctx.new_page()
        errs, fails = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("requestfailed", lambda r: fails.append(r.url[:110]))
        await pg.goto(base, wait_until="load")

        # ── 4) 첫 화면: 스켈레톤 → 값 → 성능 마크 ─────────────────────
        skel = await pg.evaluate("""() => ({
          skeletons: document.querySelectorAll('#hQuick .skel, #hTkTrack .skel').length,
          cards: document.querySelectorAll('#hQuick .qc').length
        })""")
        t0 = asyncio.get_event_loop().time()
        first_quote = None
        for _ in range(120):
            await pg.wait_for_timeout(100)
            if await pg.evaluate("() => document.querySelectorAll('#hQuick .q-p:not(.skel)').length >= 4"):
                first_quote = round(asyncio.get_event_loop().time() - t0, 2)
                break
        paints = await pg.evaluate("() => performance.getEntriesByType('paint').map(e => [e.name, Math.round(e.startTime)])")
        marks = await pg.evaluate("() => Object.fromEntries(performance.getEntriesByType('mark').filter(m=>m.name.startsWith('ml:')).map(m => [m.name, Math.round(m.startTime)]))")
        R["firstPaint"] = {"skeletons": skel["skeletons"], "cards": skel["cards"], "firstQuoteAfter": first_quote, "paints": paints, "marks": marks}
        await pg.wait_for_timeout(3500)
        # ── 1) 홈 매매동향 ───────────────────────────────────────────
        for _ in range(40):
            await pg.wait_for_timeout(400)
            if await pg.evaluate("() => !!document.querySelector('#hTrCv') && document.querySelectorAll('#hTrend .trbg').length === 3"):
                break
        R["homeTrend"] = await pg.evaluate("""() => ({
          legend: [...document.querySelectorAll('#hTrend .trlg-i')].map(e => e.innerText.trim()),
          legendVisible: (() => { const e = document.querySelector('#hTrend .trlg'); if (!e) return false;
            const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; })(),
          bigCards: [...document.querySelectorAll('#hTrend .trbg')].map(e => ({ k: e.className, v: e.querySelector('b').innerText })),
          caption: (document.querySelector('#hTrend .trbig-d') || {}).innerText || '',
          banner: (document.querySelector('#hTrend .trvb') || {}).innerText || '',
          badges: [...document.querySelectorAll('#hTrend .trm .trm-v')].map(e => ({ cls: e.className, t: e.innerText })),
          dots: [...document.querySelectorAll('#hTrend .trm .trm-k .td')].slice(0, 3).map(e => getComputedStyle(e).backgroundColor),
          canvas: !!document.querySelector('#hTrCv').width,
          view: MKT_TREND.view
        })""")
        await pg.screenshot(path=os.path.join(OUT, "v480p3-home-390x844.png"))
        el = await pg.query_selector("#hTrendSec")
        if el:
            await el.screenshot(path=os.path.join(OUT, "v480p3-home-trend.png"))

        # 툴팁
        await pg.evaluate("""() => { const cv = document.querySelector('#hTrCv'); const r = cv.getBoundingClientRect();
          cv.dispatchEvent(new PointerEvent('pointerdown', { clientX: r.left + r.width * 0.5, clientY: r.top + r.height * 0.5, pointerType: 'touch', bubbles: true })); }""")
        await pg.wait_for_timeout(350)
        R["tip"] = await pg.evaluate("""() => { const t = document.querySelector('#hTrTip');
          if (!t || t.hidden) return { open: false };
          const rows = [...t.querySelectorAll('.tr')];
          return { open: true, label: (t.querySelector('b') || {}).innerText || '',
                   rows: rows.map(r => r.innerText.replace(/\\n/g, ' ')),
                   fs: rows.length ? parseFloat(getComputedStyle(rows[0].querySelector('b')).fontSize) : 0,
                   sel: !!document.querySelector('#hTrCv').__trSel, w: Math.round(t.getBoundingClientRect().width) }; }""")
        el = await pg.query_selector("#hTrendSec")
        if el:
            await el.screenshot(path=os.path.join(OUT, "v480p3-trend-tooltip.png"))

        # 보기 전환 — 오늘/일별/주별/월별
        views = {}
        for v in ("day", "week", "month", "today"):
            await pg.evaluate(f"""() => {{ const b = document.querySelector('#hTrend [data-trvw="{v}"]'); b && b.click(); }}""")
            await pg.wait_for_timeout(2600 if v != "today" else 1200)
            views[v] = await pg.evaluate("""() => ({
              banner: (document.querySelector('#hTrend .trvb') || {}).innerText || '',
              slots: (document.querySelector('#hTrCv').__trSlots || []).length,
              first: ((document.querySelector('#hTrCv').__trSlots || [])[0] || {}).label || '',
              big: [...document.querySelectorAll('#hTrend .trbg b')].map(e => e.innerText),
              cap: (document.querySelector('#hTrend .trbig-d') || {}).innerText || ''
            })""")
            if v == "day":
                el = await pg.query_selector("#hTrendSec")
                if el:
                    await el.screenshot(path=os.path.join(OUT, "v480p3-trend-day.png"))
        R["views"] = views
        R["overflowHome"] = await pg.evaluate(OVERFLOW)
        await pg.evaluate("""() => { const b = document.querySelector('#hTrend [data-trvw="day"]'); b && b.click(); }""")
        await pg.wait_for_timeout(2200)

        # ── 3) 캘린더 지표 모달 ─────────────────────────────────────
        await pg.evaluate("() => setNav('calendar')")
        for _ in range(30):
            await pg.wait_for_timeout(400)
            if await pg.evaluate("() => document.querySelectorAll('#calBody [data-cev]').length > 0"):
                break
        R["calFired"] = await pg.evaluate("""() => {
          const row = [...document.querySelectorAll('#calBody [data-cev]')].find(e => e.__ev && e.__ev.actual);
          if (!row) return null; row.click();
          return { title: (document.querySelector('#calModalTitle') || {}).innerText || '' };
        }""")
        await pg.wait_for_timeout(500)
        R["calModal"] = await pg.evaluate("""() => ({
          open: !document.querySelector('#calModal').hidden,
          backdrop: !document.querySelector('#calBack').hidden,
          title: (document.querySelector('#calModalTitle') || {}).innerText || '',
          sub: (document.querySelector('.calm-sub') || {}).innerText || '',
          when: (document.querySelector('#calModalWhen') || {}).innerText || '',
          heads: [...document.querySelectorAll('#calModalBody .calm-sec h3')].map(e => e.innerText),
          body: [...document.querySelectorAll('#calModalBody .calm-sec p')].map(e => e.innerText),
          nums: [...document.querySelectorAll('#calModalBody .calm-nums b')].map(e => e.innerText),
          verdict: (document.querySelector('.calm-verdict') || {}).innerText || ''
        })""")
        await pg.screenshot(path=os.path.join(OUT, "v480p3-cal-modal.png"))
        R["overflowCal"] = await pg.evaluate(OVERFLOW)
        # 닫기 버튼
        await pg.click("#calModalOk")
        await pg.wait_for_timeout(250)
        R["calClosedOk"] = await pg.evaluate("() => document.querySelector('#calModal').hidden && document.querySelector('#calBack').hidden")
        # 배경 클릭으로 닫기
        await pg.evaluate("""() => { const r = [...document.querySelectorAll('#calBody [data-cev]')].find(e => e.__ev); r && r.click(); }""")
        await pg.wait_for_timeout(300)
        await pg.mouse.click(8, 700)
        await pg.wait_for_timeout(250)
        R["calClosedBack"] = await pg.evaluate("() => document.querySelector('#calModal').hidden")
        # 발표 전 지표(숫자만 있는 행)도 열린다
        R["calPending"] = await pg.evaluate("""() => {
          const r = [...document.querySelectorAll('#calBody [data-cev]')].find(e => e.__ev && !e.__ev.actual && (e.__ev.forecast || e.__ev.previous));
          if (!r) return null; r.click();
          return { lines: [...document.querySelectorAll('#calModalBody .calm-line')].map(e => e.innerText),
                   title: (document.querySelector('#calModalTitle') || {}).innerText || '' };
        }""")
        await pg.evaluate("() => closeCalModal()")

        # 홈 주요 일정 행 → 모달
        await pg.evaluate("() => setNav('home')")
        await pg.wait_for_timeout(900)
        R["homeCalRow"] = await pg.evaluate("""() => {
          const r = document.querySelector('#hCal [data-hcal]');
          if (!r) return null; r.click();
          return { open: !document.querySelector('#calModal').hidden,
                   title: (document.querySelector('#calModalTitle') || {}).innerText || '',
                   hasEv: !!r.__ev };
        }""")
        await pg.evaluate("() => closeCalModal()")

        # ── 2) 뒤로가기 가드 ───────────────────────────────────────
        pre = await pg.evaluate("() => ({ hash: location.hash, ml: !!(history.state && history.state.ml === 1), len: history.length, url: location.href })")
        await pg.evaluate("() => history.back()")
        await pg.wait_for_timeout(450)
        mid = await pg.evaluate("() => ({ hash: location.hash, toast: (document.querySelector('#toast') || {}).innerText || '', nav: state.nav, url: location.href, alive: !!document.querySelector('#view-home') })")
        await pg.wait_for_timeout(2500)
        post = await pg.evaluate("() => ({ hash: location.hash, armed: backGuardState(), ml: !!(history.state && history.state.ml === 1) })")
        R["back"] = {"pre": pre, "mid": mid, "post": post}

        # 오버레이 위에서 뒤로가기 → 모달만 닫힘
        await pg.evaluate("() => setNav('calendar')")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("""() => { const r = [...document.querySelectorAll('#calBody [data-cev]')].find(e => e.__ev); r && r.click(); }""")
        await pg.wait_for_timeout(400)
        await pg.evaluate("() => history.back()")
        await pg.wait_for_timeout(500)
        R["backOverlay"] = await pg.evaluate("""() => ({ modal: !document.querySelector('#calModal').hidden,
          nav: state.nav, hash: location.hash, toast: (document.querySelector('#toast') || {}).innerText || '' })""")
        await pg.evaluate("() => closeCalModal()")

        # ── 1b) 종목 상세 — 누적 추세 축약 라벨 ─────────────────────
        await pg.evaluate("async () => { setNav('market'); await openSheet('samsung'); }")
        for _ in range(40):
            await pg.wait_for_timeout(400)
            if await pg.evaluate("() => document.querySelectorAll('#dTrendSec .trtab tbody tr').length > 0"):
                break
        await pg.wait_for_timeout(700)
        R["sheet"] = await pg.evaluate("""() => ({
          legend: [...document.querySelectorAll('#dTrendSec .trlg-i')].map(e => e.innerText.trim()),
          legendAboveChart: (() => {
            const lg = document.querySelector('#dTrendSec .trlg'); const cv = document.querySelector('#dTrendCv');
            if (!lg || !cv) return false; return lg.getBoundingClientRect().bottom <= cv.getBoundingClientRect().top + 1;
          })(),
          big: [...document.querySelectorAll('#dTrendSec .trbg b')].map(e => e.innerText),
          caption: (document.querySelector('#dTrendSec .trbig-d') || {}).innerText || '',
          banner: (document.querySelector('#dTrendSec .trvb') || {}).innerText || '',
          mode: STK_VIEW.mode, view: STK_VIEW.view
        })""")
        # 누적 추세 끝점 라벨 길이 — 캔버스 오른쪽 밖으로 넘치지 않는지(픽셀 검사)
        R["cumLabels"] = await pg.evaluate("""() => {
          const cv = document.querySelector('#dTrendCv');
          const ctx = cv.getContext('2d');
          const dpr = cv.width / cv.clientWidth;
          const W = cv.width, H = cv.height;
          const d = ctx.getImageData(0, 0, W, H).data;
          // 오른쪽 끝 5px 안에 색 점이 찍혀 있으면 라벨이 잘린 것
          let ink = 0;
          for (let y = 0; y < H; y++) for (let x = W - 3 * dpr; x < W; x++) {
            const i = (y * W + Math.floor(x)) * 4; if (d[i + 3] > 40) ink++;
          }
          const labels = (cv.__trSlots || []).length;
          return { rightEdgeInk: ink, labels, cssW: cv.clientWidth };
        }""")
        sec = await pg.query_selector("#dTrendSec")
        if sec:
            await sec.screenshot(path=os.path.join(OUT, "v480p3-sheet-trend.png"))
        # 누적 추세 숫자 문자열 자체도 확인(캔버스라 DOM 에 없다) — 라벨 폰트 계산 결과로 대체 검증
        R["cumFmt"] = await pg.evaluate("() => [17597638, -22082124, 4296530].map(v => trQty(v))")
        R["overflowSheet"] = await pg.evaluate(OVERFLOW)
        await pg.evaluate("() => closeSheet()")

        # ── 5) DRAM 모달 (긴급) ────────────────────────────────────
        await pg.evaluate("async () => { setNav('market'); selectTab('semi'); }")
        for _ in range(30):
            await pg.wait_for_timeout(400)
            if await pg.evaluate("() => !!document.querySelector('#semiDram [data-dram]')"):
                break
        R["dram"] = await pg.evaluate("""async () => {
          const b = document.querySelector('#semiDram [data-dram]');
          const t0 = performance.now();
          b.click();
          const openMs = Math.round(performance.now() - t0);
          const shown = !document.querySelector('#dramModal').hidden;
          await new Promise(r => setTimeout(r, 150));
          const cv = document.querySelector('#dramCv');
          const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
          let ink = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 8) ink++;
          return { openMs, shown, inkFirstPaint: ink, title: (document.querySelector('#dramTitle') || {}).innerText || '' };
        }""")
        await pg.screenshot(path=os.path.join(OUT, "v480p3-dram.png"))
        await pg.click("#dramClose")
        await pg.wait_for_timeout(250)
        R["dramClose"] = await pg.evaluate("() => document.querySelector('#dramModal').hidden && document.querySelector('#dramBack').hidden")
        # 백드롭으로 닫기
        await pg.evaluate("() => document.querySelector('#semiDram [data-dram]').click()")
        await pg.wait_for_timeout(500)
        await pg.mouse.click(6, 320)
        await pg.wait_for_timeout(250)
        R["dramCloseBack"] = await pg.evaluate("() => document.querySelector('#dramModal').hidden")
        # Escape 로 닫기
        await pg.evaluate("() => document.querySelector('#semiDram [data-dram]').click()")
        await pg.wait_for_timeout(400)
        await pg.keyboard.press("Escape")
        await pg.wait_for_timeout(200)
        R["dramCloseEsc"] = await pg.evaluate("() => document.querySelector('#dramModal').hidden")

        # 가로 넘침 — 시장/도구 탭까지
        await pg.evaluate("() => { setNav('market'); selectTab('idx'); }")
        await pg.wait_for_timeout(1200)
        R["overflowMarket"] = await pg.evaluate(OVERFLOW)
        await pg.evaluate("() => setNav('tools')")
        await pg.wait_for_timeout(900)
        R["overflowTools"] = await pg.evaluate(OVERFLOW)
        await pg.screenshot(path=os.path.join(OUT, "v480p3-tools-390x844.png"))
        # 위젯 마운트 슬롯
        R["slots"] = await pg.evaluate("""() => ({
          homeTop: !!document.querySelector('#v480HomeTopSlot'),
          homeBottom: !!document.querySelector('#v480HomeBottomSlot'),
          tools: !!document.querySelector('#v480ToolsSlot'),
          alert: !!document.querySelector('#alertBtn'),
          emptyHidden: (() => { const e = document.querySelector('#v480HomeTopSlot'); return e ? getComputedStyle(e).display === 'none' : false; })()
        })""")
        R["errors"] = {"pageerror": errs[:6], "pageErrors": await pg.evaluate("() => (window.__errs || []).slice(0, 6)"),
                       "reqFailed": fails[:6]}
        R["version"] = await pg.evaluate("() => VERSION")
        await pg.screenshot(path=os.path.join(OUT, "v480p3-final-390x844.png"))
        await b.close()

    # ── 판정 ──────────────────────────────────────────────────
    print("\n=== v4.8.0 파트3 검증 ===")
    ht, tip, views = R["homeTrend"], R["tip"], R["views"]
    check("홈 매동 — 색 범례(개인·외국인·기관) 고정 표시", ht["legend"] == ["개인", "외국인", "기관"] and ht["legendVisible"], ht["legend"])
    check("홈 매동 — 큰 숫자 요약 카드 3개", len(ht["bigCards"]) == 3 and all(c["v"] for c in ht["bigCards"]), ht["bigCards"])
    check("홈 매동 — 오늘(장중 흐름) 안내 띠", "오늘(장중 흐름)" in ht["banner"], ht["banner"])
    check("홈 매동 — 주체 색 값(노랑/빨강/파랑)", all(any(k in b["cls"] for k in (" p", " f", " o")) for b in ht["badges"]), ht["badges"][:3])
    check("홈 매동 — 범례 점 색 구분", len(set(ht["dots"])) == 3, ht["dots"])
    check("툴팁 — 누르면 열리고 값 13px", tip.get("open") and tip.get("fs", 0) >= 12.5 and len(tip.get("rows", [])) == 3, tip)
    check("보기 전환 — 일별/주별/월별 배너 구분",
          all(views[v]["banner"] for v in ("day", "week", "month", "today")) and
          len({views[v]["banner"].split("\n")[0] for v in ("day", "week", "month")}) == 3,
          {k: views[k]["banner"].split("\n")[0] for k in views})
    check("보기 전환 — 일별 10칸 막대", views["day"]["slots"] == 10, views["day"]["slots"])
    check("가로 넘침 0px — 홈", R["overflowHome"]["bad"] == [], R["overflowHome"])
    cm = R["calModal"]
    check("지표 모달 — 열림(캘린더 행)", cm["open"] and cm["backdrop"] and bool(cm["title"]), cm["title"])
    check("지표 모달 — 무엇/숫자/영향 3단", cm["heads"] and len(cm["heads"]) == 3, cm["heads"])
    check("지표 모달 — 이전/예상/실제 수치", len(cm["nums"]) == 3 and any(cm["nums"]), cm["nums"])
    check("지표 모달 — 비교 해석 문장", any("예상" in t for t in cm["body"]), cm["body"][:2])
    check("지표 모달 — 확인 버튼으로 닫힘", R["calClosedOk"] is True)
    check("지표 모달 — 배경 클릭으로 닫힘", R["calClosedBack"] is True)
    check("지표 모달 — 발표 전 지표도 열림", bool(R["calPending"]), R["calPending"])
    check("지표 모달 — 홈 주요 일정 행에서 열림", bool(R["homeCalRow"] and R["homeCalRow"]["open"]), R["homeCalRow"])
    check("가로 넘침 0px — 캘린더", R["overflowCal"]["bad"] == [], R["overflowCal"])
    bk = R["back"]
    check("뒤로가기 — #app 가드 장착", bk["pre"]["hash"] == "#app" and bk["pre"]["ml"], bk["pre"])
    check("뒤로가기 — 첫 뒤로가기에 앱이 꺼지지 않고 안내", bk["mid"]["alive"] and "한 번 더" in bk["mid"]["toast"], bk["mid"])
    check("뒤로가기 — 2초 뒤 가드 재장착", bk["post"]["armed"] and bk["post"]["hash"] == "#app", bk["post"])
    check("뒤로가기 — 오버레이가 있으면 모달만 닫힘",
          R["backOverlay"]["modal"] is False and R["backOverlay"]["nav"] == "calendar", R["backOverlay"])
    sh = R["sheet"]
    check("종목 상세 — 범례가 차트 위 고정", sh["legend"] == ["개인", "외국인", "기관"] and sh["legendAboveChart"], sh)
    check("종목 상세 — 큰 숫자 요약 카드", len(sh["big"]) == 3, sh["big"])
    check("누적 추세 끝점 축약(+1,760만)", R["cumFmt"] == ["+1,760만", "-2,208만", "+429.7만"], R["cumFmt"])
    check("누적 추세 라벨이 캔버스 밖으로 안 잘림", R["cumLabels"]["rightEdgeInk"] < R["cumLabels"]["cssW"] * 2, R["cumLabels"])
    check("가로 넘침 0px — 종목 상세", R["overflowSheet"]["bad"] == [], R["overflowSheet"])
    dr = R["dram"]
    check("DRAM — 누르면 즉시(≤400ms) 열리고 1차 차트 표시", dr["shown"] and dr["openMs"] <= 400 and dr["inkFirstPaint"] > 500, dr)
    check("DRAM — #dramClose 로 닫힘", R["dramClose"] is True)
    check("DRAM — 백드롭으로 닫힘", R["dramCloseBack"] is True)
    check("DRAM — Escape 로 닫힘", R["dramCloseEsc"] is True)
    check("가로 넘침 0px — 시장/도구", R["overflowMarket"]["bad"] == [] and R["overflowTools"]["bad"] == [],
          [R["overflowMarket"]["bad"], R["overflowTools"]["bad"]])
    sl = R["slots"]
    check("v4.8.0 슬롯 — 홈·도구·헤더 알림 버튼 존재", sl["homeTop"] and sl["homeBottom"] and sl["tools"] and sl["alert"], sl)
    check("첫 화면 — 스켈레톤 1차 표시", R["firstPaint"]["skeletons"] > 0, R["firstPaint"])
    check("첫 화면 — 4개 이상 시세 즉시 표시", (R["firstPaint"]["firstQuoteAfter"] or 99) < 6, R["firstPaint"]["firstQuoteAfter"])
    check("JS 예외 0건", not R["errors"]["pageerror"] and not R["errors"]["pageErrors"], R["errors"])

    print("\n요약:", json.dumps({k: v for k, v in R.items() if k in
          ("version", "firstPaint", "views", "cumFmt", "dram", "back", "slots")}, ensure_ascii=False)[:2200])
    print(f"\n통과 {len(PASS)} · 실패 {len(FAIL)}")
    if FAIL:
        print("실패 항목:", FAIL)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

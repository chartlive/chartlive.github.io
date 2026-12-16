"""v4.0.1 — 실시간 갱신·플래시 중 행 정렬(세로 2줄·칸 폭) 검증

사용:
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_row_layout.py [URL]

검사 항목(모든 탭: idx fut stk cmd fx coin bond watch)
  1) 강제 상승/하락 플래시(fl-up / fl-down) 상태에서
     - 현재가(.px) 아래에 등락(.chg)이 오는 세로 2줄 유지
     - 가격 칸(.r-price) 오른쪽 끝에 .px / .chg 오른쪽 끝 정렬
     - 가격 칸 왼쪽·폭, 스파크라인 위치, 행 높이가 기준값과 동일
     - .px 의 computed display 가 block
  2) 실제 시세 갱신(업비트 WebSocket·CNBC 2초 폴링) 12초 관찰 중 같은 조건 검사
  3) 상세 시트 가격 플래시에서도 기준 기하 유지
출력: 검증 결과 JSON + screenshots/v4-crypto-fixed-390x844.png
"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://dannyyoon7.github.io/market-live/"
SHOT_DIR = os.environ.get("SHOT_DIR", "screenshots")
os.makedirs(SHOT_DIR, exist_ok=True)

TABS = [("idx", "지수"), ("fut", "선물"), ("stk", "주식"), ("cmd", "원자재"),
        ("fx", "환율"), ("coin", "암호화폐"), ("bond", "채권"), ("watch", "관심종목")]

# 행 하나의 기하 정보
ROW_JS = r"""
() => {
  const n = (v) => Math.round((Number(v) || 0) * 100) / 100;
  const rows = [];
  document.querySelectorAll('#list .row').forEach((row) => {
    const px = row.querySelector('.px'), chg = row.querySelector('.chg'), rp = row.querySelector('.r-price');
    if (!px || !chg || !rp) return;
    const a = px.getBoundingClientRect(), b = chg.getBoundingClientRect();
    const c = rp.getBoundingClientRect(), r = row.getBoundingClientRect();
    const sp = row.querySelector('[data-spark]');
    const s = sp ? sp.getBoundingClientRect() : null;
    const flash = /fl-(up|down)/.exec(px.className);
    rows.push({
      id: row.dataset.id, flash: flash ? flash[0] : null,
      disp: getComputedStyle(px).display,
      pxH: n(a.height), pxTop: n(a.top), pxBottom: n(a.bottom), pxRight: n(a.right), pxW: n(a.width),
      chgTop: n(b.top), chgRight: n(b.right), chgW: n(b.width),
      rpLeft: n(c.left), rpW: n(c.width), rpRight: n(c.right), rowH: n(r.height),
      sparkLeft: s ? n(s.left) : null,
    });
  });
  return rows;
}
"""

# 각 행에 상승/하락 가격 변동을 실제로 발생시켜 플래시를 건다
FORCE_JS = r"""
(dir) => {
  const bumped = [];
  document.querySelectorAll('#list .row').forEach((row) => {
    const id = row.dataset.id, q = state.quotes[id];
    if (!q || !isNum(q.p)) return;
    const step = Math.abs(q.p) * 0.004 || 1;
    q.p = dir > 0 ? q.p + step : q.p - step;
    bumped.push(id);
  });
  paint();
  return bumped;
}
"""

def check(before, during, label, problems):
    """기준(before) 대비 플래시 중(during) 기하가 그대로인지 검사"""
    bmap = {x["id"]: x for x in before}
    checked = 0
    for d in during:
        if not d["flash"]:
            continue
        b = bmap.get(d["id"])
        if not b:
            continue
        checked += 1
        bad = []
        if d["disp"] != "block":
            bad.append(f".px display={d['disp']}")
        if not (d["chgTop"] >= d["pxBottom"] - 0.5):
            bad.append(f"세로 2줄 아님(py bottom {d['pxBottom']} > chg top {d['chgTop']})")
        if abs(d["rpRight"] - d["pxRight"]) > 1.2 or abs(d["rpRight"] - d["chgRight"]) > 1.2:
            bad.append(f"오른쪽 정렬 어긋남(rp {d['rpRight']} / px {d['pxRight']} / chg {d['chgRight']})")
        if abs(d["rpLeft"] - b["rpLeft"]) > 0.6 or abs(d["rpW"] - b["rpW"]) > 0.6:
            bad.append(f"가격 칸 폭 변화(left {b['rpLeft']}→{d['rpLeft']}, w {b['rpW']}→{d['rpW']})")
        if abs(d["rowH"] - b["rowH"]) > 0.6:
            bad.append(f"행 높이 변화({b['rowH']}→{d['rowH']})")
        if b["sparkLeft"] is not None and d["sparkLeft"] is not None and abs(d["sparkLeft"] - b["sparkLeft"]) > 0.6:
            bad.append(f"스파크라인 위치 변화({b['sparkLeft']}→{d['sparkLeft']})")
        if d["pxH"] > b["pxH"] + 0.6:
            bad.append(f"현재가 높이 변화({b['pxH']}→{d['pxH']})")
        if bad:
            problems.append({"tab": label, "id": d["id"], "issues": bad})
    return checked

async def main():
    problems, report = [], {"url": URL, "tabs": {}}
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  locale="ko-KR", has_touch=True)
        pg = await ctx.new_page()
        errs, net = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:180]))
        pg.on("response", lambda r: net.append((r.status, r.url.split("?")[0][:90])) if r.status >= 400 else None)
        await pg.goto(URL, wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(4000)
        report["ver"] = await pg.evaluate("() => document.querySelector('#verLine')?.textContent")
        report["css"] = await pg.evaluate("() => Array.from(document.styleSheets).map(s => s.href).filter(Boolean)")

        for tab, label in TABS:
            if tab == "watch":
                await pg.evaluate("() => { if (!state.watch.length) { state.watch = ['btc','kospi','samsung','usdkrw']; LS.set(KEY.watch, state.watch); } }")
            await pg.evaluate("(t) => { state.tab = t; renderList(); }", tab)
            await pg.wait_for_timeout(900)
            before = await pg.evaluate(ROW_JS)
            n_up = check(before, await pg.evaluate("(async () => { %s; return %s; })()" % (FORCE_JS % 1, ROW_JS)), label, problems)
            await pg.wait_for_timeout(80)
            n_dn = check(before, await pg.evaluate("(async () => { %s; return %s; })()" % (FORCE_JS % -1, ROW_JS)), label, problems)
            after = await pg.evaluate(ROW_JS)
            # 플래시가 끝난 뒤 기준값으로 정확히 돌아오는지
            stable = all(
                abs(x["rpLeft"] - {y["id"]: y for y in before}[x["id"]]["rpLeft"]) < 0.6 and
                abs(x["rowH"] - {y["id"]: y for y in before}[x["id"]]["rowH"]) < 0.6
                for x in after if x["id"] in {y["id"] for y in before}
            )
            report["tabs"][label] = {"rows": len(before), "flashUp": n_up, "flashDown": n_dn, "stableAfter": stable}
            for it in before:
                it.pop("flash", None)

        # ── 실제 시세 갱신 관찰 (코인 12초, 선물·환율 6초) ──
        for tab, label, secs in (("coin", "암호화폐", 12), ("fut", "선물", 6), ("fx", "환율", 6)):
            await pg.evaluate("(t) => { state.tab = t; renderList(); }", tab)
            await pg.wait_for_timeout(1200)
            base = await pg.evaluate(ROW_JS)
            seen, checks = 0, 0
            for _ in range(int(secs / 0.1)):
                snap = await pg.evaluate(ROW_JS)
                if any(x["flash"] for x in snap):
                    seen += 1
                    checks += check(base, snap, label + "·실시간", problems)
                await pg.wait_for_timeout(100)
            report.setdefault("live", {})[label] = {"flashSamples": seen, "rowChecks": checks,
                                                    "src": await pg.evaluate("() => state.quotes.btc?.src || ''")}

        # ── 상세 시트 가격 플래시 ──
        await pg.evaluate("() => { state.tab = 'coin'; renderList(); openSheet('btc'); }")
        await pg.wait_for_timeout(1500)
        sheet0 = await pg.evaluate("""() => { const e = document.querySelector('#dPrice .d-px');
            const r = e.getBoundingClientRect(), g = document.querySelector('#dPrice .d-chg').getBoundingClientRect();
            return {w: r.width, h: r.height, left: r.left, chgLeft: g.left, chgTop: g.top}; }""")
        bad_sheet = 0
        for i in range(12):
            res = await pg.evaluate("""(dir) => { const q = state.quotes.btc; q.p = q.p * (dir > 0 ? 1.002 : 0.998);
                paint(); const e = document.querySelector('#dPrice .d-px');
                const r = e.getBoundingClientRect(), g = document.querySelector('#dPrice .d-chg').getBoundingClientRect();
                return {flash: /fl-(up|down)/.test(e.className), disp: getComputedStyle(e).display,
                        w: r.width, h: r.height, left: r.left, chgLeft: g.left, chgTop: g.top}; }""", 1 if i % 2 == 0 else -1)
            if res["flash"] and (res["disp"] != "block" or abs(res["h"] - sheet0["h"]) > 0.6):
                bad_sheet += 1
            await pg.wait_for_timeout(120)
        report["sheet"] = {"baseH": sheet0["h"], "flashBroken": bad_sheet}
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(400)

        # ── 스크린샷: 코인 탭, 상승 플래시가 걸린 순간 ──
        await pg.evaluate("() => { state.tab = 'coin'; renderList(); }")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("(async () => { %s; return 1; })()" % (FORCE_JS % 1))
        await pg.wait_for_timeout(60)
        shot = f"{SHOT_DIR}/v4-crypto-fixed-390x844.png"
        await pg.screenshot(path=shot)
        report["screenshot"] = shot
        report["flashInShot"] = await pg.evaluate("() => document.querySelectorAll('#list .px.fl-up, #list .px.fl-down').length")

        report["pageErrors"] = errs
        report["http4xx"] = net[:10]
        report["runtimeErrs"] = await pg.evaluate("() => (window.__errs || []).slice(0, 5)")
        await b.close()

    report["problems"] = problems
    report["ok"] = len(problems) == 0 and report["sheet"]["flashBroken"] == 0
    print(json.dumps(report, ensure_ascii=False, indent=1))
    sys.exit(0 if report["ok"] else 1)

asyncio.run(main())

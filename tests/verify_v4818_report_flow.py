#!/usr/bin/env python3
"""v4.8.18 검수 — 📊 시황 리포트 '투자자별 수급' 표에 코스피200 선물(FUT) 행 추가.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4818_report_flow.py

검수 항목
  1) 버전 — app.js v4.8.18 · index.html ?v=4.8.18 · sw.js ml-v4.8.18 · 워커 flF/flow.futures
  2) 라이브 오늘(2026-12-18) 국장 마감(close) 리포트 모달 —
     '투자자별 수급' 4열 표 3행: 코스피 · 코스닥 · 선물(코스피200 선물)
     · 선물 행 값 = 외국인 6,222억원 순매수 · 기관 8,996억원 순매도 · 개인 2,646억원 순매수 (FUT 사실값과 일치)
     · 표 가로 넘침 0 · 행 겹침 0
  3) 복사 텍스트(buildShareText)에 '선물 수급: 외국인 ...' 포함
  4) 공유 대시보드 카드(buildCardCanvases) — 1장 1440×H(≤1900) · 선물 행 표시 · 잘림/겹침 0
  5) 다른 타임(pre) 카드 회귀 — 2행 표도 1장 ≤1900 · 잘림/겹침 0
  6) JS 예외 0 · 콘솔 오류 0(외부 429 제외)
"""
import argparse, asyncio, base64, json, os, sys, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL = [], []
T0 = time.time()
R = {}


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)[:260]) if detail != "" else ""))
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
                    await pg.wait_for_timeout(100)
                    await el.click()
                    return True
        except Exception:
            pass
        await pg.wait_for_timeout(250)
    return False


def save_data_url(url, path):
    with open(path, "wb") as f:
        f.write(base64.b64decode(url.split(",", 1)[1]))


CARD_JS = """(rep) => {
    const T = ML_V483._test, cvs = T.buildCardCanvases(rep), pg = cvs._pages[0], cv = cvs[0];
    const W = 1440, PAD = 48;
    const mc = document.createElement('canvas'); mc.width = W; mc.height = 10; const m = mc.getContext('2d');
    const fontOf = f => { const mm = String(f).match(/^(\\d+)\\s+([\\d.]+)px/); return { w: mm ? +mm[1] : 400, s: mm ? +mm[2] : 20 }; };
    const boxes = [], clip = [], ov = [];
    pg.ops.forEach(op => {
        if (op.k === 't' || op.k === 'r') {
            const fs0 = fontOf(op.f); m.font = op.f;
            const txt = String(op.t); const tw = m.measureText(txt).width;
            let x0 = op.x;
            if (op.k === 't' && op.a === 'center') x0 = op.x - tw / 2;
            else if (op.k === 't' && op.a === 'right') x0 = op.x - tw;
            const y0 = op.y - fs0.s * 0.82, y1 = op.y + fs0.s * 0.18;
            if (x0 < PAD - 2.5 || x0 + tw > W - PAD + 2.5 || y1 > cv.height + 1 || y0 < 0) clip.push({ t: txt.slice(0, 30), x0: Math.round(x0), x1: Math.round(x0 + tw), y0: Math.round(y0), y1: Math.round(y1) });
            boxes.push({ x0, x1: x0 + tw, y0, y1, t: txt.slice(0, 26) });
        }
    });
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
        const A = boxes[i], B = boxes[j];
        const dx = Math.min(A.x1, B.x1) - Math.max(A.x0, B.x0);
        const dy = Math.min(A.y1, B.y1) - Math.max(A.y0, B.y0);
        if (dx > 4 && dy > 4) ov.push({ a: A.t, b: B.t, dx: Math.round(dx), dy: Math.round(dy), y: Math.round(A.y0) });
    }
    const allTxt = pg.ops.filter(o => o.k === 't' || o.k === 'r').map(o => String(o.t)).join(' | ');
    const rects = pg.ops.filter(o => o.k === 'rect');
    const rectOut = rects.filter(o => o.x < 0 || o.x + o.w > W + 0.5 || o.y < 0 || o.y + o.h > cv.height - 1).length;
    return {
        n: cvs.length, w: cv.width, h: cv.height, calcH: pg.h, cfg: pg.cfg, leftEnd: pg.leftEnd, rightEnd: pg.rightEnd,
        clip, ov: ov.slice(0, 6), rectOut, allTxt, kind: pg.kind, url: cv.toDataURL('image/png'),
        rep: { type: rep.type, date: rep.date, title: rep.title, strategy: rep.strategy || '', source: rep.source },
    };
}"""


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--tag", default="v4818-rpt")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    shot = lambda n: os.path.join(OUT, f"{a.tag}-{n}.png")
    R["base"] = a.base

    app_js = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    idx_html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw_js = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    rpt_js = open(os.path.join(ROOT, "v483_report.js"), encoding="utf-8").read()
    wrk = open(os.path.join(ROOT, "worker", "index.js"), encoding="utf-8").read()
    check("app.js VERSION v4.8.18", "const VERSION = 'v4.8.18';" in app_js, "")
    check("index.html ?v=4.8.18 · 옛 ?v=4.8.17 없음", "app.js?v=4.8.18" in idx_html and "?v=4.8.17" not in idx_html, "")
    check("sw.js VERSION ml-v4.8.18 · 변경 주석", "const VERSION = 'ml-v4.8.18';" in sw_js and "v4.8.18:" in sw_js, "")
    check("worker — flF 수집 · flow.futures · [flK, flQ, flF] · AI dataForAi 선물", all(k in wrk for k in ("flFraw", "futures: flowOf(flF", "[flK, flQ, flF]", "선물: facts.flow.futures")), "")
    check("v483_report.js — parseFlowLine 선물 · flowRows 3행", "코스피200\\s*선물" in rpt_js and "flowRows.slice(0, 3)" in rpt_js, "")

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, permissions=[])
        pg = await ctx.new_page()
        errs, con = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("console", lambda m: con.append(m.text[:200]) if m.type == "error" else None)
        await pg.goto(a.base, wait_until="domcontentloaded")
        await wait_until(pg, "() => !!document.querySelector('#reportBanner')", 30000)
        await wait_until(pg, "() => { const s=document.querySelector('#reportBannerSum'); return s && s.textContent.trim() && !/불러오는 중/.test(s.textContent); }", 30000)
        await pg.wait_for_timeout(500)

        v = await pg.evaluate("() => ({ app: (typeof VERSION==='string'?VERSION:'?'), rv: window.ML_V483 && ML_V483.version })")
        R["version"] = v
        check("런타임 — app v4.8.18", v.get("app") == "v4.8.18", v)

        ok_open = await tap(pg, "#reportBanner")
        ok_modal = await wait_until(pg, "() => { const m=document.querySelector('#reportModal'); return m && !m.hidden && document.querySelectorAll('#reportMetrics .w483-mc').length>0; }", 30000)
        check("홈 배너 클릭 → 리포트 모달 열림", ok_open and ok_modal, "")

        # 오늘 국장 마감(close) 탭 로드
        ok_tab = await tap(pg, '#reportModal [data-rtab="close"]')
        ok_close = await wait_until(pg, "() => { const c = ML_V483.state.cur; return c && c.ok && c.report && c.report.type === 'close' && c.report.date === '2026-12-18' && document.querySelectorAll('#reportBody .w483-flow tbody tr').length > 0; }", 40000)
        await pg.wait_for_timeout(500)
        check("오늘(2026-12-18) 국장 마감 리포트 로드", ok_tab and ok_close, "")

        rep = await pg.evaluate("() => ML_V483.state.cur.report")
        R["rep"] = {"date": rep.get("date"), "type": rep.get("type"), "source": rep.get("source"), "generatedAt": rep.get("generatedAt")}
        fut = ((rep.get("facts") or {}).get("flow") or {}).get("futures") or {}
        R["facts_flow_futures"] = fut
        check("facts.flow.futures 존재 — 20261218 · 외국인 6222 · 기관 -8996 · 개인 2646",
              fut.get("date") == "20261218" and fut.get("foreign") == 6222 and fut.get("institution") == -8996 and fut.get("personal") == 2646, fut)

        flow = await pg.evaluate("""() => {
            const tbl = document.querySelector('#reportBody .w483-flow');
            if (!tbl) return null;
            const wrap = tbl.closest('.w483-tblwrap');
            const rows = [...tbl.querySelectorAll('tbody tr')].map(tr => ({
                market: tr.querySelector('td.nm').textContent.trim(),
                cells: [...tr.querySelectorAll('td.r')].map(td => td.textContent.replace(/\\s+/g, ' ').trim()),
            }));
            const cap = tbl.closest('.w483-tblock') ? tbl.closest('.w483-tblock').querySelector('.w483-tcap').textContent.trim() : '';
            const ths = [...tbl.querySelectorAll('thead th')].map(th => th.textContent.trim());
            return { rows, cap, ths, overflowX: wrap ? wrap.scrollWidth - wrap.clientWidth : -1,
                     tableW: Math.round(tbl.getBoundingClientRect().width), wrapW: wrap ? Math.round(wrap.getBoundingClientRect().width) : 0 };
        }""")
        R["flow_table"] = flow
        rows = (flow or {}).get("rows") or []
        check("모달 '투자자별 수급' 4열 표 — 시장/외국인/기관/개인 헤더",
              flow and flow["ths"] == ["시장", "외국인", "기관", "개인"], flow and flow["ths"])
        check("표 3행 — 코스피 · 코스닥 · 선물 순서", [r["market"] for r in rows] == ["코스피", "코스닥", "선물"], [r["market"] for r in rows])
        if len(rows) >= 3:
            sf = rows[2]["cells"]
            check("선물 행 — 외국인 6,222억원 순매수 · 기관 8,996억원 순매도 · 개인 2,646억원 순매수",
                  len(sf) == 3 and "6,222억원" in sf[0] and "순매수" in sf[0] and "8,996억원" in sf[1] and "순매도" in sf[1] and "2,646억원" in sf[2] and "순매수" in sf[2], sf)
        else:
            check("선물 행 값", False, rows)
        check("표 가로 넘침 0", flow and flow["overflowX"] <= 0, flow and (flow["overflowX"], flow["tableW"], flow["wrapW"]))

        # 모달 스크린샷 — 수급 표가 보이게 스크롤
        await pg.evaluate("() => { const t = document.querySelector('#reportBody .w483-flow'); if (t) t.scrollIntoView({ block: 'center' }); }")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=shot("modal-flow"))
        print("  saved:", shot("modal-flow"))
        # 표 요소만 크게
        try:
            el = await pg.query_selector("#reportBody .w483-tblock")
            if el:
                await el.screenshot(path=shot("flow-table"))
                print("  saved:", shot("flow-table"))
        except Exception as e:
            print("  table elem shot skipped:", e)

        # 복사 텍스트
        ctext = await pg.evaluate("() => ML_V483._test.buildShareText(ML_V483.state.cur.report)")
        R["copy_has_fut"] = "선물 수급: 외국인 6,222억원 순매수 · 기관 8,996억원 순매도 · 개인 2,646억원 순매수" in ctext
        with open(os.path.join(OUT, f"{a.tag}-copy.txt"), "w", encoding="utf-8") as fh:
            fh.write(ctext)
        check("복사 텍스트 — '선물 수급: 외국인 6,222억원 순매수 · 기관 8,996억원 순매도 · 개인 2,646억원 순매수'",
              R["copy_has_fut"] and "코스피 수급:" in ctext and "코스닥 수급:" in ctext,
              [l for l in ctext.split("\n") if "수급" in l][:4])

        # 공유 대시보드 카드
        card = await pg.evaluate(CARD_JS, rep)
        R["card"] = {k: card[k] for k in ("n", "w", "h", "calcH", "cfg", "leftEnd", "rightEnd", "kind", "rectOut")}
        R["card"]["clip"] = card["clip"][:3]
        R["card"]["ov"] = card["ov"][:3]
        save_data_url(card["url"], shot("card"))
        print("  saved:", shot("card"), f"{card['w']}x{card['h']}")
        check("buildCardCanvases(close) → 단 1장 · 가로 1440px", card["n"] == 1 and card["w"] == 1440, (card["n"], card["w"]))
        check("세로 1,900px 이하 규격 · 높이 = 계산 높이", 0 < card["h"] <= 1900 and card["h"] == card["calcH"] and card["kind"] == "dashboard", (card["h"], card["calcH"], card["cfg"]))
        check("카드 글자 잘림 0 · 겹침 0 · 박스 경계 잘림 0", len(card["clip"]) == 0 and len(card["ov"]) == 0 and card["rectOut"] == 0, (card["clip"][:2], card["ov"][:2], card["rectOut"]))
        txts = card["allTxt"]
        check("카드 수급 표 — 시장/외국인/기관/개인 헤더 + 코스피·코스닥·선물 3행",
              all(k in txts for k in ("시장", "외국인", "기관", "개인")) and "코스피" in txts and "코스닥" in txts and "선물" in txts, "")
        check("카드 선물 행 값 — 6,222억원 · 8,996억원 · 2,646억원 · 순매수/순매도",
              all(k in txts for k in ("6,222억원", "8,996억원", "2,646억원", "순매수", "순매도")), "")

        # 카드 이미지 실제 클릭 → 미리보기 모달 스크린샷
        ok_rc = await tap(pg, "#reportCard")
        ok_cm = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); const i=document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth === 1440; }", 30000)
        await pg.wait_for_timeout(700)
        mi = await pg.evaluate("""() => { const q = s => document.querySelector(s); const i = q('#capImg');
            return { open: !q('#capModal').hidden, w: i.naturalWidth, h: i.naturalHeight, meta: (q('#capMeta')||{}).textContent||'' }; }""")
        R["card_modal"] = mi
        await pg.screenshot(path=shot("card-modal"))
        print("  saved:", shot("card-modal"))
        check("📷 카드 이미지 클릭 → 미리보기 모달(1440×H · 1장 고화질 표기)",
              ok_rc and ok_cm and mi.get("w") == 1440 and mi.get("h") == card["h"] and "1장 고화질" in (mi.get("meta") or ""), mi)
        await tap(pg, "#capClose")
        await wait_until(pg, "() => document.querySelector('#capModal').hidden", 6000)

        # 다른 타임(pre) 회귀 — 오늘 장전 리포트(기존 2행 리포트)도 카드 정상
        ok_pre = await tap(pg, '#reportModal [data-rtab="pre"]')
        ok_prel = await wait_until(pg, "() => { const c = ML_V483.state.cur; return c && c.ok && c.report && c.report.type === 'pre' && document.querySelectorAll('#reportMetrics .w483-mc').length > 0; }", 30000)
        await pg.wait_for_timeout(400)
        pre_rep = await pg.evaluate("() => ML_V483.state.cur.report")
        pc = await pg.evaluate(CARD_JS, pre_rep)
        R["card_pre"] = {k: pc[k] for k in ("n", "w", "h", "calcH", "cfg", "kind")}
        check("다른 타임 [pre] 카드 회귀 — 1장 1440×H(≤1900) · 잘림 0 · 겹침 0",
              ok_pre and ok_prel and pc["n"] == 1 and pc["w"] == 1440 and pc["h"] <= 1900 and pc["h"] == pc["calcH"] and len(pc["clip"]) == 0 and len(pc["ov"]) == 0,
              {"h": pc["h"], "clip": pc["clip"][:2], "ov": pc["ov"][:2], "cfg": pc["cfg"]})

        await tap(pg, "#reportClose")
        await wait_until(pg, "() => document.querySelector('#reportModal').hidden", 5000)
        badcon = [c for c in con if "chartlive-proxy" not in c and "api.upbit.com/websocket" not in c and "status of 429" not in c and "Failed to load resource" not in c]
        check("JS 예외 0건", not errs, errs[:2])
        check("콘솔 오류 0건(외부 429 제외)", not badcon, badcon[:3])
        await ctx.close()
        await b.close()

    print("\n" + "=" * 60)
    print(f"PASS {len(PASS)} · FAIL {len(FAIL)}")
    for f in FAIL:
        print("  FAIL:", f)
    with open(os.path.join(OUT, f"{a.tag}-report.json"), "w", encoding="utf-8") as fh:
        json.dump({"pass": PASS, "fail": FAIL, "data": R}, fh, ensure_ascii=False, indent=1, default=str)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

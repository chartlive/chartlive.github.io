#!/usr/bin/env python3
"""v4.8.11 검수 — 🖼️ 시황 리포트 카드 '단 1장 고화질 2단 대시보드' 개편.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4811_report_single_hd.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4811_report_single_hd.py          # 라이브

검수 항목
  1) 버전 — app.js v4.8.11 · index.html ?v=4.8.11 · sw.js ml-v4.8.11 · ML_V483.version 4.8.11
  2) 단일 카드 — buildCardCanvases(rep) → 정확히 1장 · 가로 1440px · 세로 ≤2048px(목표 ≤1920px, 권장 ≤1900px)
     · 헤더(타이틀·타임 뱃지·기준 시각) + 핵심 지표 4×2 + 좌우 2단(좌 656px·우 656px·간격 32px)
     · 좌: 📌 한눈에 보기 / 국내 증시 & 수급(4열 표) / 간밤 미 증시 & 선물
     · 우: 반도체 & 시간외 시장(3열 표 + 국내 대형주) / 환율·금리·원자재·코인 / 주요 일정 & 헤드라인 TOP 3
     · 하단 🎯 한 줄 전략(골드 박스) + 딥링크·면책 푸터
     · 글자 화면 밖 잘림 0 · 글자 겹침 0 · 좌우 칼럼 높이 균형
  3) 카드 PNG 저장 — screenshots/v4811-rpt-card.png
  4) 실제 클릭(#reportCard) — 단일 미리보기 모달(1440×H · 1장 고화질 · 다중 아님) · screenshots/v4811-rpt-modal.png
  5) 공유 — 📤 공유하기 클릭 시 1장 바로 공유 · 저장 — 1장 저장
  6) 다른 타임 — 국장 장전(pre)·오전(noon)·미장 마감(usclose) 리포트도 1장 1440px · 세로 ≤1900px
  7) 호환 — 단일 openCapModal(blob,name,text,cv) · 다중 배열 2장 미리보기는 그대로 유지
  8) JS 예외 0 · 콘솔 오류 0(외부 429 제외)
"""
import argparse, asyncio, base64, functools, http.server, json, os, socketserver, sys, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL = [], []
T0 = time.time()
R = {}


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
    const texts = [];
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
            texts.push({ t: txt, x: op.x, y: op.y, a: op.a || 'left', w: tw, fs: fs0.s });
        }
    });
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
        const A = boxes[i], B = boxes[j];
        const dx = Math.min(A.x1, B.x1) - Math.max(A.x0, B.x0);
        const dy = Math.min(A.y1, B.y1) - Math.max(A.y0, B.y0);
        if (dx > 4 && dy > 4) ov.push({ a: A.t, b: B.t, dx: Math.round(dx), dy: Math.round(dy), y: Math.round(A.y0) });
    }
    const allTxt = texts.map(o => o.t).join(' | ');
    const rects = pg.ops.filter(o => o.k === 'rect');
    const colRects = rects.filter(o => (o.w <= 657 && o.w >= 600));
    const leftRect = colRects.filter(o => o.x === PAD).length;
    const rightRect = colRects.filter(o => o.x === PAD + 656 + 32).length;
    const rectOut = rects.filter(o => o.x < 0 || o.x + o.w > W + 0.5 || o.y < 0 || o.y + o.h > cv.height - 1).length;
    const metrics = (rep.metrics || []);
    return {
        n: cvs.length, w: cv.width, h: cv.height, calcH: pg.h, cfg: pg.cfg, leftEnd: pg.leftEnd, rightEnd: pg.rightEnd,
        clip, ov: ov.slice(0, 6), rectOut, allTxt, texts, rectCount: rects.length, leftRect, rightRect,
        kind: pg.kind, url: cv.toDataURL('image/png'),
        rep: { type: rep.type, date: rep.date, title: rep.title, strategy: rep.strategy || '', source: rep.source },
    };
}"""

MODAL_JS = """() => {
    const q = s => document.querySelector(s), qa = s => [...document.querySelectorAll(s)];
    const m = q('#capModal'), img = q('#capImg'), mul = q('#capMulti');
    const btns = ['#capShare', '#capCopy', '#capSave'].map(s => { const b = q(s); if (!b) return null; const r = b.getBoundingClientRect(); return { sel: s, text: b.textContent.trim(), disabled: b.disabled, hit: r.width > 0 && r.height > 0, top: Math.round(r.top), bottom: Math.round(r.bottom) }; });
    return {
        open: !!m && !m.hidden, cls: m ? m.className : '', multi: !!m && m.classList.contains('multi'),
        meta: (q('#capMeta') || {}).textContent || '', hint: (q('#capHint') || {}).textContent || '',
        multiHidden: mul ? mul.hidden : null, multiPages: qa('#capMulti .cap-page').length,
        img: { w: img ? img.naturalWidth : 0, h: img ? img.naturalHeight : 0, disp: img ? getComputedStyle(img).display : '' },
        btns, toast: (q('#toast') || {}).textContent || '',
        modalOverflowX: m ? m.scrollWidth - m.clientWidth : 0, vh: window.innerHeight,
    };
}"""


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8977)
    ap.add_argument("--tag", default="v4811-rpt")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    shot = lambda n: os.path.join(OUT, f"{a.tag}-{n}.png")
    R["base"] = base

    # ═════════ 0) 정적 확인 ═════════
    app_js = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    idx_html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw_js = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    rpt_js = open(os.path.join(ROOT, "v483_report.js"), encoding="utf-8").read()
    css = open(os.path.join(ROOT, "styles.css"), encoding="utf-8").read()
    check("app.js VERSION v4.8.11", "const VERSION = 'v4.8.11';" in app_js, "")
    check("index.html ?v=4.8.11 · 옛 ?v=4.8.10 없음", "app.js?v=4.8.11" in idx_html and "?v=4.8.10" not in idx_html, "")
    check("sw.js VERSION ml-v4.8.11 · 변경 주석", "const VERSION = 'ml-v4.8.11';" in sw_js and "v4.8.11:" in sw_js, "")
    check("v483_report.js VERSION 4.8.11 · buildCardCanvases · 단일 대시보드(옛 planSummaryPage 제거)",
          "var VERSION = '4.8.11';" in rpt_js and "function buildCardCanvases" in rpt_js and "function planSummaryPage" not in rpt_js, "")
    check("onCard → openCapModal(blob, name, text, cv) 단일 1장", "window.openCapModal(blob, name, text, cv)" in rpt_js, "")
    check("app.js 단일 모달 메타 '1장 고화질' · 다중 배열 호환 유지",
          "1장 고화질" in app_js and "Array.isArray(blobOrItems)" in app_js and "extraCanvases" in app_js, "")
    check("styles.css 다중 카드 스타일 유지(호환)", all(k in css for k in (".cap-multi{", ".cap-page{", ".cap-pnum{")), "")

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, permissions=[])
        pg = await ctx.new_page()
        errs, con = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("console", lambda m: con.append(m.text[:200]) if m.type == "error" else None)
        await pg.goto(base, wait_until="domcontentloaded")
        await wait_until(pg, "() => !!document.querySelector('#reportBanner')", 30000)
        await wait_until(pg, "() => { const s=document.querySelector('#reportBannerSum'); return s && s.textContent.trim() && !/불러오는 중/.test(s.textContent); }", 30000)
        await pg.wait_for_timeout(500)

        v = await pg.evaluate("() => ({ app: (typeof VERSION==='string'?VERSION:'?'), rv: window.ML_V483 && ML_V483.version, alias: !!(window.ML_V4811 && window.ML_V4811 === window.ML_V483), fns: Object.keys((window.ML_V483||{})._test||{}) })")
        R["version"] = v
        check("런타임 — app v4.8.11 · ML_V483 4.8.11 · ML_V4811 별칭 · buildCardCanvases 공개",
              v.get("app") == "v4.8.11" and v.get("rv") == "4.8.11" and v.get("alias") and "buildCardCanvases" in (v.get("fns") or []), v)

        swkeys = []
        try:
            await pg.evaluate("() => new Promise(res => { try { const t = setTimeout(() => res(false), 4000); navigator.serviceWorker.ready.then(() => { clearTimeout(t); res(true); }).catch(() => res(false)); } catch (e) { res(false); } })")
            await pg.wait_for_timeout(800)
            swkeys = await pg.evaluate("() => (window.caches ? caches.keys() : [])")
        except Exception:
            pass
        R["sw_cache_keys"] = swkeys
        if base.startswith("https:"):
            check("SW 캐시 ml-v4.8.11 활성", "ml-v4.8.11" in swkeys, swkeys)
        else:
            check("로컬 http — SW 등록은 https 전용(라이브에서 ml-v4.8.11 확인)", True, "local")

        # ═════════ 1) 리포트 열기 → 단일 대시보드 카드 ═════════
        ok_open = await tap(pg, "#reportBanner")
        ok_modal = await wait_until(pg, "() => { const m=document.querySelector('#reportModal'); return m && !m.hidden && document.querySelectorAll('#reportMetrics .w483-mc').length>0; }", 30000)
        await pg.wait_for_timeout(600)
        check("홈 배너 실제 클릭 → 리포트 모달 열림", ok_open and ok_modal, "")

        cur = await pg.evaluate("() => { const r = ML_V483.state.cur.report; return { type: ML_V483.state.cur.type || r.type, date: r.date }; }")
        R["cur"] = cur
        card = await pg.evaluate(CARD_JS, await pg.evaluate("() => ML_V483.state.cur.report"))
        R["card"] = {k: card[k] for k in ("n", "w", "h", "calcH", "cfg", "leftEnd", "rightEnd", "kind", "rep", "rectOut", "leftRect", "rightRect")}
        R["card"]["clip"] = card["clip"][:3]
        R["card"]["ov"] = card["ov"][:3]
        save_data_url(card["url"], shot("card"))
        print("  saved:", shot("card"), f"{card['w']}x{card['h']}")
        check("buildCardCanvases(rep) → 단 1장", card["n"] == 1, card["n"])
        check("가로 1440px", card["w"] == 1440, card["w"])
        check("세로 2,048px 절대 이하", 0 < card["h"] <= 2048, card["h"])
        check("세로 1,920px 이하(목표)", card["h"] <= 1920, card["h"])
        check("세로 1,900px 이하(권장 규격)", card["h"] <= 1900, card["h"])
        check("카드 높이 = 계산 높이(하단 잘림 없음)", card["h"] == card["calcH"] and card["kind"] == "dashboard", (card["h"], card["calcH"], card["kind"]))
        diff = abs(card["leftEnd"] - card["rightEnd"])
        check("좌우 칼럼 높이 균형 (차이 260px 이하)", diff <= 260, {"left": card["leftEnd"], "right": card["rightEnd"], "diff": diff})
        check("2단 그리드 — 좌(48px)·우(736px) 칼럼 카드 모두 존재", card["leftRect"] >= 3 and card["rightRect"] >= 3, (card["leftRect"], card["rightRect"]))
        check("글자 화면 밖 잘림 0 (가로 여백·세로 경계)", len(card["clip"]) == 0, card["clip"][:3])
        check("글자 겹침 0", len(card["ov"]) == 0, card["ov"][:3])
        check("블록·표 박스 캔버스 경계 잘림 0", card["rectOut"] == 0, card["rectOut"])

        txts = card["allTxt"]
        rep = card["rep"]
        check("헤더 — 📰 마켓라이브 시황 리포트 · 제목 · 기준 시각 · 타임 뱃지",
              "📰 마켓라이브 시황 리포트" in txts and rep["title"] in txts and "기준 " in txts and "KST" in txts and "국장" in txts and "오후" in txts, rep)
        mcheck = await pg.evaluate("""(rep) => {
            const T = ML_V483._test, mm = T.pickCardMetrics(rep.metrics, rep.type), txt = T.buildCardCanvases(rep)._pages[0].ops.map(o => String(o.t || '')).join(' | ');
            return { n: mm.length, miss: mm.filter(m => !txt.includes(m.label) || !txt.includes(m.value)).map(m => m.key) };
        }""", await pg.evaluate("() => ML_V483.state.cur.report"))
        check("핵심 지표 바 8개 — 라벨·수치 모두 표시", mcheck["n"] == 8 and len(mcheck["miss"]) == 0, mcheck)
        check("좌 칼럼 — 📌 한눈에 보기 · 국내 증시 & 수급 · 간밤 미 증시 & 선물",
              "📌 한눈에 보기" in txts and "국내 증시 & 수급" in txts and "미 증시" in txts and "선물" in txts, "")
        check("우 칼럼 — 반도체 & 시간외 시장 · 환율 · 금리 · 원자재 · 코인 · 주요 일정 & 헤드라인 TOP 3",
              "반도체 & 시간외 시장" in txts and "환율 · 금리 · 원자재 · 코인" in txts and "주요 일정 & 헤드라인 TOP 3" in txts, "")
        check("수급 4열 표 — 시장/외국인/기관/개인 헤더", all(k in txts for k in ("시장", "외국인", "기관", "개인")), "")
        check("시간외 3열 표 — 종목/정규장/프리마켓 헤더", "종목" in txts and "정규장" in txts and "프리마켓" in txts, "")
        check("하단 — 🎯 한 줄 전략(전략 원문) · 실시간 차트·수급 → · 딥링크 · 면책",
              "🎯 한 줄 전략" in txts and "실시간 차트·수급 →" in txts and "chartlive.github.io/?nav=report" in txts
              and "chartlive.github.io/?nav=report" in txts and "투자 판단의 책임은 본인에게 있습니다" in txts and rep["strategy"][:14] in txts, rep["strategy"][:40])
        check("요소 개수 상한 — 요약 ≤8 · 시간외 ≤6 · 일정 ≤3 · 헤드라인 ≤3",
              card["cfg"]["sumMax"] <= 8 and card["cfg"]["extMax"] <= 6 and card["cfg"]["evMax"] <= 3 and card["cfg"]["headMax"] <= 3, card["cfg"])
        ev_ok = await pg.evaluate("""() => {
            const r = ML_V483.state.cur.report, pg = ML_V483._test.buildCardCanvases(r)._pages[0];
            return { ev: (r.events || []).length + (r.nextEvents || []).length, cfg: pg.cfg };
        }""")
        check("자동 축소 설정 적용(높이 1,900px 이내 유지)", card["h"] <= 1900, {"h": card["h"], "cfg": card["cfg"], **(ev_ok or {})})

        # ═════════ 2) 📷 카드 이미지 실제 클릭 → 단일 미리보기 모달 ═════════
        ok_rc = await tap(pg, "#reportCard")
        ok_cm = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); const i=document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth === 1440; }", 30000)
        await pg.wait_for_timeout(700)
        mi = await pg.evaluate(MODAL_JS)
        R["modal"] = mi
        await pg.screenshot(path=shot("modal"))
        print("  saved:", shot("modal"))
        check("📷 카드 이미지 실제 클릭 → 단일 미리보기 모달(다중 아님)", ok_rc and ok_cm and not mi["multi"] and mi["multiHidden"] is True and mi["multiPages"] == 0, mi["cls"])
        check(f"모달 메타 — {card['w']}×{card['h']}px · 1장 고화질 · KB",
              f"{card['w']}×{card['h']}px" in mi["meta"] and "1장 고화질" in mi["meta"] and "KB" in mi["meta"], mi["meta"])
        check("미리보기 이미지 — 1440×H · 단일 img 표시", mi["img"]["w"] == 1440 and mi["img"]["h"] == card["h"] and mi["img"]["disp"] != "none", mi["img"])
        check("단일 버튼 라벨 — 공유하기 · 이미지 저장 · 이미지 복사", mi["btns"][0]["text"] == "공유하기" and mi["btns"][2]["text"] == "이미지 저장" and mi["btns"][1]["text"] == "이미지 복사", [x["text"] for x in mi["btns"]])
        check("모달 가로 넘침 0 · 버튼 화면 안", mi["modalOverflowX"] <= 0 and all(x and x["hit"] and x["top"] >= -1 and x["bottom"] <= mi["vh"] + 1 for x in mi["btns"]),
              [(x["sel"], x["top"], x["bottom"]) for x in mi["btns"]])

        # ═════════ 3) 공유 — 1장 바로 ═════════
        await pg.evaluate("""() => {
            window.__shareCalls = [];
            try {
                Object.defineProperty(navigator, 'canShare', { configurable: true, value: (d) => !!(d && d.files && d.files.length) });
                Object.defineProperty(navigator, 'share', { configurable: true, value: async (d) => {
                    const list = d && d.files ? Array.from(d.files) : [];
                    window.__shareCalls.push({ n: list.length, names: list.map(f => f.name), types: list.map(f => f.type), sizes: list.map(f => f.size) });
                }});
            } catch (e) {}
            if (window.capUpdateControls) capUpdateControls();
        }""")
        await pg.wait_for_timeout(200)
        await tap(pg, "#capShare")
        await pg.wait_for_timeout(900)
        sh = await pg.evaluate("() => ({ calls: window.__shareCalls || [], toast: document.querySelector('#toast').textContent })")
        R["share"] = sh
        check("📤 공유하기 실제 클릭 → 단 1장(image/png · 20KB 이상) 바로 공유",
              len(sh["calls"]) == 1 and sh["calls"][0]["n"] == 1 and sh["calls"][0]["types"] == ["image/png"] and sh["calls"][0]["sizes"][0] > 20000,
              [(c["n"], c["names"], c["sizes"]) for c in sh["calls"]])
        check("공유 파일 이름 — market-live-report-<type>-<date>.png (순번 없음)",
              len(sh["calls"]) == 1 and sh["calls"][0]["names"][0].startswith("market-live-report-") and sh["calls"][0]["names"][0].endswith(".png") and "-1.png" not in sh["calls"][0]["names"][0], sh["calls"][0]["names"] if sh["calls"] else None)
        check("공유 완료 토스트", "공유 완료" in sh["toast"], sh["toast"])

        # ═════════ 4) 저장 — 1장 ═════════
        await pg.evaluate("""() => {
            window.__dl = [];
            if (!window.__origAClick) window.__origAClick = HTMLAnchorElement.prototype.click;
            HTMLAnchorElement.prototype.click = function () { try { window.__dl.push({ download: this.download || '', len: String(this.href || '').length, href: String(this.href || '').slice(0, 24) }); } catch (e) {} };
        }""")
        await tap(pg, "#capSave")
        await wait_until(pg, "() => (window.__dl || []).length >= 1", 8000)
        await pg.wait_for_timeout(300)
        dl = await pg.evaluate("() => ({ dl: window.__dl || [], toast: document.querySelector('#toast').textContent, blobSize: ((CAP.items || [])[0] || {}).blob ? CAP.items[0].blob.size : 0 })")
        R["save"] = dl
        check("💾 이미지 저장 실제 클릭 → 1장 저장(blob URL · 20KB 이상)",
              len(dl["dl"]) == 1 and dl["dl"][0]["download"].endswith(".png") and "-1.png" not in dl["dl"][0]["download"]
              and dl["dl"][0]["href"].startswith(("blob:", "data:")) and dl["blobSize"] > 20000,
              dl["dl"])
        check("저장 완료 토스트", "이미지를 저장했어요" in dl["toast"], dl["toast"])
        await pg.evaluate("() => { if (window.__origAClick) HTMLAnchorElement.prototype.click = window.__origAClick; }")

        await tap(pg, "#capClose")
        ok_closed = await wait_until(pg, "() => document.querySelector('#capModal').hidden", 5000)
        check("닫기 → 모달 닫힘", ok_closed, "")

        # ═════════ 5) 다른 타임 — 장전·오전·미장 마감 ═════════
        for tab in ("pre", "noon"):
            ok_t = await tap(pg, f'#reportModal [data-rtab="{tab}"]')
            ok_l = await wait_until(pg, f"() => {{ const c = ML_V483.state.cur; return c && c.ok && c.report && c.report.type === '{tab}' && document.querySelectorAll('#reportMetrics .w483-mc').length > 0; }}", 30000)
            await pg.wait_for_timeout(500)
            c2 = await pg.evaluate(CARD_JS, await pg.evaluate("() => ML_V483.state.cur.report"))
            save_data_url(c2["url"], shot(f"card-{tab}"))
            R[f"card_{tab}"] = {k: c2[k] for k in ("n", "w", "h", "calcH", "cfg", "leftEnd", "rightEnd", "rep")}
            check(f"다른 타임 [{tab}] 리포트 — 실제 탭 클릭 → 1장 1440×{c2['h']}px (≤1900px) · 잘림 0 · 겹침 0",
                  ok_t and ok_l and c2["n"] == 1 and c2["w"] == 1440 and c2["h"] <= 1900 and len(c2["clip"]) == 0 and len(c2["ov"]) == 0 and c2["h"] == c2["calcH"],
                  {"h": c2["h"], "cfg": c2["cfg"], "clip": c2["clip"][:2], "ov": c2["ov"][:2]})

        usc = await pg.evaluate("""async () => {
            const j = await (await fetch('https://chartlive-proxy.chartlive.workers.dev/report/daily?type=usclose', { cache: 'no-store' })).json();
            if (!j || !j.ok || !j.report) return { ok: false, err: j && j.error };
            const T = ML_V483._test, cvs = T.buildCardCanvases(j.report), cv = cvs[0], pgp = cvs._pages[0];
            return { ok: true, type: 'usclose', title: j.report.title, n: cvs.length, w: cv.width, h: cv.height, calcH: pgp.h, cfg: pgp.cfg, leftEnd: pgp.leftEnd, rightEnd: pgp.rightEnd, url: cv.toDataURL('image/png') };
        }""")
        if usc and usc.get("ok"):
            save_data_url(usc["url"], shot("card-usclose"))
            R["card_usclose"] = {k: usc[k] for k in ("n", "w", "h", "calcH", "cfg", "leftEnd", "rightEnd", "title")}
            # 클립·겹침은 같은 검사 JS로 재확인
            uc = await pg.evaluate("""async () => {
                const j = await (await fetch('https://chartlive-proxy.chartlive.workers.dev/report/daily?type=usclose', { cache: 'no-store' })).json();
                const cvs = ML_V483._test.buildCardCanvases(j.report), pgp = cvs._pages[0], cv = cvs[0];
                const m = document.createElement('canvas').getContext('2d'); const boxes = [], clip = [];
                const fontOf = f => { const mm = String(f).match(/^(\\d+)\\s+([\\d.]+)px/); return { s: mm ? +mm[2] : 20 }; };
                pgp.ops.forEach(op => { if (op.k === 't' || op.k === 'r') { const fs = fontOf(op.f).s; m.font = op.f; const txt = String(op.t), tw = m.measureText(txt).width; let x0 = op.x; if (op.k === 't' && op.a === 'center') x0 -= tw / 2; else if (op.k === 't' && op.a === 'right') x0 -= tw; const y0 = op.y - fs * 0.82, y1 = op.y + fs * 0.18; if (x0 < 45.5 || x0 + tw > 1394.5 || y1 > cv.height + 1 || y0 < 0) clip.push(txt.slice(0, 20)); boxes.push({ x0, x1: x0 + tw, y0, y1, t: txt.slice(0, 20) }); } });
                let ov = 0; for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) { const A = boxes[i], B = boxes[j]; if (Math.min(A.x1, B.x1) - Math.max(A.x0, B.x0) > 4 && Math.min(A.y1, B.y1) - Math.max(A.y0, B.y0) > 4) ov++; }
                return { clip, ov };
            }""")
            check(f"다른 타임 [usclose·{usc['title']}] — 1장 1440×{usc['h']}px (≤1900px) · 잘림 0 · 겹침 0",
                  usc["n"] == 1 and usc["w"] == 1440 and usc["h"] <= 1900 and len(uc["clip"]) == 0 and uc["ov"] == 0, {"h": usc["h"], "cfg": usc["cfg"], **uc})
        else:
            check("미장 마감 리포트 카드 확인(발행분 있을 때)", True, "no usclose report yet")

        # ═════════ 6) 호환 — 단일 캡처 · 다중 배열 ═════════
        compat = await pg.evaluate("""async () => {
            const cv = document.createElement('canvas'); cv.width = 1050; cv.height = 1312;
            const c = cv.getContext('2d'); c.fillStyle = '#0b1226'; c.fillRect(0, 0, cv.width, cv.height);
            const blob = await new Promise(r => cv.toBlob(r, 'image/png'));
            window.openCapModal(blob, 'single-compat.png', 'compat text', cv);
            await new Promise(r => setTimeout(r, 180));
            const q = s => document.querySelector(s);
            return { open: !q('#capModal').hidden, cls: q('#capModal').className, multiHidden: q('#capMulti').hidden,
                     imgW: q('#capImg').naturalWidth, imgH: q('#capImg').naturalHeight, imgDisp: getComputedStyle(q('#capImg')).display,
                     meta: q('#capMeta').textContent, share: q('#capShare').textContent.trim(), save: q('#capSave').textContent.trim(), items: (CAP.items || []).length };
        }""")
        R["compat_single"] = compat
        check("단일 캡처 호환 — openCapModal(blob,name,text,cv) · multi 아님 · 1050×1312px · 1장 고화질",
              compat["open"] and "multi" not in compat["cls"] and compat["multiHidden"] and compat["imgW"] == 1050 and compat["imgH"] == 1312
              and compat["imgDisp"] != "none" and "1050×1312px" in compat["meta"] and "1장 고화질" in compat["meta"]
              and compat["share"] == "공유하기" and compat["save"] == "이미지 저장" and compat["items"] == 1, compat)
        await tap(pg, "#capClose"); await pg.wait_for_timeout(250)

        compat2 = await pg.evaluate("""async () => {
            const mk = (w, h, col) => { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const c = cv.getContext('2d'); c.fillStyle = col; c.fillRect(0, 0, w, h); return cv; };
            const c1 = mk(1050, 1312, '#123'), c2 = mk(1050, 1400, '#234');
            const blob = await new Promise(r => c1.toBlob(r, 'image/png'));
            window.openCapModal([{ canvas: c1, blob, name: 'multi-a.png' }, { canvas: c2, name: 'multi-b.png' }], 'multi-a.png', 'multi text');
            await new Promise(r => setTimeout(r, 350));
            const q = s => document.querySelector(s);
            return { open: !q('#capModal').hidden, cls: q('#capModal').className, pages: document.querySelectorAll('#capMulti .cap-page').length, meta: q('#capMeta').textContent };
        }""")
        R["compat_multi"] = compat2
        check("다중 배열 호환 유지 — 2장 넘기면 다중 미리보기(총 2장 · 1장 고화질 아님)",
              compat2["open"] and "multi" in compat2["cls"] and compat2["pages"] == 2 and "총 2장" in compat2["meta"], compat2)
        await tap(pg, "#capClose"); await pg.wait_for_timeout(200)

        # ═════════ 7) 홈 캡처 회귀(단일) ═════════
        await tap(pg, "#reportClose")
        await wait_until(pg, "() => document.querySelector('#reportModal').hidden", 5000)
        await pg.wait_for_timeout(400)
        await tap(pg, 'button[data-nav="home"]')
        await pg.wait_for_timeout(900)
        ok_hc = await tap(pg, "#capBtn")
        ok_hm = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); const i=document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth >= 1000 && !m.classList.contains('multi'); }", 20000)
        hm = await pg.evaluate(MODAL_JS)
        R["reg_home"] = {"open": ok_hm, "img": hm["img"], "meta": hm["meta"]}
        check("회귀·홈 캡처 — 단일 모달 · 1050px 폭 · 1장 고화질 표기",
              ok_hc and ok_hm and hm["img"]["w"] == 1050 and not hm["multi"] and "1장 고화질" in hm["meta"], (hm["img"], hm["meta"]))
        await tap(pg, "#capClose")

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

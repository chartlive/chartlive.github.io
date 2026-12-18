#!/usr/bin/env python3
"""v4.8.10 검수 — 🖼️ 시황 리포트 카드 고화질 분할 공유 개편.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4810_report_hd.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4810_report_hd.py          # 라이브

검수 항목
  1) 버전 — app.js v4.8.10 · index.html ?v=4.8.10 · sw.js ml-v4.8.10 · ML_V483.version 4.8.10
  2) 리포트 카드 분할 — buildCardCanvases(rep) → 2장 이상 · 가로 1080px · 세로 ≤2160px(목표 ≤1920px)
     · 1/N 요약(지표 4×2 + 한눈에 보기 + 한 줄 전략 + 딥링크) · 2/N~ 상세(미니 헤더·푸터)
     · 모든 페이지에 페이지 뱃지({PN}) · 글자 화면 밖 잘림 0 · 글자 겹침 0 · 블록 중간 잘림 0
  3) 카드 PNG 저장 — screenshots/v4810-rpt-p1.png, p2.png ... (육안 검수용)
  4) 실제 클릭(#reportCard) — 다중 미리보기 모달(총 N장·고화질·세로 스크롤) · 페이지별 저장 버튼
  5) 공유 — 모든 장 한 번에 공유(파일 N개) · 다중 공유 미지원 브라우저는 1장 폴백 안내
  6) 저장 — 모든 장 순차 저장 · 개별 장 저장
  7) 기존 단일 캡처 호환 — openCapModal(blob,name,text,cv) · 4번째 인자 extraCanvases · 홈/뉴스/차트 캡처
  8) JS 예외 0 · 콘솔 오류 0(외부 429 제외)
"""
import argparse, asyncio, base64, functools, http.server, json, os, re, socketserver, sys, threading, time, urllib.request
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


async def modal_info(pg):
    return await pg.evaluate("""() => {
        const q = s => document.querySelector(s), qa = s => [...document.querySelectorAll(s)];
        const m = q('#capModal');
        const multiImgs = qa('#capMulti .cap-page img').map(i => ({ w: i.naturalWidth, h: i.naturalHeight }));
        const img = q('#capImg');
        const btns = ['#capShare', '#capCopy', '#capSave'].map(s => { const b = q(s); if (!b) return null; const r = b.getBoundingClientRect(); return { sel: s, text: b.textContent.trim(), disabled: b.disabled, hit: r.width > 0 && r.height > 0, top: Math.round(r.top), bottom: Math.round(r.bottom) }; });
        const pages = qa('#capMulti .cap-page').map(p => ({ pnum: (p.querySelector('.cap-pnum') || {}).textContent || '', save: (p.querySelector('.cap-pg-save') || {}).textContent || '' }));
        const mul = q('#capMulti');
        return {
            open: !!m && !m.hidden, cls: m ? m.className : '', multi: !!m && m.classList.contains('multi'),
            meta: (q('#capMeta') || {}).textContent || '', hint: (q('#capHint') || {}).textContent || '',
            pages, imgs: multiImgs, multiHidden: mul ? mul.hidden : null,
            multiScroll: mul ? { sh: mul.scrollHeight, ch: mul.clientHeight } : null,
            img: { w: img ? img.naturalWidth : 0, h: img ? img.naturalHeight : 0, disp: img ? getComputedStyle(img).display : '' },
            btns, toast: (q('#toast') || {}).textContent || '',
            modalOverflowX: m ? m.scrollWidth - m.clientWidth : 0,
            vh: window.innerHeight, vw: window.innerWidth,
        };
    }""")


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8976)
    ap.add_argument("--tag", default="v4810-rpt")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    shot = lambda n: os.path.join(OUT, f"{a.tag}-{n}.png")
    R["base"] = base

    # ═════════ 0) 정적 확인 — 버전 ═════════
    app_js = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    idx_html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw_js = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    rpt_js = open(os.path.join(ROOT, "v483_report.js"), encoding="utf-8").read()
    check("app.js VERSION v4.8.10", "const VERSION = 'v4.8.10';" in app_js, "")
    check("index.html ?v=4.8.10 · 옛 ?v=4.8.9 없음", "app.js?v=4.8.10" in idx_html and "?v=4.8.9" not in idx_html, "")
    check("sw.js VERSION ml-v4.8.10 · 변경 주석", "const VERSION = 'ml-v4.8.10';" in sw_js and "v4.8.10:" in sw_js, "")
    check("v483_report.js VERSION 4.8.10 · buildCardCanvases 포함", "var VERSION = '4.8.10';" in rpt_js and "function buildCardCanvases" in rpt_js, "")
    check("index.html 다중 미리보기 컨테이너 #capMulti", 'id="capMulti"' in idx_html, "")
    check("styles.css 분할 카드 스타일(.cap-multi/.cap-page/.cap-pnum)", all(k in open(os.path.join(ROOT, "styles.css"), encoding="utf-8").read() for k in (".cap-multi{", ".cap-page{", ".cap-pnum{")), "")
    check("app.js openCapModal 다중 배열·extraCanvases·navigator.share 다중 파일 지원",
          "Array.isArray(blobOrItems)" in app_js and "extraCanvases" in app_js and "navigator.share({ files: shareFiles" in app_js and "capSaveItem" in app_js, "")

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

        v = await pg.evaluate("() => ({ app: (typeof VERSION==='string'?VERSION:'?'), rv: window.ML_V483 && ML_V483.version, fns: Object.keys((window.ML_V483||{})._test||{}) })")
        R["version"] = v
        check("런타임 — app v4.8.10 · ML_V483 4.8.10 · buildCardCanvases 공개", v.get("app") == "v4.8.10" and v.get("rv") == "4.8.10" and "buildCardCanvases" in (v.get("fns") or []), v)

        swkeys = []
        try:
            await pg.evaluate("() => new Promise(res => { try { const t = setTimeout(() => res(false), 4000); navigator.serviceWorker.ready.then(() => { clearTimeout(t); res(true); }).catch(() => res(false)); } catch (e) { res(false); } })")
            await pg.wait_for_timeout(800)
            swkeys = await pg.evaluate("() => (window.caches ? caches.keys() : [])")
        except Exception:
            pass
        R["sw_cache_keys"] = swkeys
        if base.startswith("https:"):
            check("SW 캐시 ml-v4.8.10 활성", "ml-v4.8.10" in swkeys, swkeys)
        else:
            check("로컬 http — SW 등록은 https 전용(라이브에서 ml-v4.8.10 확인)", True, "local")

        # ═════════ 1) 리포트 열기 → 카드 캔버스 구조 검사 ═════════
        ok_open = await tap(pg, "#reportBanner")
        ok_modal = await wait_until(pg, "() => { const m=document.querySelector('#reportModal'); return m && !m.hidden && document.querySelectorAll('#reportMetrics .w483-mc').length>0; }", 30000)
        await pg.wait_for_timeout(600)
        check("홈 배너 실제 클릭 → 리포트 모달 열림", ok_open and ok_modal, "")

        cards = await pg.evaluate("""() => {
            const T = ML_V483._test, rep = ML_V483.state.cur.report;
            const cvs = T.buildCardCanvases(rep);
            const pages = cvs._pages || [];
            const W = 1080, PAD = 56;
            const mc = document.createElement('canvas'); mc.width = W; mc.height = 10; const m = mc.getContext('2d');
            const fontOf = f => { const mm = String(f).match(/^(\\d+)\\s+([\\d.]+)px/); return { w: mm ? +mm[1] : 400, s: mm ? +mm[2] : 20 }; };
            const info = pages.map((pg, pi) => {
                const PN = (pi + 1) + '/' + pages.length;
                const boxes = [];
                let clip = [];
                pg.ops.forEach(op => {
                    if (op.k === 't' || op.k === 'r') {
                        const fs0 = fontOf(op.f);
                        m.font = op.f;
                        const txt = String(op.t).replace(/\\{PN\\}/g, PN);
                        const tw = m.measureText(txt).width;
                        let x0 = op.x;
                        if (op.k === 't' && op.a === 'center') x0 = op.x - tw / 2;
                        else if (op.k === 't' && op.a === 'right') x0 = op.x - tw;
                        const y0 = op.y - fs0.s * 0.82, y1 = op.y + fs0.s * 0.18;
                        if (x0 < PAD - 2.5 || x0 + tw > W - PAD + 2.5 || y1 > pg.h + 1 || y0 < 0) clip.push({ pi: pi + 1, t: txt.slice(0, 28), x0: Math.round(x0), x1: Math.round(x0 + tw), y0: Math.round(y0), y1: Math.round(y1) });
                        boxes.push({ x0, x1: x0 + tw, y0, y1, t: txt.slice(0, 26) });
                    }
                });
                let overlaps = [];
                for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
                    const A = boxes[i], B = boxes[j];
                    const dx = Math.min(A.x1, B.x1) - Math.max(A.x0, B.x0);
                    const dy = Math.min(A.y1, B.y1) - Math.max(A.y0, B.y0);
                    if (dx > 4 && dy > 4) overlaps.push({ pi: pi + 1, a: A.t, b: B.t, dx: Math.round(dx), dy: Math.round(dy) });
                }
                const rectOut = pg.ops.filter(op => op.k === 'rect' && (op.x < 0 || op.x + op.w > W + 0.5 || op.y < 0 || op.y + op.h > pg.h - 2)).length;
                const texts = pg.ops.filter(op => op.k === 't' || op.k === 'r').map(op => String(op.t));
                const hasPN = texts.some(t => t.indexOf('{PN}') >= 0);
                const foot = texts.some(t => t.indexOf('실시간 차트·수급') >= 0);
                return {
                    i: pi + 1, kind: pg.kind, w: cvs[pi].width, h: cvs[pi].height, calcH: Math.ceil(pg.h),
                    hasPN, foot, clip, overlaps, rectOut,
                    summary: texts.some(t => t.indexOf('한눈에 보기') >= 0) && texts.some(t => t.indexOf('한 줄 전략') >= 0),
                    deep: texts.some(t => t.indexOf('chartlive.github.io/?nav=report') >= 0),
                    miniHead: texts.some(t => t.indexOf('마켓라이브 시황 리포트 · {PN}') >= 0),
                    url: cvs[pi].toDataURL('image/png'),
                };
            });
            return { n: cvs.length, pages: info, type: rep.type, date: rep.date, title: rep.title };
        }""")
        n = cards["n"]
        R["card_count"] = n
        R["card_pages"] = [{k: x[k] for k in ("i", "kind", "w", "h", "hasPN", "foot", "summary", "deep", "miniHead")} for x in cards["pages"]]
        for x in cards["pages"]:
            save_data_url(x["url"], shot(f"p{x['i']}"))
        print("  saved:", ", ".join(shot(f"p{x['i']}") for x in cards["pages"]))

        check("buildCardCanvases → 2장 이상 자동 분할", n >= 2, n)
        check("모든 카드 가로 1080px", all(x["w"] == 1080 for x in cards["pages"]), [x["w"] for x in cards["pages"]])
        check("모든 카드 세로 2,160px 이하", all(x["h"] <= 2160 for x in cards["pages"]), [x["h"] for x in cards["pages"]])
        check("모든 카드 세로 1,920px 이하(권장 목표)", all(x["h"] <= 1920 for x in cards["pages"]), [x["h"] for x in cards["pages"]])
        check("카드 높이 = 계산 높이 · 캔버스 잘림 없음", all(x["h"] == min(2160, x["calcH"]) for x in cards["pages"]), [(x["h"], x["calcH"]) for x in cards["pages"]])
        p1 = cards["pages"][0]
        check("1/N 요약 카드 — 핵심 지표 4×2 + 📌 한눈에 보기 + 🎯 한 줄 전략 + 딥링크",
              p1["kind"] == "summary" and p1["summary"] and p1["deep"] and p1["foot"], p1["kind"])
        detail = cards["pages"][1:]
        check("2/N~ 상세 카드 — 미니 헤더(📰 마켓라이브 시황 리포트 · N/N) + 하단 푸터",
              len(detail) >= 1 and all(x["kind"] == "detail" and x["miniHead"] and x["foot"] for x in detail), [x["kind"] for x in detail])
        check("모든 페이지에 페이지 뱃지(1/N · 2/N · …)", all(x["hasPN"] for x in cards["pages"]), [x["i"] for x in cards["pages"] if not x["hasPN"]])
        clips = [c for x in cards["pages"] for c in x["clip"]]
        overs = [c for x in cards["pages"] for c in x["overlaps"]]
        rectouts = sum(x["rectOut"] for x in cards["pages"])
        check("글자 화면 밖 잘림 0 (가로 여백·세로 경계)", len(clips) == 0, clips[:3])
        check("글자 겹침 0", len(overs) == 0, overs[:3])
        check("블록·표 박스 페이지 경계 잘림 0", rectouts == 0, rectouts)
        # 요약·전략·상세 블록이 모두 담겼는지 — 페이지 ops 텍스트 총합에 섹션 제목 4개 존재
        all_txt = await pg.evaluate("""() => {
            const T = ML_V483._test, rep = ML_V483.state.cur.report;
            const cvs = T.buildCardCanvases(rep);
            return (cvs._pages || []).map(p => p.ops.filter(o => o.k === 't').map(o => String(o.t)).join(' | ')).join(' || ');
        }""")
        secs = await pg.evaluate("() => (ML_V483.state.cur.report.sections || []).map(s => String(s.title || '').replace(/^\\d+\\.\\s*/, '').slice(0, 12))")
        check("섹션 1~4 제목 모두 카드에 포함(중복·누락 0)", all(any(t in all_txt for t in [s]) for s in secs) and all_txt.count("한눈에 보기") >= 1, secs)

        # ═════════ 2) 📷 카드 이미지 실제 클릭 → 다중 미리보기 모달 ═════════
        ok_rc = await tap(pg, "#reportCard")
        ok_cm = await wait_until(pg, f"() => {{ const m=document.querySelector('#capModal'); return m && !m.hidden && m.classList.contains('multi') && document.querySelectorAll('#capMulti .cap-page').length === {n}; }}", 30000)
        await pg.wait_for_timeout(800)
        mi = await modal_info(pg)
        R["modal"] = mi
        await pg.screenshot(path=shot("modal"))
        check("📷 카드 이미지 실제 클릭 → 다중 미리보기 모달 · 모든 장 표시", ok_rc and ok_cm and len(mi["pages"]) == n, mi["pages"][:2])
        check(f"장 수 표시 — 총 {n}장 · 1080×{max(x['h'] for x in cards['pages'])}px 이하 · 고화질",
              f"총 {n}장" in mi["meta"] and "1080×" in mi["meta"] and "px 이하" in mi["meta"] and "고화질" in mi["meta"], mi["meta"])
        check("미리보기 모든 장 이미지 1080px 폭 · 세로 2160px 이하",
              len(mi["imgs"]) == n and all(i["w"] == 1080 and 0 < i["h"] <= 2160 for i in mi["imgs"]), mi["imgs"])
        check("페이지 뱃지 1/N ~ N/N 미리보기 표시", [p["pnum"] for p in mi["pages"]] == [f"{i+1}/{n}" for i in range(n)], [p["pnum"] for p in mi["pages"]])
        check("미리보기 세로 스크롤(모든 장 스크롤 가능)", mi["multiHidden"] is False and mi["multiScroll"]["sh"] > mi["multiScroll"]["ch"] and mi["multiScroll"]["ch"] <= 844 * 0.6 + 2, mi["multiScroll"])
        check("#capImg 호환 — 첫 장(1/N) 유지(1080px)", mi["img"]["w"] == 1080 and mi["img"]["disp"] == "none", mi["img"])
        check("다중 모달 — 가로 넘침 0 · 공유/저장 버튼 화면 안",
              mi["modalOverflowX"] <= 0 and all(b and b["hit"] and b["top"] >= -1 and b["bottom"] <= mi["vh"] + 1 for b in mi["btns"]),
              [(b["sel"], b["disabled"], b["top"], b["bottom"]) for b in mi["btns"]])
        check("다중 버튼 라벨 — 공유하기(N장) · 이미지 저장(N장) · 개별 저장 버튼 N개",
              f"공유하기 ({n}장)" in mi["btns"][0]["text"] and f"저장 ({n}장)" in mi["btns"][2]["text"] and all("이 장 저장" in p["save"] for p in mi["pages"]),
              [mi["btns"][0]["text"], mi["btns"][2]["text"], mi["pages"][0]["save"]])
        # 미리보기 두 번째 장 스크롤 스크린샷
        await pg.evaluate("() => { const m=document.querySelector('#capMulti'); m.scrollTop = m.scrollHeight * 0.42; }")
        await pg.wait_for_timeout(250)
        await pg.screenshot(path=shot("modal-scroll"))

        # ═════════ 3) 공유 — 다중 파일 한 번에 ═════════
        await pg.evaluate("""() => {
            window.__canShareMode = 'all';
            window.__shareCalls = [];
            try {
                Object.defineProperty(navigator, 'canShare', { configurable: true, value: (d) => {
                    const list = d && d.files ? Array.from(d.files) : [];
                    if (!list.length) return false;
                    if (window.__canShareMode === 'all') return true;
                    if (window.__canShareMode === 'single') return list.length === 1;
                    return false;
                }});
                Object.defineProperty(navigator, 'share', { configurable: true, value: async (d) => {
                    const list = d && d.files ? Array.from(d.files) : [];
                    window.__shareCalls.push({ n: list.length, names: list.map(f => f.name), types: list.map(f => f.type), sizes: list.map(f => f.size), title: d.title || '', text: (d.text || '').slice(0, 160) });
                }});
            } catch (e) {}
            if (window.capUpdateControls) capUpdateControls();
        }""")
        await pg.wait_for_timeout(200)
        mi2 = await modal_info(pg)
        check("다중 공유 지원 시 공유 버튼 활성", mi2["btns"][0]["disabled"] is False and "한 번에 공유" in mi2["hint"], mi2["hint"][:80])
        await tap(pg, "#capShare")
        await pg.wait_for_timeout(900)
        sh = await pg.evaluate("() => ({ calls: window.__shareCalls || [], toast: document.querySelector('#toast').textContent })")
        R["share_all"] = sh
        check("📤 공유하기 실제 클릭 → 모든 장을 한 번에 공유(files N개)",
              len(sh["calls"]) == 1 and sh["calls"][0]["n"] == n and all(t == "image/png" for t in sh["calls"][0]["types"]) and all(s > 20000 for s in sh["calls"][0]["sizes"]),
              [(c["n"], c["names"][:2], c["sizes"][:2]) for c in sh["calls"]])
        check("공유 파일 이름 — -1.png … -N.png 순번", len(sh["calls"]) == 1 and sh["calls"][0]["names"][0].endswith("-1.png") and sh["calls"][0]["names"][-1].endswith(f"-{n}.png"), sh["calls"][0]["names"] if sh["calls"] else None)
        check("다중 공유 완료 토스트", "한 번에 공유했어요" in sh["toast"], sh["toast"])

        # 다중 공유 미지원 → 1장 폴백 안내
        await pg.evaluate("() => { window.__canShareMode = 'single'; window.__shareCalls = []; if (window.capUpdateControls) capUpdateControls(); }")
        await pg.wait_for_timeout(200)
        mi3 = await modal_info(pg)
        await tap(pg, "#capShare")
        await pg.wait_for_timeout(900)
        sh1 = await pg.evaluate("() => ({ calls: window.__shareCalls || [], toast: document.querySelector('#toast').textContent })")
        R["share_single_fallback"] = sh1
        check("다중 공유 미지원 브라우저 — 1장(요약) 폴백 공유 + 안내 문구",
              len(sh1["calls"]) == 1 and sh1["calls"][0]["n"] == 1 and f"1/{n}" in (mi3["hint"] + sh1["toast"]) and "1장" in mi3["hint"],
              (sh1["calls"][0]["n"] if sh1["calls"] else None, mi3["hint"][:90], sh1["toast"]))

        # ═════════ 4) 저장 — 모든 장 순차 저장 · 개별 저장 ═════════
        await pg.evaluate("""() => {
            window.__dl = [];
            if (!window.__origAClick) window.__origAClick = HTMLAnchorElement.prototype.click;
            HTMLAnchorElement.prototype.click = function () {
                try { window.__dl.push({ download: this.download || '', href: String(this.href || '').slice(0, 30), len: String(this.href || '').length }); } catch (e) {}
            };
        }""")
        await tap(pg, "#capSave")
        await wait_until(pg, f"() => (window.__dl || []).length >= {n}", 8000)
        await pg.wait_for_timeout(300)
        dl = await pg.evaluate("() => ({ dl: window.__dl || [], toast: document.querySelector('#toast').textContent })")
        R["save_all"] = {"n": len(dl["dl"]), "names": [d["download"] for d in dl["dl"]], "lens": [d["len"] for d in dl["dl"]], "toast": dl["toast"]}
        check(f"💾 이미지 저장 실제 클릭 → {n}장 모두 순차 저장", len(dl["dl"]) == n and all(d["download"].endswith(f"-{i+1}.png") for i, d in enumerate(dl["dl"])) and all(d["len"] > 20000 for d in dl["dl"]),
              [d["download"] for d in dl["dl"]])
        check("순차 저장 완료 토스트", "순서대로 저장했어요" in dl["toast"], dl["toast"])
        before = len(dl["dl"])
        await tap(pg, "#capMulti .cap-pg-save", 1)
        await wait_until(pg, f"() => (window.__dl || []).length > {before}", 4000)
        await pg.wait_for_timeout(200)
        dl2 = await pg.evaluate("() => window.__dl || []")
        check("개별 '이 장 저장' 버튼 → 해당 장 1장 저장", len(dl2) == before + 1 and dl2[-1]["download"].endswith("-2.png"), dl2[-1]["download"] if len(dl2) else None)
        await pg.evaluate("() => { if (window.__origAClick) HTMLAnchorElement.prototype.click = window.__origAClick; }")

        await tap(pg, "#capClose")
        ok_closed = await wait_until(pg, "() => document.querySelector('#capModal').hidden && !document.querySelector('#capModal').classList.contains('multi')", 5000)
        check("닫기 → 모달 닫힘 · multi 상태 해제", ok_closed, "")

        # ═════════ 5) 기존 단일 캡처 호환 ═════════
        compat = await pg.evaluate("""async () => {
            const cv = document.createElement('canvas'); cv.width = 1050; cv.height = 1312;
            const c = cv.getContext('2d'); c.fillStyle = '#0b1226'; c.fillRect(0, 0, cv.width, cv.height);
            const blob = await new Promise(r => cv.toBlob(r, 'image/png'));
            window.openCapModal(blob, 'single-compat.png', 'compat text', cv);
            await new Promise(r => setTimeout(r, 150));
            const q = s => document.querySelector(s);
            return { open: !q('#capModal').hidden, cls: q('#capModal').className, multiHidden: q('#capMulti').hidden,
                     imgW: q('#capImg').naturalWidth, imgH: q('#capImg').naturalHeight, imgDisp: getComputedStyle(q('#capImg')).display,
                     meta: q('#capMeta').textContent, share: q('#capShare').textContent.trim(), save: q('#capSave').textContent.trim(),
                     copy: q('#capCopy').textContent.trim(), items: (CAP.items || []).length };
        }""")
        R["compat_single"] = compat
        check("단일 캡처 호환 — openCapModal(blob,name,text,cv) · multi 아님 · 1050×1312 메타",
              compat["open"] and "multi" not in compat["cls"] and compat["multiHidden"] and compat["imgW"] == 1050 and compat["imgH"] == 1312 and compat["imgDisp"] != "none"
              and "1050×1312px" in compat["meta"] and compat["share"] == "공유하기" and compat["save"] == "이미지 저장" and compat["copy"] == "이미지 복사" and compat["items"] == 1,
              compat)
        await pg.screenshot(path=shot("compat-single"))
        await tap(pg, "#capClose"); await pg.wait_for_timeout(250)

        compat2 = await pg.evaluate("""async () => {
            const mk = (w, h, col) => { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const c = cv.getContext('2d'); c.fillStyle = col; c.fillRect(0, 0, w, h); return cv; };
            const c1 = mk(1050, 1312, '#123'), c2 = mk(1050, 1400, '#234');
            const blob = await new Promise(r => c1.toBlob(r, 'image/png'));
            window.openCapModal(blob, 'extra-test.png', 'extra text', c1, [c2]);
            await new Promise(r => setTimeout(r, 350));
            const q = s => document.querySelector(s);
            return { open: !q('#capModal').hidden, cls: q('#capModal').className, pages: document.querySelectorAll('#capMulti .cap-page').length,
                     meta: q('#capMeta').textContent, names: (CAP.items || []).map(it => it.name), blobs: (CAP.items || []).map(it => !!it.blob) };
        }""")
        R["compat_extra"] = compat2
        check("4번째 인자 extraCanvases 호환 — 2장 다중 미리보기 · 이름 -1/-2.png",
              compat2["open"] and "multi" in compat2["cls"] and compat2["pages"] == 2 and "총 2장" in compat2["meta"]
              and compat2["names"] == ["extra-test-1.png", "extra-test-2.png"] and all(compat2["blobs"]),
              compat2)
        await tap(pg, "#capClose"); await pg.wait_for_timeout(250)

        # 실제 UI 단일 캡처 — 홈 · 뉴스 · 차트 (v487/v489 회귀)
        await tap(pg, "#reportClose")
        await wait_until(pg, "() => document.querySelector('#reportModal').hidden", 5000)
        await pg.wait_for_timeout(400)

        await tap(pg, 'button[data-nav="home"]')
        await pg.wait_for_timeout(900)
        ok_hc = await tap(pg, "#capBtn")
        ok_hm = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); const i=document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth >= 1000 && !m.classList.contains('multi'); }", 20000)
        hm = await modal_info(pg)
        R["reg_home"] = {"open": ok_hm, "img": hm["img"], "meta": hm["meta"], "multi": hm["multi"]}
        check("회귀·홈 캡처 — 단일 모달 · 1050px 폭 · 세로 비율 ≥1.25", ok_hc and ok_hm and hm["img"]["w"] == 1050 and hm["img"]["h"] / max(1, hm["img"]["w"]) >= 1.25 and not hm["multi"], (hm["img"], hm["meta"]))
        await pg.screenshot(path=shot("reg-home"))
        await tap(pg, "#capClose"); await pg.wait_for_timeout(300)

        await tap(pg, 'button[data-nav="news"]')
        ok_nl = await wait_until(pg, "() => document.querySelectorAll('#newsList .nitem').length > 0", 25000)
        await pg.wait_for_timeout(700)
        ok_nc = await tap(pg, "#capBtn")
        ok_nm = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); const i=document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth >= 1000 && !m.classList.contains('multi'); }", 25000)
        nm = await modal_info(pg)
        R["reg_news"] = {"open": ok_nm, "img": nm["img"], "meta": nm["meta"], "multi": nm["multi"]}
        check("회귀·뉴스 캡처 — 단일 모달 · 1050px 폭 · 세로 카드", ok_nl and ok_nc and ok_nm and nm["img"]["w"] == 1050 and nm["img"]["h"] > nm["img"]["w"] and not nm["multi"], (ok_nl, nm["img"], nm["meta"]))
        await pg.screenshot(path=shot("reg-news"))
        await tap(pg, "#capClose"); await pg.wait_for_timeout(300)

        await tap(pg, 'button[data-nav="market"]')
        await wait_until(pg, "() => document.querySelectorAll('.row[data-id]').length > 0", 15000)
        ok_tab = await tap(pg, 'button[data-tab="stk"]')
        if not ok_tab:
            await pg.evaluate("() => { state.tab = 'stk'; try { buildTabs(); renderList(); } catch(e) {} }")
        ok_row = await tap(pg, '.row[data-id="samsung"]', 0, 12000)
        if not ok_row:
            await pg.evaluate("() => openSheet('samsung')")
        ok_ch = await wait_until(pg, "() => !!(sheetOpen && CH.candles && CH.candles.length > 2 && CH.view)", 30000)
        await pg.wait_for_timeout(500)
        ok_cc = await tap(pg, "#chartCap")
        ok_cm2 = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); const i=document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth >= 1000 && !m.classList.contains('multi'); }", 25000)
        cm = await modal_info(pg)
        R["reg_chart"] = {"open": ok_cm2, "img": cm["img"], "meta": cm["meta"], "multi": cm["multi"]}
        check("회귀·차트 캡처 — 단일 모달 · 1050px 폭 · 세로 카드", ok_ch and ok_cc and ok_cm2 and cm["img"]["w"] == 1050 and cm["img"]["h"] > cm["img"]["w"] and not cm["multi"], (ok_ch, cm["img"], cm["meta"]))
        await pg.screenshot(path=shot("reg-chart"))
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

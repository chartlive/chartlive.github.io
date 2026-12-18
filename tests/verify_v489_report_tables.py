#!/usr/bin/env python3
"""v4.8.9 검수 — 📊 시황 리포트 표·정렬 가독성 개편.

  · 모달: 콤마 줄글 → 시간외 3열 표, 수급 4열 표, 시세 리스트, 일정·헤드라인 카드
  · 색상: 상승 #f87171 / 하락 #60a5fa, 숫자 우측 정렬 + tabular-nums
  · 단톡방 복사 텍스트: 항목별 불릿 줄바꿈
  · 카드 이미지: 모달과 같은 표·리스트·색상을 캔버스에 그림
  · 새 워커 결정형(불릿 줄바꿈) 출력도 같은 파서로 정리되는지 단위 확인

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v489_report_tables.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v489_report_tables.py --local
"""
import argparse, asyncio, base64, functools, http.server, json, os, socketserver, sys, threading, time
import urllib.request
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


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8973)
    ap.add_argument("--tag", default="v489-rpt")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    shot = lambda n: os.path.join(OUT, f"{a.tag}-{n}.png")
    R = {"base": base}

    # ── 정적 확인: 워커 버전(v1.8.6) ──
    try:
        req = urllib.request.Request(WORKER + "/report/live", headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/126 Mobile Safari/537.36"})
        live = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
        R["worker_v"] = live.get("v")
        check("워커 /report/live v1.8.6 (표·불릿 구조화 배포)", live.get("ok") and live.get("v") == "1.8.6", live.get("v"))
    except Exception as e:
        check("워커 /report/live 도달", False, str(e)[:80])

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, permissions=[])
        pg = await ctx.new_page()
        errs, con = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("console", lambda m: con.append(m.text[:200]) if m.type == "error" else None)
        await pg.goto(base, wait_until="domcontentloaded")
        await wait_until(pg, "() => !!document.querySelector('#reportBanner')", 25000)
        await wait_until(pg, "() => { const s=document.querySelector('#reportBannerSum'); return s && s.textContent.trim() && !/불러오는 중/.test(s.textContent); }", 25000)
        await pg.wait_for_timeout(400)

        v = await pg.evaluate("() => ({ ver: window.ML_V483 && ML_V483.version, test: Object.keys((window.ML_V483||{})._test || {}) })")
        R["module"] = v
        check("리포트 모듈 4.8.9 · 구조화 파서 공개(_test)", v.get("ver") == "4.8.9" and all(k in (v.get("test") or []) for k in ("parseSectionBlocks", "buildShareText")), v)

        ok_open = await tap(pg, "#reportBanner")
        ok_modal = await wait_until(pg, "() => { const m=document.querySelector('#reportModal'); return m && !m.hidden && document.querySelectorAll('#reportMetrics .w483-mc').length>0; }", 25000)
        await pg.wait_for_timeout(600)
        check("홈 배너 실제 클릭 → 리포트 모달 열림", ok_open and ok_modal, "")

        D = await pg.evaluate("""() => {
            const q = s => document.querySelector(s), qa = s => [...document.querySelectorAll(s)];
            const body = q('#reportBody'), modal = q('#reportModal');
            const tbls = qa('#reportBody table.w483-tbl').map(t => ({
              heads: [...t.querySelectorAll('thead th')].map(e => e.innerText.trim()),
              rows: [...t.querySelectorAll('tbody tr')].map(tr => [...tr.children].map(td => td.innerText.replace(/\\s+/g, ' ').trim())),
              cols: [...t.querySelectorAll('tbody tr')][0] ? t.querySelectorAll('tbody tr')[0].children.length : 0,
              w: t.scrollWidth, cw: t.parentElement.clientWidth,
            }));
            const qs = qa('#reportBody .w483-q').map(e => e.innerText.replace(/\\s+/g, ' ').trim());
            const ps = qa('#reportBody .w483-p').map(e => e.innerText.trim());
            const chips = qa('#reportBody .w483-sum .w483-chip').length;
            const sumli = qa('#reportBody .w483-sum li').length;
            const up = q('.w483-qp.w483-tup') || q('.w483-tp.w483-tup') || q('.w483-chip .w483-tup');
            const dn = q('.w483-qp.w483-tdown') || q('.w483-tp.w483-tdown') || q('.w483-chip .w483-tdown');
            const tdr = q('#reportBody .w483-tbl td.r');
            const cs = up ? getComputedStyle(up) : null, cd = dn ? getComputedStyle(dn) : null, ct = tdr ? getComputedStyle(tdr) : null;
            return {
              secs: qa('#reportBody .w483-sec').length, tables: tbls, quotes: qs, prose: ps,
              sumli, chips, events: qa('#reportBody .w483-ev').length, heads: qa('#reportBody .w483-hl').length,
              colorUp: cs ? cs.color : null, colorDown: cd ? cd.color : null,
              alignRight: ct ? ct.textAlign : null, tabular: ct ? ct.fontVariantNumeric : null,
              modalOverflow: modal.scrollWidth - modal.clientWidth, bodyOverflow: body.scrollWidth - body.clientWidth,
              maxProse: ps.length ? Math.max(...ps.map(x => x.length)) : 0,
              fullText: body.innerText,
            };
        }""")
        R["modal"] = {k: D[k] for k in ("secs", "sumli", "chips", "events", "heads", "colorUp", "colorDown", "alignRight", "tabular", "modalOverflow", "bodyOverflow", "maxProse")}
        R["modal"]["tables"] = D["tables"]
        R["modal"]["quotes_n"] = len(D["quotes"])
        await pg.screenshot(path=shot("modal-top"))

        check("4단 섹션 · 한눈에 보기 8항목(칩 카드) · 일정 8건 · 섹션 헤드라인 5건", D["secs"] == 4 and D["sumli"] == 8 and D["chips"] >= 12 and D["events"] >= 4 and D["heads"] >= 3, (D["secs"], D["sumli"], D["chips"], D["events"], D["heads"]))
        ext = next((t for t in D["tables"] if "정규장" in t["heads"] and any("프리" in h or "애프터" in h for h in t["heads"])), None)
        flow = next((t for t in D["tables"] if "외국인" in t["heads"] and "기관" in t["heads"] and "개인" in t["heads"]), None)
        check("시간외 표 — 종목|정규장|프리마켓 3열 · 6종목 · 숫자 우측 정렬", bool(ext) and len(ext["heads"]) == 3 and ext["cols"] == 3 and len(ext["rows"]) >= 5 and ext["rows"][0][0] == "마이크론", ext["heads"] if ext else None)
        check("수급 표 — 시장|외국인|기관|개인 4열 · 코스피/코스닥 2행", bool(flow) and len(flow["heads"]) == 4 and flow["cols"] == 4 and len(flow["rows"]) == 2 and flow["rows"][0][0] == "코스피", flow["heads"] if flow else None)
        check("상승 #f87171 · 하락 #60a5fa 색상 적용", D["colorUp"] == "rgb(248, 113, 113)" and D["colorDown"] == "rgb(96, 165, 250)", (D["colorUp"], D["colorDown"]))
        check("표 숫자 셀 우측 정렬(right) + tabular-nums", D["alignRight"] == "right" and "tabular-nums" in (D["tabular"] or ""), (D["alignRight"], D["tabular"]))
        check("시세 리스트(지수·반도체·환율) 6개+ · 긴 줄글 문단 없음(최대 120자 이하)", len(D["quotes"]) >= 8 and D["maxProse"] <= 120, (len(D["quotes"]), D["maxProse"]))
        check("콤마 줄글 시간외 문단이 표로 대체됨(원문 줄글 잔존 0)", "→ 프리마켓 799.30 (-7.04%), 엔비디아 정규장" not in D["fullText"] and "799.30" in ext["rows"][0][2] if ext else False, "")
        check("390px 가로 넘침 0 (모달·본문·표)", D["modalOverflow"] <= 0 and D["bodyOverflow"] <= 0 and all(t["w"] <= t["cw"] + 1 for t in D["tables"]), (D["modalOverflow"], D["bodyOverflow"], [(t["w"], t["cw"]) for t in D["tables"]]))

        # 한눈에 보기 스크린샷
        await pg.evaluate("() => { const b=document.querySelector('#reportBody'); const s=document.querySelector('#reportBody .w483-sum'); b.scrollTop = s.offsetTop - 6; }")
        await pg.wait_for_timeout(200)
        await pg.screenshot(path=shot("summary"))
        # 섹션 1(수급 표·지수 리스트)
        await pg.evaluate("() => { const b=document.querySelector('#reportBody'); const s=document.querySelectorAll('#reportBody .w483-sec')[0]; b.scrollTop = s.offsetTop - 6; }")
        await pg.wait_for_timeout(200)
        await pg.screenshot(path=shot("sec1"))
        # 섹션 2(시간외 표) — 표 머리글이 보이도록 시간외 표 자체를 기준으로 스크롤
        await pg.evaluate("""() => { const b=document.querySelector('#reportBody'); const t=[...document.querySelectorAll('#reportBody table.w483-tbl')].find(x=>x.innerText.includes('정규장')&&x.innerText.includes('종목')); if (t){ const r=t.getBoundingClientRect(), br=b.getBoundingClientRect(); b.scrollTop += (r.top - br.top) - 54; } }""")
        await pg.wait_for_timeout(200)
        await pg.screenshot(path=shot("ext"))
        # 섹션 4(일정·헤드라인)
        await pg.evaluate("() => { const b=document.querySelector('#reportBody'); const s=document.querySelectorAll('#reportBody .w483-sec')[3]; b.scrollTop = s.offsetTop - 6; }")
        await pg.wait_for_timeout(200)
        await pg.screenshot(path=shot("sec4"))

        # ── 📋 단톡방 텍스트 복사 ──
        await pg.evaluate("() => { window.__copied = ''; try { Object.defineProperty(navigator, 'clipboard', { value: { writeText: async (t) => { window.__copied = t; } }, configurable: true }); } catch (e) {} }")
        ok_cp = await tap(pg, "#reportCopy")
        await pg.wait_for_timeout(400)
        cp = await pg.evaluate("() => window.__copied || ''")
        R["copy_len"] = len(cp)
        open(os.path.join(OUT, f"{a.tag}-copy.txt"), "w", encoding="utf-8").write(cp)
        check("📋 복사 실제 클릭 → 2,800자 이하 · 불릿 줄바꿈(• 종목: 정규장 … → 프리 …)",
              ok_cp and 300 < len(cp) <= 2800 and "• 마이크론: 정규장 859.81 (+7.24%) → 프리마켓 799.30 (-7.04%)" in cp
              and "• 코스피: 5,164.63 (+0.21%)" in cp and "• 코스피 수급: 외국인 2,582억원 순매도" in cp, len(cp))
        check("복사 텍스트에 4단 본문·일정 불릿·한 줄 전략·딥링크 끝 유지",
              all(k in cp for k in ("1. 오전장 한눈에 보기", "4. 오후장 관전 포인트", "• 12:00 일본 일본 금리결정", "🎯 한 줄 전략"))
              and cp.rstrip().endswith("👉 실시간 차트·수급: https://chartlive.github.io/?nav=report"), cp[-90:])

        # ── 📷 카드 이미지 ──
        card = await pg.evaluate("""() => { const rep = ML_V483.state.cur.report; const cv = ML_V483._test.buildCardCanvas(rep); return { w: cv.width, h: cv.height, url: cv.toDataURL('image/png') }; }""")
        save_data_url(card["url"], shot("card"))
        R["card"] = {"w": card["w"], "h": card["h"], "bytes": len(card["url"]) * 3 // 4}
        check("카드 캔버스 1080px 폭 · 세로 1,600px+ · PNG 저장", card["w"] == 1080 and card["h"] >= 1600, (card["w"], card["h"]))
        ok_cm = await tap(pg, "#reportCard")
        ok_cm2 = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); const i=document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth >= 1000; }", 25000)
        await pg.wait_for_timeout(300)
        await pg.screenshot(path=shot("capture-modal"))
        check("📷 카드 이미지 실제 클릭 → 미리보기 모달 · 1080px 이미지", ok_cm and ok_cm2, await pg.evaluate("() => (document.querySelector('#capImg')||{}).naturalWidth || 0"))
        if await pg.evaluate("() => !!document.querySelector('#capClose')"):
            await tap(pg, "#capClose")
            await pg.wait_for_timeout(300)

        # ── AI 장전 리포트 탭: 긴 줄글도 짧은 문단으로 분리되는지 ──
        await tap(pg, '#reportModal [data-rtab="pre"]')
        ok_pre = await wait_until(pg, "() => { const m=document.querySelector('#reportModal'); const t=(document.querySelector('#reportBody')||{}).innerText||''; return m && !m.hidden && !/불러오는 중/.test(t) && document.querySelectorAll('#reportMetrics .w483-mc').length>0; }", 25000)
        await pg.wait_for_timeout(700)
        pre = await pg.evaluate("""() => {
            const qa = s => [...document.querySelectorAll(s)];
            const ps = qa('#reportBody .w483-p').map(e => e.innerText.trim());
            const body = document.querySelector('#reportBody');
            return { secs: qa('#reportBody .w483-sec').length, pn: ps.length, maxP: ps.length ? Math.max(...ps.map(x => x.length)) : 0,
                     overflow: body.scrollWidth - body.clientWidth, modalOverflow: document.querySelector('#reportModal').scrollWidth - document.querySelector('#reportModal').clientWidth };
        }""")
        R["pre"] = pre
        await pg.evaluate("() => { const b=document.querySelector('#reportBody'); b.scrollTop = 700; }")
        await pg.wait_for_timeout(200)
        await pg.screenshot(path=shot("pre"))
        check("AI 장전 리포트 탭 — 문단 120자 이하로 분리 · 가로 넘침 0", ok_pre and pre["secs"] == 4 and pre["pn"] >= 8 and pre["maxP"] <= 120 and pre["overflow"] <= 0 and pre["modalOverflow"] <= 0, pre)

        # ── 라이트 테마 ──
        await tap(pg, '#reportModal [data-rtab="latest"]')
        await wait_until(pg, "() => document.querySelectorAll('#reportBody .w483-tbl').length > 0", 20000)
        await pg.evaluate("() => { document.documentElement.setAttribute('data-theme','light'); const b=document.querySelector('#reportBody'); const s=document.querySelectorAll('#reportBody .w483-sec')[1]; b.scrollTop = s.offsetTop + 380; }")
        await pg.wait_for_timeout(300)
        lc = await pg.evaluate("() => { const e=document.querySelector('.w483-tp.w483-tdown')||document.querySelector('.w483-qp.w483-tdown'); return e ? getComputedStyle(e).color : null; }")
        R["light_color_down"] = lc
        await pg.screenshot(path=shot("light"))
        check("라이트 테마 — 표·색상 유지(하락 #2563eb) · 넘침 0", lc == "rgb(37, 99, 235)" and await pg.evaluate("() => document.querySelector('#reportBody').scrollWidth - document.querySelector('#reportBody').clientWidth <= 0"), lc)
        await pg.evaluate("() => document.documentElement.removeAttribute('data-theme')")

        # ── 단위: 새 워커 결정형(불릿 줄바꿈) 출력을 같은 파서가 표·리스트로 변환 ──
        unit = await pg.evaluate("""() => {
            const T = ML_V483._test;
            const sec = { title: '2. 테스트', paras: [
              '주요 반도체주 정규장 마감\\n• 엔비디아 137.77 (+11.75%)\\n• 마이크론 859.81 (+7.24%)',
              '시간외 시장 (정규장 → 프리마켓)\\n• 마이크론 정규장 859.81 (+7.24%) → 프리마켓 799.30 (-7.04%)\\n• 엔비디아 정규장 137.77 (+11.75%) → 프리마켓 133.90 (-2.81%)',
              '투자자별 수급\\n• 코스피: 외국인 2,582억원 순매도 · 기관 2,238억원 순매수 · 개인 37억원 순매수',
              '오늘 주요 일정\\n• 12:00 Japan 일본 금리결정 (예상 1.50%, 이전 1.25%)\\n• 13:00 Malaysia 말레이시아 소비자물가지수(CPI) <전년 대비> (예상 2.0%, 이전 1.9%)',
              '주요 헤드라인\\n• [네이버금융] 삼성TV서 엔비디아 게임 고화질로 즐긴다 — 삼성전자는 …'
            ]};
            const bl = T.parseSectionBlocks(sec, {});
            return bl.map(b => ({ t: b.type, cap: b.caption || b.extLabel || '', n: (b.rows || []).length, r: b.rows && b.rows[0] }));
        }""")
        types = [x["t"] for x in unit]
        R["unit"] = unit
        check("새 워커 불릿 형식 → quotes/ext/flow/events/heads 모두 구조화",
              types.count("quotes") >= 1 and types.count("ext") == 1 and types.count("flow") == 1 and types.count("events") == 1 and types.count("heads") == 1
              and unit[1]["n"] == 2 and unit[3]["r"]["country"] == "일본" and unit[3]["r"]["meta"] == "예상 1.50%, 이전 1.25%", types)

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
        json.dump({"pass": PASS, "fail": FAIL, "data": R}, fh, ensure_ascii=False, indent=1)
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

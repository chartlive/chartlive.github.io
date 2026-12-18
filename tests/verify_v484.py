#!/usr/bin/env python3
"""v4.8.4 검수 — 📰 데일리 리포트 알찬 내용·야간선물·미 선물·시간외·뉴스 요약·카드 전체 문단
                     + 📊 코스피200 선물 매매동향 주간/야간 배지·기준 시각.

원칙: 사용자가 실제로 누르는 것과 같은 실제 클릭(mouse/touch)으로 검증한다.
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v484.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v484.py --local
"""
import argparse, asyncio, functools, http.server, json, os, re, socketserver, sys, threading, time
import urllib.parse, urllib.request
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
                    await pg.wait_for_timeout(120)
                    await el.click()
                    return True
        except Exception:
            pass
        await pg.wait_for_timeout(250)
    return False


async def new_page(b, base, ua=UA):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              has_touch=True, is_mobile=True, locale="ko-KR", user_agent=ua, permissions=[])
    pg = await ctx.new_page()
    errs, con = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: con.append(m.text[:200]) if m.type == "error" else None)
    await pg.goto(base, wait_until="load")
    return ctx, pg, errs, con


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
    ap.add_argument("--port", type=int, default=8944)
    ap.add_argument("--tag", default="v484")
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
        ctx, pg, errs, con = await new_page(b, base)
        ok_ban = await wait_banner(pg)
        await pg.wait_for_timeout(600)

        # ═══════════ 0) 버전 · 홈 배너 ═══════════
        R["ver"] = await pg.evaluate("""() => ({
            app: (typeof VERSION === 'string' ? VERSION : '?'),
            rpt: (window.ML_V484 && ML_V484.version) || (window.ML_V483 && ML_V483.version) || null,
            w480: (window.ML_V480 && ML_V480.version) || null,
            banner: !!document.querySelector('#reportBanner'),
            sum: (document.querySelector('#reportBannerSum') || {}).textContent || '',
            overflow: document.documentElement.scrollWidth - window.innerWidth,
        })""")
        v = R["ver"]
        check("앱 버전 v4.8.4", v["app"] == "v4.8.4", v["app"])
        check("리포트 모듈 4.8.4 (ML_V484)", v["rpt"] == "4.8.4", v["rpt"])
        check("AI 위젯 모듈 유지(4.8.2)", v["w480"] == "4.8.2", v["w480"])
        check("홈 배너 로드 성공 · 390px 가로 넘침 0px", ok_ban and v["banner"] and v["overflow"] <= 0, (v["sum"][:40], v["overflow"]))
        await pg.screenshot(path=shot("home-banner"))

        # ═══════════ 1) API 실측 — 오늘 장전 리포트(캐시) 내용 검증 ═══════════
        api = await pg.evaluate("""async (w) => {
            const t0 = performance.now();
            const r = await fetch(w + '/report/daily?type=auto', { cache: 'no-store' });
            const j = await r.json();
            return { status: r.status, ms: Math.round(performance.now() - t0), j };
        }""", WORKER)
        j = api["j"]
        rep = j.get("report") or {}
        facts = rep.get("facts") or {}
        R["api"] = {"status": api["status"], "ms": api["ms"], "cached": j.get("cached"), "type": j.get("type"), "date": j.get("date"),
                    "v": rep.get("v"), "source": rep.get("source"), "model": rep.get("model"), "aiCheck": rep.get("aiCheck"),
                    "fut": facts.get("fut"), "futDay": facts.get("futDay"), "usFut": facts.get("usFut"),
                    "headlines": len(rep.get("headlines") or []), "metrics": len(rep.get("metrics") or []),
                    "sections": len(rep.get("sections") or []), "summary": len(rep.get("summary") or [])}
        check("API /report/daily?type=auto → 200 · 오늘 장전 리포트", api["status"] == 200 and j.get("ok") and j.get("date") == R["today"] and j.get("type") == "pre", (api["status"], j.get("date"), j.get("type")))
        check("리포트 워커 버전 v1.8.4 · KV 캐시 히트", rep.get("v") == "1.8.4" and j.get("cached") is True and api["ms"] < 2500, (rep.get("v"), api["ms"]))
        check("생성 출처(AI 또는 결정형) · 섹션 4 · 요약 8 · 지표 15+", rep.get("source") in ("ai", "deterministic") and len(rep.get("sections") or []) == 4 and len(rep.get("summary") or []) == 8 and len(rep.get("metrics") or []) >= 15, R["api"]["source"])

        # ① 야간선물
        fut = facts.get("fut") or {}
        check("① 아침 선물 = 코스피200 야간선물(KIS CM) — night=true · 라벨 야간선물 · 등락률 수치",
              fut.get("night") is True and "야간선물" in (fut.get("label") or "") and (fut.get("v") or 0) > 0 and (fut.get("pc") or 0) != 0 and str(fut.get("src") or "").startswith("kis-cm"),
              (fut.get("label"), fut.get("v"), fut.get("pc"), fut.get("src"), fut.get("code")))
        # ② 미국 지수 선물
        usf = {x.get("key"): x for x in (facts.get("usFut") or [])}
        check("② 미국 지수 선물 NQ=F·ES=F·YM=F 실시간 수집",
              all(k in usf and (usf[k].get("v") or 0) > 0 for k in ("NQ=F", "ES=F", "YM=F")),
              [(k, usf[k].get("v"), usf[k].get("pc")) for k in ("NQ=F", "ES=F", "YM=F") if k in usf])
        # ③ 시간외(애프터/프리마켓)
        us = {x.get("key"): x for x in (facts.get("us") or [])}
        ext_syms = [k for k in ("NVDA", "MU", "AAPL", "TSLA", "TSM", "AVGO") if us.get(k) and (us[k].get("ext") or {}).get("p")]
        mu = us.get("MU") or {}
        check("③ 주요주 시간외(애프터/프리) 시세 6종(NVDA·MU·AAPL·TSLA·TSM·AVGO)",
              len(ext_syms) == 6, [(k, (us[k].get("ext") or {}).get("type"), (us[k].get("ext") or {}).get("pc")) for k in ext_syms])
        check("③ 마이크론 정규장 등락 + 시간외 등락 동시 확보(정규≠시간외 방향)",
              (mu.get("pc") or 0) != 0 and bool(mu.get("ext")) and mu["ext"].get("pc") is not None and mu["ext"].get("type") in ("post", "pre"),
              (mu.get("pc"), (mu.get("ext") or {})))
        # ④ 뉴스
        heads = rep.get("headlines") or []
        with_desc = [h for h in heads if len(h.get("desc") or "") >= 40]
        srcs = sorted({h.get("src") for h in heads})
        check("④ 뉴스 헤드라인 12~15건 수집", 12 <= len(heads) <= 15, len(heads))
        check("④ 요약(desc 40자+) 포함 헤드라인 10건+ · 국내/해외/코인 출처 혼합",
              len(with_desc) >= 10 and len(srcs) >= 3, (len(with_desc), srcs[:8]))
        # ⑤ 본문 깊이
        secs = rep.get("sections") or []
        para_counts = [len(s.get("paras") or []) for s in secs]
        sec_chars = [sum(len(p) for p in (s.get("paras") or [])) for s in secs]
        alltext = " ".join(" ".join(s.get("paras") or []) for s in secs)
        check("⑤ 4단 섹션 모두 2~4문단(문단 수 2 이상)", all(n >= 2 for n in para_counts), para_counts)
        check("⑤ 섹션별 본문 250자+ · 전체 1,200자+ (알찬 분량)", all(c >= 250 for c in sec_chars) and sum(sec_chars) >= 1200, sec_chars)
        ext_word = any(k in alltext for k in ("시간외", "애프터마켓", "프리마켓"))
        check("⑤ 본문에 야간선물·미 선물·시간외(애프터/프리)·수급·DRAM 모두 반영",
              "야간선물" in alltext and ("나스닥100" in alltext or "S&P500 선물" in alltext) and ext_word
              and ("순매도" in alltext or "순매수" in alltext) and "DRAM" in alltext,
              ("야간선물" in alltext, "나스닥100" in alltext or "S&P500 선물" in alltext, ext_word))
        # ⑥ shareText
        st = j.get("shareText") or ""
        R["shareText_len"] = len(st)
        check("⑥ shareText 1,500~2,800자 · 단톡방 번호 4단 + 딥링크 끝 유지",
              len(st) > 1500 and len(st) <= 2800 and all(k in st for k in ("1. 오늘 시장 한눈에 보기", "2. 반도체·주요 섹터 체크", "3. 환율·금리·매크로 흐름", "4. 오늘/내일 체크 일정"))
              and st.rstrip().endswith("👉 실시간 차트·수급: https://chartlive.github.io/?nav=report"), len(st))
        last_paras = [s["paras"][-1][:24] for s in secs if s.get("paras")]
        check("⑥ shareText 에 각 섹션 마지막 문단까지 포함(전체 문단 렌더)",
              all(lp in st for lp in last_paras), [lp in st for lp in last_paras])

        # ═══════════ 2) 배너 실제 클릭 → 리포트 모달 (전체 문단·헤드라인 요약) ═══════════
        await tap(pg, "#reportBanner")
        ok_modal = await wait_modal_report(pg)
        R["modal"] = await pg.evaluate("""() => {
            const m = document.querySelector('#reportModal');
            const secEls = [...document.querySelectorAll('#reportBody .w483-sec')];
            const mcs = [...document.querySelectorAll('#reportMetrics .w483-mc')];
            return { open: !!(m && !m.hidden), metrics: mcs.length,
                     metricLabels: mcs.map(e => (e.querySelector('.w483-mc-l') || {}).textContent || ''),
                     metricVals: mcs.map(e => (e.querySelector('.w483-mc-v') || {}).textContent || ''),
                     secs: secEls.map(e => ({ h: (e.querySelector('h3') || {}).innerText || '', ps: [...e.querySelectorAll('p')].map(p => p.innerText.length) })),
                     sum: document.querySelectorAll('#reportBody .w483-sum li').length,
                     strat: ((document.querySelector('.w483-strat span') || {}).innerText || ''),
                     heads: document.querySelectorAll('.w483-heads a').length,
                     headsDesc: document.querySelectorAll('.w483-heads a span i').length,
                     overflow: document.querySelector('#reportModal').scrollWidth - document.querySelector('#reportModal').clientWidth };
        }""")
        mm = R["modal"]
        total_metrics = len(rep.get("metrics") or [])
        check("배너 실제 클릭 → #reportModal 열림 · 390px 넘침 0px", ok_modal and mm["open"] and mm["overflow"] <= 0, mm["overflow"])
        check("모달 첫 화면 지표 12개(접힘) · '코스피200 야간선물·나스닥100 선물·S&P500 선물·마이크론 시간외' 칩 포함",
              mm["metrics"] == min(12, total_metrics) and any("야간선물" in x for x in mm["metricLabels"]) and any("나스닥100 선물" in x for x in mm["metricLabels"])
              and any("S&P500 선물" in x for x in mm["metricLabels"]) and any("마이크론 시간외" in x for x in mm["metricLabels"]),
              (mm["metrics"], [x for x in mm["metricLabels"] if "선물" in x or "시간외" in x]))
        sec_ok = len(mm["secs"]) == 4 and all(len(mm["secs"][i]["ps"]) == len(secs[i]["paras"]) for i in range(4))
        check("모달 4단 섹션 — 각 섹션의 모든 문단(API 문단 수와 일치)을 빠짐없이 렌더",
              sec_ok, [(x["h"][:18], x["ps"]) for x in mm["secs"]])
        check("모달 요약 8개 · 한 줄 전략 · 헤드라인 8건(요약문 포함) 렌더",
              mm["sum"] == 8 and len(mm["strat"]) > 6 and mm["heads"] == min(8, len(heads)) and mm["headsDesc"] >= 5,
              (mm["sum"], len(mm["strat"]), mm["heads"], mm["headsDesc"]))
        await pg.screenshot(path=shot("report-modal"))
        # '지표 더 보기' 실제 클릭 → 전체 지표 펼침 / 다시 누르면 접힘
        ok_more = await tap(pg, "#reportMetricsMore")
        R["more"] = await pg.evaluate("() => ({ n: document.querySelectorAll('#reportMetrics .w483-mc').length, btn: (document.querySelector('#reportMetricsMore') || {}).innerText || '' })")
        check("'지표 더 보기' 실제 클릭 → 전체 지표 펼침", ok_more and R["more"]["n"] == total_metrics and R["more"]["n"] >= 15, R["more"])
        await tap(pg, "#reportMetricsMore")
        R["more_fold"] = await pg.evaluate("() => ({ n: document.querySelectorAll('#reportMetrics .w483-mc').length, btn: (document.querySelector('#reportMetricsMore') || {}).innerText || '' })")
        check("다시 클릭 → 지표 12개로 접힘 · 버튼 라벨 유지", R["more_fold"]["n"] == min(12, total_metrics) and "더 보기" in R["more_fold"]["btn"], R["more_fold"])
        # 본문 섹션(풍성해진 문단)이 실제로 보이는 스크린샷
        await pg.evaluate("() => { const b=document.querySelector('#reportBody'); const s=document.querySelector('#reportBody .w483-sec'); if (b && s) b.scrollTop = s.offsetTop - 8; }")
        await pg.wait_for_timeout(250)
        await pg.screenshot(path=shot("report-sections"))
        await pg.evaluate("() => { const b=document.querySelector('#reportBody'); if (b) b.scrollTop = 0; }")
        await pg.wait_for_timeout(150)

        # ═══════════ 3) 📋 단톡방 텍스트 복사 (실제 클릭) ═══════════
        await pg.evaluate("""() => { window.__copied = ''; try { Object.defineProperty(navigator, 'clipboard', { value: { writeText: async (t) => { window.__copied = t; } }, configurable: true }); } catch (e) {} }""")
        await tap(pg, "#reportCopy")
        await pg.wait_for_timeout(500)
        ct = await pg.evaluate("() => window.__copied || ''")
        R["copy_len"] = len(ct)
        check("📋 복사 실제 클릭 → 1,500~2,800자 · 4단 본문 + 딥링크 끝",
              len(ct) > 1500 and len(ct) <= 2800 and all(k in ct for k in ("1. 오늘 시장 한눈에 보기", "2. 반도체·주요 섹터 체크", "3. 환율·금리·매크로 흐름", "4. 오늘/내일 체크 일정"))
              and ct.rstrip().endswith("👉 실시간 차트·수급: https://chartlive.github.io/?nav=report"), len(ct))
        check("복사 텍스트에 야간선물·미 선물·시간외 수치·섹션 마지막 문단 포함",
              all(k in ct for k in ("야간선물", "나스닥100 선물", "시간외")) and all(s["paras"][-1][:20] in ct for s in secs),
              [k in ct for k in ("야간선물", "나스닥100 선물", "시간외")])

        # ═══════════ 4) 📷 카드 이미지 — 모든 문단(최대 3) 렌더 ═══════════
        await tap(pg, "#reportCard")
        ok_cap = await wait_until(pg, "() => { const m=document.querySelector('#capModal'); return m && !m.hidden && document.querySelector('#capImg').naturalWidth > 0; }", 25000)
        R["cap"] = await pg.evaluate("""() => {
            const img = document.querySelector('#capImg');
            const rep = ML_V484.state.cur.report;
            let cmp = null;
            try {
                const cvFull = ML_V484._test.buildCardCanvas(rep);
                const cut = JSON.parse(JSON.stringify(rep));
                cut.sections.forEach(s => { s.paras = (s.paras || []).slice(0, 1); });
                const cvOne = ML_V484._test.buildCardCanvas(cut);
                cmp = { fullH: cvFull.height, oneH: cvOne.height, oneH_first: cvOne.height };
            } catch (e) { cmp = { err: String(e) }; }
            return { open: !!(document.querySelector('#capModal') && !document.querySelector('#capModal').hidden),
                     w: img ? img.naturalWidth : 0, h: img ? img.naturalHeight : 0,
                     name: (typeof CAP !== 'undefined' ? CAP.name : ''),
                     size: (typeof CAP !== 'undefined' && CAP.blob ? CAP.blob.size : 0),
                     cmp };
        }""")
        cp = R["cap"]
        check("📷 카드 이미지 실제 클릭 → #capModal 미리보기 · 1080px 폭 · 세로 1,600px+",
              ok_cap and cp["open"] and cp["w"] == 1080 and cp["h"] >= 1600, (cp["w"], cp["h"]))
        check("카드 캔버스가 2·3번째 문단까지 그려 높이가 커짐(첫 문단만일 때보다 500px+)",
              bool(cp["cmp"]) and not cp["cmp"].get("err") and cp["cmp"]["fullH"] - cp["cmp"]["oneH"] >= 500,
              cp["cmp"])
        check("카드 PNG 파일명·용량 100KB+", cp["name"].startswith("market-live-daily-report-pre-") and cp["size"] > 100000, (cp["name"], cp["size"]))
        await pg.screenshot(path=shot("report-capture"))
        await tap(pg, "#capClose")
        await pg.wait_for_timeout(400)
        check("카드 모달 ✕ 닫힘(리포트 모달 유지)", await pg.evaluate("() => document.querySelector('#capModal').hidden && !document.querySelector('#reportModal').hidden"), "")

        # ═══════════ 5) 🔗 링크 공유 · 닫기 ═══════════
        await pg.evaluate("""() => { window.__shareCalls = []; try { Object.defineProperty(navigator, 'share', { value: async (o) => { window.__shareCalls.push(o); }, configurable: true }); } catch (e) {} }""")
        await tap(pg, "#reportLink")
        await pg.wait_for_timeout(500)
        lk = await pg.evaluate("() => (window.__shareCalls || []).map(o => o.text || '')")
        check("🔗 링크 공유 실제 클릭 → ?nav=report 딥링크 전달", bool(lk) and any("https://chartlive.github.io/?nav=report" in x for x in lk), lk)
        await tap(pg, "#reportClose")
        await pg.wait_for_timeout(300)
        check("리포트 모달 ✕ 닫힘", await pg.evaluate("() => document.querySelector('#reportModal').hidden"), "")

        # ═══════════ 6) 📊 코스피200 선물 매매동향 — 주간/야간 배지 · 기준 시각 ═══════════
        await wait_until(pg, "() => !!document.querySelector('#hTrend .trm[data-trm=\"FUT\"]')", 25000)
        # 6a) 장중(현재) KOSPI·KOSDAQ — '실시간 (HH:MM 기준)'
        R["tr_open"] = await pg.evaluate("""() => {
            const q = (s) => document.querySelector(s);
            const txt = (e) => e ? e.innerText.replace(/\\s+/g, ' ').trim() : '';
            return { phase: (typeof MKT_TREND !== 'undefined' ? MKT_TREND.phase : ''),
                     kBadge: txt(q('.trm[data-trm="KOSPI"] .trbadge')),
                     kStamp: txt(q('.trm[data-trm="KOSPI"] .trm-d')),
                     qBadge: txt(q('.trm[data-trm="KOSDAQ"] .trbadge')),
                     hBadge: txt(q('#hTrendBadge')) };
        }""")
        to = R["tr_open"]
        if to["phase"] == "open":
            check("코스피 매동 장중 배지 '● 실시간 (HH:MM 기준)' · 기준 시각 표시",
                  re.search(r"실시간\s*\(\d{2}:\d{2}\s*기준\)", to["kBadge"]) is not None and re.search(r"\d{2}\.\d{2} \d{2}:\d{2} 기준", to["kStamp"]) is not None,
                  (to["kBadge"], to["kStamp"]))
            check("코스닥 매동 장중 배지에도 기준 시각 표시", re.search(r"실시간\s*\(\d{2}:\d{2}\s*기준\)", to["qBadge"]) is not None, to["qBadge"])
        else:
            check("코스피 매동 배지 — 장중 아님(현재 phase 확인)", True, to["phase"])

        # 6b) FUT 선물 탭 실제 클릭 → 주간장 배지 + '12.18 HH:MM 기준'
        await tap(pg, '[data-trmk="fut"]')
        await pg.wait_for_timeout(500)
        R["fut_day"] = await pg.evaluate("""() => {
            const card = document.querySelector('.trm[data-trm="FUT"]');
            const txt = (e) => e ? e.innerText.replace(/\\s+/g, ' ').trim() : '';
            return { sess: card ? card.getAttribute('data-futsess') : '', badge: txt(card && card.querySelector('.trbadge')),
                     stamp: txt(card && card.querySelector('.trm-d')), note: txt(card && card.querySelector('.trm-note')),
                     hBadge: txt(document.querySelector('#hTrendBadge')), hDate: txt(document.querySelector('#hTrendDate')) };
        }""")
        fd = R["fut_day"]
        # 이 검수가 실제로 주간장 시간대가 아니면(저녁·주말 실행) 시간을 주간장으로 고정해 확인한다
        if fd["sess"] != "day":
            await pg.evaluate("""() => { window.__realNow = Date.now; Date.now = () => Date.parse('2026-12-18T10:00:00+09:00'); renderMktTrend(); }""")
            await pg.wait_for_timeout(300)
            fd = await pg.evaluate("""() => {
                const card = document.querySelector('.trm[data-trm="FUT"]');
                const txt = (e) => e ? e.innerText.replace(/\\s+/g, ' ').trim() : '';
                return { sess: card ? card.getAttribute('data-futsess') : '', badge: txt(card && card.querySelector('.trbadge')),
                         stamp: txt(card && card.querySelector('.trm-d')), note: txt(card && card.querySelector('.trm-note')),
                         hBadge: txt(document.querySelector('#hTrendBadge')), hDate: txt(document.querySelector('#hTrendDate')) };
            }""")
            await pg.evaluate("() => { Date.now = window.__realNow; }")
        R["fut_day"] = fd
        check("☀️ 선물 매동 주간장 — '주간장 · ● 실시간' 배지 + '12.18 HH:MM 기준' 시각",
              fd["sess"] == "day" and "주간장" in fd["badge"] and "실시간" in fd["badge"] and re.search(r"\d{2}\.\d{2} \d{2}:\d{2} 기준", fd["stamp"]) is not None,
              (fd["sess"], fd["badge"], fd["stamp"]))
        check("선물 탭 상단 배지도 주간장 실시간으로 동기화", "주간장" in fd["hBadge"] and "실시간" in fd["hBadge"], fd["hBadge"])
        check("주간장 안내문 표시(주간 정규장 08:45~15:45)", "08:45~15:45" in fd["note"] or "주간 정규장" in fd["note"], fd["note"][:60])

        # 6c) 야간장(평일 22:30 KST)으로 시간 고정 → 🌙 야간장 (주간 마감 기준) + 안내문
        await pg.evaluate("""() => { window.__realNow = Date.now; Date.now = () => Date.parse('2026-12-18T22:30:00+09:00'); renderMktTrend(); }""")
        await pg.wait_for_timeout(300)
        R["fut_night"] = await pg.evaluate("""() => {
            const card = document.querySelector('.trm[data-trm="FUT"]');
            const txt = (e) => e ? e.innerText.replace(/\\s+/g, ' ').trim() : '';
            return { sess: card ? card.getAttribute('data-futsess') : '', badge: txt(card && card.querySelector('.trbadge')),
                     stamp: txt(card && card.querySelector('.trm-d')), note: txt(card && card.querySelector('.trm-note')),
                     hBadge: txt(document.querySelector('#hTrendBadge')) };
        }""")
        fn = R["fut_night"]
        check("🌙 야간선물(22:30) — '야간장 (주간 마감 기준)' 배지",
              fn["sess"] == "night" and "야간장 (주간 마감 기준)" in fn["badge"], (fn["sess"], fn["badge"]))
        check("🌙 야간 안내문 '야간선물은 실시간 투자자별 매매동향이 제공되지 않아 직전 주간 정규장 마감 수치예요.'",
              "야간선물은 실시간 투자자별 매매동향이 제공되지 않아 직전 주간 정규장 마감 수치예요." in fn["note"], fn["note"])
        check("야간 기준 시각 표기 '12.18 주간장 마감 기준' · 상단 배지도 야간장",
              "주간장 마감 기준" in fn["stamp"] and "야간장" in fn["hBadge"], (fn["stamp"], fn["hBadge"]))
        await pg.screenshot(path=shot("fut-trend-night"))

        # 6d) 장외/주말(토 12:00) → '주간장 마감' 배지 + 날짜
        await pg.evaluate("""() => { Date.now = () => Date.parse('2026-12-19T12:00:00+09:00'); renderMktTrend(); }""")
        await pg.wait_for_timeout(300)
        R["fut_closed"] = await pg.evaluate("""() => {
            const card = document.querySelector('.trm[data-trm="FUT"]');
            const txt = (e) => e ? e.innerText.replace(/\\s+/g, ' ').trim() : '';
            return { sess: card ? card.getAttribute('data-futsess') : '', badge: txt(card && card.querySelector('.trbadge')),
                     stamp: txt(card && card.querySelector('.trm-d')), note: txt(card && card.querySelector('.trm-note')) };
        }""")
        fc = R["fut_closed"]
        check("주말/장외 — '주간장 마감' 배지 + 날짜 표시", fc["sess"] == "closed" and fc["badge"] == "주간장 마감" and re.search(r"\d{4}\.\d{2}\.\d{2}", fc["stamp"]) is not None, (fc["badge"], fc["stamp"]))
        await pg.evaluate("() => { Date.now = window.__realNow; renderMktTrend(); }")
        await pg.wait_for_timeout(300)

        # 6e) 선물 카드 실제 클릭 → 상세 시트의 '오늘의 투자자 매매동향'도 같은 배지·안내문
        await tap(pg, '.trm[data-trm="FUT"]')
        ok_det = await wait_until(pg, "() => !!document.querySelector('#dTrendSec')", 12000)
        R["fut_detail"] = await pg.evaluate("""() => {
            const s = document.querySelector('#dTrendSec');
            const txt = (e) => e ? e.innerText.replace(/\\s+/g, ' ').trim() : '';
            return { ok: !!s, sess: s ? s.getAttribute('data-futsess') : '', badge: txt(s && s.querySelector('.trbadge')),
                     head: txt(s && s.querySelector('.trsec-h')), note: txt(s && s.querySelector('.trnote')) };
        }""")
        fd2 = R["fut_detail"]
        check("선물 카드 실제 클릭 → 상세 시트 매동 섹션 열림 · 주간/야간 배지·기준 시각 표시",
              ok_det and fd2["ok"] and (fd2["sess"] == "day" and "주간장" in fd2["badge"] and re.search(r"\d{2}\.\d{2} \d{2}:\d{2} 기준", fd2["head"])) or
              (fd2["sess"] == "night" and "야간장" in fd2["badge"]) or (fd2["sess"] == "closed" and "주간장 마감" in fd2["badge"]),
              (fd2["sess"], fd2["badge"], fd2["head"][-40:]))
        check("상세 시트 하단 안내문에 주간/야간 기준 설명 포함",
              any(k in fd2["note"] for k in ("야간선물은 실시간", "주간 정규장", "주간 정규장 마감 기준")), fd2["note"][:60])
        # 상세 시트 야간 모의 — 같은 렌더 함수로 확인
        R["fut_detail_night"] = await pg.evaluate("""() => {
            window.__realNow2 = Date.now; Date.now = () => Date.parse('2026-12-18T22:30:00+09:00');
            const d = MKT_TREND.data.fut;
            const html = futTrendHtml(d, MKT_TREND.phase);
            Date.now = window.__realNow2;
            const box = document.createElement('div'); box.innerHTML = html;
            const txt = (e) => e ? e.innerText.replace(/\\s+/g, ' ').trim() : '';
            return { sess: box.querySelector('#dTrendSec').getAttribute('data-futsess'), badge: txt(box.querySelector('.trbadge')),
                     head: txt(box.querySelector('.trsec-h')), note: txt(box.querySelector('.trnote')) };
        }""")
        fdn = R["fut_detail_night"]
        check("상세 시트 야간 모의 — 🌙 야간장 (주간 마감 기준) 배지 + 안내문 + 기준 시각",
              fdn["sess"] == "night" and "야간장 (주간 마감 기준)" in fdn["badge"] and "야간선물은 실시간 투자자별 매매동향이 제공되지 않아 직전 주간 정규장 마감 수치예요." in fdn["note"]
              and "주간장 마감 기준" in fdn["head"], (fdn["badge"], fdn["head"][-40:]))
        await tap(pg, "#sheetClose")
        await pg.wait_for_timeout(400)

        # ═══════════ 7) 탭 전환 · 딥링크 · JS 오류 ═══════════
        await tap(pg, "#reportBanner")
        await wait_modal_report(pg)
        await tap(pg, '#reportModal [data-rtab="close"]')
        await pg.wait_for_timeout(3500)
        R["tabClose"] = await pg.evaluate("""() => ({ tabs: [...document.querySelectorAll('#reportModal [data-rtab]')].map(e => e.getAttribute('data-rtab') + ':' + (e.classList.contains('on') ? 'on' : 'off')),
            body: (document.querySelector('#reportBody') ? document.querySelector('#reportBody').innerText : '').slice(0, 120) })""")
        check("장마감 탭 실제 클릭 → 탭 전환·콘텐츠/발행 예정 안내", "close:on" in R["tabClose"]["tabs"], R["tabClose"]["tabs"])
        await tap(pg, '#reportModal [data-rtab="pre"]')
        await wait_modal_report(pg, 20000)
        await tap(pg, "#reportClose")
        await pg.wait_for_timeout(300)

        ctx2, pg2, errs2, con2 = await new_page(b, base + "?nav=report")
        ok_dl = await wait_modal_report(pg2, 30000)
        R["deeplink"] = await pg2.evaluate("() => ({ open: !!(document.querySelector('#reportModal') && !document.querySelector('#reportModal').hidden), metrics: document.querySelectorAll('#reportMetrics .w483-mc').length })")
        check("?nav=report 딥링크 → 리포트 모달 자동 오픈", ok_dl and R["deeplink"]["open"] and R["deeplink"]["metrics"] >= 12, R["deeplink"])
        check("딥링크 페이지 JS 예외 0건", not errs2, errs2[:2])
        await ctx2.close()

        check("JS 예외 0건", not errs, errs[:3])
        badcon = [c for c in con if "chartlive-proxy" not in c and "api.upbit.com/websocket" not in c and "status of 429" not in c]
        check("콘솔 오류 0건", not badcon, badcon[:3])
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

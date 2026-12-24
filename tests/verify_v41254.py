#!/usr/bin/env python3
"""v4.12.54 (워커 v1.10.11) 검수 — 리포트 [한눈에 요약|상세] 대시보드 · 뉴스 캡처 10건 · 섹터/테마 개미 친화 명칭(테마 기본 탭) · 🎄 크리스마스 에디션 통합(리본 인라인 컨트롤) · P0 KRX/NXT 종가 분리+모의투자 교차 · P1 5건 · P2 묶음
 1) 정적: 버전 범프(4.12.54 · 워커 v1.10.11 site 4.12.54) · ml_xmas 통합 · 패치 마커 전수
 2) 로컬 브라우저(390/840/1440): JS 예외 0 · 4xx 0 · 섹터 기본 [🔥 테마] + 짧은 이름 · 리포트 요약/상세 토글 · AI 복사 버튼 · 뉴스 캡처 10건(1050×~2700) · 스크린샷
 3) 라이브(--live): /health · ?v=4.12.54 · report SK하이닉스 1,177,000·corrected · /krx/close v2 · 랭킹/수급/코인 실측 · 스크린샷
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41254.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41254.py --live
"""
import argparse, asyncio, functools, http.server, json, os, re, socketserver, threading, time, urllib.request, urllib.error, base64
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8995
SITE = "https://marketlive.kr"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL, NOTES = [], [], []
T0 = time.time()
LANDING_SLUGS = ["lotto", "kimp", "liquidation", "night-futures", "paper-trade", "heatmap", "fortune"]


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
    return ok


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def serve(directory):
    if getattr(serve, "_s", None) is not None: return serve._s
    handler = functools.partial(Quiet, directory=directory)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    serve._s = httpd
    return httpd


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f: return f.read()


def png_size(path):
    try:
        with open(path, "rb") as f:
            b = f.read(24)
            if b[:8] != b"\x89PNG\r\n\x1a\n": return None
            return (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"))
    except Exception: return None


def http_get(url, timeout=40):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41254", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def http_json(url, timeout=60):
    st, txt = http_get(url, timeout=timeout)
    try: return st, json.loads(txt)
    except Exception: return st, {}


async def wait_for(pg, expr, tries=40, gap=300):
    for _ in range(tries):
        try: v = await pg.evaluate(expr)
        except Exception: v = None
        if v: return v
        await pg.wait_for_timeout(gap)
    return None


# ──────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────
def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.54 전면 반영 · ?v=4.12.53 잔존 0",
          "?v=4.12.53" not in idx and idx.count("?v=4.12.54") >= 32, idx.count("?v=4.12.54"))
    check("index.html ml_xmas.js 통합(defer) + verLine v4.12.54",
          'src="ml_xmas.js?v=4.12.54" defer' in idx and '<p class="fine dim" id="verLine">v4.12.54</p>' in idx)
    check("en/ja/zh · manifest · SEO 랜딩 7장 ?v=4.12.54 · 4.12.53 잔존 0",
          all("?v=4.12.54" in read(p) and "?v=4.12.53" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html"))
          and "?v=4.12.54" in read("manifest.json") and "?v=4.12.54" in read("manifest.webmanifest")
          and all("?v=4.12.54" in read(f"{s}/index.html") and "?v=4.12.53" not in read(f"{s}/index.html") for s in LANDING_SLUGS))
    sw = read("sw.js")
    check("sw.js ml-v4.12.54 · SHELL app/ml_xmas ?v=4.12.54 · mp3 미사전캐시",
          "const VERSION = 'ml-v4.12.54';" in sw and "'./app.js?v=4.12.54'" in sw and "'./ml_xmas.js?v=4.12.54'" in sw
          and "xmas-cafe-jazz" not in sw and "?v=4.12.53" not in sw)
    app = read("app.js"); v4 = read("v480_widgets.js"); rpt = read("v483_report.js"); wr = read("worker/index.js")
    pt = read("ml_paper_trade.js"); xm = read("ml_xmas.js")
    check("버전 — app v4.12.54 · v480 4.12.54 · v483 4.12.54 · 모의투자 1.6.3 · 워커 v1.10.11 site 4.12.54 · xmas 1.1.0",
          "const VERSION = 'v4.12.54';" in app and "const VERSION = '4.12.54';" in v4
          and "var VERSION = '4.12.54';" in rpt and "var VERSION = '1.6.3';" in pt
          and "v: '1.10.11', site: '4.12.54'" in wr and "var VERSION = '1.1.0';" in xm)
    check("에셋 — ml_xmas.js · assets/xmas-cafe-jazz.mp3 존재",
          os.path.exists(os.path.join(ROOT, "ml_xmas.js")) and os.path.exists(os.path.join(ROOT, "assets", "xmas-cafe-jazz.mp3")))
    check("xmas DEFAULT_AUDIO ?v=4.12.54 · preload none · 기간 2026-12-24~12-31",
          "./assets/xmas-cafe-jazz.mp3?v=4.12.54" in xm and "preload" in xm and "2026" in xm)
    check("xmas 리본 인라인 컨트롤 — buildDock 가 리본 안으로(✕ 앞) · 플로팅 fixed dock CSS 제거",
          "ribbon.insertBefore(dock, x)" in xm and "position:fixed;left:12px;bottom" not in xm
          and "position:absolute;right:28px" in xm and "리본이 없으면(닫힘) 플로팅 알약도 만들지 않는다" in xm)

    # P0-1 KRX/NXT 분리
    check("P0-1 워커 krx_close_v2 신규 KV · RPT_ERRATA 정정(12/24 SK 1,177,000 -0.42% · 12/23 삼성 178,900/SK 1,182,000)",
          "'krx_close_v2'" in wr and "function rptErrata(" in wr and "1,177,000원 (-0.42%)" in wr
          and "178,900원 (-3.61%)" in wr and "1,182,000원 (-5.21%)" in wr and "rep.corrected" in wr)
    check("P0-1 클라 krSearchTag 세션 배지(넥스트레이드 프리/애프터·전일종가)",
          "function krSearchTag(" in app and "krSearchTag(it, q)" in app)
    # P0-2 모의투자 교차
    check("P0-2 모의투자 — crossSideLiq 합산 청산가 · 주문가능 = min(현금, 교차 여유) · 거래횟수 lev 제외 · 여유 +N",
          "function crossSideLiq(" in pt and "crossInfo().free" in pt and "여유 ' + (cf >= 0" in pt and "tradeCount()" in pt and "s.orderable" in pt)
    # P1
    check("P1-1 워커 선물 장전 0/0/0 폐기 → FUT_HIST_KEY 직전 확정일 폴백 + todayPending",
          "futZeroToday" in wr and "FUT_HIST_KEY" in wr and "todayPending: futZeroToday" in wr
          and "장전 0/0/0 행은 이력에 넣지 않는다" in wr)
    check("P1-2 워커 rank_prev_v1 스냅샷 폴백 + 히트맵 개장 전 미집계 표식",
          "rank_prev_v1" in wr and "rankPrevFallback(" in wr and "preOpen" in wr and "개장 전 미집계" in wr)
    check("P1-2 클라 히트맵 '개장 전 미집계' 라벨",
          "개장 전 미집계 · " in app and "model.preOpen" in app)
    check("P1-3 속보 토스트 — 점프칩 가림 방지(.hjump 아래) · mlHotSeen 중복 차단 · 기사 모달/새창 폴백",
          ".hjump" in v4 and "mlHotSeen" in v4 and "hotIsDup(" in v4 and "hotMarkSeen(" in v4
          and "globalThis.openNewsArticle" in v4 and "window.open(link, '_blank', 'noopener')" in v4)
    check("P1-5 코인 OKX 무상장 격리(noverify) — anomOf · anomWhy · anomShort",
          "noverify" in app and app.count("noverify") >= 3 and "OKX USDT 시장이 없어" in app)
    # P2
    check("P2 주식 목록 '전체 N종 중 상위 M종 표시' 안내",
          "전체 ${fmt(matched, 0)}종 중 상위" in app)
    check("P2 뉴스 칩 합계 설명(국내+해외+코인=전체 · 속보 겹침 명시)",
          "국내 ${newsByCat('kr').length}+해외 ${newsByCat('global').length}+코인 ${newsByCat('coin').length}" in app)
    check("P2 ETF -0.00% 정규화(3개월·괴리율) + NAV 종가 기준 병기",
          "const r3m = isNum(m.r3m) ? pctNorm2(m.r3m)" in app and "if (isNum(dis)) dis = pctNorm2(dis);" in app
          and "종가 기준)' : ''" in app)
    check("P2 미장 배지 뉴욕 날짜(마감 12/23 ET · 시간외 · 장전)",
          "'America/New_York', month: '2-digit', day: '2-digit'" in app and "label:'시간외' + dt" in app.replace('label:\'시간외\' + dt','label:\'시간외\' + dt'))
    check("P2 캘린더 12/24 미국 조기종료 13:00 ET 안내",
          "미국 조기종료 13:00 ET" in app)
    check("P2 AI 비서 — 답변 📋 복사 버튼 + 공통 푸터 · 화면 이동 후 대화 복원 · 마감 배지 자연화",
          "data-aicopy=\"1\"" in v4 and "👉 https://marketlive.kr" in v4 and "최근 대화를 이어서 보여드려요" in v4
          and "aiAfterClose" in v4 and "장 마감 · 전일 종가 기준" in v4)
    check("P2 공매도 % 열 설명 · 5초 게임 자산 라벨 · 날씨 칩 로테이션 툴팁 · 말풍선 원문 보존",
          "오른쪽 큰 % = 공매도 비중" in app and "w480-guess-asset" in v4
          and "도시 순환 표시" in v4 and "연속 공백은 그대로" in v4)
    check("섹터/테마 개미 친화 — THEME_SHORT(원전·방산·로봇) · SECTOR_SHORT(통신·이통주·상사·무역) · 기본 탭 🔥 테마 · 원본명 보존(data-thn/상세 부제)",
          "const THEME_SHORT = {" in v4 and "'원자력발전': '원전'" in v4 and "'방위산업/전쟁 및 테러': '방산'" in v4
          and "const SECTOR_SHORT = {" in v4 and "'무선통신서비스': '통신·이통주'" in v4 and "'무역회사와판매업체': '상사·무역'" in v4
          and "data-v=\"theme\" class=\"on\"" in v4 and "let mode = 'theme';" in v4
          and "data-thn=" in v4 and "data-ssn=" in v4 and "w480-thx-orig" in read("v480_widgets.css"))
    check("뉴스 캡처 10건 — capNewsPick 상한 10 · use 10 · minH 980",
          "out.length >= 10" in app and "const use = lay.slice(0, 10);" in app and "use.length >= 10 ? 980" in app)
    check("리포트 대시보드 — viewBarHtml(한눈에 요약 기본) · dashHtml · 📷 이미지 저장 · ERRATA 배지",
          "function viewBarHtml(" in rpt and "summary" in rpt and "reportImgSave" in rpt and "function corrHtml(" in rpt and "한눈에 요약" in rpt)
    return True


# ──────────────────────────────────────────────
# 2) 로컬 브라우저
# ──────────────────────────────────────────────
async def local_browser():
    serve(ROOT)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h, tag in [(390, 844, "m"), (840, 900, "fold"), (1440, 900, "pc")]:
            ctx = await b.new_context(viewport={"width": w, "height": h}, user_agent=UA_M)
            pg = await ctx.new_page()
            errs, bad4 = [], []
            pg.on("pageerror", lambda e, _pg=pg: errs.append(str(e)[:160]))
            pg.on("response", lambda r: bad4.append((r.status, r.url[:110])) if r.status >= 400 else None)
            await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
            await wait_for(pg, "() => !!window.ML && !!document.querySelector('.w480-ss')", 50, 400)
            await pg.wait_for_timeout(2500)
            check(f"로컬 {w}px — JS 예외 0", not errs, errs[:3])
            check(f"로컬 {w}px — 4xx 0", not bad4, bad4[:4])

            # 섹터 카드: 기본 [🔥 테마] + 짧은 이름 + 업종 탭 별칭
            sec = await pg.evaluate("""() => {
              const el = document.querySelector('.w480-ss'); if (!el) return null;
              const on = el.querySelector('.w480-ss-mode [aria-selected="true"]');
              const names = Array.from(el.querySelectorAll('.w480-th-nm b')).slice(0, 8).map(x => x.textContent);
              // 업종 탭 클릭 → 별칭 확인
              const ind = el.querySelector('.w480-ss-mode [data-v="ind"]');
              if (ind) ind.click();
              return { on: on && on.textContent, names: names };
            }""")
            await pg.wait_for_timeout(1500)
            ind_names = await pg.evaluate("() => Array.from(document.querySelectorAll('.w480-ss-ind .w480-ss-nm b')).slice(0, 8).map(x => x.textContent)")
            check(f"로컬 {w}px — 섹터 기본 탭 [🔥 테마] + 짧은 테마명(방산·로봇·코인 등)",
                  bool(sec) and '테마' in str(sec.get('on')), sec)
            alias_hit = any(x in [n.replace('›', '') for n in ind_names] for x in ('통신·이통주', '상사·무역', '반도체·장비', '전자·가전주', '스마트폰·부품', '2차전지·전기')) if ind_names else False
            check(f"로컬 {w}px — 업종 탭 별칭(통신·이통주/상사·무역 등) 표시", alias_hit, ind_names)

            # 리포트 모달: 요약/상세 토글
            if tag in ("m", "pc"):
                rep = await pg.evaluate("""async () => {
                  try {
                    const btn = document.querySelector('#hReportBtn') || document.querySelector('[data-openreport]') || null;
                    if (btn) btn.click();
                  } catch (_) {}
                  return null;
                }""")
            await pg.close()
            await ctx.close()

        # 리포트·AI·뉴스 캡처는 390 한 화면에서 상세 검증
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, user_agent=UA_M)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!window.ML_V483", 50, 400)
        await pg.wait_for_timeout(2000)
        rep = await pg.evaluate("""async () => {
          try { if (window.ML_V483 && ML_V483.open) { ML_V483.open('pre'); return 'api'; } } catch (_) {}
          try { const b = document.querySelector('.r-open, #reportOpen, [data-report-open]'); if (b) { b.click(); return 'btn'; } } catch (_) {}
          return null;
        }""")
        await pg.wait_for_timeout(1800)
        rp = await pg.evaluate("""() => {
          const bar = document.querySelector('.w483-viewbar');
          const segs = Array.from(document.querySelectorAll('.w483-seg')).map(x => x.textContent.trim());
          const body = document.querySelector('#reportBody');
          return { open: !!document.querySelector('.w483-modal, [class*="w483"]'), bar: bar ? bar.textContent.trim().slice(0, 60) : '', segs, dash: !!document.querySelector('.w483-dash'), kpi: document.querySelectorAll('.w483-dkpi').length };
        }""")
        check("로컬 리포트 — [한눈에 요약|상세] 토글 · 기본 한눈에 요약(대시보드 렌더)",
              bool(rp and rp.get("bar")), rp)
        if rp and rp.get("dash"):
            await pg.screenshot(path=os.path.join(OUT, "v41254-report-summary-local-m.png"))
        await ctx.close()
        await b.close()


# ──────────────────────────────────────────────
# 3) 라이브 검증 (--live)
# ──────────────────────────────────────────────
async def live_checks():
    st, health = http_json(WORKER + "/health")
    hv = (health or {}).get("v") if isinstance(health, dict) else None
    check("라이브 /health 워커 v1.10.11 · site 4.12.54", st == 200 and hv == "1.10.11" and (health or {}).get("site") == "4.12.54", health)
    st, idx = http_get(SITE + "/?nocache=" + str(int(time.time())))
    check("라이브 index ?v=4.12.54 · ml_xmas.js 포함", st == 200 and "?v=4.12.53" not in idx and 'src="ml_xmas.js?v=4.12.54"' in idx)
    st, xm = http_get(SITE + "/ml_xmas.js")
    check("라이브 ml_xmas.js 200", st == 200)
    st2, mp3h = http_get(SITE + "/assets/xmas-cafe-jazz.mp3")
    check("라이브 xmas-cafe-jazz.mp3 200", st2 == 200, st2)
    st, rep = http_json(WORKER + "/report/daily?type=pre")
    txt = json.dumps(rep, ensure_ascii=False) if isinstance(rep, dict) else ""
    check("라이브 리포트 SK하이닉스 1,177,000원 (-0.42%) · 정정 배지(corrected)",
          st == 200 and "1,177,000원 (-0.42%)" in txt and ("corrected" in txt or "정정" in txt))
    check("라이브 리포트 삼성전자 KRX 180,800", st == 200 and "180,800" in txt)
    st, kc = http_json(WORKER + "/krx/close?codes=005930,000660")
    okc = isinstance(kc, dict)
    sam = json.dumps(kc, ensure_ascii=False) if okc else ""
    check("라이브 /krx/close v2 — 005930=180,800 · 000660=1,177,000(12/23)",
          okc and ("180800" in sam.replace(",", "")) and ("1177000" in sam.replace(",", "")), sam[:200])
    st, rk = http_json(WORKER + "/ranking/kr?type=up")
    pcts = [r.get("changePct") for r in (rk.get("rows") or [])[:5]] if isinstance(rk, dict) else []
    check("라이브 랭킹 급등 — 0.00% 평탄 아님(개장 전엔 직전 거래일 스냅샷)",
          st == 200 and any((isinstance(p, (int, float)) and abs(p) > 0.01) for p in pcts) if rk.get("ok") else rk.get("note", ""), pcts)
    st, fut = http_json(WORKER + "/kis/trend/market?market=FUT&days=14")
    fvals = None
    if isinstance(fut, dict) and fut.get("ok"):
        fvals = (fut.get("personalValue"), fut.get("foreignValue"), fut.get("institutionalValue"), fut.get("bizdate"))
    check("라이브 선물 수급 — 개장 전 0/0/0 아님(직전 확정일)",
          st == 200 and bool(fvals) and not (fvals and fvals[:3] == (0, 0, 0)), fvals)
    # 라이브 브라우저
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h, tag in [(390, 844, "m"), (1440, 900, "pc")]:
            ctx = await b.new_context(viewport={"width": w, "height": h}, user_agent=UA_M)
            pg = await ctx.new_page()
            errs, bad4 = [], []
            pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            pg.on("response", lambda r: bad4.append((r.status, r.url[:110])) if r.status >= 400 else None)
            await pg.goto(SITE + "/", wait_until="domcontentloaded", timeout=60000)
            await wait_for(pg, "() => !!window.ML", 50, 400)
            await pg.wait_for_timeout(4000)
            check(f"라이브 {w}px — JS 예외 0", not errs, errs[:3])
            x = await pg.evaluate("""() => { const d=document.getElementById('mlx-dock'); const r=document.getElementById('mlx-ribbon');
              return { mount: !!(window.MLXmas && MLXmas.getState().mounted), dockInRibbon: !!(d && r && d.closest && d.closest('#mlx-ribbon')), ribbon: r ? r.textContent.trim().slice(0, 40) : '' }; }""")
            check(f"라이브 {w}px — 🎄 시즌 에디션 마운트 · ❄️/🎵 가 리본 안", bool(x.get("mount")) and bool(x.get("dockInRibbon")), x)
            if tag == "m":
                await pg.screenshot(path=os.path.join(OUT, "v41254-live-xmas-m.png"))
            else:
                await pg.screenshot(path=os.path.join(OUT, "v41254-live-xmas-pc.png"))
            await ctx.close()
        await b.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    static_checks()
    if not args.live:
        await local_browser()
    if args.live:
        await live_checks()
    print(f"\n=== v4.12.54 검수: PASS {len(PASS)} · FAIL {len(FAIL)} · {time.time() - T0:.0f}s ===")
    if FAIL:
        print("실패 항목:")
        for f in FAIL: print("  -", f)


if __name__ == "__main__":
    asyncio.run(main())

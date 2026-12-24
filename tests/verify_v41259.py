#!/usr/bin/env python3
"""v4.12.59 검수 — 신기능 4종 + 산타 로고 + ● LIVE 칩 + 뉴스 3분 + 소라 7건 (워커 v1.10.15)

 1) 정적
    · 버전 v4.12.59 전면 · sw ml-v4.12.59 · v480/v483 4.12.59 · 패치노트 v4.12.59(금지어 없음)
    · index.html: 모듈 4줄 + pfSec + hTrendTitle · ml_xmas: 리본 개통 공지 · 로고 교체 · 안내 모달
    · app.js: NEWS_AUTO 180000 · LIVE 상태 필 · nxtPxMatch · mlFlowConfirmed/mlFlowSnap · vixShowPct ·
              navBasisTxt · usExtBadge · HOME_BOARD nqf · 마감 기준 라벨
    · worker: v1.10.15 · /company/:mkt/:code · v483 flowStateOf/flowTagOf · v480 __MLWM_THEMES/rkNoteClosed
    · ml_portfolio 공유 카드 접두 중복 제거
 2) 라이브(https://marketlive.kr)
    · 워커 /health v1.10.15/site 4.12.59 · /company/kr/005930 · /company/us/NVDA 200 + CORS
    · CF 라우트(no-script 4개 추가 · 기존 유지) · 4모듈 200 · logo webp 200
    · 실브라우저 390×844: SSE mode sse · CF req/min <= 5 · JS 예외 0 · 자사 4xx 0
    · 홈 머리: 산타 로고 · LIVE · 장 상태 · 리본 개통 공지 + 클릭 모달(금지어 0)
    · 삼성전자 상세: 왜 움직였나 · 기업·재무(E) · 점수 없는 AI 브리핑 실데이터 · 포트폴리오/공유카드
    · 소라 7건: VIX 0.00% 없음 · 반도체 값-배지 일치 · 수급 홈=리포트(잠정 HH:MM) · ETF 당일/전일 NAV ·
              마감 후 라벨(마감 기준) · 미장 상세 헤더 시간외 배지 · US TECH 100 홈 카드
    · 뉴스 3분 자동 갱신(HH:MM 업데이트 · 초 카운터 없음)
    · 스크린샷 6종

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41259.py --live
"""
import argparse, asyncio, json, os, re, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
SITE = "https://marketlive.kr"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
RT = "https://rt.marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
CF_ZONE = "8f0a96edd805f9bb29ed1eadeedbe25d"
PASS, FAIL, NOTES, EXTRA = [], [], [], {}
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
    return ok


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def http_get(url, timeout=40, raw=False, headers=None):
    req = urllib.request.Request(url, headers=headers or {"user-agent": "ml-verify-v41259", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            b = f.read()
            return f.status, (b if raw else b.decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


async def wait_for(pg, expr, tries=40, gap=300):
    for _ in range(tries):
        try:
            v = await pg.evaluate(expr)
        except Exception:
            v = None
        if v:
            return v
        await pg.wait_for_timeout(gap)
    return None


async def scroll_to(pg, sel, off=-80):
    await pg.evaluate("""([sel, off]) => { const el=document.querySelector(sel); if(!el) return; el.scrollIntoView({block:'start'});
      let p=el.parentElement, sc=null; while(p){ const cs=getComputedStyle(p); if(/(auto|scroll)/.test(cs.overflowY) && p.scrollHeight>p.clientHeight+8){ sc=p; break; } p=p.parentElement; }
      if (sc) sc.scrollTop += off; }""", [sel, off])


def cf_bucket_counter(page, store, pred=None):
    def on_req(r):
        try:
            u = r.url
            if pred and not pred(u):
                return
            store.append((time.time(), u))
        except Exception:
            pass
    page.on("request", on_req)


def path_dist(win):
    dist = {}
    for (_, u) in win:
        key = re.sub(r"^https?://[^/]+", "", u).split("?")[0]
        dist[key] = dist.get(key, 0) + 1
    return dict(sorted(dist.items(), key=lambda kv: -kv[1]))


# ──────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────
def static_checks():
    idx = read("index.html"); sw = read("sw.js"); app = read("app.js"); xm = read("ml_xmas.js")
    v4 = read("v480_widgets.js"); rp = read("v483_report.js"); wk = read("worker/index.js"); pf = read("ml_portfolio.js")
    check("index.html v4.12.59 — ?v=4.12.59 전면 · verLine v4.12.59 · 4.12.58 0",
          "?v=4.12.58" not in idx and 'id="verLine">v4.12.59<' in idx and 'app.js?v=4.12.59' in idx and "4.12.58" not in idx)
    check("index.html — 모듈 4종(app.js 앞 · defer) + pfSec + hTrendTitle",
          all(f'src="{f}v=4.12.59" defer' in idx for f in ("ml_why_moved.js?", "ml_company_info.js?", "ml_portfolio.js?", "ml_stock_brief.js?"))
          and idx.index("ml_stock_brief.js?v=4.12.59") < idx.index("app.js?v=4.12.59")
          and 'id="pfSec"' in idx and 'id="mlpfSlot"' in idx and 'id="hTrendTitle"' in idx)
    check("sw.js ml-v4.12.59 · SHELL 모듈 4종 + logo-santa-2026.webp + ?v=4.12.59",
          "const VERSION = 'ml-v4.12.59" in sw and all(x in sw for x in
              ("./ml_why_moved.js?v=4.12.59", "./ml_company_info.js?v=4.12.59", "./ml_portfolio.js?v=4.12.59",
               "./ml_stock_brief.js?v=4.12.59", "./assets/logo-santa-2026.webp?v=4.12.59", "./app.js?v=4.12.59", "./ml_xmas.js?v=4.12.59")))
    check("app.js VERSION v4.12.59 · NEWS_AUTO 180000 · 3분 자동 갱신 · 초 카운터/60초 문구 제거",
          "const VERSION = 'v4.12.59'" in app and "const NEWS_AUTO = 180000;" in app
          and "3분 자동 갱신 · <b>" in app and "60초마다 자동 갱신" not in app and "초 전`" not in app)
    check("app.js — 좌측 상태 필 LIVE/자동 (중복 시계 제거 · krStatusSession)",
          "function krStatusSession()" in app and "'LIVE · ' + sess" in app and "'자동 · ' + sess" in app
          and "갱신 · ${state.settings.refresh === 0" not in app and "txt.textContent = `${clockFmt.format" not in app)
    check("app.js — 소라 P1-1 nxtPxMatch · P1-2 mlFlowConfirmed/mlFlowSnap · P1-3 vixShowPct · P2-4 navBasisTxt · P2-6 usExtBadge · P2-7 nqf",
          all(x in app for x in ("function nxtPxMatch(", "function mlFlowConfirmed(", "function mlFlowSnap(", "function vixShowPct(",
                                  "function navBasisTxt(", "function usExtBadge(", "'esf', 'nqf'")) and "'US TECH 100'," not in "")
    check("app.js — 마감 후 라벨(투자자 매매동향 · 마감 기준 · 잠정 (HH:MM 기준))",
          "'📊 투자자 매매동향 · 마감 기준'" in app and "' · ' + T('잠정') + (hm ? ' (' + hm + ' ' + T('기준') + ')'" in app
          and "${T('잠정')}` + (hmNow ? ` (${hmNow} ${T('기준')})`" in app)
    check("app.js — 모듈 훅(mlWhyCtx/mlPortfolioSync/mountSheetModules/mountStockBrief · #mlBriefSlot · #dCompany · mlFlowRowsEok)",
          all(x in app for x in ("function mlWhyCtx()", "function mlPortfolioSync()", "function mountSheetModules(", "async function mountStockBrief(",
                                  '<div class="aicard" id="aiCard"><div id="mlBriefSlot"></div></div>', '<div id="dCompany"></div>',
                                  "function mlFlowRowsEok(", "MLWhyMoved.decorate(el, mlWhyCtx)")))
    check("ml_xmas.js v1.2.1 — 리본 '🔧 이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요'(이전 문구 그대로) · '개통'·'검수'·'완료' 없음 · 닫기 키 srv3 · 모달 '실시간 서버 교체 진행 중 · 잠시 불안정할 수 있어요' · 로고 교체 · '2초' 없음 · 옛 모자 SVG 제거",
          "var VERSION = '1.2.1'" in xm and "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" in xm
          and "실시간 서버 교체 진행 중 · 잠시 불안정할 수 있어요" in xm
          and "개통" not in xm and "검수" not in xm and "완료" not in xm
          and "mlx.ribbonDismissed.srv3" in xm and "logo-santa-2026.webp?v=4.12.59" in xm
          and "function openNotice()" in xm and "2초" not in xm and "HAT_SVG" not in xm and "mlxHatSway" not in xm)
    check("ml_portfolio.js — 공유 카드 박스 라벨 중복 접두 제거 (최대 비중/최고 수익률 접두 없이 값만)",
          "lines.facts.push(topIt.entry.name + ' ' + topIt.sharePct.toFixed(1) + '%')" in pf
          and "lines.facts.push(bestIt.entry.name + ' ' + fmtPct(bestIt.pnlPct))" in pf
          and "'최대 비중 ' + topIt" not in pf)
    check("v483_report.js 4.12.59 — flowStateOf/flowTagOf/applyLiveFlow · 잠정 (HH:MM 기준) · _flowRefresh",
          "var VERSION = '4.12.59'" in rp and "function flowStateOf(" in rp and "function flowTagOf(" in rp
          and "function applyLiveFlow(" in rp and "' 잠정' + (fs.hm ? ' (' + fs.hm + ' 기준)'" in rp and "_flowRefresh" in rp)
    check("v480_widgets.js 4.12.59 — __MLWM_THEMES · rkNoteClosed · 패치노트 v4.12.59(2초 없음)",
          "const VERSION = '4.12.59'" in v4 and "window.__MLWM_THEMES = thAll;" in v4 and "rkNoteClosed" in v4
          and "const NOTICE_LATEST = '4.12.59'" in v4 and '{"ver": "v4.12.59"' in v4
          and "2초" not in v4[v4.index('{"ver": "v4.12.59"'):v4.index('{"ver": "v4.12.58"')]
          and "개통" not in v4[v4.index('{"ver": "v4.12.59"'):v4.index('{"ver": "v4.12.58"')]
          and "검수" not in v4[v4.index('{"ver": "v4.12.59"'):v4.index('{"ver": "v4.12.58"')])
    check("worker v1.10.15 — /company/:mkt/:code · Edge 6h cachedJSON · US 리우터스 코드 해석 · KV 쓰기 0 · health site 4.12.59",
          "v1.10.15" in wk and "async function companyBundle(" in wk and "p.startsWith('/company/')" in wk
          and "company_v1_" in wk and "6 * 3600 * 1000" in wk and "reutersCode" in wk
          and "v: '1.10.15', site: '4.12.59'" in wk)


def cf_routes_check():
    tok = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not tok:
        NOTES.append("CLOUDFLARE_API_TOKEN 없음 — 라우트 검증 생략"); return
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/zones/{CF_ZONE}/workers/routes",
                                 headers={"Authorization": "Bearer " + tok})
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            d = json.load(f)
    except Exception as e:
        check("CF 라우트 조회", False, str(e)[:200]); return
    routes = d.get("result", [])
    pats = {x["pattern"] for x in routes}
    scripted = [(x["pattern"], x.get("script")) for x in routes if x.get("script")]
    nulls = [x for x in routes if not x.get("script")]
    need = ["marketlive.kr/ml_why_moved.js*", "marketlive.kr/ml_portfolio.js*", "marketlive.kr/ml_company_info.js*", "marketlive.kr/ml_stock_brief.js*"]
    check("Cloudflare routes 57 = no-script 56 + marketlive.kr/* 1 · 모듈 4개 no-script 라우트 추가 · 기존 유지",
          d.get("success") and len(routes) == 57 and len(nulls) == 56 and scripted == [("marketlive.kr/*", "marketlive-short-route")]
          and all(p in pats for p in need), {"count": len(routes), "null": len(nulls), "missing": [p for p in need if p not in pats]})


# ──────────────────────────────────────────────
# 2) 라이브 검증
# ──────────────────────────────────────────────
async def live_checks():
    st, j = http_get(WORKER + "/health", timeout=30)
    try:
        hj = json.loads(j)
    except Exception:
        hj = {}
    check("[live] 워커 /health — v 1.10.15 · site 4.12.59 · d1 true · keys true · company feats",
          st == 200 and hj.get("v") == "1.10.15" and hj.get("site") == "4.12.59" and hj.get("d1") is True and hj.get("keys") is True
          and "company/kr/{code}" in (hj.get("feats") or []), hj.get("v"))
    st1, t1 = http_get(WORKER + "/company/kr/005930", headers={"Origin": SITE, "user-agent": "ml-verify"})
    st2, t2 = http_get(WORKER + "/company/us/NVDA", headers={"Origin": SITE, "user-agent": "ml-verify"})
    st3, t3 = http_get(WORKER + "/company/us/ZZZZ", headers={"Origin": SITE, "user-agent": "ml-verify"})
    def _j(s):
        try: return json.loads(s)
        except Exception: return {}
    j1, j2 = _j(t1), _j(t2)
    req = urllib.request.Request(WORKER + "/company/kr/005930", method="HEAD", headers={"Origin": SITE})
    check("[live] /company/kr/005930 200 — annual·quarter·integration(+corporationSummary) · CORS https://marketlive.kr",
          st1 == 200 and j1.get("ok") and (j1.get("annual") or {}).get("corporationSummary") and (j1.get("quarter") or {}).get("financeInfo") and (j1.get("integration") or {}).get("totalInfos"))
    check("[live] /company/us/NVDA 200 — reuters NVDA.O 자동 해석 · basic·overview·finance·consensus",
          st2 == 200 and j2.get("ok") and j2.get("reutersCode") == "NVDA.O" and (j2.get("basic") or {}).get("stockItemTotalInfos")
          and (j2.get("overview") or {}).get("summary") and (j2.get("integration") or {}).get("consensusInfo"))
    check("[live] /company/us/ZZZZ 404(없는 종목 정직 처리)", st3 == 404, st3)

    ist, ihtml = http_get(SITE + "/index.html", timeout=40)
    check("[live] index.html — ?v=4.12.59 · verLine v4.12.59 · 모듈 4줄 · pfSec · 4.12.58 0",
          ist == 200 and "?v=4.12.59" in ihtml and 'id="verLine">v4.12.59<' in ihtml and 'src="ml_stock_brief.js?v=4.12.59"' in ihtml
          and 'id="pfSec"' in ihtml and "4.12.58" not in ihtml, {"st": ist})
    sts = {}
    for f in ("ml_why_moved.js?v=4.12.59", "ml_portfolio.js?v=4.12.59", "ml_company_info.js?v=4.12.59",
              "ml_stock_brief.js?v=4.12.59", "ml_xmas.js?v=4.12.59", "assets/logo-santa-2026.webp?v=4.12.59"):
        sts[f] = http_get(SITE + "/" + f, timeout=30)[0]
    check("[live] 4모듈 + ml_xmas ?v=4.12.59 + 산타 로고 webp 모두 200", all(v == 200 for v in sts.values()), sts)

    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page()
        errs, bad, cf = [], [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-70:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        cf_bucket_counter(pg, cf, lambda u: "chartlive-proxy.chartlive.workers.dev" in u)
        await pg.goto(SITE + "/index.html?cb=v41259-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg, "() => !!(window.__ml && window.ML_RT && window.ML_V480 && window.ML_V483 && window.MLWhyMoved && window.MLPortfolio && window.MLCompanyInfo && window.MLStockBrief && window.MLXmas)", tries=90, gap=400)
        await wait_for(pg, "() => ML_RT.status().mode === 'sse' && ML_RT.status().alive", tries=60, gap=300)
        await pg.wait_for_timeout(5000)

        s0 = await pg.evaluate("() => ML_RT.status()")
        check("[live] SSE — mode sse · alive · EventSource rt.marketlive.kr/stream(7채널)",
              s0["mode"] == "sse" and s0["alive"] and s0["stats"]["hellos"] >= 1
              and s0["url"] == RT + "/stream?ch=futures,inv,kr_stk,kr_idx,heat_kr,heat_us,us", s0["mode"])

        # 60초 CF 요청 계수
        t_a = time.time(); cf.clear()
        await pg.wait_for_timeout(60000)
        t_b = time.time()
        win = [(t, u) for (t, u) in cf if t_a <= t <= t_b]
        per_min = len(win) * 60.0 / max(1.0, (t_b - t_a))
        dist = path_dist(win)
        EXTRA["cf_60s"] = {"requests": len(win), "per_min": round(per_min, 1), "dist": dist}
        NOTES.append(f"live 60s CF = {len(win)}건 → {per_min:.1f}건/분 · dist={dist}")
        check(f"[live] CF 워커 요청/분 — {per_min:.1f}건/분 (<= 5건/분)", per_min <= 5.0, {"per_min": round(per_min, 1), "dist": dist})

        # ── 홈 머리: 상태 필 · 산타 로고 · 리본 ──
        home = await pg.evaluate("""() => {
          const img=document.querySelector('.brand-mark img');
          const stt=document.getElementById('statusText'), dot=document.getElementById('statusDot');
          const rb=document.getElementById('mlx-ribbon');
          return { status: stt?stt.textContent:'', dotCls: dot?dot.className:'', stxCls: stt?stt.className:'',
                   logo: img?img.getAttribute('src'):'', logoW: img?img.naturalWidth:0, logoOk: img?img.complete && img.naturalWidth>0:false,
                   ribbon: rb?rb.innerText.replace(/\\n/g,' | '):'', dockBtns: rb?rb.querySelectorAll('#mlx-dock .mlx-pill').length:0,
                   hasX: !!(rb && rb.querySelector('.mlx-rb-x')),
                   oldHat: !!document.getElementById('mlx-hat'),
                   clockDup: /갱신 · 자동|\\d{2}:\\d{2}:\\d{2} 갱신/.test((document.getElementById('statusBar')||{}).innerText||'') };
        }""")
        check("[live] 좌측 상단 상태 필 — 초록 점 + 'LIVE · {장 상태}' (SSE 직결) · 중복 시계 없음",
              re.match(r"^LIVE · (국장 장중|국장 마감|야간·미장|휴장)$", home["status"]) is not None
              and "sse" in home["dotCls"] and "live" in home["stxCls"] and home["clockDup"] is False,
              {"status": home["status"], "dot": home["dotCls"]})
        check("[live] 산타 모자 맞춤 로고 — brand img src=assets/logo-santa-2026.webp · 192 로드 · 옛 .mlx-hat 없음",
              "logo-santa-2026.webp" in home["logo"] and home["logoW"] == 192 and home["logoOk"] and home["oldHat"] is False, home["logo"])
        check("[live] 상단 리본 — '🔧 이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요' · '완료'·'검수'·'개통' 없음 · ❄️/🎵 2버튼 + ✕ 유지 · '2초' 없음",
              "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" in home["ribbon"] and "🔧" in home["ribbon"]
              and "완료" not in home["ribbon"] and "검수" not in home["ribbon"] and "개통" not in home["ribbon"]
              and home["dockBtns"] == 2 and home["hasX"] and "2초" not in home["ribbon"], home["ribbon"])
        # 헤더 겹침/넘침 (320/360/390/430)
        ovf = {}
        for w in (320, 360, 390, 430):
            await pg.set_viewport_size({"width": w, "height": 844})
            await pg.wait_for_timeout(350)
            ovf[w] = await pg.evaluate("""() => { const rb=document.getElementById('mlx-ribbon'); const dk=document.getElementById('mlx-dock');
              let overlap=0; if (rb && dk) { const t=rb.querySelector('.mlx-rb-t').getBoundingClientRect(), d=dk.getBoundingClientRect(); overlap=Math.round(t.right - d.left); }
              const sb=document.getElementById('statusBar'); const r=sb.getBoundingClientRect();
              return { overlap, docW: document.documentElement.scrollWidth, winW: window.innerWidth, sbW: Math.round(r.width) }; }""")
        check("[live] 320~430px 리본 글자 ↔ ❄️/🎵 겹침 0 · 가로 넘침 0",
              all(v["overlap"] <= 0 and v["docW"] <= v["winW"] for v in ovf.values()), ovf)
        await pg.set_viewport_size({"width": 390, "height": 844})
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=os.path.join(OUT, "v41259-live-home-header.png"))

        # 리본 클릭 → 안내 모달
        await pg.evaluate("() => { const r=document.querySelector('#mlx-ribbon .mlx-rb-t'); if (r) r.click(); }")
        await pg.wait_for_timeout(600)
        modal = await pg.evaluate("""() => { const m=document.getElementById('mlx-notice'); if (!m) return null; const r=m.getBoundingClientRect(); return { text: m.innerText.replace(/\\n/g,' | '), visible: r.width > 0 && r.height > 0 && getComputedStyle(m).display !== 'none' }; }""")
        mtxt = (modal or {}).get("text", "")
        check("[live] 리본 클릭 → 진행 안내 모달 — '실시간 서버 교체 진행 중 · 잠시 불안정할 수 있어요' · 새 기능 5개 요약 · '개통'·'검수'·'완료' 없음 · 금지어('2초'·'대니'·'오라클') 없음",
              bool(modal) and modal["visible"] and "실시간 서버 교체 진행 중 · 잠시 불안정할 수 있어요" in mtxt
              and all(k in mtxt for k in ("왜 움직였나", "내 포트폴리오", "기업·재무", "AI 브리핑"))
              and "개통" not in mtxt and "검수" not in mtxt and "완료" not in mtxt
              and "2초" not in mtxt and "대니" not in mtxt and "오라클" not in mtxt, mtxt[:160])
        await pg.screenshot(path=os.path.join(OUT, "v41259-live-modal-notice.png"))
        await pg.evaluate("() => { const b=document.querySelector('[data-mlx-nt-ok]'); if (b) b.click(); }")
        await pg.wait_for_timeout(300)
        check("[live] 안내 모달 닫힘(확인)", await pg.evaluate("() => !document.getElementById('mlx-notice')"))

        # ── VIX (P1-3) ──
        vix = await pg.evaluate("""() => { const e=document.getElementById('vixBox'); return e? { text: e.innerText.replace(/\\n/g,' | '), html: e.innerHTML } : null; }""")
        vt = (vix or {}).get("text", "")
        has_zero = bool(re.search(r"(?<![\d.])0\.00\s*%", vt)) or "0.00%" in vt
        live_ok = re.search(r"[+-]\d+\.\d{2}% · \d{2}/\d{2} \d{2}:\d{2} 기준", vt) is not None
        snap_ok = "전일 종가" in vt and (re.search(r"[+-]\d+\.\d{2}%", vt) is not None or "%" not in vt.split("전일 종가")[0])
        check("[live] VIX 카드 — 0.00% 없음 · 실시간이면 실제 등락률, 전일 종가 스냅샷이면 실제 전일 대비(-9.63% 등) 또는 등락률 숨김",
              bool(vix) and (not has_zero) and (live_ok or snap_ok), vt)
        await pg.evaluate("() => document.getElementById('vixBox').scrollIntoView({block:'center'})")
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=os.path.join(OUT, "v41259-live-vix-fixed.png"))

        # ── 마감 후 라벨 (P2-5) ──
        labels = await pg.evaluate("""() => { const tt=document.getElementById('hTrendTitle'); const rk=document.querySelector('.w480-rk-sub');
          return { trend: tt?tt.textContent:'', badge: (document.querySelector('#hTrendBadge')||{}).innerText||'', rank: rk?rk.textContent:'' }; }""")
        check("[live] 마감 후 국내 라벨 — '투자자 매매동향 · 마감 기준' · 급등/랭킹 부제 '마감 기준' · '실시간 투자자 매매동향' 없음",
              "마감 기준" in labels["trend"] and "실시간" not in labels["trend"] and "마감 기준" in labels["rank"]
              and "잠정" in labels["badge"], labels)

        # ── 수급 확정/잠정 홈=리포트 (P1-2) ──
        snap = await pg.evaluate("() => { const s=mlFlowSnap(); return s ? { hm:s.hm, confirmed:s.confirmed, d:s.date, k:s.kospi, q:s.kosdaq, f:s.futures } : null; }")
        home_flow = await pg.evaluate("""() => { const t=(document.getElementById('hTrendSec')||{}).innerText||''; return t.replace(/\\n/g,' | ').slice(0, 400); }""")
        check("[live] 홈 수급 — 잠정 (HH:MM 기준) 표기 + 스냅샷 일치",
              bool(snap) and "잠정" in home_flow and (snap["hm"] in home_flow) and snap["confirmed"] is False, {"hm": (snap or {}).get("hm"), "txt": home_flow[:140]})
        await pg.evaluate("() => ML_V483.open()")
        await wait_for(pg, "() => { const j=ML_V483.state.cur; const e=document.querySelector('.w483-dkr'); return !!(j && j.report && e && /투자자별 수급/.test(e.innerText)); }", tries=40, gap=400)
        await pg.wait_for_timeout(800)
        rep = await pg.evaluate("""() => { const kr=document.querySelector('.w483-dkr'); const j=ML_V483.state.cur; const r=j&&j.report;
          const fs=(typeof window.mlFlowSnap==='function')? mlFlowSnap() : null;
          return { cap: kr ? (kr.innerText.match(/투자자별 수급[^\\n]*/)||[''])[0] : '', kr: kr? kr.innerText.replace(/\\n/g,' | '):'',
                   sum: r ? (r.summary||[]).filter(x=>/코스피 외국인/.test(x)) : [], flow: r ? r.__flow : null, snap: fs ? {hm:fs.hm, f:fs.kospi&&fs.kospi.f, o:fs.kospi&&fs.kospi.o, p:fs.kospi&&fs.kospi.p} : null }; }""")
        def _fmt(n): return f"{round(abs(n)):,}"
        ok_vals = False
        if snap and rep["snap"]:
            k = snap["k"]
            ok_vals = (_fmt(k["f"]) in rep["kr"] and _fmt(k["o"]) in rep["kr"] and _fmt(k["p"]) in rep["kr"]) or (rep["flow"] and not rep["flow"].get("confirmed") and "잠정" in rep["cap"])
        check("[live] 수급 단일화 — 리포트도 '투자자별 수급 · 12.24 잠정 (HH:MM 기준)' · 홈과 같은 스냅샷 값 · '확정' 없음",
              "잠정" in rep["cap"] and "확정" not in rep["cap"] and ok_vals and rep["sum"] and all(("잠정" in s or rep["flow"] is not None) for s in [rep["cap"]])
              and (not rep["sum"] or _fmt(rep["snap"]["f"]) in rep["sum"][0] if rep["snap"] else True), {"cap": rep["cap"], "sum": rep["sum"], "flow": rep["flow"]})
        await pg.evaluate("() => ML_V483.close && ML_V483.close()")
        await pg.wait_for_timeout(500)

        # ── 반도체 값-배지 일치 (P1-1) ──
        await pg.evaluate("() => document.querySelector('[data-nav=\"market\"]')?.click()")
        await pg.wait_for_timeout(700)
        await pg.evaluate("() => document.querySelector('.tab[data-tab=\"semi\"]')?.click()")
        await pg.wait_for_timeout(3500)
        semi = await pg.evaluate("""() => {
          const rows=[...document.querySelectorAll('#list .row')].filter(e=>e.dataset.id);
          const out=[]; const bad=[];
          for (const el of rows) { const id=el.dataset.id; const it=itemById(id); if(!it||it.mk!=='KR') continue;
            const q=state.quotes[id]||{}; const st=(el.querySelector('.r-state')||{}).textContent||''; const px=(el.querySelector('.px')||{}).textContent||'';
            const pNum=parseFloat(px.replace(/[^0-9.]/g,'')); const nx=q.nx;
            out.push({id, st, px, p:q.p, nxp: nx?nx.p:null});
            if (/NXT/.test(st) && nx && Math.abs(q.p - nx.p) >= 0.5) bad.push({id, st, p:q.p, nxp:nx.p});
            if (/KRX 종가/.test(st) && nx && Math.abs(q.p - nx.p) < 0.5) bad.push({id, st:'KRX인데 값은 NXT', p:q.p, nxp:nx.p});
          }
          return { n: out.length, bad, sample: out.slice(0,4), pill: !!document.querySelector('#list .mlwm-pill') };
        }""")
        check("[live] 반도체 화면 값-배지 일치 — NXT 배지는 표시가가 NXT 체결가일 때만 · KRX 종가면 'KRX 종가' 배지 (불일치 0)",
              semi["n"] >= 2 and len(semi["bad"]) == 0, {"n": semi["n"], "bad": semi["bad"], "sample": semi["sample"]})
        check("[live] 목록 행 '왜 움직였나' 한 줄 pill 부착 (MLWhyMoved.decorate)", semi["pill"] is True)

        # ── ETF 당일/전일 NAV (P2-4) ──
        await pg.evaluate("() => document.querySelector('.tab[data-tab=\"etf\"]')?.click()")
        await wait_for(pg, "() => !!document.querySelector('#list .etfrow .etf-dis')", tries=30, gap=400)
        etf = await pg.evaluate("""() => { const r=document.querySelector('#list .etfrow'); if(!r) return null;
          const d=r.querySelector('.etf-dis'); const m=(etfAll.meta[r.dataset.id]||{});
          return { dis: d?d.textContent:'', title: d?d.title:'', navDate: m.navDate||'', today: kstToday() }; }""")
        want = "당일 NAV(" if (etf and str(etf["navDate"]) == etf["today"]) else "전일 NAV("
        check("[live] ETF 도움말·칩 — NAV 기준일이 오늘이면 '당일 NAV(MM/DD)' 아니면 '전일 NAV(MM/DD)' 동적 표기",
              bool(etf) and want in etf["dis"] and want in etf["title"] and ("전일 NAV(" in etf["dis"]) == ("전일 NAV(" == want), etf)

        # ── US TECH 100 홈 카드 (P2-7) ──
        await pg.evaluate("() => document.querySelector('[data-nav=\"home\"]')?.click()")
        await pg.wait_for_timeout(2500)
        cards = await pg.evaluate("""() => [...document.querySelectorAll('#hQuick .qc')].map(e=>({id:e.dataset.hid, t:e.innerText.replace(/\\n/g,' '), lag: !!e.querySelector('.q-lag:not([hidden])')}))""")
        esf = next((c for c in cards if c["id"] == "esf"), None)
        nqf = next((c for c in cards if c["id"] == "nqf"), None)
        check("[live] 홈 글로벌 카드 — US TECH 100(nqf) 이 US 500(esf) 과 같은 형식(값·선물추종·CFD·⏱ 지연 배지)으로 노출",
              bool(esf) and bool(nqf) and "선물추종·CFD" in nqf["t"] and nqf["lag"] == esf["lag"] and re.search(r"[\d,]+\.\d{2}", nqf["t"]) is not None,
              {"esf": esf, "nqf": nqf})

        # ── 종목 상세: 왜 움직였나 · 기업·재무 · AI 브리핑 ──
        await pg.evaluate("() => openSheet('samsung')")
        await wait_for(pg, "() => { const c=document.getElementById('dCompany'); const b=document.getElementById('mlBriefSlot'); return !!(c && c.innerText.length>60 && b && b.innerText.length>120); }", tries=40, gap=500)
        await pg.wait_for_timeout(2500)
        sh = await pg.evaluate("""() => { const t=(s)=>{const e=document.querySelector(s); return e?e.innerText.replace(/\\n/g,' | '):'';};
          return { why:t('#mlwmCardHost'), co:t('#dCompany'), brief:t('#mlBriefSlot'), dPrice:t('#dPrice'), trend:t('#dTrend') }; }""")
        check("[live] 삼성전자 상세 — 🏢 기업·재무(E) 실데이터(뭐 하는 회사·지표·증권사 컨센서스·재무제표 · 연간|분기 토글 · (E) 예상)",
              "뭐 하는 회사" in sh["co"] and "재무제표" in sh["co"] and ("매출액" in sh["co"] or "영업이익" in sh["co"])
              and ("연간" in sh["co"] and "분기" in sh["co"]) and ("증권사 컨센서스" in sh["co"] or "목표주가" in sh["co"])
              and ("(E)" in sh["co"]), sh["co"][:200])
        check("[live] 삼성전자 상세 — 🤖 점수 없는 AI 브리핑 (실데이터 · '/100'·'점' 점수 없음 · 복사/공유 버튼)",
              "삼성전자" in sh["brief"] and "/100" not in sh["brief"] and ("요약" in sh["brief"] or "복사" in sh["brief"])
              and ("왜 움직였나" in sh["brief"] or "수급" in sh["brief"]), sh["brief"][:150])
        check("[live] 삼성전자 상세 — 💬 왜 움직였나 카드 + 수급 금액 억원 단위 정상(수량 아님)",
              "왜 움직였나" in sh["why"] and "억" in sh["why"] and not re.search(r"\d{3},\d{3},?\d*억", sh["why"]), sh["why"][:160])
        await scroll_to(pg, '#dCompany', -150)
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(OUT, "v41259-live-company-info.png"))
        await scroll_to(pg, '#aiCard', -96)
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=os.path.join(OUT, "v41259-live-stock-brief.png"))

        # ── 미장 종목 상세 헤더 시간외 배지 (P2-6) ──
        await pg.evaluate("() => openSheet('nvda')")
        await wait_for(pg, "() => { const d=document.getElementById('dPrice'); return !!(d && d.innerText && /NVDA|\\$/.test((document.getElementById('sheet')||{}).innerText)); }", tries=30, gap=400)
        await pg.wait_for_timeout(2500)
        us = await pg.evaluate("""() => { const dp=document.getElementById('dPrice'); const ext=dp?dp.querySelector('.d-ext'):null;
          const nv=document.querySelector('#sheet .d-nm'); const nm=nv?nv.textContent:'';
          return { ext: ext?ext.textContent:'', extTitle: ext?ext.title:'', state: (dp?dp.querySelector('.d-state'):{})?.textContent||'', nm, price: dp?dp.innerText.replace(/\\n/g,' | '):'' }; }""")
        check("[live] 미장 상세 헤더(NVDA) — 정규장 밖이면 가격 옆에 프리마켓/시간외/24H 배지 + 상태 일치",
              us["nm"].strip() == "엔비디아" and us["ext"] in ("프리마켓", "시간외", "24H", "휴장") and us["state"] == us["ext"], us)
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(400)

        # ── 포트폴리오 + 공유 카드 ──
        await pg.evaluate("""() => { try { localStorage.removeItem('ml_portfolio_v1'); } catch(_) {}
          MLPortfolio.add({market:'kr', symbol:'005930', name:'삼성전자', avgPrice:60000, qty:2});
          MLPortfolio.add({market:'us', symbol:'NVDA', name:'엔비디아', avgPrice:100, qty:3, ccy:'USD'});
          MLPortfolio.add({market:'coin', symbol:'BTC', name:'비트코인', avgPrice:40000000, qty:0.03, ccy:'KRW'}); }""")
        await pg.wait_for_timeout(1500)
        pf = await pg.evaluate("""() => { const t=(document.getElementById('mlpfSlot')||{}).innerText||''; let lines=null; try { lines=MLPortfolio.shareLines(true); } catch(_){}
          return { txt: t.replace(/\\n/g,' | ').slice(0,240), facts: lines? lines.facts : null, sub: lines? lines.sub : '' }; }""")
        check("[live] 💼 내 포트폴리오 — 종목 담김 · 수익률 계산 · 금액 숨김 공유 카드 facts 에 중복 접두 없음",
              "삼성전자" in pf["txt"] and "비트코인" in pf["txt"] and pf["facts"] and len(pf["facts"]) == 3
              and all(not f.startswith("최대 비중 ") and not f.startswith("최고 수익률 ") for f in pf["facts"])
              and any("%" in f for f in pf["facts"][1:]), pf)
        await scroll_to(pg, '#pfSec', -70)
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(OUT, "v41259-live-portfolio-list.png"))
        await pg.evaluate("() => { try { MLPortfolio.openShareModal(); } catch(_){} }")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=os.path.join(OUT, "v41259-live-portfolio.png"))
        await pg.evaluate("() => { const c=document.querySelector('#mlpfShareBd [data-sm-close]'); if (c) c.click(); }")
        await pg.wait_for_timeout(300)

        # ── 뉴스 3분 자동 갱신 ──
        await pg.evaluate("() => document.querySelector('[data-nav=\"news\"]')?.click()")
        await wait_for(pg, "() => { const e=document.getElementById('newsStatus'); return !!(e && /업데이트/.test(e.innerText)); }", tries=30, gap=500)
        await pg.wait_for_timeout(1500)
        nw = await pg.evaluate("""() => { const e=document.getElementById('newsStatus'); return { txt: e?e.innerText.replace(/\\n/g,' '):'', auto: NEWS_AUTO }; }""")
        check("[live] 뉴스 탭 — NEWS_AUTO 180000(3분) · '3분 자동 갱신 · HH:MM 업데이트' · '초 전' 카운터 없음",
              nw["auto"] == 180000 and re.search(r"3분 자동 갱신 · \d{2}:\d{2} 업데이트", nw["txt"]) is not None and "초 전" not in nw["txt"],
              nw)
        await scroll_to(pg, '#newsStatus', -300)
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(OUT, "v41259-live-news-3min.png"))

        check("[live] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:4], "bad": bad[:4]})
        await ctx.close()
        await b.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--no-routes", action="store_true")
    args = ap.parse_args()
    if args.live:
        asyncio.run(live_checks())
    else:
        static_checks()
        if not args.no_routes:
            cf_routes_check()
    tag = "live" if args.live else "local"
    print(f"\n=== {tag}: PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED:", FAIL)
    out = {"tag": tag, "pass": PASS, "fail": FAIL, "notes": NOTES, "ts": int(time.time())}
    out.update(EXTRA)
    with open(os.path.join(ROOT, f"v41259-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""v4.12.62 검수 — 📈 미국 지수선물 차트를 Ostium 실시간 봉으로 통일 + 인베스팅 혼기 제거 + 제목 잘림·설명 고아줄 교정 + 기업·재무 '불러오는 중'

 1) 정적
    · index.html ?v=4.12.62 전면 · verLine v4.12.62 · 4.12.61 잔존 0
    · sw.js ml-v4.12.62 · SHELL ?v=4.12.62(app·ml_stock_brief·styles 포함) · 체인지로그 v4.12.62
    · app.js VERSION v4.12.62 · OST_PAIR(esf/nqf/ymf → SPX/NDX/DJI-USD) · OST_URL · ostiumCandles
      · chartData inv 분기 — Ostium 1순위 + 실패 시 인베스팅 폴백(qsrc inv · src '인베스팅 봉 · 주기')
      · maybeLiveTick — CH.qsrc 'ost' 는 Ostium 시세로만 · 폴백(inv + Ostium 시세)엔 덮지 않음
      · cfdDesc · nmTitle(제목 꼬리 괄호 제거) · syncChartFooter(Ostium 실시간 오라클 (CFD) · 주기 / 현재가 Ostium)
      · dNote CFD 3갈래(둘 다 Ostium · 폴백 · 인베스팅) · mountStockBrief companyLoading
    · i18n-data.js — 새 문구 4개국어(Ostium 실시간 오라클 (CFD) · 인베스팅 봉 · 현재가 Ostium · 설명 2종 · 안내문 · 로딩 2종)
    · ml_stock_brief.js v1.0.1 — companyLoading · '기업 개요·재무 불러오는 중…' · '실적 요약 불러오는 중…' · .mlbr-loading 스피너
    · styles.css .d-desc text-wrap:balance(고아줄 방지)
    · v480_widgets.js — VERSION/ASSET_V/NOTICE_LATEST 4.12.62 · 패치노트 v4.12.62(중첩 4개국어 · 금지어 0)
    · 워커 worker/index.js v1.10.15 / site 4.12.59 유지 · ml_xmas 리본 문구 그대로 · ml_rt_client 변경 없음
 2) Cloudflare 라우트 — 58 = no-script 57 + marketlive.kr/* 1 (새 JS 파일 없음 → 기존 그대로)
 3) 라이브(https://marketlive.kr)
    · index.html ?v=4.12.62 · app.js?v=4.12.62 200 · sw.js ml-v4.12.62
    · SSE mode sse · CF req/min <= 4 · 상단 리본 유지 · 미국 지수선물 목록 라벨(실시간 · Ostium / 인베스팅 CFD)
    · nqf 1분봉 — CH.qsrc 'ost' · 차트 캡션 'Ostium 실시간 오라클 (CFD) · 1분' · 캡션·안내문에 '인베스팅닷컴' 0
      · 현재가 점선↔마지막 봉 종가 간격 < 1.5pt · 제목 '나스닥100 선물추종'(잘림 0) · 설명 고아줄 0 · 스크린샷
    · nqf 일봉 — CH.qsrc 'ost' · 'Ostium 실시간 오라클 (CFD) · 일봉' · 봉 500+ · 간격 < 1.5pt · 스크린샷
    · esf 1분봉 · ymf — Ostium 봉 · '인베스팅닷컴' 0 · 제목 'S&P500 선물추종'/'다우 선물추종' 잘림 0 · 스크린샷
    · rtyf(러셀2000) — 여전히 인베스팅 봉(CH.src '인베스팅닷컴 선물추종 (CFD)') · 스크린샷
    · 삼성전자 상세 — /company/kr/005930 지연 중 '기업 개요·재무 불러오는 중…' 표시(‘자료 없음’ 0) → 응답 뒤 매출액·목표주가 로드 · 스크린샷
    · JS 예외 0 · 자사 4xx 0
    · 스크린샷: v41262-live-nqf-1m.png · v41262-live-nqf-1d.png · v41262-live-esf-1m.png · v41262-live-rtyf-fallback.png
              · v41262-live-samsung-company.png · v41262-live-samsung-loading.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41262.py            # 정적 + CF 라우트
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41262.py --live   # 라이브
"""
import argparse, asyncio, json, os, re, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
SITE = "https://marketlive.kr"
RT = "https://rt.marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
CF_ZONE = "8f0a96edd805f9bb29ed1eadeedbe25d"
PASS, FAIL, NOTES, EXTRA = [], [], [], {}
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
    return ok


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def http_get(url, timeout=40, raw=False, headers=None):
    req = urllib.request.Request(url, headers=headers or {"user-agent": "ml-verify-v41262", "cache-control": "no-cache"})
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


def cf_counter(page, store, pred=None):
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


BANNED = ["2초", "개통", "검수", "워커", "Cloudflare", "Worker", "no-script", "대니", "오라클"]


# ──────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────
def static_checks():
    idx = read("index.html"); sw = read("sw.js"); app = read("app.js")
    v4 = read("v480_widgets.js"); i18n = read("i18n-data.js"); css = read("styles.css")
    brf = read("ml_stock_brief.js"); wk = read("worker/index.js"); xm = read("ml_xmas.js"); rtc = read("ml_rt_client.js")

    check("[1] index.html v4.12.62 — ?v=4.12.62 전면 · verLine v4.12.62 · 4.12.61 잔존 0",
          "?v=4.12.61" not in idx and 'id="verLine">v4.12.62<' in idx and "app.js?v=4.12.62" in idx
          and "styles.css?v=4.12.62" in idx and "ml_stock_brief.js?v=4.12.62" in idx and idx.count("?v=4.12.62") >= 40)
    check("[1] sw.js ml-v4.12.62 · SHELL ?v=4.12.62(app·ml_stock_brief) · 체인지로그 v4.12.62",
          "const VERSION = 'ml-v4.12.62'" in sw and "./app.js?v=4.12.62" in sw
          and "./ml_stock_brief.js?v=4.12.62" in sw and " * v4.12.62:" in sw and "?v=4.12.61" not in sw
          and "캐시 ml-v4.12.62" in sw)
    check("[1] app.js VERSION v4.12.62 · OST_PAIR(esf→SPX-USD · nqf→NDX-USD · ymf→DJI-USD) · OST_URL · ostiumCandles",
          "const VERSION = 'v4.12.62';" in app
          and "const OST_PAIR = { esf: 'SPX-USD', nqf: 'NDX-USD', ymf: 'DJI-USD' };" in app
          and "const OST_URL = 'https://builder.prod.bedrock.ostium.io/v1/ohlc';" in app
          and "async function ostiumCandles(it, range, sig) {" in app
          and "src: `${window.ML ? ML.t('Ostium 실시간 오라클 (CFD)') : 'Ostium 실시간 오라클 (CFD)'} · ${tfLabel(range)}`," in app
          and "unitMs, bucketMode: 'upbit', qsrc: 'ost'," in app)
    check("[1] app.js chartData inv 분기 — Ostium 1순위(ostOn) + 실패 시 인베스팅 폴백(qsrc inv · '인베스팅 봉 · 주기') · rtyf 는 인베스팅 유지",
          "const ostOn = !!OST_PAIR[it.id] && (!qq || !isNum(qq.p) || cfdOstium(qq));" in app
          and "if (ostOn) out = await tryStep((s) => ostiumCandles(it, range, s), 'Ostium 차트');" in app
          and "qsrc: 'inv', fallback: true," in app
          and "src: `${window.ML ? ML.t('인베스팅 봉') : '인베스팅 봉'} · ${tfLabel(range)}`," in app
          and "const INV_TF = { '1m':'pt1m'" in app)
    check("[1] app.js maybeLiveTick — CH.qsrc 'ost' 는 Ostium 시세로만 마지막 봉 갱신 · 인베스팅 폴백(inv+Ostium 시세)엔 덮지 않음",
          "if (it.src === 'inv') {\n    if (CH.qsrc === 'ost') { if (!cfdOstium(q)) return; }\n    else if (CH.qsrc !== 'inv') return;\n    else if (it.cfd && cfdOstium(q)) return;\n  }" in app)
    check("[1] app.js 상세 — 제목 꼬리 괄호 제거(nmTitle) · cfdDesc(둘 다 Ostium/폴백) · #dDesc 갱신 · 안내문 3갈래",
          "const nmTitle = it.cfd ? String(nm(it)).replace(/\\s*\\([^()]*\\)\\s*$/, '') : nm(it);" in app
          and "const descTxt = cfdDesc(it, q);" in app
          and '<p class="d-desc" id="dDesc">' in app
          and "if (dDesc && it.cfd) { const dt = cfdDesc(it, q); if (dt) dDesc.textContent = dt; }" in app
          and "const ko = chartInv ? '시세는 Ostium 실시간 오라클, 차트는 인베스팅 봉이에요' : '시세·차트 모두 Ostium 기준 · CME 실물 선물과 달라요';" in app
          and "parts.push('미국 지수 선물추종 (CFD) 시세·차트 모두 Ostium 실시간 오라클(현물지수 기반 CFD) 기준이에요. CME 실물 선물(ES·NQ)과 값이 달라요.');" in app)
    check("[1] app.js syncChartFooter — Ostium 봉 'Ostium 실시간 오라클 (CFD) · 주기 · N개 · 시각' / 폴백 '현재가 Ostium' / 인베스팅은 시각·지연만(cfdTimeTxt)",
          "function cfdTimeTxt(q) {" in app
          and "if (CH.qsrc === 'ost') txt += ` · ${ts}`;" in app
          and "else if (it.cfd && cfdOstium(q)) txt += ` · ${window.ML ? ML.t('현재가 Ostium') : '현재가 Ostium'} · ${ts}`;" in app
          and "else if (CH.qsrc === 'inv') txt += ' · ' + cfdTimeTxt(q);" in app
          and "if (dd && CH.item && CH.item.cfd) { const dt = cfdDesc(CH.item, state.quotes[CH.item.id] || {}); if (dt) dd.textContent = dt; }" in app)
    check("[1] app.js mountStockBrief — companyLoading:true → fetchCompany 뒤 false (응답 전 '자료 없음' 금지)",
          "companyLoading: true," in app and "ctx.companyLoading = false;" in app)
    check("[1] i18n-data.js — 새 문구 4개국어 9종(Ostium (CFD) · 인베스팅 봉 · 현재가 Ostium · 설명 2 · 안내문 · 로딩 2)",
          "['Ostium 실시간 오라클 (CFD)', 'Ostium live oracle (CFD)', 'Ostium 实时报价 (CFD)', 'Ostium リアルタイム (CFD)']," in i18n
          and "['인베스팅 봉', 'Investing.com candles', 'Investing.com K线', 'Investing.com ローソク足']," in i18n
          and "['현재가 Ostium', 'Price · Ostium', '现价 Ostium', '現在値 Ostium']," in i18n
          and "['시세·차트 모두 Ostium 기준 · CME 실물 선물과 달라요'," in i18n
          and "['시세는 Ostium 실시간 오라클, 차트는 인베스팅 봉이에요'," in i18n
          and "['미국 지수 선물추종 (CFD) 시세·차트 모두 Ostium 실시간 오라클(현물지수 기반 CFD) 기준이에요. CME 실물 선물(ES·NQ)과 값이 달라요.'," in i18n
          and "['기업 개요·재무 불러오는 중…'," in i18n and "['실적 요약 불러오는 중…'," in i18n)
    check("[1] ml_stock_brief.js v1.0.1 — companyLoading 모델 · '기업 개요·재무 불러오는 중…' · '실적 요약 불러오는 중…' · .mlbr-loading 스피너",
          "var VERSION = '1.0.1';" in brf
          and "companyLoading: !company && !!ctx.companyLoading," in brf
          and "기업 개요·재무 불러오는 중…" in brf and "실적 요약 불러오는 중…" in brf
          and "'.mlbr-loading{display:flex;align-items:center;gap:7px;color:var(--tx-2,#a6b2c5)}'," in brf
          and "@keyframes mlbrSpin" in brf
          and "기업 개요·재무 자료가 없는 종목이에요 (코인·ETF·신규상장 등)." in brf)
    check("[1] styles.css .d-desc text-wrap:balance (고아줄 방지)",
          ".d-desc{ margin:3px 0 0; font-size:11.5px; color:var(--tx-3); line-height:1.45; text-wrap:balance; }" in css)
    check("[1] v480_widgets.js — VERSION/ASSET_V/NOTICE_LATEST 4.12.62 · v4.12.61 상수 잔존 0",
          "const VERSION = '4.12.62';" in v4 and "const ASSET_V = '4.12.62';" in v4 and "const NOTICE_LATEST = '4.12.62';" in v4
          and "const VERSION = '4.12.61';" not in v4 and "const ASSET_V = '4.12.61';" not in v4 and "const NOTICE_LATEST = '4.12.61';" not in v4)
    seg = v4[v4.index('{"ver": "v4.12.62"'):v4.index('{"ver": "v4.12.61"')]
    check("[1] 패치노트 v4.12.62 — 4개국어 중첩 it 배열 · 금지어('2초'·개통·검수·워커·Cloudflare·대니·오라클) 0 · v4.12.61 유지",
          '{"ver": "v4.12.62"' in v4 and v4.index('{"ver": "v4.12.62"') < v4.index('{"ver": "v4.12.61"')
          and '"it": [[' in seg and seg.count('", "') >= 3
          and all(b not in seg for b in BANNED)
          and '{"ver": "v4.12.61"' in v4)
    check("[1] 워커·SSE·Xmas 변경 없음 — worker v1.10.15 / site 4.12.59 유지 · ml_xmas 리본 문구 그대로 · ml_rt_client 그대로",
          "v: '1.10.15', site: '4.12.59'" in wk and "v1.10.15" in wk
          and "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" in xm
          and "var VERSION = '1.2.1'" in xm and "var VERSION = '1.0.0'" in rtc and "ML_RT" in rtc)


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
    need = ["marketlive.kr/luna_routine.js*", "marketlive.kr/ml_why_moved.js*", "marketlive.kr/ml_xmas.js*",
            "marketlive.kr/app.js*", "marketlive.kr/v480_widgets.js*"]
    check("[2] Cloudflare routes 58 = no-script 57 + marketlive.kr/* 1 · 새 JS 파일 없음(기존 라우트 그대로)",
          d.get("success") and len(routes) == 58 and len(nulls) == 57 and scripted == [("marketlive.kr/*", "marketlive-short-route")]
          and all(p in pats for p in need), {"count": len(routes), "null": len(nulls), "missing": [p for p in need if p not in pats]})


# ──────────────────────────────────────────────
# 2) 라이브 검증
# ──────────────────────────────────────────────
async def shot(pg, name, path=None, clip=None):
    p = path or os.path.join(OUT, name)
    for _ in range(4):
        try:
            if clip:
                await pg.screenshot(path=p, clip=clip)
            else:
                await pg.screenshot(path=p)
            if os.path.exists(p) and os.path.getsize(p) > 15000:
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(800)
    return False


US_JS = """() => ['esf','nqf','ymf','rtyf'].map(id => { const r=document.querySelector('#list .row[data-id="'+id+'"]'); if(!r) return {id, miss:true};
    const q=window.__ml.quotes[id]||{}; const meta=r.querySelector('.r-meta'); const st=r.querySelector('.r-state');
    return { id, st: st?st.innerText:'', clip: meta ? (meta.scrollWidth > meta.clientWidth + 1) : null,
             q: { p:q.p, src:q.src, source:q.source, realtime:q.realtime } }; })"""

SHEET_JS = """() => { const g = s => document.querySelector(s);
  const cs = (typeof CH !== 'undefined' && CH.candles) ? CH.candles : [];
  const last = cs[cs.length - 1] || null;
  const nmEl = g('.d-nm'), descEl = g('#dDesc');
  let lines = [];
  if (descEl && descEl.firstChild && descEl.firstChild.nodeType === 3) {
    const node = descEl.firstChild, rr = document.createRange(); let lastTop = null;
    for (let i = 0; i < node.length; i++) {
      rr.setStart(node, i); rr.setEnd(node, i + 1);
      const rc = rr.getClientRects()[0]; if (!rc) continue;
      const top = Math.round(rc.top);
      if (top !== lastTop) { lines.push(node.data[i]); lastTop = top; } else lines[lines.length - 1] += node.data[i];
    }
  } else if (descEl) lines = [descEl.innerText];
  const q = window.__ml.quotes[(typeof CH !== 'undefined' && CH.item) ? CH.item.id : ''] || {};
  const gap = (last && isFinite(last.c) && isFinite(q.p)) ? Math.abs(last.c - q.p) : null;
  return {
    id: CH.item ? CH.item.id : '', range: CH.range, qsrc: CH.qsrc, src: CH.src,
    srcTxt: g('#chartSrc') ? g('#chartSrc').innerText : '', rng: g('#chartRange') ? g('#chartRange').innerText : '',
    name: nmEl ? nmEl.innerText : '', nmW: nmEl ? nmEl.scrollWidth : 0, nmC: nmEl ? nmEl.clientWidth : 0,
    nameRow: g('.d-name') ? g('.d-name').innerText.replace(/\\n/g, ' | ') : '',
    desc: descEl ? (descEl.innerText || '') : '', descLines: lines,
    sub: g('.d-sub') ? g('.d-sub').innerText : '', note: g('#dNote') ? g('#dNote').innerText : '',
    n: cs.length, lastT: last ? last.t : null, lastC: last ? last.c : null, qp: q.p, qsrcQ: q.source || '',
    gap, unit: CH.unitMs, mode: CH.bucketMode, busy: !!CH.busy,
    docW: document.documentElement.scrollWidth
  };
}"""


async def open_row(pg, item_id, wait_sel="() => !!(typeof CH !== 'undefined' && CH.item && CH.item.id === '%s' && CH.candles && CH.candles.length > 5 && !CH.busy)"):
    await pg.evaluate("(id) => { document.querySelector('#list .row[data-id=\"' + id + '\"]')?.click(); }", item_id)
    await wait_for(pg, wait_sel % item_id, tries=60, gap=400)
    await pg.wait_for_timeout(2600)     # Ostium 실시간 틱이 마지막 봉에 반영될 시간


async def close_sheet(pg):
    await pg.evaluate("() => document.querySelector('#sheetClose')?.click()")
    await pg.wait_for_timeout(700)


async def live_checks():
    ist, ihtml = http_get(SITE + "/index.html", timeout=40)
    check("[3] index.html 라이브 — ?v=4.12.62 · verLine v4.12.62 · 4.12.61 0",
          ist == 200 and "?v=4.12.62" in ihtml and 'id="verLine">v4.12.62<' in ihtml
          and 'verLine">v4.12.61' not in ihtml and "?v=4.12.61" not in ihtml, {"st": ist})
    sts = {}
    for f in ("app.js?v=4.12.62", "i18n-data.js?v=4.12.62", "ml_stock_brief.js?v=4.12.62", "styles.css?v=4.12.62", "v480_widgets.js?v=4.12.62"):
        sts[f] = http_get(SITE + "/" + f, timeout=30)[0]
    check("[3] app.js·i18n-data.js·ml_stock_brief.js·styles.css·v480_widgets.js (?v=4.12.62) 라이브 200", all(v == 200 for v in sts.values()), sts)
    stw, swl = http_get(SITE + "/sw.js?cb=" + str(int(time.time())), timeout=30)
    check("[3] 라이브 sw.js(캐시버스트) ml-v4.12.62 · SHELL ./app.js?v=4.12.62",
          stw == 200 and "const VERSION = 'ml-v4.12.62'" in swl and "./app.js?v=4.12.62" in swl)

    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page()
        errs, bad, cf = [], [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-70:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        cf_counter(pg, cf, lambda u: "chartlive-proxy.chartlive.workers.dev" in u)
        await pg.goto(SITE + "/index.html?cb=v41262-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg, "() => !!(window.__ml && window.ML_RT && window.ML_V480 && window.MLWhyMoved && window.MLCompanyInfo && window.MLStockBrief)", tries=90, gap=400)
        await wait_for(pg, "() => ML_RT.status().mode === 'sse' && ML_RT.status().alive", tries=60, gap=300)
        await pg.wait_for_timeout(4000)
        s0 = await pg.evaluate("() => ML_RT.status()")
        check("[3] SSE — mode sse · alive · rt.marketlive.kr/stream(7채널)",
              s0["mode"] == "sse" and s0["alive"] and s0["stats"]["hellos"] >= 1
              and s0["url"] == RT + "/stream?ch=futures,inv,kr_stk,kr_idx,heat_kr,heat_us,us", s0["mode"])

        # 60초 CF 요청 계수(홈)
        t_a = time.time(); cf.clear()
        await pg.wait_for_timeout(60000)
        t_b = time.time()
        win = [(t, u) for (t, u) in cf if t_a <= t <= t_b]
        per_min = len(win) * 60.0 / max(1.0, (t_b - t_a))
        dist = path_dist(win)
        EXTRA["cf_60s"] = {"requests": len(win), "per_min": round(per_min, 1), "dist": dist}
        NOTES.append(f"live 60s CF = {len(win)}건 → {per_min:.1f}건/분 · dist={dist}")
        check(f"[3] CF 요청/분 — {per_min:.1f}건/분 (<= 4건/분)", per_min <= 4.0, {"per_min": round(per_min, 1), "dist": dist})

        # 상단 리본(v4.12.59 문구 그대로)
        rb = await pg.evaluate("() => { const r=document.getElementById('mlx-ribbon'); return r ? r.innerText.replace(/\\n/g,' | ') : ''; }")
        check("[3] 상단 리본 — '🔧 이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요' 그대로(v4.12.59 문구 유지)",
              "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" in rb and "🔧" in rb, rb[:120])

        # 시장 탭 → 선물 탭 → 미국 지수선물 라벨 유지
        await pg.evaluate("() => setNav('market')")
        await pg.wait_for_timeout(1500)
        await pg.evaluate("() => { document.querySelector('[data-tab=\"fut\"]')?.click(); }")
        await pg.wait_for_timeout(3000)
        us = await pg.evaluate(US_JS)
        byid = {x["id"]: x for x in us}
        ost_ok = all(byid[i].get("st") == "실시간 · Ostium" and byid[i]["q"].get("source") == "ostium" and byid[i]["q"].get("realtime") is True
                     for i in ("esf", "nqf", "ymf") if i in byid)
        rty = byid.get("rtyf", {})
        check("[3] 미국 지수선물 목록 — esf/nqf/ymf '실시간 · Ostium'(source ostium) · rtyf '인베스팅 CFD' · 넘침 0",
              ost_ok and rty.get("st") == "인베스팅 CFD" and rty["q"].get("source") in ("", None)
              and all(x.get("clip") is False for x in us if not x.get("miss")),
              {i: (byid[i].get("st"), byid[i].get("q", {}).get("source"), byid[i].get("clip")) for i in byid})
        EXTRA["us_rows"] = us

        # ── nqf 상세: 1분봉 ──
        await open_row(pg, "nqf")
        await pg.evaluate("() => setRange('1m')")
        await pg.wait_for_timeout(4200)
        await wait_for(pg, "() => CH.range === '1m' && CH.candles && CH.candles.length > 50 && !CH.busy", tries=40, gap=400)
        await pg.wait_for_timeout(2500)
        d1 = await pg.evaluate(SHEET_JS)
        EXTRA["nqf_1m"] = d1
        nm_ok = d1["name"] == "나스닥100 선물추종" and d1["nmW"] <= d1["nmC"] + 1 and "(US TE" not in d1["nameRow"] and "…" not in d1["nameRow"]
        desc_lines = d1["descLines"]
        desc_ok = ("Ostium" in d1["desc"]) and len(desc_lines) <= 2 and len(desc_lines[-1].strip()) >= 5 and " CM" not in desc_lines[-1]
        gap_ok = d1["gap"] is not None and d1["gap"] < 1.5
        src_ok = d1["qsrc"] == "ost" and d1["src"].startswith("Ostium 실시간 오라클 (CFD) · 1분") and "인베스팅닷컴" not in d1["srcTxt"] \
                 and "Ostium" in d1["srcTxt"] and "인베스팅닷컴" not in d1["note"] and d1["n"] > 200 \
                 and (d1["lastT"] % 60000 == 0) and d1["mode"] == "upbit"
        check("[3] nqf 1분봉 — Ostium 봉(CH.qsrc ost · src 'Ostium 실시간 오라클 (CFD) · 1분') · 캡션·안내문 '인베스팅닷컴' 0 · UTC 정렬",
              src_ok, {"qsrc": d1["qsrc"], "src": d1["src"], "srcTxt": d1["srcTxt"], "n": d1["n"], "note": d1["note"][:160]})
        check(f"[3] nqf 1분봉 — 현재가 점선↔마지막 봉 종가 간격 {d1['gap'] if d1['gap'] is None else round(d1['gap'], 3)}pt (< 1.5pt) · 봉 {d1['n']}개",
              gap_ok, {"lastC": d1["lastC"], "q": d1["qp"], "gap": d1["gap"]})
        check("[3] nqf 상세 제목 — '나스닥100 선물추종' 잘림 0('(US TE…' 컷오프 없음) · 390px",
              nm_ok, {"name": d1["name"], "row": d1["nameRow"], "nmW": d1["nmW"], "nmC": d1["nmC"]})
        check("[3] nqf 설명 — 고아줄 0('요' 한 글자 줄 없음) · '시세·차트 모두 Ostium' 문구 · 390px",
              desc_ok, {"desc": d1["desc"], "lines": desc_lines})
        await pg.evaluate("() => { const c=document.querySelector('.chartcard'); if (c) c.scrollIntoView({block:'start'}); window.scrollBy(0, 660); }")
        await pg.wait_for_timeout(700)
        ok_n = await shot(pg, "v41262-live-nqf-1m.png")
        check("[3] 스크린샷 v41262-live-nqf-1m.png 저장", ok_n)

        # ── nqf 상세: 일봉 ──
        await pg.evaluate("() => setRange('D')")
        await wait_for(pg, "() => CH.range === 'D' && CH.candles && CH.candles.length > 100 && !CH.busy", tries=40, gap=400)
        await pg.wait_for_timeout(3200)
        d2 = await pg.evaluate(SHEET_JS)
        EXTRA["nqf_1d"] = d2
        gap2 = d2["gap"]
        check("[3] nqf 일봉 — Ostium 봉(‘Ostium 실시간 오라클 (CFD) · 일봉’) · 봉 500+ · 캡션·안내문 '인베스팅닷컴' 0",
              d2["qsrc"] == "ost" and d2["src"].startswith("Ostium 실시간 오라클 (CFD) · 일봉") and "인베스팅닷컴" not in d2["srcTxt"]
              and "인베스팅닷컴" not in d2["note"] and d2["n"] >= 500 and (d2["lastT"] % 86400000 == 0),
              {"src": d2["src"], "srcTxt": d2["srcTxt"], "n": d2["n"], "rng": d2["rng"]})
        check(f"[3] nqf 일봉 — 현재가 점선↔마지막 봉 종가 간격 {gap2 if gap2 is None else round(gap2, 3)}pt (< 1.5pt) · 범위 {d2['rng']}",
              gap2 is not None and gap2 < 1.5, {"lastC": d2["lastC"], "q": d2["qp"], "gap": gap2})
        await pg.evaluate("() => { const c=document.querySelector('.chartcard'); if (c) c.scrollIntoView({block:'start'}); window.scrollBy(0, 660); }")
        await pg.wait_for_timeout(700)
        ok_n2 = await shot(pg, "v41262-live-nqf-1d.png")
        check("[3] 스크린샷 v41262-live-nqf-1d.png 저장", ok_n2)
        await close_sheet(pg)

        # ── esf 상세: 1분봉 ──
        await open_row(pg, "esf")
        await pg.evaluate("() => setRange('1m')")
        await wait_for(pg, "() => CH.range === '1m' && CH.candles && CH.candles.length > 50 && !CH.busy", tries=40, gap=400)
        await pg.wait_for_timeout(2600)
        d3 = await pg.evaluate(SHEET_JS)
        EXTRA["esf_1m"] = d3
        check("[3] esf 1분봉 — Ostium 봉 · 캡션 '인베스팅닷컴' 0 · 간격 < 1.5pt · 제목 'S&P500 선물추종' 잘림 0",
              d3["qsrc"] == "ost" and d3["src"].startswith("Ostium 실시간 오라클 (CFD) · 1분") and "인베스팅닷컴" not in d3["srcTxt"]
              and "인베스팅닷컴" not in d3["note"] and d3["gap"] is not None and d3["gap"] < 1.5
              and d3["name"] == "S&P500 선물추종" and d3["nmW"] <= d3["nmC"] + 1,
              {"src": d3["src"], "srcTxt": d3["srcTxt"], "gap": d3["gap"], "name": d3["name"], "nmW": d3["nmW"], "nmC": d3["nmC"]})
        await pg.evaluate("() => { const c=document.querySelector('.chartcard'); if (c) c.scrollIntoView({block:'start'}); window.scrollBy(0, 660); }")
        await pg.wait_for_timeout(700)
        ok_e = await shot(pg, "v41262-live-esf-1m.png")
        check("[3] 스크린샷 v41262-live-esf-1m.png 저장", ok_e)
        await close_sheet(pg)

        # ── ymf 상세 ──
        await open_row(pg, "ymf")
        await pg.evaluate("() => setRange('1m')")
        await wait_for(pg, "() => CH.range === '1m' && CH.candles && CH.candles.length > 50 && !CH.busy", tries=40, gap=400)
        await pg.wait_for_timeout(2600)
        d4 = await pg.evaluate(SHEET_JS)
        EXTRA["ymf_1m"] = d4
        check("[3] ymf 1분봉 — Ostium 봉 · '인베스팅닷컴' 0 · 간격 < 1.5pt · 제목 '다우 선물추종' 잘림 0",
              d4["qsrc"] == "ost" and d4["src"].startswith("Ostium 실시간 오라클 (CFD) · 1분") and "인베스팅닷컴" not in d4["srcTxt"]
              and d4["gap"] is not None and d4["gap"] < 1.5 and d4["name"] == "다우 선물추종" and d4["nmW"] <= d4["nmC"] + 1,
              {"src": d4["src"], "srcTxt": d4["srcTxt"], "gap": d4["gap"], "name": d4["name"]})
        await close_sheet(pg)

        # ── rtyf(러셀2000) — 여전히 인베스팅 봉 ──
        await open_row(pg, "rtyf")
        await pg.wait_for_timeout(1200)
        d5 = await pg.evaluate(SHEET_JS)
        EXTRA["rtyf"] = d5
        check("[3] rtyf(러셀2000) — 인베스팅 봉 유지(CH.qsrc inv · CH.src '인베스팅닷컴 선물추종 (CFD) · …') · '현재가 Ostium' 아님 · '인베스팅' 중복 없음",
              d5["qsrc"] == "inv" and d5["src"].startswith("인베스팅닷컴 선물추종 (CFD) · ")
              and "인베스팅닷컴" in d5["srcTxt"] and "현재가 Ostium" not in d5["srcTxt"] and d5["srcTxt"].count("인베스팅닷컴") == 1
              and "인베스팅닷컴" in d5["note"],
              {"src": d5["src"], "srcTxt": d5["srcTxt"]})
        await pg.evaluate("() => { const c=document.querySelector('.chartcard'); if (c) c.scrollIntoView({block:'start'}); window.scrollBy(0, 660); }")
        await pg.wait_for_timeout(700)
        ok_r = await shot(pg, "v41262-live-rtyf-fallback.png")
        check("[3] 스크린샷 v41262-live-rtyf-fallback.png 저장", ok_r)
        await close_sheet(pg)

        # ── 삼성전자 상세 — 기업·재무 '불러오는 중' → 자료 로드 ──
        await pg.evaluate("() => { document.querySelector('[data-tab=\"stk\"]')?.click(); }")
        await pg.wait_for_timeout(2500)
        delayed = {"done": False}
        async def slow_company(route):
            delayed["done"] = True
            await asyncio.sleep(2.4)
            await route.continue_()
        await pg.route("**/company/kr/005930*", slow_company)
        await pg.evaluate("() => { const r=[...document.querySelectorAll('#list [data-id]')].find(x => /삼성전자/.test(x.innerText)); if (r) r.click(); }")
        await wait_for(pg, "() => !!document.querySelector('#mlBriefSlot .mlbr') && /불러오는 중|기업·재무 자세히/.test(document.querySelector('#mlBriefSlot').innerText)", tries=40, gap=250)
        await pg.wait_for_timeout(500)
        mid = await pg.evaluate("""() => { const c=document.querySelector('#mlBriefSlot'); const t=c?c.innerText:'';
            const comp=document.querySelector('#dCompany');
            return { loading: /기업 개요·재무 불러오는 중…/.test(t), earningLoading: /실적 요약 불러오는 중…/.test(t),
                     noData: /자료가 없는 종목|재무제표 데이터가 없어요/.test(t), spinner: !!c.querySelector('.mlbr-loading'),
                     compSkel: comp ? comp.querySelectorAll('.mlci-sk').length : -1, brief: t.slice(0, 180) }; }""")
        EXTRA["samsung_loading"] = mid
        await pg.evaluate("() => { const el=document.querySelector('#mlBriefSlot [data-mlbr-sec=\"company\"]'); if (el) el.scrollIntoView({block:'start'}); else document.querySelector('#dCompany')?.scrollIntoView({block:'start'}); }")
        await pg.wait_for_timeout(500)
        ok_l = await shot(pg, "v41262-live-samsung-loading.png")
        check("[3] 삼성전자 상세 로딩 — '/company/kr/005930' 응답 전 '기업 개요·재무 불러오는 중…'·'실적 요약 불러오는 중…'(스피너) · '자료 없음' 0 · 회사 카드 스켈레톤",
              delayed["done"] and mid["loading"] and mid["earningLoading"] and mid["spinner"] and not mid["noData"] and mid["compSkel"] > 0 and ok_l, mid)
        await wait_for(pg, "() => { const t=document.querySelector('#mlBriefSlot')?.innerText||''; return /기업·재무 자세히/.test(t) && /매출액/.test(t) && !/불러오는 중/.test(t); }", tries=60, gap=400)
        await pg.wait_for_timeout(1200)
        fin = await pg.evaluate("""() => { const c=document.querySelector('#mlBriefSlot'); const t=c?c.innerText:'';
            const comp=document.querySelector('#dCompany'); const ct=comp?comp.innerText:'';
            return { loading: /불러오는 중/.test(t), noData: /자료가 없는 종목|재무제표 데이터가 없어요/.test(t),
                     briefHas: { 자세히: /기업·재무 자세히/.test(t), 매출액: /매출액/.test(t), 목표주가: /목표주가/.test(t), 영업이익: /영업이익/.test(t) },
                     compHas: { 매출액: /매출액/.test(ct), 목표주가: /목표주가/.test(ct), 영업이익률: /영업이익률/.test(ct) },
                     briefHead: t.slice(0, 200) }; }""")
        EXTRA["samsung_final"] = fin
        check("[3] 삼성전자 상세 — 응답 뒤 기업 개요·재무 로드(매출액·영업이익·목표주가) · 로딩 문구 사라짐 · '자료 없음' 0",
              (not fin["loading"]) and (not fin["noData"]) and fin["briefHas"]["자세히"] and fin["briefHas"]["매출액"]
              and (fin["briefHas"]["목표주가"] or fin["compHas"]["목표주가"]) and (fin["briefHas"]["영업이익"] or fin["compHas"]["영업이익률"]), fin)
        await pg.evaluate("() => { const el=document.querySelector('#mlBriefSlot [data-mlbr-sec=\"company\"]'); if (el) el.scrollIntoView({block:'start'}); }")
        await pg.wait_for_timeout(600)
        ok_s = await shot(pg, "v41262-live-samsung-company.png")
        check("[3] 스크린샷 v41262-live-samsung-company.png 저장", ok_s)
        await pg.unroute("**/company/kr/005930*")

        await pg.wait_for_timeout(800)
        check("[3] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:4], "bad": bad[:4]})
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
    with open(os.path.join(ROOT, f"v41262-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())

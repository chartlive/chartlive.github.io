#!/usr/bin/env python3
"""v4.12.54b 핫픽스 검수 — v4.12.54 눈검수에서 나온 명백한 표시 버그 4건
 1) 섹터별 강도 탭: [🔥 테마 (N) | 🏭 업종 (M)] 두 번째 탭이 🔥 테마로 덮이던 버그 (modeBtns[1] → data-v="theme")
 2) 뉴스 캡처 TOP 10 배지 합계: 국내+해외+코인(+속보) === 실제 카드 수 (해외 번역 기사 중복 산입 제거)
 3) 모의투자 토스트: 모달 헤더(제목·닫기)를 덮지 않게 top:58px (전체화면 safe-area 보정)
 4) 리포트 한눈에 보기 요약 불릿: '(CFD) (선물추종·CFD 08:38 KST)' · '(야간) (야간선물 마감 06:00 KST)' 중복 괄호 정리

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41254b.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41254b.py --live
"""
import argparse, asyncio, base64, functools, http.server, json, os, re, socketserver, threading, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8996
SITE = "https://marketlive.kr"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL = [], []
T0 = time.time()
DUP_PAREN = re.compile(r"\(([^()]{1,12})\)\s*\(\1[^()]*\)")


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


def http_get(url, timeout=40):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41254b", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def http_json(url, timeout=40):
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


def save_data_url(url, name):
    if not url or "," not in url: return None
    p = os.path.join(OUT, name)
    with open(p, "wb") as f:
        f.write(base64.b64decode(url.split(",", 1)[1]))
    return p


def chips_sum_check(meta):
    """배지 문자열에서 국내/해외/코인/속보 숫자를 읽어 합계 === 카드 수 확인"""
    if not meta: return False, "no meta"
    chips = meta.get("chips") or []
    comp = next((c for c in chips if "국내" in c), "")
    nums = re.findall(r"(?:국내|해외|코인|속보)\s+(\d+)", comp)
    tot = sum(int(x) for x in nums)
    ok = bool(nums) and tot == meta.get("total") and tot == (meta.get("kr", 0) + meta.get("global", 0) + meta.get("coin", 0) + meta.get("brk", 0))
    return ok, {"comp": comp, "sum": tot, "total": meta.get("total"), "chips": chips}


# ──────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────
def static_checks():
    idx = read("index.html"); sw = read("sw.js")
    check("index.html v4.12.54b — 핫픽스 스크립트 4개 ?v=4.12.54b · verLine v4.12.54b",
          all(f'src="{f}?v=4.12.54b"' in idx for f in ("v480_widgets.js", "v483_report.js", "ml_paper_trade.js", "app.js"))
          and '<p class="fine dim" id="verLine">v4.12.54b</p>' in idx
          and not re.search(r'(v480_widgets|v483_report|ml_paper_trade|app)\.js\?v=4\.12\.54"', idx))
    check("sw.js ml-v4.12.54b · SHELL 4개 ?v=4.12.54b",
          "const VERSION = 'ml-v4.12.54b';" in sw and "'./app.js?v=4.12.54b'" in sw
          and "'./v480_widgets.js?v=4.12.54b'" in sw and "'./v483_report.js?v=4.12.54b'" in sw
          and "'./ml_paper_trade.js?v=4.12.54b'" in sw)
    app = read("app.js"); v4 = read("v480_widgets.js"); rpt = read("v483_report.js"); pt = read("ml_paper_trade.js"); wr = read("worker/index.js")
    check("버전 — app v4.12.54b · v480 4.12.54b · v483 4.12.54b · 모의투자 1.6.4 · 워커 v1.10.12 site 4.12.54b",
          "const VERSION = 'v4.12.54b';" in app and "const VERSION = '4.12.54b';" in v4
          and "var VERSION = '4.12.54b';" in rpt and "var VERSION = '1.6.4';" in pt
          and "v: '1.10.12', site: '4.12.54b'" in wr)
    # 1) 섹터 탭
    check("[1] 섹터 탭 — 테마 라벨은 data-v=\"theme\" 버튼만 갱신 · modeBtns[1] 덮어쓰기 제거 · 업종 라벨 동적(실제 개수)",
          "modeBtns[1].textContent" not in v4 and "b.getAttribute('data-v') === 'theme'" in v4
          and "ssModeIndN" in v4 and "indBtn.textContent = T('ssModeIndN', { n: d.total })" in v4
          and "thBtn.textContent = T('thModeTheme', { n: thTotal })" in v4)
    # 2) 뉴스 배지 합계
    check("[2] 뉴스 캡처 배지 — 카드 분류 칩과 같은 기준(catOf) 1건 1곳 · 해외 중복 산입 제거 · 영문기사 한글번역 라벨 분리",
          "const catOf = (r) => (CAP_NEWS_CHIP[r.x.cat] ? r.x.cat : 'kr');" in app
          and "const cnt = { kr: 0, global: 0, coin: 0, brk: 0 };" in app
          and "영문기사 한글번역" in app
          and "r.x.cat === 'global' || newsNeedKoTitle(r.title)" not in app
          and "chips.push({ t: comp.join(' · ') });" in app)
    # 3) 모의투자 토스트
    check("[3] 모의투자 토스트 — top:58px(헤더 아래) · 전체화면 safe-area 보정 · top:6px 제거",
          ".mlp-toast{position:absolute;left:50%;top:58px;" in pt
          and ".mlp-toast{position:absolute;left:50%;top:6px;" not in pt
          and ".mlp.mlp-fs .mlp-toast{top:calc(58px + env(safe-area-inset-top,0px));}" in pt)
    # 4) 리포트 중복 괄호
    check("[4] 리포트 중복 괄호 — flatSumParens 반복 괄호 규칙 추가 · normalizeReport 전역 적용(cfdKo→flatSumParens)",
          "var f = function (s) { return flatSumParens(cfdKo(s)); };" in rpt
          and r"\(([^()]{1,12})\)\s*\((\1[^()]*)\)" in rpt)
    check("[4] 워커 v1.10.12 — 야간선물 '(야간)' 중복 접미 제거 · rptSanFlattenParens 인접 괄호 정리",
          "withT(futLine, futTag)" in wr and "f.fut.night ? ' (야간)' : ''" not in wr
          and "바로 붙은 두 괄호 정리" in wr and rd_adj(wr))
    return True


def rd_adj(wr):
    return "(m, a, b) => ' (' + b + ')'" in wr and "선물추종" in wr.split("바로 붙은 두 괄호 정리")[1][:600]


# ──────────────────────────────────────────────
# 2) 공용 브라우저 시나리오
# ──────────────────────────────────────────────
SECTOR_JS = r"""() => {
  const el = document.querySelector('.w480-ss'); if (!el) return null;
  const t = Array.from(el.querySelectorAll('.w480-ss-mode [data-v]')).map(b => ({ v: b.getAttribute('data-v'), tx: b.textContent.trim(), on: b.classList.contains('on') }));
  return { tabs: t, thN: el.querySelectorAll('.w480-ss-th .w480-th-item').length, indHidden: el.querySelector('.w480-ss-ind').hidden, thHidden: el.querySelector('.w480-ss-th').hidden };
}"""


async def sector_scenario(pg, tag, shot=None, prefix="local"):
    await wait_for(pg, "() => !!document.querySelector('.w480-ss')", 60, 400)
    # 테마·업종 데이터가 둘 다 라벨에 반영될 때까지
    await wait_for(pg, r"""() => { const el = document.querySelector('.w480-ss'); if (!el) return false;
      const a = el.querySelector('.w480-ss-mode [data-v="theme"]'), b = el.querySelector('.w480-ss-mode [data-v="ind"]');
      return !!(a && b && /^\uD83D\uDD25 테마 \(\d+\)/.test(a.textContent.trim()) && /^\uD83C\uDFED 업종 \d+/.test(b.textContent.trim()) && el.querySelectorAll('.w480-ss-th .w480-th-item').length > 0); }""", 60, 400)
    s0 = await pg.evaluate(SECTOR_JS)
    tx = [x["tx"] for x in (s0 or {}).get("tabs", [])]
    ok_tabs = (len(tx) == 2 and tx[0].startswith("🔥 테마 (") and re.search(r"\(\d+\)", tx[0])
               and tx[1].startswith("🏭 업종 ") and "테마" not in tx[1] and re.search(r"\d+", tx[1]))
    check(f"{tag} 섹터 탭 라벨 — [🔥 테마 (N) | 🏭 업종 (M)] 분리 (두 번째 탭 🔥 테마 덮어쓰기 0)", ok_tabs, s0)
    # 테마 목록 기본 표시
    st = await pg.evaluate("""() => { const el = document.querySelector('.w480-ss'); if (!el) return null;
      return { on: el.querySelector('.w480-ss-mode .on')?.textContent.trim(), thHidden: el.querySelector('.w480-ss-th').hidden, indHidden: el.querySelector('.w480-ss-ind').hidden,
               rows: el.querySelectorAll('.w480-ss-th .w480-th-item').length }; }""")
    check(f"{tag} 기본 탭 = 🔥 테마 · 테마 목록 표시 · 업종 영역 숨김",
          bool(st) and st.get("on", "").startswith("🔥 테마") and not st.get("thHidden") and st.get("indHidden") and st.get("rows", 0) > 0, st)
    if shot:
        await pg.evaluate("() => { const el = document.querySelector('.w480-ss'); if (!el) return; el.style.scrollMarginTop = (window.innerWidth >= 760 ? 76 : 178) + 'px'; el.scrollIntoView({ block: 'start' }); }")
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=os.path.join(OUT, shot))
    # 업종 탭 클릭 → 업종 목록 정상 전환
    await pg.evaluate("() => document.querySelector('.w480-ss-mode [data-v=\"ind\"]').click()")
    await pg.wait_for_timeout(900)
    ind = await pg.evaluate("""() => { const el = document.querySelector('.w480-ss'); if (!el) return null;
      return { on: el.querySelector('.w480-ss-mode .on')?.textContent.trim(), thHidden: el.querySelector('.w480-ss-th').hidden, indHidden: el.querySelector('.w480-ss-ind').hidden,
               names: Array.from(el.querySelectorAll('.w480-ss-ind .w480-ss-nm b')).slice(0, 5).map(x => x.textContent),
               tx: Array.from(el.querySelectorAll('.w480-ss-mode [data-v]')).map(b => b.textContent.trim()) }; }""")
    ok_ind = (bool(ind) and ind.get("on", "").startswith("🏭 업종") and not ind.get("indHidden") and ind.get("thHidden")
              and len(ind.get("names", [])) > 0 and ind.get("tx", ["", ""])[0].startswith("🔥 테마 (") and ind.get("tx", ["", ""])[1].startswith("🏭 업종"))
    check(f"{tag} 업종 탭 클릭 → 업종 목록 전환 · 라벨 유지(🔥 테마 / 🏭 업종)", ok_ind, ind)
    # 다시 테마 탭 클릭 → 테마 목록 복귀
    await pg.evaluate("() => document.querySelector('.w480-ss-mode [data-v=\"theme\"]').click()")
    await pg.wait_for_timeout(700)
    th = await pg.evaluate("""() => { const el = document.querySelector('.w480-ss');
      return { on: el.querySelector('.w480-ss-mode .on')?.textContent.trim(), thHidden: el.querySelector('.w480-ss-th').hidden, indHidden: el.querySelector('.w480-ss-ind').hidden }; }""")
    check(f"{tag} 테마 탭 재클릭 → 테마 목록 복귀",
          bool(th) and th.get("on", "").startswith("🔥 테마") and not th.get("thHidden") and th.get("indHidden"), th)
    return s0


NEWS_JS = """async () => {
  const r = await capNewsImage();
  if (!r) return null;
  return { url: r.cv.toDataURL('image/png'), w: r.cv.width, h: r.cv.height, name: r.name, meta: r.meta };
}"""


async def news_scenario(pg, tag, shot):
    await wait_for(pg, "() => (typeof NEWS !== 'undefined' && NEWS.items && NEWS.items.length > 0)", 70, 500)
    r = await wait_for(pg, "() => (typeof NEWS !== 'undefined' && NEWS.items && NEWS.items.length > 0)", 20, 300)
    res = await pg.evaluate(NEWS_JS)
    if not res:
        check(f"{tag} 뉴스 캡처 TOP 10 — capNewsImage 반환", False, "null")
        return None
    path = save_data_url(res.get("url"), shot)
    meta = res.get("meta") or {}
    sum_ok, det = chips_sum_check(meta)
    check(f"{tag} 뉴스 캡처 배지 합계 — 국내+해외+코인(+속보) === 카드 수", sum_ok, det)
    check(f"{tag} 뉴스 캡처 TOP 10 — 카드 10건 · 해외 중복 0 (해외+코인 ≤ 전체) · 크기 1050×≥980",
          meta.get("total") == 10 and res.get("w") == 1050 and res.get("h", 0) >= 980 and meta.get("global", 0) + meta.get("coin", 0) <= 10 and meta.get("kr", 0) + meta.get("global", 0) + meta.get("coin", 0) == 10,
          {"total": meta.get("total"), "kr": meta.get("kr"), "global": meta.get("global"), "coin": meta.get("coin"), "tr": meta.get("tr"), "w": res.get("w"), "h": res.get("h"), "png": bool(path)})
    # 카드 분류 칩과 독립 재집계 대조
    indep = await pg.evaluate("""() => { const rows = capNewsPick(); const c = { kr: 0, global: 0, coin: 0, brk: 0 };
      rows.forEach(r => { const k = (r.x.cat === 'global' || r.x.cat === 'coin' || r.x.cat === 'brk') ? r.x.cat : 'kr'; c[k]++; }); return { n: rows.length, c }; }""")
    check(f"{tag} 뉴스 배지 독립 재집계 일치",
          bool(indep) and indep["n"] == meta.get("total") and indep["c"].get("kr") == meta.get("kr") and indep["c"].get("global") == meta.get("global") and indep["c"].get("coin") == meta.get("coin"),
          indep)
    return meta


REPORT_JS = """() => {
  const lis = Array.from(document.querySelectorAll('.w483-dbul li')).map(x => x.textContent.trim());
  const full = document.querySelector('#reportBody') ? document.querySelector('#reportBody').textContent : '';
  const sum = (window.__mlRep && window.__mlRep.summary) || [];
  return { lis, fullLen: full.length, dash: !!document.querySelector('.w483-dash'), summary: sum };
}"""


async def report_scenario(pg, tag, shot=None, prefix="local"):
    await wait_for(pg, "() => !!(window.ML_V483 && ML_V483.open)", 60, 400)
    await pg.evaluate("() => { try { ML_V483.open('pre'); } catch(e) {} }")
    await pg.wait_for_timeout(3200)
    rp = await pg.evaluate(REPORT_JS)
    lis = (rp or {}).get("lis") or []
    joined = "\n".join(lis)
    bad = [s for s in lis if DUP_PAREN.search(s) or "(CFD) (선물추종" in s or "(야간) (" in s]
    check(f"{tag} 리포트 한눈에 보기 — 요약 불릿 중복 괄호 0건 · 대시보드 렌더",
          bool(rp and rp.get("dash")) and len(lis) > 0 and not bad, {"n": len(lis), "bad": bad[:2], "sample": lis[:3]})
    check(f"{tag} 리포트 요약 — 선물추종 (CFD · HH:MM KST) 평탄화 · 코스피200 야간선물 중복 '(야간)' 제거",
          "선물추종 (CFD" in joined and "(야간) (" not in joined and "(CFD) (선물추종" not in joined, lis[:4])
    if shot:
        await pg.screenshot(path=os.path.join(OUT, shot))
    return lis


PAPER_JS = """async () => {
  const T = MLPaperTrade._test;
  const q = T.quotes();
  const setQ = (px) => { q.btc = { p: px, pc: 0, real: true, ts: Date.now(), prev: px, src: 'test' }; };
  const txt = (id) => { const e = document.getElementById(id); return e ? e.textContent.trim() : null; };
  await document.querySelector('#mlpModal [data-mlp-tab="coin"]').click();
  setQ(100000000);
  document.querySelector('[data-mlp-lev="10"]').click();
  document.querySelector('[data-mlp-weights="coin"] [data-mlp-weight="100"]').click();
  setQ(100000000);
  document.querySelector('#mlpCoinLong').click();
  setQ(100000000);
  document.querySelector('[data-mlp-lev="20"]').click();
  setQ(100000000);
  await new Promise(r => setTimeout(r, 150));
  /* 가격 급락 주입 → 교차 풀 소진 → [교차 강제청산] 2줄 토스트 */
  T.simulatePrice('btc', 50000000);
  await new Promise(r => setTimeout(r, 150));
  const t = document.getElementById('mlpToast');
  const h = document.querySelector('#mlpModal .mlp-hd');
  const tr = t.getBoundingClientRect(), hr = h.getBoundingClientRect();
  return { on: t.classList.contains('on'), msg: t.textContent.trim(), toast: { top: tr.top, bottom: tr.bottom, h: tr.height }, head: { top: hr.top, bottom: hr.bottom }, overlap: !(tr.top >= hr.bottom), csTop: getComputedStyle(t).top };
}"""


async def paper_scenario(pg, tag, shot):
    await wait_for(pg, "() => !!(window.MLPaperTrade && MLPaperTrade.open)", 60, 400)
    await pg.evaluate("() => { try { MLPaperTrade.open(); } catch(e) {} }")
    await wait_for(pg, "() => !!(window.MLPaperTrade && MLPaperTrade.isOpen())", 20, 150)
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => { try { MLPaperTrade.resetAll(); } catch(e) {} }")
    await pg.wait_for_timeout(300)
    r = await pg.evaluate(PAPER_JS)
    await pg.wait_for_timeout(120)
    if shot:
        await pg.screenshot(path=os.path.join(OUT, shot))
    check(f"{tag} 모의투자 토스트 — [교차 강제청산] 2줄 토스트 표시 · 모달 헤더와 겹침 0 (top ≥ header.bottom)",
          bool(r and r.get("on") and "교차 강제청산" in (r.get("msg") or "") and not r.get("overlap") and r.get("toast", {}).get("top", 0) >= r.get("head", {}).get("bottom", 0) - 0.5),
          r)
    return r


async def make_ctx(b, w, h, dsf=1):
    return await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf, user_agent=UA_M)


def attach_errs(pg):
    errs, bad4 = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:180]))
    # 4xx는 자사 응답만 센다 — 업비트·바이낸스 등 외부 API 의 429(유량 제한)는 이번 변경과 무관
    def _on_resp(r):
        if r.status >= 400 and ("marketlive.kr" in r.url or "chartlive-proxy" in r.url or "127.0.0.1" in r.url or "github.io" in r.url):
            bad4.append((r.status, r.url[:110]))
    pg.on("response", _on_resp)
    return errs, bad4


# ──────────────────────────────────────────────
# 3) 로컬 브라우저
# ──────────────────────────────────────────────
async def local_browser():
    serve(ROOT)
    base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h, tag in [(390, 844, "로컬390"), (1440, 900, "로컬1440")]:
            ctx = await make_ctx(b, w, h, 2 if w == 390 else 1)
            pg = await ctx.new_page(); errs, bad4 = attach_errs(pg)
            await pg.goto(base, wait_until="domcontentloaded", timeout=60000)
            await wait_for(pg, "() => !!window.ML", 50, 400)
            await pg.wait_for_timeout(1800)
            await sector_scenario(pg, f"{tag}px", shot=("v41254b-local-sector-tabs.png" if w == 390 else None))
            check(f"{tag} JS 예외 0", not errs, errs[:3])
            check(f"{tag} 4xx 0", not bad4, bad4[:4])
            await ctx.close()

        # 뉴스 캡처 + 리포트 요약 (390)
        ctx = await make_ctx(b, 390, 844, 2)
        pg = await ctx.new_page(); errs, _ = attach_errs(pg)
        await pg.goto(base, wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.ML_V483 && window.MLPaperTrade && typeof capNewsImage === 'function')", 60, 400)
        await pg.wait_for_timeout(1500)
        meta = await news_scenario(pg, "로컬390", "v41254b-local-cap-news-10.png")
        check("로컬390 뉴스 캡처 번역 라벨 — 영문기사 한글번역 분리 · 해외/코인 중복 산입 0",
              bool(meta) and meta.get("tr", 0) >= 0 and any("영문기사 한글번역" in c for c in (meta.get("chips") or [])) == (meta.get("tr", 0) > 0), meta)
        await pg.evaluate("() => { try { if (window.ML_V483 && ML_V483.close) ML_V483.close(); } catch(e){} }")
        await pg.wait_for_timeout(400)
        await report_scenario(pg, "로컬390", "v41254b-local-report-summary.png")
        check("로컬390 뉴스·리포트 JS 예외 0", not errs, errs[:3])
        await ctx.close()

        # 모의투자 토스트 (390)
        ctx = await make_ctx(b, 390, 844, 2)
        pg = await ctx.new_page(); errs, _ = attach_errs(pg)
        await pg.goto(base, wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.MLPaperTrade && MLPaperTrade.open)", 60, 400)
        await pg.wait_for_timeout(1200)
        await paper_scenario(pg, "로컬390", "v41254b-local-paper-toast.png")
        check("로컬390 모의투자 JS 예외 0", not errs, errs[:3])
        await ctx.close()
        await b.close()


# ──────────────────────────────────────────────
# 4) 라이브 검증 (--live)
# ──────────────────────────────────────────────
async def live_checks():
    st, health = http_json(WORKER + "/health")
    check("라이브 /health 워커 v1.10.12 · site 4.12.54b",
          st == 200 and isinstance(health, dict) and health.get("v") == "1.10.12" and health.get("site") == "4.12.54b",
          {k: health.get(k) for k in ("v", "site")} if isinstance(health, dict) else health)
    st, idx = http_get(SITE + "/?nocache=" + str(int(time.time())))
    check("라이브 index.html — ?v=4.12.54b 스크립트 4개 · verLine v4.12.54b",
          st == 200 and all(f'src="{f}?v=4.12.54b"' in idx for f in ("v480_widgets.js", "v483_report.js", "ml_paper_trade.js", "app.js"))
          and 'id="verLine">v4.12.54b<' in idx)
    st, sw = http_get(SITE + "/sw.js?nocache=" + str(int(time.time())))
    check("라이브 sw.js — ml-v4.12.54b · SHELL ?v=4.12.54b", st == 200 and "ml-v4.12.54b" in sw and "./app.js?v=4.12.54b" in sw)
    st, _ = http_get(SITE + "/v480_widgets.js?v=4.12.54b")
    st2, _ = http_get(SITE + "/v483_report.js?v=4.12.54b")
    st3, _ = http_get(SITE + "/ml_paper_trade.js?v=4.12.54b")
    check("라이브 변경 스크립트 3종 200 (v480·v483·ml_paper_trade ?v=4.12.54b)", st == 200 and st2 == 200 and st3 == 200, (st, st2, st3))
    st, rep = http_json(WORKER + "/report/daily?type=pre")
    rep0 = (rep or {}).get("report") or {}
    check("라이브 워커 리포트 응답 200 · 요약 존재", st == 200 and bool(rep0.get("summary")), len(rep0.get("summary") or []))

    async with async_playwright() as p:
        b = await p.chromium.launch()
        # 390 모바일: 섹터 탭 + 뉴스 캡처 + 리포트 요약 + 모의투자 토스트
        ctx = await make_ctx(b, 390, 844, 2)
        pg = await ctx.new_page(); errs, bad4 = attach_errs(pg)
        await pg.goto(SITE + "/", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!window.ML", 60, 400)
        await pg.wait_for_timeout(2500)
        await sector_scenario(pg, "라이브390", shot="v41254b-live-sector-tabs.png")
        check("라이브390 JS 예외 0 (홈)", not errs, errs[:3])
        meta = await news_scenario(pg, "라이브390", "v41254b-live-cap-news-10.png")
        check("라이브390 뉴스 캡처 번역 라벨 — 영문기사 한글번역 분리(해외 분류와 별개)",
              bool(meta) and (any("영문기사 한글번역" in c for c in (meta.get("chips") or [])) == (meta.get("tr", 0) > 0)), meta)
        await pg.wait_for_timeout(300)
        await report_scenario(pg, "라이브390", None)
        await pg.evaluate("() => { try { if (window.ML_V483 && ML_V483.close) ML_V483.close(); } catch(e){} }")
        check("라이브390 4xx 0", not bad4, bad4[:4])
        await ctx.close()

        # 1440 PC: 리포트 요약 스크린샷 + 섹터 카드(PC)
        ctx = await make_ctx(b, 1440, 900, 1)
        pg = await ctx.new_page(); errs2, _ = attach_errs(pg)
        await pg.goto(SITE + "/", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.ML_V483 && ML_V483.open)", 60, 400)
        await pg.wait_for_timeout(2500)
        await sector_scenario(pg, "라이브1440", shot="v41254b-live-sector-tabs-pc.png")
        await report_scenario(pg, "라이브1440", "v41254b-live-report-summary-pc.png")
        check("라이브1440 JS 예외 0", not errs2, errs2[:3])
        await ctx.close()

        # 390 모바일: 모의투자 토스트
        ctx = await make_ctx(b, 390, 844, 2)
        pg = await ctx.new_page(); errs3, _ = attach_errs(pg)
        await pg.goto(SITE + "/", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.MLPaperTrade && MLPaperTrade.open)", 60, 400)
        await pg.wait_for_timeout(1500)
        await paper_scenario(pg, "라이브390", "v41254b-live-paper-toast.png")
        check("라이브390 모의투자 JS 예외 0", not errs3, errs3[:3])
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
    print(f"\n=== v4.12.54b 검수: PASS {len(PASS)} · FAIL {len(FAIL)} · {time.time() - T0:.0f}s ===")
    if FAIL:
        print("실패 항목:")
        for f in FAIL: print("  -", f)


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""v4.12.61 검수 — 🧹 목록 '왜 움직였나' pill 제거 + 루나 소파 TV·침대 클리핑 교정 + 미국 지수선물 Ostium 실시간 라벨 + 홈 AI 추천칩 '🌙 오늘 야간선물 어때?'

 1) 정적
    · index.html ?v=4.12.61 전면 · verLine v4.12.61 · luna_routine.js?v=4.12.61 이 v480_widgets.js 앞
    · sw.js ml-v4.12.61 · SHELL ?v=4.12.61 · 체인지로그 v4.12.61
    · app.js VERSION v4.12.61 · 목록 .mlwm-rowslot 제거 · mlWhyAfterList/Soon no-op
    · cfdOstium/cfdSrcTxt/marketState — 실시간 · Ostium / 인베스팅 CFD · applyInvestingItems source·realtime 보존 · VIX '실시간'
    · ml_why_moved.js v1.0.1 — decorate no-op(0) · renderCard/openTimeline/pillHtml 유지
    · luna_routine.js v1.0.1 — tv base 0.50 · bed base 0.94 · HEAD_Y.tv 2.03 · work_luna_life 사본 동일
    · v480_widgets.js VERSION/ASSET_V/NOTICE_LATEST 4.12.61 · aiQ4 '🌙 오늘 야간선물 어때?' · '한강 물 온도' 0 · AI 컨텍스트 Ostium
    · i18n-data 새 라벨 4개국어 · esf/nqf/ymf desc 인베스팅 문구 제거(rtyf 유지) · 패치노트 v4.12.61(중첩 4개국어 · 금지어 0)
    · 워커 worker/index.js v1.10.15 / site 4.12.59 유지 · ml_xmas 리본 문구 그대로 · ml_rt_client 변경 없음
 2) Cloudflare 라우트 — 58 = no-script 57 + marketlive.kr/* 1 (새 JS 파일 없음 → 기존 그대로)
 3) 라이브(https://marketlive.kr)
    · index.html ?v=4.12.61 · luna_routine.js 200 · sw.js ml-v4.12.61 · SSE mode sse · CF req/min <= 4 · 리본 유지
    · 홈 AI 추천칩 — '한강 물' 0 · '🌙 오늘 야간선물 어때?' 있음
    · 시장(관심·선물·주식) 목록 — .mlwm-rowslot 0 · .mlwm-pill 0 (틱 뒤에도 0)
    · 미국 지수선물 esf/nqf/ymf = '실시간 · Ostium' (source ostium · realtime) · rtyf = '인베스팅 CFD' · 390px 넘침 0
    · esf 상세 — d-sub 'Ostium 실시간 오라클 · CFD 기준' · 기준 행 · 넘침 0
    · 삼성전자 상세 — '왜 움직였나' 카드(.mlwm-pill) 정상 렌더
    · 트레이딩룸 3D — tv 포즈(op 1 · headY 2.03 · 링 숨김) · bed 포즈(op 1 · headY 1.25 · 링 숨김)
    · JS 예외 0 · 자사 4xx 0
    · 스크린샷: v41261-live-list-clean.png · v41261-live-detail-why.png · v41261-live-luna-pose-tv.png
              · v41261-live-luna-pose-bed.png · v41261-live-us-ostium.png · v41261-live-home-chips.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41261.py            # 정적 + CF 라우트
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41261.py --live   # 라이브
"""
import argparse, asyncio, json, math, os, re, time, urllib.request, urllib.error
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
    req = urllib.request.Request(url, headers=headers or {"user-agent": "ml-verify-v41261", "cache-control": "no-cache"})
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
    v4 = read("v480_widgets.js"); rt = read("luna_routine.js"); wh = read("ml_why_moved.js")
    i18n = read("i18n-data.js"); wk = read("worker/index.js"); xm = read("ml_xmas.js"); rtc = read("ml_rt_client.js")

    check("[1] index.html v4.12.61 — ?v=4.12.61 전면 · verLine v4.12.61 · 4.12.60 잔존 0",
          "?v=4.12.60" not in idx and 'id="verLine">v4.12.61<' in idx and "app.js?v=4.12.61" in idx
          and 'verLine">v4.12.60' not in idx and idx.count("?v=4.12.61") >= 40)
    check("[1] index.html — luna_routine.js?v=4.12.61 이 v480_widgets.js?v=4.12.61 바로 앞 · VIX 힌트 갱신",
          '<script src="luna_routine.js?v=4.12.61"></script>' in idx
          and idx.index("luna_routine.js?v=4.12.61") < idx.index("v480_widgets.js?v=4.12.61")
          and "VIX는 CBOE·CNBC 기준이에요(미국 정규장 중엔 실시간, 마감 중엔 전일 종가)" in idx)
    check("[1] sw.js ml-v4.12.61 · SHELL ?v=4.12.61 (luna_routine·app·ml_why_moved·v480) · 체인지로그 v4.12.61",
          "const VERSION = 'ml-v4.12.61'" in sw and all(x in sw for x in
              ("./luna_routine.js?v=4.12.61", "./app.js?v=4.12.61", "./ml_why_moved.js?v=4.12.61",
               "./v480_widgets.js?v=4.12.61", "./assets/luna-pose-tv.webp?v=4.12.61", "./assets/luna-pose-bed.webp?v=4.12.61"))
          and " * v4.12.61:" in sw and "?v=4.12.60" not in sw)
    check("[1] app.js VERSION v4.12.61 · 목록 .mlwm-rowslot 0 · mlWhyAfterList/mlWhyDecorateSoon no-op(decorate 호출 0)",
          "const VERSION = 'v4.12.61';" in app and "mlwm-rowslot" not in app
          and app.count("MLWhyMoved.decorate") == 0
          and "function mlWhyAfterList() { /* 목록 장식 없음" in app)
    check("[1] app.js — Ostium 라벨(cfdOstium · CFD_OST_TXT · marketState '실시간 · Ostium'/'인베스팅 CFD' · VIX 실시간)",
          "function cfdOstium(q) { return !!(q && (q.source === 'ostium' || q.src === 'Ostium')); }" in app
          and "const CFD_OST_TXT = () => (window.ML ? ML.t('Ostium 실시간 오라클 · CFD 기준') : 'Ostium 실시간 오라클 · CFD 기준');" in app
          and "return cfdOstium(q) ? { on:true, label:'실시간 · Ostium', cls:'open' } : { on:true, label:'인베스팅 CFD', cls:'open' };" in app
          and "if (cfdOstium(q)) return `${CFD_OST_TXT()} · ${ts ? hmsKst(ts) : '–'}`;" in app
          and "src: isOst ? 'Ostium' : '인베스팅', source: srcRaw, realtime: !!d.realtime," in app
          and "${q && q.live ? '실시간 · ' : ''}CBOE·CNBC · 0~40 구간" in app)
    check("[1] app.js — 상세 기준 행·안내문·공유 카드도 Ostium 구분",
          "add('기준', cfdOstium(q) ? CFD_OST_TXT() : CFD_TXT());" in app
          and "미국 지수 선물추종 (CFD) 시세는 Ostium 실시간 오라클(현물지수 기반 CFD) 기준이고" in app
          and "if (cfdOstium(q)) return '실시간 · Ostium CFD' + (marketState(it).on ? '' : ' · 마감');" in app)
    check("[1] ml_why_moved.js v1.0.1 — decorate no-op(0) · renderCard/openTimeline/pillHtml 유지 · rowslot 생성 코드 0",
          "var VERSION = '1.0.1';" in wh and "function decorate(rootEl, ctxOrFn) {\n    return 0;\n  }" in wh
          and "mlwm-rowslot" not in wh and "function renderCard(" in wh and "function openTimeline(" in wh
          and "function pillHtml(" in wh and "decorate: decorate," in wh)
    check("[1] luna_routine.js v1.0.1 — tv base 0.50 · bed base 0.94 · HEAD_Y.tv 2.03 · SPOTS 좌표 유지",
          "var VERSION = '1.0.1';" in rt
          and "tv:     { file: 'assets/luna-pose-tv.webp',       w: 659,  h: 760,  planeH: 1.704, planeW: 1.478,  footGap: 0,        base: 0.50 }," in rt
          and "bed:    { file: 'assets/luna-pose-bed.webp',      w: 1000, h: 430,  planeH: 1.162, planeW: 2.703,  flat: true, base: 0.94 }," in rt
          and "tv: 2.03, bed: 1.25 };" in rt
          and "tv:     { x: 6.17,  z: 3.62," in rt and "bed:    { x: -6.25, z: -1.35," in rt)
    try:
        wl = os.path.join(os.path.dirname(ROOT), "..", "..", "work_luna_life", "luna_routine.js")
        wl2 = "/workspace/work_luna_life/luna_routine.js"
        pth = wl2 if os.path.exists(wl2) else os.path.abspath(wl)
        same = os.path.exists(pth) and open(pth, encoding="utf-8").read() == rt
        check("[1] work_luna_life/luna_routine.js 사본이 사이트본과 완전히 동일(회귀 방지)", same, pth)
    except Exception as e:
        check("[1] work_luna_life 사본 비교", False, str(e)[:120])
    check("[1] v480_widgets.js — VERSION/ASSET_V/NOTICE_LATEST 4.12.61 · aiQ4 '🌙 오늘 야간선물 어때?' · '한강 물 온도' 0",
          "const VERSION = '4.12.61';" in v4 and "const ASSET_V = '4.12.61';" in v4 and "const NOTICE_LATEST = '4.12.61';" in v4
          and "aiQ4: ['🌙 오늘 야간선물 어때?', '🌙 Night futures today?', '🌙 今夜夜盘期货如何？', '🌙 今夜の夜間先物は？']," in v4
          and "한강 물 온도" not in v4 and "한강 물 온도" not in app)
    check("[1] v480_widgets.js — AI 컨텍스트 Ostium 구분(q.source === 'ostium')",
          "const isOst = q.source === 'ostium';" in v4
          and "px['출처'] = isOst ? 'Ostium 실시간 오라클' : '인베스팅닷컴 선물추종 (CFD)';" in v4
          and "px['기준'] = (isOst ? 'Ostium 실시간 오라클 · CFD 기준' : '인베스팅닷컴 선물추종 (CFD)') + (hms ? ' · ' + hms : '');" in v4)
    check("[1] i18n-data.js — 새 라벨 4개국어(실시간 · Ostium · 인베스팅 CFD · Ostium 실시간 오라클 · CFD 기준 · 안내문 · 힌트) · esf/nqf/ymf desc 인베스팅 제거(rtyf 유지)",
          "['실시간 · Ostium', 'Live · Ostium', '实时 · Ostium', 'リアルタイム · Ostium']," in i18n
          and "['인베스팅 CFD', 'Investing CFD', 'Investing CFD', 'Investing CFD']," in i18n
          and "['Ostium 실시간 오라클 · CFD 기준', 'Ostium live oracle · CFD basis'," in i18n
          and "미국 지수 선물추종 (CFD) 시세는 Ostium 실시간 오라클(현물지수 기반 CFD) 기준이고" in i18n
          and "['esf', 'S&P500 선물추종 (US 500·CFD) · 실시간 선물추종 (CFD) 호가" in i18n
          and "['nqf', '나스닥100 선물추종 (US TECH 100·CFD) · 실시간 선물추종 (CFD) 호가" in i18n
          and "['ymf', '다우 선물추종 (US 30·CFD) · 실시간 선물추종 (CFD) 호가" in i18n
          and "['rtyf', '러셀2000 선물추종 (US 2000·CFD) · 인베스팅닷컴 실시간 선물추종 (CFD) 호가" in i18n
          and "크립토 공포·탐욕은 alternative.me, VIX는 CBOE·CNBC 기준이에요(미국 정규장 중엔 실시간" in i18n)
    seg = v4[v4.index('{"ver": "v4.12.61"'):v4.index('{"ver": "v4.12.60"')]
    check("[1] 패치노트 v4.12.61 — 4개국어 중첩 it 배열 · 금지어('2초'·개통·검수·워커·Cloudflare·대니·오라클) 0 · v4.12.60 유지",
          '{"ver": "v4.12.61"' in v4 and v4.index('{"ver": "v4.12.61"') < v4.index('{"ver": "v4.12.60"')
          and '"it": [[' in seg and seg.count('", "') >= 3
          and all(b not in seg for b in BANNED)
          and '{"ver": "v4.12.60"' in v4)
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
SPOT_APPROACH = {"tv": (5.85, 5.10), "bed": (-4.35, -1.20)}
QA_CAM = {
    "tv": {"tx": 6.17, "ty": 1.05, "tz": 3.62, "az": 3.35, "el": 0.46, "dist": 5.4, "fov": 42},
    "bed": {"tx": -6.05, "ty": 0.85, "tz": -1.30, "az": 0.85, "el": 0.40, "dist": 5.2, "fov": 42},
}
LINES = {
    "tv": ["아 또 나스닥 얘기뿐이네 ㅎ", "TV 켜놨는데 사실 멍 때리는 중", "치킨 시킬까 라면 끓일까 최대 고민", "넷플 틀려다가 차트 틀어 버림..."],
    "bed": ["라면 먹을까... 계좌 보니까 계란도 사치네", "침대 밖은 위험해. 특히 20배...", "아 좀만 더 누워 있을래~ 장 끝나면 일어남", "오늘도 버텼다, 나 자신 칭찬해"],
}


def cam_expect(c):
    ce = math.cos(c["el"])
    return [c["tx"] + math.sin(c["az"]) * ce * c["dist"], c["ty"] + math.sin(c["el"]) * c["dist"], c["tz"] + math.cos(c["az"]) * ce * c["dist"]]


async def enter_trading(pg):
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => { const b=document.querySelector('[data-hub3d=\\\"trading\\\"]'); if (b) b.click(); else if (window.__ML_SPACES) window.__ML_SPACES.switchTo('trading'); }")
    await wait_for(pg, "() => !!window.__ML_SPACES", tries=40, gap=300)
    await pg.wait_for_function("() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState(); return !!(s && s.ready && s.three); }", timeout=70000)
    await pg.wait_for_timeout(800)


async def wait_pose(pg, act, tries=140, gap=300):
    return await wait_for(pg, "() => { const t=window.__ML_TRADING3D; const s=t && t.lunaRoutine(); return s && s.want==='%s' && s.mode==='action' && s.op['%s'] >= 0.9 ? s : null; }" % (act, act), tries=tries, gap=gap)


SET_CAM_JS = """(c) => new Promise((resolve) => {
  const e = c._e || [0, 0, 0];
  const t0 = performance.now();
  const chk = () => {
    let v = -1;
    try {
      const t = window.__ML_TRADING3D; const g = t && t.getState();
      const o = document.querySelector('.w480-sp-pane.on .w480-gl-lost');
      const lost = !!(o && !o.hidden);
      if (g && g.ready && g.three && !lost && g.cam && g.cam.pos) {
        const p = g.cam.pos;
        v = (Math.abs(p[0] - e[0]) < 0.12 && Math.abs(p[1] - e[1]) < 0.12 && Math.abs(p[2] - e[2]) < 0.12) ? 1 : 0;
      }
    } catch (_) {}
    if (v === 1) return resolve(1);
    if (performance.now() - t0 > 30000) return resolve(0);
    if (v === -1) { try { window.__ML_TRADING3D.qa(c); } catch (_) {} }   /* 뷰 재부팅으로 qaCam 이 초기화되면 다시 건다 */
    setTimeout(chk, 150);
  };
  try { window.__ML_TRADING3D.qa(c); } catch (_) {}
  chk();
})"""


async def set_cam(pg, c):
    cc = dict(c)
    cc["_e"] = [round(x, 3) for x in cam_expect(c)]
    try:
        okv = await pg.evaluate(SET_CAM_JS, cc)
    except Exception:
        okv = 0
    await pg.wait_for_timeout(300)
    return bool(okv)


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


LIST_JS = """() => { const rows=[...document.querySelectorAll('#list .row')];
  return { n: rows.length, rowslot: document.querySelectorAll('#list .mlwm-rowslot').length,
           pills: document.querySelectorAll('#list .mlwm-pill').length,
           slots: document.querySelectorAll('.mlwm-rowslot').length }; }"""

US_JS = """() => ['esf','nqf','ymf','rtyf'].map(id => { const r=document.querySelector('#list .row[data-id="'+id+'"]'); if(!r) return {id, miss:true};
    const q=window.__ml.quotes[id]||{}; const meta=r.querySelector('.r-meta'); const st=r.querySelector('.r-state');
    return { id, meta: meta?meta.innerText.replace(/\\n/g,' | '):'', st: st?st.innerText:'', stCls: st?st.className:'',
             clip: meta ? (meta.scrollWidth > meta.clientWidth + 1) : null,
             q: { p:q.p, src:q.src, source:q.source, realtime:q.realtime, ts:q.ts } }; })"""


async def live_checks():
    ist, ihtml = http_get(SITE + "/index.html", timeout=40)
    check("[3] index.html 라이브 — ?v=4.12.61 · verLine v4.12.61 · luna_routine.js?v=4.12.61 (v480 앞) · 4.12.60 0",
          ist == 200 and "?v=4.12.61" in ihtml and 'id="verLine">v4.12.61<' in ihtml
          and ihtml.index("luna_routine.js?v=4.12.61") < ihtml.index("v480_widgets.js?v=4.12.61")
          and 'verLine">v4.12.60' not in ihtml and "?v=4.12.60" not in ihtml, {"st": ist})
    sts = {}
    for f in ("luna_routine.js?v=4.12.61", "ml_why_moved.js?v=4.12.61", "app.js?v=4.12.61", "v480_widgets.js?v=4.12.61"):
        sts[f] = http_get(SITE + "/" + f, timeout=30)[0]
    check("[3] luna_routine.js·ml_why_moved.js·app.js·v480_widgets.js (?v=4.12.61) 라이브 200", all(v == 200 for v in sts.values()), sts)
    stw, swl = http_get(SITE + "/sw.js?cb=" + str(int(time.time())), timeout=30)
    check("[3] 라이브 sw.js(캐시버스트) ml-v4.12.61 · SHELL ./luna_routine.js?v=4.12.61",
          stw == 200 and "const VERSION = 'ml-v4.12.61'" in swl and "./luna_routine.js?v=4.12.61" in swl)

    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page()
        errs, bad, cf = [], [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-70:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        cf_counter(pg, cf, lambda u: "chartlive-proxy.chartlive.workers.dev" in u)
        await pg.goto(SITE + "/index.html?cb=v41261-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg, "() => !!(window.__ml && window.ML_RT && window.ML_V480 && window.ML_LUNA_ROUTINE && window.MLWhyMoved && window.MLPortfolio)", tries=90, gap=400)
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

        # 홈 AI 추천칩 — '한강 물' 0 · '🌙 오늘 야간선물 어때?' 있음
        chips = await pg.evaluate("() => [...document.querySelectorAll('.w480-chip')].map(c => c.textContent)")
        has_han = await pg.evaluate("() => document.body.innerText.includes('한강 물 온')")
        check("[3] 홈 AI 추천칩 — '한강 물' 0 · '🌙 오늘 야간선물 어때?' 포함 · 13칩",
              (not has_han) and "🌙 오늘 야간선물 어때?" in chips and len(chips) == 13, {"n": len(chips), "chips": chips[:5]})
        await pg.evaluate("() => { const c=[...document.querySelectorAll('.w480-chip')][3]; if (c) c.scrollIntoView({block:'nearest', inline:'center'}); }")
        await pg.wait_for_timeout(600)
        await shot(pg, "v41261-live-home-chips.png")

        # 시장 탭 — 관심 / 선물 / 주식: 목록 pill 0
        await pg.evaluate("() => setNav('market')")
        await pg.wait_for_timeout(1500)
        w1 = await pg.evaluate(LIST_JS)
        await pg.evaluate("() => { document.querySelector('[data-tab=\"fut\"]')?.click(); }")
        await pg.wait_for_timeout(2500)
        f1 = await pg.evaluate(LIST_JS)
        await pg.wait_for_timeout(5000)   # 라이브 틱 뒤에도 0
        f2 = await pg.evaluate(LIST_JS)
        us = await pg.evaluate(US_JS)
        EXTRA["us_rows"] = us
        check("[3] 목록 깔끔 — 관심·선물 탭 .mlwm-rowslot 0 · .mlwm-pill 0 (틱 5초 뒤에도 0) · 행 수 유지",
              w1["rowslot"] == 0 and w1["pills"] == 0 and w1["slots"] == 0 and w1["n"] >= 10
              and f1["rowslot"] == 0 and f1["pills"] == 0 and f2["rowslot"] == 0 and f2["pills"] == 0 and f2["n"] == f1["n"],
              {"watch": w1, "fut": f1, "fut_tick": f2})
        # 미국 지수선물 — 실시간 · Ostium / US 2000 인베스팅 CFD
        byid = {x["id"]: x for x in us}
        ost_ok = all(byid[i].get("st") == "실시간 · Ostium" and byid[i]["q"].get("source") == "ostium" and byid[i]["q"].get("realtime") is True
                     and byid[i]["q"].get("src") == "Ostium" for i in ("esf", "nqf", "ymf"))
        rty = byid.get("rtyf", {})
        check("[3] 미국 지수선물 — us500·ustech100·us30 '실시간 · Ostium'(source ostium · realtime · src Ostium) · us2000 '인베스팅 CFD' · 넘침 0",
              ost_ok and rty.get("st") == "인베스팅 CFD" and rty["q"].get("source") in ("", None)
              and all(x.get("clip") is False for x in us),
              {i: (byid[i].get("st"), byid[i]["q"].get("source"), byid[i].get("clip")) for i in byid})
        await shot(pg, "v41261-live-us-ostium.png")
        await shot(pg, "v41261-live-list-clean.png")

        # esf 상세 — Ostium 실시간 오라클 · CFD 기준 · 넘침 0
        await pg.evaluate("() => { document.querySelector('#list .row[data-id=\"esf\"]')?.click(); }")
        await wait_for(pg, "() => { const e=document.querySelector('.d-sub'); return !!(e && /Ostium|인베스팅/.test(e.innerText)); }", tries=30, gap=400)
        await pg.wait_for_timeout(1500)
        d1 = await pg.evaluate("""() => { const s=document.querySelector('.d-sub'); const r=s?s.getBoundingClientRect():null;
            return { sub: s?s.innerText:'', sw: s?s.scrollWidth:0, cw: s?s.clientWidth:0, docW: document.documentElement.scrollWidth,
                     stats: document.querySelector('#dStats')?document.querySelector('#dStats').innerText.replace(/\\n/g,' | '):'' }; }""")
        EXTRA["esf_detail"] = d1
        check("[3] esf 상세 — d-sub 'Ostium 실시간 오라클 · CFD 기준' · 기준 행 Ostium · 가로 넘침 0",
              "Ostium 실시간 오라클 · CFD 기준" in d1["sub"] and "기준 | Ostium 실시간 오라클 · CFD 기준" in d1["stats"]
              and "출처 | Ostium" in d1["stats"] and d1["sw"] <= d1["cw"] + 1, d1["sub"])
        await pg.evaluate("() => document.querySelector('#sheetClose')?.click()")
        await pg.wait_for_timeout(700)

        # 주식 탭 → 삼성전자 상세 — '왜 움직였나' 카드 유지
        await pg.evaluate("() => { document.querySelector('[data-tab=\"stk\"]')?.click(); }")
        await pg.wait_for_timeout(2500)
        s_list = await pg.evaluate(LIST_JS)
        await pg.evaluate("() => { const r=[...document.querySelectorAll('#list [data-id]')].find(x => /삼성전자/.test(x.innerText)); if (r) r.click(); }")
        await wait_for(pg, "() => !!document.querySelector('#mlwmCardHost .mlwm-pill')", tries=40, gap=400)
        await pg.wait_for_timeout(800)
        wm = await pg.evaluate("""() => { const c=document.querySelector('#mlwmCardHost'); if(!c) return null;
            return { pill: !!c.querySelector('.mlwm-pill'), open: !!c.querySelector('[data-mlwm-open]'),
                     txt: c.innerText.replace(/\\n/g,' | ').slice(0,160) }; }""")
        EXTRA["stk_why"] = wm
        check("[3] 주식 탭 목록 pill 0 · 삼성전자 상세 — '왜 움직였나' 카드(.mlwm-pill · 클릭 타임라인) 정상",
              s_list["rowslot"] == 0 and s_list["pills"] == 0 and bool(wm) and wm["pill"] and wm["open"] and "왜 움직였나" in wm["txt"], wm)
        if wm:
            await pg.evaluate("() => document.querySelector('#mlwmCardHost')?.scrollIntoView({block:'center'})")
            await pg.wait_for_timeout(600)
            await shot(pg, "v41261-live-detail-why.png")
        await pg.evaluate("() => document.querySelector('#sheetClose')?.click()")
        await pg.wait_for_timeout(800)

        # ── 트레이딩룸 3D · 루나 tv·bed 클리핑 교정 ──
        await pg.evaluate("() => document.querySelector('[data-nav=\"home\"]')?.click()")
        await pg.wait_for_timeout(800)
        await enter_trading(pg)
        pose_res = {}
        for act in ("tv", "bed"):
            ax, az = SPOT_APPROACH[act]
            await pg.evaluate("([x,z]) => window.__ML_TRADING3D.lunaWarp(x, z)", [ax, az])
            await pg.evaluate("(a) => window.__ML_TRADING3D.lunaRoutineForce(a)", act)
            s = await wait_pose(pg, act)
            await pg.wait_for_timeout(700)
            bank = json.dumps(LINES[act], ensure_ascii=False)
            await wait_for(pg, "() => { const t=window.__ML_TRADING3D; const s=t && t.lunaRoutine(); return (s && s.bubbleOn && %s.indexOf(s.bubble) >= 0) ? s : null; }" % bank, tries=40, gap=300)
            await pg.wait_for_timeout(400)
            st = await pg.evaluate("() => window.__ML_TRADING3D.lunaRoutine()")
            info = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo()")
            pose_res[act] = {"state": {k: (st or {}).get(k) for k in ("mode", "act", "want", "headY", "bubble", "bubbleOn", "op")},
                             "ring": (info or {}).get("sprite", {}).get("ring")}
            nm = f"v41261-live-luna-pose-{act}.png"
            ok_p = False
            for _attempt in range(2):
                await set_cam(pg, QA_CAM[act])
                await pg.evaluate("() => { const c=document.querySelector('.w480-sp-pane.on canvas'); if(c) c.scrollIntoView({block:'center'}); }")
                await pg.wait_for_timeout(400)
                ok_p = await shot(pg, nm)
                if ok_p:
                    break
            pose_res[act]["shot"] = {"ok": ok_p, "bytes": os.path.getsize(os.path.join(OUT, nm)) if ok_p else 0}
            check(f"[3] 생활 포즈 '{act}' — op.{act}>=0.9 · headY {2.03 if act=='tv' else 1.25} · 대사 말풍선 · 스크린샷 {nm} · 링 숨김",
                  bool(s) and st.get("want") == act and st.get("mode") == "action" and st.get("op", {}).get(act, 0) >= 0.9
                  and st.get("headY") == (2.03 if act == "tv" else 1.25) and (st.get("bubble") in LINES[act])
                  and pose_res[act]["ring"] is False and ok_p and pose_res[act]["shot"]["bytes"] > 60000,
                  pose_res[act])
            await pg.evaluate("() => window.__ML_TRADING3D.qa(null)")
        EXTRA["poses_live"] = pose_res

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
    with open(os.path.join(ROOT, f"v41261-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())

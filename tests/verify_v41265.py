#!/usr/bin/env python3
"""v4.12.65 검수 — 🔄 트레이딩룸 정장 루나 16방향 360° 턴테이블 아틀라스(4×4 · 22.5°) + 홈 지수 카드 정리
 + 시가총액 '1,075조 1,306억' 콤마 + 미장 장전 리포트 공유 카드 좌우 칼럼 균형(주요 일정/헤드라인 분할)

 1) 정적
    · index.html ?v=4.12.65 전면 · verLine v4.12.65 · 4.12.64 잔존 0 · #hFxBasis 제거
    · sw.js ml-v4.12.65 · SHELL ?v=4.12.65 · assets/luna_turn16_ivory.webp?v=4.12.65 · 체인지로그 v4.12.65
    · app.js VERSION v4.12.65 · wonCommaTxt/sumCapTxt · fxBasisText → 상세 노트(usdkrw) · 홈 지연 배지 >=10분
      · trLagSpan/trBigCaption/trMarketHtml/ovLagHtml/ovPaintLive >= 10분 · homeQuickHtml q-lag 위치(등락줄 아래)
    · styles.css .qc .q-lag 흐름 배치(absolute 제거)
    · v480_widgets.js 4.12.65 · T16 16방향 아틀라스 · turn16(빌보드 유지 + UV 전환) · turn16Info · rkSubTxt >=10 · 패치노트 4개국어
    · v483_report.js eventsFor 지난 일정 필터 + 좌우 칼럼 균형 후보(splitRL/splitLR) · 📰 주요 헤드라인 TOP
    · ml_company_info.js v1.0.2 · ml_stock_brief.js v1.1.2 (조 금액 콤마) · assets webp 441,762 B · json 규격
    · ml_xmas.js 리본 문구 그대로 · worker v1.10.15 유지 · 새 JS 파일 없음
 2) Cloudflare 라우트 — 58 그대로(assets/* no-script 포함)
 3) 로컬(--local) — 127.0.0.1:8996 · 390×844 · 1440×900 · 스크린샷 v41265-local-*.png
 4) 라이브(--live, https://marketlive.kr)
    · ?v=4.12.65 200 · assets/luna_turn16_ivory.webp 200 (441,762 B) · sw ml-v4.12.65 · SSE mode sse · CF <= 4건/분 · 리본 문구 그대로
    · 홈 지수 카드 — #hFxBasis 0 · 'N분 지연' 배지 0 · 스파크라인↔배지 겹침 0 → v41265-live-home-grid-clean.png
    · 원/달러 상세 — 노트에 '💱 원/달러 등락 기준: 전일 종가 …' 한 줄
    · 삼성전자 — 시가총액 '1,075조 1,306억'(1075조 아님) → v41265-live-samsung-cap-comma.png
    · 트레이딩룸 정장 루나 16방향 — 0° 정면(프레임 0 · UV 0,0.75) · 90° 좌측면(4 · 0,0.5)
      · 180° 뒷모습(8 · 0,0.25) · 270° 우측면(12 · 0,0) · 힐 바닥 y=0 · 몸 높이 2.56 (planeH 2.7307 · meshY 1.33548)
      → v41265-live-luna-turn-0.png · v41265-live-luna-turn-90.png · v41265-live-luna-turn-180.png · v41265-live-luna-turn-270.png
    · 산타 기본값 회귀 — 12/24~25 기본은 산타 · 12/26 자동 정장 그대로 → v41265-live-luna-santa-ok.png
    · 미장 장전 리포트 공유 카드 — 좌우 칼럼 끝 높이 차 ≤ 30px · 지난 12.24 00:00 일정 제거 → v41265-live-report-balanced.png
    · JS 예외 0 · 자사 4xx 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41265.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41265.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41265.py --live
"""
import argparse, asyncio, base64, functools, http.server, json, math, os, re, socketserver, threading, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
SITE = "https://marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
UA_PC = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
CF_ZONE = "8f0a96edd805f9bb29ed1eadeedbe25d"
PORT = 8996
PASS, FAIL, NOTES, EXTRA = [], [], [], {}
T0 = time.time()
BANNED = ["2초", "개통", "검수", "워커", "Cloudflare", "Worker", "no-script", "대니", "오라클"]
LX, LZ, LDIR = 3.62, 4.12, -0.72
EXP_ART = {0: (0, 0.75), 90: (0, 0.5), 180: (0, 0.25), 270: (0, 0.0)}


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
    return ok


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def rbin(rel):
    with open(os.path.join(ROOT, rel), "rb") as f:
        return f.read()


def http_get(url, timeout=40, raw=False, headers=None):
    req = urllib.request.Request(url, headers=headers or {"user-agent": "ml-verify-v41265", "cache-control": "no-cache"})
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
    idx = read("index.html"); sw = read("sw.js"); app = read("app.js"); css = read("styles.css")
    v4 = read("v480_widgets.js"); rp = read("v483_report.js"); xm = read("ml_xmas.js")
    ci = read("ml_company_info.js"); brf = read("ml_stock_brief.js"); wk = read("worker/index.js")
    wb = rbin("assets/luna_turn16_ivory.webp"); js = json.loads(read("assets/luna_turn16_ivory.json"))

    check("[1] index.html v4.12.65 — ?v=4.12.65 전면 · verLine v4.12.65 · 4.12.64 잔존 0 · #hFxBasis 제거",
          "4.12.64" not in idx and 'id="verLine">v4.12.65<' in idx
          and "app.js?v=4.12.65" in idx and "styles.css?v=4.12.65" in idx and "v480_widgets.js?v=4.12.65" in idx
          and "ml_company_info.js?v=4.12.65" in idx and "ml_stock_brief.js?v=4.12.65" in idx
          and idx.count("?v=4.12.65") >= 36 and 'id="hFxBasis"' not in idx)
    check("[1] sw.js ml-v4.12.65 · SHELL ?v=4.12.65 · luna_turn16_ivory.webp · 체인지로그 v4.12.65 · 4.12.64 쿼리 0",
          "const VERSION = 'ml-v4.12.65';" in sw and "./app.js?v=4.12.65" in sw and "./v480_widgets.js?v=4.12.65" in sw
          and "./assets/luna_turn16_ivory.webp?v=4.12.65" in sw and " * v4.12.65:" in sw
          and "?v=4.12.64" not in sw and "const VERSION = 'ml-v4.12.64';" not in sw)
    check("[1] app.js VERSION v4.12.65 · wonCommaTxt(조 콤마) · sumCapTxt/sumValTxt 적용",
          "const VERSION = 'v4.12.65';" in app and "function wonCommaTxt(t)" in app
          and "if (meta.capText) return wonCommaTxt(meta.capText);" in app
          and "return wonCommaTxt(sumValOf(mm, 'accumulatedTradingValue'));" in app
          and "const capT = mk === 'KR' ? (wonCommaTxt(m.capText) || '–') : fmtUsdBig(usCap(it));" in app
          and "return fmt(jo, 0) + '조' + (eok ? ' ' + fmt(eok, 0) + '억' : '');" in app
          and app.count("wonCommaTxt(") >= 12)
    check("[1] app.js 원/달러 기준 — fxBasisText lag>=10 · 상세 노트(usdkrw)로 이동 · 홈 #hFxBasis 페인트 제거",
          "${lag >= 10 ? ' · <b>⏱ ' + lag + '분 지연</b>' : ''}" in app
          and "if (it.id === 'usdkrw') { const fbT = fxBasisText(); if (fbT) parts.push(fbT); }" in app
          and "$('#hFxBasis')" not in app and "dataset.t !== t" not in app.split("function paintHome")[1][:3000])
    check("[1] app.js 지연 배지 >= 10분 — 홈 카드 · trLagSpan · trBigCaption · trMarketHtml · ovLagHtml · ovPaintLive",
          "if (lag >= 10) { lagEl.textContent = '⏱ ' + lag + '분 지연';" in app
          and "return lag >= 10 ? `<span class=\"trbadge lag\"" in app
          and "(lag >= 10 ? ` · ⏱ ${lag}분 지연` : '')" in app
          and "trHmAgeMin(v.hm) >= 10 ? ` · ⏱ ${trHmAgeMin(v.hm)}분 지연` : ''" in app
          and "const on = m >= 10;   /* v4.12.65 · 1~9분 늦는 건 정상 피드 간격" in app
          and "const lmOn = lm >= 10;" in app)
    check("[1] app.js 홈 카드 지연 배지 위치 — 등락줄(.q-c) 아래 · 스파크라인(.q-top) 밖",
          '<span class="q-c${has ? \' flat\' : \' skel\'}" data-hc="${id}">${has ? \'–\' : \'\'}</span>\n      <span class="q-lag" data-hlag hidden></span>' in app
          and 'data-hspark="${id}"></span></span>\n      <span class="q-p' in app)
    check("[1] styles.css .qc .q-lag — 흐름 배치(absolute·top:2px·right:4px 제거) · [hidden] display:none",
          ".qc .q-lag{ align-self:flex-start; margin-top:3px;" in css
          and ".qc .q-lag{ position:absolute; top:2px; right:4px;" not in css
          and ".qc .q-lag[hidden]{ display:none; }" in css)
    check("[1] v480_widgets.js 4.12.65 — T16 16방향 아틀라스(4×4 · 22.5°) · turn16(빌보드 유지 + UV 전환) · turn16Info",
          "const VERSION = '4.12.65';" in v4 and "const ASSET_V = '4.12.65';" in v4
          and "const T16 = { url: 'assets/luna_turn16_ivory.webp?v=' + ASSET_V, step: Math.PI / 8, planeH: 2.7307, anchorY: 0.48906, idx: 0 };" in v4
          and "t16.repeat.set(0.25, 0.25); t16.offset.set(0, 0.75); t16.anisotropy = 4;" in v4
          and "sm.geometry.dispose(); sm.geometry = new THREE.PlaneGeometry(T16.planeH * 0.5, T16.planeH);" in v4
          and "sm.position.y = T16.planeH * T16.anchorY;" in v4
          and "luna.g.rotation.y = billYaw + (spin || 0);" in v4
          and "const face = L.dir + (spin || 0);" in v4
          and "const i = ((Math.round((camAz - face) / T16.step) % 16) + 16) % 16;" in v4
          and "t16.offset.set((i % 4) / 4, 0.75 - Math.floor(i / 4) / 4);" in v4
          and "luna.turn16(L, camera, lunaCur.yaw, spin);" in v4
          and "luna.g.rotation.y = lunaCur.yaw + spin;" not in v4
          and "luna.turn16Info = function ()" in v4 and "turn: (luna.turn16Info ? luna.turn16Info() : null)" in v4
          and "luna.disposeLunaChar = function () { try { t16.dispose(); } catch (_) {}" in v4)
    check("[1] v480_widgets.js 랭킹 지연 배지 >=10분 · 패치노트 v4.12.65 4개국어 · 금지어 0 · NOTICE_LATEST 4.12.65",
          "const NOTICE_LATEST = '4.12.65';" in v4
          and "(lag >= 10 ? ' · ⏱ ' + T('lagMinN', { n: lag }) : '')" in v4
          and '{"ver": "v4.12.65"' in v4 and v4.index('{"ver": "v4.12.65"') < v4.index('{"ver": "v4.12.64"'))
    seg = v4[v4.index('{"ver": "v4.12.65"'):v4.index('{"ver": "v4.12.64"')]
    check("[1] 패치노트 v4.12.65 — 4개국어 중첩 it · 금지어 0", '"it": [[' in seg and seg.count('", "') >= 3 and all(b not in seg for b in BANNED),
          [b for b in BANNED if b in seg])
    check("[1] v483_report.js — eventsFor 지난 일정(20분 경과) 필터 · 장전 리포트는 지난 일정 다시 안 채움",
          "function pastEv(e)" in rp and "var todayFut = todayAll.filter(function (e) { return !pastEv(e); });" in rp
          and "var preType = rep.type === 'pre' || rep.type === 'uspre';" in rp
          and "if (preType) return out.slice(0, max);" in rp)
    check("[1] v483_report.js — 일정·헤드라인 좌우 칼럼 균형 배치(후보 R/splitRL/splitLR/L · 끝 높이 차 최소) · 📰 주요 헤드라인",
          "var cand = [" in rp and "{ id: 'splitRL', aL: evAloneH, aR: hdAloneH }," in rp
          and "{ id: 'splitLR', aL: hdAloneH, aR: evAloneH }," in rp
          and "'📰 주요 헤드라인 TOP ' + hds.length" in rp
          and "var diff = Math.abs((ly + o.aL) - (ry + o.aR));" in rp
          and "var evSec = function (x, y, head)" in rp and "var hdSec = function (x, y, head)" in rp)
    check("[1] ml_company_info.js v1.0.2 · ml_stock_brief.js v1.1.2 — 조 금액 천 단위 콤마",
          "var VERSION = '1.0.2';" in ci and "var VERSION = '1.1.2';" in brf
          and "(a / 10000).toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + '조'" in ci
          and "(a / 10000).toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + '조'" in brf)
    check("[1] assets/luna_turn16_ivory.webp 441,762 B · json 4×4 · 16방향 · 22.5° · 1280×2560 · planeH 2.7307 · meshY 1.33548",
          len(wb) == 441762 and wb[:4] == b"RIFF" and wb[8:12] == b"WEBP"
          and js["cols"] == 4 and js["rows"] == 4 and js["count"] == 16 and js["angleStepDeg"] == 22.5
          and js["pixelDims"] == {"width": 1280, "height": 2560} and js["world"]["planeH"] == 2.7307
          and js["world"]["meshY"] == 1.33548 and js["world"]["lunaBodyHeight"] == 2.56
          and js["feetAnchorY"] == 632 and js["crownY"] == 33,
          len(wb))
    check("[1] ml_xmas.js 리본 문구 그대로 · 워커 v1.10.15 유지(무변경) · 새 JS 파일 0",
          "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" in xm
          and "v: '1.10.15', site: '4.12.59'" in wk and "v1.10.15" in wk
          and not any(re.match(r"^v41265.*\.js$", f) for f in os.listdir(ROOT)))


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
    need = ["marketlive.kr/assets/*", "marketlive.kr/luna_routine.js*", "marketlive.kr/ml_xmas.js*",
            "marketlive.kr/app.js*", "marketlive.kr/v480_widgets.js*"]
    check("[2] Cloudflare routes 58 = no-script 57 + marketlive.kr/* 1 · assets/* no-script 존재(새 webp/json 도 200) · 새 라우트 0",
          d.get("success") and len(routes) == 58 and len(nulls) == 57
          and scripted == [("marketlive.kr/*", "marketlive-short-route")]
          and all(p in pats for p in need), {"count": len(routes), "null": len(nulls), "missing": [p for p in need if p not in pats]})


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


async def home_scroll_bottom(pg):
    await pg.evaluate("""() => { const m=document.querySelector('#main'); const t=document.querySelector('#hMktMore');
        if (!m || !t) return; const r=t.getBoundingClientRect(); m.scrollTop += r.top - innerHeight + 96; }""")
    await pg.wait_for_timeout(700)


async def enter_trading(pg):
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => { const b=document.querySelector('[data-hub3d=\\\"trading\\\"]'); if (b) b.click(); else if (window.__ML_SPACES) window.__ML_SPACES.switchTo('trading'); }")
    await wait_for(pg, "() => !!window.__ML_SPACES", tries=40, gap=300)
    await pg.wait_for_function("() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState(); return !!(s && s.ready && s.three); }", timeout=70000)
    await pg.wait_for_timeout(900)


async def wait_az(pg, az, tries=70, gap=250):
    for _ in range(tries):
        await pg.wait_for_timeout(gap)
        cy = await pg.evaluate("() => { try { return window.__ML_TRADING3D.lunaInfo().camYaw } catch (_) { return null } }")
        if cy is None:
            continue
        d = math.atan2(math.sin(cy - az), math.cos(cy - az))
        if abs(d) < 0.05:
            return True
    return False


LUNA_INFO_JS = """() => { const i = window.__ML_TRADING3D.lunaInfo();
  return { outfit: i.outfit, yaw: i.yaw, dir: i.dir, camYaw: i.camYaw, billYawErr: i.billYawErr,
           turn: i.turn, sprite: i.sprite, pos: window.__ML_TRADING3D.lunaPos(), routine: (window.__ML_TRADING3D.lunaRoutine && window.__ML_TRADING3D.lunaRoutine()) }; }"""


async def luna_turn_suite(pg, tag, names, outdir):
    """정장 루나 16방향 — 0/90/180/270 캡처 + 프레임 인덱스·UV·키 검증"""
    await pg.evaluate("([x,z,d]) => window.__ML_TRADING3D.lunaWarp(x, z, d)", [LX, LZ, LDIR])
    await pg.wait_for_timeout(400)
    res = {}
    for deg in (0, 90, 180, 270):
        await pg.evaluate("([x,z,d]) => window.__ML_TRADING3D.lunaWarp(x, z, d)", [LX, LZ, LDIR])
        az = LDIR + math.radians(deg)
        cam = {"tx": LX, "ty": 1.35, "tz": LZ, "az": az, "el": 0.20, "dist": 5.2, "fov": 36}
        await pg.evaluate("(c) => window.__ML_TRADING3D.qa(c)", cam)
        ok_az = await wait_az(pg, az)
        await pg.wait_for_timeout(350)
        inf = await pg.evaluate(LUNA_INFO_JS)
        res[deg] = inf
        nm = names[deg]
        ok_s = await shot(pg, nm, os.path.join(outdir, nm))
        exp_i = deg // 22
        exp_uv = EXP_ART[deg]
        tu = inf.get("turn") or {}
        good = (ok_az and inf["outfit"] == "suit" and inf["sprite"] and inf["sprite"]["key"] == "suit" and inf["sprite"]["visible"]
                and tu.get("idx") == exp_i and tu.get("deg") == deg
                and abs(tu.get("offset", [9, 9])[0] - exp_uv[0]) < 0.001 and abs(tu.get("offset", [9, 9])[1] - exp_uv[1]) < 0.001
                and tu.get("loaded") is True and tu.get("repeat") == [0.25, 0.25]
                and abs(inf.get("billYawErr", 9)) < 0.35 and ok_s)
        check(f"[3] 정장 루나 {deg}° — 프레임 {exp_i} · UV ({exp_uv[0]}, {exp_uv[1]}) · 빌보드(카메라 쪽) · 스크린샷 {nm}",
              good, {"idx": tu.get("idx"), "off": tu.get("offset"), "camYaw": inf.get("camYaw"), "err": inf.get("billYawErr"), "shot": ok_s})
    t0 = res[0].get("turn") or {}
    check("[3] 정장 루나 키 보정 — planeH 2.7307(몸 높이 2.56) · planeW 1.3654 · meshY 1.33548(힐 바닥 y=0) · repeat 0.25×0.25",
          abs(t0.get("planeH", 0) - 2.7307) < 1e-6 and abs(t0.get("planeW", 0) - 1.3654) < 1e-4
          and abs(t0.get("meshY", 0) - 1.33548) < 1e-4 and t0.get("step") == 22.5
          and t0.get("suit") is True and str(t0.get("url", "")).startswith("assets/luna_turn16_ivory.webp"),
          {k: t0.get(k) for k in ("planeH", "planeW", "meshY", "url")})
    EXTRA[f"luna_turn_{tag}"] = {str(k): {kk: (v.get(kk) if isinstance(v, dict) else None) for kk in ("outfit", "camYaw", "billYawErr")} | {"turn": (v.get("turn") or {}).get("idx")} for k, v in res.items()}
    await pg.evaluate("() => window.__ML_TRADING3D.qa(null)")
    return res


async def santa_check(pg, tag, nm):
    """기본값(산타) 회귀 — 12/24~25 산타 · 정장(16방향) 아님 · 빌보드 유지 · 생활 루틴 구동"""
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => localStorage.removeItem('ml.v480.lunaOutfit')")
    await pg.reload(wait_until="domcontentloaded", timeout=70000)
    await wait_for(pg, "() => !!(window.__ml && window.ML_V480 && window.ML_SPACES)", tries=90, gap=400)
    await pg.wait_for_timeout(1500)
    await enter_trading(pg)
    await pg.wait_for_timeout(1500)
    inf0 = await pg.evaluate(LUNA_INFO_JS)
    # 산타 기간 생활 루틴(소파 TV 포즈)으로 한 컷 — 루나가 화면에 보이게
    await pg.evaluate("([x,z]) => window.__ML_TRADING3D.lunaWarp(x, z)", [5.85, 5.10])
    await pg.evaluate("() => window.__ML_TRADING3D.lunaRoutineForce && window.__ML_TRADING3D.lunaRoutineForce('tv')")
    await wait_for(pg, "() => { const t=window.__ML_TRADING3D; const s=t && t.lunaRoutine(); return s && s.want==='tv' && s.mode==='action' && s.op && s.op['tv'] >= 0.9 ? 1 : 0; }", tries=140, gap=300)
    await pg.wait_for_timeout(500)
    await pg.evaluate("(c) => window.__ML_TRADING3D.qa(c)", {"tx": 6.17, "ty": 1.05, "tz": 3.62, "az": 3.35, "el": 0.46, "dist": 5.4, "fov": 42})
    await wait_az(pg, 3.35, tries=50, gap=250)
    await pg.wait_for_timeout(500)
    inf = await pg.evaluate(LUNA_INFO_JS)
    ok_s = await shot(pg, nm)
    tu = inf.get("turn") or {}
    sp = inf.get("sprite") or {}
    rt = inf.get("routine") or {}
    check(f"[3] 산타 기본값 회귀 — 12/24~25 기본은 산타(outfit santa · 16방향 suit 아님 · 빌보드 유지 · 생활 루틴 구동) · 스크린샷 {nm}",
          inf0["outfit"] == "santa" and inf["outfit"] == "santa" and tu.get("suit") is False
          and abs(inf.get("billYawErr", 9)) < 0.35 and ok_s
          and isinstance(rt, dict) and rt.get("mode") == "action" and rt.get("want") == "tv",
          {"outfit0": inf0["outfit"], "outfit": inf["outfit"], "turn.suit": tu.get("suit"), "err": inf.get("billYawErr"),
           "routine": {k: rt.get(k) for k in ("mode", "want", "act")} if isinstance(rt, dict) else rt})
    EXTRA[f"santa_{tag}"] = {"outfit": inf["outfit"], "turn": tu, "err": inf.get("billYawErr"), "shot": ok_s,
                              "routine": {k: rt.get(k) for k in ("mode", "want", "act")} if isinstance(rt, dict) else rt}
    await pg.evaluate("() => window.__ML_TRADING3D.qa(null)")
    return inf


CARD_JS = """() => {
  try {
    const j = (window.ML_V483.state.cur && window.ML_V483.state.cur.report) ? window.ML_V483.state.cur : (window.ML_V483.state.auto || null);
    if (!j || !j.report) return { err: 'no report' };
    const rep = j.report;
    const cvs = window.ML_V483._test.buildCardCanvases(rep);
    const pgp = cvs._pages[0], cv = cvs[0];
    const ops = pgp.ops;
    const texts = ops.filter(o => o.k === 't' || o.k === 'r').map(o => String(o.t));
    const rects = ops.filter(o => o.k === 'rect');
    return { type: rep.type, title: rep.title, w: cv.width, h: cv.height, leftEnd: pgp.leftEnd, rightEnd: pgp.rightEnd,
             diff: Math.abs(pgp.leftEnd - pgp.rightEnd), cfg: pgp.cfg,
             hasEventsHead: texts.some(t => /주요 일정/.test(t)), hasHeadsHead: texts.some(t => /주요 헤드라인|헤드라인 TOP/.test(t)),
             pastEvTxt: texts.some(t => /00:00/.test(t) && /신규 주택판매/.test(t)),
             evDate: (rep.events || []).slice(0, 2).map(e => e.date + ' ' + e.time + ' ' + e.event),
             nText: texts.length, url: cv.toDataURL('image/png') };
  } catch (e) { return { err: String(e && e.message || e) }; }
}"""


async def report_card_suite(pg, tag, nm, outdir):
    c = await wait_for(pg, "() => { try { const s=window.ML_V483 && ML_V483.state; if (!s) return null; const j = (s.cur && s.cur.report) ? s.cur : (s.auto || null); return !!(j && j.report); } catch (_) { return null; } }", tries=60, gap=500)
    await pg.wait_for_timeout(2500)
    card = await pg.evaluate(CARD_JS)
    EXTRA[f"card_{tag}"] = {k: card.get(k) for k in ("type", "title", "w", "h", "leftEnd", "rightEnd", "diff", "hasEventsHead", "hasHeadsHead", "pastEvTxt")}
    if card.get("err"):
        check(f"[3] 리포트 공유 카드 ({tag}) — 카드 생성", False, card)
        return card
    png = base64.b64decode(card["url"].split(",", 1)[1])
    pth = os.path.join(outdir, nm)
    open(pth, "wb").write(png)
    ok = (card["w"] == 1440 and 600 < card["h"] <= 2048 and card["diff"] <= 30 and card["hasHeadsHead"])
    check(f"[3] 미장 장전 리포트 공유 카드 — 좌우 칼럼 끝 높이 차 {card['diff']}px(≤30) · 1440×{card['h']} · 헤드라인 칸 유지 · 스크린샷 {nm}",
          ok, {k: card.get(k) for k in ("type", "leftEnd", "rightEnd", "diff", "h", "hasEventsHead", "hasHeadsHead")})
    if card.get("type") in ("uspre", "pre"):
        check(f"[3] 장전 리포트 — 지난 12.24 00:00 일정 제거(pastEvTxt False · 일정 칸 생략)",
              card["pastEvTxt"] is False and card["hasEventsHead"] is False and card["hasHeadsHead"] is True,
              {"pastEvTxt": card["pastEvTxt"], "hasEventsHead": card["hasEventsHead"], "evDate": card.get("evDate")})
    return card


HOME_JS = """() => {
  const hq = document.querySelector('#hQuick');
  const lags = [...document.querySelectorAll('#hQuick [data-hlag]')].map(e => ({ hid: e.parentNode.dataset.hid, hidden: e.hidden, t: e.textContent, pos: getComputedStyle(e).position }));
  const qcs = [...document.querySelectorAll('#hQuick .qc')].map(e => {
    const q = e.querySelector('.q-lag'), sp = e.querySelector('.q-sp');
    const qr = q ? q.getBoundingClientRect() : null, sr = sp ? sp.getBoundingClientRect() : null;
    const overlap = !!(q && sp && !q.hidden && qr.width > 0 && sr.width > 0 && !(qr.bottom <= sr.top + 0.5 || qr.top >= sr.bottom - 0.5 || qr.right <= sr.left + 0.5 || qr.left >= sr.right - 0.5));
    return { id: e.dataset.hid, h: Math.round(e.getBoundingClientRect().height), lagHidden: q ? q.hidden : null, overlap };
  });
  return { n: hq ? hq.querySelectorAll('.qc').length : -1, hfb: !!document.getElementById('hFxBasis'),
           htmlHasFxBasis: document.documentElement.innerHTML.indexOf('hFxBasis') >= 0,
           lags, qcs, anyLagText: /\\d+분 지연/.test((document.getElementById('hMktSec') || {}).innerText || ''),
           fxNoteInHome: !!document.querySelector('#hMktSec .fxbasis') };
}"""


async def mobile_kit(pg, prefix, outdir, names, tag):
    """홈 그리드 · 원/달러 상세 노트 · 삼성전자 시총 콤마"""
    await wait_for(pg, "() => !!(window.__ml && window.ML_RT && window.ML_V480 && window.MLStockBrief && window.MLCompanyInfo && window.ML_V483)", tries=90, gap=400)
    await pg.wait_for_timeout(3500)
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(1200)

    # ── 홈 지수 카드 정리 ──
    await wait_for(pg, "() => document.querySelectorAll('#hQuick .qc').length >= 8", tries=40, gap=400)
    await pg.wait_for_timeout(1800)
    home = await pg.evaluate(HOME_JS)
    EXTRA[f"home_{tag}"] = {k: home[k] for k in ("n", "hfb", "anyLagText", "fxNoteInHome")}
    shown = [l for l in home["lags"] if not l["hidden"]]
    EXTRA[f"home_{tag}"]["lagsShown"] = shown
    short_lags = [l for l in shown if int((re.search(r"(\d+)\s*분", l["t"] or "0") or [0, 0])[1]) < 10]
    await home_scroll_bottom(pg)
    # 특급 속보 토스트가 떠 있으면 닫아 깔끔한 홈 카드 그리드를 찍는다
    await pg.evaluate("() => { const x=document.querySelector('#mlHotToast .ht-x'); if (x && x.offsetParent !== null) x.click(); }")
    await pg.wait_for_timeout(700)
    ok_h = await shot(pg, names["home"], os.path.join(outdir, names["home"]))
    # 10분 미만 지연 배지는 어떤 카드에도 보이지 않는다 (10분 이상 얼었을 때만 표시)
    check("[3] 홈 지수 카드 — #hFxBasis 제거(3줄 원/달러 기준 박스 0) · 10분 미만 지연 배지 0 · 스크린샷 " + names["home"],
          home["hfb"] is False and home["fxNoteInHome"] is False and len(short_lags) == 0
          and home["n"] >= 10 and ok_h,
          {"n": home["n"], "shown": shown[:4]})
    check("[3] 홈 카드 지연 배지 — 스파크라인↔배지 겹침 0 · CSS 흐름 배치(position != absolute) · 원/달러 카드 배지 0" + (" · 라이브는 보이는 배지 0" if tag == "live" else ""),
          all(not q["overlap"] for q in home["qcs"]) and all(l["pos"] != "absolute" for l in home["lags"])
          and not any(l["hid"] == "usdkrw" for l in shown)
          and (not (tag == "live") or len(shown) == 0),
          {"shown": [l["hid"] for l in shown][:6], "ov": [q["id"] for q in home["qcs"] if q["overlap"]]})
    EXTRA[f"home_shot_{tag}"] = ok_h

    # ── 원/달러 상세 노트 ──
    await pg.evaluate("() => openSheet('usdkrw')")
    ok_n = await wait_for(pg, "() => { const n=document.querySelector('#dNote'); return n && /원\\/달러 등락 기준/.test(n.innerText) ? 1 : 0; }", tries=50, gap=400)
    await pg.wait_for_timeout(900)
    fx = await pg.evaluate("""() => { const n=document.querySelector('#dNote'); const el=document.getElementById('fxBasisNote');
        return { note: n ? n.innerText.replace(/\\n/g, ' | ') : '', inNote: /💱 원\\/달러 등락 기준/.test(n ? n.innerText : ''),
                 hasPrev: /전일 종가 [\\d,]+\\.?\\d*원/.test(n ? n.innerText : ''), hasSrc: /CNBC 전일 종가/.test(n ? n.innerText : ''),
                 lagWord: /\\d+분 지연/.test(n ? n.innerText : ''), hFxBasis: !!document.getElementById('hFxBasis'),
                 detailBasisBox: !!document.getElementById('fxBasisNote') }; }""")
    EXTRA[f"fxnote_{tag}"] = fx
    await pg.evaluate("() => { const sc=document.querySelector('#sheetScroll'); if (sc) sc.scrollTop = sc.scrollHeight; }")
    await pg.wait_for_timeout(600)
    ok_fxshot = await shot(pg, names["fx"], os.path.join(outdir, names["fx"]))
    check("[3] 원/달러 상세 — 노트(#dNote)에 '💱 원/달러 등락 기준: 전일 종가 …원 대비 · 기준가 = CNBC 전일 종가' 한 줄 · 1분 지연 문구 0",
          bool(ok_n) and fx["inNote"] and fx["hasPrev"] and fx["hasSrc"] and fx["lagWord"] is False and ok_fxshot, fx["note"][:200])
    await pg.evaluate("() => document.querySelector('#sheetClose')?.click()")
    await pg.wait_for_timeout(700)

    # ── 삼성전자 요약 카드 시가총액 콤마 ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(1000)
    await pg.evaluate("() => { document.querySelector('[data-tab=\\\"stk\\\"]')?.click(); }")
    await wait_for(pg, "() => !!document.querySelector('#list [data-id=\\\"samsung\\\"]')", tries=70, gap=400)
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { const r=document.querySelector('#list [data-id=\\\"samsung\\\"]'); if (r) r.click(); }")
    await wait_for(pg, "() => { const s=document.querySelector('#dSummary'); return s && !!s.querySelector('.dsum-card .dc-grid'); }", tries=70, gap=400)
    await wait_for(pg, "() => !!(CH.candles && CH.candles.length > 30)", tries=60, gap=400)
    await pg.wait_for_timeout(1500)
    cap = await pg.evaluate("""() => { const s=document.querySelector('#dSummary');
        const cells=[...s.querySelectorAll('.dc')].map(c=>c.innerText.replace(/\\n/g,' '));
        const strip=(document.querySelector('#dKeyStrip')||{}).innerText.replace(/\\n/g,' ')||'';
        const listTxt=[...document.querySelectorAll('#list [data-id=\\"samsung\\"] [data-stkcap]')].map(e=>e.textContent).join(',');
        return { capCell: cells[0] || '', strip, listTxt, cells: cells.slice(0,4) }; }""")
    EXTRA[f"cap_{tag}"] = cap
    await pg.evaluate("() => { const sc=document.querySelector('#sheetScroll'); if (sc) sc.scrollTop = 0; }")
    await pg.wait_for_timeout(500)
    await pg.evaluate("""() => { const sc=document.querySelector('#sheetScroll'); const t=document.querySelector('#dSummary');
        if (sc && t) sc.scrollTop = t.offsetTop - 140; }""")
    await pg.wait_for_timeout(500)
    ok_c = await shot(pg, names["cap"], os.path.join(outdir, names["cap"]))
    check("[3] 삼성전자 요약 카드 — 시가총액 '1,075조 1,306억'( 천 단위 콤마 · 1075조 0 · 하이라이트 줄·목록도 동일) · 스크린샷 " + names["cap"],
          "1,075조 1,306억" in cap["capCell"] and "1075조" not in cap["capCell"] and "1,075조 1,306억" in cap["strip"]
          and "1075조" not in cap["strip"] and ok_c, cap)
    await pg.evaluate("() => document.querySelector('#sheetClose')?.click()")
    await pg.wait_for_timeout(600)


async def local_checks():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{PORT}/index.html"
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
            pg = await ctx.new_page()
            errs, bad = [], []
            pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
            pg.on("response", lambda r: bad.append((r.status, r.url[-60:])) if r.status >= 400 and r.url.startswith(f"http://127.0.0.1:{PORT}") else None)
            await pg.goto(base + "?cb=v41265-local-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
            names = {"home": "v41265-local-home-grid-clean.png", "fx": "v41265-local-fx-detail-note.png", "cap": "v41265-local-samsung-cap-comma.png"}
            await mobile_kit(pg, "local", OUT, names, "local")
            check("[3] 로컬 모바일 JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:3], "bad": bad[:3]})
            await ctx.close()

            # ── 트레이딩룸 정장 루나 16방향 (suit override) ──
            ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
            pg2 = await ctx2.new_page()
            errs2 = []
            pg2.on("pageerror", lambda e: errs2.append("PAGEERR: " + str(e)[:200]))
            await pg2.goto(base + "?cb=v41265-local-3d-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
            await pg2.evaluate("() => localStorage.setItem('ml.v480.lunaOutfit', JSON.stringify('suit'))")
            await pg2.reload(wait_until="domcontentloaded", timeout=70000)
            await wait_for(pg2, "() => !!(window.__ml && window.ML_V480)", tries=90, gap=400)
            await pg2.wait_for_timeout(2000)
            await enter_trading(pg2)
            names2 = {0: "v41265-local-luna-turn-0.png", 90: "v41265-local-luna-turn-90.png",
                      180: "v41265-local-luna-turn-180.png", 270: "v41265-local-luna-turn-270.png"}
            await luna_turn_suite(pg2, "local", names2, OUT)
            check("[3] 로컬 트레이딩룸 JS 예외 0", len(errs2) == 0, errs2[:3])
            # 산타 기본값 회귀
            await santa_check(pg2, "local", "v41265-local-luna-santa-ok.png")
            # 리포트 공유 카드
            await pg2.wait_for_timeout(1200)
            await report_card_suite(pg2, "local", "v41265-local-report-balanced.png", OUT)
            await ctx2.close()

            # PC 1440×900 홈 — 넘침 0
            ctx3 = await b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, user_agent=UA_PC)
            pg3 = await ctx3.new_page()
            e3 = []
            pg3.on("pageerror", lambda e: e3.append(str(e)[:200]))
            await pg3.goto(base + "?cb=v41265-localpc-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
            await wait_for(pg3, "() => !!(window.__ml && window.ML_V480)", tries=90, gap=400)
            await pg3.wait_for_timeout(2000)
            await pg3.evaluate("() => setNav('home')")
            await pg3.wait_for_timeout(1000)
            pc = await pg3.evaluate("() => ({ docW: document.documentElement.scrollWidth, cols: getComputedStyle(document.querySelector('#hQuick')).gridTemplateColumns.split(' ').length, n: document.querySelectorAll('#hQuick .qc').length, hfb: !!document.getElementById('hFxBasis') })")
            EXTRA["pc"] = pc
            check("[3] PC 1440×900 홈 — 넘침 0 · 지수 5열 유지 · #hFxBasis 0",
                  pc["docW"] <= 1440 and pc["cols"] >= 4 and pc["n"] >= 10 and pc["hfb"] is False, pc)
            check("[3] PC JS 예외 0", len(e3) == 0, e3[:3])
            await ctx3.close()
            await b.close()
    finally:
        httpd.shutdown()


# ──────────────────────────────────────────────
# 4) 라이브 검증
# ──────────────────────────────────────────────
async def live_checks():
    ist, ihtml = http_get(SITE + "/index.html", timeout=40)
    check("[3] index.html 라이브 — ?v=4.12.65 · verLine v4.12.65 · 4.12.64 0 · #hFxBasis 0",
          ist == 200 and "?v=4.12.65" in ihtml and 'id="verLine">v4.12.65<' in ihtml
          and "?v=4.12.64" not in ihtml and 'id="hFxBasis"' not in ihtml, {"st": ist})
    sts = {}
    for f in ("app.js?v=4.12.65", "v480_widgets.js?v=4.12.65", "v483_report.js?v=4.12.65", "styles.css?v=4.12.65",
              "ml_company_info.js?v=4.12.65", "ml_stock_brief.js?v=4.12.65", "luna_routine.js?v=4.12.65", "ml_xmas.js?v=4.12.65"):
        sts[f] = http_get(SITE + "/" + f, timeout=30)[0]
    check("[3] app.js·v480_widgets.js·v483_report.js·styles.css·ml_company_info.js·ml_stock_brief.js·luna_routine.js·ml_xmas.js (?v=4.12.65) 라이브 200",
          all(v == 200 for v in sts.values()), sts)
    sw_st, wb = http_get(SITE + "/assets/luna_turn16_ivory.webp?v=4.12.65", timeout=40, raw=True)
    js_st, jt = http_get(SITE + "/assets/luna_turn16_ivory.json?v=4.12.65", timeout=40)
    try:
        jj = json.loads(jt) if js_st == 200 else {}
    except Exception:
        jj = {}
    check("[3] assets/luna_turn16_ivory.webp 라이브 200 · 441,762 B (RIFF/WEBP) · json 200 · count 16 · 22.5°",
          sw_st == 200 and len(wb) == 441762 and wb[:4] == b"RIFF" and wb[8:12] == b"WEBP"
          and js_st == 200 and jj.get("count") == 16 and jj.get("angleStepDeg") == 22.5, {"webp": sw_st, "bytes": len(wb), "json": js_st})
    stw, swl = http_get(SITE + "/sw.js?cb=" + str(int(time.time())), timeout=30)
    check("[3] 라이브 sw.js(캐시버스트) ml-v4.12.65 · SHELL ./app.js?v=4.12.65 · luna_turn16_ivory.webp",
          stw == 200 and "const VERSION = 'ml-v4.12.65'" in swl and "./app.js?v=4.12.65" in swl
          and "luna_turn16_ivory.webp?v=4.12.65" in swl)

    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page()
        errs, bad = [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-70:])) if r.status >= 400 and r.url.startswith(SITE) else None)

        # CF 요청/분 계측
        cf = []
        pg.on("request", lambda r: cf.append((time.time(), r.url)) if "chartlive-proxy.chartlive.workers.dev" in r.url else None)

        await pg.goto(SITE + "/index.html?cb=v41265-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg, "() => !!(window.__ml && window.ML_RT && window.ML_V480 && window.ML_V483 && window.MLStockBrief && window.MLCompanyInfo)", tries=90, gap=400)
        await wait_for(pg, "() => ML_RT.status().mode === 'sse' && ML_RT.status().alive", tries=60, gap=300)
        await pg.wait_for_timeout(3500)
        s0 = await pg.evaluate("() => ML_RT.status()")
        EXTRA["rt0"] = {k: s0.get(k) for k in ("v", "mode", "alive", "uslive")}
        check("[3] SSE — mode sse · alive · Relay uslive 구독",
              s0["mode"] == "sse" and s0["alive"] and s0["stats"]["hellos"] >= 1 and s0.get("uslive") is True,
              {"mode": s0["mode"], "uslive": s0.get("uslive")})
        rb = await pg.evaluate("() => { const r=document.getElementById('mlx-ribbon'); return r ? r.innerText.replace(/\\n/g,' | ') : ''; }")
        check("[3] 상단 리본 — '이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요' 그대로",
              "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" in rb, rb[:100])

        # CF 60초 — 홈 화면에 머무는 동안의 요청/분 (직전 버전과 같은 조건)
        t_a = time.time()
        await pg.wait_for_timeout(60000)
        t_b = time.time()
        win = [(t, u) for (t, u) in cf if t_a <= t <= t_b]
        per_min = len(win) * 60.0 / max(1.0, (t_b - t_a))
        dist = path_dist(win)
        EXTRA["cf_60s_home"] = {"requests": len(win), "per_min": round(per_min, 1), "dist": dist}
        check(f"[3] CF 요청/분(홈) — {per_min:.1f}건/분 (<= 4건/분) · 경로 분포", per_min <= 4.0, {"per_min": round(per_min, 1), "dist": dist})

        names = {"home": "v41265-live-home-grid-clean.png", "fx": "v41265-live-fx-detail-note.png", "cap": "v41265-live-samsung-cap-comma.png"}
        await mobile_kit(pg, "live", OUT, names, "live")

        # 시장·주식 탭에 머무는 동안의 CF 요청/분 참고값(검수용 — 15초 주식 목록 폴링 포함)
        t_c = time.time()
        await pg.wait_for_timeout(30000)
        t_d = time.time()
        win2 = [(t, u) for (t, u) in cf if t_c <= t <= t_d]
        EXTRA["cf_30s_market"] = {"requests": len(win2), "per_min": round(len(win2) * 60.0 / max(1.0, (t_d - t_c)), 1), "dist": path_dist(win2)}
        await ctx.close()

        # ── 트레이딩룸 정장 16방향 (수트 override) ──
        ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg2 = await ctx2.new_page()
        e2, b2 = [], []
        pg2.on("pageerror", lambda e: e2.append("PAGEERR: " + str(e)[:200]))
        pg2.on("response", lambda r: b2.append((r.status, r.url[-70:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        await pg2.goto(SITE + "/index.html?cb=v41265-3d-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
        await pg2.evaluate("() => localStorage.setItem('ml.v480.lunaOutfit', JSON.stringify('suit'))")
        await pg2.reload(wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg2, "() => !!(window.__ml && window.ML_V480)", tries=90, gap=400)
        await pg2.wait_for_timeout(2000)
        await enter_trading(pg2)
        names2 = {0: "v41265-live-luna-turn-0.png", 90: "v41265-live-luna-turn-90.png",
                  180: "v41265-live-luna-turn-180.png", 270: "v41265-live-luna-turn-270.png"}
        await luna_turn_suite(pg2, "live", names2, OUT)
        check("[3] 라이브 트레이딩룸 JS 예외 0 · 자사 4xx 0", len(e2) == 0 and len(b2) == 0, {"errs": e2[:3], "bad": b2[:3]})
        # 산타 기본값
        await santa_check(pg2, "live", "v41265-live-luna-santa-ok.png")
        # 리포트 공유 카드
        await pg2.wait_for_timeout(1200)
        await report_card_suite(pg2, "live", "v41265-live-report-balanced.png", OUT)
        await ctx2.close()

        # 라이브 모바일 JS 예외·4xx
        check("[3] 라이브 모바일 JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:3], "bad": bad[:3]})
        await b.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--no-routes", action="store_true")
    args = ap.parse_args()
    if args.live:
        asyncio.run(live_checks())
        tag = "live"
    else:
        static_checks()
        if not args.no_routes:
            cf_routes_check()
        if args.local:
            asyncio.run(local_checks())
        tag = "local"
    print(f"\n=== {tag}: PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED:", FAIL)
    out = {"tag": tag, "pass": PASS, "fail": FAIL, "notes": NOTES, "ts": int(time.time())}
    out.update(EXTRA)
    with open(os.path.join(ROOT, f"v41265-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())

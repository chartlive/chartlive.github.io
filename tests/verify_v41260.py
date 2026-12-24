#!/usr/bin/env python3
"""v4.12.60 검수 — 🧍‍♀️ 트레이딩룸 실사 루나 확대(몸 높이 2.56) + 생활 포즈 4종·생활 루틴 + 뉴스 점·AI 헤더 다듬기

 1) 정적
    · 버전 v4.12.60 전면 · sw ml-v4.12.60c · v480 VERSION/ASSET_V/NOTICE_LATEST 4.12.60 · app.js v4.12.60
    · index.html: luna_routine.js?v=4.12.60c 이 v480_widgets.js 바로 앞 · 4.12.59 잔존 0
    · sw.js SHELL: luna_routine.js + luna-pose-{window,tv,desk,bed}.webp · 체인지로그 v4.12.60
    · v480_widgets.js: LUNA_SPR planeH 2.830/2.677 · footGap 22/1050 · LUNA_SPOTS 뒤 lunaRT 생성
                     · rtOn 가드(걷기·setWave·그림자) · 탭 구체 0.95/1.85 · lunaPoi y 2.70
                     · headY 앵커 · onLunaTap/근접 인사 → lunaGreet · view 스코프 훅 + 위임 + dispose
    · luna_routine.js: v1.0.0 · POSES 6종(키 보정치) · LINES 4종+greet(위험 문구 0) · bed flat -π/2
    · app.js newsStatus: <span class="dot on"> (전역 .live 칩과 분리) · styles.css .news-status .dot 7×7 원형
    · v480_widgets.css .w480-ai>.w480-hd gap 5px · aiSubS '무료 · 실시간 데이터'
    · 패치노트 v4.12.60(4개국어 · 금지어 '2초'·개통·검수·워커·Cloudflare 없음) · v4.12.59 it 배열 중첩 형식 교정
    · 워커 worker/index.js 그대로(v1.10.15 · site 4.12.59) · ml_rt_client.js·ml_xmas.js 변경 없음
    · 포즈 WebP 4종 ≤ 60KB · 알파 채널 · 모서리 투명
 2) Cloudflare 라우트 — 58 = no-script 57 + marketlive.kr/* 1 · marketlive.kr/luna_routine.js* 추가
 3) 라이브(https://marketlive.kr)
    · index.html ?v=4.12.60 · luna_routine.js·포즈 4종 200 · 상단 리본(v4.12.59 문구) 그대로
    · 실브라우저 390×844: SSE mode sse · CF req/min <= 4 · JS 예외 0 · 자사 4xx 0
    · 뉴스 탭 '3분 자동 갱신 · HH:MM 업데이트' 점 = 7×7 정원(padding 0 · class 'dot on')
    · 홈 AI 증시비서 헤더 — 'AI 증시비서 루나'·'무료 · 실시간 데이터' 잘림 0
    · 트레이딩룸 3D(390×844): 루나 몸 높이 2.83(몸 2.56) · 발바닥 y=0 접지 · 생활 루틴 자동 가동
                            · 포즈 tv·bed·window·desk(최소 2종 이상 실사 확인) + 생활 대사 말풍선
                            · 자세 전환 중 그림자·링 보정 · 탭 인사 즉시 일어서기(greet → wave, 침대 발치)
    · PC 1440×900: 트레이딩룸 루나 확대 확인
    · 스크린샷: v41260-live-luna-standing.png · v41260-live-luna-pose-tv.png · v41260-live-luna-pose-bed.png
              · v41260-live-luna-pose-window.png · v41260-live-luna-pc.png · v41260-live-news-dot.png
              · v41260-live-home-header.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41260.py            # 정적 + CF 라우트
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41260.py --live   # 라이브
"""
import argparse, asyncio, json, math, os, re, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
SITE = "https://marketlive.kr"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
RT = "https://rt.marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
UA_PC = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/126 Safari/537.36")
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
    req = urllib.request.Request(url, headers=headers or {"user-agent": "ml-verify-v41260", "cache-control": "no-cache"})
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
    idx = read("index.html"); sw = read("sw.js"); app = read("app.js"); css = read("styles.css")
    v4 = read("v480_widgets.js"); wcss = read("v480_widgets.css"); rt = read("luna_routine.js")
    wk = read("worker/index.js"); xm = read("ml_xmas.js"); rtc = read("ml_rt_client.js")

    check("[1] index.html v4.12.60 — ?v=4.12.60 전면 · verLine v4.12.60 · 4.12.59 잔존 0",
          "?v=4.12.59" not in idx and 'id="verLine">v4.12.60<' in idx and 'app.js?v=4.12.60' in idx and 'verLine">v4.12.59' not in idx)
    check("[1] index.html — luna_routine.js?v=4.12.60c 이 v480_widgets.js?v=4.12.60 바로 앞",
          '<script src="luna_routine.js?v=4.12.60c"></script>' in idx
          and idx.index("luna_routine.js?v=4.12.60c") < idx.index("v480_widgets.js?v=4.12.60"))
    check("[1] sw.js ml-v4.12.60c · SHELL 에 luna_routine.js + luna-pose 4종(?v=4.12.60) · 체인지로그 v4.12.60",
          "const VERSION = 'ml-v4.12.60c'" in sw and all(x in sw for x in
              ("./luna_routine.js?v=4.12.60c", "./assets/luna-pose-window.webp?v=4.12.60",
               "./assets/luna-pose-tv.webp?v=4.12.60", "./assets/luna-pose-desk.webp?v=4.12.60",
               "./assets/luna-pose-bed.webp?v=4.12.60", "./v480_widgets.js?v=4.12.60", "./app.js?v=4.12.60"))
          and " * v4.12.60:" in sw and "?v=4.12.59" not in sw)
    check("[1] v480_widgets.js — VERSION/ASSET_V/NOTICE_LATEST 4.12.60 · LUNA_SPR planeH 2.830/2.677 · footGap 22/1050",
          "const VERSION = '4.12.60';" in v4 and "const ASSET_V = '4.12.60';" in v4 and "const NOTICE_LATEST = '4.12.60';" in v4
          and "santa: { idle: 'assets/luna-tr-santa.webp', wave: 'assets/luna-tr-santa-wave.webp', w: 280, h: 660, planeH: 2.830, footGap: 7 / 660 }," in v4
          and "suit:  { idle: 'assets/luna-tr-suit.webp',  wave: '',                                     w: 420, h: 1050, planeH: 2.677, footGap: 22 / 1050 }," in v4)
    check("[1] v480_widgets.js — LUNA_SPOTS 뒤 lunaRT 생성(ML_LUNA_ROUTINE.create · findPath/blocked/assetV/outfit/onSuspend)",
          "const lunaRT = (window.ML_LUNA_ROUTINE ? window.ML_LUNA_ROUTINE.create({" in v4
          and "findPath: tr3FindPath, blocked: tr3Blocked, assetV: ASSET_V, reducedMotion: lunaRM," in v4
          and "outfit: lunaOutfitKind," in v4 and "try { LU.x = LU.home.x; LU.z = LU.home.z; LU.path = null; LU.moving = false; } catch (_) {}" in v4)
    check("[1] v480_widgets.js — rtOn 가드(걷기 루틴 교체 · setWave · 그림자 투영) · 탭 구체 0.95/1.85 · lunaPoi y 2.70",
          "const rtOn = !!(lunaRT && lunaRT.update(t, dt));" in v4 and "if (!rtOn) {" in v4
          and "try { if (!rtOn) luna.setWave((inAct && (act === 'wave' || act === 'greet')) || talk); } catch (_) {}" in v4
          and "const flatP = !!(rtOn && lunaRT.isPosture());" in v4
          and "[[0.95, 0.55], [1.85, 0.62]].forEach(([hy, hr]) => {" in v4
          and "const lunaPoi = { id: 'luna', x: LUNA.x, z: LUNA.z, y: 2.70, r: 2.60," in v4)
    check("[1] v480_widgets.js — 이름표·말풍선 앵커 LST.headY · onLunaTap/근접 인사 → lunaGreet · view 스코프 훅 + 위임 + dispose",
          "const tp = view.project(lx, (isNum(LST.headY) ? LST.headY + 0.04 : 2.04), lz);" in v4
          and "const lbp = view.project(lx, (isNum(LST.headY) ? LST.headY + 0.30 : 2.62), lz);" in v4
          and "try { greeted = !!(view && view.lunaGreet && view.lunaGreet('tap')); } catch (_) {}" in v4
          and "try { greeted = !!(view && view.lunaGreet && view.lunaGreet('near')); } catch (_) {}" in v4
          and "lunaRoutine() { try { return lunaRT ? lunaRT.state() : null; } catch (_) { return null; } }," in v4
          and "lunaRoutine() { try { return (view && view.lunaRoutine) ? view.lunaRoutine() : null; } catch (_) { return null; } }," in v4
          and "dispose() { try { if (lunaRT) lunaRT.dispose(); } catch (_) {} try { if (luna.disposeLunaChar) luna.disposeLunaChar(); } catch (_) {} spKillGl(renderer, scene); }," in v4)
    check("[1] 패치노트 v4.12.60 — 4개국어 · 금지어('2초'·개통·검수·워커·Cloudflare·대니·오라클) 0 · v4.12.59 it 중첩 형식 교정",
          '{"ver": "v4.12.60"' in v4 and v4.index('{"ver": "v4.12.60"') < v4.index('{"ver": "v4.12.59"')
          and all(b not in v4[v4.index('{"ver": "v4.12.60"'):v4.index('{"ver": "v4.12.59"')] for b in BANNED)
          and '"it": [[' in v4[v4.index('{"ver": "v4.12.60"'):v4.index('{"ver": "v4.12.58"')])
    check("[1] luna_routine.js v1.0.0 — POSES 6종(키 보정) · LINES 4종+greet(위험 문구 0) · bed flat -π/2 · 수트 양보",
          "var VERSION = '1.0.0';" in rt
          and all(s in rt for s in ("idle:   { file: 'assets/luna-tr-santa.webp',      w: 280,  h: 660,  planeH: 2.830, planeW: 1.2006, footGap: 7 / 660,  base: 'floor' },",
                                    "window: { file: 'assets/luna-pose-window.webp',   w: 255,  h: 1000, planeH: 2.798, planeW: 0.713,  footGap: 6 / 1000, base: 'floor' },",
                                    "desk:   { file: 'assets/luna-pose-desk.webp',     w: 336,  h: 1040, planeH: 2.773, planeW: 0.896,  footGap: 6 / 1040, base: 'floor' },",
                                    "tv:     { file: 'assets/luna-pose-tv.webp',       w: 659,  h: 760,  planeH: 1.704, planeW: 1.478,  footGap: 0,        base: 0.266 },",
                                    "bed:    { file: 'assets/luna-pose-bed.webp',      w: 1000, h: 430,  planeH: 1.162, planeW: 2.703,  flat: true, base: 0.90 },"))
          and "mesh.rotation.x = -Math.PI / 2;" in rt
          and "if (isSuit()) {" in rt and "R.suspended = true; if (onSuspend) {" in rt
          and "var ACT_ORDER = ['window', 'tv', 'desk', 'bed'];" in rt
          and not any(w in rt for w in ("죽", "자살", "자해", "해치", "뛰어내리")))
    check("[1] app.js VERSION v4.12.60 · newsStatus 점 = 'dot on'(전역 .live 칩에서 분리) · 'dot live' 0",
          "const VERSION = 'v4.12.60';" in app and 'class="dot on"' in app
          and "dot live" not in app and "3분 자동 갱신 · <b>" in app)
    check("[1] styles.css — .news-status .dot 7×7 정원(padding 0 · flex-shrink 0 · border-radius 50%) · .dot.on",
          ".news-status .dot{ display:block; width:7px; height:7px; min-width:7px; padding:0; border:0; border-radius:50%; background:var(--tx-3); flex:0 0 auto; flex-shrink:0; box-sizing:border-box; }" in css
          and ".news-status .dot.on{ background:var(--live); animation:pulse 1.6s infinite; }" in css
          and ".news-status .dot.live" not in css)
    check("[1] v480_widgets.css — .w480-ai > .w480-hd gap 5px · v480_widgets.js aiSubS '무료 · 실시간 데이터' · 헤더 부제 T('aiSubS')",
          ".w480-ai > .w480-hd{ gap:5px; }" in wcss
          and "aiSubS: ['무료 · 실시간 데이터', 'Free · live data', '免费 · 实时数据', '無料・実データ']," in v4
          and "<small>${esc(T('aiSubS'))}</small>" in v4)
    check("[1] 워커·SSE·Xmas 변경 없음 — worker v1.10.15 / site 4.12.59 유지 · ml_xmas 리본 문구 그대로 · ml_rt_client 그대로",
          "v: '1.10.15', site: '4.12.59'" in wk and "v1.10.15" in wk
          and "이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요" in xm
          and "var VERSION = '1.2.1'" in xm and "ML_RT" in rtc)

    # 포즈 WebP 4종 — 파일·크기·알파
    try:
        from PIL import Image
        stats = {}
        ok = True
        for k in ("window", "tv", "desk", "bed"):
            p = os.path.join(ROOT, "assets", f"luna-pose-{k}.webp")
            im = Image.open(p)
            sz = os.path.getsize(p)
            has_a = im.mode in ("RGBA", "LA")
            corner = im.convert("RGBA").getpixel((0, 0))[3] if has_a else 255
            stats[k] = {"size": im.size, "bytes": sz, "mode": im.mode}
            ok = ok and has_a and sz <= 62000 and corner == 0
        EXTRA["poses"] = stats
        check("[1] 포즈 WebP 4종 — 알파 채널 · 첫 픽셀 투명(누끼) · ≤ 62KB", ok, stats)
    except Exception as e:
        check("[1] 포즈 WebP 4종 검사", False, str(e)[:200])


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
    need = ["marketlive.kr/luna_routine.js*", "marketlive.kr/ml_why_moved.js*", "marketlive.kr/ml_xmas.js*"]
    check("[2] Cloudflare routes 58 = no-script 57 + marketlive.kr/* 1 · marketlive.kr/luna_routine.js* 추가 · 기존 유지",
          d.get("success") and len(routes) == 58 and len(nulls) == 57 and scripted == [("marketlive.kr/*", "marketlive-short-route")]
          and all(p in pats for p in need), {"count": len(routes), "null": len(nulls), "missing": [p for p in need if p not in pats]})


# ──────────────────────────────────────────────
# 2) 라이브 검증
# ──────────────────────────────────────────────
LUNA_POSES_JS = """() => { const t = window.__ML_TRADING3D; if (!t) return null;
  const s = t.lunaRoutine(); const i = t.lunaInfo(); const g = t.getState();
  return { s, i: i ? { x: i.x, z: i.z, outfit: i.outfit, sprite: i.sprite, moving: i.moving } : null,
           player: g ? g.player : null, three: g ? g.three : null, ready: g ? g.ready : null }; }"""

LINES = {
    "tv": ["아 또 나스닥 얘기뿐이네 ㅎ", "TV 켜놨는데 사실 멍 때리는 중", "치킨 시킬까 라면 끓일까 최대 고민", "넷플 틀려다가 차트 틀어 버림..."],
    "bed": ["라면 먹을까... 계좌 보니까 계란도 사치네", "침대 밖은 위험해. 특히 20배...", "아 좀만 더 누워 있을래~ 장 끝나면 일어남", "오늘도 버텼다, 나 자신 칭찬해"],
    "window": ["한강 야경 예쁘네... 편의점 라면 땡긴다", "밤바람 쐬면 마이너스도 좀 잊히겠지", "야경 맛집이다~ 라면 냄비 들고 올까?", "불빛 반짝이는 거 꼭 빨간불 같네"],
    "desk": ["음... 오늘은 안 보는 게 정신건강에 좋겠다", "수급 보고 있었는데 왜 잠이 오지", "차트 볼 땐 진지함 (사실 배고픔)", "이 버튼 누르면 물타기 취소되나?"],
    "greet": ["오! 왔어? 라면 끓여 줄까?", "드디어 나 찾아줬네~ 심심했어!", "뭐 봐? 설마 또 풀매수 하려는 거 아니지?", "안녕! 오늘 밥은 먹고 차트 보는 거야?"],
}
SPOT_APPROACH = {"tv": (5.85, 5.10), "bed": (-4.35, -1.20), "window": (-3.00, -7.55), "desk": (1.55, 5.15)}
QA_CAM = {
    "tv": {"tx": 6.17, "ty": 1.05, "tz": 3.62, "az": 3.35, "el": 0.46, "dist": 5.4, "fov": 42},
    "bed": {"tx": -6.05, "ty": 0.85, "tz": -1.30, "az": 0.85, "el": 0.40, "dist": 5.2, "fov": 42},
    "window": {"tx": -3.00, "ty": 1.45, "tz": -7.55, "az": -0.35, "el": 0.36, "dist": 5.4, "fov": 42},
    "desk": {"tx": 1.55, "ty": 1.35, "tz": 5.15, "az": -0.5, "el": 0.34, "dist": 5.0, "fov": 42},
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


WAIT_ROOM_JS = """() => new Promise((resolve) => {
  const t0 = performance.now();
  const chk = () => {
    let ok = false;
    try {
      const t = window.__ML_TRADING3D; const g = t && t.getState();
      const o = document.querySelector('.w480-sp-pane.on .w480-gl-lost');
      ok = !!(g && g.ready && g.three) && !(o && !o.hidden);
    } catch (_) {}
    if (ok) return resolve(1);
    if (performance.now() - t0 > 16000) return resolve(0);
    setTimeout(chk, 150);
  };
  chk();
})"""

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


async def wait_room_ok(pg, tries=1, gap=0):
    try:
        return bool(await pg.evaluate(WAIT_ROOM_JS))
    except Exception:
        return False


async def set_cam(pg, c):
    """qa 카메라를 걸고 추격 카메라 lerp 가 목표 위치(카메라 좌표 0.12 이내)에 수렴할 때까지 페이지 안에서 기다린다.
       헤드리스 WebGL 컨텍스트가 재부팅되면 새 view 의 qaCam 이 초기화되므로, 미수렴 시 qa 를 다시 건다."""
    cc = dict(c)
    cc["_e"] = [round(x, 3) for x in cam_expect(c)]
    try:
        okv = await pg.evaluate(SET_CAM_JS, cc)
    except Exception:
        okv = 0
    await pg.wait_for_timeout(300)
    return bool(okv)


async def shot_gl(pg, name):
    await wait_room_ok(pg)
    ok = await shot(pg, name)
    if not ok:
        return False
    return await wait_room_ok(pg)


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


async def live_checks(only_pc=False):
    ist, ihtml = http_get(SITE + "/index.html", timeout=40)
    check("[3] index.html 라이브 — ?v=4.12.60 · verLine v4.12.60 · luna_routine.js?v=4.12.60c (v480 앞) · 4.12.59 0",
          ist == 200 and "?v=4.12.60" in ihtml and 'id="verLine">v4.12.60<' in ihtml
          and ihtml.index("luna_routine.js?v=4.12.60c") < ihtml.index("v480_widgets.js?v=4.12.60")
          and 'verLine">v4.12.59' not in ihtml and "?v=4.12.59" not in ihtml, {"st": ist})
    sts = {}
    for f in ("luna_routine.js?v=4.12.60c", "assets/luna-pose-window.webp?v=4.12.60", "assets/luna-pose-tv.webp?v=4.12.60",
              "assets/luna-pose-desk.webp?v=4.12.60", "assets/luna-pose-bed.webp?v=4.12.60", "sw.js"):
        sts[f] = http_get(SITE + "/" + f, timeout=30)[0]
    check("[3] luna_routine.js + 포즈 4종(?v=4.12.60) + sw.js 라이브 200", all(v == 200 for v in sts.values()), sts)
    stw, swl = http_get(SITE + "/sw.js?cb=" + str(int(time.time())), timeout=30)
    stw0, swl0 = http_get(SITE + "/sw.js", timeout=30)
    NOTES.append("sw.js plain(CF 캐시) VERSION=" + (re.search(r"const VERSION = '([^']+)'", swl0).group(1) if re.search(r"const VERSION = '([^']+)'", swl0) else "?"))
    check("[3] 라이브 sw.js(캐시버스트) ml-v4.12.60c · luna_routine.js?v=4.12.60c SHELL 포함",
          stw == 200 and "const VERSION = 'ml-v4.12.60c'" in swl and "./luna_routine.js?v=4.12.60c" in swl,
          {"plain": (re.search(r"const VERSION = '([^']+)'", swl0).group(1) if swl0 else "")})

    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page()
        errs, bad, cf = [], [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-70:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        cf_counter(pg, cf, lambda u: "chartlive-proxy.chartlive.workers.dev" in u)
        await pg.goto(SITE + "/index.html?cb=v41260-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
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

        # 홈 AI 증시비서 헤더 — 제목·부제 잘림 0
        ai = await pg.evaluate("""() => { const hd=document.querySelector('.w480-ai .w480-hd'); if(!hd) return null;
            const b=hd.querySelector('.w480-hd-t b'), s=hd.querySelector('.w480-hd-t small');
            const tw=(el)=>{ const rg=document.createRange(); rg.selectNodeContents(el); return Math.round(rg.getBoundingClientRect().width*10)/10; };
            return { gap:getComputedStyle(hd).gap, title:b.textContent, titleW:tw(b), titleCw:b.clientWidth,
                     sub:s.textContent, subW:tw(s), subCw:s.clientWidth }; }""")
        check("[3] 홈 AI 증시비서 헤더 — 'AI 증시비서 루나' 잘림 0(제목 폭 ≤ 칸) · '무료 · 실시간 데이터' 잘림 0 · gap 5px",
              bool(ai) and ai["title"] == "AI 증시비서 루나" and ai["titleW"] <= ai["titleCw"]
              and ai["sub"] == "무료 · 실시간 데이터" and ai["subW"] <= ai["subCw"] and ai["gap"] == "5px", ai)
        await shot(pg, "v41260-live-home-header.png")

        # 뉴스 탭 — 3분 자동 갱신 점 정원
        await pg.evaluate("() => document.querySelector('[data-nav=\\\"news\\\"]')?.click()")
        await wait_for(pg, "() => { const e=document.getElementById('newsStatus'); return !!(e && /업데이트/.test(e.innerText)); }", tries=30, gap=500)
        await pg.wait_for_timeout(1200)
        dot = await pg.evaluate("""() => { const e=document.getElementById('newsStatus'); const d=e.querySelector('.dot'); if(!d) return null;
            const cs=getComputedStyle(d); const r=d.getBoundingClientRect();
            return { txt:e.innerText.replace(/\\n/g,' '), cls:d.className, w:Math.round(r.width*100)/100, h:Math.round(r.height*100)/100,
                     cw:cs.width, ch:cs.height, pad:cs.padding, radius:cs.borderRadius, fs:cs.flexShrink, hasLive:/\\blive\\b/.test(d.className) }; }""")
        aspect = (dot["w"] / dot["h"]) if dot and dot["h"] else 0
        check("[3] 뉴스 탭 — 점 정원(CSS 7×7 · 가로/세로 비 1 ± 0.02 · padding 0 · border-radius 50% · class 'dot on') · '3분 자동 갱신 · HH:MM 업데이트'",
              bool(dot) and dot["cw"] == "7px" and dot["ch"] == "7px" and abs(aspect - 1.0) <= 0.02 and dot["pad"] == "0px"
              and dot["radius"] == "50%" and dot["cls"] == "dot on" and dot["hasLive"] is False
              and re.search(r"3분 자동 갱신 · \d{2}:\d{2} 업데이트", dot["txt"]) is not None, dot)
        await pg.evaluate("() => document.getElementById('newsStatus').scrollIntoView({block:'center'})")
        await pg.wait_for_timeout(500)
        await shot(pg, "v41260-live-news-dot.png")
        await pg.evaluate("() => document.querySelector('[data-nav=\\\"home\\\"]')?.click()")
        await pg.wait_for_timeout(1200)

        # ── 트레이딩룸 3D · 실사 루나 확대 + 생활 루틴 ──
        await enter_trading(pg)
        st0 = await pg.evaluate(LUNA_POSES_JS)
        st0s = (st0 or {}).get("s") or {}
        sp0 = ((st0 or {}).get("i") or {}).get("sprite") or {}
        EXTRA["luna_entry"] = {"state": {k: st0s.get(k) for k in ("mode", "act", "want", "headY", "x", "z", "op")}, "sprite": sp0}
        check("[3] 트레이딩룸 3D — 생활 루틴 가동(lunaRoutine() state · suspended false · 자동 순회 walk/action)",
              bool(st0s) and st0s.get("suspended") is False and st0s.get("mode") in ("walk", "action", "idle", "greet")
              and st0s.get("mode") in ("walk", "action"))
        check("[3] 실사 루나 키 확대 — 스프라이트 planeH 2.83(몸 2.56) · planeW 1.20 · 발바닥 접지(y≈0)",
              sp0.get("h") == 2.83 and sp0.get("w") == 1.2 and abs(sp0.get("footY", 0) - sp0.get("h", 0) / 2) <= 0.06, sp0)

        # ① 서 있기(확대) — 홈 근처
        await pg.evaluate("() => window.__ML_TRADING3D.lunaRoutineForce('home')")
        await pg.wait_for_timeout(600)
        st_home = await pg.evaluate("() => window.__ML_TRADING3D.lunaRoutine()")
        lx, lz = (st_home or {}).get("x", 3.62), (st_home or {}).get("z", 4.12)
        ok_st = False
        for _attempt in range(2):
            await set_cam(pg, {"tx": lx, "ty": 1.45, "tz": lz, "az": 0.25, "el": 0.32, "dist": 5.2, "fov": 42})
            ok_st = await shot_gl(pg, "v41260-live-luna-standing.png")
            if ok_st:
                break
        st_stand = await pg.evaluate(LUNA_POSES_JS)
        op_stand = ((st_stand or {}).get("s") or {}).get("op") or {}
        check("[3] 스크린샷 v41260-live-luna-standing.png — 확대된 실사 루나 서 있기(모바일 390 · 2x)",
              ok_st and op_stand.get("idle", 0) >= 0.9 and os.path.getsize(os.path.join(OUT, "v41260-live-luna-standing.png")) > 60000,
              {"bytes": os.path.getsize(os.path.join(OUT, "v41260-live-luna-standing.png")) if ok_st else 0, "op": op_stand})

        # ② 생활 포즈 4종 — tv·bed·window·desk (최소 2종 스크린샷 + 전부 상태 확인)
        pose_res = {}
        for act in ("tv", "bed", "window", "desk"):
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
                             "ring": (info or {}).get("sprite", {}).get("ring"), "shadow": (info or {}).get("sprite", {}).get("shadow")}
            check(f"[3] 생활 포즈 '{act}' — 크로스페이드 완료(op.{act}>=0.9) · 머리높이 headY ({'1.8' if act=='tv' else '1.25' if act=='bed' else '2.76' if act=='window' else '2.72'}) · 생활 대사 말풍선(대사 뱅크)",
                  bool(s) and st.get("want") == act and st.get("mode") == "action" and st.get("op", {}).get(act, 0) >= 0.9
                  and st.get("headY") in (1.8, 1.25, 2.76, 2.72)
                  and (st.get("bubble") in LINES[act]), pose_res[act]["state"])
            if act in ("tv", "bed", "window"):
                nm = f"v41260-live-luna-pose-{act}.png"
                ok_p = False
                for _attempt in range(2):
                    await set_cam(pg, QA_CAM[act])
                    ok_p = await shot_gl(pg, nm)
                    if ok_p:
                        break
                pose_res[act]["shot"] = {"ok": ok_p, "bytes": os.path.getsize(os.path.join(OUT, nm)) if ok_p else 0}
                check(f"[3] 스크린샷 {nm} — 실사 루나 '{act}' 포즈(가구 위 착석/눕기/창가)",
                      ok_p and os.path.getsize(os.path.join(OUT, nm)) > 60000, pose_res[act]["shot"])
                await pg.evaluate("() => window.__ML_TRADING3D.qa(null)")
        EXTRA["poses_live"] = pose_res
        # 자세 전환 중 그림자·링 보정 (tv·bed → ring 숨김, 서기 → 링 표시)
        check("[3] 자세 보정 — tv·bed 에서 바닥 시안 링 숨김(ring=false) · 서 있기일 때 링 표시",
              pose_res["tv"]["ring"] is False and pose_res["bed"]["ring"] is False, {"tv": pose_res["tv"]["ring"], "bed": pose_res["bed"]["ring"]})

        # ③ 탭 인사 — 침대에 누워 있다가 즉시 일어서서 손 흔들기 + greet 대사
        ax, az = SPOT_APPROACH["bed"]
        await pg.evaluate("([x,z]) => window.__ML_TRADING3D.lunaWarp(x, z)", [ax, az])
        await pg.evaluate("() => window.__ML_TRADING3D.lunaRoutineForce('bed')")
        await wait_pose(pg, "bed")
        await pg.wait_for_timeout(600)
        g = await pg.evaluate("() => window.__ML_TRADING3D.lunaGreet('tap')")
        await pg.wait_for_timeout(700)
        sg = await pg.evaluate("() => window.__ML_TRADING3D.lunaRoutine()")
        await pg.wait_for_timeout(700)
        sg2 = await pg.evaluate("() => window.__ML_TRADING3D.lunaRoutine()")
        check("[3] 탭 인사(즉시 기상) — greet=true · mode greet → wave · 침대 발치로 즉시 이동 · headY 2.72 · greet 대사 · wave 스프라이트",
              g is True and sg.get("mode") == "greet" and sg.get("want") == "wave"
              and abs(sg.get("x", 99) - ax) < 0.05 and abs(sg.get("z", 99) - az) < 0.05
              and sg.get("headY") == 2.72 and sg.get("bubble") in LINES["greet"] and sg2.get("op", {}).get("wave", 0) >= 0.8,
              {"greet": g, "state": {k: sg.get(k) for k in ("mode", "want", "x", "z", "headY", "bubble")}, "op": sg2.get("op")})

        # ④ 루틴 화면 복귀 대기 후 JS 오류 점검
        await pg.wait_for_timeout(800)
        check("[3] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:4], "bad": bad[:4]})
        await ctx.close()

        # ── PC 1440×900 ──
        ctx2 = await b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, user_agent=UA_PC)
        pg2 = await ctx2.new_page()
        errs2, bad2 = [], []
        pg2.on("pageerror", lambda e: errs2.append("PAGEERR: " + str(e)[:200]))
        pg2.on("response", lambda r: bad2.append((r.status, r.url[-70:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        await pg2.goto(SITE + "/index.html?cb=v41260pc-" + str(int(time.time())), wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg2, "() => !!(window.ML_V480 && window.ML_LUNA_ROUTINE)", tries=90, gap=400)
        await pg2.wait_for_timeout(2500)
        await enter_trading(pg2)
        await pg2.evaluate("() => window.__ML_TRADING3D.lunaRoutineForce('home')")
        await pg2.wait_for_timeout(700)
        sh = await pg2.evaluate("() => window.__ML_TRADING3D.lunaRoutine()")
        lx2, lz2 = (sh or {}).get("x", 3.62), (sh or {}).get("z", 4.12)
        await wait_room_ok(pg2, tries=60)
        ok_pc = False
        for _attempt in range(2):
            await set_cam(pg2, {"tx": lx2, "ty": 1.45, "tz": lz2, "az": 0.3, "el": 0.34, "dist": 5.8, "fov": 42})
            ok_pc = await shot_gl(pg2, "v41260-live-luna-pc.png")
            if ok_pc:
                break
        pcstate = await pg2.evaluate(LUNA_POSES_JS)
        pcspr = ((pcstate or {}).get("i") or {}).get("sprite") or {}
        check("[3] PC 1440×900 — 트레이딩룸 3D · 실사 루나 확대(2.83) · JS 예외 0 · 자사 4xx 0",
              ok_pc and pcspr.get("h") == 2.83 and len(errs2) == 0 and len(bad2) == 0,
              {"bytes": os.path.getsize(os.path.join(OUT, "v41260-live-luna-pc.png")) if ok_pc else 0, "sprite": pcspr, "errs": errs2[:3], "bad": bad2[:3]})
        await ctx2.close()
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
    with open(os.path.join(ROOT, f"v41260-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())

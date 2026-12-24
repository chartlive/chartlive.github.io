#!/usr/bin/env python3
"""v4.12.55 검수 — 실사 루나 트레이딩룸 복귀 + 24H 초기 stale 격리

 1) 트레이딩룸 루나 — 인형 3D 캐릭터(tr3BuildLunaChar) 폐기 → 홈 화면과 같은 실사 루나 투명 컷아웃 빌보드
    · assets/luna-tr-santa.webp(서 있기) · luna-tr-santa-wave.webp(손 흔들기) · luna-tr-suit.webp(12/26 기본 정장)
    · PlaneGeometry + THREE.TextureLoader 투명 WebP(영상 0) · toneMapped=false · 발밑 그림자 + 시안 링
    · 빌보드(Y축만 카메라) · 걷기 바운스 · 인사/말할 때 손 흔들기 프레임 · 10스팟 보행 · 탭/시트/캡처 유지
 2) 24H 해외가 초기 stale 방지 — 캐시를 곧장 OV.items 에 넣지 않는다
    · fresh 확인 전 '불러오는 중'(스켈레톤+문구) · 실패 시에만 '직전 참고' 격리(경고·흐림·헤드라인/순위/캡처 제외)
    · ovFeedKey 는 캐시·stale 을 LIVE 로 승격하지 않음

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41255.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41255.py --live
"""
import argparse, asyncio, base64, functools, http.server, json, os, re, socketserver, threading, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8990
SITE = "https://marketlive.kr"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL = [], []
T0 = time.time()
WS_STUB = ("window.WebSocket = function(){ this.readyState=3; this.close=function(){}; this.send=function(){}; };"
           " window.WebSocket.OPEN=1; window.WebSocket.CONNECTING=0; window.WebSocket.CLOSED=3; window.WebSocket.CLOSING=2;")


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
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41255", "cache-control": "no-cache"})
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


def http_head(url, timeout=40):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41255", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, len(f.read())
    except urllib.error.HTTPError as e:
        return e.code, 0
    except Exception:
        return 0, 0


def png_size(p):
    try: return os.path.getsize(p)
    except Exception: return 0


async def wait_for(pg, expr, tries=40, gap=300):
    for _ in range(tries):
        try: v = await pg.evaluate(expr)
        except Exception: v = None
        if v: return v
        await pg.wait_for_timeout(gap)
    return None


def webp_alpha_info(rel):
    """투명 WebP RGBA 확인 — 양 끝 모서리 알파 0 · 불투명 픽셀 존재"""
    from PIL import Image
    import numpy as np
    im = Image.open(os.path.join(ROOT, rel))
    rgba = im.convert("RGBA")
    a = np.array(rgba)[:, :, 3]
    h, w = a.shape
    corners = [int(a[0, 0]), int(a[0, w - 1]), int(a[h - 1, 0]), int(a[h - 1, w - 1])]
    opaque = int((a > 200).sum())
    return {"mode": im.mode, "w": w, "h": h, "corners": corners, "opaque": opaque, "size": os.path.getsize(os.path.join(ROOT, rel)), "max": int(a.max())}


# ──────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────
def static_checks():
    idx = read("index.html"); sw = read("sw.js")
    check("index.html v4.12.55 — 스크립트 4개 ?v=4.12.55 · verLine v4.12.55 · 남은 4.12.54b 0",
          all(f'src="{f}?v=4.12.55"' in idx for f in ("v480_widgets.js", "v483_report.js", "ml_paper_trade.js", "app.js"))
          and '<p class="fine dim" id="verLine">v4.12.55</p>' in idx and "4.12.54b" not in idx
          and not re.search(r'(v480_widgets|v483_report|ml_paper_trade|app)\.js\?v=4\.12\.54"', idx))
    check("sw.js ml-v4.12.55 · SHELL app/v480/v483/paper ?v=4.12.55 · 루나 스프라이트 3종 SHELL 포함",
          "const VERSION = 'ml-v4.12.55';" in sw and "'./app.js?v=4.12.55'" in sw
          and "'./v480_widgets.js?v=4.12.55'" in sw and "'./v483_report.js?v=4.12.55'" in sw
          and "'./ml_paper_trade.js?v=4.12.55'" in sw
          and all(f"'./{p}?v=4.12.55'" in sw for p in ("assets/luna-tr-santa.webp", "assets/luna-tr-santa-wave.webp", "assets/luna-tr-suit.webp")))
    app = read("app.js"); v4 = read("v480_widgets.js"); wr = read("worker/index.js"); css = read("styles.css")
    check("버전 — app v4.12.55 · v480 4.12.55 · ASSET_V 4.12.55 · 워커는 변경 없음(v1.10.12 · site 4.12.54b)",
          "const VERSION = 'v4.12.55';" in app and "const VERSION = '4.12.55';" in v4
          and "const ASSET_V = '4.12.55';" in v4 and "v: '1.10.12', site: '4.12.54b'" in wr)

    # ① 루나 실사 컷아웃 빌보드
    check("[1] 인형 3D 캐릭터 폐기 — tr3BuildLunaChar 0건 · tr3BuildLunaBillboard 신설 · scene 에 세움",
          "function tr3BuildLunaChar" not in v4 and "tr3BuildLunaChar" not in v4
          and "function tr3BuildLunaBillboard(THREE, parent, opt)" in v4
          and "const luna = tr3BuildLunaBillboard(THREE, scene, { reducedMotion: lunaRM });" in v4)
    blk = v4[v4.index("function tr3BuildLunaBillboard"):v4.index("/* ── v4.10.0 · 3D 펜트하우스 트레이딩룸")]
    check("[1] 투명 WebP 스프라이트 — PlaneGeometry + TextureLoader · MeshBasicMaterial(toneMapped=false·alphaTest) · 영상/VideoTexture 0",
          "new THREE.PlaneGeometry(cfg.planeH * (cfg.w / cfg.h), cfg.planeH)" in blk
          and "new THREE.TextureLoader().load(sp.file + '?v=' + ASSET_V" in blk
          and "new THREE.MeshBasicMaterial({ map: tx, transparent: true" in blk
          and "m.toneMapped = false" in blk and "alphaTest: 0.01" in blk
          and "VideoTexture" not in blk and "createElement('video')" not in blk and "w480-tr3-vidsrc" not in blk)
    check("[1] 스프라이트 자산 — luna-tr-santa(280×660) · wave(280×660) · suit · 발바닥 y=0 보정(footGap) · 키 ≈1.84m(planeH 1.90)",
          "santa: { idle: 'assets/luna-tr-santa.webp', wave: 'assets/luna-tr-santa-wave.webp', w: 280, h: 660, planeH: 1.90, footGap: 8 / 660 }" in v4
          and "suit:  { idle: 'assets/luna-tr-suit.webp'" in v4
          and "mesh.position.set(0, cfg.planeH / 2 - cfg.footGap * cfg.planeH, 0);" in blk)
    try:
        al = {k: webp_alpha_info(f"assets/{k}") for k in ("luna-tr-santa.webp", "luna-tr-santa-wave.webp", "luna-tr-suit.webp")}
        ok_al = all(v["mode"] == "RGBA" and v["max"] > 200 and max(v["corners"]) == 0 and v["opaque"] > 5000 and v["size"] < 120000 for v in al.values())
    except Exception as e:
        al = {"err": str(e)[:120]}; ok_al = False
    check("[1] 스프라이트 RGBA 실측 — 3종 모두 알파 채널(모서리 알파 0 · 불투명 픽셀 >5000 · ≤120KB)", ok_al, al)
    check("[1] 12/1~12/25 산타 ↔ 12/26 정장 자동 — lunaOutfitKind 유지 · setOutfit/setWave 프레임 전환 · 호흡/바운스/그림자/링",
          "function lunaOutfitKind()" in v4 and "return (md >= 1201 && md <= 1225) ? 'santa' : 'suit';" in v4
          and "setWave(v) {" in blk and "curTexKey()" in blk
          and "const br = 1 + Math.sin(t * 1.7) * 0.007;" in v4 and "luna.shadow.scale.set(sh, sh, 1);" in v4
          and "luna.tilt.rotation.z = lunaCur.sway;" in v4)
    check("[1] 빌보드 — Y축만 카메라 방향(atan2 camera.pos − L) · 가까우면 플레이어 쪽 살짝 · setWave(인사/말하기)",
          "let yaw = Math.atan2(camera.position.x - L.x, camera.position.z - L.z);" in v4
          and "luna.g.rotation.y = lunaCur.yaw + spin;" in v4
          and "luna.setWave((inAct && (act === 'wave' || act === 'greet')) || talk);" in v4)
    check("[1] 10스팟 보행·터치·시트 유지 — LUNA_SPOTS 10 · lunaHit 2구 · lunaWarp/lunaOutfit API · dispose",
          "const LUNA_SPOTS = [" in v4 and "lunaWarp(x, z, dir)" in v4 and "lunaOutfit(kind) { try { return (view && view.lunaOutfit)" in v4
          and "disposeLunaChar" in v4 and "luna.g.add(m); lunaHit.push(m);" in v4)

    # ② 24H stale
    check("[2] 24H 초기 stale 격리 — ovLoadCache 는 OV.cache 보관만(OV.items 직접 대입 0) · freshAt/fromCache · ovUseCacheFallback",
          "OV.cache = { items: c.items, ts: num(c.ts) || c.t, usdkrw: num(c.usdkrw), t: c.t };" in app
          and "function ovUseCacheFallback()" in app and "function ovFreshItems()" in app
          and "function ovIsFresh()" in app and "freshAt: 0, fromCache: false, cache: null," in app)
    lc = app[app.index("function ovLoadCache()"):app.index("function ovUseCacheFallback()")]
    check("[2] ovLoadCache — 캐시를 실시간처럼 그리지 않음(OV.items 대입 0)", "OV.items" not in lc.replace("OV.items 에", "") and "OV.cache =" in lc)
    fk = app[app.index("function ovFeedKey()"):app.index("function ovLiveLabel(k)")]
    check("[2] ovFeedKey — 캐시·stale 을 LIVE 로 승격 0 (fromCache → wait/stale · !freshAt → wait/off)",
          "if (OV.fromCache) return OV.busy ? 'wait' : 'stale';" in fk and "if (!OV.freshAt) return OV.busy ? 'wait'" in fk)
    check("[2] 헤드라인(mini)·순위 — fresh 값만(ovFreshItems) · 직전 참고 경고(.ov-cachewarn) · 로딩(.ov-wait/.ov-skel) · 캡처 차단(capWait)",
          "const minis = (!open) ? ovFreshItems().slice(0, 3) : [];" in app
          and 'class="ov-cachewarn ov-cachewarn-top"' in app and ".ov-cachewarn" in css and ".ov-cachewarn-top" in css and ".ov-wait" in css and ".ov-list.is-cache .ov-t" in css
          and "if (!ovIsFresh()) { toast(ovS('capWait')); return; }" in app
          and "if (OV.busy || !OV.err) return `<div class=\"ov-skel\"" in app)
    check("[2] 4개국어 문구 — waitT·cacheWarn·cacheB·capWait", all(f"{k}:" in app for k in ("waitT", "cacheWarn", "cacheB", "capWait")) and app.count("cacheWarn:") == 4)


# ──────────────────────────────────────────────
# 2) 브라우저 공용
# ──────────────────────────────────────────────
async def hide_flash(pg):
    try:
        await pg.evaluate("() => { const t = document.getElementById('mlHotToast'); if (t) { t.classList.remove('on'); t.style.display = 'none'; } }")
    except Exception: pass


async def enter_world(pg):
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1100)
    await pg.evaluate("() => { const b = document.querySelector('[data-hub3d=\"trading\"]'); if (b) b.click(); else if (window.__ML_SPACES) window.__ML_SPACES.switchTo('trading'); }")
    await wait_for(pg, "() => !!window.__ML_SPACES", tries=40, gap=300)
    await pg.wait_for_function("() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState(); return !!(s && s.ready && s.three); }", timeout=60000)
    await pg.wait_for_timeout(1300)



async def take_shot(pg, path, clip=None, tries=4):
    """스크린샷 재시도 — 헤드리스 WebGL 컨텍스트 로스트/일시 프로토콜 오류 대비"""
    for _ in range(tries):
        try:
            if clip: await pg.screenshot(path=path, clip=clip)
            else: await pg.screenshot(path=path)
            return True
        except Exception:
            await pg.wait_for_timeout(1000)
    return False


async def wait_room_ok(pg, tries=40):
    """WebGL 컨텍스트 로스트(헤드리스 다중 컨텍스트) 복구 대기 — 장면 ready · '다시 불러오는 중' 덮개 없음"""
    for _ in range(tries):
        ok = await pg.evaluate("""() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState();
            const o = document.querySelector('.w480-sp-pane.on .w480-gl-lost'); const vis = !!(o && !o.hidden);
            return !!(s && s.ready && s.three) && !vis; }""")
        if ok: return True
        await pg.wait_for_timeout(500)
    return False


async def stage_rect(pg):
    return await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); if (!e) return null; const r = e.getBoundingClientRect(); return { x: Math.max(0, r.left), y: Math.max(0, r.top), width: r.width, height: r.height }; }")


async def luna_flow(pg, tag, shot=None, shot_suit=None, capshot=None, do_cap=True):
    li = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo()")
    vids = await pg.evaluate("() => document.querySelectorAll('.w480-tr3-vidsrc, .w480-sp-pane.on video').length")
    tagt = await pg.evaluate("() => { const e = document.querySelector('.w480-tr3-luna-tag'); return e ? { t: e.textContent.trim(), vis: getComputedStyle(e).visibility } : null; }")
    sp = (li or {}).get("sprite") or {}
    ok_info = (bool(li) and li.get("source") == "sprite" and li.get("has") is False and li.get("useVideoTex") is False
               and li.get("outfit") == "santa" and sp.get("key") == "santa" and sp.get("visible") is True and sp.get("loaded") is True
               and abs((sp.get("h") or 0) - 1.9) < 0.02 and abs((sp.get("w") or 0) - 0.81) < 0.03
               and sp.get("shadow") is True and sp.get("ring") is True and vids == 0
               and bool(tagt) and tagt.get("vis") == "visible" and "루나" in (tagt.get("t") or ""))
    check(f"[{tag}] 루나 실사 빌보드 — source sprite · 영상 0 · 산타(오늘 12/24) · 키 1.90m · 그림자·시안링 · 이름표 보임",
          ok_info, {"info": {k: li.get(k) for k in ("outfit", "source", "has", "useVideoTex", "yaw", "camYaw", "billYawErr", "bounce")}, "sprite": sp, "vids": vids, "tag": tagt})
    check(f"[{tag}] 빌보드 카메라 추적 — billYawErr < 0.4rad (Y축만 카메라 쪽)",
          bool(li) and (li.get("billYawErr") or 9) < 0.4, {"yaw": li.get("yaw") if li else None, "camYaw": li.get("camYaw") if li else None, "err": li.get("billYawErr") if li else None})

    # 10스팟 보행 — 방을 열자마자 집(비서석)에서 스팟으로 걷는다 (warp 전에 측정)
    p0 = await pg.evaluate("() => window.__ML_TRADING3D.lunaPos()")
    moved = False; p1 = p0
    for _ in range(40):
        await pg.wait_for_timeout(500)
        p1 = await pg.evaluate("() => window.__ML_TRADING3D.lunaPos()")
        if abs(p1["x"] - p0["x"]) + abs(p1["z"] - p0["z"]) > 0.15 or p1.get("moving"):
            moved = True; break
    check(f"[{tag}] 루나 자유 보행 — 집(비서석)에서 스팟으로 이동(moving)", moved, {"p0": p0, "p1": p1})

    # 카메라 회전(qa) → 루나 Y 회전 따라옴 (빌보드)
    await pg.evaluate("() => { try { window.__ML_TRADING3D.lunaWarp(2.3, 6.55, 0.0); } catch (_) {} }")
    await pg.wait_for_timeout(900)
    y0 = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo().yaw")
    await pg.evaluate("() => { try { window.__ML_TRADING3D.qa({ tx: 2.3, ty: 1.1, tz: 6.55, az: 2.2, el: 0.34, dist: 4.4, fov: 30 }); } catch (_) {} }")
    after = {"yaw": y0, "err": 9}
    for _ in range(24):
        await pg.wait_for_timeout(500)
        after = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { yaw: i.yaw, camYaw: i.camYaw, err: i.billYawErr }; }")
        if (after.get("err") or 9) < 0.3 and abs((after.get("yaw") or 0) - (y0 or 0)) > 0.4: break
    await pg.evaluate("() => { try { window.__ML_TRADING3D.qa(null); } catch (_) {} }")
    await pg.wait_for_timeout(900)
    check(f"[{tag}] 빌보드 — 카메라를 돌리면 루나도 Y축으로 따라 돈다",
          abs((after.get("yaw") or 0) - (y0 or 0)) > 0.4 and (after.get("err") or 9) < 0.4, {"y0": y0, "after": after})

    # 야간 테마 + 주인공 옆 → 스크린샷
    await pg.evaluate("() => { const b = document.querySelector('[data-tr3theme=\"night\"]'); if (b) b.click(); }")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { try { window.__ML_TRADING3D.lunaWarp(2.3, 6.55, 0.0); } catch (_) {} }")
    await pg.wait_for_timeout(1100)
    await wait_room_ok(pg)
    await pg.wait_for_timeout(400)
    stg = await stage_rect(pg)
    if shot and stg:
        await take_shot(pg, os.path.join(OUT, shot), clip=stg)
        check(f"[{tag}] 스크린샷 {shot} — 실사 루나(발밑 그림자·투명 배경·이름표)", png_size(os.path.join(OUT, shot)) > 60000, {"png": png_size(os.path.join(OUT, shot))})

    # 인사(wave) → 손 흔들기 프레임 / 말하기(talk) → 손 흔들기 프레임
    await pg.evaluate("() => window.__ML_TRADING3D.lunaAct('wave')")
    wave_key = None
    for _ in range(10):
        await pg.wait_for_timeout(250)
        wave_key = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo().sprite.key")
        if wave_key == "santa-wave": break
    check(f"[{tag}] 인사 리액션 — 산타 '손 흔들기' 실사 프레임(santa-wave) 전환", wave_key == "santa-wave", {"key": wave_key})
    back = None
    for _ in range(40):
        await pg.wait_for_timeout(400)
        back = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { k: i.sprite.key, act: i.act, el: i.actEl, dur: i.actDur }; }")
        if back.get("k") == "santa": break
    check(f"[{tag}] 인사 끝 — 서 있는 프레임(santa)으로 복귀", bool(back and back.get("k") == "santa"), back)
    await pg.evaluate("() => { try { window.__ML_TRADING3D.lunaClip('talk'); window.__ML_TRADING3D.lunaWarp(2.3, 6.55, 0.0); } catch (_) {} }")
    await pg.wait_for_timeout(350)
    tk = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo().sprite.key")
    check(f"[{tag}] 말하기(talk) — 손 흔들기 프레임으로 반응", tk == "santa-wave", {"key": tk})
    for _ in range(30):
        await pg.wait_for_timeout(400)
        if await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo().sprite.key") == "santa": break

    # 정장(12/26) 전환 — localStorage override(ml.v480.lunaOutfit='suit') 로 5초 자동 체크와 충돌 없이 고정 후 원복
    await pg.evaluate("() => { try { localStorage.setItem('ml.v480.lunaOutfit', JSON.stringify('suit')); } catch (_) {} }")
    so = await pg.evaluate("() => window.__ML_TRADING3D.lunaOutfit('suit')")
    await pg.wait_for_timeout(900)
    li2 = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo()")
    sp2 = (li2 or {}).get("sprite") or {}
    check(f"[{tag}] 12/26 기본 정장 — suit 스프라이트로 자동/수동 전환(loaded·visible · 0.77×1.93m)",
          so == "suit" and (li2 or {}).get("outfit") == "suit" and sp2.get("key") == "suit" and sp2.get("visible") is True and sp2.get("loaded") is True,
          {"outfit": (li2 or {}).get("outfit"), "sprite": sp2})
    if shot_suit:
        stg2 = await stage_rect(pg)
        if stg2: await take_shot(pg, os.path.join(OUT, shot_suit), clip=stg2)
    await pg.evaluate("() => { try { localStorage.setItem('ml.v480.lunaOutfit', JSON.stringify('santa')); } catch (_) {} }")
    await pg.evaluate("() => window.__ML_TRADING3D.lunaOutfit('santa')")
    await pg.wait_for_timeout(400)

    # 코인/하트 이펙트 · 터치 → 시트
    await pg.evaluate("() => window.__ML_TRADING3D.lunaAct('heart')")
    hearts = 0
    for _ in range(8):
        await pg.wait_for_timeout(250)
        hearts = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo().hearts")
        if hearts > 0: break
    check(f"[{tag}] 하트 리액션 — 하트 스프라이트 표시", hearts > 0, {"hearts": hearts})
    for _ in range(20):
        await pg.wait_for_timeout(300)
        el = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return i.actEl >= i.actDur; }")
        if el: break
    await pg.evaluate("() => { try { window.__ML_TRADING3D.lunaAct('coin'); } catch (_) {} }")
    coin = False
    for _ in range(8):
        await pg.wait_for_timeout(250)
        coin = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo().coinVisible")
        if coin: break
    check(f"[{tag}] 동전 던지기 — 동전 표시", bool(coin), {"coinVisible": coin})
    sheet = await pg.evaluate("() => { try { window.__ML_TRADING3D.lunaOpen('main'); } catch (_) {} const s = document.querySelector('.w480-luna-sheet'); return s ? { hidden: s.hidden, open: !s.hidden } : null; }")
    await pg.wait_for_timeout(400)
    stt = await pg.evaluate("() => window.__ML_TRADING3D.lunaState()")
    check(f"[{tag}] 터치 → AI 비서 시트 연동 — lunaOpen 시트 표시·상태 open", bool(sheet and sheet.get("open")) and bool(stt and stt.get("open")), {"sheet": sheet, "open": stt.get("open") if stt else None})
    await pg.evaluate("() => { try { window.__ML_TRADING3D.lunaClose(); } catch (_) {} }")
    await pg.wait_for_timeout(400)

    # 캡처 카드 — 동전·하트 연출이 끝나고 서 있는 자세로 돌아온 뒤 캡처
    if do_cap:
        try:
            for _ in range(100):
                await pg.wait_for_timeout(400)
                idle = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return (!i.act || i.actEl >= i.actDur) && !i.coinVisible && i.hearts === 0; }")
                if idle: break
            await pg.evaluate("() => { try { window.__ML_TRADING3D.lunaWarp(2.3, 6.55, 0.0); } catch (_) {} }")
            await pg.wait_for_timeout(700)
            await pg.click(".w480-sp-pane.on .w480-pr-capbtn", timeout=6000)
            await pg.wait_for_timeout(2600)
            card = await pg.evaluate("""() => { const it = (typeof CAP !== 'undefined' && CAP.items && CAP.items[0]) || null; const cv = it && it.canvas;
                return cv ? { w: cv.width, h: cv.height, text: (CAP.text || '').slice(0, 120), blob: it.blob ? it.blob.size : 0 } : null; }""")
            imgel = await pg.query_selector("#capImg")
            if imgel and capshot:
                try: await imgel.screenshot(path=os.path.join(OUT, capshot))
                except Exception: pass
            check(f"[{tag}] 트레이딩룸 캡처(snapCard) — 1080×1400 · '개인 트레이딩룸' 1개 · 실사 루나 포함 캡처",
                  bool(card) and card.get("w") == 1080 and card.get("h") == 1400 and (card.get("text") or "").count("개인 트레이딩룸") == 1 and card.get("blob", 0) > 30000,
                  {"card": card, "png": png_size(os.path.join(OUT, capshot)) if capshot else None})
            await pg.evaluate("() => { try { closeCapModal(); } catch (_) {} }")
            await pg.wait_for_timeout(400)
        except Exception as e:
            check(f"[{tag}] 트레이딩룸 캡처(snapCard)", False, {"err": str(e)[:160]})


async def home_ov_fresh(pg, tag, shot=None):
    ok = await wait_for(pg, "() => (typeof OV !== 'undefined') && OV.freshAt > 0 && OV.items.length > 0", tries=80, gap=300)
    await pg.wait_for_timeout(900)
    s = await pg.evaluate("""() => { const w = document.querySelector('#hOvWrap'); if (!w) return null;
        const mini = w.querySelector('.ov-mini'); const cw = w.querySelector('.ov-cachewarn');
        return { items: OV.items.length, freshAt: OV.freshAt > 0, fromCache: OV.fromCache, fresh: ovIsFresh(), feed: ovFeedKey(),
          mini: !!mini, miniN: mini ? mini.children.length : 0, warn: !!cw, skel: !!w.querySelector('.ov-skel'), tiles: w.querySelectorAll('.ov-t').length,
          liveChip: (w.querySelector('.ov-live') || {}).getAttribute ? w.querySelector('.ov-live').getAttribute('data-ovlive') : '',
          firstPct: (() => { const r = ovFreshItems()[0]; return r ? r.pct : null; })() }; }""")
    await pg.evaluate("() => { const w = document.querySelector('#hOvWrap'); if (w) { w.style.scrollMarginTop = '170px'; w.scrollIntoView({ block: 'start' }); } }")
    await pg.wait_for_timeout(500)
    if shot:
        await take_shot(pg, os.path.join(OUT, shot))
    ok2 = (bool(ok) and bool(s) and s.get("items", 0) >= 20 and s.get("fresh") is True and s.get("fromCache") is False
           and s.get("feed") == "live" and s.get("warn") is False and s.get("tiles", 0) > 0
           and (s.get("miniN", 0) in (0, 3)))
    check(f"[{tag}] 24H 초기 정상 로딩 — fresh 확인 후 LIVE · 직전 참고 경고 0 · 타일 {s.get('tiles') if s else '?'}종 · 미니 헤드라인 {s.get('miniN') if s else '?'}",
          ok2, s)
    return s


# ──────────────────────────────────────────────
# 3) 로컬 브라우저
# ──────────────────────────────────────────────
async def local_browser():
    serve(ROOT)
    base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        b = await p.chromium.launch()
        # ── 390 모바일: 24H 정상 → 트레이딩룸 루나·캡처
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page(); errs, bad4 = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:180]))
        pg.on("response", lambda r: bad4.append((r.status, r.url[:100])) if r.status >= 400 and ("127.0.0.1" in r.url or "chartlive-proxy" in r.url) else None)
        await pg.add_init_script(WS_STUB)
        await pg.goto(base, wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.ML_V480 && window.__ml)", tries=80, gap=300)
        await pg.wait_for_timeout(1200)
        await hide_flash(pg)
        await home_ov_fresh(pg, "로컬390", "v41255-local-24h-fresh.png")
        await enter_world(pg)
        await luna_flow(pg, "로컬390", shot="v41255-local-trading-luna-real.png", shot_suit="v41255-local-trading-luna-suit.png", capshot="v41255-local-cap-trading-real.png")
        check("[로컬390] JS 예외 0", not errs, errs[:4])
        check("[로컬390] 자사·워커 4xx 0", not bad4, bad4[:5])
        await ctx.close()
        await b.close()
        b = await p.chromium.launch()          # v4.12.55 · PC 는 새 브라우저(헤드리스 GL 컨텍스트 누적 방지)

        # ── 1440 PC: 트레이딩룸 루나
        ctx = await b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, user_agent=UA_M)
        pg = await ctx.new_page(); errs2, bad42 = [], []
        pg.on("pageerror", lambda e: errs2.append(str(e)[:180]))
        pg.on("response", lambda r: bad42.append((r.status, r.url[:100])) if r.status >= 400 and ("127.0.0.1" in r.url or "chartlive-proxy" in r.url) else None)
        await pg.add_init_script(WS_STUB)
        await pg.goto(base, wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.ML_V480 && window.__ml)", tries=80, gap=300)
        await pg.wait_for_timeout(1200)
        await enter_world(pg)
        await luna_flow(pg, "로컬1440", shot="v41255-local-trading-luna-real-pc.png", do_cap=False)
        check("[로컬1440] JS 예외 0", not errs2, errs2[:4])
        check("[로컬1440] 자사·워커 4xx 0", not bad42, bad42[:5])
        await ctx.close()
        await b.close()


async def stale_scenarios():
    """24H 초기 stale 격리 — (A) 캐시+네트워크 실패 → '직전 참고' / (B) 캐시+느린 성공 → '불러오는 중' 후 새 값"""
    serve(ROOT)
    base = f"http://127.0.0.1:{PORT}/index.html"
    now_ms = int(time.time() * 1000)
    old = now_ms - 61 * 60 * 1000
    base_item = {"code": "005930", "ko": "삼성전자", "en": "Samsung Electronics", "group": "kr", "unit": "krw", "digits": 0,
                 "price": 178900, "krw": 178900, "pt": None, "usd": 100.0, "pct": 3.05, "prevClose": 173600,
                 "prevCloseUnit": "KRW", "p24": 3.05, "ex": "Gate", "basis": "close"}
    cache = {"t": old, "ts": old, "usdkrw": 1337.5,
             "items": [dict(base_item), dict(base_item, code="000660", ko="SK하이닉스", en="SK hynix", price=987654, pct=-9.99)]}
    init_cache = "try{ localStorage.setItem('ml.ov.cache.2', %s); }catch(e){}" % json.dumps(json.dumps(cache))
    async with async_playwright() as p:
        b = await p.chromium.launch()
        # (A) 캐시 + 워커·OKX 실패 → 직전 참고 격리
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:180]))
        await pg.add_init_script(WS_STUB)
        await pg.add_init_script(init_cache)
        async def fail_ref(route):
            await route.fulfill(status=502, content_type="application/json", body='{"ok":false,"error":"simulated"}')
        async def fail_okx(route):
            await route.fulfill(status=502, body="fail")
        await pg.route("**/kr/overseas-ref*", fail_ref)
        await pg.route("**okx.com**", fail_okx)
        await pg.goto(base, wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.ML_V480 && window.__ml)", tries=80, gap=300)
        await wait_for(pg, "() => OV.fromCache === true", tries=40, gap=300)
        await pg.wait_for_timeout(1500)
        await hide_flash(pg)
        s = await pg.evaluate("""() => { const w = document.querySelector('#hOvWrap'); const cw = w && w.querySelector('.ov-cachewarn');
            const live = w && w.querySelector('.ov-live');
            return { fromCache: OV.fromCache, freshAt: OV.freshAt, items: OV.items.length, feed: ovFeedKey(), fresh: ovIsFresh(),
              mini: !!(w && w.querySelector('.ov-mini')), warn: !!cw, warnTxt: cw ? cw.textContent.slice(0, 70) : '',
              listCache: !!(w && w.querySelector('.ov-list.is-cache')), liveChip: live ? live.getAttribute('data-ovlive') : '',
              tiles: w ? w.querySelectorAll('.ov-t').length : 0, hasStale: w ? w.textContent.includes('3.05%') : null,
              freshItems: ovFreshItems().length }; }""")
        check("[24H-A] 캐시+실패 → '직전 참고' 격리 — fromCache · feed stale(≠live) · 미니 헤드라인 0 · 경고 표시 · ovFreshItems 0",
              bool(s) and s.get("fromCache") is True and s.get("fresh") is False and s.get("feed") == "stale" and s.get("liveChip") != "live"
              and s.get("mini") is False and s.get("warn") is True and s.get("listCache") is True and s.get("freshItems") == 0
              and s.get("warnTxt", "").startswith("⏳ 직전 참고값") and s.get("tiles", 0) == 2, s)
        await pg.evaluate("() => { const w = document.querySelector('#hOvWrap'); if (w) { w.style.scrollMarginTop = '170px'; w.scrollIntoView({ block: 'start' }); } }")
        await pg.wait_for_timeout(400)
        await take_shot(pg, os.path.join(OUT, "v41255-local-24h-cache.png"))
        cap = await pg.evaluate("""async () => { try { await ovCapture(''); } catch (e) { return 'ERR ' + e; }
            await new Promise((r) => setTimeout(r, 250)); const t = document.querySelector('.toast'); return t ? t.textContent : ''; }""")
        check("[24H-A] 직전 참고값 캡처 차단 — '실시간 값을 불러온 뒤 캡처할 수 있어요' 토스트 · 캡처 실행 0",
              "캡처" in (cap or "") and ("불러온" in (cap or "")), (cap or "")[:80])
        check("[24H-A] JS 예외 0", not errs, errs[:3])
        await ctx.close()

        # (B) 캐시 + 느린 성공 → 로딩 중엔 옛 값 0, 도착 후 fresh 로 교체
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page(); errs2 = []
        pg.on("pageerror", lambda e: errs2.append(str(e)[:180]))
        await pg.add_init_script(WS_STUB)
        await pg.add_init_script(init_cache)
        async def slow_ref(route):
            await asyncio.sleep(2.6)
            await route.continue_()
        await pg.route("**/kr/overseas-ref*", slow_ref)
        await pg.route("**okx.com**", fail_okx)
        await pg.goto(base, wait_until="domcontentloaded", timeout=60000)
        saw = []
        loaded = False
        for _ in range(60):
            await pg.wait_for_timeout(250)
            st = await pg.evaluate("""() => { const w = document.querySelector('#hOvWrap'); if (!w) return null;
                return { items: OV.items.length, fresh: OV.freshAt > 0, busy: OV.busy, feed: ovFeedKey(),
                  mini: !!w.querySelector('.ov-mini'), skel: !!w.querySelector('.ov-skel'), wait: !!w.querySelector('.ov-wait'),
                  empty: !!w.querySelector('.ov-empty'), warn: !!w.querySelector('.ov-cachewarn'), stale: w.textContent.includes('3.05%') }; }""")
            if st:
                saw.append(st)
                if st.get("fresh") and st.get("items"):
                    loaded = True; break
        during = [x for x in saw if not x.get("fresh")]
        ok_during = bool(during) and all((x.get("feed") == "wait" and x.get("mini") is False and x.get("stale") is False and (x.get("skel") or x.get("wait")) and x.get("empty") is False and x.get("warn") is False) for x in during)
        check("[24H-B] 캐시+로딩 중 — '불러오는 중'(스켈레톤·문구) · 옛 3.05% 값 0 · 미니 헤드라인 0 · LIVE 0",
              ok_during, {"samples": len(during), "first": during[0] if during else None})
        await pg.wait_for_timeout(700)
        fin = await pg.evaluate("""() => { const w = document.querySelector('#hOvWrap'); return { items: OV.items.length, freshAt: OV.freshAt > 0, fromCache: OV.fromCache,
            feed: ovFeedKey(), mini: !!(w && w.querySelector('.ov-mini')), warn: !!(w && w.querySelector('.ov-cachewarn')), stale: w ? w.textContent.includes('3.05%') : null }; }""")
        check("[24H-B] 로딩 완료 — fresh 값으로 교체 · 미니 헤드라인 표시 · 옛 캐시값 0 · 경고 0",
              loaded and bool(fin) and fin.get("freshAt") and fin.get("fromCache") is False and fin.get("feed") == "live"
              and fin.get("mini") is True and fin.get("warn") is False and fin.get("stale") is False and fin.get("items", 0) >= 20, fin)
        check("[24H-B] JS 예외 0", not errs2, errs2[:3])
        await ctx.close()
        await b.close()


# ──────────────────────────────────────────────
# 4) 라이브 검증 (--live)
# ──────────────────────────────────────────────
async def live_checks():
    ts = str(int(time.time()))
    st, health = http_json(WORKER + "/health")
    check("라이브 /health — 워커 v1.10.12 · site 4.12.54b 유지(워커 변경 없음)",
          st == 200 and isinstance(health, dict) and health.get("v") == "1.10.12" and health.get("site") == "4.12.54b",
          {k: health.get(k) for k in ("v", "site")} if isinstance(health, dict) else health)
    st, idx = http_get(SITE + "/?nocache=" + ts)
    check("라이브 index.html — ?v=4.12.55 스크립트 4개 · verLine v4.12.55",
          st == 200 and all(f'src="{f}?v=4.12.55"' in idx for f in ("v480_widgets.js", "v483_report.js", "ml_paper_trade.js", "app.js"))
          and 'id="verLine">v4.12.55<' in idx)
    st, sw = http_get(SITE + "/sw.js?nocache=" + ts)
    check("라이브 sw.js — ml-v4.12.55 · SHELL ?v=4.12.55 · 루나 스프라이트 3종",
          st == 200 and "ml-v4.12.55" in sw and "./app.js?v=4.12.55" in sw and "./assets/luna-tr-santa.webp?v=4.12.55" in sw)
    st, apptxt = http_get(SITE + "/app.js?v=4.12.55")
    st2, v4txt = http_get(SITE + "/v480_widgets.js?v=4.12.55")
    check("라이브 스크립트 2종 200 — app v4.12.55 · v480 4.12.55 · tr3BuildLunaBillboard 포함",
          st == 200 and st2 == 200 and "const VERSION = 'v4.12.55';" in apptxt and "tr3BuildLunaBillboard" in v4txt
          and "ovUseCacheFallback" in apptxt and "tr3BuildLunaChar" not in v4txt)
    sts = [http_head(f"{SITE}/assets/{n}?v=4.12.55") for n in ("luna-tr-santa.webp", "luna-tr-santa-wave.webp", "luna-tr-suit.webp")]
    check("라이브 루나 스프라이트 3종 200 (투명 WebP · ?v=4.12.55)",
          all(s[0] == 200 and s[1] > 10000 for s in sts), sts)

    async with async_playwright() as p:
        b = await p.chromium.launch()
        # 390 모바일 라이브
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M)
        pg = await ctx.new_page(); errs, bad4 = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:180]))
        def _resp(r):
            if r.status >= 400 and ("marketlive.kr" in r.url or "chartlive-proxy" in r.url):
                bad4.append((r.status, r.url[:110]))
        pg.on("response", _resp)
        await pg.goto(SITE + "/", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.ML_V480 && window.__ml)", tries=80, gap=300)
        await pg.wait_for_timeout(1500)
        await hide_flash(pg)
        await home_ov_fresh(pg, "라이브390", "v41255-live-24h-fresh.png")
        await enter_world(pg)
        await luna_flow(pg, "라이브390", shot="v41255-live-trading-luna-real.png", capshot="v41255-live-cap-trading-real.png")
        check("라이브390 JS 예외 0", not errs, errs[:4])
        check("라이브390 자사 4xx 0", not bad4, bad4[:5])
        await ctx.close()
        await b.close()
        b = await p.chromium.launch()          # v4.12.55 · PC 는 새 브라우저(헤드리스 GL 컨텍스트 누적 방지)

        # 1440 PC 라이브
        ctx = await b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, user_agent=UA_M)
        pg = await ctx.new_page(); errs2, bad42 = [], []
        pg.on("pageerror", lambda e: errs2.append(str(e)[:180]))
        pg.on("response", lambda r: bad42.append((r.status, r.url[:110])) if r.status >= 400 and ("marketlive.kr" in r.url or "chartlive-proxy" in r.url) else None)
        await pg.goto(SITE + "/", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.ML_V480 && window.__ml)", tries=80, gap=300)
        await pg.wait_for_timeout(1500)
        await enter_world(pg)
        await luna_flow(pg, "라이브1440", shot="v41255-live-trading-luna-real-pc.png", do_cap=False)
        check("라이브1440 JS 예외 0", not errs2, errs2[:4])
        check("라이브1440 자사 4xx 0", not bad42, bad42[:5])
        await ctx.close()
        await b.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--only", default="", help="local | stale | live (부분 실행)")
    args = ap.parse_args()
    static_checks()
    if args.only in ("", "local") and not args.live: await local_browser()
    if args.only in ("", "stale") and not args.live: await stale_scenarios()
    if args.live and args.only in ("", "live"): await live_checks()
    print(f"\n=== v4.12.55 검수: PASS {len(PASS)} · FAIL {len(FAIL)} · {time.time() - T0:.0f}s ===")
    if FAIL:
        print("실패 항목:")
        for f in FAIL: print("  -", f)


if __name__ == "__main__":
    asyncio.run(main())

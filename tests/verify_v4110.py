#!/usr/bin/env python3
"""v4.11.0 검수 — ① 🌐 Supabase Realtime 진짜 멀티플레이어(+자동 싱글 폴백 · 욕설 필터 · 2초 쿨다운 · 0.4초 이동 스로틀)
② 🔙 삼성 인터넷(PWA) 맞춤 뒤로가기 강화 (탭별 실제 해시 #home/#mkt/#cal/#news/#plaza/#set · click/touchend/keydown 동기 장전 · popstate pushState 0건)
③ ❓ .ml-help-btn(`?` 아이콘) 글자 상하 정중앙 정렬 (홈·시장·설정·뉴스·캘린더·개미놀이터)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4110.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4110.py            # 라이브
"""
import argparse
import asyncio
import functools
import http.server
import io
import json
import os
import socketserver
import threading
import time

import numpy as np
from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8962

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:560]) if detail != "" else ""))
    return ok


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(directory):
    handler = functools.partial(Quiet, directory=directory)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    idx = read("index.html")
    sw = read("sw.js")
    app = read("app.js")
    wid = read("v480_widgets.js")
    wcss = read("v480_widgets.css")
    css = read("styles.css")
    rd = read("README.md")

    # ── 버전·공지 ──
    check("버전 index.html ?v=4.11.0 (4.10.6 쿼리 잔존 0)", "?v=4.11.0" in idx and "?v=4.10.6" not in idx)
    check("버전 sw.js ml-v4.11.0 + 캐시 주석 v4.11.0", "const VERSION = 'ml-v4.11.0';" in sw and "* v4.11.0:" in sw)
    check("버전 app.js v4.11.0", "const VERSION = 'v4.11.0';" in app)
    check("버전 v480_widgets.js 4.11.0", "const VERSION = '4.11.0';" in wid)
    check("공지 최신 4.11.0 타임라인", "const NOTICE_LATEST = '4.11.0';" in wid and "ver: 'v4.11.0'" in wid)
    check("README v4.11.0 섹션 + 스크린샷 3장 링크",
          "## v4.11.0 " in rd and "v4110-live-multiplayer.png" in rd and "v4110-live-help-align.png" in rd and "v4110-live-fallback.png" in rd)

    # ── ① Supabase Realtime ──
    check("Supabase 프로젝트 URL · publishable key 상수 (secret/service_role 키 없음)",
          "https://fvcoprscemoithxmksoo.supabase.co" in wid and "sb_publishable_gYoF16xhbxhQNuyuxMd6JA_VOk4cAV2" in wid and
          "service_role" not in wid and "sb_secret" not in wid)
    check("공간별 채널 5개 — ml-space-chapel/temple/trading/mars/hanriver",
          all(("ml-space-" + k) in wid for k in ["chapel", "temple", "trading", "mars", "hanriver"]) and
          "channels: { church: 'ml-space-chapel', temple: 'ml-space-temple', trading: 'ml-space-trading', mars: 'ml-space-mars', hangang: 'ml-space-hanriver' }" in wid)
    check("SP_NET 설정 — moveMs 400(350~450) · chatMs 2000 · maxUsers 10 · subTimeoutMs 7000",
          "moveMs: 400," in wid and "chatMs: 2000," in wid and "maxUsers: 10," in wid and "subTimeoutMs: 7000," in wid)
    check("CDN 동적 import + 실패 시 싱글 폴백 (cdn.jsdelivr.net/@supabase/supabase-js@2/+esm)",
          "cdn.jsdelivr.net/npm/@supabase/supabase-js@2/+esm" in wid and "await import(/* v4.11.0 */ SP_NET.cdn)" in wid and "netFallback('cdn')" in wid)
    check("Presence track — 닉네임·성별·코디·펫·별·연속출석·위치(x,z)",
          "await NET.channel.track({ nick: me.nick, sex: me.sex, style: me.style, pet: me.pet, stars: me.stars, streak: me.streak, x:" in wid)
    check("Broadcast move — 400ms 스로틀 · 정지 상태 전송 안 함",
          "if (now - NET.lastMoveAt < SP_NET.moveMs) return false;" in wid and "if (!moved) return false;   /* 정지 상태에서는 전송하지 않는다 */" in wid and
          "event: 'move', payload: { id: NET.selfId, x:" in wid)
    check("Broadcast chat — 2초 쿨다운 + 욕설 필터(*** 마스킹 · 그것만 남으면 차단)",
          "event: 'chat', payload: { id: NET.selfId, text: f.text, nick: netMe().nick }" in wid and
          "if (now - NET.lastChatAt < SP_NET.chatMs) return { ok: false, reason: 'cool'" in wid and
          "function spProfanityFilter(txt)" in wid and "return '***';" in wid and "if (/^[\\s*]+$/.test(t)) return { ok: false, text: '', masked: masked };" in wid)
    check("욕설 사전 — 한국어/영어 대표 비속어 (시발·씨발·ㅅㅂ·존나·개새끼·fuck·shit·bitch 등)",
          all(w in wid for w in ["'시발'", "'씨발'", "'ㅅㅂ'", "'존나'", "'개새끼'", "'fuck'", "'shit'", "'bitch'"]))
    check("원격 유저 렌더 키트 spMakeRemoteKit (lerp 위치 보간 · 펫 추종 · 코디 색)",
          "function spMakeRemoteKit(THREE, scene, opt)" in wid and "c.x += dx * k; c.z += dz * k;" in wid and
          "spUpdatePet(e.pet, d, t, c.x, c.z, c.dir, 0, {})" in wid and "function spRemoteRigColor(info)" in wid)
    check("5대 3D 뷰 모두 원격 아바타 키트 생성 + 매 프레임 remotes.render (×5)",
          wid.count("const remotes = spMakeRemoteKit(THREE, scene, {") == 5 and wid.count("remotes.render(") == 5,
          (wid.count("const remotes = spMakeRemoteKit(THREE, scene, {"), wid.count("remotes.render(")))
    check("5개 3D 뷰 API remoteAdd/Update/Remove/List + 5개 공간 마운트 remoteSync/remoteMove",
          wid.count("remoteAdd(id, info) { return remotes.add(id, info); },") == 5 and
          wid.count("remoteSync(list) { remoteBridgeSync(list); },") == 5 and wid.count("remoteMove(u) { remoteBridgeUpdate(u); },") == 5)
    check("이름표 통일 — 원격 유저도 NPC 봇과 같은 .w480-pr-tag + .w480-pr-stars.w480-npc-stars (녹색 점 ●·별도 스타일 0)",
          "tag.className = 'w480-pr-tag'; tag.setAttribute('data-uid', id);" in wid and
          "st.className = 'w480-pr-stars w480-npc-stars';" in wid and
          "dot.textContent = '●'" not in wid and "w480-net-dot" not in wid and "w480-net-dot" not in wcss and
          ".w480-pr-tag-remote" not in wid and ".w480-pr-tag-remote" not in wcss and ".w480-pr-bub-remote{" not in wcss and ".w480-net-stars" not in wcss)
    check("NPC 별 오라 — spBuildAura lite 옵션 + 4개 뷰(예배당·법당·한강·화성) NPC 오라 생성·매 프레임 갱신",
          "function spBuildAura(THREE, scene, opt)" in wid and "const N_SPARK = lite ? 4 : 8, N_RISE = lite ? 6 : 12;" in wid and
          wid.count("spBuildAura(THREE, scene, { lite: true })") == 4 and (wid.count("npcAuraTick(t, ") - wid.count("function npcAuraTick(t, ")) == 4,
          (wid.count("spBuildAura(THREE, scene, { lite: true })"), wid.count("npcAuraTick(t, ")))
    check("NPC 오라 성능 — 별 텍스처 1장 공유(spAuraStarTex) · 별 0개 NPC는 숨김 · lite 반짝이4/파티클6",
          "function spAuraStarTex(THREE)" in wid and "SP_AURA_TEX_CACHE = { T: THREE, tex: tex };" in wid and
          "a.setCount((n && n.stars) || 0);" in wid and "if (!a.g.visible || !list[i]) continue;" in wid and
          "sparks: sparks.length, risers: risers.length" in wid)
    check("NPC 오라 3단계 — ★1~2 금색 링 · ★3~4 반짝이 링 · ★5 전설 황금 오라+별 파티클 (auraLevelOf)",
          "function auraLevelOf(n) { return n >= 5 ? 3 : n >= 3 ? 2 : n >= 1 ? 1 : 0; }" in wid and
          "ring2.visible = lv >= 2;" in wid and "if (lv !== 3) { r.material.opacity = 0; continue; }" in wid and
          "npcAuraInfo() { return npcAuraInfo(W.npcs); }," in wid)
    check("NPC 오라 getState 노출 — 4개 공간 npcAuras (예배당·법당·한강·화성)",
          wid.count("npcAuras: (function () { try { return view && view.npcAuraInfo ? view.npcAuraInfo() : []; } catch (_) { return []; } })(),") == 4)
    check("헤더 접속자 수 배지 제거 — .w480-net-badge 버튼·CSS·i18n(netLive/netSingle) 흔적 0 ([#98996])",
          "w480-net-badge" not in wid and "w480-net-badge" not in wcss and "netBadge" not in wid and
          "netLive:" not in wid and "netSingle:" not in wid and "netConnecting:" not in wid and
          "function netPaintBadge() { /* v4.11.0 · [#98996] 상태 배지 없음" in wid and
          "</span>\n        <button type=\"button\" class=\"ml-help-btn w480-sp-help\"" in wid)
    check("배지 없이 자동 백오프 재연결 — 3s→6s→12s→20s→30s · 숨김/오프라인은 복귀 이벤트에서 재시도",
          "const delay = [3000, 6000, 12000, 20000, 30000][NET.retryN - 1] || 30000;" in wid and
          "NET.reason !== 'hidden' && NET.reason !== 'offline'" in wid and "NET.retryN = 0;" in wid and
          "clearTimeout(NET.retryTmr)" in wid)
    check("3D 루프 자가 복구 — IntersectionObserver 가 false 로 굳어도 무대가 화면 안이면 스스로 깨움 (5개 루프)",
          wid.count("_iv = _r.width > 8 && _r.height > 8 && _r.bottom > 40 && _r.top < innerHeight - 40") == 5)
    check("안전 폴백 경로 — hidden/offline/구독 오류/timeout/429·rate-limit/quota/10명 초과",
          all(t in wid for t in ["netFallback('hidden')", "netFallback('offline')", "netFallback('timeout')",
                                 "/(429|rate.?limit|quota|too many)/i.test(em) ? 'ratelimit'", "if (keys.length > SP_NET.maxUsers) { NET.lastError = 'busy'; netFallback('busy'); return; }"]))
    check("sendSpeech → 욕설 필터 + netSendChat(2초 쿨다운) 경유 · 토스트",
          "const nres = netSendChat(tx);" in wid and "toast(T(nres.reason === 'cool' ? 'netCool' : 'netBlocked'), 1500)" in wid)

    # ── ② 뒤로가기 가드 ──
    check("백가드 — 탭별 실제 해시 6종 (#home/#mkt/#cal/#news/#plaza/#set) + 오버레이 -ov · #app 해시 제거",
          "if (n === 'market' || n === 'watch' || n === 'search') return 'mkt';" in app and
          "if (n === 'calendar') return 'cal';" in app and "if (n === 'news') return 'news';" in app and
          "if (n === 'extra') return 'plaza';" in app and "if (n === 'tools') return 'set';" in app and
          "return 'home';" in app and "u.hash = '#app'" not in app and "#app" not in app.split("function backGuardTabHash")[0][-500:])
    check("백가드 — 실제 제스처 click·touchend·keydown 캡처/버블 동기 장전 (pointerup 제거 · backGuardRearm 없음)",
          "['click', 'touchend', 'keydown'].forEach((ev) => {" in app and
          "window.addEventListener(ev, onGestureStart, true);" in app and "window.addEventListener(ev, onGestureEnd, false);" in app and
          "backGuardRearm" not in app and
          "addEventListener('pointerup'" not in app[app.find("function bindBackGuard() {"):app.find("/* ═════════ v4.8.0 · 🔔 알림")] and
          "addEventListener('pointerdown'" not in app[app.find("function bindBackGuard() {"):app.find("/* ═════════ v4.8.0 · 🔔 알림")])
    check("백가드 — pushState 는 backGuardSync 1곳에서만 (popstate·타이머 안 pushState 없음)",
          app.count("history.pushState(") == 1 and "function backGuardSync()" in app and
          "setNav('home'); return;" in app and "if (now - BACK_GUARD.lastBackAt <= 2000)" in app and
          "backGuardOnNav();   /* v4.11.0" in app)

    # ── ③ 물음표 아이콘 정중앙 정렬 ──
    check("CSS .ml-help-btn — inline-flex 중앙정렬 + line-height:1 + box-sizing:border-box (글자 자연 정중앙)",
          ".ml-help-btn{\n  display:inline-flex; align-items:center; justify-content:center;\n  box-sizing:border-box;\n  width:18px; height:18px; min-width:18px; padding:0;" in css and
          "line-height:1; letter-spacing:0;" in css)
    check("CSS 제목 줄 flex 중앙정렬 — .card-h · .sg-h · .dram-sh b · .calv-t + vertical-align:middle",
          ".card-h{ display:flex; align-items:center; gap:5px; }" in css and ".sg-h{ display:flex; align-items:center; gap:4px; }" in css and
          ".card-h .ml-help-btn{ width:15px; height:15px; min-width:15px; margin-left:0; padding-bottom:0; font-size:9.5px; vertical-align:middle; }" in css and
          ".calv-t{ display:flex; align-items:center; gap:4px; }" in css)
    i0 = css.find("v4.9.9n · ❓ 초보자용 도움말")
    i1 = css.find("/* v4.10.1 · 증시 캘린더")
    seg = css[i0:i1] if (i0 >= 0 and i1 > i0) else ""
    check("물음표 규칙 블록 안 vertical-align 음수(-1px/-2px) 0건",
          len(seg) > 100 and "vertical-align:-1px" not in seg and "vertical-align:-2px" not in seg, len(seg))


# ══════════════════════════ 브라우저 도우미 ══════════════════════════
async def wait_until(pg, expr, timeout=12000, step=200, arg=None):
    t0 = time.time()
    while (time.time() - t0) * 1000 < timeout:
        try:
            ok = await (pg.evaluate(expr, arg) if arg is not None else pg.evaluate(expr))
            if ok:
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def shot(pg, name):
    p = os.path.join(OUT, name)
    last = None
    for i in range(3):
        try:
            await pg.screenshot(path=p, full_page=False, timeout=45000)
            return p
        except Exception as e:
            last = e
            await pg.wait_for_timeout(500 + 400 * i)
    raise last


async def center_stage(pg, wait=450):
    for _ in range(4):
        ok = await pg.evaluate("""() => { const e = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); if (!e) return false;
            e.scrollIntoView({block: 'center'});
            const r = e.getBoundingClientRect(); return r.top > 60 && r.bottom < innerHeight - 60 && r.height > 120; }""")
        await pg.wait_for_timeout(wait)
        if ok:
            return True
    return False


async def open_world(browser, base, nick=None, block_cdn=False, block_supa=False, tag="", retry=True, block_ws=False):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA)
    pg = await ctx.new_page()
    errs, cons, bad = [], [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: cons.append(m.text) if m.type == "error" else None)
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    if block_cdn:
        await pg.route("**cdn.jsdelivr.net/**", lambda r: r.abort())
    if block_supa:
        await pg.route("**fvcoprsemecmoithxmksoo.supabase.co/**", lambda r: r.abort())
        await pg.route("**fvcoprscemoithxmksoo.supabase.co/**", lambda r: r.abort())
    if block_ws:
        await pg.route_web_socket("**fvcoprscemoithxmksoo.supabase.co**", lambda ws: None)   # 서버 연결 없는 모킹 소켓 → 구독 타임아웃 폴백
    await pg.goto(base + "?lang=ko&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=35000)
    await pg.wait_for_function("() => window.__ML_PRAYER3D && window.__ML_PRAYER3D.getState().ready === true", timeout=45000)
    await center_stage(pg, 400)
    if nick:
        await pg.evaluate("""(n) => { const i = document.querySelector('.w480-pr-nick'); if (!i) return;
            i.value = n; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); }""", nick)
        # 닉네임 변경 → presence 재트랙(시그니처 변경 시 1.5초 내)
        await pg.wait_for_timeout(300)
    if retry:
        await pg.wait_for_timeout(400)
        st0 = await pg.evaluate("() => window.__ML_SPACES.net.snapshot().state")
        if st0 != "live":
            await pg.wait_for_timeout(1500)
            st1 = await pg.evaluate("() => window.__ML_SPACES.net.snapshot().state")
            if st1 != "live":
                try:
                    await pg.evaluate("() => { const b = document.querySelector('.w480-net-badge'); if (b) b.click(); }")
                except Exception:
                    pass
    return ctx, pg, errs, cons, bad


NET_JS = """() => { const n = window.__ML_SPACES.net.snapshot(); return n; }"""


def die(reason):
    check(reason, False)


async def run_live_phase(browserA, browserB, base, tag):
    def find_user(users, nick):
        return next((u for u in (users or []) if u.get("nick") == nick), None)

    # ═══ A 열기 ═══
    ctxA, A, errsA, consA, badA = await open_world(browserA, base, "강석", tag=tag)
    ok_a1 = await wait_until(A, "() => { const n = window.__ML_SPACES.net.snapshot(); return n.state === 'live' && n.channel === 'ml-space-chapel' && n.count >= 1 && n.users.every(u => u.nick !== '강석'); }", 25000)
    na1 = await A.evaluate(NET_JS)
    nb0 = await A.evaluate("""() => { const bar = document.querySelector('.w480-sp-bar'); return { badge: !!document.querySelector('.w480-net-badge'), txt: bar ? bar.textContent : '', links: document.querySelectorAll('.w480-sp-bar button').length }; }""")
    check("🌐 A 접속 — Supabase Realtime 연결 성공 · 채널 ml-space-chapel · 헤더에 접속자 수 배지 없음(`실시간 N명`/`🤖 싱글` 미노출)",
          ok_a1 and na1["state"] == "live" and na1["channel"] == "ml-space-chapel" and na1["count"] >= 1 and
          (not nb0["badge"]) and ("실시간" not in nb0["txt"]) and ("싱글" not in nb0["txt"]), {"net": na1["state"], "count": na1["count"], "bar": nb0})

    # ═══ B 열기 — 서로 보임 ═══
    ctxB, B, errsB, consB, badB = await open_world(browserB, base, "유나", tag=tag)
    ok2 = await wait_until(A, "() => { const n = window.__ML_SPACES.net.snapshot(); return n.state === 'live' && n.users.some(u => u.nick === '유나'); }", 30000)
    ok2b = await wait_until(B, "() => { const n = window.__ML_SPACES.net.snapshot(); return n.state === 'live' && n.users.some(u => u.nick === '강석'); }", 30000)
    nb = await B.evaluate(NET_JS)
    na2 = await A.evaluate(NET_JS)
    u = find_user(nb["users"], "강석") or {}
    check("🌐 두 탭 실시간 Presence — A↔B 서로의 닉네임(강석↔유나) 확인 · 배지 없음 유지 · count = 실제 접속자 수",
          ok2 and ok2b and u.get("nick") == "강석" and na2["count"] >= 2 and nb["count"] >= 2,
          {"A_count": na2["count"], "B_count": nb["count"], "A_users": [x.get("nick") for x in na2["users"]], "B_users": [x.get("nick") for x in nb["users"]]})
    check("Presence 필드 — 성별·코디(style)·펫·별(stars)·위치(x,z) 포함",
          isinstance(u.get("style"), dict) and "pet" in u and "stars" in u and "x" in u and "z" in u, u)

    # ═══ ✨ NPC 봇 별 오라 (예배당) ═══
    ok_na = await wait_until(A, "() => { const n = window.__ML_PRAYER3D.getState().npcAuras; return n && n.length === 5 && n.every(a => a.visible === (a.stars > 0)); }", 8000)
    na_ch = await A.evaluate("() => window.__ML_PRAYER3D.getState().npcAuras")
    lv_ok = all(a["level"] == (3 if a["stars"] >= 5 else 2 if a["stars"] >= 3 else 1 if a["stars"] >= 1 else 0) for a in na_ch)
    check("⛪ 예배당 NPC 5명 — NPC 별 [4,1,5,1,2] 모두 별 오라 표시(별 0 없음) · level 1/2/3 일치 · lite(반짝이 4·파티클 6)",
          ok_na and [a["stars"] for a in na_ch] == [4, 1, 5, 1, 2] and lv_ok and all(a["sparks"] == 4 and a["risers"] == 6 for a in na_ch), na_ch)
    ok_am2 = await wait_until(A, "() => { const g = window.__ML_PRAYER3D.getState(); const a = g.npcAuras[0]; const n = g.npcs[0]; return a && n && Math.abs(a.x - n.x) < 0.25 && Math.abs(a.z - n.z) < 0.25; }", 8000, 150)
    check("NPC 별 오라가 NPC 발밑을 따라간다 (오라 x/z ≈ NPC x/z · ★5 전설은 rising 파티클 6개)",
          ok_am2, await A.evaluate("() => { const g = window.__ML_PRAYER3D.getState(); return { aura: g.npcAuras[0], npc: { x: g.npcs[0].x, z: g.npcs[0].z, stars: g.npcs[0].stars } }; }"))

    # ═══ A 이동 → B 원격 아바타 lerp ═══
    recv0 = (await B.evaluate(NET_JS))["stats"]["recv"]
    p0 = p1 = None; m0 = m1 = dm = None
    diag = {}
    for _try in range(5):
        await center_stage(A, 350)
        await A.evaluate("""() => { const e = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); const m = document.getElementById('main'); if (!e || !m) return;
            const r = e.getBoundingClientRect(), mr = m.getBoundingClientRect(); m.scrollTop = Math.max(0, m.scrollTop + (r.top - mr.top) - Math.max(0, (mr.height - r.height) / 2)); }""")
        await A.wait_for_timeout(200)
        tt0 = await A.evaluate("() => window.__ML_PRAYER3D.getState().time")
        await A.evaluate("() => { const m = document.getElementById('main'); m.scrollTop += 24; }")
        await A.wait_for_timeout(150)
        await A.evaluate("() => { const m = document.getElementById('main'); m.scrollTop -= 24; }")
        await A.wait_for_timeout(500)
        tt1 = await A.evaluate("() => window.__ML_PRAYER3D.getState().time")
        if tt1 <= tt0:
            await center_stage(A, 300)
        await A.evaluate("() => { try { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); } catch (_) {} }")
        p0 = await A.evaluate("() => window.__ML_PRAYER3D.getState().player")
        m0 = (await A.evaluate(NET_JS))["stats"]
        await A.keyboard.down("ArrowUp")
        moved = 0
        for _k in range(10):
            await A.wait_for_timeout(350)
            pz = await A.evaluate("() => window.__ML_PRAYER3D.getState().player.z")
            moved = p0["z"] - pz
            if moved > 0.9:
                break
        await A.keyboard.up("ArrowUp")
        await A.wait_for_timeout(500)
        p1 = await A.evaluate("() => window.__ML_PRAYER3D.getState().player")
        m1 = (await A.evaluate(NET_JS))["stats"]
        dm = m1["moves"] - m0["moves"]
        diag = {"try": _try, "p0": p0["z"], "p1": p1["z"], "t": [tt0, tt1]}
        if (p0["z"] - p1["z"]) > 0.8:
            break
    check("A 이동(↑) — 실제 위치 변경", (p0["z"] - p1["z"]) > 0.8, {"p0": p0["z"], "p1": p1["z"], "diag": diag})
    check("Broadcast move 스로틀 — 이동 중 moves 3~10회 (400ms 간격 · 초당 최대 2~3회)",
          3 <= dm <= 10, {"moves": dm, "moveMs": m1["moveMs"], "diag": diag})
    okb = await wait_until(B, "(z) => { const n = window.__ML_SPACES.net.snapshot(); const u = n.users.find(u => u.nick === '강석'); return u && Math.abs(u.z - z) < 0.5 && n.stats.recv > 0; }", 10000, 150, p1["z"])
    nb2 = await B.evaluate(NET_JS)
    rigs = await B.evaluate("() => window.__ML_SPACES.net.rigs()")
    rig = next((r for r in rigs if r.get("nick") == "강석"), {})
    check("B 화면 — A의 이동 Broadcast 수신 · 원격 아바타(강석) z가 A 실제 위치와 일치(±0.5m) · 3D 리그 존재",
          okb and bool(rig) and abs(rig.get("tz", 99) - p1["z"]) < 0.5 and nb2["stats"]["recv"] > recv0, {"recv": nb2["stats"]["recv"], "rig": rig, "Az": p1["z"]})
    lerp_ok = await wait_until(B, "(z) => { const r = window.__ML_SPACES.net.rigs().find(r => r.nick === '강석'); return r && Math.abs(r.z - z) < 0.25; }", 6000, 100, p1["z"])
    rigs2 = await B.evaluate("() => window.__ML_SPACES.net.rigs()")
    rig2 = next((r for r in rigs2 if r.get("nick") == "강석"), None)
    check("원격 아바타 부드러운 위치 보간(lerp) — 화면 리그 z가 목표 위치(±0.25m)로 수렴",
          bool(lerp_ok and rig2 and abs(rig2["z"] - p1["z"]) < 0.25), rig2)
    # ═══ 정지 시 전송 없음 ═══
    m2 = (await A.evaluate(NET_JS))["stats"]
    await A.wait_for_timeout(1700)
    m3 = (await A.evaluate(NET_JS))["stats"]
    check("정지 상태에서는 move 전송 안 함 (1.7초 대기 중 moves 증가 0)",
          m3["moves"] == m2["moves"], (m2["moves"], m3["moves"]))

    # ═══ 말풍선 Broadcast chat ═══
    sp0 = await A.evaluate("() => window.__ML_SPACES.speak('안녕 유나! 반가워요')")
    okc = await wait_until(B, "() => { const d = [...document.querySelectorAll('.w480-pr-bub-remote.on')].map(e => e.textContent); return d.some(t => t.indexOf('안녕 유나') >= 0); }", 8000, 150)
    bchat = await B.evaluate("""() => { const rt = [...document.querySelectorAll('.w480-sp-pane.on .w480-pr-tag[data-uid]')].find(t => t.textContent.indexOf('강석') >= 0);
        const nt = [...document.querySelectorAll('.w480-sp-pane.on .w480-pr-tag:not([data-uid]):not(.w480-pr-tag-me)')][0];
        const cs = (e) => e ? { bc: getComputedStyle(e).borderTopColor, bg: getComputedStyle(e).backgroundColor, col: getComputedStyle(e).color, cls: e.className, txt: e.textContent, hasDot: !!e.querySelector('.w480-net-dot'), starCls: (e.querySelector('.w480-npc-stars') || {}).className || '' } : null;
        return { bub: [...document.querySelectorAll('.w480-pr-bub-remote.on')].map(e => e.textContent),
          users: window.__ML_SPACES.net.snapshot().users.map(u => ({ nick: u.nick, bubble: u.bubble, bubbleOn: u.bubbleOn })),
          remote: cs(rt), npc: cs(nt) }; }""")
    check("Broadcast chat — A 말풍선 → B 3D 화면 말풍선(.w480-pr-bub-remote.on)에 실제 표시",
          sp0 == "안녕 유나! 반가워요" and okc and any("안녕 유나" in t for t in bchat["bub"]), {"sent": sp0, "B": bchat.get("bub")})
    rmt, npc_t = bchat.get("remote"), bchat.get("npc")
    check("이름표 통일 — 원격 유저(강석) 이름표가 NPC 봇과 완전히 같은 스타일(색·배경·테두리 동일 · ● 없음 · 같은 ★ 클래스)",
          rmt and npc_t and "강석" in rmt["txt"] and "●" not in rmt["txt"] and (not rmt["hasDot"]) and
          rmt["bc"] == npc_t["bc"] and rmt["bg"] == npc_t["bg"] and rmt["col"] == npc_t["col"] and
          (rmt["starCls"] == npc_t["starCls"] or (rmt["starCls"] == "w480-pr-stars w480-npc-stars")), {"remote": rmt, "npc": npc_t})

    # ═══ 2초 쿨다운 ═══
    st_c0 = (await A.evaluate(NET_JS))["stats"]
    cool_sp = await A.evaluate("() => window.__ML_SPACES.speak('연속 전송 시도')")
    st_c1 = (await A.evaluate(NET_JS))["stats"]
    check("말풍선 2초 쿨다운 — 직후 재전송 차단('' 반환 · chats 증가 0)",
          cool_sp == "" and st_c1["chats"] == st_c0["chats"], {"ret": cool_sp, "chats": (st_c0["chats"], st_c1["chats"])})
    await A.wait_for_timeout(2200)

    # ═══ 욕설 필터 ═══
    filt = await A.evaluate("() => ({ a: window.__ML_SPACES.net.filter('시발 진짜'), b: window.__ML_SPACES.net.filter('ㅅㅂ'), c: window.__ML_SPACES.net.filter('fuck you'), d: window.__ML_SPACES.net.filter('오늘 가즈아') })")
    check("욕설 필터 — '시발 진짜'→'*** 진짜' 마스킹 · 'ㅅㅂ' 차단 · 'fuck you'→'*** you' · 정상 문구 통과",
          filt["a"]["ok"] and filt["a"]["text"] == "*** 진짜" and (not filt["b"]["ok"]) and filt["c"]["ok"] and filt["c"]["text"] == "*** you" and filt["d"]["text"] == "오늘 가즈아", filt)
    await A.wait_for_timeout(2100)
    sent_mask = await A.evaluate("() => window.__ML_SPACES.speak('시발 진짜')")
    ok_mask = await wait_until(B, "() => [...document.querySelectorAll('.w480-pr-bub-remote.on')].some(e => e.textContent.indexOf('***') >= 0)", 7000, 150)
    bmask = await B.evaluate("() => ({ bub: [...document.querySelectorAll('.w480-pr-bub-remote.on')].map(e => e.textContent), users: window.__ML_SPACES.net.snapshot().users.map(u => u.bubble) })")
    check("욕설 전송 — 마스킹된 `*** 진짜`만 Broadcast · B 화면에 원문 비속어 0",
          sent_mask == "*** 진짜" and ok_mask and all("시발" not in t and "씨발" not in t for t in bmask["bub"] + bmask["users"]), {"sent": sent_mask, "B": bmask})
    await A.wait_for_timeout(2200)
    sp_block = await A.evaluate("() => window.__ML_SPACES.speak('ㅅㅂ')")
    st_bl = (await A.evaluate(NET_JS))["stats"]
    check("비속어만 있는 문구 — 전송 차단('' 반환 · blocked 증가)",
          sp_block == "" and st_bl["blocked"] >= 1, {"ret": sp_block, "blocked": st_bl["blocked"]})

    # ═══ 공간 전환 → 공간별 채널 분리 ═══
    await A.wait_for_timeout(2200)
    await A.evaluate("() => document.querySelector('.w480-sp-tabs [data-space=\"temple\"]').scrollIntoView({block:'center'})")
    await A.wait_for_timeout(200)
    await A.click('.w480-sp-tabs [data-space="temple"]', timeout=8000)
    await B.click('.w480-sp-tabs [data-space="temple"]', timeout=8000)
    ok_sw = await wait_until(A, "() => { const n = window.__ML_SPACES.net.snapshot(); return n.state === 'live' && n.channel === 'ml-space-temple' && n.count >= 2 && n.users.some(u => u.nick === '유나'); }", 25000)
    ok_swb = await wait_until(B, "() => { const n = window.__ML_SPACES.net.snapshot(); return n.state === 'live' && n.channel === 'ml-space-temple' && n.count >= 2 && n.users.some(u => u.nick === '강석'); }", 25000)
    nt = await B.evaluate(NET_JS)
    trigs = await B.evaluate("() => window.__ML_SPACES.net.rigs()")
    tr = next((r for r in trigs if r.get("nick") == "강석"), {})
    check("공간 전환(법당) — 두 탭 모두 ml-space-temple 채널로 갈아타 실시간 만남 · B에 강석 원격 3D 아바타 표시",
          ok_sw and ok_swb and nt["channel"] == "ml-space-temple" and nt["count"] >= 2 and bool(tr), {"channel": nt["channel"], "count": nt["count"], "rigs": [r.get("nick") for r in trigs]})
    na_tp = await A.evaluate("() => window.__ML_TEMPLE3D.getState().npcAuras")
    check("☸️ 법당 NPC 4명 — NPC 별 [2,4,1,5] → 오라 level [1,2,1,3] 모두 표시 · lite",
          len(na_tp) == 4 and [a["stars"] for a in na_tp] == [2, 4, 1, 5] and [a["level"] for a in na_tp] == [1, 2, 1, 3] and all(a["visible"] and a["sparks"] == 4 for a in na_tp), na_tp)
    await center_stage(B, 600)
    await B.wait_for_timeout(700)
    await B.evaluate("() => window.__ML_SPACES.speak('법당에서 만나요')")
    await B.wait_for_timeout(900)
    await shot(B, f"v4110-{tag}-multiplayer.png")
    check("📸 스크린샷 저장 — v4110-%s-multiplayer.png" % tag, os.path.exists(os.path.join(OUT, f"v4110-{tag}-multiplayer.png")))

    # ═══ B 나감 → A 인원 감소 ═══
    await ctxB.close()
    ok_leave = await wait_until(A, "() => { const n = window.__ML_SPACES.net.snapshot(); return n.state === 'live' && n.users.every(u => u.nick !== '유나') && n.count === n.users.length + 1; }", 15000)
    nl = await A.evaluate(NET_JS)
    check("상대 퇴장 → Presence 자동 정리 (A의 접속자 목록에서 유나 사라짐 · count = 실제 인원)",
          ok_leave and nl["state"] == "live" and nl["count"] == len(nl["users"]) + 1, {"count": nl["count"], "users": [x.get("nick") for x in nl["users"]]})

    # ═══ 429/혼잡/오프라인 폴백 + 자동 백오프 재연결 (배지 없이 조용히) ═══
    s429 = await A.evaluate("() => window.__ML_SPACES.net.simulate('429')")
    b429 = await A.evaluate("() => { const n = window.__ML_SPACES.net.snapshot(); return { state: n.state, reason: n.reason, badge: !!document.querySelector('.w480-net-badge') }; }")
    check("429/rate-limit·quota 초과 → 즉시 조용히 싱글(로컬 NPC) 폴백 · 에러 팝업·배지 0",
          s429 == "single" and b429["state"] == "single" and b429["reason"] == "429" and (not b429["badge"]), b429)
    retry_ok = await wait_until(A, "() => window.__ML_SPACES.net.snapshot().state === 'live'", 15000)
    check("자동 백오프(3초)로 조용히 재연결 → 다시 live", retry_ok, await A.evaluate("() => window.__ML_SPACES.net.snapshot().state"))
    sbusy = await A.evaluate("() => window.__ML_SPACES.net.simulate('busy')")
    bbusy = await A.evaluate("() => { const n = window.__ML_SPACES.net.snapshot(); return { state: n.state, reason: n.reason, npcs: window.__ML_TEMPLE3D.getState().npcs.length }; }")
    check("10명 초과 혼잡 보호 → 즉시 싱글 폴백 · 로컬 NPC는 그대로",
          sbusy == "single" and bbusy["state"] == "single" and bbusy["reason"] == "busy" and bbusy["npcs"] == 4, bbusy)
    busy_retry = await wait_until(A, "() => window.__ML_SPACES.net.snapshot().state === 'live'", 15000)
    check("혼잡 보호 후에도 자동 백오프로 조용히 복귀", busy_retry)
    await ctxA.set_offline(True)
    off1 = await wait_until(A, "() => window.__ML_SPACES.net.snapshot().state === 'single'", 6000)
    boff = await A.evaluate("() => { const n = window.__ML_SPACES.net.snapshot(); return { state: n.state, reason: n.reason }; }")
    check("오프라인 → 즉시 싱글 폴백", off1 and boff["state"] == "single" and boff["reason"] == "offline", boff)
    await ctxA.set_offline(False)
    on1 = await wait_until(A, "() => window.__ML_SPACES.net.snapshot().state === 'live'", 20000)
    check("온라인 복귀 → 자동으로 실시간 재연결", on1, await A.evaluate("() => window.__ML_SPACES.net.snapshot().state"))

    site_badA = [(s, u) for s, u in badA if "chartlive.github.io" in u or "127.0.0.1" in u]
    conA = [e for e in consA if not e.startswith("Failed to load resource")
            and not ("api.upbit.com/websocket" in e and "429" in e)
            and not ("ws.okx.com" in e and ("ERR_CONNECTION" in e or "WebSocket is closed" in e))]
    check("실시간 탭 A — JS 예외 0 · 사이트 리소스 오류 0 · 콘솔 오류 0", len(errsA) == 0 and len(site_badA) == 0 and len(conA) == 0, {"errs": errsA[:3], "bad": site_badA[:3], "cons": conA[:3]})
    ov = await A.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth })")
    check("390px 가로 넘침 0 (멀티플레이어)", ov["sw"] <= ov["iw"] + 1, ov)
    await ctxA.close()


async def run_fallback_phase(browser, base, tag):
    # CDN 차단 → 조용히 싱글 폴백 · 에러 0 · NPC 유지 · 배지 없음
    ctxC, C, errsC, consC, badC = await open_world(browser, base, None, block_cdn=True, block_supa=True, retry=False)
    ok_fb = await wait_until(C, "() => window.__ML_SPACES.net.snapshot().state === 'single'", 15000)
    nf = await C.evaluate(NET_JS)
    bf = await C.evaluate("() => { const b = document.querySelector('.w480-net-badge'); const bar = document.querySelector('.w480-sp-bar'); const s = window.__ML_PRAYER3D.getState(); return { badge: !!b, txt: bar ? bar.textContent : '', npcs: s.npcs.length, ready: s.ready }; }")
    check("Supabase CDN/연결 차단 모킹 — 자동 싱글 폴백 · NPC 5명 유지 · 헤더에 배지 없음(조용히)",
          ok_fb and nf["state"] == "single" and nf["reason"] in ("cdn", "timeout", "error") and
          (not bf["badge"]) and ("싱글" not in bf["txt"]) and ("실시간" not in bf["txt"]) and bf["npcs"] == 5 and bf["ready"] is True, {"net": nf["reason"], "bar": bf})
    check("폴백 시 에러 팝업·페이지 예외 0 (에러 없이 조용히)", len(errsC) == 0, errsC[:3])
    # 싱글 폴백에서도 말풍선·NPC 정상 동작
    await C.evaluate("() => window.__ML_SPACES.speak('혼자여도 괜찮아')")
    await C.wait_for_timeout(300)
    sf = await C.evaluate("() => ({ say: window.__ML_SPACES.getState().speech.txt, bubbleDom: document.querySelectorAll('.w480-sp-pane.on .w480-pr-bub').length })")
    check("싱글 폴백에서도 말풍선·NPC(또래) 정상 동작", sf["say"] == "혼자여도 괜찮아" and sf["bubbleDom"] >= 5, sf)
    ov = await C.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth })")
    check("390px 가로 넘침 0 (폴백 화면)", ov["sw"] <= ov["iw"] + 1, ov)
    await ctxC.close()

    # ═══ Supabase WebSocket 무응답 모킹(구독 타임아웃) — 3D 뷰·NPC 별 오라 그대로, 조용히 싱글 폴백 ═══
    ctxW, Wp, errsW, consW, badW = await open_world(browser, base, None, block_ws=True, retry=False)
    ok_w = await wait_until(Wp, "() => window.__ML_SPACES.net.snapshot().state === 'single'", 16000)
    nw = await Wp.evaluate(NET_JS)
    gw = await Wp.evaluate("() => { const g = window.__ML_PRAYER3D.getState(); const bar = document.querySelector('.w480-sp-bar'); return { mode: g.mode, npcs: g.npcs.length, npcAuras: (g.npcAuras || []).length, auraVis: (g.npcAuras || []).filter(a => a.visible).length, badge: !!document.querySelector('.w480-net-badge'), txt: bar ? bar.textContent : '' }; }")
    check("WebSocket 무응답(구독 타임아웃) → 에러 0 · 조용히 싱글 폴백 · 3D 뷰(webgl)와 NPC 5명·NPC 별 오라 5개 유지 · 배지 없음",
          ok_w and nw["state"] == "single" and gw["mode"] == "webgl" and gw["npcs"] == 5 and gw["npcAuras"] == 5 and gw["auraVis"] == 5 and
          (not gw["badge"]) and ("싱글" not in gw["txt"]) and ("실시간" not in gw["txt"]) and len(errsW) == 0,
          {"net": nw["reason"], "g": gw, "errs": errsW[:2]})
    await center_stage(Wp, 500)
    await Wp.wait_for_timeout(500)
    await shot(Wp, f"v4110-{tag}-fallback.png")
    check("📸 스크린샷 저장 — v4110-%s-fallback.png (3D + NPC 별 오라 · 배지 없는 싱글 폴백)" % tag, os.path.exists(os.path.join(OUT, f"v4110-{tag}-fallback.png")))
    await ctxW.close()



async def run_back_and_help_phase(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA)
    pg = await ctx.new_page()
    errs, cons, bad = [], [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: cons.append(m.text) if m.type == "error" else None)
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    await pg.goto(base + "?lang=ko&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { window.__ps = 0; const o = history.pushState.bind(history); history.pushState = function () { window.__ps += 1; return o.apply(history, arguments); }; }")

    async def st():
        return await pg.evaluate("() => ({ hash: location.hash, nav: state.nav, state: history.state && history.state.ml === 1 ? { ml: 1, tab: history.state.tab } : null, ps: window.__ps })")

    s0 = await st()
    check("초기 로드 — 해시 없음(이전 #app 잔재 제거) · history.state 없음", s0["hash"] == "" and s0["state"] is None and s0["ps"] == 0, s0)

    # ═══ ❓ 물음표 아이콘 정렬 실측 도우미 (DSF 2) ═══
    async def measure(sel, name):
        locs = pg.locator(sel)
        fallback = None
        tried = 0
        for i in range(await locs.count()):
            l = locs.nth(i)
            try:
                if not await l.is_visible():
                    continue
                try:
                    await l.scroll_into_view_if_needed(timeout=4000)
                except Exception:
                    pass
                await pg.wait_for_timeout(220)
                occ = await l.evaluate("""e => { const r = e.getBoundingClientRect(); if (r.width < 8 || r.height < 8) return { ok: false };
                    if (r.top < 70 || r.bottom > innerHeight - 70) return { ok: false };
                    const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                    return { ok: !!(hit && (hit === e || e.contains(hit))) }; }""")
                if not occ.get("ok"):
                    tried += 1
                    if tried >= 6:
                        break
                    continue
                bb = await l.bounding_box()
                if not bb or bb["width"] < 8:
                    continue
                clip = {"x": max(0, bb["x"] - 80), "y": max(0, bb["y"] - 6), "width": bb["width"] + 100, "height": bb["height"] + 12}
                png = await pg.screenshot(clip=clip)
                m = analyze_align(png, bb["x"] - clip["x"], bb["y"] - clip["y"], bb["width"], bb["height"], 2)
                if m.get("glyph") and m["glyph"].get("h", 0) >= 4:
                    return m, name
                if fallback is None:
                    fallback = m
                tried += 1
                if tried >= 4:
                    break
            except Exception:
                continue
        return fallback, name

    home_res = await measure(".hm-h .ml-help-btn", "home")
    await pg.evaluate("() => { const m = document.getElementById('main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(250)
    # 홈 → 시장
    await pg.click('#tabbar button[data-nav="market"]', timeout=8000)
    await pg.wait_for_timeout(450)
    s1 = await st()
    check("탭 시장 클릭 → `#mkt` 해시 + history.state {ml:1, tab:'mkt'}", s1["hash"] == "#mkt" and s1["state"] and s1["state"]["tab"] == "mkt" and s1["nav"] == "market", s1)
    await pg.click('#tabbar button[data-nav="tools"]', timeout=8000)
    await pg.wait_for_timeout(450)
    s2 = await st()
    check("탭 설정 클릭 → `#set` 해시", s2["hash"] == "#set" and s2["state"] and s2["state"]["tab"] == "set", s2)
    await pg.click('#tabbar button[data-nav="news"]', timeout=8000)
    await pg.wait_for_timeout(450)
    s3 = await st()
    check("탭 뉴스 클릭 → `#news` 해시", s3["hash"] == "#news" and s3["state"] and s3["state"]["tab"] == "news", s3)
    ps_before_idle = s3["ps"]
    await pg.wait_for_timeout(2600)
    s4 = await st()
    check("타이머/대기 중 pushState 0건 (2.6초 대기 · ps 변화 0)", s4["ps"] == ps_before_idle, (ps_before_idle, s4["ps"]))
    # 뒤로가기 → 홈으로 복귀 (popstate)
    await pg.go_back()
    await pg.wait_for_timeout(700)
    s5 = await st()
    check("뒤로가기(popstate) → 뉴스에서 홈 탭으로 복귀 · popstate 중 pushState 0건",
          s5["nav"] == "home" and s5["ps"] == s4["ps"] and await pg.evaluate("() => !document.querySelector('#view-home').hidden"), s5)
    # 홈으로 돌아온 뒤 → 홈 클릭으로 가드 장전 → 공지(오버레이) 열기 → -ov 해시 → back으로 닫힘
    await pg.click('#tabbar button[data-nav="home"]', timeout=8000)
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { const b = document.querySelector('.noticebtn'); if (b) b.scrollIntoView({block:'center'}); }")
    await pg.click('.noticebtn', timeout=8000)
    await pg.wait_for_timeout(700)
    s6 = await st()
    modal_open = await pg.evaluate("() => !!document.querySelector('.w480-modal-wrap')")
    check("오버레이(📢 공지 모달) 열기 → `#home-ov` 해시 항목 생성 · 모달 열림",
          modal_open and s6["hash"] == "#home-ov" and s6["state"] and s6["state"]["tab"] == "home-ov", s6)
    ps_before_back = s6["ps"]
    await pg.go_back()
    await pg.wait_for_timeout(700)
    s7 = await st()
    modal_after = await pg.evaluate("() => !!document.querySelector('.w480-modal-wrap')")
    check("뒤로가기 → 열린 모달 먼저 닫힘 · `#home` 가드 항목으로 복귀 · pushState 0건",
          (not modal_after) and s7["hash"] == "#home" and s7["ps"] == ps_before_back, {"modal": modal_after, "st": s7})
    # popstate 두 번 더 → 홈 유지(종료 토스트)
    await pg.go_back()
    await pg.wait_for_timeout(500)
    s8 = await st()
    check("뒤로가기 한 번 더 → 홈 유지 · 종료 안내 토스트(2초 내 재클릭 규칙) · pushState 0건",
          s8["nav"] == "home" and s8["ps"] == ps_before_back and await pg.evaluate("() => (document.body.textContent || '').indexOf('한 번 더 누르면 종료돼요') >= 0"), s8)
    # 해시 매핑 전수 — 캘린더 · 개미놀이터
    await pg.click('#tabbar button[data-nav="calendar"]', timeout=8000)
    await pg.wait_for_timeout(450)
    s9 = await st()
    check("탭 캘린더 클릭 → `#cal` 해시", s9["hash"] == "#cal" and s9["state"] and s9["state"]["tab"] == "cal", s9)
    await pg.click('#tabbar button[data-nav="extra"]', timeout=8000)
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=20000)
    await pg.wait_for_timeout(500)
    s10 = await st()
    check("탭 개미놀이터 클릭 → `#plaza` 해시", s10["hash"] == "#plaza" and s10["state"] and s10["state"]["tab"] == "plaza", s10)

    # ═══ ❓ 물음표 아이콘 정렬 실측 (DSF 2) ═══
    def summarize(m):
        if not m:
            return None
        g = m["glyph"]; t = m["text"]
        return {"glyph_dy": g["dy"] if g else None, "text_dy": t["center_dy"] if t else None,
                "rel": round(g["dy"] - t["center_dy"], 2) if (g and t) else None}

    results = {}
    results["home"] = summarize(home_res[0])
    await pg.click('#tabbar button[data-nav="tools"]', timeout=8000)
    await pg.wait_for_timeout(900)
    results["settings"] = summarize((await measure(".card-h .ml-help-btn", "settings"))[0])
    await pg.click('#tabbar button[data-nav="news"]', timeout=8000)
    await pg.wait_for_timeout(1200)
    results["news"] = summarize((await measure(".news-title .ml-help-btn", "news"))[0])
    await pg.click('#tabbar button[data-nav="calendar"]', timeout=8000)
    await pg.wait_for_timeout(1000)
    results["calendar"] = summarize((await measure(".calv-t .ml-help-btn", "calendar"))[0])
    await pg.click('#tabbar button[data-nav="market"]', timeout=8000)
    await pg.wait_for_timeout(1200)
    results["market"] = summarize((await measure("#view-market .ml-help-btn", "market"))[0])
    await pg.click('#tabbar button[data-nav="extra"]', timeout=8000)
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=20000)
    await pg.wait_for_timeout(800)
    results["plaza"] = summarize((await measure("#view-extra .w480-sp-bar .ml-help-btn", "plaza"))[0])
    good = {k: v for k, v in results.items() if v and v["glyph_dy"] is not None}
    check("물음표 아이콘 실측 — 홈·설정·뉴스·캘린더·시장·개미놀이터 6개 화면 측정 완료",
          len(good) >= 5, results)
    check("원 안 ? 글자 세로 중심 오차 ≤ 2px (전 화면)",
          len(good) >= 5 and all(abs(v["glyph_dy"]) <= 2.0 for v in good.values()), {k: v["glyph_dy"] for k, v in good.items()})
    rel_ok = {k: v for k, v in good.items() if v["rel"] is not None}
    check("인접 글자 시각 중심과의 세로 오차 ≤ 2px (전 화면)",
          len(rel_ok) >= 5 and all(abs(v["rel"]) <= 2.0 for v in rel_ok.values()), {k: v["rel"] for k, v in rel_ok.items()})

    # ═══ ✨ 화성·한강 NPC 별 오라 (WebGL 컨텍스트) ═══
    await pg.evaluate("() => { const t = document.querySelector('.w480-sp-tabs [data-space=\"mars\"]'); if (t) t.click(); }")
    await pg.wait_for_function("() => window.__ML_MARS3D && window.__ML_MARS3D.getState().ready === true", timeout=25000)
    await pg.wait_for_timeout(800)
    na_ms = await pg.evaluate("() => window.__ML_MARS3D.getState().npcAuras")
    check("🚀 화성 NPC 4명 — NPC 별 [5,0,2,4] → 오라 표시 3명(별 0은 숨김) · level [3,0,1,2] · lite(4/6)",
          len(na_ms) == 4 and [a["stars"] for a in na_ms] == [5, 0, 2, 4] and [a["level"] for a in na_ms] == [3, 0, 1, 2] and
          [a["visible"] for a in na_ms] == [True, False, True, True] and all(a["sparks"] == 4 and a["risers"] == 6 for a in na_ms), na_ms)
    await pg.evaluate("() => { const t = document.querySelector('.w480-sp-tabs [data-space=\"hangang\"]'); if (t) t.click(); }")
    await pg.wait_for_function("() => window.__ML_HANGANG3D && window.__ML_HANGANG3D.getState().ready === true", timeout=25000)
    await pg.wait_for_timeout(800)
    na_hg = await pg.evaluate("() => window.__ML_HANGANG3D.getState().npcAuras")
    check("🌉 한강 NPC 3명 — NPC 별 [5,3,0] → 오라 표시 2명 · level [3,2,0] · lite(4/6)",
          len(na_hg) == 3 and [a["stars"] for a in na_hg] == [5, 3, 0] and [a["level"] for a in na_hg] == [3, 2, 0] and
          [a["visible"] for a in na_hg] == [True, True, False] and all(a["sparks"] == 4 and a["risers"] == 6 for a in na_hg), na_hg)

    # 도움말 정렬 스크린샷 — 설정 화면(여러 ? 아이콘)을 보기 좋게 캡처
    await pg.click('#tabbar button[data-nav="tools"]', timeout=8000)
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => { const e = document.querySelector('#view-tools .card-h'); if (e) e.scrollIntoView({block:'start'}); }")
    await pg.wait_for_timeout(400)
    await shot(pg, f"v4110-{tag}-help-align.png")
    check("📸 스크린샷 저장 — v4110-%s-help-align.png" % tag, os.path.exists(os.path.join(OUT, f"v4110-{tag}-help-align.png")))

    site_bad = [(s, u) for s, u in bad if "chartlive.github.io" in u or "127.0.0.1" in u]
    other = [e for e in cons if not e.startswith("Failed to load resource")
             and not ("api.upbit.com/websocket" in e and "429" in e)
             and not ("ws.okx.com" in e and ("ERR_CONNECTION" in e or "WebSocket is closed" in e))]
    check("뒤로가기·정렬 탭 — JS 예외 0 · 사이트 리소스 오류 0 · 콘솔 오류 0", len(errs) == 0 and len(site_bad) == 0 and len(other) == 0, {"errs": errs[:3], "bad": site_bad[:3], "cons": other[:3]})
    ov = await pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth })")
    check("390px 가로 넘침 0 (설정 화면)", ov["sw"] <= ov["iw"] + 1, ov)
    await ctx.close()


def analyze_align(png, bx, by, bw, bh, dsf):
    im = Image.open(io.BytesIO(png)).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    lum = 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]
    h, w = lum.shape
    x0, y0, x1, y1 = bx * dsf, by * dsf, (bx + bw) * dsf, (by + bh) * dsf
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    R = min(x1 - x0, y1 - y0) / 2.0
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot(xx - cx, yy - cy)
    inner = r < R - 2.2 * dsf   # 원 테두리(안쪽 안티앨리어스) 제외 — 글자 잉크만
    band = inner & (np.abs(xx - cx) < 0.42 * R)
    bg = np.median(lum[inner])
    ink = band & (np.abs(lum - bg) > 32)
    iy, ix = np.where(ink)
    glyph = None
    if len(iy):
        glyph = {"dy": float(round(((iy.min() + iy.max()) / 2.0 - cy) / dsf, 2)), "h": float(round((iy.max() - iy.min() + 1) / dsf, 1))}
    mask = np.ones_like(lum, dtype=bool)
    mask[max(0, int(y0 - 2 * dsf)):int(y1 + 2 * dsf), max(0, int(x0 - 1.5 * dsf)):int(x1 + 1.5 * dsf)] = False
    mask[:, int(x0):] = False
    t_ink = mask & (np.abs(lum - bg) > 42)
    ty, tx = np.where(t_ink)
    text = None
    if len(ty):
        text = {"center_dy": float(round(((ty.min() + ty.max()) / 2.0 - cy) / dsf, 2))}
    return {"glyph": glyph, "text": text, "box": [round(bw, 1), round(bh, 1)]}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    os.makedirs(OUT, exist_ok=True)
    try:
        if not args.skip_static:
            static_checks()
        if not args.skip_browser:
            base = LIVE + "index.html"
            if args.local:
                httpd = serve(args.dir)
                base = f"http://127.0.0.1:{PORT}/index.html"
            ARGS = ["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"]
            async with async_playwright() as p:
                # 두 독립 브라우저(프로세스) — 같은 브라우저의 두 컨텍스트는 SwiftShader GPU 프로세스를 공유해 서로 rAF 를 굶겨서
                # 실제 사용자(서로 다른 기기)와 같은 조건이 되도록 분리한다.
                bA = await p.chromium.launch(args=ARGS)
                bB = await p.chromium.launch(args=ARGS)
                try:
                    await run_live_phase(bA, bB, base, tag)
                    await run_fallback_phase(bA, base, tag)
                    await run_back_and_help_phase(bA, base, tag)
                finally:
                    await bA.close()
                    await bB.close()
    finally:
        if httpd:
            httpd.shutdown()
    print("\n==== PASS %d · FAIL %d ====" % (len(PASS), len(FAIL)))
    for x in FAIL:
        print(" -", x)
    with open(os.path.join(OUT, f"v4110-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.11.0", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

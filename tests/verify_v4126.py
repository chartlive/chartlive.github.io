#!/usr/bin/env python3
"""v4.12.6 검수 — 🤖 AI 비서 '루나(LUNA)' · '레오(LEO)'
  · 홈 AI 증시비서 카드 실사 모션 영상 히어로 (luna/leo-idle.mp4 · 포스터 · reduced-motion 폴백)
  · 개미놀이터 트레이딩룸 3D 실사 홀로그램 (VideoTexture 곡면 패널 · 알파 마스크 · 네온 프레임 · 베이스)
  · 터치/근접 인터랙션 시트 — 실시간 한 줄 장 보고(실제 quotes) · 롱·숏 동전 던지기 · 오늘의 운세 · AI 증시비서에게 묻기 · 리액션
  · [👩 루나 | 👨 레오] 토글 (localStorage ml_ai_assistant) — 홈·홀로그램·시트·이름표 즉시 동기화
  · 방 2회 왕복 후 WebGL 정상 · VideoTexture/video 완전 dispose · 콘솔/JS 예외 0 · 자사 4xx/5xx 0
  · v4.12.5 회귀 — 3D 무대 우측 상단 [📷][⛶] 정렬 유지

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4126.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4126.py --live
"""
import argparse
import asyncio
import functools
import http.server
import json
import os
import re
import socketserver
import threading
import time

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
UA_PC = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
UA_M = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8996

PASS, FAIL = [], []
T0 = time.time()

GL_COUNT_JS = r"""
(() => {
  window.__GL = { created: 0, live: 0, lost: 0, n: 0, ids: new WeakMap() };
  const orig = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function(type, attrs) {
    const ctx = orig.call(this, type, attrs);
    try {
      if (ctx && typeof type === 'string' && type.indexOf('webgl') === 0 && !window.__GL.ids.has(ctx)) {
        const id = ++window.__GL.n; window.__GL.ids.set(ctx, id);
        window.__GL.created++; window.__GL.live++;
        const rec = { alive: true }; ctx.__glRec = rec;
        const mark = () => { if (rec.alive) { rec.alive = false; window.__GL.live = Math.max(0, window.__GL.live - 1); window.__GL.lost++; } };
        try { ctx.canvas.addEventListener('webglcontextlost', mark, true); } catch (_) {}
        try {
          const og = ctx.getExtension.bind(ctx);
          ctx.getExtension = function(name) {
            const ext = og(name);
            if (ext && name === 'WEBGL_lose_context' && !ext.__wrapped) {
              try {
                const ol = ext.loseContext.bind(ext);
                ext.loseContext = function() { mark(); return ol(); };
                ext.__wrapped = true;
              } catch (_) {}
            }
            return ext;
          };
        } catch (_) {}
      }
    } catch (_) {}
    return ctx;
  };
})();
"""


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:700]) if detail != "" else ""))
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


def i18n_4(wid, key):
    m = re.search(r"^\s*" + re.escape(key) + r":\s*\[(.+)\],\s*$", wid, re.M)
    if not m:
        return None
    body = m.group(1)
    return len(re.findall(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"", body))


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    wid = read("v480_widgets.js")
    rep = read("v483_report.js")
    sw = read("sw.js")
    idx = read("index.html")
    wcss = read("v480_widgets.css")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")

    check("버전 4.12.6 — app·v480_widgets·v483_report·sw ml-v4.12.6·?v=4.12.6·manifest",
          "const VERSION = 'v4.12.6';" in app and "const VERSION = '4.12.6';" in wid
          and "var VERSION = '4.12.6';" in rep and "const VERSION = 'ml-v4.12.6';" in sw
          and 'app.js?v=4.12.6' in idx and '?v=4.12.5' not in idx
          and '?v=4.12.6' in man and '?v=4.12.6' in wman
          and '4.12.5' not in man and '4.12.5' not in wman,
          {"app": "v4.12.6" in app[:2000], "wid": "const VERSION = '4.12.6';" in wid,
           "rep": "var VERSION = '4.12.6';" in rep, "sw": "ml-v4.12.6" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.6 쿼리 · 이전 4.12.5 없음",
              "?v=4.12.6" in s and "4.12.5" not in s)
    check("sw.js v4.12.6 주석 · 캐시 ml-v4.12.6 · SHELL 에 루나·레오 영상/포스터 4종",
          "* v4.12.6:" in sw and "캐시 ml-v4.12.6" in sw
          and all(f in sw for f in ("./assets/luna-idle.mp4", "./assets/luna-poster.webp",
                                    "./assets/leo-idle.mp4", "./assets/leo-poster.webp")))
    check("공지사항 NOTICE_LATEST 4.12.6 · v4.12.6 공지 4개국어",
          "const NOTICE_LATEST = '4.12.6';" in wid and 'ver: "v4.12.6"' in wid
          and "루나" in wid and "레오" in wid)

    # 자산 4종
    for f in ("assets/luna-idle.mp4", "assets/luna-poster.webp", "assets/leo-idle.mp4", "assets/leo-poster.webp"):
        fp = os.path.join(ROOT, f)
        sz = os.path.getsize(fp) if os.path.isfile(fp) else 0
        check(f"[자산] {f} 존재 · 용량 {sz}B", sz > 4000, sz)
    try:
        for f in ("assets/luna-poster.webp", "assets/leo-poster.webp"):
            im = Image.open(os.path.join(ROOT, f))
            check(f"[자산] {f} 포스터 480×854", im.size == (480, 854), im.size)
    except Exception as ex:
        check("[자산] 포스터 크기 확인", False, str(ex))

    # CSS
    check("[CSS] 홈 히어로 .w480-ai-luna · .w480-ai-lv video/img · prefers-reduced-motion 폴백",
          ".w480-ai-luna{" in wcss and ".w480-ai-lv video, .w480-ai-lv img{" in wcss
          and "prefers-reduced-motion: reduce" in wcss and ".w480-ai-lvid{ display:none !important; }" in wcss
          and ".w480-ai-limg{ display:block !important; }" in wcss)
    check("[CSS] 트레이딩룸 .w480-luna-sheet/.w480-luna-panel · .w480-tr3-luna-res · 전체화면 중앙 정렬",
          ".w480-luna-sheet{" in wcss and ".w480-luna-panel{" in wcss and ".w480-tr3-luna-res{" in wcss
          and "html.w480-pr-fslock .w480-luna-sheet{ align-items:center; }" in wcss
          and '.w480-tr3-host[data-tr3view="1"] .w480-tr3-luna-tag' in wcss
          and "document.body.appendChild(lunaSheet)" in wid)
    check("[CSS] 모니터 설정 줄 2칸(모니터 설정 + 루나·레오 비서)",
          ".w480-tr3-monctl{ grid-template-columns:repeat(2, minmax(0,1fr)); }" in wcss
          and ".w480-tr3-lunabtn{" in wcss)
    check("[CSS] AI 답변 재사용용 변수 — .w480-luna-panel --w480-accent/--w480-card2",
          "--w480-accent:#6fe3ff;" in wcss and "--w480-card2:#1a2942;" in wcss)

    # JS — 비서 선택 · 영상 · 폴백 · dispose
    check("[JS] 비서 선택 localStorage ml_ai_assistant · aiAssistGet/Set/Cfg · 커스텀 이벤트",
          "const AI_ASSIST_LS = 'ml_ai_assistant';" in wid and "function aiAssistGet()" in wid
          and "function aiAssistSet(kind)" in wid and "function aiAssistCfg(kind)" in wid
          and "new CustomEvent('ml:assistant-change'" in wid
          and "assets/luna-idle.mp4" in wid and "assets/leo-idle.mp4" in wid
          and "assets/luna-poster.webp" in wid and "assets/leo-poster.webp" in wid)
    check("[JS] 홈 AI 카드 — <video autoplay loop muted playsinline preload=\"metadata\"> + poster + 토글",
          'class="w480-ai-lvid"' in wid and 'autoplay loop muted playsinline preload="metadata"' in wid
          and "function applyAiAssist(kind, force)" in wid and 'class="w480-ai-lpb"' in wid)
    check("[JS] 3D 홀로그램 — tr3BuildLuna · VideoTexture · 알파 마스크 · setAssistant · disposeLuna(pause+remove)",
          "function tr3BuildLuna(THREE, parent, opt)" in wid and "new THREE.VideoTexture(video)" in wid
          and "alphaMap: maskTex" in wid and "function setAssistant(cfg)" in wid
          and "video.pause(); video.removeAttribute('src'); video.load();" in wid
          and "luna.disposeLuna()" in wid and "reduce" in wid)
    check("[JS] lunaAsk → 기존 answerAsk(워커 v1.9.23) 재사용 · lunaQuoteOf → ctxQ(실시간 quotes)",
          "ans = await answerAsk(text)" in wid and "function lunaQuoteOf(id) { try { return ctxQ(id); }" in wid
          and "kospi: 'lunaQKospi', ndx: 'lunaQNdx', btc: 'lunaQBtc', usdkrw: 'lunaQUsd'" in wid)
    check("[JS] 롱·숏 동전 3결과(롱/숏/관망) + 재미용 고지 · 날짜 시드 운세(9종) · 리액션 3종",
          "r < 0.4 ? 'long' : r < 0.8 ? 'short' : 'hold'" in wid and "lunaCoinDisc" in wid
          and "function lunaFortuneToday()" in wid and "const LUNA_FORTUNES = [" in wid
          and "lunaReact(kind)" in wid and "data-lunaact=\"wave\"" in wid and "data-lunaact=\"dance\"" in wid
          and "data-lunaact=\"heart\"" in wid)
    check("[JS] 루나 POI(근접 배지) · 터치 레이캐스트(onLunaTap) · 위치 (3.62, 4.12)",
          "id: 'luna', x: LUNA.x, z: LUNA.z" in wid and "S.onLunaTap()" in wid
          and "const LUNA = { x: 3.62, z: 4.12, dir: -0.72 };" in wid)

    # i18n 4개국어 키
    keys = ["lunaName", "lunaBtn", "lunaPoi", "lunaTtl", "lunaBriefTtl", "lunaBriefNone", "lunaQKospi",
            "lunaQNdx", "lunaQBtc", "lunaQUsd", "lunaPhOpen", "lunaPhPre", "lunaPhClosed", "lunaPhWeekend",
            "lunaSayAllUp", "lunaSayUp", "lunaSayMixed", "lunaSayDown", "lunaSayAllDown", "lunaGreet",
            "lunaCoinBtn", "lunaFortuneBtn", "lunaAiBtn", "lunaReactWave", "lunaReactDance", "lunaReactHeart",
            "lunaCoinLong", "lunaCoinShort", "lunaCoinHold", "lunaCoinLongMeme", "lunaCoinShortMeme",
            "lunaCoinHoldMeme", "lunaCoinDisc", "lunaCoinMeta", "lunaLastCoin", "lunaFortHead", "lunaFortLucky",
            "lunaFortTodo", "lunaWave1", "lunaDance1", "lunaHeart1", "lunaAiHd", "lunaAiPh", "lunaAiSend",
            "lunaAiBack", "lunaAiNote", "lunaAiBub", "lunaHeroName", "lunaHeroRole", "lunaHeroSub",
            "lunaHeroTip", "lunaPickAria", "lunaPersonName", "leoPersonName", "lunaChip1", "lunaChip4", "aiTitle"]
    bad_keys = [k for k in keys if i18n_4(wid, k) != 4]
    check(f"[i18n] 루나·레오 문구 {len(keys)}키 전부 4개국어", not bad_keys, bad_keys[:12])
    # 고지·안전 문구
    check("[안전] 동전 던지기 고지 '재미용이에요! 투자 판단은 본인 몫' · 브리핑 문구에 가짜 숫자 0",
          "재미용이에요! 투자 판단은 본인 몫" in wid
          and not re.search(r"lunaBriefLine[^\n]*\d{2,}", wid)
          and not re.search(r"lunaBriefOne[^\n]*\d{2,}", wid))
    # 워커는 그대로 v1.9.23 (기능 유지)
    wrk = read("worker/index.js")
    check("[워커] v1.9.23 유지 (변경 없음)", "v: '1.9.23'" in wrk)


# ══════════════════════════ 브라우저 도우미 ══════════════════════════
async def shot(pg, path, tries=3):
    for _ in range(tries):
        try:
            await pg.screenshot(path=path)
            im = Image.open(path).convert("RGB")
            g = im.convert("L").resize((64, 64))
            px = list(g.getdata())
            if sum(px) / len(px) > 6:
                return path
        except Exception:
            await pg.wait_for_timeout(400)
    return path


async def dismiss_transient(pg):
    try:
        await pg.evaluate("() => { document.querySelectorAll('.w480-ci-toast,[id^=\"evb\"],.evb,.w480-albanner,.w480-toasts').forEach(e => e.remove()); }")
        await pg.wait_for_timeout(120)
    except Exception:
        pass


def new_listeners(pg, errs, bad, worker_bad=None):
    def on_console(m):
        if m.type == "error":
            t = m.text
            if any(k in t for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR",
                                    "ERR_", "THREE.WebGLProgram", "Shader Error", "upbit.com")):
                return
            errs.append("console:" + t)

    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", on_console)

    def on_resp(r):
        if r.status >= 400:
            if "127.0.0.1" in r.url or "marketlive.kr" in r.url:
                bad.append((r.status, r.url))
            elif worker_bad is not None and "chartlive-proxy" in r.url:
                worker_bad.append((r.status, r.url))
    pg.on("response", on_resp)


async def wait_trading(pg, timeout=60000):
    await pg.wait_for_function(
        "() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState(); return !!(s && s.ready && s.three); }",
        timeout=timeout)


# ══════════════════════════ PC 검수 ══════════════════════════
async def pc_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", user_agent=UA_PC)
    await ctx.add_init_script(GL_COUNT_JS)
    pg = await ctx.new_page()
    errs, bad, wbad = [], [], []
    new_listeners(pg, errs, bad, wbad)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.6'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    await pg.wait_for_timeout(4500)
    ver = await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")
    check(f"[{tag}] PC 페이지 로드 — VERSION {ver}", ver == "v4.12.6")

    # ── ① 홈 AI 증시비서 카드 — 루나 실사 모션 영상 히어로 ──
    async def home_info():
        return await pg.evaluate("""() => {
          const c = document.querySelector('#v480HomeTopSlot .w480-ai'); if (!c) return null;
          const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect();
            return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height),r:Math.round(b.right),b:Math.round(b.bottom)}; };
          const hero = c.querySelector('.w480-ai-luna'), lv = c.querySelector('.w480-ai-lv'), v = c.querySelector('.w480-ai-lvid'), img = c.querySelector('.w480-ai-limg');
          const log = c.querySelector('.w480-log'), chips = c.querySelector('.w480-chips'), form = c.querySelector('form');
          return { title: (c.querySelector('.w480-hd-t b')||{}).textContent||'', name: (c.querySelector('.w480-ai-lname')||{}).textContent||'',
            role: (c.querySelector('.w480-ai-lrole')||{}).textContent||'',
            v: v ? { src: v.getAttribute('src'), poster: v.getAttribute('poster'), autoplay: v.hasAttribute('autoplay'), loop: !!v.loop, muted: !!v.muted,
                     playsinline: v.hasAttribute('playsinline') || v.playsInline, preload: v.getAttribute('preload'),
                     paused: v.paused, rs: v.readyState, vw: v.videoWidth, vh: v.videoHeight, cur: v.currentSrc } : null,
            img: img ? { src: img.getAttribute('src'), disp: getComputedStyle(img).display } : null,
            card: R(c), hero: R(hero), lv: R(lv), logR: R(log), chipsR: R(chips), formR: R(form),
            overflowX: c.scrollWidth - c.clientWidth,
            pick: [...c.querySelectorAll('.w480-ai-lpb')].map(x => ({k: x.getAttribute('data-assist'), on: x.classList.contains('on'), t: x.textContent.trim()})),
            heroText: hero ? hero.textContent.replace(/\\s+/g,' ').trim() : ''
          };
        }""")

    h = await home_info()
    ok_hero = bool(h) and "루나" in h["title"] and "루나" in h["name"] and h["v"] is not None \
              and "{name}" not in (h["heroText"] + h["title"])
    check(f"[{tag}] 홈 AI 카드 — 제목 '{h['title'] if h else ''}' · 히어로 '{h['name'] if h else ''}' · 토글 {[p['t'] for p in h['pick']] if h else ''}",
          ok_hero, h and {"title": h["title"], "name": h["name"], "pick": h["pick"]})
    v = h["v"] if h else None
    ok_vattr = bool(v) and v["autoplay"] and v["loop"] and v["muted"] and v["playsinline"] and v["preload"] == "metadata" \
               and "luna-idle.mp4" in (v["src"] or "") and "luna-poster.webp" in (v["poster"] or "")
    check(f"[{tag}] 홈 영상 속성 — autoplay/loop/muted/playsinline/preload={v['preload'] if v else ''} · src={v['src'] if v else ''}",
          ok_vattr, v)
    # 자동재생 확인 (최대 6초 대기)
    try:
        await pg.wait_for_function("""() => { const v = document.querySelector('#v480HomeTopSlot .w480-ai-lvid');
            return !!v && !v.paused && v.readyState >= 2 && v.videoWidth === 480 && v.videoHeight === 854; }""", timeout=8000)
    except Exception:
        pass
    h = await home_info()
    v = h["v"]
    check(f"[{tag}] 홈 영상 자동재생 — paused={v['paused']} readyState={v['rs']} {v['vw']}×{v['vh']}",
          (not v["paused"]) and v["rs"] >= 2 and v["vw"] == 480 and v["vh"] == 854, v)
    ok_box = bool(h["lv"]) and abs(h["lv"]["w"] / h["lv"]["h"] - 480 / 854) < 0.06 and 110 <= h["lv"]["h"] <= 150
    check(f"[{tag}] 홈 히어로 영상 박스 {h['lv']['w'] if h['lv'] else '-'}×{h['lv']['h'] if h['lv'] else '-'} (세로 슬림 · 비율≈480:854)",
          ok_box, h["lv"])
    ok_noov = bool(h) and h["overflowX"] <= 0 and h["hero"]["b"] <= h["logR"]["y"] + 1 and h["logR"]["b"] <= h["chipsR"]["y"] + 1 \
              and h["chipsR"]["b"] <= h["formR"]["y"] + 1
    check(f"[{tag}] 홈 카드 겹침 0 — 히어로↓{h['hero']['b'] if h else '-'} ≤ 로그↑{h['logR']['y'] if h else '-'} ≤ 칩↑{h['chipsR']['y'] if h else '-'} ≤ 폼↑{h['formR']['y'] if h else '-'} · 가로 넘침 {h['overflowX'] if h else '-'}",
          ok_noov, {"overflowX": h["overflowX"] if h else None})
    await pg.evaluate("() => window.scrollTo(0, 0); const m = document.querySelector('#main'); if (m) m.scrollTop = 0;")
    await dismiss_transient(pg)
    await pg.wait_for_timeout(300)
    await shot(pg, os.path.join(OUT, f"v4126-{'live' if is_live else 'local'}-home-luna.png"))

    # ── ② [👩 루나 | 👨 레오] 토글 — 홈 즉시 전환 ──
    await pg.click("#v480HomeTopSlot .w480-ai-lpb[data-assist='leo']")
    try:
        await pg.wait_for_function("""() => { const v = document.querySelector('#v480HomeTopSlot .w480-ai-lvid');
            return !!v && /leo-idle\\.mp4/.test(v.currentSrc || v.src || '') && !v.paused && v.readyState >= 2 && v.videoWidth === 480; }""", timeout=9000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    h2 = await home_info()
    v2 = h2["v"]
    ok_leo = h2["title"] == "AI 증시비서 레오" and h2["name"] == "🤖 레오" and "leo-idle.mp4" in (v2["src"] or "") \
             and "leo-poster.webp" in (v2["poster"] or "") and "leo-poster.webp" in (h2["img"]["src"] or "") \
             and (not v2["paused"]) and v2["rs"] >= 2 and v2["vw"] == 480 and h2["img"]["disp"] == "none" \
             and [x["on"] for x in h2["pick"]] == [False, True]
    ls = await pg.evaluate("() => localStorage.getItem('ml_ai_assistant')")
    check(f"[{tag}] 레오 전환 — localStorage={ls} · 제목 '{h2['title']}' · 이름 '{h2['name']}' · 영상 {v2['src']} 재생 {not v2['paused']}",
          ok_leo and ls == "leo", {"v": v2, "pick": h2["pick"], "img": h2["img"]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4126-{'live' if is_live else 'local'}-home-leo.png"))

    # 레오 상태에서 홈 카드 AI 질문 기능 정상(겹침 없이 답변 추가)
    try:
        await pg.click("#v480HomeTopSlot .w480-ai .w480-chip")
        await pg.wait_for_function("() => { const b = document.querySelector('#v480HomeTopSlot .w480-ai .w480-log .w480-bub.ai'); return !!b && !b.classList.contains('on') && b.textContent.trim().length > 10; }", timeout=30000)
    except Exception:
        pass
    hq = await home_info()
    hqlog = await pg.evaluate("""() => { const c = document.querySelector('#v480HomeTopSlot .w480-ai'); const l = c.querySelector('.w480-log'); const hero = c.querySelector('.w480-ai-luna');
        const r = l.getBoundingClientRect(), hr = hero.getBoundingClientRect();
        return { bub: l.querySelectorAll('.w480-bub.ai').length, on: l.querySelectorAll('.w480-bub.ai.on').length, logH: Math.round(r.height), heroB: Math.round(hr.bottom), logT: Math.round(r.top) }; }""")
    check(f"[{tag}] 홈 AI 질문·답변 정상 — 답변 버블 {hqlog['bub']}개 · 로딩 잔상 {hqlog['on']} · 히어로↓{hqlog['heroB']} ≤ 로그↑{hqlog['logT']}",
          hqlog["bub"] >= 1 and hqlog["on"] == 0 and hqlog["heroB"] <= hqlog["logT"] + 1, hqlog)

    # 루나로 복귀
    await pg.click("#v480HomeTopSlot .w480-ai-lpb[data-assist='luna']")
    try:
        await pg.wait_for_function("""() => { const v = document.querySelector('#v480HomeTopSlot .w480-ai-lvid');
            return !!v && /luna-idle\\.mp4/.test(v.currentSrc || v.src || '') && !v.paused && v.readyState >= 2; }""", timeout=9000)
    except Exception:
        pass
    ls = await pg.evaluate("() => localStorage.getItem('ml_ai_assistant')")
    check(f"[{tag}] 루나 복귀 — localStorage={ls}", ls == "luna")

    # ── ③ 개미놀이터 → 트레이딩룸 3D ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await wait_trading(pg)
    await pg.wait_for_timeout(2500)
    try:
        await pg.wait_for_function("""() => { const t = window.__ML_TRADING3D; if (!t || !t.lunaInfo) return false; const i = t.lunaInfo();
            return !!i && i.useVideoTex && i.playing && i.vw === 480 && i.vh === 854; }""", timeout=10000)
    except Exception:
        pass
    li = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo()")
    tagtxt = await pg.evaluate("() => { const e = document.querySelector('.w480-tr3-luna-tag'); return e ? { t: e.textContent.trim(), vis: getComputedStyle(e).visibility } : null; }")
    check(f"[{tag}] 3D 홀로그램 — VideoTexture 재생 {li['playing']} · {li['vw']}×{li['vh']} · assist={li['assist']} · src={str(li['vsrc']).split('/')[-1]}",
          bool(li) and li["has"] and li["useVideoTex"] and li["playing"] and li["vw"] == 480 and li["vh"] == 854 and li["assist"] == "luna" and "luna-idle.mp4" in li["vsrc"], li)
    check(f"[{tag}] 루나 이름표 '{tagtxt['t'] if tagtxt else ''}' (보임 {tagtxt['vis'] if tagtxt else ''})",
          bool(tagtxt) and tagtxt["t"] == "🤖 루나 · AI 비서" and tagtxt["vis"] == "visible", tagtxt)
    # 무대 안에서 루나가 화면 밖이 아니고 이름표·홀로그램이 무대 안에 있음
    proj = await pg.evaluate("""() => { const t = window.__ML_TRADING3D; const st = document.querySelector('#view-extra .w480-tr3-stage').getBoundingClientRect();
        const p = t.project(3.62, 1.0, 4.12); const tg = document.querySelector('.w480-tr3-luna-tag').getBoundingClientRect();
        return { p: p ? {x:Math.round(p.x), y:Math.round(p.y), vis:p.visible} : null, stage: {w:Math.round(st.width), h:Math.round(st.height)},
                 tag: {x:Math.round(tg.x), y:Math.round(tg.y), w:Math.round(tg.width), h:Math.round(tg.height), r:Math.round(tg.right), b:Math.round(tg.bottom)},
                 inStage: tg.x >= st.x - 2 && tg.right <= st.right + 2 && tg.y >= st.y - 2 && tg.bottom <= st.bottom + 2 }; }""")
    check(f"[{tag}] 루나 홀로그램·이름표가 무대 안 — project({proj['p']['x'] if proj['p'] else '-'},{proj['p']['y'] if proj['p'] else '-'}) 무대 {proj['stage']['w']}×{proj['stage']['h']} · 이름표 무대 안 {proj['inStage']}",
          bool(proj["p"] and proj["p"]["vis"] and proj["inStage"] and 0 < proj["p"]["x"] < proj["stage"]["w"] and 0 < proj["p"]["y"] < proj["stage"]["h"]), proj)

    stage_js = "() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); s.scrollIntoView({block:'center'}); }"
    # 밤 모드
    await pg.evaluate("() => { const b = document.querySelector('[data-tr3theme=\"night\"]'); if (b) b.click(); }")
    try:
        await pg.wait_for_function("() => window.__ML_TRADING3D.getState().themeK <= 0.2", timeout=8000)
    except Exception:
        pass
    await pg.evaluate(stage_js)
    await pg.wait_for_timeout(900)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4126-{'live' if is_live else 'local'}-tr-luna-night.png"))
    thn = await pg.evaluate("() => window.__ML_TRADING3D.getState().themeK")
    check(f"[{tag}] 밤 모드 캡처 (themeK {thn})", thn <= 0.35, thn)

    # 낮 모드
    await pg.evaluate("() => { const b = document.querySelector('[data-tr3theme=\"day\"]'); if (b) b.click(); }")
    try:
        await pg.wait_for_function("() => window.__ML_TRADING3D.getState().themeK >= 0.85", timeout=8000)
    except Exception:
        pass
    await pg.evaluate(stage_js)
    await pg.wait_for_timeout(900)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4126-{'live' if is_live else 'local'}-tr-luna-day.png"))
    thd = await pg.evaluate("() => window.__ML_TRADING3D.getState().themeK")
    check(f"[{tag}] 낮 모드 캡처 (themeK {thd})", thd >= 0.8, thd)

    # ── ④ '루나 · AI 비서' 버튼 → 인터랙션 시트 ──
    btn = await pg.evaluate("""() => { const b = document.querySelector('.w480-luna-open'); if (!b) return null; b.scrollIntoView({block:'center'});
        const r = b.getBoundingClientRect(); return { t: b.textContent.trim(), x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2), w: Math.round(r.width), h: Math.round(r.height) }; }""")
    check(f"[{tag}] 트레이딩룸 '루나 · AI 비서' 버튼 — '{btn['t'] if btn else ''}' ({btn['w'] if btn else '-'}×{btn['h'] if btn else '-'})",
          bool(btn) and "루나" in btn["t"] and btn["w"] > 60 and btn["h"] >= 30, btn)
    await pg.wait_for_timeout(300)
    await pg.click(".w480-luna-open")
    await pg.wait_for_timeout(700)
    sheet = await pg.evaluate("""() => {
      const s = document.querySelector('.w480-luna-sheet'); if (!s || s.hidden) return null;
      const p = s.querySelector('.w480-luna-panel'); const pr = p.getBoundingClientRect();
      const R = (e) => { const b = e.getBoundingClientRect(); return {x:Math.round(b.x),y:Math.round(b.y),r:Math.round(b.right),b:Math.round(b.bottom),w:Math.round(b.width),h:Math.round(b.height)}; };
      const btns = [...s.querySelectorAll('.w480-luna-view[data-lunaview="main"] button')].map(e => ({ t: e.textContent.replace(/\\s+/g,' ').trim(), ...R(e),
        inPanel: e.getBoundingClientRect().left >= pr.left - 1 && e.getBoundingClientRect().right <= pr.right + 1 && e.getBoundingClientRect().bottom <= pr.bottom + 1 }));
      const bl = s.querySelector('.w480-luna-bline');
      return { panel: R(p), vw: innerWidth, vh: innerHeight, btns,
        bline: bl.textContent, blineCut: bl.scrollWidth - bl.clientWidth,
        qs: [...s.querySelectorAll('.w480-luna-q')].map(e => ({ t: e.textContent.replace(/\\s+/g,' ').trim(),
              v: e.querySelector('.w480-luna-qv').textContent, p: e.querySelector('.w480-luna-qp').textContent, cls: e.querySelector('.w480-luna-qp').className })),
        cmt: s.querySelector('.w480-luna-bcmt').textContent.replace(/\\s+/g,' ').trim(),
        overflowX: p.scrollWidth - p.clientWidth, scrollH: p.scrollHeight, clientH: p.clientHeight,
        av: (s.querySelector('.w480-luna-av img')||{}).getAttribute ? s.querySelector('.w480-luna-av img').getAttribute('src') : '',
        pick: [...s.querySelectorAll('.w480-luna-pb')].map(e => ({ k: e.getAttribute('data-assist'), on: e.classList.contains('on'), t: e.textContent.trim() })),
        title: s.querySelector('.w480-luna-ttl').textContent, sub: s.querySelector('.w480-luna-sub').textContent,
        btime: s.querySelector('.w480-luna-btime').textContent };
    }""")
    ok_sheet = bool(sheet) and sheet["panel"]["w"] <= 521 and sheet["panel"]["y"] >= 0 and sheet["panel"]["b"] <= sheet["vh"] + 1 \
               and sheet["overflowX"] <= 0 and all(b["inPanel"] for b in sheet["btns"]) and len(sheet["btns"]) == 6
    check(f"[{tag}] 루나 시트 열림 — 패널 {sheet['panel']['w']}×{sheet['panel']['h']} @({sheet['panel']['x']},{sheet['panel']['y']}) · 버튼 {len(sheet['btns'])}개 전부 패널 안 {all(b['inPanel'] for b in sheet['btns'])} · 가로 넘침 {sheet['overflowX']}",
          ok_sheet, sheet and {"panel": sheet["panel"], "ovx": sheet["overflowX"], "btns": [b["t"] for b in sheet["btns"]]})
    ph_leak = await pg.evaluate("() => (document.querySelector('.w480-luna-sheet').textContent.match(/\\{[a-z]+\\}/g) || [])")
    check(f"[{tag}] 시트 문구 치환 누락 0 ('{{name}}' 잔여 {ph_leak})", not ph_leak, ph_leak)
    check(f"[{tag}] 시트 헤더 — '{sheet['title']}' · '{sheet['sub']}' · 포스터 {sheet['av']} · 토글 루나 ON",
          "루나" in sheet["title"] and "luna-poster.webp" in sheet["av"] and [p["on"] for p in sheet["pick"]] == [True, False],
          {"title": sheet["title"], "av": sheet["av"], "pick": sheet["pick"]})

    # ── ⑤ 실시간 한 줄 장 보고 — 실제 quotes 와 일치 (가짜 숫자 0) ──
    brief = await pg.evaluate("() => window.__ML_TRADING3D.lunaBrief()")
    quotes = await pg.evaluate("""() => { const o = (window.__ml && window.__ml.quotes) || null; if (!o) return null; const r = {};
        for (const k of ['kospi','ndx','btc','usdkrw']) r[k] = o[k] ? { p: o[k].p, pc: o[k].pc } : null; return r; }""")
    ok_real = bool(brief) and brief["n"] >= 1 and bool(quotes)
    if ok_real:
        for r in brief["rows"]:
            q = quotes.get(r["id"])
            if r["p"] is None:
                ok_real = ok_real and (q is None or q.get("p") in (None, 0))
            else:
                ok_real = ok_real and q is not None and abs(r["p"] - q["p"]) <= max(0.02, abs(q["p"]) * 0.001)
    check(f"[{tag}] 한 줄 장 보고 = 실제 시세 {brief['n']}종 — '{brief['line'][:86]}…' (mood {brief['mood']} · {brief['phase']})",
          ok_real, {"rows": brief["rows"], "quotes": quotes})
    dom_ok = bool(sheet) and sheet["bline"].startswith(brief["line"][:20]) and len(sheet["qs"]) == 4 \
             and all(len(q["t"]) > 3 for q in sheet["qs"]) and sheet["blineCut"] <= 0 \
             and ("%" in sheet["bline"]) and (("국장" in sheet["cmt"]) or ("장" in sheet["cmt"]))
    check(f"[{tag}] 시트 브리핑 카드 — 문구 잘림 {sheet['blineCut']} · 칩 4개 {[q['t'] for q in sheet['qs']]}",
          dom_ok, {"bline": sheet["bline"][:90], "cmt": sheet["cmt"]})

    # ── ⑥ 오늘의 트레이딩 운세 ──
    await pg.click(".w480-luna-fork")
    await pg.wait_for_timeout(450)
    fort = await pg.evaluate("""() => { const c = document.querySelector('.w480-luna-fcard');
        if (!c || c.hidden) return null;
        const g = (s) => (c.querySelector(s) || {}).textContent || '';
        return { head: g('.w480-luna-fhead'), msg: g('.w480-luna-fmsg'), lucky: g('.w480-luna-flucky'), todo: g('.w480-luna-ftodo'),
                 r: (() => { const b = c.getBoundingClientRect(); return { y: Math.round(b.y), b: Math.round(b.bottom) }; })() }; }""")
    f1 = await pg.evaluate("() => window.__ML_TRADING3D.lunaFortune()")
    f2 = await pg.evaluate("() => window.__ML_TRADING3D.lunaFortune()")
    ok_f = bool(fort) and fort["lucky"].isdigit() and 1 <= int(fort["lucky"]) <= 99 and len(fort["msg"]) > 12 and len(fort["todo"]) > 1 \
            and "운세" in fort["head"] and f1["lucky"] == f2["lucky"] and f1["idx"] == f2["idx"]
    check(f"[{tag}] 오늘의 트레이딩 운세 — '{fort['head'] if fort else ''}' · 럭키 {fort['lucky'] if fort else ''} · 추천 '{fort['todo'] if fort else ''}' (같은 날 동일 {f1['lucky'] == f2['lucky']})",
          ok_f, fort)

    # ── ⑦ 리액션 버튼 — 댄스(시트 닫힘·모션·말풍선) & 하트 ──
    await pg.click(".w480-luna-react[data-lunaact='dance']")
    try:
        await pg.wait_for_function("() => window.__ML_TRADING3D.lunaState().act === 'dance' && window.__ML_TRADING3D.lunaState().actEl > 0.15", timeout=4000)
    except Exception:
        pass
    ds = await pg.evaluate("() => ({ st: window.__ML_TRADING3D.lunaState(), sheetHidden: document.querySelector('.w480-luna-sheet').hidden, bub: document.querySelector('.w480-tr3-luna-bub').textContent, bubOn: document.querySelector('.w480-tr3-luna-bub').classList.contains('on'), info: window.__ML_TRADING3D.lunaInfo() })")
    check(f"[{tag}] 💃 댄스 리액션 — act={ds['st']['act']} dur={ds['st']['actDur']} el={ds['st']['actEl']} · 시트 닫힘 {ds['sheetHidden']} · 말풍선 '{ds['bub'][:26]}' ({ds['bubOn']})",
          ds["st"]["act"] == "dance" and ds["sheetHidden"] and ds["bubOn"] and len(ds["bub"]) > 3 and ds["st"]["actDur"] == 2.1, ds["st"])

    # 하트 (API) — 하트 스프라이트 표시
    await pg.wait_for_timeout(2300)
    await pg.evaluate("() => window.__ML_TRADING3D.lunaAct('heart')")
    try:
        await pg.wait_for_function("() => window.__ML_TRADING3D.lunaInfo().hearts > 0", timeout=4000)
    except Exception:
        pass
    hi = await pg.evaluate("() => ({ info: window.__ML_TRADING3D.lunaInfo(), st: window.__ML_TRADING3D.lunaState() })")
    check(f"[{tag}] 💖 하트 리액션 — act={hi['st']['act']} · 하트 스프라이트 {hi['info']['hearts']}개",
          hi["st"]["act"] == "heart" and hi["info"]["hearts"] > 0, {"hearts": hi["info"]["hearts"]})

    # 인사하기 (버튼)
    await pg.wait_for_timeout(2200)
    await pg.evaluate("() => window.__ML_TRADING3D.lunaOpen('main')")
    await pg.wait_for_timeout(400)
    await pg.click(".w480-luna-react[data-lunaact='wave']")
    await pg.wait_for_timeout(500)
    wv = await pg.evaluate("() => window.__ML_TRADING3D.lunaState()")
    check(f"[{tag}] 👋 인사하기 — act={wv['act']} · 말풍선 on {wv['bubOn']} · '{wv['bub'][:30]}'",
          wv["act"] == "wave" and wv["bubOn"] and "{name}" not in wv["bub"], wv)

    # ── ⑧ 롱·숏 동전 던지기 ──
    await pg.wait_for_timeout(1500)
    await pg.evaluate(stage_js)
    await pg.evaluate("() => window.__ML_TRADING3D.lunaOpen('main')")
    await pg.wait_for_timeout(450)
    await pg.click(".w480-luna-btn[data-lunaact='coin']")
    try:
        await pg.wait_for_function("() => window.__ML_TRADING3D.lunaState().cardOn === true", timeout=9000)
    except Exception:
        pass
    await pg.wait_for_timeout(120)
    coin = await pg.evaluate("""() => { const r = document.querySelector('.w480-tr3-luna-res'); const st = document.querySelector('#view-extra .w480-tr3-stage').getBoundingClientRect();
        const b = r.getBoundingClientRect();
        return { hidden: r.hidden, res: r.getAttribute('data-result'), txt: r.textContent.replace(/\\s+/g,' ').trim(), big: (r.querySelector('.w480-luna-rbig')||{}).textContent||'',
                 meme: (r.querySelector('.w480-luna-rmeme')||{}).textContent||'', disc: (r.querySelector('.w480-luna-rdisc')||{}).textContent||'',
                 rect: { x: Math.round(b.x - st.x), y: Math.round(b.y - st.y), w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right - st.x), b: Math.round(b.bottom - st.y) },
                 stage: { w: Math.round(st.width), h: Math.round(st.height) },
                 st: window.__ML_TRADING3D.lunaState(), info: window.__ML_TRADING3D.lunaInfo() }; }""")
    await shot(pg, os.path.join(OUT, f"v4126-{'live' if is_live else 'local'}-luna-coin.png"))
    exp_big = {"long": "📈 롱!", "short": "📉 숏!", "hold": "😐 관망!"}
    in_stage = coin["rect"]["x"] >= 0 and coin["rect"]["r"] <= coin["stage"]["w"] and coin["rect"]["y"] >= 0 and coin["rect"]["b"] <= coin["stage"]["h"]
    ok_coin = (not coin["hidden"]) and coin["res"] in exp_big and coin["big"] == exp_big[coin["res"]] \
              and "재미용이에요" in coin["disc"] and len(coin["meme"]) > 6 and coin["st"]["card"] == coin["res"] \
              and coin["st"]["act"] == "coin" and in_stage
    check(f"[{tag}] 🪙 롱·숏 동전 — 결과 '{coin['big']}' ({coin['res']}) · '{coin['meme'][:28]}' · '{coin['disc']}' · 카드 무대 안 {in_stage} · 동전 3D {coin['info']['coinVisible']}",
          ok_coin, {"rect": coin["rect"], "stage": coin["stage"], "act": coin["st"]["act"], "actEl": coin["st"]["actEl"]})

    # ── ⑨ AI 증시비서에게 묻기 (기존 answerAsk · 워커 v1.9.23) ──
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => window.__ML_TRADING3D.lunaOpen('main')")
    await pg.wait_for_timeout(400)
    await pg.click(".w480-luna-ai")
    await pg.wait_for_timeout(500)
    aiv = await pg.evaluate("""() => { const s = document.querySelector('.w480-luna-sheet'); const w = s.querySelector('[data-lunaview="ai"]'); const m = s.querySelector('[data-lunaview="main"]');
        return { aiShown: !w.hidden, mainHidden: m.hidden, hd: s.querySelector('.w480-luna-aihdt').textContent, chips: [...s.querySelectorAll('.w480-luna-aichips .w480-chip')].map(c=>c.textContent),
                 ph: (s.querySelector('.w480-luna-aiform input')||{}).placeholder||'', initBub: s.querySelectorAll('.w480-luna-log .w480-bub').length }; }""")
    check(f"[{tag}] AI 보기 — '{aiv['hd']}' · 칩 {aiv['chips']} · 첫 안내 {aiv['initBub']}개",
          aiv["aiShown"] and aiv["mainHidden"] and "루나" in aiv["hd"] and len(aiv["chips"]) == 4 and aiv["initBub"] >= 1, aiv)
    ans = await pg.evaluate("""async () => { const r = await window.__ML_TRADING3D.lunaAsk('오늘 장 어때?');
        const lg = document.querySelector('.w480-luna-log').getBoundingClientRect(); const pe = document.querySelector('.w480-luna-panel'); const p = pe.getBoundingClientRect();
        const bad = []; pe.querySelectorAll('*').forEach(e => { const b = e.getBoundingClientRect(); if (b.right > p.right + 1.5) bad.push(String(e.className).slice(0, 28) + ':+' + Math.round(b.right - p.right)); });
        return { ok: !!r, html: r ? r.html.length : 0, bubs: document.querySelectorAll('.w480-luna-log .w480-bub').length,
                 on: document.querySelectorAll('.w480-luna-log .w480-bub.on').length, last: (() => { const L = document.querySelectorAll('.w480-luna-log .w480-bub.ai'); const e = L[L.length-1]; return e ? e.textContent.replace(/\\s+/g,' ').trim().slice(0,120) : ''; })(),
                 lgR: Math.round(lg.right), prR: Math.round(p.right), psw: pe.scrollWidth, pcw: pe.clientWidth, bad: bad.slice(0, 6),
                 inPanel: lg.right <= p.right + 1 && pe.scrollWidth <= pe.clientWidth }; }""")
    check(f"[{tag}] 루나 AI 질문·답변 — 답변 {ans['html']}자 · 버블 {ans['bubs']}개 · 로딩 잔상 {ans['on']} · 로그 우 {ans['lgR']}≤패널 우 {ans['prR']} · 패널 sw {ans['psw']}/cw {ans['pcw']} · '{ans['last'][:60]}'",
          ans["ok"] and ans["html"] > 40 and ans["bubs"] >= 3 and ans["on"] == 0 and ans["inPanel"], ans)

    # ── ⑩ 시트 안 [👨 레오] 토글 — 3D 홀로그램 즉시 전환 ──
    await pg.click(".w480-luna-pb[data-assist='leo']")
    try:
        await pg.wait_for_function("""() => { const i = window.__ML_TRADING3D.lunaInfo(); return !!i && i.assist === 'leo' && /leo-idle\\.mp4/.test(i.vsrc || '') && i.useVideoTex && i.playing && i.vw === 480; }""", timeout=10000)
    except Exception:
        pass
    await pg.wait_for_timeout(700)
    leo = await pg.evaluate("""() => ({ ls: localStorage.getItem('ml_ai_assistant'), info: window.__ML_TRADING3D.lunaInfo(),
        tag: document.querySelector('.w480-tr3-luna-tag').textContent.trim(), ttl: document.querySelector('.w480-luna-ttl').textContent,
        av: document.querySelector('.w480-luna-av img').getAttribute('src'), pick: [...document.querySelectorAll('.w480-luna-pb')].map(e=>e.classList.contains('on')),
        btn: document.querySelector('.w480-luna-open').textContent.replace(/\\s+/g,' ').trim(), aiBtn: document.querySelector('.w480-luna-ai').textContent.trim() })""")
    ok_l = leo["ls"] == "leo" and leo["info"]["assist"] == "leo" and "leo-idle.mp4" in leo["info"]["vsrc"] and leo["info"]["useVideoTex"] and leo["info"]["playing"] \
           and leo["tag"] == "🤖 레오 · AI 비서" and "레오" in leo["ttl"] and "leo-poster.webp" in leo["av"] and leo["pick"] == [False, True] \
           and "레오" in leo["btn"] and "레오" in leo["aiBtn"]
    check(f"[{tag}] 시트 [👨 레오] 전환 — 이름표 '{leo['tag']}' · 홀로그램 {leo['info']['vsrc'].split('/')[-1]} 재생 {leo['info']['playing']} · 포스터 {leo['av'].split('/')[-1]} · 버튼 '{leo['btn']}'",
          ok_l, {"info": leo["info"], "pick": leo["pick"], "aiBtn": leo["aiBtn"]})
    await pg.evaluate("() => window.__ML_TRADING3D.lunaClose()")
    await pg.wait_for_timeout(2000)
    await pg.evaluate(stage_js)
    await pg.wait_for_timeout(600)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4126-{'live' if is_live else 'local'}-tr-leo.png"))

    # 루나로 복귀 (시트 토글로)
    await pg.evaluate("() => window.__ML_TRADING3D.lunaOpen('main')")
    await pg.wait_for_timeout(400)
    await pg.click(".w480-luna-pb[data-assist='luna']")
    try:
        await pg.wait_for_function("""() => { const i = window.__ML_TRADING3D.lunaInfo(); return !!i && i.assist === 'luna' && /luna-idle\\.mp4/.test(i.vsrc || '') && i.useVideoTex && i.playing; }""", timeout=10000)
    except Exception:
        pass
    await pg.evaluate("() => window.__ML_TRADING3D.lunaClose()")
    check(f"[{tag}] 시트 [👩 루나] 복귀", (await pg.evaluate("() => localStorage.getItem('ml_ai_assistant')")) == "luna")

    # ── ⑪ 웹지엘 왕복 2회 — dispose·재생성·누수 0 ──
    for i in range(2):
        await pg.evaluate("() => window.__ML_SPACES.switchTo('church')")
        await pg.wait_for_timeout(900)
        gl_left = await pg.evaluate("() => ({ gl: window.__GL ? { live: window.__GL.live, created: window.__GL.created, lost: window.__GL.lost } : null, vids: document.querySelectorAll('.w480-tr3-vidsrc').length })")
        await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
        await wait_trading(pg)
        await pg.wait_for_timeout(1500)
        gl_back = await pg.evaluate("() => ({ gl: window.__GL ? { live: window.__GL.live, created: window.__GL.created, lost: window.__GL.lost } : null, vids: document.querySelectorAll('.w480-tr3-vidsrc').length, info: window.__ML_TRADING3D.lunaInfo() })")
        check(f"[{tag}] 방 왕복 {i + 1}회 — 채널 나갈 때 video {gl_left['vids']}개·GL live {gl_left['gl']['live'] if gl_left['gl'] else '-'} → 돌아와 video {gl_back['vids']}개 · GL live {gl_back['gl']['live'] if gl_back['gl'] else '-'} · 루나 재생 {gl_back['info']['playing'] if gl_back['info'] else '-'}",
              gl_left["vids"] == 0 and gl_back["vids"] == 1 and gl_back["info"]["playing"] and gl_back["info"]["useVideoTex"]
              and (gl_left["gl"] is None or gl_left["gl"]["live"] <= 1), {"left": gl_left, "back": gl_back})

    check(f"[{tag}] PC JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad, {"errs": errs[:5], "bad": bad[:5], "worker_bad": wbad[:3]})
    await ctx.close()
    await b.close()


# ══════════════════════════ 모바일 검수 (390×844) ══════════════════════════
async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M, device_scale_factor=2, has_touch=True, is_mobile=True)
    await ctx.add_init_script(GL_COUNT_JS)
    pg = await ctx.new_page()
    errs, bad, wbad = [], [], []
    new_listeners(pg, errs, bad, wbad)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.6'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    await pg.wait_for_timeout(4500)

    # ── 홈 AI 카드 (모바일) ──
    hm = await pg.evaluate("""() => {
      const c = document.querySelector('#v480HomeTopSlot .w480-ai'); const R = (e) => { const b = e.getBoundingClientRect(); return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height),r:Math.round(b.right),b:Math.round(b.bottom)}; };
      const hero = c.querySelector('.w480-ai-luna'), lv = c.querySelector('.w480-ai-lv'), v = c.querySelector('.w480-ai-lvid');
      const log = c.querySelector('.w480-log'), chips = c.querySelector('.w480-chips'), form = c.querySelector('form');
      return { card: R(c), hero: R(hero), lv: R(lv), log: R(log), chips: R(chips), form: R(form),
        overflowX: c.scrollWidth - c.clientWidth, heroTextCut: hero.scrollWidth - hero.clientWidth,
        video: v ? { paused: v.paused, rs: v.readyState, vw: v.videoWidth, vh: v.videoHeight, src: v.getAttribute('src') } : null,
        picks: [...c.querySelectorAll('.w480-ai-lpb')].map(e => ({ ...R(e), t: e.textContent.trim() })),
        title: c.querySelector('.w480-hd-t b').textContent, name: c.querySelector('.w480-ai-lname').textContent };
    }""")
    ok_hm = hm["overflowX"] <= 0 and hm["heroTextCut"] <= 0 and hm["hero"]["h"] <= 190 and hm["hero"]["b"] <= hm["chips"]["y"] + 1 \
            and hm["lv"]["h"] <= 150 and hm["lv"]["r"] <= hm["card"]["r"] and hm["video"] and (not hm["video"]["paused"]) \
            and hm["video"]["vw"] == 480 and all(p["r"] <= hm["card"]["r"] for p in hm["picks"])
    check(f"[{tag}] 모바일 홈 AI 카드 — 히어로 {hm['hero']['w']}×{hm['hero']['h']} · 영상 박스 {hm['lv']['w']}×{hm['lv']['h']} · 넘침 {hm['overflowX']} · 영상 재생 {not hm['video']['paused'] if hm['video'] else '-'}",
          ok_hm, {"hero": hm["hero"], "lv": hm["lv"], "video": hm["video"], "ovx": hm["overflowX"], "heroTextCut": hm["heroTextCut"]})
    await pg.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); }")
    await dismiss_transient(pg)
    await pg.wait_for_timeout(300)
    await shot(pg, os.path.join(OUT, f"v4126-{'live' if is_live else 'local'}-mob-home-luna.png"))

    # ── 모바일: 개미놀이터 → 트레이딩룸 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await wait_trading(pg)
    await pg.wait_for_timeout(2600)
    try:
        await pg.wait_for_function("() => { const t = window.__ML_TRADING3D; if (!t || !t.lunaInfo) return false; const i = t.lunaInfo(); return !!i && i.useVideoTex && i.playing && i.vw === 480; }", timeout=10000)
    except Exception:
        pass
    mi = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo()")
    check(f"[{tag}] 모바일 3D 홀로그램 재생 — useVideoTex {mi['useVideoTex']} · playing {mi['playing']} · {mi['vw']}×{mi['vh']}",
          bool(mi) and mi["useVideoTex"] and mi["playing"] and mi["vw"] == 480, mi)

    # v4.12.5 회귀 — 3D 무대 우측 상단 [📷][⛶]
    await pg.evaluate("""() => { const w = document.querySelector('#view-extra .w480-sp-world'); const b = w && w.querySelector('.w480-sp-bar');
        const m = document.querySelector('#main'); if (b) m.scrollTop = Math.max(0, b.getBoundingClientRect().top + m.scrollTop - 100); }""")
    await pg.wait_for_timeout(500)
    tr = await pg.evaluate("""() => { const st = document.querySelector('#view-extra .w480-tr3-stage').getBoundingClientRect();
        const cap = document.querySelector('#view-extra .w480-cap-instage, #view-extra .w480-pr-capbtn');
        const q = (s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), r: Math.round(r.right), b: Math.round(r.bottom), w: Math.round(r.width) }; };
        const c = cap ? cap.getBoundingClientRect() : null;
        return { stage: { x: Math.round(st.x), y: Math.round(st.y), r: Math.round(st.right), w: Math.round(st.width), h: Math.round(st.height) },
                 cap: c ? { x: Math.round(c.x), y: Math.round(c.y), r: Math.round(c.right), b: Math.round(c.bottom) } : null,
                 fs: q('#view-extra .w480-pr-fsbtn'), tool: q('#view-extra .w480-sp-tools') }; }""")
    ok_tr = bool(tr["cap"]) and tr["cap"]["r"] >= tr["stage"]["r"] - 60 and tr["cap"]["x"] > tr["stage"]["x"] + tr["stage"]["w"] / 2 \
             and tr["cap"]["y"] <= tr["stage"]["y"] + 70
    check(f"[{tag}] [v4.12.5 회귀] 3D 무대 우측 상단 📷 — ({tr['cap']['x'] if tr['cap'] else '-'},{tr['cap']['y'] if tr['cap'] else '-'}) 무대 r{tr['stage']['r']}",
          ok_tr, tr)

    # ── 모바일: 루나 시트 열기 (버튼 클릭) ──
    await pg.evaluate("() => { const b = document.querySelector('.w480-luna-open'); if (b) b.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(350)
    await pg.click(".w480-luna-open")
    await pg.wait_for_timeout(700)
    ms = await pg.evaluate("""() => { const s = document.querySelector('.w480-luna-sheet'); if (!s || s.hidden) return null;
        const p = s.querySelector('.w480-luna-panel'); const pr = p.getBoundingClientRect();
        const R = (e) => { const b = e.getBoundingClientRect(); return {x:Math.round(b.x),y:Math.round(b.y),r:Math.round(b.right),b:Math.round(b.bottom),w:Math.round(b.width),h:Math.round(b.height)}; };
        const btns = [...s.querySelectorAll('.w480-luna-view[data-lunaview="main"] button')].map(e => ({ t: e.textContent.replace(/\\s+/g,' ').trim(), ...R(e),
          inPanel: e.getBoundingClientRect().left >= pr.left - 1 && e.getBoundingClientRect().right <= pr.right + 1 && e.getBoundingClientRect().top >= pr.top - 1 && e.getBoundingClientRect().bottom <= pr.bottom + 1,
          inVp: e.getBoundingClientRect().right <= innerWidth + 1 && e.getBoundingClientRect().left >= -1 }));
        const bl = s.querySelector('.w480-luna-bline');
        const qs = [...s.querySelectorAll('.w480-luna-q')].map(e => { const b = e.getBoundingClientRect(); return { r: Math.round(b.right), b: Math.round(b.bottom), cut: e.scrollWidth - e.clientWidth }; });
        return { panel: R(p), vw: innerWidth, vh: innerHeight, btns, blineCut: bl.scrollWidth - bl.clientWidth, qs,
                 overflowX: p.scrollWidth - p.clientWidth, scrollH: p.scrollHeight, clientH: p.clientHeight,
                 hdrCut: [...s.querySelectorAll('.w480-luna-hd > *')].map(e => e.getBoundingClientRect().right).reduce((m, v) => Math.max(m, v), 0) - pr.right,
                 pick: [...s.querySelectorAll('.w480-luna-pb')].map(e => ({ ...R(e), t: e.textContent.trim() })) }; }""")
    ok_ms = bool(ms) and ms["panel"]["x"] >= 0 and ms["panel"]["r"] <= ms["vw"] + 1 and ms["panel"]["y"] >= 0 and ms["panel"]["b"] <= ms["vh"] + 1 \
               and ms["overflowX"] <= 0 and ms["blineCut"] <= 1 and all(q["cut"] <= 1 for q in ms["qs"]) and all(b["inPanel"] and b["inVp"] for b in ms["btns"]) \
               and ms["hdrCut"] <= 1 and len(ms["btns"]) == 6
    check(f"[{tag}] 모바일 루나 시트 — 패널 {ms['panel']['w']}×{ms['panel']['h']} @({ms['panel']['x']},{ms['panel']['y']})↓{ms['panel']['b']} (뷰포트 {ms['vw']}×{ms['vh']}) · 가로 넘침 {ms['overflowX']} · 문구 잘림 {ms['blineCut']} · 버튼 {len(ms['btns'])}개 전부 안 {all(b['inPanel'] and b['inVp'] for b in ms['btns'])}",
          ok_ms, {"panel": ms["panel"], "ovx": ms["overflowX"], "blCut": ms["blineCut"], "hdrCut": ms["hdrCut"], "scrollH": ms["scrollH"], "clientH": ms["clientH"]})
    check(f"[{tag}] 모바일 시트 헤더 가로 정렬 — 넘침 {ms['hdrCut'] if ms else '-'} · 토글 [👩 루나] {[p['t'] for p in ms['pick']] if ms else ''}",
          bool(ms) and ms["hdrCut"] <= 1 and len(ms["pick"]) == 2, ms["pick"] if ms else None)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4126-{'live' if is_live else 'local'}-mob-luna-sheet.png"))

    # 모바일: 운세 → 동전 결과 카드 무대 안 확인
    await pg.click(".w480-luna-fork")
    await pg.wait_for_timeout(400)
    mf = await pg.evaluate("""() => { const c = document.querySelector('.w480-luna-fcard'); if (!c || c.hidden) return null;
        const b = c.getBoundingClientRect(); const p = document.querySelector('.w480-luna-panel').getBoundingClientRect();
        return { lucky: c.querySelector('.w480-luna-flucky').textContent, todo: c.querySelector('.w480-luna-ftodo').textContent, inPanel: b.right <= p.right + 1 && b.left >= p.left - 1, cut: c.scrollWidth - c.clientWidth }; }""")
    check(f"[{tag}] 모바일 운세 카드 — 럭키 {mf['lucky'] if mf else '-'} · '{mf['todo'] if mf else '-'}' · 패널 안 {mf['inPanel'] if mf else '-'}",
          bool(mf) and mf["lucky"].isdigit() and mf["inPanel"] and mf["cut"] <= 1, mf)
    await pg.click(".w480-luna-btn[data-lunaact='coin']")
    try:
        await pg.wait_for_function("() => window.__ML_TRADING3D.lunaState().cardOn === true", timeout=9000)
    except Exception:
        pass
    await pg.wait_for_timeout(120)
    mc = await pg.evaluate("""() => { const r = document.querySelector('.w480-tr3-luna-res'); const st = document.querySelector('#view-extra .w480-tr3-stage').getBoundingClientRect();
        const b = r.getBoundingClientRect(); return { hidden: r.hidden, res: r.getAttribute('data-result'), txt: r.textContent.replace(/\\s+/g,' ').trim(),
          inStage: b.left >= st.left - 1 && b.right <= st.right + 1 && b.top >= st.top - 1 && b.bottom <= st.bottom + 1,
          w: Math.round(b.width), cut: r.scrollWidth - r.clientWidth }; }""")
    check(f"[{tag}] 모바일 동전 결과 카드 무대 안 — '{mc['txt'][:44]}' · 무대 안 {mc['inStage']} · 가로 넘침 {mc['cut']}",
          (not mc["hidden"]) and mc["res"] in ("long", "short", "hold") and mc["inStage"] and mc["cut"] <= 1 and "재미용이에요" in mc["txt"], mc)
    await pg.wait_for_timeout(600)
    await shot(pg, os.path.join(OUT, f"v4126-{'live' if is_live else 'local'}-mob-luna-coin.png"))

    check(f"[{tag}] 모바일 JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad, {"errs": errs[:5], "bad": bad[:5], "worker_bad": wbad[:3]})
    await ctx.close()
    await b.close()


# ══════════════════════════ 접근성: prefers-reduced-motion ══════════════════════════
async def reduced_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", user_agent=UA_PC, reduced_motion="reduce")
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.6'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    await pg.wait_for_timeout(3500)
    rm = await pg.evaluate("""() => { const c = document.querySelector('#v480HomeTopSlot .w480-ai'); const v = c.querySelector('.w480-ai-lvid'), im = c.querySelector('.w480-ai-limg');
        return { vDisp: getComputedStyle(v).display, iDisp: getComputedStyle(im).display, paused: v.paused, imgOk: im.complete && im.naturalWidth === 480,
                 imgSrc: im.getAttribute('src'), bank: localStorage.getItem('ml_ai_assistant') }; }""")
    check(f"[{tag}] prefers-reduced-motion 홈 — 영상 {rm['vDisp']} · 포스터 {rm['iDisp']} (로드 {rm['imgOk']}) · 영상 일시정지 {rm['paused']}",
          rm["vDisp"] == "none" and rm["iDisp"] != "none" and rm["paused"] and rm["imgOk"], rm)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1000)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await wait_trading(pg)
    await pg.wait_for_timeout(1800)
    rm2 = await pg.evaluate("() => ({ info: window.__ML_TRADING3D.lunaInfo(), vids: document.querySelectorAll('.w480-tr3-vidsrc').length })")
    check(f"[{tag}] prefers-reduced-motion 트레이딩룸 — video 미생성 {rm2['info']['has'] is False} · vids {rm2['vids']}개 · reducedMotion {rm2['info']['reducedMotion']} · 포스터 패널 유지",
          rm2["info"]["has"] is False and rm2["vids"] == 0 and rm2["info"]["reducedMotion"] is True and rm2["info"]["useVideoTex"] is False, rm2["info"])
    check(f"[{tag}] reduced-motion JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad, {"errs": errs[:3], "bad": bad[:3]})
    await ctx.close()
    await b.close()


async def runtime(p, base, tag, is_live):
    await pc_runtime(p, base, tag, is_live)
    await mobile_runtime(p, base, tag, is_live)
    await reduced_runtime(p, base, tag, is_live)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    if not args.local and not args.live:
        args.local = True

    static_checks()

    if args.local:
        httpd = serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            await runtime(p, base, "local", False)
        httpd.shutdown()

    if args.live:
        async with async_playwright() as p:
            await runtime(p, LIVE, "live", True)

    print(f"\n===== v4.12.6 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v4126-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "base": LIVE if args.live else "local"},
                  f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

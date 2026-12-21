#!/usr/bin/env python3
"""v4.12.11 검수 — 🎞️ 루나·레오 10초 심리스 무한 루프 + talk 오버레이 (홈 AI 히어로 · 트레이딩룸 3D 홀로그램 공통)

  [핵심 기능]
  · 평상시 대기(기본): 오직 assets/luna-seamless.mp4 / leo-seamless.mp4 1개만 loop=true 로 계속 재생
    - 12초 이상 관찰 동안 랜덤 점프 전환 0건 · 소스 교체 0건 · 무한 루프 경계 넘어감 확인
  · 상호작용(질문 입력·AI 답변·장 보고 클릭·댄스 리액션): talk 클립(luna/leo-talk.mp4)을 0.5초 페이드인으로 1회 재생
    - ended 시 0.5초 페이드아웃 → 다시 심리스 루프 (심리스 베이스는 계속 loop 재생)
  · 트레이딩룸 3D 홀로그램도 동일 + 방 나갈 때 <video> pause·src 제거·VideoTexture/재질 dispose · 왕복 2회 GL live 1 유지
  · prefers-reduced-motion: 기존대로 정지 포스터 유지 (홈 영상 숨김 · 3D video 미생성)
  [자산·버전]
  · assets/luna-seamless.mp4 (218,181B · 9.21s) · leo-seamless.mp4 (122,880B · 9.21s) · 480×854 24fps · 무음 · 끝↔처음 0.8s 크로스페이드
  · v4.12.11 동기화 · sw.js ml-v4.12.11 + SHELL seamless · 공지 4개국어 2줄 · 워커 v1.9.24 무변경 · v4.12.8 SEO 자산 diff 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41211.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41211.py --live
"""
import argparse
import asyncio
import functools
import http.server
import json
import os
import re
import socketserver
import subprocess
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
PORT = 8998
BASE_COMMIT = "888a64a"   # v4.12.10 라이브 기준 (v4.12.8 SEO 자산·워커 무변경 비교)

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


def qcount(s):
    return len(re.findall(r'"(?:[^"\\]|\\.)*"', s))


def git_unchanged(paths):
    try:
        r = subprocess.run(["git", "diff", "--name-only", BASE_COMMIT, "--"] + paths,
                           cwd=ROOT, capture_output=True, text=True, timeout=20)
        if r.returncode != 0:
            return None
        return not r.stdout.strip()
    except Exception:
        return None


def ffprobe_info(path):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate",
                            "-of", "json", path], capture_output=True, text=True, timeout=20)
        if r.returncode != 0:
            return None
        return json.loads(r.stdout)
    except Exception:
        return None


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

    # ── 버전 동기화 4.12.11 ──
    check("버전 4.12.11 — app·v480_widgets·v483_report·sw ml-v4.12.11·?v=4.12.11·manifest",
          "const VERSION = 'v4.12.11';" in app and "const VERSION = '4.12.11';" in wid
          and "var VERSION = '4.12.11';" in rep and "const VERSION = 'ml-v4.12.11';" in sw
          and 'app.js?v=4.12.11' in idx and '?v=4.12.10' not in idx
          and '?v=4.12.11' in man and '?v=4.12.11' in wman
          and '4.12.10' not in man and '4.12.10' not in wman,
          {"app": "const VERSION = 'v4.12.11';" in app, "wid": "const VERSION = '4.12.11';" in wid,
           "rep": "var VERSION = '4.12.11';" in rep, "sw": "ml-v4.12.11" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.11 쿼리 · 이전 4.12.10 없음",
              "?v=4.12.11" in s and "?v=4.12.10" not in s)
    check("sw.js v4.12.11 주석 · 캐시 ml-v4.12.11 · SHELL 에 luna/leo-seamless.mp4 + talk·poster 유지",
          "* v4.12.11:" in sw and "캐시 ml-v4.12.11" in sw
          and all(f in sw for f in ("./assets/luna-seamless.mp4", "./assets/leo-seamless.mp4",
                                    "./assets/luna-talk.mp4", "./assets/leo-talk.mp4",
                                    "./assets/luna-poster.webp", "./assets/leo-poster.webp")))

    # ── 공지사항 ──
    check("공지사항 NOTICE_LATEST 4.12.11", "const NOTICE_LATEST = '4.12.11';" in wid)
    i11 = wid.find('{ ver: "v4.12.11"')
    i10 = wid.find('{ ver: "v4.12.10"')
    blk = wid[i11:i10] if 0 <= i11 < i10 else ""
    mt = re.search(r't: \[(.*?)\], it: \[', blk, re.S)
    t_q = qcount(mt.group(1)) if mt else 0
    it_lines = [ln for ln in blk[blk.find("it: ["):].splitlines() if ln.strip().startswith('["')] if blk else []
    it_ok = len(it_lines) == 2 and all(qcount(ln) == 4 for ln in it_lines)
    check(f"[공지] v4.12.11 항목 — 제목 4개국어({t_q}개) · 본문 2줄 × 4개국어(간소) {len(it_lines)}줄",
          bool(blk) and t_q == 4 and it_ok, {"t_q": t_q, "it": [qcount(x) for x in it_lines]})

    # ── 자산 ──
    a_dir = os.path.join(ROOT, "assets")
    sizes = {"luna-seamless.mp4": 218181, "leo-seamless.mp4": 122880}
    ok_sz = True
    det = {}
    for f, want in sizes.items():
        p = os.path.join(a_dir, f)
        got = os.path.getsize(p) if os.path.isfile(p) else -1
        det[f] = got
        if got != want:
            ok_sz = False
    check(f"[자산] 심리스 루프 mp4 2종 존재 · 용량 일치 {det}", ok_sz, det)
    for f in ("luna-talk.mp4", "leo-talk.mp4"):
        p = os.path.join(a_dir, f)
        check(f"[자산] talk 오버레이 {f} 유지 ({os.path.getsize(p) if os.path.isfile(p) else 0:,}B)",
              os.path.isfile(p) and os.path.getsize(p) > 50000)
    for f in sizes:
        info = ffprobe_info(os.path.join(a_dir, f))
        ok_f = False
        d = {}
        if info:
            st = info.get("streams", [])
            fm = info.get("format", {})
            dur = float(fm.get("duration", 0))
            vs = [s for s in st if s.get("codec_type") == "video"]
            aus = [s for s in st if s.get("codec_type") == "audio"]
            ok_f = (len(vs) == 1 and len(aus) == 0 and vs[0].get("width") == 480 and vs[0].get("height") == 854
                    and vs[0].get("r_frame_rate") == "24/1" and abs(dur - 9.2083) < 0.06)
            d = {"dur": round(dur, 3), "w": vs[0].get("width") if vs else None, "h": vs[0].get("height") if vs else None,
                 "fps": vs[0].get("r_frame_rate") if vs else None, "audio": len(aus)}
        check(f"[자산] {f} — 480×854 · 24fps · 9.21s · 무음", ok_f, d)
    for f in ("luna-poster.webp", "leo-poster.webp"):
        try:
            im = Image.open(os.path.join(a_dir, f))
            check(f"[자산] {f} 포스터 480×854 유지", im.size == (480, 854), im.size)
        except Exception as ex:
            check(f"[자산] {f} 포스터", False, str(ex))
    # 원본 다운로드와 동일 바이트인지
    try:
        import hashlib
        h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
        dl = os.path.join(ROOT, "..", "..", "downloads")
        ok_same = h(os.path.join(a_dir, "luna-seamless.mp4")) == h(os.path.join(dl, "luna-seamless-10s.mp4")) \
            and h(os.path.join(a_dir, "leo-seamless.mp4")) == h(os.path.join(dl, "leo-seamless-10s.mp4"))
        check("[자산] downloads 원본과 바이트 동일 (luna/leo-seamless-10s.mp4)", ok_same)
    except Exception as ex:
        check("[자산] downloads 원본 비교", False, str(ex))

    # ── 유지 항목 ──
    seo = ["robots.txt", "sitemap.xml", "icons/og-share.png", "cbdf27cb493d4bba9fa615091a4a63c5.txt"]
    for f in seo:
        check(f"[SEO 유지] {f} 존재", os.path.isfile(os.path.join(ROOT, f)))
    check("[SEO 유지] v4.12.10(888a64a) 대비 robots·sitemap·og-share·IndexNow 키 diff 0",
          git_unchanged(seo[:-1] + [seo[-1]]) is True)
    wrk = read("worker/index.js")
    check("[워커] v1.9.24 유지 · 변경 없음", "v: '1.9.24'" in wrk and git_unchanged(["worker/index.js"]) is True)
    check("[SEO 유지] index.html JSON-LD(Organization·WebSite·WebApplication) · about.html FAQPage 유지",
          '"@type": "Organization"' in idx and '"@type": "WebApplication"' in idx
          and '"@type": "FAQPage"' in read("about.html"))

    # ── JS/CSS 정적 — 새 심리스 무한 루프 구조 ──
    check("[JS] 자산 맵 — AI_SEAMLESS(luna/leo) · AI_TALK(luna/leo) · AI_FADE_MS 500",
          "const AI_SEAMLESS = {" in wid
          and "luna: 'assets/luna-seamless.mp4'" in wid and "leo: 'assets/leo-seamless.mp4'" in wid
          and "const AI_TALK = {" in wid
          and "luna: 'assets/luna-talk.mp4'" in wid and "leo: 'assets/leo-talk.mp4'" in wid
          and "const AI_FADE_MS = 500;" in wid)
    seg = wid[wid.find("const AI_SEAMLESS"):wid.find("function applyAiAssist")]
    check("[JS] 임의 타이머 클립 전환 제거 — aiClipNext·AI_CLIP_HOLD·AI_CLIP_W·aiSeqTick·aiSeqStart·setInterval(aiSeqTick) 0건 · 4초 calm/idle 참조 0건",
          all(k not in wid for k in ("aiClipNext", "AI_CLIP_HOLD", "AI_CLIP_W", "aiSeqTick", "aiSeqStart(", "setInterval(aiSeqTick"))
          and "luna-calm" not in wid and "luna-idle" not in wid and "leo-calm" not in wid and "leo-idle" not in wid
          and "setInterval" not in seg, {"seg_setInterval": "setInterval" in seg})
    check("[JS] 홈 히어로 — 기본 seamless <video loop> + talk 오버레이(loop 없음·preload=none) · 0.5s 페이드 CSS",
          'class="w480-ai-lvid w480-ai-lseam on"' in wid
          and 'autoplay loop muted playsinline preload="auto"' in wid
          and 'class="w480-ai-lvid w480-ai-ltalk"' in wid
          and 'data-slot="1" muted playsinline preload="none"' in wid
          and "aiLtalk.loop = false;" in wid
          and "aiLtalk.addEventListener('ended', aiSeqTalkEnd);" in wid
          and ".w480-ai-lv .w480-ai-lvid{ opacity:0; transition:opacity .5s ease; }" in wcss)
    check("[JS] 홈 상호작용 talk 트리거 — 질문(ask)·입력(focus/input)·답변 · [루나|레오] 전환은 seamless 교체만",
          wid.count("try { aiSeqTalk(); }") >= 4
          and "function aiSeqTalk()" in wid and "function aiSeqTalkEnd()" in wid
          and "aiHeroSeamless(cfg, true);" in wid and "aiTalkAbort();" in wid
          and "aiLtalk.readyState >= 2" in wid and "AI_SEQ.talk.fallback" in wid)
    check("[JS] 홈 정리 — destroy 시 두 <video> pause + src 제거 + 타이머 정리",
          "AI_SEQ.disposed = true; clearTimeout(AI_SEQ.talk.begin); clearTimeout(AI_SEQ.talk.timer); clearTimeout(AI_SEQ.talk.fallback);" in wid
          and "aiLvids.forEach((v) => { try { v.pause(); v.removeAttribute('src'); v.load(); } catch (_) {} });" in wid)
    check("[JS] 3D 홀로그램 — seamless 베이스 loop · talk 오버레이 1회 재생 · CLIP_FADE 0.5 · ended → endTalk",
          "const CLIP_FADE = 0.5;" in wid
          and "video.loop = slot.role === 'seamless';" in wid
          and "if (slot.role === 'talk') video.addEventListener('ended', onTalkEnded);" in wid
          and "function startTalk()" in wid and "function endTalk()" in wid
          and "function onTalkEnded()" in wid
          and "if (SEQ.talk.active && !SEQ.talk.ending) return;" in wid)
    check("[JS] 3D 리액션 매핑 — 댄스만 talk · 인사/하트/점프는 심리스 유지 · setClip 은 talk 만 · 보류 clipReq 는 방 로딩 중에만",
          "const LUNA_REACT_CLIP = { wave: '', greet: '', dance: 'talk', heart: '', jump: '' };" in wid
          and "if (kind !== 'talk') return;\n      startTalk();" in wid
          and "if (kind !== 'talk') return;\n      /* 방이 아직 로딩 중일 때만 보류" in wid
          and "if (view && view.lunaClip) { try { view.lunaClip('talk'); } catch (_) {} return; }" in wid
          and "LST.clipReq = null;" in wid)
    check("[JS] 3D 방 나갈 때 정리 — <video> 2장 pause + src 제거 + VideoTexture/재질 dispose",
          "s.video.pause(); s.video.removeAttribute('src'); s.video.load();" in wid
          and "if (s.tex) s.tex.dispose();" in wid and "if (s.mat) s.mat.dispose();" in wid
          and "function disposeLuna()" in wid)
    check("[CSS] prefers-reduced-motion — 홈 영상 2장 숨김 · 포스터 표시 유지",
          "@media (prefers-reduced-motion: reduce)" in wcss
          and ".w480-ai-lv .w480-ai-lvid{ display:none !important; }" in wcss
          and ".w480-ai-lv .w480-ai-limg{ display:block !important; }" in wcss)
    check("[i18n] 루나·레오 문구에서 🤖 로봇 이모지 0 유지 · {name} 치환 유지",
          "lunaPoi: ['{name}에게 말 걸기'" in wid and "lunaHeroName: ['{name}'" in wid
          and "🤖" not in wid[wid.find("lunaHeroName"):wid.find("lunaHeroName") + 600])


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


HOME_JS = """() => {
  const r = document.querySelector('#v480HomeTopSlot .w480-ai'); if (!r) return null;
  const S = r.__aiSeq || {}; const vs = [...r.querySelectorAll('.w480-ai-lvid')];
  const seam = r.querySelector('.w480-ai-lseam'), talk = r.querySelector('.w480-ai-ltalk');
  const lv = r.querySelector('.w480-ai-lv');
  const vinfo = (v) => v ? { src: v.getAttribute('src') || '', cur: v.currentSrc || '', loop: !!v.loop, loopAttr: v.hasAttribute('loop'),
    on: v.classList.contains('on'), paused: v.paused, ended: v.ended, rs: v.readyState, ct: v.currentTime, dur: v.duration || 0,
    vw: v.videoWidth, vh: v.videoHeight, preload: v.getAttribute('preload') || '', op: Math.round(parseFloat(getComputedStyle(v).opacity) * 100) / 100,
    trans: getComputedStyle(v).transitionDuration } : null;
  return { kind: S.kind || '', trans: S.trans || 0, log: (S.log || []).slice(-12),
    talk: S.talk ? { active: !!S.talk.active, ending: !!S.talk.ending, plays: S.talk.plays | 0, ends: S.talk.ends | 0, fades: S.talk.fades | 0 } : null,
    clipAttr: lv ? lv.getAttribute('data-clip') : '', seam: vinfo(seam), talkv: vinfo(talk), vids: vs.length,
    onCount: r.querySelectorAll('.w480-ai-lvid.on').length,
    title: (r.querySelector('.w480-hd-t b') || {}).textContent || '', name: (r.querySelector('.w480-ai-lname') || {}).textContent || '',
    pick: [...r.querySelectorAll('.w480-ai-lpb')].map(x => ({ k: x.getAttribute('data-assist'), on: x.classList.contains('on') })),
    text: r.textContent.replace(/\\s+/g, ' ').trim().slice(0, 400), ph: (r.textContent.match(/\\{[a-z]+\\}/g) || []),
    scrollW: r.scrollWidth, clientW: r.clientWidth };
}"""


def wraps_of(samples, key, dur=9.2083):
    wraps, bad_back, pos = 0, [], 0.0
    for a, b in zip(samples, samples[1:]):
        d = b[key] - a[key]
        if d > 0:
            pos += d
        elif d < -0.25:
            if a[key] > dur - 2.0 and b[key] < 2.0:
                wraps += 1
            else:
                bad_back.append((round(a[key], 2), round(b[key], 2)))
    return wraps, bad_back, round(pos, 2)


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
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.11'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    ver = await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")
    check(f"[{tag}] PC 페이지 로드 — VERSION {ver}", ver == "v4.12.11")

    # ── ① 홈 초기 — seamless 1개 loop 재생 + talk 오버레이 대기 ──
    try:
        await pg.wait_for_function("""() => { const c = document.querySelector('#v480HomeTopSlot .w480-ai'); const v = c && c.querySelector('.w480-ai-lseam');
            return !!v && !v.paused && v.readyState >= 2 && v.videoWidth === 480 && v.videoHeight === 854 && v.loop === true; }""", timeout=9000)
    except Exception:
        pass
    h0 = await pg.evaluate(HOME_JS)
    ok_h0 = (h0["vids"] == 2 and h0["onCount"] == 1 and h0["kind"] == "seamless" and h0["trans"] == 0
             and h0["seam"] and "luna-seamless.mp4" in (h0["seam"]["cur"] or h0["seam"]["src"])
             and h0["seam"]["loop"] is True and h0["seam"]["loopAttr"] is True
             and (not h0["seam"]["paused"]) and h0["seam"]["rs"] >= 2 and h0["seam"]["vw"] == 480 and h0["seam"]["vh"] == 854
             and h0["talkv"] and h0["talkv"]["loop"] is False and h0["talkv"]["on"] is False and h0["talkv"]["op"] == 0
             and h0["talk"] and h0["talk"]["active"] is False and h0["talk"]["plays"] == 0
             and h0["title"] == "AI 증시비서 루나" and h0["name"] == "루나"
             and h0["scrollW"] <= h0["clientW"] + 1 and not h0["ph"] and "🤖" not in h0["text"])
    check(f"[{tag}] 홈 기본 — <video> {h0['vids']}장 · seamless '{h0['seam']['src'].split('/')[-1] if h0['seam'] else '-'}' loop={h0['seam']['loop'] if h0['seam'] else '-'} "
          f"재생 {not h0['seam']['paused'] if h0['seam'] else '-'} {h0['seam']['vw'] if h0['seam'] else '-'}×{h0['seam']['vh'] if h0['seam'] else '-'} · "
          f"talk loop={h0['talkv']['loop'] if h0['talkv'] else '-'} on={h0['talkv']['on'] if h0['talkv'] else '-'} op={h0['talkv']['op'] if h0['talkv'] else '-'} · kind {h0['kind']} trans {h0['trans']}",
          ok_h0, h0)
    await pg.evaluate("() => window.scrollTo(0, 0); const m = document.querySelector('#main'); if (m) m.scrollTop = 0;")
    await dismiss_transient(pg)
    await pg.wait_for_timeout(300)
    await shot(pg, os.path.join(OUT, f"v41211-{'live' if is_live else 'local'}-home-pc.png"))

    # ── ② 12.5초 관찰 — 랜덤 점프 전환 0건 · seamless 소스 고정 · 무한 루프 경계 넘어감 ──
    samples = []
    t_start = time.time()
    t_end = t_start + 12.5
    while time.time() < t_end:
        s = await pg.evaluate(HOME_JS)
        samples.append({"t": round(time.time() - t_start, 2), "kind": s["kind"], "trans": s["trans"],
                        "src": s["seam"]["src"].split("/")[-1].split("?")[0] if s["seam"] else "",
                        "cur": s["seam"]["cur"] if s["seam"] else "", "loop": s["seam"]["loop"] if s["seam"] else None,
                        "paused": s["seam"]["paused"] if s["seam"] else None, "rs": s["seam"]["rs"] if s["seam"] else 0,
                        "vw": s["seam"]["vw"] if s["seam"] else 0, "ct": s["seam"]["ct"] if s["seam"] else 0,
                        "onCount": s["onCount"], "talkOn": s["talkv"]["on"] if s["talkv"] else None,
                        "talkOp": s["talkv"]["op"] if s["talkv"] else None, "log": s["log"]})
        await pg.wait_for_timeout(140)
    kinds = sorted(set(x["kind"] for x in samples))
    srcs = sorted(set(x["src"] for x in samples))
    loops = sorted(set(x["loop"] for x in samples))
    bad_samples = [x["t"] for x in samples if x["paused"] or x["rs"] < 2 or x["vw"] != 480 or x["onCount"] != 1]
    talk_leak = [x["t"] for x in samples if x["talkOn"] or (x["talkOp"] or 0) > 0.01]
    wraps, bad_back, pos = wraps_of(samples, "ct")
    trans_hist = sorted(set(x["trans"] for x in samples))
    log_hist = sorted(set(tuple(x["log"]) for x in samples))
    check(f"[{tag}] 홈 12.5초 무한 루프 관찰 — {len(samples)}샘플 · 소스 {srcs} · loop {loops} · kind {kinds} · trans {trans_hist} · log {log_hist}",
          len(samples) >= 40 and samples[-1]["t"] >= 11.0 and srcs == ["luna-seamless.mp4"] and loops == [True] and kinds == ["seamless"]
          and trans_hist == [0] and len(log_hist) == 1 and log_hist[0] == ("seamless",)
          and not bad_samples and not talk_leak,
          {"bad": bad_samples[:5], "talkLeak": talk_leak[:5], "srcs": srcs, "loops": loops, "kinds": kinds})
    check(f"[{tag}] 홈 심리스 루프 경계 통과 — 경계 넘어감 {wraps}회 · 비정상 뒤로점프(점프 컷) {len(bad_back)}건 · 전진 누적 {pos}s",
          wraps >= 1 and not bad_back and pos >= 11.0, {"wraps": wraps, "bad": bad_back[:5], "pos": pos})

    # ── ③ 질문 입력(focus) → talk 0.5s 페이드인 1회 → ended → 0.5s 페이드아웃 심리스 복귀 ──
    await pg.focus("#v480HomeTopSlot .w480-ai form input")
    try:
        await pg.wait_for_function("() => { const S = document.querySelector('#v480HomeTopSlot .w480-ai').__aiSeq; return !!(S && S.kind === 'talk' && S.talk.active); }", timeout=2500)
    except Exception:
        pass
    fade_ops = []
    tf0 = time.time()
    while time.time() - tf0 < 0.75:
        fx = await pg.evaluate(HOME_JS)
        fade_ops.append({"op": fx["talkv"]["op"], "on": fx["talkv"]["on"], "paused": fx["talkv"]["paused"],
                         "src": fx["talkv"]["src"].split("/")[-1] if fx["talkv"] else "", "loop": fx["talkv"]["loop"] if fx["talkv"] else None,
                         "cur": fx["talkv"]["cur"].split("/")[-1] if fx["talkv"] else "", "trans": fx["talkv"]["trans"] if fx["talkv"] else "",
                         "seamPaused": fx["seam"]["paused"] if fx["seam"] else None})
        await pg.wait_for_timeout(55)
    ht = await pg.evaluate(HOME_JS)
    mid_in = [x["op"] for x in fade_ops if 0.02 < x["op"] < 0.98]
    check(f"[{tag}] 홈 talk 페이드인 — src {fade_ops[0]['src'] if fade_ops else '-'} → {fade_ops[-1]['src'] if fade_ops else '-'} · loop {fade_ops[-1]['loop']} · "
          f"0<opacity<1 중간 샘플 {mid_in} · transition {fade_ops[-1]['trans']} · 심리스 계속 재생 {all(x['seamPaused'] is False for x in fade_ops)}",
          bool(fade_ops) and "luna-talk.mp4" in (fade_ops[-1]["cur"] or fade_ops[-1]["src"]) and fade_ops[-1]["loop"] is False
          and len(mid_in) >= 1 and str(fade_ops[-1]["trans"]).startswith("0.5s")
          and all(x["seamPaused"] is False for x in fade_ops), {"mid": mid_in, "last": fade_ops[-1] if fade_ops else None})
    # 페이드인 완료(opacity 1)까지 잠시 대기
    try:
        await pg.wait_for_function("() => { const v = document.querySelector('#v480HomeTopSlot .w480-ai .w480-ai-ltalk'); return !!v && parseFloat(getComputedStyle(v).opacity) >= 0.99; }", timeout=2000)
    except Exception:
        pass
    ht = await pg.evaluate(HOME_JS)
    check(f"[{tag}] 홈 talk 재생 중 — kind '{ht['kind']}' · talk active {ht['talk']['active']} · on {ht['talkv']['on']} · 재생 {not ht['talkv']['paused']} · op {ht['talkv']['op']} · plays {ht['talk']['plays']}",
          ht["kind"] == "talk" and ht["talk"]["active"] and ht["talkv"]["on"] and not ht["talkv"]["paused"]
          and ht["talkv"]["op"] >= 0.98 and ht["talk"]["plays"] == 1, {"kind": ht["kind"], "talk": ht["talk"], "talkv": ht["talkv"]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41211-{'live' if is_live else 'local'}-home-talk.png"))
    # ended 대기 → 페이드아웃되며 심리스 복귀
    try:
        await pg.wait_for_function("() => { const S = document.querySelector('#v480HomeTopSlot .w480-ai').__aiSeq; return !!(S && S.talk.ends >= 1); }", timeout=6500)
    except Exception:
        pass
    mid_out = []
    te0 = time.time()
    while time.time() - te0 < 0.75:
        fx = await pg.evaluate(HOME_JS)
        mid_out.append(fx["talkv"]["op"])
        await pg.wait_for_timeout(55)
    try:
        await pg.wait_for_function("() => { const S = document.querySelector('#v480HomeTopSlot .w480-ai').__aiSeq; return !!(S && S.talk.active === false); }", timeout=2500)
    except Exception:
        pass
    he = await pg.evaluate(HOME_JS)
    mid_out_f = [x for x in mid_out if 0.02 < x < 0.98]
    check(f"[{tag}] 홈 talk ended → 페이드아웃 복귀 — ends {he['talk']['ends']} · 페이드아웃 중간 샘플 {mid_out_f} · kind {he['kind']} · on {he['talkv']['on']} · op {he['talkv']['op']} · "
          f"talk paused {he['talkv']['paused']} · log {he['log']}",
          he["talk"]["ends"] >= 1 and he["kind"] == "seamless" and he["talkv"]["on"] is False and he["talkv"]["op"] == 0
          and he["talkv"]["paused"] is True and he["talk"]["active"] is False
          and he["log"][-2:] == ["talk", "seamless"] and he["seam"]["paused"] is False and he["seam"]["loop"] is True,
          {"log": he["log"], "talk": he["talk"], "talkv": he["talkv"], "midOut": mid_out_f})
    # 복귀 뒤에도 seamless 계속 loop · 소스 그대로
    await pg.wait_for_timeout(600)
    hr0 = await pg.evaluate(HOME_JS)
    check(f"[{tag}] 홈 복귀 후 seamless 유지 — src {hr0['seam']['src'].split('/')[-1]} · loop {hr0['seam']['loop']} · 재생 {not hr0['seam']['paused']} · trans {hr0['trans']}",
          hr0["kind"] == "seamless" and "luna-seamless.mp4" in hr0["seam"]["cur"] and hr0["seam"]["loop"] is True
          and not hr0["seam"]["paused"] and hr0["onCount"] == 1, {"seam": hr0["seam"], "kind": hr0["kind"]})

    # ── ④ AI 질문(칩) → talk 재트리거 + 답변 정상 ──
    plays_before = hr0["talk"]["plays"]
    await pg.click("#v480HomeTopSlot .w480-ai .w480-chip")
    try:
        await pg.wait_for_function(f"() => document.querySelector('#v480HomeTopSlot .w480-ai').__aiSeq.talk.plays > {plays_before}", timeout=3000)
    except Exception:
        pass
    await pg.wait_for_timeout(300)
    hq = await pg.evaluate(HOME_JS)
    check(f"[{tag}] 홈 AI 질문 → talk 오버레이 재시작 — plays {plays_before}→{hq['talk']['plays']} · kind '{hq['kind']}' · src {hq['talkv']['src'].split('/')[-1]}",
          hq["talk"]["plays"] == plays_before + 1 and hq["kind"] in ("talk", "seamless")
          and "luna-talk.mp4" in (hq["talkv"]["cur"] or hq["talkv"]["src"]), {"kind": hq["kind"], "talk": hq["talk"], "src": hq["talkv"]["src"]})
    try:
        await pg.wait_for_function("() => { const b = document.querySelector('#v480HomeTopSlot .w480-ai .w480-log .w480-bub.ai'); return !!b && !b.classList.contains('on') && b.textContent.trim().length > 10; }", timeout=30000)
    except Exception:
        pass
    hq2 = await pg.evaluate("""() => { const c = document.querySelector('#v480HomeTopSlot .w480-ai'); return { bub: c.querySelectorAll('.w480-log .w480-bub.ai').length, on: c.querySelectorAll('.w480-log .w480-bub.ai.on').length }; }""")
    check(f"[{tag}] 홈 AI 질문·답변 정상 — 답변 버블 {hq2['bub']}개 · 로딩 잔상 {hq2['on']}", hq2["bub"] >= 1 and hq2["on"] == 0, hq2)
    try:
        await pg.wait_for_function("() => document.querySelector('#v480HomeTopSlot .w480-ai').__aiSeq.talk.active === false", timeout=8000)
    except Exception:
        pass

    # ── ⑤ [👨 레오] 전환 → seamless 교체만 (talk 전환 0) · talk 오버레이도 레오용 ──
    tr_before = (await pg.evaluate(HOME_JS))["trans"]
    await pg.click("#v480HomeTopSlot .w480-ai-lpb[data-assist='leo']")
    try:
        await pg.wait_for_function("""() => { const c = document.querySelector('#v480HomeTopSlot .w480-ai'); const v = c && c.querySelector('.w480-ai-lseam');
            return !!v && /leo-seamless\\.mp4/.test(v.currentSrc || v.src || '') && !v.paused && v.readyState >= 2 && v.loop === true; }""", timeout=9000)
    except Exception:
        pass
    hs = await pg.evaluate(HOME_JS)
    ls = await pg.evaluate("() => localStorage.getItem('ml_ai_assistant')")
    check(f"[{tag}] 홈 [레오] 전환 → seamless 교체 — localStorage {ls} · src {hs['seam']['src'].split('/')[-1]} · loop {hs['seam']['loop']} · 재생 {not hs['seam']['paused']} · "
          f"이름 '{hs['name']}' · 제목 '{hs['title']}' · talk on {hs['talkv']['on']} · 전환 수 {tr_before}→{hs['trans']}",
          ls == "leo" and "leo-seamless.mp4" in (hs["seam"]["cur"] or hs["seam"]["src"]) and hs["seam"]["loop"] is True
          and not hs["seam"]["paused"] and hs["seam"]["vw"] == 480 and hs["name"] == "레오" and hs["title"] == "AI 증시비서 레오"
          and hs["talkv"]["on"] is False and hs["talkv"]["op"] == 0 and hs["trans"] == tr_before and hs["kind"] == "seamless",
          {"kind": hs["kind"], "talk": hs["talk"], "seam": hs["seam"]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41211-{'live' if is_live else 'local'}-home-leo.png"))
    # 레오 talk — 입력(input) 이벤트 → leo-talk.mp4 1회
    await pg.type("#v480HomeTopSlot .w480-ai form input", "코스피")
    try:
        await pg.wait_for_function("() => { const S = document.querySelector('#v480HomeTopSlot .w480-ai').__aiSeq; return !!(S && S.kind === 'talk' && S.talk.active); }", timeout=2500)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    hl = await pg.evaluate(HOME_JS)
    check(f"[{tag}] 레오 talk 오버레이 — src {hl['talkv']['src'].split('/')[-1]} · loop {hl['talkv']['loop']} · on {hl['talkv']['on']} · op {hl['talkv']['op']} · kind {hl['kind']}",
          "leo-talk.mp4" in (hl["talkv"]["cur"] or hl["talkv"]["src"]) and hl["talkv"]["loop"] is False
          and hl["talkv"]["on"] is True and hl["kind"] == "talk", {"talkv": hl["talkv"], "kind": hl["kind"]})
    try:
        await pg.wait_for_function("() => document.querySelector('#v480HomeTopSlot .w480-ai').__aiSeq.talk.active === false", timeout=8000)
    except Exception:
        pass

    # ── ⑥ [👩 루나] 복귀 ──
    await pg.click("#v480HomeTopSlot .w480-ai-lpb[data-assist='luna']")
    try:
        await pg.wait_for_function("""() => { const c = document.querySelector('#v480HomeTopSlot .w480-ai'); const v = c && c.querySelector('.w480-ai-lseam');
            return !!v && /luna-seamless\\.mp4/.test(v.currentSrc || v.src || '') && !v.paused && v.loop === true; }""", timeout=9000)
    except Exception:
        pass
    hb = await pg.evaluate(HOME_JS)
    check(f"[{tag}] 홈 [루나] 복귀 → seamless 교체 — src {hb['seam']['src'].split('/')[-1]} · 재생 {not hb['seam']['paused']} · 이름 '{hb['name']}' · talk on {hb['talkv']['on']}",
          "luna-seamless.mp4" in (hb["seam"]["cur"] or hb["seam"]["src"]) and not hb["seam"]["paused"] and hb["seam"]["loop"] is True
          and hb["name"] == "루나" and hb["talkv"]["on"] is False, {"seam": hb["seam"], "name": hb["name"]})

    # ── ⑦ 개미놀이터 → 트레이딩룸 3D 홀로그램 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await wait_trading(pg)
    await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(1500)
    try:
        await pg.wait_for_function("""() => { const t = window.__ML_TRADING3D; if (!t || !t.lunaInfo) return false; const i = t.lunaInfo();
            return !!i && i.has && i.useVideoTex && i.playing && i.vw === 480 && i.vh === 854 && /luna-seamless\\.mp4/.test(i.vsrc || ''); }""", timeout=12000)
    except Exception:
        pass
    li = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo()")
    tdom = await pg.evaluate("""() => { const vs = [...document.querySelectorAll('.w480-tr3-vidsrc')]; const gl = window.__GL ? { live: window.__GL.live, created: window.__GL.created, lost: window.__GL.lost } : null;
        return { gl, vids: vs.map(v => ({ src: (v.currentSrc || v.src || '').split('/').pop().split('?')[0], loop: !!v.loop, loopAttr: v.hasAttribute('loop'), paused: v.paused, rs: v.readyState, vw: v.videoWidth, ct: v.currentTime })) }; }""")
    check(f"[{tag}] 3D 홀로그램 기본 — <video> {len(tdom['vids'])}장 · clip '{li['clip']}' · src {str(li['vsrc']).split('/')[-1]} · VideoTexture {li['useVideoTex']} · 재생 {li['playing']} · "
          f"{li['vw']}×{li['vh']} · baseLoop {li['baseLoop']} · talkLoop {li['talkLoop']} · opac {li['opac']} · trans {li['trans']} · talkActive {li['talkActive']}",
          len(tdom["vids"]) == 2 and li["has"] and li["useVideoTex"] and li["playing"] and li["vw"] == 480 and li["vh"] == 854
          and li["clip"] == "seamless" and "luna-seamless.mp4" in li["vsrc"] and li["baseLoop"] is True and li["talkLoop"] is False
          and li["opac"] == [1, 0] and li["trans"] == 0 and li["talkActive"] is False and li["vids"] == 2
          and li["log"] == ["seamless"], {"info": {k: li[k] for k in ("clip", "vsrc", "useVideoTex", "playing", "baseLoop", "talkLoop", "opac", "trans", "log")}, "dom": tdom})
    tagtxt = await pg.evaluate("() => { const e = document.querySelector('.w480-tr3-luna-tag'); return e ? { t: e.textContent.trim(), vis: getComputedStyle(e).visibility } : null; }")
    check(f"[{tag}] 루나 이름표 '{tagtxt['t'] if tagtxt else ''}' (🤖 0 · 보임 {tagtxt['vis'] if tagtxt else ''})",
          bool(tagtxt) and tagtxt["t"] == "루나 · AI 비서" and "🤖" not in tagtxt["t"], tagtxt)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41211-{'live' if is_live else 'local'}-tr-luna.png"))

    # ── ⑧ 3D 12.5초 관찰 — 심리스 무한 루프만 계속 · 랜덤 전환 0 ──
    DEF_JS = """() => { const i = window.__ML_TRADING3D.lunaInfo(); const vs = [...document.querySelectorAll('.w480-tr3-vidsrc')];
        const b = vs[0] || {}; const t = vs[1] || {};
        return { clip: i.clip, trans: i.trans, log: i.log, vsrc: i.vsrc, baseLoop: i.baseLoop, talkLoop: i.talkLoop, opac: i.opac,
          talkActive: i.talkActive, baseCt: b.currentTime || 0, basePaused: !!b.paused, baseDur: b.duration || 0,
          baseSrc: (b.currentSrc || b.src || '').split('/').pop().split('?')[0], baseLoopAttr: !!b.loop,
          talkSrc: (t.currentSrc || t.src || '').split('/').pop().split('?')[0], talkOnTime: t.currentTime || 0, talkPaused: !!t.paused }; }"""
    s3 = []
    t_start = time.time()
    t_end = t_start + 12.5
    while time.time() < t_end:
        x = await pg.evaluate(DEF_JS)
        s3.append(dict(x, t=round(time.time() - t_start, 2)))
        await pg.wait_for_timeout(150)
    srcs3 = sorted(set(x["baseSrc"] for x in s3))
    clips3 = sorted(set(x["clip"] for x in s3))
    trans3 = sorted(set(x["trans"] for x in s3))
    opac3 = sorted(set(tuple(x["opac"]) for x in s3))
    talk3 = [x["t"] for x in s3 if x["talkActive"]]
    bad3 = [x["t"] for x in s3 if x["basePaused"] or not x["baseLoopAttr"]]
    wraps3, bad_back3, pos3 = wraps_of(s3, "baseCt")
    check(f"[{tag}] 3D 12.5초 심리스 관찰 — {len(s3)}샘플 · 소스 {srcs3} · clip {clips3} · trans {trans3} · opac {opac3} · talkActive {len(talk3)}건",
          len(s3) >= 30 and s3[-1]["t"] >= 11.0 and srcs3 == ["luna-seamless.mp4"] and clips3 == ["seamless"] and trans3 == [0]
          and opac3 == [(1, 0)] and not talk3 and not bad3, {"talk": talk3[:5], "bad": bad3[:5]})
    check(f"[{tag}] 3D 심리스 루프 경계 통과 — 경계 넘어감 {wraps3}회 · 비정상 뒤로점프(점프 컷) {len(bad_back3)}건 · 전진 누적 {pos3}s",
          wraps3 >= 1 and not bad_back3 and pos3 >= 11.0, {"wraps": wraps3, "bad": bad_back3[:5], "pos": pos3})

    # ── ⑨ 3D 댄스 리액션 → talk 오버레이 0.5s 페이드인 1회 → ended → 0.5s 페이드아웃 복귀 ──
    await pg.evaluate("() => window.__ML_TRADING3D.lunaAct('dance')")
    try:
        await pg.wait_for_function("() => { const i = window.__ML_TRADING3D.lunaInfo(); return i.clip === 'talk' && i.talkActive && /luna-talk\\.mp4/.test(i.talkSrc || ''); }", timeout=3000)
    except Exception:
        pass
    cyc = []
    tc0 = time.time()
    while time.time() - tc0 < 7.5:
        x = await pg.evaluate(DEF_JS)
        cyc.append(dict(x, t=round(time.time() - tc0, 2)))
        if x["talkActive"] is False and len(cyc) > 8 and any(c["clip"] == "talk" for c in cyc) and x["opac"][1] == 0 and x["clip"] == "seamless":
            break
        await pg.wait_for_timeout(70)
    d_talk = [x for x in cyc if x["clip"] == "talk" and x["talkActive"]]
    rise = [x["opac"][1] for x in cyc if 0.02 < x["opac"][1] < 0.98]
    first_talk = next((x for x in cyc if x["clip"] == "talk" and x["talkActive"]), None)
    lastx = cyc[-1]
    base_moving = all(x["basePaused"] is False for x in cyc)
    check(f"[{tag}] 3D 댄스 → talk 오버레이 — talk 기간 {len(d_talk)}샘플 · src {first_talk['talkSrc'] if first_talk else '-'} · talkLoop {first_talk['talkLoop'] if first_talk else '-'} · "
          f"중간 opacity 샘플 {rise[:8]} · 페이드 진행 {[(round(x['t'],2), x['opac'][1]) for x in cyc if 0.02 < x['opac'][1] < 0.98][:6]}",
          bool(first_talk) and "luna-talk.mp4" in first_talk["talkSrc"] and first_talk["talkLoop"] is False
          and len(d_talk) >= 10 and len(rise) >= 2 and base_moving, {"first": first_talk, "rise": rise[:10], "n": len(d_talk)})
    check(f"[{tag}] 3D talk ended → 심리스 복귀 — clip '{lastx['clip']}' · talkActive {lastx['talkActive']} · opac {lastx['opac']} · log {lastx['log']} · "
          f"base 재생 {not lastx['basePaused']} · baseLoop {lastx['baseLoopAttr']} · baseSrc {lastx['baseSrc']}",
          lastx["clip"] == "seamless" and lastx["talkActive"] is False and lastx["opac"] == [1, 0]
          and lastx["log"][-2:] == ["talk", "seamless"] and not lastx["basePaused"] and lastx["baseLoopAttr"] is True
          and lastx["baseSrc"] == "luna-seamless.mp4", {"last": lastx, "log": lastx["log"]})

    # ── ⑩ 비-댄스 리액션(인사·하트)은 talk 전환 없이 심리스 유지 ──
    st_before = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { trans: i.trans, plays: i.talkPlays }; }")
    await pg.evaluate("() => window.__ML_TRADING3D.lunaAct('wave')")
    await pg.wait_for_timeout(900)
    wv = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { clip: i.clip, trans: i.trans, plays: i.talkPlays, talkActive: i.talkActive, opac: i.opac, act: i.act }; }")
    await pg.evaluate("() => window.__ML_TRADING3D.lunaAct('heart')")
    await pg.wait_for_timeout(900)
    hx = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { clip: i.clip, trans: i.trans, plays: i.talkPlays, talkActive: i.talkActive, opac: i.opac, act: i.act }; }")
    check(f"[{tag}] 비-댄스 리액션(인사·하트) → talk 전환 0 · 심리스 유지 — 인사 clip {wv['clip']} trans {st_before['trans']}→{wv['trans']} plays {st_before['plays']}→{wv['plays']} · "
          f"하트 clip {hx['clip']} trans {hx['trans']} plays {hx['plays']}",
          wv["clip"] == "seamless" and hx["clip"] == "seamless" and wv["trans"] == st_before["trans"] and hx["trans"] == st_before["trans"]
          and wv["plays"] == st_before["plays"] and hx["plays"] == st_before["plays"]
          and wv["talkActive"] is False and hx["talkActive"] is False and wv["opac"] == [1, 0] and hx["opac"] == [1, 0],
          {"wave": wv, "heart": hx})

    # ── ⑪ 인터랙션 시트 — 장 보고 클릭 → talk · AI 보기/질문 → talk ──
    await pg.evaluate("() => window.__ML_TRADING3D.lunaOpen('main')")
    await pg.wait_for_timeout(500)
    st0 = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { trans: i.trans, plays: i.talkPlays }; }")
    await pg.click(".w480-luna-brief")
    try:
        await pg.wait_for_function("() => { const i = window.__ML_TRADING3D.lunaInfo(); return i.clip === 'talk' && i.talkActive && /luna-talk\\.mp4/.test(i.talkSrc || ''); }", timeout=3000)
    except Exception:
        pass
    bi = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { clip: i.clip, talkSrc: String(i.talkSrc).split('/').pop(), talkLoop: i.talkLoop, plays: i.talkPlays, trans: i.trans }; }")
    check(f"[{tag}] 3D 장 보고 클릭 → talk 오버레이 — clip '{bi['clip']}' · {bi['talkSrc']} · loop {bi['talkLoop']} · plays {st0['plays']}→{bi['plays']}",
          bi["clip"] == "talk" and "luna-talk.mp4" in bi["talkSrc"] and bi["talkLoop"] is False and bi["plays"] == st0["plays"] + 1, bi)
    try:
        await pg.wait_for_function("() => window.__ML_TRADING3D.lunaInfo().talkActive === false", timeout=8000)
    except Exception:
        pass
    await pg.wait_for_timeout(300)
    st1 = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { trans: i.trans, plays: i.talkPlays, clip: i.clip }; }")
    await pg.click(".w480-luna-ai")
    try:
        await pg.wait_for_function("() => { const i = window.__ML_TRADING3D.lunaInfo(); return i.clip === 'talk' && i.talkActive; }", timeout=3000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    aiinfo = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { clip: i.clip, talkSrc: String(i.talkSrc).split('/').pop(), plays: i.talkPlays, view: window.__ML_TRADING3D.lunaState().view }; }")
    check(f"[{tag}] 3D AI 보기 진입 → talk 오버레이 — clip '{aiinfo['clip']}' · {aiinfo['talkSrc']} · plays {st1['plays']}→{aiinfo['plays']} · view {aiinfo['view']}",
          aiinfo["clip"] == "talk" and "luna-talk.mp4" in aiinfo["talkSrc"] and aiinfo["plays"] == st1["plays"] + 1 and aiinfo["view"] == "ai", aiinfo)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41211-{'live' if is_live else 'local'}-tr-sheet-ai.png"))
    askr = await pg.evaluate("""async () => { const r = window.__ML_TRADING3D.lunaAsk('오늘 장 어때?');
        const ans = await r; const lg = document.querySelector('.w480-luna-log'); const i = window.__ML_TRADING3D.lunaInfo();
        return { ok: !!ans, html: ans ? ans.html.length : 0, bubs: lg.querySelectorAll('.w480-bub').length, on: lg.querySelectorAll('.w480-bub.on').length,
                 clip: i.clip, plays: i.talkPlays, talkSrc: String(i.talkSrc).split('/').pop() }; }""")
    check(f"[{tag}] 3D 시트 AI 질문·답변 — 답변 {askr['html']}자 · 버블 {askr['bubs']}개 · 로딩 잔상 {askr['on']} · talk plays {askr['plays']}",
          askr["ok"] and askr["html"] > 40 and askr["on"] == 0 and askr["plays"] >= aiinfo["plays"], askr)
    try:
        await pg.wait_for_function("() => window.__ML_TRADING3D.lunaInfo().talkActive === false", timeout=8000)
    except Exception:
        pass

    # ── ⑫ 시트 [레오] 전환 → leo-seamless 루프 (talk 전환 없음) · 이름표/버튼 ──
    tr_leo = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo().trans")
    await pg.click(".w480-luna-pb[data-assist='leo']")
    try:
        await pg.wait_for_function("""() => { const i = window.__ML_TRADING3D.lunaInfo(); return !!i && i.assist === 'leo' && i.useVideoTex && i.playing && /leo-seamless\\.mp4/.test(i.vsrc || '') && i.baseLoop === true && i.talkActive === false; }""", timeout=10000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    leo = await pg.evaluate("""() => ({ ls: localStorage.getItem('ml_ai_assistant'), info: window.__ML_TRADING3D.lunaInfo(),
        tag: document.querySelector('.w480-tr3-luna-tag').textContent.trim(), ttl: document.querySelector('.w480-luna-ttl').textContent,
        av: document.querySelector('.w480-luna-av img').getAttribute('src'),
        btn: document.querySelector('.w480-luna-open').textContent.replace(/\\s+/g, ' ').trim(), aiBtn: document.querySelector('.w480-luna-ai').textContent.trim() })""")
    ok_l = (leo["ls"] == "leo" and leo["info"]["assist"] == "leo" and leo["info"]["clip"] == "seamless"
            and "leo-seamless.mp4" in leo["info"]["vsrc"] and leo["info"]["useVideoTex"] and leo["info"]["playing"]
            and leo["info"]["baseLoop"] is True and leo["info"]["talkActive"] is False and leo["info"]["opac"] == [1, 0]
            and leo["tag"] == "레오 · AI 비서" and "레오" in leo["ttl"] and "leo-poster.webp" in leo["av"]
            and "레오" in leo["btn"] and "레오" in leo["aiBtn"] and "🤖" not in (leo["tag"] + leo["ttl"] + leo["btn"] + leo["aiBtn"]))
    check(f"[{tag}] 3D 시트 [레오] 전환 → leo-seamless 루프 — 이름표 '{leo['tag']}' · clip {leo['info']['clip']} · {leo['info']['vsrc'].split('/')[-1]} · "
          f"loop {leo['info']['baseLoop']} · talk {leo['info']['talkActive']} · opac {leo['info']['opac']}",
          ok_l, {"info": {k: leo["info"][k] for k in ("assist", "clip", "vsrc", "playing", "useVideoTex", "baseLoop", "talkActive", "opac")}})
    await pg.evaluate("() => window.__ML_TRADING3D.lunaClose()")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(300)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41211-{'live' if is_live else 'local'}-tr-leo.png"))
    # 루나 복귀
    await pg.evaluate("() => window.__ML_TRADING3D.lunaOpen('main')")
    await pg.wait_for_timeout(400)
    await pg.click(".w480-luna-pb[data-assist='luna']")
    try:
        await pg.wait_for_function("""() => { const i = window.__ML_TRADING3D.lunaInfo(); return !!i && i.assist === 'luna' && i.useVideoTex && i.playing && /luna-seamless\\.mp4/.test(i.vsrc || '') && i.talkActive === false; }""", timeout=10000)
    except Exception:
        pass
    await pg.evaluate("() => window.__ML_TRADING3D.lunaClose()")
    await pg.wait_for_timeout(300)
    check(f"[{tag}] 3D 시트 [루나] 복귀 → luna-seamless 루프",
          (await pg.evaluate("() => localStorage.getItem('ml_ai_assistant')")) == "luna"
          and "luna-seamless.mp4" in (await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo().vsrc")))

    # ── ⑬ 웹지엘 왕복 2회 — <video> 2장·VideoTexture 완전 dispose · GL live 1 유지 ──
    for i in range(2):
        await pg.evaluate("() => window.__ML_SPACES.switchTo('church')")
        await pg.wait_for_timeout(900)
        gl_left = await pg.evaluate("() => ({ gl: window.__GL ? { live: window.__GL.live, created: window.__GL.created, lost: window.__GL.lost } : null, vids: document.querySelectorAll('.w480-tr3-vidsrc').length })")
        await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
        await wait_trading(pg)
        await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
        await pg.wait_for_timeout(1800)
        try:
            await pg.wait_for_function("() => { const i = window.__ML_TRADING3D.lunaInfo(); return !!i && i.useVideoTex && i.playing && i.vw === 480 && /luna-seamless\\.mp4/.test(i.vsrc || ''); }", timeout=9000)
        except Exception:
            pass
        gl_back = await pg.evaluate("() => ({ gl: window.__GL ? { live: window.__GL.live, created: window.__GL.created, lost: window.__GL.lost } : null, vids: document.querySelectorAll('.w480-tr3-vidsrc:not(.w480-tr3-warm)').length, info: window.__ML_TRADING3D.lunaInfo() })")
        check(f"[{tag}] 방 왕복 {i + 1}회 — 나갈 때 video {gl_left['vids']}장·GL live {gl_left['gl']['live'] if gl_left['gl'] else '-'} → 돌아와 video {gl_back['vids']}장 · "
              f"GL live {gl_back['gl']['live'] if gl_back['gl'] else '-'} · 홀로그램 seamless 재생 {gl_back['info']['playing']} · VideoTexture {gl_back['info']['useVideoTex']} · clip {gl_back['info']['clip']}",
              gl_left["vids"] == 0 and gl_back["vids"] == 2 and gl_back["info"]["playing"] and gl_back["info"]["useVideoTex"]
              and gl_back["info"]["clip"] == "seamless" and "luna-seamless.mp4" in gl_back["info"]["vsrc"]
              and (gl_left["gl"] is None or gl_left["gl"]["live"] <= 1)
              and (gl_back["gl"] is None or gl_back["gl"]["live"] == 1),
              {"left": gl_left, "back": {k: gl_back[k] for k in ("gl", "vids")}, "clip": gl_back["info"]["clip"]})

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
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.11'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    await pg.wait_for_timeout(2200)

    # ── 홈 AI 카드 (모바일) ──
    hm = await pg.evaluate("""() => {
      const c = document.querySelector('#v480HomeTopSlot .w480-ai'); const R = (e) => { const b = e.getBoundingClientRect(); return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height),r:Math.round(b.right),b:Math.round(b.bottom)}; };
      const hero = c.querySelector('.w480-ai-luna'), lv = c.querySelector('.w480-ai-lv'), vs = [...c.querySelectorAll('.w480-ai-lvid')];
      const seam = c.querySelector('.w480-ai-lseam'), talk = c.querySelector('.w480-ai-ltalk'), S = c.__aiSeq || {};
      const log = c.querySelector('.w480-log'), chips = c.querySelector('.w480-chips'), form = c.querySelector('form');
      return { card: R(c), hero: R(hero), lv: R(lv), log: R(log), chips: R(chips), form: R(form),
        overflowX: c.scrollWidth - c.clientWidth, heroTextCut: hero.scrollWidth - hero.clientWidth,
        vids: vs.length, onCount: c.querySelectorAll('.w480-ai-lvid.on').length, kind: S.kind || '', trans: S.trans | 0,
        seam: seam ? { src: seam.getAttribute('src'), cur: seam.currentSrc, paused: seam.paused, rs: seam.readyState, vw: seam.videoWidth, vh: seam.videoHeight, loop: !!seam.loop } : null,
        talk: talk ? { loop: !!talk.loop, on: talk.classList.contains('on'), op: Math.round(parseFloat(getComputedStyle(talk).opacity) * 100) / 100 } : null,
        picks: [...c.querySelectorAll('.w480-ai-lpb')].map(e => ({ ...R(e), t: e.textContent.trim() })),
        title: c.querySelector('.w480-hd-t b').textContent, name: c.querySelector('.w480-ai-lname').textContent,
        ph: c.textContent.match(/\\{[a-z]+\\}/g) || [] };
    }""")
    ok_hm = (hm["overflowX"] <= 0 and hm["heroTextCut"] <= 0 and hm["hero"]["h"] <= 190 and hm["hero"]["b"] <= hm["chips"]["y"] + 1
             and hm["lv"]["h"] <= 150 and hm["lv"]["r"] <= hm["card"]["r"] and hm["seam"] and (not hm["seam"]["paused"])
             and hm["seam"]["vw"] == 480 and hm["seam"]["loop"] is True and "luna-seamless.mp4" in (hm["seam"]["cur"] or hm["seam"]["src"])
             and hm["talk"] and hm["talk"]["loop"] is False and hm["talk"]["on"] is False and hm["talk"]["op"] == 0
             and hm["vids"] == 2 and hm["onCount"] == 1 and hm["kind"] == "seamless" and hm["trans"] == 0
             and all(p["r"] <= hm["card"]["r"] for p in hm["picks"]) and not hm["ph"])
    check(f"[{tag}] 모바일 홈 AI 카드 — 히어로 {hm['hero']['w']}×{hm['hero']['h']} · 영상 박스 {hm['lv']['w']}×{hm['lv']['h']} · <video> {hm['vids']}장 · 넘침 {hm['overflowX']} · "
          f"seamless {hm['seam']['src'].split('/')[-1] if hm['seam'] else '-'} loop={hm['seam']['loop'] if hm['seam'] else '-'} · talk on={hm['talk']['on'] if hm['talk'] else '-'}",
          ok_hm, {"hero": hm["hero"], "lv": hm["lv"], "seam": hm["seam"], "talk": hm["talk"], "ovx": hm["overflowX"], "ph": hm["ph"]})
    await pg.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); }")
    await dismiss_transient(pg)
    await pg.wait_for_timeout(300)
    await shot(pg, os.path.join(OUT, f"v41211-{'live' if is_live else 'local'}-mob-home.png"))

    # ── 모바일: 개미놀이터 → 트레이딩룸 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await wait_trading(pg)
    await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(2200)
    try:
        await pg.wait_for_function("() => { const t = window.__ML_TRADING3D; if (!t || !t.lunaInfo) return false; const i = t.lunaInfo(); return !!i && i.useVideoTex && i.playing && i.vw === 480 && /luna-seamless\\.mp4/.test(i.vsrc || ''); }", timeout=10000)
    except Exception:
        pass
    mi = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); const vs = [...document.querySelectorAll('.w480-tr3-vidsrc')]; return { clip: i.clip, vsrc: String(i.vsrc).split('/').pop(), useVideoTex: i.useVideoTex, playing: i.playing, vw: i.vw, vh: i.vh, baseLoop: i.baseLoop, talkLoop: i.talkLoop, trans: i.trans, opac: i.opac, vids: vs.length }; }")
    check(f"[{tag}] 모바일 3D 홀로그램 — <video> {mi['vids']}장 · clip {mi['clip']} · {mi['vsrc']} · VideoTexture {mi['useVideoTex']} · {mi['vw']}×{mi['vh']} · baseLoop {mi['baseLoop']} · talkLoop {mi['talkLoop']} · opac {mi['opac']}",
          mi["vids"] == 2 and mi["useVideoTex"] and mi["playing"] and mi["vw"] == 480 and mi["clip"] == "seamless"
          and "luna-seamless.mp4" in mi["vsrc"] and mi["baseLoop"] is True and mi["talkLoop"] is False and mi["trans"] == 0 and mi["opac"] == [1, 0], mi)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41211-{'live' if is_live else 'local'}-mob-tr.png"))

    # ── 모바일: 루나 시트 → AI 보기 질문 → talk 오버레이 → ended 복귀 ──
    await pg.evaluate("() => { const b = document.querySelector('.w480-luna-open'); if (b) b.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(300)
    await pg.click(".w480-luna-open")
    await pg.wait_for_timeout(500)
    ms = await pg.evaluate("""() => { const s = document.querySelector('.w480-luna-sheet'); if (!s || s.hidden) return null;
      const p = s.querySelector('.w480-luna-panel'); const pr = p.getBoundingClientRect();
      return { hidden: s.hidden, panel: { x: Math.round(pr.x), y: Math.round(pr.y), r: Math.round(pr.right), b: Math.round(pr.bottom), w: Math.round(pr.width), h: Math.round(pr.height) },
        hdr: s.querySelector('.w480-luna-hd').textContent.replace(/\\s+/g, ' ').trim(), vw: innerWidth, vh: innerHeight,
        overflowX: p.scrollWidth - p.clientWidth, ph: s.textContent.match(/\\{[a-z]+\\}/g) || [], emoji: s.textContent.indexOf('🤖') >= 0 }; }""")
    check(f"[{tag}] 모바일 루나 시트 — 패널 {ms['panel']['w']}×{ms['panel']['h']} · 헤더 '{ms['hdr']}' · 넘침 {ms['overflowX']} · 🤖 {ms['emoji']} · {{name}} {ms['ph']}",
          bool(ms) and not ms["hidden"] and ms["panel"]["x"] >= 0 and ms["panel"]["r"] <= ms["vw"] + 1 and ms["panel"]["y"] >= 0
          and ms["panel"]["b"] <= ms["vh"] + 1 and ms["overflowX"] <= 0 and not ms["ph"] and not ms["emoji"], ms)
    await pg.click(".w480-luna-ai")
    try:
        await pg.wait_for_function("() => { const i = window.__ML_TRADING3D.lunaInfo(); return i.clip === 'talk' && i.talkActive; }", timeout=3000)
    except Exception:
        pass
    await pg.wait_for_timeout(450)
    aa = await pg.evaluate("""async () => { const i0 = window.__ML_TRADING3D.lunaInfo(); const r = window.__ML_TRADING3D.lunaAsk('오늘 장 어때?'); const ans = await r;
        const lg = document.querySelector('.w480-luna-log'); const i2 = window.__ML_TRADING3D.lunaInfo();
        return { ok: !!ans, html: ans ? ans.html.length : 0, bubs: lg.querySelectorAll('.w480-bub').length, on: lg.querySelectorAll('.w480-bub.on').length,
                 clip0: i0.clip, talkSrc0: String(i0.talkSrc).split('/').pop(), clip2: i2.clip, plays: i2.talkPlays }; }""")
    check(f"[{tag}] 모바일 AI 보기 → talk 오버레이 + 질문·답변 — 진입 clip '{aa['clip0']}' ({aa['talkSrc0']}) · 답변 {aa['html']}자 · 버블 {aa['bubs']}개 · 로딩 잔상 {aa['on']}",
          aa["clip0"] == "talk" and "luna-talk.mp4" in aa["talkSrc0"] and aa["ok"] and aa["html"] > 40 and aa["on"] == 0, aa)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41211-{'live' if is_live else 'local'}-mob-sheet-ai.png"))
    try:
        await pg.wait_for_function("() => window.__ML_TRADING3D.lunaInfo().talkActive === false", timeout=8000)
    except Exception:
        pass
    mr = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { clip: i.clip, talkActive: i.talkActive, opac: i.opac, playing: i.playing, baseSrc: String(i.vsrc).split('/').pop() }; }")
    check(f"[{tag}] 모바일 talk ended → 심리스 복귀 — clip '{mr['clip']}' · talkActive {mr['talkActive']} · opac {mr['opac']} · 재생 {mr['playing']} · {mr['baseSrc']}",
          mr["clip"] == "seamless" and mr["talkActive"] is False and mr["opac"] == [1, 0] and mr["playing"] and "luna-seamless.mp4" in mr["baseSrc"], mr)
    await pg.evaluate("() => window.__ML_TRADING3D.lunaClose()")
    await pg.wait_for_timeout(250)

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
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.11'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    await pg.wait_for_timeout(3200)
    rm = await pg.evaluate("""() => { const c = document.querySelector('#v480HomeTopSlot .w480-ai'); const vs = [...c.querySelectorAll('.w480-ai-lvid')], im = c.querySelector('.w480-ai-limg');
        const S = c.__aiSeq || {};
        return { n: vs.length, disp: vs.map(v => getComputedStyle(v).display), paused: vs.map(v => v.paused), imgOk: im.complete && im.naturalWidth === 480,
                 imgDisp: getComputedStyle(im).display, trans: S.trans | 0, kind: S.kind || '', talkActive: !!(S.talk && S.talk.active) }; }""")
    check(f"[{tag}] prefers-reduced-motion 홈 — 영상 {rm['n']}장 전부 {rm['disp']} · 일시정지 {rm['paused']} · 포스터 표시 {rm['imgDisp']}(로드 {'OK' if rm['imgOk'] else 'NG'}) · 전환 {rm['trans']}회 · kind {rm['kind']}",
          rm["n"] == 2 and all(d == "none" for d in rm["disp"]) and all(rm["paused"]) and rm["imgDisp"] != "none"
          and rm["imgOk"] and rm["trans"] == 0 and rm["kind"] == "seamless" and rm["talkActive"] is False, rm)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1000)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await wait_trading(pg)
    await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(1800)
    rm2 = await pg.evaluate("() => ({ info: window.__ML_TRADING3D.lunaInfo(), vids: document.querySelectorAll('.w480-tr3-vidsrc').length })")
    check(f"[{tag}] prefers-reduced-motion 트레이딩룸 — video 미생성 {rm2['info']['has'] is False} · vids {rm2['vids']}개 · 포스터 패널 유지 ({rm2['info']['useVideoTex'] is False}) · reducedMotion {rm2['info']['reducedMotion']}",
          rm2["info"]["has"] is False and rm2["vids"] == 0 and rm2["info"]["reducedMotion"] is True
          and rm2["info"]["useVideoTex"] is False and rm2["info"]["clip"] == "seamless", rm2["info"])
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

    print(f"\n===== v4.12.11 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41211-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

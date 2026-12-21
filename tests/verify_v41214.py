#!/usr/bin/env python3
"""v4.12.14 검수 — 🎞️ 루나·레오 페이드 0% · 점프 0% 19.9초 연속 루프 라이브 적용

  [1] 자산
    · assets/luna-seamless.mp4 ← downloads/luna-live-final.mp4 (472,430B · 19.9167s · sha256 일치)
    · assets/leo-seamless.mp4  ← downloads/leo-live-final.mp4  (360,003B · 19.9167s · sha256 일치)
    · H.264 Main · yuv420p · 480×854 · 24fps · 무음 · 478프레임
    · 첫↔끝 프레임 평균 차이 작음(페이드·점프 없는 연속 루프 경계)
  [2] 버전 동기화 4.12.14
    · app.js `v4.12.14` · v480_widgets.js `4.12.14` · v483_report.js `4.12.14`
    · sw.js `ml-v4.12.14` + v4.12.14 이력 주석 + 캐시 ml-v4.12.14 · SHELL 유지
    · index/en/ja/zh/about/privacy · manifest.json · manifest.webmanifest `?v=4.12.14`
    · 공지사항 NOTICE_LATEST 4.12.14 · 4개국어 제목 · 본문 2줄 × 4개국어
  [3] 유지
    · v4.12.13 SVG 아이콘 버튼 통일(CSS 3파일·공용 아이콘 세트·stroke 1.8) diff 0
    · 워커 v1.9.24 무변경 · v4.8 SEO 자산(robots·sitemap·og-share·IndexNow 키) diff 0
  [4] 라이브 실측
    · 홈 루나·레오 <video> src *-seamless.mp4?v=4.12.14 · duration ≈ 19.92s · loop=true · currentTime 전진
    · 홈 루나 루프 경계: 끝 부근에서 재생 → 처음으로 자연 복귀(일시정지 0)
    · 트레이딩룸 3D 홀로그램 luna-seamless.mp4?v=4.12.14 (19.92s) 재생 · VideoTexture
    · 방 왕복 2회 — 나갈 때 video 0장·GL live ≤1 → 돌아와 video 2장·GL live 1 유지
    · JS 예외 0 · 자사 4xx/5xx 0
    · 스크린샷 v41214-live-home-pc.png · v41214-live-mob-tr.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41214.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41214.py --live
"""
import argparse
import asyncio
import functools
import hashlib
import http.server
import json
import os
import re
import socketserver
import subprocess
import tempfile
import threading
import time

import numpy as np
from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
UA_PC = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
UA_M = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8994
BASE_COMMIT = "020c1cd"   # v4.12.13 라이브 기준 (v4.12.13 아이콘 통일·워커·SEO 무변경 비교)
ASSETS = {
    "luna-seamless.mp4": {"size": 472430, "dl": "luna-live-final.mp4"},
    "leo-seamless.mp4": {"size": 360003, "dl": "leo-live-final.mp4"},
}
DUR = 19.916667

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
                            "format=duration,size:stream=codec_type,codec_name,profile,pix_fmt,width,height,r_frame_rate,nb_frames",
                            "-of", "json", path], capture_output=True, text=True, timeout=20)
        if r.returncode != 0:
            return None
        return json.loads(r.stdout)
    except Exception:
        return None


def seam_diff(path, nframes=477):
    """첫 프레임과 마지막 프레임의 평균 절대 차이(0~255)."""
    try:
        d = tempfile.mkdtemp(prefix="v41214-seam-")
        f0, f1 = os.path.join(d, "f0.png"), os.path.join(d, "f1.png")
        for out, sel in ((f0, "0"), (f1, str(nframes))):
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path,
                                "-vf", f"select=eq(n\\,{sel})", "-frames:v", "1", out],
                               capture_output=True, text=True, timeout=40)
            if r.returncode != 0 or not os.path.isfile(out):
                return None
        a = np.asarray(Image.open(f0).convert("RGB"), dtype=np.float32)
        b = np.asarray(Image.open(f1).convert("RGB"), dtype=np.float32)
        return round(float(np.abs(a - b).mean()), 3)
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
    css = read("styles.css")
    rcss = read("v483_report.css")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")

    # ── 버전 동기화 4.12.14 ──
    check("버전 4.12.14 — app·v480_widgets·v483_report·sw ml-v4.12.14·?v=4.12.14·manifest",
          "const VERSION = 'v4.12.14';" in app and "const VERSION = '4.12.14';" in wid
          and "var VERSION = '4.12.14';" in rep and "const VERSION = 'ml-v4.12.14';" in sw
          and 'app.js?v=4.12.14' in idx and '?v=4.12.13' not in idx
          and '?v=4.12.14' in man and '?v=4.12.14' in wman
          and '4.12.13' not in man and '4.12.13' not in wman,
          {"app": "const VERSION = 'v4.12.14';" in app, "wid": "const VERSION = '4.12.14';" in wid,
           "rep": "var VERSION = '4.12.14';" in rep, "sw": "ml-v4.12.14" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.14 쿼리 · 이전 4.12.13 없음",
              "?v=4.12.14" in s and "?v=4.12.13" not in s)
    check("sw.js v4.12.14 주석 · 캐시 ml-v4.12.14 · SHELL 유지(seamless/talk/poster)",
          "* v4.12.14:" in sw and "캐시 ml-v4.12.14" in sw
          and all(f in sw for f in ("./assets/luna-seamless.mp4", "./assets/leo-seamless.mp4",
                                    "./assets/luna-talk.mp4", "./assets/leo-talk.mp4",
                                    "./assets/luna-poster.webp", "./assets/leo-poster.webp")))

    # ── 공지사항 ──
    check("공지사항 NOTICE_LATEST 4.12.14", "const NOTICE_LATEST = '4.12.14';" in wid)
    i14 = wid.find('{ ver: "v4.12.14"')
    i13 = wid.find('{ ver: "v4.12.13"')
    blk = wid[i14:i13] if 0 <= i14 < i13 else ""
    mt = re.search(r't: \[(.*?)\], it: \[', blk, re.S)
    t_q = qcount(mt.group(1)) if mt else 0
    it_lines = [ln for ln in blk[blk.find("it: ["):].splitlines() if ln.strip().startswith('["')] if blk else []
    it_ok = len(it_lines) == 2 and all(qcount(ln) == 4 for ln in it_lines)
    check(f"[공지] v4.12.14 항목 최신 등록 — 제목 4개국어({t_q}개) · 본문 2줄 × 4개국어 {len(it_lines)}줄",
          bool(blk) and t_q == 4 and it_ok, {"t_q": t_q, "it": [qcount(x) for x in it_lines]})
    check("[공지] v4.12.14 문구 — 19.9초 루프·페이드/점프 없음(4개국어) · 두부글자 ⛶/🤖 없음",
          "19.9" in blk and "페이드" in blk and "fade" in blk and "淡入淡出" in blk and "フェード" in blk
          and "⛶" not in blk and "🤖" not in blk)

    # ── 자산 ──
    a_dir = os.path.join(ROOT, "assets")
    dl_dir = os.path.join(ROOT, "..", "..", "downloads")
    sizes = {f: v["size"] for f, v in ASSETS.items()}
    ok_sz = True
    det = {}
    for f, want in sizes.items():
        p = os.path.join(a_dir, f)
        got = os.path.getsize(p) if os.path.isfile(p) else -1
        det[f] = got
        if got != want:
            ok_sz = False
    check(f"[자산] 심리스 루프 mp4 2종 존재 · 용량 일치 {det}", ok_sz, det)

    h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    for f, v in ASSETS.items():
        ap = os.path.join(a_dir, f)
        dp = os.path.join(dl_dir, v["dl"])
        same = os.path.isfile(ap) and os.path.isfile(dp) and h(ap) == h(dp)
        check(f"[자산] {f} ← downloads/{v['dl']} sha256 바이트 일치",
              same, {"asset": h(ap)[:16] if os.path.isfile(ap) else "-",
                     "downloads": h(dp)[:16] if os.path.isfile(dp) else "-"})

    for f in ASSETS:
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
                    and vs[0].get("r_frame_rate") == "24/1" and vs[0].get("codec_name") == "h264"
                    and vs[0].get("profile") == "Main" and vs[0].get("pix_fmt") == "yuv420p"
                    and int(vs[0].get("nb_frames", 0)) == 478 and abs(dur - DUR) < 0.02)
            d = {"dur": round(dur, 3), "w": vs[0].get("width") if vs else None, "h": vs[0].get("height") if vs else None,
                 "fps": vs[0].get("r_frame_rate") if vs else None, "codec": vs[0].get("codec_name") if vs else None,
                 "profile": vs[0].get("profile") if vs else None, "pix_fmt": vs[0].get("pix_fmt") if vs else None,
                 "nb_frames": vs[0].get("nb_frames") if vs else None, "audio": len(aus)}
        check(f"[자산] {f} — 480×854 · 24fps · 19.92s · 478프레임 · H.264 Main yuv420p · 무음", ok_f, d)

    for f in ASSETS:
        dd = seam_diff(os.path.join(a_dir, f))
        check(f"[자산] {f} 첫↔끝 프레임 평균 차이 {dd} (페이드·점프 없는 루프 경계)",
              dd is not None and dd < 5.0, dd)

    for f in ("luna-talk.mp4", "leo-talk.mp4"):
        p = os.path.join(a_dir, f)
        check(f"[자산] talk 오버레이 {f} 유지 ({os.path.getsize(p) if os.path.isfile(p) else 0:,}B)",
              os.path.isfile(p) and os.path.getsize(p) > 50000)
    for f in ("luna-poster.webp", "leo-poster.webp"):
        try:
            im = Image.open(os.path.join(a_dir, f))
            check(f"[자산] {f} 포스터 480×854 유지", im.size == (480, 854), im.size)
        except Exception as ex:
            check(f"[자산] {f} 포스터", False, str(ex))

    # ── 유지: v4.12.13 SVG 아이콘 버튼 통일 ──
    check("[유지] v4.12.13 아이콘 버튼 통일 — styles.css·v480_widgets.css·v483_report.css diff 0",
          git_unchanged(["styles.css", "v480_widgets.css", "v483_report.css"]) is True)
    check("[유지] 공용 아이콘 세트 window.__ML_ICONS·window.__ML_SVG — viewBox 24 · stroke-width 1.8 · round",
          "window.__ML_ICONS = {" in wid and "window.__ML_SVG = function" in wid
          and 'stroke-width="1.8"' in wid and 'stroke-linecap="round"' in wid
          and 'stroke-linejoin="round"' in wid)
    widths = re.findall(r'stroke-width="([0-9.]+)"', idx)
    check(f"[유지] index.html 인라인 SVG stroke-width 전부 1.8 ({len(widths)}개)",
          bool(widths) and set(widths) == {"1.8"}, sorted(set(widths)))
    raw = []
    for fn in ("index.html", "app.js", "v480_widgets.js", "v483_report.js", "v486_news_rank.js"):
        s = read(fn)
        for mm in re.finditer(r"<button\b[^>]*>(.*?)</button>", s, re.S):
            inner = mm.group(1)
            if len(inner) > 60 or "ml-help-btn" in mm.group(0):
                continue
            text = re.sub(r"<[^>]+>", "", inner).strip()
            if text and len(text) <= 2 and not re.search(r"[A-Za-z0-9가-힣]", text) and text != "中文":
                raw.append((fn, text))
    check("[유지] 소스에 남은 단독 기호/이모지 아이콘 버튼 0개 (검사 5개 파일)", len(raw) == 0, raw[:10])
    check("[유지] 3D 상단 도구 3버튼·무대 안 📷 SVG — ICO('help'/'cam'/'full'/'close'/'sound'/'mute')",
          "ICO('help')" in wid and "ICO('cam')" in wid and "ICO('full')" in wid and "ICO('close')" in wid
          and "muteBtn.innerHTML = m ? ICO('mute') : ICO('sound');" in wid and "capBtn.innerHTML = ICO('cam');" in wid)

    # ── 유지: 워커·SEO ──
    wrk = read("worker/index.js")
    check("[유지] 워커 v1.9.24 무변경", "v: '1.9.24'" in wrk and git_unchanged(["worker/index.js"]) is True)
    seo = ["robots.txt", "sitemap.xml", "icons/og-share.png", "cbdf27cb493d4bba9fa615091a4a63c5.txt"]
    for f in seo:
        check(f"[유지] SEO 자산 {f} 존재", os.path.isfile(os.path.join(ROOT, f)))
    check("[유지] v4.12.13(020c1cd) 대비 robots·sitemap·og-share·IndexNow 키 diff 0",
          git_unchanged(seo) is True)
    check("[유지] index.html JSON-LD(Organization·WebSite·WebApplication) · about.html FAQPage 유지",
          '"@type": "Organization"' in idx and '"@type": "WebApplication"' in idx
          and '"@type": "FAQPage"' in read("about.html"))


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


def new_listeners(pg, errs, bad):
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
    pg.on("response", on_resp)


async def wait_trading(pg, timeout=60000):
    await pg.wait_for_function(
        "() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState(); return !!(s && s.ready && s.three); }",
        timeout=timeout)


HOME_JS = """() => {
  const r = document.querySelector('#v480HomeTopSlot .w480-ai'); if (!r) return null;
  const S = r.__aiSeq || {};
  const seam = r.querySelector('.w480-ai-lseam'), talk = r.querySelector('.w480-ai-ltalk');
  const lv = r.querySelector('.w480-ai-lv');
  const vinfo = (v) => v ? { src: v.getAttribute('src') || '', cur: v.currentSrc || '', loop: !!v.loop,
    loopAttr: v.hasAttribute('loop'), on: v.classList.contains('on'), paused: v.paused, ended: v.ended,
    rs: v.readyState, ct: v.currentTime || 0, dur: v.duration || 0, vw: v.videoWidth, vh: v.videoHeight,
    preload: v.getAttribute('preload') || '', op: Math.round(parseFloat(getComputedStyle(v).opacity) * 100) / 100,
    trans: getComputedStyle(v).transitionDuration } : null;
  return { kind: S.kind || '', trans: S.trans || 0, log: (S.log || []).slice(-12),
    talk: S.talk ? { active: !!S.talk.active, ending: !!S.talk.ending, plays: S.talk.plays | 0, ends: S.talk.ends | 0 } : null,
    clipAttr: lv ? lv.getAttribute('data-clip') : '', seam: vinfo(seam), talkv: vinfo(talk),
    vids: r.querySelectorAll('.w480-ai-lvid').length, onCount: r.querySelectorAll('.w480-ai-lvid.on').length,
    title: (r.querySelector('.w480-hd-t b') || {}).textContent || '',
    name: (r.querySelector('.w480-ai-lname') || {}).textContent || '',
    pick: [...r.querySelectorAll('.w480-ai-lpb')].map(x => ({ k: x.getAttribute('data-assist'), on: x.classList.contains('on') })),
    text: r.textContent.replace(/\\s+/g, ' ').trim().slice(0, 400),
    ph: (r.textContent.match(/\\{[a-z]+\\}/g) || []), scrollW: r.scrollWidth, clientW: r.clientWidth };
}"""

TR_JS = """() => {
  const i = window.__ML_TRADING3D && window.__ML_TRADING3D.lunaInfo ? window.__ML_TRADING3D.lunaInfo() : null;
  const vs = [...document.querySelectorAll('.w480-tr3-vidsrc')];
  const gl = window.__GL ? { live: window.__GL.live, created: window.__GL.created, lost: window.__GL.lost } : null;
  return { info: i, gl, vids: vs.map(v => ({ src: v.getAttribute('src') || '', cur: v.currentSrc || '',
    loop: !!v.loop, loopAttr: v.hasAttribute('loop'), paused: v.paused, rs: v.readyState,
    ct: v.currentTime || 0, dur: v.duration || 0, vw: v.videoWidth, vh: v.videoHeight })) };
}"""

WORLD_JS = """() => {
  const host = document.querySelector('.w480-sp-world');
  if (!host) return { missing: true };
  const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect();
    return { x: +b.x.toFixed(2), y: +b.y.toFixed(2), w: +b.width.toFixed(2), h: +b.height.toFixed(2), r: +b.right.toFixed(2), b: +b.bottom.toFixed(2) }; };
  const CS = (e) => { const c = getComputedStyle(e); return { radius: c.borderRadius, bw: c.borderTopWidth,
    bc: c.borderTopColor, bg: c.backgroundColor, disp: c.display, ai: c.alignItems, jc: c.justifyContent }; };
  const svgInfo = (btn) => { const s = btn && btn.querySelector('svg.ml-ic'); if (!s) return null;
    const sr = s.getBoundingClientRect(), br = btn.getBoundingClientRect();
    return { w: +sr.width.toFixed(2), h: +sr.height.toFixed(2), sw: s.getAttribute('stroke-width'),
      dx: +(((sr.left + sr.right) / 2) - ((br.left + br.right) / 2)).toFixed(3),
      dy: +(((sr.top + sr.bottom) / 2) - ((br.top + br.bottom) / 2)).toFixed(3) }; };
  const toolsEl = host.querySelector('.w480-sp-tools');
  const btns = Array.from(host.querySelectorAll('.w480-sp-tools button'));
  const tools = btns.map((b) => ({ cls: String(b.className), r: R(b), cs: CS(b), svg: svgInfo(b) }));
  const outer = toolsEl ? { bw: getComputedStyle(toolsEl).borderTopWidth, bg: getComputedStyle(toolsEl).backgroundColor,
    gap: getComputedStyle(toolsEl).gap, pad: getComputedStyle(toolsEl).padding } : null;
  const capEl = host.querySelector('.w480-cap-instage');
  const helpNoSvg = Array.from(host.querySelectorAll('.w480-sp-tools .ml-help-btn')).filter((h) => !h.querySelector('svg.ml-ic')).length;
  const tag = host.querySelector('.w480-tr3-luna-tag'), live = host.querySelector('.w480-tr3-live');
  const ov = (a, b) => { if (!a || !b) return 0; const w = Math.min(a.r, b.r) - Math.max(a.x, b.x), h = Math.min(a.b, b.b) - Math.max(a.y, b.y); return w > 0 && h > 0 ? +(w * h).toFixed(1) : 0; };
  return { tools, outer, cap: capEl ? { r: R(capEl), cs: CS(capEl), svg: svgInfo(capEl) } : null,
    helpNoSvg, tag: R(tag), live: R(live), ovTagCap: ov(R(tag), R(capEl)), ovTagLive: ov(R(tag), R(live)),
    tagTxt: tag ? tag.textContent.trim() : '', tagVis: tag ? getComputedStyle(tag).visibility : '' };
}"""


def ct_adv(before, after, dur=DUR):
    d = after - before
    if d < -dur / 2:
        d += dur
    return d


# ══════════════════════════ PC 런타임 ══════════════════════════
async def pc_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", user_agent=UA_PC)
    await ctx.add_init_script(GL_COUNT_JS)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.14'", timeout=45000)
    except Exception:
        pass
    ver = await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")
    check(f"[{tag}] PC 페이지 로드 — VERSION {ver}", ver == "v4.12.14")
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    try:
        await pg.wait_for_function("""() => { const v = document.querySelector('#v480HomeTopSlot .w480-ai .w480-ai-lseam');
            return !!v && v.readyState >= 2 && v.duration > 19 && !v.paused && v.videoWidth === 480 && v.videoHeight === 854; }""", timeout=15000)
    except Exception:
        pass

    # ── ① 홈 루나 — seamless?v=4.12.14 · 19.92s · loop · 재생 ──
    h0 = await pg.evaluate(HOME_JS)
    seam = h0.get("seam") if h0 else None
    src0 = (seam["src"] + " " + seam["cur"]) if seam else ""
    ok_h0 = (seam and "luna-seamless.mp4?v=4.12.14" in src0 and "luna-seamless.mp4?v=4.12.14" in seam["cur"]
             and seam["loop"] is True and seam["loopAttr"] is True and not seam["paused"] and seam["rs"] >= 2
             and seam["vw"] == 480 and seam["vh"] == 854 and abs(seam["dur"] - DUR) <= 0.15
             and h0["vids"] == 2 and h0["onCount"] == 1 and h0["kind"] == "seamless"
             and h0["talkv"] and h0["talkv"]["loop"] is False and h0["talkv"]["on"] is False and h0["talkv"]["op"] == 0
             and h0["name"] == "루나" and h0["title"] == "AI 증시비서 루나"
             and h0["scrollW"] <= h0["clientW"] + 1 and not h0["ph"])
    check(f"[{tag}] 홈 루나 — src '{seam['src'].split('/')[-1] if seam else '-'}' · duration {seam['dur'] if seam else 0:.3f}s · "
          f"loop {seam['loop'] if seam else '-'} · 재생 {not seam['paused'] if seam else '-'} · {seam['vw'] if seam else '-'}×{seam['vh'] if seam else '-'} · "
          f"currentTime {seam['ct'] if seam else 0:.2f}s · <video> {h0['vids']}장", ok_h0,
          {"seam": seam, "kind": h0["kind"], "name": h0["name"], "ph": h0["ph"]})
    c0 = seam["ct"] if seam else 0
    await pg.wait_for_timeout(1300)
    h1 = await pg.evaluate(HOME_JS)
    c1 = h1["seam"]["ct"]
    adv = ct_adv(c0, c1)
    check(f"[{tag}] 홈 루나 정상 재생 — currentTime {c0:.2f}→{c1:.2f}s (+{adv:.2f}s) · 일시정지 {h1['seam']['paused']} · loop {h1['seam']['loop']}",
          adv >= 0.5 and not h1["seam"]["paused"] and h1["seam"]["loop"] is True, {"adv": round(adv, 2)})

    # ── ② 홈 루나 루프 경계 — 끝 부근에서 재생 → 처음으로 자연 복귀 ──
    await pg.evaluate("""() => { const v = document.querySelector('#v480HomeTopSlot .w480-ai .w480-ai-lseam');
        if (v) v.currentTime = Math.max(0, (v.duration || 19.9) - 0.35); }""")
    try:
        await pg.wait_for_function("""() => { const v = document.querySelector('#v480HomeTopSlot .w480-ai .w480-ai-lseam');
            return !!v && !v.paused && v.readyState >= 2 && v.currentTime < 2.2; }""", timeout=5000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    h2 = await pg.evaluate(HOME_JS)
    check(f"[{tag}] 홈 루나 루프 경계 — 끝 부근 → currentTime {h2['seam']['ct']:.2f}s 복귀 · 일시정지 {h2['seam']['paused']} · "
          f"loop {h2['seam']['loop']} · src '{h2['seam']['src'].split('/')[-1]}'",
          h2["seam"]["ct"] < 2.5 and not h2["seam"]["paused"] and h2["seam"]["loop"] is True
          and "luna-seamless.mp4?v=4.12.14" in (h2["seam"]["src"] + " " + h2["seam"]["cur"]), h2["seam"])

    await pg.evaluate("() => window.scrollTo(0, 0); const m = document.querySelector('#main'); if (m) m.scrollTop = 0;")
    await dismiss_transient(pg)
    await pg.wait_for_timeout(300)
    await shot(pg, os.path.join(OUT, f"v41214-{'live' if is_live else 'local'}-home-pc.png"))

    # ── ③ 홈 SVG 아이콘 버튼 유지(v4.12.13) ──
    svg_home = await pg.evaluate("""() => ({ icons: document.querySelectorAll('svg.ml-ic').length,
        helps: document.querySelectorAll('.ml-help-btn').length,
        helpNoSvg: [...document.querySelectorAll('.ml-help-btn')].filter(h => !h.querySelector('svg.ml-ic')).length })""")
    check(f"[{tag}] 홈 SVG 아이콘 버튼 유지 — svg.ml-ic {svg_home['icons']}개 · ? 도움말 SVG {svg_home['helps'] - svg_home['helpNoSvg']}/{svg_home['helps']}",
          svg_home["icons"] >= 2 and svg_home["helpNoSvg"] == 0, svg_home)

    # ── ④ 홈 [레오] 전환 — leo-seamless?v=4.12.14 · 19.92s · loop · 재생 ──
    await pg.click("#v480HomeTopSlot .w480-ai-lpb[data-assist='leo']")
    try:
        await pg.wait_for_function("""() => { const v = document.querySelector('#v480HomeTopSlot .w480-ai .w480-ai-lseam');
            return !!v && /leo-seamless\\.mp4\\?v=4\\.12\\.14/.test(v.currentSrc || v.src || '') && !v.paused
              && v.readyState >= 2 && v.loop === true && v.duration > 19; }""", timeout=12000)
    except Exception:
        pass
    hl0 = await pg.evaluate(HOME_JS)
    ls0 = hl0.get("seam")
    srcL = (ls0["src"] + " " + ls0["cur"]) if ls0 else ""
    check(f"[{tag}] 홈 레오 — src '{ls0['src'].split('/')[-1] if ls0 else '-'}' · duration {ls0['dur'] if ls0 else 0:.3f}s · "
          f"loop {ls0['loop'] if ls0 else '-'} · 재생 {not ls0['paused'] if ls0 else '-'} · {ls0['vw'] if ls0 else '-'}×{ls0['vh'] if ls0 else '-'} · 이름 '{hl0['name']}'",
          bool(ls0) and "leo-seamless.mp4?v=4.12.14" in srcL and "leo-seamless.mp4?v=4.12.14" in ls0["cur"]
          and ls0["loop"] is True and not ls0["paused"] and ls0["vw"] == 480 and ls0["vh"] == 854
          and abs(ls0["dur"] - DUR) <= 0.15 and hl0["name"] == "레오"
          and hl0["vids"] == 2 and hl0["onCount"] == 1 and hl0["kind"] == "seamless",
          {"seam": ls0, "name": hl0["name"], "kind": hl0["kind"]})
    lc0 = ls0["ct"] if ls0 else 0
    await pg.wait_for_timeout(1300)
    hl1 = await pg.evaluate(HOME_JS)
    lc1 = hl1["seam"]["ct"]
    ladv = ct_adv(lc0, lc1)
    check(f"[{tag}] 홈 레오 정상 재생 — currentTime {lc0:.2f}→{lc1:.2f}s (+{ladv:.2f}s) · 일시정지 {hl1['seam']['paused']} · loop {hl1['seam']['loop']}",
          ladv >= 0.5 and not hl1["seam"]["paused"] and hl1["seam"]["loop"] is True, {"adv": round(ladv, 2)})

    # 루나 복귀(3D 홀로그램도 루나 기준으로 검수)
    await pg.click("#v480HomeTopSlot .w480-ai-lpb[data-assist='luna']")
    try:
        await pg.wait_for_function("""() => { const v = document.querySelector('#v480HomeTopSlot .w480-ai .w480-ai-lseam');
            return !!v && /luna-seamless\\.mp4\\?v=4\\.12\\.14/.test(v.currentSrc || v.src || '') && !v.paused && v.loop === true; }""", timeout=10000)
    except Exception:
        pass
    hb = await pg.evaluate(HOME_JS)
    check(f"[{tag}] 홈 [루나] 복귀 — src '{hb['seam']['src'].split('/')[-1]}' · 재생 {not hb['seam']['paused']} · 이름 '{hb['name']}'",
          "luna-seamless.mp4?v=4.12.14" in (hb["seam"]["src"] + " " + hb["seam"]["cur"])
          and not hb["seam"]["paused"] and hb["seam"]["loop"] is True and hb["name"] == "루나", hb["seam"])

    # ── ⑤ 개미놀이터 → 트레이딩룸 3D 홀로그램 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await wait_trading(pg)
    await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(1500)
    try:
        await pg.wait_for_function("""() => { const t = window.__ML_TRADING3D; if (!t || !t.lunaInfo) return false; const i = t.lunaInfo();
            return !!i && i.has && i.useVideoTex && i.playing && i.vw === 480 && i.vh === 854
              && /luna-seamless\\.mp4\\?v=4\\.12\\.14/.test(i.vsrc || '') && i.clip === 'seamless' && i.baseLoop === true; }""", timeout=15000)
    except Exception:
        pass
    tr = await pg.evaluate(TR_JS)
    ti = tr["info"] or {}
    v0 = tr["vids"][0] if tr["vids"] else None
    v1 = tr["vids"][1] if len(tr["vids"]) > 1 else None
    ok_tr = (len(tr["vids"]) == 2 and ti.get("has") and ti.get("useVideoTex") and ti.get("playing")
             and ti.get("vw") == 480 and ti.get("vh") == 854 and ti.get("clip") == "seamless"
             and ti.get("baseLoop") is True and ti.get("talkLoop") is False and ti.get("trans") == 0
             and ti.get("opac") == [1, 0] and ti.get("assist") == "luna"
             and "luna-seamless.mp4?v=4.12.14" in (ti.get("vsrc") or "")
             and v0 and "luna-seamless.mp4?v=4.12.14" in (v0["src"] + " " + v0["cur"]) and v0["loop"] is True
             and v0["loopAttr"] is True and not v0["paused"] and v0["rs"] >= 2 and abs(v0["dur"] - DUR) <= 0.15
             and v0["vw"] == 480 and v0["vh"] == 854
             and v1 and v1["loop"] is False
             and tr["gl"] and tr["gl"]["live"] == 1)
    check(f"[{tag}] 3D 홀로그램 루나 — <video> {len(tr['vids'])}장 · src '{v0['src'].split('/')[-1] if v0 else '-'}' · "
          f"duration {v0['dur'] if v0 else 0:.3f}s · loop {v0['loop'] if v0 else '-'} · 재생 {not v0['paused'] if v0 else '-'} · "
          f"VideoTexture {ti.get('useVideoTex')} · baseLoop {ti.get('baseLoop')} · talkLoop {ti.get('talkLoop')} · GL live {tr['gl']['live'] if tr['gl'] else '-'}",
          ok_tr, {"info": {k: ti.get(k) for k in ("clip", "vsrc", "assist", "useVideoTex", "playing", "vw", "vh", "baseLoop", "talkLoop", "trans", "opac")},
                 "vids": tr["vids"], "gl": tr["gl"]})
    tc0 = v0["ct"] if v0 else 0
    await pg.wait_for_timeout(1300)
    tr2 = await pg.evaluate(TR_JS)
    tc1 = tr2["vids"][0]["ct"] if tr2["vids"] else 0
    tadv = ct_adv(tc0, tc1)
    check(f"[{tag}] 3D 홀로그램 정상 재생 — currentTime {tc0:.2f}→{tc1:.2f}s (+{tadv:.2f}s) · 일시정지 {tr2['vids'][0]['paused'] if tr2['vids'] else '-'} · loop {tr2['vids'][0]['loop'] if tr2['vids'] else '-'}",
          tadv >= 0.5 and tr2["vids"] and not tr2["vids"][0]["paused"] and tr2["vids"][0]["loop"] is True,
          {"adv": round(tadv, 2)})

    # ── ⑥ 방 왕복 2회 — 나갈 때 video 0장·GL live ≤1 → 돌아와 video 2장·GL live 1 유지 ──
    for i in range(2):
        await pg.evaluate("() => window.__ML_SPACES.switchTo('church')")
        await pg.wait_for_timeout(1000)
        left = await pg.evaluate("""() => ({ gl: window.__GL ? { live: window.__GL.live, created: window.__GL.created, lost: window.__GL.lost } : null,
            vids: document.querySelectorAll('.w480-tr3-vidsrc').length })""")
        await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
        await wait_trading(pg)
        await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
        await pg.wait_for_timeout(1800)
        try:
            await pg.wait_for_function("""() => { const i = window.__ML_TRADING3D && window.__ML_TRADING3D.lunaInfo ? window.__ML_TRADING3D.lunaInfo() : null;
                return !!i && i.useVideoTex && i.playing && i.vw === 480 && i.clip === 'seamless'
                  && /luna-seamless\\.mp4\\?v=4\\.12\\.14/.test(i.vsrc || ''); }""", timeout=12000)
        except Exception:
            pass
        back = await pg.evaluate(TR_JS)
        bv0 = back["vids"][0] if back["vids"] else None
        bi = back["info"] or {}
        check(f"[{tag}] 방 왕복 {i + 1}회 — 나갈 때 video {left['vids']}장·GL live {left['gl']['live'] if left['gl'] else '-'} → "
              f"돌아와 video {len(back['vids'])}장 · GL live {back['gl']['live'] if back['gl'] else '-'} · 홀로그램 재생 {bi.get('playing')} · "
              f"VideoTexture {bi.get('useVideoTex')} · src '{bv0['src'].split('/')[-1] if bv0 else '-'}' · duration {bv0['dur'] if bv0 else 0:.3f}s",
              left["vids"] == 0 and (left["gl"] is None or left["gl"]["live"] <= 1)
              and len(back["vids"]) == 2 and back["gl"] and back["gl"]["live"] == 1
              and bi.get("playing") and bi.get("useVideoTex") and bi.get("clip") == "seamless"
              and "luna-seamless.mp4?v=4.12.14" in (bi.get("vsrc") or "")
              and bv0 and "luna-seamless.mp4?v=4.12.14" in (bv0["src"] + " " + bv0["cur"])
              and bv0["loop"] is True and not bv0["paused"] and abs(bv0["dur"] - DUR) <= 0.15,
              {"left": left, "back": {"gl": back["gl"], "n": len(back["vids"]), "clip": bi.get("clip"), "vsrc": bi.get("vsrc"), "v0": bv0}})

    check(f"[{tag}] PC JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad, {"errs": errs[:5], "bad": bad[:5]})
    await ctx.close()
    await b.close()


# ══════════════════════════ 모바일 런타임 (390×844) ══════════════════════════
async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M,
                              device_scale_factor=2, has_touch=True, is_mobile=True)
    await ctx.add_init_script(GL_COUNT_JS)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.14'", timeout=45000)
    except Exception:
        pass
    ver = await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")
    check(f"[{tag}] 모바일 페이지 로드 — VERSION {ver}", ver == "v4.12.14")
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    try:
        await pg.wait_for_function("""() => { const v = document.querySelector('#v480HomeTopSlot .w480-ai .w480-ai-lseam');
            return !!v && v.readyState >= 2 && v.duration > 19 && !v.paused && v.videoWidth === 480; }""", timeout=15000)
    except Exception:
        pass

    # ── ① 모바일 홈 루나 ──
    hm = await pg.evaluate(HOME_JS)
    sm = hm.get("seam") if hm else None
    check(f"[{tag}] 모바일 홈 루나 — src '{sm['src'].split('/')[-1] if sm else '-'}' · duration {sm['dur'] if sm else 0:.3f}s · "
          f"loop {sm['loop'] if sm else '-'} · 재생 {not sm['paused'] if sm else '-'} · {sm['vw'] if sm else '-'}×{sm['vh'] if sm else '-'}",
          bool(sm) and "luna-seamless.mp4?v=4.12.14" in (sm["src"] + " " + sm["cur"])
          and sm["loop"] is True and not sm["paused"] and abs(sm["dur"] - DUR) <= 0.15
          and sm["vw"] == 480 and sm["vh"] == 854 and hm["vids"] == 2 and hm["onCount"] == 1
          and hm["kind"] == "seamless" and hm["talkv"]["loop"] is False and hm["talkv"]["on"] is False,
          {"seam": sm, "kind": hm["kind"]})
    mc0 = sm["ct"] if sm else 0
    await pg.wait_for_timeout(1300)
    hm2 = await pg.evaluate(HOME_JS)
    mc1 = hm2["seam"]["ct"]
    madv = ct_adv(mc0, mc1)
    check(f"[{tag}] 모바일 홈 정상 재생 — currentTime {mc0:.2f}→{mc1:.2f}s (+{madv:.2f}s) · 일시정지 {hm2['seam']['paused']} · loop {hm2['seam']['loop']}",
          madv >= 0.5 and not hm2["seam"]["paused"] and hm2["seam"]["loop"] is True, {"adv": round(madv, 2)})

    # ── ② 개미놀이터 → 트레이딩룸 3D 홀로그램 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await wait_trading(pg)
    await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(2000)
    try:
        await pg.wait_for_function("""() => { const t = window.__ML_TRADING3D; if (!t || !t.lunaInfo) return false; const i = t.lunaInfo();
            return !!i && i.has && i.useVideoTex && i.playing && i.vw === 480 && i.vh === 854
              && /luna-seamless\\.mp4\\?v=4\\.12\\.14/.test(i.vsrc || '') && i.clip === 'seamless' && i.baseLoop === true; }""", timeout=15000)
    except Exception:
        pass
    tr = await pg.evaluate(TR_JS)
    ti = tr["info"] or {}
    v0 = tr["vids"][0] if tr["vids"] else None
    check(f"[{tag}] 모바일 3D 홀로그램 — <video> {len(tr['vids'])}장 · src '{v0['src'].split('/')[-1] if v0 else '-'}' · "
          f"duration {v0['dur'] if v0 else 0:.3f}s · loop {v0['loop'] if v0 else '-'} · 재생 {not v0['paused'] if v0 else '-'} · "
          f"VideoTexture {ti.get('useVideoTex')} · baseLoop {ti.get('baseLoop')} · talkLoop {ti.get('talkLoop')} · GL live {tr['gl']['live'] if tr['gl'] else '-'}",
          len(tr["vids"]) == 2 and ti.get("has") and ti.get("useVideoTex") and ti.get("playing")
          and ti.get("vw") == 480 and ti.get("vh") == 854 and ti.get("clip") == "seamless"
          and ti.get("baseLoop") is True and ti.get("talkLoop") is False and ti.get("opac") == [1, 0]
          and "luna-seamless.mp4?v=4.12.14" in (ti.get("vsrc") or "")
          and v0 and "luna-seamless.mp4?v=4.12.14" in (v0["src"] + " " + v0["cur"])
          and v0["loop"] is True and not v0["paused"] and abs(v0["dur"] - DUR) <= 0.15
          and tr["gl"] and tr["gl"]["live"] == 1,
          {"info": {k: ti.get(k) for k in ("clip", "vsrc", "useVideoTex", "playing", "vw", "vh", "baseLoop", "talkLoop", "opac")},
           "vids": tr["vids"], "gl": tr["gl"]})
    mt0 = v0["ct"] if v0 else 0
    await pg.wait_for_timeout(1300)
    tr2 = await pg.evaluate(TR_JS)
    mt1 = tr2["vids"][0]["ct"] if tr2["vids"] else 0
    mtadv = ct_adv(mt0, mt1)
    check(f"[{tag}] 모바일 3D 정상 재생 — currentTime {mt0:.2f}→{mt1:.2f}s (+{mtadv:.2f}s) · 일시정지 {tr2['vids'][0]['paused'] if tr2['vids'] else '-'}",
          mtadv >= 0.5 and tr2["vids"] and not tr2["vids"][0]["paused"] and tr2["vids"][0]["loop"] is True,
          {"adv": round(mtadv, 2)})

    # ── ③ v4.12.13 3D 상단 도구 3버튼·무대 안 📷 SVG 유지 · 이름표 겹침 0 ──
    await dismiss_transient(pg)
    w = await pg.evaluate(WORLD_JS)
    if not w.get("missing") and len(w.get("tools", [])) == 3:
        tr3 = w["tools"]
        r0, r1, r2 = [t["r"] for t in tr3]
        ycs = [(r["y"] + r["b"]) / 2 for r in (r0, r1, r2)]
        ycd = round(max(ycs) - min(ycs), 2)
        g1 = round(r1["x"] - r0["r"], 2)
        g2 = round(r2["x"] - r1["r"], 2)
        same_style = all(t["cs"]["radius"] == "10px" and t["cs"]["bw"] == "1px" and t["cs"]["bc"] == tr3[0]["cs"]["bc"]
                         and t["cs"]["bg"] == tr3[0]["cs"]["bg"] for t in tr3)
        svgs_ok = all(t["svg"] and t["svg"]["sw"] == "1.8" and abs(t["svg"]["dx"]) <= 0.01 and abs(t["svg"]["dy"]) <= 0.01 for t in tr3)
        outer_ok = w["outer"] and w["outer"]["bw"] == "0px" and w["outer"]["gap"] == "6px"
        cap = w["cap"]
        cap_ok = bool(cap and cap["r"]["w"] == 32 and cap["r"]["h"] == 32 and cap["svg"] and cap["svg"]["sw"] == "1.8")
        check(f"[{tag}] 모바일 3D [ ? ][ ⛶ ][ 🔊 ] 32×32 · Y중심차 {ycd}px · 간격 {g1}/{g2}px · 겹침 0 · 무대 안 📷 32×32 SVG · "
              f"이름표 '{w['tagTxt']}' ↔ 📷 {w['ovTagCap']}px² · ↔ LIVE {w['ovTagLive']}px²",
              r0["w"] == 32 and r0["h"] == 32 and ycd == 0 and g1 == 6 and g2 == 6 and same_style and svgs_ok
              and outer_ok and cap_ok and w["helpNoSvg"] == 0 and w["tagVis"] == "visible"
              and w["ovTagCap"] == 0 and w["ovTagLive"] == 0,
              {"tools": tr3, "outer": w["outer"], "cap": cap, "tag": w["tagTxt"]})
    else:
        check(f"[{tag}] 모바일 3D 상단 도구 3버튼 측정", False, w)

    await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(500)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41214-{'live' if is_live else 'local'}-mob-tr.png"))

    check(f"[{tag}] 모바일 JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad, {"errs": errs[:5], "bad": bad[:5]})
    await ctx.close()
    await b.close()


async def runtime(p, base, tag, is_live):
    await pc_runtime(p, base, tag, is_live)
    await mobile_runtime(p, base, tag, is_live)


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

    print(f"\n===== v4.12.14 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41214-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

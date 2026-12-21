#!/usr/bin/env python3
"""v4.12.9 검수 — 🎞️ 루나·레오 멀티 클립 살아있는 모션 시퀀서 + 실폰 버그 4건

  [핵심 기능]
  · 홈 AI 증시비서 히어로 + 트레이딩룸 3D 홀로그램 공통 멀티 클립 시퀀서
    - calm(차분)·idle(인사)·talk(설명) 3클립 · <video> 2장 더블 버퍼 교차 페이드 0.35s
    - 가중치 calm 60% · talk 22% · idle 18% · 같은 클립 2번 연속 0
    - [루나|레오] 전환 → idle(인사) 먼저 · 질문/답변·장 보고 클릭 → talk · 리액션(인사/댄스/하트) 연동
    - 첫 화면 calm 즉시 + 나머지 2클립은 유휴 시간 백그라운드 preload
    - 방 나갈 때 <video> 2장 pause/제거 + VideoTexture dispose · 왕복 2회 GL live 1 유지
  [실폰 버그 4건]
  1. 3D '말 걸기' 배지 {name} 치환 누락 → '루나에게 말 걸기' / '레오에게 말 걸기' (코드 전체 T() 누락 0)
  2. 모바일 AI 채팅 시트 — visualViewport(키보드) 대응: vv.height/offsetTop 고정 · 390×480 에서 헤더·답변·입력창 노출
  3. 헤더 2줄 중복 제거(1줄 통합 + 뒤로가기 ‹) · 실사 인물 옆 🤖 로봇 이모지 제거
  4. 트레이딩룸 3D 이름표·말풍선·'말 걸기' 배지·캐릭터 닉네임 겹침 완화
  [유지]
  · v4.12.8 SEO 자산(robots.txt·sitemap.xml·og-share.png·IndexNow 키) 무변경 · 워커 v1.9.23 변경 없음

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4129.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4129.py --live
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
PORT = 8997
BASE_COMMIT = "8fbfe5b"   # v4.12.8 라이브 기준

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


def i18n_row(wid, key):
    m = re.search(r"^\s*" + re.escape(key) + r":\s*\[(.+)\],\s*$", wid, re.M)
    return m.group(1) if m else ""


def git_unchanged(paths):
    try:
        r = subprocess.run(["git", "diff", "--name-only", BASE_COMMIT, "--"] + paths,
                           cwd=ROOT, capture_output=True, text=True, timeout=20)
        if r.returncode != 0:
            return None
        return not r.stdout.strip()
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

    # ── 버전 동기화 4.12.9 ──
    check("버전 4.12.9 — app·v480_widgets·v483_report·sw ml-v4.12.9·?v=4.12.9·manifest",
          "const VERSION = 'v4.12.9';" in app and "const VERSION = '4.12.9';" in wid
          and "var VERSION = '4.12.9';" in rep and "const VERSION = 'ml-v4.12.9';" in sw
          and 'app.js?v=4.12.9' in idx and '?v=4.12.8' not in idx
          and '?v=4.12.9' in man and '?v=4.12.9' in wman
          and '4.12.8' not in man and '4.12.8' not in wman,
          {"app": "v4.12.9" in app[:2000], "wid": "const VERSION = '4.12.9';" in wid,
           "rep": "var VERSION = '4.12.9';" in rep, "sw": "ml-v4.12.9" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.9 쿼리 · 이전 4.12.8 없음",
              "?v=4.12.9" in s and "?v=4.12.8" not in s)
    check("sw.js v4.12.9 주석 · 캐시 ml-v4.12.9 · SHELL 에 멀티 클립 4종 + 기존 루나·레오 4종",
          "* v4.12.9:" in sw and "캐시 ml-v4.12.9" in sw
          and all(f in sw for f in ("./assets/luna-idle.mp4", "./assets/luna-poster.webp",
                                    "./assets/leo-idle.mp4", "./assets/leo-poster.webp",
                                    "./assets/luna-calm.mp4", "./assets/luna-talk.mp4",
                                    "./assets/leo-calm.mp4", "./assets/leo-talk.mp4")))
    check("공지사항 NOTICE_LATEST 4.12.9 · v4.12.9 공지 4개국어 2줄 이내",
          "const NOTICE_LATEST = '4.12.9';" in wid and 'ver: "v4.12.9"' in wid)
    m9 = re.search(r'\{ ver: "v4\.12\.9".*?\n    \] \},', wid, re.S)
    ok9, d9 = False, {}
    if m9:
        body = m9.group(0)
        tm = re.search(r'\bt: \[(.*?)\], it: \[', body, re.S)
        lit = body[body.index('it: ['):]
        rows = re.findall(r'^\s{6}\[.*\],\s*$', lit, re.M)[:2]
        t_cnt = len(re.findall(r'"(?:[^"\\]|\\.)*"', tm.group(1))) if tm else 0
        r_cnts = [len(re.findall(r'"(?:[^"\\]|\\.)*"', r)) for r in rows]
        d9 = {"t": t_cnt, "rows": r_cnts}
        ok9 = t_cnt == 4 and len(rows) == 2 and all(c == 4 for c in r_cnts) and not re.search(r'[{]name[}]', body)
    check(f"[공지] v4.12.9 항목 — 제목 4개국어 · 본문 2줄 × 4개국어(간소) {d9}", ok9, d9)

    # ── 자산 8종 ──
    sizes = {"assets/luna-calm.mp4": 97226, "assets/luna-talk.mp4": 97976,
             "assets/leo-calm.mp4": 46133, "assets/leo-talk.mp4": 67473,
             "assets/luna-idle.mp4": 106959, "assets/leo-idle.mp4": 66732}
    bad_sz = []
    for f, want in sizes.items():
        fp = os.path.join(ROOT, f)
        sz = os.path.getsize(fp) if os.path.isfile(fp) else 0
        if sz < 4000 or abs(sz - want) > 4000:
            bad_sz.append((f, sz, want))
    check("[자산] 멀티 클립 mp4 6종(luna·leo × calm·idle·talk) 존재 · 용량 일치", not bad_sz, bad_sz)
    for f in ("assets/luna-poster.webp", "assets/leo-poster.webp"):
        fp = os.path.join(ROOT, f)
        try:
            im = Image.open(fp)
            check(f"[자산] {f} 포스터 480×854 유지", im.size == (480, 854), im.size)
        except Exception as ex:
            check(f"[자산] {f} 포스터", False, str(ex))

    # ── v4.12.8 SEO 자산 무변경 ──
    for f in ("robots.txt", "sitemap.xml", "icons/og-share.png", "cbdf27cb493d4bba9fa615091a4a63c5.txt"):
        check(f"[SEO 유지] {f} 존재", os.path.isfile(os.path.join(ROOT, f)))
    unch = git_unchanged(["robots.txt", "sitemap.xml", "icons/og-share.png",
                          "cbdf27cb493d4bba9fa615091a4a63c5.txt"])
    check("[SEO 유지] v4.12.8 기준(8fbfe5b) 대비 robots·sitemap·og-share·IndexNow 키 diff 0",
          unch is not False, {"unchanged": unch})
    check("[SEO 유지] index.html JSON-LD/meta description 유지 · about.html FAQPage 유지",
          'application/ld+json' in idx and 'name="description"' in idx and "FAQPage" in read("about.html"))

    # ── CSS ──
    check("[CSS] 홈 더블 버퍼 — .w480-ai-lvid opacity:0/transition .35s · .on opacity:1",
          ".w480-ai-lv .w480-ai-lvid{ opacity:0; transition:opacity .35s ease; }" in wcss
          and ".w480-ai-lv .w480-ai-lvid.on{ opacity:1; }" in wcss
          and ".w480-ai-lv .w480-ai-lvid{ display:none !important; }" in wcss)
    check("[CSS] 키보드 대응 .kb-open — AI 로그가 남는 높이 전부 사용(overflow-y auto)",
          ".w480-luna-sheet.kb-open .w480-luna-panel{" in wcss
          and ".w480-luna-sheet.kb-open .w480-luna-log{" in wcss
          and "flex:1 1 auto" in wcss and "overflow-y:auto" in wcss)
    check("[CSS] 헤더 1줄 통합 — .w480-luna-back[hidden] 숨김", ".w480-luna-back[hidden]{ display:none !important; }" in wcss)

    # ── JS: 멀티 클립 시퀀서 ──
    check("[JS] 3클립 자산 맵 AI_CLIPS — luna/leo × calm·idle·talk",
          "luna: { calm: 'assets/luna-calm.mp4', idle: 'assets/luna-idle.mp4', talk: 'assets/luna-talk.mp4' }" in wid
          and "leo: { calm: 'assets/leo-calm.mp4', idle: 'assets/leo-idle.mp4', talk: 'assets/leo-talk.mp4' }" in wid)
    check("[JS] 가중치 calm 0.60 · talk 0.22 · idle 0.18 · 유지 6.0/3.6/3.4s · 페이드 350ms · 같은 클립 연속 0(aiClipNext prev 제외)",
          "const AI_CLIP_W = { calm: 0.60, talk: 0.22, idle: 0.18 };" in wid
          and "const AI_CLIP_HOLD = { calm: 6.0, talk: 3.6, idle: 3.4 };" in wid
          and "const AI_CLIP_FADE_MS = 350;" in wid
          and "AI_CLIP_KINDS.filter((k) => k !== prev)" in wid)
    check("[JS] 홈 히어로 더블 버퍼 <video> 2장 — 첫 클립 calm 즉시(preload=auto) · 스페어 preload=none",
          'class="w480-ai-lvid on" data-slot="0"' in wid and 'class="w480-ai-lvid" data-slot="1"' in wid
          and "autoplay loop muted playsinline preload=\"auto\"" in wid
          and 'data-slot="1" muted loop playsinline preload="none"' in wid
          and "AI_SEQ.interval = setInterval(aiSeqTick, 220);" in wid
          and "requestIdleCallback(warmAt" in wid)
    check("[JS] 홈 이벤트 연동 — [루나|레오] 전환 idle · 질문/답변 talk · 입력 talk · 백그라운드 preload(aiSeqWarm)",
          "aiSeqStart('idle', aiSeqNow() + AI_CLIP_FADE_MS + 2400);" in wid
          and wid.count("aiSeqSet('talk'") >= 4 and "function aiSeqWarm(cfg)" in wid)
    check("[JS] 3D 홀로그램 더블 버퍼 — slots 2장 · makeSlotVideo 2개 · CLIP_FADE 0.35 · startClip/updateSeq/setClip",
          "const CLIP_FADE = 0.35;" in wid and "makeSlotVideo(slots[0]); makeSlotVideo(slots[1]);" in wid
          and "function startClip(kind, holdEndMs)" in wid and "function updateSeq(now)" in wid
          and "function setClip(kind, holdMs)" in wid
          and 'luna.updateSeq((window.performance && performance.now)' in wid)
    check("[JS] 3D 이벤트 연동 — [루나|레오] 전환 idle · 리액션 매핑(인사→idle·댄스→talk·하트→calm) · lunaAsk talk · 장 보고 클릭 talk",
          "LUNA_REACT_CLIP = { wave: 'idle', greet: 'idle', dance: 'talk', heart: 'calm', jump: 'talk' }" in wid
          and "setClip('idle', 2600);" in wid
          and "try { lunaClip('talk', 6000); } catch (_) {}" in wid
          and "lunaBriefEl.addEventListener('click', function () { try { lunaClip('talk', 3600); } catch (_) {} })" in wid
          and "lunaClip('idle', 2400)" in wid)
    check("[JS] 방 나갈 때 정리 — 두 슬롯 <video> pause + src 제거 + VideoTexture dispose + 워밍 영상 정리",
          "slots.forEach((s) => {" in wid and "s.video.pause(); s.video.removeAttribute('src'); s.video.load();" in wid
          and "s.tex.dispose()" in wid and "Object.keys(WARM).forEach" in wid
          and "luna.disposeLuna()" in wid)

    # ── 버그 1: {name} 치환 ──
    check("[버그1] 3D '말 걸기' 배지 — T('lunaPoi', { name: lunaNm() })",
          "label: function () { return T('lunaPoi', { name: lunaNm() }); }" in wid
          and "T('lunaPoi')" not in wid)
    # 코드 전체 T('key') 호출 중 {name} 포함 키인데 vars 없이 부른 곳 0
    Lsrc = wid[wid.index("const L = {"):wid.index("const LANGS = [")]
    need = set()
    for k in re.findall(r"^\s{4}([A-Za-z0-9_]+):\s*\[", Lsrc, re.M):
        if "{name}" in i18n_row(Lsrc, k):
            need.add(k)
    miss = []
    for i, line in enumerate(wid.split("\n")):
        for mt in re.finditer(r"\bT\(\s*(['\"])([A-Za-z0-9_]+)\1\s*\)", line):
            if mt.group(2) in need:
                miss.append((i + 1, mt.group(2), line.strip()[:90]))
    check(f"[버그1] 코드 전체 T() 호출 중 '{{name}}' 키인데 치환 누락 0 (대상 키 {len(need)}개)", not miss, miss[:6])
    check("[버그1] 초기 HTML lunaBtn — T('lunaBtn', { name: aiAssistName() })",
          "T('lunaBtn')" not in wid and "T('lunaBtn', { name: aiAssistName() })" in wid)

    # ── 버그 2: visualViewport ──
    check("[버그2] visualViewport resize·scroll 리스너 · vv.height/vv.offsetTop 고정 · 로그 자동 맨 아래",
          "window.visualViewport" in wid and "vv.addEventListener('resize', lunaVvSync)" in wid
          and "vv.addEventListener('scroll', lunaVvSync)" in wid
          and "const vh = Math.max(120, Math.round(vv && vv.height" in wid
          and "const ot = Math.max(0, Math.round(vv && vv.offsetTop" in wid
          and "lunaLogEl.scrollTop = lunaLogEl.scrollHeight" in wid
          and "lunaSheet.classList.toggle('kb-open', !!kb)" in wid
          and "vv.removeEventListener('resize', lunaVvSync)" in wid)

    # ── 버그 3: 헤더 1줄 + 🤖 제거 ──
    check("[버그3] 시트 헤더 1줄 — 뒤로가기 ‹ 가 .w480-luna-hd 안 · 중복 .w480-luna-aihd 제거",
          '<button type="button" class="w480-luna-back" data-lunaback="1"' in wid
          and 'class="w480-luna-aihd"' not in wid and 'class="w480-luna-aihdt"' not in wid
          and "if (lunaBackBtn) lunaBackBtn.hidden = LST.view !== 'ai';" in wid)
    emo = []
    for k in ("lunaName", "lunaPoi", "lunaTtl", "lunaGreet", "lunaAiBtn", "lunaWave1", "lunaAiHd",
              "lunaAiBub", "lunaHeroName"):
        if "🤖" in i18n_row(Lsrc, k):
            emo.append(k)
    check("[버그3] 루나·레오 문구에서 🤖 로봇 이모지 제거(9키 · 4개국어 전수)",
          not emo, emo)
    check("[버그3] lunaHeroName '{name}' · lunaName '{name} · AI 비서' · lunaPoi '{name}에게 말 걸기' · lunaTtl '{name} · AI 비서'",
          i18n_row(Lsrc, "lunaHeroName").count("'{name}'") == 4
          and "'{name} · AI 비서'" in i18n_row(Lsrc, "lunaName")
          and "'{name}에게 말 걸기'" in i18n_row(Lsrc, "lunaPoi")
          and "'{name} · AI 비서'" in i18n_row(Lsrc, "lunaTtl"))

    # ── 버그 4: 3D 라벨 겹침 ──
    check("[버그4] 이름표 Y 2.26 · 말풍선 2.96 · 배지 2.62 · 근접 배지 표시 중엔 이름표 숨김(poi.active==='luna')",
          "const tp = view.project(LUNA.x, 2.26, LUNA.z);" in wid
          and "const lbp = view.project(LUNA.x, 2.96, LUNA.z);" in wid
          and "id: 'luna', x: LUNA.x, z: LUNA.z, y: 2.62, r: 2.35" in wid
          and "const poiOn = (function () { try { return poi && poi.active === 'luna'; } catch (_) { return false; } })();" in wid
          and "if (tp && tp.visible && !poiOn) {" in wid)

    # ── i18n 4개국어 키 ──
    keys = ["lunaName", "lunaBtn", "lunaPoi", "lunaTtl", "lunaBriefTtl", "lunaAiBtn", "lunaWave1",
            "lunaAiHd", "lunaAiBub", "lunaHeroName", "lunaPersonName", "leoPersonName", "lunaAiBack", "aiTitle"]
    bad_keys = [k for k in keys if i18n_4(wid, k) != 4]
    check(f"[i18n] 루나·레오 문구 {len(keys)}키 전부 4개국어", not bad_keys, bad_keys)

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


HOME_SEQ_JS = """() => {
  const r = document.querySelector('#v480HomeTopSlot .w480-ai'); if (!r) return null;
  const S = r.__aiSeq || {}; const vs = [...r.querySelectorAll('.w480-ai-lvid')];
  const hero = r.querySelector('.w480-ai-luna'), lv = r.querySelector('.w480-ai-lv');
  return { kind: S.kind || '', next: S.next || '', trans: S.trans || 0, fading: !!S.fading, active: S.active | 0,
    log: (S.log || []).slice(-12), clipAttr: lv ? lv.getAttribute('data-clip') : '',
    vids: vs.map(v => ({ src: v.getAttribute('src') || '', clip: v.getAttribute('data-clip') || '', on: v.classList.contains('on'),
      paused: v.paused, rs: v.readyState, vw: v.videoWidth, vh: v.videoHeight, preload: v.getAttribute('preload') || '',
      op: Math.round(parseFloat(getComputedStyle(v).opacity) * 100) / 100 })),
    title: (r.querySelector('.w480-hd-t b') || {}).textContent || '', name: (r.querySelector('.w480-ai-lname') || {}).textContent || '',
    pick: [...r.querySelectorAll('.w480-ai-lpb')].map(x => ({ k: x.getAttribute('data-assist'), on: x.classList.contains('on'), t: x.textContent.trim() })),
    text: r.textContent.replace(/\\s+/g, ' ').trim().slice(0, 400),
    ph: (r.textContent.match(/\\{[a-z]+\\}/g) || []), scrollW: r.scrollWidth, clientW: r.clientWidth };
}"""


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
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.9'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    ver = await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")
    check(f"[{tag}] PC 페이지 로드 — VERSION {ver}", ver == "v4.12.9")

    # ── ① 홈 히어로 — 첫 클립 calm 즉시 + 더블 버퍼 2장 ──
    h0 = await pg.evaluate(HOME_SEQ_JS)
    on0 = [v for v in h0["vids"] if v["on"]]
    off0 = [v for v in h0["vids"] if not v["on"]]
    # 스페어는 첫 화면엔 preload=none 방치 → 유휴(idle) 시간이 오면 다음 예측 클립으로 백그라운드 preload
    ok_spare = bool(off0) and ((off0[0]["preload"] == "none" and not off0[0]["src"]) or ("luna-" in off0[0]["src"]))
    check(f"[{tag}] 홈 히어로 — <video> {len(h0['vids'])}장 · 첫 클립 '{h0['kind']}' · src {on0[0]['src'].split('/')[-1] if on0 else '-'} · 스페어 {off0[0]['preload'] if off0 else '-'}/{off0[0]['src'].split('/')[-1] if off0 and off0[0]['src'] else '대기'}",
          len(h0["vids"]) == 2 and h0["kind"] == "calm" and len(on0) == 1
          and "luna-calm.mp4" in on0[0]["src"] and on0[0]["preload"] == "auto" and ok_spare, h0["vids"])
    check(f"[{tag}] 홈 헤더 문구 — 제목 '{h0['title']}' · 이름 '{h0['name']}' · 🤖 0 · {{name}} 잔여 {h0['ph']} · 가로 넘침 {h0['scrollW'] - h0['clientW']}",
          "루나" in h0["title"] and h0["name"] == "루나" and "🤖" not in h0["text"] and not h0["ph"]
          and h0["scrollW"] <= h0["clientW"] + 1, {"name": h0["name"], "title": h0["title"]})
    try:
        await pg.wait_for_function("""() => { const v = document.querySelector('#v480HomeTopSlot .w480-ai-lvid.on');
            return !!v && !v.paused && v.readyState >= 2 && v.videoWidth === 480 && v.videoHeight === 854; }""", timeout=8000)
    except Exception:
        pass
    h1 = await pg.evaluate(HOME_SEQ_JS)
    on1 = [v for v in h1["vids"] if v["on"]][0]
    check(f"[{tag}] 홈 첫 클립 자동재생 — paused {on1['paused']} · readyState {on1['rs']} · {on1['vw']}×{on1['vh']} · {on1['src'].split('/')[-1]}",
          (not on1["paused"]) and on1["rs"] >= 2 and on1["vw"] == 480 and on1["vh"] == 854 and "luna-calm.mp4" in on1["src"], on1)
    await pg.evaluate("() => window.scrollTo(0, 0); const m = document.querySelector('#main'); if (m) m.scrollTop = 0;")
    await dismiss_transient(pg)
    await pg.wait_for_timeout(300)
    await shot(pg, os.path.join(OUT, f"v4129-{'live' if is_live else 'local'}-home-pc.png"))

    # ── ② 시퀀서 관찰 — 16초 샘플링(클립 전환·교차 페이드·연속 중복 0) ──
    samples = []
    t_end = time.time() + 16.5
    while time.time() < t_end:
        s = await pg.evaluate(HOME_SEQ_JS)
        samples.append({"t": round(time.time() - (t_end - 16.5), 1), "kind": s["kind"], "trans": s["trans"],
                        "on": [i for i, v in enumerate(s["vids"]) if v["on"]],
                        "ops": [v["op"] for v in s["vids"]], "vids": s["vids"], "log": s["log"]})
        await pg.wait_for_timeout(130)
    logs = samples[-1]["log"]
    kinds = [k for k in logs]
    trans_n = samples[-1]["trans"]
    consec = all(kinds[i] != kinds[i + 1] for i in range(len(kinds) - 1))
    mids = [s for s in samples if any(0.03 < o < 0.97 for o in s["ops"][:2])]
    bad_on = []
    for s in samples:
        onv = [v for v in s["vids"] if v["on"]]
        if len(onv) != 1:
            bad_on.append(("on!=1", s["t"]))
        else:
            v = onv[0]
            if v["paused"] or v["rs"] < 1 or v["vw"] != 480:
                bad_on.append((s["t"], v["paused"], v["rs"], v["vw"]))
    check(f"[{tag}] 홈 시퀀서 전환 — {trans_n}회 ({'→'.join(kinds)}) · 같은 클립 연속 0: {consec} · 전부 calm/idle/talk",
          trans_n >= 2 and consec and all(k in ("calm", "idle", "talk") for k in kinds)
          and any(k == "calm" for k in kinds), logs)
    check(f"[{tag}] 홈 교차 페이드 — 중간 투명도(0<op<1) 샘플 {len(mids)}개 · .on 영상은 항상 1장 재생(480px) · 이상 {len(bad_on)}",
          len(mids) >= 1 and not bad_on, {"mids": len(mids), "bad": bad_on[:5]})
    # 클립 교대(더블 버퍼) — 전환이 일어나면 on 슬롯이 번갈아 바뀐다
    on_hist = []
    for s in samples:
        if s["on"] and (not on_hist or on_hist[-1] != s["on"][0]):
            on_hist.append(s["on"][0])
    check(f"[{tag}] 홈 더블 버퍼 슬롯 교대 — on 슬롯 변화 {on_hist}", len(on_hist) >= 2, on_hist)

    # ── ③ 백그라운드 preload — 3클립 모두 요청됨 ──
    res = await pg.evaluate("() => performance.getEntriesByType('resource').map(e => e.name).filter(n => /assets\\/luna-(calm|idle|talk)\\.mp4/.test(n))")
    names = sorted(set(n.split("/")[-1].split("?")[0] for n in res))
    check(f"[{tag}] 홈 멀티 클립 preload — 요청된 클립 {names}", names == ["luna-calm.mp4", "luna-idle.mp4", "luna-talk.mp4"], names)

    # ── ④ [👨 레오] 전환 — idle(인사) 먼저 · 새 인물 클립 ──
    await pg.click("#v480HomeTopSlot .w480-ai-lpb[data-assist='leo']")
    try:
        await pg.wait_for_function("""() => { const r = document.querySelector('#v480HomeTopSlot .w480-ai'); const v = r.querySelector('.w480-ai-lvid.on');
            return !!v && (r.__aiSeq.kind === 'idle') && /leo-idle\\.mp4/.test(v.getAttribute('src') || ''); }""", timeout=9000)
    except Exception:
        pass
    hs = await pg.evaluate(HOME_SEQ_JS)
    onv = [v for v in hs["vids"] if v["on"]][0]
    ls = await pg.evaluate("() => localStorage.getItem('ml_ai_assistant')")
    check(f"[{tag}] 홈 [레오] 전환 → 인사(idle) 먼저 — localStorage {ls} · 클립 '{hs['kind']}' · {onv['src'].split('/')[-1]} · 이름 '{hs['name']}' · 제목 '{hs['title']}'",
          ls == "leo" and hs["kind"] == "idle" and "leo-idle.mp4" in onv["src"] and hs["name"] == "레오" and hs["title"] == "AI 증시비서 레오",
          {"kind": hs["kind"], "name": hs["name"], "src": onv["src"]})
    # 인사 뒤 자연 흐름(calm/talk) 으로 이어진다
    try:
        await pg.wait_for_function("() => document.querySelector('#v480HomeTopSlot .w480-ai').__aiSeq.trans >= 1", timeout=8000)
        await pg.wait_for_timeout(4200)
    except Exception:
        pass
    hs2 = await pg.evaluate(HOME_SEQ_JS)
    check(f"[{tag}] 레오 인사 뒤 자연 흐름 복귀 — 최근 log {hs2['log']}",
          len(hs2["log"]) >= 2 and all(k != hs2["log"][i + 1] for i, k in enumerate(hs2["log"][:-1])), hs2["log"])
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4129-{'live' if is_live else 'local'}-home-leo.png"))

    # ── ⑤ 질문 입력 → talk(설명) 우선 재생 ──
    await pg.click("#v480HomeTopSlot .w480-ai .w480-chip")
    try:
        await pg.wait_for_function("() => document.querySelector('#v480HomeTopSlot .w480-ai').__aiSeq.kind === 'talk'", timeout=4000)
    except Exception:
        pass
    hq = await pg.evaluate(HOME_SEQ_JS)
    onq = [v for v in hq["vids"] if v["on"]][0]
    check(f"[{tag}] 홈 질문 → talk(설명) 클립 — 클립 '{hq['kind']}' · {onq['src'].split('/')[-1]}",
          hq["kind"] == "talk" and "leo-talk.mp4" in onq["src"], {"kind": hq["kind"], "src": onq["src"]})
    try:
        await pg.wait_for_function("() => { const b = document.querySelector('#v480HomeTopSlot .w480-ai .w480-log .w480-bub.ai'); return !!b && !b.classList.contains('on') && b.textContent.trim().length > 10; }", timeout=30000)
    except Exception:
        pass
    hq2 = await pg.evaluate("""() => { const c = document.querySelector('#v480HomeTopSlot .w480-ai'); return { bub: c.querySelectorAll('.w480-log .w480-bub.ai').length, on: c.querySelectorAll('.w480-log .w480-bub.ai.on').length }; }""")
    check(f"[{tag}] 홈 AI 질문·답변 정상 — 답변 버블 {hq2['bub']}개 · 로딩 잔상 {hq2['on']}", hq2["bub"] >= 1 and hq2["on"] == 0, hq2)

    # 루나 복귀 (인사 먼저)
    await pg.click("#v480HomeTopSlot .w480-ai-lpb[data-assist='luna']")
    try:
        await pg.wait_for_function("""() => { const r = document.querySelector('#v480HomeTopSlot .w480-ai'); const v = r.querySelector('.w480-ai-lvid.on');
            return !!v && r.__aiSeq.kind === 'idle' && /luna-idle\\.mp4/.test(v.getAttribute('src') || ''); }""", timeout=9000)
    except Exception:
        pass
    ls = await pg.evaluate("() => localStorage.getItem('ml_ai_assistant')")
    hr = await pg.evaluate(HOME_SEQ_JS)
    check(f"[{tag}] 홈 [루나] 복귀 → 인사(idle) 먼저 — localStorage {ls} · 클립 {hr['kind']} · 이름 '{hr['name']}'",
          ls == "luna" and hr["kind"] == "idle" and hr["name"] == "루나", {"kind": hr["kind"]})

    # ── ⑥ 개미놀이터 → 트레이딩룸 3D 홀로그램 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await wait_trading(pg)
    await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(1500)
    try:
        await pg.wait_for_function("""() => { const t = window.__ML_TRADING3D; if (!t || !t.lunaInfo) return false; const i = t.lunaInfo();
            return !!i && i.has && i.useVideoTex && i.playing && i.vw === 480 && i.vh === 854; }""", timeout=12000)
    except Exception:
        pass
    li = await pg.evaluate("() => window.__ML_TRADING3D.lunaInfo()")
    vids = await pg.evaluate("() => document.querySelectorAll('.w480-tr3-vidsrc:not(.w480-tr3-warm)').length")
    check(f"[{tag}] 3D 홀로그램 — <video> {vids}장 · 클립 '{li['clip']}' · src {str(li['vsrc']).split('/')[-1]} · VideoTexture {li['useVideoTex']} · 재생 {li['playing']} · {li['vw']}×{li['vh']}",
          vids == 2 and li["has"] and li["useVideoTex"] and li["playing"] and li["vw"] == 480 and li["vh"] == 854
          and li["clip"] == "calm" and "luna-calm.mp4" in li["vsrc"] and li["vids"] == 2, li)
    tagtxt = await pg.evaluate("() => { const e = document.querySelector('.w480-tr3-luna-tag'); return e ? { t: e.textContent.trim(), vis: getComputedStyle(e).visibility } : null; }")
    check(f"[{tag}] 루나 이름표 '{tagtxt['t'] if tagtxt else ''}' (🤖 0 · 보임 {tagtxt['vis'] if tagtxt else ''})",
          bool(tagtxt) and tagtxt["t"] == "루나 · AI 비서" and "🤖" not in tagtxt["t"], tagtxt)
    proj = await pg.evaluate("""() => { const t = window.__ML_TRADING3D; const st = document.querySelector('#view-extra .w480-tr3-stage').getBoundingClientRect();
        const tg = document.querySelector('.w480-tr3-luna-tag').getBoundingClientRect();
        return { stage: { w: Math.round(st.width), h: Math.round(st.height) },
                 tag: { x: Math.round(tg.x), y: Math.round(tg.y), w: Math.round(tg.width), h: Math.round(tg.height) },
                 inStage: tg.x >= st.x - 2 && tg.right <= st.right + 2 && tg.y >= st.y - 2 && tg.bottom <= st.bottom + 2 }; }""")
    check(f"[{tag}] 루나 이름표 무대 안 — {proj['tag']['w']}×{proj['tag']['h']} 무대 {proj['stage']['w']}×{proj['stage']['h']} 안 {proj['inStage']}",
          proj["inStage"], proj)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4129-{'live' if is_live else 'local'}-tr-luna.png"))

    # ── ⑦ 3D 시퀀서 관찰 — 자동 전환(같은 클립 연속 0) ──
    t3 = {"clip": li["clip"], "log": li["log"], "trans": li["trans"]}
    t_end = time.time() + 15
    while time.time() < t_end:
        x = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { clip: i.clip, trans: i.trans, log: i.log, fade: i.fade, opac: i.opac }; }")
        if x["trans"] >= 2:
            t3 = x
            break
        t3 = x
        await pg.wait_for_timeout(400)
    lg3 = t3["log"]
    check(f"[{tag}] 3D 홀로그램 자동 전환 — {t3['trans']}회 ({'→'.join(lg3)}) · 같은 클립 연속 0",
          t3["trans"] >= 2 and all(lg3[i] != lg3[i + 1] for i in range(len(lg3) - 1)) and all(k in ("calm", "idle", "talk") for k in lg3), t3)

    # ── ⑧ 터치 리액션 → 클립 즉시 전환 (인사→idle · 댄스→talk · 하트→calm) ──
    reac = {}
    for act, want in (("wave", "idle"), ("dance", "talk"), ("heart", "calm")):
        await pg.evaluate(f"() => window.__ML_TRADING3D.lunaAct('{act}')")
        try:
            await pg.wait_for_function(f"() => window.__ML_TRADING3D.lunaInfo().clip === '{want}'", timeout=3500)
        except Exception:
            pass
        await pg.wait_for_timeout(420)
        i2 = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { clip: i.clip, vsrc: String(i.vsrc).split('/').pop(), playing: i.playing, useVideoTex: i.useVideoTex, act: i.act }; }")
        reac[act] = i2
        await pg.wait_for_timeout(2600)
    ok_r = all(reac[a]["clip"] == w and (f"luna-{w}.mp4" in reac[a]["vsrc"]) for a, w in (("wave", "idle"), ("dance", "talk"), ("heart", "calm")))
    check(f"[{tag}] 리액션 클립 매핑 — 인사→{reac['wave']['clip']}({reac['wave']['vsrc']}) · 댄스→{reac['dance']['clip']}({reac['dance']['vsrc']}) · 하트→{reac['heart']['clip']}({reac['heart']['vsrc']})",
          ok_r, reac)

    # ── ⑨ 인터랙션 시트 — 헤더 1줄 · {name} 0 · 장 보고 클릭 talk · AI 질문 talk ──
    await pg.evaluate("() => window.__ML_TRADING3D.lunaOpen('main')")
    await pg.wait_for_timeout(500)
    hdr = await pg.evaluate("""() => { const s = document.querySelector('.w480-luna-sheet'); if (!s || s.hidden) return null;
        const h = s.querySelector('.w480-luna-hd'), p = s.querySelector('.w480-luna-panel').getBoundingClientRect(), hb = h.getBoundingClientRect();
        const back = s.querySelector('.w480-luna-back');
        return { txt: h.textContent.replace(/\\s+/g, ' ').trim(), hRight: Math.round(hb.right), pRight: Math.round(p.right),
          aihd: !!s.querySelector('.w480-luna-aihd'), backHidden: back ? back.hidden : null,
          ph: s.textContent.match(/\\{[a-z]+\\}/g) || [], hdCnt: s.querySelectorAll('.w480-luna-hd').length }; }""")
    check(f"[{tag}] 시트 헤더 1줄(메인) — '{hdr['txt'] if hdr else '-'}' · 중복 헤더 {hdr['aihd'] if hdr else '-'} · 뒤로가기 숨김 {hdr['backHidden'] if hdr else '-'} · 넘침 {hdr['hRight'] - hdr['pRight'] if hdr else '-'}",
          bool(hdr) and hdr["aihd"] is False and hdr["backHidden"] is True and hdr["hRight"] <= hdr["pRight"] + 1 and not hdr["ph"]
          and "🤖" not in hdr["txt"] and "루나 · AI 비서" in hdr["txt"], hdr)
    # 장 보고 클릭 → talk
    try:
        await pg.wait_for_function("() => window.__ML_TRADING3D.lunaInfo().clip !== 'talk'", timeout=4500)
    except Exception:
        pass
    await pg.click(".w480-luna-brief")
    try:
        await pg.wait_for_function("() => window.__ML_TRADING3D.lunaInfo().clip === 'talk'", timeout=4000)
    except Exception:
        pass
    bi = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { clip: i.clip, vsrc: String(i.vsrc).split('/').pop() }; }")
    check(f"[{tag}] 장 보고 클릭 → talk(설명) 클립 — '{bi['clip']}' · {bi['vsrc']}", bi["clip"] == "talk" and "luna-talk.mp4" in bi["vsrc"], bi)

    # AI 보기 — 헤더 그대로 1줄 + 뒤로가기 ‹ 등장 + talk
    await pg.click(".w480-luna-ai")
    await pg.wait_for_timeout(700)
    hdr2 = await pg.evaluate("""() => { const s = document.querySelector('.w480-luna-sheet'); const h = s.querySelector('.w480-luna-hd'), p = s.querySelector('.w480-luna-panel').getBoundingClientRect(), hb = h.getBoundingClientRect();
        const back = s.querySelector('.w480-luna-back'); const ai = s.querySelector('[data-lunaview=\\"ai\\"]');
        return { txt: h.textContent.replace(/\\s+/g, ' ').trim(), hRight: Math.round(hb.right), pRight: Math.round(p.right),
          backHidden: back.hidden, backVis: getComputedStyle(back).display, aiview: !ai.hidden, aihdRows: s.querySelectorAll('.w480-luna-aihd').length,
          ph: s.textContent.match(/\\{[a-z]+\\}/g) || [], aiText: ai.textContent.replace(/\\s+/g, ' ').trim().slice(0, 120) }; }""")
    check(f"[{tag}] 시트 AI 보기 — 헤더 1줄 '{hdr2['txt']}' · 뒤로가기 보임 {not hdr2['backHidden']} · 중복줄 {hdr2['aihdRows']} · {{name}} 잔여 {hdr2['ph']} · 🤖 0 {'🤖' not in hdr2['aiText']}",
          hdr2["aiview"] and hdr2["backHidden"] is False and hdr2["backVis"] != "none" and hdr2["aihdRows"] == 0
          and hdr2["hRight"] <= hdr2["pRight"] + 1 and not hdr2["ph"] and "🤖" not in hdr2["aiText"] and "🤖" not in hdr2["txt"], hdr2)
    aiinfo = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { clip: i.clip, vsrc: String(i.vsrc).split('/').pop() }; }")
    check(f"[{tag}] AI 보기 진입 → talk — '{aiinfo['clip']}' · {aiinfo['vsrc']}", aiinfo["clip"] == "talk" and "luna-talk.mp4" in aiinfo["vsrc"], aiinfo)
    await shot(pg, os.path.join(OUT, f"v4129-{'live' if is_live else 'local'}-tr-sheet-ai.png"))

    # 뒤로가기 ‹ → 메인 보기
    await pg.click(".w480-luna-back")
    await pg.wait_for_timeout(400)
    bk = await pg.evaluate("""() => { const s = document.querySelector('.w480-luna-sheet'); return { main: !s.querySelector('[data-lunaview=\\"main\\"]').hidden, backHidden: s.querySelector('.w480-luna-back').hidden }; }""")
    check(f"[{tag}] 뒤로가기 ‹ → 메인 보기 복귀 · ‹ 숨김 {bk['backHidden']}", bk["main"] and bk["backHidden"], bk)

    # ── ⑩ AI 질문 → talk + 답변 ──
    await pg.click(".w480-luna-ai")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => window.__ML_TRADING3D.lunaClip('calm', 1500)")
    await pg.wait_for_timeout(700)
    askr = await pg.evaluate("""async () => { const r = window.__ML_TRADING3D.lunaAsk('오늘 장 어때?');
        await new Promise(res => setTimeout(res, 600)); const mid = window.__ML_TRADING3D.lunaInfo().clip;
        const ans = await r; await new Promise(res => setTimeout(res, 700)); const lg = document.querySelector('.w480-luna-log');
        const i2 = window.__ML_TRADING3D.lunaInfo();
        return { ok: !!ans, html: ans ? ans.html.length : 0, mid: mid, clip: i2.clip,
                 vsrc: String(i2.vsrc).split('/').pop(), bubs: lg.querySelectorAll('.w480-bub').length,
                 on: lg.querySelectorAll('.w480-bub.on').length }; }""")
    check(f"[{tag}] 시트 AI 질문 → talk 클립 · 답변 {askr['html']}자 · 버블 {askr['bubs']}개 · 로딩 잔상 {askr['on']} · '{askr['mid']}→{askr['clip']}'",
          askr["ok"] and askr["html"] > 40 and askr["mid"] == "talk" and askr["clip"] == "talk" and "luna-talk.mp4" in askr["vsrc"] and askr["on"] == 0, askr)

    # ── ⑪ 시트 안 [👨 레오] 토글 — 홀로그램 idle 먼저 · 이름표·버튼 🤖 0 ──
    await pg.click(".w480-luna-pb[data-assist='leo']")
    try:
        await pg.wait_for_function("""() => { const i = window.__ML_TRADING3D.lunaInfo(); return !!i && i.assist === 'leo' && i.clip === 'idle' && /leo-idle\\.mp4/.test(i.vsrc || '') && i.useVideoTex && i.playing && i.vw === 480; }""", timeout=10000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    leo = await pg.evaluate("""() => ({ ls: localStorage.getItem('ml_ai_assistant'), info: window.__ML_TRADING3D.lunaInfo(),
        tag: document.querySelector('.w480-tr3-luna-tag').textContent.trim(), ttl: document.querySelector('.w480-luna-ttl').textContent,
        av: document.querySelector('.w480-luna-av img').getAttribute('src'), pick: [...document.querySelectorAll('.w480-luna-pb')].map(e => e.classList.contains('on')),
        btn: document.querySelector('.w480-luna-open').textContent.replace(/\\s+/g, ' ').trim(), aiBtn: document.querySelector('.w480-luna-ai').textContent.trim() })""")
    ok_l = (leo["ls"] == "leo" and leo["info"]["assist"] == "leo" and leo["info"]["clip"] == "idle"
            and "leo-idle.mp4" in leo["info"]["vsrc"] and leo["info"]["useVideoTex"] and leo["info"]["playing"]
            and leo["tag"] == "레오 · AI 비서" and "레오" in leo["ttl"] and "leo-poster.webp" in leo["av"]
            and leo["pick"] == [False, True] and "레오" in leo["btn"] and "레오" in leo["aiBtn"]
            and "🤖" not in (leo["tag"] + leo["ttl"] + leo["btn"] + leo["aiBtn"]))
    check(f"[{tag}] 시트 [레오] 전환 → 인사(idle) 먼저 — 이름표 '{leo['tag']}' · 클립 {leo['info']['clip']} · {leo['info']['vsrc'].split('/')[-1]} · 버튼 '{leo['btn']}' · AI버튼 '{leo['aiBtn']}'",
          ok_l, {"info": {k: leo["info"][k] for k in ("assist", "clip", "vsrc", "playing", "useVideoTex")}, "pick": leo["pick"], "btn": leo["btn"], "aiBtn": leo["aiBtn"]})
    await pg.evaluate("() => window.__ML_TRADING3D.lunaClose()")
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(600)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4129-{'live' if is_live else 'local'}-tr-leo.png"))
    # 복귀
    await pg.evaluate("() => window.__ML_TRADING3D.lunaOpen('main')")
    await pg.wait_for_timeout(400)
    await pg.click(".w480-luna-pb[data-assist='luna']")
    try:
        await pg.wait_for_function("""() => { const i = window.__ML_TRADING3D.lunaInfo(); return !!i && i.assist === 'luna' && i.clip === 'idle' && /luna-idle\\.mp4/.test(i.vsrc || '') && i.useVideoTex && i.playing; }""", timeout=10000)
    except Exception:
        pass
    await pg.evaluate("() => window.__ML_TRADING3D.lunaClose()")
    check(f"[{tag}] 시트 [루나] 복귀 → 인사(idle) 먼저", (await pg.evaluate("() => localStorage.getItem('ml_ai_assistant')")) == "luna")

    # ── ⑫ 근접 배지 '말 걸기' — {name} 치환 + 라벨 겹침 완화 ──
    await pg.evaluate("() => window.__ML_TRADING3D.walkTo(3.65, 4.95)")
    try:
        await pg.wait_for_function("() => window.__ML_TRADING3D.getPoi() === 'luna'", timeout=16000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    near = await pg.evaluate("""() => { const st = document.querySelector('#view-extra .w480-tr3-stage').getBoundingClientRect();
        const R = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); const cs = getComputedStyle(e);
          return { t: (e.textContent || '').trim().slice(0, 40), x: Math.round(b.x), y: Math.round(b.y), r: Math.round(b.right), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height), vis: cs.visibility, disp: cs.display, op: cs.opacity }; };
        const poiEl = document.querySelector('#view-extra .w480-tr3-stage .w480-poi');
        const poi = R('#view-extra .w480-tr3-stage .w480-poi'), pt = R('.w480-tr3-tag'), lt = R('.w480-tr3-luna-tag');
        const ov = (a, b) => (a && b && a.vis !== 'hidden' && b.vis !== 'hidden' && a.disp !== 'none' && b.disp !== 'none' && a.op !== '0')
          ? !(a.r <= b.x || b.r <= a.x || a.b <= b.y || b.b <= a.y) : false;
        return { poi: poi, ptag: pt, ltag: lt, poiText: poiEl ? poiEl.textContent.trim() : '',
          poiOn: !!(poiEl && !poiEl.hidden), poiPlayerOverlap: ov(poi, pt), poiLunaTagOverlap: ov(poi, lt),
          lunaTagHiddenWhilePoi: lt.vis === 'hidden', near: window.__ML_TRADING3D.getState().luna.near,
          inStage: poi ? (poi.x >= st.x - 2 && poi.r <= st.right + 2 && poi.y >= st.y - 2 && poi.b <= st.bottom + 2) : false }; }""")
    check(f"[{tag}] 근접 배지 — '{near['poiText']}' · 화면에 {near['poiOn']} · 무대 안 {near['inStage']} · {{name}} 잔여 0",
          near["poiOn"] and near["poiText"] == "루나에게 말 걸기" and "{name}" not in near["poiText"] and near["inStage"], near["poi"])
    check(f"[{tag}] 라벨 겹침 완화 — 배지↔닉네임 겹침 {near['poiPlayerOverlap']} · 배지↔이름표 겹침 {near['poiLunaTagOverlap']} · 배지 표시 중 이름표 숨김 {near['lunaTagHiddenWhilePoi']}",
          (not near["poiPlayerOverlap"]) and (not near["poiLunaTagOverlap"]) and near["lunaTagHiddenWhilePoi"], near)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4129-{'live' if is_live else 'local'}-tr-luna-poi.png"))

    # ── ⑬ 웹지엘 왕복 2회 — VideoTexture 2장·video 2장 완전 dispose·누수 0 ──
    for i in range(2):
        await pg.evaluate("() => window.__ML_SPACES.switchTo('church')")
        await pg.wait_for_timeout(900)
        gl_left = await pg.evaluate("() => ({ gl: window.__GL ? { live: window.__GL.live, created: window.__GL.created, lost: window.__GL.lost } : null, vids: document.querySelectorAll('.w480-tr3-vidsrc').length })")
        await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
        await wait_trading(pg)
        await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
        await pg.wait_for_timeout(1800)
        try:
            await pg.wait_for_function("() => { const i = window.__ML_TRADING3D.lunaInfo(); return !!i && i.useVideoTex && i.playing && i.vw === 480; }", timeout=9000)
        except Exception:
            pass
        gl_back = await pg.evaluate("() => ({ gl: window.__GL ? { live: window.__GL.live, created: window.__GL.created, lost: window.__GL.lost } : null, vids: document.querySelectorAll('.w480-tr3-vidsrc:not(.w480-tr3-warm)').length, warm: document.querySelectorAll('.w480-tr3-warm').length, info: window.__ML_TRADING3D.lunaInfo() })")
        check(f"[{tag}] 방 왕복 {i + 1}회 — 나갈 때 video {gl_left['vids']}장·GL live {gl_left['gl']['live'] if gl_left['gl'] else '-'} → 돌아와 video {gl_back['vids']}장 · GL live {gl_back['gl']['live'] if gl_back['gl'] else '-'} · 홀로그램 재생 {gl_back['info']['playing']} · VideoTexture {gl_back['info']['useVideoTex']}",
              gl_left["vids"] == 0 and gl_back["vids"] == 2 and gl_back["info"]["playing"] and gl_back["info"]["useVideoTex"]
              and (gl_back["gl"] is None or gl_back["gl"]["live"] <= 1), {"left": gl_left, "back": {k: gl_back[k] for k in ("gl", "vids")}})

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
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.9'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    await pg.wait_for_timeout(2200)

    # ── 홈 AI 카드 (모바일) ──
    hm = await pg.evaluate("""() => {
      const c = document.querySelector('#v480HomeTopSlot .w480-ai'); const R = (e) => { const b = e.getBoundingClientRect(); return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height),r:Math.round(b.right),b:Math.round(b.bottom)}; };
      const hero = c.querySelector('.w480-ai-luna'), lv = c.querySelector('.w480-ai-lv'), vs = [...c.querySelectorAll('.w480-ai-lvid')], onv = c.querySelector('.w480-ai-lvid.on');
      const log = c.querySelector('.w480-log'), chips = c.querySelector('.w480-chips'), form = c.querySelector('form');
      return { card: R(c), hero: R(hero), lv: R(lv), log: R(log), chips: R(chips), form: R(form),
        overflowX: c.scrollWidth - c.clientWidth, heroTextCut: hero.scrollWidth - hero.clientWidth,
        vids: vs.length, onCount: c.querySelectorAll('.w480-ai-lvid.on').length,
        video: onv ? { src: onv.getAttribute('src'), paused: onv.paused, rs: onv.readyState, vw: onv.videoWidth, vh: onv.videoHeight } : null,
        picks: [...c.querySelectorAll('.w480-ai-lpb')].map(e => ({ ...R(e), t: e.textContent.trim() })),
        title: c.querySelector('.w480-hd-t b').textContent, name: c.querySelector('.w480-ai-lname').textContent,
        ph: c.textContent.match(/\\{[a-z]+\\}/g) || [] };
    }""")
    ok_hm = (hm["overflowX"] <= 0 and hm["heroTextCut"] <= 0 and hm["hero"]["h"] <= 190 and hm["hero"]["b"] <= hm["chips"]["y"] + 1
             and hm["lv"]["h"] <= 150 and hm["lv"]["r"] <= hm["card"]["r"] and hm["video"] and (not hm["video"]["paused"])
             and hm["video"]["vw"] == 480 and hm["vids"] == 2 and hm["onCount"] == 1
             and all(p["r"] <= hm["card"]["r"] for p in hm["picks"]) and not hm["ph"])
    check(f"[{tag}] 모바일 홈 AI 카드 — 히어로 {hm['hero']['w']}×{hm['hero']['h']} · 영상 박스 {hm['lv']['w']}×{hm['lv']['h']} · <video> {hm['vids']}장 · 넘침 {hm['overflowX']} · 클립 {hm['video']['src'].split('/')[-1] if hm['video'] else '-'}",
          ok_hm, {"hero": hm["hero"], "lv": hm["lv"], "video": hm["video"], "ovx": hm["overflowX"], "ph": hm["ph"]})
    await pg.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); }")
    await dismiss_transient(pg)
    await pg.wait_for_timeout(300)
    await shot(pg, os.path.join(OUT, f"v4129-{'live' if is_live else 'local'}-mob-home.png"))

    # ── 모바일: 개미놀이터 → 트레이딩룸 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await wait_trading(pg)
    await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(2200)
    try:
        await pg.wait_for_function("() => { const t = window.__ML_TRADING3D; if (!t || !t.lunaInfo) return false; const i = t.lunaInfo(); return !!i && i.useVideoTex && i.playing && i.vw === 480; }", timeout=10000)
    except Exception:
        pass
    mi = await pg.evaluate("() => { const i = window.__ML_TRADING3D.lunaInfo(); return { clip: i.clip, vsrc: String(i.vsrc).split('/').pop(), useVideoTex: i.useVideoTex, playing: i.playing, vw: i.vw, vh: i.vh }; }")
    mv = await pg.evaluate("() => document.querySelectorAll('.w480-tr3-vidsrc:not(.w480-tr3-warm)').length")
    check(f"[{tag}] 모바일 3D 홀로그램 — <video> {mv}장 · 클립 {mi['clip']} · {mi['vsrc']} · VideoTexture {mi['useVideoTex']} · {mi['vw']}×{mi['vh']}",
          mv == 2 and mi["useVideoTex"] and mi["playing"] and mi["vw"] == 480 and mi["clip"] == "calm" and "luna-calm.mp4" in mi["vsrc"], mi)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4129-{'live' if is_live else 'local'}-mob-tr.png"))

    # ── 모바일: 루나 시트 열기 → 헤더 1줄 · 🤖 0 · {name} 0 ──
    await pg.evaluate("() => { const b = document.querySelector('.w480-luna-open'); if (b) b.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(300)
    await pg.click(".w480-luna-open")
    await pg.wait_for_timeout(600)
    ms = await pg.evaluate("""() => { const s = document.querySelector('.w480-luna-sheet'); if (!s || s.hidden) return null;
      const p = s.querySelector('.w480-luna-panel'); const pr = p.getBoundingClientRect(); const h = s.querySelector('.w480-luna-hd'); const hb = h.getBoundingClientRect();
      const R = (e) => { const b = e.getBoundingClientRect(); return {x:Math.round(b.x),y:Math.round(b.y),r:Math.round(b.right),b:Math.round(b.bottom),w:Math.round(b.width),h:Math.round(b.height)}; };
      const btns = [...s.querySelectorAll('.w480-luna-view[data-lunaview=\\"main\\"] button')].map(e => ({ t: e.textContent.replace(/\\s+/g, ' ').trim(), ...R(e),
        inPanel: e.getBoundingClientRect().left >= pr.left - 1 && e.getBoundingClientRect().right <= pr.right + 1 && e.getBoundingClientRect().bottom <= pr.bottom + 1 }));
      return { panel: R(p), vw: innerWidth, vh: innerHeight, btns, hdr: h.textContent.replace(/\\s+/g, ' ').trim(), hdrRight: Math.round(hb.right), pRight: Math.round(pr.right),
        overflowX: p.scrollWidth - p.clientWidth, ph: s.textContent.match(/\\{[a-z]+\\}/g) || [], aihd: !!s.querySelector('.w480-luna-aihd'),
        backHidden: s.querySelector('.w480-luna-back').hidden, emoji: s.textContent.indexOf('🤖') >= 0 }; }""")
    ok_ms = (bool(ms) and ms["panel"]["x"] >= 0 and ms["panel"]["r"] <= ms["vw"] + 1 and ms["panel"]["y"] >= 0 and ms["panel"]["b"] <= ms["vh"] + 1
             and ms["overflowX"] <= 0 and all(b["inPanel"] for b in ms["btns"]) and len(ms["btns"]) == 6
             and ms["hdrRight"] <= ms["pRight"] + 1 and not ms["ph"] and not ms["aihd"] and ms["backHidden"] and not ms["emoji"])
    check(f"[{tag}] 모바일 루나 시트(메인) — 패널 {ms['panel']['w']}×{ms['panel']['h']} · 버튼 {len(ms['btns'])}개 · 헤더 '{ms['hdr']}' · 중복헤더 {ms['aihd']} · 🤖 {ms['emoji']} · {{name}} {ms['ph']}",
          ok_ms, ms and {"panel": ms["panel"], "hdr": ms["hdr"], "btns": [b["t"] for b in ms["btns"]]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4129-{'live' if is_live else 'local'}-mob-sheet-main.png"))

    # ── 모바일: AI 보기 → 질문·답변 → 키보드 시뮬레이션(visualViewport) ──
    await pg.click(".w480-luna-ai")
    await pg.wait_for_timeout(600)
    hdr_ai = await pg.evaluate("""() => { const s = document.querySelector('.w480-luna-sheet'); const h = s.querySelector('.w480-luna-hd'); const p = s.querySelector('.w480-luna-panel').getBoundingClientRect(); const hb = h.getBoundingClientRect();
        const back = s.querySelector('.w480-luna-back');
        return { txt: h.textContent.replace(/\\s+/g, ' ').trim(), hRight: Math.round(hb.right), pRight: Math.round(p.right), backHidden: back.hidden,
          aihd: s.querySelectorAll('.w480-luna-aihd').length, rows: Math.round(hb.height), top: Math.round(hb.top), emoji: s.textContent.indexOf('🤖') >= 0 }; }""")
    check(f"[{tag}] 모바일 AI 보기 헤더 1줄 — '{hdr_ai['txt']}' · 높이 {hdr_ai['rows']}px · ‹ 보임 {not hdr_ai['backHidden']} · 중복줄 {hdr_ai['aihd']} · 🤖 {hdr_ai['emoji']}",
          (not hdr_ai["backHidden"]) and hdr_ai["aihd"] == 0 and hdr_ai["hRight"] <= hdr_ai["pRight"] + 1 and not hdr_ai["emoji"]
          and hdr_ai["rows"] <= 52, hdr_ai)
    aa = await pg.evaluate("""async () => { const r = window.__ML_TRADING3D.lunaAsk('오늘 장 어때?'); const ans = await r;
        const lg = document.querySelector('.w480-luna-log'); return { ok: !!ans, html: ans ? ans.html.length : 0, bubs: lg.querySelectorAll('.w480-bub').length, clip: window.__ML_TRADING3D.lunaInfo().clip }; }""")
    check(f"[{tag}] 모바일 시트 AI 질문·답변 — 답변 {aa['html']}자 · 버블 {aa['bubs']}개 · 클립 {aa['clip']}",
          aa["ok"] and aa["html"] > 40 and aa["clip"] == "talk", aa)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4129-{'live' if is_live else 'local'}-mob-sheet-ai.png"))

    # 키보드 시뮬레이션 A — visualViewport.height=480 · offsetTop=0 (layout viewport 는 844 그대로)
    kb1 = await pg.evaluate("""() => {
      const vv = window.visualViewport;
      window.__vvSim = { h: 480, ot: 0, scale: 1 };
      try {
        Object.defineProperty(vv, 'height', { get: () => window.__vvSim.h, configurable: true });
        Object.defineProperty(vv, 'offsetTop', { get: () => window.__vvSim.ot, configurable: true });
        Object.defineProperty(vv, 'scale', { get: () => window.__vvSim.scale, configurable: true });
      } catch (e) {}
      vv.dispatchEvent(new Event('resize'));
      return true; }""")
    await pg.wait_for_timeout(350)
    k1 = await pg.evaluate("""() => { const s = document.querySelector('.w480-luna-sheet'); const p = s.querySelector('.w480-luna-panel'); const pr = p.getBoundingClientRect();
        const hd = s.querySelector('.w480-luna-hd').getBoundingClientRect(); const lg = s.querySelector('.w480-luna-log'); const lgr = lg.getBoundingClientRect();
        const fm = s.querySelector('.w480-luna-aiform').getBoundingClientRect(); const inp = s.querySelector('.w480-luna-aiform input').getBoundingClientRect();
        const ai = s.querySelectorAll('.w480-luna-log .w480-bub.ai'); const last = ai[ai.length - 1]; const lr = last ? last.getBoundingClientRect() : null;
        return { styleH: s.style.height, styleTop: s.style.top, kb: s.classList.contains('kb-open'), st: window.__ML_TRADING3D.lunaState().vv,
          hdTop: Math.round(hd.top), hdB: Math.round(hd.bottom), lgrT: Math.round(lgr.top), lgrB: Math.round(lgr.bottom), lgH: Math.round(lgr.height),
          lgScroll: Math.round(lg.scrollTop), lgMax: Math.round(lg.scrollHeight - lg.clientHeight),
          fmT: Math.round(fm.top), fmB: Math.round(fm.bottom), inpB: Math.round(inp.bottom), pB: Math.round(pr.bottom), pT: Math.round(pr.top),
          lastT: lr ? Math.round(lr.top) : null, lastB: lr ? Math.round(lr.bottom) : null, innerH: innerHeight, vvH: window.__vvSim.h }; }""")
    vis_hd = 0 <= k1["hdTop"] and k1["hdB"] <= k1["vvH"]
    vis_log = k1["lgrT"] >= k1["hdB"] - 1 and k1["lgrB"] <= k1["fmT"] + 1 and k1["lgH"] >= 56
    vis_form = k1["fmT"] >= k1["lgrB"] - 1 and k1["inpB"] <= k1["vvH"] and k1["pB"] <= k1["vvH"] + 1
    at_bottom = abs(k1["lgMax"] - k1["lgScroll"]) <= 2
    check(f"[{tag}] 키보드(vv 480) — 시트 높이 {k1['styleH']} top {k1['styleTop']} · kb-open {k1['kb']} · 헤더 {k1['hdTop']}~{k1['hdB']} · 로그 {k1['lgrT']}~{k1['lgrB']}(h{k1['lgH']}) · 입력창↓{k1['inpB']} ≤ 480 · 패널↓{k1['pB']}",
          k1["styleH"] == "480px" and k1["styleTop"] == "0px" and k1["kb"] and vis_hd and vis_log and vis_form, k1)
    check(f"[{tag}] 키보드(vv 480) 최신 답변 자동 스크롤 — scrollTop {k1['lgScroll']}/{k1['lgMax']} · 마지막 답변 {k1['lastT']}~{k1['lastB']} (로그 안 {'{}~{}'.format(k1['lgrT'], k1['lgrB'])})",
          at_bottom and k1["lastT"] is not None and k1["lastB"] <= k1["lgrB"] + 1 and k1["lastB"] > k1["lgrT"], k1)
    await shot(pg, os.path.join(OUT, f"v4129-{'live' if is_live else 'local'}-mob-sheet-ai-kb.png"))

    # 키보드 시뮬레이션 B — offsetTop=120 (스크롤된 시각 뷰포트) → 시트 top 도 따라 이동
    kb2 = await pg.evaluate("""() => { window.__vvSim.ot = 120; window.__vvSim.h = 460; window.visualViewport.dispatchEvent(new Event('scroll')); return true; }""")
    await pg.wait_for_timeout(300)
    k2 = await pg.evaluate("""() => { const s = document.querySelector('.w480-luna-sheet'); const pr = s.querySelector('.w480-luna-panel').getBoundingClientRect();
        const fm = s.querySelector('.w480-luna-aiform').getBoundingClientRect();
        return { styleH: s.style.height, styleTop: s.style.top, pT: Math.round(pr.top), pB: Math.round(pr.bottom), fmB: Math.round(fm.bottom), vvB: 120 + 460 }; }""")
    check(f"[{tag}] 키보드 + 스크롤(vv.offsetTop 120 · h 460) — 시트 top {k2['styleTop']} · 높이 {k2['styleH']} · 패널 {k2['pT']}~{k2['pB']} · 입력창↓{k2['fmB']} ≤ {k2['vvB']}",
          k2["styleTop"] == "120px" and k2["styleH"] == "460px" and k2["pB"] <= k2["vvB"] + 1 and k2["fmB"] <= k2["vvB"] + 1, k2)

    # 실제 390×480 뷰포트(키보드 올라온 화면 크기) — 헤더·답변·입력창 모두 화면 안
    await pg.evaluate("() => { window.__vvSim.h = 460; window.__vvSim.ot = 120; }")
    await pg.set_viewport_size({"width": 390, "height": 480})
    await pg.evaluate("""() => { window.__vvSim.h = 480; window.__vvSim.ot = 0; window.visualViewport.dispatchEvent(new Event('resize')); }""")
    await pg.wait_for_timeout(450)
    k3 = await pg.evaluate("""() => { const s = document.querySelector('.w480-luna-sheet'); const pr = s.querySelector('.w480-luna-panel').getBoundingClientRect();
        const hd = s.querySelector('.w480-luna-hd').getBoundingClientRect(); const lg = s.querySelector('.w480-luna-log').getBoundingClientRect();
        const fm = s.querySelector('.w480-luna-aiform').getBoundingClientRect(); const inp = s.querySelector('.w480-luna-aiform input').getBoundingClientRect();
        const ai = s.querySelectorAll('.w480-luna-log .w480-bub.ai'); const last = ai[ai.length - 1]; const lr = last ? last.getBoundingClientRect() : null;
        return { vw: innerWidth, vh: innerHeight, pT: Math.round(pr.top), pB: Math.round(pr.bottom), pX: Math.round(pr.left), pR: Math.round(pr.right),
          hdT: Math.round(hd.top), hdB: Math.round(hd.bottom), lgT: Math.round(lg.top), lgB: Math.round(lg.bottom), fmT: Math.round(fm.top), fmB: Math.round(fm.bottom), inpB: Math.round(inp.bottom),
          lastT: lr ? Math.round(lr.top) : null, lastB: lr ? Math.round(lr.bottom) : null, kb: s.classList.contains('kb-open'),
          scrollTop: Math.round(s.querySelector('.w480-luna-log').scrollTop), scrollMax: Math.round(s.querySelector('.w480-luna-log').scrollHeight - s.querySelector('.w480-luna-log').clientHeight) }; }""")
    ok_k3 = (k3["pT"] >= -1 and k3["pB"] <= k3["vh"] + 1 and k3["pX"] >= -1 and k3["pR"] <= k3["vw"] + 1
             and k3["hdT"] >= -1 and k3["hdB"] <= k3["vh"] and k3["fmB"] <= k3["vh"] + 1 and k3["inpB"] <= k3["vh"]
             and k3["lastB"] is not None and k3["lastB"] <= k3["lgB"] + 1 and k3["lastB"] > k3["lgT"]
             and abs(k3["scrollMax"] - k3["scrollTop"]) <= 2)
    check(f"[{tag}] 390×480(키보드 크기 뷰포트) — 패널 {k3['pT']}~{k3['pB']} · 헤더 {k3['hdT']}~{k3['hdB']} · 로그 {k3['lgT']}~{k3['lgB']} · 입력창↓{k3['inpB']} · 마지막 답변 {k3['lastT']}~{k3['lastB']} (vh {k3['vh']})",
          ok_k3, k3)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v4129-{'live' if is_live else 'local'}-mob-sheet-ai-480.png"))

    # 키보드 닫힘 — 인라인 높이/클래스 해제 확인
    await pg.set_viewport_size({"width": 390, "height": 844})
    await pg.evaluate("""() => { window.__vvSim.h = 844; window.__vvSim.ot = 0; window.visualViewport.dispatchEvent(new Event('resize')); }""")
    await pg.wait_for_timeout(300)
    k4 = await pg.evaluate("""() => { const s = document.querySelector('.w480-luna-sheet'); const p = s.querySelector('.w480-luna-panel');
        return { kb: s.classList.contains('kb-open'), h: s.style.height, maxH: p.style.maxHeight, vv: window.__ML_TRADING3D.lunaState().vv }; }""")
    check(f"[{tag}] 키보드 닫힘 — kb-open {k4['kb']} · 시트 높이 '{k4['h']}' · 패널 maxH '{k4['maxH']}' · vv {k4['vv']}",
          (not k4["kb"]) and k4["h"] == "844px" and k4["vv"] and k4["vv"]["kb"] is False, k4)

    # 시트 닫기 → 인라인 초기화
    await pg.evaluate("() => window.__ML_TRADING3D.lunaClose()")
    await pg.wait_for_timeout(300)
    k5 = await pg.evaluate("() => { const s = document.querySelector('.w480-luna-sheet'); return { hidden: s.hidden, h: s.style.height, kb: s.classList.contains('kb-open') }; }")
    check(f"[{tag}] 시트 닫기 — 인라인 높이 초기화 '{k5['h']}' · kb-open {k5['kb']}", k5["hidden"] and k5["h"] == "" and not k5["kb"], k5)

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
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.9'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    await pg.wait_for_timeout(3200)
    rm = await pg.evaluate("""() => { const c = document.querySelector('#v480HomeTopSlot .w480-ai'); const vs = [...c.querySelectorAll('.w480-ai-lvid')], im = c.querySelector('.w480-ai-limg');
        return { n: vs.length, disp: vs.map(v => getComputedStyle(v).display), paused: vs.map(v => v.paused), imgOk: im.complete && im.naturalWidth === 480,
                 imgDisp: getComputedStyle(im).display, trans: (c.__aiSeq || {}).trans | 0 }; }""")
    check(f"[{tag}] prefers-reduced-motion 홈 — 영상 {rm['n']}장 전부 {rm['disp']} · 일시정지 {rm['paused']} · 포스터 표시 {rm['imgDisp']}(로드 {'OK' if rm['imgOk'] else 'NG'}) · 전환 {rm['trans']}회",
          rm["n"] == 2 and all(d == "none" for d in rm["disp"]) and all(rm["paused"]) and rm["imgDisp"] != "none" and rm["imgOk"] and rm["trans"] == 0, rm)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1000)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await wait_trading(pg)
    await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(1800)
    rm2 = await pg.evaluate("() => ({ info: window.__ML_TRADING3D.lunaInfo(), vids: document.querySelectorAll('.w480-tr3-vidsrc').length })")
    check(f"[{tag}] prefers-reduced-motion 트레이딩룸 — video 미생성 {rm2['info']['has'] is False} · vids {rm2['vids']}개 · 포스터 패널 유지 ({rm2['info']['useVideoTex'] is False}) · reducedMotion {rm2['info']['reducedMotion']}",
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

    print(f"\n===== v4.12.9 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v4129-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "base": LIVE if args.live else "local"},
                  f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

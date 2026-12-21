#!/usr/bin/env python3
"""v4.12.13 검수 — 3D 상단 버튼 3종(? ⛶ 🔊/🔇) + 무대 안 📷 촬영 · 전 화면 아이콘 버튼 통일

  [1] 3D 상단 도구 3버튼 완벽 통일 (개미놀이터 전 7맵 공통)
    · [ ? ] [ ⛶ ] [ 🔊/🔇 ] = 같은 32×32 · border-radius 10px · 같은 border/background · gap 6px
    · 겉 테두리(.w480-sp-tools) 제거 → 이중 네모 겹침 0
    · 내부 아이콘 = 단일 굵기(1.8px) 인라인 SVG (window.__ML_SVG)
    · getBoundingClientRect(): 높이·너비·Y 중심선 차이 0px · 겹침 0px² · 간격 6px 일정
    · 무대 안 📷 촬영 버튼(.w480-cap-instage)도 같은 32×32 둥근사각 10px + 같은 테두리/배경 + SVG
    · SVG 아이콘 ↔ 버튼 중심 정렬 오차 0px
    · 전체화면(fs)에서도 ? · 닫기(✕) · 소리 + 무대 안 📷 동일 규격
  [2] 전 화면 아이콘 버튼 통일 — 홈·시장·시트 차트 툴바·캘린더·뉴스·설정·개미놀이터·
      3D 7맵·전체화면·리포트/히트맵 모달·알림 설정
    · ? 도움말(전부 SVG 채움, 원형/네모 이중 테두리 0) · 캡처(📷) · 새로고침(↻) · 닫기(✕)
      · 전체화면(⛶) · 그리기(✏️) · 회전(⟳) · 화살표(◀ ▶ ↑ ↓ ← →) · 주사위 · 관리자 등
    · 남은 OS 이모지 아이콘 버튼 0개 · stroke-width 1.8px 통일
    · 확대 크롭: v41213-live-tr-btns-crop.png (상단 도구 3버튼 + 무대 안 📷 함께)
  [3] 버전·공지·유지
    · v4.12.13 동기화 (app·v480_widgets·v483_report·sw ml-v4.12.13·?v=4.12.13·manifest)
    · 공지 4개국어 2줄 · 워커 v1.9.24 무변경 · v4.12.12(7103131) 대비 v4.12.8 SEO 자산 diff 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41213.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41213.py --live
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
UA_M = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8995
BASE_COMMIT = "7103131"   # v4.12.12 라이브 기준 (워커·v4.12.8 SEO 자산 무변경 비교)
SPACES = ["church", "temple", "trading", "mars", "hangang", "hawaii", "street"]

PASS, FAIL = [], []
T0 = time.time()
STATS = {"screens": [], "buttons_svg": 0, "buttons_raw": 0}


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


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    wid = read("v480_widgets.js")
    rep = read("v483_report.js")
    sw = read("sw.js")
    idx = read("index.html")
    css = read("styles.css")
    wcss = read("v480_widgets.css")
    rcss = read("v483_report.css")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")

    # ── 버전 동기화 4.12.13 ──
    check("버전 4.12.13 — app·v480_widgets·v483_report·sw ml-v4.12.13·?v=4.12.13·manifest",
          "const VERSION = 'v4.12.13';" in app and "const VERSION = '4.12.13';" in wid
          and "var VERSION = '4.12.13';" in rep and "const VERSION = 'ml-v4.12.13';" in sw
          and 'app.js?v=4.12.13' in idx and '?v=4.12.12' not in idx
          and '?v=4.12.13' in man and '?v=4.12.13' in wman
          and '4.12.12' not in man and '4.12.12' not in wman,
          {"app": "const VERSION = 'v4.12.13';" in app, "wid": "const VERSION = '4.12.13';" in wid,
           "rep": "var VERSION = '4.12.13';" in rep, "sw": "ml-v4.12.13" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.13 쿼리 · 이전 4.12.12 없음",
              "?v=4.12.13" in s and "?v=4.12.12" not in s)
    check("sw.js v4.12.13 주석 · 캐시 ml-v4.12.13 · SHELL 유지(seamless/talk/poster)",
          "* v4.12.13:" in sw and "캐시 ml-v4.12.13" in sw
          and all(f in sw for f in ("./assets/luna-seamless.mp4", "./assets/leo-seamless.mp4",
                                    "./assets/luna-talk.mp4", "./assets/leo-talk.mp4",
                                    "./assets/luna-poster.webp", "./assets/leo-poster.webp")))

    # ── 공지사항 ──
    check("공지사항 NOTICE_LATEST 4.12.13", "const NOTICE_LATEST = '4.12.13';" in wid)
    i13 = wid.find('{ ver: "v4.12.13"')
    i12 = wid.find('{ ver: "v4.12.12"')
    blk = wid[i13:i12] if 0 <= i13 < i12 else ""
    mt = re.search(r't: \[(.*?)\], it: \[', blk, re.S)
    t_q = qcount(mt.group(1)) if mt else 0
    it_lines = [ln for ln in blk[blk.find("it: ["):].splitlines() if ln.strip().startswith('["')] if blk else []
    it_ok = len(it_lines) == 2 and all(qcount(ln) == 4 for ln in it_lines)
    check(f"[공지] v4.12.13 항목 최신 등록 — 제목 4개국어({t_q}개) · 본문 2줄 × 4개국어 {len(it_lines)}줄",
          bool(blk) and t_q == 4 and it_ok, {"t_q": t_q, "it": [qcount(x) for x in it_lines]})
    check("[공지] v4.12.13 문구 — 3D 상단 버튼·촬영 아이콘 통일(4개국어) · 두부글자 ⛶/🤖 없음",
          "3D 상단" in blk and "capture" in blk and "截图" in blk and "撮影" in blk
          and "⛶" not in blk and "🤖" not in blk)

    # ── 유지 항목 ──
    wrk = read("worker/index.js")
    check("[워커] v1.9.24 유지 · 변경 없음", "v: '1.9.24'" in wrk and git_unchanged(["worker/index.js"]) is True)
    seo = ["robots.txt", "sitemap.xml", "icons/og-share.png", "cbdf27cb493d4bba9fa615091a4a63c5.txt"]
    for f in seo:
        check(f"[SEO 유지] {f} 존재", os.path.isfile(os.path.join(ROOT, f)))
    check("[SEO 유지] v4.12.12(7103131) 대비 robots·sitemap·og-share·IndexNow 키 diff 0",
          git_unchanged(seo) is True)
    check("[SEO 유지] index.html JSON-LD(Organization·WebSite·WebApplication) · about.html FAQPage 유지",
          '"@type": "Organization"' in idx and '"@type": "WebApplication"' in idx
          and '"@type": "FAQPage"' in read("about.html"))

    # ── 공용 아이콘 세트 ──
    check("[JS] window.__ML_ICONS·window.__ML_SVG 공용 세트 — viewBox 24 · stroke-width 1.8 · round",
          "window.__ML_ICONS = {" in wid and "window.__ML_SVG = function" in wid
          and 'stroke-width="1.8"' in wid and 'stroke-linecap="round"' in wid
          and 'stroke-linejoin="round"' in wid)
    need_icons = ["help", "full", "close", "sound", "mute", "cam", "refresh", "reset",
                  "pencil", "rotate", "chev-left", "chev-right", "arrow-up", "arrow-down",
                  "arrow-left", "arrow-right", "megaphone", "dice", "shield", "star", "sort", "plus", "minus"]
    missing = [n for n in need_icons if not re.search(r"(?m)^\s*'?" + re.escape(n) + r"'?: '[<]", wid)]
    check(f"[JS] 아이콘 세트 {len(need_icons)}종 전부 정의(help·full·close·sound·mute·cam·refresh·rotate·arrow…)", not missing, missing)

    # ── 3D 상단 도구 CSS 통일 ──
    m = re.search(r"v4\.12\.13 · 3D 상단 도구.*?\.w480-sp-tools\{[^}]*\}", wcss, re.S)
    tools_rule = m.group(0) if m else ""
    check("[CSS] .w480-sp-tools — gap 6px · 겉 테두리/배경 제거(border:0 · background:none)",
          "gap:6px" in tools_rule and "border:0" in tools_rule and "background:none" in tools_rule, tools_rule[-200:])
    m2 = re.search(r"\.w480-sp-tools \.w480-sp-help,\s*\.w480-sp-tools \.w480-pr-fsbtn,\s*\.w480-sp-tools \.w480-pr-mutebtn\{[^}]*\}", wcss, re.S)
    tool_btn = m2.group(0) if m2 else ""
    check("[CSS] 3D 도구 3버튼 — 32×32 · border-radius 10px · inline-flex 중앙정렬 · 같은 border/background",
          "width:32px" in tool_btn and "height:32px" in tool_btn and "border-radius:10px" in tool_btn
          and "display:inline-flex" in tool_btn and "align-items:center" in tool_btn
          and "justify-content:center" in tool_btn and "border:1px solid rgba(241,196,90,.42)" in tool_btn
          and "background:rgba(255,205,110,.10)" in tool_btn, tool_btn[:260])
    m3 = re.search(r"\.w480-pr-3d > \.w480-pr-capbtn\.w480-cap-instage\{[^}]*\}", wcss, re.S)
    cap_rule = m3.group(0) if m3 else ""
    check("[CSS] 무대 안 📷 촬영 버튼 — 32×32 · border-radius 10px · inline-flex 중앙정렬 · 같은 border/background",
          "width:32px" in cap_rule and "height:32px" in cap_rule and "border-radius:10px" in cap_rule
          and "display:inline-flex" in cap_rule and "align-items:center" in cap_rule
          and "justify-content:center" in cap_rule and "rgba(241,196,90,.42)" in cap_rule
          and "rgba(255,205,110,.10)" in cap_rule, cap_rule[:260])
    check("[CSS] 전체화면에서도 3D 도구 버튼 32×32 유지 (22px/24px/패딩 덧씌움 제거)",
          ".w480-sp-world.fs .w480-sp-tools .w480-sp-help" in wcss
          and "height:22px; width:22px" not in wcss and "min-width:28px; padding:0 3px" not in wcss
          and ".w480-sp-world .w480-sp-tool .w480-sp-help" not in wcss)
    check("[CSS] 아이콘 버튼 공용 중앙정렬 규칙 — .ml-ic · .ml-help-btn .ml-ic 60% · .icon-btn/.cap-x/.chartcap-first 등",
          ".ml-ic{ display:block;" in css and ".ml-help-btn .ml-ic{ width:60%; height:60%; }" in css
          and ".chartcap-first, .chartfs-top" in css and ".chartcap-first .ml-ic" in css)
    check("[CSS] 위젯 아이콘 버튼 중앙정렬 — .w480-mini/.w480-game-x/.w480-modal-x/.w480-liq-zbtn 등 + .ml-ic 크기",
          ".w480-mini .ml-ic, .w480-bm-dice .ml-ic" in wcss and ".w480-modal-x .ml-ic" in wcss
          and ".w480-liq-zbtn .ml-ic" in wcss and ".w483-modal .w483-x .ml-ic" in rcss
          and "display:inline-flex; align-items:center; justify-content:center;" in rcss)

    # ── 소스에 남은 OS 이모지·기호 단독 아이콘 버튼 0 ──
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
    check(f"[정적] 소스에 남은 단독 기호/이모지 아이콘 버튼 0개 (검사 5개 파일)", len(raw) == 0, raw[:10])

    # ── index.html 인라인 SVG 선 굵기 1.8 통일 ──
    widths = re.findall(r'stroke-width="([0-9.]+)"', idx)
    check(f"[정적] index.html 인라인 SVG stroke-width 전부 1.8 ({len(widths)}개)",
          bool(widths) and set(widths) == {"1.8"}, sorted(set(widths)))
    check("[정적] 도움말 ? 버튼 — 동적 추가분까지 SVG 로 채우는 mlHydrateHelp·MutationObserver",
          "function mlHydrateHelp(root)" in app and "MutationObserver" in app and "mlHydrateHelp();" in app)

    # ── 3D 도구·무대 안 버튼 JS 가 SVG 사용 ──
    check("[JS] 3D 상단 도구·무대 안 📷 — ICO('help'/'full'/'close'/'sound'/'mute'/'cam') 로만 그림",
          "ICO('help')" in wid and "ICO('cam')" in wid and "ICO('full')" in wid and "ICO('close')" in wid
          and "muteBtn.innerHTML = m ? ICO('mute') : ICO('sound');" in wid
          and "capBtn.innerHTML = ICO('cam');" in wid)
    check("[JS] app.js·v483_report.js — mlSvg/ICO 헬퍼로 캡처·전체화면·닫기·새로고침·화살표 SVG 교체",
          "const mlSvg = (n, c, s)" in app and "mlSvg('cam'" in app and "mlSvg('close'" in app
          and "mlSvg('full'" in app and "mlSvg('chev-left'" in app
          and "var ICO = function (n, c, s)" in rep and "ICO('close'" in rep and "ICO('cam'" in rep)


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


# ══════════════════════════ JS 계측기 ══════════════════════════
SCAN_JS = """() => {
  const visible = (e) => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  const emojiRe = /[\\u2190-\\u21FF\\u2300-\\u27BF\\u2B00-\\u2BFF\\uFE0F\\u2600-\\u26FF\\u2700-\\u27BF\\u{1F000}-\\u{1FAFF}]/u;
  let svgButtons = 0; const raw = []; let helpTotal = 0, helpNoSvg = 0; let mlIc = 0;
  document.querySelectorAll('.ml-help-btn').forEach((h) => { if (visible(h)) { helpTotal++; if (!h.querySelector('svg.ml-ic')) helpNoSvg++; } });
  document.querySelectorAll('button').forEach((b) => {
    if (!visible(b)) return;
    const t = (b.textContent || '').trim();
    const hasIcon = !!b.querySelector('svg.ml-ic');
    if (hasIcon) svgButtons++;
    if (b.querySelectorAll('svg.ml-ic').length) mlIc += b.querySelectorAll('svg.ml-ic').length;
    if (b.hasAttribute('data-lang')) return;
    if (b.closest('.w480-actbtn,.w480-tr3-quickbar,[data-wx],.w480-sp-tabs,.w480-sp-sex,.nav,.tabbar')) return;
    if (!t || t.length > 2) return;
    if (/[A-Za-z0-9가-힣]/.test(t)) return;
    if (hasIcon && !emojiRe.test(t)) return;
    raw.push({ text: t, cls: String(b.className || ''), id: b.id || '', svg: hasIcon });
  });
  return { svgButtons, raw, helpTotal, helpNoSvg, mlIc };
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
  const tools = btns.map((b) => ({ cls: String(b.className), r: R(b), cs: CS(b), svg: svgInfo(b), html: b.innerHTML.slice(0, 90) }));
  const outer = toolsEl ? { bw: getComputedStyle(toolsEl).borderTopWidth, bg: getComputedStyle(toolsEl).backgroundColor,
    gap: getComputedStyle(toolsEl).gap, pad: getComputedStyle(toolsEl).padding } : null;
  const capEl = host.querySelector('.w480-cap-instage');
  const stageEl = capEl ? capEl.parentElement : null;
  const helpNoSvg = Array.from(host.querySelectorAll('.w480-sp-tools .ml-help-btn')).filter((h) => !h.querySelector('svg.ml-ic')).length;
  const tag = host.querySelector('.w480-tr3-luna-tag'), live = host.querySelector('.w480-tr3-live');
  const ov = (a, b) => { if (!a || !b) return 0; const w = Math.min(a.r, b.r) - Math.max(a.x, b.x), h = Math.min(a.b, b.b) - Math.max(a.y, b.y); return w > 0 && h > 0 ? +(w * h).toFixed(1) : 0; };
  return { tools, outer, cap: capEl ? { r: R(capEl), cs: CS(capEl), svg: svgInfo(capEl), inStage: (() => { const st = stageEl.getBoundingClientRect(), br = capEl.getBoundingClientRect(); return br.left >= st.left - 0.5 && br.right <= st.right + 0.5 && br.top >= st.top - 0.5 && br.bottom <= st.bottom + 0.5; })() } : null,
    helpNoSvg, tag: R(tag), live: R(live), ovTagCap: ov(R(tag), R(capEl)), ovTagLive: ov(R(tag), R(live)),
    tagTxt: tag ? tag.textContent.trim() : '', tagVis: tag ? getComputedStyle(tag).visibility : '' };
}"""

CHART_JS = """() => {
  const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect();
    return { x: +b.x.toFixed(2), y: +b.y.toFixed(2), w: +b.width.toFixed(2), h: +b.height.toFixed(2), r: +b.right.toFixed(2), b: +b.bottom.toFixed(2) }; };
  const svgInfo = (btn) => { const s = btn && btn.querySelector('svg.ml-ic'); if (!s) return null;
    const sr = s.getBoundingClientRect(), br = btn.getBoundingClientRect();
    return { w: +sr.width.toFixed(2), h: +sr.height.toFixed(2), sw: s.getAttribute('stroke-width'),
      dx: +(((sr.left + sr.right) / 2) - ((br.left + br.right) / 2)).toFixed(3),
      dy: +(((sr.top + sr.bottom) / 2) - ((br.top + br.bottom) / 2)).toFixed(3) }; };
  const ids = ['chartCap', 'chartPort', 'drawBtn', 'chartLand'];
  const out = {};
  ids.forEach((id) => { const e = document.getElementById(id); out[id] = e ? { r: R(e), svg: svgInfo(e) } : null; });
  return out;
}"""


def pair_checks(tag, label, a, b, exp_w=None, exp_h=None, min_gap=6):
    """두 버튼: 너비·높이·Y중심 차이 0 · 겹침 0 · 간격 min_gap 이상."""
    if not a or not b:
        return check(f"[{tag}] {label} — 두 버튼 존재", False, {"a": a, "b": b})
    ca = (a["y"] + a["b"]) / 2
    cb = (b["y"] + b["b"]) / 2
    yc = round(abs(ca - cb), 2)
    hd = round(abs(a["h"] - b["h"]), 2)
    wd = round(abs(a["w"] - b["w"]), 2)
    gap = round(b["x"] - a["r"], 2) if b["x"] >= a["x"] else round(a["x"] - b["r"], 2)
    ow = min(a["r"], b["r"]) - max(a["x"], b["x"])
    oh = min(a["b"], b["b"]) - max(a["y"], b["y"])
    ov = round(ow * oh, 2) if ow > 0 and oh > 0 else 0
    ok = (yc == 0 and hd == 0 and wd == 0 and ov == 0 and gap >= min_gap)
    if exp_w is not None:
        ok = ok and a["w"] == exp_w and b["w"] == exp_w
    if exp_h is not None:
        ok = ok and a["h"] == exp_h and b["h"] == exp_h
    check(f"[{tag}] {label} — {a['w']:g}×{a['h']:g}/{b['w']:g}×{b['h']:g} · Y중심 차이 {yc}px · 높이차 {hd}px · 겹침 {ov}px² · 간격 {gap}px",
          ok, {"a": a, "b": b})
    return ok


# ══════════════════════════ 모바일 런타임 (390×844) ══════════════════════════
async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M,
                              device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.13'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    await pg.wait_for_timeout(900)
    ver = await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")
    check(f"[{tag}] 모바일 페이지 로드 — VERSION {ver}", ver == "v4.12.13")

    def record(name, scan):
        STATS["screens"].append({"screen": name, "svg_buttons": scan.get("svgButtons", 0),
                                 "raw_icon_buttons": len(scan.get("raw", [])),
                                 "help_no_svg": scan.get("helpNoSvg", 0)})
        STATS["buttons_svg"] += scan.get("svgButtons", 0)
        STATS["buttons_raw"] += len(scan.get("raw", []))

    # ── 1) 홈 ──
    await dismiss_transient(pg)
    hm = await pg.evaluate(SCAN_JS)
    record("home", hm)
    check(f"[{tag}] 홈 — 아이콘 SVG 버튼 {hm['svgButtons']}개 · 남은 이모지 단독 아이콘 버튼 {len(hm['raw'])}개 · ? 도움말 SVG {hm['helpTotal'] - hm['helpNoSvg']}/{hm['helpTotal']}",
          len(hm["raw"]) == 0 and hm["helpNoSvg"] == 0 and hm["svgButtons"] >= 2, hm["raw"][:5])
    await shot(pg, os.path.join(OUT, f"v41213-{'live' if is_live else 'local'}-mob-home.png"))

    # ── 2) 시장 → 상세 시트 차트 툴바 ──
    await pg.evaluate("() => setNav('market')")
    await pg.wait_for_timeout(1200)
    await pg.screenshot(path=os.path.join(OUT, f"v41213-{'live' if is_live else 'local'}-market.png"))
    ms = await pg.evaluate(SCAN_JS)
    record("market", ms)
    check(f"[{tag}] 시장 — 아이콘 SVG 버튼 {ms['svgButtons']}개 · 남은 이모지 단독 아이콘 버튼 {len(ms['raw'])}개",
          len(ms["raw"]) == 0, ms["raw"][:5])
    await pg.evaluate("() => openSheet('kospi')")
    try:
        await pg.wait_for_function("() => !!document.querySelector('.chart-top #chartCap')", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(1800)
    await pg.evaluate("() => { const e = document.querySelector('.chart-top'); if (e) e.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(500)
    ch = await pg.evaluate(CHART_JS)
    ss = await pg.evaluate(SCAN_JS)
    record("sheet-chart", ss)
    check(f"[{tag}] 시트 차트 툴바 — 📷·⛶·✏️·⟳ SVG(stroke 1.8) · 중심 오차 0 · 남은 이모지 버튼 {len(ss['raw'])}개",
          all(ch[k] and ch[k]["svg"] and ch[k]["svg"]["sw"] == "1.8" and abs(ch[k]["svg"]["dx"]) <= 0.01 and abs(ch[k]["svg"]["dy"]) <= 0.01 for k in ("chartCap", "chartPort", "drawBtn", "chartLand"))
          and len(ss["raw"]) == 0, {k: (ch[k] or {}).get("svg") for k in ch})
    pair_checks(tag, "차트 📷 ↔ ⛶", ch["chartCap"]["r"], ch["chartPort"]["r"], 34, 34, 6)
    pair_checks(tag, "차트 ✏️ ↔ ⟳", ch["drawBtn"]["r"], ch["chartLand"]["r"], exp_h=30, min_gap=2)
    await shot(pg, os.path.join(OUT, f"v41213-{'live' if is_live else 'local'}-market-chart.png"))
    await pg.evaluate("() => { const b = document.querySelector('#sheetClose'); if (b) b.click(); }")
    await pg.wait_for_timeout(600)

    # ── 3) 개미놀이터 · 전광판 + 7맵 ──
    await pg.evaluate("() => { setNav('extra'); const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(1400)
    await dismiss_transient(pg)
    es = await pg.evaluate(SCAN_JS)
    record("extra/prayer", es)
    check(f"[{tag}] 개미놀이터(전광판) — 아이콘 SVG 버튼 {es['svgButtons']}개 · 남은 이모지 단독 아이콘 버튼 {len(es['raw'])}개",
          len(es["raw"]) == 0, es["raw"][:5])
    await shot(pg, os.path.join(OUT, f"v41213-{'live' if is_live else 'local'}-prayer.png"))

    for sp in SPACES:
        await pg.evaluate("(k) => window.__ML_SPACES.switchTo(k)", sp)
        if sp == "trading":
            try:
                await pg.wait_for_function("() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState(); return !!(s && s.ready && s.three); }", timeout=60000)
            except Exception:
                pass
        await pg.wait_for_timeout(1500)
        await dismiss_transient(pg)
        w = await pg.evaluate(WORLD_JS)
        if w.get("missing"):
            check(f"[{tag}] {sp} — 3D 월드 도구 측정", False, w)
            continue
        tr = w["tools"]
        if len(tr) != 3:
            check(f"[{tag}] {sp} — 3D 상단 도구 3버튼 존재({len(tr)})", False)
            continue
        r0, r1, r2 = [t["r"] for t in tr]
        ycs = [(r["y"] + r["b"]) / 2 for r in (r0, r1, r2)]
        ycd = round(max(ycs) - min(ycs), 2)
        hd = round(max(r["h"] for r in (r0, r1, r2)) - min(r["h"] for r in (r0, r1, r2)), 2)
        wd = round(max(r["w"] for r in (r0, r1, r2)) - min(r["w"] for r in (r0, r1, r2)), 2)
        g1 = round(r1["x"] - r0["r"], 2)
        g2 = round(r2["x"] - r1["r"], 2)

        def ov(a, b):
            ow = min(a["r"], b["r"]) - max(a["x"], b["x"])
            oh = min(a["b"], b["b"]) - max(a["y"], b["y"])
            return round(ow * oh, 2) if ow > 0 and oh > 0 else 0
        ovs = [ov(r0, r1), ov(r1, r2), ov(r0, r2)]
        tools = tr
        same_style = all(t["cs"]["radius"] == "10px" and t["cs"]["bw"] == "1px" and t["cs"]["bc"] == tools[0]["cs"]["bc"]
                         and t["cs"]["bg"] == tools[0]["cs"]["bg"] and t["cs"]["disp"] in ("inline-flex", "flex")
                         and t["cs"]["ai"] == "center" and t["cs"]["jc"] == "center" for t in tools)
        svgs_ok = all(t["svg"] and t["svg"]["sw"] == "1.8" and abs(t["svg"]["dx"]) <= 0.01 and abs(t["svg"]["dy"]) <= 0.01 for t in tools)
        outer_ok = w["outer"] and w["outer"]["bw"] == "0px" and w["outer"]["bg"] in ("rgba(0, 0, 0, 0)", "transparent") and w["outer"]["gap"] == "6px"
        check(f"[{tag}] {sp} — [ ? ][ ⛶ ][ 🔊 ] 32×32 · Y중심차 {ycd}px · 너비차 {wd}px · 높이차 {hd}px · 겹침 {ovs}px² · 간격 {g1}/{g2}px",
              wd == 0 and hd == 0 and ycd == 0 and ovs == [0, 0, 0] and g1 == 6 and g2 == 6
              and r0["w"] == 32 and r0["h"] == 32,
              {"r": [r0, r1, r2]})
        check(f"[{tag}] {sp} — 3버튼 같은 둥근사각 10px·border·background·inline-flex 중앙 · 겉 테두리 0(겹침 0) · SVG 1.8 중심오차 0",
              same_style and outer_ok and svgs_ok and w["helpNoSvg"] == 0,
              {"cs": [t["cs"] for t in tools], "outer": w["outer"], "svg": [t["svg"] for t in tools]})
        cap = w["cap"]
        cap_ok = (cap and cap["r"]["w"] == 32 and cap["r"]["h"] == 32 and cap["cs"]["radius"] == "10px"
                  and cap["cs"]["disp"] in ("inline-flex", "flex") and cap["cs"]["bc"] == tools[0]["cs"]["bc"]
                  and cap["cs"]["bg"] == tools[0]["cs"]["bg"] and cap["svg"] and cap["svg"]["sw"] == "1.8"
                  and abs(cap["svg"]["dx"]) <= 0.01 and abs(cap["svg"]["dy"]) <= 0.01 and cap["inStage"])
        check(f"[{tag}] {sp} — 무대 안 📷 촬영 32×32 · 같은 테두리/배경 · SVG 1.8 중심오차 0 · 무대 안 포함 {bool(cap and cap['inStage'])}",
              cap_ok, {"cap": cap})
        ws = await pg.evaluate(SCAN_JS)
        record(f"3d-{sp}", ws)
        check(f"[{tag}] {sp} — 남은 이모지 단독 아이콘 버튼 {len(ws['raw'])}개", len(ws["raw"]) == 0, ws["raw"][:5])

        if sp == "trading":
            check(f"[{tag}] 트레이딩룸 — 루나 이름표 '{w['tagTxt']}' ({w['tagVis']}) ↔ 📷 겹침 {w['ovTagCap']}px² · ↔ LIVE 겹침 {w['ovTagLive']}px²",
                  w["tagVis"] == "visible" and w["tagTxt"] == "루나 · AI 비서" and w["ovTagCap"] == 0 and w["ovTagLive"] == 0,
                  {"tag": w["tag"], "cap": w["cap"]["r"] if w["cap"] else None})
            await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
            await pg.wait_for_timeout(700)
            await dismiss_transient(pg)
            await shot(pg, os.path.join(OUT, f"v41213-{'live' if is_live else 'local'}-mob-tr.png"))
            # 확대 크롭 — 상단 도구 3버튼 + 무대 안 📷 를 한 장에
            w2 = await pg.evaluate(WORLD_JS)
            rs = [t["r"] for t in w2["tools"]] + [w2["cap"]["r"]]
            x0 = min(r["x"] for r in rs) - 14
            x1 = max(r["r"] for r in rs) + 14
            y0 = min(r["y"] for r in rs) - 12
            y1 = max(r["b"] for r in rs) + 12
            full = f"/workspace/.tmp/v41213-{'live' if is_live else 'local'}-tr-full.png"
            await pg.screenshot(path=full)
            im = Image.open(full)
            scale = im.width / 390.0
            crop = im.crop((int(x0 * scale), int(y0 * scale), int(x1 * scale), int(y1 * scale)))
            target_w = 1040
            crop = crop.resize((target_w, int(crop.height * target_w / crop.width)), Image.LANCZOS)
            crop.save(os.path.join(OUT, f"v41213-{'live' if is_live else 'local'}-tr-btns-crop.png"))
            check(f"[{tag}] 트레이딩룸 확대 크롭 저장 — 상단 도구 3버튼 + 무대 안 📷 (CSS {int(x1 - x0)}×{int(y1 - y0)} → {target_w}px)",
                  os.path.isfile(os.path.join(OUT, f"v41213-{'live' if is_live else 'local'}-tr-btns-crop.png")))

    # ── 4) 전체화면 (트레이딩룸) ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.wait_for_timeout(1000)
    try:
        await pg.click(".w480-pr-fsbtn")
    except Exception as ex:
        check(f"[{tag}] 전체화면 버튼 클릭", False, str(ex))
    await pg.wait_for_timeout(1400)
    fs = await pg.evaluate(WORLD_JS)
    isfs = await pg.evaluate("() => { const h = document.querySelector('.w480-sp-world'); return !!(h && h.classList.contains('fs')); }")
    fs_extra = await pg.evaluate("""() => { const b = document.querySelector('.w480-pr-fsbtn');
      return { html: b ? b.innerHTML.slice(0, 400) : '', pressed: b ? b.getAttribute('aria-pressed') : null }; }""")
    if isfs and fs and not fs.get("missing") and len(fs["tools"]) == 3:
        r0, r1, r2 = [t["r"] for t in fs["tools"]]
        ycs = [(r["y"] + r["b"]) / 2 for r in (r0, r1, r2)]
        ycd = round(max(ycs) - min(ycs), 2)
        g1 = round(r1["x"] - r0["r"], 2)
        g2 = round(r2["x"] - r1["r"], 2)
        cap = fs["cap"]
        check(f"[{tag}] 전체화면 — 도구 3버튼 32×32 · Y중심차 {ycd}px · 간격 {g1}/{g2}px · 닫기(✕) SVG · 무대 안 📷 32×32",
              ycd == 0 and g1 == 6 and g2 == 6 and r0["w"] == 32 and r0["h"] == 32
              and "M6.2 6.2" in fs_extra["html"] and fs_extra["pressed"] == "true"
              and cap and cap["r"]["w"] == 32 and cap["r"]["h"] == 32 and cap["svg"] and cap["svg"]["sw"] == "1.8",
              {"tools": [r0, r1, r2], "fsBtn": fs_extra, "cap": cap["r"] if cap else None})
        await shot(pg, os.path.join(OUT, f"v41213-{'live' if is_live else 'local'}-fs.png"))
    else:
        check(f"[{tag}] 전체화면 진입(.w480-sp-world.fs) + 도구 3버튼", False, {"isfs": isfs, "fs": fs})
    try:
        await pg.click(".w480-pr-fsbtn")
    except Exception:
        pass
    await pg.wait_for_timeout(1000)

    # ── 5) 다른 주요 화면 — 뉴스·캘린더·설정·리포트 모달 ──
    for nav, name in (("news", "news"), ("calendar", "calendar"), ("tools", "settings")):
        await pg.evaluate("(n) => setNav(n)", nav)
        await pg.wait_for_timeout(1300)
        await dismiss_transient(pg)
        sc = await pg.evaluate(SCAN_JS)
        record(name, sc)
        check(f"[{tag}] {name} — 아이콘 SVG 버튼 {sc['svgButtons']}개 · 남은 이모지 단독 아이콘 버튼 {len(sc['raw'])}개",
              len(sc["raw"]) == 0, sc["raw"][:5])
        if name == "news":
            await shot(pg, os.path.join(OUT, f"v41213-{'live' if is_live else 'local'}-news.png"))
        if name == "calendar":
            await shot(pg, os.path.join(OUT, f"v41213-{'live' if is_live else 'local'}-calendar.png"))

    # 리포트 모달
    try:
        await pg.evaluate("() => { try { window.ML_V483.open('latest'); } catch (e) {} }")
        await pg.wait_for_timeout(1800)
        rs = await pg.evaluate(SCAN_JS)
        record("report-modal", rs)
        rOpen = await pg.evaluate("() => { const m = document.querySelector('.w483-modal'); return !!m && getComputedStyle(m).display !== 'none' && !!document.querySelector('#reportClose svg.ml-ic'); }")
        check(f"[{tag}] 리포트 모달 — 닫기(✕)·카드 저장(📷) SVG · 남은 이모지 단독 아이콘 버튼 {len(rs['raw'])}개",
              rOpen and len(rs["raw"]) == 0, {"open": rOpen, "raw": rs["raw"][:5]})
        await shot(pg, os.path.join(OUT, f"v41213-{'live' if is_live else 'local'}-report.png"))
        await pg.evaluate("() => { const b = document.querySelector('#reportClose'); if (b) b.click(); }")
        await pg.wait_for_timeout(500)
    except Exception as ex:
        check(f"[{tag}] 리포트 모달", False, str(ex))

    # 히트맵 모달
    try:
        await pg.evaluate("() => setNav('home')")
        await pg.wait_for_timeout(700)
        await pg.click("#homeHeatBtn")
        await pg.wait_for_timeout(1400)
        hs = await pg.evaluate(SCAN_JS)
        record("heat-modal", hs)
        hOpen = await pg.evaluate("() => { const m = document.querySelector('#heatModal'); return !!m && !m.hidden && !!document.querySelector('#heatClose svg.ml-ic') && !!document.querySelector('#heatCap svg.ml-ic'); }")
        check(f"[{tag}] 히트맵 모달 — 캡처·닫기 SVG · 남은 이모지 단독 아이콘 버튼 {len(hs['raw'])}개",
              hOpen and len(hs["raw"]) == 0, {"open": hOpen, "raw": hs["raw"][:5]})
        await pg.evaluate("() => { const b = document.querySelector('#heatClose'); if (b) b.click(); }")
        await pg.wait_for_timeout(400)
    except Exception as ex:
        check(f"[{tag}] 히트맵 모달", False, str(ex))

    check(f"[{tag}] 모바일 JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad, {"errs": errs[:5], "bad": bad[:5]})
    await ctx.close()
    await b.close()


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
            await mobile_runtime(p, base, "local", False)
        httpd.shutdown()

    if args.live:
        async with async_playwright() as p:
            await mobile_runtime(p, LIVE, "live", True)

    print(f"\n===== v4.12.13 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    print(f"화면 점검 {len(STATS['screens'])}곳 · SVG 아이콘 버튼 {STATS['buttons_svg']}개 · 남은 이모지 아이콘 버튼 {STATS['buttons_raw']}개")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41213-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "stats": STATS,
                   "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

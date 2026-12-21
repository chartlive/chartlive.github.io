#!/usr/bin/env python3
"""v4.12.12 검수 — 🖥️ PC 홈 시황 리포트 카드 빈공간 수정 + 📷 트레이딩룸 3D 이름표 겹침 수정

  [1] PC(1280×800) 홈 — 왼쪽 `마켓라이브 시황 리포트` 카드가 오른쪽 `AI 증시비서 루나` 카드 높이에
      억지로 늘어나 가운데가 시커멓게 비던 문제
    · #v480HomeTopSlot 그리드 align-items:start → 카드가 자기 내용 높이에 맞춰 선다 (banner.h < ai.h)
    · .w483-bn-sum 의 margin:auto 여백 제거 · clamp 2줄 · 남는 아래 여백 0 (banner.bottom ≈ foot.bottom)
    · PC 넓은 화면 전용 — 최신 리포트 핵심 지표 칩 6개(코스피·코스닥·코스피200 선물·나스닥100 선물·
      S&P500 선물·필라델피아 반도체) + 요약 2줄. 값은 최신 리포트(/report/daily?type=latest)와 대조
    · 가짜 높이(100%/min-height) 없음 · 넘침 0 · 모바일(390×844)에서는 칩·추가 줄 숨김(기존 그대로)

  [2] 모바일(390×844) 3D 트레이딩룸 — 우측 상단 📷 촬영 버튼 ↔ `루나 · AI 비서` 이름표 겹침
    · 이름표 박스가 ● LIVE 배지·📷 버튼 구역에 걸치면 왼쪽으로 비켜 앉힘/배지 아래로 내림
    · 바운딩박스 겹침 면적 0px² (이름표 ↔ 📷, 이름표 ↔ LIVE) · 무대 밖 잘림 0 · 2.5초 관찰 내내 0

  [3] 버전·공지·유지
    · v4.12.12 동기화 (app·v480_widgets·v483_report·sw ml-v4.12.12·?v=4.12.12·manifest)
    · 공지 4개국어 2줄 · 워커 v1.9.24 무변경 · v4.12.11(783d241) 대비 v4.12.8 SEO 자산 diff 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41212.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41212.py --live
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
PORT = 8996
BASE_COMMIT = "783d241"   # v4.12.11 라이브 기준 (워커·v4.12.8 SEO 자산 무변경 비교)
API = "https://chartlive-proxy.chartlive.workers.dev/report/daily?type=latest"
CHIP_KEYS = ["kospi", "kosdaq", "kospi200f", "nqf", "esf", "sox"]

PASS, FAIL = [], []
T0 = time.time()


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

    # ── 버전 동기화 4.12.12 ──
    check("버전 4.12.12 — app·v480_widgets·v483_report·sw ml-v4.12.12·?v=4.12.12·manifest",
          "const VERSION = 'v4.12.12';" in app and "const VERSION = '4.12.12';" in wid
          and "var VERSION = '4.12.12';" in rep and "const VERSION = 'ml-v4.12.12';" in sw
          and 'app.js?v=4.12.12' in idx and '?v=4.12.11' not in idx
          and '?v=4.12.12' in man and '?v=4.12.12' in wman
          and '4.12.11' not in man and '4.12.11' not in wman,
          {"app": "const VERSION = 'v4.12.12';" in app, "wid": "const VERSION = '4.12.12';" in wid,
           "rep": "var VERSION = '4.12.12';" in rep, "sw": "ml-v4.12.12" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.12 쿼리 · 이전 4.12.11 없음",
              "?v=4.12.12" in s and "?v=4.12.11" not in s)
    check("sw.js v4.12.12 주석 · 캐시 ml-v4.12.12 · SHELL 유지(seamless/talk/poster)",
          "* v4.12.12:" in sw and "캐시 ml-v4.12.12" in sw
          and all(f in sw for f in ("./assets/luna-seamless.mp4", "./assets/leo-seamless.mp4",
                                    "./assets/luna-talk.mp4", "./assets/leo-talk.mp4",
                                    "./assets/luna-poster.webp", "./assets/leo-poster.webp")))

    # ── 공지사항 ──
    check("공지사항 NOTICE_LATEST 4.12.12", "const NOTICE_LATEST = '4.12.12';" in wid)
    i12 = wid.find('{ ver: "v4.12.12"')
    i11 = wid.find('{ ver: "v4.12.11"')
    blk = wid[i12:i11] if 0 <= i12 < i11 else ""
    mt = re.search(r't: \[(.*?)\], it: \[', blk, re.S)
    t_q = qcount(mt.group(1)) if mt else 0
    it_lines = [ln for ln in blk[blk.find("it: ["):].splitlines() if ln.strip().startswith('["')] if blk else []
    it_ok = len(it_lines) == 2 and all(qcount(ln) == 4 for ln in it_lines)
    check(f"[공지] v4.12.12 항목 최신 등록 — 제목 4개국어({t_q}개) · 본문 2줄 × 4개국어 {len(it_lines)}줄",
          bool(blk) and t_q == 4 and it_ok, {"t_q": t_q, "it": [qcount(x) for x in it_lines]})
    check("[공지] v4.12.12 문구 — PC 리포트 카드 · 📷↔이름표 겹침 두 소식(4개국어) · 🤖 이모지 0",
          "PC 홈 리포트 카드 정리" in blk and "Luna's name tag" in blk and "露娜名牌" in blk
          and "名前タグの重なり" in blk and "🤖" not in blk)

    # ── 유지 항목 ──
    wrk = read("worker/index.js")
    check("[워커] v1.9.24 유지 · 변경 없음", "v: '1.9.24'" in wrk and git_unchanged(["worker/index.js"]) is True)
    seo = ["robots.txt", "sitemap.xml", "icons/og-share.png", "cbdf27cb493d4bba9fa615091a4a63c5.txt"]
    for f in seo:
        check(f"[SEO 유지] {f} 존재", os.path.isfile(os.path.join(ROOT, f)))
    check("[SEO 유지] v4.12.11(783d241) 대비 robots·sitemap·og-share·IndexNow 키 diff 0",
          git_unchanged(seo) is True)
    check("[SEO 유지] index.html JSON-LD(Organization·WebSite·WebApplication) · about.html FAQPage 유지",
          '"@type": "Organization"' in idx and '"@type": "WebApplication"' in idx
          and '"@type": "FAQPage"' in read("about.html"))

    # ── [1] PC 리포트 카드 CSS/JS ──
    m = re.search(r"#v480HomeTopSlot\{[^}]*\}", css, re.S)
    slot_rule = m.group(0) if m else ""
    check("[CSS] #v480HomeTopSlot(CSS) 그리드 align-items:start · stretch 아님",
          "align-items:start" in slot_rule and "stretch" not in slot_rule, slot_rule[:200])
    m2 = re.search(r"#v480HomeTopSlot > \.w483-banner \.w483-bn-sum\{[^}]*\}", css, re.S)
    sum_rule = m2.group(0) if m2 else ""
    check("[CSS] PC .w483-bn-sum — margin:0(auto 여백 제거) · line-clamp 2 · 가운데 정렬 여백 없음",
          "margin:0" in sum_rule and "auto" not in sum_rule and "line-clamp:2" in sum_rule, sum_rule[:200])
    check("[CSS] PC 전용 지표 칩(.w483-chip)·추가 요약(.w483-bn-line) 스타일 · min-height/height:100% 강제 없음",
          ".w483-chip" in css and ".w483-bn-line" in css and "w483-bn-chips.on" in css and "w483-bn-more.on" in css
          and "100%" not in (re.search(r"#v480HomeTopSlot > \.w483-banner\{[^}]*\}", css, re.S) or type("x", (), {"group": lambda s, i: ""})()).group(0))
    check("[CSS] 기본(모바일) — .w483-bn-chips·.w483-bn-more display:none (PC 미디어쿼리에서만 표시)",
          ".w483-banner .w483-bn-chips,\n.w483-banner .w483-bn-more{ display:none; }" in rcss)
    check("[JS] v483_report — 지표 칩 6종 키 순서(코스피·코스닥·코스피200 선물·나스닥100 선물·S&P500 선물·필라델피아 반도체)",
          "var BANNER_CHIP_KEYS = ['kospi', 'kosdaq', 'kospi200f', 'nqf', 'esf', 'sox'];" in rep)
    check("[JS] v483_report — 배너에 reportBannerChips·reportBannerMore · bannerChipsHtml/bannerMoreHtml · esc 처리",
          'id="reportBannerChips"' in rep and 'id="reportBannerMore"' in rep
          and "function bannerChipsHtml(r)" in rep and "function bannerMoreHtml(r)" in rep
          and "esc(m.label || '')" in rep and "esc(t)" in rep)
    check("[JS] v483_report — 리포트 없음/로딩 실패 시 칩·추가줄 비움(class on 제거)",
          "chipsEl.innerHTML = ''; chipsEl.classList.remove('on');" in rep
          and "moreEl.innerHTML = ''; moreEl.classList.remove('on');" in rep)
    check("[JS] v483_report — m[name] 그대로(가짜 값 0) · 방향 클래스 w483-tup/w483-tdown/w483-tflat",
          "m.value" in rep and "'w483-tup'" in rep and "'w483-tdown'" in rep and "'w483-tflat'" in rep)

    # ── [2] 3D 이름표 클램프 JS/CSS ──
    seg = wid[wid.find("function updateLunaUI()"):wid.find("S.onLunaTap = function")]
    check("[JS] 3D 이름표 — 측정 폭(tw/th)으로 우측 상단 📷 버튼 구역(zCamL/zCamB) 회피 클램프",
          "const tw = lunaTagEl.offsetWidth || 64, th = lunaTagEl.offsetHeight || 16;" in seg
          and "const zCamL = dims.w - 48, zCamB = 72;" in seg
          and "tx = zCamL - tw / 2" in seg, seg[:0] or "")
    check("[JS] 3D 이름표 — ● LIVE 배지 구역(zLiveL/zLiveB) 회피 · 왼쪽 자리 없으면 아래로 · 숨김 유지",
          "const zLiveL = dims.w - 124, zLiveB = 34;" in seg
          and "ty = zLiveB + th" in seg and "ty = Math.max(ty, zCamB + th)" in seg
          and "else lunaTagEl.style.visibility = 'hidden';" in seg)
    check("[CSS] 📷 촬영 버튼 위치 유지 (right:8 top:33 · 전체화면 right:12 top:36 · 30×30)",
          "top:33px;" in wcss and "top:36px;" in wcss and "width:30px; height:30px;" in wcss)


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


# ══════════════════════════ PC (1280×800) ══════════════════════════
PC_HOME_JS = """() => {
  const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect();
    return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right), b: Math.round(b.bottom) }; };
  const slot = document.querySelector('#v480HomeTopSlot');
  const banner = slot.querySelector('.w483-banner'); const ai = slot.querySelector('.w480-ai');
  if (!banner || !ai) return { missing: true };
  const cs = getComputedStyle(slot), bc = getComputedStyle(banner);
  const kids = [...banner.children].filter(e => getComputedStyle(e).display !== 'none');
  const K = {}; [...banner.children].forEach(e => { K[e.className.split(' ')[0].replace('w483-', '')] = e; });
  const top = banner.querySelector('.w483-bn-top'), chips = banner.querySelector('.w483-bn-chips'),
        sum = banner.querySelector('.w483-bn-sum'), more = banner.querySelector('.w483-bn-more'),
        foot = banner.querySelector('.w483-bn-foot');
  const sums = sum ? getComputedStyle(sum) : null;
  const chipsList = [...banner.querySelectorAll('.w483-chip')].map(c => ({ t: c.textContent.replace(/\\s+/g, ' ').trim(), ...R(c) }));
  const lines = [...banner.querySelectorAll('.w483-bn-line')].map(l => l.textContent.trim());
  let maxGap = 0, gaps = [];
  for (let i = 1; i < kids.length; i++) { const g = Math.round(kids[i].getBoundingClientRect().top - kids[i - 1].getBoundingClientRect().bottom); gaps.push(g); if (g > maxGap) maxGap = g; }
  return {
    slotAlign: cs.alignItems, slotDisplay: cs.display,
    banner: R(banner), ai: R(ai), bannerCs: { height: bc.height, minHeight: bc.minHeight, overflow: bc.overflow },
    top: R(top), chips: R(chips), sum: R(sum), more: R(more), foot: R(foot),
    chipsDisplay: chips ? getComputedStyle(chips).display : '', moreDisplay: more ? getComputedStyle(more).display : '',
    sumMargin: sums ? sums.margin : '', sumClamp: sums ? sums.webkitLineClamp : '', sumFont: sums ? sums.fontSize : '', sumLH: sums ? sums.lineHeight : '',
    chipN: chipsList.length, chipsList, lines, linesN: lines.length,
    gaps, maxGap, gapBelowFoot: Math.round(banner.getBoundingClientRect().bottom - foot.getBoundingClientRect().bottom),
    sumTxt: sum ? sum.textContent.trim() : '', footTxt: foot ? foot.textContent.replace(/\\s+/g, ' ').trim() : '',
    overflowX: banner.scrollWidth - banner.clientWidth,
    /* 장식용 ::after 원(오른쪽 -28px)은 overflow:hidden 밖이라 scrollWidth 에는 늘 들어간다.
       실제 자식 요소가 카드 오른쪽 안쪽(패딩 20)에 들어오는지 따로 잰다. */
    childOver: Math.round(Math.max(...[...banner.children].filter(e => getComputedStyle(e).display !== 'none').map(e => e.getBoundingClientRect().right)) - banner.getBoundingClientRect().right),
    inside: [top, chips, sum, more, foot].filter(Boolean).every(e => { const b = e.getBoundingClientRect(), br = banner.getBoundingClientRect();
      return b.left >= br.left - 1 && b.right <= br.right + 1 && b.bottom <= br.bottom + 1; }),
  };
}"""


async def pc_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", user_agent=UA_PC)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.12'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    try:
        await pg.wait_for_function("""() => { const e = document.querySelector('#v480HomeTopSlot .w483-bn-sum');
            return !!e && e.textContent.length > 8 && !/불러오는/.test(e.textContent); }""", timeout=40000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    ver = await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")
    check(f"[{tag}] PC 페이지 로드 — VERSION {ver}", ver == "v4.12.12")

    m = await pg.evaluate(PC_HOME_JS)
    if m.get("missing"):
        check(f"[{tag}] PC 홈 — 리포트 카드·AI 카드 존재", False, m)
        await ctx.close(); await b.close(); return

    # 최신 리포트 API 와 대조 (값이 진짜인지)
    api = None
    try:
        api = await pg.evaluate("""async () => { try { const r = await fetch('%s', { cache: 'no-store' }); const j = await r.json(); return j && j.report ? j : null; } catch (e) { return null; } }""" % API)
    except Exception:
        api = None

    ok_m = await pg.evaluate("""() => { const b = document.querySelector('#v480HomeTopSlot .w483-banner').getBoundingClientRect();
        const ai = document.querySelector('#v480HomeTopSlot .w480-ai').getBoundingClientRect();
        return { bh: Math.round(b.height), ah: Math.round(ai.height), bt: Math.round(b.top), at: Math.round(ai.top) }; }""")
    bh, ah = ok_m["bh"], ok_m["ah"]
    check(f"[{tag}] PC 홈 그리드 align-items:start — 왼쪽 리포트 카드가 오른쪽 AI 카드 높이에 늘지 않음 (리포트 {bh}px < AI {ah}px)",
          m["slotAlign"] == "start" and bh < ah - 60 and ok_m["bt"] == ok_m["at"], {"align": m["slotAlign"], "banner": bh, "ai": ah})
    check(f"[{tag}] PC 리포트 카드 내용 밀착 — 아래 빈 여백 {m['gapBelowFoot']}px(패딩 15) · 자식 사이 최대 간격 {m['maxGap']}px · "
          f"gap {m['gaps']} · 카드 높이 {bh}px",
          m["gapBelowFoot"] <= 22 and m["maxGap"] <= 16 and bh <= 340 and m["bannerCs"]["minHeight"] in ("0px", "auto"),
          {"gapBelowFoot": m["gapBelowFoot"], "gaps": m["gaps"], "h": bh, "minH": m["bannerCs"]["minHeight"]})
    check(f"[{tag}] PC 요약(.w483-bn-sum) — margin '{m['sumMargin']}' (auto 여백 0) · clamp {m['sumClamp']} · 2줄 이하 "
          f"(높이 {m['sum']['h']}px · 행간 {m['sumLH']})",
          m["sumMargin"].replace(" ", "") in ("0px", "0px0px0px0px", "0px0px0px0px0px") and "auto" not in m["sumMargin"]
          and m["sumClamp"] in ("2", "2 2") and m["sum"]["h"] <= 70, {"margin": m["sumMargin"], "clamp": m["sumClamp"], "h": m["sum"]["h"]})
    chk = m["chipsList"]
    ok_chips = (m["chipsDisplay"] == "flex" and m["chipN"] == 6 and all(c["w"] > 60 and c["h"] >= 20 for c in chk)
                and "코스피" in chk[0]["t"] and "코스닥" in chk[1]["t"] and "코스피200 선물" in chk[2]["t"]
                and "나스닥100 선물" in chk[3]["t"] and "S&P500 선물" in chk[4]["t"] and "필라델피아 반도체" in chk[5]["t"]
                and "%" in chk[0]["t"])
    check(f"[{tag}] PC 핵심 지표 칩 — {m['chipN']}개 표시({m['chipsDisplay']}) · 높이 {m['chips']['h']}px · "
          f"'{chk[0]['t'] if chk else ''}' / '{chk[1]['t'] if len(chk) > 1 else ''}' … '{chk[5]['t'] if len(chk) > 5 else ''}'",
          ok_chips, {c["t"]: (c["w"], c["h"]) for c in chk})
    ok_vals = True
    det = {}
    if api:
        by = {x.get("key"): x for x in (api["report"].get("metrics") or []) if x.get("key")}
        want = []
        for k in CHIP_KEYS:
            x = by.get(k)
            if x and x.get("value") is not None:
                want.append(str(x.get("label") or "") + str(x.get("value")) + str(x.get("pctText") or ""))
        got = [c["t"].replace(" ", "") for c in chk]
        ok_vals = len(want) == len(got) and all(w.replace(" ", "") == g for w, g in zip(want, got))
        det = {"api": want, "dom": got}
        # 요약 줄이 리포트 summary 와 같은지
        s = api["report"].get("summary") or []
        ok_vals = ok_vals and m["sumTxt"] == (api["report"].get("preview") or s[0] or api["report"].get("title") or "")
        ok_vals = ok_vals and m["lines"] == [s[1], s[3]]
        det["lines"] = m["lines"]
        det["api_sum"] = [s[1] if len(s) > 1 else None, s[3] if len(s) > 3 else None]
    check(f"[{tag}] PC 칩·요약 값이 최신 리포트 API 와 일치 — API 대조 {'가능' if api else '불가(응답 없음)'} · 줄 {len(m['lines'])}개",
          (ok_vals if api else (m["chipN"] == 6 and m["linesN"] == 2)), det)
    check(f"[{tag}] PC 추가 요약 {m['linesN']}줄 표시({m['moreDisplay']}) · 자식 오른쪽 끝 여유 {-m['childOver']}px(패딩 20) · 모든 자식 카드 안에 포함 {m['inside']} · "
          f"제목→칩 간격 {m['gaps'][0] if m['gaps'] else '-'}px",
          m["moreDisplay"] == "block" and m["linesN"] == 2 and m["childOver"] <= -18 and m["inside"] and m["chips"]["y"] >= m["top"]["b"],
          {"gaps": m["gaps"], "childOver": m["childOver"], "inside": m["inside"]})

    await pg.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); }")
    await dismiss_transient(pg)
    await pg.wait_for_timeout(300)
    await shot(pg, os.path.join(OUT, f"v41212-{'live' if is_live else 'local'}-home-pc.png"))

    # ── 라이트 테마에서도 같은 카드 넘침·빈공간 0 ──
    try:
        await pg.evaluate('''() => { const b = document.querySelector('[data-seg="theme"] button[data-val="light"]'); if (b) b.click(); }''')
        await pg.wait_for_timeout(500)
        th = await pg.evaluate("() => document.documentElement.dataset.theme")
        ml = await pg.evaluate(PC_HOME_JS)
        check(f"[{tag}] PC 라이트 테마({th}) — 카드 높이 {ml['banner']['h']}px · 아래 여백 {ml['gapBelowFoot']}px · 자식 끝 여유 {-ml['childOver']}px · 칩 {ml['chipN']}개",
              th == "light" and ml["banner"]["h"] <= 340 and ml["gapBelowFoot"] <= 22 and ml["childOver"] <= -18 and ml["chipN"] == 6,
              {"h": ml["banner"]["h"], "gap": ml["gapBelowFoot"], "theme": th})
        await pg.evaluate('''() => { const b = document.querySelector('[data-seg="theme"] button[data-val="dark"]'); if (b) b.click(); }''')
        await pg.wait_for_timeout(250)
    except Exception as ex:
        check(f"[{tag}] PC 라이트 테마", False, str(ex))
    await dismiss_transient(pg)

    check(f"[{tag}] PC JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad, {"errs": errs[:5], "bad": bad[:5]})
    await ctx.close()
    await b.close()


# ══════════════════════════ 모바일 (390×844) ══════════════════════════
MOB_HOME_JS = """() => {
  const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right), b: Math.round(b.bottom) }; };
  const slot = document.querySelector('#v480HomeTopSlot');
  const banner = slot.querySelector('.w483-banner'), ai = slot.querySelector('.w480-ai');
  if (!banner) return { missing: true };
  const chips = banner.querySelector('.w483-bn-chips'), more = banner.querySelector('.w483-bn-more'), sum = banner.querySelector('.w483-bn-sum'), foot = banner.querySelector('.w483-bn-foot');
  return { banner: R(banner), ai: R(ai), chipsDisplay: chips ? getComputedStyle(chips).display : '', moreDisplay: more ? getComputedStyle(more).display : '',
    chipsN: banner.querySelectorAll('.w483-chip').length, overflowX: banner.scrollWidth - banner.clientWidth,
    childOver: Math.round(Math.max(...[...banner.children].filter(e => getComputedStyle(e).display !== 'none').map(e => e.getBoundingClientRect().right)) - banner.getBoundingClientRect().right),
    gapBelowFoot: Math.round(banner.getBoundingClientRect().bottom - foot.getBoundingClientRect().bottom),
    sumTxt: sum ? sum.textContent.trim().slice(0, 80) : '', sumH: sum ? R(sum).h : 0,
    slotAlign: getComputedStyle(slot).alignItems, slotDisplay: getComputedStyle(slot).display,
    aiOverflow: ai ? ai.scrollWidth - ai.clientWidth : 0 };
}"""

TR_JS = """() => {
  const st = document.querySelector('#view-extra .w480-tr3-stage');
  if (!st) return { missing: true };
  const sr = st.getBoundingClientRect();
  const rel = (e) => { if (!e) return null; const b = e.getBoundingClientRect();
    return { l: +(b.left - sr.left).toFixed(1), t: +(b.top - sr.top).toFixed(1), r: +(b.right - sr.left).toFixed(1), b: +(b.bottom - sr.top).toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1) }; };
  const ov = (a, b) => { if (!a || !b) return 0; const w = Math.min(a.r, b.r) - Math.max(a.l, b.l), h = Math.min(a.b, b.b) - Math.max(a.t, b.t); return w > 0 && h > 0 ? +(w * h).toFixed(1) : 0; };
  const tag = document.querySelector('#view-extra .w480-tr3-luna-tag');
  const live = document.querySelector('#view-extra .w480-tr3-live');
  const cap = document.querySelector('#view-extra .w480-tr3-stage .w480-cap-instage');
  const T = rel(tag), L = rel(live), C = rel(cap);
  return { stage: { w: +sr.width.toFixed(1), h: +sr.height.toFixed(1) }, tag: T, live: L, cap: C,
    ovTagCap: ov(T, C), ovTagLive: ov(T, L),
    tagTxt: tag ? tag.textContent.trim() : '', tagVis: tag ? getComputedStyle(tag).visibility : '',
    inStage: !!T && T.l >= -0.5 && T.r <= sr.width + 0.5 && T.t >= -0.5 && T.b <= sr.height + 0.5 };
}"""


async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.12'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#v480HomeTopSlot .w480-ai')", timeout=40000)
    try:
        await pg.wait_for_function("""() => { const e = document.querySelector('#v480HomeTopSlot .w483-bn-sum');
            return !!e && e.textContent.length > 8 && !/불러오는/.test(e.textContent); }""", timeout=40000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    ver = await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")
    check(f"[{tag}] 모바일 페이지 로드 — VERSION {ver}", ver == "v4.12.12")

    hm = await pg.evaluate(MOB_HOME_JS)
    check(f"[{tag}] 모바일 홈 리포트 카드 — 칩 {hm.get('chipsDisplay')} · 추가줄 {hm.get('moreDisplay')} (기존 그대로 숨김) · "
          f"카드 {hm.get('banner', {}).get('w')}×{hm.get('banner', {}).get('h')} · 자식 끝 여유 {-hm.get('childOver', 0)}px · 요약 2줄 이하({hm.get('sumH')}px)",
          (not hm.get("missing")) and hm["chipsDisplay"] == "none" and hm["moreDisplay"] == "none" and hm["chipsN"] == 6
          and hm["childOver"] <= -10 and hm["gapBelowFoot"] <= 22 and hm["sumH"] <= 60 and hm["aiOverflow"] <= 1,
          hm)
    await pg.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); }")
    await dismiss_transient(pg)
    await pg.wait_for_timeout(300)
    await shot(pg, os.path.join(OUT, f"v41212-{'live' if is_live else 'local'}-mob-home.png"))

    # ── 개미놀이터 → 트레이딩룸 3D 초기 구도 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.wait_for_function(
        "() => { const t = window.__ML_TRADING3D; if (!t) return false; const s = t.getState(); return !!(s && s.ready && s.three); }",
        timeout=60000)
    await pg.evaluate("() => { const s = document.querySelector('#view-extra .w480-tr3-stage'); if (s) s.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(2400)
    t0 = await pg.evaluate(TR_JS)
    if t0.get("missing"):
        check(f"[{tag}] 모바일 3D 트레이딩룸 무대 존재", False, t0)
        await ctx.close(); await b.close(); return
    check(f"[{tag}] 모바일 3D 초기 구도 — 이름표 '{t0['tagTxt']}' ({t0['tagVis']}) {t0['tag']['w']}×{t0['tag']['h']} "
          f"x {t0['tag']['l']}~{t0['tag']['r']} y {t0['tag']['t']}~{t0['tag']['b']} · "
          f"📷 버튼 x {t0['cap']['l']}~{t0['cap']['r']} y {t0['cap']['t']}~{t0['cap']['b']} · LIVE x {t0['live']['l']}~{t0['live']['r']} y {t0['live']['t']}~{t0['live']['b']}",
          t0["tagVis"] == "visible" and t0["tagTxt"] == "루나 · AI 비서" and t0["tag"]["w"] >= 60 and t0["cap"]["w"] == 30 and t0["inStage"], t0)
    check(f"[{tag}] 3D 이름표 ↔ 📷 버튼 겹침 0px² ({t0['ovTagCap']}px²) · 이름표 ↔ LIVE 배지 겹침 0px² ({t0['ovTagLive']}px²) · "
          f"버튼 왼쪽 여유 {round(t0['cap']['l'] - t0['tag']['r'], 1)}px · 배지 아래 여유 {round(t0['tag']['t'] - t0['live']['b'], 1)}px",
          t0["ovTagCap"] == 0 and t0["ovTagLive"] == 0 and t0["cap"]["l"] - t0["tag"]["r"] >= 2, t0)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41212-{'live' if is_live else 'local'}-mob-tr.png"))

    # ── 2.5초 관찰 — 카메라가 흔들려도 겹침 0 유지 ──
    samples = []
    ts = time.time()
    while time.time() - ts < 2.5:
        x = await pg.evaluate(TR_JS)
        samples.append({"ovCap": x["ovTagCap"], "ovLive": x["ovTagLive"], "l": x["tag"]["l"], "r": x["tag"]["r"], "t": x["tag"]["t"], "vis": x["tagVis"], "in": x["inStage"]})
        await pg.wait_for_timeout(180)
    badS = [s for s in samples if s["ovCap"] > 0 or s["ovLive"] > 0 or s["vis"] != "visible" or not s["in"]]
    check(f"[{tag}] 2.5초 관찰 {len(samples)}샘플 — 겹침>0 {len(badS)}건 · 이름표 x {min(s['l'] for s in samples)}~{max(s['r'] for s in samples)} · "
          f"y {min(s['t'] for s in samples)}~{max(s['t'] for s in samples)}",
          len(samples) >= 8 and not badS, badS[:4])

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
            await pc_runtime(p, base, "local", False)
            await mobile_runtime(p, base, "local", False)
        httpd.shutdown()

    if args.live:
        async with async_playwright() as p:
            await pc_runtime(p, LIVE, "live", True)
            await mobile_runtime(p, LIVE, "live", True)

    print(f"\n===== v4.12.12 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41212-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

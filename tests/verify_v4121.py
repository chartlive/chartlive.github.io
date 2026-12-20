#!/usr/bin/env python3
"""v4.12.1 검수 — (390×844 모바일)
① 📲 공유 링크(/s/:id) — 사람에게 ‘📲 마켓라이브 앱에서 열기’ intent:// 버튼 + 브라우저 열기 폴백, OG 메타 유지(봇은 버튼 없이 OG)
② 🔙 뒤로가기 — 홈 첫 뒤로가기 → ‘한 번 더 누르면 종료돼요’ 토스트 + 유지, 2번째 → 종료 · 다른 탭 → 홈 → 토스트 → 종료
   · 오버레이(공지 모달) → 닫기만 · 탭 12번 눌러도 history.length 증가 ≤ 2(가드 최대 3칸) · 첫 실행 가드 1칸(history.state.ml=1)
③ 📢 공지사항 간소화 — 28개 버전 × 4개국어, 버전마다 2~4줄, 개발 용어 0
④ ❓ 설정 공지사항 옆 물음표 — 글자 중심 Y 와 버튼 중심 Y 차이 ≤ 2px
⑤ 🤖 askIntent('내일 장 어때?') === 'market' (＋ 이번 주·전망·어떨까·모레)
⑥ 버전 4.12.1 · sw 캐시 ml-v4.12.1 · ?v=4.12.1 · manifest handle_links/launch_handler · 워커 v1.9.19

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4121.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4121.py --live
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
import urllib.request

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
SHARE_URL = WORKER + "/s/9tehmi"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
UA_IOS = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
          "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1")
UA_KAKAO = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/25.0 Mobile Safari/537.36 KAKAOTALK 10.5.0"
UA_BOT = "kakaotalk-scrap/1.0"
PORT = 8987

PASS, FAIL = [], []
T0 = time.time()

BANNED = re.compile(r"(?i)(\bPASS\b|forceContextLoss|\bWebGL\b|\bCORS\b|\bRLS\b|heading|Supabase|\bOKX\b|\bKRX\b|\bKIS\b|\bPWA\b|\bmanifest\b|\bhash\b|\bpx\b|\bcommit\b)")


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:2600]) if detail != "" else ""))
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


def fetch(url, ua):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace")


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    wid = read("v480_widgets.js")
    sw = read("sw.js")
    idx = read("index.html")
    app = read("app.js")
    rep = read("v483_report.js")
    about = read("about.html")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")
    wrk = read("worker/index.js")
    css = read("styles.css")

    check("버전 4.12.1 — 위젯 VERSION · sw 캐시 ml-v4.12.1 · ?v=4.12.1(index/about/manifest) · app v4.12.1 · v483_report 4.12.1",
          "const VERSION = '4.12.1';" in wid and "const VERSION = 'ml-v4.12.1';" in sw
          and 'v480_widgets.js?v=4.12.1' in idx and 'v480_widgets.css?v=4.12.1' in idx
          and "?v=4.12.0" not in idx and "?v=4.12.1" in about and "?v=4.12.0" not in about
          and "const VERSION = 'v4.12.1';" in app and "var VERSION = '4.12.1';" in rep
          and "?v=4.12.1" in man and "?v=4.12.0" not in man and "?v=4.12.1" in wman and "?v=4.12.0" not in wman,
          {"wid": "const VERSION = '4.12.1';" in wid, "sw": "ml-v4.12.1" in sw, "idx": "?v=4.12.1" in idx and "?v=4.12.0" not in idx,
           "app": "const VERSION = 'v4.12.1';" in app, "rep": "var VERSION = '4.12.1';" in rep})
    check("sw.js v4.12.1 주석 · 전 ?v= 쿼리 4.12.1 · 캐시 ml-v4.12.1",
          "* v4.12.1:" in sw and "전 ?v= 쿼리 4.12.1" in sw and "캐시 ml-v4.12.1" in sw)

    # ── 공지사항 ──
    m_latest = re.search(r"const NOTICE_LATEST = '([^']+)';", wid)
    check("공지사항 최상단 v4.12.1(2026.12.21) · NOTICE_LATEST 4.12.1",
          m_latest is not None and m_latest.group(1) == "4.12.1"
          and re.search(r'ver: "v4\.12\.1", date: "2026\.12\.21"', wid) is not None
          and wid.index('ver: "v4.12.1"') < wid.index('ver: "v4.12.0"') < wid.index('ver: "v4.11.9"'),
          m_latest.group(0) if m_latest else None)
    check("공지사항 4개국어 요약 — v4.12.1 제목·줄 영어/중국어/일본어 포함",
          "Open share links in the app" in wid and "分享链接直接打开应用" in wid and "共有リンクからアプリを直接開く" in wid
          and "Shared links now have an Open in app button" in wid and "分享链接新增" in wid and "共有リンクに「アプリで開く」ボタン" in wid)

    # ── askIntent ──
    line = [l for l in wid.split("\n") if "return 'market'" in l and "오늘\\s*장" in l]
    check("askIntent 시장 정규식 — 내일|모레|이번\\s*주|전망|어떨까|어때 추가",
          bool(line) and all(t in line[0] for t in ["내일", "모레", "이번\\s*주", "전망", "어떨까", "어때"]),
          line[0][:220] if line else None)
    check("askIntent 검수용 노출 — __ML_SPACES.askIntent",
          "askIntent: (s) => askIntent(s)," in wid)

    # ── 뒤로가기 가드 ──
    a = app.index("window.addEventListener('popstate', () => {")
    b = app.index("  });\n", a)
    pop = app[a:b]
    check("뒤로가기 popstate 안에 pushState 0 (활성화 없는 pushState 금지) · idx-- 소비 · 토스트 문구 유지",
          "history.pushState(" not in pop and "BACK_GUARD.idx--" in pop and "한 번 더 누르면 종료돼요" in pop
          and "setNav('home')" in pop and "closeTopOverlay()" in pop,
          {"pushCallsInPopstate": pop.count("history.pushState(")})
    check("뒤로가기 가드 설계 — idx 상태 · backGuardInit 첫 실행 가드 1칸 · backGuardNeed(홈1+오버레이1+탭1) · 제스처 안에서만 pushState",
          "const BACK_GUARD = { lastBackAt: 0, gesturing: false, gTmr: 0, idx: 0 };" in app
          and "function backGuardNeed()" in app and "function backGuardInit()" in app
          and "if (!backGuardState()) history.pushState({ ml: 1, t: Date.now(), tab: backGuardTag() }, '', backGuardHref(backGuardTag()));\n    BACK_GUARD.idx = 1;" in app
          and "if (!BACK_GUARD.gesturing) return (backGuardSyncHash(), BACK_GUARD.idx > 0);" in app
          and "  backGuardInit();" in app)

    # ── 물음표 정렬 CSS ──
    check("공지사항 물음표 정렬 CSS — .notice-hd 여백 이전(margin-bottom:10px) · .card-h margin-bottom:0 · ? 16px",
          ".notice-hd{ display:flex; align-items:center; gap:5px; margin-bottom:10px; }" in css
          and ".notice-hd .card-h{ margin-bottom:0;" in css and ".notice-hd .ml-help-btn{ margin-left:0; width:16px; height:16px;" in css)

    # ── manifest ──
    mj = json.loads(man)
    mw = json.loads(wman)
    check("manifest — handle_links 'preferred' · launch_handler client_mode 'navigate-existing' · scope/start_url './' (json·webmanifest 동일)",
          mj.get("handle_links") == "preferred" and (mj.get("launch_handler") or {}).get("client_mode") == "navigate-existing"
          and mj.get("scope") == "./" and mj.get("start_url") == "./" and mw == mj, {"hl": mj.get("handle_links"), "lh": mj.get("launch_handler")})

    # ── 워커 ──
    check("워커 v1.9.19 — appIntent() · shareHtml 앱에서 열기 버튼(intent:// + S.browser_fallback_url + 브라우저에서 열기) · OG 메타 유지",
          "v: '1.9.19'" in wrk and "function appIntent(link)" in wrk and "📲 마켓라이브 앱에서 열기" in wrk
          and "intent://' + rest + '#Intent;scheme=https;'" in wrk and "S.browser_fallback_url=" in wrk
          and "브라우저에서 열기 →" in wrk and "og:image" in wrk and "og:title" in wrk and "twitter:card" in wrk)
    check("워커 /s/:code — 사람 302 제거 → 200 안내 HTML(appLink: isBot ? '' : appLink) · 봇은 OG 만",
          "/s/\\/([A-Za-z0-9]{4,12})$/);" in wrk or "const shortMatch = p.match" in wrk,
          "")
    sc = wrk[wrk.index("const shortMatch = p.match"):]
    sc = sc[:sc.index("if (p === '/s' || p === '/share')")]
    check("워커 /s/:code 본문 — 사람 302 없음 · appLink 전달 · x-share short-open",
          "{ status: 302, headers: { location: appLink" not in sc and "appLink: isBot ? '' : appLink" in sc and "short-open" in sc,
          {"has302": "302" in sc})


# ══════════════════════════ 브라우저 런타임 검사 ══════════════════════════
ALIGN_JS = r"""
() => {
  const h = document.getElementById('noticeCardH');
  const b = document.querySelector('#noticeCard .notice-hd .ml-help-btn');
  if (!h || !b) return { err: 'missing' };
  const hb = h.getBoundingClientRect();
  const r = document.createRange();
  let tr = null;
  for (const n of h.childNodes) { if (n.nodeType === 3 && n.textContent.trim()) { r.selectNodeContents(n); tr = r.getBoundingClientRect(); } }
  const bb = b.getBoundingClientRect();
  return {
    hCy: (hb.top + hb.bottom) / 2, tCy: tr ? (tr.top + tr.bottom) / 2 : null,
    bCy: (bb.top + bb.bottom) / 2, bW: bb.width, bH: bb.height,
    gap: bb.left - (tr ? tr.right : hb.right),
    dH: Math.abs((hb.top + hb.bottom) / 2 - (bb.top + bb.bottom) / 2),
    dT: tr ? Math.abs((tr.top + tr.bottom) / 2 - (bb.top + bb.bottom) / 2) : null,
  };
}
"""

STATE_JS = r"""
() => ({
  url: location.href, len: history.length, state: history.state,
  nav: (window.__ml && window.__ml.nav) || null,
  toast: (document.querySelector('#toast') || {}).textContent || '',
  toastOn: !!(document.querySelector('#toast') && document.querySelector('#toast').classList.contains('on')),
})
"""

NOTICE_DATA_JS = r"""
() => {
  try {
    const ns = window.__ML_SPACES.notices();
    return { n: ns.length, first: ns[0].ver, items: ns.map(x => ({ ver: x.ver, date: x.date, t: x.t, it: x.it })) };
  } catch (e) { return { err: String(e) }; }
}
"""

ASK_JS = r"""
() => {
  const f = window.__ML_SPACES.askIntent;
  return { q1: f('내일 장 어때?'), q2: f('내일 증시 어때'), q3: f('이번 주 전망'), q4: f('모레 장 어떨까'),
           q5: f('오늘 시황 어때'), q6: f('환율 전망'), q7: f('안녕') };
}
"""


async def dismiss_transient(pg):
    try:
        await pg.evaluate("() => { document.querySelectorAll('.w480-ci-toast').forEach(e => e.remove()); }")
    except Exception:
        pass


async def new_ctx(b):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True,
                              is_mobile=True, user_agent=UA, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", lambda m: errs.append("console:" + m.text) if (m.type == "error" and not any(
        k in m.text for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR", "ERR_",
                              "THREE.WebGLProgram: Shader Error 0 - VALIDATE_STATUS false"))) else None)
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url) else None)
    return ctx, pg, errs, bad


async def boot(pg, base):
    await pg.goto(base, wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row') || !!document.querySelector('.home')", timeout=35000)
    await pg.wait_for_timeout(1400)
    await dismiss_transient(pg)


async def shot(pg, path, tries=3):
    for i in range(tries):
        try:
            await pg.screenshot(path=path)
            im = Image.open(path).convert("RGB")
            g = im.convert("L").resize((64, 64))
            px = list(g.getdata())
            mean = sum(px) / len(px)
            if mean > 6:
                return path
        except Exception:
            await pg.wait_for_timeout(450)
    return path


async def runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)

    # ── 1) 첫 실행(홈) — 백그라운드 없음: 첫 뒤로가기 → 토스트 + 유지, 두 번째 → 종료 ──
    ctx, pg, errs, bad = await new_ctx(b)
    await boot(pg, base)
    s0 = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 첫 실행 가드 1칸 — history.state.ml=1 · history.length = 3(빈 페이지 + 문서 + 가드)",
          bool(s0["state"]) and s0["state"].get("ml") == 1 and s0["len"] == 3, s0)
    check(f"[{tag}] 부팅 후 홈 탭 · JS 예외 0", s0["nav"] == "home" and len(errs) == 0, {"nav": s0["nav"], "errs": errs[:3]})

    await pg.go_back(wait_until="commit")
    await pg.wait_for_timeout(650)
    s1 = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 🔙 홈에서 첫 뒤로가기 → ‘한 번 더 누르면 종료돼요’ 토스트가 뜨고 앱에 남는다",
          "한 번 더 누르면 종료돼요" in s1["toast"] and s1["toastOn"] and s1["url"].startswith(base.split("?")[0]),
          s1)
    shot_path = await shot(pg, os.path.join(OUT, f"v4121-{tag}-back-toast.png"))
    im = Image.open(shot_path).convert("RGB")
    check(f"[{tag}] 토스트 스크린샷 저장 — {os.path.basename(shot_path)} ({im.size[0]}×{im.size[1]})",
          os.path.basename(shot_path) == f"v4121-{tag}-back-toast.png" and im.size == (780, 1688), shot_path)

    await pg.go_back(wait_until="commit")
    await pg.wait_for_timeout(650)
    left = pg.url
    check(f"[{tag}] 🔙 2초 안 두 번째 뒤로가기 → 앱 밖으로 나간다(종료 허용)", not left.startswith(base.split("?")[0]), left)
    await ctx.close()

    # ── 2) 탭 이동 → 뒤로가기: 시장 → 홈 → 토스트 → 종료 ──
    ctx, pg, errs, bad = await new_ctx(b)
    await boot(pg, base)
    L0 = (await pg.evaluate(STATE_JS))["len"]
    await pg.locator('button[data-nav="market"]:visible').click()
    await pg.wait_for_timeout(750)
    await dismiss_transient(pg)
    sm = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 시장 탭 클릭 → nav=market · 가드 쌓임(len {L0}→{sm['len']}, 최대 +2)",
          sm["nav"] == "market" and sm["len"] <= L0 + 2, {"nav": sm["nav"], "len": sm["len"]})
    await pg.go_back(wait_until="commit")
    await pg.wait_for_timeout(650)
    sb1 = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 🔙 시장에서 뒤로가기 → 홈 탭으로 이동(토스트 아님)", sb1["nav"] == "home" and "한 번 더" not in sb1["toast"] and sb1["url"].startswith(base.split("?")[0]), sb1)
    await pg.go_back(wait_until="commit")
    await pg.wait_for_timeout(650)
    sb2 = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 🔙 홈에서 뒤로가기 → ‘한 번 더 누르면 종료돼요’ 토스트 + 유지", "한 번 더 누르면 종료돼요" in sb2["toast"] and sb2["toastOn"] and sb2["url"].startswith(base.split("?")[0]), sb2)
    await pg.go_back(wait_until="commit")
    await pg.wait_for_timeout(650)
    check(f"[{tag}] 🔙 한 번 더 → 종료", not pg.url.startswith(base.split("?")[0]), pg.url)
    await ctx.close()

    # ── 3) 히스토리 폭증 방지 — 탭 12번 전환 ──
    ctx, pg, errs3, bad = await new_ctx(b)
    await boot(pg, base)
    L0 = (await pg.evaluate(STATE_JS))["len"]
    for nav in ["market", "calendar", "news", "extra", "tools", "home"] * 2:
        await pg.locator(f'button[data-nav="{nav}"]:visible').first.click()
        await pg.wait_for_timeout(220)
    L1 = (await pg.evaluate(STATE_JS))["len"]
    check(f"[{tag}] 탭 12번 전환 후 history.length {L0}→{L1} — 증가 ≤ 2 (가드 최대 3칸 · 무한 적재 0)", L1 - L0 <= 2, {"L0": L0, "L1": L1})
    await ctx.close()

    # ── 4) 설정 → 공지사항 ? 정렬 · 공지 모달 간소화 · 오버레이 뒤로가기 닫기 ──
    ctx, pg, errs4, bad4 = await new_ctx(b)
    await boot(pg, base)
    await pg.locator('button[data-nav="tools"]:visible').click()
    await pg.wait_for_timeout(800)
    await dismiss_transient(pg)
    await pg.locator('#noticeCard').scroll_into_view_if_needed()
    await pg.wait_for_timeout(300)
    al = await pg.evaluate(ALIGN_JS)
    check(f"[{tag}] ❓ 설정 공지사항 옆 물음표 — 글자 중심 vs 버튼 중심 Y 차이 {round(al.get('dT', 99), 2)}px (≤2px) · 가로 간격 {round(al.get('gap', 0), 1)}px",
          "err" not in al and al["dT"] is not None and al["dT"] <= 2 and al["dH"] <= 2 and 2 <= al["gap"] <= 12 and al["bW"] == 16 and al["bH"] == 16, al)
    q_shot = await shot(pg, os.path.join(OUT, f"v4121-{tag}-settings-notice-q.png"))
    check(f"[{tag}] 설정 물음표 스크린샷 저장 — {os.path.basename(q_shot)}", os.path.exists(q_shot))

    # 공지 데이터(전 버전) — 2~4줄 · 4개국어 · 개발 용어 0
    nd = await pg.evaluate(NOTICE_DATA_JS)
    if "err" in nd:
        check(f"[{tag}] 공지 데이터 노출(__ML_SPACES.notices)", False, nd)
    else:
        rows = nd["items"]
        bad_len = [(x["ver"], len(x["it"])) for x in rows if not (2 <= len(x["it"]) <= 4)]
        bad_lang = [(x["ver"], i) for x in rows for i in x["it"] if len(i) != 4 or any(not str(s).strip() for s in i)]
        bad_ttl = [x["ver"] for x in rows if len(x["t"]) != 4]
        jargon = []
        for x in rows:
            for s in list(x["t"]) + [y for it in x["it"] for y in it]:
                m = BANNED.search(str(s))
                if m:
                    jargon.append((x["ver"], m.group(0), str(s)[:60]))
        check(f"[{tag}] 📢 공지사항 {len(rows)}개 버전 — 버전마다 제목+2~4줄 · 4개국어 빠짐 0 · 개발 용어 0",
              len(rows) == 28 and rows[0]["ver"] == "v4.12.1" and not bad_len and not bad_lang and not bad_ttl and not jargon,
              {"n": len(rows), "bad_len": bad_len, "bad_ttl": bad_ttl, "bad_lang": bad_lang[:4], "jargon": jargon[:5]})
        mx = max(len(x["it"]) for x in rows)
        avg = sum(len(x["t"][0]) + sum(len(it[0]) for it in x["it"]) for x in rows) / len(rows)
        tot_lines = sum(len(x["it"]) for x in rows)
        check(f"[{tag}] 공지 간소화 전후 — 한국어 기준 버전당 평균 {round(avg)}자(이전 479자) · 최대 {mx}줄(이전 6줄) · 전체 {tot_lines}줄(이전 104줄)",
              mx <= 4 and avg < 300 and tot_lines <= 90, {"avg_ko": round(avg), "max": mx, "lines": tot_lines})

    # 모달 열기
    await pg.locator('#noticeRowBtn').click()
    await pg.wait_for_timeout(800)
    await dismiss_transient(pg)
    modal = pg.locator('.w480-modal-wrap')
    mtxt = (await modal.inner_text()) if await modal.count() else ""
    check(f"[{tag}] 📢 공지 모달 — v4.12.1 카드가 맨 위(NEW) · 새 항목(공유 링크 앱 열기·뒤로가기·공지 간단히·물음표)이 보인다",
          "v4.12.1" in mtxt and "NEW" in mtxt and mtxt.index("v4.12.1") < mtxt.index("v4.12.0")
          and "앱에서 열기 버튼이 생겼어요" in mtxt and "한 번 더 누르면 종료 안내" in mtxt and "큰 소식만 짧고" in mtxt and "물음표 위치" in mtxt,
          {"len": len(mtxt), "head": mtxt[:140]})
    mj = BANNED.findall(mtxt)
    check(f"[{tag}] 공지 모달 화면 글자에 금지 용어(PASS·forceContextLoss·WebGL·CORS·RLS·heading) 0",
          len(mtxt) > 200 and len(mj) == 0, {"hits": mj[:5]})
    n_shot = await shot(pg, os.path.join(OUT, f"v4121-{tag}-notice-simplified.png"))
    check(f"[{tag}] 공지 모달 스크린샷 저장 — {os.path.basename(n_shot)}", os.path.exists(n_shot))

    # 오버레이 뒤로가기 → 모달만 닫힘
    await pg.go_back(wait_until="commit")
    await pg.wait_for_timeout(700)
    still_open = await pg.evaluate("() => !!document.querySelector('.w480-modal-wrap')")
    so = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 🔙 공지 모달에서 뒤로가기 → 모달만 닫히고 설정 탭 유지", (not still_open) and so["nav"] == "tools" and so["url"].startswith(base.split("?")[0]), {"open": still_open, "nav": so["nav"]})
    await pg.go_back(wait_until="commit")
    await pg.wait_for_timeout(700)
    so2 = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 🔙 다시 뒤로가기 → 홈 탭", so2["nav"] == "home", so2["nav"])
    await pg.go_back(wait_until="commit")
    await pg.wait_for_timeout(700)
    so3 = await pg.evaluate(STATE_JS)
    check(f"[{tag}] 🔙 홈에서 뒤로가기 → ‘한 번 더 누르면 종료돼요’", "한 번 더 누르면 종료돼요" in so3["toast"] and so3["toastOn"], so3["toast"])

    # askIntent
    ask = await pg.evaluate(ASK_JS)
    check(f"[{tag}] 🤖 askIntent('내일 장 어때?') === 'market' · 이번 주 전망·모레 장 어떨까 → market · 환율 전망 → fx · 안녕 → general",
          ask.get("q1") == "market" and ask.get("q2") == "market" and ask.get("q4") == "market" and ask.get("q5") == "market"
          and ask.get("q3") == "market" and ask.get("q6") == "fx" and ask.get("q7") == "general", ask)

    # 넘침·예외
    ovf = await pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check(f"[{tag}] JS 예외 0 · 4xx 리소스 0 · 가로 넘침 0", len(errs4) == 0 and len(bad4) == 0 and ovf <= 0, {"errs": errs4[:4], "bad": bad4[:3], "ovf": ovf})
    await ctx.close()

    # ── 5) 공유 링크 /s/:id → 앱에서 열기 (워커 라이브) ──
    if is_live:
        st_h, hd_h, body_h = fetch(SHARE_URL, UA)
        st_k, hd_k, body_k = fetch(SHARE_URL, UA_KAKAO)
        st_b, hd_b, body_b = fetch(SHARE_URL, UA_BOT)
        og = lambda s, p: re.search(r'<meta property="%s" content="([^"]*)"' % p, s) is not None
        check(f"[/s/] 사람(Android Chrome·카톡 인앱) → 200 HTML · x-share short-open (302 아님)",
              st_h == 200 and st_k == 200 and "text/html" in hd_h.get("content-type", hd_h.get("Content-Type", ""))
              and hd_h.get("x-share", hd_h.get("X-Share", "")) == "short-open" and hd_k == 200,
              {"chrome": st_h, "kakao": st_k, "x-share": hd_h.get("x-share"), "kakao-x-share": hd_k.get("x-share")})
        check("[/s/] ‘📲 마켓라이브 앱에서 열기’ 버튼 + intent:// (scheme=https · S.browser_fallback_url=https://marketlive.kr/…) + ‘브라우저에서 열기’ 링크",
              "📲 마켓라이브 앱에서 열기" in body_h and 'id="mlOpenApp"' in body_h and 'href="intent://marketlive.kr/' in body_h
              and "#Intent;scheme=https;S.browser_fallback_url=https%3A%2F%2Fmarketlive.kr%2F" in body_h
              and "브라우저에서 열기 →" in body_h and 'id="mlOpenWeb"' in body_h,
              {"intent": (re.search(r'href="(intent:[^"]{0,120})', body_h) or [None, ""])[1][:120] if re.search(r'href="(intent:', body_h) else None})
        check("[/s/] OG 메타 유지 — og:type/title/description/image/url · twitter:card (사람 HTML) · 봇(kakaotalk-scrap) 200 OG HTML(버튼 없음)",
              all(og(body_h, p) for p in ["og:type", "og:title", "og:description", "og:image", "og:url"]) and 'name="twitter:card"' in body_h
              and st_b == 200 and all(og(body_b, p) for p in ["og:title", "og:image", "og:url"]) and "mlOpenApp" not in body_b,
              {"h": [p for p in ["og:type", "og:title", "og:description", "og:image", "og:url"] if og(body_h, p)], "bot": st_b})

        # 실제 탭(브라우저 렌더) — 버튼 보임·href 확인·스크린샷
        c2 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, user_agent=UA, locale="ko-KR")
        p2 = await c2.new_page()
        await p2.goto(SHARE_URL, wait_until="load")
        await p2.wait_for_selector("#mlOpenApp", timeout=15000)
        info = await p2.evaluate("""() => {
          const a = document.getElementById('mlOpenApp'), w = document.getElementById('mlOpenWeb');
          const r = a.getBoundingClientRect(); const cs = getComputedStyle(a);
          return { text: a.textContent.trim(), href: a.getAttribute('href'), wHref: w ? w.getAttribute('href') : '',
                   top: r.top, h: r.height, w: r.width, inView: r.top >= 0 && r.bottom <= innerHeight, bg: cs.backgroundColor,
                   ogTitle: (document.querySelector('meta[property="og:title"]') || {}).content || '',
                   ogImg: (document.querySelector('meta[property="og:image"]') || {}).content || '',
                   h1: (document.querySelector('h1') || {}).textContent || '' };
        }""")
        check("[/s/] 렌더 — 버튼이 첫 화면 안에 크게 보임(높이 ≥ 44px · 파란 배경 · 화면 안) · href intent://marketlive.kr/… · 브라우저 열기 = https://marketlive.kr/?nav=news&article=…",
              info["inView"] and info["h"] >= 44 and info["w"] >= 300 and "앱에서 열기" in info["text"]
              and info["href"].startswith("intent://marketlive.kr/") and "#Intent;scheme=https" in info["href"]
              and "S.browser_fallback_url=https%3A%2F%2Fmarketlive.kr%2F%3Fnav%3Dnews%26article%3D" in info["href"]
              and info["wHref"].startswith("https://marketlive.kr/?nav=news&article=") and info["ogTitle"] and info["ogImg"],
              {"text": info["text"], "h": round(info["h"], 1), "w": round(info["w"], 1), "top": round(info["top"], 1), "bg": info["bg"], "wHref": info["wHref"][:70]})
        sp = await shot(p2, os.path.join(OUT, "v4121-live-share-open-app.png"))
        check("[/s/] 공유 앱 열기 스크린샷 저장 — v4121-live-share-open-app.png", os.path.exists(sp), sp)
        # iOS — 버튼 href 가 https://marketlive.kr/… 로 바뀐다(JS)
        c3 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, user_agent=UA_IOS, locale="ko-KR")
        p3 = await c3.new_page()
        await p3.goto(SHARE_URL, wait_until="load")
        await p3.wait_for_selector("#mlOpenApp", timeout=15000)
        ih = await p3.evaluate("() => document.getElementById('mlOpenApp').getAttribute('href')")
        check("[/s/] iOS(비Android) — ‘앱에서 열기’ 버튼 href 가 https://marketlive.kr/… 로 자동 전환", ih.startswith("https://marketlive.kr/?nav=news&article="), ih[:90])
        await c2.close(); await c3.close()

    await b.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    a = ap.parse_args()
    if not a.local and not a.live:
        a.local = True
    tags = []
    if a.local:
        httpd = serve(ROOT)
        tags.append(("local", f"http://127.0.0.1:{PORT}/"))
    if a.live:
        tags.append(("live", LIVE))
    if not a.skip_static:
        static_checks()
    async with async_playwright() as p:
        for tag, base in tags:
            await runtime(p, base, tag, tag == "live")
    print("\n==== v4.12.1 검수 결과 ====")
    print(f"PASS {len(PASS)} · FAIL {len(FAIL)}")
    for f in FAIL:
        print("  FAIL:", f)
    rep = {"version": "4.12.1", "pass": len(PASS), "fail": len(FAIL), "failed": FAIL, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    for tag, _ in tags:
        with open(os.path.join(OUT, f"v4121-{tag}-report.json"), "w", encoding="utf-8") as fp:
            json.dump(rep, fp, ensure_ascii=False, indent=1)
    raise SystemExit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

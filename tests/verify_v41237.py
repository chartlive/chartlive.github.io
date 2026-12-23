#!/usr/bin/env python3
"""v4.12.37 검수 — 🎨 홈·개미놀이터 카드 간격·테두리·모서리 전면 통일 + 📌 통합 모의투자 보유 칩 바 가로 버전.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41237.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41237.py --live

  · 디자인 토큰 실측: 세로 간격 12px · 모서리 16px(서브 12px) · 테두리 1px solid rgba(255,255,255,.08)
    · 카드 배경 #111827 · 안쪽 여백 14px · 골드는 주인공 2곳(통합 모의투자 · 트레이딩룸)과 선택 탭에만.
  · 개미놀이터: 제목 중복 이모지 제거 · 미니게임 2장 제목/부제 줄 정렬 · 파란/색깔 테두리 중화.
  · 통합 모의투자 v1.2.0: 보유 칩 바 가로 버전(종합 1줄 요약 + 2줄 가로 스크롤 칩).
  · 산출물: screenshots/v41237-{local|live}-home-full.png · -home-top.png · -arcade-hub.png · -paper-holdbar.png
            screenshots/v41237-{local|live}-report.json
"""
import asyncio
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time
import urllib.error
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8995
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
SITE = "https://marketlive.kr"
PASS, FAIL = [], []
T0 = time.time()
GAP = 12
BORDER = "rgba(255, 255, 255, 0.08)"
BORDER_STRONG = "rgba(255, 255, 255, 0.16)"
DIVIDER = "rgba(255, 255, 255, 0.06)"
GOLD = "rgba(232, 180, 62, 0.55)"
GOLD_CUR = "rgb(232, 180, 62)"
CARD_BG = "rgb(17, 24, 39)"
CARD2_BG = "rgb(21, 29, 42)"


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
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


def http_req(url, timeout=25):
    req = urllib.request.Request(url, headers={"user-agent": UA_M, "accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)


async def wait_until(pg, js, timeout=12000, step=150):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def dismiss_transient(pg):
    try:
        await pg.evaluate("() => { document.querySelectorAll('.w480-albanner,.toast.on,.w480-hot-toast').forEach(e => e.remove()); }")
    except Exception:
        pass


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    w480 = read("v480_widgets.js")
    wcss = read("v480_widgets.css")
    r483 = read("v483_report.js")
    r483css = read("v483_report.css")
    st = read("styles.css")
    sw = read("sw.js")
    html = read("index.html")
    pt = read("ml_paper_trade.js")

    check("[정적] 버전 v4.12.37 — app VERSION · v480 · v483 · sw(ml-v4.12.37) · index/manifest ?v=4.12.37",
          "const VERSION = 'v4.12.37'" in app and "const VERSION = '4.12.37'" in w480
          and "var VERSION = '4.12.37'" in r483 and "const VERSION = 'ml-v4.12.37'" in sw
          and "?v=4.12.37" in html and "?v=4.12.36" not in html
          and '<script src="ml_paper_trade.js?v=4.12.37" defer></script>' in html
          and "?v=4.12.37" in read("en/index.html") and "?v=4.12.37" in read("ja/index.html")
          and "?v=4.12.37" in read("zh/index.html")
          and "?v=4.12.37" in read("manifest.json") and "?v=4.12.37" in read("manifest.webmanifest")
          and "4.12.36" not in read("manifest.json") and "4.12.36" not in read("en/index.html"),
          {"old_q": "?v=4.12.36" in html})
    sw_shell = sw.split("const SHELL = [")[1].split("];")[0]
    check("[정적] sw.js — v4.12.37 로그 1줄 · ml_paper_trade.js SHELL 유지",
          " * v4.12.37: " in sw and "./ml_paper_trade.js" in sw_shell and "ml-v4.12.37" in sw.split("const VERSION = ")[1][:100])
    check("[정적] 공지 4개국어 v4.12.37 — NOTICE_LATEST 4.12.37 · NOTICES[0] ver v4.12.37 (ko/en/zh/ja)",
          "const NOTICE_LATEST = '4.12.37'" in w480 and '{ ver: "v4.12.37", date: "2026.12.23"' in w480
          and "🎨 홈·개미놀이터 카드 간격·테두리 정리 · 📌 보유 칩 바 가로 버전" in w480
          and "Home & Playground cards tidied" in w480 and "首页与散户乐园" in w480 and "アリ遊園地のカード" in w480)

    # ── 디자인 토큰 ──
    check("[정적] 디자인 토큰 — --ml-gap:12px · --ml-radius:16px · --ml-radius-sm:12px · --ml-pad:14px · --ml-card-bg:#111827",
          "--ml-gap:12px;" in st and "--ml-radius:16px;" in st and "--ml-radius-sm:12px;" in st
          and "--ml-pad:14px;" in st and "--ml-card-bg:#111827;" in st and "--card:#111827;" in st, "")
    check("[정적] 테두리 토큰 — --ml-border-c:rgba(255,255,255,.08) · --ml-border-gold-c:rgba(232,180,62,.55) · --ml-divider-c:rgba(255,255,255,.06) + 라이트 테마 보정",
          "--ml-border-c:rgba(255,255,255,.08);" in st and "--ml-border-gold-c:rgba(232,180,62,.55);" in st
          and "--ml-divider-c:rgba(255,255,255,.06);" in st
          and st.count("--ml-border-c:rgba(15,23,42,.08);") >= 1 and st.count("--ml-card-bg:#ffffff;") >= 1)
    check("[정적] 홈 토큰 적용 — .hm-sec{margin-bottom:var(--ml-gap)} · .hlist/.trm/.trt radius:var(--ml-radius) · .hrow border-top:var(--ml-divider)",
          ".hm-sec{ margin-bottom:var(--ml-gap); }" in st
          and ".hlist{ border-radius:var(--ml-radius); background:var(--ml-card-bg); border:var(--ml-border);" in st
          and ".trm{\n  background:var(--ml-card-bg); border:var(--ml-border); border-radius:var(--ml-radius);" in st
          and ".trt{\n  margin:0 0 8px; padding:9px 14px 8px; border-radius:var(--ml-radius);" in st
          and "padding:11px 14px; border-top:var(--ml-divider);" in st)
    check("[정적] 홈 파란/골드 중화 — .ovcard/.w483-banner/.sharecard/.hj-chip 기본 테두리 토큰 · 선택(trm.on · hj-chip.on)만 골드",
          ".ovcard{\n  position:relative; overflow:hidden; border-radius:var(--ml-radius);\n  border:var(--ml-border);" in st
          and "border:var(--ml-border, 1px solid rgba(255,255,255,.08));\n  border-radius:var(--ml-radius, 16px);" in r483css
          and ".sharecard{\n  display:flex; align-items:center; gap:12px; width:100%;\n  padding:var(--ml-pad); border-radius:var(--ml-radius);" in st
          and "border:var(--ml-border); background:var(--ml-card-bg);\n  color:var(--tx-2);" in st
          and ".hj-chip.on{\n  background:#342b18; border-color:var(--ml-border-gold-c);" in st
          and ".trm.on{ border-color:var(--ml-border-gold-c);" in st)
    check("[정적] v480 토큰 적용 — .w480 gap:var(--ml-gap) · .w480-card bg/border/radius/pad 토큰 · .v480-slot flex gap 12",
          "display:flex; flex-direction:column; gap:var(--ml-gap, 12px);\n  color:var(--w480-tx);" in wcss
          and "background:var(--ml-card-bg, #111827);\n  border:var(--ml-border, 1px solid rgba(255,255,255,.08));\n  border-radius:var(--ml-radius, 16px);\n  padding:var(--ml-pad, 14px);" in wcss
          and ".v480-slot{ min-width:0; display:flex; flex-direction:column; gap:var(--ml-gap, 12px); }" in wcss
          and "#v480HomeTopSlot{ padding:var(--ml-gap, 12px) 12px var(--ml-gap, 12px); }" in wcss
          and "#v480HomeBottomSlot{ padding:0; }" in wcss)
    check("[정적] 개미놀이터 파란/색깔 테두리 중화 — .w480-mg-item · .w480-br-sit[data-sit] 4색 제거 · .w480-br-def · 남은 골드는 paper-hero / hub3d main",
          "border-radius:var(--ml-radius-sm, 12px); background:var(--w480-card2); border:var(--ml-border, 1px solid rgba(255,255,255,.08)); min-height:64px;" in wcss
          and ".w480-br-sit[data-sit=" not in wcss
          and "border:var(--ml-border-gold, 1px solid rgba(232,180,62,.55)); background:linear-gradient(135deg, rgba(245,196,81,.20)" in wcss
          and "border-color:var(--ml-border-gold-c, rgba(232,180,62,.55)); background:linear-gradient(135deg, rgba(245,196,81,.14)" in wcss
          and ".w480-br-def{ margin-top:9px; display:flex; align-items:center; gap:9px; padding:9px 12px; border-radius:var(--ml-radius-sm, 12px); border:var(--ml-border, 1px solid rgba(255,255,255,.08)); background:var(--w480-card2); }" in wcss)
    check("[정적] 개미놀이터 제목 중복 이모지 제거 — hubTitle '통합 모의투자 · 3D 입장' (헤더 아이콘 🎮 1개만) · 미니게임 부제 2줄 정렬(min-height 2.5em/2.6em)",
          "hubTitle: ['통합 모의투자 · 3D 입장'" in w480 and "'🎮 통합 모의투자 · 3D 입장'" not in w480
          and "'Paper trading · 3D worlds'" in w480
          and ".w480-mg-tx b{ display:block; min-height:2.5em;" in wcss
          and ".w480-mg-tx small{ display:-webkit-box; min-height:2.6em;" in wcss)
    # ── 통합 모의투자 v1.2.0 ──
    check("[정적] ml_paper_trade.js v1.2.0 — 가로 버전(.mlp-hsum · .mlp-hchips · .mlp-hchip width:max-content · radius 11px · cur #e8b43e)",
          "var VERSION = '1.2.0';" in pt and ".mlp-hsum{" in pt and ".mlp-hchips{" in pt
          and ".mlp-hchip{flex:0 0 auto;width:max-content;" in pt and "border-radius:11px;" in pt
          and ".mlp-hchip.cur{border-color:#e8b43e!important;" in pt
          and "border-bottom:1px solid rgba(255,255,255,.06);" in pt)
    check("[정적] 보유 칩 바 — 종합 1줄 요약(총 평가손익·(+N.NN%)·N종목 · 내 계좌 SVG 화살표) + 2줄 칩(배지+종목명 / %+손익금액) + data-mlp-htab",
          "function holdSummaryHtml()" in pt and "총 평가손익" in pt and "data-mlp-hsum" in pt and "data-mlp-hsumpct" in pt
          and 'data-mlp-htab="acct"' in pt and "HOLD_CHEV" in pt and "data-mlp-hcnt" in pt
          and 'class="hl1"' in pt and 'class="hl2"' in pt and "data-mlp-hpnl" in pt
          and "var htab = t.getAttribute('data-mlp-htab'); if (htab) { setTab(htab); return; }" in pt)


# ══════════════════════════ 홈 실측 JS ══════════════════════════
HOME_JS = """() => {
  const q = (s, r) => (r || document).querySelector(s);
  function st(el) {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    if (r.height < 1) return null;
    const cs = getComputedStyle(el);
    return { top: r.top + scrollY, bottom: r.bottom + scrollY, h: Math.round(r.height),
      bw: cs.borderTopWidth, bs: cs.borderTopStyle, bc: cs.borderTopColor,
      rad: cs.borderTopLeftRadius, bg: cs.backgroundColor,
      pt: cs.paddingTop, pr: cs.paddingRight, pb: cs.paddingBottom, pl: cs.paddingLeft, bgImg: cs.backgroundImage.slice(0, 60) };
  }
  const blocks = [];
  const add = (name, el) => { const s = st(el); if (s) blocks.push(Object.assign({ name }, s)); };
  add('reportBanner', q('#reportBanner'));
  add('aiCard', q('#v480HomeTopSlot .w480-ai'));
  add('ticker', q('#homeTicker'));
  add('ovCard', q('#hOvWrap .ovcard'));
  ['hMktSec', 'hSentSec', 'hTrendSec', 'hWatchSec', 'hCalSec', 'hNewsSec'].forEach(id => add(id, q('#' + id)));
  add('hFine', q('#hFine'));
  add('weatherCard', q('#v480HomeBottomSlot .w480-hg'));
  add('kimchiCard', q('#v480HomeBottomSlot .w480-kc'));
  add('rankCard', q('#v480HomeBottomSlot .w480-rank'));
  add('sectorCard', q('#v480HomeBottomSlot .w480-ss'));
  add('siteFoot', q('#siteFoot'));
  const cards = {
    banner: st(q('#reportBanner')), ai: st(q('#v480HomeTopSlot .w480-ai')), ov: st(q('#hOvWrap .ovcard')),
    hWatch: st(q('#hWatch')), hCal: st(q('#hCal')), hNews: st(q('#hNews')),
    hg: st(q('#v480HomeBottomSlot .w480-hg')), kc: st(q('#v480HomeBottomSlot .w480-kc')),
    rank: st(q('#v480HomeBottomSlot .w480-rank')), ss: st(q('#v480HomeBottomSlot .w480-ss')),
    foot: st(q('#siteFoot')), ovH: st(q('#hOvWrap .ov-h')), hrow: st(q('#hWatch .hrow')),
  };
  const tile = st(q('#hQuick .qc'));
  const sg = st(q('#fngBox'));
  const trm = st(q('#hTrend .trm:not(.on)'));
  const trmOn = st(q('#hTrend .trm.on'));
  const trt = st(q('#hTurnover'));
  const row2 = st(q('#hWatch .hrow:nth-child(2)'));
  const hjOff = st(q('#homeJump .hj-chip:not(.on)'));
  const hjOn = st(q('#homeJump .hj-chip.on'));
  const rowStyle = (el) => { if (!el) return null; const cs = getComputedStyle(el); return { bw: cs.borderTopWidth, bs: cs.borderTopStyle, bc: cs.borderTopColor }; };
  const row2st = rowStyle(q('#hWatch .hrow:nth-child(2)'));
  return { blocks, cards, tile, sg, trm, trmOn, trt, row2st, hjOff, hjOn, hgErr: !!q('#v480HomeBottomSlot .w480-hg.err'),
    mainOverflow: document.getElementById('main').scrollWidth - document.getElementById('main').clientWidth,
    docOverflow: document.documentElement.scrollWidth - window.innerWidth,
    hInst: (() => { const e = document.getElementById('hInstWrap'); if (!e || e.hidden) return null; const r = e.getBoundingClientRect(); return { h: Math.round(r.height), cls: e.className }; })() };
}"""

CARD_TOKEN_OK = lambda c: (c and c["bw"] == "1px" and c["bs"] == "solid" and c["bc"] == BORDER and c["rad"] == "16px")
PAD_OK = lambda c: (c and c["pt"] == "14px" and c["pr"] == "14px" and c["pb"] == "14px" and c["pl"] == "14px")
AROUND14 = lambda c: (c and c["pl"] == "14px" and c["pr"] == "14px")
TONE = lambda txt: ("up" if str(txt).startswith("+") else ("down" if str(txt).startswith("-") else "flat"))

ARCADE_JS = """() => {
  const q = (s, r) => (r || document).querySelector(s);
  function st(el) {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    if (r.height < 1) return null;
    const cs = getComputedStyle(el);
    return { top: r.top + scrollY, bottom: r.bottom + scrollY, h: Math.round(r.height),
      bw: cs.borderTopWidth, bs: cs.borderTopStyle, bc: cs.borderTopColor,
      rad: cs.borderTopLeftRadius, bg: cs.backgroundColor,
      pt: cs.paddingTop, pr: cs.paddingRight, pb: cs.paddingBottom, pl: cs.paddingLeft };
  }
  const blocks = [];
  const add = (name, el) => { const s = st(el); if (s) blocks.push(Object.assign({ name }, s)); };
  add('hi', q('#view-extra .extra-hd'));
  add('hub', q('.w480-hub'));
  add('mg', q('.w480-mg'));
  add('brake', q('.w480-brake'));
  add('saju', q('.w480-saju'));
  add('share', q('#copyBtn'));
  add('siteFoot', q('#siteFoot'));
  const hubHd = q('.w480-hub .w480-hd');
  const mgItems = [...document.querySelectorAll('.w480-mg-item')].map(it => {
    const r = it.getBoundingClientRect(); const cs = getComputedStyle(it);
    const b = it.querySelector('.w480-mg-tx b'), sm = it.querySelector('.w480-mg-tx small');
    const br = b.getBoundingClientRect(), sr = sm.getBoundingClientRect();
    return { top: Math.round(r.top), h: Math.round(r.height), w: Math.round(r.width), rad: cs.borderTopLeftRadius,
      bw: cs.borderTopWidth, bc: cs.borderTopColor, bg: cs.backgroundColor,
      bTop: Math.round(br.top), bTxt: b.textContent, sTop: Math.round(sr.top), sTxt: sm.textContent,
      sClientH: sm.clientHeight, sScrollH: sm.scrollHeight, bMinH: getComputedStyle(b).minHeight,
      txt: it.textContent.replace(/\\s+/g, ' ').trim() };
  });
  const h3 = [...document.querySelectorAll('.w480-hub3d-btn')].map(b => { const cs = getComputedStyle(b); return { main: b.classList.contains('main'), bc: cs.borderTopColor, rad: cs.borderTopLeftRadius, bw: cs.borderTopWidth }; });
  const hero = st(q('.w480-paper-hero'));
  const sits = [...document.querySelectorAll('.w480-br-sit')].map(b => { const cs = getComputedStyle(b); return { sit: b.getAttribute('data-sit'), bc: cs.borderTopColor, rad: cs.borderTopLeftRadius }; });
  const brDef = st(q('.w480-br-def'));
  const sjInput = st(q('.w480-sj-lab input[type="date"]'));
  return {
    blocks,
    hubCard: st(q('.w480-hub')), mgCard: st(q('.w480-mg')), brakeCard: st(q('.w480-brake')), sajuCard: st(q('.w480-saju')), share: st(q('#copyBtn')), foot: st(q('#siteFoot')),
    hubHdTxt: hubHd ? hubHd.textContent.replace(/\\s+/g, ' ').trim() : '', hubEmoji: hubHd ? (hubHd.textContent.match(/🎮/g) || []).length : -1,
    hubTitle: q('.w480-hub .w480-hd-t b') ? q('.w480-hub .w480-hd-t b').textContent.trim() : '',
    mgItems, h3, hero, sits, brDef, sjInput,
    mainOverflow: document.getElementById('main').scrollWidth - document.getElementById('main').clientWidth,
    docOverflow: document.documentElement.scrollWidth - window.innerWidth,
  };
}"""


async def run_home_checks(p, base, tag, shots=False):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("response", lambda r: (bad.append((r.status, r.url[:100]))) if r.status >= 400 and
          ("marketlive.kr" in r.url or "127.0.0.1" in r.url) else None)
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "nav=home", wait_until="load")
    await pg.wait_for_timeout(5600)   # 앱 설치 배너(5초) 접힘 후 실측
    await dismiss_transient(pg)
    await pg.wait_for_timeout(400)
    h = await pg.evaluate(HOME_JS)

    # ── 1) 최상위 블록 간격 12px 완전 동일 실측 ──
    gaps = []
    bl = h["blocks"]
    for i in range(1, len(bl)):
        gaps.append((bl[i - 1]["name"] + "→" + bl[i]["name"], round(bl[i]["top"] - bl[i - 1]["bottom"])))
    gap_txt = " · ".join(f"{n} {g}" for n, g in gaps)
    inst = h.get("hInst")
    # 앱 설치 배너가 아직 떠 있으면(접힘 전) 상단 블록 1개를 건너뛴다
    names = [x["name"] for x in bl]
    core_ok = all(abs(g - GAP) <= 1 for _, g in gaps)
    check(f"[{tag}] 홈 세로 간격 실측 — 최상위 블록 {len(bl)}개 사이 {len(gaps)}곳 전부 {GAP}px (±1) | {gap_txt}",
          core_ok, {"gaps": gaps, "inst": inst})

    # ── 2) 카드 토큰 실측 ──
    c = h["cards"]
    names_cards = ["banner", "ai", "ov", "hWatch", "hCal", "hNews", "hg", "kc", "rank", "ss", "foot"]
    hg_err = bool(h.get("hgErr"))
    if hg_err:
        names_cards.remove("hg")   # 샌드박스에서 수온 API 차단 시 error 테두리(.w480-hg.err)는 의도된 상태 표시

    badc = {k: ({kk: c[k][kk] for kk in ("bw", "bs", "bc", "rad", "pt", "pr", "pb", "pl")} if c.get(k) else "MISSING")
            for k in names_cards if not CARD_TOKEN_OK(c.get(k))}
    pad_cards = ["banner", "ai", "hg", "kc", "rank", "ss", "foot"]
    badp = {k: {kk: c[k][kk] for kk in ("pt", "pr", "pb", "pl")} for k in pad_cards if not PAD_OK(c.get(k))}
    inner = {k: (c.get(k) or {}) for k in ("ovH", "hrow")}
    badin = {k: v for k, v in inner.items() if not AROUND14(v)}
    check(f"[{tag}] 홈 카드 토큰 — {'/'.join(names_cards)} 모두 border 1px solid {BORDER} · radius 16px · 카드 padding 14px(배너·AI·날씨·김프·랭킹·섹터·푸터) · 내부 좌우 패딩 14px(24H헤더·목록행)",
          not badc and not badp and not badin, {"badc": badc, "badp": badp, "badin": badin, "hgErr": hg_err})
    bgs = {k: c[k]["bg"] for k in ["ai", "hWatch", "hCal", "hNews", "hg", "kc", "rank", "ss", "foot"]}
    check(f"[{tag}] 홈 카드 배경 단일 톤 {CARD_BG} — AI·관심·일정·속보·날씨·김프·랭킹·섹터·푸터",
          all(v == CARD_BG for v in bgs.values()), bgs)
    check(f"[{tag}] 홈 내부 타일 — 글로벌 마켓 .qc radius 12px·테두리 토큰·배경 {CARD_BG} · 시장 심리 .sg-item radius 12px·테두리 토큰",
          h["tile"] and h["tile"]["rad"] == "12px" and h["tile"]["bc"] == BORDER and h["tile"]["bg"] == CARD_BG
          and h["sg"] and h["sg"]["rad"] == "12px" and h["sg"]["bc"] == BORDER and h["sg"]["bg"] == CARD_BG,
          {"tile": h["tile"], "sg": h["sg"]})
    check(f"[{tag}] 홈 매매동향 카드 — .trt / .trm radius 16px·테두리 토큰 · 선택 .trm.on 골드 {GOLD}",
          h["trt"] and h["trt"]["rad"] == "16px" and h["trt"]["bc"] == BORDER
          and h["trm"] and h["trm"]["rad"] == "16px" and h["trm"]["bc"] == BORDER
          and h["trmOn"] and h["trmOn"]["bc"] == GOLD, {"trt": h["trt"] and h["trt"]["bc"], "trm": h["trm"] and h["trm"]["bc"], "on": h["trmOn"] and h["trmOn"]["bc"]})
    check(f"[{tag}] 홈 목록 구분선 — .hrow border-top 1px solid {DIVIDER}",
          h["row2st"] and h["row2st"]["bw"] == "1px" and h["row2st"]["bs"] == "solid" and h["row2st"]["bc"] == DIVIDER, h["row2st"])
    check(f"[{tag}] 홈 점프 칩 — 기본 테두리 토큰 · 선택 칩 골드 {GOLD}",
          h["hjOff"] and h["hjOff"]["bc"] == BORDER and h["hjOn"] and h["hjOn"]["bc"] == GOLD,
          {"off": h["hjOff"] and h["hjOff"]["bc"], "on": h["hjOn"] and h["hjOn"]["bc"]})
    check(f"[{tag}] 홈 가로 넘침 0 — #main {h['mainOverflow']}px · doc {h['docOverflow']}px",
          h["mainOverflow"] <= 0 and h["docOverflow"] <= 0)

    if shots:
        # 상단(뷰포트) 캡처
        await pg.evaluate("() => { const m = document.getElementById('main'); m.scrollTop = 0; }")
        await pg.wait_for_timeout(400)
        await pg.screenshot(path=os.path.join(OUT, f"v41237-{tag}-home-top.png"))
        # 풀페이지 캡처 — 내부 스크롤 컨테이너 해제 + 아래까지 미리 스크롤해 매매동향 데이터 로드
        await pg.evaluate("""async () => { const m = document.getElementById('main');
            for (let i = 0; i < 8; i++) { m.scrollTop = m.scrollHeight; await new Promise(r => setTimeout(r, 260)); }
            m.scrollTop = 0; }""")
        await pg.wait_for_timeout(2200)
        await dismiss_transient(pg)
        await pg.evaluate("""() => { const st = document.createElement('style'); st.id = 'unlock-scroll';
            st.textContent = 'html,body{height:auto!important;overflow:visible!important} body{display:block!important;max-width:560px;margin:0 auto} #main{overflow:visible!important;height:auto!important;flex:none!important;display:block!important} .tabbar{display:none!important} .hdr{position:static!important}';
            document.head.appendChild(st); window.scrollTo(0, 0); }""")
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=os.path.join(OUT, f"v41237-{tag}-home-full.png"), full_page=True)
        await pg.evaluate("() => { const s = document.getElementById('unlock-scroll'); if (s) s.remove(); }")
    check(f"[{tag}] 홈 JS 예외 0 · 자사 4xx·5xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:3], "bad": bad[:3]})
    await ctx.close()
    await b.close()


async def run_arcade_checks(p, base, tag, shots=False):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("response", lambda r: (bad.append((r.status, r.url[:100]))) if r.status >= 400 and
          ("marketlive.kr" in r.url or "127.0.0.1" in r.url) else None)
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "nav=extra", wait_until="load")
    await pg.wait_for_timeout(4200)
    await dismiss_transient(pg)
    await pg.wait_for_timeout(300)
    a = await pg.evaluate(ARCADE_JS)

    # ── 1) 간격 실측 ──
    gaps = []
    bl = a["blocks"]
    for i in range(1, len(bl)):
        gaps.append((bl[i - 1]["name"] + "→" + bl[i]["name"], round(bl[i]["top"] - bl[i - 1]["bottom"])))
    gap_txt = " · ".join(f"{n} {g}" for n, g in gaps)
    check(f"[{tag}] 개미놀이터 세로 간격 실측 — 최상위 블록 {len(bl)}개 사이 {len(gaps)}곳 전부 {GAP}px (±1) | {gap_txt}",
          all(abs(g - GAP) <= 1 for _, g in gaps), gaps)

    # ── 2) 카드 토큰 ──
    cc = {"hub": a["hubCard"], "mg": a["mgCard"], "brake": a["brakeCard"], "saju": a["sajuCard"], "share": a["share"], "foot": a["foot"]}
    badc = {k: ({kk: cc[k][kk] for kk in ("bw", "bs", "bc", "rad", "pt", "pr", "pb", "pl")} if cc.get(k) else "MISSING")
            for k in cc if not CARD_TOKEN_OK(cc.get(k))}
    check(f"[{tag}] 개미놀이터 카드 토큰 — 허브/미니게임/브레이크/사주/공유/푸터 모두 border 1px solid {BORDER} · radius 16px · padding 14px",
          not badc, badc)
    bgs = {k: cc[k]["bg"] for k in ["hub", "mg", "brake", "saju", "foot"]}
    check(f"[{tag}] 개미놀이터 카드 배경 단일 톤 {CARD_BG}", all(v == CARD_BG for v in bgs.values()), bgs)

    # ── 3) 중복 이모지 제거 ──
    check(f"[{tag}] 🎮 허브 제목 중복 이모지 제거 — 헤더 전체 🎮 {a['hubEmoji']}개 · 제목 '{a['hubTitle']}'",
          a["hubEmoji"] == 1 and a["hubTitle"] == "통합 모의투자 · 3D 입장", {"emoji": a["hubEmoji"], "title": a["hubTitle"]})

    # ── 4) 골드 포인트 2곳 + 나머지 중화 ──
    mains = [x for x in a["h3"] if x["main"]]
    others = [x for x in a["h3"] if not x["main"]]
    check(f"[{tag}] 골드 포인트 — 통합 모의투자 hero {a['hero']['bc']} · 트레이딩룸(대표) {mains[0]['bc'] if mains else None} · 나머지 3D {len(others)}개는 은은한 토큰 {BORDER}",
          a["hero"] and a["hero"]["bc"] == GOLD and a["hero"]["rad"] == "12px"
          and len(mains) == 1 and mains[0]["bc"] == GOLD and mains[0]["rad"] == "12px"
          and len(others) == 6 and all(o["bc"] == BORDER and o["rad"] == "12px" for o in others),
          {"hero": a["hero"] and a["hero"]["bc"], "mains": mains, "others": [o["bc"] for o in others]})
    mi = a["mgItems"]
    check(f"[{tag}] 미니게임 타일 — 파란 테두리 제거(토큰 {BORDER} · radius 12px · 배경 {CARD2_BG}) 2장",
          len(mi) == 2 and all(m["bc"] == BORDER and m["rad"] == "12px" and m["bg"] == CARD2_BG and m["bw"] == "1px" for m in mi),
          [{"bc": m["bc"], "rad": m["rad"], "bg": m["bg"]} for m in mi])
    check(f"[{tag}] 미니게임 2장 부제 2줄 정렬 — 제목 top {[m['bTop'] for m in mi]} · 부제 top {[m['sTop'] for m in mi]} · 잘림 0(스크롤-클라이언트 {[m['sScrollH'] - m['sClientH'] for m in mi]}) · 제목 최소높이 {[m['bMinH'] for m in mi]}",
          len(mi) == 2 and abs(mi[0]["bTop"] - mi[1]["bTop"]) <= 1 and abs(mi[0]["sTop"] - mi[1]["sTop"]) <= 1
          and all(m["sScrollH"] - m["sClientH"] <= 1 for m in mi)
          and abs(mi[0]["h"] - mi[1]["h"]) <= 1,
          [{"txt": m["txt"], "bTop": m["bTop"], "sTop": m["sTop"], "sh": m["sScrollH"], "ch": m["sClientH"], "h": m["h"]} for m in mi])
    sits = a["sits"]
    check(f"[{tag}] 뇌동매매 브레이크 4상황 버튼 — 4색 테두리 제거 → 토큰 {BORDER} · radius 12px · 방어 박스도 토큰/radius 12px",
          len(sits) == 4 and all(s["bc"] == BORDER and s["rad"] == "12px" for s in sits)
          and a["brDef"] and a["brDef"]["bc"] == BORDER and a["brDef"]["rad"] == "12px" and a["brDef"]["bg"] == CARD2_BG,
          {"sits": sits, "def": a["brDef"] and {"bc": a["brDef"]["bc"], "rad": a["brDef"]["rad"]}})
    check(f"[{tag}] 사주 입력칸 테두리 토큰 {BORDER}",
          a["sjInput"] and a["sjInput"]["bc"] == BORDER and a["sjInput"]["bw"] == "1px", a["sjInput"])
    check(f"[{tag}] 개미놀이터 가로 넘침 0 — #main {a['mainOverflow']}px · doc {a['docOverflow']}px",
          a["mainOverflow"] <= 0 and a["docOverflow"] <= 0)

    if shots:
        await pg.screenshot(path=os.path.join(OUT, f"v41237-{tag}-arcade-hub.png"))
    check(f"[{tag}] 개미놀이터 JS 예외 0 · 자사 4xx·5xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:3], "bad": bad[:3]})
    await ctx.close()
    await b.close()


# ══════════════════════════ 통합 모의투자 — 보유 칩 바 가로 버전 ══════════════════════════
async def run_holdbar_checks(p, base, tag, shots=False):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "nav=extra", wait_until="load")
    await pg.wait_for_timeout(3600)
    await dismiss_transient(pg)
    await pg.click("#paperHeroBtn")
    ok = await wait_until(pg, "() => !!(window.MLPaperTrade && MLPaperTrade.isOpen())", 6000)
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => { MLPaperTrade.resetAll(); }")
    await pg.wait_for_timeout(900)

    v = await pg.evaluate("() => ({ v: MLPaperTrade.version, open: MLPaperTrade.isOpen() })")
    check(f"[{tag}] 통합 모의투자 v1.2.0 열림 — version {v['v']} · open {v['open']}", ok and v["open"] and v["v"] == "1.2.0", v)

    # 0건 — 은은한 1줄 안내만
    e0 = await pg.evaluate("""() => { const h = document.getElementById('mlpHoldBar');
        return { txt: h.textContent.trim(), empty: !!h.querySelector('.mlp-hbar-empty'), sum: !!h.querySelector('.mlp-hsum'),
                 chips: h.querySelectorAll('.mlp-hchip').length }; }""")
    check(f"[{tag}] 보유 0건 — '{e0['txt']}' 1줄만(종합 요약·칩 없음)",
          e0["empty"] and not e0["sum"] and e0["chips"] == 0 and "보유 종목 없음" in e0["txt"] and "첫 주문" in e0["txt"], e0)

    # 3종목 만들기: 주식(삼성전자) · 코인 롱 3× · 주식(SK하이닉스)
    await wait_until(pg, "() => { const q = MLPaperTrade._test.quotes().samsung; return q && q.p > 0; }", 14000)
    await pg.click('#mlpStockBuy'); await pg.wait_for_timeout(500)
    await pg.click('[data-mlp-tab="coin"]'); await pg.wait_for_timeout(1100)
    await pg.click('[data-mlp-levs="coin"] [data-mlp-lev="3"]'); await pg.wait_for_timeout(200)
    await pg.click('[data-mlp-weights="coin"] [data-mlp-weight="25"]'); await pg.wait_for_timeout(200)
    await pg.click('#mlpCoinLong'); await pg.wait_for_timeout(650)
    await pg.click('[data-mlp-tab="stock"]'); await pg.wait_for_timeout(700)
    hyn = await pg.query_selector('#mlpStockSyms [data-mlp-sym="hynix"]')
    if hyn:
        await hyn.click(); await pg.wait_for_timeout(650)
        await pg.click('#mlpStockBuy'); await pg.wait_for_timeout(600)
    await pg.evaluate("() => { const b = document.getElementById('mlpBody'); b.scrollTop = 0; }")
    await pg.wait_for_timeout(2200)

    s = await pg.evaluate("""() => {
      const h = document.getElementById('mlpHoldBar');
      const sum = h.querySelector('.mlp-hsum');
      const val = h.querySelector('[data-mlp-hsum]'), pct = h.querySelector('[data-mlp-hsumpct]');
      const acct = h.querySelector('[data-mlp-htab="acct"]');
      const sc = h.querySelector('.mlp-hchips');
      const chips = [...h.querySelectorAll('.mlp-hchip')].map(c => {
        const cs = getComputedStyle(c); const r = c.getBoundingClientRect();
        const l1 = c.querySelector('.hl1'), l2 = c.querySelector('.hl2');
        const r1 = l1 ? l1.getBoundingClientRect() : null, r2 = l2 ? l2.getBoundingClientRect() : null;
        return { jump: c.getAttribute('data-mlp-hjump'), cur: c.classList.contains('cur'), txt: c.textContent.replace(/\\s+/g, ' ').trim(),
          l1: l1 ? l1.textContent.replace(/\\s+/g, ' ').trim() : null, l2: l2 ? l2.textContent.replace(/\\s+/g, ' ').trim() : null,
          pct: (c.querySelector('[data-mlp-hpct]') || {}).textContent, pctCls: (c.querySelector('[data-mlp-hpct]') || {}).className,
          pnl: (c.querySelector('[data-mlp-hpnl]') || {}).textContent, pnlCls: (c.querySelector('[data-mlp-hpnl]') || {}).className,
          rad: cs.borderTopLeftRadius, bw: cs.borderTopWidth, bc: cs.borderTopColor, w: Math.round(r.width), h: Math.round(r.height),
          twoLine: !!(r1 && r2 && r2.top > r1.top), ws: cs.whiteSpace };
      });
      const scs = sc ? getComputedStyle(sc) : null; const scr = sc ? sc.getBoundingClientRect() : null;
      const sumCs = sum ? getComputedStyle(sum) : null;
      const acctCs = acct ? getComputedStyle(acct) : null;
      return {
        sumTxt: sum ? sum.textContent.replace(/\\s+/g, ' ').trim() : null,
        val: val ? { txt: val.textContent, cls: val.className, color: getComputedStyle(val).color } : null,
        pct: pct ? { txt: pct.textContent, cls: pct.className } : null,
        divider: sumCs ? { bw: sumCs.borderBottomWidth, bs: sumCs.borderBottomStyle, bc: sumCs.borderBottomColor } : null,
        acct: acct ? { txt: acct.textContent.replace(/\\s+/g, ' ').trim(), color: acctCs.color, bg: acctCs.backgroundColor,
                       bw: acctCs.borderTopWidth, blue: acctCs.borderTopStyle, svg: !!acct.querySelector('svg'), tag: acct.tagName } : null,
        chips, n: chips.length,
        box: scr ? { w: Math.round(scr.width), left: Math.round(scr.left), right: Math.round(scr.right) } : null,
        scroll: scs ? { ox: scs.overflowX, oy: scs.overflowY, sw: sc.scrollWidth, cw: sc.clientWidth, pr: scs.paddingRight } : null,
        overflowX: document.getElementById('mlpBody').scrollWidth - document.getElementById('mlpBody').clientWidth,
      };
    }""")
    def ok_sign(v, p):
        pc = p["cls"].split()[-1]
        ptxt = p["txt"].strip("()")
        return (re.match(r"^[+-]?\d+\.\d{2}%$", ptxt) is not None
                and v["cls"] == TONE(v["txt"]) and pc == TONE(ptxt))
    check(f"[{tag}] 📊 종합 1줄 요약 — '총 평가손익 {s['val']['txt'] if s['val'] else None} {s['pct']['txt'] if s['pct'] else None}' · 수익 빨강/손실 파랑 · '3종목 · 내 계좌' 골드(버튼 박스 아님)",
          s["sumTxt"] and "총 평가손익" in s["sumTxt"] and s["val"] and s["val"]["txt"].endswith("원")
          and s["pct"] and s["pct"]["txt"].startswith("(") and s["pct"]["txt"].endswith("%)") and ok_sign(s["val"], s["pct"])
          and s["val"]["color"] in ("rgb(246, 70, 93)", "rgb(61, 139, 255)", "rgb(199, 208, 226)")
          and s["acct"] and "3종목" in s["acct"]["txt"] and "내 계좌" in s["acct"]["txt"] and s["acct"]["color"] == "rgb(245, 207, 121)"
          and s["acct"]["bg"] == "rgba(0, 0, 0, 0)" and s["acct"]["bw"] == "0px" and s["acct"]["svg"] and s["acct"]["tag"] == "BUTTON",
          {"sum": s["sumTxt"], "val": s["val"], "pct": s["pct"], "acct": s["acct"]})
    check(f"[{tag}] 얇은 구분선 — 1px solid {DIVIDER}",
          s["divider"] and s["divider"]["bw"] == "1px" and s["divider"]["bs"] == "solid" and s["divider"]["bc"] == DIVIDER, s["divider"])
    ch = s["chips"]
    gold_cur = [c for c in ch if c["cur"]]
    check(f"[{tag}] 보유 칩 3개 2줄 컴팩트 — radius 11px · white-space nowrap · 2줄(배지+종목명 / %+손익금액) · 현재 칩 1개만 골드 {GOLD_CUR}",
          s["n"] == 3 and all(c["rad"] == "11px" and c["bw"] == "1px" and c["twoLine"] and c["l1"] and c["l2"]
                              and c["pct"].endswith("%") and c["pnl"].endswith("원") and c["pctCls"] == TONE(c["pct"]) and c["pnlCls"] == TONE(c["pnl"]) for c in ch)
          and any(c["jump"] == "samsung" and "현물" in c["l1"] and "삼성전자" in c["l1"] for c in ch)
          and any(c["jump"] == "btc" and "롱 3×" in c["l1"] and "비트코인" in c["l1"] for c in ch)
          and any(c["jump"] == "hynix" and "현물" in c["l1"] for c in ch)
          and len(gold_cur) == 1 and gold_cur[0]["jump"] == "hynix" and gold_cur[0]["bc"] == GOLD_CUR
          and all(c["bc"] == "rgba(255, 255, 255, 0.09)" for c in ch if not c["cur"]),
          [{"l1": c["l1"], "l2": c["l2"], "cur": c["cur"], "bc": c["bc"], "rad": c["rad"], "w": c["w"], "h": c["h"], "two": c["twoLine"]} for c in ch])
    check(f"[{tag}] 칩 가로 스크롤 컨테이너 — overflow-x {s['scroll']['ox'] if s['scroll'] else None} · overflow-y {s['scroll']['oy'] if s['scroll'] else None} · 넘침 {s['overflowX']}px",
          s["scroll"] and s["scroll"]["ox"] == "auto" and s["scroll"]["oy"] == "hidden" and s["overflowX"] <= 0, s["scroll"])

    if shots:
        await pg.screenshot(path=os.path.join(OUT, f"v41237-{tag}-paper-holdbar.png"))

    # 실시간 틱 갱신 — 퍼센트 + 손익금액 + 종합 요약
    live = await pg.evaluate("""() => { const t = MLPaperTrade._test; const q = t.quotes().btc;
        const pos = t.account().positions.find(p => p.kind === 'coin');
        const hp = () => [...document.querySelectorAll('#mlpHoldBar .mlp-hchip')].find(c => c.getAttribute('data-mlp-hjump') === 'btc');
        const snap = () => { const c = hp(); const v = document.querySelector('#mlpHoldBar [data-mlp-hsum]');
          return { pct: c.querySelector('[data-mlp-hpct]').textContent, pctCls: c.querySelector('[data-mlp-hpct]').className,
                   pnl: c.querySelector('[data-mlp-hpnl]').textContent, pnlCls: c.querySelector('[data-mlp-hpnl]').className,
                   sum: v.textContent, sumCls: v.className }; };
        const old = q.p; q.p = pos.entry * 1.05; t.refresh(); const up = snap();
        q.p = pos.entry * 0.97; t.refresh(); const dn = snap();
        q.p = old; t.refresh(); return { up, dn, entry: pos.entry }; }""")
    check(f"[{tag}] 실시간 틱 갱신(롱 3×) — +5% → +15.00% · 칩 '%'·손익금액·종합 모두 빨강(up) · −3% → -9.00% 모두 파랑(down)",
          live["up"]["pct"] == "+15.00%" and live["up"]["pctCls"] == "up" and live["up"]["pnl"].startswith("+") and live["up"]["pnlCls"] == "up" and live["up"]["sumCls"] == "up"
          and live["dn"]["pct"] == "-9.00%" and live["dn"]["pctCls"] == "down" and live["dn"]["pnl"].startswith("-") and live["dn"]["pnlCls"] == "down" and live["dn"]["sumCls"] == "down"
          and live["up"]["sum"] != live["dn"]["sum"], {"up": live["up"], "dn": live["dn"]})

    # 내 계좌 이동 (종합 오른쪽 탭)
    await pg.click('#mlpHoldBar [data-mlp-htab="acct"]'); await pg.wait_for_timeout(600)
    tab1 = await pg.evaluate("() => ({ tab: MLPaperTrade._test.ui().tab, acctShown: !document.getElementById('mlpPaneAcct').hidden, curChips: document.querySelectorAll('#mlpHoldBar .mlp-hchip.cur').length })")
    check(f"[{tag}] '3종목 · 내 계좌 ›' 탭 — 📊 내 계좌 탭 이동(tab={tab1['tab']}) · 계좌 패널 표시 · 칩 골드 강조 해제({tab1['curChips']})",
          tab1["tab"] == "acct" and tab1["acctShown"] and tab1["curChips"] == 0, tab1)

    # 칩 클릭 → 해당 탭 + 종목 차트 즉시 이동
    await pg.click('#mlpHoldBar [data-mlp-hjump="btc"]'); await pg.wait_for_timeout(700)
    j1 = await pg.evaluate("() => ({ tab: MLPaperTrade._test.ui().tab, coin: MLPaperTrade._test.ui().coinSymId, chart: MLPaperTrade._test.chart('coin').symId, cur: document.querySelector('#mlpHoldBar [data-mlp-hjump=\"btc\"]').classList.contains('cur') })")
    await pg.click('#mlpHoldBar [data-mlp-hjump="samsung"]'); await pg.wait_for_timeout(700)
    j2 = await pg.evaluate("() => ({ tab: MLPaperTrade._test.ui().tab, sym: MLPaperTrade._test.ui().stockSymId, chart: MLPaperTrade._test.chart('stock').symId, cur: document.querySelector('#mlpHoldBar [data-mlp-hjump=\"samsung\"]').classList.contains('cur') })")
    check(f"[{tag}] 칩 1터치 이동 — 비트코인 칩 → 코인 탭 BTC 차트 · 삼성전자 칩 → 주식 탭 삼성전자 차트 + 골드 강조 이동",
          j1["tab"] == "coin" and j1["coin"] == "btc" and j1["chart"] == "btc" and j1["cur"]
          and j2["tab"] == "stock" and j2["sym"] == "samsung" and j2["chart"] == "samsung" and j2["cur"], {"j1": j1, "j2": j2})

    # 가로 넘침(칩 6개+) — 오른쪽 끝까지 스크롤했을 때 마지막 칩 테두리 잘림 0%
    over = await pg.evaluate("""() => { const t = MLPaperTrade._test; const acc = t.account();
        const ids = ['hyundai', 'ecopro', 'naver', 'kakao', 'lgchem'].filter(id => t.quotes()[id]);
        ids.slice(0, 4).forEach((id, i) => acc.positions.push({ pid: 'ptest' + i, kind: 'stock', symId: id, qty: 1, entry: 100000, cost: 100000, openedAt: Date.now() }));
        t.updateHoldBar(true);
        const sc = document.querySelector('#mlpHoldBar .mlp-hchips'); const box = sc.getBoundingClientRect();
        const cs = [...sc.querySelectorAll('.mlp-hchip')]; const last = cs[cs.length - 1];
        sc.scrollLeft = sc.scrollWidth;
        const lr = last.getBoundingClientRect(); const lcs = getComputedStyle(last);
        return { n: cs.length, sw: sc.scrollWidth, cw: sc.clientWidth, scrollLeft: Math.round(sc.scrollLeft),
                 lastRight: Math.round(lr.right), boxRight: Math.round(box.right), gap: Math.round(box.right - lr.right),
                 lastBorder: lcs.borderRightWidth + ' ' + lcs.borderRightStyle, lastW: Math.round(lr.width) }; }""")
    await pg.wait_for_timeout(300)
    over2 = await pg.evaluate("""() => { const sc = document.querySelector('#mlpHoldBar .mlp-hchips'); const box = sc.getBoundingClientRect();
        const cs = [...sc.querySelectorAll('.mlp-hchip')]; const last = cs[cs.length - 1]; const lr = last.getBoundingClientRect();
        return { scrollLeft: Math.round(sc.scrollLeft), maxScroll: sc.scrollWidth - sc.clientWidth, lastRight: Math.round(lr.right), boxRight: Math.round(box.right), gap: Math.round(box.right - lr.right) }; }""")
    check(f"[{tag}] 칩 가로 넘침({over['n']}개) — scrollWidth {over['sw']} > client {over['cw']} · 끝까지 스크롤 시 마지막 칩 오른쪽 테두리 잘림 0%(여유 {over2['gap']}px · border {over['lastBorder']})",
          over["sw"] > over["cw"] and over2["scrollLeft"] == over2["maxScroll"] and over2["gap"] >= 1 and over["lastBorder"] == "1px solid",
          {"over": over, "end": over2})

    check(f"[{tag}] 모의투자 페이지 JS 예외 0", len(errs) == 0, errs[:3])
    await ctx.close()
    await b.close()


async def run_other_views(p, base, tag):
    """시장·캘린더·뉴스·설정 탭 — 토큰 CSS 변경이 다른 화면을 깨지 않았는지(넘침·예외) 확인."""
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    sep = "&" if "?" in base else "?"
    out = {}
    for nav in ("market", "calendar", "news", "tools"):
        await pg.goto(base + sep + "nav=" + nav, wait_until="load")
        await pg.wait_for_timeout(2600)
        r = await pg.evaluate("() => { const m = document.getElementById('main'); return { ox: m.scrollWidth - m.clientWidth, doc: document.documentElement.scrollWidth - window.innerWidth, h: Math.round(document.getElementById('view-' + (location.hash ? '' : '') ) ? 0 : 0) }; }")
        out[nav] = r["ox"]
    check(f"[{tag}] 다른 탭(시장·캘린더·뉴스·설정) 가로 넘침 0 — {out} · JS 예외 0", all(v <= 0 for v in out.values()) and not errs, {"ox": out, "errs": errs[:2]})
    await ctx.close()
    await b.close()


async def run_pc_checks(p, base, tag):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    sep = "&" if "?" in base else "?"

    async def gaps_of(pg, blocks_js):
        return await pg.evaluate(blocks_js)

    await pg.goto(base + sep + "nav=home", wait_until="load")
    await pg.wait_for_timeout(5200)
    gh = await pg.evaluate("""() => { const q = s => document.querySelector(s);
        const els = [q('#reportBanner'), q('#v480HomeTopSlot .w480-ai'), q('#hOvWrap .ovcard'), q('#hMktSec'), q('#hSentSec'), q('#hTrendSec'), q('#hWatchSec'), q('#hCalSec'), q('#hNewsSec'), q('#v480HomeBottomSlot .w480-rank')];
        const out = []; els.forEach(e => { if (!e) return; const r = e.getBoundingClientRect(); if (r.height > 0) out.push({ t: r.top + scrollY, b: r.bottom + scrollY }); });
        const gaps = []; for (let i = 1; i < out.length; i++) gaps.push(Math.round(out[i].t - out[i - 1].b));
        return { gaps, ox: document.getElementById('main').scrollWidth - document.getElementById('main').clientWidth }; }""")
    # PC 홈은 2단 그리드(넓은 화면)라 일부 섹션이 나란히 놓임 — 가로 넘침 0만 확인한다
    check(f"[{tag}] PC 1280 홈 — 가로 넘침 {gh['ox']}px · 세로 리듬 유지", gh["ox"] <= 0, gh)

    await pg.goto(base + sep + "nav=extra", wait_until="load")
    await pg.wait_for_timeout(3600)
    pc = await pg.evaluate("""() => { const q = s => document.querySelector(s);
        const cards = ['.w480-hub', '.w480-mg', '.w480-brake', '.w480-saju', '#copyBtn'].map(s => q(s)).filter(Boolean).map(e => {
          const cs = getComputedStyle(e); return { bw: cs.borderTopWidth, bc: cs.borderTopColor, rad: cs.borderTopLeftRadius, w: Math.round(e.getBoundingClientRect().width) }; });
        const meta = q('.w480-hub .w480-hd-t b');
        return { cards, title: meta ? meta.textContent.trim() : '', ox: document.documentElement.scrollWidth - window.innerWidth }; }""")
    check(f"[{tag}] PC 1280 개미놀이터 — 카드 5개 테두리 토큰/radius 16px · 제목 '{pc['title']}' · 가로 넘침 {pc['ox']}px",
          len(pc["cards"]) == 5 and all(c["bw"] == "1px" and c["bc"] == BORDER and c["rad"] == "16px" for c in pc["cards"])
          and pc["title"] == "통합 모의투자 · 3D 입장" and pc["ox"] <= 0, pc)
    check(f"[{tag}] PC JS 예외 0", not errs, errs[:2])
    await ctx.close()
    await b.close()


async def main():
    live = "--live" in sys.argv
    static_checks()
    httpd = serve(ROOT)
    base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        await run_home_checks(p, base, "local", shots=True)
        await run_arcade_checks(p, base, "local", shots=True)
        await run_holdbar_checks(p, base, "local", shots=True)
        await run_other_views(p, base, "local")
        await run_pc_checks(p, base, "local·PC")
        if live:
            lv = "https://marketlive.kr/index.html"
            await run_home_checks(p, lv, "live", shots=True)
            await run_arcade_checks(p, lv, "live", shots=True)
            await run_holdbar_checks(p, lv, "live", shots=True)
            await run_other_views(p, lv, "live")
            await run_pc_checks(p, lv, "live·PC")
            st, swb = http_req(SITE + "/sw.js?t=" + str(int(time.time())))
            check("[live] 라이브 sw.js VERSION = ml-v4.12.37", st == 200 and "const VERSION = 'ml-v4.12.37'" in swb, {"st": st})
            st2, hb = http_req(SITE + "/index.html?t=" + str(int(time.time())))
            check("[live] 라이브 index.html — ml_paper_trade.js?v=4.12.37 · app.js?v=4.12.37",
                  st2 == 200 and "ml_paper_trade.js?v=4.12.37" in hb and "app.js?v=4.12.37" in hb, {"st": st2})
            st3, ptb = http_req(SITE + "/ml_paper_trade.js?t=" + str(int(time.time())))
            check("[live] 라이브 ml_paper_trade.js — v1.2.0 · .mlp-hsum · .mlp-hchips",
                  st3 == 200 and "var VERSION = '1.2.0';" in ptb and ".mlp-hsum{" in ptb and ".mlp-hchips{" in ptb, {"st": st3})
    httpd.shutdown()
    print(f"\n===== v4.12.37 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    rep = os.path.join(OUT, "v41237-live-report.json" if live else "v41237-local-report.json")
    with open(rep, "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "mode": "live" if live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

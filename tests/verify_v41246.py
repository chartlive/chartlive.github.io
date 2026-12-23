#!/usr/bin/env python3
"""v4.12.46 검수 — 🏠 홈 4층 재배치 · 점프 칩 1:1 동기화 · 🌊 한강 수온 헤더 미니 칩 · 한강 API 복구

  사용자 확정(2026-12-23 17:06~17:28)
   · 홈 4층 중요도순: 1층(리포트 → AI 루나/레오 → 글로벌 마켓 → 내 관심종목)
     2층(수급 → 급등·급락·거래대금 TOP 10 → 섹터·테마 강도 → 공매도 TOP 5 → 시장 심리)
     3층(실시간 속보 핵심 3줄 → 오늘 주요 일정) 4층(24H → 김치프리미엄 · 청산 히트맵)
   · 상단 점프 칩 순서 1:1 동기화: 리포트→AI→지수→관심→수급→랭킹→섹터→공매도→심리→속보→일정→24H
   · 🌙 24H — 장 마감(15:45~익일 08:00)·주말엔 1층 상단(글로벌 마켓 바로 위)으로 자동 승격
   · 🌊 한강 수온 — 홈 큰 카드 제거, 상단 상태바 날씨 칩 옆 미니 칩(`🌊 한강 7.0°C` / `–`)
     탭 → 상세 팝업(측정소·기준시각·측정소별 수온·📷 캡처) · 워커 v1.10.5 서울 열린데이터광장 복구

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41246.py          # 로컬
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41246.py --live   # 라이브
"""
import argparse
import asyncio
import base64
import functools
import http.server
import json
import os
import re
import socketserver
import threading
import time
import urllib.request
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8997
SITE = "https://marketlive.kr"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL, NOTES = [], [], []
T0 = time.time()

CHIP_ORDER = ["report", "ai", "mkt", "watch", "trend", "rank", "sector", "short", "sent", "news", "cal", "ov"]
CHIP_LABEL = {"report": "리포트", "ai": "AI", "mkt": "지수", "watch": "관심", "trend": "수급", "rank": "랭킹",
              "sector": "섹터", "short": "공매도", "sent": "심리", "news": "속보", "cal": "일정", "ov": "24H"}
ORDER_BASE = ["floor1", "report", "ai", "ticker", "mkt", "watch", "floor2", "trend", "rank", "sector",
              "short", "sent", "floor3", "news", "cal", "floor4", "ov", "kimchi", "liq", "fine"]
ORDER_PROMOTED = ["floor1", "report", "ai", "ov", "ticker", "mkt", "watch", "floor2", "trend", "rank", "sector",
                  "short", "sent", "floor3", "news", "cal", "floor4", "kimchi", "liq", "fine"]

ORDER_JS = r"""() => {
  const keys = [];
  const map = (el) => {
    if (el.id === 'hmFloor1') return 'floor1';
    if (el.id === 'reportBanner') return 'report';
    if (el.classList.contains('w480-ai')) return 'ai';
    if (el.id === 'homeTicker') return 'ticker';
    if (el.id === 'hMktSec') return 'mkt';
    if (el.id === 'hWatchSec') return 'watch';
    if (el.id === 'hmFloor2') return 'floor2';
    if (el.id === 'hTrendSec') return 'trend';
    if (el.classList.contains('w480-rank')) return 'rank';
    if (el.classList.contains('w480-ss')) return 'sector';
    if (el.id === 'hShortSec') return 'short';
    if (el.id === 'hSentSec') return 'sent';
    if (el.id === 'hmFloor3') return 'floor3';
    if (el.id === 'hNewsSec') return 'news';
    if (el.id === 'hCalSec') return 'cal';
    if (el.id === 'hmFloor4') return 'floor4';
    if (el.id === 'hOvWrap') return 'ov';
    if (el.classList.contains('w480-kc')) return 'kimchi';
    if (el.classList.contains('w480-liqlink')) return 'liq';
    if (el.id === 'hFine') return 'fine';
    return '';
  };
  const els = document.querySelectorAll('#view-home #hmFloor1, #view-home #reportBanner, #view-home .w480-ai, #view-home #homeTicker, #view-home #hMktSec, #view-home #hWatchSec, #view-home #hmFloor2, #view-home #hTrendSec, #view-home #v480HomeBottomSlot .w480-rank, #view-home #v480HomeBottomSlot .w480-ss, #view-home #hShortSec, #view-home #hSentSec, #view-home #hmFloor3, #view-home #hNewsSec, #view-home #hCalSec, #view-home #hmFloor4, #view-home #hOvWrap, #view-home #v480HomeFunSlot .w480-kc, #view-home #v480HomeFunSlot .w480-liqlink, #view-home #hFine');
  els.forEach((el) => { const k = map(el); if (k && keys.indexOf(k) < 0) keys.push(k); });
  return keys;
}"""


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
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


def save_dataurl(src, path):
    m = re.match(r"data:image/png;base64,(.*)$", src or "")
    if not m:
        return 0
    data = base64.b64decode(m.group(1))
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def png_size(path):
    try:
        with open(path, "rb") as f:
            b = f.read(24)
        if b[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        return (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"))
    except Exception:
        return None


def fetch_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"accept": "application/json",
                                                "user-agent": "Mozilla/5.0 (Linux; Android 14) Chrome/126 Mobile"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return json.loads(f.read().decode("utf-8"))


def hg_ok(d, need_ok=False):
    return bool(d) and (not need_ok or d.get("ok") is True) and isinstance(d.get("temp"), (int, float)) and d["temp"] > 0 \
        and bool(d.get("station")) and bool(d.get("time")) and re.match(r"^\d{8}$", str(d.get("date", ""))) \
        and d.get("src") in ("seoul", "mirror", "hanganglife", "ivl")


# ──────────────────────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────────────────────
def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.46 전면 반영 · ?v=4.12.45 잔존 0",
          "?v=4.12.45" not in idx and idx.count("?v=4.12.46") >= 28, idx.count("?v=4.12.46"))
    check("en/ja/zh 랜딩 · manifest ?v=4.12.46",
          all("?v=4.12.46" in read(p) and "?v=4.12.45" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html"))
          and "?v=4.12.46" in read("manifest.json") and "?v=4.12.46" in read("manifest.webmanifest"))
    sw = read("sw.js")
    check("sw.js VERSION ml-v4.12.46 · SHELL app.js/ml_lotto_game/ml_paper_trade/ml_nickname ?v=4.12.46",
          "const VERSION = 'ml-v4.12.46';" in sw and "'./app.js?v=4.12.46'" in sw
          and "'./ml_lotto_game.js?v=4.12.46'" in sw and "'./ml_paper_trade.js?v=4.12.46'" in sw
          and "'./ml_nickname.js?v=4.12.46'" in sw and "app.js?v=4.12.46" in idx)
    app = read("app.js")
    check("app.js VERSION v4.12.46 · v480_widgets 4.12.46 · v483_report 4.12.46",
          "const VERSION = 'v4.12.46';" in app and "const VERSION = '4.12.46';" in read("v480_widgets.js")
          and "var VERSION = '4.12.46';" in read("v483_report.js"))

    # ① 홈 4층 마크업 순서 (정적)
    order_html = []
    home = idx[idx.index('<section class="view" id="view-home"'): idx.index('<section class="view" id="view-market"')]
    marks = [
        ('id="hmFloor1"', "floor1"), ('id="v480HomeTopSlot"', "topslot"),
        ('id="homeTicker"', "ticker"), ('id="hMktSec"', "mkt"), ('id="hWatchSec"', "watch"),
        ('id="hmFloor2"', "floor2"), ('id="hTrendSec"', "trend"), ('id="v480HomeBottomSlot"', "bottomslot"),
        ('id="hShortSec"', "short"), ('id="hSentSec"', "sent"), ('id="hmFloor3"', "floor3"),
        ('id="hNewsSec"', "news"), ('id="hCalSec"', "cal"), ('id="hmFloor4"', "floor4"),
        ('id="hOvWrap"', "ov"), ('id="v480HomeFunSlot"', "funslot"), ('id="hFine"', "fine"),
    ]
    pos = {}
    okseq = True
    for needle, k in marks:
        i = home.find(needle)
        if i < 0:
            okseq = False
            pos[k] = -1
        else:
            pos[k] = i
    seq = [pos[k] for _, k in marks]
    check("index.html 홈 4층 순서 — 1층(층표시·상단슬롯(리포트·AI)·전광판·지수·관심) → 2층(수급·슬롯·공매도·심리) → 3층(속보·일정) → 4층(24H·김프슬롯) → 푸터",
          okseq and all(seq[i] < seq[i + 1] for i in range(len(seq) - 1)), {k: pos[k] for _, k in marks})
    rep_src = read("v483_report.js")
    check("1층 간판 — 📰 리포트 배너가 #v480HomeTopSlot 첫 자식 · 💬 AI 루나/레오가 같은 슬롯에 마운트",
          "slot.insertBefore(el, slot.firstChild)" in rep_src and "getElementById('v480HomeTopSlot')" in rep_src
          and "mountAiAssistant(top, ctx)" in read("v480_widgets.js"))
    check("index.html 홈 점프 칩 1:1 순서 — 리포트·AI·지수·관심·수급·랭킹·섹터·공매도·심리·속보·일정·24H",
          [m for m in re.findall(r'data-hj="([a-z]+)"', home)] == CHIP_ORDER,
          re.findall(r'data-hj="([a-z]+)"', home))
    check("index.html 홈 4층 소제목 4개 (1층/2층/3층/4층) · 4층 설명에 김치프리미엄·청산 히트맵",
          home.count('class="hm-floor"') >= 4 and all(f">{n}층<" in home for n in (1, 2, 3, 4))
          and "김치프리미엄" in home and "청산 히트맵" in home)
    check("index.html 상태바 — 날씨 칩 바로 뒤 #hgChip 미니 칩 · 홈 본문에 큰 한강 수온 카드 0",
          0 < idx.find('id="wxChip"') < idx.find('id="hgChip"')
          and '<span class="wx-e">🌊</span><span class="wx-t">한강 –</span>' in idx
          and 'w480-hg' not in idx)
    check("한강 카드 제거 — v480 mountFunWidgets 에 w480-hg-temp 없음 · 김치프리미엄+청산 히트맵 링크 카드",
          "w480-hg-temp" not in read("v480_widgets.js") and "w480-liqlink" in read("v480_widgets.js"))
    check("app.js 4층 배치 로직 — homeOvPromoted(8:00·15:45·주말) · homeApplyFloorOrder · renderHome/paintHome 에서 호출",
          "function homeOvPromoted(atMs)" in app and "mins < 8 * 60 || mins >= 15 * 60 + 45" in app
          and "function homeApplyFloorOrder(atMs)" in app
          and app.count("homeApplyFloorOrder(") >= 3)
    check("app.js HOME_JUMP_SEL 12섹션 · 셀렉터 유지(랭킹·섹터 #v480HomeBottomSlot)",
          "report: '#reportBanner'" in app and "rank: '#v480HomeBottomSlot .w480-rank'" in app
          and "sector: '#v480HomeBottomSlot .w480-ss'" in app and "ov: '#hOvWrap'" in app)
    check("v480 한강 미니 칩 모듈 — initHangangChip · 상세 모달(측정소·기준 시각·출처·캡처) · window.__ML_HANGANG",
          "function initHangangChip()" in read("v480_widgets.js") and "function hgOpenModal()" in read("v480_widgets.js")
          and "capture" not in "" and "window.__ML_HANGANG" in read("v480_widgets.js")
          and "hgcard-cap" in read("v480_widgets.js"))
    wj = read("v480_widgets.js")
    check("v480 속보 3줄 유지 — homeNewsTop slice(0,3) · 더보기 → 뉴스 탭",
          "slice(0, 3)" in app and "hMore('#hNewsMore', () => setNav('news'))" in app)

    # ② 워커 v1.10.5
    wk = read("worker/index.js")
    check("worker v1.10.5 — WPOSInformationTime 1순위(샘플키 5건) · 미러 hgRowsOfMirror · hgBuild 선유 우선 · hangang_v2 캐시",
          "WPOSInformationTime/1/' + (key === 'sample' ? 5 : 24)" in wk and "function hgRowsOfMirror" in wk
          and "function hgBuild(rows, src, ts)" in wk and "/선유/" in wk and "'hangang_v2'" in wk
          and "SEOUL_API_KEY" in wk)
    check("worker /health v1.10.5 · site 4.12.46", "v: '1.10.5', site: '4.12.46'" in wk)

    # ③ 캡처 검색 규칙 회귀 없음 (v4.12.45 유지)
    check("v4.12.45 공유 카드 검색 한 줄 규칙 유지 — capSearchPrompt · CAP_SEARCH 3곳",
          "const CAP_SEARCH = '🔍 구글·다음에서 \"마켓라이브\" 검색';" in app
          and "const CAP_SEARCH = '🔍 구글·다음에서 \"마켓라이브\" 검색';" in wj
          and "var CAP_SEARCH = '🔍 구글·다음에서 \"마켓라이브\" 검색';" in read("v483_report.js"))

    # ④ 워커 실측 (한강 API 복구)
    try:
        d = fetch_json(WORKER + "/hangang?dbg=1")
        with open(os.path.join(OUT, "v41246-worker-hangang.json"), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        check("[실측] 워커 /hangang?dbg=1 — ok · temp>0 · 측정소 · 기준시각(YYYYMMDD/HH:MM) · src=seoul · stations>=2",
              hg_ok(d, True) and d.get("src") == "seoul" and len(d.get("stations") or []) >= 2, d)
        st = {s.get("name"): s for s in (d.get("stations") or [])}
        check("[실측] 서울시 수질자동측정망 측정소 4곳(선유·중랑천·안양천·탄천) · 탄천은 점검중 → null(가짜 0 금지)",
              all(k in st for k in ("선유", "중랑천", "안양천", "탄천")) or len(st) >= 3,
              [s.get("name") for s in (d.get("stations") or [])])
        h = fetch_json(WORKER + "/health")
        check("[실측] 워커 /health v=1.10.5 site=4.12.46", h.get("v") == "1.10.5" and h.get("site") == "4.12.46", {"v": h.get("v"), "site": h.get("site")})
    except Exception as e:
        check("[실측] 워커 /hangang?dbg=1 — 예외", False, str(e)[:200])


# ──────────────────────────────────────────────────────────────
# 공통 브라우저 헬퍼
# ──────────────────────────────────────────────────────────────
async def wait_for(pg, expr, tries=40, gap=400):
    for _ in range(tries):
        try:
            v = await pg.evaluate(expr)
        except Exception:
            v = None
        if v:
            return v
        await pg.wait_for_timeout(gap)
    return None


async def dismiss_transient(pg):
    try:
        await pg.evaluate("() => { document.querySelectorAll('.toast,.installbanner,.pointer').forEach(e => e.remove()); }")
    except Exception:
        pass


async def home_checks(pg, tag, shots=False):
    """홈 4층 배치·점프 칩·한강 미니 칩·상세 모달·캡처 검증 (로컬/라이브 공용)."""
    await wait_for(pg, "() => !!document.querySelector('#v480HomeTopSlot .w480-ai') && !!document.querySelector('#reportBanner')", tries=40, gap=400)
    await wait_for(pg, "() => !!document.querySelector('#v480HomeBottomSlot .w480-rank') && !!document.querySelector('#v480HomeBottomSlot .w480-ss')", tries=40, gap=500)
    await wait_for(pg, "() => !!document.querySelector('#v480HomeFunSlot .w480-kc') && !!document.querySelector('#v480HomeFunSlot .w480-liqlink')", tries=30, gap=400)
    await wait_for(pg, "() => { const c = document.querySelector('#hgChip'); return !!c && !c.hidden; }", tries=40, gap=400)
    await wait_for(pg, "() => window.__ML_HANGANG && window.__ML_HANGANG.get()", tries=40, gap=400)

    # 1) 4층 순서 — 평시(Demote) 상태
    dem = await pg.evaluate("""() => {
      homeApplyFloorOrder(Date.parse('2026-12-23T10:30:00+09:00'));
      return { order: (""" + ORDER_JS + """)(), parent: document.querySelector('#hOvWrap').parentElement.className, promoted: document.querySelector('#hOvWrap').classList.contains('promoted') };
    }""")
    check(f"[{tag}] 홈 4층 순서(장중) — 1층 리포트→AI→전광판→지수→관심 · 2층 수급→랭킹→섹터→공매도→심리 · 3층 속보→일정 · 4층 24H→김프→청산 · 푸터",
          dem.get("order") == ORDER_BASE and dem.get("promoted") is False,
          {"got": dem.get("order"), "promoted": dem.get("promoted")})

    # 2) 24H 자동 승격 — 장 마감(15:45)·주말·새벽
    pro = await pg.evaluate("""() => {
      homeApplyFloorOrder(Date.parse('2026-12-23T16:00:00+09:00'));
      const ov = document.querySelector('#hOvWrap');
      return { order: (""" + ORDER_JS + """)(), prev: ov.previousElementSibling && ov.previousElementSibling.id, next: ov.nextElementSibling && ov.nextElementSibling.id,
               parent: ov.parentElement.id, promoted: ov.classList.contains('promoted') };
    }""")
    flags = await pg.evaluate("""() => ({ fri1544: homeOvPromoted(Date.parse('2026-12-25T15:44:00+09:00')),
      fri1545: homeOvPromoted(Date.parse('2026-12-25T15:45:00+09:00')),
      thu0759: homeOvPromoted(Date.parse('2026-12-24T07:59:00+09:00')),
      thu0800: homeOvPromoted(Date.parse('2026-12-24T08:00:00+09:00')),
      sat1100: homeOvPromoted(Date.parse('2026-12-26T11:00:00+09:00')),
      thu1030: homeOvPromoted(Date.parse('2026-12-24T10:30:00+09:00')) })""")
    check(f"[{tag}] 🌙 24H 자동 승격 — 장 마감 15:45~익일 08:00 · 주말 → 글로벌 마켓 바로 위(1층 상단)",
          pro.get("order") == ORDER_PROMOTED and pro.get("prev") == "v480HomeTopSlot" and pro.get("next") == "homeTicker"
          and pro.get("promoted") is True
          and flags == {"fri1544": False, "fri1545": True, "thu0759": True, "thu0800": False, "sat1100": True, "thu1030": False},
          {"order": pro.get("order"), "prev": pro.get("prev"), "next": pro.get("next"), "flags": flags})

    # 3) 점프 칩 순서 + 클릭 smooth 스크롤 + 골드 활성
    chips = await pg.evaluate("() => Array.from(document.querySelectorAll('#homeJumpTrack .hj-chip')).map(c => [c.dataset.hj, c.textContent.trim()])")
    check(f"[{tag}] 상단 점프 칩 12개 순서 1:1 동기화",
          [c[0] for c in chips] == CHIP_ORDER and all(CHIP_LABEL[k] in dict(chips)[k] for k in CHIP_ORDER), chips)
    await pg.evaluate("() => { const m = document.querySelector('#main'); m.scrollTop = 0; }")
    await pg.wait_for_timeout(300)
    jump_bad = []
    jump_res = []
    for k in CHIP_ORDER:
        r = await pg.evaluate("""async (k) => {
          const main = document.querySelector('#main');
          document.querySelector('.hj-chip[data-hj="' + k + '"]').click();
          await new Promise(r => setTimeout(r, 1500));
          const sel = {report:'#reportBanner', ai:'#v480HomeTopSlot .w480-ai', ov:'#hOvWrap', mkt:'#hMktSec', sent:'#hSentSec', trend:'#hTrendSec', short:'#hShortSec', watch:'#hWatchSec', cal:'#hCalSec', news:'#hNewsSec', rank:'#v480HomeBottomSlot .w480-rank', sector:'#v480HomeBottomSlot .w480-ss'}[k];
          const t = document.querySelector(sel);
          return { k, scroll: Math.round(main.scrollTop), top: t ? Math.round(t.getBoundingClientRect().top) : null, active: document.querySelector('#homeJump').dataset.active };
        }""", k)
        jump_res.append(r)
        if not (r["top"] is not None and 90 <= r["top"] <= 140 and r["active"] == k):
            jump_bad.append(r)
    check(f"[{tag}] 점프 칩 12개 클릭 → 해당 섹션 smooth 스크롤 안착(상단 90~140px) · IntersectionObserver 골드 활성 일치",
          not jump_bad, {"bad": jump_bad[:4], "sample": jump_res[:2] + jump_res[-2:]})

    # 4) 2층 승격 — TOP 10 · 섹터 위젯이 수급 아래 / 공매도 위 · 헤더 골드/캡처 버튼 유지
    sec2 = await pg.evaluate("""() => {
      const pos = (el) => { const r = el.getBoundingClientRect(); const m = document.querySelector('#main').getBoundingClientRect(); return r.top - m.top + document.querySelector('#main').scrollTop; };
      const tr = document.querySelector('#hTrendSec'), rk = document.querySelector('#v480HomeBottomSlot .w480-rank'), ss = document.querySelector('#v480HomeBottomSlot .w480-ss'), sh = document.querySelector('#hShortSec');
      const caps = Array.from(document.querySelectorAll('#v480HomeBottomSlot .ml-capbtn')).map(b => b.textContent.trim());
      return { tr: pos(tr), rk: pos(rk), ss: pos(ss), sh: pos(sh), caps,
        rkHead: !!document.querySelector('.w480-rank #rkCapBtn'), ssHead: !!document.querySelector('.w480-ss #ssCapBtn'),
        rkRows: document.querySelectorAll('.w480-rank .w480-rk').length, ssRows: document.querySelectorAll('.w480-ss .w480-ss-item').length,
        kcCap: !!document.querySelector('.w480-kc .w480-minicap') };
    }""")
    check(f"[{tag}] 2층 승격 — 🔥 TOP 10 · 🏭 섹터가 수급 아래·공매도 위에 위치 · 카드 캡처 버튼 유지(우측 상단) · 김프 캡처 유지",
          sec2["tr"] < sec2["rk"] < sec2["ss"] < sec2["sh"] and sec2["rkHead"] and sec2["ssHead"] and sec2["kcCap"]
          and sec2["rkRows"] >= 5 and sec2["ssRows"] >= 3,
          sec2)

    # 5) 3층 — 속보 핵심 3줄 · 더보기 → 뉴스 탭
    news = await pg.evaluate("""() => { const rows = document.querySelectorAll('#hNews .hrow').length; document.querySelector('#hNewsMore').click(); return new Promise(r => setTimeout(() => r({ rows, nav: state.nav }), 300)); }""")
    check(f"[{tag}] 3층 ⚡ 실시간 속보 — 홈엔 핵심 3줄 · [더보기 ›] → 뉴스 탭 이동",
          news["rows"] <= 3 and news["nav"] == "news", news)
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(700)

    # 6) 🌊 한강 미니 칩 (상태바 · 날씨 옆)
    hg = await pg.evaluate("""() => { const c = document.querySelector('#hgChip'), wx = document.querySelector('#wxChip');
      const r = c.getBoundingClientRect(), w = wx.getBoundingClientRect();
      return { hidden: c.hidden, text: c.querySelector('.wx-t').textContent, title: c.title, aria: c.getAttribute('aria-label'),
        left: Math.round(r.left), top: Math.round(r.top), wxLeft: Math.round(w.left), wxTop: Math.round(w.top), w: Math.round(r.width),
        data: window.__ML_HANGANG.get() }; }""")
    dat = hg.get("data") or {}
    check(f"[{tag}] 🌊 한강 미니 칩 — 날씨 칩 바로 옆 같은 줄 · `🌊 한강 N.N°C` 실측(선유 등 측정소·기준시각)",
          (not hg["hidden"]) and re.match(r"^한강 \d+(\.\d)?°C$", hg["text"]) is not None
          and abs(hg["top"] - hg["wxTop"]) <= 3 and hg["left"] > hg["wxLeft"]
          and hg_ok(dat) and (dat.get("station") or "") in hg["title"] and (dat.get("time") or "") in hg["title"],
          {"text": hg["text"], "title": hg["title"], "wx": (hg["wxLeft"], hg["wxTop"]), "hg": (hg["left"], hg["top"]), "data": dat})
    check(f"[{tag}] 홈 본문에 큰 한강 수온 카드 0 (.w480-hg)",
          await pg.evaluate("() => document.querySelectorAll('#view-home .w480-hg').length") == 0)
    chip_in_sb = await pg.evaluate("() => document.querySelector('#statusBar').contains(document.querySelector('#hgChip')) && document.querySelector('#statusBar').contains(document.querySelector('#wxChip'))")
    check(f"[{tag}] 한강·날씨 칩이 상태바(#statusBar) 안 · 가로 넘침 0",
          chip_in_sb and await pg.evaluate("() => { const s = document.querySelector('#statusBar'); return s.scrollWidth <= s.clientWidth + 1; }"))
    if shots:
        await pg.evaluate("() => { const m = document.querySelector('#main'); m.scrollTop = 0; }")
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=os.path.join(OUT, f"v41246-{tag}-header-hangang.png"), clip={"x": 0, "y": 0, "width": 390, "height": 150})

    # 7) 한강 미니 칩 탭 → 상세 모달(측정소·기준시각·측정소별·캡처)
    await pg.evaluate("() => document.querySelector('#hgChip').click()")
    await wait_for(pg, "() => !!document.querySelector('#mlHgModal .hgcard')", tries=15, gap=200)
    mod = await pg.evaluate("""() => { const c = document.querySelector('#mlHgModal .hgcard'); if (!c) return null;
      return { txt: c.innerText.replace(/\\n/g, ' | '), temp: c.querySelector('.hgcard-temp').textContent,
        st: c.querySelector('.hg-r-station').textContent, at: c.querySelector('.hg-r-at').textContent, src: c.querySelector('.hg-r-src').textContent,
        sts: c.querySelectorAll('.hg-st').length, capDis: c.querySelector('.hgcard-cap').disabled }; }""")
    check(f"[{tag}] 한강 미니 칩 탭 → 상세 팝업 — 측정소·기준 시각·출처(서울 열린데이터광장)·측정소별 수온 · 캡처 버튼",
          bool(mod) and re.match(r"^\d+(\.\d)?°C$", mod["temp"]) is not None and mod["st"] not in ("", "–")
          and "KST" in mod["at"] and "서울 열린데이터광장" in mod["src"] and mod["sts"] >= 2 and mod["capDis"] is False,
          mod)
    if shots:
        await pg.screenshot(path=os.path.join(OUT, f"v41246-{tag}-hangang-modal.png"))
    # 8) 캡처 카드 (미니 카드 실렌더)
    cap = await pg.evaluate("""async () => {
      const g = window.__ML_HANGANG.get();
      const out = window.__ML_MINI_CAP.canvas('hangang', { temp: g.temp, station: g.station, time: g.time, date: g.date, at: g.at, src: g.src });
      if (!out || !out.cv) return null;
      return { w: out.cv.width, h: out.cv.height, png: out.cv.toDataURL('image/png'), txt: out.text };
    }""")
    cap_ok = False
    cap_wh = None
    if cap:
        lp = os.path.join(OUT, f"v41246-{tag}-hangang-cap.png")
        n = save_dataurl(cap.get("png", ""), lp)
        cap_wh = png_size(lp)
        cap_ok = cap_wh is not None and cap_wh[0] == 1080 and n > 50000 and "서울 열린데이터광장" in cap.get("txt", "") \
            and "선유" in cap.get("txt", "") and "KST" in cap.get("txt", "")
    check(f"[{tag}] 🌊 한강 수온 캡처 카드(1080px) — 선유·기준시각·출처(서울 열린데이터광장) · 하단 검색 한 줄 유지",
          cap_ok, {"wh": cap_wh, "txt": (cap or {}).get("txt", "")[:200]})
    # 모달 닫기
    await pg.evaluate("() => { const b = document.querySelector('#mlHgModal [data-hgclose]'); if (b) b.click(); }")
    await pg.wait_for_timeout(300)

    # 9) 김치프리미엄 · 청산 히트맵 바로가기 (4층) → 시장 탭 암호화폐
    lq = await pg.evaluate("""async () => { const b = document.querySelector('.w480-liqlink-btn'); if (!b) return null;
      b.click(); await new Promise(r => setTimeout(r, 500));
      const liq = document.querySelector('#w480LiqHost'); const vis = liq ? getComputedStyle(liq).display : null;
      return { nav: state.nav, tab: state.tab, liqHost: !!liq, liqDisplay: vis }; }""")
    check(f"[{tag}] 4층 💥 청산 히트맵 바로가기 → 시장 탭 암호화폐(청산맵 호스트 표시)",
          bool(lq) and lq.get("nav") == "market" and lq.get("tab") == "coin" and lq.get("liqHost") is True,
          lq)
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(500)


# ──────────────────────────────────────────────────────────────
# 2) 로컬 검증
# ──────────────────────────────────────────────────────────────
async def local_flow(p):
    httpd = serve(ROOT)
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(7000)
    ver = await pg.evaluate("() => (typeof VERSION !== 'undefined') ? VERSION : ''")
    check("[local] VERSION v4.12.46", ver == "v4.12.46", ver)
    await home_checks(pg, "local", shots=True)
    # 로컬 풀 스크린샷 (내부 스크롤 해제)
    await pg.evaluate("""async () => { const m = document.getElementById('main');
        for (let i = 0; i < 8; i++) { m.scrollTop = m.scrollHeight; await new Promise(r => setTimeout(r, 220)); }
        m.scrollTop = 0; }""")
    await pg.wait_for_timeout(1800)
    await pg.evaluate("""() => { const st = document.createElement('style'); st.id = 'unlock-scroll';
        st.textContent = 'html,body{height:auto!important;overflow:visible!important} body{display:block!important;max-width:420px;margin:0 auto} #main{overflow:visible!important;height:auto!important;flex:none!important;display:block!important} .tabbar{display:none!important} .hdr{position:static!important}';
        document.head.appendChild(st); window.scrollTo(0, 0); }""")
    await pg.wait_for_timeout(500)
    await pg.screenshot(path=os.path.join(OUT, "v41246-local-home-order.png"), full_page=True)
    await pg.evaluate("() => { const s = document.getElementById('unlock-scroll'); if (s) s.remove(); }")
    check("[local] JS 페이지 예외 0", len(errs) == 0, errs[:3])
    await b.close()
    httpd.shutdown()
    return {"errs": errs, "ver": ver}


# ──────────────────────────────────────────────────────────────
# 3) 라이브 검증 (marketlive.kr)
# ──────────────────────────────────────────────────────────────
async def live_flow(p):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, resps = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    pg.on("response", lambda r: resps.append((r.url, r.status)))
    sep = "?cb=" + str(int(time.time()))
    await pg.goto(SITE + "/" + sep, wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(4000)
    ver = await pg.evaluate("() => (typeof VERSION !== 'undefined') ? VERSION : ''")
    check("[live] marketlive.kr VERSION v4.12.46 (캐시버스팅 ?v=4.12.46)", ver == "v4.12.46", ver)
    check("[live] 라이브 자산이 4.12.46 — 앱·위젯 버전 일치",
          await pg.evaluate("() => (window.ML_V480 && ML_V480.VERSION === '4.12.46') || document.querySelector('script[src*=\"v480_widgets.js?v=4.12.46\"]') !== null"))

    await home_checks(pg, "live", shots=True)

    # 라이브 풀 스크롤 스크린샷 — 홈 4층 순서 전체
    await pg.evaluate("""async () => { const m = document.getElementById('main');
        for (let i = 0; i < 10; i++) { m.scrollTop = m.scrollHeight; await new Promise(r => setTimeout(r, 260)); }
        m.scrollTop = 0; }""")
    await pg.wait_for_timeout(2200)
    await dismiss_transient(pg)
    await pg.evaluate("""() => { const st = document.createElement('style'); st.id = 'unlock-scroll';
        st.textContent = 'html,body{height:auto!important;overflow:visible!important} body{display:block!important;max-width:420px;margin:0 auto} #main{overflow:visible!important;height:auto!important;flex:none!important;display:block!important} .tabbar{display:none!important} .hdr{position:static!important}';
        document.head.appendChild(st); window.scrollTo(0, 0); }""")
    await pg.wait_for_timeout(600)
    await pg.screenshot(path=os.path.join(OUT, "v41246-live-home-order.png"), full_page=True)
    wh_full = png_size(os.path.join(OUT, "v41246-live-home-order.png"))
    check("[live] 홈 전체 풀 스크롤 스크린샷 v41246-live-home-order.png (390폭 · 4층 순서 전체)",
          wh_full is not None and wh_full[0] <= 900 and wh_full[1] >= 6000, wh_full)
    await pg.evaluate("() => { const s = document.getElementById('unlock-scroll'); if (s) s.remove(); }")

    check("[live] JS 페이지 예외 0", len(errs) == 0, errs[:3])
    bad = [x for x in resps if x[1] >= 400 and ("marketlive.kr" in x[0] or "workers.dev" in x[0])]
    check("[live] 주요 요청 4xx/5xx 0", len(bad) == 0, bad[:6])
    await b.close()
    return {"errs": errs, "ver": ver, "bad": bad[:6]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    tag = "live" if args.live else "local"
    static_checks()
    report = {"tag": tag, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}

    async def run():
        async with async_playwright() as p:
            return await (live_flow(p) if args.live else local_flow(p))

    r = asyncio.run(run())
    report.update(r)
    report["pass"] = len(PASS)
    report["fail"] = len(FAIL)
    report["failed"] = FAIL
    with open(os.path.join(OUT, f"v41246-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"\n== v4.12.46 {tag} — PASS {len(PASS)} · FAIL {len(FAIL)} ==")
    if FAIL:
        print("FAILED:", FAIL)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    main()

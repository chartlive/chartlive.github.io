#!/usr/bin/env python3
"""v4.12.4 검수 — 차트 현재가 수평선 유지 + PC 엑스박스(미지원 이모지) 전수 수정

정적:
  · 버전 4.12.4 (app·v480_widgets·v483_report·sw ml-v4.12.4·?v=4.12.4·manifest) · 워커는 그대로(v1.9.22/site 4.12.3)
  · 공지사항 최상단 v4.12.4(2026.12.21) 4개국어 3줄 · NOTICE_LATEST 4.12.4 · 개발 용어 0
  · 프론트 전체(HTML·JS·CSS·i18n·sw·about/privacy/en/ja/zh) 엑스박스 위험 문자 0건
    - 국기 이모지(Regional Indicator) 0 · 최신 유니코드 이모지(🪙🪷🪂🪑🪔🪟🪢🪵🫣🩺🛟🟠🟡🟢🟩) 0 · 𝕏 0
    - 변이선택자(\uFE0F) 빠진 텍스트 기본 이모지(🕹🏛🌡🛠🗑🗓) 0
  · 인라인 SVG 아이콘 CSS(.ml-i-coin·.ml-i-lotus·.ml-i-moktak·.ml-i-incense·.ml-i-chair·.ml-i-window·.ml-i-chute)
    + 국기 배지(.ml-flag.kr/us/jp/cn/eu/gb/ca/au/nz/ch) + CSS 색 점(.ml-dot) · 표준 이모지 폰트 폴백
  · 김치프리미엄 카드 = .ml-i-coin / 국내·미장·캘린더 = .ml-flag / 뉴스 칩 = .ml-flag + .ml-i-coin
  · app.js 차트: 크로스헤어 중 현재가선 유지(lastPriceGuide 항상 그림 · 십자가 아래→마지막 z-order ·
    겹침 시 십자가 가격표 ±18px 회피 · 십자가 선 [2,2] 밝은 점선)
브라우저 PC(1280×800):
  · 홈·시장 10탭·캘린더·뉴스·개미놀이터·설정·상세시트·공지모달·리포트모달 전수 — 위험 문자 0 · 미지원(tofu) 글리프 0
  · 화면 텍스트 + Canvas fillText 기록 모두 검사 · .ml-i/.ml-flag/.ml-dot 인라인 SVG 배경 정상 표시
  · 김치프리미엄 카드 클로즈업 스크린샷 · PC 홈/시장/캘린더/뉴스/공지/리포트 스크린샷
  · 차트(nqf 일봉) 마우스 호버: 현재가 수평 점선·우측 현재가 배지 유지 + 십자가 가로/세로 선 동시 표시
    (픽셀 실측: 현재가 줄 채움 비율 ≥90% 유지 · 배지 채움 ≥90% 유지 · 십자가 줄/열 변화 픽셀 >0 · 배지 2개 겹침 회피)
브라우저 모바일(390×844):
  · 홈·시장(코인)·뉴스·캘린더·개미놀이터·설정 — 위험 문자 0 · 미지원 글리프 0 · 가로 넘침 0 · 김치프리미엄 동일 표시
  · 차트 터치 십자가: 현재가 점선+현재가 배지 유지 + 십자가 선 동시 표시 · 현재가 근처 터치 시 배지 2개 모두 표시
  · JS 예외 0 · 페이지 오류 0 · 4xx 리소스 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4124.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4124.py --live
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4124.py --local --live
"""
import argparse
import asyncio
import functools
import glob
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
UA_PC = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
UA_M = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8996

PASS, FAIL = [], []
T0 = time.time()

# 위험 문자(엑스박스 원인) — 소스 전수 스캔용
RISKY_CHARS = set("🪙🪂🪑🪔🪟🪢🪵🪷🫣🩺🛟🟠🟡🟢🟩𝕏")
FLAG_RE = re.compile(r"[\U0001F1E6-\U0001F1FF]")
NEEDVS = set("🕹🏛🌡🛠🗑🗓")
RISKY_JS_PATTERN = r"[\u{1F1E6}-\u{1F1FF}]|[\u{1F7E0}-\u{1F7EB}]|[\u{1FA70}-\u{1FAFF}]|\u{1F6DF}|\u{1D54F}"
RISKY_JS_RE = "/" + RISKY_JS_PATTERN + "/gu"


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:1000]) if detail != "" else ""))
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


def risky_source_hits(text):
    hits = []
    for i, line in enumerate(text.split("\n"), 1):
        if FLAG_RE.search(line) or any(c in RISKY_CHARS for c in line):
            hits.append((i, line.strip()[:140]))
            continue
        for j, ch in enumerate(line):
            if ch in NEEDVS and (j + 1 >= len(line) or line[j + 1] != "\uFE0F"):
                hits.append((i, "[VS16 누락 " + ch + "] " + line.strip()[:140]))
                break
    return hits


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    wid = read("v480_widgets.js")
    sw = read("sw.js")
    idx = read("index.html")
    rep = read("v483_report.js")
    nrk = read("v486_news_rank.js")
    css = read("styles.css")
    wcss = read("v480_widgets.css")
    i18n = read("i18n-data.js")
    about = read("about.html")
    privacy = read("privacy.html")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")
    wrk = read("worker/index.js")

    check("버전 4.12.4 — app·v480_widgets·v483_report·sw ml-v4.12.4·?v=4.12.4·manifest",
          "const VERSION = 'v4.12.4';" in app and "const VERSION = '4.12.4';" in wid
          and "var VERSION = '4.12.4';" in rep and "const VERSION = 'ml-v4.12.4';" in sw
          and 'app.js?v=4.12.4' in idx and '?v=4.12.3' not in idx
          and '?v=4.12.4' in about and '?v=4.12.4' in privacy
          and '?v=4.12.4' in man and '?v=4.12.4' in wman
          and '4.12.3' not in man and '4.12.3' not in wman,
          {"app": "const VERSION = 'v4.12.4';" in app, "wid": "const VERSION = '4.12.4';" in wid,
           "rep": "var VERSION = '4.12.4';" in rep, "sw": "ml-v4.12.4" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.4 쿼리 · 이전 4.12.3 없음",
              "?v=4.12.4" in s and "?v=4.12.3" not in s and "4.12.3" not in s)
    check("sw.js v4.12.4 주석 · 캐시 ml-v4.12.4",
          "* v4.12.4:" in sw and "캐시 ml-v4.12.4" in sw and "전 ?v= 쿼리 4.12.4" in sw)
    check("워커 파일은 건드리지 않음 — v1.9.22 · site 4.12.3 유지",
          "v: '1.9.22'" in wrk and "site: '4.12.3'" in wrk)

    m_latest = re.search(r"const NOTICE_LATEST = '([^']+)';", wid)
    notice_seg = wid[wid.find('{ ver: "v4.12.4"'):wid.find('{ ver: "v4.12.3"')] if 'ver: "v4.12.4"' in wid else ""
    check("공지사항 최상단 v4.12.4(2026.12.21) · NOTICE_LATEST 4.12.4 · 4개국어 3줄",
          m_latest is not None and m_latest.group(1) == "4.12.4"
          and re.search(r'ver: "v4\.12\.4", date: "2026\.12\.21"', wid) is not None
          and wid.index('ver: "v4.12.4"') < wid.index('ver: "v4.12.3"')
          and "현재가 줄 유지" in notice_seg and "Chart last-price line stays on" in notice_seg
          and "图表现价线保持显示" in notice_seg and "現在値ラインを維持" in notice_seg
          and notice_seg.count("[\"") >= 3,
          m_latest.group(0) if m_latest else None)
    check("공지사항 v4.12.4 — 개발 용어 0 (API·캐시·배포·빌드·커밋·버그 없음)",
          bool(notice_seg) and not re.search(r"API|캐시|배포|빌드|커밋|버그|DOM|CSS|SVG", notice_seg))

    # ── 프론트 전체 위험 문자 0건 ──
    files = ["index.html", "app.js", "v480_widgets.js", "v483_report.js", "v486_news_rank.js",
             "i18n-data.js", "i18n.js", "styles.css", "v480_widgets.css", "v483_report.css",
             "v486_news_rank.css", "about.html", "privacy.html", "sw.js", "manifest.json",
             "manifest.webmanifest"]
    for pat in ("en/*", "ja/*", "zh/*"):
        files += [os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, pat))]
    all_hits = {}
    for f in files:
        try:
            hits = risky_source_hits(read(f))
        except Exception:
            continue
        if hits:
            all_hits[f] = hits[:6]
    check(f"프론트 전체({len(files)}개 파일) 엑스박스 위험 문자 0건 — 국기·최신 이모지·𝕏·VS16 누락 전수",
          not all_hits, all_hits)
    check("styles.css — 표준 이모지 폰트 폴백(Segoe UI Emoji·Segoe UI Symbol·Apple Color Emoji·Noto Color Emoji)",
          '"Segoe UI Emoji"' in css and '"Segoe UI Symbol"' in css
          and '"Apple Color Emoji"' in css and '"Noto Color Emoji"' in css)
    check("styles.css — 인라인 SVG 아이콘·국기 배지·색 점 정의",
          all(x in css for x in (".ml-i-coin{", ".ml-i-lotus{", ".ml-i-moktak{", ".ml-i-incense{",
                                 ".ml-i-chair{", ".ml-i-window{", ".ml-i-chute{",
                                 ".ml-flag.kr{", ".ml-flag.us{", ".ml-flag.jp{", ".ml-flag.eu{",
                                 ".ml-dot.green{", ".ml-dot.red{", ".ml-dot.blue{", ".ml-dot.orange{")))

    check("김치프리미엄 카드 — .w480-ic 안 .ml-i-coin 인라인 SVG · 캔버스 캡처 아이콘 '₩'",
          '<span class="w480-ic"><span class="ml-i ml-i-coin" aria-hidden="true"></span></span>' in wid
          and "icon = '₩'; title = T('kcTitle');" in wid)
    check("app.js — mlIco/mlFlag 헬퍼 · CATS 암호화폐·국내증시/미국증시·시장 카드·뉴스 칩 교체",
          "const mlIco = (name)" in app and "const mlFlag = (cc)" in app
          and "icon: mlIco('coin') }," in app
          and "CAL_FLAG = { USD: mlFlag('us')" in app
          and "label: mlFlag('kr') + ' 국내'" in app and "label: mlIco('coin') + ' 코인'" in app
          and "kr:     { icon: '🏠', label: '국내 증시 핫뉴스' }" in app
          and "coin:   { icon: '💰', label: '코인 핫뉴스' }" in app
          and "modeTxt = kr ? '한국식' : '미국식';" in app)
    check("index.html — 캘린더 필터 국기 배지 · 히트맵 색 점 · 기사 번역 버튼 국기 배지",
          '<span class="ml-flag us"' in idx and '<span class="ml-flag kr"' in idx
          and '<span class="ml-dot green"' in idx and '<span class="ml-dot blue"' in idx)
    check("리포트·뉴스랭킹 — 미장 아이콘 🌃 · 코인 💰 (미지원 이모지 제거)",
          "icon: '🌃', market: 'us'" in rep
          and "label: '미장',           icon: '🌃'" in nrk and "icon: '💰'" in nrk)
    check("개미놀이터 — 연꽃·목탁·향·의자·창가·낙하산·동전 버튼/판정 SVG 아이콘",
          all(x in wid for x in ("ml-i-lotus", "ml-i-moktak", "ml-i-incense", "ml-i-chair",
                                 "ml-i-window", "ml-i-chute", "ml-i-coin", "ml-dot orange")))

    # 차트 현재가선 유지 코드
    check("차트 코드 — 크로스헤어 중 현재가선 숨김 분기 제거 · lastPriceGuide 항상 그림",
          "if (!(CH.hover && isNum(CH.hover.idx))) {" not in app
          and "let lastPriceGuide = null;" in app
          and "if (lastPriceGuide && Math.abs(tagY - lastPriceGuide.y) < 18)" in app
          and "ctx.setLineDash([2, 2])" in app
          and "/* v4.12.4 · 현재가 수평 점선 + Y축 현재가 배지 — 십자가보다 위(마지막)에 항상 그려 가려지지 않게 한다 */" in app)


# ══════════════════════════ 브라우저 헬퍼 ══════════════════════════
INIT_JS = r"""
window.__canvasTexts = [];
(() => {
  const of = CanvasRenderingContext2D.prototype.fillText;
  CanvasRenderingContext2D.prototype.fillText = function (text, ...args) {
    try { if (window.__canvasTexts.length < 12000) window.__canvasTexts.push(String(text)); } catch (_) {}
    return of.call(this, text, ...args);
  };
  const os = CanvasRenderingContext2D.prototype.strokeText;
  CanvasRenderingContext2D.prototype.strokeText = function (text, ...args) {
    try { if (window.__canvasTexts.length < 12000) window.__canvasTexts.push(String(text)); } catch (_) {}
    return os.call(this, text, ...args);
  };
})();
"""

PAGE_SCAN_JS = r"""
() => {
  const txt = document.body.innerText || '';
  const reRisky = /%s/gu;
  const risky = [...new Set(txt.match(reRisky) || [])];
  // 미지원(tofu) 글리프 판별 — 미할당 코드포인트(U+10FFFF·U+0378) 렌더 결과와 픽셀 동일 여부
  const cv = document.createElement('canvas'); cv.width = 64; cv.height = 64;
  const x = cv.getContext('2d', { willReadFrequently: true });
  const draw = (ch) => {
    x.fillStyle = '#000'; x.fillRect(0, 0, 64, 64);
    x.fillStyle = '#fff'; x.font = '32px "Pretendard","Segoe UI Emoji","Noto Color Emoji",sans-serif';
    x.textBaseline = 'top'; x.fillText(ch, 8, 8);
    return new Uint8ClampedArray(x.getImageData(0, 0, 64, 64).data);
  };
  const eq = (a, b) => { if (a.length !== b.length) return false; for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false; return true; };
  const refs = [draw('\u{10FFFF}'), draw('\u{0378}')];
  const sym = [...new Set(txt.match(/[\u{1F000}-\u{1FAFF}\u{2300}-\u{27BF}\u{2B00}-\u{2BFF}]/gu) || [])];
  const tofu = [], blank = [];
  for (const ch of sym) {
    const img = draw(ch);
    let nonblack = 0;
    for (let i = 0; i < img.length; i += 4) if (img[i] + img[i + 1] + img[i + 2] > 30) nonblack++;
    if (refs.some(r => eq(img, r))) tofu.push(ch);
    else if (nonblack === 0 && !/\s/.test(ch)) blank.push(ch);
  }
  const icoStats = (sel) => {
    const els = [...document.querySelectorAll(sel)];
    let vis = 0, bgOk = 0;
    for (const e of els) {
      const b = e.getBoundingClientRect();
      if (b.width > 0 && b.height > 0 && e.offsetParent !== null) {
        vis++;
        if (/data:image\/svg\+xml/.test(getComputedStyle(e).backgroundImage)) bgOk++;
      }
    }
    return { n: els.length, vis, bgOk };
  };
  const doc = document.documentElement;
  return {
    risky, tofu, blank, nSym: sym.length, textLen: txt.length,
    icons: {
      coin: icoStats('.ml-i-coin'), lotus: icoStats('.ml-i-lotus'), flag: icoStats('.ml-flag'),
      dot: icoStats('.ml-dot'), any: icoStats('.ml-i'),
    },
    bodyFont: getComputedStyle(document.body).fontFamily,
    ovf: doc.scrollWidth - doc.clientWidth,
  };
}
""" % RISKY_JS_PATTERN

CANVAS_SCAN_JS = r"""
() => {
  const all = (window.__canvasTexts || []).join('\n');
  const re = /%s/gu;
  const risky = [...new Set(all.match(re) || [])];
  const cv = document.createElement('canvas'); cv.width = 64; cv.height = 64;
  const x = cv.getContext('2d', { willReadFrequently: true });
  const draw = (ch) => {
    x.fillStyle = '#000'; x.fillRect(0, 0, 64, 64);
    x.fillStyle = '#fff'; x.font = '32px "Pretendard","Segoe UI Emoji","Noto Color Emoji",sans-serif';
    x.textBaseline = 'top'; x.fillText(ch, 8, 8);
    return new Uint8ClampedArray(x.getImageData(0, 0, 64, 64).data);
  };
  const eq = (a, b) => { if (a.length !== b.length) return false; for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false; return true; };
  const refs = [draw('\u{10FFFF}'), draw('\u{0378}')];
  const sym = [...new Set(all.match(/[\u{1F000}-\u{1FAFF}\u{2300}-\u{27BF}\u{2B00}-\u{2BFF}]/gu) || [])];
  const tofu = [];
  for (const ch of sym) { const img = draw(ch); if (refs.some(r => eq(img, r))) tofu.push(ch); }
  return { n: (window.__canvasTexts || []).length, risky, tofu, tail: (window.__canvasTexts || []).slice(-3) };
}
""" % RISKY_JS_PATTERN

CH_SETUP_JS = r"""
() => {
  const cv = document.querySelector('#chartCanvas'); const g = CH.geo; if (!cv || !g) return null;
  const dpr = cv.width / cv.clientWidth;
  const ctx = cv.getContext('2d', { willReadFrequently: true });
  const W = cv.width, H = cv.height;
  const img = ctx.getImageData(0, 0, W, H);
  const it = CH.item || {};
  const lq = (typeof coinUsdtOn === 'function' && coinUsdtOn(it)) ? (okxQuoteOf(it) || {}) : (state.quotes[it.id] || {});
  let p = lq.p;
  if (!(p >= g.lo && p <= g.hi)) {
    const cs = CH.candles || [];
    const k = Math.max(0, Math.min(cs.length - 1, Math.round(g.b)));
    p = cs.length ? cs[k].c : NaN;
  }
  const yCss = g.padT + (1 - (p - g.lo) / (g.hi - g.lo)) * g.priceH;
  const b = cv.getBoundingClientRect();
  window.__v4124 = { dpr, W, H, g: Object.assign({}, g), p, yCss, base: new Uint8ClampedArray(img.data),
                     rect: { l: b.left, t: b.top, w: b.width, h: b.height } };
  return { dpr, g: Object.assign({}, g), p, yCss, rect: window.__v4124.rect,
           hover: CH.hover ? { idx: CH.hover.idx, y: CH.hover.y } : null };
}
"""

CH_MEASURE_JS = r"""
() => {
  const S = window.__v4124; if (!S) return null;
  const cv = document.querySelector('#chartCanvas'); const g = S.g, dpr = S.dpr, W = S.W, H = S.H;
  const ctx = cv.getContext('2d', { willReadFrequently: true });
  const img = ctx.getImageData(0, 0, W, H).data;
  const base = S.base;
  const satAt = (i) => Math.max(img[i], img[i + 1], img[i + 2]) - Math.min(img[i], img[i + 1], img[i + 2]);
  const rowStats = (yCss, x0, x1) => {
    let sat = 0, bright = 0, n = 0;
    const yy = Math.round(yCss * dpr);
    for (let x = Math.round(x0 * dpr); x < Math.round(x1 * dpr); x++) {
      const i = (yy * W + x) * 4; const r = img[i], gg = img[i + 1], b = img[i + 2];
      n++; if (Math.max(r, gg, b) - Math.min(r, gg, b) > 35) sat++;
      if ((r + gg + b) / 3 > 90) bright++;
    }
    return { sat, bright, n };
  };
  const badgeStats = (yCss) => {
    let sat = 0, white = 0, n = 0;
    const x0 = Math.round((g.padL + g.plotW + 3) * dpr), x1 = Math.round((g.W - 2) * dpr);
    const y0 = Math.max(0, Math.round((yCss - 8.5) * dpr)), y1 = Math.min(H - 1, Math.round((yCss + 8.5) * dpr));
    for (let y = y0; y <= y1; y++) for (let x = x0; x < x1; x++) {
      const i = (y * W + x) * 4; const r = img[i], gg = img[i + 1], b = img[i + 2];
      n++; if (Math.max(r, gg, b) - Math.min(r, gg, b) > 35) sat++;
      if (r > 220 && gg > 220 && b > 220) white++;
    }
    return { sat, white, n };
  };
  const runCount = () => {
    // 우측 가격 배지 왼쪽 안쪽(글자 시작 전) 세로 열에서 채워진 색 띠 개수 — 현재가 배지 + 십자가 가격표가 모두 보이면 2개
    // (모서리 둥글기의 1px 안티앨리어스 조각은 5px 미만이라 세지 않는다)
    const x = Math.round((g.padL + g.plotW + 5.2) * dpr);
    let runs = 0, start = -1;
    for (let y = Math.round(g.padT * dpr); y <= Math.round((g.padT + g.priceH) * dpr); y++) {
      const i = (y * W + x) * 4; const s = satAt(i) > 35 && img[i + 3] > 100;
      if (s && start < 0) start = y;
      if (!s && start >= 0) { if ((y - start) / dpr >= 5) runs++; start = -1; }
    }
    if (start >= 0 && (Math.round((g.padT + g.priceH) * dpr) - start) / dpr >= 5) runs++;
    return runs;
  };
  const diffRow = (yCss, x0, x1) => {
    let best = 0;
    for (let dy = -1.5; dy <= 1.5; dy += 0.5) {
      const yy = Math.round((yCss + dy) * dpr); let n = 0;
      for (let x = Math.round(x0 * dpr); x < Math.round(x1 * dpr); x++) {
        const i = (yy * W + x) * 4;
        if (Math.abs(img[i] - base[i]) > 25 || Math.abs(img[i + 1] - base[i + 1]) > 25 || Math.abs(img[i + 2] - base[i + 2]) > 25) n++;
      }
      if (n > best) best = n;
    }
    return best;
  };
  const diffCol = (xCss, y0, y1) => {
    let best = 0;
    for (let dx = -1.5; dx <= 1.5; dx += 0.5) {
      const xx = Math.round((xCss + dx) * dpr); let n = 0;
      for (let y = Math.round(y0 * dpr); y < Math.round(y1 * dpr); y++) {
        const i = (y * W + xx) * 4;
        if (Math.abs(img[i] - base[i]) > 25 || Math.abs(img[i + 1] - base[i + 1]) > 25 || Math.abs(img[i + 2] - base[i + 2]) > 25) n++;
      }
      if (n > best) best = n;
    }
    return best;
  };
  const hv = CH.hover && isNum(CH.hover.idx) ? CH.hover : null;
  let rowDiff = null, colDiff = null, hoverX = null;
  if (hv) {
    hoverX = g.padL + ((hv.idx - g.a) / (g.b - g.a)) * g.plotW;
    rowDiff = diffRow(hv.y, g.padL, g.padL + g.plotW);
    colDiff = diffCol(hoverX, g.padT, g.padT + g.priceH);
  }
  return {
    hover: hv ? { idx: hv.idx, y: hv.y } : null, pinned: !!CH.pinned, hoverX,
    yCss: S.yCss, rect: S.rect,
    lastRow: rowStats(S.yCss, g.padL, g.padL + g.plotW),
    lastBadge: badgeStats(S.yCss), badgeRuns: runCount(),
    rowDiff, colDiff,
  };
}
"""

WAIT_CHART_JS = r"""
([id, range]) => {
  if (typeof CH === 'undefined' || !CH.item || CH.item.id !== id) return false;
  if (CH.busy || !CH.candles || CH.candles.length < 3) return false;
  if (range && CH.range !== range) return false;
  return true;
}
"""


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
        await pg.evaluate("() => { document.querySelectorAll('.w480-ci-toast,[id^=\"evb\"],.evb').forEach(e => e.remove()); }")
    except Exception:
        pass


async def wait_chart(pg, cid, range_, ms=35000):
    try:
        await pg.wait_for_function(WAIT_CHART_JS, arg=[cid, range_], timeout=ms)
        await pg.wait_for_timeout(1200)
        return True
    except Exception:
        return False


def new_listeners(pg, errs, bad, is_live):
    def on_console(m):
        if m.type == "error":
            t = m.text
            if any(k in t for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR",
                                    "ERR_", "THREE.WebGLProgram", "Shader Error")):
                return
            errs.append("console:" + t)

    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", on_console)
    pg.on("response", lambda r: bad.append((r.status, r.url))
          if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url) else None)


async def scan_step(pg, label, tag, errs, bad, is_live, shot_name=None):
    await dismiss_transient(pg)
    s = await pg.evaluate(PAGE_SCAN_JS)
    ok = (not s["risky"]) and (not s["tofu"]) and s["ovf"] <= 0
    check(f"[{tag}] {label} — 위험 문자 {len(s['risky'])} · 미지원 글리프 {len(s['tofu'])} · 가로 넘침 {s['ovf']}px",
          ok, {"risky": s["risky"], "tofu": s["tofu"], "blank": s["blank"], "ovf": s["ovf"], "textLen": s["textLen"]})
    if shot_name:
        p = await shot(pg, os.path.join(OUT, shot_name))
        check(f"[{tag}] 스크린샷 — {os.path.basename(p)}", os.path.exists(p), p)
    return s


async def pc_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", user_agent=UA_PC)
    pg = await ctx.new_page()
    await pg.add_init_script(INIT_JS)
    errs, bad = [], []
    new_listeners(pg, errs, bad, is_live)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.4'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#view-home')", timeout=30000)
    await pg.wait_for_timeout(3000)
    await dismiss_transient(pg)
    check(f"[{tag}] 페이지 로드 — VERSION " + await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'"),
          await pg.evaluate("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.4'"))

    font = await pg.evaluate("() => getComputedStyle(document.body).fontFamily")
    check(f"[{tag}] body 폰트 스택 — 표준 이모지 폴백 포함",
          all(k in font for k in ("Segoe UI Emoji", "Segoe UI Symbol", "Apple Color Emoji", "Noto Color Emoji")), font)

    # ── 1) PC 홈 + 김치프리미엄 클로즈업 ──
    ks = await pg.evaluate("""() => {
      const k = document.querySelector('.w480-kc');
      if (!k) return null;
      k.scrollIntoView({ block: 'center' });
      const ic = k.querySelector('.w480-hd .w480-ic .ml-i-coin');
      const hb = k.querySelector('.w480-hd-b b');
      const b = ic ? ic.getBoundingClientRect() : null;
      return {
        title: hb ? hb.textContent.trim() : '',
        ic: b ? { w: Math.round(b.width * 10) / 10, h: Math.round(b.height * 10) / 10,
                  bg: getComputedStyle(ic).backgroundImage.slice(0, 48) } : null,
        val: (k.querySelector('.w480-kc-val') || {}).textContent || '',
      };
    }""")
    ok_kc = (ks is not None and ks["title"] == "김치프리미엄" and ks["ic"] is not None
             and ks["ic"]["w"] >= 12 and ks["ic"]["h"] >= 12
             and ks["ic"]["bg"].startswith("url(\"data:image/svg+xml"))
    check(f"[{tag}] 김치프리미엄 카드 — 글자 앞 .ml-i-coin 인라인 SVG 표시(□ 없음) · 크기 {ks['ic']['w'] if ks else None}×{ks['ic']['h'] if ks else None}",
          bool(ok_kc), ks)
    if ks:
        try:
            await pg.locator(".w480-kc").screenshot(path=os.path.join(OUT, f"v4124-{tag}-kimchi-closeup.png"))
            check(f"[{tag}] 스크린샷 — v4124-{tag}-kimchi-closeup.png", True)
        except Exception as ex:
            check(f"[{tag}] 김치프리미엄 클로즈업 스크린샷", False, str(ex))
    await pg.evaluate("() => { try { appScrollTo(0); } catch (_) { window.scrollTo(0, 0); const m = document.querySelector('#main'); if (m) m.scrollTop = 0; } }")
    await pg.wait_for_timeout(400)
    s0 = await scan_step(pg, "PC 홈(1280×800)", tag, errs, bad, is_live, f"v4124-{tag}-home.png")
    ico = s0["icons"]
    check(f"[{tag}] 홈 아이콘 렌더 — .ml-i 표시 {ico['any']['vis']}개(배경 SVG {ico['any']['bgOk']}) · .ml-flag 표시 {ico['flag']['vis']}개 · .ml-dot {ico['dot']['vis']}개",
          ico["any"]["vis"] >= 1 and ico["any"]["vis"] == ico["any"]["bgOk"]
          and ico["flag"]["vis"] >= 1 and ico["flag"]["vis"] == ico["flag"]["bgOk"], ico)

    # ── 2) PC 시장 10탭 전수 ──
    await pg.wait_for_function("() => typeof setNav === 'function' && typeof selectTab === 'function'", timeout=20000)
    await pg.evaluate("() => { setNav('market'); selectTab('idx'); }")
    await pg.wait_for_timeout(1100)
    s_idx = await scan_step(pg, "PC 시장 지수 탭", tag, errs, bad, is_live, f"v4124-{tag}-market-idx.png")
    tabs = ["watch", "idx", "fut", "stk", "coin", "fx", "etf", "semi", "cmd", "bond"]
    tab_ok, tab_det = True, {}
    for tb in tabs:
        try:
            await pg.evaluate("(t) => selectTab(t)", tb)
        except Exception as ex:
            tab_ok = False; tab_det[tb] = str(ex); continue
        await pg.wait_for_timeout(1000 if tb in ("stk", "coin", "semi") else 550)
        st = await pg.evaluate(PAGE_SCAN_JS)
        tab_det[tb] = {"risky": st["risky"], "tofu": st["tofu"], "ovf": st["ovf"], "len": st["textLen"]}
        if st["risky"] or st["tofu"] or st["ovf"] > 0:
            tab_ok = False
    check(f"[{tag}] PC 시장 10탭(관심·지수·선물·주식·암호화폐·환율·ETF·반도체·원자재·채권) — 위험 문자 0 · 미지원 글리프 0 · 넘침 0",
          tab_ok, tab_det)

    await pg.evaluate("() => selectTab('coin')")
    await pg.wait_for_timeout(900)
    coin_ic = await pg.evaluate("""() => {
      const vis = (e) => { if (!e) return false; const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && e.offsetParent !== null; };
      const headerIc = [...document.querySelectorAll('.sec .ml-i-coin, .cr-lb .ml-i-coin, .cb-chip .ml-i-coin')].find(vis);
      const tabIc = document.querySelector('.tab[data-tab="coin"] .ml-i-coin');
      const info = (e) => e ? { vis: vis(e), bg: /data:image\\/svg\\+xml/.test(getComputedStyle(e).backgroundImage),
                                w: Math.round(e.getBoundingClientRect().width) } : null;
      return { header: info(headerIc), tab: info(tabIc) };
    }""")
    check(f"[{tag}] 암호화폐 탭 — 항목 이름 앞 .ml-i-coin 인라인 SVG(헤더·탭) 표시",
          bool(coin_ic["header"] and coin_ic["header"]["vis"] and coin_ic["header"]["bg"]
               and coin_ic["tab"] and coin_ic["tab"]["vis"] and coin_ic["tab"]["bg"]), coin_ic)
    await scan_step(pg, "PC 시장 암호화폐 탭", tag, errs, bad, is_live, f"v4124-{tag}-market-coin.png")

    await pg.evaluate("() => selectTab('stk')")
    await pg.wait_for_timeout(1300)
    stk_flags = await pg.evaluate("""() => {
      const vis = (e) => { if (!e) return false; const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && e.offsetParent !== null; };
      const kr = document.querySelector('[data-stkmkt="KR"] .ml-flag.kr');
      const us = document.querySelector('[data-stkmkt="US"] .ml-flag.us');
      const info = (e) => e ? { vis: vis(e), bg: /data:image\\/svg\\+xml/.test(getComputedStyle(e).backgroundImage), w: Math.round(e.getBoundingClientRect().width), h: Math.round(e.getBoundingClientRect().height) } : null;
      return { kr: info(kr), us: info(us) };
    }""")
    check(f"[{tag}] 국장/미장 칩 — .ml-flag.kr · .ml-flag.us 인라인 SVG 국기 배지 표시",
          all(stk_flags[k] and stk_flags[k]["vis"] and stk_flags[k]["bg"] and stk_flags[k]["w"] >= 10
              for k in ("kr", "us")), stk_flags)
    await scan_step(pg, "PC 시장 주식(국장) 탭", tag, errs, bad, is_live, f"v4124-{tag}-market-stk-kr.png")
    try:
        await pg.evaluate("() => { const b = document.querySelector('[data-stkmkt=\"US\"]'); if (b) b.click(); }")
        await pg.wait_for_timeout(1100)
        s_us = await pg.evaluate(PAGE_SCAN_JS)
        check(f"[{tag}] 주식(미장) 전환 — 위험 문자 0 · 미지원 글리프 0 · 넘침 0",
              not s_us["risky"] and not s_us["tofu"] and s_us["ovf"] <= 0,
              {"risky": s_us["risky"], "tofu": s_us["tofu"], "ovf": s_us["ovf"]})
        await pg.evaluate("() => { const b = document.querySelector('[data-stkmkt=\"KR\"]'); if (b) b.click(); }")
        await pg.wait_for_timeout(600)
    except Exception:
        pass

    # ── 3) 캘린더 ──
    await pg.evaluate("() => setNav('calendar')")
    await pg.wait_for_timeout(1300)
    try:
        await pg.wait_for_function("() => document.querySelectorAll('.cev, .cal-row').length >= 1", timeout=12000)
    except Exception:
        pass
    await pg.wait_for_timeout(800)
    cal = await pg.evaluate("""() => {
      const vis = (e) => { if (!e) return false; const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && e.offsetParent !== null; };
      const chips = [...document.querySelectorAll('#calChips .ml-flag')].map(e => ({ cls: e.className, vis: vis(e), bg: /data:image\\/svg\\+xml/.test(getComputedStyle(e).backgroundImage) }));
      const badges = [...document.querySelectorAll('#calBody .badge .ml-flag, #calBody .cal-row .badge .ml-flag')];
      return { chips, nBadges: badges.length, badgeVis: badges.filter(vis).length,
               ev: document.querySelectorAll('.cev, .cal-row').length };
    }""")
    check(f"[{tag}] 캘린더 필터 국기 배지 5개(US·KR·JP·EU) + 일정 배지 .ml-flag 렌더",
          len(cal["chips"]) >= 4 and all(c["vis"] and c["bg"] for c in cal["chips"])
          and cal["ev"] >= 1 and (cal["nBadges"] == 0 or cal["badgeVis"] >= 1),
          {"chips": len(cal["chips"]), "badges": cal["nBadges"], "badgeVis": cal["badgeVis"], "ev": cal["ev"]})
    await scan_step(pg, "PC 캘린더", tag, errs, bad, is_live, f"v4124-{tag}-calendar.png")

    # ── 4) 뉴스 ──
    await pg.evaluate("() => setNav('news')")
    await pg.wait_for_timeout(1800)
    news_ic = await pg.evaluate("""() => {
      const vis = (e) => { if (!e) return false; const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && e.offsetParent !== null; };
      const chk = (sel) => { const e = document.querySelector(sel); return e ? { vis: vis(e), bg: /data:image\\/svg\\+xml/.test(getComputedStyle(e).backgroundImage) } : null; };
      const chips = [...document.querySelectorAll('#newsChips button')].map(b => b.textContent.trim());
      return { kr: chk('#newsChips .ml-flag.kr'), coin: chk('#newsChips .ml-i-coin'), chips,
               rank: [...document.querySelectorAll('.nrk-chip')].map(e => e.textContent.trim()).slice(0, 8) };
    }""")
    check(f"[{tag}] 뉴스 분류 칩 — 국내 .ml-flag.kr · 코인 .ml-i-coin 표시 · 구분 칩 {len(news_ic['chips'])}개",
          bool(news_ic["kr"] and news_ic["kr"]["vis"] and news_ic["kr"]["bg"]
               and news_ic["coin"] and news_ic["coin"]["vis"] and news_ic["coin"]["bg"]
               and len(news_ic["chips"]) >= 5), news_ic)
    await scan_step(pg, "PC 뉴스", tag, errs, bad, is_live, f"v4124-{tag}-news.png")

    # ── 5) 개미놀이터 · 설정 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(4200)
    await scan_step(pg, "PC 개미놀이터", tag, errs, bad, is_live, f"v4124-{tag}-extra.png")
    await pg.evaluate("() => setNav('tools')")
    await pg.wait_for_timeout(800)
    await scan_step(pg, "PC 설정", tag, errs, bad, is_live, f"v4124-{tag}-settings.png")

    # ── 6) 상세 시트 · 공지 모달 · 리포트 모달 ──
    await pg.evaluate("() => { setNav('home'); }")
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => openSheet('btc')")
    await pg.wait_for_timeout(1700)
    await scan_step(pg, "PC 비트코인 상세 시트", tag, errs, bad, is_live, f"v4124-{tag}-detail.png")
    try:
        await pg.evaluate("() => { const b = document.querySelector('#sheetClose'); if (b) b.click(); }")
        await pg.wait_for_timeout(500)
    except Exception:
        pass
    await pg.evaluate("() => { const b = document.querySelector('#noticeBtn'); if (b) b.click(); }")
    await pg.wait_for_timeout(700)
    ntc = await pg.evaluate("""() => {
      const ver = document.querySelector('.w480-nt-ver');
      const first = document.querySelector('.w480-nt-item');
      return { open: !!document.querySelector('.w480-nt'), ver: ver ? ver.textContent.trim() : '',
               items: document.querySelectorAll('.w480-nt-item').length,
               firstTxt: first ? first.innerText.replace(/\\s+/g, ' ').slice(0, 220) : '' };
    }""")
    check(f"[{tag}] 공지사항 모달 최상단 v4.12.4 · 항목 {ntc['items']}개 · 새 소식 3줄",
          ntc["open"] and ntc["ver"] == "v4.12.4" and "현재가 줄 유지" in ntc["firstTxt"]
          and "PC 아이콘 깨짐" in ntc["firstTxt"] and ntc["items"] >= 5, ntc)
    await scan_step(pg, "PC 공지사항 모달", tag, errs, bad, is_live, f"v4124-{tag}-notice.png")
    try:
        await pg.evaluate("() => { const b = document.querySelector('.w480-modal-x'); if (b) b.click(); }")
        await pg.wait_for_timeout(450)
    except Exception:
        pass
    try:
        await pg.evaluate("() => { const b = document.querySelector('#reportBanner'); if (b) b.click(); }")
        await pg.wait_for_timeout(3000)
        rm = await pg.evaluate("() => { const m = document.querySelector('#reportModal'); return m ? { open: !m.hidden, txt: (document.querySelector('#reportBody') || {}).innerText?.slice(0, 100) || '' } : null; }")
        check(f"[{tag}] 리포트 모달 열림 · 내용 로드", bool(rm and rm["open"] and rm["txt"]), rm)
        await scan_step(pg, "PC 리포트 모달", tag, errs, bad, is_live, f"v4124-{tag}-report.png")
        await pg.evaluate("() => { const b = document.querySelector('#reportClose'); if (b) b.click(); }")
        await pg.wait_for_timeout(450)
    except Exception as ex:
        check(f"[{tag}] 리포트 모달", False, str(ex))

    # ── 7) PC 차트 — 마우스 크로스헤어 중 현재가 수평선·배지 유지 ──
    await pg.evaluate("() => openSheet('nqf')")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => setRange('D')")
    okc = await wait_chart(pg, "nqf", "D")
    check(f"[{tag}] nqf 일봉 차트 로드", okc)
    setup = await pg.evaluate(CH_SETUP_JS)
    if setup:
        g, rect = setup["g"], setup["rect"]
        base = await pg.evaluate(CH_MEASURE_JS)
        check(f"[{tag}] 차트 기준선 — 현재가 {round(setup['p'], 2)} 점선 채움 {base['lastRow']['sat']}/{base['lastRow']['n']}px · 우측 현재가 배지 채움 {base['lastBadge']['sat']} · 가격표 띠 {base['badgeRuns']}개",
              base["lastRow"]["sat"] >= 25 and base["lastBadge"]["sat"] >= 100 and base["badgeRuns"] == 1, base)
        # PC 마우스 호버(현재가선과 먼 위치)
        xh = rect["l"] + g["padL"] + g["plotW"] * 0.55
        yfar = rect["t"] + g["padT"] + g["priceH"] * 0.25
        await pg.mouse.move(xh, yfar)
        await pg.wait_for_timeout(400)
        far = await pg.evaluate(CH_MEASURE_JS)
        ok_far = (far["hover"] is not None and far["rowDiff"] is not None and far["rowDiff"] >= 8
                  and far["colDiff"] is not None and far["colDiff"] >= 8
                  and far["lastRow"]["sat"] >= base["lastRow"]["sat"] * 0.9
                  and far["lastBadge"]["sat"] >= base["lastBadge"]["sat"] * 0.9
                  and far["badgeRuns"] >= 2)
        check(f"[{tag}] PC 차트 호버(먼 위치) — 현재가 점선 {far['lastRow']['sat']}px(≥90%) · 현재가 배지 {far['lastBadge']['sat']}(≥90%) 유지 + 십자가 가로 {far['rowDiff']}px·세로 {far['colDiff']}px 동시 표시 · 가격표 {far['badgeRuns']}개",
              ok_far, {"hover": far["hover"], "baseRow": base["lastRow"], "row": far["lastRow"], "badge": far["lastBadge"], "runs": far["badgeRuns"], "rowDiff": far["rowDiff"], "colDiff": far["colDiff"]})
        sp = await shot(pg, os.path.join(OUT, f"v4124-{tag}-chart-crosshair-far.png"))
        check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp))
        # 현재가선 바로 위(겹침) 호버
        ynear = rect["t"] + setup["yCss"]
        await pg.mouse.move(xh, ynear)
        await pg.wait_for_timeout(400)
        near = await pg.evaluate(CH_MEASURE_JS)
        ok_near = (near["hover"] is not None and abs(near["hover"]["y"] - setup["yCss"]) < 2.5
                   and near["lastRow"]["sat"] >= base["lastRow"]["sat"] * 0.9
                   and near["lastBadge"]["sat"] >= base["lastBadge"]["sat"] * 0.9
                   and near["badgeRuns"] >= 2)
        check(f"[{tag}] PC 차트 호버(현재가 근처) — 현재가 점선 {near['lastRow']['sat']}px 유지 · 현재가 배지 {near['lastBadge']['sat']} 유지 · 십자가 가격표 비켜서 두 배지 동시 표시({near['badgeRuns']}개)",
              ok_near, {"hover": near["hover"], "row": near["lastRow"], "badge": near["lastBadge"], "runs": near["badgeRuns"]})
        sp = await shot(pg, os.path.join(OUT, f"v4124-{tag}-chart-crosshair-near.png"))
        check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp))
        # 마우스 이탈 → 십자가 꺼짐 · 현재가선 그대로
        await pg.mouse.move(5, 5)
        await pg.wait_for_timeout(350)
        off = await pg.evaluate(CH_MEASURE_JS)
        check(f"[{tag}] PC 차트 이탈 — 십자가 해제 · 현재가 점선 {off['lastRow']['sat']}px·배지 {off['lastBadge']['sat']} 그대로",
              off["hover"] is None and off["lastRow"]["sat"] >= base["lastRow"]["sat"] * 0.9
              and off["badgeRuns"] == 1, {"hover": off["hover"], "row": off["lastRow"], "runs": off["badgeRuns"]})
    else:
        check(f"[{tag}] PC 차트 캔버스/기하 확보", False)

    # Canvas 텍스트 전수 검사
    cs = await pg.evaluate(CANVAS_SCAN_JS)
    check(f"[{tag}] PC Canvas fillText 기록 {cs['n']}건 — 위험 문자 0 · 미지원 글리프 0",
          not cs["risky"] and not cs["tofu"], cs)
    check(f"[{tag}] PC JS 예외 {len(errs)}건 · 4xx 리소스 {len(bad)}건",
          not errs and not bad, {"errs": errs[:5], "bad": bad[:5]})
    await b.close()


async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True,
                              is_mobile=True, user_agent=UA_M, locale="ko-KR")
    pg = await ctx.new_page()
    await pg.add_init_script(INIT_JS)
    errs, bad = [], []
    new_listeners(pg, errs, bad, is_live)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.4'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#view-home')", timeout=30000)
    await pg.wait_for_timeout(3000)
    await dismiss_transient(pg)

    s0 = await scan_step(pg, "모바일 홈(390×844)", tag, errs, bad, is_live, f"v4124-{tag}-m-home.png")
    ks = await pg.evaluate("""() => {
      const k = document.querySelector('.w480-kc'); if (!k) return null;
      k.scrollIntoView({ block: 'center' });
      const ic = k.querySelector('.w480-hd .w480-ic .ml-i-coin');
      const b = ic ? ic.getBoundingClientRect() : null;
      return { title: (k.querySelector('.w480-hd-b b') || {}).textContent || '',
               ic: b ? { w: Math.round(b.width * 10) / 10, h: Math.round(b.height * 10) / 10,
                         bg: getComputedStyle(ic).backgroundImage.slice(0, 40) } : null,
               ovf: document.documentElement.scrollWidth - document.documentElement.clientWidth };
    }""")
    check(f"[{tag}] 모바일 김치프리미엄 — .ml-i-coin {ks['ic']['w'] if ks and ks['ic'] else None}×{ks['ic']['h'] if ks and ks['ic'] else None} 표시 · 넘침 {ks['ovf'] if ks else None}px",
          bool(ks and ks["title"].strip() == "김치프리미엄" and ks["ic"] and ks["ic"]["w"] >= 12
               and ks["ic"]["bg"].startswith("url(\"data:image/svg+xml") and ks["ovf"] <= 0), ks)
    sp = await shot(pg, os.path.join(OUT, f"v4124-{tag}-m-kimchi.png"))
    check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp))

    await pg.evaluate("() => { setNav('market'); selectTab('coin'); }")
    await pg.wait_for_timeout(1300)
    await scan_step(pg, "모바일 시장 암호화폐 탭", tag, errs, bad, is_live, f"v4124-{tag}-m-coin.png")
    await pg.evaluate("() => setNav('news')")
    await pg.wait_for_timeout(1600)
    nm = await pg.evaluate("""() => {
      const vis = (e) => { if (!e) return false; const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && e.offsetParent !== null; };
      const kr = document.querySelector('#newsChips .ml-flag.kr'), co = document.querySelector('#newsChips .ml-i-coin');
      return { kr: vis(kr), coin: vis(co) };
    }""")
    check(f"[{tag}] 모바일 뉴스 칩 — 국기·코인 아이콘 표시", nm["kr"] and nm["coin"], nm)
    await scan_step(pg, "모바일 뉴스", tag, errs, bad, is_live, f"v4124-{tag}-m-news.png")
    await pg.evaluate("() => setNav('calendar')")
    await pg.wait_for_timeout(1400)
    await scan_step(pg, "모바일 캘린더", tag, errs, bad, is_live, f"v4124-{tag}-m-calendar.png")
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(3800)
    await scan_step(pg, "모바일 개미놀이터", tag, errs, bad, is_live, f"v4124-{tag}-m-extra.png")
    await pg.evaluate("() => setNav('tools')")
    await pg.wait_for_timeout(700)
    await scan_step(pg, "모바일 설정", tag, errs, bad, is_live)

    # ── 모바일 차트 터치 십자가 ──
    await pg.evaluate("() => { setNav('home'); }")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => openSheet('nqf')")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => setRange('D')")
    okc = await wait_chart(pg, "nqf", "D")
    check(f"[{tag}] 모바일 nqf 일봉 차트 로드", okc)
    setup = await pg.evaluate(CH_SETUP_JS)
    if setup:
        g, rect = setup["g"], setup["rect"]
        base = await pg.evaluate(CH_MEASURE_JS)
        check(f"[{tag}] 모바일 차트 기준선 — 현재가 점선 {base['lastRow']['sat']}px · 배지 {base['lastBadge']['sat']} · 가격표 띠 {base['badgeRuns']}개",
              base["lastRow"]["sat"] >= 12 and base["lastBadge"]["sat"] >= 60 and base["badgeRuns"] == 1, base)
        xh = rect["l"] + g["padL"] + g["plotW"] * 0.55
        yfar = rect["t"] + g["padT"] + g["priceH"] * 0.25
        await pg.touchscreen.tap(xh, yfar)
        await pg.wait_for_timeout(900)
        far = await pg.evaluate(CH_MEASURE_JS)
        ok_far = (far["hover"] is not None and far["pinned"] and far["rowDiff"] is not None and far["rowDiff"] >= 6
                  and far["colDiff"] is not None and far["colDiff"] >= 6
                  and far["lastRow"]["sat"] >= base["lastRow"]["sat"] * 0.9
                  and far["lastBadge"]["sat"] >= base["lastBadge"]["sat"] * 0.9
                  and far["badgeRuns"] >= 2)
        check(f"[{tag}] 모바일 차트 터치 십자가(먼 위치) — 현재가 점선 {far['lastRow']['sat']}px 유지 · 배지 {far['lastBadge']['sat']} 유지 + 십자가 가로 {far['rowDiff']}px·세로 {far['colDiff']}px · 가격표 {far['badgeRuns']}개",
              ok_far, {"hover": far["hover"], "row": far["lastRow"], "badge": far["lastBadge"], "runs": far["badgeRuns"], "rowDiff": far["rowDiff"], "colDiff": far["colDiff"]})
        sp = await shot(pg, os.path.join(OUT, f"v4124-{tag}-m-chart-crosshair.png"))
        check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp))
        ynear = rect["t"] + setup["yCss"]
        await pg.touchscreen.tap(xh + 8, ynear)
        await pg.wait_for_timeout(900)
        near = await pg.evaluate(CH_MEASURE_JS)
        ok_near = (near["hover"] is not None and near["pinned"] and abs(near["hover"]["y"] - setup["yCss"]) < 2.5
                   and near["lastRow"]["sat"] >= base["lastRow"]["sat"] * 0.9
                   and near["lastBadge"]["sat"] >= base["lastBadge"]["sat"] * 0.9
                   and near["badgeRuns"] >= 2)
        check(f"[{tag}] 모바일 차트 터치(현재가 근처) — 현재가 점선 {near['lastRow']['sat']}px·배지 {near['lastBadge']['sat']} 유지 · 십자가 가격표 비켜 두 배지 동시 표시({near['badgeRuns']}개)",
              ok_near, {"hover": near["hover"], "row": near["lastRow"], "badge": near["lastBadge"], "runs": near["badgeRuns"]})
        sp = await shot(pg, os.path.join(OUT, f"v4124-{tag}-m-chart-crosshair-near.png"))
        check(f"[{tag}] 스크린샷 — {os.path.basename(sp)}", os.path.exists(sp))
    else:
        check(f"[{tag}] 모바일 차트 캔버스/기하 확보", False)

    cs = await pg.evaluate(CANVAS_SCAN_JS)
    check(f"[{tag}] 모바일 Canvas fillText 기록 {cs['n']}건 — 위험 문자 0 · 미지원 글리프 0",
          not cs["risky"] and not cs["tofu"], cs)
    check(f"[{tag}] 모바일 JS 예외 {len(errs)}건 · 4xx 리소스 {len(bad)}건",
          not errs and not bad, {"errs": errs[:5], "bad": bad[:5]})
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

    print(f"\n===== v4.12.4 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v4124-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "base": LIVE if args.live else "local"},
                  f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

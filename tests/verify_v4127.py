#!/usr/bin/env python3
"""v4.12.7 검수 — 📈 종목 AI 종합 분석 다이어트 · 2단 추세선 · 2× 초고화질 · 쉬운 점수
  · 점수 기준 통일(높을수록 유리 · 0~100점 · 70+ 양호 / 45~69 보통 / 44↓ 주의)
  · 쉬운 항목명(가격 매력 (저평가·자리) · 차트 추세 · 진입 타이밍 · 뉴스 분위기) + 상태 배지 + 점수 분포 한 줄 판단
  · 💡 AI 핵심 코멘트 4줄(추세·자리 / 수급·밸류 / 체크 가격 / 결론·주의) — 모달·PNG 동일
  · 2단계 추세선: 중장기 채널(최대 180봉, 금색 실선) + 단기 추세선(최근 46봉, 청록 점선)
  · 오른쪽 축 지지(빨강)/현재가(흰색)/저항(파랑) 태그 · 범례 MA20·MA60·중장기·단기·지지·저항
  · 모달 차트 DPR ≥ 2 · 리포트 PNG 폭 2160px(2×) · 문장 모순·업종 극단치·따옴표·반올림 수정
  · JS 예외 0 · 자사 4xx/5xx 0

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4127.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4127.py --live
"""
import argparse
import asyncio
import base64
import functools
import http.server
import io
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
UA_M = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8996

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


def i18n_row_4(data, key):
    """i18n-data.js ui 배열에서 ['한국어', ...] 행의 원소 개수를 센다"""
    m = re.search(r"^\s*\['" + re.escape(key) + r"',\s*(.+)\],\s*$", data, re.M)
    if not m:
        return 0
    body = m.group(1)
    return 1 + len(re.findall(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"", body))


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    wid = read("v480_widgets.js")
    rep = read("v483_report.js")
    sw = read("sw.js")
    idx = read("index.html")
    css = read("styles.css")
    i18n = read("i18n-data.js")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")

    check("버전 4.12.7 — app·v480_widgets·v483_report·sw ml-v4.12.7·?v=4.12.7·manifest",
          "const VERSION = 'v4.12.7';" in app and "const VERSION = '4.12.7';" in wid
          and "var VERSION = '4.12.7';" in rep and "const VERSION = 'ml-v4.12.7';" in sw
          and 'app.js?v=4.12.7' in idx and '?v=4.12.6' not in idx
          and '?v=4.12.7' in man and '?v=4.12.7' in wman
          and '4.12.6' not in man and '4.12.6' not in wman,
          {"app": "const VERSION = 'v4.12.7';" in app, "wid": "const VERSION = '4.12.7';" in wid,
           "rep": "var VERSION = '4.12.7';" in rep, "sw": "ml-v4.12.7" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.7 쿼리 · 이전 4.12.6 없음", "?v=4.12.7" in s and "4.12.6" not in s)
    check("sw.js v4.12.7 주석 · 캐시 ml-v4.12.7", "* v4.12.7:" in sw and "전 ?v= 쿼리 4.12.7 · 캐시 ml-v4.12.7" in sw)
    check("공지사항 NOTICE_LATEST 4.12.7 · v4.12.7 공지 4개국어(추세선·2160px)",
          "const NOTICE_LATEST = '4.12.7';" in wid and 'ver: "v4.12.7"' in wid
          and "중장기+단기 추세선" in wid and "2160px" in wid)

    # ── 점수 기준 · 항목명 · 배지 ──
    check("[JS] 점수 기준 통일 — aiBandOf 70/45 · aiGradeOf 양호/보통/주의 · '높을수록 유리 · 0~100점'",
          "function aiBandOf(v) { return v >= 70 ? 'good' : v >= 45 ? 'mid' : 'low'; }" in app
          and "function aiGradeOf(v) { return v >= 70 ? { cls: 'good', label: '양호' } : v >= 45 ? { cls: 'mid', label: '보통' } : { cls: 'low', label: '주의' }; }" in app
          and "높을수록 유리 · 0~100점" in app and "70+ 양호 · 45~69 보통 · 44↓ 주의" in app)
    check("[JS] 쉬운 항목명 — 가격 매력 (저평가·자리) · 차트 추세 · 진입 타이밍 · 뉴스 분위기 + 항목별 상태 배지 낱말",
          "{ key: 'val',   label: '가격 매력 (저평가·자리)', short: '가격 매력',   words: ['부담 적음', '보통', '비쌈'] }" in app
          and "label: '진입 타이밍',            short: '진입 타이밍', words: ['여유', '보통', '과열']" in app
          and "label: '뉴스 분위기',            short: '뉴스 분위기', words: ['호재 우세', '중립', '악재 우세']" in app
          and "words: ['추세 강함', '보통', '약함']" in app
          and "function aiItemWord(score, item)" in app and "function aiSummary(r)" in app)
    check("[JS] 종합 점수 — aiGradeOf(양호/보통/주의) + aiSummary(점수 분포 한 줄 판단)", 
          "ai-sumline" in app and "aiSummary(r)" in app and "긍정 우위" not in app.split("function renderAiReport")[1].split("async function doAiShare")[0])

    # ── 핵심 코멘트 4줄 ──
    check("[JS] 💡 AI 핵심 코멘트 — aiCoreComment + aicKo/aicEn/aicZh/aicJa · 4개 라벨(추세·자리/수급·밸류/체크 가격/결론·주의)",
          "function aiCoreComment(r)" in app and "function aicKo(c)" in app and "function aicEn(c)" in app
          and "function aicZh(c)" in app and "function aicJa(c)" in app
          and "ko: ['추세·자리', '수급·밸류', '체크 가격', '결론·주의']" in app
          and "en: ['Trend · position', 'Flows · valuation', 'Key levels', 'Bottom line']" in app
          and "AI 핵심 코멘트" in app)
    # 문장 모순 금지 문구가 새 코멘트 함수에 없음
    core_src = app[app.index("function aicKo(c)"):app.index("/* ── 💡 AI 핵심 코멘트 (English)")]
    check("[JS] 문장 모순 0 — '모두 우상향' 미사용 · 기울기 하락이면 정배열이지만 O (실제 -1.71% 하락)",
          "모두 우상향" not in core_src and "20일선 기울기" in core_src
          and "c.word === '정배열' && c.slopeBand === 'down'" in core_src and "slopeBand" in core_src
          and "c.slope5" in app and "c.slope60" in app and "const slope5 =" in app and "const slope60 =" in app)
    # 다이어트 — 옛 블록이 리포트에서 빠졌는지
    rpt_src = app[app.index("function renderAiReport() {"):app.index("async function doAiShare() {")]
    check("[JS] 다이어트 — 리포트에서 핵심 지표 그리드·밸류 표·관련 뉴스 목록·장문 3문단(aiOpinionHtml/aiStatGrid/aiFactRows) 제거",
          "aiStatGrid" not in rpt_src and "aiOpinionHtml" not in rpt_src and "aiFactRows" not in rpt_src
          and "ai-grid" not in rpt_src and "ai-facts" not in rpt_src
          and "aiFundBlock(it, f)" not in app[app.index("function aiValuation(it, f)"):app.index("/* ── 2) 차트 추세 (일봉) ── */")])
    # ── 이상치 · 따옴표 · 반올림 ──
    check("[JS] 업종 극단치 완화 — ±200% 초과면 점수 제외 + '참고(편차 큼)'",
          "d.perExtreme = isNum(d.perVs) && Math.abs(d.perVs) > 200;" in app
          and "const peerS = peerExt ? null : aiPeerScore(f.perVs);" in app
          and "AI_TXT('참고(편차 큼)')" in app)
    check("[JS] 따옴표 1겹 — aiHeadline(이미 따옴표면 그대로) · 새 리포트/코멘트에 헤드라인 이중 감싸기 0",
          "function aiHeadline(s, L)" in app and "aiHeadline(topTxt, aiOpLang())" in app
          and "aiHeadline(top, aiOpLang())" in app and "aopHead(" not in rpt_src
          and "aopHead(" not in core_src and "tops[0]))}”" not in app[app.index("function aicKo(c)"):app.index("function aicEn(c)")])
    check("[JS] 반올림 통일 — 국내주식 MA 도 pricePlain(dp=0) · aiTipText 'fmt(..., 2)' 제거",
          "isNum(m5) ? aopPrice(it, m5) : '–'" in app and "isNum(m20) ? aopPrice(it, m20) : '–'" in app
          and "MA5 ${pv(d.m5)}" in app and "fmt(d.m5, 2)" not in app and "fmt(d.m20, 2)" not in app)

    # ── 2단 추세선 · 차트 ──
    check("[JS] 2단계 추세선 — 180봉 창 · trendLong(22% 구간) + trendShort(최근 46봉) · 회귀 채널 폴백",
          "const N = Math.min(180, n);" in app and "const trendLong = W >= 60 ? channel(0, Math.round(W * 0.22)) : null;" in app
          and "const trendShort = W >= 30 ? channel(Math.max(0, W - 46), 8) : null;" in app
          and "const regLine = (kind, i0, i1) => {" in app and "return { win, lo, hi, ma20, ma60, prof, poc, sup, res, last, trendLong, trendShort };" in app)
    check("[JS] 차트 시각 — 중장기 금색 실선(#f0b90b) · 단기 청록 점선(#22d3ee) · 범례 1줄(MA20·MA60·중장기·단기·지지·저항)",
          "const longCol = light ? '#c98200' : '#f0b90b';" in app and "const shortCol = light ? '#0891b2' : '#22d3ee';" in app
          and "if (tl) { drawTrend(tl.hi, longCol, 2.1, 0.62, []); drawTrend(tl.lo, longCol, 2.1, 0.62, []); }" in app
          and "if (ts) { drawTrend(ts.hi, shortCol, 1.6, 0.95, [4, 3]); drawTrend(ts.lo, shortCol, 1.6, 0.95, [4, 3]); }" in app
          and "{ t: DT('중장기'), c: longCol, k: 'line' }" in app and "{ t: DT('단기'), c: shortCol, k: 'dash' }" in app
          and "DT('지지')" in app and "DT('저항')" in app)
    check("[JS] 오른쪽 Y축 태그 — 지지/현재가/저항 (+ 현재가 가는 점선) · POC 태그 제거",
          "const curP = isNum(qNow.p) && qNow.p > 0 ? qNow.p : tech.last;" in app
          and "tags.push({ p: curP, bg: nowCol, fg: light ? '#ffffff' : '#0b0f17' });" in app
          and "if (tech.sup && isNum(tech.sup.p)) tags.push({ p: tech.sup.p, bg: upCol, fg: '#fff' });" in app
          and "if (tech.res && isNum(tech.res.p)) tags.push({ p: tech.res.p, bg: downCol, fg: '#fff' });" in app
          and "tags.push({ p: tech.poc" not in app and "ctx.setLineDash([2, 3]); ctx.strokeStyle = withAlpha(nowCol, 0.34);" in app)

    # ── 고화질 ──
    check("[JS] 2× 초고화질 — AI_CAP_W 2160 · S = 2160/420 · 모달 차트 DPR Math.max(2, devicePixelRatio)",
          "const AI_CAP_W = 2160;" in app and "const S = AI_CAP_W / W;" in app
          and "const dpr = Math.min(3, Math.max(2, window.devicePixelRatio || 2));" in app)
    check("[CSS] 배지 3색·기준 줄·핵심 코멘트 줄 · 모달 차트 190px · --warn 색",
          "--warn:#ff6b6b;" in css and ".ai-badge.good{" in css and ".ai-badge.mid{" in css and ".ai-badge.low{" in css
          and ".ai-scale{" in css and ".ai-sumline{" in css and ".ai-op-line{" in css and ".ai-op-k{" in css
          and ".ai-tech canvas{ display:block; width:100%; height:190px;" in css
          and ".ai-bar i.low{ background:var(--warn); }" in css)

    # ── i18n 4개국어 ──
    keys = ['높을수록 유리 · 0~100점', '70+ 양호 · 45~69 보통 · 44↓ 주의', '양호', '주의',
            '가격 매력 (저평가·자리)', '가격 매력', '진입 타이밍', '뉴스 분위기',
            '부담 적음', '추세 강함', '여유', '호재 우세', '비쌈', '약함', '악재 우세',
            'AI 핵심 코멘트', '중장기·단기 추세선 · 지지/저항', '중장기', '단기',
            '업종 비교', '참고(편차 큼)', '높을수록 유리 · 4개 항목 · 누를 때만 계산']
    bad = [k for k in keys if i18n_row_4(i18n, k) != 4]
    check(f"[i18n] v4.12.7 신규 문구 {len(keys)}키 전부 4개국어", not bad, bad[:12])
    check("[i18n] 버튼 부제 교체 — 높을수록 유리 · 4개 항목 · 누를 때만 계산",
          "<small>높을수록 유리 · 4개 항목 · 누를 때만 계산</small>" in app)

    wrk = read("worker/index.js")
    check("[워커] v1.9.23 유지 (변경 없음)", "v: '1.9.23'" in wrk)


# ══════════════════════════ 브라우저 도우미 ══════════════════════════
def new_listeners(pg, errs, bad):
    def on_console(m):
        if m.type == "error":
            t = m.text
            if any(k in t for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR",
                                    "ERR_", "upbit.com", "chartlive-proxy")):
                return
            errs.append("console:" + t)
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", on_console)

    def on_resp(r):
        if r.status >= 400:
            if "127.0.0.1" in r.url or "marketlive.kr" in r.url:
                bad.append((r.status, r.url))
    pg.on("response", on_resp)


ANALYZE_JS = """() => {
  const r = AI.res; if (!r) return null;
  const q = (s) => document.querySelector(s);
  const cv = q('#aiTechCv');
  const items = [...document.querySelectorAll('#aiOut .ai-item')].map(e => ({
    label: (e.querySelector('.ai-l span') || {}).textContent || '',
    badge: (e.querySelector('.ai-badge') || {}).textContent || '',
    badgeCls: (e.querySelector('.ai-badge') || {}).className || '',
    score: (e.querySelector('.ai-l b') || {}).textContent || '',
    barCls: (e.querySelector('.ai-bar i') || {}).className || '',
    barW: (e.querySelector('.ai-bar i') || {}).style.width || '',
    tip: (e.querySelector('.ai-tip') || {}).textContent || '',
    chips: [...e.querySelectorAll('.ai-chips .mt')].map(m => m.textContent.replace(/\\s+/g, ' ').trim()),
  }));
  const opLines = [...document.querySelectorAll('#aiOut .ai-op-line')].map(e => ({
    k: (e.querySelector('.ai-op-k') || {}).textContent || '',
    t: (e.querySelector('p') || {}).textContent || '',
  }));
  const c = aiOpCtx(r);
  return {
    overall: r.overall, score: { val: r.val.score, trend: r.trend.score, heat: r.heat.score, news: r.news.score },
    grade: aiGradeOf(r.overall), gradeTxt: (q('#aiOut .ai-grade') || {}).textContent || '',
    gradeCls: (q('#aiOut .ai-grade') || {}).className || '',
    summary: aiSummary(r), sumTxt: (q('#aiOut .ai-sumline') || {}).textContent || '',
    scaleTxt: (q('#aiOut .ai-scale') || {}).textContent.replace(/\\s+/g, ' ').trim(),
    items, opLines,
    opTitle: (q('#aiOut .ai-op-h') || {}).textContent.replace(/\\s+/g, ' ').trim(),
    oldBlocks: document.querySelectorAll('#aiOut .ai-grid, #aiOut .ai-facts, #aiOut .ai-op-sec').length,
    newsHasNTitle: document.querySelectorAll('#aiOut .n-title').length,
    outText: (q('#aiOut') || {}).innerText || '',
    trend: { word: r.trend.word, dev: r.trend.dev, slope: r.trend.slope, slope5: r.trend.slope5, slope60: r.trend.slope60, slopeBand: c.slopeBand },
    val: { parts: (r.val.parts || []).map(p => ({ k: p.k, v: p.v, u: p.u || '', note: !!p.note })), peerExtreme: !!r.val.peerExtreme, score: r.val.score,
           per: r.val.per, pbr: r.val.pbr, peerN: r.val.peerN, perVs: r.val.perVs },
    news: { n: r.news.n, pos: r.news.pos, neg: r.news.neg, top: r.news.top || '', tip: (r.news.tip || '') },
    sup: r.tech && r.tech.sup ? { p: r.tech.sup.p, src: r.tech.sup.src } : null,
    res: r.tech && r.tech.res ? { p: r.tech.res.p, src: r.tech.res.src } : null,
    last: r.tech ? r.tech.last : null, win: r.tech && r.tech.win ? r.tech.win.length : 0,
    tl: r.tech && r.tech.trendLong ? { dir: r.tech.trendLong.dir, hi: r.tech.trendLong.hi, lo: r.tech.trendLong.lo,
          hiLast: r.tech.trendLong.hiLast, loLast: r.tech.trendLong.loLast } : null,
    ts: r.tech && r.tech.trendShort ? { dir: r.tech.trendShort.dir, hi: r.tech.trendShort.hi, lo: r.tech.trendShort.lo,
          hiLast: r.tech.trendShort.hiLast, loLast: r.tech.trendShort.loLast } : null,
    bars: r.bars, daily: !!r.daily, name: nm(r.it),
    cv: cv ? { w: cv.width, h: cv.height, cw: cv.clientWidth, ch: cv.clientHeight,
               dpr: Math.min(3, Math.max(2, window.devicePixelRatio || 2)) } : null,
    aop: { it: r.it.ko, m20: r.trend.m20, m5: r.trend.m5, pricePlain20: pricePlain(r.it, r.trend.m20) },
  };
}"""

PIXEL_JS = """() => {
  const cv = document.querySelector('#aiTechCv'); if (!cv) return null;
  const g = cv.getContext('2d'); const w = cv.width, h = cv.height;
  const d = g.getImageData(0, 0, w, h).data;
  let gold = 0, cyan = 0, white = 0, red = 0, blue = 0;
  for (let i = 0; i < d.length; i += 4) {
    const r = d[i], gg = d[i + 1], b = d[i + 2], a = d[i + 3];
    if (a < 120) continue;
    if (r > 140 && gg > 105 && b < 90 && r > gg + 15) gold++;
    if (b > 170 && gg > 140 && r < 110 && b > r + 80) cyan++;
    if (r > 225 && gg > 225 && b > 225) white++;
    if (r > 200 && gg < 120 && b < 120) red++;
    if (b > 200 && r < 110 && gg < 170) blue++;
  }
  return { w, h, gold, cyan, white, red, blue };
}"""


async def run_stock(p, base, tag, is_live, sid, label, setup_js, names):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.7'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(3000)
    ver = await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")
    check(f"[{tag}·{label}] 페이지 로드 — VERSION {ver}", ver == "v4.12.7")

    if setup_js:
        await pg.evaluate(setup_js)
        await pg.wait_for_timeout(500)
    await pg.evaluate("() => document.querySelector('#aiRun').click()")
    for _ in range(50):
        await pg.wait_for_timeout(1000)
        if await pg.evaluate("() => !!(window.AI && AI.res && !AI.busy)"):
            break
    info = await pg.evaluate(ANALYZE_JS)
    if not check(f"[{tag}·{label}] AI 분석 완료 — AI.res 계산", bool(info), info and info.get("overall")):
        await ctx.close(); await b.close(); return
    print("   ", json.dumps({k: info[k] for k in ("overall", "score", "grade", "summary", "trend", "sup", "res")}, ensure_ascii=False))
    sc = info["score"]

    # ── 1) 점수 기준·쉬운 항목명·상태 배지 ──
    lab = [x["label"] for x in info["items"]]
    check(f"[{tag}·{label}] 항목명 4개 — {lab}", lab == ["가격 매력 (저평가·자리)", "차트 추세", "진입 타이밍", "뉴스 분위기"], lab)
    check(f"[{tag}·{label}] 상단 기준 1줄 — '{info['scaleTxt']}'",
          "높을수록 유리 · 0~100점" in info["scaleTxt"] and "70+ 양호" in info["scaleTxt"] and "44↓ 주의" in info["scaleTxt"])
    # 배지 · 밴드 일치
    exp_words = {"val": ["부담 적음", "보통", "비쌈"], "trend": ["추세 강함", "보통", "약함"],
                 "heat": ["여유", "보통", "과열"], "news": ["호재 우세", "중립", "악재 우세"]}
    keys = ["val", "trend", "heat", "news"]
    ok_badge = True; bd = []
    for i, k in enumerate(keys):
        s = sc[k]; band = "good" if s >= 70 else "mid" if s >= 45 else "low"
        w = exp_words[k][0 if s >= 70 else 1 if s >= 45 else 2]
        itm = info["items"][i]
        ok = (itm["badge"] == w and band in itm["badgeCls"].split() and itm["score"] == str(s)
              and (itm["barCls"].strip() == ("" if band == "good" else band)) and itm["barW"] == f"{max(2, min(100, s))}%")
        bd.append((k, s, itm["badge"], itm["badgeCls"].strip(), itm["barCls"].strip(), itm["barW"]))
        ok_badge = ok_badge and ok
    check(f"[{tag}·{label}] 4항목 상태 배지·밴드·게이지 일치", ok_badge, bd)
    exp_g = {"good": "양호", "mid": "보통", "low": "주의"}["good" if info["overall"] >= 70 else "mid" if info["overall"] >= 45 else "low"]
    check(f"[{tag}·{label}] 종합 {info['overall']} → '{info['gradeTxt']}' (기대 '{exp_g}') · 색 클래스 {info['gradeCls'].strip()}",
          info["gradeTxt"] == exp_g and exp_g == info["grade"]["label"] and info["grade"]["cls"] in info["gradeCls"])
    check(f"[{tag}·{label}] 점수 분포 한 줄 판단 — '{info['sumTxt']}'",
          info["sumTxt"] == info["summary"] and len(info["sumTxt"]) > 4 and "긍정 우위" not in info["sumTxt"]
          and (any(x in info["sumTxt"] for x in ("양호", "주의", "중립"))))

    # ── 2) 핵심 코멘트 4줄 ──
    ol = info["opLines"]
    check(f"[{tag}·{label}] 💡 AI 핵심 코멘트 4줄 — {[x['k'] for x in ol]}",
          len(ol) == 4 and [x["k"] for x in ol] == ["추세·자리", "수급·밸류", "체크 가격", "결론·주의"]
          and "AI 핵심 코멘트" in info["opTitle"])
    t_txt = " ".join(x["t"] for x in ol)
    # 문장 모순: 기울기 하락인데 '모두 우상향' 같은 문장이 나오면 실패
    slope = info["trend"]["slope"]
    ok_contra = ("모두 우상향" not in t_txt) and ("모두 상승" not in t_txt)
    if isinstance(slope, (int, float)) and slope < -0.3:
        ok_contra = ok_contra and ("하락" in ol[0]["t"]) and (f"{slope:.2f}%"[:6] in ol[0]["t"] or "하락" in ol[0]["t"])
        if info["trend"]["word"] == "정배열":
            ok_contra = ok_contra and ("정배열이지만" in ol[0]["t"]) and ("기울기" in ol[0]["t"])
    check(f"[{tag}·{label}] 문장 모순 0 — 실제 20일선 기울기 {slope:.2f}% · '{ol[0]['t']}'", ok_contra, ol[0]["t"])
    # 수급·밸류 줄 — PER/PBR 있을 때 실제 값과 일치
    ok_v2 = True
    if info["val"]["per"]:
        ok_v2 = ok_v2 and (f"PER {info['val']['per']:.1f}배"[:10] in ol[1]["t"] or f"PER {info['val']['per']:.1f}" in ol[1]["t"] or f"{info['val']['per']:.1f}배" in ol[1]["t"])
    ok_v2 = ok_v2 and (any(x in ol[1]["t"] for x in ("외국인", "기관", "PER", "PBR", "배당", "목표가", "지표 없음")))
    check(f"[{tag}·{label}] 수급·밸류 줄 — '{ol[1]['t'][:90]}…'", ok_v2)
    # 체크 가격 줄 — 차트 태그와 같은 값(지지/저항 + %)
    ok_lv = True; lv_detail = ""
    for nmk, lv in (("지지", info["sup"]), ("저항", info["res"])):
        if lv:
            v = lv["p"]; s_num = f"{round(v):,}"
            ok_lv = ok_lv and (s_num in ol[2]["t"] or str(v) in ol[2]["t"]) and nmk in ol[2]["t"] and "%" in ol[2]["t"]
            lv_detail += f"{nmk}={s_num} "
    check(f"[{tag}·{label}] 체크 가격 줄 — 차트 태그와 일치 ({lv_detail.strip()}) '{ol[2]['t']}'", ok_lv, ol[2]["t"])
    check(f"[{tag}·{label}] 결론·주의 줄 — '{ol[3]['t']}'",
          len(ol[3]["t"]) > 8 and (any(x in ol[3]["t"] for x in ("양호", "주의", "관망", "신중"))))
    # 따옴표 겹침 0
    quote_bad = re.search(r'""|““|””|“‘|\'"|"\'|“\'|\'”', info["outText"])
    check(f"[{tag}·{label}] 따옴표 겹침 0 (아웃 전체)", quote_bad is None, quote_bad.group(0) if quote_bad else "")
    # 옛 블록 제거(다이어트)
    check(f"[{tag}·{label}] 다이어트 — 옛 그리드/밸류표/장문 3문단/뉴스목록 블록 0",
          info["oldBlocks"] == 0 and "핵심 지표 요약" not in info["outText"] and "밸류 · 수급 · 업종 비교" not in info["outText"]
          and "관련 주요 뉴스" not in info["outText"] and "밸류에이션 · 현재가 위치" not in info["outText"])

    # ── 3) 데이터 이상치 · 따옴표 · 반올림 ──
    vinfo = info["val"]
    if vinfo["peerExtreme"] or (isinstance(vinfo["perVs"], (int, float)) and abs(vinfo["perVs"]) > 200):
        check(f"[{tag}·{label}] 업종 극단치 완화 — '참고(편차 큼)' 칩, +1367% 같은 공포 숫자 0",
              any("참고(편차 큼)" in c for c in info["items"][0]["chips"]) and "1367" not in info["outText"]
              and "업종PER +" not in info["outText"] and "%" in "".join(info["items"][0]["chips"]))
        check(f"[{tag}·{label}] 업종 극단치 점수 제외 — val {vinfo['score']} (peerVs {vinfo['perVs']:.0f}% 미반영)",
              not any(p["k"] == "업종PER" for p in vinfo["parts"]))
    else:
        check(f"[{tag}·{label}] 업종 비교 정상 범위 — peerVs {vinfo['perVs']} · 극단치 플래그 없음", not vinfo["peerExtreme"])
    # 뉴스 헤드라인 따옴표 1겹
    ntip = info["items"][3]["tip"]
    check(f"[{tag}·{label}] 뉴스 팁 헤드라인 따옴표 1겹 — '{ntip[:80]}'",
          not re.search(r'“\s*["\'“]|"\s*"', ntip) and (info["news"]["n"] == 0 or "—" in ntip))
    # 반올림 통일 — MA20 은 종목 기본 단위(정수)
    tip_tr = info["items"][1]["tip"]
    if info["aop"]["m20"] and info["aop"]["m20"] > 100 and float(info["aop"]["m20"]).is_integer() is False:
        s_plain = info["aop"]["pricePlain20"]
        check(f"[{tag}·{label}] MA20 반올림 통일 — 모달/팁 모두 '{s_plain}' (소수 .00 없음)",
              s_plain in tip_tr and not re.search(r"MA20 [\d,]+\.\d", tip_tr) and not re.search(r"MA20 \d{1,3},\d{3}\.\d", tip_tr), tip_tr)
    else:
        check(f"[{tag}·{label}] MA20 표기 — '{tip_tr[:60]}'", "MA20" in tip_tr)

    # ── 4) 차트 캔버스 — DPR ≥ 2 · 2단 추세선 픽셀 ──
    cv = info["cv"]
    check(f"[{tag}·{label}] 모달 차트 캔버스 — {cv['cw']}×{cv['ch']} → {cv['w']}×{cv['h']} (DPR {cv['dpr']} 적용)",
          bool(cv) and cv["w"] >= cv["cw"] * 2 and cv["h"] >= cv["ch"] * 2 and cv["w"] == round(cv["cw"] * cv["dpr"]) and cv["h"] == round(cv["ch"] * cv["dpr"]))
    tl, ts = info["tl"], info["ts"]
    ok_tl = bool(tl and tl["hi"] and tl["lo"] and info["win"] >= 90)
    span_hi = (tl["hi"]["i2"] - tl["hi"]["i1"]) if (tl and tl["hi"]) else 0
    span_lo = (tl["lo"]["i2"] - tl["lo"]["i1"]) if (tl and tl["lo"]) else 0
    check(f"[{tag}·{label}] 중장기 추세 채널 — 창 {info['win']}봉 · 상단 {tl['hi']['i1'] if tl and tl['hi'] else '-'}→{tl['hi']['i2'] if tl and tl['hi'] else '-'} (구간 {span_hi}) · 하단 구간 {span_lo} · 방향 {tl['dir'] if tl else '-'}",
          ok_tl and max(span_hi, span_lo) >= 30)
    ok_ts = bool(ts and ts["hi"] and ts["lo"])
    sh = (ts["hi"]["i2"] - ts["hi"]["i1"]) if (ts and ts["hi"]) else 0
    check(f"[{tag}·{label}] 단기 추세선 — 최근 구간에서 계산(구간 {sh}) · 방향 {ts['dir'] if ts else '-'}",
          ok_ts and ts["hi"]["i1"] >= max(0, info["win"] - 46) - 1 and sh >= 5)
    px = await pg.evaluate(PIXEL_JS)
    check(f"[{tag}·{label}] 캔버스 2단 추세선 픽셀 — 금색(중장기) {px['gold']}px · 청록(단기) {px['cyan']}px · 흰 태그 {px['white']}px · 빨강 {px['red']}px · 파랑 {px['blue']}px",
          px["gold"] > 200 and px["cyan"] > 200 and px["white"] > 40 and px["red"] > 20 and px["blue"] > 20, px)

    # ── 5) 리포트 PNG 2160px ──
    res = await pg.evaluate("""() => {
      try { const o = capAiImage(); if (!o) return null;
        return { w: o.cv.width, h: o.cv.height, name: o.name, text: o.text, url: o.cv.toDataURL('image/png') };
      } catch (e) { return { err: String(e) }; }
    }""")
    if check(f"[{tag}·{label}] capAiImage() 생성", bool(res and not res.get("err")), res and res.get("err")):
        png = names["report"]
        raw = base64.b64decode(res["url"].split(",", 1)[1])
        open(os.path.join(OUT, png), "wb").write(raw)
        im = Image.open(io.BytesIO(raw))
        check(f"[{tag}·{label}] 리포트 PNG '{png}' — {im.size[0]}×{im.size[1]}px · {len(raw) // 1024}KB (폭 2160 = 2× 초고화질)",
              res["w"] == 2160 and im.size == (2160, res["h"]) and res["h"] > 1500 and len(raw) > 120000)
        check(f"[{tag}·{label}] 리포트 공유 문구 — '{res['text'].splitlines()[0]}'",
              res["text"].splitlines()[0].find(str(info["overall"])) > 0 and info["summary"] in res["text"]
              and "marketlive.kr" in res["text"])
        # PNG 픽셀: 금색/청록 추세선 · 청록/빨강/파랑 태그가 실제로 그려졌는지 (차트 영역)
        rgb = im.convert("RGB")
        W_, H_ = rgb.size
        cx0, cy0, cx1, cy1 = int(W_ * 0.04), int(H_ * 0.44), int(W_ * 0.96), int(H_ * 0.80)
        crop = rgb.crop((cx0, cy0, cx1, cy1))
        gold = cyan = 0
        dat = crop.getdata()
        for r_, g_, b_ in list(dat)[::3]:
            if r_ > 140 and g_ > 105 and b_ < 95 and r_ > g_ + 15:
                gold += 1
            if b_ > 170 and g_ > 140 and r_ < 110 and b_ > r_ + 80:
                cyan += 1
        check(f"[{tag}·{label}] 리포트 PNG 차트 영역 2단 추세선 색 검출 — 금색 {gold} · 청록 {cyan} (1/3 샘플)",
              gold > 150 and cyan > 150, {"gold": gold, "cyan": cyan})

    # ── 6) 모바일 모달 캡처 ──
    await pg.evaluate("""() => {
      const out = document.querySelector('#aiOut'), sc = document.querySelector('#sheetScroll');
      const hd = document.querySelector('#sheetScroll .d-head');
      const hb = hd ? hd.getBoundingClientRect().bottom : 0;
      if (sc && out) sc.scrollTop = Math.max(0, sc.scrollTop + out.getBoundingClientRect().top - hb - 10);
      document.querySelectorAll('.w480-ci-toast,[id^="evb"],.evb,.w480-albanner,.w480-toasts').forEach(e => e.remove());
    }""")
    await pg.wait_for_timeout(500)
    shot_m = os.path.join(OUT, names["modal"])
    await pg.screenshot(path=shot_m)
    im2 = Image.open(shot_m)
    check(f"[{tag}·{label}] 모바일 모달 캡처 '{names['modal']}' — {im2.size[0]}×{im2.size[1]}px", im2.size[0] >= 700 and im2.size[1] >= 1600)
    # 하단(핵심 코멘트) 보충 캡처
    await pg.evaluate("""() => {
      const sc = document.querySelector('#sheetScroll'), op = document.querySelector('#aiOut .ai-op');
      const hd = document.querySelector('#sheetScroll .d-head');
      const hb = hd ? hd.getBoundingClientRect().bottom : 0;
      if (sc && op) sc.scrollTop = Math.max(0, sc.scrollTop + op.getBoundingClientRect().top - hb - 10);
    }""")
    await pg.wait_for_timeout(400)
    if names.get("comment"):
        await pg.screenshot(path=os.path.join(OUT, names["comment"]))

    # ── 7) 다른 언어 코멘트(EN/ZH/JA) — 한글 0 · 라벨 4개 ──
    lang = await pg.evaluate("""() => {
      const c = aiOpCtx(AI.res);
      const orig = ML.lang;
      const out = {};
      for (const L of ['en', 'zh', 'ja']) {
        ML.lang = () => L;   /* 실제 언어 모드에서의 aopPrice(₩ 표기)까지 그대로 재현 */
        out[L] = (L === 'en' ? aicEn(c) : L === 'zh' ? aicZh(c) : aicJa(c)).map(t => aiPlain(t));
      }
      ML.lang = orig;
      out.labels = { en: AI_CORE_KEYS.en, zh: AI_CORE_KEYS.zh, ja: AI_CORE_KEYS.ja };
      out.titles = { en: AI_CORE_TITLE.en, zh: AI_CORE_TITLE.zh, ja: AI_CORE_TITLE.ja };
      return out;
    }""")
    ok_lang = True; ldet = {}
    for L in ("en", "zh", "ja"):
        lines = lang[L]
        hangul = bool(re.search(r"[가-힣]", " ".join(lines))) or bool(re.search(r"[가-힣]", "".join(lang["labels"][L])))
        ldet[L] = {"n": len(lines), "hangul": hangul, "l1": lines[0][:60]}
        ok_lang = ok_lang and len(lines) == 4 and len(lang["labels"][L]) == 4 and not hangul
    check(f"[{tag}·{label}] 핵심 코멘트 4개국어(en/zh/ja) — 각 4줄 · 한글 혼입 0", ok_lang, ldet)

    check(f"[{tag}·{label}] JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad, {"errs": errs[:5], "bad": bad[:5]})
    await ctx.close()
    await b.close()


async def en_dict_check(p, base, tag):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="en-US", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    await pg.goto(base + "?lang=en", wait_until="load")
    await pg.wait_for_timeout(2500)
    t = await pg.evaluate("""() => {
      const keys = ['가격 매력 (저평가·자리)', '진입 타이밍', '뉴스 분위기', '높을수록 유리 · 0~100점', '70+ 양호 · 45~69 보통 · 44↓ 주의', 'AI 핵심 코멘트', '중장기', '단기', '지지', '저항', '참고(편차 큼)'];
      const out = {}; keys.forEach(k => out[k] = ML.t(k)); return { lang: ML.lang(), out };
    }""")
    ok = t["lang"] == "en" and all(not re.search(r"[가-힣]", v or "") for v in t["out"].values())
    check(f"[{tag}] 영어 모드 사전 — 핵심 문구 {len(t['out'])}개 한글 0 · 예: '{t['out'].get('진입 타이밍')}' / '{t['out'].get('AI 핵심 코멘트')}'",
          ok, t["out"])
    await ctx.close()
    await b.close()


async def runtime(p, base, tag, is_live):
    await run_stock(p, base, tag, is_live, "samsung", "삼성전자", "() => { selectTab('stk'); openSheet('samsung'); }",
                    {"report": f"v4127-{tag}-samsung-report-2x.png", "modal": f"v4127-{tag}-mob-ai-modal.png",
                     "comment": f"v4127-{tag}-mob-ai-comment.png"})
    await run_stock(p, base, tag, is_live, "wonik", "원익홀딩스",
                    "() => { ensureKrItem('030530','원익홀딩스','KOSDAQ',''); selectTab('stk'); openSheet('kr_030530'); }",
                    {"report": f"v4127-{tag}-wonik-report-2x.png", "modal": f"v4127-{tag}-mob-ai-modal.png",
                     "comment": f"v4127-{tag}-mob-ai-comment.png"})
    await en_dict_check(p, base, tag)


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

    print(f"\n===== v4.12.7 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v4127-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "base": LIVE if args.live else "local"},
                  f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

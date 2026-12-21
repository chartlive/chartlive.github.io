#!/usr/bin/env python3
"""v4.12.19 검수 (v4.12.18 기능 포함) — 🌐 '24시간 해외가 (크립토)' + ● 24H LIVE 배지 개편
  + 📈 매매동향 선차트 가드(유니온 병합·localStorage · 워커 v1.9.26 KV+Edge·크론 5분 샘플)
  + 📷 매매동향 캡처 카드 개편(거래대금 2줄·선차트·다이내믹 높이·시각 중복 제거)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41218.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41218.py --live
  (파일명은 이번 브리프 기준 그대로 두고, 현재 라이브 버전 v4.12.19 를 검수한다)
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
import subprocess
import threading
import time
import urllib.request

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8996
BASE_COMMIT = "a80ebba"   # v4.12.17 라이브 기준
SEAMLESS = {"luna-seamless.mp4": 472430, "leo-seamless.mp4": 360003}

TITLE = {"ko": "24시간 해외가 (크립토)", "en": "24H Global (Crypto)",
         "zh": "24小时海外价 (加密)", "ja": "24時間海外価格 (暗号)"}
SUB = {"ko": "평일·주말 24시간 돌아가는 해외 거래소 무기한 선물 기준",
       "en": "24h overseas perpetual futures — weekdays & weekends",
       "zh": "工作日·周末24小时运行的海外交易所永续合约基准",
       "ja": "平日・週末24時間取引される海外取引所の無期限先物基準"}
BADGE = {"ko": "KRX 공식 시세 아님 · 참고가", "en": "Not an official KRX quote · Reference",
         "zh": "非 KRX 官方行情 · 参考价", "ja": "KRX 公式価格ではありません・参考値"}
OLD = ["주말·야간 해외 추정가", "주말·야간 해외 추정", "야간 해외 추정", "주말 해외 추정",
       "해외 추정가", "추정치 · KRX 공식 시세 아님",
       "Weekend / After-hours overseas estimated price", "Weekend overseas estimate",
       "Overnight overseas estimate", "Regular-session overseas estimate",
       "周末·夜间海外推算价", "週末・夜間の海外推定価格", "주말·야간 해외 시세"]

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


def http_json(url, timeout=25):
    req = urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0 (compatible; marketlive-verify)"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return json.loads(f.read().decode("utf-8"))


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    wid = read("v480_widgets.js")
    rep = read("v483_report.js")
    sw = read("sw.js")
    idx = read("index.html")
    about = read("about.html")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")
    css = read("styles.css")
    worker = read("worker/index.js")
    i18n = read("i18n-data.js")

    # ── 버전 동기화 4.12.19 ──
    check("버전 4.12.19 — app·v480_widgets·v483_report·sw ml-v4.12.19·?v=4.12.19·manifest",
          "const VERSION = 'v4.12.19';" in app and "const VERSION = '4.12.19';" in wid
          and "var VERSION = '4.12.19';" in rep and "const VERSION = 'ml-v4.12.19';" in sw
          and 'app.js?v=4.12.19' in idx and '?v=4.12.18' not in idx and '?v=4.12.17' not in idx
          and '?v=4.12.19' in man and '?v=4.12.19' in wman
          and '4.12.18' not in man and '4.12.17' not in wman,
          {"app": "const VERSION = 'v4.12.19';" in app, "wid": "const VERSION = '4.12.19';" in wid,
           "rep": "var VERSION = '4.12.19';" in rep, "sw": "ml-v4.12.19" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.19 쿼리 · 이전 4.12.18/4.12.17 없음",
              "?v=4.12.19" in s and "?v=4.12.18" not in s and "?v=4.12.17" not in s)
    check("sw.js v4.12.19 주석 · 캐시 ml-v4.12.19 · SHELL 유지(seamless/talk/poster)",
          "* v4.12.19:" in sw and "캐시 ml-v4.12.19" in sw
          and all(f in sw for f in ("./assets/luna-seamless.mp4", "./assets/leo-seamless.mp4",
                                    "./assets/luna-talk.mp4", "./assets/leo-talk.mp4",
                                    "./assets/luna-poster.webp", "./assets/leo-poster.webp")))

    # ── 공지사항 ──
    check("공지사항 NOTICE_LATEST 4.12.19", "const NOTICE_LATEST = '4.12.19';" in wid)
    i19 = wid.find('{ ver: "v4.12.19"')
    i18 = wid.find('{ ver: "v4.12.18"')
    i17 = wid.find('{ ver: "v4.12.17"')
    blk = wid[i19:i18] if 0 <= i19 < i18 else ""
    blk18 = wid[i18:i17] if 0 <= i18 < i17 else ""
    mt = re.search(r't: \[(.*?)\], it: \[', blk, re.S)
    t_q = qcount(mt.group(1)) if mt else 0
    it_lines = [ln for ln in blk[blk.find("it: ["):].splitlines() if ln.strip().startswith('["')] if blk else []
    it_ok = len(it_lines) == 2 and all(qcount(ln) == 4 for ln in it_lines)
    check(f"[공지] v4.12.19 항목 최신 등록 — 제목 4개국어({t_q}개) · 본문 2줄 × 4개국어 {len(it_lines)}줄",
          bool(blk) and t_q == 4 and it_ok, {"t_q": t_q, "it": [qcount(x) for x in it_lines]})
    check("[공지] v4.12.19 문구 — 공유 이미지 칼정렬(4개국어) · v4.12.18 항목 이력 유지 · 구버전 이력 유지",
          "매매동향 공유 이미지 칼정렬" in blk and "Trading-activity share image" in blk
          and "买卖动向分享图" in blk and "売買動向シェア画像" in blk
          and "24시간 해외가 (크립토)" in blk18 and "24H LIVE" in blk18
          and 'ver: "v4.12.17"' in wid and 'ver: "v4.9.9a~k"' in wid)

    # ── OV_SAY / 카드 문구 ──
    check("[해외가] 4개국어 제목 — 24시간 해외가 (크립토) / 24H Global (Crypto) / 24小时海外价 (加密) / 24時間海外価格 (暗号)",
          all(f"title: '{TITLE[k]}'" in app for k in ("ko", "en", "zh", "ja")))
    check("[해외가] 4개국어 부제 — 평일·주말 24시간 돌아가는 해외 거래소 무기한 선물 기준",
          all(f"sub: '{SUB[k]}'" in app for k in ("ko", "en", "zh", "ja")))
    check("[해외가] 4개국어 배지 — KRX 공식 시세 아님 · 참고가 / Not an official KRX quote…",
          all(f"badge: '{BADGE[k]}'" in app for k in ("ko", "en", "zh", "ja")))
    check("[해외가] 4개국어 live: '24H LIVE' · 상태 라벨(statWait/statStale/statOff/statManual) 4개국어",
          app.count("live: '24H LIVE'") == 4
          and all(s in app for s in ("statWait: '연결 중'", "statStale: '지연 수신'", "statOff: '연결 대기'", "statManual: '수동 갱신'",
                                     "statWait: 'Connecting'", "statStale: 'Delayed'", "statOff: 'Offline'", "statManual: 'Manual refresh'",
                                     "statWait: '连接中'", "statStale: '延迟接收'", "statOff: '连接等待'", "statManual: '手动更新'",
                                     "statWait: '接続中'", "statStale: '遅延受信'", "statOff: '接続待ち'", "statManual: '手動更新'")))
    check("[해외가] ovLiveChipHtml·ovFeedKey·ovLiveLabel·ovPaintLive · 실시간 ↑ 24H LIVE / 실패·대기·수동만 상태",
          "function ovFeedKey()" in app and "function ovLiveLabel(k)" in app
          and "function ovLiveChipHtml(cls)" in app and "function ovPaintLive()" in app
          and "if (typeof okxWsHealthy === 'function' && okxWsHealthy()) return 'live';" in app
          and "if (state.settings.refresh === 0) return 'manual';" in app
          and "if (OV.busy) return 'wait';" in app and "if (OV.items && OV.items.length) return 'stale';" in app
          and "return 'off';" in app
          and "try { ovPaintLive(); } catch (_) {}" in app)
    check("[해외가] 카드 HTML — 🌐 아이콘 · 24H LIVE 배지 · KRX 공식 시세 아님 · 참고가 · 부제 .ov-tagline · 단계 무관 제목",
          '<span class="ov-ic" aria-hidden="true">🌐</span>' in app
          and '<b class="ov-ti">${escHtml(ovTitle())}</b>' in app
          and "ovLiveChipHtml('ov-badge ov-live-badge')" in app
          and '<p class="ov-tagline">${escHtml(ovS(\'sub\'))}</p>' in app
          and "function ovTitle() { return ovS('title'); }" in app
          and all(k not in app for k in ("weekendEst:", "nightEst:", "titleOpen:", "openEst:")))
    check("[해외가] 상세 시트·전체화면 — ovLiveChipHtml('d-state ovs-state') / fs-state · 시트 kicker 🌐",
          "ovLiveChipHtml('d-state ovs-state')" in app and "ovLiveChipHtml('fs-state ovs-state')" in app
          and '<div class="ovs-kick" data-i18n-skip><span aria-hidden="true">🌐</span> <b>${escHtml(ovTitle())}</b></div>' in app
          and "capFit(g, '🌐 ' + ovTitle(), inner, 23, 900, 14)" in app)
    check("[해외가] 옛 문구 잔존 0 — app.js · index.html · about.html · i18n-data.js (주말·야간 해외 추정가 / 해외 추정가 / 추정치 · KRX…)",
          all(s not in app and s not in idx and s not in about and s not in i18n for s in OLD),
          [s for s in OLD if s in app or s in idx or s in about or s in i18n])
    check("[해외가] CSS — .ov-live(초록 점 #22c55e + pulse) · .ov-badge.ov-live-badge.live · .ov-tagline · .ov-h .ov-tg{margin-left:auto}",
          ".ov-live{" in css and ".ov-badge.ov-live-badge.live{" in css and ".ov-badge.ov-live-badge.live i{" in css
          and "#22c55e" in css and ".ov-tagline{" in css and ".ov-h .ov-tg{ margin-left:auto; }" in css
          and ".ov-h .ov-ph{ margin-left:auto; }" not in css)

    # ── 도움말 · about · FAQ ──
    ov_help = app[app.find('"ovref": {'):app.find('"heat": {')]
    check("[도움말] ovref 4개국어 — 새 제목·24시간 안내·KRX 공식 시세가 아니에요·평일·주말",
          all(TITLE[k] in ov_help for k in ("ko", "en", "zh", "ja"))
          and "평일·주말 24시간 돌아가는 해외 거래소 무기한 선물" in ov_help
          and "한국 장이 열리고 닫히는 것과 상관없이 24시간 움직여요" in ov_help
          and "KRX 공식 시세가 아니에요" in ov_help
          and "주말·야간" not in ov_help and "추정가" not in ov_help)
    check("[도움말] HELP_WHY ovref · tabStk · setRefresh · setData — 새 문구(24시간 해외가)",
          "평일·주말 24시간 돌아가는 크립토 기반 해외가" in app
          and "24시간 해외가 (크립토)까지 한 곳에서" in app
          and "24시간 해외가 카드의 종가/09시/24h 기준 배지" in app
          and "24시간 해외가 (크립토)는 KRX 공식 시세가 아닌 참고가예요." in app
          and "24시간 해외가 (크립토)는 OKX WebSocket 실시간으로 갱신돼요" in app
          and "코인 USDT·24시간 해외가는 OKX WebSocket 실시간" in app
          and "코인·해외 추정가는" not in app)
    check("[about] 24시간 해외가 (크립토) · 부제 · 24H LIVE · 새 FAQ 항목",
          "24시간 해외가 (크립토)</b> 40종" in about
          and "24시간 해외가 (크립토)는 무엇인가요?" in about
          and "평일·주말 24시간 돌아가는 해외 거래소 무기한 선물(OKX·Gate)" in about
          and "24H LIVE" in about
          and "주말·야간 해외 추정가" not in about)
    hint = "자동 모드예요. 주식·선물·지수는 5초마다, 코인·24시간 해외가 (크립토)는 WebSocket 실시간으로 갱신돼요."
    disc = "주식·선물·지수는 5초 폴링, 코인·24시간 해외가 (크립토)는 업비트·OKX WebSocket 실시간 기준이며 제공처 사정에 따라 지연될 수 있습니다."
    check("[i18n] index.html 새 문구 ↔ app.js ↔ i18n-data.js 키 일치 · 데이터 출처 24시간 해외가 (크립토)",
          hint in idx and hint in app and hint in i18n and disc in app and disc in i18n
          and "코인 USDT · 24시간 해외가 (크립토)" in idx and "코인 USDT · 24시간 해외가 (크립토)" in i18n)

    # ── 📈 매매동향 선차트 가드 (프론트) ──
    check("[차트가드] 프론트 — TR_INTRA_KEY ml.tr.intra.v1 · trIntraUnion · trIntraApply · slice(-160) · MKT_TREND.intra=trIntraTodayStore()",
          "const TR_INTRA_KEY = 'ml.tr.intra.v1';" in app and "function trIntraTodayStore()" in app
          and "function trIntraUnion(a, b)" in app and "function trIntraApply(key, incoming)" in app
          and ".slice(-160)" in app and "intra: trIntraTodayStore()," in app
          and "const m = trIntraApply(k, intra[k]);" in app
          and "const fm = trIntraApply('fut', ni); if (fm) MKT_TREND.intra.fut = fm;" in app)
    check("[차트가드] 프론트 — 유니온 병합(짧은 응답이 긴 시계열을 덮어쓰지 못함) · 같은 날짜만 · 당일 아니면 버림",
          "else if (inc) out = { date: inc.date, src: inc.src || '', pts: trIntraUnion(inc.pts, []) };" in app
          and "if (inc && prev && prev.date === inc.date) out = { date: prev.date, src: inc.src || prev.src || '', pts: trIntraUnion(prev.pts, inc.pts) };" in app
          and "else if (prev && prev.date === today) out = { date: prev.date, src: prev.src || '', pts: trIntraUnion(prev.pts, []) };" in app
          and "LS.set(TR_INTRA_KEY, st);" in app)
    # ── 📷 매매동향 캡처 카드 ──
    check("[캡처] payload — 거래대금(trTvPayload) · 선택 시장(sel/selName) · 날짜/배지 · chart.pts/bars",
          "function trTvPayload()" in app and "turnover: trTvPayload()," in app
          and "sel: key, selName: selName," in app and "date: (curD && curD.d) ? trMMDD(curD.d) : '', badge: badge," in app
          and "chart: { pts: (pts || []).map((x) => ({ hm: String(x.hm || ''), p: x.p, f: x.f, o: x.o })), fut: key === 'fut' }," in app
          and "bars: curD ? [{ p: curD.p, f: curD.f, o: curD.o }] : []," in app)
    check("[캡처] v480_widgets — 거래대금 박스(이모지 0) · 선차트(miniTrendChart) · 막대 폴백(miniTrendBars) · 시각 3중 중복 제거",
          "'거래대금 (KRX · NXT · 통합)'" in wid and "🤝 거래대금" not in wid
          and "function miniTrendChart(g, x, y, w, h, pts, opt)" in wid
          and "function miniTrendBars(g, x, y, w, h, row)" in wid
          and "miniCapFooter(g, W, PAD, H - 26, isTrend);" in wid
          and "function miniCapFooter(g, W, PAD, baseY, noStamp)" in wid
          and "sub = '(억원)' + (meta.length ? ' · ' + meta.join(' · ') : '');" in wid
          and "const H = isTrend ? Math.round(yc + 10 + 19 + 26 + 4) : Math.round(yc + (note ? 56 : 8) + 68);" in wid
          and "const T_Y0 = 116, T_MKT_H = 62, T_GAP = 14, T_CH_HDR = 18, T_CH_H = 118;" in wid)
    check("[캡처] 선차트 Y축 라벨·가이드 오프셋 y 포함 · X축 눈금도 x 오프셋 포함(15:30 세로선=끝점) · padR 6",
          "const yy = y + Math.round(yOf(v)) + 0.5;" in wid
          and "const tx = x + xOf(m);" in wid and "padL = 46, padR = 6;" in wid
          and "const minM = fut ? 8 * 60 + 45 : 9 * 60, maxM = fut ? 15 * 60 + 45 : 15 * 60 + 30;" in wid
          and "[[540, '09:00', 'left'], [660, '11:00', 'center'], [780, '13:00', 'center'], [930, '15:30', 'right']]" in wid)
    check("[캡처] 칼정렬 — 거래대금 고정 컬럼(cPct·cKrx·cNxt·cRight) · 3행 우측 날짜 제거 · 3열 cx=PAD+j*(inner/3) 고정",
          "cPct = PAD + 54, cKrx = PAD + 108, cKrxEnd = PAD + 174," in wid
          and "cNxt = PAD + 184, cNxtEnd = PAD + 248, cArr = PAD + 258, cTot = PAD + 274, cRight = W - PAD - 12;" in wid
          and "g.fillText(String(mr.date" not in wid
          and "const cx = PAD + j * (inner / 3);" in wid
          and "const by = y + i * T_MKT_H;" in wid
          and "y += trRows.length * T_MKT_H;" in wid
          and "mode: both ? 'both' : kOk ? 'krx' : nOk ? 'nxt' : 'none'," in app
          and "krx: kOk ? trJo(k.v) : '', nxt: nOk ? trJo(nv) : '', tot: both ? trJo(k.v + nv) : ''," in app)

    # ── 워커 v1.9.26 ──
    check("[워커] /health v1.9.26 · site 4.12.19 · feats kis/trend/market·nxt/market 유지",
          "v: '1.9.26'" in worker and "site: '4.12.19'" in worker and "'kis/trend/market', 'nxt/market']" in worker)
    check("[워커] trIntraUnionPts(160점) · Edge+KV 유니온 읽기 · dirty 시 Edge+KV 저장 · 빈 KV 씨앗 저장",
          "function trIntraUnionPts(a, b)" in worker and ".slice(-160);" in worker
          and "try { curK = env.KIS_KV ? await env.KIS_KV.get(key, 'json') : null; } catch (_) {}" in worker
          and "try { if (env.KIS_KV) await env.KIS_KV.put(key, JSON.stringify(st), { expirationTtl: 3 * 86400 }); } catch (_) {}" in worker
          and "let dirty = !curK && st.pts.length > 0;" in worker)
    check("[워커] 4분 이상 경과 시 샘플 · 마감 확정 15:30(빈 스냅샷도 저장) · 크론 5분 장중 새플(KOSPI·KOSDAQ)",
          "Date.now() - st.at > 4 * 60 * 1000" in worker
          and "if (!same && (dirty || Date.now() - st.finAt > 60000))" in worker
          and "if (marketPhase() === 'open' && p.mins < 15 * 60 + 30) {" in worker
          and "try { await intradaySnapshot(env, mk, null); } catch (_) {}" in worker
          and "for (const mk of ['KOSPI', 'KOSDAQ']) {" in worker)
    check("[워커] KIS 시간대 TR 교정 — FHPTJ04030000 · fid_input_iscd=시장 · fid_input_iscd_2=업종 · 샘플 보조 원천",
          "/uapi/domestic-stock/v1/quotations/inquire-investor-time-by-market', {\n    fid_input_iscd: M.mkt, fid_input_iscd_2: M.iscd,\n  }, 'FHPTJ04030000', 12000);" in worker
          and "}, 'FHPPG04650201'" not in worker.split("async function kisMarketIntraday")[1].split("async function kisStockDaily")[0]
          and "nxt/market" in worker)

    # ── 유지 항목 ──
    seo = ["robots.txt", "sitemap.xml", "icons/og-share.png", "cbdf27cb493d4bba9fa615091a4a63c5.txt"]
    for f in seo:
        check(f"[유지] SEO 자산 {f} 존재", os.path.isfile(os.path.join(ROOT, f)))
    check("[유지] v4.12.17(a80ebba) 대비 SEO 자산·v480_widgets.css·v483_report.css diff 0",
          git_unchanged(seo) is True and git_unchanged(["v480_widgets.css", "v483_report.css"]) is True)
    check("[유지] v4.12.13 SVG 아이콘 통일 — window.__ML_ICONS·ML_SVG · stroke 1.8 · ICO()",
          "window.__ML_ICONS = {" in wid and 'stroke-width="1.8"' in wid
          and "ICO('help')" in wid and "ICO('cam')" in wid and "ICO('full')" in wid and "ICO('close')" in wid)
    check("[유지] v4.12.14 루나·레오 19.9초 심리스 루프 자산·SHELL",
          all(os.path.isfile(os.path.join(ROOT, "assets", f)) and os.path.getsize(os.path.join(ROOT, "assets", f)) == sz
              for f, sz in SEAMLESS.items())
          and "luna: 'assets/luna-seamless.mp4'" in wid and "leo: 'assets/leo-seamless.mp4'" in wid)
    check("[유지] v4.12.15 기도 제출 자리 · v4.12.16 선물 괄호 티커 1줄",
          "if (W.cur === 'church')" in wid and "listName:{ko:'S&P500 (US 500)'" in app
          and "listName:{ko:'나스닥100 (US TECH 100)'" in app)
    check("[유지] v4.12.17 거래대금 스트립 — trTurnoverHtml·paintTurnover·#hTurnover · NXT 실패 폴백 유지",
          "function trTurnoverHtml()" in app and "function paintTurnover()" in app
          and "id=\"hTurnover\"" in app and "NXT 연결 대기" in app
          and "try { paintTurnover(); } catch (_) {}" in app)


# ══════════════════════════ 라이브 엔드포인트 ══════════════════════════
def live_endpoint_checks():
    try:
        h = http_json(WORKER + "/health")
        check("[라이브] /health — v1.9.26 · site 4.12.19 · feats kis/trend/market·nxt/market",
              h.get("v") == "1.9.26" and h.get("site") == "4.12.19"
              and "kis/trend/market" in (h.get("feats") or []) and "nxt/market" in (h.get("feats") or []),
              {k: h.get(k) for k in ("v", "site", "t")})
    except Exception as e:
        check("[라이브] /health", False, str(e))
    for mk in ("KOSPI", "KOSDAQ"):
        try:
            d = http_json(f"{WORKER}/kis/trend/market?market={mk}&days=14")
            it = d.get("intraday") or {}
            pts = it.get("pts") or []
            hms = [str(p.get("hm")) for p in pts]
            check(f"[라이브] /kis/trend/market?market={mk} — 스냅샷 {len(pts)}점 · 09:00~15:30 전체 · 정렬 · 15:30 마감점",
                  d.get("ok") is True and len(pts) >= 10 and hms == sorted(hms)
                  and hms[0] <= "0930" and hms[-1] == "1530"
                  and all(re.fullmatch(r"\d{4}", x) for x in hms)
                  and it.get("date") == d.get("today"),
                  {"src": it.get("src"), "n": len(pts), "first": hms[:2], "last": hms[-2:]})
        except Exception as e:
            check(f"[라이브] /kis/trend/market?market={mk}", False, str(e))
    try:
        m = http_json(WORKER + "/nxt/market")
        k = (m.get("kospi") or {}).get("v")
        q = (m.get("kosdaq") or {}).get("v")
        check("[라이브] /nxt/market 유지 — ok:true · 합계 = 코스피+코스닥",
              m.get("ok") is True and isinstance(k, (int, float)) and k > 0 and m.get("total") == k + q,
              {"kospi": k, "kosdaq": q, "total": m.get("total")})
    except Exception as e:
        check("[라이브] /nxt/market", False, str(e))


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
        await pg.evaluate("""() => {
          document.querySelectorAll('.w480-toasts,.w480-pr-fx').forEach(e => e.remove());
          document.querySelectorAll('.w480-albanner').forEach(e => { e.classList.remove('on'); e.innerHTML=''; });
          const t = document.querySelector('#toast'); if (t) { t.classList.remove('on'); t.textContent = ''; }
        }""")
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
        if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url or "workers.dev" in r.url):
            bad.append((r.status, r.url))
    pg.on("response", on_resp)


def rect_js():
    return r"""
  const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return { x:+b.x.toFixed(2), y:+b.y.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2), r:+b.right.toFixed(2), b:+b.bottom.toFixed(2) }; };
  const inter = (a, b) => { if (!a || !b) return 0; const w = Math.max(0, Math.min(a.r, b.r) - Math.max(a.x, b.x)); const h = Math.max(0, Math.min(a.b, b.b) - Math.max(a.y, b.y)); return +(w * h).toFixed(2); };
  const txt = (e) => e ? (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim() : null;
"""


OV_JS = "() => {" + rect_js() + r"""
  const wrap = document.querySelector('#hOvWrap');
  const card = wrap && wrap.querySelector('.ovcard');
  if (!card) return { exists: false, version: (typeof VERSION !== 'undefined' ? VERSION : '?') };
  const ti = card.querySelector('.ov-ti'), ic = card.querySelector('.ov-ic');
  const live = card.querySelector('.ov-live-badge');
  const dot = live ? live.querySelector('i') : null;
  const dis = card.querySelector('.ov-badge:not(.ov-live-badge)');
  const tag = card.querySelector('.ov-tagline');
  const sub = card.querySelector('.ov-sub');
  const h = card.querySelector('.ov-h');
  const kids = [...card.querySelectorAll('.ov-h > *')].map(e => ({ cls: e.className, box: R(e) }));
  const liveCS = live ? getComputedStyle(live) : null;
  const dotCS = dot ? getComputedStyle(dot) : null;
  return { exists: true, version: (typeof VERSION !== 'undefined' ? VERSION : '?'),
    cardText: txt(card), card: R(card), wrapHidden: wrap.hidden,
    title: txt(ti), tiBox: R(ti), tiScrollW: ti ? ti.scrollWidth : null, tiClientW: ti ? ti.clientWidth : null,
    tiWhite: ti ? getComputedStyle(ti).whiteSpace : null,
    ic: txt(ic), liveCls: live ? live.className : null, liveText: txt(live), liveBox: R(live),
    liveColor: liveCS ? liveCS.color : null, liveBg: liveCS ? liveCS.backgroundImage || liveCS.backgroundColor : null,
    liveDot: dot ? { bg: dotCS.backgroundColor, w: dotCS.width, h: dotCS.height, anim: dotCS.animationName } : null,
    liveState: (typeof ovFeedKey === 'function' ? ovFeedKey() : null),
    badge: txt(dis), badgeBox: R(dis), tag: txt(tag), tagBox: R(tag),
    tagOverflow: tag ? tag.scrollWidth - tag.clientWidth : null,
    sub: txt(sub), h: R(h), kids: kids,
    diff: txt(document.querySelector('#ovDiffFut')),
    oldInCard: ['주말·야간','야간 해외','주말 해외','해외 추정가','추정치'].filter(s => (card.innerText || '').includes(s)),
    titleOpen: (typeof ovTitle === 'function' ? ovTitle({key:'open'}) : null),
    titleNight: (typeof ovTitle === 'function' ? ovTitle({key:'night'}) : null),
  };
}"""


async def open_home(pg, base, suffix="", lang="ko"):
    await pg.goto(base + suffix, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.19'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(2200)
    await dismiss_transient(pg)
    await pg.evaluate("() => { setNav('home'); const m = document.querySelector('#main'); if (m) m.scrollTop = 0; try { ovSetOpen(true); } catch (_) {} }")
    try:
        await pg.wait_for_function(
            "() => typeof OV !== 'undefined' && OV.items && OV.items.length > 0 && document.querySelector('#hOvWrap .ovcard')"
            " && typeof okxWsHealthy === 'function' && okxWsHealthy()", timeout=40000)
    except Exception:
        pass
    await pg.wait_for_timeout(1200)
    await dismiss_transient(pg)
    return await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")


def verify_ov_card(res, tag, lang="ko"):
    ok = True
    ok &= check(f"[{tag}] 해외가 카드 노출 — VERSION v4.12.19 · 제목 '{TITLE[lang]}' · 🌐 아이콘",
                res.get("exists") and res.get("version") == "v4.12.19" and res.get("title") == TITLE[lang]
                and res.get("ic") == "🌐",
                {"title": res.get("title"), "ic": res.get("ic"), "ver": res.get("version")})
    tb = res.get("tiBox") or {}
    ok &= check(f"[{tag}] 제목 한 줄 말줄임 0 — scrollWidth ≤ clientWidth · 높이 ≤ 22px · white-space nowrap",
                res.get("tiScrollW") is not None and res.get("tiScrollW", 9e9) <= res.get("tiClientW", -1) + 1
                and tb.get("h", 99) <= 22 and res.get("tiWhite") == "nowrap",
                {"scrollW": res.get("tiScrollW"), "clientW": res.get("tiClientW"), "h": tb.get("h")})
    ok &= check(f"[{tag}] ● 24H LIVE 배지 — live 클래스 · 초록 점 #22c55e(rgb(34,197,94)) · 표시 텍스트 24H LIVE",
                res.get("liveText") == "24H LIVE" and "live" in (res.get("liveCls") or "")
                and (res.get("liveDot") or {}).get("bg") == "rgb(34, 197, 94)"
                and (res.get("liveDot") or {}).get("anim") == "pulse"
                and res.get("liveState") == "live",
                {"cls": res.get("liveCls"), "text": res.get("liveText"), "dot": res.get("liveDot")})
    ok &= check(f"[{tag}] 부제(부제/안내) — '{SUB[lang]}' · 한 줄 · 가로 넘침 0",
                res.get("tag") == SUB[lang] and (res.get("tagOverflow") or 0) <= 0 and (res.get("tagBox") or {}).get("h", 99) <= 24
                and (res.get("tagBox") or {}).get("x", 0) >= (res.get("card") or {}).get("x", 0) - 0.5
                and (res.get("tagBox") or {}).get("r", 9e9) <= (res.get("card") or {}).get("r", 0) + 0.5,
                {"tag": res.get("tag"), "overflow": res.get("tagOverflow"), "box": res.get("tagBox")})
    ok &= check(f"[{tag}] 경고 배지 — '{BADGE[lang]}' · 옛 문구 0건(card innerText)",
                res.get("badge") == BADGE[lang] and not (res.get("oldInCard") or []),
                {"badge": res.get("badge"), "old": res.get("oldInCard")})
    # 겹침 0 — 헤더 자식끼리 / 배지끼리
    kids = [k for k in (res.get("kids") or []) if k.get("box")]
    hdr_ov = 0.0
    for i in range(len(kids)):
        for j in range(i + 1, len(kids)):
            a, b = kids[i]["box"], kids[j]["box"]
            w = max(0, min(a["r"], b["r"]) - max(a["x"], b["x"]))
            hh = max(0, min(a["b"], b["b"]) - max(a["y"], b["y"]))
            hdr_ov += w * hh
    lb, bb = res.get("liveBox") or {}, res.get("badgeBox") or {}
    ov2 = 0.0
    if lb and bb:
        w = max(0, min(lb["r"], bb["r"]) - max(lb["x"], bb["x"]))
        hh = max(0, min(lb["b"], bb["b"]) - max(lb["y"], bb["y"]))
        ov2 = w * hh
    ok &= check(f"[{tag}] 헤더·배지 겹침 0px² · 카드 안 포함",
                hdr_ov == 0 and ov2 == 0 and (res.get("liveBox") or {}).get("r", 0) <= (res.get("card") or {}).get("r", 9e9) + 0.5,
                {"hdr_ov": round(hdr_ov, 2), "ov2": round(ov2, 2)})
    ok &= check(f"[{tag}] 단계 무관 제목 — ovTitle(open)·ovTitle(night) 모두 '{TITLE[lang]}' · 정규장 비교 줄 유지",
                res.get("titleOpen") == TITLE[lang] and res.get("titleNight") == TITLE[lang]
                and (not res.get("diff") or ("≠" in res.get("diff") and "추정" not in res.get("diff"))),
                {"open": res.get("titleOpen"), "night": res.get("titleNight"), "diff": (res.get("diff") or "")[:120]})
    return ok


async def scroll_to(pg, sel):
    await pg.evaluate("""(sel) => {
      const el = document.querySelector(sel); const sc = document.querySelector('#main');
      if (!el) return;
      if (sc) { sc.scrollTop += el.getBoundingClientRect().top - sc.getBoundingClientRect().top - 8; }
      else el.scrollIntoView({ block: 'start' });
    }""", sel)
    await pg.wait_for_timeout(350)


async def check_sheet_and_help(pg, tag):
    try:
        await pg.evaluate("() => ovOpenItem('005930')")
        await pg.wait_for_timeout(1800)
        r = await pg.evaluate("""() => {
          const s = document.querySelector('#sheet');
          const st = s ? s.querySelector('.ovs-state') : null;
          const kick = s ? s.querySelector('.ovs-kick') : null;
          const n = s ? s.querySelector('.ovs-note') : null;
          return { open: !!(s && !s.hidden), kick: kick ? kick.innerText.replace(/\\s+/g,' ').trim() : null,
            stCls: st ? st.className : null, stTxt: st ? st.innerText.replace(/\\s+/g,' ').trim() : null,
            dom: st ? !!st.querySelector('i') : false,
            note: n ? n.innerText.replace(/\\s+/g,' ').trim().slice(0, 160) : null,
            old: s ? ['주말·야간','야간 해외','주말 해외','해외 추정가','추정치'].filter(x => (s.innerText||'').includes(x)) : [] };
        }""")
        check(f"[{tag}] 상세 시트 — 열림 · kicker '🌐 24시간 해외가 (크립토)' · 헤더 ● 24H LIVE · 옛 문구 0",
              r.get("open") and r.get("kick") and "🌐" in r["kick"] and "24시간 해외가 (크립토)" in r["kick"]
              and "24H LIVE" in (r.get("stTxt") or "") and "live" in (r.get("stCls") or "") and r.get("dom")
              and not (r.get("old") or []),
              r)
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(400)
    except Exception as e:
        check(f"[{tag}] 상세 시트", False, str(e))
    try:
        await pg.evaluate("() => mlHelpOpen('ovref')")
        await pg.wait_for_timeout(500)
        ht = await pg.evaluate("() => { const a = document.querySelector('#mlHelpTitle'); const b = document.querySelector('#mlHelpBody'); return ((a ? a.innerText : '') + ' ' + (b ? b.innerText : '')).replace(/\\s+/g, ' ').trim(); }")
        check(f"[{tag}] ? 도움말(ovref) — 새 제목 · 평일·주말 24시간 · KRX 공식 시세가 아니에요 · 옛 문구 0",
              "24시간 해외가 (크립토)" in ht and "평일·주말 24시간" in ht and "KRX 공식 시세가 아니에요" in ht
              and "주말·야간" not in ht and "추정가" not in ht,
              ht[:180].replace("\n", " "))
        await pg.evaluate("() => mlHelpClose()")
        await pg.wait_for_timeout(300)
    except Exception as e:
        check(f"[{tag}] ? 도움말(ovref)", False, str(e))


TREND_JS = "() => {" + rect_js() + r"""
  const cv = document.querySelector('#hTrCv');
  const D = (typeof MKT_TREND !== 'undefined') ? MKT_TREND.data : null;
  const I = (typeof MKT_TREND !== 'undefined') ? (MKT_TREND.intra || {}) : {};
  const ki = I.kospi || {}, qi = I.kosdaq || {};
  const out = { version: (typeof VERSION !== 'undefined' ? VERSION : '?'),
    data: !!D, kospiN: (ki.pts || []).length, kosdaqN: (qi.pts || []).length,
    kospiFirst: (ki.pts || [])[0] ? ki.pts[0].hm : null, kospiLast: (ki.pts || []).slice(-1)[0] ? (ki.pts.slice(-1)[0].hm || null) : null,
    kospiDate: ki.date || null, phase: (typeof MKT_TREND !== 'undefined' ? MKT_TREND.phase : null),
    today: (typeof kstToday === 'function' ? kstToday() : null) };
  const ls = (typeof LS !== 'undefined' ? LS.get('ml.tr.intra.v1', null) : null);
  out.ls = ls ? Object.keys(ls).reduce((o, k) => { o[k] = { date: ls[k].date, n: (ls[k].pts || []).length }; return o; }, {}) : null;
  if (!cv) return out;
  out.cv = R(cv);
  out.slotsN = cv.__trSlots ? cv.__trSlots.length : 0;
  if (cv.__trSlots && cv.__trSlots.length) {
    const sl = cv.__trSlots;
    out.first = sl[0].label; out.last = sl[sl.length - 1].label;
    out.firstX = +sl[0].x0.toFixed(1); out.lastX = +sl[sl.length - 1].x0.toFixed(1);
    out.leftHalf = sl.filter(s => (s.x0 + s.x1) / 2 < cv.clientWidth / 2).length;
  }
  /* 실제 픽셀 — 왼쪽 45% 안에 선 색(노랑·빨강·파랑)이 그려졌는지 */
  try {
    const ctx = cv.getContext('2d'); const w = cv.width, h = cv.height;
    const d = ctx.getImageData(0, 0, w, h).data;
    let leftCol = 0, rightCol = 0;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4, r = d[i], g = d[i + 1], b = d[i + 2];
      const hit = (r > 200 && g > 150 && b < 120) || (r > 200 && g < 130 && b < 130) || (b > 200 && g > 150 && r < 120);
      if (!hit) continue;
      if (x < w * 0.45) leftCol++; else rightCol++;
    }
    out.leftCol = leftCol; out.rightCol = rightCol;
  } catch (e) { out.pixErr = String(e); }
  return out;
}"""


def verify_trend(res, tag):
    ok = True
    ok &= check(f"[{tag}] 매매동향 '오늘' 선차트 — 코스피 스냅샷 {res.get('kospiN')}점 · 첫 {res.get('kospiFirst')} ~ 끝 {res.get('kospiLast')}",
                res.get("data") and (res.get("kospiN") or 0) >= 10
                and (res.get("kospiFirst") or "9999") <= "0930" and res.get("kospiLast") == "1530"
                and (res.get("kospiDate") == res.get("today")),
                {k: res.get(k) for k in ("kospiN", "kosdaqN", "kospiFirst", "kospiLast", "kospiDate", "today", "phase")})
    ok &= check(f"[{tag}] 선차트 슬롯 전 구간 분포 — {res.get('slotsN')}점 · 왼쪽 절반 {res.get('leftHalf')}점 · 첫 x {res.get('firstX')} ~ 끝 x {res.get('lastX')}",
                (res.get("slotsN") or 0) >= 10 and (res.get("leftHalf") or 0) >= 4
                and (res.get("firstX") or 999) < 70 and (res.get("lastX") or 0) > 300
                and (res.get("first") or "99") <= "09:30" and res.get("last") == "15:30",
                {k: res.get(k) for k in ("slotsN", "first", "last", "firstX", "lastX", "leftHalf", "cv")})
    ok &= check(f"[{tag}] 선차트 실제 픽셀 — 왼쪽 45%에 선 색상 {res.get('leftCol')}px · 오른쪽 {res.get('rightCol')}px (꼬리만 그려지면 왼쪽 0)",
                (res.get("leftCol") or 0) > 30 and (res.get("rightCol") or 0) > 30, {"left": res.get("leftCol"), "right": res.get("rightCol")})
    ok &= check(f"[{tag}] localStorage 보관 — ml.tr.intra.v1 에 오늘 코스피 {((res.get('ls') or {}).get('kospi') or {}).get('n')}점 저장",
                bool(res.get("ls")) and (((res.get("ls") or {}).get("kospi") or {}).get("n") or 0) >= 10
                and ((res.get("ls") or {}).get("kospi") or {}).get("date") == res.get("today"), res.get("ls"))
    return ok


async def trend_and_capture(pg, tag, is_live):
    # ── 선차트 검증 ──
    try:
        await pg.wait_for_function(
            "() => typeof MKT_TREND !== 'undefined' && MKT_TREND.data && document.querySelector('#hTrCv')"
            " && document.querySelector('#hTrCv').__trSlots && document.querySelector('#hTrCv').__trSlots.length >= 10", timeout=30000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => { MKT_TREND.sel = 'kospi'; MKT_TREND.view = 'today'; renderMktTrend(); }")
    await pg.wait_for_timeout(800)
    tr = await pg.evaluate(TREND_JS)
    verify_trend(tr, f"{tag}·1차")

    # 파셜 응답 가드 — 짧은/불완전한 응답이 전체 시계열을 덮어쓰지 못하는지
    if not is_live:
        try:
            async def partial_route(route):
                resp = await route.fetch()
                j = await resp.json()
                it = j.get("intraday") or {}
                pts = it.get("pts") or []
                it["pts"] = pts[-3:] if len(pts) >= 3 else pts
                it["src"] = "partial-sim"
                j["intraday"] = it
                await route.fulfill(status=200, content_type="application/json", body=json.dumps(j, ensure_ascii=False))
            await pg.route("**/kis/trend/market?market=KOSPI*", partial_route)
            await pg.evaluate("() => loadMktTrend(true)")
            await pg.wait_for_timeout(1200)
            tr2 = await pg.evaluate(TREND_JS)
            await pg.unroute("**/kis/trend/market?market=KOSPI*")
            check("[local·가드] 3점짜리 부분 응답이 와도 09:00~15:30 시계열 유지 (덮어쓰기 0)",
                  tr2.get("kospiN") == tr.get("kospiN") and tr2.get("kospiN", 0) >= 10
                  and tr2.get("slotsN") == tr.get("slotsN") and (tr2.get("leftCol") or 0) > 30,
                  {"before": tr.get("kospiN"), "after": tr2.get("kospiN"), "src": tr2.get("kospiDate"),
                   "first": tr2.get("first"), "last": tr2.get("last")})
        except Exception as e:
            check("[local·가드] 부분 응답 덮어쓰기 방지", False, str(e))

    # 라이브·로컬 모두: 재진입(새로고침) 후에도 전체 시계열 유지
    try:
        await pg.reload(wait_until="load")
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.19'", timeout=45000)
        await pg.wait_for_timeout(2500)
        await dismiss_transient(pg)
        await pg.evaluate("() => { setNav('home'); }")
        await pg.wait_for_function(
            "() => typeof MKT_TREND !== 'undefined' && MKT_TREND.data && document.querySelector('#hTrCv')"
            " && document.querySelector('#hTrCv').__trSlots && document.querySelector('#hTrCv').__trSlots.length >= 10", timeout=30000)
        await pg.wait_for_timeout(800)
        await pg.evaluate("() => { MKT_TREND.sel = 'kospi'; MKT_TREND.view = 'today'; renderMktTrend(); }")
        await pg.wait_for_timeout(600)
        tr3 = await pg.evaluate(TREND_JS)
        verify_trend(tr3, f"{tag}·재진입")
    except Exception as e:
        check(f"[{tag}] 재진입 후 선차트", False, str(e))

    # ── 선차트 스크린샷 ──
    await dismiss_transient(pg)
    await scroll_to(pg, "#hTrendSec")
    await pg.wait_for_timeout(500)
    await shot(pg, os.path.join(OUT, f"v41219-{'live' if is_live else 'local'}-trend-line.png"))

    # ── 📷 매매동향 캡처(공유 카드) ──
    try:
        cap = await pg.evaluate("""() => {
          try {
            const pl = miniCapPayload('trend');
            if (!pl) return { err: 'no payload' };
            const out = window.__ML_MINI_CAP && window.__ML_MINI_CAP.canvas ? window.__ML_MINI_CAP.canvas('trend', pl) : null;
            if (!out) return { err: 'no canvas' };
            const scr = [...document.querySelectorAll('#hTurnover .trt-row')].map(r => r.innerText.replace(/\\s+/g, ' ').trim());
            return { w: out.cv.width, h: out.cv.height, url: out.cv.toDataURL('image/png'), name: out.name,
              pl: { sel: pl.sel, selName: pl.selName, date: pl.date, badge: pl.badge,
                    npts: (pl.chart && pl.chart.pts || []).length,
                    first: (pl.chart && pl.chart.pts && pl.chart.pts[0]) ? pl.chart.pts[0].hm : null,
                    last: (pl.chart && pl.chart.pts && pl.chart.pts.length) ? pl.chart.pts[pl.chart.pts.length - 1].hm : null,
                    tv: pl.turnover, screenTv: scr } };
          } catch (e) { return { err: String(e && e.stack || e) }; }
        }""")
        if not cap.get("url"):
            check(f"[{tag}] 📷 매매동향 캡처 카드 생성", False, cap)
            return
        png = base64.b64decode(cap["url"].split(",")[1])
        fn = os.path.join(OUT, f"v41219-{'live' if is_live else 'local'}-trend-share.png")
        with open(fn, "wb") as f:
            f.write(png)
        pl = cap.get("pl") or {}
        tv = pl.get("tv") or []
        screen = " ".join(pl.get("screenTv") or [])
        nums_ok = True
        for r in tv:
            for tok in re.findall(r"[\d.]+조", r.get("txt", "")):
                if tok not in screen:
                    nums_ok = False
        check(f"[{tag}] 📷 캡처 payload — 거래대금 2줄(화면 #hTurnover 와 같은 숫자) · 선택 시장 · 선차트 {pl.get('npts')}구간({pl.get('first')}~{pl.get('last')})",
              len(tv) == 2 and nums_ok and pl.get("selName") and (pl.get("npts") or 0) >= 10
              and (pl.get("first") or "9999") <= "0930" and pl.get("last") == "1530",
              {"tv": [r.get("txt") for r in tv], "screen": screen[:160], "sel": pl.get("selName"),
               "n": pl.get("npts"), "first": pl.get("first"), "last": pl.get("last")})
        check(f"[{tag}] 📷 캡처 부제 시각 중복 없음 — date {pl.get('date')} · badge {pl.get('badge')} (KST/시각 문자열 없음)",
              bool(pl.get("date")) and bool(pl.get("badge")) and "KST" not in (pl.get("date") + pl.get("badge"))
              and ":" not in (pl.get("date") + pl.get("badge")))
        im = Image.open(io.BytesIO(png)).convert("RGB")
        W, H = im.size
        check(f"[{tag}] 📷 공유 카드 이미지 — {W}×{H}px (1080 고정 · 다이내믹 높이 H≤1700)",
              W == 1080 and 1000 <= H <= 1700, {"w": W, "h": H, "name": cap.get("name")})
        # 선차트 색상이 왼쪽·오른쪽 모두 존재 (노랑 #FBBF24 등)
        px = im.load()
        yl_left = yl_right = yl_total = 0
        red_left = 0
        for y in range(int(H * 0.5), H):
            for x in range(0, W, 2):
                r, g, b = px[x, y]
                if r > 210 and 150 < g < 220 and b < 90:
                    yl_total += 1
                    if x < 330: yl_left += 1
                    if x > 720: yl_right += 1
                elif r > 200 and g < 120 and b < 120:
                    if x < 330: red_left += 1
        check(f"[{tag}] 📷 공유 카드 선차트 픽셀 — 노랑 왼쪽 {yl_left} · 오른쪽 {yl_right} · 빨강 왼쪽 {red_left} (전 구간 렌더링)",
              yl_left > 15 and yl_right > 15 and red_left > 10,
              {"yl": yl_total, "yl_left": yl_left, "yl_right": yl_right, "red_left": red_left})
        # 하단 빈 여백 0 — 상반부~푸터 사이 가장 긴 공백 줄(밝은 픽셀 없는 행) 길이
        def row_busy(y):
            cnt = 0
            for x in range(0, W, 3):
                r, g, b = px[x, y]
                if max(r, g, b) > 110:
                    cnt += 1
                    if cnt > 3:
                        return True
            return False
        runs, cur, maxrun = [], 0, 0
        for y in range(int(H * 0.45), H - 70):
            if row_busy(y):
                if cur:
                    runs.append(cur); maxrun = max(maxrun, cur)
                cur = 0
            else:
                cur += 1
        if cur:
            maxrun = max(maxrun, cur)
        check(f"[{tag}] 📷 공유 카드 하단 빈 여백 0 — 최대 연속 공백 {maxrun}px (≤110px · 이전 130px+)",
              maxrun <= 110, {"maxBlankRunPx": maxrun, "H": H})
        check(f"[{tag}] 📷 공유 카드 다이내믹 높이 — 1080×1560 (624 CSS×2.5 · 시장 3행·거래대금 2줄·안내 1줄)",
              H == 1560, {"H": H})
        # ── 칼정렬 ① X축 눈금 등간격 · 15:30 세로선 = 데이터 끝점 ● x 일치 (삐져나감 0) ──
        plot_top, plot_bot = int(H * 0.67), int(H * 0.81)
        def is_grayline(c):
            return 35 < max(c) < 115 and max(c) - min(c) < 28
        colsc = []
        for x in range(100, W - 20):
            cnt = sum(1 for y in range(plot_top, plot_bot) if is_grayline(px[x, y]))
            colsc.append((x, cnt))
        clusters, cur = [], []
        for x, c in colsc:
            if c >= 110:
                cur.append(x)
            else:
                if cur:
                    clusters.append(sum(cur) / len(cur)); cur = []
        if cur:
            clusters.append(sum(cur) / len(cur))
        ticks = [round(c, 1) for c in clusters]
        ok_ticks = len(ticks) == 4 and abs(ticks[3] - 1010) <= 3
        if len(ticks) == 4:
            ppm = [(ticks[1] - ticks[0]) / 120, (ticks[2] - ticks[1]) / 120, (ticks[3] - ticks[2]) / 150]
            ok_ticks = ok_ticks and max(ppm) - min(ppm) <= 0.035
        def is_col(c):
            return (c[0] > 200 and c[1] > 150 and c[2] < 120) or (c[0] > 200 and c[1] < 130 and c[2] < 130) or (c[2] > 200 and c[1] > 150 and c[0] < 120)
        plot_col = [(x, y) for y in range(plot_top, plot_bot) for x in range(60, W) if is_col(px[x, y])]
        col_xs = [x for x, y in plot_col]
        maxx = max(col_xs) if col_xs else 0
        dot_center = maxx - 5.5   # ● 반지름 2.2 CSS × 2.5 = 5.5px
        check(f"[{tag}] 📷 선차트 X축 칼정렬 — 눈금 4개 {ticks} 등간격 · 15:30 세로선 = 끝점 ● 중심 x ({dot_center:.1f} vs {ticks[3] if len(ticks)==4 else '?'}) · 오른쪽 삐져나감 0",
              ok_ticks and len(ticks) == 4 and abs(dot_center - ticks[3]) <= 2.5 and maxx <= ticks[3] + 7,
              {"ticks": ticks, "pph": round(max(ppm), 3) if len(ticks) == 4 else None, "maxColX": maxx, "dotCenter": round(dot_center, 1)})
        # ── 칼정렬 ② 거래대금 2행 고정 컬럼 — 등락률 시작 x · 통합 우측 끝 x 일치 ──
        def redish(c):
            return c[0] > 200 and 60 < c[1] < 155 and 60 < c[2] < 155
        r1 = [(x, y) for y in range(840, 900) for x in range(60, 500) if redish(px[x, y])]
        r2 = [(x, y) for y in range(900, 960) for x in range(60, 500) if redish(px[x, y])]
        pct_x = [min(x for x, y in r1), min(x for x, y in r2)] if r1 and r2 else None
        b1 = [x for y in range(855, 895) for x in range(600, W - 5) if max(px[x, y]) > 150]
        b2 = [x for y in range(905, 945) for x in range(600, W - 5) if max(px[x, y]) > 150]
        right_x = [max(b1), max(b2)] if b1 and b2 else None
        check(f"[{tag}] 📷 거래대금 2행 칼정렬 — 등락률 시작 x {pct_x} (기대 190±3) · 통합 우측 끝 x {right_x} (기대 995±3) 행간 0px",
              bool(pct_x) and abs(pct_x[0] - pct_x[1]) <= 2 and abs(pct_x[0] - 190) <= 4
              and bool(right_x) and abs(right_x[0] - right_x[1]) <= 2 and abs(right_x[0] - 995) <= 4,
              {"pctX": pct_x, "rightX": right_x})
        # ── 전체 섹션 리듬 — 공백 줄 최대값이 일정값 이하(>60px 구간이 2곳 이하) ──
        big = [r for r in runs if r > 60]
        check(f"[{tag}] 📷 섹션 여백 리듬 — 60px 넘는 공백 {len(big)}곳 (섹션 간격 14px 리듬)",
              len(big) <= 2, {"bigGaps": big, "allGapsOver18": [r for r in runs if r > 18]})
    except Exception as e:
        check(f"[{tag}] 📷 매매동향 캡처 카드", False, str(e))


async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M,
                              device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)

    ver = await open_home(pg, base)
    check(f"[{tag}] 모바일 390×844 페이지 로드 — VERSION {ver}", ver == "v4.12.19")
    res = await pg.evaluate(OV_JS)
    verify_ov_card(res, f"{tag}·모바일 390")
    await dismiss_transient(pg)
    await scroll_to(pg, "#hOvWrap")
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41219-{'live' if is_live else 'local'}-home-mob.png"))

    await check_sheet_and_help(pg, f"{tag}·모바일 390")

    # ? 도움말 닫힌 뒤 카드 영역 복귀 + 매매동향 선차트·캡처
    await dismiss_transient(pg)
    await trend_and_capture(pg, f"{tag}·모바일 390", is_live)

    # 상태 라벨 폴백 — 실시간 수신 실패/대기/수동일 때만 상태 표시 (로컬만)
    if not is_live:
        try:
            stt = await pg.evaluate("""() => {
              const save = { ws: okxWsHealthy, at: OV.at, busy: OV.busy, items: OV.items.slice(), refresh: state.settings.refresh };
              const rd = () => { const el = document.querySelector('#hOvWrap .ov-live-badge'); return el ? { cls: el.className, txt: el.innerText.replace(/\\s+/g,' ').trim() } : null; };
              try { ovSetOpen(true); } catch (_) {}
              okxWsHealthy = () => false;
              OV.at = 0; OV.busy = false; ovPaintLive();
              const stale = rd();
              OV.busy = true; ovPaintLive();
              const wait = rd();
              OV.busy = false; OV.items = []; ovPaintLive();
              const off = rd();
              OV.items = save.items; OV.at = save.at; OV.busy = save.busy; okxWsHealthy = save.ws;
              state.settings.refresh = 0; ovPaintLive();
              const manual = rd();
              state.settings.refresh = save.refresh; ovPaintLive();
              const live = rd();
              return { stale, wait, off, manual, live };
            }""")
            ok = (stt.get("stale") or {}).get("cls", "").split().count("stale") > 0 if isinstance((stt.get("stale") or {}).get("cls"), list) else ("stale" in ((stt.get("stale") or {}).get("cls") or ""))
            check("[local·상태] 수신 실패·대기·수동일 때만 상태 라벨 — 지연 수신 / 연결 중 / 연결 대기 / 수동 갱신 → 복귀 시 24H LIVE",
                  "stale" in ((stt.get("stale") or {}).get("cls") or "") and (stt.get("stale") or {}).get("txt") == "지연 수신"
                  and "wait" in ((stt.get("wait") or {}).get("cls") or "") and (stt.get("wait") or {}).get("txt") == "연결 중"
                  and "off" in ((stt.get("off") or {}).get("cls") or "") and (stt.get("off") or {}).get("txt") == "연결 대기"
                  and "manual" in ((stt.get("manual") or {}).get("cls") or "") and (stt.get("manual") or {}).get("txt") == "수동 갱신"
                  and "live" in ((stt.get("live") or {}).get("cls") or "") and (stt.get("live") or {}).get("txt") == "24H LIVE",
                  stt)
        except Exception as e:
            check("[local·상태] 상태 라벨 폴백", False, str(e))

    check(f"[{tag}] 모바일 JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad,
          {"errs": errs[:5], "bad": bad[:5]})

    # ── 4개국어(en·ja·zh) ──
    if not is_live:
        for lang in ("en", "ja", "zh"):
            lctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M,
                                       device_scale_factor=2, has_touch=True, is_mobile=True)
            lpg = await lctx.new_page()
            lerrs, lbad = [], []
            new_listeners(lpg, lerrs, lbad)
            await open_home(lpg, base, f"?lang={lang}", lang)
            lres = await lpg.evaluate(OV_JS)
            verify_ov_card(lres, f"{tag}·{lang}", lang)
            check(f"[{tag}·{lang}] JS 예외 0 · 4xx/5xx 0", not lerrs and not lbad, {"errs": lerrs[:3], "bad": lbad[:3]})
            await lctx.close()

    await ctx.close()
    await b.close()


async def pc_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}] PC 1280×800 페이지 로드 — VERSION {ver}", ver == "v4.12.19")
    res = await pg.evaluate(OV_JS)
    verify_ov_card(res, f"{tag}·PC 1280")
    await dismiss_transient(pg)
    await scroll_to(pg, "#hOvWrap")
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41219-{'live' if is_live else 'local'}-home-pc.png"))
    check(f"[{tag}] PC JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad, {"errs": errs[:5], "bad": bad[:5]})
    await ctx.close()
    await b.close()


async def about_check(b, base, tag, is_live):
    try:
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M,
                                  device_scale_factor=2, has_touch=True, is_mobile=True)
        pg = await ctx.new_page()
        await pg.goto(base + "about.html", wait_until="load")
        await pg.wait_for_timeout(800)
        txt = await pg.evaluate("() => document.body.textContent.replace(/\\s+/g, ' ')")
        old = [s for s in OLD if s in txt]
        check(f"[{tag}] about.html — 24시간 해외가 (크립토) · 부제 · 24H LIVE · FAQ · 옛 문구 0",
              "24시간 해외가 (크립토)" in txt and "평일·주말 24시간 돌아가는 해외 거래소 무기한 선물(OKX·Gate)" in txt
              and "24H LIVE" in txt and "24시간 해외가 (크립토)는 무엇인가요?" in txt and not old,
              {"old": old})
        await ctx.close()
    except Exception as e:
        check(f"[{tag}] about.html", False, str(e))


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    if not args.local and not args.live:
        args.local = True

    static_checks()
    if args.live:
        live_endpoint_checks()

    if args.local:
        httpd = serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            await mobile_runtime(p, base, "local", False)
            await pc_runtime(p, base, "local", False)
            b = await p.chromium.launch(headless=True)
            await about_check(b, f"http://127.0.0.1:{PORT}/", "local", False)
            await b.close()
        httpd.shutdown()

    if args.live:
        async with async_playwright() as p:
            await mobile_runtime(p, LIVE, "live", True)
            await pc_runtime(p, LIVE, "live", True)
            b = await p.chromium.launch(headless=True)
            await about_check(b, LIVE, "live", True)
            await b.close()

    print(f"\n===== v4.12.19 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41219-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""v4.12.21 검수 — 📊 실시간 투자자 매매동향 공유 카드(1080×다이내믹) 코스피 · 코스닥 · 코스피200 선물 3단 누적 선차트
  + 1단 코스피(09:00~15:30 · 미니 범례 1회) · 2단 코스닥(09:00~15:30) · 3단 코스피200 선물(08:45~15:45)
  + 각 차트 X축 등간격 + 끝점 ● = 끝 세로선 · Y축 라벨 왼쪽 기준선 L · 데이터 꽉 채움 · 단 사이 18 대칭 · 없는 차트는 '데이터 준비 중' 1줄
  + 캡처 직전 KOSPI·KOSDAQ·FUT 3개 시계열 확보(ensureTrendIntraAll · 메모리 재사용 / 없으면 Promise.all 보충)
  + 글씨체는 앱 기본 FONT(Pretendard 우선)로 원복(FONT_NUM 제거 · letterSpacing 0px 유지)
  + v4.12.20 유지: 거래대금 5컬럼 표 · 좌우 기준선 L~R · 상하 리듬 24/14/18 · 헤더/푸터 기준선 · 24H LIVE · 선차트 가드

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41221.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41221.py --live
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
import statistics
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
PORT = 8991
BASE_COMMIT = "faf22df"   # v4.12.20 라이브 기준 (v4.12.21 직전)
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

    # ── 버전 동기화 4.12.21 ──
    check("버전 4.12.21 — app·v480_widgets·v483_report·sw ml-v4.12.21·?v=4.12.21·manifest",
          "const VERSION = 'v4.12.21';" in app and "const VERSION = '4.12.21';" in wid
          and "var VERSION = '4.12.21';" in rep and "const VERSION = 'ml-v4.12.21';" in sw
          and 'app.js?v=4.12.21' in idx and '?v=4.12.20' not in idx and '?v=4.12.19' not in idx
          and '?v=4.12.21' in man and '?v=4.12.21' in wman
          and '4.12.20' not in man and '4.12.20' not in wman,
          {"app": "const VERSION = 'v4.12.21';" in app, "wid": "const VERSION = '4.12.21';" in wid,
           "rep": "var VERSION = '4.12.21';" in rep, "sw": "ml-v4.12.21" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.21 쿼리 · 이전 4.12.20 없음",
              "?v=4.12.21" in s and "?v=4.12.20" not in s and "?v=4.12.19" not in s)
    check("sw.js v4.12.21 주석 · 캐시 ml-v4.12.21 · SHELL 유지(seamless/talk/poster)",
          "* v4.12.21:" in sw and "캐시 ml-v4.12.21" in sw
          and all(f in sw for f in ("./assets/luna-seamless.mp4", "./assets/leo-seamless.mp4",
                                    "./assets/luna-talk.mp4", "./assets/leo-talk.mp4",
                                    "./assets/luna-poster.webp", "./assets/leo-poster.webp")))

    # ── 공지사항 ──
    check("공지사항 NOTICE_LATEST 4.12.21", "const NOTICE_LATEST = '4.12.21';" in wid)
    i21 = wid.find('{ ver: "v4.12.21"')
    i20 = wid.find('{ ver: "v4.12.20"')
    i19 = wid.find('{ ver: "v4.12.19"')
    blk = wid[i21:i20] if 0 <= i21 < i20 else ""
    blk20 = wid[i20:i19] if 0 <= i20 < i19 else ""
    mt = re.search(r't: \[(.*?)\], it: \[', blk, re.S)
    t_q = qcount(mt.group(1)) if mt else 0
    it_lines = [ln for ln in blk[blk.find("it: ["):].splitlines() if ln.strip().startswith('["')] if blk else []
    it_ok = len(it_lines) == 2 and all(qcount(ln) == 4 for ln in it_lines)
    check(f"[공지] v4.12.21 항목 최신 등록 — 제목 4개국어({t_q}개) · 본문 2줄 × 4개국어 {len(it_lines)}줄",
          bool(blk) and t_q == 4 and it_ok, {"t_q": t_q, "it": [qcount(x) for x in it_lines]})
    check("[공지] v4.12.21 문구 — 코스피·코스닥·코스피200 선물 3단 선차트 · 글씨체 기본 폰트 원복 · '데이터 준비 중'(4개국어) · v4.12.20 이력 유지",
          "3단" in blk and "3 stacked" in blk and "三段" in blk and "3段" in blk
          and "코스피200 선물" in blk and "KOSPI 200 futures" in blk and "KOSPI200期货" in blk and "コスピ200先物" in blk
          and "글씨체" in blk and "default font" in blk and "默认字体" in blk and "標準フォント" in blk
          and "데이터 준비 중" in blk and "Preparing data" in blk and "准备数据中" in blk and "データ準備中" in blk
          and "5컬럼 표" in blk20 and "five-column table" in blk20
          and 'ver: "v4.12.20"' in wid and 'ver: "v4.12.19"' in wid and 'ver: "v4.9.9a~k"' in wid)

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
    # ── 📷 매매동향 캡처 카드 (v4.12.21 · 3단 선차트 + 글씨체 원복 + 5컬럼 표·기준선·리듬 유지) ──
    check("[캡처] payload — 3단 charts(코스피·코스닥·코스피200 선물) · 거래대금(trTvPayload) · 날짜/배지 · bars",
          "function trTvPayload()" in app and "turnover: trTvPayload()," in app
          and "sel: key, selName: selName," in app and "date: (curD && curD.d) ? trMMDD(curD.d) : '', badge: badge," in app
          and "const charts = TR_MKTS.map(([k, nm]) => {" in app
          and "key: k, name: nm, fut: k === 'fut'," in app
          and "pts = fin ? trFinalIntra(k, rawI.pts, rowsFor) : rawI.pts;" in app
          and "charts: charts," in app
          and "chart: charts[key === 'fut' ? 2 : key === 'kosdaq' ? 1 : 0]," in app)
    check("[캡처] payload — 캡처 직전 KOSPI·KOSDAQ·FUT 3개 시계열 확보(ensureTrendIntraAll · 메모리 재사용 · 없으면 Promise.all 보충)",
          "async function ensureTrendIntraAll()" in app
          and "Promise.all(miss.map(([, , m]) =>" in app
          and "/kis/trend/market?market=${m}&days=14" in app
          and "if (kind === 'trend') { try { await ensureTrendIntraAll(); } catch (_) {} }" in app
          and "const m = ni ? trIntraApply(k, ni) : null;" in app)
    check("[캡처] payload — 5컬럼 표 라벨 4개국어(lblChg: homeT('등락') · unitTitle: homeT('거래대금 (단위: 조원)') · lblTot: homeT('통합'))",
          "lblChg: homeT('등락'), unitTitle: homeT('거래대금 (단위: 조원)')" in app
          and "lblKrx: 'KRX', lblNxt: 'NXT', lblTot: homeT('통합')," in app
          and "mode: both ? 'both' : kOk ? 'krx' : nOk ? 'nxt' : 'none'," in app
          and "krx: kOk ? trJo(k.v) : '', nxt: nOk ? trJo(nv) : '', tot: both ? trJo(k.v + nv) : ''," in app
          and "txt = `KRX ${trJo(k.v)} · NXT ${trJo(nv)} · ${homeT('통합')} ${trJo(k.v + nv)}`" in app)
    check("[i18n] 등락 → Chg/涨跌/騰落 · 거래대금 (단위: 조원) → Turnover (tn KRW)/成交额 (万亿)/売買代金 (兆)",
          "['등락', 'Chg', '涨跌', '騰落']" in read("i18n-data.js")
          and "['통합', 'Total', '合计', '合計']" in read("i18n-data.js")
          and "['거래대금 (단위: 조원)', 'Turnover (tn KRW)', '成交额 (万亿)', '売買代金 (兆)']" in read("i18n-data.js"))
    check("[캡처] v480_widgets — 전용 miniTrendCard 3단 선차트(CH_DEFS 3시장 · CH_H 110 · CHG 18 · 미니 범례 1회 · '데이터 준비 중')",
          "function miniTrendCard(d)" in wid and "if (kind === 'trend') return miniTrendCard(d);" in wid
          and "const CH_DEFS = [['kospi', '코스피', false], ['kosdaq', '코스닥', false], ['fut', '코스피200 선물', true]];" in wid
          and "const CH_H = 110, CHG = 18, CH_TITLE_GAP = 8, CH_NODATA_H = 24;" in wid
          and "const withLeg = i === 0;" in wid
          and "g.fillText('데이터 준비 중', L, s.top + 12);" in wid
          and "charts.forEach((c) => lines.push(c.name + ' · 오늘 시간대별 누적 순매수 '" in wid
          and "🤝 거래대금" not in wid
          and "'거래대금 (KRX · NXT · 통합)'" not in wid
          and "→" not in wid[wid.find("function miniTrendCard(d)"):wid.find("function miniCardCanvas(kind, d)")]
          and "const title0 = (tv[0] && tv[0].unitTitle) || '거래대금 (단위: 조원)';" in wid
          and "const heads = [chg0, (tv[0] && tv[0].lblKrx) || 'KRX', (tv[0] && tv[0].lblNxt) || 'NXT', tot0];" in wid
          and "g.fillText(f1.text, anchors[1], ry);" in wid and "g.fillText(f2.text, anchors[2], ry);" in wid and "g.fillText(f3.text, anchors[3], ry);" in wid
          and "g.fillStyle = k3 ? '#f1c45a' : '#6f6148';" in wid
          and "function miniTrendChart(g, x, y, w, h, pts, opt)" in wid
          and "miniTrendBars" not in wid
          and "sub = '(억원)' + (meta.length ? ' · ' + meta.join(' · ') : '');" in wid)
    check("[캡처] 기준선·리듬 상수 — L=PAD/R=W-PAD · SEC 24 · DIVP 14(위/아래) · BOXPX 24 · BOXPY 18 · 등간격 5컬럼(colW=(inner-2*24)/5) · 차트 단 사이 18",
          "const W = 432, PAD = 22, L = PAD, R = W - PAD, inner = R - L;" in wid
          and "const SEC = 24, DIVP = 14, BOXPX = 24, BOXPY = 18, GAP_IN = 5, ROW_GAP = 5;" in wid
          and "const rowBlockH = DIVP + (na + nd) + GAP_IN + (la + ld) + GAP_IN + (va + vd) + DIVP;" in wid
          and "const firstD = yCur + DIVP;" in wid
          and "const boxTop = rowsBot - DIVP + SEC;" in wid
          and "const colW = (inner - BOXPX * 2) / 5;" in wid
          and "const anchors = [x0 + colW * 2, x0 + colW * 3, x0 + colW * 4, x0 + colW * 5];" in wid
          and "capRound(g, L + 0.5, boxTop + 0.5, inner - 1, boxH - 1, 10);" in wid
          and "let chCur = boxBot + SEC;" in wid
          and "chCur = cBot + CHG;" in wid
          and "const footLine = noteBot + DIVP;" in wid
          and "const footBase = footLine + DIVP + Math.max(13, fuI.a);" in wid
          and "const H = Math.round(footBot + 25);" in wid)
    check("[캡처] 글씨체 원복 — 앱 기본 FONT(Pretendard 우선) 그대로 · FONT_NUM 제거 · letterSpacing 0px · fontKerning normal",
          "const FONT = '\"Pretendard\", \"Pretendard Variable\", -apple-system, BlinkMacSystemFont, \"Apple SD Gothic Neo\", \"Noto Sans KR\", \"Segoe UI\", sans-serif';" in wid
          and "FONT_NUM" not in wid
          and "const FF = FONT;" in wid and "const fnt = (w, s) => w + ' ' + s + 'px ' + FF;" in wid
          and "g.letterSpacing = '0px'; g.fontKerning = 'normal';" in wid
          and "g.font = '700 8.5px ' + FONT;" in wid and "g.font = '700 8px ' + FONT;" in wid)
    check("[캡처] 선차트 — Y축 라벨 L 고정(왼쪽 정렬) · padR 0(R 끝) · 15:30/15:45 세로선=끝점 ● x 일치 · X축 눈금 x 오프셋",
          "const yy = y + Math.round(yOf(v)) + 0.5;" in wid
          and "const tx = x + xOf(m);" in wid
          and "const padL = Math.ceil(labW) + 6, padR = 0;" in wid
          and "g.fillText(yLabs[vi], x, yy + 3);" in wid
          and "const minM = fut ? 8 * 60 + 45 : 9 * 60, maxM = fut ? 15 * 60 + 45 : 15 * 60 + 30;" in wid
          and "[[540, '09:00', 'left'], [660, '11:00', 'center'], [780, '13:00', 'center'], [930, '15:30', 'right']]" in wid
          and "[[525, '08:45', 'left'], [660, '11:00', 'center'], [780, '13:00', 'center'], [945, '15:45', 'right']]" in wid)
    check("[캡처] 시장 3행 — L 시장명 · 3열 cx = L + j·inner/3 left 고정 · 구분선 L~R · 우측 날짜 없음",
          "const col3 = [L, L + inner / 3, L + inner * 2 / 3];" in wid
          and "g.beginPath(); g.moveTo(L, D); g.lineTo(R, D); g.stroke();" in wid
          and "g.fillText(String(mr.date" not in wid
          and "const cx = col3[j];" in wid
          and "g.fillText(nm.text, L, nameBase);" in wid)

    # ── 워커 v1.9.26 무변경 ──
    check("[워커] 무변경 — /health v1.9.26 · site 4.12.19 유지 · feats kis/trend/market·nxt/market · worker/index.js diff 0",
          "v: '1.9.26'" in worker and "site: '4.12.19'" in worker and "'kis/trend/market', 'nxt/market']" in worker
          and "site: '4.12.21'" not in worker and git_unchanged(["worker/index.js"]) is True)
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
    check("[유지] v4.12.20(faf22df) 대비 SEO 자산·v480_widgets.css·v483_report.css diff 0",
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
        check("[라이브] /health — v1.9.26 · site 4.12.19 (워커 무변경) · feats kis/trend/market·nxt/market",
              h.get("v") == "1.9.26" and h.get("site") == "4.12.19"
              and "kis/trend/market" in (h.get("feats") or []) and "nxt/market" in (h.get("feats") or []),
              {k: h.get(k) for k in ("v", "site", "t")})
    except Exception as e:
        check("[라이브] /health", False, str(e))
    for mk in ("KOSPI", "KOSDAQ", "FUT"):
        try:
            d = http_json(f"{WORKER}/kis/trend/market?market={mk}&days=14")
            it = d.get("intraday") or {}
            pts = it.get("pts") or []
            hms = [str(p.get("hm") or p.get("t") or "").replace(":", "") for p in pts]
            end_hm = "1545" if mk == "FUT" else "1530"
            check(f"[라이브] /kis/trend/market?market={mk} — 스냅샷 {len(pts)}점 · {'08:45~15:45' if mk == 'FUT' else '09:00~15:30'} 전체 · 정렬 · 마감점 {end_hm}",
                  d.get("ok") is True and len(pts) >= 10 and hms == sorted(hms)
                  and hms[0] <= "0930" and hms[-1] == end_hm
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
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.21'", timeout=45000)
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
    ok &= check(f"[{tag}] 해외가 카드 노출 — VERSION v4.12.21 · 제목 '{TITLE[lang]}' · 🌐 아이콘",
                res.get("exists") and res.get("version") == "v4.12.21" and res.get("title") == TITLE[lang]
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
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.21'", timeout=45000)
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
    await shot(pg, os.path.join(OUT, f"v41221-{'live' if is_live else 'local'}-trend-line.png"))

    # ── 📷 매매동향 캡처(공유 카드) — v4.12.21 3단 선차트(코스피·코스닥·코스피200 선물) + 5컬럼 표·기준선·리듬 실측 ──
    try:
        # 캡처 직전 3개 시계열 확보(ensureTrendIntraAll) 동작 검증 — 로컬만
        if not is_live:
            try:
                ens = await pg.evaluate("""async () => {
                  try {
                    const cnt = () => performance.getEntriesByType('resource').filter(r => /\\/kis\\/trend\\/market\\?market=/.test(r.name)).length;
                    const before = cnt();
                    const ok1 = await ensureTrendIntraAll();
                    const after1 = cnt();
                    delete MKT_TREND.intra.kosdaq; delete MKT_TREND.intra.fut;
                    const t0 = performance.now();
                    const ok2 = await ensureTrendIntraAll();
                    const ms = Math.round(performance.now() - t0);
                    const after2 = cnt();
                    const urls = performance.getEntriesByType('resource').filter(r => /\\/kis\\/trend\\/market\\?market=/.test(r.name)).slice(-2).map(r => r.name.split('market=')[1].slice(0, 6));
                    return { ok1: ok1, ok2: ok2, before: before, after1: after1, after2: after2, ms: ms, urls: urls,
                      kosdaq: ((MKT_TREND.intra.kosdaq || {}).pts || []).length, fut: ((MKT_TREND.intra.fut || {}).pts || []).length };
                  } catch (e) { return { err: String(e && e.stack || e) }; }
                }""")
                check("[local·보충] ensureTrendIntraAll — 3개 다 있으면 추가 호출 0 · 코스닥·선물 비우면 Promise.all 2건 재요청으로 복원",
                      bool(ens.get("ok1")) and bool(ens.get("ok2")) and ens.get("before") == ens.get("after1")
                      and ens.get("after2") == ens.get("after1") + 2
                      and (ens.get("kosdaq") or 0) >= 10 and (ens.get("fut") or 0) >= 10 and (ens.get("ms") or 99999) < 6000,
                      ens)
            except Exception as e:
                check("[local·보충] ensureTrendIntraAll", False, str(e))

        cap = await pg.evaluate("""() => {
          try {
            const pl = miniCapPayload('trend');
            if (!pl) return { err: 'no payload' };
            const out = window.__ML_MINI_CAP && window.__ML_MINI_CAP.canvas ? window.__ML_MINI_CAP.canvas('trend', pl) : null;
            if (!out) return { err: 'no canvas' };
            const scr = [...document.querySelectorAll('#hTurnover .trt-row')].map(r => r.innerText.replace(/\\s+/g, ' ').trim());
            const chs = (pl.charts || []).map(c => ({ key: c.key, name: c.name, fut: !!c.fut, n: (c.pts || []).length,
              first: c.pts && c.pts.length ? c.pts[0].hm : null,
              last: c.pts && c.pts.length ? c.pts[c.pts.length - 1].hm : null,
              lastP: c.pts && c.pts.length ? c.pts[c.pts.length - 1].p : null,
              lastF: c.pts && c.pts.length ? c.pts[c.pts.length - 1].f : null,
              lastO: c.pts && c.pts.length ? c.pts[c.pts.length - 1].o : null }));
            return { w: out.cv.width, h: out.cv.height, url: out.cv.toDataURL('image/png'), name: out.name, text: out.text,
              pl: { sel: pl.sel, selName: pl.selName, date: pl.date, badge: pl.badge, charts: chs,
                    tv: pl.turnover, screenTv: scr } };
          } catch (e) { return { err: String(e && e.stack || e) }; }
        }""")
        if not cap.get("url"):
            check(f"[{tag}] 📷 매매동향 캡처 카드 생성", False, cap)
            return
        png = base64.b64decode(cap["url"].split(",")[1])
        sfx = "live" if is_live else "local"
        fn = os.path.join(OUT, f"v41221-{sfx}-trend-share-3charts.png")
        with open(fn, "wb") as f:
            f.write(png)
        pl = cap.get("pl") or {}
        tv = pl.get("tv") or []
        chs = pl.get("charts") or []
        screen = " ".join(pl.get("screenTv") or [])
        nums_ok = True
        for r in tv:
            for tok in re.findall(r"[\d.]+(?:조|tn|万亿|兆)", r.get("txt", "")):
                if tok not in screen:
                    nums_ok = False
        check(f"[{tag}] 📷 캡처 payload — 거래대금 2줄(화면 #hTurnover 와 같은 숫자) · 5컬럼 표 라벨(등락·KRX·NXT·통합·단위)",
              len(tv) == 2 and nums_ok
              and all(r.get("lblChg") == "등락" and r.get("lblTot") == "통합" and r.get("lblKrx") == "KRX" and r.get("lblNxt") == "NXT" for r in tv)
              and all(r.get("unitTitle") == "거래대금 (단위: 조원)" for r in tv)
              and all(r.get("mode") == "both" and r.get("krx") and r.get("nxt") and r.get("tot") for r in tv),
              {"tv": [r.get("txt") for r in tv], "screen": screen[:160]})
        keys = [c.get("key") for c in chs]
        names = [c.get("name") for c in chs]
        ok_c0 = len(chs) == 3 and keys == ["kospi", "kosdaq", "fut"] and names == ["코스피", "코스닥", "코스피200 선물"] \
            and [bool(c.get("fut")) for c in chs] == [False, False, True]
        ok_c1 = len(chs) == 3 and (chs[0].get("n") or 0) >= 10 and (chs[0].get("first") or "9999") <= "0930" and chs[0].get("last") == "1530" \
            and (chs[1].get("n") or 0) >= 10 and (chs[1].get("first") or "9999") <= "0930" and chs[1].get("last") == "1530" \
            and (chs[2].get("n") or 0) >= 10 and (chs[2].get("first") or "9999") <= "0930" and chs[2].get("last") == "1545"
        check(f"[{tag}] 📷 캡처 payload — 3단 charts 코스피·코스닥·코스피200 선물 · 각 구간 수·첫/끝 시각(09:00~15:30 · 08:45~15:45) · fut 플래그",
              ok_c0 and ok_c1,
              {"charts": [{k: c.get(k) for k in ("key", "name", "fut", "n", "first", "last")} for c in chs]})
        check(f"[{tag}] 📷 캡처 payload — 부제 날짜/배지 · 시각 중복 없음 · 날짜 '{pl.get('date')}' · 배지 '{pl.get('badge')}'",
              bool(pl.get("date")) and bool(pl.get("badge"))
              and "KST" not in (pl.get("date") + pl.get("badge")) and ":" not in (pl.get("date") + pl.get("badge")),
              {"date": pl.get("date"), "badge": pl.get("badge")})
        check(f"[{tag}] 📷 캡처 공유 문구(text) — 3단 시장별 '오늘 시간대별 누적 순매수' 줄 포함",
              all((c.get("name", "") + " · 오늘 시간대별 누적 순매수") in (cap.get("text") or "") for c in chs),
              (cap.get("text") or "")[-260:])

        im = Image.open(io.BytesIO(png)).convert("RGB")
        W, H = im.size
        px = im.load()
        check(f"[{tag}] 📷 공유 카드 크기 — {W}×{H}px (1080 고정 · 다이내믹 높이 2350~2700)", W == 1080 and 2350 <= H <= 2700, {"w": W, "h": H})

        # ── 실측 도우미 ──
        def med_row(y, x0=90, x1=1000):
            return statistics.median([sum(px[x, y]) for x in range(x0, x1, 4)])

        def hlines(y0, y1, delta=8):
            rows = [(y, med_row(y)) for y in range(y0, y1)]
            hits = []
            for i in range(4, len(rows) - 4):
                y, m = rows[i]
                base = statistics.median([rows[i - 4][1], rows[i + 4][1], rows[i - 3][1], rows[i + 3][1]])
                if m - base >= delta:
                    hits.append((y, m - base))
            gs = []
            for y, d in hits:
                if gs and y - gs[-1][-1][0] <= 2:
                    gs[-1].append((y, d))
                else:
                    gs.append([(y, d)])
            return [(g[0][0], g[-1][0], max(t[1] for t in g)) for g in gs]

        def row_ink(y, x0=50, x1=1030, thr=95, frac=0.004):
            c = 0
            for x in range(x0, x1, 2):
                if max(px[x, y]) > thr:
                    c += 1
            return c >= max(2, int((x1 - x0) / 2 * frac))

        def bands(y0, y1):
            out, cur = [], []
            for y in range(y0, y1):
                if row_ink(y):
                    cur.append(y)
                else:
                    if cur:
                        out.append((cur[0], cur[-1]))
                        cur = []
            if cur:
                out.append((cur[0], cur[-1]))
            return [b for b in out if b[1] - b[0] >= 1]

        def ink_cols(y0, y1, x0=45, x1=1035, thr=95):
            return [x for x in range(x0, x1) if any(max(px[x, y]) > thr for y in range(y0, y1 + 1))]

        def clusters(xs, gap=12):
            cs = []
            for x in xs:
                if cs and x - cs[-1][-1] <= gap:
                    cs[-1].append(x)
                else:
                    cs.append([x])
            return [(c[0], c[-1]) for c in cs]

        def line_full_left(l, x0=88, x1=130):
            """L~R 기준선을 꽉 채우는 선(거래대금 박스 테두리 등)인지 — 차트 0선은 왼쪽(90~130px)이 비어 있다"""
            return max(max(px[x, y]) for x in range(x0, x1) for y in range(l[0], l[1] + 1)) >= 50

        all_lines = hlines(60, H - 40)
        box_cands = [l for l in all_lines if int(H * 0.30) < (l[0] + l[1]) / 2 < int(H * 0.72) and l[2] >= 100 and line_full_left(l)]
        div_cands = []
        if box_cands:
            div_cands = [l for l in all_lines if 80 < (l[0] + l[1]) / 2 < box_cands[0][0] - 20 and 45 <= l[2] < 100]
        if len(box_cands) != 2 or len(div_cands) != 3:
            check(f"[{tag}] 📷 카드 구조선 검출 — 구분선 3개 · 거래대금 박스 상/하단", False,
                  {"box": box_cands, "div": div_cands, "all": all_lines[:24]})
            return
        box_top, box_bot = box_cands[0], box_cands[1]
        D = div_cands
        bx_top, bx_bot = (box_top[0] + box_top[1]) / 2.0, (box_bot[0] + box_bot[1]) / 2.0
        midy = int(round((bx_top + bx_bot) / 2))
        box_lx = max(range(40, 95), key=lambda x: max(px[x, midy]))
        box_rx = max(range(1000, 1050), key=lambda x: max(px[x, midy]))
        check(f"[{tag}] 📷 거래대금 박스 외곽선 = 좌우 기준선 L~R {(box_lx / 2.5):.1f}~{(box_rx / 2.5):.1f} CSS (기대 22.0~410.0 · 여유 ±1)",
              abs(box_lx - 55.5) <= 4 and abs(box_rx - 1024.5) <= 4, {"boxLx": box_lx, "boxRx": box_rx})

        # ── 시장 3행 — 구분선 위/아래 14px 대칭 · 3열 L~R 3등분 ──
        head_bands = bands(45, D[0][0] - 2)
        sub_b = head_bands[-1] if head_bands else None
        row_bands, gaps_up, gaps_dn, inner1, inner2 = [], [], [], [], []
        for i in range(3):
            y_end = (D[i + 1][0] - 2) if i < 2 else (box_top[0] - 2)
            rb = bands(D[i][1] + 2, y_end)
            row_bands.append(rb)
            if len(rb) == 3:
                gaps_up.append(rb[0][0] - D[i][1])
                gaps_dn.append(((D[i + 1][0] if i < 2 else box_top[0]) - rb[2][1]))
                inner1.append(rb[1][0] - rb[0][1])
                inner2.append(rb[2][0] - rb[1][1])
        ok_rows = all(len(rb) == 3 for rb in row_bands)
        g14 = 14 * 2.5
        ok_sym = ok_rows and len(gaps_up) == 3 and len(gaps_dn) == 3 \
            and all(abs(a - g14) <= 4 and abs(b - g14) <= 4 and abs(a - b) <= 3 for a, b in zip(gaps_up[:2], gaps_dn[:2])) \
            and abs(gaps_up[2] - g14) <= 4 and abs(gaps_dn[2] - 24 * 2.5) <= 5
        check(f"[{tag}] 📷 시장 3행 구분선 위/아래 14 대칭 — 구분선 위 {[round(g / 2.5, 1) for g in gaps_up[:2]]} · 아래 {[round(g / 2.5, 1) for g in gaps_dn[:2]]} CSS · 3행→박스 {round(gaps_dn[2] / 2.5, 1)} CSS(섹션 24)",
              ok_sym, {"up": gaps_up, "down": gaps_dn, "innerNameLab": inner1, "innerLabVal": inner2})
        if sub_b:
            gsub = (D[0][0] - sub_b[1]) / 2.5
            check(f"[{tag}] 📷 부제 → 첫 구분선 14px — {gsub:.1f} CSS (≤14.0±1.6 · ink 경계 기준)", abs(gsub - 14) <= 1.8, {"gapCss": round(gsub, 2)})
        ok_inner = ok_rows and max(inner1) - min(inner1) <= 3 and max(inner2) - min(inner2) <= 3
        check(f"[{tag}] 📷 시장 3행 내부 리듬 일정 — 시장명↔라벨 {[round(x / 2.5, 1) for x in inner1]} · 라벨↔수치 {[round(x / 2.5, 1) for x in inner2]} CSS",
              ok_inner, {"nameLab": inner1, "labVal": inner2})

        if ok_rows:
            n_left = [clusters(ink_cols(rb[0][0], rb[0][1]))[0][0] for rb in row_bands]
            lab_c = [clusters(ink_cols(rb[1][0], rb[1][1])) for rb in row_bands]
            val_c = [clusters(ink_cols(rb[2][0], rb[2][1])) for rb in row_bands]
            exp3 = [55.0, 378.3, 701.7]
            lab_ok = all(len(c) == 3 for c in lab_c) and all(
                abs(c[j][0] - exp3[j]) <= 6 for c in lab_c for j in range(3))
            val_ok = all(len(c) == 3 for c in val_c) and all(
                abs(c[j][0] - exp3[j]) <= 8 for c in val_c for j in range(3))
            same_ok = all(len(lab_c[i]) == 3 and len(val_c[i]) == 3 and
                          all(abs(lab_c[i][j][0] - val_c[i][j][0]) <= 5 for j in range(3)) for i in range(3))
            check(f"[{tag}] 📷 시장 3행 3열 L~R 3등분 고정 — 시장명 x {[round(x / 2.5, 1) for x in n_left]} CSS · 라벨 x {[[round(c[j][0] / 2.5, 1) for j in range(len(c))] for c in lab_c]} · 수치 x {[[round(c[j][0] / 2.5, 1) for j in range(len(c))] for c in val_c]} (기대 22.0 / 151.3 / 280.7)",
                  all(abs(x - 55) <= 5 for x in n_left) and lab_ok and val_ok and same_ok,
                  {"nameX": n_left, "exp": exp3})

        # ── 거래대금 5컬럼 표 — 박스 내부 18/24 대칭 · 등간격 컬럼 · 헤더↔숫자 우측 끝 일치 ──
        bxb = bands(box_top[1] + 2, box_bot[0] - 2)
        check(f"[{tag}] 📷 거래대금 박스 내부 4줄 검출 — 타이틀·헤더·코스피·코스닥", len(bxb) == 4, {"bands": bxb})
        if len(bxb) == 4:
            pad_t = (bxb[0][0] - box_top[1]) / 2.5
            pad_b = (box_bot[0] - bxb[-1][1]) / 2.5
            check(f"[{tag}] 📷 거래대금 박스 내부 상하 대칭 — 위 {pad_t:.1f} · 아래 {pad_b:.1f} CSS (기대 18.0 · top=bottom)",
                  abs(pad_t - 18) <= 1.6 and abs(pad_b - 18) <= 1.6 and abs(pad_t - pad_b) <= 1.2,
                  {"topCss": round(pad_t, 2), "botCss": round(pad_b, 2)})
            hc = clusters(ink_cols(bxb[1][0], bxb[1][1]))
            r1c = clusters(ink_cols(bxb[2][0], bxb[2][1]))
            r2c = clusters(ink_cols(bxb[3][0], bxb[3][1]))
            title_c = clusters(ink_cols(bxb[0][0], bxb[0][1]))
            ok_cnt = len(hc) == 4 and len(r1c) == 5 and len(r2c) == 5
            if ok_cnt:
                hr = [c[1] for c in hc]
                r1r = [c[1] for c in r1c[1:]]
                r2r = [c[1] for c in r2c[1:]]
                d1 = [abs(a - b) for a, b in zip(hr, r1r)]
                d2 = [abs(a - b) for a, b in zip(hr, r2r)]
                sp = [hr[1] - hr[0], hr[2] - hr[1], hr[3] - hr[2]]
                exp_anchor = [455.0, 625.0, 795.0, 965.0]
                pos_ok = all(abs(hr[k] - exp_anchor[k]) <= 6 for k in range(4))
                check(f"[{tag}] 📷 5컬럼 표 헤더↔숫자 우측 끝 칼일치 — 헤더 {[round(v / 2.5, 1) for v in hr]} · 코스피 {[round(v / 2.5, 1) for v in r1r]} · 코스닥 {[round(v / 2.5, 1) for v in r2r]} CSS (최대 차이 {max(d1 + d2) / 2.5:.1f} CSS · 같은 우측 앵커 + 글꼴 잉크 가장자리 여유 ≤2.4)",
                      max(d1 + d2) <= 6 and pos_ok, {"hr": hr, "r1": r1r, "r2": r2r, "diff": d1 + d2})
                spn = [r1r[1] - r1r[0], r1r[2] - r1r[1], r1r[3] - r1r[2]]
                check(f"[{tag}] 📷 5컬럼 등간격 — 숫자 우측 끝 간격 {[round(v / 2.5, 1) for v in spn]} CSS (기대 68.0 · 편차 ≤1.6)",
                      max(spn) - min(spn) <= 4 and all(abs(v - 170) <= 6 for v in spn), {"spacing": spn, "headerSpacing": sp})
                tl = title_c[0][0] if title_c else 0
                pad_l = (tl - box_lx) / 2.5
                pad_r = (box_rx - hr[3]) / 2.5
                check(f"[{tag}] 📷 박스 내부 좌우 패딩 24px 대칭 — 왼쪽 {pad_l:.1f} · 오른쪽 {pad_r:.1f} CSS (타이틀 x {tl / 2.5:.1f} · 첫 열 x {r1c[0][0] / 2.5:.1f} · 마지막 열 우측 {hr[3] / 2.5:.1f})",
                      abs(pad_l - 24) <= 1.6 and abs(pad_r - 24) <= 1.6 and abs(pad_l - pad_r) <= 1.2
                      and abs(r1c[0][0] - tl) <= 4,
                      {"padL": round(pad_l, 2), "padR": round(pad_r, 2), "titleX": tl, "col0X": r1c[0][0]})
            else:
                check(f"[{tag}] 📷 5컬럼 표 열 분리 — 헤더 {len(hc)}열 · 코스피 {len(r1c)}열 · 코스닥 {len(r2c)}열 (기대 4 / 5 / 5)",
                      False, {"hc": hc, "r1c": r1c, "r2c": r2c})
            # 섹션 간 24 — 시장 3행 → 박스 · 박스 → 선차트 타이틀
            if ok_rows:
                gap_rb = (box_top[0] - row_bands[2][2][1]) / 2.5
                check(f"[{tag}] 📷 섹션 간 24px — 마지막 시장 행 → 거래대금 박스 {gap_rb:.1f} CSS (24.0±2)",
                      abs(gap_rb - 24) <= 2.2, {"gapCss": round(gap_rb, 2)})

        # ── 3단 선차트 — 0선 3개 검출 · 각 단 X축 등간격 + 끝점 ● = 세로선 · Y축 라벨 L · 데이터 꽉 채움 ──
        def is_col(c):
            return (c[0] > 200 and c[1] > 150 and c[2] < 120) or (c[0] > 200 and c[1] < 130 and c[2] < 130) or (c[2] > 200 and c[1] > 150 and c[0] < 120)

        def is_grayline(c):
            return 30 < max(c) < 125 and max(c) - min(c) < 30

        zraw = []
        for y in range(box_bot[1] + 30, H - 120):
            if sum(1 for x in range(100, 1035) if is_grayline(px[x, y])) >= 600:
                zraw.append(y)
        zgs = []
        for y in zraw:
            if zgs and y - zgs[-1][-1] <= 2:
                zgs[-1].append(y)
            else:
                zgs.append([y])
        zlines = [((g[0] + g[-1]) / 2.0, g[0], g[-1]) for g in zgs]
        check(f"[{tag}] 📷 3단 선차트 0선 검출 — {len(zlines)}개 · y {[round(z[0], 1) for z in zlines]} (기대 3 · 코스피 · 코스닥 · 코스피200 선물)",
              len(zlines) == 3, {"z": zlines})

        chnames = ["코스피", "코스닥", "코스피200 선물"]
        if len(zlines) != 3:
            return
        exp_deltas = [[120, 120, 150], [120, 120, 150], [135, 120, 165]]
        for ci, (zm, zt, zb) in enumerate(zlines):
            pt, pb = int(zm) - 100, int(zm) + 100
            colsc = []
            for x in range(100, 1035):
                cnt = sum(1 for y in range(pt, pb) if is_grayline(px[x, y]))
                colsc.append((x, cnt))
            tcl, cur = [], []
            for x, c in colsc:
                if c >= (pb - pt) * 0.8:
                    cur.append(x)
                else:
                    if cur:
                        tcl.append(sum(cur) / len(cur))
                        cur = []
            if cur:
                tcl.append(sum(cur) / len(cur))
            ticks = [round(t, 1) for t in tcl]
            ok_t = len(ticks) == 4
            ppm = [0.0, 0.0, 0.0]
            if ok_t:
                ds = exp_deltas[ci]
                ppm = [(ticks[1] - ticks[0]) / ds[0], (ticks[2] - ticks[1]) / ds[1], (ticks[3] - ticks[2]) / ds[2]]
                ok_t = (max(ppm) - min(ppm)) <= 0.035 and abs(ticks[3] - 1025) <= 4
            pcz = [(x, y) for y in range(int(zm) - 110, int(zm) + 145) for x in range(60, 1036) if is_col(px[x, y])]
            xs = [x for x, y in pcz]
            minx, maxx = (min(xs), max(xs)) if xs else (-1, -1)
            dotc = maxx - 5.5
            midx = (ticks[0] + ticks[3]) / 2 if len(ticks) == 4 else 0
            leftN = sum(1 for x in xs if x < midx)
            rightN = sum(1 for x in xs if x >= midx)
            ok_col = bool(xs) and len(ticks) == 4 and abs(dotc - ticks[3]) <= 2.5 and maxx <= 1035 and leftN > 30 and rightN > 30
            ok_fill = len(ticks) == 4 and (ticks[0] - 8) <= minx <= (ticks[0] + 70)
            yl = [x for y in range(int(zm) - 135, int(zm) - 85) for x in range(45, 200) if max(px[x, y]) > 70]
            yl_l = min(yl) / 2.5 if yl else 0
            nm = chnames[ci]
            check(f"[{tag}] 📷 {ci + 1}단 {nm} X축 칼정렬 — 눈금 4개 {ticks} 등간격(px/분 편차 {round(max(ppm) - min(ppm), 3)}) · 끝점 ● 중심 {dotc:.1f} vs 끝눈금 {ticks[3] if len(ticks) == 4 else '?'} · 우측 끝 1025 · 삐져나감 0",
                  ok_t and ok_col,
                  {"ticks": ticks, "ppm": [round(v, 3) for v in ppm], "maxColX": maxx, "dotCenter": round(dotc, 1), "left": leftN, "right": rightN})
            check(f"[{tag}] 📷 {ci + 1}단 {nm} 데이터 꽉 채움 — 첫 선 x {minx} (첫 눈금 {ticks[0] if len(ticks) == 4 else '?'}) · 왼쪽 {leftN}px / 오른쪽 {rightN}px · Y축 라벨 왼쪽 기준선 L {yl_l:.1f} CSS (22.0±2)",
                  ok_fill and bool(yl) and abs(yl_l - 22) <= 2,
                  {"minColX": minx, "tick0": ticks[0] if len(ticks) == 4 else None, "ylLeft": round(yl_l, 1), "left": leftN, "right": rightN})

        # ── 3단 타이틀 — 1단만 범례 R · 2·3단은 타이틀만 · 단 사이 리듬 동일 ──
        t1 = bands(box_bot[1] + 2, box_bot[1] + 160)
        t2 = bands(int(zlines[0][0]) + 150, int(zlines[0][0]) + 240)
        t3 = bands(int(zlines[1][0]) + 150, int(zlines[1][0]) + 240)
        if t1 and t2 and t3:
            ctb = t1[0]
            ct_x = ink_cols(ctb[0], ctb[1])
            ct_l, ct_r = ct_x[0] / 2.5, ct_x[-1] / 2.5
            gap_box_ch = (ctb[0] - box_bot[1]) / 2.5
            check(f"[{tag}] 📷 1단 코스피 타이틀 L↔미니 범례 R · 박스→타이틀 24px — 타이틀 {ct_l:.1f} · 범례 끝 {ct_r:.1f} · 간격 {gap_box_ch:.1f} CSS (기대 22.0 / 410.0 / 24.0)",
                  abs(ct_l - 22) <= 2 and abs(ct_r - 410) <= 1.6 and abs(gap_box_ch - 24) <= 2.2,
                  {"left": round(ct_l, 1), "right": round(ct_r, 1), "gap": round(gap_box_ch, 1)})
            for ci, tb in ((1, t2[0]), (2, t3[0])):
                xs = ink_cols(tb[0], tb[1])
                nm = chnames[ci]
                check(f"[{tag}] 📷 {ci + 1}단 {nm} 타이틀 — 왼쪽 기준선 L {xs[0] / 2.5:.1f} CSS · 범례 없음(오른쪽 끝 {xs[-1] / 2.5:.1f} ≤ 300)",
                      abs(xs[0] / 2.5 - 22) <= 2 and 120 <= xs[-1] / 2.5 <= 300,
                      {"left": round(xs[0] / 2.5, 1), "right": round(xs[-1] / 2.5, 1)})
            xb = []
            for zm, zt, zb in zlines:
                bb2 = bands(int(zm) + 120, int(zm) + 170)
                xb.append(bb2[-1] if bb2 else None)
            gaps_ch = []
            for i in range(2):
                if xb[i] and xb[i + 1] is not None:
                    nxt = (t2 if i == 0 else t3)[0]
                    gaps_ch.append((nxt[0] - xb[i][1]) / 2.5)
            tit_to_plot = []
            for i, (zm, zt, zb) in enumerate(zlines):
                tb = (t1 if i == 0 else (t2 if i == 1 else t3))[0]
                tit_to_plot.append(((zm - 43 * 2.5) - tb[1]) / 2.5)
            check(f"[{tag}] 📷 3단 차트 사이 여백 동일 리듬 — 차트→다음 타이틀 {[round(g, 1) for g in gaps_ch]} CSS (기대 21.0 = 여백 18 + X라벨 3 · 두 간격 차이 ≤1.5)",
                  len(gaps_ch) == 2 and all(abs(g - 21) <= 2.2 for g in gaps_ch) and abs(gaps_ch[0] - gaps_ch[1]) <= 1.5,
                  {"gaps": [round(g, 2) for g in gaps_ch]})
            check(f"[{tag}] 📷 타이틀→차트 간격 3단 동일 — {[round(g, 1) for g in tit_to_plot]} CSS (기대 16.0 = 타이틀 8 + 차트 상단 8 · 편차 ≤1.5)",
                  max(tit_to_plot) - min(tit_to_plot) <= 1.5 and all(abs(g - 16) <= 3 for g in tit_to_plot),
                  {"t2c": [round(g, 2) for g in tit_to_plot]})

        # ── 안내문 · 푸터 구분선 위/아래 14 대칭 · 브랜드 L ↔ marketlive.kr R ──
        fl_cands = [l for l in all_lines if H - 180 < (l[0] + l[1]) / 2 < H - 60 and 40 <= l[2] < 130]
        if fl_cands:
            fl = fl_cands[-1]
            note_b = bands(fl[0] - 80, fl[0] - 2)
            foot_b = bands(fl[1] + 2, H - 40)
            g_above = (fl[0] - note_b[-1][1]) / 2.5 if note_b else -1
            g_below = (foot_b[0][0] - fl[1]) / 2.5 if foot_b else -1
            check(f"[{tag}] 📷 푸터 구분선 위/아래 14px 대칭 — 위 {g_above:.1f} · 아래 {g_below:.1f} CSS (14.0±1.6 · top=bottom)",
                  abs(g_above - 14) <= 1.8 and abs(g_below - 14) <= 1.8 and abs(g_above - g_below) <= 1.2,
                  {"above": round(g_above, 2), "below": round(g_below, 2)})
            if foot_b:
                fx = ink_cols(foot_b[0][0], foot_b[0][1])
                check(f"[{tag}] 📷 푸터 브랜드 L ↔ marketlive.kr R — {fx[0] / 2.5:.1f}~{fx[-1] / 2.5:.1f} CSS (기대 22.0~410.0)",
                      abs(fx[0] / 2.5 - 22) <= 2 and abs(fx[-1] / 2.5 - 410) <= 1.6,
                      {"left": round(fx[0] / 2.5, 1), "right": round(fx[-1] / 2.5, 1)})
            if note_b:
                nx = ink_cols(note_b[-1][0], note_b[-1][1])
                check(f"[{tag}] 📷 안내문 왼쪽 기준선 L — {nx[0] / 2.5:.1f} CSS · 오른쪽 끝 {nx[-1] / 2.5:.1f} ≤ 410",
                      abs(nx[0] / 2.5 - 22) <= 2 and nx[-1] / 2.5 <= 411, {"noteL": round(nx[0] / 2.5, 1), "noteR": round(nx[-1] / 2.5, 1)})

        # ── 헤더 기준선 — 브랜드 L↔시각 R · 제목/부제 L ──
        if len(head_bands) >= 3:
            def xspan(b):
                xs = ink_cols(b[0], b[1])
                return xs[0] / 2.5, xs[-1] / 2.5
            bl, br = xspan(head_bands[0])
            tl2, _ = xspan(head_bands[1])
            sl, _ = xspan(head_bands[2])
            check(f"[{tag}] 📷 헤더 기준선 — 브랜드 {bl:.1f}↔시각 {br:.1f} · 제목 {tl2:.1f} · 부제 {sl:.1f} CSS (L=22 · R=410)",
                  abs(bl - 22) <= 2 and abs(br - 410) <= 2.2 and abs(sl - 22) <= 2 and abs(tl2 - 22) <= 3.5,
                  {"brandL": round(bl, 1), "brandR": round(br, 1), "titleL": round(tl2, 1), "subL": round(sl, 1)})

        # ── 카드 상/하 여백 대칭 (안쪽 테두리 15px 기준) ──
        def first_ink(y0, y1, thr=95):
            for y in range(y0, y1):
                for x in range(45, 1035):
                    if max(px[x, y]) > thr:
                        return y
            return None

        def last_ink(y0, y1, thr=95):
            for y in range(y1, y0, -1):
                for x in range(45, 1035):
                    if max(px[x, y]) > thr:
                        return y
            return None

        itop = first_ink(45, 130)
        ibot = last_ink(H - 120, H - 45)
        if itop and ibot:
            gt = (itop - 37.5) / 2.5
            gb = ((H - 37.5) - ibot) / 2.5
            check(f"[{tag}] 📷 카드 상/하 여백 대칭 — 위 {gt:.1f} · 아래 {gb:.1f} CSS (차이 ≤1.2)",
                  abs(gt - gb) <= 1.2, {"topCss": round(gt, 2), "botCss": round(gb, 2)})

        # ── 검수 크롭 저장 — 거래대금 표 · 상단 3행 · 3단 차트 ──
        im.crop((0, max(0, box_top[0] - 18), W, min(H, box_bot[1] + 18))).save(os.path.join(OUT, f"v41221-{sfx}-trend-tv-crop.png"))
        im.crop((0, max(0, (head_bands[0][0] if head_bands else 30) - 26), W, min(H, box_top[0] - 8))).save(os.path.join(OUT, f"v41221-{sfx}-trend-rows-crop.png"))
        im.crop((0, max(0, box_bot[1] + 10), W, min(H, H - 130))).save(os.path.join(OUT, f"v41221-{sfx}-trend-charts-crop.png"))

        # ── 데이터 없는 차트 → 가짜 선 없이 '데이터 준비 중' 1줄 (로컬) ──
        if not is_live:
            try:
                nd = await pg.evaluate("""() => {
                  try {
                    const pl = miniCapPayload('trend');
                    pl.charts = pl.charts.map((c) => c.key === 'kosdaq' ? Object.assign({}, c, { pts: [] }) : c);
                    const out = window.__ML_MINI_CAP.canvas('trend', pl);
                    return { url: out.cv.toDataURL('image/png'), w: out.cv.width, h: out.cv.height, text: out.text };
                  } catch (e) { return { err: String(e && e.stack || e) }; }
                }""")
                if not nd.get("url"):
                    check(f"[{tag}] 📷 코스닥 데이터 없음 → 데이터 준비 중 1줄", False, nd)
                else:
                    npng = base64.b64decode(nd["url"].split(",")[1])
                    with open(os.path.join(OUT, f"v41221-{sfx}-trend-share-nodata.png"), "wb") as f:
                        f.write(npng)
                    nim = Image.open(io.BytesIO(npng)).convert("RGB")
                    npx = nim.load()
                    nW, nH = nim.size
                    nzr = []
                    for y in range(int(box_bot[1]) + 30, nH - 120):
                        if sum(1 for x in range(100, 1035) if 30 < max(npx[x, y]) < 125 and max(npx[x, y]) - min(npx[x, y]) < 30) >= 600:
                            nzr.append(y)
                    nzg = []
                    for y in nzr:
                        if nzg and y - nzg[-1][-1] <= 2:
                            nzg[-1].append(y)
                        else:
                            nzg.append([y])
                    nzeros = [(g[0] + g[-1]) / 2.0 for g in nzg]
                    dh = H - nH
                    nofake = True
                    if len(nzeros) == 2:
                        z1, z3 = nzeros[0], nzeros[1]
                        for y in range(int(z1) + 150, int(z3) - 110):
                            for x in range(60, 1036):
                                c = npx[x, y]
                                if (c[0] > 200 and c[1] > 150 and c[2] < 120) or (c[0] > 200 and c[1] < 130 and c[2] < 130) or (c[2] > 200 and c[1] > 150 and c[0] < 120):
                                    nofake = False
                                    break
                            if not nofake:
                                break
                    check(f"[{tag}] 📷 데이터 없는 차트 → '데이터 준비 중' 1줄 · 가짜 선 0 · 높이 {dh}px 감소 (기대 {(110 - 24) * 2.5:.0f}px) · 0선 {len(nzeros)}개",
                          "데이터 준비 중" in (nd.get("text") or "") and abs(dh - (110 - 24) * 2.5) <= 4 and len(nzeros) == 2 and nofake,
                          {"dh": dh, "zeros": nzeros, "text": (nd.get("text") or "")[-140:]})
            except Exception as e:
                check(f"[{tag}] 📷 데이터 없는 차트 → 데이터 준비 중", False, str(e))

        # ── NXT 미연결(폴백) — 빈칸 없이 — 표시 (로컬) ──
        if not is_live:
            try:
                fb = await pg.evaluate("""() => {
                  try {
                    const saveN = state.nxt;
                    state.nxt = { ok: false };
                    const pl = miniCapPayload('trend');
                    const out = window.__ML_MINI_CAP.canvas('trend', pl);
                    state.nxt = saveN;
                    return { url: out.cv.toDataURL('image/png'), w: out.cv.width, h: out.cv.height,
                      tv: pl.turnover.map(r => ({ mode: r.mode, krx: r.krx, nxt: r.nxt, tot: r.tot })) };
                  } catch (e) { return { err: String(e && e.stack || e) }; }
                }""")
                if not fb.get("url"):
                    check(f"[{tag}] 📷 NXT 미연결 폴백 카드", False, fb)
                else:
                    fpng = base64.b64decode(fb["url"].split(",")[1])
                    with open(os.path.join(OUT, f"v41221-{sfx}-trend-share-nonxt.png"), "wb") as f:
                        f.write(fpng)
                    fim = Image.open(io.BytesIO(fpng)).convert("RGB")
                    fpx = fim.load()
                    fW, fH = fim.size
                    # 박스 내부 표 행 찾기 — 같은 기준선(박스 상단 + 60px 이후)에서 4줄
                    old_px = px
                    px = fpx
                    flines = hlines(60, fH - 40)
                    fbox = [l for l in flines if int(fH * 0.30) < (l[0] + l[1]) / 2 < int(fH * 0.72) and l[2] >= 100 and line_full_left(l)]
                    ok_fb = False
                    det = {"tv": fb.get("tv")}
                    if len(fbox) == 2:
                        fbx = bands(fbox[0][1] + 2, fbox[1][0] - 2)
                        if len(fbx) == 4:
                            r1c = clusters(ink_cols(fbx[2][0], fbx[2][1]))
                            r2c = clusters(ink_cols(fbx[3][0], fbx[3][1]))
                            ok_fb = True
                            widths = []
                            for rc in (r1c, r2c):
                                if len(rc) != 5:
                                    ok_fb = False
                                    break
                                for k in (3, 4):
                                    w_cell = rc[k][1] - rc[k][0]
                                    widths.append(w_cell)
                                    if not (12 <= w_cell <= 45):
                                        ok_fb = False
                            det["dashWidths"] = widths
                            det["r1rights"] = [c[1] for c in r1c[1:]] if len(r1c) == 5 else None
                    px = old_px
                    check(f"[{tag}] 📷 NXT 미연결 폴백 — mode {[t.get('mode') for t in fb.get('tv') or []]} · NXT·통합 칸에 빈칸 없이 —(폭 {det.get('dashWidths')}px) · 열 위치 유지",
                          ok_fb and all(t.get("mode") == "krx" and t.get("krx") and not t.get("nxt") and not t.get("tot") for t in fb.get("tv") or []),
                          det)
            except Exception as e:
                check(f"[{tag}] 📷 NXT 미연결 폴백 카드", False, str(e))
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
    check(f"[{tag}] 모바일 390×844 페이지 로드 — VERSION {ver}", ver == "v4.12.21")
    res = await pg.evaluate(OV_JS)
    verify_ov_card(res, f"{tag}·모바일 390")
    await dismiss_transient(pg)
    await scroll_to(pg, "#hOvWrap")
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41221-{'live' if is_live else 'local'}-home-mob.png"))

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
    check(f"[{tag}] PC 1280×800 페이지 로드 — VERSION {ver}", ver == "v4.12.21")
    res = await pg.evaluate(OV_JS)
    verify_ov_card(res, f"{tag}·PC 1280")
    await dismiss_transient(pg)
    await scroll_to(pg, "#hOvWrap")
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41221-{'live' if is_live else 'local'}-home-pc.png"))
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

    print(f"\n===== v4.12.21 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41221-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

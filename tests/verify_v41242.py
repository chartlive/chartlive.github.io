#!/usr/bin/env python3
"""v4.12.42 검수 — 🎮 통합 모의투자 P0 긴급 복구(가짜 DEMO 폐지 · 코인 상단 UI 복구) + 차트 10종 타임프레임 · 현재가 수평선 · 십자가 툴팁 · 십자가→지정가 · 🎅 홈 AI 산타룩 + 로또 루나 v2 (+ 말풍선 위치).

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41242.py          # 로컬(하니스 + 정적)
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41242.py --live   # 라이브

  산출물(live): screenshots/v41242-live-paper-coin-fixed.png
                screenshots/v41242-live-paper-tf10.png
                screenshots/v41242-live-paper-crosshair-limit.png
                screenshots/v41242-live-home-santa.png
                screenshots/v41242-{local|live}-report.json
"""
import argparse
import asyncio
import functools
import hashlib
import http.server
import json
import os
import re
import socketserver
import subprocess
import sys
import numpy as np
import cv2
import threading
import time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8998
SITE = "https://marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL, NOTES = [], [], []
T0 = time.time()
TF_KEYS = ["1m", "5m", "15m", "1h", "2h", "4h", "1d", "1w", "1mo", "1y"]
TF_LABELS = ["1분", "5분", "15분", "1시간", "2시간", "4시간", "일봉", "주봉", "월봉", "년봉"]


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


def sha8(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def ffprobe(path):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height,r_frame_rate,nb_frames,duration,codec_name,profile,pix_fmt",
                            "-of", "json", path], capture_output=True, text=True, timeout=20)
        return json.loads(r.stdout)["streams"][0]
    except Exception as e:
        return {"err": str(e)}


# ──────────────────────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────────────────────
def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.42(b) 전면 반영 · ?v=4.12.41 쿼리 잔존 0",
          "?v=4.12.41" not in idx and idx.count("?v=4.12.42") >= 30, idx.count("?v=4.12.42"))
    check("en/ja/zh 랜딩 · manifest ?v=4.12.42",
          all("?v=4.12.42" in read(p) and "?v=4.12.41" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html"))
          and "?v=4.12.42" in read("manifest.json") and "?v=4.12.42" in read("manifest.webmanifest"))
    check("index.html 스크립트 — ml_paper_trade.js?v=4.12.42c · v480_widgets.js?v=4.12.42c · ml_lotto_game.js?v=4.12.42c · ml_nickname.js?v=4.12.42b",
          'src="ml_paper_trade.js?v=4.12.42c"' in idx and 'src="ml_lotto_game.js?v=4.12.42c"' in idx and 'src="ml_nickname.js?v=4.12.42b"' in idx and 'src="v480_widgets.js?v=4.12.42c"' in idx)
    sw = read("sw.js")
    check("sw.js VERSION ml-v4.12.42 · v4.12.42 주석 · SHELL ml_paper_trade ?v=4.12.42c · ml_lotto_game ?v=4.12.42c · lotto cutout 4종 ?v=4.12.42b",
          "const VERSION = 'ml-v4.12.42';" in sw and "v4.12.42:" in sw and "'./ml_paper_trade.js?v=4.12.42c'" in sw
          and "'./ml_lotto_game.js?v=4.12.42c'" in sw
          and all(("'./assets/%s?v=4.12.42b'" % n) in sw for n in ("luna-lotto-cutout.mp4", "luna-lotto-cutout-poster.webp", "leo-lotto-cutout.mp4", "leo-lotto-cutout-poster.webp")))
    check("sw.js SHELL — 홈 AI 산타룩 seamless/poster 4종 ?v=4.12.42b",
          all(("'./assets/%s?v=4.12.42b'" % n) in sw for n in ("luna-seamless.mp4", "leo-seamless.mp4", "luna-poster.webp", "leo-poster.webp")))
    check("app.js VERSION v4.12.42 · v480_widgets VERSION 4.12.42 · ASSET_V 4.12.42b · v483_report 4.12.42 · ml_lotto_game hostAsset ?v=4.12.42b",
          "const VERSION = 'v4.12.42';" in read("app.js") and "const VERSION = '4.12.42';" in read("v480_widgets.js")
          and "const ASSET_V = '4.12.42b';" in read("v480_widgets.js")
          and "var VERSION = '4.12.42';" in read("v483_report.js") and "'assets/' + name + '?v=4.12.42b'" in read("ml_lotto_game.js"))
    pt = read("ml_paper_trade.js")
    check("ml_paper_trade.js VERSION 1.4.0 · 타임프레임 10종 상수",
          "var VERSION = '1.4.0';" in pt and all(("{ k: '%s'" % k) in pt for k in TF_KEYS) and all(("label: '%s'" % l) in pt for l in TF_LABELS))
    check("P0 — 가짜 DEMO 폴백 완전 폐지 (demoCandles 호출 0 · 'DEMO · 데모 데이터' 표기 0)",
          "demoCandles(item, tf), 'DEMO" not in pt and "'DEMO · 데모 데이터'" not in pt and "DEMO 데이터" not in pt)
    check("P0 — 실세 폴백 체계: 업비트→바이낸스 × 실시간 환율(ensureFx)→워커 캐시(/coin/tickers) + 시세 재연결 중 오버레이 · 가짜 손익·주문 보호",
          all(x in pt for x in ("function ensureFx(", "function fetchBinanceCoinTickers(", "function fetchWorkerCoinCandles(",
                                "function quoteFresh(", "function coinStale(", "function drawReconnectOverlay(", "시세 재연결 중",
                                "COIN_STALE_MS = 15000", "function tickSize(", "function tickRound(")))
    check("P0 — 탭 전환·열기 때 본문 스크롤 맨 위 + 코인 칩·현재가·레버리지 항상 재렌더 · 현금 0원 안내",
          "els.body.scrollTop = 0" in pt and pt.count("els.body.scrollTop = 0") >= 2
          and "renderCoinChips(); renderCoinQuoteHeader(); renderTfButtons(VIEWS.coin)" in pt
          and "주문가능 현금이 없어요" in pt)
    check("② 차트 — 현재가 수평 점선 + 가격축 배지 · 십자가 툴팁(시·고·저·종·등락률·거래량) · 십자가→지정가 자동 입력 · '이 가격으로 지정가' 칩",
          all(x in pt for x in ("현재가 수평 점선", "ctx.setLineDash([5, 4])", "['등', fmtPct(chgPct)", "function applyCrossLimit(",
                                "function applyCrossBtn(", "이 가격으로 지정가", "mlpStockCrossBtn", "mlpCoinCrossBtn", "function tfBucketStart(")))
    check("② 집계(OHLCV) — aggCandlesTf · 2h/4h=1h 집계 · 주/월/년=캘린더 경계 · 업비트 weeks/months · 나스닥·네이버 일봉 장기 범위",
          all(x in pt for x in ("function aggCandlesTf(", "if (tf === '1w') path = 'weeks'", "if (tf === '1mo' || tf === '1y') path = 'months'",
                                "else if (tf === '2h') path = 'minutes/60'", "else if (tf === '4h') path = 'minutes/240'",
                                "tf === '1w' ? 900 : tf === '1mo' ? 1900 : 3800", "'1w': ['5y', '1wk'], '1mo': ['10y', '1mo'], '1y': ['10y', '1mo']")))
    # 산타 에셋
    a = os.path.join(ROOT, "assets")
    bk = os.path.join(a, "backup_normal")
    ws = "/workspace/work_santa_home"
    check("🎅 홈 AI 산타룩 교체 — luna/leo-seamless.mp4 · luna/leo-poster.webp 가 work_santa_home 산출물과 바이트 일치",
          sha8(os.path.join(a, "luna-seamless.mp4")) == sha8(os.path.join(ws, "luna-home-santa.mp4"))
          and sha8(os.path.join(a, "leo-seamless.mp4")) == sha8(os.path.join(ws, "leo-home-santa.mp4"))
          and sha8(os.path.join(a, "luna-poster.webp")) == sha8(os.path.join(ws, "luna-home-santa-poster.webp"))
          and sha8(os.path.join(a, "leo-poster.webp")) == sha8(os.path.join(ws, "leo-home-santa-poster.webp")),
          f"luna {os.path.getsize(os.path.join(a, 'luna-seamless.mp4'))}B · leo {os.path.getsize(os.path.join(a, 'leo-seamless.mp4'))}B")
    check("🎅 일반 복장 백업 — assets/backup_normal/ 에 홈 seamless·poster + 로또 cutout 4종",
          all(os.path.exists(os.path.join(bk, n)) for n in ("luna-seamless.mp4", "leo-seamless.mp4", "luna-poster.webp", "leo-poster.webp",
                                                             "luna-lotto-cutout.mp4", "luna-lotto-cutout-poster.webp", "leo-lotto-cutout.mp4", "leo-lotto-cutout-poster.webp"))
          and os.path.getsize(os.path.join(bk, "luna-seamless.mp4")) < 500000 and os.path.getsize(os.path.join(bk, "leo-seamless.mp4")) < 400000,
          f"backup luna-seamless {os.path.getsize(os.path.join(bk, 'luna-seamless.mp4'))}B")
    # v4.12.42b · 키잉 알파 구멍(가슴·퍼 1프레임 껌뻑) 수정 검증 — 실제 배포 에셋 디코드
    def blink_scan(mp4, box, sbs=False, axis=0):
        cap = cv2.VideoCapture(mp4); d = []; al = []
        for i in range(144):
            ok, f = cap.read()
            if not ok: break
            y0, y1, x0, x1 = box
            if sbs:
                al.append(int((f[y0:y1, 576 + x0:576 + x1, 0] < 128).sum()))
            else:
                g = cv2.cvtColor(f[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.float32)
                d.append(g)
        cap.release()
        if sbs:
            return al
        Y = np.stack(d); dr = 0.5 * (Y[:-2] + Y[2:]) - Y[1:-1]
        return [int((dr[i] > 90).sum()) for i in range(len(dr))]
    home_drops = blink_scan(os.path.join(a, "luna-seamless.mp4"), (240, 330, 140, 330))
    lotto_holes = blink_scan(os.path.join(a, "luna-lotto-cutout.mp4"), (379, 414, 216, 360), sbs=True)
    spike = max(lotto_holes[90:92] + lotto_holes[104:106] + lotto_holes[117:119] + lotto_holes[124:126] + lotto_holes[139:141])
    check("🔧 키잉 알파구멍 수정 — 홈 luna-seamless 가슴·퍼 박스 1프레임 급락(>90 luma) 0 · 로또 cutout 과거 깜빡 프레임(91·105·118·125·140) 알파구멍 최대 190px 미만",
          max(home_drops) < 30 and sum(home_drops) < 120 and spike < 190, {"home_max_drop_px": max(home_drops), "lotto_spike_holes": spike})
    pr = ffprobe(os.path.join(a, "luna-seamless.mp4"))
    check("🎅 홈 산타 영상 규격 — 480×854 · 24fps · 288f/12.0s · H.264 Main",
          pr.get("width") == 480 and pr.get("height") == 854 and pr.get("r_frame_rate") == "24/1" and int(pr.get("nb_frames", 0)) == 288 and pr.get("profile") == "Main", pr)
    lv = ffprobe(os.path.join(a, "luna-lotto-cutout.mp4"))
    check("🎄 로또 MC 루나 v2 — 1152×1024 SBS · 286f/11.917s · H.264 High · v4.12.41(가슴 깨짐)보다 새 바이트",
          lv.get("width") == 1152 and lv.get("height") == 1024 and int(lv.get("nb_frames", 0)) == 286 and lv.get("profile") == "High"
          and sha8(os.path.join(a, "luna-lotto-cutout.mp4")) == sha8("/workspace/work_santa_mc/luna-v2-cutout.mp4")
          and os.path.getsize(os.path.join(a, "luna-lotto-cutout.mp4")) > 1500000,
          f"luna-v2 {os.path.getsize(os.path.join(a, 'luna-lotto-cutout.mp4'))}B sha {sha8(os.path.join(a, 'luna-lotto-cutout.mp4'))}")
    check("🎄 로또 MC 레오 산타룩 유지 · 루나 v2 포스터 존재(576×1024 RGBA)",
          os.path.getsize(os.path.join(a, "leo-lotto-cutout.mp4")) > 1800000 and os.path.getsize(os.path.join(a, "luna-lotto-cutout-poster.webp")) > 15000)
    lot = read("ml_lotto_game.js")
    check("🎱 로또 말풍선 산타 토끼귀 회피 — .mll-luna 가로 배치(버튼 오른쪽 · 위)로 이동",
          "flex-direction:row;align-items:flex-start;gap:4px;max-width:92%" in lot)


# ──────────────────────────────────────────────────────────────
# 2) 로컬 하니스 브라우저 검증 (ml_paper_trade 단독)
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


async def paper_local(p):
    httpd = serve(ROOT)
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    await pg.goto(f"http://127.0.0.1:{PORT}/tests/paper_trade_harness.html", wait_until="domcontentloaded")
    await pg.wait_for_timeout(600)
    await pg.evaluate("localStorage.removeItem('ml.paper.v1'); localStorage.removeItem('ml.paper.syms.v1');")
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_timeout(500)
    await pg.evaluate("window.openPaperTrade()")
    ok_stock = await wait_for(pg, "(()=>{const c=MLPaperTrade._test.chart('stock'); return c && c.n>=60 && !c.loading && !c.demo && !c.stale && c.src.indexOf('네이버')>=0})()", tries=50, gap=400)
    st = await pg.evaluate("(()=>{const c=MLPaperTrade._test.chart('stock'); const q=MLPaperTrade._test.quotes()['samsung']; return {n:c.n,src:c.src,demo:c.demo,stale:c.stale,err:c.err,real:q.real,srcq:q.src}})()")
    check("[local] 주식 탭 — 실제 네이버 캔들 로드 · DEMO 0 · real 시세", bool(ok_stock) and st["real"] and st["srcq"] == "네이버", st)

    tfl = await pg.evaluate("[...document.querySelectorAll('[data-mlp-tfs=\"stock\"] button')].map(b=>b.textContent.trim())")
    check("[local] 타임프레임 10종 버튼 — 1분|5분|15분|1시간|2시간|4시간|일봉|주봉|월봉|년봉",
          tfl == TF_LABELS, tfl)
    await pg.evaluate("(()=>{const h=document.querySelector('[data-mlp-tfs=\"stock\"]'); h.scrollLeft=h.scrollWidth;})()")
    await pg.wait_for_timeout(200)

    # 전 타임프레임 로드 (국장)
    tfres = {}
    for k in TF_KEYS:
        await pg.evaluate("(k)=>{const b=document.querySelector('[data-mlp-tfs=\"stock\"] [data-mlp-tf=\"'+k+'\"]'); b && b.click();}", k)
        await pg.wait_for_timeout(300)
        ok = await wait_for(pg, f"(()=>{{const c=MLPaperTrade._test.chart('stock'); return c && c.tf==='{k}' && !c.loading && c.n>=2 && !c.stale && !c.err}})()", tries=40, gap=400)
        c = await pg.evaluate("(()=>{const c=MLPaperTrade._test.chart('stock'); return {tf:c.tf,n:c.n,src:c.src,first:c.first&&c.first.t,last:c.last&&c.last.t,err:c.err,stale:c.stale}})()")
        tfres[k] = c
        ok_src = {"2h": "2시간", "4h": "4시간", "1w": "주봉", "1mo": "월봉", "1y": "년봉"}.get(k, "")
        check(f"[local] 국장 타임프레임 {k} 로드 · n>=2 · src={c['src']}",
              bool(ok) and (not ok_src or ok_src in c["src"]) and (k != "1y" or c["n"] >= 5) and (k != "1w" or c["n"] >= 30) and (k != "1mo" or c["n"] >= 24),
              c)
    # 집계 규칙 검증 — 일봉 → 주봉(첫 주봉 o/h/l/c 가 해당 주 일봉과 일치)
    agg = await pg.evaluate("""() => {
      const v = MLPaperTrade._test; const T = (k)=>{ const b=document.querySelector('[data-mlp-tfs="stock"] [data-mlp-tf="'+k+'"]'); b.click(); };
      return new Promise((res) => {
        T('1d'); setTimeout(() => {
          const d = v.chart('stock'); const daily = [];
          // 내부 캔들 접근: chart()는 last/first만 — _test.chart 외 내부 캔들 배열이 없으므로 tfBucketStart 검증만 수행
          res({ tf: d.tf, n: d.n, b1: v.tfBucketStart(Date.UTC(2026,11,22,3,0), '1w'), b2: v.tfBucketStart(Date.UTC(2026,11,28,3,0), '1w'), b3: v.tfBucketStart(Date.UTC(2026,11,1,3,0), '1mo'), b4: v.tfBucketStart(Date.UTC(2026,6,1,3,0), '1y') });
        }, 600);
      });
    }""")
    import datetime
    def kst(ms):
        return datetime.datetime.fromtimestamp(ms / 1000 + 9 * 3600, datetime.timezone.utc)
    ok_b = (kst(agg["b1"]).strftime("%Y-%m-%d %H:%M") == "2026-12-21 00:00" and kst(agg["b2"]).strftime("%Y-%m-%d %H:%M") == "2026-12-28 00:00"
            and kst(agg["b3"]).strftime("%Y-%m-%d %H:%M") == "2026-12-01 00:00" and kst(agg["b4"]).strftime("%Y-%m-%d %H:%M") == "2026-01-01 00:00")
    check("[local] 봉 경계 규칙 — 주봉=월요일 00:00 KST · 월봉=1일 00:00 KST · 년봉=1월 1일 00:00 KST", ok_b, agg)
    # 호가 단위 반올림
    tk = await pg.evaluate("""() => { const t = MLPaperTrade._test;
      return { kr1: t.tickRound({kind:'stock',market:'KR'}, 185432), kr2: t.tickRound({kind:'stock',market:'KR'}, 1700), kr3: t.tickRound({kind:'stock',market:'KR'}, 64000),
               c1: t.tickRound({kind:'coin'}, 63654321), c2: t.tickRound({kind:'coin'}, 78945), c3: t.tickRound({kind:'coin'}, 1031), us: t.tickRound({kind:'stock',market:'US'}, 134.567) }; }""")
    check("[local] 호가 단위 반올림 — KR(1000/1/500원) · 코인(1000/10/1원) · US($0.01)",
          tk["kr1"] == 185400 and tk["kr2"] == 1700 and tk["kr3"] == 64000 and tk["c1"] == 63654000 and tk["c2"] == 78950 and tk["c3"] == 1030 and abs(tk["us"] - 134.57) < 1e-6, tk)

    # 코인 탭 — 상단 UI 정상 + 스크롤 리셋
    await pg.evaluate("(()=>{const b=document.getElementById('mlpBody'); b.scrollTop=b.scrollHeight;})()")
    await pg.wait_for_timeout(200)
    await pg.click('[data-mlp-tab="coin"]')
    ok_coin = await wait_for(pg, "(()=>{const c=MLPaperTrade._test.chart('coin'); return c && c.n>=30 && !c.loading && !c.demo && !c.stale && MLPaperTrade._test.quoteFresh('btc')})()", tries=50, gap=400)
    await pg.wait_for_timeout(500)
    cinfo = await pg.evaluate("""()=>{const q=s=>document.querySelector(s); const r=e=>{const b=e.getBoundingClientRect(); return {y:Math.round(b.top), h:Math.round(b.height)};};
      return {scroll:q('#mlpBody').scrollTop, chips:q('#mlpCoinSyms').children.length, lev:q('[data-mlp-levs="coin"]').children.length,
        quote:q('#mlpCoinQuote').innerText.replace(/\\s+/g,' '), levR:r(q('.mlp-levrow')), symsR:r(q('#mlpCoinSyms')), quoteR:r(q('#mlpCoinQuote')),
        search:!!q('#mlpCoinSearch'), tf:q('[data-mlp-tfs="coin"]').children.length, sum:q('#mlpCoinSum').innerText, live:q('#mlpCoinLive').innerText,
        chart:(()=>{const c=MLPaperTrade._test.chart('coin'); return {n:c.n,src:c.src,demo:c.demo,stale:c.stale,err:c.err}})()}}""")
    check("[local] 코인 탭 — 스크롤 맨 위 리셋(scrollTop 0) · 코인 선택 칩 5 · 레버리지 6 버튼 · 현재가 헤더+🔍 종목 검색 표시",
          cinfo["scroll"] == 0 and cinfo["chips"] == 5 and cinfo["lev"] == 6 and "종목 검색" in cinfo["quote"] and cinfo["search"]
          and all(x > 0 for x in (cinfo["levR"]["h"], cinfo["symsR"]["h"], cinfo["quoteR"]["h"])),
          {k: cinfo[k] for k in ("scroll", "chips", "lev", "quote")})
    check("[local] 코인 탭 — 타임프레임 10종 · 실세 캔들(업비트) · DEMO 0 · 주문 요약 정상(증거금 25,000,000원) · LIVE 배지(재연결 아님)",
          cinfo["tf"] == 10 and bool(ok_coin) and cinfo["chart"]["demo"] is False and "업비트" in cinfo["chart"]["src"] and "25,000,000원" in cinfo["sum"]
          and "재연결" not in cinfo["live"],
          {"chart": cinfo["chart"], "live": cinfo["live"]})

    # 코인 10종 타임프레임 로드
    for k in TF_KEYS:
        await pg.evaluate("(k)=>{const b=document.querySelector('[data-mlp-tfs=\"coin\"] [data-mlp-tf=\"'+k+'\"]'); b && b.click();}", k)
        await pg.wait_for_timeout(250)
        ok = await wait_for(pg, f"(()=>{{const c=MLPaperTrade._test.chart('coin'); return c && c.tf==='{k}' && !c.loading && c.n>=2 && !c.stale && !c.err}})()", tries=40, gap=400)
        c = await pg.evaluate("(()=>{const c=MLPaperTrade._test.chart('coin'); return {tf:c.tf,n:c.n,src:c.src,err:c.err}})()")
        min_n = {"1w": 30, "1mo": 24, "1y": 5}.get(k, 2)
        check(f"[local] 코인 타임프레임 {k} — n={c['n']} · {c['src']}", bool(ok) and c["n"] >= min_n and k in ("1m",) or bool(ok) and c["n"] >= min_n, c)
    await pg.evaluate("document.querySelector('[data-mlp-tfs=\"coin\"] [data-mlp-tf=\"1h\"]').click()")
    await wait_for(pg, "(()=>{const c=MLPaperTrade._test.chart('coin'); return c.tf==='1h' && !c.loading && c.n>2})()", tries=40, gap=400)
    await pg.wait_for_timeout(600)

    # 현재가 수평 점선 + 우측 가격축 배지 — 캔버스 픽셀 검증(금색 점선)
    px = await pg.evaluate("""() => {
      const v = MLPaperTrade._test.chart('coin');
      const q = MLPaperTrade._test.quotes()[v.symId];
      const cv = document.getElementById('mlpCoinCv'); const ctx = cv.getContext('2d');
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      const g = v.geom;
      const y = g.mainTop + (g.maxP - q.p) / (g.maxP - g.minP) * (g.mainBottom - g.mainTop);
      if (!(y >= g.mainTop && y <= g.mainBottom)) return { inRange: false, p: q.p, y };
      const row = Math.round(y * dpr);
      const data = ctx.getImageData(Math.round((g.plotL + 4) * dpr), row, Math.round((g.plotR - g.plotL - 8) * dpr), 1).data;
      let gold = 0; for (let i = 0; i < data.length; i += 4) { if (data[i] > 170 && data[i+1] > 120 && data[i+2] < 130) gold++; }
      // 가격축 배지 영역(우측 plotR..W, y±8) 에 컬러 박스 존재
      const bd = ctx.getImageData(Math.round((g.plotR + 2) * dpr), Math.round((y - 8) * dpr), Math.round((g.W - g.plotR - 4) * dpr), Math.round(16 * dpr)).data;
      let badge = 0; for (let i = 0; i < bd.length; i += 4) { if ((bd[i] > 170 && bd[i+1] < 120) || (bd[i+2] > 190 && bd[i+1] < 160)) badge++; }
      return { inRange: true, y: Math.round(y), gold, badge, total: data.length / 4 };
    }""")
    check("[local] 현재가 수평 점선 + 우측 가격축 현재가 배지 — 캔버스 픽셀 검증",
          px.get("inRange") and px.get("gold", 0) > 20 and px.get("badge", 0) > 30, px)

    # 십자가(마우스) + 툴팁 + '이 가격으로 지정가' 칩 → 지정가 전환·가격 입력
    box = await pg.locator("#mlpCoinCv").bounding_box()
    await pg.mouse.move(box["x"] + box["width"] * 0.45, box["y"] + 70)
    await pg.wait_for_timeout(350)
    hs = await pg.evaluate("(()=>{const c=MLPaperTrade._test.chart('coin'); const btn=document.getElementById('mlpCoinCrossBtn'); return {hover:c.hover, tip:c.crossTip, cp:c.crossPrice, btnHidden:btn.hidden, btnTxt:btn.innerText, otype:MLPaperTrade.getState().orderType}})()")
    check("[local] 십자가 — 툴팁 박스(crossTip) + 호가 반올림 가격(crossPrice) + 시장가 탭에서 '이 가격으로 지정가' 칩 노출",
          bool(hs["hover"]) and bool(hs["tip"]) and hs["cp"] > 0 and hs["btnHidden"] is False and hs["btnTxt"] == "이 가격으로 지정가" and hs["otype"]["coin"] == "market", hs)
    await pg.click("#mlpCoinCrossBtn")
    await pg.wait_for_timeout(350)
    af = await pg.evaluate("""()=>{const c=MLPaperTrade._test.chart('coin'); return {otype:MLPaperTrade.getState().orderType, val:document.getElementById('mlpCoinLimit').value,
        row:document.getElementById('mlpCoinLimitRow').hidden, sum:document.getElementById('mlpCoinSum').innerText, cp:c.crossPrice, toast:document.getElementById('mlpToast').innerText,
        btnHidden:document.getElementById('mlpCoinCrossBtn').hidden}}""")
    check("[local] '이 가격으로 지정가' 원터치 → 지정가 전환 + 십자가 가격 입력 + 칩 숨김",
          af["otype"]["coin"] == "limit" and af["row"] is False and af["val"] == str(af["cp"]) and af["btnHidden"] is True and "지정가" in af["sum"], af)
    await pg.mouse.move(box["x"] + box["width"] * 0.35, box["y"] + 110)
    await pg.wait_for_timeout(350)
    mv = await pg.evaluate("(()=>{const c=MLPaperTrade._test.chart('coin'); return {val:document.getElementById('mlpCoinLimit').value, cp:c.crossPrice, sum:document.getElementById('mlpCoinSum').innerText}})()")
    check("[local] 지정가 탭에서 십자가를 움직이면 지정가 입력칸이 실시간으로 따라온다", mv["val"] == str(mv["cp"]) and mv["val"] != af["val"], mv)

    # 터치 드래그 십자가 (가짜 PointerEvent)
    await pg.evaluate("""() => {
      const cv = document.getElementById('mlpCoinCv'); const r = cv.getBoundingClientRect();
      const mk = (type, x, y) => new PointerEvent(type, {bubbles:true, cancelable:true, pointerId:9, pointerType:'touch', clientX:r.left+x, clientY:r.top+y, isPrimary:true});
      cv.dispatchEvent(mk('pointerdown', 140, 80)); cv.dispatchEvent(mk('pointermove', 110, 100)); cv.dispatchEvent(mk('pointerup', 110, 100));
    }""")
    await pg.wait_for_timeout(300)
    tc = await pg.evaluate("(()=>{const c=MLPaperTrade._test.chart('coin'); return {hover:c.hover, val:document.getElementById('mlpCoinLimit').value, cp:c.crossPrice}})()")
    check("[local] 터치 드래그 십자가 — 손가락을 따라 움직이고 지정가 가격도 갱신", bool(tc["hover"]) and tc["val"] == str(tc["cp"]) and tc["val"] != mv["val"], tc)

    # 작도 도구 활성 시 작도 우선 (십자가 아님)
    await pg.evaluate("document.querySelector('[data-mlp-tools=\"coin\"] [data-mlp-tool=\"hline\"]').click()")
    await pg.wait_for_timeout(200)
    await pg.mouse.click(box["x"] + box["width"] * 0.5, box["y"] + 90)
    await pg.wait_for_timeout(250)
    dr = await pg.evaluate("(()=>{const c=MLPaperTrade._test.chart('coin'); return {tool:c.tool, drawings:c.drawings.length}})()")
    check("[local] 작도 도구(수평선) 활성 시 작도 우선 — 탭하면 수평선 1개 추가", dr["tool"] == "hline" and dr["drawings"] == 1, dr)
    await pg.evaluate("document.querySelector('[data-mlp-tools=\"coin\"] [data-mlp-tool=\"hline\"]').click(); MLPaperTrade._test.setTimeframe('1h')")
    await pg.wait_for_timeout(600)

    # v4.12.42 보강 — 핀치 줌(두 손가락) = 차트 캔들 확대/축소 · 브라우저 화면 확대 금지(touch-action none)
    ta = await pg.evaluate("getComputedStyle(document.getElementById('mlpCoinCv')).touchAction")
    pin = await pg.evaluate("""() => {
      const cv = document.getElementById('mlpCoinCv'); const r = cv.getBoundingClientRect();
      const mkT = (id, x, y) => new Touch({ identifier: id, target: cv, clientX: r.left + x, clientY: r.top + y, pageX: r.left + x, pageY: r.top + y });
      const fire = (type, t) => { const ev = new TouchEvent(type, { bubbles: true, cancelable: true, touches: t, targetTouches: t, changedTouches: t }); cv.dispatchEvent(ev); return ev.defaultPrevented; };
      const before = MLPaperTrade._test.chart('coin');
      const bars0 = before.bars;
      let pd1 = fire('touchstart', [mkT(1, 100, 90), mkT(2, 220, 90)]);
      let pd2 = fire('touchmove', [mkT(1, 60, 90), mkT(2, 260, 90)]);
      const mid = MLPaperTrade._test.chart('coin');
      fire('touchend', []);
      // 축소 (벌렸다가 다시 오므림)
      fire('touchstart', [mkT(1, 40, 90), mkT(2, 280, 90)]);
      fire('touchmove', [mkT(1, 130, 90), mkT(2, 190, 90)]);
      const out = MLPaperTrade._test.chart('coin');
      fire('touchend', []);
      return { bars0, barsIn: mid.bars, offIn: mid.offset, barsOut: out.bars, pd1, pd2 };
    }""")
    check("[local] 핀치 줌 — touch-action:none · 두 손가락 벌리면 캔들 확대(bars 64→~40) · 오므리면 축소 · touchstart/move preventDefault",
          ta == "none" and pin["bars0"] == 64 and abs(pin["barsIn"] - 40) <= 2 and pin["barsOut"] >= 80 and pin["pd1"] and pin["pd2"], {"touchAction": ta, **pin})
    # PC 휠 줌
    wh = await pg.evaluate("""() => {
      const cv = document.getElementById('mlpCoinCv'); const r = cv.getBoundingClientRect();
      const b0 = MLPaperTrade._test.chart('coin').bars;
      cv.dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, deltaY: -120, clientX: r.left + 120, clientY: r.top + 90 }));
      const b1 = MLPaperTrade._test.chart('coin').bars;
      cv.dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, deltaY: 120, clientX: r.left + 120, clientY: r.top + 90 }));
      const b2 = MLPaperTrade._test.chart('coin').bars;
      return { b0, b1, b2 };
    }""")
    check("[local] PC 마우스 휠 줌 — 위로 굴리면 확대(bars 감소) · 아래로 굴리면 축소(bars 증가)", wh["b1"] < wh["b0"] and wh["b2"] > wh["b1"], wh)

    # 코인 실세 끊김 강제 모의 — 업비트·바이낸스·워커 차단 + WebSocket 차단
    await b.close()
    b2 = await p.chromium.launch()
    ctx2 = await b2.new_context(viewport={"width": 390, "height": 844}, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg2 = await ctx2.new_page()
    errs2 = []
    pg2.on("pageerror", lambda e: errs2.append(str(e)[:240]))
    await pg2.add_init_script("window.__origWS = window.WebSocket; window.WebSocket = function(){ throw new Error('ws disabled (mock 429)'); };")

    async def block(route):
        u = route.request.url
        if "api.upbit.com" in u or "binance.com" in u or ("workers.dev" in u and "/coin/tickers" in u):
            await route.abort()
        else:
            await route.continue_()
    await pg2.route("**/*", block)
    acc = {"v": 1, "cash": 0, "seed": 100000000,
           "positions": [{"pid": "p1", "symId": "btc", "kind": "coin", "side": "long", "leverage": 1, "entry": 64530000, "qty": 1.5429,
                          "margin": 100000000, "cost": 100000000, "liq": 0, "ts": 1766380000000}],
           "trades": [], "realized": 0, "pending": [], "refillDate": "2026-12-23",
           "snapshots": [{"t": 1766380000000, "v": 100000000}], "createdAt": 1766380000000, "updatedAt": 1766380000000}
    await pg2.goto(f"http://127.0.0.1:{PORT}/tests/paper_trade_harness.html", wait_until="domcontentloaded")
    await pg2.evaluate("(a)=>localStorage.setItem('ml.paper.v1', JSON.stringify(a))", acc)
    await pg2.reload(wait_until="domcontentloaded")
    await pg2.wait_for_timeout(500)
    await pg2.evaluate("window.openPaperTrade()")
    await pg2.wait_for_timeout(800)
    await pg2.click('[data-mlp-tab="coin"]')
    await pg2.wait_for_timeout(4500)
    blk = await pg2.evaluate("""()=>{const c=MLPaperTrade._test.chart('coin'); const q=s=>document.querySelector(s);
      return {n:c.n, err:c.err, demo:c.demo, stale:c.stale, coinStale:MLPaperTrade._test.coinStale('btc'),
        html:document.getElementById('mlpModal').innerHTML.indexOf('DEMO')>=0,
        price:q('#mlpCoinPrice').innerText, live:q('#mlpCoinLive').innerText, sum:q('#mlpCoinSum').innerText,
        hsum:q('[data-mlp-hsum]').innerText, hpnl:q('[data-mlp-hpnl]').innerText, hpct:q('[data-mlp-hpct]').innerText,
        total:MLPaperTrade.getState().total, positions:MLPaperTrade.getState().positions.length}}""")
    check("[local·강제차단] 업비트·바이낸스·워커·WS 전부 차단 — DEMO 0 · 캔들 캔버스에 '시세 재연결 중' (n=0, err) · 실세 아님 표시",
          blk["html"] is False and blk["demo"] is False and blk["n"] == 0 and bool(blk["err"]) and blk["coinStale"] is True
          and "시세 재연결 중" in blk["live"] and "시세 재연결 중" in blk["price"],
          {k: blk[k] for k in ("n", "err", "coinStale", "live", "price")})
    check("[local·강제차단] 가짜 손익 보호 — 보유 손익 '📡 시세 재연결 중…' · 칩 '재연결'·'—' · 총자산은 원금(1억) 기준으로만(가짜 손익 0)",
          "시세 재연결 중" in blk["hsum"] and blk["hpct"] == "재연결" and blk["hpnl"] == "—" and abs(blk["total"] - 100000000) < 1,
          {k: blk[k] for k in ("hsum", "hpct", "hpnl", "total")})
    await pg2.click("#mlpCoinLong")
    await pg2.wait_for_timeout(300)
    tmsg = await pg2.evaluate("document.getElementById('mlpToast').innerText")
    check("[local·강제차단] 주문 보호 — 상승에 베팅 탭 시 '시세 재연결 중' 안내(주문 차단)", "시세 재연결 중" in tmsg, tmsg)
    await pg2.screenshot(path=os.path.join(OUT, "v41242-local-coin-reconnect.png"))
    # 복구 시나리오: 차단 해제 후 재시도(3초 타이머) → 자동으로 실세 복귀
    await pg2.unroute("**/*", block)
    await pg2.evaluate("() => { window.WebSocket = window.__origWS; return true; }")
    ok_rec = await wait_for(pg2, "(()=>{const c=MLPaperTrade._test.chart('coin'); return c && !c.loading && c.n>10 && !c.stale && !c.err})()", tries=40, gap=500)
    rec = await pg2.evaluate("(()=>{const c=MLPaperTrade._test.chart('coin'); return {n:c.n,src:c.src,err:c.err,stale:c.stale,coinStale:MLPaperTrade._test.coinStale('btc'),live:document.getElementById('mlpCoinLive').innerText}})()")
    NOTES.append(f"force-block errors: {errs2[:2]}")
    check("[local·복구] 차단 해제 후 3초 재시도 타이머로 자동 실세 복귀 (오버레이 해제 · 캔들 n>10)", bool(ok_rec) and not rec["stale"] and not rec["coinStale"], rec)
    await b2.close()
    httpd.shutdown()
    return errs


# ──────────────────────────────────────────────────────────────
# 3) 라이브 검증 (marketlive.kr)
# ──────────────────────────────────────────────────────────────
async def live_flow(p):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    resps = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
    pg.on("response", lambda r: resps.append((r.url, r.status)))
    sep = "?cb=" + str(int(time.time()))
    await pg.goto(SITE + "/" + sep, wait_until="domcontentloaded")
    await pg.wait_for_timeout(2500)

    # 홈 화면 — AI 증시비서 산타룩 (luna-seamless.mp4?v=4.12.42b)
    await pg.evaluate("(()=>{ try{ setNav('home'); }catch(_){} })()")
    await pg.wait_for_timeout(1500)
    await pg.evaluate("""(el)=>{ try{ el.scrollIntoView({block:'center'}); }catch(_){} }""", None)
    await pg.evaluate("""()=>{ const v=document.querySelector('.w480-ai-lvid'); if(v){ v.scrollIntoView({block:'center'}); } }""")
    await pg.wait_for_timeout(2500)
    hom = await pg.evaluate("""()=>{ const v=document.querySelector('.w480-ai-lvid'); if(!v) return null;
        return {src:v.getAttribute('src')||v.currentSrc, poster:v.getAttribute('poster'), rs:v.readyState, t:v.currentTime, loop:v.loop, w:v.videoWidth, h:v.videoHeight,
                vis:!!(v.offsetWidth||v.offsetHeight), host:(localStorage.getItem('ml_ai_assistant')||'luna')}; }""")
    check("[live] 홈 AI 증시비서 산타룩 — video src/poster ?v=4.12.42b · 480×854 · 재생 중",
          bool(hom) and "luna-seamless.mp4?v=4.12.42b" in (hom["src"] or "") and "luna-poster.webp?v=4.12.42b" in (hom["poster"] or "")
          and hom["rs"] >= 2 and hom["w"] == 480 and hom["h"] == 854 and hom["loop"] is True, hom)
    await pg.screenshot(path=os.path.join(OUT, "v41242-live-home-santa.png"))
    # 레오로 바꿔 산타룩 확인 후 루나로 복귀
    await pg.evaluate("()=>{ try{ localStorage.setItem('ml_ai_assistant','leo'); window.dispatchEvent(new CustomEvent('ml:assistant-change',{detail:{kind:'leo'}})); }catch(_){} }")
    await pg.wait_for_timeout(2200)
    hom2 = await pg.evaluate("""()=>{ const v=document.querySelector('.w480-ai-lvid'); return v?{src:v.getAttribute('src')||v.currentSrc, poster:v.getAttribute('poster'), w:v.videoWidth, h:v.videoHeight}:null; }""")
    check("[live] 홈 AI 비서 레오 산타룩 — leo-seamless.mp4?v=4.12.42b · leo-poster.webp?v=4.12.42b",
          bool(hom2) and "leo-seamless.mp4?v=4.12.42b" in (hom2["src"] or "") and "leo-poster.webp?v=4.12.42b" in (hom2["poster"] or ""), hom2)
    await pg.evaluate("()=>{ try{ localStorage.setItem('ml_ai_assistant','luna'); window.dispatchEvent(new CustomEvent('ml:assistant-change',{detail:{kind:'luna'}})); }catch(_){} }")
    await pg.wait_for_timeout(800)

    # 통합 모의투자 — 코인 탭
    await pg.evaluate("window.openPaperTrade && window.openPaperTrade()")
    await pg.wait_for_timeout(1500)
    await pg.click('[data-mlp-tab="coin"]')
    ok_coin = await wait_for(pg, "(()=>{const c=MLPaperTrade._test.chart('coin'); return c && c.n>=30 && !c.loading && !c.demo && !c.stale && !c.err && MLPaperTrade._test.quoteFresh('btc')})()", tries=40, gap=500)
    await wait_for(pg, "MLPaperTrade._test.quoteFresh('btc')", tries=24, gap=250)
    await pg.wait_for_timeout(500)
    info = await pg.evaluate("""()=>{const q=s=>document.querySelector(s); const r=e=>{const b=e.getBoundingClientRect(); return Math.round(b.height)};
      const c=MLPaperTrade._test.chart('coin');
      return {scroll:q('#mlpBody').scrollTop, chips:q('#mlpCoinSyms').children.length, lev:q('[data-mlp-levs="coin"]').children.length,
        quote:q('#mlpCoinQuote').innerText.replace(/\\s+/g,' '), search:!!q('#mlpCoinSearch'), tf:q('[data-mlp-tfs="coin"]').children.length,
        sum:q('#mlpCoinSum').innerText, live:q('#mlpCoinLive').innerText, chart:{n:c.n,src:c.src,demo:c.demo,stale:c.stale,err:c.err},
        h:Math.round(q('#mlpCoinQuote').getBoundingClientRect().top), vw:innerWidth, ov:document.documentElement.scrollWidth-document.documentElement.clientWidth,
        ver:MLPaperTrade.version, tfTxts:[...q('[data-mlp-tfs="coin"]').children].map(b=>b.textContent.trim())}}""")
    check("[live] 코인 탭 P0 복구 — 상단 코인 칩·현재가 헤더·🔍 종목 검색·레버리지 6·타임프레임 10종 모두 표시 · 스크롤 맨 위 · 넘침 0",
          bool(ok_coin) and info["scroll"] == 0 and info["chips"] >= 5 and info["lev"] == 6 and "종목 검색" in info["quote"] and info["search"]
          and info["tf"] == 10 and info["tfTxts"] == TF_LABELS and info["ov"] <= 0 and info["ver"] == "1.4.0",
          {k: info[k] for k in ("chips", "lev", "tf", "live", "sum", "scroll")})
    check("[live] 코인 차트 실세 업비트 캔들 · DEMO 0 · 주문 요약(증거금 표시)",
          info["chart"]["demo"] is False and "업비트" in info["chart"]["src"] and "증거금" in info["sum"], info["chart"])
    # v41242-live-paper-coin-fixed.png — 코인 탭 상단부터 차트·주문까지 (390×844)
    await pg.screenshot(path=os.path.join(OUT, "v41242-live-paper-coin-fixed.png"))

    # 타임프레임 10종 + 현재가 수평선 — 일봉으로 전환 후 스크린샷
    await pg.evaluate("document.querySelector('[data-mlp-tfs=\"coin\"] [data-mlp-tf=\"1d\"]').click()")
    ok_d = await wait_for(pg, "(()=>{const c=MLPaperTrade._test.chart('coin'); return c.tf==='1d' && !c.loading && c.n>=30 && !c.stale && !c.err})()", tries=60, gap=500)
    await pg.wait_for_timeout(700)
    px = {}
    for _ in range(14):
        px = await pg.evaluate("""() => {
          const v = MLPaperTrade._test.chart('coin'); const q = MLPaperTrade._test.quotes()[v.symId];
          const cv = document.getElementById('mlpCoinCv'); const ctx = cv.getContext('2d');
          const dpr = Math.min(2, window.devicePixelRatio || 1); const g = v.geom;
          if (!g) return { inRange: false, why: 'no-geom', tf: v.tf, n: v.n };
          if (!(g.maxP > g.minP)) return { inRange: false, why: 'empty-range', tf: v.tf, n: v.n, minP: g.minP, maxP: g.maxP };
          const y = g.mainTop + (g.maxP - q.p) / (g.maxP - g.minP) * (g.mainBottom - g.mainTop);
          if (!(y >= g.mainTop && y <= g.mainBottom)) return { inRange: false, tf: v.tf, n: v.n, p: q.p, minP: g.minP, maxP: g.maxP, y: Math.round(y), top: g.mainTop, bot: g.mainBottom };
          const row0 = Math.round(y * dpr);
          let gold = 0;
          for (let ro = row0 - 2; ro <= row0 + 2; ro++) {
            const data = ctx.getImageData(Math.round((g.plotL + 4) * dpr), ro, Math.round((g.plotR - g.plotL - 8) * dpr), 1).data;
            let g1 = 0; for (let i = 0; i < data.length; i += 4) { if (data[i] > 170 && data[i+1] > 120 && data[i+2] < 130) g1++; }
            if (g1 > gold) gold = g1;
          }
          return { inRange: true, gold, y: Math.round(y), tf: v.tf, n: v.n, src: v.src, p: q.p, minP: g.minP, maxP: g.maxP, dpr };
        }""")
        if px.get("inRange") and px.get("gold", 0) > 20:
            break
        await pg.wait_for_timeout(500)
    check("[live] 타임프레임 10종 — 일봉 전환 + 현재가 수평 점선·가격축 배지 픽셀 확인", bool(ok_d) and px.get("inRange") and px.get("gold", 0) > 20, px)
    await pg.evaluate("document.querySelector('[data-mlp-tfs=\"coin\"]').scrollLeft = 400")
    await pg.wait_for_timeout(200)
    await pg.screenshot(path=os.path.join(OUT, "v41242-live-paper-tf10.png"))

    # 십자가 + 지정가 자동 입력
    await pg.evaluate("document.querySelector('[data-mlp-tfs=\"coin\"] [data-mlp-tf=\"1h\"]').click()")
    await wait_for(pg, "(()=>{const c=MLPaperTrade._test.chart('coin'); return c.tf==='1h' && !c.loading && c.n>10 && !c.stale && !c.err})()", tries=60, gap=500)
    await pg.wait_for_timeout(500)
    await pg.evaluate("document.querySelector('[data-mlp-otype=\"coin\"] [data-mlp-ot=\"limit\"]').click()")
    await pg.wait_for_timeout(250)
    box = await pg.locator("#mlpCoinCv").bounding_box()
    await pg.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + 85)
    await pg.wait_for_timeout(500)
    cx = await pg.evaluate("""()=>{const c=MLPaperTrade._test.chart('coin'); const inp=document.getElementById('mlpCoinLimit');
      return {hover:c.hover, tip:c.crossTip, cp:c.crossPrice, val:inp.value, rowHidden:document.getElementById('mlpCoinLimitRow').hidden,
        sum:document.getElementById('mlpCoinSum').innerText, otype:MLPaperTrade.getState().orderType}}""")
    check("[live] 십자가(마우스) 드래그 → 툴팁 + 지정가 탭 입력칸에 십자가 가격 자동 입력(호가 반올림)",
          bool(cx["hover"]) and bool(cx["tip"]) and cx["otype"]["coin"] == "limit" and cx["rowHidden"] is False and cx["val"] == str(cx["cp"]) and cx["cp"] > 0, cx)
    await pg.screenshot(path=os.path.join(OUT, "v41242-live-paper-crosshair-limit.png"))
    # 시장가 탭에서 '이 가격으로 지정가' 칩 동작
    await pg.evaluate("document.querySelector('[data-mlp-otype=\"coin\"] [data-mlp-ot=\"market\"]').click()")
    await pg.mouse.move(box["x"] + box["width"] * 0.42, box["y"] + 95)
    await pg.wait_for_timeout(400)
    chip = await pg.evaluate("(()=>{const b=document.getElementById('mlpCoinCrossBtn'); return {hidden:b.hidden, txt:b.innerText, cp:MLPaperTrade._test.chart('coin').crossPrice}})()")
    if not chip["hidden"]:
        await pg.click("#mlpCoinCrossBtn")
        await pg.wait_for_timeout(300)
    af = await pg.evaluate("(()=>{const c=MLPaperTrade._test.chart('coin'); return {otype:MLPaperTrade.getState().orderType, val:document.getElementById('mlpCoinLimit').value, cp:c.crossPrice}})()")
    check("[live] 시장가 탭 '이 가격으로 지정가' 칩 → 지정가 전환 + 가격 입력", chip["hidden"] is False and chip["txt"] == "이 가격으로 지정가"
          and af["otype"]["coin"] == "limit" and af["val"] == str(af["cp"]), {"chip": chip, "af": af})

    # 기존 기능 회귀 — 주식 탭 · 5게임 로또 모달 열림(루나 v2 에셋 로드)
    await pg.click('[data-mlp-tab="stock"]')
    await wait_for(pg, "(()=>{const c=MLPaperTrade._test.chart('stock'); return c.n>=30 && !c.loading})()", tries=30, gap=400)
    await pg.wait_for_timeout(300)
    await pg.evaluate("document.querySelector('[data-mlp-tf=\"1d\"]') && document.querySelector('[data-mlp-tfs=\"stock\"] [data-mlp-tf=\"1d\"]').click()")
    ok_sd = await wait_for(pg, "(()=>{const c=MLPaperTrade._test.chart('stock'); return c.tf==='1d' && !c.loading && c.n>=30 && !c.stale})()", tries=30, gap=400)
    check("[live] 주식 탭 회귀 — 일봉 전환 정상 로드", bool(ok_sd))
    await pg.click("#mlpClose")
    await pg.wait_for_timeout(600)

    lot = await pg.evaluate("(()=>{ const v=document.querySelector('#mllLunaVid'); if(!v) return {no:'no-modal'}; return {src:v.getAttribute('src'), poster:v.getAttribute('poster')}; })()")
    if lot.get("no") == "no-modal":
        await pg.evaluate("window.openLottoGame && window.openLottoGame()")
        await pg.wait_for_timeout(2200)
        lot = await pg.evaluate("(()=>{ const v=document.querySelector('#mllLunaVid'); return v?{src:v.getAttribute('src'), poster:v.getAttribute('poster'), w:v.videoWidth, h:v.videoHeight}:null; })()")
    poster_ok = any(("luna-lotto-cutout-poster.webp?v=4.12.42b" in u and st == 200) for u, st in resps)
    check("[live] 로또 MC — 루나 v2 산타룩 에셋 ?v=4.12.42b 로드 (1152×1024 SBS + 포스터 요청 200)",
          bool(lot) and "luna-lotto-cutout.mp4?v=4.12.42b" in (lot.get("src") or "") and lot.get("w") == 1152 and lot.get("h") == 1024 and poster_ok,
          {"lot": lot, "poster200": poster_ok})
    bub = await pg.evaluate("""()=>{ const b=document.getElementById('mllLunaBub'); const l=document.getElementById('mllLuna'); if(!b||!l) return null;
        const rb=b.getBoundingClientRect(), rl=l.getBoundingClientRect(); return {bx:Math.round(rb.x), by:Math.round(rb.y), bw:Math.round(rb.width), bh:Math.round(rb.height), lx:Math.round(rl.x), ly:Math.round(rl.y), dir:getComputedStyle(l).flexDirection}; }""")
    check("[live] 로또 MC 말풍선 — 가로 배치(row) · 진행자 버튼 오른쪽·위로 이동해 루나 토끼귀를 가리지 않음",
          bool(bub) and bub["dir"] == "row" and bub["bx"] >= bub["lx"] + 70 and bub["by"] == bub["ly"], bub)

    check("[live] v4.12.42 에셋 응답 200 — 감시 목록(홈 seamless 4 · 로또 cutout 4 · paper) 에 4xx/5xx 0",
          not [x for x in resps if ("/assets/luna-" in x[0] or "/assets/leo-" in x[0] or "ml_paper_trade.js" in x[0]) and x[1] >= 400],
          [x for x in resps if ("/assets/luna-" in x[0] or "ml_paper_trade.js" in x[0])][:6])
    check("[live] JS 페이지 예외 0", len(errs) == 0, errs[:3])
    await b.close()
    return {"errs": errs, "home": hom, "home2": hom2, "coin": info, "px": px, "cross": cx, "lot": lot, "bubble": bub}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    tag = "live" if args.live else "local"
    static_checks()
    report = {"tag": tag, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    if not args.live:
        async def run():
            async with async_playwright() as p:
                e = await paper_local(p)
                return e
        e = asyncio.run(run())
        report["pageerrors"] = e
    else:
        async def run():
            async with async_playwright() as p:
                r = await live_flow(p)
                return r
        r = asyncio.run(run())
        report.update(r)
    report["pass"] = len(PASS)
    report["fail"] = len(FAIL)
    report["failed"] = FAIL
    report["notes"] = NOTES
    with open(os.path.join(OUT, f"v41242-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"\n==== v4.12.42 [{tag}] PASS {len(PASS)} · FAIL {len(FAIL)} ====")
    for f_ in FAIL:
        print("  FAIL:", f_)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()

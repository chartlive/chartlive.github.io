#!/usr/bin/env python3
"""v4.12.5 검수 — 시각·데이터 P1 6건 + P2 핵심 5건 올클리어

정적:
  · 버전 4.12.5 (app·v480_widgets·v483_report·sw ml-v4.12.5·?v=4.12.5·manifest) · NOTICE_LATEST 4.12.5 + 공지 4개국어
  · 워커 v1.9.23 · /health site '4.12.5' · feats 死경로(plaza/admin·short·cftc) 제거
  · CSS: PC 2단 .d-col{display:block} · .hrow .h-nm display:block · .dram-h flex-wrap · .r-meta flex-wrap · 김프 카드 flex-wrap
  · app.js: fxSessionClosed(외환 글로벌 세션) · ovTitle/titleOpen/openEst 4개국어 · dateDotKst/whenLabel · dramChgTxt
브라우저 PC(1280×800):
  · 홈 김치프리미엄 카드 — 업비트 BTC·글로벌·환율·설명 문구 잘림(…) 0 (clientWidth == scrollWidth)
  · 해외 추정 카드 — 정규장이면 제목 '정규장 해외 추정 참고가' · 배지 '정규장 기준 추정' (현재 phase 와 일치)
  · FX·금·은 상태 배지 — fxSessionClosed(뉴욕 시각) 판정과 일치 (월요일 낮이면 '24시간')
  · 코인 상세 시트(BTC·ETH) + 삼성전자·나스닥100 선물 — 좌(.d-col-l)/우(.d-col-r) 2단(display:block, 겹침 0)
  · 차트 범례 날짜 2026.12.21 (점·슬래시 혼용 0) · 해 넘김 범위는 25.12.22 ~ 26.12.21 형식 (항셍 선물)
  · D램 등락률 — 부호 붙은 0.00% 없음 (0.00% 또는 ▲/▼ 실값)
브라우저 모바일(390×844):
  · 홈 매매동향 날짜 — 짧은 날짜(12.21) 표시 · 잘림 0 · 헤더 요소가 헤더 밖으로 넘치지 않음
  · 홈 실시간 속보 — .h-nm 말줄임(…) 적용 · NEW 배지와 겹침 0px (text right ≤ badge left)
  · 반도체 D램 헤더 — 제목 한 줄 · 메타 한 줄(단어 중간 줄바꿈 0)
  · 암호화폐 USDS 행 — 상태 배지 '24시간' 한 줄 (3줄 찢어짐 0) · 이상값 배지는 다음 줄로
  · FX 배지 · 해외 추정 카드 제목/배지 phase 일치
콘솔/JS 에러 0.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4125.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4125.py --live
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4125.py --local --live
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

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:900]) if detail != "" else ""))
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


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    wid = read("v480_widgets.js")
    rep = read("v483_report.js")
    sw = read("sw.js")
    idx = read("index.html")
    css = read("styles.css")
    wcss = read("v480_widgets.css")
    wrk = read("worker/index.js")
    man = read("manifest.json")
    wman = read("manifest.webmanifest")

    check("버전 4.12.5 — app·v480_widgets·v483_report·sw ml-v4.12.5·?v=4.12.5·manifest",
          "const VERSION = 'v4.12.5';" in app and "const VERSION = '4.12.5';" in wid
          and "var VERSION = '4.12.5';" in rep and "const VERSION = 'ml-v4.12.5';" in sw
          and 'app.js?v=4.12.5' in idx and '?v=4.12.4' not in idx
          and '?v=4.12.5' in man and '?v=4.12.5' in wman
          and '4.12.4' not in man and '4.12.4' not in wman,
          {"app": "v4.12.5" in app[:2000], "wid": "const VERSION = '4.12.5';" in wid,
           "rep": "var VERSION = '4.12.5';" in rep, "sw": "ml-v4.12.5" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.5 쿼리 · 이전 4.12.4 없음",
              "?v=4.12.5" in s and "4.12.4" not in s)
    check("sw.js v4.12.5 주석 · 캐시 ml-v4.12.5", "* v4.12.5:" in sw and "캐시 ml-v4.12.5" in sw)
    check("공지사항 NOTICE_LATEST 4.12.5 · v4.12.5 공지 4개국어 3줄",
          "const NOTICE_LATEST = '4.12.5';" in wid and 'ver: "v4.12.5"' in wid
          and "정규장 해외 추정 참고가" in app)

    # P1-1 · P1-2 · P1-3 · P1-4 · P1-5 · P2-3 CSS
    check("[P1-1] PC 2단 쿼리 .d-col{ display:block; min-width:0; }",
          ".d-col{ display:block; min-width:0; }" in css)
    check("[P1-2] 김프 카드 .w480-kc-rows flex-wrap (등분 그리드 제거)",
          ".w480-kc-rows{ display:flex; flex-wrap:wrap;" in wcss and ".w480-kc-rows{ display:grid;" not in wcss)
    check("[P1-3] .hrow .h-nm display:block (inline span ellipsis 무효 수정)",
          re.search(r"\.hrow \.h-nm\{\s*\n\s*display:block;", css) is not None)
    check("[P1-4] .dram-h flex-wrap + b/span nowrap",
          ".dram-h{ display:flex; flex-wrap:wrap;" in css and ".dram-h b{ flex:0 0 auto; white-space:nowrap;" in css
          and ".dram-h span{ margin-left:auto; white-space:nowrap;" in css)
    check("[P1-5] .r-meta flex-wrap + .r-state/.r-anom nowrap",
          ".r-meta{ display:flex; flex-wrap:wrap;" in css
          and ".r-meta .r-state, .r-meta .r-anom, .r-meta .badge, .r-meta .r-tk{ flex:0 0 auto; white-space:nowrap; }" in css)
    check("[P2-3] .hm-d-short / .hm-d-full 좁은 화면 전환 CSS",
          "#hTrendSec .hm-h .hm-date .hm-d-short{ display:none; }" in css
          and "#hTrendSec .hm-h .hm-date .hm-d-full{ display:none; }" in css)

    # P1-6 · P2-1 · P2-2 · P2-4 app.js
    check("[P1-6] fxSessionClosed + marketState FX 분기 (뉴욕 17:00 세션)",
          "function fxSessionClosed(t) {" in app and "if (fxSessionClosed(t)) return { on:false, label:'주말 휴장', cls:'closed' };" in app)
    check("[P1-6] ovTitle · titleOpen/openEst 4개국어 키",
          "function ovTitle(ph) {" in app
          and all(k in app for k in ("titleOpen: '정규장 해외 추정 참고가', openEst: '정규장 기준 추정'",
                                     "titleOpen: 'Regular-session overseas estimate', openEst: 'Regular-session estimate'",
                                     "titleOpen: '正规市海外推算参考价', openEst: '正规市基准推算'",
                                     "titleOpen: '通常取引の海外推定参考価格', openEst: '通常取引基準の推定'")))
    check("[P2-1] whenLabel day/week → dateDotKst (2026.12.21)",
          "function dateDotKst(ms, shortYear) {" in app
          and "if (k === 'day' || k === 'week') return dateDotKst(t);" in app
          and "${new Date(t).getFullYear()}.${md(t)}" not in app)
    check("[P2-2] syncChartFooter 해 넘김 연도 표기",
          "pa.y !== pb.y ? `${dateDotKst(a, true)} ~ ${dateDotKst(b, true)}`" in app)
    check("[P2-4] dramChgTxt/dramChgCls — 부호 붙은 0.00% 제거",
          "function dramChgTxt(chg) {" in app and "function dramChgCls(chg) {" in app
          and "r.chg > 0 ? '▲' : r.chg < 0 ? '▼' : '–'" not in app)

    # P2-5 worker
    check("[P2-5] 워커 v1.9.23 · site '4.12.5'",
          "v: '1.9.23', site: '4.12.5'" in wrk and "site: '4.12.3'" not in wrk)
    m = re.search(r"feats: \[([^\]]*)\]", wrk)
    feats = m.group(1) if m else ""
    check("[P2-5] feats 死경로(plaza/admin·short·cftc) 제거",
          m is not None and "'plaza/admin'" not in feats and "'short'" not in feats and "'cftc'" not in feats
          and "'plaza/posts'" in feats and "'report/live'" in feats, feats[:200])

    # ── 추가 요청(12:29 버튼 우측 상단 / 12:31 캔버스 최종 로고·PBoC 1·5년물) ──
    check("[버튼] 개미놀이터 도구 줄 우측 정렬 CSS · 첫 진입 3D 무대 📷 촬영 버튼 복구",
          ".w480-sp-row1 .w480-sp-tools{ margin-left:auto; }" in wcss and "placeCapBtn(W.cur);" in wid)
    check("[버튼] 차트 툴바 ⛶(.chartfs-top) · 📷·⛶ 우측 끝 순서 CSS",
          ".chartfs-top{" in css and ".chart-top:not(.ovstop) .chartfs-top{ order:3; }" in css
          and ".ovs-ctools .chartfs-top{ order:3; }" in css)
    check("[버튼] openSheet·ovref 템플릿 — #chartPort 가 #chartCap 바로 다음(ctype 밖)",
          app.count('id="chartCap" class="chartcap-first"') == 2
          and re.search(r'id="chartCap"[^\n]*\n\s*<button type="button" id="chartPort" class="cfull chartfs-top"', app) is not None)
    check("[로고] 캔버스 마크 = 최종 아이콘(icons/icon-192.png) 이미지 · capLogo 원형 배지 제거",
          "ML_MARK_IMG.src = '/icons/icon-192.png';" in wid
          and "g.drawImage(ML_MARK_IMG, x0, y0, d, d);" in wid
          and "window.__ML_MARK(ctx, x + 10.5, y + 10.5, 9.0, false);" in app)
    check("[일정] PBoC 대출우대금리 만기 구분 — invTermOf/calTermTxt + calTitle 접미",
          "function invTermOf(v) {" in app and "function calTermTxt(n) {" in app
          and "term: invTermOf(v)," in app)


# ══════════════════════════ 브라우저 검사 ══════════════════════════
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
        await pg.evaluate("() => { document.querySelectorAll('.w480-albanner').forEach(e => e.remove()); }")
        await pg.wait_for_timeout(150)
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
    pg.on("response", lambda r: bad.append((r.status, r.url))
          if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url) else None)


async def pc_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", user_agent=UA_PC)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.5'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_function("() => !!document.querySelector('#view-home')", timeout=30000)
    await pg.wait_for_timeout(6000)
    ver = await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")
    check(f"[{tag}] PC 페이지 로드 — VERSION {ver}", ver == "v4.12.5")

    # ── P1-2 PC 홈 김치프리미엄 카드 잘림 0 ──
    kc = await pg.evaluate("""() => {
      const k = document.querySelector('.w480-kc'); if (!k) return null;
      k.scrollIntoView({block:'center'});
      const q = (s) => k.querySelector(s);
      const inf = (e) => e ? { text: e.textContent.trim(), cw: e.clientWidth, sw: e.scrollWidth, ch: e.clientHeight,
                                sh: e.scrollHeight, ws: getComputedStyle(e).whiteSpace, ov: getComputedStyle(e).overflow,
                                to: getComputedStyle(e).textOverflow } : null;
      return { upbit: inf(q('.w480-kc-upbit')), global: inf(q('.w480-kc-global')), fx: inf(q('.w480-kc-fx')),
               small: inf(q('.w480-hd-t small')) };
    }""")
    ok_kc = bool(kc) and all(kc[k] and kc[k]["sw"] <= kc[k]["cw"] and kc[k]["ov"] != "hidden"
                             for k in ("upbit", "global", "fx"))
    ok_small = bool(kc and kc["small"] and kc["small"]["sw"] <= kc["small"]["cw"] and kc["small"]["ov"] != "hidden")
    check(f"[{tag}] [P1-2] PC 김프 카드 — 업비트 BTC '{kc['upbit']['text'] if kc else ''}' 등 잘림 0 (sw≤cw)",
          ok_kc, kc)
    check(f"[{tag}] [P1-2] PC 김프 카드 — 설명 문구 잘림 0 (white-space {kc['small']['ws'] if kc else ''})",
          ok_small, kc["small"] if kc else None)
    await dismiss_transient(pg)
    if is_live:
        await shot(pg, os.path.join(OUT, "v4125-live-pc-kimp.png"))
    else:
        await shot(pg, os.path.join(OUT, "v4125-local-pc-kimp.png"))

    # ── P1-6 해외 추정 카드 제목·배지 phase 일치 ──
    ov = await pg.evaluate("""() => {
      const c = document.querySelector('#hOvWrap .ovcard') || document.querySelector('.ovcard'); if (!c) return null;
      const ph = ovPhase();
      return { ti: (c.querySelector('.ov-ti') || {}).textContent || '', ph: ph.key, phLabel: (c.querySelector('.ov-ph') || {}).textContent || '',
               badges: [...c.querySelectorAll('.ov-badge')].map(x => x.textContent), phase: ph,
               expTitle: ovTitle(ph), expEst: ovS(ph.weekend ? 'weekendEst' : ph.key === 'open' ? 'openEst' : 'nightEst') };
    }""")
    ok_ov = (ov is not None and ov["ti"] == ov["expTitle"] and ov["expEst"] in ov["badges"]
             and (ov["ph"] != "open" or (ov["ti"] == "정규장 해외 추정 참고가" and "정규장 기준 추정" in ov["badges"])))
    check(f"[{tag}] [P1-6] 해외 추정 카드 — phase '{ov['ph'] if ov else ''}' · 제목 '{ov['ti'] if ov else ''}' · 배지 {ov['badges'] if ov else ''}",
          ok_ov, ov)

    # ── P1-6 FX·금·은 상태 판정 + fxSessionClosed 단위 검증 ──
    fx = await pg.evaluate("""() => {
      const out = {};
      for (const id of ['usdkrw', 'gold', 'silver']) { const it = itemById(id); out[id] = it ? marketState(it) : null; }
      out.unit = [{dow:0,mins:16*60},{dow:0,mins:17*60},{dow:5,mins:16*60},{dow:5,mins:17*60},{dow:6,mins:600},{dow:1,mins:600}]
        .map(t => fxSessionClosed(t));
      const t = tzClock('America/New_York');
      out.ny = t; out.expClosed = fxSessionClosed(t);
      return out;
    }""")
    ok_fx = (fx["unit"] == [True, False, False, True, True, False]
             and all(fx[k] and fx[k]["label"] == ("주말 휴장" if fx["expClosed"] else "24시간") for k in ("usdkrw", "gold", "silver")))
    check(f"[{tag}] [P1-6] FX·금·은 상태 — 뉴욕 {fx['ny']['dow']}요일 {fx['ny']['mins'] // 60:02d}:{fx['ny']['mins'] % 60:02d} 기준 "
          f"=> {fx['usdkrw']['label'] if fx['usdkrw'] else None} · 단위검증 {fx['unit']}", ok_fx, fx)

    # ── P1-1 PC 상세 시트 2단 (BTC·ETH·삼성전자·나스닥100) ──
    for sid in ("btc", "eth", "samsung", "nqf"):
        try:
            await pg.evaluate("(id) => openSheet(id)", sid)
        except Exception as ex:
            check(f"[{tag}] [P1-1] PC {sid} 시트 열기", False, str(ex)); continue
        await pg.wait_for_timeout(3500)
        sh = await pg.evaluate("""() => {
          const sh = document.querySelector('#sheet');
          const g = (sel) => { const e = sh.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect();
            return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), disp: getComputedStyle(e).display }; };
          const L = g('.d-col-l'), R = g('.d-col-r');
          const inside = (a, c) => !!a && !!c && a.x >= c.x - 1 && a.x + a.w <= c.x + c.w + 1 && a.y >= c.y - 1;
          return { L, R, price: g('.d-price'), chart: g('.chartcard'), ai: g('.aicard'), stats: g('.stats'), trend: g('#dTrend'),
                   curtabs: g('#curTabs'),
                   ok: !!L && !!R && L.disp === 'block' && R.disp === 'block' && R.x >= L.x + L.w - 1
                       && inside(g('.d-price'), L) && inside(g('.chartcard'), L) && inside(g('.aicard'), R)
                       && inside(g('.stats'), R) };
        }""")
        check(f"[{tag}] [P1-1] PC {sid} 상세 시트 — 좌(x{sh['L']['x'] if sh['L'] else '-'} w{sh['L']['w'] if sh['L'] else '-'})/"
              f"우(x{sh['R']['x'] if sh['R'] else '-'} w{sh['R']['w'] if sh['R'] else '-'}) 2단 · price·chart 좌 · AI·stats 우",
              sh["ok"], sh)
        if sid == "btc":
            await shot(pg, os.path.join(OUT, f"v4125-{'live' if is_live else 'local'}-pc-btc.png"))
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(500)

    # ── P2-1 · P2-2 차트 날짜/범위 ──
    await pg.evaluate("() => openSheet('hsif')")
    await pg.wait_for_timeout(4500)
    hsi = await pg.evaluate("""() => {
      const sh = document.querySelector('#sheet');
      const c = CH.candles && CH.candles[CH.candles.length - 1];
      return { legend: (sh.querySelector('#chartLegend') || {}).textContent || '',
               rangeTxt: (sh.querySelector('#chartRange') || {}).textContent || '',
               exp: c ? dateDotKst(c.t) : '' };
    }""")
    ok_p1 = bool(hsi["legend"].startswith(hsi["exp"])) and "/" not in hsi["legend"].split("시가")[0].split("종가")[0]
    ok_p2 = re.match(r"^\d{2}\.\d{2}\.\d{2} ~ \d{2}\.\d{2}\.\d{2}$", hsi["rangeTxt"]) is not None
    check(f"[{tag}] [P2-1] 차트 범례 날짜 '{hsi['legend'][:22]}' — 2026.12.21 형식(점·슬래시 혼용 0)", ok_p1, hsi)
    check(f"[{tag}] [P2-2] 항셍 선물 차트 범위 '{hsi['rangeTxt']}' — 해 넘김 연도 표기(YY.MM.DD ~ YY.MM.DD)", ok_p2, hsi)
    if is_live:
        await shot(pg, os.path.join(OUT, "v4125-live-pc-hsif-range.png"))
    else:
        await shot(pg, os.path.join(OUT, "v4125-local-pc-hsif-range.png"))
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(500)

    # ── P2-4 D램 부호 정리 ──
    await pg.evaluate("() => { setNav('market'); selectTab('semi'); }")
    await pg.wait_for_timeout(2600)
    dram = await pg.evaluate("""() => [...document.querySelectorAll('.dram-c')].map(e => e.textContent.trim())""")
    bad_chg = [x for x in dram if re.match(r"^[▲▼–-]\s*0\.00%$", x)]
    check(f"[{tag}] [P2-4] D램 등락률 {len(dram)}행 — 부호 붙은 0.00% {len(bad_chg)}건 · 0.00% {dram.count('0.00%')}건",
          len(dram) > 0 and len(bad_chg) == 0, {"dram": dram[:20]})

    # ── FX·금 탭 상태 배지 ──
    await pg.evaluate("() => selectTab('fx')")
    await pg.wait_for_timeout(1400)
    fxt = await pg.evaluate("""() => [...document.querySelectorAll('#list .row')].slice(0, 8).map(r => r.querySelector('.r-state')?.textContent.trim())""")
    exp = "주말 휴장" if fx["expClosed"] else "24시간"
    check(f"[{tag}] [P1-6] FX 탭 상태 배지 전 행 '{exp}'", len(fxt) > 0 and all(x == exp for x in fxt), fxt)

    # ── 추가: 오늘의 글로벌 증시 요약 캡처 — 최종 로고·PBoC 1년/5년물 ──
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(1500)
    calp = await pg.evaluate("""() => {
      const evs = (CAL.data || []).filter(e => (calTitle(e) || '').includes('대출우대'));
      const dom = [...document.querySelectorAll('#hCal .hrow .h-nm')].map(e => e.textContent);
      return { pbo: evs.map(e => ({ term: e.term, title: calTitle(e), act: e.actual })), dom };
    }""")
    terms = sorted([e["term"] for e in calp["pbo"]])
    ok_pbo = (terms == [1, 5] and any("(5년물)" in e["title"] for e in calp["pbo"])
              and any("(1년물)" in e["title"] for e in calp["pbo"])
              and any("(5년물)" in t for t in calp["dom"]) and any("(1년물)" in t for t in calp["dom"]))
    check(f"[{tag}] [일정] 홈 오늘 주요 일정 — PBoC 대출우대금리 (5년물)/(1년물) 구분", ok_pbo, calp)
    capimg = await pg.evaluate("""() => { try { const o = capHomeImage(); if (!o) return null;
      const cv = o.cv; return { w: cv.width, h: cv.height, url: cv.toDataURL('image/png') }; } catch (e) { return { err: String(e) }; } }""")
    cap_path = os.path.join(OUT, f"v4125-{'live' if is_live else 'local'}-summary-capture.png")
    ok_cap = bool(capimg and capimg.get("url"))
    if ok_cap:
        import base64
        with open(cap_path, "wb") as f:
            f.write(base64.b64decode(capimg["url"].split(",", 1)[1]))
    check(f"[{tag}] [로고] 오늘의 글로벌 증시 요약 캡처 — {capimg['w'] if capimg else 0}×{capimg['h'] if capimg else 0} 저장",
          ok_cap and capimg["w"] >= 800, cap_path if ok_cap else capimg)

    # ── 추가: 개미놀이터 3D — 도구 줄·📷 촬영 버튼 우측 상단 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(3800)
    g3 = await pg.evaluate("""() => {
      const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); const cs = getComputedStyle(e);
        return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right), b: Math.round(b.bottom),
                 vis: b.width > 0 && b.height > 0 && cs.display !== 'none' && cs.visibility !== 'hidden' }; };
      const w = document.querySelector('#view-extra .w480-sp-world'); if (!w) return null;
      const bar = w.querySelector('.w480-sp-bar'), tools = w.querySelector('.w480-sp-tools');
      const fs = w.querySelector('.w480-pr-fsbtn'), cap = w.querySelector('.w480-cap-instage');
      const pane = [...w.querySelectorAll('.w480-sp-pane')].find(p => { const b = p.getBoundingClientRect(); return b.width > 0 && b.height > 0; });
      const stage = pane ? pane.querySelector('.w480-pr-3d') : null;
      const inter = (a, b) => a && b ? Math.max(0, Math.min(a.r, b.r) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.b, b.b) - Math.max(a.y, b.y)) : 0;
      const rb = R(bar), rt = R(tools), rf = R(fs), rc = R(cap), rs = R(stage);
      return { bar: rb, tools: rt, fs: rf, cap: rc, stage: rs,
               okTools: !!(rb && rt && rt.r >= rb.r - 16 && rt.x > rb.x + rb.w * 0.5),
               okCap: !!(rc && rs && rc.vis && rc.r >= rs.r - 20 && rc.x >= rs.x && rc.r <= rs.r && rc.y >= rs.y && rc.y <= rs.y + 45 && rc.b <= rs.b),
               fsCapOverlap: inter(rf, rc), fsInRight: !!(rf && rt && rf.x >= rt.x && rf.r <= rt.r) };
    }""")
    ok3 = bool(g3 and g3["okTools"] and g3["okCap"] and g3["fsInRight"] and g3["fsCapOverlap"] == 0)
    check(f"[{tag}] [버튼] 개미놀이터 PC — 도구 줄(⛶) 우측 상단(x{g3['tools']['x'] if g3 and g3['tools'] else '-'}..r{g3['tools']['r'] if g3 and g3['tools'] else '-'}) · "
          f"3D 무대 📷 우측 상단(x{g3['cap']['x'] if g3 and g3['cap'] else '-'}..r{g3['cap']['r'] if g3 and g3['cap'] else '-'}, y{g3['cap']['y'] if g3 and g3['cap'] else '-'}) · 겹침 {g3['fsCapOverlap'] if g3 else '-'}px²",
          ok3, g3)
    await pg.evaluate("() => { const w = document.querySelector('#view-extra .w480-sp-world'); const b = w && w.querySelector('.w480-sp-bar'); if (b) { const m = document.querySelector('#main'); m.scrollTop = Math.max(0, b.getBoundingClientRect().top + m.scrollTop - 110); } }")
    await pg.wait_for_timeout(350)
    await shot(pg, os.path.join(OUT, f"v4125-{'live' if is_live else 'local'}-3d-topright.png"))

    # ── 추가: 상세 차트 툴바 — 📷·⛶ 우측 상단 (홈에서 연 대형 시트) ──
    await pg.evaluate("() => { setNav('home'); }")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => openSheet('btc')")
    await pg.wait_for_timeout(3500)
    tb = await pg.evaluate("""() => {
      const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect();
        return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right), b: Math.round(b.bottom) }; };
      const sh = document.querySelector('#sheet');
      const top = sh.querySelector('.chart-top'), cap = sh.querySelector('#chartCap'), port = sh.querySelector('#chartPort'),
            ctype = sh.querySelector('#chartType'), close = sh.querySelector('#sheetClose');
      const t = R(top), rc = R(cap), rp = R(port), ry = R(ctype), rx = R(close);
      const inter = (a, b) => a && b ? Math.max(0, Math.min(a.r, b.r) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.b, b.b) - Math.max(a.y, b.y)) : 0;
      return { top: t, cap: rc, port: rp, ctype: ry, close: rx,
               ok: !!(t && rc && rp && Math.abs(rp.r - t.r) <= 3 && rc.r <= rp.x + 1 && rp.y >= t.y - 1 && rp.b <= t.b + 1),
               overlaps: inter(rc, rx) + inter(rp, rx) + inter(rc, rp) };
    }""")
    oktb = bool(tb and tb["ok"] and tb["overlaps"] == 0)
    check(f"[{tag}] [버튼] 상세 차트 툴바 PC — 📷(r{tb['cap']['r'] if tb else '-'})·⛶(r{tb['port']['r'] if tb else '-'}) = 툴바 우측 끝(r{tb['top']['r'] if tb else '-'}) · "
          f"X 버튼 겹침 0px²", oktb, tb)
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(400)

    check(f"[{tag}] PC JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad, {"errs": errs[:5], "bad": bad[:5]})
    await ctx.close()
    await b.close()


async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                              has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.5'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(7000)
    ver = await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")
    check(f"[{tag}] 모바일 페이지 로드 — VERSION {ver}", ver == "v4.12.5")

    # ── P2-3 모바일 홈 매매동향 날짜 + P1-3 실시간 속보 ──
    hm = await pg.evaluate("""() => {
      const hdr = document.querySelector('#hTrendSec .hm-h');
      const date = document.querySelector('#hTrendDate');
      const full = date ? date.querySelector('.hm-d-full') : null, short = date ? date.querySelector('.hm-d-short') : null;
      const visTxt = (e) => e && getComputedStyle(e).display !== 'none' ? e.textContent.trim() : '';
      const hr = hdr.getBoundingClientRect();
      const kids = [...hdr.children].map(c => { const r = c.getBoundingClientRect();
        return { cls: c.className || c.id, l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width), disp: getComputedStyle(c).display }; });
      const over = kids.filter(k => k.disp !== 'none' && (k.r > hr.right + 1 || k.l < hr.left - 1));
      const news = [...document.querySelectorAll('#hNews .hrow')].map(r => {
        const nm = r.querySelector('.h-nm'), nb = r.querySelector('.h-new'), main = r.querySelector('.h-main');
        if (!nm) return null;
        const cs = getComputedStyle(nm);
        const a = nm.getBoundingClientRect(), m = main.getBoundingClientRect(), nbb = nb ? nb.getBoundingClientRect() : null;
        return { text: nm.textContent.slice(0, 30), disp: cs.display, ov: cs.overflow, to: cs.textOverflow, ws: cs.whiteSpace,
                 cw: nm.clientWidth, sw: nm.scrollWidth, nmRight: Math.round(a.right), mainRight: Math.round(m.right),
                 badgeLeft: nbb ? Math.round(nbb.left) : null, gap: nbb ? Math.round(nbb.left - m.right) : null };
      });
      return { hdrW: Math.round(hr.width), hdrR: Math.round(hr.right), kids, over,
               dateTxt: visTxt(full) + visTxt(short), dateShort: visTxt(short), dateFull: visTxt(full),
               dateCW: date.clientWidth, dateSW: date.scrollWidth, news };
    }""")
    ok_date = (hm["dateShort"] != "" and re.match(r"^\d{2}\.\d{2}$", hm["dateShort"]) is not None
               and hm["dateFull"] == "" and hm["dateCW"] >= hm["dateSW"] and not hm["over"])
    check(f"[{tag}] [P2-3] 모바일 홈 매매동향 날짜 '{hm['dateTxt']}' · 잘림 0 · 헤더 넘침 {len(hm['over'])}",
          ok_date, {"kids": hm["kids"], "over": hm["over"], "dateCW": hm["dateCW"], "dateSW": hm["dateSW"]})
    ok_news = all(n and n["disp"] == "block" and n["to"] == "ellipsis" and n["gap"] is not None and n["gap"] >= 0
                  and n["nmRight"] <= n["badgeLeft"] for n in hm["news"]) and len(hm["news"]) > 0
    check(f"[{tag}] [P1-3] 모바일 홈 실시간 속보 {len(hm['news'])}행 — 말줄임(…) block · NEW 배지 겹침 0px",
          ok_news, hm["news"])
    await dismiss_transient(pg)
    # 속보 카드(말줄임+NEW 배지) — 요청된 파일명 v4125-*-mob-news.png
    await pg.evaluate("() => document.querySelector('#hNewsSec').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(350)
    await shot(pg, os.path.join(OUT, f"v4125-{'live' if is_live else 'local'}-mob-news.png"))
    # 매매동향 헤더 날짜(12.21)
    await pg.evaluate("() => document.querySelector('#hTrendSec').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(350)
    await shot(pg, os.path.join(OUT, f"v4125-{'live' if is_live else 'local'}-mob-trend-date.png"))

    # ── P1-4 모바일 반도체 D램 헤더 ──
    await pg.evaluate("() => { setNav('market'); selectTab('semi'); }")
    await pg.wait_for_timeout(2600)
    await dismiss_transient(pg)
    msemi = await pg.evaluate("""() => {
      const h = document.querySelector('.dram-h');
      const sh = document.querySelector('.dram-sh');
      const line = (e) => { if (!e) return null; const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
        return { h: Math.round(r.height), w: Math.round(r.width), ws: cs.whiteSpace, txt: e.textContent.trim() }; };
      const kids = h ? [...h.children].map(c => { const r = c.getBoundingClientRect();
        return { tag: c.tagName, txt: c.textContent.trim().slice(0, 40), l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), h: Math.round(r.height), ws: getComputedStyle(c).whiteSpace }; }) : [];
      const hr = h ? h.getBoundingClientRect() : null;
      return { h: line(h), sh: line(sh), kids, hRight: hr ? Math.round(hr.right) : 0 };
    }""")
    bt = next((k for k in msemi["kids"] if k["tag"] == "B"), None)
    sp = next((k for k in msemi["kids"] if k["tag"] == "SPAN"), None)
    ok_semi = bool(bt and sp and bt["h"] <= 24 and sp["h"] <= 22 and sp["r"] <= msemi["hRight"] + 1
                   and bt["ws"] == "nowrap" and sp["ws"] == "nowrap")
    check(f"[{tag}] [P1-4] 모바일 반도체 D램 헤더 — 제목 '{bt['txt'] if bt else ''}'(h{bt['h'] if bt else '-'}) 한 줄 · "
          f"메타(h{sp['h'] if sp else '-'}) 한 줄", ok_semi, msemi)
    await pg.evaluate("() => document.querySelector('.dram-h')?.scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(350)
    await shot(pg, os.path.join(OUT, f"v4125-{'live' if is_live else 'local'}-mob-semi.png"))

    # ── P1-5 모바일 암호화폐 USDS 행 ──
    await pg.evaluate("() => selectTab('coin')")
    await pg.wait_for_timeout(2600)
    await dismiss_transient(pg)
    mcoin = await pg.evaluate("""() => {
      const rows = [...document.querySelectorAll('#list .row')];
      const target = rows.find(r => (r.querySelector('.r-name')?.textContent || '').includes('유에스디에스')) || rows[1];
      if (!target) return null;
      const meta = target.querySelector('.r-meta');
      const kids = [...meta.children].filter(c => c.offsetParent).map(c => { const r = c.getBoundingClientRect();
        return { cls: c.className, txt: c.textContent.trim().slice(0, 14), w: Math.round(r.width), h: Math.round(r.height), l: Math.round(r.left), t: Math.round(r.top) }; });
      return { nm: target.querySelector('.r-name')?.textContent.trim(), metaH: Math.round(meta.getBoundingClientRect().height), kids };
    }""")
    st = next((k for k in (mcoin["kids"] if mcoin else []) if "r-state" in k["cls"]), None)
    an = next((k for k in (mcoin["kids"] if mcoin else []) if "r-anom" in k["cls"]), None)
    ok_usds = bool(st and st["txt"] == "24시간" and st["h"] <= 20 and st["w"] >= 30
                   and all(k["h"] <= 20 for k in mcoin["kids"]))
    check(f"[{tag}] [P1-5] 모바일 코인 USDS 행 — 상태 배지 '{st['txt'] if st else ''}' w{st['w'] if st else '-'}×h{st['h'] if st else '-'}(한 줄) · "
          f"이상값 배지 {'다음 줄' if an and st and an['t'] > st['t'] else '같은 줄'}", ok_usds, mcoin)
    await pg.evaluate("""() => { [...document.querySelectorAll('#list .row')].find(r => (r.querySelector('.r-name')?.textContent || '').includes('유에스디에스'))?.scrollIntoView({block:'center'}); }""")
    await pg.wait_for_timeout(400)
    await shot(pg, os.path.join(OUT, f"v4125-{'live' if is_live else 'local'}-mob-usds.png"))

    # ── P1-6 모바일 FX 탭 상태 + 해외 추정 카드 ──
    await pg.evaluate("() => selectTab('fx')")
    await pg.wait_for_timeout(1600)
    await dismiss_transient(pg)
    mfx = await pg.evaluate("""() => {
      const states = [...document.querySelectorAll('#list .row')].slice(0, 8).map(r => r.querySelector('.r-state')?.textContent.trim());
      const t = tzClock('America/New_York');
      return { states, expClosed: fxSessionClosed(t), exp: fxSessionClosed(t) ? '주말 휴장' : '24시간' };
    }""")
    check(f"[{tag}] [P1-6] 모바일 FX 탭 상태 배지 전 행 '{mfx['exp']}'",
          len(mfx["states"]) > 0 and all(x == mfx["exp"] for x in mfx["states"]), mfx)
    if is_live:
        await shot(pg, os.path.join(OUT, "v4125-live-fx-status.png"))
    else:
        await shot(pg, os.path.join(OUT, "v4125-local-fx-status.png"))

    await pg.evaluate("() => selectTab('stk')")
    await pg.wait_for_timeout(2200)
    mov = await pg.evaluate("""() => {
      const c = document.querySelector('#stkOvWrap .ovcard') || document.querySelector('.ovcard'); if (!c) return null;
      const ph = ovPhase();
      return { ti: (c.querySelector('.ov-ti') || {}).textContent || '', ph: ph.key, phLabel: (c.querySelector('.ov-ph') || {}).textContent || '',
               badges: [...c.querySelectorAll('.ov-badge')].map(x => x.textContent), expTitle: ovTitle(ph),
               expEst: ovS(ph.weekend ? 'weekendEst' : ph.key === 'open' ? 'openEst' : 'nightEst') };
    }""")
    ok_mov = (mov is not None and mov["ti"] == mov["expTitle"] and mov["expEst"] in mov["badges"]
              and (mov["ph"] != "open" or (mov["ti"] == "정규장 해외 추정 참고가" and "정규장 기준 추정" in mov["badges"])))
    check(f"[{tag}] [P1-6] 모바일 해외 추정 카드 — phase '{mov['ph'] if mov else ''}' · 제목 '{mov['ti'] if mov else ''}' · 배지 {mov['badges'] if mov else ''}",
          ok_mov, mov)

    check(f"[{tag}] 모바일 JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad, {"errs": errs[:5], "bad": bad[:5]})
    await ctx.close()
    await b.close()


async def mobile_extra(p, base, tag, is_live):
    """모바일 추가 검사 — 개미놀이터 3D 버튼 우측 상단 · 상세/해외추정 차트 툴바 · 요약 캡처 PBoC"""
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                              has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_timeout(7000)
    # 홈 요약 캡처(PBoC)
    calp = await pg.evaluate("""() => { const evs = (CAL.data || []).filter(e => (calTitle(e) || '').includes('대출우대'));
      return evs.map(e => calTitle(e)); }""")
    check(f"[{tag}] [일정] 모바일 홈 — PBoC 대출우대금리 (5년물)/(1년물) {' · '.join(calp)}",
          any("(5년물)" in t for t in calp) and any("(1년물)" in t for t in calp), calp)
    # 개미놀이터 3D
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(3800)
    g3 = await pg.evaluate("""() => {
      const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); const cs = getComputedStyle(e);
        return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right), b: Math.round(b.bottom),
                 vis: b.width > 0 && b.height > 0 && cs.display !== 'none' && cs.visibility !== 'hidden' }; };
      const w = document.querySelector('#view-extra .w480-sp-world'); if (!w) return null;
      const bar = w.querySelector('.w480-sp-bar'), tools = w.querySelector('.w480-sp-tools');
      const fs = w.querySelector('.w480-pr-fsbtn'), cap = w.querySelector('.w480-cap-instage');
      const pane = [...w.querySelectorAll('.w480-sp-pane')].find(p => { const b = p.getBoundingClientRect(); return b.width > 0 && b.height > 0; });
      const stage = pane ? pane.querySelector('.w480-pr-3d') : null;
      const inter = (a, b) => a && b ? Math.max(0, Math.min(a.r, b.r) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.b, b.b) - Math.max(a.y, b.y)) : 0;
      const rb = R(bar), rt = R(tools), rf = R(fs), rc = R(cap), rs = R(stage);
      return { bar: rb, tools: rt, fs: rf, cap: rc, stage: rs,
               okTools: !!(rb && rt && rt.r >= rb.r - 16 && rt.x > rb.x + rb.w * 0.5),
               okCap: !!(rc && rs && rc.vis && rc.r >= rs.r - 20 && rc.x >= rs.x && rc.r <= rs.r && rc.y >= rs.y && rc.y <= rs.y + 45 && rc.b <= rs.b),
               fsCapOverlap: inter(rf, rc), fsInRight: !!(rf && rt && rf.x >= rt.x && rf.r <= rt.r) };
    }""")
    ok3 = bool(g3 and g3["okTools"] and g3["okCap"] and g3["fsInRight"] and g3["fsCapOverlap"] == 0)
    check(f"[{tag}] [버튼] 개미놀이터 모바일 — 도구 줄(⛶) 우측(x{g3['tools']['x'] if g3 and g3['tools'] else '-'}..r{g3['tools']['r'] if g3 and g3['tools'] else '-'}) · "
          f"3D 무대 📷 우측 상단(x{g3['cap']['x'] if g3 and g3['cap'] else '-'}..r{g3['cap']['r'] if g3 and g3['cap'] else '-'}, y{g3['cap']['y'] if g3 and g3['cap'] else '-'}) · 겹침 {g3['fsCapOverlap'] if g3 else '-'}px²",
          ok3, g3)
    await pg.evaluate("() => { const w = document.querySelector('#view-extra .w480-sp-world'); const b = w && w.querySelector('.w480-sp-bar'); if (b) { const m = document.querySelector('#main'); m.scrollTop = Math.max(0, b.getBoundingClientRect().top + m.scrollTop - 100); } }")
    await pg.wait_for_timeout(350)
    await shot(pg, os.path.join(OUT, f"v4125-{'live' if is_live else 'local'}-mob-3d-topright.png"))
    # 상세 차트 툴바 모바일
    await pg.evaluate("() => { setNav('market'); selectTab('stk'); }")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => openSheet('samsung')")
    await pg.wait_for_timeout(3500)
    tb = await pg.evaluate("""() => {
      const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect();
        return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right), b: Math.round(b.bottom) }; };
      const sh = document.querySelector('#sheet');
      const top = sh.querySelector('.chart-top'), tf = sh.querySelector('.tfsel'), cap = sh.querySelector('#chartCap'), port = sh.querySelector('#chartPort');
      const t = R(top), rtf = R(tf), rc = R(cap), rp = R(port);
      return { top: t, tf: rtf, cap: rc, port: rp,
               ok: !!(t && rc && rp && rtf && Math.abs(rp.r - t.r) <= 3 && rp.y <= rtf.y + 6 && rp.b <= rtf.b + 6 && rc.r <= rp.x + 1) };
    }""")
    check(f"[{tag}] [버튼] 상세 차트 툴바 모바일 — 1행 끝 [📷 x{tb['cap']['x'] if tb else '-'}..r{tb['cap']['r'] if tb else '-'}][⛶ x{tb['port']['x'] if tb else '-'}..r{tb['port']['r'] if tb else '-'}] "
          f"(툴바 우측 끝 r{tb['top']['r'] if tb else '-'})", bool(tb and tb["ok"]), tb)
    await shot(pg, os.path.join(OUT, f"v4125-{'live' if is_live else 'local'}-mob-chart-topright.png"))
    await pg.evaluate("() => closeSheet()")
    await pg.wait_for_timeout(400)
    # 해외 추정 차트(ovref) 툴바
    await pg.evaluate("() => openOvSheet('005930')")
    await pg.wait_for_timeout(2800)
    ovt = await pg.evaluate("""() => {
      const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect();
        return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right), b: Math.round(b.bottom) }; };
      const sh = document.querySelector('#sheet'); const top = sh.querySelector('.chart-top'), cap = sh.querySelector('#chartCap'), port = sh.querySelector('#chartPort');
      const t = R(top), rc = R(cap), rp = R(port);
      return { top: t, cap: rc, port: rp, ok: !!(t && rc && rp && Math.abs(rp.r - t.r) <= 3 && rc.r <= rp.x + 1) };
    }""")
    check(f"[{tag}] [버튼] 해외 추정 차트 툴바 모바일 — 📷·⛶ 우측 끝", bool(ovt and ovt["ok"]), ovt)
    check(f"[{tag}] 모바일 추가 JS 예외 0 · 자사 4xx/5xx 0", not errs and not bad, {"errs": errs[:5], "bad": bad[:5]})
    await ctx.close()
    await b.close()


async def runtime(p, base, tag, is_live):
    await pc_runtime(p, base, tag, is_live)
    await mobile_runtime(p, base, tag, is_live)
    await mobile_extra(p, base, tag, is_live)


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

    print(f"\n===== v4.12.5 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v4125-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "base": LIVE if args.live else "local"},
                  f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

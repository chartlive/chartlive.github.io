#!/usr/bin/env python3
"""v4.12.30 검수 — 🚀 대업데이트 6대 과제

  ① AI 기술적 차트 — 3점+ 터치 핵심 중기 추세선(주황 하락 / 하늘색 상승) + 돌파/이탈 태그 · 장기 금색 외곽선 유지 (007660·005930·000660·NVDA)
  ② 매매동향 카드 안 일별 거래대금(KRX+NXT 스택 막대 최근 15거래일 · 워커 v1.9.33 /turnover/daily) + 📷 캡처 버튼 금색 강조 · 캡처 카드에도 차트
  ③ PC 1280px+ 홈 균형 그리드(align-items:start · 매매동향 행2~4 span · 우측열 관심8/일정/속보 · 하단 슬롯 · 글로벌 지수 5열 2행)
  ④ 관심종목 통합 관리 모달(초성·이름·코드 검색 즉시 추가 · 체크 선택 삭제 · 행 ✕ · 전체 삭제 확인)
  ⑤ 차트 작도 자동 저장(종목코드+봉주기 키 · localStorage) + 빈 화면 탭 선택 핸들 해제
  ⑥ 헤더 좌상단 로고 클릭 → 모달 닫고 home 맨 위(스크롤 0)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41230.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41230.py --live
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
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
PORT = 8998
UA_MOB = "Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
NODE = "/workspace/.build-tools/node-v20.18.0-linux-x64/bin/node"
KST = ZoneInfo("Asia/Seoul")

PASS, FAIL, NOTES = [], [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:700]) if detail != "" else ""))
    return ok


def note(name, detail=""):
    NOTES.append(f"{name}: {detail}")
    print(f"[{time.time() - T0:6.1f}s] NOTE  {name}  -> {str(detail)[:500]}")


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


def http_get(url, timeout=40, headers=None):
    req = urllib.request.Request(url, headers=headers or {"user-agent": UA_MOB})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers or {})


def http_json(url, timeout=60, headers=None):
    st, b, _ = http_get(url, timeout=timeout, headers=headers)
    try:
        return st, json.loads(b.decode("utf-8"))
    except Exception:
        return st, {"raw": b[:200].decode("utf-8", "replace")}


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    w480 = read("v480_widgets.js")
    r483 = read("v483_report.js")
    sw = read("sw.js")
    idx = read("index.html")
    css = read("styles.css")
    i18n = read("i18n-data.js")
    wjs = read("worker/index.js")
    dep = read("worker/deploy.py")
    wr = read("worker/wrangler.toml")
    rd = read("README.md")

    # ⓪ 버전 통일
    check("[정적] 버전 통일 — app.js v4.12.30 · v480_widgets.js 4.12.30 · v483_report.js 4.12.30 · sw.js ml-v4.12.30 · NOTICE_LATEST 4.12.30",
          "const VERSION = 'v4.12.30';" in app and "const VERSION = '4.12.30';" in w480
          and "var VERSION = '4.12.30';" in r483 and "const VERSION = 'ml-v4.12.30';" in sw
          and " * v4.12.30:" in sw and "const NOTICE_LATEST = '4.12.30';" in w480)
    for rel in ("index.html", "en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html", "manifest.json", "manifest.webmanifest"):
        s = read(rel)
        check(f"[정적] {rel} — 4.12.30 버전만(4.12.29 잔재 0)", "4.12.29" not in s and s.count("4.12.30") >= 5, s.count("4.12.30"))
    check("[정적] index.html — app.js?v=4.12.30 · v480_widgets.js?v=4.12.30 · v483_report.js?v=4.12.30",
          '<script src="app.js?v=4.12.30"></script>' in idx and '<script src="v480_widgets.js?v=4.12.30"></script>' in idx
          and 'v483_report.js?v=4.12.30' in idx)
    n0 = w480.split("const NOTICES = [")[1][:3600]
    check("[정적] 공지사항 — 맨 위 v4.12.30 4개국어 · 핵심 추세선·일별 거래대금·관심종목 관리·작도 저장 포함 · 개발 용어 0",
          'ver: "v4.12.30"' in n0 and "핵심 추세선" in n0 and "관심종목" in n0 and "거래대금" in n0 and "작도" in n0
          and "core trend line" in n0.lower() and "核心趋势线" in n0 and "核心トレンドライン" in n0
          and "워커" not in n0 and "localStorage" not in n0 and "dev" not in n0.lower())

    # ① 워커 v1.9.33 · observability false
    check("[정적] 워커 v1.9.33 / site 4.12.30 — /health·AI 버전·AI_PROMPT_VER",
          "v: '1.9.33', site: '4.12.30'" in wjs and "const AI_PROMPT_VER = '1.9.33';" in wjs
          and "aiVersion: '1.9.33', siteVersion: '4.12.30'" in wjs)
    check("[정적] Cloudflare 한도 절약 — deploy.py observability {\"enabled\": False} 유지 · wrangler.toml enabled = false 유지",
          '"observability": {"enabled": False}' in dep and "enabled = false" in wr)
    check("[정적] 워커 /turnover/daily — kisIndexDaily(FHKUP03500100 · acml_tr_pbmn) + nxtDailyList(dailyInfoList.do · pageUnit) + 캐시 라우트",
          "if (p === '/turnover/daily')" in wjs and "async function kisIndexDaily(" in wjs and "FHKUP03500100" in wjs
          and "acml_tr_pbmn" in wjs and "async function nxtDailyList(" in wjs and "dailyInfoList.do" in wjs
          and "async function turnoverDaily(" in wjs and "'turnover/daily'" in wjs)

    # ② AI 핵심 추세선 (정적)
    keyf = app.split("const keyLine = (sw, kind) => {")[1][:3600] if "const keyLine = (sw, kind) => {" in app else ""
    check("[정적] AI 핵심 추세선 — KTOL 0.012 터치 · KBRK 0.008 관통 · span 20~140 · 터치 3점+ · 하락 고점(k<0)/상승 저점(k>0)",
          "const KTOL = 0.012, KBRK = 0.008, KMIN = 20, KMAX = 140;" in keyf
          and "if (touches.length < 3) continue;" in keyf
          and "!(kk < -1e-9) : !(kk > 1e-9)" in keyf and "if (maxExc > KBRK) continue;" in keyf
          and "broken: breakI >= 0, breakI" in keyf)
    check("[정적] AI 핵심 추세선 — 기존 장기·중기·단기 채널과 같은 앵커/끝값 3% 중복 제외 · trendKey 반환(장기 trendLong 유지)",
          "if (L.i1 === A.i && L.i2 === B.i) return true;" in keyf and "/ (last || 1) < 0.03) return true;" in keyf
          and "return { win, lo, hi, ma20, ma60, prof, poc, sup, res, last, trendLong, trendMid, trendShort, trendKey };" in app
          and "if (tl) { drawTrend(tl.hi, longCol, 2.1, 0.66, []); drawTrend(tl.lo, longCol, 2.1, 0.66, []); }" in app)
    check("[정적] AI 핵심 추세선 그리기 — 주황(#fb923c·#ea580c) 하락 / 하늘(#38bdf8·#0284c7) 상승 · 터치 링 · 돌파/이탈 태그",
          "const keyHiCol = light ? '#ea580c' : '#fb923c';" in app and "const keyLoCol = light ? '#0284c7' : '#38bdf8';" in app
          and "if (tk.hi) { drawTrend(tk.hi, keyHiCol, 2.0, 0.96, []); drawKeyTouches(tk.hi, keyHiCol); }" in app
          and "if (tk.lo) { drawTrend(tk.lo, keyLoCol, 2.0, 0.96, []); drawKeyTouches(tk.lo, keyLoCol); }" in app
          and "if (tk) { drawBreak(tk.hi, 'hi', keyHiCol); drawBreak(tk.lo, 'lo', keyLoCol); }" in app
          and "chips.push({ t: DT('핵심하락'), c: keyHiCol, k: 'line' });" in app
          and "chips.push({ t: DT('핵심상승'), c: keyLoCol, k: 'line' });" in app)
    check("[정적] AI 차트 부제 — aiTechCaption(핵심 포함) · render/PNG 공용 · i18n 4개국어(핵심하락/핵심상승/장기·핵심·단기/장기·중기·핵심·단기)",
          "function aiTechCaption(tech)" in app and "T(aiTechCaption(r.tech))" in app and "ctx.fillText(T(aiTechCaption(r.tech)), W - pad, y);" in app
          and "['핵심하락', 'Core down', '核心下降', '核心下落']" in i18n
          and "['핵심상승', 'Core up', '核心上升', '核心上昇']" in i18n
          and "['장기·핵심·단기 추세선 · 지지/저항'," in i18n and "['장기·중기·핵심·단기 추세선 · 지지/저항'," in i18n)

    # ③ 거래대금 일별 차트 (정적)
    check("[정적] 앱 일별 거래대금 — TVD · loadTurnoverDaily(/turnover/daily?days=15) · trTvHistHtml/tvDailyPaint · 오늘 막대는 krxTv+state.nxt 실시간",
          "const TVD = { days: [], nxtOk: false, at: 0, busy: false, err: '', sel: -1 };" in app
          and "CF_PROXY + '/turnover/daily?days=15'" in app and "function trTvHistHtml()" in app and "function tvDailyPaint()" in app
          and "const sameDayKrx = !!(kk && trTvDate(kk.at) === today);" in app
          and "+ trTvHistHtml()" in app and "loadTurnoverDaily();" in app)
    check("[정적] 일별 거래대금 — NXT 일별 없으면 정직 표기('NXT 일별 기록 없음 · 오늘만 반영') · i18n 4개국어",
          "NXT 일별 기록 없음 · 오늘만 반영" in app and "TVD.nxtOk ? '' :" in app
          and "['NXT 일별 기록 없음 · 오늘만 반영', 'No daily NXT history · today only', '无NXT每日记录 · 仅含今日', 'NXT日別記録なし · 本日分のみ']" in i18n
          and "['최근 15거래일 거래대금', 'Turnover · last 15 sessions', '近15个交易日成交额', '直近15営業日の売買代金']" in i18n)
    check("[정적] 📷 매매동향 캡처 — 캡처 카드에도 일별 거래대금 차트(tvDaily · miniTvDailyChart) + 📷 버튼 금색 강조 CSS",
          "tvDaily: tvDailySeries().map(" in app and "tvDailyNxtOk: !!TVD.nxtOk" in app
          and "function miniTvDailyChart(g, x, y, w, h, days)" in w480 and "miniTvDailyChart(g, L, tvChartTop, inner, TV_CHART_H, tvDaily);" in w480
          and "#hTrendSec .hm-h .capbtn.mini{" in css and "color:var(--gold); border-color:color-mix(in srgb, var(--gold) 48%, transparent);" in css)

    # ④ PC 홈 균형 그리드 (정적)
    check("[정적] PC 홈 그리드 — align-items:start · max-width:1320px · #hTrendSec row2/span3 · #hWatchSec/#hCalSec/#hNewsSec 우측열 9/span4 · .hfine row5 · bottom row6",
          "align-items:start; max-width:1320px; margin:0 auto;" in css
          and ".home > #hTrendSec{ grid-column:1 / span 8; grid-row:2 / span 3; }" in css
          and ".home > #hWatchSec{ grid-column:9 / span 4; grid-row:2; }" in css
          and ".home > #hCalSec{ grid-column:9 / span 4; grid-row:3; }" in css
          and ".home > #hNewsSec{ grid-column:9 / span 4; grid-row:4; }" in css
          and ".home > .hfine{ grid-column:1 / -1; grid-row:5; margin:0; }" in css
          and ".home > #v480HomeBottomSlot{\n    grid-column:1 / -1; grid-row:6;" in css
          and ".home > #hSentSec{ grid-column:9 / span 4; grid-row:1; align-self:stretch; }" in css)
    check("[정적] PC 하단 슬롯 배치 · 1280px+ 지수 5열 · PC 홈 관심종목 8행(homeWatchHtml matchMedia 1024px)",
          "#v480HomeBottomSlot > .w480-funs{ grid-column:1; grid-row:1; }" in css
          and "#v480HomeBottomSlot > .w480-rank{ grid-column:1; grid-row:2; }" in css
          and "#v480HomeBottomSlot > .w480-ss{ grid-column:2; grid-row:1 / span 2; }" in css
          and "@media (min-width:1280px){" in css and "#hMktSec .qgrid{ grid-template-columns:repeat(5, minmax(0,1fr)); gap:10px; }" in css
          and "matchMedia('(min-width:1024px)').matches) ? 8 : 4" in app)

    # ⑤ 관심종목 통합 관리 (정적)
    check("[정적] 관심종목 관리 모달 마크업 — #wmModal · 검색 #wmQ · #wmResults · 체크리스트 #wmList · 선택삭제 #wmDelSel · 전체삭제 #wmClearAll · 확인 #wmConfirm",
          all(x in idx for x in ('id="wmModal"', 'id="wmQ"', 'id="wmResults"', 'id="wmList"', 'id="wmDelSel"', 'id="wmClearAll"', 'id="wmSelAll"', 'id="wmConfirm"', 'id="wmConfirmYes"', 'id="wmConfirmNo"', 'id="wmClose"'))
          and 'id="watchMgrBtn"' in idx and "wmmodal" in css)
    check("[정적] 관심종목 관리 JS — watchMgrOpen/watchMgrClose · 검색 searchCatalog+searchKrx(초성·이름·코드) · wmAddId/wmRemoveId/wmDeleteSelected/wmClearAll · 전체선택",
          all(x in app for x in ("function watchMgrOpen()", "function watchMgrClose()", "function wmAddId(id)", "function wmRemoveId(id)",
                                  "function wmDeleteSelected()", "function wmClearAll()", "function wmRenderResults()", "function wmRenderList()"))
          and "const local = searchCatalog(q);\n  const known = new Set(local.map((i) => i.key));\n  const krx = searchKrx(q, known);" in app
          and "if (c.checked) WMG.sel.add(id); else WMG.sel.delete(id);" in app
          and "if (cf) cf.hidden = false;" in app and "document.querySelector('#wmConfirmYes')" not in app
          and "const cyes = $('#wmConfirmYes'); if (cyes) cyes.addEventListener('click', wmClearAll);" in app
          and "if (mb0) { e.preventDefault(); e.stopPropagation(); watchMgrOpen(); return; }" in app
          and "#wmModal']" in app and "if (vis($('#wmModal'))) { watchMgrClose(); return true; }" in app)
    check("[정적] 관심종목 관리 진입점 — 관심종목 탭 .sec '＋ 추가 · 관리'(#watchMgrOpen) + 빈 상태 버튼 + 설정 카드 '⭐ 관리' · 관심탭 위임 클릭",
          "g.manage ? `<button class=\"ghost tiny sec-mng\" id=\"watchMgrOpen\" type=\"button\">＋ 추가 · 관리</button>`" in app
          and "groups.push({ title:'⭐ ' + watchTitle(), items, manage:true });" in app
          and "const mb0 = e.target.closest && e.target.closest('#watchMgrOpen');" in app
          and "if (wmb) wmb.onclick = () => watchMgrOpen();" in app)

    # ⑥ 차트 작도 저장·선택 해제 (정적)
    check("[정적] 작도 자동 저장 — drawKeyOf(종목코드|봉주기) · drawSave 빈 목록=키 삭제 · drawLoad 구버전 id 키 이전 · setRange 시 drawLoad",
          "function drawSymOf(it)" in app and "function drawKeyOf(it, range)" in app
          and "return drawSymOf(it) + '|' + (range || CH.range || 'D');" in app
          and "if (list.length) CH.drawings[k] = list; else delete CH.drawings[k];" in app
          and "if (it && k && !CH.drawings[k] && Array.isArray(CH.drawings[it.id]) && CH.drawings[it.id].length) {" in app
          and "if (CH.item) { drawLoad(CH.item); loadChart(CH.item, range); }   /* v4.12.30 · 봉 주기별 작도 복원 */" in app)
    check("[정적] 빈 화면 탭 선택 해제 — 일반 모드 miss 시 CH.drawSel = null · drawDrag = null · syncDrawUI · scheduleDraw",
          "if (CH.drawSel != null) { CH.drawSel = null; CH.drawDrag = null; syncDrawUI(); scheduleDraw(); }" in app)

    # ⑦ 헤더 로고 → 홈 (정적)
    check("[정적] 헤더 로고 — <button class=\"brand\" id=\"brandHome\"> · brand-name heading span · CSS button.brand cursor:pointer · bindBrandHome",
          '<button type="button" class="brand" id="brandHome" aria-label="마켓라이브 홈으로 이동" title="홈으로">' in idx
          and '<span class="brand-name" role="heading" aria-level="1">마켓라이브</span>' in idx
          and "button.brand{ appearance:none; -webkit-appearance:none; background:none; border:0; padding:0; margin:0; font:inherit; color:inherit; text-align:left; cursor:pointer; -webkit-tap-highlight-color:transparent; }" in css
          and "function bindBrandHome()" in app and "bindBrandHome();   /* v4.12.30 · 헤더 로고 누르면 홈 맨 위로 */" in app
          and "try { setNav('home'); } catch (_) {}" in app)

    # ⑧ 문법·JSON·README
    for js in ("app.js", "v480_widgets.js", "v483_report.js", "sw.js", "i18n-data.js"):
        r = subprocess.run([NODE, "--check", os.path.join(ROOT, js)], capture_output=True, text=True, timeout=30)
        check(f"[정적] {js} JS 문법 오류 0 (node --check)", r.returncode == 0, (r.stderr or "")[:200])
    for jf in ("manifest.json", "manifest.webmanifest"):
        try:
            json.loads(read(jf))
            ok = True
        except Exception as e:
            ok = str(e)
        check(f"[정적] {jf} JSON 파싱", ok is True, ok if ok is not True else "")
    check("[정적] README — v4.12.30 절 있음", "## v4.12.30" in rd)


# ══════════════════════════ 워커 엔드포인트 ══════════════════════════
def endpoint_checks(live):
    try:
        st, h = http_json(WORKER + "/health")
        check("[워커] /health — v1.9.33 · site 4.12.30 · aiPromptVer 1.9.33 · feats 에 turnover/daily",
              st == 200 and h.get("v") == "1.9.33" and h.get("site") == "4.12.30" and h.get("aiPromptVer") == "1.9.33"
              and "turnover/daily" in (h.get("feats") or []),
              {k: h.get(k) for k in ("v", "site", "aiPromptVer")})
    except Exception as e:
        check("[워커] /health", False, str(e))

    try:
        st, j = http_json(WORKER + "/turnover/daily?days=15", timeout=60)
        days = j.get("days") or []
        ds = [d.get("d") for d in days]
        krx = [(d.get("krxK") or 0) + (d.get("krxQ") or 0) for d in days]
        nxt = [d.get("nxt") or 0 for d in days]
        today = datetime.now(KST).strftime("%Y%m%d")
        check("[워커] /turnover/daily?days=15 — ok · 15거래일 이하(10~20) · 날짜 오름차순 · KRX(코스피+코스닥) > 0 · NXT 일별 다수(nxtOk)",
              st == 200 and j.get("ok") is True and 10 <= len(days) <= 20 and ds == sorted(ds) and all(re.match(r"^\d{8}$", x or "") for x in ds)
              and sum(1 for v in krx[:-1] if v > 0) >= 10 and j.get("nxtOk") is True and sum(1 for v in nxt if v > 0) >= 10
              and 0.3 < (max(krx) / 1e12) < 100,
              {"n": len(days), "first": ds[0] if ds else None, "last": ds[-1] if ds else None, "today": today,
               "krx_max_jo": round(max(krx) / 1e12, 2) if krx else 0, "nxt_n": sum(1 for v in nxt if v > 0), "nxtOk": j.get("nxtOk")})
        today_row = next((d for d in days if d.get("d") == today), None)
        check("[워커] /turnover/daily — 최신 행이 오늘(또는 직전 거래일) · 오늘 KRX 거래대금 > 0 · nxt 필드는 오늘 제외(마감 후 확정)",
              bool(days) and (days[-1].get("d") == today or (ds and days[-1].get("d") >= (datetime.now(KST) - timedelta(days=5)).strftime("%Y%m%d")))
              and (today_row is None or ((today_row.get("krxK") or 0) + (today_row.get("krxQ") or 0)) > 0),
              {"last": days[-1] if days else None})
    except Exception as e:
        check("[워커] /turnover/daily", False, str(e))

    try:
        st, j = http_json(WORKER + "/kis/trend/market?market=KOSPI&days=3", timeout=60)
        check("[워커] 기존 /kis/trend/market 회귀 없음 — ok · rows 존재 · close 숫자",
              st == 200 and j.get("ok") is True and len(j.get("rows") or []) >= 1 and (j.get("rows") or [{}])[0].get("close", 0) > 0,
              {"n": len(j.get("rows") or [])})
    except Exception as e:
        check("[워커] /kis/trend/market", False, str(e))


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
          document.querySelectorAll('.w480-toasts').forEach(e => e.remove());
          document.querySelectorAll('.w480-albanner').forEach(e => { e.classList.remove('on'); e.innerHTML = ''; });
          const t = document.querySelector('#toast'); if (t) { t.classList.remove('on'); t.textContent = ''; }
        }""")
    except Exception:
        pass


def new_listeners(pg, errs, bad, ext=None):
    def on_console(m):
        if m.type == "error":
            t = m.text
            if any(k in t for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR",
                                    "ERR_", "THREE.WebGLProgram", "Shader Error", "upbit.com", "youtube", "quote.cnbc.com")):
                return
            if "blocked by CORS policy" in t and "chartlive-proxy.chartlive.workers.dev" in t and "127.0.0.1" in (m.location or {}).get("url", ""):
                return
            errs.append("console:" + t)
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", on_console)

    def on_resp(r):
        if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url or "workers.dev" in r.url):
            # 외부 언론사(구글 뉴스)가 워커 프록시를 막은 503 은 우리 자산 이상이 아니라 상류 차단 — note 로만 남긴다
            if r.status == 503 and "/proxy?" in r.url and "news.google.com" in r.url:
                if ext is not None:
                    ext.append((r.status, r.url[:120]))
                return
            bad.append((r.status, r.url))
    pg.on("response", on_resp)


async def open_home(pg, base):
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.30'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(3200)
    await dismiss_transient(pg)
    return await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")


# ══════════════════════════ ② 거래대금 일별 차트 · 📷 ══════════════════════════
TV_STATE_JS = """() => {
  const cv = document.querySelector('#hTvDcv');
  const cap = document.querySelector('#hTvDcap');
  const btn = document.querySelector('#hTrendSec [data-minicap="trend"]');
  const card = document.querySelector('#hTrendSec');
  const R = (e) => { if (!e) return null; const r = e.getBoundingClientRect(); return {x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), h:Math.round(r.height), r:Math.round(r.right)}; };
  const cs = btn ? getComputedStyle(btn) : null;
  return {
    tvd: (typeof TVD !== 'undefined') ? TVD.days.length : -1, nxtOk: (typeof TVD !== 'undefined') ? !!TVD.nxtOk : null,
    series: (typeof tvDailySeries === 'function') ? tvDailySeries().length : -1,
    hist: !!document.querySelector('#hTvHist'), canvas: R(cv), cap: cap ? cap.innerText.replace(/\\s+/g, ' ').trim() : '',
    btn: R(btn), card: R(card), btnColor: cs ? cs.color : '', btnBg: cs ? cs.backgroundColor : '', btnH: cs ? cs.height : '',
    btnW: cs ? cs.minWidth : '', btnBorder: cs ? cs.borderTopColor : '',
    hasSlots: !!(cv && cv.__tvSlots && cv.__tvSlots.length),
  };
}"""


async def turnover_checks(pg, tag, env, mobile):
    for _ in range(24):
        st = await pg.evaluate(TV_STATE_JS)
        if st["tvd"] > 0 and st["hasSlots"] and st["canvas"]:
            break
        await pg.wait_for_timeout(700)
    await pg.wait_for_timeout(600)
    st = await pg.evaluate(TV_STATE_JS)
    check(f"[{tag}] ② 일별 거래대금 — TVD {st['tvd']}거래일 · #hTvDcv 렌더(높이 {st['canvas']['h'] if st['canvas'] else None}px) · 캡션 '{st['cap'][:70]}'",
          st["tvd"] >= 10 and st["series"] >= 10 and st["hist"] and st["canvas"] and 60 <= st["canvas"]["h"] <= 80
          and "KRX" in st["cap"] and "NXT" in st["cap"] and "조" in st["cap"] and st["hasSlots"],
          {k: st[k] for k in ("tvd", "nxtOk", "series", "canvas", "cap", "hasSlots")})
    # 막대 탭 → 그날 값으로 캡션 변경
    first_cap = st["cap"]
    await pg.evaluate("() => { const cv = document.querySelector('#hTvDcv'); const s = (cv.__tvSlots || [])[2]; if (s) { const r = cv.getBoundingClientRect(); const x = r.left + (s.x0 + s.x1) / 2; cv.dispatchEvent(new MouseEvent('click', {bubbles:true, clientX:x, clientY:r.top + r.height / 2})); } }")
    await pg.wait_for_timeout(350)
    st2 = await pg.evaluate(TV_STATE_JS)
    series_days = await pg.evaluate("() => tvDailySeries().map(x => x.d)")
    want_head = series_days[2][4:6] + "." + series_days[2][6:8] if len(series_days) > 2 else ""
    check(f"[{tag}] ② 막대 탭 → 그날 캡션 전환 ({want_head})", st2["cap"] != first_cap and want_head in st2["cap"], {"before": first_cap[:60], "after": st2["cap"][:80]})
    # 📷 버튼 — 헤더 우측 고정 · 34×26 · 금색(.capbtn.mini) 강조
    b, c = st["btn"], st["card"]
    right_gap = (c["r"] - b["r"]) if (b and c) else 999
    gold = await pg.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--gold').trim()")
    check(f"[{tag}] ② 📷 캡처 버튼 — 헤더 우측 고정(우측 여백 {right_gap}px) · {b['w'] if b else 0}×{b['h'] if b else 0} · 금색 강조({st['btnColor']})",
          bool(b) and -2 <= right_gap <= 26 and b["h"] == 26 and b["w"] >= 34 and st["btnColor"] != "" and st["btnBorder"] not in ("", "rgba(0, 0, 0, 0)"),
          {"btn": b, "card": c, "gap": right_gap, "color": st["btnColor"], "bg": st["btnBg"], "gold": gold})
    # 캡처 페이로드 + 캡처 캔버스에 차트 포함(높이 증가)
    cap = await pg.evaluate("""async () => {
      try { await ensureTrendIntraAll(); } catch (_) {}
      const p = miniCapPayload('trend'); if (!p) return {err:'no payload'};
      const out = window.__ML_MINI_CAP.canvas('trend', p);
      return { w: out.cv.width, h: out.cv.height, tvd: (p.tvDaily||[]).length, nxtOk: p.tvDailyNxtOk, sum: (p.tvDaily||[]).reduce((a,x)=>a+(x.krx||0)+(x.nxt||0),0) };
    }""")
    check(f"[{tag}] ② 캡처 카드 — tvDaily {cap.get('tvd')}거래일 · 캔버스 {cap.get('w')}×{cap.get('h')} (일별 차트 포함 높이)",
          cap.get("tvd", 0) >= 10 and cap.get("w") == 1080 and cap.get("h", 0) > 2050 and cap.get("sum", 0) > 0, cap)


# ══════════════════════════ ① AI 핵심 추세선 ══════════════════════════
AI_DUMP_JS = """() => {
  const r = AI.res; if (!r) return {err:'no res'};
  const t = r.tech; if (!t) return {err:'no tech'};
  const ser = (L) => L ? {i1:L.i1,p1:Math.round(L.p1),i2:L.i2,p2:Math.round(L.p2),k:+L.k.toFixed(2),
    n:(L.touches||[]).length,ti:(L.touches||[]).map(x=>x.i),broken:!!L.broken,breakI:L.breakI} : null;
  const serCh = (c) => c ? {hi:ser(c.hi), lo:ser(c.lo), hiLast:Math.round(c.hiLast), loLast:Math.round(c.loLast)} : null;
  return { item:{id:r.it.id, ko:r.it.ko, tk:r.it.tk}, W:t.win.length, last:Math.round(t.last),
    trendLong: serCh(t.trendLong), trendMid: serCh(t.trendMid), trendShort: serCh(t.trendShort), trendKey: serCh(t.trendKey),
    cap: aiTechCaption(t), em: (document.querySelector('#sheetScroll .ai-tech-h em')||document.querySelector('.ai-tech-h em')||{}).textContent||'',
    cv: (()=>{const c=document.querySelector('#aiTechCv'); return c?{w:c.width,h:c.height}:null;})() };
}"""


async def run_ai(pg, tag, label):
    await pg.evaluate("() => { AI.res = null; AI.itemId = null; const b = document.querySelector('#aiRun'); if (b) b.click(); }")
    got = False
    for _ in range(70):
        await pg.wait_for_timeout(700)
        st = await pg.evaluate("() => ({ res: !!AI.res, tech: !!(AI.res && AI.res.tech), busy: AI.busy })")
        if st["res"] and not st["busy"] and st["tech"]:
            got = True
            break
    if not got:
        check(f"[{tag}] ① {label} AI 분석 완료", False, st)
        return None
    await pg.wait_for_timeout(700)
    return await pg.evaluate(AI_DUMP_JS)


async def ai_chart_shot(pg, path):
    try:
        el = await pg.query_selector("#aiTechCv")
        if el:
            await el.scroll_into_view_if_needed()
            await pg.wait_for_timeout(500)
        await dismiss_transient(pg)
        await shot(pg, path)
    except Exception:
        try:
            await shot(pg, path)
        except Exception:
            pass


async def ai_checks(pg, tag, env):
    # ── 이수페타시스 007660 (사용자 캡처 종목) — 주황 3점+ 하락 추세선 + 돌파 + 장기 노란선 유지
    await pg.evaluate("() => { const it = ensureKrItem('007660', '이수페타시스', 'KOSPI', ''); selectTab('stk'); openSheet(it.id); }")
    await pg.wait_for_timeout(2200)
    a = await run_ai(pg, tag, "이수페타시스")
    if a:
        tk = a["trendKey"] or {}
        hi = tk.get("hi")
        tl = a["trendLong"] or {}
        ok_hi = bool(hi) and hi["n"] >= 3 and hi["i1"] <= 20 and abs(hi["p1"] - 164400) <= 3000 and abs(hi["p2"] - 135200) <= 3000 \
            and hi["broken"] and 60 < hi["breakI"] < a["W"]
        ok_long = bool(tl.get("hi")) and tl["hi"]["i1"] == 12 and tl["hi"]["i2"] == 122 and abs(tl["hi"]["p1"] - 164400) <= 3000 \
            and bool(tl.get("lo")) and tl["lo"]["i1"] == 78 and tl["lo"]["i2"] == 144
        check(f"[{tag}] ① 이수페타시스(007660) — 핵심 하락 추세선 3점+ 터치 {hi['ti'] if hi else None} ({hi['p1'] if hi else 0}→{hi['p2'] if hi else 0}) · 돌파@{hi['breakI'] if hi else None}",
              ok_hi, {"hi": hi, "tk": tk})
        check(f"[{tag}] ① 이수페타시스 — 원래 장기 외곽 채널(금색) 그대로 유지(상단 12→122 · 하단 78→144) · 중기 없음 · 부제 '{a['em']}'",
              ok_long and tk.get("lo") is None and a["trendMid"] is None
              and a["em"] == "장기·핵심·단기 추세선 · 지지/저항" and a["cap"] == a["em"],
              {"long": tl.get("hi"), "mid": a["trendMid"], "em": a["em"]})
        await ai_chart_shot(pg, os.path.join(OUT, f"v41230-{env}-ai-isupetasys.png"))
    await pg.evaluate("() => { try { closeSheet(); } catch (_) {} }")
    await pg.wait_for_timeout(500)

    # ── 삼성전자 005930 — 하늘색 3점+ 상승 추세선 + 이탈
    await pg.evaluate("() => { selectTab('stk'); openSheet('samsung'); }")
    await pg.wait_for_timeout(2200)
    s = await run_ai(pg, tag, "삼성전자")
    if s:
        tk = s["trendKey"] or {}
        lo = tk.get("lo")
        tl = s["trendLong"] or {}
        ok_lo = bool(lo) and lo["n"] >= 3 and 60 < lo["i1"] < lo["i2"] < s["W"] and lo["k"] > 0 and lo["broken"]
        ok_long = bool(tl.get("hi")) and tl["hi"]["i1"] == 50 and tl["hi"]["i2"] == 123 \
            and bool(tl.get("lo")) and tl["lo"]["i1"] == 5 and tl["lo"]["i2"] == 157
        check(f"[{tag}] ① 삼성전자(005930) — 핵심 상승 추세선 3점+ 터치 {lo['ti'] if lo else None} ({lo['p1'] if lo else 0}→{lo['p2'] if lo else 0}) · 이탈@{lo['breakI'] if lo else None} · 부제 '{s['em']}'",
              ok_lo and tk.get("hi") is None and ok_long and s["em"] == "장기·핵심·단기 추세선 · 지지/저항",
              {"lo": lo, "long": tl.get("hi"), "em": s["em"]})
        await ai_chart_shot(pg, os.path.join(OUT, f"v41230-{env}-ai-samsung.png"))
    await pg.evaluate("() => { try { closeSheet(); } catch (_) {} }")
    await pg.wait_for_timeout(500)

    # ── SK하이닉스 000660 — 핵심 하락+상승 둘 다 · 중기 있음 → 부제 4단
    await pg.evaluate("() => { const it = ensureKrItem('000660', 'SK하이닉스', 'KOSPI', ''); selectTab('stk'); openSheet(it.id); }")
    await pg.wait_for_timeout(2200)
    h = await run_ai(pg, tag, "SK하이닉스")
    if h:
        tk = h["trendKey"] or {}
        hi, lo = tk.get("hi"), tk.get("lo")
        tl = h["trendLong"] or {}
        ok = bool(hi) and hi["n"] >= 3 and hi["k"] < 0 and hi["broken"] and bool(lo) and lo["n"] >= 3 and lo["k"] > 0 and lo["broken"] \
             and bool(tl.get("hi")) and tl["hi"]["i1"] == 54 and tl["hi"]["i2"] == 164
        check(f"[{tag}] ① SK하이닉스(000660) — 핵심 하락 {hi['n'] if hi else 0}점 {hi['ti'] if hi else None} + 상승 {lo['n'] if lo else 0}점 {lo['ti'] if lo else None} · 중기 유지 · 부제 '{h['em']}'",
              ok and bool(h["trendMid"]) and h["em"] == "장기·중기·핵심·단기 추세선 · 지지/저항",
              {"hi": hi, "lo": lo, "mid": h["trendMid"], "em": h["em"]})
        await ai_chart_shot(pg, os.path.join(OUT, f"v41230-{env}-ai-hynix.png"))
    await pg.evaluate("() => { try { closeSheet(); } catch (_) {} }")
    await pg.wait_for_timeout(500)

    # ── NVDA (미장) — 같은 알고리즘이 해외 종목에도
    await pg.evaluate("() => { selectTab('idx'); openSheet('nvda'); }")
    await pg.wait_for_timeout(2200)
    n = await run_ai(pg, tag, "엔비디아(NVDA)")
    if n:
        tk = n["trendKey"] or {}
        hi, lo = tk.get("hi"), tk.get("lo")
        ok = bool(hi) and hi["n"] >= 3 and hi["k"] < 0 and bool(lo) and lo["n"] >= 3 and lo["k"] > 0
        check(f"[{tag}] ① 엔비디아(NVDA·미장) — 범용 동작: 핵심 하락 {hi['n'] if hi else 0}점 {hi['ti'] if hi else None} · 상승 {lo['n'] if lo else 0}점 {lo['ti'] if lo else None} · 부제 '{n['em']}'",
              ok and n["em"] in ("장기·중기·핵심·단기 추세선 · 지지/저항", "장기·핵심·단기 추세선 · 지지/저항"),
              {"hi": hi, "lo": lo, "em": n["em"]})
    await pg.evaluate("() => { try { closeSheet(); } catch (_) {} }")
    await pg.wait_for_timeout(500)


# ══════════════════════════ ④ 관심종목 통합 관리 ══════════════════════════
async def watch_mgr_checks(pg, tag, env):
    await pg.evaluate("() => { state.watch = DEFAULT_WATCH.slice(); LS.set(KEY.watch, state.watch); syncWatchLabels(); setNav('watch'); }")
    await pg.wait_for_timeout(900)
    btn = await pg.evaluate("() => { const b = document.querySelector('#watchMgrOpen'); if (!b) return null; const r = b.getBoundingClientRect(); return {t: document.querySelector('#list .sec') ? document.querySelector('#list .sec').innerText.replace(/\\s+/g,' ').slice(0,60) : '', w:Math.round(r.width), h:Math.round(r.height)}; }")
    check(f"[{tag}] ④ 관심종목 탭 헤더에 '＋ 추가 · 관리' 버튼(#watchMgrOpen)", bool(btn) and btn["h"] >= 20, btn)
    await pg.evaluate("() => document.querySelector('#watchMgrOpen').click()")
    await pg.wait_for_timeout(500)
    op = await pg.evaluate("""() => ({ open: !document.querySelector('#wmModal').hidden, back: !document.querySelector('#wmBack').hidden,
      count: (document.querySelector('#wmCount')||{}).textContent||'', rows: document.querySelectorAll('#wmList .wm-row').length,
      checks: document.querySelectorAll('#wmList [data-wmchk]').length, xs: document.querySelectorAll('#wmList [data-wmx]').length })""")
    check(f"[{tag}] ④ 관리 모달 열림 — '내 관심종목' {op['rows']}행 · 체크박스 {op['checks']} · 행 ✕ {op['xs']} · {op['count']}",
          op["open"] and op["rows"] == len(["btc", "kospi", "samsung", "ixic", "usdkrw", "gold", "nvda", "spx"]) and op["checks"] == op["rows"] == op["xs"],
          op)
    # 국내 종목 목록 로드 대기
    for _ in range(25):
        await pg.wait_for_timeout(300)
        if await pg.evaluate("() => (state.krx || []).length > 100"):
            break
    # 초성 검색 → 결과
    await pg.fill("#wmQ", "ㅅㅅㅈㅈ")
    await pg.wait_for_timeout(450)
    r1 = await pg.evaluate("() => ({ n: document.querySelectorAll('#wmResults .wm-row').length, txt: (document.querySelector('#wmResults')||{}).innerText.replace(/\\n/g,' | ').slice(0, 220), addable: document.querySelectorAll('#wmResults .wm-add:not([disabled])').length })")
    check(f"[{tag}] ④ 초성 검색 'ㅅㅅㅈㅈ' → 삼성전자 포함 결과 {r1['n']}건 · 삼성전자는 '✓ 담김'", r1["n"] >= 1 and "삼성전자" in r1["txt"] and "담김" in r1["txt"], r1)
    await dismiss_transient(pg)
    if env and not env.endswith("pc"):
        await shot(pg, os.path.join(OUT, f"v41230-{env}-watchlist-mgr.png"))
    # 코드 검색
    await pg.fill("#wmQ", "005935")
    await pg.wait_for_timeout(450)
    r2 = await pg.evaluate("() => ({ n: document.querySelectorAll('#wmResults .wm-row').length, txt: (document.querySelector('#wmResults')||{}).innerText.replace(/\\n/g,' | ').slice(0, 200), addable: document.querySelectorAll('#wmResults .wm-add:not([disabled])').length })")
    check(f"[{tag}] ④ 코드 검색 '005935' → 삼성전자우 결과 · ＋ 담기 가능", r2["n"] >= 1 and "005935" in r2["txt"] and r2["addable"] >= 1, r2)
    # 이름 검색 → 즉시 추가
    await pg.fill("#wmQ", "삼성전자우")
    await pg.wait_for_timeout(450)
    w0 = await pg.evaluate("() => state.watch.length")
    await pg.evaluate("() => document.querySelector('#wmResults .wm-add:not([disabled])').click()")
    await pg.wait_for_timeout(450)
    w1 = await pg.evaluate("() => ({ n: state.watch.length, stored: JSON.parse(localStorage.getItem('ml.watch.3')||'[]').length, top: state.watch[0], dis: document.querySelector('#wmResults .wm-add') ? document.querySelector('#wmResults .wm-add').disabled : null })")
    check(f"[{tag}] ④ 이름 검색 '삼성전자우' → ＋ 담기 즉시 추가 {w0}→{w1['n']} · localStorage 저장 {w1['stored']} · 버튼 '✓ 담김'",
          w1["n"] == w0 + 1 and w1["stored"] == w1["n"] and w1["dis"] is True, w1)
    await pg.fill("#wmQ", "")
    await pg.wait_for_timeout(350)
    # 체크박스 1개 선택 → 선택 삭제
    await pg.evaluate("() => { const c = document.querySelector('#wmList [data-wmchk]'); c.click(); }")
    await pg.wait_for_timeout(350)
    sel = await pg.evaluate("() => ({ txt: (document.querySelector('#wmDelSel')||{}).textContent||'', dis: document.querySelector('#wmDelSel').disabled, on: document.querySelectorAll('#wmList .wm-row.on').length, all: (document.querySelector('#wmSelAll')||{}).textContent||'' })")
    check(f"[{tag}] ④ 체크박스 선택 → '선택 삭제 (1)' 활성 · 행 강조 · '{sel['all']}'",
          sel["dis"] is False and "(1)" in sel["txt"] and sel["on"] == 1 and sel["all"] == "전체 선택", sel)
    await pg.evaluate("() => document.querySelector('#wmDelSel').click()")
    await pg.wait_for_timeout(450)
    d1 = await pg.evaluate("() => ({ n: state.watch.length, stored: JSON.parse(localStorage.getItem('ml.watch.3')||'[]').length, rows: document.querySelectorAll('#wmList .wm-row').length, dis: document.querySelector('#wmDelSel').disabled })")
    check(f"[{tag}] ④ 선택 삭제 → 관심종목 {w1['n']}→{d1['n']}개 · 저장 {d1['stored']} · 목록 {d1['rows']}행", d1["n"] == w1["n"] - 1 and d1["stored"] == d1["n"] and d1["rows"] == d1["n"] and d1["dis"] is True, d1)
    # 행 우측 ✕ 삭제
    await pg.evaluate("() => document.querySelector('#wmList [data-wmx]').click()")
    await pg.wait_for_timeout(450)
    d2 = await pg.evaluate("() => ({ n: state.watch.length, stored: JSON.parse(localStorage.getItem('ml.watch.3')||'[]').length, rows: document.querySelectorAll('#wmList .wm-row').length })")
    check(f"[{tag}] ④ 행 ✕ 삭제 → {d1['n']}→{d2['n']}개 · 저장 {d2['stored']}", d2["n"] == d1["n"] - 1 and d2["stored"] == d2["n"] and d2["rows"] == d2["n"], d2)
    # 전체 선택 → 선택 해제 토글
    await pg.evaluate("() => document.querySelector('#wmSelAll').click()")
    await pg.wait_for_timeout(300)
    allon = await pg.evaluate("() => ({ sel: document.querySelectorAll('#wmList [data-wmchk]:checked').length, rows: document.querySelectorAll('#wmList .wm-row').length, lbl: document.querySelector('#wmSelAll').textContent, del: document.querySelector('#wmDelSel').textContent })")
    check(f"[{tag}] ④ 전체 선택 → {allon['sel']}/{allon['rows']} 체크 · 라벨 '{allon['lbl']}' · '{allon['del']}'",
          allon["sel"] == allon["rows"] and allon["lbl"] == "선택 해제" and f"({allon['rows']})" in allon["del"], allon)
    await pg.evaluate("() => document.querySelector('#wmSelAll').click()")
    await pg.wait_for_timeout(300)
    alloff = await pg.evaluate("() => ({ sel: document.querySelectorAll('#wmList [data-wmchk]:checked').length, lbl: document.querySelector('#wmSelAll').textContent })")
    check(f"[{tag}] ④ 전체 선택 해제 — 체크 {alloff['sel']} · 라벨 '{alloff['lbl']}'", alloff["sel"] == 0 and alloff["lbl"] == "전체 선택", alloff)
    # 전체 삭제 → 확인 → 취소(유지) → 다시 → 전체 삭제
    await pg.evaluate("() => document.querySelector('#wmClearAll').click()")
    await pg.wait_for_timeout(300)
    cf = await pg.evaluate("() => ({ show: !document.querySelector('#wmConfirm').hidden, txt: document.querySelector('#wmConfirm').innerText.replace(/\\n/g,' '), n: state.watch.length })")
    check(f"[{tag}] ④ 전체 삭제 → 확인 줄 '{cf['txt'][:40]}' 표시(아직 삭제 안 함)", cf["show"] and "모두 삭제할까요" in cf["txt"] and str(cf["n"]) in cf["txt"] and cf["n"] >= 1, cf)
    await pg.evaluate("() => document.querySelector('#wmConfirmNo').click()")
    await pg.wait_for_timeout(300)
    no = await pg.evaluate("() => ({ show: !document.querySelector('#wmConfirm').hidden, n: state.watch.length })")
    check(f"[{tag}] ④ 확인 '취소' → 삭제 안 함({no['n']}개 유지) · 확인 줄 닫힘", no["show"] is False and no["n"] == cf["n"], no)
    await pg.evaluate("() => document.querySelector('#wmClearAll').click()")
    await pg.wait_for_timeout(250)
    await pg.evaluate("() => document.querySelector('#wmConfirmYes').click()")
    await pg.wait_for_timeout(450)
    cl = await pg.evaluate("() => ({ n: state.watch.length, stored: JSON.parse(localStorage.getItem('ml.watch.3')||'[]').length, empty: !!document.querySelector('#wmList .wm-empty'), cnt: (document.querySelector('#wmCount')||{}).textContent||'' })")
    check(f"[{tag}] ④ 확인 '전체 삭제' → 0개 · 저장 0 · 빈 안내 · {cl['cnt']}", cl["n"] == 0 and cl["stored"] == 0 and cl["empty"] and cl["cnt"] == "0개", cl)
    # 모달 닫기
    await pg.evaluate("() => document.querySelector('#wmClose').click()")
    await pg.wait_for_timeout(300)
    check(f"[{tag}] ④ 관리 모달 닫기", await pg.evaluate("() => document.querySelector('#wmModal').hidden"))
    # 빈 상태에서도 관리 버튼
    await pg.wait_for_timeout(300)
    empty_btn = await pg.evaluate("() => !!document.querySelector('#list .sempty #watchMgrOpen')")
    check(f"[{tag}] ④ 관심종목이 비었을 때도 '⭐ 관심종목 관리' 버튼(#watchMgrOpen)", empty_btn)
    # 기본값 복구
    await pg.evaluate("() => { state.watch = DEFAULT_WATCH.slice(); LS.set(KEY.watch, state.watch); syncWatchLabels(); renderList(); }")


# ══════════════════════════ ⑤ 작도 저장 · 선택 해제 ══════════════════════════
async def draw_checks(pg, tag, env):
    await pg.evaluate("() => { setNav('market'); selectTab('stk'); openSheet('samsung'); }")
    try:
        await pg.wait_for_function("() => CH.candles && CH.candles.length > 30", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(1200)
    base = await pg.evaluate("() => ({ bars: CH.candles.length, range: CH.range, tk: CH.item && CH.item.tk })")
    check(f"[{tag}] ⑤ 차트 로드 — 삼성전자 일봉 {base['bars']}봉 · 종목코드 {base['tk']}", base["bars"] > 30 and base["tk"] == "005930", base)
    await pg.evaluate("() => { localStorage.removeItem('ml.drawings.1'); CH.drawings = {}; drawLoad(CH.item); }")
    await pg.evaluate("() => { const b = document.getElementById('drawBtn'); if (document.getElementById('chartDraw').hidden) b.click(); }")
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); c.scrollIntoView({block:'center'}); }")
    await pg.wait_for_timeout(600)
    box = await pg.evaluate("() => { const c = document.getElementById('chartCanvas'); const r = c.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
    await pg.evaluate("() => drawToolSet('trend')")
    await pg.wait_for_timeout(250)
    await pg.mouse.move(box["x"] + box["w"] * 0.25, box["y"] + box["h"] * 0.70)
    await pg.mouse.down()
    await pg.mouse.move(box["x"] + box["w"] * 0.55, box["y"] + box["h"] * 0.45, steps=8)
    await pg.mouse.move(box["x"] + box["w"] * 0.85, box["y"] + box["h"] * 0.30, steps=8)
    await pg.mouse.up()
    await pg.wait_for_timeout(600)
    dr = await pg.evaluate("() => ({ n: CH.drawList.length, sel: CH.drawSel, stored: JSON.parse(localStorage.getItem('ml.drawings.1')||'{}'), keys: Object.keys(CH.drawings) })")
    key = "005930|D"
    check(f"[{tag}] ⑤ 추세선 드래그 → 자동 저장 키 '{key}' · {dr['n']}개 · 선택 핸들 표시(drawSel={dr['sel']})",
          dr["n"] == 1 and key in dr["stored"] and len(dr["stored"][key]) == 1 and dr["sel"] == 0 and dr["keys"] == [key],
          {"keys": dr["keys"], "sel": dr["sel"], "storedKeys": list(dr["stored"].keys())})
    # 빈 차트 영역 탭 → 선택 핸들 해제
    await pg.mouse.click(box["x"] + box["w"] * 0.90, box["y"] + box["h"] * 0.06)
    await pg.wait_for_timeout(500)
    ds = await pg.evaluate("() => ({ sel: CH.drawSel, n: CH.drawList.length, drag: !!CH.drawDrag })")
    check(f"[{tag}] ⑤ 빈 차트 영역 탭 → 선택 핸들 해제(drawSel={ds['sel']}) · 선은 유지({ds['n']}개)", ds["sel"] is None and ds["n"] == 1, ds)
    await pg.mouse.move(3, 3)
    await pg.wait_for_timeout(300)
    # 캡처용 — 탭으로 핀된 크로스헤어 툴팁만 잠시 닫아 선과 핸들 해제 상태가 깔끔히 보이게
    await pg.evaluate("() => { try { CH.pinned = false; CH.hover = null; updateChartTip(); scheduleDraw(); } catch (_) {} }")
    await pg.wait_for_timeout(350)
    await dismiss_transient(pg)
    if env and not env.endswith("pc"):
        await shot(pg, os.path.join(OUT, f"v41230-{env}-chart-draw-clean.png"))
    # 새로고침 → 복원
    await pg.reload(wait_until="load")
    await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.30'", timeout=45000)
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => { selectTab('stk'); openSheet('samsung'); }")
    try:
        await pg.wait_for_function("() => CH.candles && CH.candles.length > 30", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(1500)
    rs = await pg.evaluate("() => ({ range: CH.range, n: CH.drawList.length, sel: CH.drawSel, key: CH.drawList.length ? Object.keys(CH.drawings) : [] })")
    check(f"[{tag}] ⑤ 새로고침 후 복원 — '{key}' 1개 복원 · 핸들 없음(sel={rs['sel']})", rs["n"] == 1 and rs["sel"] is None and rs["range"] == "D", rs)
    # 봉 주기 바꾸면 그 주기 그림만 (W → 0, D → 1)
    await pg.evaluate("() => setRange('W')")
    await pg.wait_for_timeout(1800)
    w = await pg.evaluate("() => ({ range: CH.range, n: CH.drawList.length })")
    await pg.evaluate("() => setRange('D')")
    await pg.wait_for_timeout(1800)
    d = await pg.evaluate("() => ({ range: CH.range, n: CH.drawList.length })")
    check(f"[{tag}] ⑤ 봉 주기별 분리 — 주봉 {w['n']}개 · 일봉 복귀 {d['n']}개", w["range"] == "W" and w["n"] == 0 and d["range"] == "D" and d["n"] == 1, {"W": w, "D": d})
    # 전체 삭제(초기화) → 저장 키 삭제
    await pg.evaluate("() => { const b = document.querySelector('#chartDraw [data-dt=\"clear\"]'); if (b) b.click(); }")
    await pg.wait_for_timeout(500)
    cl = await pg.evaluate("() => ({ n: CH.drawList.length, stored: JSON.parse(localStorage.getItem('ml.drawings.1')||'{}'), hasKey: ('005930|D' in (JSON.parse(localStorage.getItem('ml.drawings.1')||'{}'))) })")
    check(f"[{tag}] ⑤ '전체 삭제'(초기화) → 그림 0 · localStorage 에서 키 삭제(hasKey={cl['hasKey']})", cl["n"] == 0 and cl["hasKey"] is False, {"stored": cl["stored"], "hasKey": cl["hasKey"]})
    await pg.evaluate("() => { try { closeSheet(); } catch (_) {} }")
    await pg.wait_for_timeout(400)


# ══════════════════════════ ⑥ 헤더 로고 → 홈 맨 위 ══════════════════════════
async def brand_checks(pg, tag, env):
    el = await pg.evaluate("""() => { const b = document.querySelector('#brandHome'); if (!b) return null;
      return { tag: b.tagName, cls: b.className, cursor: getComputedStyle(b).cursor, label: b.getAttribute('aria-label'),
        h1: !!b.querySelector('.brand-name[role=heading]'), title: (b.querySelector('.brand-name')||{}).textContent||'' }; }""")
    check(f"[{tag}] ⑥ 헤더 로고 = <button#brandHome> · cursor:{el['cursor'] if el else None} · 라벨 '{el['label'] if el else ''}'",
          bool(el) and el["tag"] == "BUTTON" and el["cursor"] == "pointer" and el["title"] == "마켓라이브" and el["h1"], el)
    # 다른 탭 + 스크롤 상태에서 클릭 → home + scroll 0
    await pg.evaluate("() => { setNav('market'); }")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => { const m = document.getElementById('main'); m.scrollTop = 420; }")
    await pg.wait_for_timeout(250)
    before = await pg.evaluate("() => ({ nav: state.nav, top: document.getElementById('main').scrollTop })")
    await pg.evaluate("() => document.querySelector('#brandHome').click()")
    await pg.wait_for_timeout(700)
    after = await pg.evaluate("() => ({ nav: state.nav, top: document.getElementById('main').scrollTop, homeHidden: document.getElementById('view-home').hidden })")
    check(f"[{tag}] ⑥ 시장 탭(scrollTop {before['top']})에서 로고 클릭 → home 전환 + 스크롤 0 ({after['nav']}, {after['top']})",
          before["nav"] != "home" and after["nav"] == "home" and after["top"] == 0 and after["homeHidden"] is False, {"before": before, "after": after})
    # 모달(관심종목 관리) 열고 + 스크롤 상태 → 클릭 → 모달 닫고 home + scroll 0
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { watchMgrOpen(); const m = document.getElementById('main'); m.scrollTop = 360; }")
    await pg.wait_for_timeout(400)
    b2 = await pg.evaluate("() => ({ nav: state.nav, top: document.getElementById('main').scrollTop, modal: !document.querySelector('#wmModal').hidden })")
    await pg.evaluate("() => document.querySelector('#brandHome').click()")
    await pg.wait_for_timeout(700)
    a2 = await pg.evaluate("() => ({ nav: state.nav, top: document.getElementById('main').scrollTop, modal: !document.querySelector('#wmModal').hidden, back: !document.querySelector('#wmBack').hidden })")
    check(f"[{tag}] ⑥ 모달 열린 채(scrollTop {b2['top']}) 로고 클릭 → 모달 닫힘 + home + 스크롤 0",
          b2["modal"] and (not a2["modal"]) and (not a2["back"]) and a2["nav"] == "home" and a2["top"] == 0, {"before": b2, "after": a2})
    # 이미 home 인 상태에서 아래로 스크롤 → 클릭 → 맨 위
    await pg.evaluate("() => { const m = document.getElementById('main'); m.scrollTop = 500; }")
    await pg.wait_for_timeout(200)
    await pg.evaluate("() => document.querySelector('#brandHome').click()")
    await pg.wait_for_timeout(500)
    top2 = await pg.evaluate("() => ({ nav: state.nav, top: document.getElementById('main').scrollTop })")
    check(f"[{tag}] ⑥ home 에서 스크롤 500 → 로고 클릭 → 맨 위({top2['top']})", top2["nav"] == "home" and top2["top"] == 0, top2)


# ══════════════════════════ ③ PC 홈 레이아웃 ══════════════════════════
PC_HOME_JS = """() => {
  const q = (s) => document.querySelector(s);
  const m = document.getElementById('main');
  const st = m ? m.scrollTop : 0;
  const R = (s) => { const e = q(s); if (!e) return null; const r = e.getBoundingClientRect(); return {x:Math.round(r.x), y:Math.round(r.y + st), w:Math.round(r.width), h:Math.round(r.height), r:Math.round(r.right), b:Math.round(r.bottom + st)}; };
  const home = q('.home'); const hr = home ? home.getBoundingClientRect() : null; const hcs = home ? getComputedStyle(home) : null;
  const qg = q('#hMktSec .qgrid'); const qcs = qg ? getComputedStyle(qg) : null;
  const bot = q('#v480HomeBottomSlot');
  const kids = bot ? [...bot.children].map((c) => { const r = c.getBoundingClientRect(); return {cls: c.className.split(' ').filter(x=>x.startsWith('w480-')).join('.'), x:Math.round(r.x), y:Math.round(r.y+st), w:Math.round(r.width), h:Math.round(r.height)}; }) : [];
  const qcs2 = [...document.querySelectorAll('#hMktSec .qc')].map(e => { const r = e.getBoundingClientRect(); return {x:Math.round(r.x), y:Math.round(r.y+st)}; });
  const rows = new Set(qcs2.map(c => c.y)).size; const cols = new Set(qcs2.map(c => c.x)).size;
  return { home: hr ? {x:Math.round(hr.x), w:Math.round(hr.width), h:Math.round(hr.height)} : null,
    align: hcs ? hcs.alignItems : '', maxW: hcs ? hcs.maxWidth : '', qCols: qcs ? qcs.gridTemplateColumns.split(' ').length : 0,
    qcN: qcs2.length, qcRows: rows, qcCols: cols,
    mkt: R('#hMktSec'), sent: R('#hSentSec'), trend: R('#hTrendSec'), watch: R('#hWatchSec'), cal: R('#hCalSec'), news: R('#hNewsSec'), fine: R('.hfine'), bottom: R('#v480HomeBottomSlot'),
    watchRows: (q('#hWatch') || {children: []}).children.length, kids,
    tv: R('#hTvDcv'), tvCap: (q('#hTvDcap')||{}).innerText ? q('#hTvDcap').innerText.replace(/\\s+/g,' ').slice(0,80) : '',
    btn: R('#hTrendSec [data-minicap="trend"]'),
    overflowX: document.documentElement.scrollWidth - window.innerWidth,
    overMain: (m ? m.scrollWidth - m.clientWidth : 0),
  };
}"""


async def pc_layout_checks(pg, tag, env):
    for _ in range(26):
        await pg.wait_for_timeout(700)
        st = await pg.evaluate("() => ({ tvd: (typeof TVD !== 'undefined') ? TVD.days.length : 0, data: !!(typeof MKT_TREND !== 'undefined' && MKT_TREND.data), qc: document.querySelectorAll('#hMktSec .qc').length, w: (document.querySelector('#hWatch')||{children:[]}).children.length||0, news: document.querySelectorAll('#hNews .hrow, #hNews .newsrow').length })")
        if st["tvd"] > 0 and st["data"] and st["qc"] >= 8 and st["w"] >= 8:
            break
    await pg.wait_for_timeout(1500)
    h = await pg.evaluate(PC_HOME_JS)
    mkt, sent, trend, watch, cal, news = h["mkt"], h["sent"], h["trend"], h["watch"], h["cal"], h["news"]
    check(f"[{tag}] ③ PC 그리드 — align-items:{h['align']} · max-width:{h['maxW']} · 홈 폭 {h['home']['w']} · overflowX {h['overflowX']}",
          h["align"] == "start" and h["maxW"] == "1320px" and h["home"] and h["home"]["w"] <= 1320 and h["overflowX"] == 0 and h["overMain"] <= 0, {"home": h["home"], "align": h["align"], "maxW": h["maxW"], "ox": h["overflowX"], "om": h["overMain"]})
    check(f"[{tag}] ③ 글로벌 지수 5열 × 2행(10카드 꽉 참) · 시장 카드 {mkt['w']}×{mkt['h']} ↔ 심리 카드 {sent['w']}×{sent['h']} 높이 일치",
          h["qCols"] == 5 and h["qcN"] >= 8 and h["qcRows"] == 2 and h["qcCols"] == 5 and abs(mkt["h"] - sent["h"]) <= 3 and mkt["y"] == sent["y"] and sent["x"] > mkt["r"], h)
    check(f"[{tag}] ③ 매매동향 카드 좌측(행2~4 span, {trend['w']}×{trend['h']}) · 우측 열 관심→일정→속보 바닥 정렬(매동 {trend['b']} ↔ 속보 {news['b']})",
          trend["x"] == mkt["x"] and trend["y"] > mkt["y"] and watch["x"] == sent["x"] and cal["x"] == sent["x"] and news["x"] == sent["x"]
          and watch["y"] > sent["y"] and cal["y"] > watch["y"] and news["y"] > cal["y"] and abs(news["b"] - trend["b"]) <= 24, {"trend": trend, "watch": watch, "cal": cal, "news": news})
    check(f"[{tag}] ③ PC 홈 관심종목 {h['watchRows']}행(≥8) · 하단 슬롯 — 좌 funs+rank / 우 ss(2행 span) · 우측 열 빈 구멍 없음",
          h["watchRows"] >= 8 and len(h["kids"]) >= 3 and h["kids"][0]["x"] == h["kids"][1]["x"] and h["kids"][2]["x"] > h["kids"][1]["x"]
          and h["kids"][2]["y"] == h["kids"][0]["y"] and h["fine"]["y"] > news["b"] - 30 and h["bottom"]["y"] > h["fine"]["y"], {"watchRows": h["watchRows"], "kids": h["kids"], "fine": h["fine"], "bottom": h["bottom"]})
    check(f"[{tag}] ③ PC 매매동향 카드 안 일별 거래대금 차트({h['tv']['w']}×{h['tv']['h']}) + 📷 버튼 우측 고정 · 캡션 '{h['tvCap'][:50]}'",
          bool(h["tv"]) and 60 <= h["tv"]["h"] <= 80 and h["tv"]["w"] > 500 and "KRX" in h["tvCap"] and "NXT" in h["tvCap"]
          and bool(h["btn"]) and (trend["r"] - h["btn"]["r"]) <= 26, {"tv": h["tv"], "btn": h["btn"], "trend": trend})
    # 스크린샷: 시장·심리·매매동향·관심종목 구역이 보이게 스크롤
    base_env = env.replace("-pc", "")
    await pg.evaluate("() => { const m = document.getElementById('main'); const e = document.getElementById('hMktSec'); m.scrollTop = e.getBoundingClientRect().top + m.scrollTop - 76; }")
    await pg.wait_for_timeout(600)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41230-{base_env}-home-pc.png"))
    # 전체 홈(세로로 긴 뷰포트) 스크린샷
    await pg.set_viewport_size({"width": 1280, "height": 2500})
    await pg.evaluate("() => { const m = document.getElementById('main'); m.scrollTop = 0; }")
    await pg.wait_for_timeout(800)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41230-{base_env}-home-pc-full.png"))
    await pg.set_viewport_size({"width": 1280, "height": 800})
    await pg.wait_for_timeout(500)


# ══════════════════════════ 런타임 ══════════════════════════
async def runtime(p, base, tag, env, is_live):
    b = await p.chromium.launch(headless=True)
    mobile = not env.endswith("pc")
    vp = {"width": 390, "height": 844} if mobile else {"width": 1280, "height": 800}
    ctx = await b.new_context(viewport=vp, locale="ko-KR", device_scale_factor=2 if mobile else 1,
                              **(dict(user_agent=UA_MOB, has_touch=True, is_mobile=True) if mobile else {}))
    pg = await ctx.new_page()
    errs, bad, ext = [], [], []
    new_listeners(pg, errs, bad, ext)
    ver = await open_home(pg, base)
    check(f"[{tag}] {vp['width']}×{vp['height']} 로드 — VERSION v4.12.30 · JS 예외 0", ver == "v4.12.30" and not errs, {"ver": ver, "errs": errs[:3]})

    if mobile:
        await turnover_checks(pg, tag, env, True)
        await ai_checks(pg, tag, env)
        await watch_mgr_checks(pg, tag, env)
        await draw_checks(pg, tag, env)
        await brand_checks(pg, tag, env)
    else:
        await pc_layout_checks(pg, tag, env)
        await brand_checks(pg, tag, env)

    check(f"[{tag}] JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad, {"errs": errs[:4], "bad": bad[:4], "ext": len(ext)})
    if ext:
        note(f"[{tag}] 외부 구글뉴스 프록시 503 {len(ext)}건(상류 차단 · 앱은 폴백 처리)", ext[:2])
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
    endpoint_checks(args.live)

    if args.local:
        httpd = serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            await runtime(p, base, "local·모바일", "local", False)
            await runtime(p, base, "local·PC", "local-pc", False)
        httpd.shutdown()

    if args.live:
        async with async_playwright() as p:
            await runtime(p, LIVE, "live·모바일", "live", True)
            await runtime(p, LIVE, "live·PC", "live-pc", True)

    print(f"\n===== v4.12.30 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if NOTES:
        print("NOTES:")
        for n in NOTES:
            print("  *", n)
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41230-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "notes": NOTES, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

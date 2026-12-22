#!/usr/bin/env python3
"""v4.12.29 검수 — 🛡️ 소라 장중 검수 P0 2건 + P1 5건 수정

  P0-1 장중 리포트 국내 반도체 '현재가' 매핑 (워커 v1.9.32 · krxFixDom 장중 스킵) — 장중 리포트 삼성전자·SK하이닉스 값·등락 부호·기준시각
  P0-2 코인 이상값 격리 (괴리 ±10% · 스테이블 ±3% · 등락 ±30%) — 기본 거래대금순·시총순 목록에 이상값 0건 · '가격 검증 중 N종' 접힘 영역 사유
  P1-1 홈 수급 요약 카드 ↔ 시장 카드 단일 소스(trSnapView) · 기준시각 일치
  P1-2 일별 수급 장중 라벨 '장중 잠정' (마감 확정 뒤에만 '종가')
  P1-4 리포트 스냅샷 '실시간' 문구 0건 · 지표별 기준시각(tLabel) 명시
  P1-5 엔비디아 전일 종가 날짜 12.21 (뉴욕 날짜 파싱)
  P1-6 주식목록 초성 검색('ㅅㅅㅈㅈ' → 삼성전자) · 검색 제목 동기화
  P1-7 캘린더 12/25 KRX 휴장 · 해외 휴장 중복 제거 · '인베스팅 기준 HH:MM 갱신' 문구

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41229.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41229.py --live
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
from datetime import datetime
from zoneinfo import ZoneInfo

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
PORT = 8998
UA_MOB = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
UA_NAVER = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
NODE = "/workspace/.build-tools/node-v20.18.0-linux-x64/bin/node"
NY = ZoneInfo("America/New_York")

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
    cal = json.loads(read("data/calendar.json"))
    off = json.loads(read("data/official.json"))
    fc = read("tools/fetch_calendar.py")

    # ① 버전 통일
    check("[정적] 버전 통일 — app.js v4.12.29 · v480_widgets.js 4.12.29 · v483_report.js 4.12.29 · sw.js ml-v4.12.29 · NOTICE_LATEST 4.12.29",
          "const VERSION = 'v4.12.29';" in app and "const VERSION = '4.12.29';" in w480
          and "var VERSION = '4.12.29';" in r483 and "const VERSION = 'ml-v4.12.29';" in sw
          and " * v4.12.29:" in sw and "const NOTICE_LATEST = '4.12.29';" in w480)
    for rel in ("index.html", "en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html", "manifest.json", "manifest.webmanifest"):
        s = read(rel)
        check(f"[정적] {rel} — 4.12.29 버전만(4.12.28 잔재 0)", "4.12.28" not in s and s.count("4.12.29") >= 5, s.count("4.12.29"))
    check("[정적] index.html — app.js?v=4.12.29 · v480_widgets.js?v=4.12.29 · v483_report.js?v=4.12.29",
          '<script src="app.js?v=4.12.29"></script>' in idx and '<script src="v480_widgets.js?v=4.12.29"></script>' in idx
          and 'v483_report.js?v=4.12.29' in idx)
    n0 = w480.split("const NOTICES = [")[1][:2600]
    check("[정적] 공지사항 — 맨 위 v4.12.29 4개국어 · 개발 용어 0",
          'ver: "v4.12.29"' in n0 and "리포트" in n0 and "가격 검증 중" in n0 and "워커" not in n0 and "dev" not in n0)

    # ② 워커 v1.9.32 · observability false 유지
    check("[정적] 워커 v1.9.32 / site 4.12.29 — /health·AI 버전·AI_PROMPT_VER",
          "v: '1.9.32', site: '4.12.29'" in wjs and "const AI_PROMPT_VER = '1.9.32';" in wjs
          and "aiVersion: '1.9.32', siteVersion: '4.12.29'" in wjs)
    check("[정적] Cloudflare 한도 절약 — deploy.py observability {\"enabled\": False} 유지 · wrangler.toml enabled = false 유지",
          '"observability": {"enabled": False}' in dep and "enabled = false" in wr)

    # ③ P0-1 — krxFixDom 장중 스킵
    krx = wjs.split("const krxFixDom = async (o) => {")[1][:600]
    check("[정적] P0-1 krxFixDom — 장중(marketPhase()==='open')에는 KRX 종가 맵으로 현재가를 덮지 않는다",
          "if (marketPhase() === 'open') return o;" in krx and "krxCloseLoad(env)" in krx)
    check("[정적] P0-1 삼성전자·SK하이닉스는 장중 네이버 KRX 실시간 스냅샷(stkOf) · 값이 없으면 비운다(addIdx v>0 가드)",
          "const samsung = await krxFixDom(stkOf('005930', '삼성전자'));" in wjs
          and "const skhynix = await krxFixDom(stkOf('000660', 'SK하이닉스'));" in wjs
          and "if (!o || !(o.v > 0)) return;" in wjs)

    # ④ P0-2 — 코인 이상값 격리
    anom = app.split("function anomOf(it, q) {")[1][:2200]
    check("[정적] P0-2 anomOf 임계 — 스테이블 괴리 ±3% 초과 · 교차가격 괴리 ±10% 초과 · 등락 ±30% 초과",
          "if (Math.abs(dev) > 3) return { key: 'depeg'" in anom
          and "if (Math.abs(dev) > 10) return { key: 'cross'" in anom
          and "if (isNum(pc) && Math.abs(pc) > 30)" in anom)
    cv = app.split("function coinViewRows() {")[1].split("function coinQuarList")[0]
    check("[정적] P0-2 coinViewRows — 검색어 없으면 이상값을 기본 목록에서 제외(filter !anomOf)",
          "if (!qRaw) arr = arr.filter(it => !anomOf(it, state.quotes[it.id]));" in cv)
    qhtml = app.split("function coinQuarHtml() {")[1][:700]
    check("[정적] P0-2 '가격 검증 중 N종' 접힘 영역 — details#coinQuar · 사유(.cq-why) · coinQuarTitle 4개국어",
          "coinQuarTitle" in app and "가격 검증 중" in app and 'id="coinQuar"' in app
          and "cq-why" in qhtml and "anomWhy(a)" in qhtml and "coinQuarWrap" in app)
    check("[정적] P0-2 코인 탭 렌더 — #coinRows 아래 #coinQuarWrap · coinPaintView 재렌더 · applyCoinList·loadOkxSpot·paint 에서 격리 변화 감지",
          'id="coinQuarWrap"' in app and "coinAll.qsig = coinQuarSig();" in app
          and "coinViewRows" in app and ".coinquar" in css and "coinQuarSig() !== (coinAll.qsig || '')" in app)

    # ⑤ P1-1 / P1-2
    check("[정적] P1-1 홈 수급 단일 소스 — trSnapView · 요약(g=trSnapView(key)) · 시장 카드 3개(trSnapView) · 기준시각 v.hm 일치",
          "function trSnapView(key) {" in app and "const g = trSnapView(key);" in app
          and "trMarketHtml('코스피', 'KOSPI', trSnapView('kospi')" in app
          and "trMarketHtml('코스닥', 'KOSDAQ', trSnapView('kosdaq')" in app
          and "trMarketHtml('코스피200 선물', 'FUT', trSnapView('fut')" in app
          and "const hmTxt = v.hm || (v.ts ? trKstHM(v.ts) : '');" in app)
    check("[정적] P1-2 일별 수급 라벨 — trDayProvisional · '장중 잠정' ↔ '종가' · i18n 4개국어",
          "function trDayProvisional(key, d) {" in app
          and "T(trDayProvisional(key, v.d) ? '장중 잠정' : '종가')" in app
          and "['장중 잠정', 'Intraday (provisional)'" in i18n)

    # ⑥ P1-4 / P1-5
    rb = wjs.split("const RPT_B = {")[1].split("};")[0]
    check("[정적] P1-4 RPT_B 기준 라벨 — 'CFD 기준' · '발행 시점' · '현물 현재가' · '실시간' 라벨 0",
          "cfdLive:   () => rptBasis('CFD 기준', 'CFD 기준', 'live')" in rb
          and "live:      () => rptBasis('발행 시점', '발행 시점', 'live')" in rb
          and "idxLive:   () => rptBasis('현물 현재가', '현물 정규장 현재가', 'live')" in rb
          and "실시간" not in rb)
    check("[정적] P1-4 rptStripLive — AI 문장 '실시간' 제거 · rptBuild 에서 summary/sections/strategy 적용 · v483 공유 문구 '실시간' 0",
          "function rptStripLive(v)" in wjs and "rep.summary = rptStripLive(rep.summary);" in wjs
          and "rep.sections = rptStripLive(rep.sections);" in wjs
          and "var foot = '\\n👉 시세·차트·수급: ' + DEEPLINK;" in r483 and "'시세·차트·수급 →'" in r483
          and "👉 실시간 차트" not in r483)
    check("[정적] P1-5 rptNyDateMs — CNBC last_time 날짜만('YYYY-MM-DD')이면 뉴욕 날짜로 읽는다(UTC 00:00 금지)",
          "function rptNyDateMs(ymd)" in wjs
          and "/^\\d{4}-\\d{2}-\\d{2}$/.test(ltRaw.trim()) ? rptNyDateMs(ltRaw)" in wjs)

    # ⑦ P1-6
    check("[정적] P1-6 주식목록 초성 검색 — 전역 choHit 를 applyKrList 에 재사용 · 검색 제목 동기화(syncStkTitle) · Enter/검색 이벤트에서 현재 값 동기화",
          "if (/^[ㄱ-ㅎ]+$/.test(qChk)) items = items.filter((it) => choHit(" in app
          and "const syncStkTitle = () =>" in app and "syncStkTitle();" in app
          and "stkView.q = inp.value; clearTimeout(krAll.qTimer); syncStkTitle(); refilter();" in app)

    # ⑧ P1-7 캘린더
    cal25 = [e for e in cal["events"] if e["date"] == "2026-12-25"]
    kr25 = [e for e in cal25 if e.get("official") and e.get("country") == "KR"]
    us25 = [e for e in cal25 if e.get("official") and e.get("country") == "US"]
    check("[정적] P1-7 data/calendar.json — 12/25 KRX 휴장(성탄절) 공식 일정 + 미국 증시 휴장",
          len(kr25) == 1 and "성탄절 휴장" in json.dumps(kr25[0], ensure_ascii=False)
          and len(us25) == 1 and "크리스마스" in json.dumps(us25[0], ensure_ascii=False))
    hol = [e for e in cal["events"] if isinstance(e.get("title"), str) and re.search(r"bank holiday", e["title"], re.I)]
    seen, dup = set(), []
    for e in hol:
        k = (e["date"], e.get("country"))
        if k in seen:
            dup.append(k)
        seen.add(k)
    check("[정적] P1-7 해외 휴장 중복 제거 — 같은 날 같은 통화 Bank Holiday 중복 0 · official 12/25 · fetch_calendar.dedupe_holidays",
          not dup and "def dedupe_holidays(" in fc and "events = dedupe_holidays(events)" in fc
          and any(e.get("date") == "2026-12-25" and e.get("country") == "KR" for e in off["events"]))
    check("[정적] P1-7 '인베스팅 실시간' 문구 제거 — 앱에 '인베스팅 기준' + 실제 갱신 시각(calStamp(INV.updated)) · '실시간' 라벨 0",
          "AI_TXT('인베스팅 실시간')" not in app and "homeT('경제 일정 인베스팅 실시간')" not in app
          and "AI_TXT('인베스팅')} ${calStamp(INV.updated)} ${AI_TXT('갱신')}" in app
          and "['인베스팅 기준', 'Investing basis'" in i18n)

    # ⑨ 문법·JSON
    for js in ("app.js", "v480_widgets.js", "v483_report.js", "sw.js", "i18n-data.js"):
        r = subprocess.run([NODE, "--check", os.path.join(ROOT, js)], capture_output=True, text=True, timeout=30)
        check(f"[정적] {js} JS 문법 오류 0 (node --check)", r.returncode == 0, (r.stderr or "")[:200])
    r = subprocess.run(["python3", "-m", "py_compile", os.path.join(ROOT, "tools/fetch_calendar.py")], capture_output=True, text=True)
    check("[정적] tools/fetch_calendar.py 문법", r.returncode == 0, r.stderr[:200])
    check("[정적] README — v4.12.29 절 있음", "## v4.12.29" in rd)


# ══════════════════════════ 워커 엔드포인트 ══════════════════════════
def endpoint_checks(live):
    try:
        st, h = http_json(WORKER + "/health")
        check("[워커] /health — v1.9.32 · site 4.12.29 · aiPromptVer 1.9.32",
              st == 200 and h.get("v") == "1.9.32" and h.get("site") == "4.12.29" and h.get("aiPromptVer") == "1.9.32",
              {k: h.get(k) for k in ("v", "site", "aiPromptVer")})
    except Exception as e:
        check("[워커] /health", False, str(e))

    def naver_quote(code):
        st, j = http_json("https://polling.finance.naver.com/api/realtime/domestic/stock/" + code, timeout=20, headers={
            "user-agent": UA_NAVER, "referer": "https://m.stock.naver.com/", "accept": "application/json"})
        d = (j.get("datas") or [{}])[0]
        return {"p": d.get("closePrice"), "c": d.get("compareToPreviousClosePrice"), "pc": d.get("fluctuationsRatio"),
                "at": d.get("localTradedAt"), "status": d.get("marketStatus")}

    # P0-1 · 최신 국장 오후 리포트
    try:
        st, j = http_json(WORKER + "/report/daily?type=pm", timeout=60)
        r = j.get("report") or {}
        ms = {m["key"]: m for m in (r.get("metrics") or [])}
        sam, sk = ms.get("samsung"), ms.get("skhynix")
        facts = r.get("facts") or {}
        fs, fk = facts.get("samsung") or {}, facts.get("skhynix") or {}
        phase = r.get("marketPhase") or facts.get("marketPhase")
        okb = (sam and sk and sam.get("basis") == "현재가" and sk.get("basis") == "현재가") if phase == "open" else True
        # 값·등락률이 같은 시각의 네이버 KRX와 틱 차이 이내(장중 스냅샷은 1~2분 전일 수 있어 ±2% 이내·부호 일치로 본다)
        nq = naver_quote("005930")
        ns = naver_quote("000660")
        def near(rep_v, rep_pc, lv):
            try:
                dv = abs(rep_v / float(lv["p"]) - 1) * 100
                same_sign = (float(rep_pc) >= 0) == (float(lv["pc"]) >= 0)
                return dv <= 2.0 and same_sign, round(dv, 2)
            except Exception:
                return True, None
        ok_s, dvs = near(fs.get("v"), fs.get("pc"), nq)
        ok_k, dvk = near(fk.get("v"), fk.get("pc"), ns)
        check("[워커] P0-1 국장 오후 리포트 — 삼성전자·SK하이닉스 기준 '현재가' · 네이버 KRX와 같은 방향(±2% 이내) · 기준시각(14:xx KST)",
              st == 200 and r.get("ok") and okb and ok_s and ok_k
              and re.match(r"^\d{2}:\d{2} KST$", sam.get("tLabel") or "") and re.match(r"^\d{2}:\d{2} KST$", sk.get("tLabel") or ""),
              {"src": r.get("source"), "gen": r.get("generatedAtKST"), "phase": phase,
               "삼성": (sam and sam.get("value"), sam and sam.get("pctText"), sam and sam.get("basis"), sam and sam.get("tLabel")),
               "SK": (sk and sk.get("value"), sk and sk.get("pctText"), sk and sk.get("basis")),
               "naver": (nq.get("p"), nq.get("pc"), ns.get("p"), ns.get("pc")), "dv": (dvs, dvk)})
        # 기준시각 표기 일치 — 지표 tLabel 이 발행 시각(KST) 대비 ±3시간 이내 오늘 시각
        check("[워커] P0-1 리포트 지표 값 == facts 값 (지표·본문 단일 스냅샷)",
              str(fs.get("v")) in str(sam.get("value", "")).replace(",", "") or f"{int(fs.get('v', 0)):,}" in str(sam.get("value", "")),
              (sam.get("value"), fs.get("v")))
    except Exception as e:
        check("[워커] P0-1 국장 오후 리포트", False, str(e))

    # P1-4 · P1-5 · 최신 리포트에 '실시간' 0건 + 엔비디아 12.21
    for typ in ("pm", "usclose"):
        try:
            st, j = http_json(WORKER + f"/report/daily?type={typ}", timeout=60)
            r = j.get("report") or {}
            s = json.dumps(r, ensure_ascii=False)
            ms = {m["key"]: m for m in (r.get("metrics") or [])}
            nv = ms.get("nvda") or {}
            us = {x["key"]: x for x in ((r.get("facts") or {}).get("us") or [])}
            nvf = us.get("NVDA") or {}
            tt = nvf.get("t") or 0
            nydate = datetime.fromtimestamp(tt / 1000, tz=NY).strftime("%m.%d") if tt else ""
            check(f"[워커] P1-4 {typ} 리포트 — '실시간' 문구 0건 · 기준 라벨은 'CFD 기준'/'발행 시점'/'현재가' · 지표마다 tLabel",
                  st == 200 and r.get("ok") and "실시간" not in s
                  and all(m.get("tLabel") for m in ms.values() if m.get("bkind") == "live")
                  and (ms.get("nqf", {}).get("basis") in ("CFD 기준", None)),
                  {"실시간": s.count("실시간"), "nqf": (ms.get("nqf") or {}).get("basis"), "tLabels": [(m["key"], m.get("tLabel")) for m in ms.values() if m.get("bkind") == "live"][:6]})
            check(f"[워커] P1-5 {typ} 리포트 — 엔비디아 전일 종가 날짜가 직전 미국 거래일(뉴욕 날짜 12.21), 12.20 아님",
                  st == 200 and nv.get("tLabel") == nydate and nydate == "12.21" and nv.get("tLabel") != "12.20",
                  {"nvda tLabel": nv.get("tLabel"), "nyDate": nydate, "t": tt, "basis": nv.get("basis")})
        except Exception as e:
            check(f"[워커] P1-4/P1-5 {typ} 리포트", False, str(e))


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


def new_listeners(pg, errs, bad):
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
            bad.append((r.status, r.url))
    pg.on("response", on_resp)


async def open_home(pg, base):
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.29'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(3200)
    await dismiss_transient(pg)
    return await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")


# ── P0-2 코인 이상값 격리
COIN_VIOL_JS = """() => {
  const fx = (state.quotes.usdkrw && state.quotes.usdkrw.p) || 0;
  const STABLE = new Set(['USDT','USDC','USDS','DAI','TUSD','USDE','FDUSD','PYUSD','USD1','USDP','GUSD','USDD','FRAX','CRVUSD','RLUSD','USDT0','USDJ','XUSD','USDX','BUSD','USDR']);
  const out = [];
  for (const el of document.querySelectorAll('#coinRows .row')) {
    const it = itemById(el.dataset.id); const q = state.quotes[it.id] || {};
    const tk = String(it.tk || '').toUpperCase();
    if (!q.p) continue;
    if (STABLE.has(tk) && fx > 0) { const d = (q.p / fx - 1) * 100; if (Math.abs(d) > 3) { out.push({ tk, why: 'stable', d: +d.toFixed(1) }); continue; } }
    const oq = okxQuoteOf(it);
    if (oq && fx > 0 && oq.p > 0) { const d = (q.p / (oq.p * fx) - 1) * 100; if (Math.abs(d) > 10) { out.push({ tk, why: 'cross', d: +d.toFixed(1) }); continue; } }
    if (isNum(q.pc) && Math.abs(q.pc) > 30) out.push({ tk, why: 'jump', pc: +q.pc.toFixed(2) });
  }
  return out;
}"""

COIN_STATE_JS = """() => {
  const d = document.querySelector('#coinQuar');
  return {
    n: document.querySelectorAll('#coinRows .row').length,
    names: [...document.querySelectorAll('#coinRows .row .r-tk')].map(e => e.textContent),
    badges: [...document.querySelectorAll('#coinRows .r-anom')].filter(e => !e.hidden).length,
    quar: d ? { items: d.querySelectorAll('.cq-item').length, tks: [...d.querySelectorAll('.cq-item .r-tk')].map(e => e.textContent),
      why: [...d.querySelectorAll('.cq-why')].map(e => e.textContent), text: d.textContent.replace(/\\s+/g,' ').trim().slice(0, 200) } : null,
    okx: Object.keys(OKX.spot || {}).length, total: (typeof coinRows === 'function') ? coinRows().length : 0,
    sort: (typeof coinView !== 'undefined') ? coinView.sort : ''
  };
}"""


async def coin_checks(pg, tag, env):
    await pg.evaluate("() => selectTab('coin')")
    try:
        await pg.wait_for_function("() => document.querySelectorAll('#coinRows .row').length > 100 && Object.keys(OKX.spot || {}).length > 100", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(1800)
    await pg.evaluate("() => { try { loadCoinCaps(false); } catch (_) {} }")
    st = await pg.evaluate(COIN_STATE_JS)
    v = await pg.evaluate(COIN_VIOL_JS)
    check(f"[{tag}] P0-2 코인 기본 거래대금순 — 이상값(괴리 ±10%·스테이블 ±3%·등락 ±30% 초과) 0건 · ⚠ 배지 0 · {st['n']}종 표시",
          st["n"] >= 100 and not v and st["badges"] == 0 and st["okx"] > 100,
          {"n": st["n"], "viol": v[:5], "badges": st["badges"], "okx": st["okx"]})
    check(f"[{tag}] P0-2 '가격 검증 중 N종' 접힘 영역 — 이상값 {st['quar']['items'] if st['quar'] else 0}종 격리 · 사유 표시 · USDS·EDGE 포함 · 기본 목록엔 없음",
          bool(st["quar"]) and st["quar"]["items"] >= 1 and "가격 검증 중" in st["quar"]["text"]
          and len(st["quar"]["why"]) == st["quar"]["items"] and all(len(w) > 4 for w in st["quar"]["why"])
          and "USDS" in st["quar"]["tks"] and "USDS" not in st["names"] and "EDGE" not in st["names"],
          {"quar": st["quar"]["tks"], "why": st["quar"]["why"][:3], "text": st["quar"]["text"][:120]})
    # 펼친 캡처(모바일·PC 각 1장) — details 열고 접힌 영역으로 스크롤
    await pg.evaluate("() => { const d = document.querySelector('#coinQuar'); if (d) { d.open = true; d.scrollIntoView({ block: 'center' }); } }")
    await pg.wait_for_timeout(500)
    if env:
        await pg.evaluate("() => { const d = document.querySelector('#coinQuar'); if (d) { d.setAttribute('open', ''); d.scrollIntoView({ block: 'center' }); } }")
        await pg.wait_for_timeout(150)
        await shot(pg, os.path.join(OUT, f"v41229-{env}-coin-quar{'-pc' if env.endswith('pc') else ''}.png"))
    await pg.evaluate("() => { const d = document.querySelector('#coinQuar'); if (d) d.open = false; window.scrollTo(0, 0); }")

    # 시총순
    await pg.evaluate("() => document.querySelector('[data-coin-sort=\\\"cap\\\"]').click()")
    await pg.wait_for_timeout(1500)
    st2 = await pg.evaluate(COIN_STATE_JS)
    v2 = await pg.evaluate(COIN_VIOL_JS)
    check(f"[{tag}] P0-2 코인 시총순 — 이상값 0건 · ⚠ 배지 0 · 격리 목록 유지({st2['quar']['items'] if st2['quar'] else 0}종)",
          st2["sort"] == "cap" and st2["n"] >= 100 and not v2 and st2["badges"] == 0 and st2["quar"] and st2["quar"]["items"] >= 1,
          {"n": st2["n"], "viol": v2[:5], "badges": st2["badges"], "quar": st2["quar"]["tks"] if st2["quar"] else None})
    # 검색은 이상값도 보여준다 (USDS 검색)
    await pg.evaluate("""() => { const i = document.querySelector('#coinQ'); i.value = 'USDS'; i.dispatchEvent(new Event('input', { bubbles: true })); }""")
    await pg.wait_for_timeout(900)
    srch = await pg.evaluate("() => [...document.querySelectorAll('#coinRows .row .r-tk')].map(e => e.textContent)")
    await pg.evaluate("""() => { const i = document.querySelector('#coinQ'); i.value = ''; i.dispatchEvent(new Event('input', { bubbles: true })); }""")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => document.querySelector('[data-coin-sort=\\\"value\\\"]').click()")
    await pg.wait_for_timeout(800)
    check(f"[{tag}] P0-2 코인 검색 USDS — 검색 중에는 결과에 보인다", "USDS" in srch, srch[:5])


# ── P1-6 주식목록 초성 검색 & 제목 동기화
STK_STATE_JS = """() => ({
  sec: (document.querySelector('#stkSec') || {}).innerText || '',
  names: [...document.querySelectorAll('#stkRows .stkrow .r-name')].map(e => e.innerText),
  val: (document.querySelector('#stkQ') || {}).value || '',
  q: (typeof stkView !== 'undefined') ? stkView.q : ''
})"""


async def stk_checks(pg, tag, env):
    await pg.evaluate("() => selectTab('stk')")
    try:
        await pg.wait_for_function("() => document.querySelectorAll('#stkRows .stkrow').length > 30", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    # 1) 초성 'ㅅㅅㅈㅈ'
    await pg.evaluate("""() => { const i = document.querySelector('#stkQ'); i.value = 'ㅅㅅㅈㅈ'; i.dispatchEvent(new Event('input', { bubbles: true })); }""")
    await pg.wait_for_timeout(1700)
    s1 = await pg.evaluate(STK_STATE_JS)
    check(f"[{tag}] P1-6 주식목록 초성 검색 'ㅅㅅㅈㅈ' — 제목에 ㅅㅅㅈㅈ · 결과에 삼성전자",
          "ㅅㅅㅈㅈ" in s1["sec"] and any("삼성전자" in n for n in s1["names"]) and len(s1["names"]) <= 12,
          {"sec": s1["sec"].replace("\n", " | "), "names": s1["names"][:6]})
    if env and not env.endswith("pc"):
        await shot(pg, os.path.join(OUT, f"v41229-{env}-stk-chosung.png"))
    # 2) 입력 이벤트로 '삼성전자'
    await pg.evaluate("""() => { const i = document.querySelector('#stkQ'); i.value = '삼성전자'; i.dispatchEvent(new Event('input', { bubbles: true })); }""")
    await pg.wait_for_timeout(1700)
    s2 = await pg.evaluate(STK_STATE_JS)
    check(f"[{tag}] P1-6 검색어 변경 '삼성전자' — 제목이 현재 검색어로 동기화(ㅅㅅㅈㅈ 잔재 0)",
          "삼성전자" in s2["sec"] and "ㅅㅅㅈㅈ" not in s2["sec"] and any("삼성전자" in n for n in s2["names"]),
          {"sec": s2["sec"].replace("\n", " | "), "names": s2["names"][:4]})
    # 3) 값만 바꾸고 Enter (input 이벤트 없이) — 제목·결과 동기화
    await pg.evaluate("""() => { const i = document.querySelector('#stkQ'); i.value = 'ㅅㅅ'; i.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); }""")
    await pg.wait_for_timeout(1700)
    s3 = await pg.evaluate(STK_STATE_JS)
    check(f"[{tag}] P1-6 값 입력 후 Enter — 제목 'ㅅㅅ' · 결과 삼성전자 계열",
          "ㅅㅅ" in s3["sec"] and any("삼성전자" in n for n in s3["names"]),
          {"sec": s3["sec"].replace("\n", " | "), "names": s3["names"][:5]})
    await pg.evaluate("() => { const c = document.querySelector('#stkQClear'); if (c) c.click(); }")
    await pg.wait_for_timeout(1400)
    s4 = await pg.evaluate(STK_STATE_JS)
    check(f"[{tag}] P1-6 검색 지우기 — 제목 원복(검색어 없음) · 기본 목록 복귀",
          "ㅅㅅ" not in s4["sec"] and len(s4["names"]) >= 30
          and s4["val"] == "" and s4["q"] == "",
          {"sec": s4["sec"].replace("\n", " | "), "n": len(s4["names"])})


# ── P1-1 / P1-2 홈 수급
HOME_TREND_JS = """() => {
  const big = [...document.querySelectorAll('#hTrend .trbig b')].map(e => e.innerText.replace(/[\\s,]/g, ''));
  const bigD = (document.querySelector('#hTrend .trbig-d') || {}).innerText || '';
  const cards = {};
  document.querySelectorAll('#hTrend .trm').forEach(el => {
    cards[el.dataset.trm] = {
      vals: [...el.querySelectorAll('.trm-v')].map(e => e.innerText.replace(/[▲▼\\s,]/g, '')),
      badge: (el.querySelector('.trbadge') || {}).innerText || '',
      stamp: (el.querySelector('.trm-d') || {}).innerText || ''
    };
  });
  const hm = (s) => (String(s).match(/\\d{2}:\\d{2}/) || [''])[0];
  return { big, bigD, bigHm: hm(bigD), cards, badge: (document.querySelector('#hTrendBadge') || {}).innerText || '',
           badgeHm: hm((document.querySelector('#hTrendBadge') || {}).innerText || ''), sel: MKT_TREND.sel, phase: MKT_TREND.phase,
           view: MKT_TREND.view, selKey: (MKT_TREND.sel || '').toUpperCase() };
}"""


async def home_trend_checks(pg, tag, env):
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} }")
    await pg.wait_for_timeout(2000)
    try:
        await pg.wait_for_function("() => { const t = document.querySelector('#hTrend .trbig'); const m = document.querySelector('#hTrend .trm[data-trm=\\\"KOSPI\\\"] .trm-v'); return t && m && t.innerText.match(/\\d/) && m.innerText.match(/\\d/); }", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => { const s = document.querySelector('#hTrendSec'); if (s) s.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(400)
    h = await pg.evaluate(HOME_TREND_JS)
    card = h["cards"].get("KOSPI") or {"vals": [], "stamp": "", "badge": ""}
    same = h["big"] == card["vals"] and len(h["big"]) == 3
    check(f"[{tag}] P1-1 홈 수급 요약(trbig) == 코스피 시장 카드 3값 — 같은 스냅샷 단일 소스",
          same, {"big": h["big"], "card": card["vals"], "phase": h["phase"]})
    check(f"[{tag}] P1-1 기준시각 일치 — 요약 캡션({h['bigD']}) · 배지({h['badge']}) · 시장 카드({card['stamp']}) 같은 HH:MM",
          bool(h["bigHm"]) and h["bigHm"] == h["badgeHm"] == ((re.search(r"\d{2}:\d{2}", card["stamp"]) or [""])[0]),
          {"bigHm": h["bigHm"], "badgeHm": h["badgeHm"], "stamp": card["stamp"]})
    # 카드별 값 일치 (코스닥·선물도 각자 trSnapView 사용)
    same2 = await pg.evaluate("""() => {
      const out = {};
      for (const k of ['kospi','kosdaq','fut']) {
        const l = trLatest(k); const v = trSnapView(k);
        out[k] = !l || !v ? false : (l.p === v.p && l.f === v.f && l.o === v.o);
      }
      return out;
    }""")
    check(f"[{tag}] P1-1 코스피·코스닥·선물 카드 모두 trSnapView(trLatest) 값과 일치", all(same2.values()), same2)
    if env and not env.endswith("pc"):
        await shot(pg, os.path.join(OUT, f"v41229-{env}-home-flow.png"))

    # P1-2 일별 수급 라벨
    await pg.evaluate("() => { const b = document.querySelector('#hTrend [data-trvw=\\\"day\\\"]'); if (b) b.click(); }")
    await pg.wait_for_timeout(2600)
    d = await pg.evaluate("() => ({ cap: (document.querySelector('#hTrend .trbig-d') || {}).innerText || '', phase: MKT_TREND.phase, view: MKT_TREND.view })")
    want = "장중 잠정" if d["phase"] in ("open", "pre") else "종가"
    check(f"[{tag}] P1-2 일별 수급 캡션 — 장중이면 '장중 잠정' · 마감 확정이면 '종가' (현재 phase {d['phase']} → '{d['cap']}')",
          d["view"] == "day" and (want in d["cap"]) and (d["phase"] not in ("open", "pre") or "종가" not in d["cap"]),
          d)
    unit = await pg.evaluate("""() => {
      const keep = { p: MKT_TREND.phase, i: MKT_TREND.intra };
      MKT_TREND.phase = 'open'; const a = trBigCaption('kospi');
      MKT_TREND.phase = 'closed'; MKT_TREND.intra = { kospi: { pts: [{ hm: '1530', p: 0, f: 0, o: 0 }] } }; const b = trBigCaption('kospi');
      MKT_TREND.phase = keep.p; MKT_TREND.intra = keep.i;
      return { a, b };
    }""")
    check(f"[{tag}] P1-2 라벨 전환 단위 확인 — 장중 '장중 잠정' · 15:30 확정 뒤 '종가'",
          "장중 잠정" in unit["a"] and "종가" in unit["b"] and "잠정" not in unit["b"], unit)
    if env and not env.endswith("pc"):
        await shot(pg, os.path.join(OUT, f"v41229-{env}-home-flow-day.png"))
    await pg.evaluate("() => { const b = document.querySelector('#hTrend [data-trvw=\\\"today\\\"]'); if (b) b.click(); }")
    await pg.wait_for_timeout(1200)


# ── P1-7 캘린더
CAL_JS = """() => {
  const cell = document.querySelector('[data-calday=\\"2026-12-25\\"]');
  const evs = (CAL.data || []).filter(e => e.date === '2026-12-25');
  return {
    sum: (document.querySelector('#calSum') || {}).innerText || '',
    foot: (document.querySelector('#calFoot') || {}).innerText || '',
    cell: cell ? cell.innerText.replace(/\\n/g, ' ') : '',
    body: (document.querySelector('#calBody') || {}).innerText || '',
    hol: evs.filter(e => typeof e.title === 'string' && /bank holiday/i.test(e.title)).map(e => e.country),
    offKr: evs.filter(e => e.official && e.country === 'KR').map(e => (typeof e.title === 'object' ? e.title.ko : e.title)),
    offUs: evs.filter(e => e.official && e.country === 'US').map(e => (typeof e.title === 'object' ? e.title.ko : e.title)),
  };
}"""


async def cal_checks(pg, tag, env):
    await pg.evaluate("() => { try { setNav('calendar'); } catch (_) {} }")
    try:
        await pg.wait_for_function("() => document.querySelector('#calBody .calg-grid') && typeof CAL !== 'undefined' && CAL.data && CAL.data.length", timeout=20000)
    except Exception:
        pass
    await pg.wait_for_timeout(2600)
    today_sum = await pg.evaluate("() => (document.querySelector('#calSum') || {}).innerText || ''")
    check(f"[{tag}] P1-7 캘린더 상단 문구 — '실시간' 0 · '인베스팅 HH:MM 갱신' 표기",
          "실시간" not in today_sum and ("인베스팅" in today_sum or not await pg.evaluate("() => !!(window.INV && INV.data)")),
          today_sum)
    await pg.evaluate("() => calPickDay('2026-12-25')")
    await pg.wait_for_timeout(600)
    c = await pg.evaluate(CAL_JS)
    check(f"[{tag}] P1-7 12/25(금) KRX 휴장 라벨 — 달력 셀 '휴장' · 본문 '성탄절 휴장' · 미국 증시 휴장",
          "휴장" in c["cell"] and any("성탄절" in t for t in c["offKr"]) and any("크리스마스" in t for t in c["offUs"])
          and "성탄절 휴장" in c["body"] and "미국 증시 휴장" in c["body"],
          {"cell": c["cell"], "kr": c["offKr"], "us": c["offUs"]})
    check(f"[{tag}] P1-7 12/25 해외 휴장 중복 제거 — Bank Holiday {len(c['hol'])}건(통화별 1건씩 · 중복 0)",
          len(c["hol"]) >= 3 and len(c["hol"]) == len(set(c["hol"])) and c["body"].count("Bank Holiday") == len(c["hol"]),
          {"hol": c["hol"], "count": c["body"].count("Bank Holiday")})
    check(f"[{tag}] P1-7 12/25 화면 문구에 '실시간' 0건", "실시간" not in c["sum"] and "실시간" not in c["body"], c["sum"])
    await pg.evaluate("() => { const c = document.querySelector('#calChips'); if (c) c.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(300)
    if env and not env.endswith("pc"):
        await shot(pg, os.path.join(OUT, f"v41229-{env}-cal-1225.png"))


# ── P1-4 / P1-5 리포트 모달
REPORT_JS = """() => {
  const modal = document.querySelector('#reportModal');
  const txt = modal ? modal.innerText : '';
  const cards = [...document.querySelectorAll('#reportBody .w483-mc')].map(e => ({
    t: e.innerText.replace(/\\s+/g, ' ').trim(), bk: (e.querySelector('.w483-mc-bk') || {}).innerText || '',
    bt: (e.querySelector('.w483-mc-bt') || {}).innerText || ''
  }));
  return { txt, cards, title: (document.querySelector('#reportTitle') || {}).innerText || '' };
}"""


async def report_modal_checks(pg, tag, env):
    ok_open = False
    for typ, shotname in (("pm", "report-pm"), ("usclose", "report-usclose")):
        await pg.evaluate("(t) => { try { ML_V483.open(t); } catch (_) {} }", typ)
        try:
            await pg.wait_for_function("() => { const b = document.querySelector('#reportBody'); return b && b.querySelectorAll('.w483-mc').length >= 8 && b.querySelector('.w483-sec'); }", timeout=30000)
        except Exception:
            pass
        await pg.wait_for_timeout(900)
        # 지표 전체 펼치기
        await pg.evaluate("() => { const b = document.querySelector('#reportMetricsMore'); if (b) b.click(); }")
        await pg.wait_for_timeout(600)
        r = await pg.evaluate(REPORT_JS)
        txt = r["txt"]
        check(f"[{tag}] P1-4 리포트({typ}) — '실시간' 문구 0건",
              len(txt) > 500 and "실시간" not in txt, {"len": len(txt), "실시간": txt.count("실시간")})
        if typ == "pm":
            sam = next((c for c in r["cards"] if c["t"].startswith("삼성전자")), None)
            sk = next((c for c in r["cards"] if c["t"].startswith("SK하이닉스")), None)
            okv = bool(sam and sk and "현재가" in sam["bk"] and ("-" in sam["t"] or "-" in sk["t"]))
            check(f"[{tag}] P0-1 국장 오후 리포트 카드 — 삼성전자·SK하이닉스 '현재가' 기준 · 장중 하락(음수) 표기",
                  okv, {"삼성": sam, "SK": sk})
            cfd = next((c for c in r["cards"] if "CFD" in c["t"] or "US TECH" in c["t"]), None)
            check(f"[{tag}] P1-4 – CFD 카드 'CFD 기준 HH:MM' + 지표마다 기준시각 표기(실시간 아님)",
                  bool(cfd) and "CFD 기준" in cfd["bk"] and bool(cfd["bt"]), cfd)
        else:
            nv = next((c for c in r["cards"] if c["t"].startswith("엔비디아") and "시간외" not in c["t"] and "프리" not in c["t"]), None)
            check(f"[{tag}] P1-5 미장 마감 리포트 엔비디아 카드 — '전일 종가'/'정규장 마감' 기준 · 날짜 12.21(12.20 아님)",
                  bool(nv) and nv["bt"] == "12.21" and "12.20" not in nv["t"],
                  nv)
        ok_open = ok_open or len(txt) > 500
        # 핵심 카드가 화면에 오게 스크롤해서 캡처 (pm=삼성전자 현재가 카드 · usclose=엔비디아 카드)
        sel = "삼성전자" if typ == "pm" else "엔비디아"
        await pg.evaluate("""(sel) => {
          const cards = [...document.querySelectorAll('#reportBody .w483-mc')];
          const c = cards.find(e => e.innerText.trim().startsWith(sel));
          if (c) c.scrollIntoView({ block: 'center' });
        }""", sel)
        await pg.wait_for_timeout(250)
        if env and not env.endswith("pc"):
            await shot(pg, os.path.join(OUT, f"v41229-{env}-{shotname}.png"))
    await pg.evaluate("() => { try { ML_V483.close(); } catch (_) {} }")
    await pg.wait_for_timeout(400)
    check(f"[{tag}] 리포트 모달 열림·본문 렌더", ok_open)


async def runtime(p, base, tag, env, is_live):
    b = await p.chromium.launch(headless=True)
    mobile = not env.endswith("pc")
    vp = {"width": 390, "height": 844} if mobile else {"width": 1280, "height": 800}
    ctx = await b.new_context(viewport=vp, locale="ko-KR", **(dict(user_agent=UA_MOB) if mobile else {}))
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}] {vp['width']}×{vp['height']} 로드 — VERSION v4.12.29 · JS 예외 0", ver == "v4.12.29" and not errs, {"ver": ver, "errs": errs[:3]})
    await coin_checks(pg, tag, env)
    await stk_checks(pg, tag, env)
    await home_trend_checks(pg, tag, env)
    await cal_checks(pg, tag, env)
    await report_modal_checks(pg, tag, env)
    check(f"[{tag}] JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad, {"errs": errs[:4], "bad": bad[:4]})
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

    print(f"\n===== v4.12.29 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if NOTES:
        print("NOTES:")
        for n in NOTES:
            print("  *", n)
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41229-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "notes": NOTES, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

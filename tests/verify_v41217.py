#!/usr/bin/env python3
"""v4.12.17 검수 — 🤝 코스피·코스닥 KRX / NXT / 통합 거래대금 (워커 v1.9.25 + 홈 #hTrendSec 스트립)

  [1] 워커 v1.9.25 — /nxt/market (nextrade refreshMarketData.do 중계 · 30초/장외 180초 Edge 캐시 + 직전 성공값 폴백)
      · /health v1.9.25 · site 4.12.17 · feats 에 nxt/market
      · 일일 리포트: accumulatedTradingValueRaw 살림 + facts.turnover(KRX/NXT/통합 · 15:40 close / 08:25 pre 라벨 구분)
  [2] 프론트 v4.12.17 — 홈 #hTrendSec 안 '#hTurnover' 스트립
      · 코스피/코스닥 각 1줄: 시장 + 등락률 | KRX x.xx조 · NXT x.xx조 → 통합 x.xx조 (골드)
      · 숫자: state.krxTv(네이버 accumulatedTradingValueRaw) + state.nxt(/nxt/market) 로 합산 일치
      · 390×844 모바일 · 1280×800 PC: 줄바꿈/말줄임 0 · 겹침 0px² · 스트립이 #hTrendSec 안
      · 기준 안내 1줄 · ? 도움말 보강 · 4개국어(en·ja·zh) 라벨/안내 번역
      · NXT 실패(ok:false) 시 KRX만 + 'NXT 연결 대기' (화면 깨짐 0 · 가짜 숫자 0)
  [3] 버전 동기화 4.12.17 · 공지 4개국어 2줄 · 기존 유지(SEO·SVG·루나레오 루프·기도 자리·v4.12.16 괄호 티커)
  [4] 라이브 https://chartlive-proxy.chartlive.workers.dev/nxt/market · /health 실측
  [5] 스크린샷: v41217-{local|live}-home-{mob|pc}-turnover.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41217.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41217.py --live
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
import urllib.request

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8997
BASE_COMMIT = "a3b6311"   # v4.12.16 라이브 기준 (무변경 비교)
SEAMLESS = {"luna-seamless.mp4": 472430, "leo-seamless.mp4": 360003}
NOTE_KO = "KRX(정규+시간외+애프터) · NXT(프리+메인+애프터) 기준 · 언론 15:30 정규장 보도치와 다를 수 있어요"
NOTE_LANG = {
    "en": "KRX (regular + after-hours + after-market) · NXT (pre + main + after) basis · may differ from press figures at the 15:30 regular close",
    "zh": "以 KRX（正规+时间外+盘后）· NXT（盘前+主板+盘后）为基准 · 可能与媒体 15:30 正规市场报道值不同",
    "ja": "KRX（通常+時間外+アフター）・NXT（プレ+メイン+アフター）基準・報道の15:30通常取引の数値と異なる場合があります",
}
TOTAL_LBL = {"ko": "통합", "en": "Total", "zh": "合计", "ja": "合計"}
MARKET_LBL = {"ko": ("코스피", "코스닥"), "en": ("KOSPI", "KOSDAQ"), "zh": ("韩国综合指数", "科斯达克"), "ja": ("KOSPI", "コスダック")}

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
    man = read("manifest.json")
    wman = read("manifest.webmanifest")
    css = read("styles.css")
    worker = read("worker/index.js")
    i18n = read("i18n-data.js")

    # ── 버전 동기화 4.12.17 ──
    check("버전 4.12.17 — app·v480_widgets·v483_report·sw ml-v4.12.17·?v=4.12.17·manifest",
          "const VERSION = 'v4.12.17';" in app and "const VERSION = '4.12.17';" in wid
          and "var VERSION = '4.12.17';" in rep and "const VERSION = 'ml-v4.12.17';" in sw
          and 'app.js?v=4.12.17' in idx and '?v=4.12.16' not in idx
          and '?v=4.12.17' in man and '?v=4.12.17' in wman
          and '4.12.16' not in man and '4.12.16' not in wman,
          {"app": "const VERSION = 'v4.12.17';" in app, "wid": "const VERSION = '4.12.17';" in wid,
           "rep": "var VERSION = '4.12.17';" in rep, "sw": "ml-v4.12.17" in sw})
    for p in ("en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"):
        s = read(p)
        check(f"[정적] {p} — ?v=4.12.17 쿼리 · 이전 4.12.16 없음",
              "?v=4.12.17" in s and "?v=4.12.16" not in s)
    check("sw.js v4.12.17 주석 · 캐시 ml-v4.12.17 · SHELL 유지(seamless/talk/poster)",
          "* v4.12.17:" in sw and "캐시 ml-v4.12.17" in sw
          and all(f in sw for f in ("./assets/luna-seamless.mp4", "./assets/leo-seamless.mp4",
                                    "./assets/luna-talk.mp4", "./assets/leo-talk.mp4",
                                    "./assets/luna-poster.webp", "./assets/leo-poster.webp")))

    # ── 공지사항 ──
    check("공지사항 NOTICE_LATEST 4.12.17", "const NOTICE_LATEST = '4.12.17';" in wid)
    i17 = wid.find('{ ver: "v4.12.17"')
    i16 = wid.find('{ ver: "v4.12.16"')
    blk = wid[i17:i16] if 0 <= i17 < i16 else ""
    mt = re.search(r't: \[(.*?)\], it: \[', blk, re.S)
    t_q = qcount(mt.group(1)) if mt else 0
    it_lines = [ln for ln in blk[blk.find("it: ["):].splitlines() if ln.strip().startswith('["')] if blk else []
    it_ok = len(it_lines) == 2 and all(qcount(ln) == 4 for ln in it_lines)
    check(f"[공지] v4.12.17 항목 최신 등록 — 제목 4개국어({t_q}개) · 본문 2줄 × 4개국어 {len(it_lines)}줄",
          bool(blk) and t_q == 4 and it_ok, {"t_q": t_q, "it": [qcount(x) for x in it_lines]})
    check("[공지] v4.12.17 문구 — KRX·NXT·통합 거래대금 · 4개국어 · '30초' 안내",
          "KRX" in blk and "NXT" in blk and "통합 거래대금" in blk and "combined" in blk
          and "合计" in blk and "合計" in blk and "30초" in blk and "30 seconds" in blk)

    # ── [1] 워커 v1.9.25 ──
    check("[워커] /health v1.9.25 · site 4.12.17 · feats 에 nxt/market",
          "v: '1.9.25'" in worker and "site: '4.12.17'" in worker and "'kis/trend/market', 'nxt/market']" in worker)
    check("[워커] /nxt/market 라우트 — nextrade refreshMarketData.do POST(폼 바디 scLanguageSe=kor · Referer · X-Requested-With)",
          "if (p === '/nxt/market')" in worker
          and "https://www.nextrade.co.kr' + path" in worker
          and "nxtPost('/menu/refreshMarketData.do', 'scLanguageSe=kor')" in worker
          and "referer: 'https://www.nextrade.co.kr/main.do'" in worker
          and "'x-requested-with': 'XMLHttpRequest'" in worker
          and "'content-type': 'application/x-www-form-urlencoded; charset=UTF-8'" in worker)
    check("[워커] NXT 파싱 — stkVO/ksqVO/totalVO totalAccTrval · nowDd/nowTime · currentFluc.creTime · totalIsuCnt",
          all(s in worker for s in ("stk.totalAccTrval", "ksq.totalAccTrval", "tot.totalAccTrval",
                                    "stk.nowDd", "stk.nowTime", "cf.creTime", "stk.totalIsuCnt", "ksq.totalIsuCnt")))
    check("[워커] 캐시 30초(장외 180초) + 직전 성공값 메모리 폴백(stale) · 실패는 가짜 숫자 없이 200 { ok:false }",
          "const ttl = nxtOpenNow() ? 30000 : 180000;" in worker
          and "const last = await edgeGetJsonAny(key);" in worker
          and "if (last && last.ok) return Object.assign({}, last, { stale: true," in worker
          and "return { ok: false, error: (d && d.error) || 'nxt unavailable', ts: Date.now() };" in worker
          and "const ttlS = (d && d.ok) ? (d.stale ? 5 : (nxtOpenNow() ? 30 : 180)) : 30;" in worker)
    check("[워커] NXT 일별 확정 기록(dailyInfoList.do · 08:25 장전 슬롯용 nxtDaily) + /nxt/market?daily=",
          "async function nxtDaily(endYmd)" in worker and "dailyInfo/dailyInfoList.do" in worker
          and "scSecuGroup=STOCK" in worker and "const dq = url.searchParams.get('daily');" in worker)
    check("[워커] 리포트 rptNaverQuotes — accumulatedTradingValueRaw 살림(tv·at)",
          "accumulatedTradingValueRaw != null ? num(d.accumulatedTradingValueRaw) : NaN" in worker
          and "tv: (tv > 0 ? tv : null), at: d.localTradedAt || ''," in worker)
    check("[워커] 리포트 facts.turnover — KRX/NXT/통합 + 15:40(close-1540)·08:25(prev-close) 라벨 구분",
          "rptSafe(nxtMarket(), 10000)," in worker and "turnover," in worker
          and "function rptTurnoverStr(t)" in worker and "close-1540" in worker and "prev-close" in worker
          and "15:40 기준 · KRX(정규장 마감+시간외 진행)·NXT(프리+메인+애프터 진행) 중간 집계 — 최종 확정은 20:00 이후" in worker
          and "전일(20:00) 마감 확정 — KRX(정규+시간외+애프터) · NXT" in worker
          and "nxt: nxtNowOk, turnover: !!turnover," in worker
          and "거래대금_KRX_NXT_통합: facts.turnover ?" in worker
          and "function rptJo(v)" in worker)

    # ── [2] 프론트엔드 ──
    check("[앱] applyNaver — accumulatedTradingValueRaw 저장(state.krxTv) · 지수 2종만",
          "if (kind === 'idx' && (id === 'kospi' || id === 'kosdaq')) {" in app
          and "state.krxTv[id] = { v: tv, at: d.localTradedAt || '' };" in app
          and "krxTv: {}," in app and "nxt: null," in app)
    check("[앱] loadNxtMarket — CF_PROXY /nxt/market · 30초(장외 180초) 폴링 · 실패 시 직전값 stale 유지",
          "const j = await getJSON(CF_PROXY + '/nxt/market', 12000);" in app
          and "async function loadNxtMarket()" in app
          and "nxt:     { last:0, min:30000, lock:false, fails:0, next:0 }" in app
          and "key === 'nxt' ? (nxtFeedOpen() ? 30000 : 180000)" in app
          and "run('nxt', () => loadNxtMarket(), force);" in app
          and "state.nxt.stale = true;" in app)
    check("[앱] 스트립 — renderMktTrend 의 trSelRow() 아래 trTurnoverHtml() (#hTurnover) · paintHome 에서 제자리 갱신",
          "function trTurnoverHtml()" in app and "function paintTurnover()" in app
          and "trSelRow() + trTurnoverHtml()" in app
          and "box.innerHTML = trSelRow()\n    + trTurnoverHtml()\n    + trBigHtml(" in app
          and "try { paintTurnover(); } catch (_) {}" in app)
    check("[앱] 스트립 문구 — KRX · NXT · 통합 + 기준 안내 1줄 + NXT 연결 대기 · 4개국어 i18n 등록",
          "KRX <b>${trJo(k.v)}</b>" in app and "NXT <b>${trJo(nv)}</b>" in app
          and "${T('통합')} <b>${trJo(k.v + nv)}</b>" in app
          and NOTE_KO in app and NOTE_KO in i18n
          and all(s in i18n for s in ("['통합', 'Total', '合计', '合計']",
                                      "['NXT 연결 대기', 'NXT pending', 'NXT 等待中', 'NXT 接続待ち']",
                                      NOTE_LANG["en"], NOTE_LANG["zh"], NOTE_LANG["ja"])))
    check("[CSS] .trt 스트립 — 다크+골드 · .trt-row 1줄(18px) · .trt-v nowrap · .trt-note 9px",
          ".trt{" in css and ".trt-row{" in css and ".trt-v{" in css and ".trt-note{" in css
          and "white-space:nowrap" in css and "height:18px" in css and ":lang(en) .trt-v" in css)
    check("[도움말] trend ? — 거래대금 KRX/NXT/통합 기준 안내 보강(4개국어)",
          "아래 거래대금 줄은 코스피·코스닥의 KRX(정규+시간외+애프터)와 NXT(프리+메인+애프터)" in app
          and "The Trading value rows add KRX" in app and "下方“成交额”一行" in app and "下の「売買代金」行" in app)

    # ── [3] 유지 ──
    seo = ["robots.txt", "sitemap.xml", "icons/og-share.png", "cbdf27cb493d4bba9fa615091a4a63c5.txt"]
    for f in seo:
        check(f"[유지] SEO 자산 {f} 존재", os.path.isfile(os.path.join(ROOT, f)))
    check("[유지] v4.12.16(a3b6311) 대비 SEO 자산·v480_widgets.css·v483_report.css diff 0",
          git_unchanged(seo) is True
          and git_unchanged(["v480_widgets.css", "v483_report.css"]) is True)
    check("[유지] v4.12.13 SVG 아이콘 통일 — window.__ML_ICONS·ML_SVG · stroke 1.8 · 3D 도구 ICO()",
          "window.__ML_ICONS = {" in wid and 'stroke-width="1.8"' in wid
          and "ICO('help')" in wid and "ICO('cam')" in wid and "ICO('full')" in wid and "ICO('close')" in wid)
    check("[유지] v4.12.14 루나·레오 19.9초 심리스 루프 — 자산 용량·AI_SEAMLESS·SHELL 유지",
          all(os.path.isfile(os.path.join(ROOT, "assets", f))
              and os.path.getsize(os.path.join(ROOT, "assets", f)) == sz for f, sz in SEAMLESS.items())
          and "luna: 'assets/luna-seamless.mp4'" in wid and "leo: 'assets/leo-seamless.mp4'" in wid
          and "./assets/luna-seamless.mp4" in sw and "./assets/leo-seamless.mp4" in sw)
    check("[유지] v4.12.15 기도 제출 자리 유지 — ceremony() 예배당만 연출 · 다른 공간 prDoneBub 말풍선 · switchTo('church') 잔존 0",
          "if (W.cur === 'church')" in wid and "const msg = T('prDoneBub');" in wid
          and "prDoneBub: ['기도가 등록됐어요 🙏'" in wid
          and "switchTo('church')" not in wid and "switchTo('church')" not in app)
    check("[유지] v4.12.16 선물 괄호 티커 1줄 — listName 4종 · .r-name.fit CSS 유지",
          "listName:{ko:'S&P500 (US 500)'" in app and "listName:{ko:'나스닥100 (US TECH 100)'" in app
          and ".r-name.fit{ font-size:12.6px; line-height:21px; }" in css)


# ══════════════════════════ 라이브 엔드포인트 ══════════════════════════
def live_endpoint_checks():
    try:
        h = http_json(WORKER + "/health")
        check("[라이브] /health — v1.9.25 · site 4.12.17 · feats 에 nxt/market",
              h.get("v") == "1.9.25" and h.get("site") == "4.12.17" and "nxt/market" in (h.get("feats") or []),
              {k: h.get(k) for k in ("v", "site", "t")})
    except Exception as e:
        check("[라이브] /health", False, str(e))
    try:
        m = http_json(WORKER + "/nxt/market")
        k = (m.get("kospi") or {}).get("v")
        q = (m.get("kosdaq") or {}).get("v")
        t = m.get("total")
        check("[라이브] /nxt/market — ok:true · 코스피/코스닥/합계 값 · 합계 = 코스피+코스닥 · dd 8자리 · creTime/allDt",
              m.get("ok") is True and isinstance(k, (int, float)) and k > 0 and isinstance(q, (int, float)) and q > 0
              and t == k + q and re.fullmatch(r"\d{8}", str(m.get("dd") or "")) is not None
              and bool(m.get("allDt")) and m.get("stale") in (None, False),
              {"kospi": k, "kosdaq": q, "total": t, "dd": m.get("dd"), "time": m.get("time"),
               "creTime": m.get("creTime"), "allDt": m.get("allDt"), "stale": m.get("stale")})
    except Exception as e:
        check("[라이브] /nxt/market", False, str(e))
    try:
        d = http_json(WORKER + "/nxt/market?daily=20261221")
        check("[라이브] /nxt/market?daily=20261221 — 일별 확정(프리+메인+애프터=총계) 값 일치",
              d.get("ok") is True and d.get("dd") == "20261221"
              and abs((d.get("pre", 0) + d.get("main", 0) + d.get("aft", 0)) - d.get("total", -1)) <= 1,
              {k: d.get(k) for k in ("dd", "pre", "main", "aft", "total", "isu")})
    except Exception as e:
        check("[라이브] /nxt/market?daily=", False, str(e))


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

    def on_resp(r):
        if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url or "workers.dev" in r.url):
            bad.append((r.status, r.url))
    pg.on("response", on_resp)


STRIP_JS = r"""() => {
  const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return { x:+b.x.toFixed(2), y:+b.y.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2), r:+b.right.toFixed(2), b:+b.bottom.toFixed(2) }; };
  const inter = (a, b) => { if (!a || !b) return 0; const w = Math.max(0, Math.min(a.r, b.r) - Math.max(a.x, b.x)); const h = Math.max(0, Math.min(a.b, b.b) - Math.max(a.y, b.y)); return +(w * h).toFixed(2); };
  const box = document.querySelector('#hTurnover');
  const sec = document.querySelector('#hTrendSec');
  const out = { exists: !!box, version: (typeof VERSION !== 'undefined' ? VERSION : '?'),
    krxTv: JSON.parse(JSON.stringify((typeof state !== 'undefined' && state.krxTv) || {})),
    nxt: JSON.parse(JSON.stringify((typeof state !== 'undefined' && state.nxt) || null)),
    quotes: { kospi: (typeof state !== 'undefined' && state.quotes.kospi) ? { p: state.quotes.kospi.p, pc: state.quotes.kospi.pc } : null,
              kosdaq: (typeof state !== 'undefined' && state.quotes.kosdaq) ? { p: state.quotes.kosdaq.p, pc: state.quotes.kosdaq.pc } : null } };
  if (!box || !sec) return out;
  out.inSec = sec.contains(box);
  out.box = R(box); out.sec = R(sec);
  const sel = document.querySelector('#hTrend .trsel');
  if (sel) out.sel = R(sel);
  out.rows = [...box.querySelectorAll('.trt-row')].map(r => {
    const m = r.querySelector('.trt-m'), v = r.querySelector('.trt-v');
    const mb = R(m), vb = R(v), rb = R(r);
    const kids = v ? [...v.children].map(ch => ({ t: (ch.textContent || '').trim(), box: R(ch) })) : [];
    let ov = 0;
    for (let i = 0; i < kids.length; i++) for (let j = i + 1; j < kids.length; j++) ov += inter(kids[i].box, kids[j].box);
    const cs = v ? getComputedStyle(v) : null;
    return { id: r.dataset.trt || '', market: m ? m.innerText.replace(/\s+/g, ' ').trim() : '',
      vText: v ? v.innerText.replace(/\s+/g, ' ').trim() : '', row: rb, m: mb, v: vb,
      vOverflow: v ? v.scrollWidth - v.clientWidth : 0, kidsOverlap: ov, kV: +inter(mb, vb).toFixed(2),
      gapMV: (mb && vb) ? +(vb.x - mb.r).toFixed(2) : null,
      fs: cs ? cs.fontSize : '', ws: cs ? cs.whiteSpace : '', to: cs ? cs.textOverflow : '',
      rowH: rb ? rb.h : 0, kids: kids.map(k => ({ t: k.t.slice(0, 30), w: k.box.w, x: k.box.x })) };
  });
  const note = box.querySelector('.trt-note');
  out.note = note ? note.innerText.replace(/\s+/g, ' ').trim() : '';
  out.noteBox = R(note);
  out.boxOverflowX = box.scrollWidth - box.clientWidth;
  out.viewportW = window.innerWidth;
  return out;
}"""

NOTE_RE = re.compile(r"^KRX(?:\(.*?\))?\s*·\s*NXT(?:\(.*?\))?\s*기준\s*·\s*언론")


def parse_ko_nums(vtext):
    kr = re.search(r"KRX\s+([\d.]+)조", vtext)
    nx = re.search(r"NXT\s+([\d.]+)조", vtext)
    tt = re.search(r"통합\s+([\d.]+)조", vtext)
    return (float(kr.group(1)) if kr else None, float(nx.group(1)) if nx else None, float(tt.group(1)) if tt else None)


async def open_home(pg, base, suffix="", lang="ko"):
    await pg.goto(base + suffix, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.17'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(2200)
    await dismiss_transient(pg)
    await pg.evaluate("() => { setNav('home'); const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    try:
        await pg.wait_for_function(
            "() => !!document.querySelector('#hTurnover') && typeof state !== 'undefined' && !!state.nxt && state.nxt.ok "
            "&& !!state.krxTv && !!state.krxTv.kospi && !!state.krxTv.kosdaq", timeout=40000)
    except Exception:
        pass
    await pg.wait_for_timeout(1400)
    await dismiss_transient(pg)
    # 해시 스트립을 화면 가운데쯤에 둔다 — 스크린샷 구도
    try:
        await pg.evaluate("""() => {
          const el = document.querySelector('#hTrendSec');
          const box = document.querySelector('#hTurnover');
          if (!el) return;
          const sc = document.querySelector('#main');
          if (sc) { const r = el.getBoundingClientRect(), sr = sc.getBoundingClientRect(); sc.scrollTop += (r.top - sr.top) - 8; }
          else if (box) box.scrollIntoView({ block: 'center' });
        }""")
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    await dismiss_transient(pg)
    return await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")


def verify_strip(res, tag, lang="ko"):
    """스트립 공통 검증 — 숫자 합산 일치 · 1줄 · 겹침 0 · #hTrendSec 안"""
    ok = True
    k = res.get("krxTv") or {}
    n = res.get("nxt") or {}
    kk = (k.get("kospi") or {}).get("v"); kq = (k.get("kosdaq") or {}).get("v")
    nk = n.get("kospi"); nq = n.get("kosdaq")
    rows = res.get("rows") or []
    by = {r.get("id"): r for r in rows}
    exp_sum = {}
    for idn, kr, nx in (("kospi", kk, nk), ("kosdaq", kq, nq)):
        if isinstance(kr, (int, float)) and isinstance(nx, (int, float)) and kr > 0 and nx > 0:
            exp_sum[idn] = (f"{(kr / 1e12):.2f}", f"{(nx / 1e12):.2f}", f"{((kr + nx) / 1e12):.2f}")
    ok &= check(f"[{tag}] 스트립 존재 — #hTrendSec 안 #hTurnover · .trt-row 2줄(코스피·코스닥)",
                bool(res.get("exists")) and bool(res.get("inSec")) and len(rows) == 2
                and rows[0].get("id") == "kospi" and rows[1].get("id") == "kosdaq",
                {"exists": res.get("exists"), "inSec": res.get("inSec"), "rows": [r.get("id") for r in rows]})
    ok &= check(f"[{tag}] 스트립이 선택 탭(.trsel) 아래 — 겹침 0",
                bool(res.get("sel")) and bool(res.get("box")) and res["box"]["y"] >= res["sel"]["b"] - 0.5,
                {"selB": (res.get("sel") or {}).get("b"), "boxY": (res.get("box") or {}).get("y")})
    if lang == "ko":
        for idn, nm in (("kospi", "코스피"), ("kosdaq", "코스닥")):
            r = by.get(idn) or {}
            kr, nx, tt = parse_ko_nums(r.get("vText", ""))
            exp = exp_sum.get(idn)
            q = (res.get("quotes") or {}).get(idn) or {}
            pc = f"{q.get('pc', 0):+.2f}%" if isinstance(q.get("p"), (int, float)) else ""
            ok &= check(f"[{tag}] {nm} 줄 — 시장·등락률({pc}) | KRX {exp[0] if exp else '?'}조 · NXT {exp[1] if exp else '?'}조 → 통합 {exp[2] if exp else '?'}조",
                        r.get("market", "").startswith(nm) and (not pc or pc in r.get("market", ""))
                        and exp is not None and kr is not None and abs(kr - float(exp[0])) < 0.005
                        and nx is not None and abs(nx - float(exp[1])) < 0.005
                        and tt is not None and abs(tt - float(exp[2])) < 0.005,
                        {"text": r.get("vText"), "market": r.get("market"), "exp": exp, "got": (kr, nx, tt)})
            ok &= check(f"[{tag}] {nm} 숫자 합산 일치 — 표시 KRX+표시 NXT ≈ 표시 통합 (반올림 오차 ≤ 0.01) · 통합 = (KRX원+NXT원) 반올림",
                        kr is not None and nx is not None and tt is not None and abs((kr + nx) - tt) <= 0.01 + 1e-9
                        and exp is not None and abs(tt - float(exp[2])) < 0.005,
                        {"krx": kr, "nxt": nx, "total": tt, "sum": round((kr or 0) + (nx or 0), 2), "exp": exp})
        note_exp = NOTE_KO
    else:
        tot_lbl = TOTAL_LBL[lang]
        for i, (idn, nm) in enumerate(zip(("kospi", "kosdaq"), MARKET_LBL[lang])):
            r = by.get(idn) or {}
            exp = exp_sum.get(idn)
            got_k = re.search(r"KRX\s+([\d.,]+)", r.get("vText", ""))
            got_n = re.search(r"NXT\s+([\d.,]+)", r.get("vText", ""))
            got_t = re.search(re.escape(tot_lbl) + r"\s+([\d.,]+)", r.get("vText", ""))
            ok &= check(f"[{tag}] {nm} 줄 번역 — '{tot_lbl}' 라벨 · KRX/NXT 숫자 일치",
                        r.get("market", "").startswith(nm) and tot_lbl in r.get("vText", "")
                        and exp is not None and got_k and got_n and got_t
                        and got_k.group(1) == exp[0] and got_n.group(1) == exp[1] and got_t.group(1) == exp[2],
                        {"text": r.get("vText"), "market": r.get("market"), "exp": exp})
        note_exp = NOTE_LANG[lang]
    ok &= check(f"[{tag}] 기준 안내 1줄 — {note_exp[:46]}…",
                res.get("note") == note_exp, (res.get("note") or "")[:200])

    # ── 1줄 고정 · 겹침/넘침 0 ──
    bad = []
    for r in rows:
        if not (abs(r.get("rowH", 0) - 18) <= 1.0 and r.get("vOverflow", 1) <= 0 and r.get("kidsOverlap", 1) == 0
                and (r.get("gapMV") is None or r.get("gapMV") >= 4) and r.get("ws") == "nowrap"):
            bad.append(r)
    ok &= check(f"[{tag}] 2줄 모두 1줄 고정 — 행 높이 18px±1 · 넘침 0(nowrap·scrollWidth≤clientWidth) · 시장↔금액 겹침 0px² · 간격 ≥4px",
                bool(rows) and not bad,
                [{"id": r.get("id"), "rowH": r.get("rowH"), "vOverflow": r.get("vOverflow"),
                  "kidsOverlap": r.get("kidsOverlap"), "gapMV": r.get("gapMV"), "fs": r.get("fs")} for r in rows])
    box = res.get("box") or {}
    sec = res.get("sec") or {}
    ok &= check(f"[{tag}] 스트립이 카드·화면 안에 — 좌우 넘침 0 · 박스 안에 포함",
                box.get("x", 0) >= sec.get("x", 1) - 0.5 and box.get("r", 9e9) <= sec.get("r", 0) + 0.5
                and res.get("boxOverflowX", 1) <= 0 and box.get("r", 9e9) <= res.get("viewportW", 0) + 0.5,
                {"box": box, "sec": sec, "viewportW": res.get("viewportW"), "boxOverflowX": res.get("boxOverflowX")})
    return ok


async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M,
                              device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)

    ver = await open_home(pg, base)
    check(f"[{tag}] 모바일 390×844 페이지 로드 — VERSION {ver}", ver == "v4.12.17")
    res = await pg.evaluate(STRIP_JS)
    verify_strip(res, f"{tag}·모바일 390")
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41217-{'live' if is_live else 'local'}-home-mob-turnover.png"))

    # 시장 탭 전환(코스닥·선물)에도 스트립 유지
    try:
        await pg.evaluate("() => { const b = document.querySelector('#hTrend [data-trmk=\"kosdaq\"]'); if (b) b.click(); }")
        await pg.wait_for_timeout(500)
        r2 = await pg.evaluate(STRIP_JS)
        ok_c = bool(r2.get("exists")) and len(r2.get("rows") or []) == 2 and (r2.get("rows") or [{}])[0].get("vText") == (res.get("rows") or [{}])[0].get("vText")
        await pg.evaluate("() => { const b = document.querySelector('#hTrend [data-trmk=\"kospi\"]'); if (b) b.click(); }")
        await pg.wait_for_timeout(300)
        check(f"[{tag}] 시장 탭 전환(코스피↔코스닥)에도 스트립 2줄 유지", ok_c)
    except Exception as e:
        check(f"[{tag}] 시장 탭 전환 유지", False, str(e))

    # ? 도움말 trend — 거래대금 기준 안내 보강
    try:
        await pg.evaluate("() => mlHelpOpen('trend')")
        await pg.wait_for_timeout(400)
        ht = await pg.evaluate("() => (document.querySelector('#mlHelpBody') || {}).innerText || ''")
        check(f"[{tag}] ? 도움말(trend) — 거래대금 KRX·NXT·통합 기준 안내 포함",
              "거래대금" in ht and "KRX" in ht and "NXT" in ht and "통합" in ht and "15:30" in ht,
              ht[-220:].replace("\n", " "))
        await pg.evaluate("() => mlHelpClose()")
        await pg.wait_for_timeout(200)
    except Exception as e:
        check(f"[{tag}] ? 도움말(trend)", False, str(e))

    check(f"[{tag}] 모바일 JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad,
          {"errs": errs[:5], "bad": bad[:5]})

    # ── 4개국어(en·ja·zh) 스트립 ──
    if not is_live:
        for lang in ("en", "ja", "zh"):
            lctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M,
                                       device_scale_factor=2, has_touch=True, is_mobile=True)
            lpg = await lctx.new_page()
            lerrs, lbad = [], []
            new_listeners(lpg, lerrs, lbad)
            await open_home(lpg, base, f"?lang={lang}", lang)
            lres = await lpg.evaluate(STRIP_JS)
            lres["viewportW"] = lres.get("viewportW", 390)
            verify_strip(lres, f"{tag}·{lang}", lang)
            check(f"[{tag}·{lang}] JS 예외 0 · 4xx/5xx 0", not lerrs and not lbad, {"errs": lerrs[:3], "bad": lbad[:3]})
            await lctx.close()

    await ctx.close()

    # ── NXT 실패(ok:false) 안전 폴백 — KRX만 + 'NXT 연결 대기' ──
    fctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_M,
                               device_scale_factor=2, has_touch=True, is_mobile=True)
    fpg = await fctx.new_page()
    ferrs, fbad = [], []
    new_listeners(fpg, ferrs, fbad)
    await fpg.route("**/nxt/market*", lambda route: route.fulfill(status=200, content_type="application/json",
                                                                  body=json.dumps({"ok": False, "error": "verify-sim"})))
    await open_home(fpg, base)
    await fpg.wait_for_timeout(3500)   # loadNxtMarket 첫 시도가 실패로 끝날 시간
    await dismiss_transient(fpg)
    fres = await fpg.evaluate(STRIP_JS)
    frows = fres.get("rows") or []
    ok_fail = len(frows) == 2 and all("KRX" in r.get("vText", "") and "NXT 연결 대기" in r.get("vText", "")
                                      and "통합" not in r.get("vText", "") and r.get("vOverflow", 1) <= 0
                                      and r.get("kidsOverlap", 1) == 0 and abs(r.get("rowH", 0) - 18) <= 1 for r in frows)
    check(f"[{tag}] NXT 실패 → KRX만 + 'NXT 연결 대기' (가짜 NXT/통합 숫자 0 · 줄바꿈/겹침 0)",
          ok_fail and fres.get("note") == NOTE_KO and not ferrs,
          {"rows": [r.get("vText") for r in frows], "errs": ferrs[:3]})
    await fctx.close()
    await b.close()


async def pc_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}] PC 1280×800 페이지 로드 — VERSION {ver}", ver == "v4.12.17")
    res = await pg.evaluate(STRIP_JS)
    verify_strip(res, f"{tag}·PC 1280")
    check(f"[{tag}] PC JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad,
          {"errs": errs[:5], "bad": bad[:5]})
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41217-{'live' if is_live else 'local'}-home-pc-turnover.png"))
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
    if args.live:
        live_endpoint_checks()

    if args.local:
        httpd = serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            await mobile_runtime(p, base, "local", False)
            await pc_runtime(p, base, "local", False)
        httpd.shutdown()

    if args.live:
        async with async_playwright() as p:
            await mobile_runtime(p, LIVE, "live", True)
            await pc_runtime(p, LIVE, "live", True)

    print(f"\n===== v4.12.17 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41217-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

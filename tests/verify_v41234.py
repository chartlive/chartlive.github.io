#!/usr/bin/env python3
"""v4.12.34 검수 — 차트 정합성 3대 버그 · TOP10 통합 공유 카드 · 홈 점프 칩 · 2줄 탭 · 소라 장전 검수 5건+2 (워커 v1.9.37)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41234.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41234.py --live
"""
import asyncio
import base64
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time
import urllib.error
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8996
UA_M = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
SITE = "https://marketlive.kr"

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:500]) if detail != "" else ""))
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


def http_json(url, timeout=25):
    req = urllib.request.Request(url, headers={"user-agent": UA_M, "accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            try:
                return r.status, json.loads(raw.decode("utf-8", "replace"))
            except Exception:
                return r.status, raw[:200]
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            return e.code, None
    except Exception as e:
        return 0, {"error": str(e)}


def strip_js_comments(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"(?m)(^|[^:])//.*$", r"\1", s)
    return s


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    w480 = read("v480_widgets.js")
    css = read("styles.css")
    rpt = read("v483_report.js")
    sw = read("sw.js")
    html = read("index.html")
    wk = read("worker/index.js")

    stale_ver = [p for p in ("index.html", "en/index.html", "ja/index.html", "zh/index.html", "manifest.json", "manifest.webmanifest")
                 if "4.12.33" in read(p)]
    sw_shell = sw.split("const SHELL = [")[1].split("];")[0]
    if "4.12.33" in sw_shell or "ml-v4.12.33" in sw.split("const VERSION = ")[1][:60]:
        stale_ver.append("sw.js")
    check("[정적] 버전 v4.12.34 — app/VERSION · v480 · v483 · sw(ml-v4.12.34) · index ?v=4.12.34 · 4.12.33 버전 표기 잔여 없음",
          "const VERSION = 'v4.12.34'" in app and "const VERSION = '4.12.34'" in w480 and "var VERSION = '4.12.34'" in rpt
          and "const VERSION = 'ml-v4.12.34'" in sw and "app.js?v=4.12.34" in html
          and not stale_ver
          and "4.12.34" in w480.split("NOTICE_LATEST")[1][:40], stale_ver)
    check("[정적] 워커 v1.9.37 / site 4.12.34 (/health · AI_PROMPT_VER · aiVersion/siteVersion)",
          "v: '1.9.37', site: '4.12.34'" in wk and "const AI_PROMPT_VER = '1.9.37'" in wk
          and "aiVersion: '1.9.37', siteVersion: '4.12.34'" in wk)

    # 1-a 스파크 새 장 리셋
    check("[정적] 1-a 스파크 새 장 리셋 — krSparkSession · state.sparkDay/sparkReal · 전일 되돌아가기 루프 제거",
          "function krSparkSession()" in app and "function krSparkFresh(" in app
          and "state.sparkDay[job.id] = sess.day;" in app and "state.sparkReal[job.id]" in app
          and "for (let back = 0; back < 6" not in app
          and "dateKeyTz(ts[i] * 1000, tzn) === lastD" in app
          and "state.sparks[job.id] = (isNum(prev) && prev > 0 && isNum(cur) && cur > 0) ? [prev, cur] : [];" in app)
    check("[정적] 1-a 스파크 2점 직선도 그린다 — vals.length >= 2 (그리기 4곳)",
          app.count("(vals && vals.length >= 2) ? sparkSvg(") == 2 and app.count("const hasSp = !!(spark && spark.length >= 2);") >= 3)
    # 1-b CNBC 분봉↔현재가 통일
    check("[정적] 1-b CNBC 분봉↔현재가 통일 — cnbcBarQuoteSync · CNBC_BAR_SYNC · applyCnbcList 덮어쓰기 방지 · 안내 문구",
          "function cnbcBarQuoteSync(it, range, data)" in app and "const CNBC_BAR_SYNC = {};" in app
          and "const bs = CNBC_BAR_SYNC[id];" in app and "barSync = true;" in app
          and "현재가와 차트는 같은 CNBC 분봉의 최신 체결" in app
          and "try { out = cnbcBarQuoteSync(it, range, out) || out; } catch (_) {}" in app)
    # 1-c 국내주식 개장 직후 임시 봉
    check("[정적] 1-c 국내주식 개장 직후 임시 실시간 봉 — chartFixStaleBar · tmp 봉 append",
          "function chartFixStaleBar(it, range, data)" in app
          and "data.candles.push({ t: b, o: p, h: hi, l: lo, c: p, v: 0, tmp: true });" in app
          and "try { out = chartFixStaleBar(it, range, out) || out; } catch (_) {}" in app)

    # 2 TOP10 통합 공유 카드
    check("[정적] 📸 TOP10 2열 통합 공유 카드 — rankCardCanvas(1080px) · 헤더/급등·급락/거래대금 1~5·6~10/푸터",
          "function rankCardCanvas(o)" in w480 and "rkCapTitle" in w480 and "rkCapUp10" in w480 and "rkCapDown10" in w480
          and "rkCapValSec" in w480 and "market-live-top10-" in w480
          and "g.fillText('marketlive.kr', W / 2, footY + 24);" in w480
          and "secBar('▲▼ ' + T('rkUp') + ' · ' + T('rkDown') + ' TOP 10');" in w480
          and "grpBar2(T('ssCapValL')" in w480 and "i + 6, i, 'value'" in w480
          and "rankCardCanvas," in w480)
    check("[정적] 📸 랭킹 카드 헤더 골드 SVG 📷 버튼(#rkCapBtn) · 클릭 → openWidgetCap · 국장 급락(down) 탭 허용",
          'id="rkCapBtn"' in w480 and 'class="w480-ai-cap w480-rk-cap"' in w480
          and "openWidgetCap(card.cv, card.name, card.text);" in w480
          and "down: 'changeRateDescDownAll'" in wk and "tq0 === 'down' ? 'down' : 'up'" in wk
          and "if (downBtn) downBtn.hidden = false;" in w480 and "if (market !== 'us' && type === 'down') type = 'up';" not in w480)

    # 3 홈 점프 칩
    hj = html.split('id="homeJump"')[1].split("</nav>")[0] if 'id="homeJump"' in html else ""
    check("[정적] 🧭 홈 상단 점프 칩 바 — 11개 칩 · 실제 섹션과 1:1 매칭(hjSyncTargets) · smooth 스크롤 · IntersectionObserver",
          hj.count('class="hj-chip') == 11 and "data-hj=\"report\"" in hj and "data-hj=\"sector\"" in hj
          and "const HOME_JUMP_SEL = {" in app and "IntersectionObserver((entries)" in app
          and "behavior: 'smooth'" in app and "try { hjSyncTargets(); } catch (_) {}" in app
          and ".hjump{" in css and "overflow-x:auto" in css)
    check("[정적] 🧭 점프 칩 = 실페이지만(탭 숨김 아님) — view-home 안에 있고 홈 섹션 11개 선택자 모두 존재",
          all(k in app for k in ("report: '#reportBanner'", "ai: '#v480HomeTopSlot .w480-ai'", "ov: '#hOvWrap'", "mkt: '#hMktSec'",
                                  "sent: '#hSentSec'", "trend: '#hTrendSec'", "watch: '#hWatchSec'", "cal: '#hCalSec'",
                                  "news: '#hNewsSec'", "rank: '#v480HomeBottomSlot .w480-rank'", "sector: '#v480HomeBottomSlot .w480-ss'")))

    # 4 하단 2줄 탭
    check("[정적] 📱 하단 탭 2줄 '모의투자 / 개미놀이터' — .tab2 · 아이콘↔글씨 밀착 CSS · i18n('모의투자')",
          'data-nav="extra" class="tab2"' in html and "<span class=\"tab2-l\"><b>모의투자</b><em>개미놀이터</em></span>" in html
          and ".tabbar button.tab2{ gap:0; }" in css and ".tabbar button.tab2 svg{ margin-bottom:-1px; }" in css
          and "['모의투자', 'Paper trading', '模拟投资', '模擬投資']" in read("i18n-data.js"))

    # 5 소라 검수
    check("[정적] P1-1 코인 이상값 — 괴리 임계 ±10% → ±5% + 등락 방향 반대 검사 · 안내 문구",
          "if (Math.abs(dev) > 5 || revDir) return { key: 'cross', dev, ref, usd: oq.p, fx, revDir };" in app
          and "const revDir = isNum(q.pc) && isNum(oq.pc)" in app and "등락 방향도 반대예요" in app)
    check("[정적] P1-2 상승률 정렬·장전 0.00% — stkKrMerge 장전 랭킹 0 덮어쓰기 방지 + 랭킹 0.00%면 직전 거래일 대체(prevDate)",
          "function stkKrMerge(mvK, mvQ, up, down, val, preMkt)" in wk
          and "stkKrMerge(r[0], r[1], r[2], r[3], r[4], marketPhase() === 'pre')" in wk
          and "if (preMkt && src === 'rk' && (k === 'pct' || k === 'diff') && v === 0" in wk
          and "const allZeroPct = (arr) =>" in wk and "const badDownOrder = type === 'down'" in wk
          and "prevDay, prevDate: pDate, fbUsed" in wk)
    check("[정적] P1-8 청산맵 상단 잘림 — 현재가까지 가격축 자동 확장 · 히트맵 겹침 구간 비례 drawImage",
          "if (curP > pMax) pMax = curP + padC;" in w480 and "if (curP < pMin) pMin = curP - padC;" in w480
          and "const oMin = Math.max(pMin, hdat.pMin), oMax = Math.min(pMax, hdat.pMax);" in w480
          and "const dy0 = yOf(oMax), dy1 = yOf(oMin);" in w480)
    check("[정적] P0-2 홈 수급 장전 0억원 — trRowsNZ(오늘 0행 버림) · 장전 '확정치 · 개장 전' 캡션 · 날짜는 값 있는 직전 거래일",
          "function trRowsNZ(rows)" in app and "trRowsNZ(MKT_TREND.rows[key] || (D ? [D] : []))" in app
          and "return `${trMMDD(v.d)}${wd ? `(${wd})` : ''} ${T('확정치')} · ${T('개장 전')}`;" in app
          and "const datePre = (MKT_TREND.view === 'today' && MKT_TREND.phase === 'pre' && snapG && snapG.d) ? snapG.d : '';" in app
          and "['개장 전', 'before the open', '开盘前', '寄り付き前']" in read("i18n-data.js"))
    check("[정적] P0-1·P0-2 워커 — NXT 프리마켓 시세 분리 · 선물 수급 0행 폴백 · 야간선물 마감 06:00 KST · 수급 합계 안내 · 프롬프트 강화",
          "async function rptNxtPreQuote(code)" in wk and "NXT_프리마켓: facts.nxtPre ?" in wk
          and "if (flF && (Math.abs(num(flF.p)) + Math.abs(num(flF.f)) + Math.abs(num(flF.o))) === 0) flF = null;" in wk
          and "'05:00 KST'" not in wk and "'06:00 KST'" in wk
          and "합계_안내:" in wk and "거래되고 있습니다·거래 중·현재가" in wk
          and "야간 코스피200 선물 마감 시각은 06:00 KST 다" in wk)
    check("[정적] 추가 -0.00% → 0.00% 정규화 · 검색 중 24H 블록 접기",
          "function pctNorm2(v)" in app and "const r = pctNorm2(v); return (r > 0 ? '+' : '') + r.toFixed(2) + '%';" in app
          and "ovh.hidden = !!String(stkView.q || '').trim();" in app
          and "if (ovhS) ovhS.hidden = !!String(stkView.q || '').trim();" in app)

    # 보호 파일(다른 작업 중) 미변경 확인
    check("[정적] 🛡️ 진행 중 파일 미변경 — ml_paper_trade.js 를 index.html/sw.js 가 참조하지 않음 · 로또·명언 모듈 그대로",
          "ml_paper_trade" not in html and "ml_paper_trade" not in sw
          and "openLottoGame" in read("ml_lotto_game.js") and "openQuoteGame" in read("ml_quote_game.js")
          and "ml_mbti" not in html)
    return app


# ══════════════════════════ API 검사 ══════════════════════════
def api_checks(tag="api"):
    x = str(time.time_ns())
    st, h = http_json(WORKER + "/health?x=" + x)
    check(f"[{tag}] /health — v1.9.37 · site 4.12.34 · aiPromptVer 1.9.37 · kv ok",
          st == 200 and h.get("v") == "1.9.37" and h.get("site") == "4.12.34" and h.get("aiPromptVer") == "1.9.37"
          and h.get("kv") is True, {k: h.get(k) for k in ("v", "site", "aiPromptVer")} if isinstance(h, dict) else h)

    st, j = http_json(WORKER + "/ranking/kr?type=down&x=" + x)
    rows = (j or {}).get("rows") or []
    pcts = [r.get("changePct") for r in rows]
    check(f"[{tag}] 🇰🇷 /ranking/kr?type=down — ok · {len(rows)}종목 · 하락률 오름차순(1위 {pcts[0] if pcts else '-'}%)",
          st == 200 and j.get("ok") is True and len(rows) == 10 and len(pcts) == 10
          and all(isinstance(v, (int, float)) for v in pcts)
          and pcts[0] == min(pcts) and pcts[-1] == max(pcts) and pcts[0] < 0,
          {"first": pcts[0] if pcts else None, "last": pcts[-1] if pcts else None, "name": rows[0].get("name") if rows else None})

    st, ju = http_json(WORKER + "/ranking/kr?type=up&x=" + x)
    ru = (ju or {}).get("rows") or []
    pu = [r.get("changePct") for r in ru]
    check(f"[{tag}] 🇰🇷 /ranking/kr?type=up — ok · {len(ru)}종목 · 상승률 내림차순(1위 {pu[0] if pu else '-'}%)",
          st == 200 and ju.get("ok") is True and len(ru) == 10 and pu[0] == max(pu) and pu[0] > 0,
          {"first": pu[0] if pu else None})

    st, jv = http_json(WORKER + "/ranking/kr?type=value&x=" + x)
    rv = (jv or {}).get("rows") or []
    check(f"[{tag}] 🇰🇷 /ranking/kr?type=value — ok · {len(rv)}종목 · 거래대금 1위 {rv[0].get('name') if rv else '-'}",
          st == 200 and jv.get("ok") is True and len(rv) == 10 and all(r.get("value", 0) > 0 for r in rv))

    st, jk = http_json(WORKER + "/stocks/kr?sort=up&x=" + x)
    kk = (jk or {}).get("items") or (jk or {}).get("list") or (jk or {}).get("rows") or []
    pk = [r.get("pct") for r in kk[:20]]
    check(f"[{tag}] 🇰🇷 /stocks/kr?sort=up — 상승률 내림차순(상위 20) · 항목 {len(kk)}",
          st == 200 and len(pk) >= 10 and all(pk[i] >= pk[i + 1] - 1e-9 for i in range(len(pk) - 1)),
          pk[:5])

    st, jp = http_json(WORKER + "/report/daily?type=pre&date=2026-12-23&x=" + x)
    r = (jp or {}).get("report") or {}
    ms = {m.get("key"): m for m in (r.get("metrics") or [])}
    dom = [ms.get(k) or {} for k in ("kospi", "kosdaq", "samsung", "skhynix")]
    check(f"[{tag}] 📰 저장된 장전 리포트(2026-12-23) — 코스피·코스닥·삼성전자·SK하이닉스 '전일 마감 12.22' 유지",
          st == 200 and jp.get("ok") is True and len(dom) == 4 and all(m.get("basis") == "전일 마감" and m.get("tLabel") == "12.22" for m in dom),
          [(m.get("key"), m.get("basis"), m.get("tLabel")) for m in dom])
    st, jl = http_json(WORKER + "/report/live?x=" + x)
    li = (jl or {}).get("items") or []
    check(f"[{tag}] 📰 /report/live 스냅샷 — ok · {len(li)}종목 · 기준 배지(basis·tLabel) 포함 · marketPhase '{jl.get('marketPhase') if isinstance(jl, dict) else '?'}'",
          st == 200 and jl.get("ok") is True and len(li) >= 4 and all(x.get("basis") and x.get("tLabel") for x in li[:5]),
          [(x.get("key"), x.get("basis"), x.get("tLabel")) for x in li[:3]])
    # 워커 v1.9.37 P0-1/P0-2 코드 반영(정적 확인은 static_checks, 여기선 배포본 버전으로 확인)
    check(f"[{tag}] 📰 워커 배포본 v1.9.37 · site 4.12.34 (AI_PROMPT_VER 1.9.37) 확인",
          h.get("v") == "1.9.37" and h.get("site") == "4.12.34" and h.get("aiPromptVer") == "1.9.37", {k: h.get(k) for k in ("v", "site", "aiPromptVer")})


# ══════════════════════════ 브라우저 검사 ══════════════════════════
MOBILE_INFO = """() => {
  const bar = document.querySelector('#homeJump');
  const chips = bar ? [...bar.querySelectorAll('.hj-chip')] : [];
  const btn = document.querySelector('.tabbar button[data-nav="extra"]');
  const lbl = btn ? btn.querySelector('.tab2-l') : null;
  const svg = btn ? btn.querySelector('svg') : null;
  const homeBtn = document.querySelector('.tabbar button[data-nav="home"]');
  const r = btn ? btn.getBoundingClientRect() : null;
  const r2 = homeBtn ? homeBtn.getBoundingClientRect() : null;
  const l1 = lbl ? lbl.children[0].getBoundingClientRect() : null;
  const l2 = lbl ? lbl.children[1].getBoundingClientRect() : null;
  const sv = svg ? svg.getBoundingClientRect() : null;
  const main = document.querySelector('#main');
  return {
    ver: (document.querySelector('#verLine') || {}).textContent || '', V: (typeof VERSION === 'string' ? VERSION : ''),
    chipCount: chips.length, chipKeys: chips.map(c => c.dataset.hj),
    active: bar ? bar.dataset.active : null,
    pageOverflow: document.documentElement.scrollWidth - window.innerWidth,
    mainOverflow: main ? main.scrollWidth - main.clientWidth : null,
    barH: bar ? Math.round(bar.getBoundingClientRect().height) : null,
    tabExtra: btn ? btn.innerText.replace(/\\n/g, '|') : null,
    tabH: r ? Math.round(r.height) : null, homeH: r2 ? Math.round(r2.height) : null,
    iconGap: (sv && l1) ? +(l1.top - sv.bottom).toFixed(1) : null,
    lineGap: (l1 && l2) ? +(l2.top - l1.bottom).toFixed(1) : null,
    contentH: (sv && l2) ? +(l2.bottom - sv.top).toFixed(1) : null,
    homeContentH: (() => { const hb = homeBtn; if (!hb) return null; const s = hb.querySelector('svg').getBoundingClientRect(); const t = hb.querySelector('span').getBoundingClientRect(); return +(t.bottom - s.top).toFixed(1); })(),
    hasRkCap: !!document.querySelector('#rkCapBtn'),
  };
}"""

SPARK_JS = """() => {
  try {
    const sess = krSparkSession();
    const out = { sess, items: {}, quotes: {} };
    for (const k of ['kospi', 'kosdaq']) {
      const s = state.sparks[k] || [], q = state.quotes[k] || {};
      out.items[k] = { n: s.length, day: (state.sparkDay || {})[k], real: !!(state.sparkReal || {})[k], last: s.length ? +s[s.length - 1] : null };
      out.quotes[k] = { p: q.p, pc: q.pc != null ? +(+q.pc).toFixed(2) : null };
    }
    return out;
  } catch (e) { return { err: String(e) }; }
}"""

CARD_JS = """async () => {
  try {
    const V = window.ML_V480, t = V._test;
    const [up, down, value] = await Promise.all([V.data.ranking('up'), V.data.ranking('down'), V.data.ranking('value')]);
    const c = t.rankCardCanvas({ mkt: 'kr', up, down, value, prevDay: !!up.prevDay, prevDate: up.prevDate || '', at: Date.now() });
    if (!c) return { ok: false };
    window.__card = c; window.__rk = { up, down, value };
    return { ok: true, w: c.cv.width, h: c.cv.height, name: c.name, text: c.text,
      upP: up.items.map(x => x.pct), downP: down.items.map(x => x.pct), valN: value.items.length,
      upNote: up.note || '', upPrevDay: !!up.prevDay };
  } catch (e) { return { err: String(e), stack: (e.stack || '').slice(0, 300) }; }
}"""


async def dismiss_transient(pg):
    try:
        await pg.evaluate("() => { document.querySelectorAll('.w480-ci-toast,.w480-albanner,.w480-toast').forEach(e => e.remove()); }")
        await pg.wait_for_timeout(150)
    except Exception:
        pass


async def run_page_checks(p, base, tag, live=False, shots=False):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: (bad.append((r.status, r.url[:110]))) if r.status >= 400 and
          ("marketlive.kr" in r.url or "workers.dev" in r.url or "127.0.0.1" in r.url) else None)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_timeout(6000)

    mi = await pg.evaluate(MOBILE_INFO)
    check(f"[{tag}] 배포 버전 v4.12.34 — verLine '{mi['ver'][:30]}' · VERSION '{mi['V']}'",
          "4.12.34" in mi["ver"] and mi["V"] == "v4.12.34", {"ver": mi["ver"][:40], "V": mi["V"]})

    # ── 3) 홈 점프 칩 ──
    check(f"[{tag}] 🧭 홈 점프 칩 — {mi['chipCount']}개 · 390px 가로 넘침 {mi['pageOverflow']}px · 스크롤 컨테이너 넘침 {mi['mainOverflow']}px",
          mi["chipCount"] == 11 and mi["pageOverflow"] <= 0 and (mi["mainOverflow"] is None or mi["mainOverflow"] <= 0)
          and (mi["active"] or "") == "report",
          {"chips": mi["chipKeys"], "active": mi["active"], "over": mi["pageOverflow"]})
    if shots:
        await dismiss_transient(pg)
        await pg.screenshot(path=os.path.join(OUT, "v41234-live-01-home-jump-top.png"))
    await pg.evaluate("() => { const c = document.querySelector('.hj-chip[data-hj=\"mkt\"]'); if (c) c.click(); }")
    await pg.wait_for_timeout(1800)
    st = await pg.evaluate("""() => ({ top: Math.round(document.querySelector('#hMktSec').getBoundingClientRect().top),
      barB: Math.round(document.querySelector('#homeJump').getBoundingClientRect().bottom),
      active: document.querySelector('#homeJump').dataset.active, st: Math.round(document.querySelector('#main').scrollTop) })""")
    check(f"[{tag}] 🧭 '지수' 칩 클릭 → smooth 스크롤 이동(섹션 top {st['top']} ≈ 칩바 아래 {st['barB']}) · IntersectionObserver 활성 '{st['active']}'",
          st["st"] > 100 and -6 <= (st["top"] - st["barB"]) <= 60 and st["active"] == "mkt", st)
    if shots:
        await dismiss_transient(pg)
        await pg.screenshot(path=os.path.join(OUT, "v41234-live-01b-home-jump-mkt.png"))
    await pg.evaluate("() => { const m = document.querySelector('#main'); if (m) m.scrollTo({ top: 0 }); }")
    await pg.wait_for_timeout(500)

    # ── 4) 하단 2줄 탭 ──
    check(f"[{tag}] 📱 하단 탭 2줄 — '{mi['tabExtra']}' · 높이 {mi['tabH']}px(홈 탭 {mi['homeH']}px) · 아이콘↔글씨 간격 {mi['iconGap']}px · 줄 간격 {mi['lineGap']}px · 내용높이 {mi['contentH']}px(홈 탭 {mi['homeContentH']}px)",
          mi["tabExtra"] == "모의투자|개미놀이터" and mi["tabH"] == mi["homeH"]
          and mi["iconGap"] is not None and mi["iconGap"] <= 1 and mi["lineGap"] <= 1
          and mi["contentH"] is not None and abs(mi["contentH"] - mi["homeContentH"]) <= 4,
          {k: mi[k] for k in ("tabExtra", "tabH", "homeH", "iconGap", "lineGap", "contentH", "homeContentH")})
    if shots:
        await dismiss_transient(pg)
        await pg.screenshot(path=os.path.join(OUT, "v41234-live-02-tab-full.png"))
        el = await pg.query_selector(".tabbar")
        if el:
            await el.screenshot(path=os.path.join(OUT, "v41234-live-02b-tab-zoom.png"))
        el2 = await pg.query_selector('.tabbar button[data-nav="extra"]')
        if el2:
            await el2.screenshot(path=os.path.join(OUT, "v41234-live-02c-tab-extra.png"))

    # ── 1-a) 스파크 새 장 리셋 ──
    sp = await pg.evaluate(SPARK_JS)
    ok_sp = ("err" not in sp) and sp["items"]["kospi"]["n"] >= 2 and sp["items"]["kosdaq"]["n"] >= 2
    for k in ("kospi", "kosdaq"):
        it = sp["items"][k]; q = sp["quotes"][k]
        ok_sp = ok_sp and it["day"] == sp["sess"]["day"] and it["last"] is not None and q["p"] \
            and abs(it["last"] - q["p"]) / q["p"] < 0.02
    check(f"[{tag}] 1-a 스파크라인 새 장 리셋 — 오늘 세션({sp.get('sess', {}).get('day')}) 데이터만 · 코스피 {sp['items']['kospi']['n']}점·코스닥 {sp['items']['kosdaq']['n']}점 · 마지막 점 ≈ 현재가",
          ok_sp, sp)

    # ── 1-c / 1-b 차트 정합성 ──
    ch = await pg.evaluate("""async () => {
      const out = {};
      try {
        const it = ensureKrItem('059120', '아진엑스텍', 'KOSDAQ', '');
        openSheet(it.id);
        await new Promise(r => setTimeout(r, 1200));
        setRange('15m');
        await new Promise(r => setTimeout(r, 5000));
        const q = state.quotes[it.id] || {};
        const cs = (window.__CH && window.__CH.candles) || [];
        const last = cs[cs.length - 1] || {};
        const kd = (t) => new Date(t + 9 * 3600e3).toISOString().slice(0, 10);
        out.kr = { n: cs.length, src: CH.src, qp: q.p, lastC: last.c, lastT: kd(last.t || 0), today: kd(Date.now()),
          same: Math.abs((last.c || 0) - (q.p || 0)) <= Math.max(1, Math.abs(q.p || 0) * 0.003),
          tmp: !!last.tmp, dPrice: ((document.querySelector('#dPrice') || {}).innerText || '').replace(/\\n/g, ' ').slice(0, 60),
          png: (document.querySelector('#chartCanvas') || {}).toDataURL ? document.querySelector('#chartCanvas').toDataURL('image/png') : '' };
        /* 유닛: 어제 봉만 있으면 임시 봉 append */
        const y = Date.now() - 14.5 * 3600e3;
        state.quotes[it.id] = { p: 8080, prev: 7930, c: 150, pc: 1.9, high: 8100, low: 8000, ts: Date.now() };
        const dd = chartFixStaleBar(it, '15m', { candles: [{ t: y, o: 8000, h: 8050, l: 7950, c: 8030, v: 1 }, { t: y + 600e3, o: 8030, h: 8060, l: 8000, c: 8030, v: 1 }], unitMs: 900000, bucketMode: 'kst' });
        const l2 = dd.candles[dd.candles.length - 1];
        out.staleTmp = { n: dd.candles.length, tmp: !!l2.tmp, c: l2.c, kd: kd(l2.t), today: kd(Date.now()) };
        document.querySelector('#sheetClose') && document.querySelector('#sheetClose').click();
        await new Promise(r => setTimeout(r, 500));
      } catch (e) { out.err1 = String(e); }
      try {
        openSheet('wti');
        await new Promise(r => setTimeout(r, 1200));
        setRange('1m');
        await new Promise(r => setTimeout(r, 6000));
        const q = state.quotes['wti'] || {};
        const cs = (window.__CH && window.__CH.candles) || [];
        const last = cs[cs.length - 1] || {};
        out.wti = { n: cs.length, src: CH.src, qp: q.p, qhi: q.high, lastC: last.c, barSync: !!q.barSync,
          same: Math.abs((last.c || 0) - (q.p || 0)) < 0.011, dPrice: ((document.querySelector('#dPrice') || {}).innerText || '').replace(/\\n/g, ' ').slice(0, 80),
          note: ((document.querySelector('#dNote') || {}).innerText || '').includes('같은 CNBC 분봉'),
          png: (document.querySelector('#chartCanvas') || {}).toDataURL ? document.querySelector('#chartCanvas').toDataURL('image/png') : '' };
      } catch (e) { out.err2 = String(e); }
      return out;
    }""")
    k, w = ch.get("kr", {}), ch.get("wti", {})
    check(f"[{tag}] 1-c 아진엑스텍 15분봉 — 마지막 봉이 오늘({k.get('lastT')}) · 봉 종가 {k.get('lastC')} ≈ 헤더 {k.get('qp')} · '{k.get('dPrice', '')}'",
          k.get("n", 0) > 10 and k.get("lastT") == k.get("today") and k.get("same") is True and "네이버" in (k.get("src") or ""), k)
    st_t = ch.get("staleTmp", {})
    check(f"[{tag}] 1-c 유닛: 어제 봉만 있으면 현재가 기준 임시 실시간 봉 append ({st_t.get('c')} · {st_t.get('kd')})",
          st_t.get("n") == 3 and st_t.get("tmp") is True and st_t.get("c") == 8080 and st_t.get("kd") == st_t.get("today"), st_t)
    check(f"[{tag}] 1-b WTI 1분봉 — 마지막 봉 {w.get('lastC')} = 헤더 {w.get('qp')} · barSync {w.get('barSync')} · '{w.get('dPrice', '')[:40]}' · 같은 CNBC 분봉 안내",
          w.get("n", 0) > 100 and w.get("same") is True and w.get("barSync") is True and w.get("note") is True, {x: w.get(x) for x in ("n", "src", "qp", "lastC", "barSync", "note", "same")})
    if shots and k.get("png"):
        open(os.path.join(OUT, "v41234-live-04a-kor-15m.png"), "wb").write(base64.b64decode(k["png"].split(",")[1]))
    if shots and w.get("png"):
        open(os.path.join(OUT, "v41234-live-04b-wti-1m.png"), "wb").write(base64.b64decode(w["png"].split(",")[1]))
        await pg.screenshot(path=os.path.join(OUT, "v41234-live-04-wti-sheet.png"))
    await pg.evaluate("() => { document.querySelector('#sheetClose') && document.querySelector('#sheetClose').click(); }")
    await pg.wait_for_timeout(500)

    # -0.00% 정규화 (유닛)
    pc = await pg.evaluate("() => [pctText(-0.0001), pctText(0.0001), pctText(-0.01), ovPctTxt(-0.0001)]")
    check(f"[{tag}] -0.00% → 0.00% 정규화 — {pc}", pc == ["0.00%", "0.00%", "-0.01%", "0.00%"], pc)

    # ── 2) TOP10 통합 공유 카드 ──
    card = await pg.evaluate(CARD_JS)
    if card.get("ok"):
        txt = card["text"]
        upP, downP = card.get("upP", []), card.get("downP", [])
        need = ("국장 TOP 10 한눈에", "▲ 급등 TOP 10", "▼ 급락 TOP 10", "거래대금 TOP 10", "1~5위", "6~10위", "marketlive.kr")
        miss = [s for s in need if s not in txt]
        ok_text = not miss
        ok_sort = len(upP) == 10 and len(downP) == 10 and all(upP[i] >= upP[i + 1] - 1e-9 for i in range(9)) \
            and all(downP[i] <= downP[i + 1] + 1e-9 for i in range(9)) and downP[0] < 0
        check(f"[{tag}] 📸 국장 TOP 10 통합 카드 — {card['w']}×{card['h']} · 헤더/급등·급락/거래대금/푸터 문구 · 급등↓ {upP[0]}%~{upP[-1]}% · 급락↑ {downP[0]}%~{downP[-1]}%",
              card["w"] == 1080 and card["h"] > 900 and ok_text and ok_sort, {"w": card["w"], "h": card["h"], "up0": upP[:2], "dn0": downP[:2], "miss": miss, "ok_sort": ok_sort, "text": txt[:120]})
        png = await pg.evaluate("() => window.__card.cv.toDataURL('image/png')")
        open(os.path.join(OUT, "v41234-" + ("live-" if live else "local-") + "03-top10-card.png"), "wb").write(base64.b64decode(png.split(",")[1]))
    else:
        check(f"[{tag}] 📸 국장 TOP 10 통합 카드 생성", False, card)

    # #rkCapBtn → 캡처 모달
    wait_done = False
    if mi.get("hasRkCap"):
        await pg.evaluate("() => { const r = document.querySelector('#rkCapBtn'); if (r) { r.scrollIntoView({ block: 'center' }); r.click(); } }")
        try:
            await pg.wait_for_function("() => { const m = document.getElementById('capModal'); return !!(m && !m.hidden && m.querySelector('img,canvas')); }", timeout=12000)
            wait_done = True
        except Exception:
            pass
    check(f"[{tag}] 📸 랭킹 카드 📷(#rkCapBtn) 클릭 → 공유/저장 모달 열림",
          bool(mi.get("hasRkCap")) and wait_done,
          await pg.evaluate("() => ({ cap: !!document.getElementById('capModal'), hidden: (document.getElementById('capModal') || {}).hidden })"))
    if wait_done:
        await pg.evaluate("() => { const c = document.getElementById('capClose'); if (c) c.click(); const m = document.getElementById('capModal'); if (m) m.hidden = true; }")
        await pg.wait_for_timeout(300)

    # ── P1-8 청산맵 상단 무잘림 ──
    await pg.evaluate("() => { try { setNav('market'); } catch (_) {} }")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => { const b = document.querySelector('#tabs .tab[data-tab=\"coin\"]'); if (b) b.click(); }")
    try:
        await pg.wait_for_function("() => { const h = document.querySelector('#w480LiqHost'); return !!(h && h.classList.contains('on')); }", timeout=12000)
    except Exception:
        pass
    await pg.wait_for_timeout(2500)
    await pg.evaluate("() => { const r = document.querySelector('.w480-liq'); if (r && r.classList.contains('fold')) { const b = r.querySelector('[data-liq-fold]'); if (b) b.click(); } }")
    try:
        await pg.wait_for_function("() => { const r = document.querySelector('.w480-liq'); return !!(r && r.__geo); }", timeout=15000)
    except Exception:
        pass
    await pg.wait_for_timeout(1200)
    lq = await pg.evaluate("""() => { const r = document.querySelector('.w480-liq'); const g = r && r.__geo;
      const root = document.querySelector('#w480LiqHost');
      return { on: !!(root && root.classList.contains('on')), g: g ? { curP: g.curP, hMin: g.hMin, hMax: g.hMax, pMin: g.pMin, pMax: g.pMax, curInView: g.curInView } : null }; }""")
    g = lq.get("g") or {}
    check(f"[{tag}] P1-8 청산맵 — 현재가 {g.get('curP')} 가 가격축 [{g.get('pMin')} ~ {g.get('pMax')}] 안(히트맵 범위 {g.get('hMin')}~{g.get('hMax')}) · curInView {g.get('curInView')}",
          lq.get("on") is True and g and g.get("curInView") is True and g.get("pMax") >= g.get("curP") and g.get("pMin") <= g.get("curP"),
          lq)
    if shots:
        await dismiss_transient(pg)
        await pg.evaluate("() => { const m = document.querySelector('#main'); const h = document.querySelector('#w480LiqHost'); if (h) { const y = h.getBoundingClientRect().top - m.getBoundingClientRect().top + m.scrollTop - 10; m.scrollTop = Math.max(0, y); } }")
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(OUT, "v41234-live-05-liqmap-top.png"))

    # ── 검색 중 24H 접기 ──
    await pg.evaluate("() => { try { setNav('market'); } catch (_) {} }")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { const b = document.querySelector('#tabs .tab[data-tab=\"stk\"]'); if (b) b.click(); }")
    await pg.wait_for_timeout(1200)
    sr = await pg.evaluate("""async () => {
      try {
        const before = (() => { const o = document.querySelector('#stkOvWrap'); return o ? o.hidden : null; })();
        const inp = document.querySelector('#stkQ');
        if (inp) { inp.value = '삼성'; inp.dispatchEvent(new Event('input', { bubbles: true })); }
        for (let i = 0; i < 12; i++) { await new Promise(r => setTimeout(r, 250)); const o = document.querySelector('#stkOvWrap'); if (o && o.hidden) break; }
        const during = (() => { const o = document.querySelector('#stkOvWrap'); return o ? o.hidden : null; })();
        if (inp) { inp.value = ''; inp.dispatchEvent(new Event('input', { bubbles: true })); }
        await new Promise(r => setTimeout(r, 1600));
        const after = (() => { const o = document.querySelector('#stkOvWrap'); return o ? o.hidden : null; })();
        return { before, during, after };
      } catch (e) { return { err: String(e) }; }
    }""")
    check(f"[{tag}] P1-9 검색 중 24H 블록 접기 — 검색 전 hidden={sr.get('before')} · '삼성' 입력 중 hidden={sr.get('during')} · 지우면 hidden={sr.get('after')}",
          sr.get("during") is True and sr.get("after") is False, sr)

    # ── P0-2 유닛: 장전 수급 0행 버림 ──
    nz = await pg.evaluate("""() => { const today = kstToday();
      const rows = [{ d: '20261222', p: -9833, f: 11243, o: -80 }, { d: today, p: 0, f: 0, o: 0 }];
      const out = trRowsNZ(rows);
      return { len: out.length, d: out[0] && out[0].d, f: out[0] && out[0].f }; }""")
    check(f"[{tag}] P0-2 유닛: 오늘 0행이면 직전 거래일 행 사용 ({nz.get('d')} · 외국인 {nz.get('f')})",
          nz.get("len") == 1 and nz.get("d") == "20261222" and nz.get("f") == 11243, nz)

    # ── P1-1 코인 이상값 5% 임계 (유닛 + 라이브) ──
    an = await pg.evaluate("""() => { try {
      /* 유닛: OKX USDT 환산 대비 +8% 괴리 → 새 임계 ±5% 에서 경고 · 방향 반대도 경고 */
      const fx = 1300;
      state.quotes['usdkrw'] = Object.assign({}, state.quotes['usdkrw'] || {}, { p: fx });
      const it = { id: 'coin:xtest', cat: 'coin', key: 'XTEST', ko: 'X', tk: 'XTEST', src: 'upbit' };
      const oksym = okxSymOf(it);
      OKX.spot[oksym] = { sym: oksym, last: 10, prev: 10, c: 0, pc: 0, open24h: 10, high24h: 10, low24h: 10, vol24h: 1, volCcy24h: 1, ts: Date.now() };
      state.quotes[it.id] = { p: 10 * fx * 1.08, pc: 1.0, prev: 10 * fx * 1.07, c: 100, ts: Date.now() };
      const a8 = anomOf(it, state.quotes[it.id]);
      state.quotes[it.id] = { p: 10 * fx, pc: 1.5, prev: 10 * fx * 0.999, c: 20, ts: Date.now() };
      OKX.spot[oksym].pc = -1.5;
      const aRev = anomOf(it, state.quotes[it.id]);
      state.quotes[it.id] = { p: 10 * fx * 1.03, pc: 1.0, prev: 10 * fx * 1.02, c: 50, ts: Date.now() };
      OKX.spot[oksym].pc = 1.0;
      const a3 = anomOf(it, state.quotes[it.id]);
      delete state.quotes[it.id]; delete OKX.spot[oksym];
      /* 라이브: 괴리 5~10% 구간 코인이 무배지로 남지 않는지 */
      let live = [];
      for (const c of (typeof allItems === 'function' ? allItems() : [])) {
        if (c.cat !== 'coin') continue;
        const q = state.quotes[c.id], oq = okxQuoteOf(c);
        if (!q || !(q.p > 0) || !oq || !(oq.p > 0) || !(fx > 0)) continue;
        const dev = (q.p / (oq.p * fx) - 1) * 100;
        if (Math.abs(dev) > 5) { const aa = anomOf(c, q); live.push({ k: c.key, dev: +dev.toFixed(1), anom: aa ? aa.key : null }); }
      }
      return { a8: a8 && a8.key, a8dev: a8 && +a8.dev.toFixed(1), aRev: aRev && aRev.key, aRevDir: !!(aRev && aRev.revDir), a3: a3 && a3.key,
        liveN: live.length, unflagged: live.filter(x => !x.anom), live: live.slice(0, 6) };
    } catch (e) { return { err: String(e), stack: (e.stack || '').slice(0, 200) }; } }""")
    check(f"[{tag}] P1-1 코인 괴리 ±5% 임계 — +8% 괴리 경고({an.get('a8')}) · 방향 반대 경고({an.get('aRev')} revDir={an.get('aRevDir')}) · +3% 정상({an.get('a3')}) · 라이브 5% 초과 {an.get('liveN')}종 중 무배지 {len(an.get('unflagged') or [])}종",
          an.get("a8") == "cross" and an.get("a8dev") == 8.0 and an.get("aRev") == "cross" and an.get("aRevDir") is True
          and an.get("a3") is None and len(an.get("unflagged") or []) == 0, an)

    check(f"[{tag}] 자사/워커 4xx·5xx 0건 · JS 예외 0", len(bad) == 0 and len(errs) == 0, {"bad": bad[:5], "errs": errs[:3]})
    await ctx.close()
    await b.close()


async def run_pc_checks(p, base, tag, shots=False):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2, has_touch=False, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: (bad.append((r.status, r.url[:110]))) if r.status >= 400 and
          ("marketlive.kr" in r.url or "workers.dev" in r.url or "127.0.0.1" in r.url) else None)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_timeout(5000)
    pc = await pg.evaluate("""() => {
      const bar = document.querySelector('#homeJump'); const tr = document.querySelector('#homeJumpTrack');
      const chips = bar ? [...bar.querySelectorAll('.hj-chip')] : [];
      const last = chips.length ? chips[chips.length - 1].getBoundingClientRect() : null;
      const br = bar ? bar.getBoundingClientRect() : null;
      const btn = document.querySelector('.tabbar button[data-nav="extra"]');
      const tabVisible = btn ? getComputedStyle(btn).display !== 'none' && btn.getBoundingClientRect().width > 0 : false;
      return { n: chips.length, over: document.documentElement.scrollWidth - window.innerWidth,
        lastRight: last ? Math.round(last.right) : null, barRight: br ? Math.round(br.right) : null,
        trackOverflow: tr ? tr.scrollWidth - tr.clientWidth : null, tabVisible };
    }""")
    check(f"[{tag}] 🧭 PC 1280 — 점프 칩 {pc['n']}개 한 줄 정렬(트랙 넘침 {pc['trackOverflow']}px · 마지막 칩 right {pc['lastRight']} ≤ {pc['barRight']}) · 페이지 넘침 {pc['over']}px",
          pc["n"] == 11 and pc["over"] <= 0 and (pc["trackOverflow"] is not None and pc["trackOverflow"] <= 0)
          and pc["lastRight"] is not None and pc["lastRight"] <= pc["barRight"], pc)
    if shots:
        await dismiss_transient(pg)
        await pg.screenshot(path=os.path.join(OUT, "v41234-live-06-home-pc.png"))
    check(f"[{tag}] PC JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad, {"errs": errs[:2], "bad": bad[:3]})
    await ctx.close()
    await b.close()


async def main():
    live = "--live" in sys.argv
    static_checks()
    api_checks("api")
    httpd = serve(ROOT)
    base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        await run_page_checks(p, base, "local", live=False, shots=False)
        await run_pc_checks(p, base, "local·PC", shots=False)
        if live:
            await run_page_checks(p, "https://marketlive.kr/index.html", "live", live=True, shots=True)
            await run_pc_checks(p, "https://marketlive.kr/index.html", "live·PC", shots=True)
    httpd.shutdown()
    print(f"\n===== v4.12.34 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    rep = os.path.join(OUT, "v41234-live-report.json" if live else "v41234-local-report.json")
    with open(rep, "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "mode": "live" if live else "local"},
                  f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

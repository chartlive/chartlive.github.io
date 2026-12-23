#!/usr/bin/env python3
"""v4.12.33 검수 — K-개미 투자 성향 테스트 삭제(개미놀이터 미니게임 2장 2열 균형)
                  + 국장 장전 리포트 '전일 마감' 날짜 직전 거래일(12.22) 보정 (워커 v1.9.36 · v483)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41233.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41233.py --live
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
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8992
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


def http_json(url, method="GET", body=None, headers=None, timeout=25):
    h = {"user-agent": UA_M, "accept": "application/json"}
    h.update(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["content-type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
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


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    w480 = read("v480_widgets.js")
    css480 = read("v480_widgets.css")
    rpt = read("v483_report.js")
    sw = read("sw.js")
    html = read("index.html")
    wk = read("worker/index.js")

    check("[정적] 버전 v4.12.33 — app/VERSION · v480 · v483 · sw(ml-v4.12.33) · index ?v=4.12.33 · 4.12.32 잔여 없음",
          "const VERSION = 'v4.12.33'" in app and "const VERSION = '4.12.33'" in w480 and "var VERSION = '4.12.33'" in rpt
          and "const VERSION = 'ml-v4.12.33'" in sw and "app.js?v=4.12.33" in html and "v=4.12.32" not in html
          and "v=4.12.32" not in read("en/index.html") and "v=4.12.32" not in read("ja/index.html") and "v=4.12.32" not in read("zh/index.html"),
          [x for x in ("v=4.12.32" in html, "v=4.12.32" in read("en/index.html")) if x])
    check("[정적] 워커 v1.9.36 / site 4.12.33 (/health · AI_PROMPT_VER)",
          "v: '1.9.36', site: '4.12.33'" in wk and "const AI_PROMPT_VER = '1.9.36'" in wk
          and "aiVersion: '1.9.36', siteVersion: '4.12.33'" in wk)

    # 1) 🗑️ K-개미 투자 성향 테스트 완전 삭제
    check("[정적] 🗑️ ml_invest_mbti.js 파일 삭제",
          not os.path.exists(os.path.join(ROOT, "ml_invest_mbti.js")))
    check("[정적] 🗑️ index.html — ml_invest_mbti.js 스크립트·문구 제거",
          "ml_invest_mbti" not in html and 'id="mgMbtiBtn"' not in html and "openInvestMbti" not in html)
    check("[정적] 🗑️ sw.js SHELL — './ml_invest_mbti.js' 제거 · 캐시 ml-v4.12.33",
          "ml_invest_mbti" not in sw.split("const SHELL = [")[1].split("];")[0] and "ml-v4.12.33" in sw)
    check("[정적] 🗑️ v480_widgets.js — mgMbtiBtn·mgMbtiTtl/Sub·openInvestMbti 잔여 0",
          all(x not in w480 for x in ("mgMbtiBtn", "mgMbtiTtl", "mgMbtiSub", "openInvestMbti", 'data-mg="mbti"')))
    def strip_js_comments(s):
        s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
        s = re.sub(r"(?m)(^|[^:])//.*$", r"\1", s)
        return s

    mg_body = w480.split("function mountMiniGames(")[1].split("function mountPlaza(")[0] if "function mountMiniGames(" in w480 else ""
    mg_code = strip_js_comments(mg_body)
    check("[정적] 🗑️ mountMiniGames 실코드 — '성향'·Mbti 흔적 0 · 명언 뽑기·로또 2장만",
          mg_code != "" and "성향" not in mg_code and "Mbti" not in mg_code
          and "mgQuoteBtn" in mg_code and "mgLottoBtn" in mg_code)

    residuals = []
    for rel in ("index.html", "app.js", "v480_widgets.js", "v480_widgets.css", "v483_report.js", "v486_news_rank.js",
                "i18n-data.js", "i18n.js", "styles.css", "sw.js", "manifest.json", "manifest.webmanifest"):
        txt = strip_js_comments(read(rel))
        for kw in ("mgMbti", "InvestMbti", "investMbti", "ml_invest_mbti"):
            if kw in txt:
                residuals.append(rel + ":" + kw)
    check("[정적] 🗑️ 앱 파일 전체(주석 제거 후) — mgMbti/InvestMbti/ml_invest_mbti 잔여 참조 0",
          not residuals, residuals[:5])

    # 2) 🎮 미니게임 2장 2열 균형
    check("[정적] 🎮 mountMiniGames — 카드 2장(mgQuoteBtn·mgLottoBtn) · wide 제거 · 2열 그리드",
          'id="mgQuoteBtn"' in w480 and 'id="mgLottoBtn"' in w480 and 'w480-mg-item wide' not in w480
          and "grid-template-columns:repeat(2,minmax(0,1fr))" in css480 and ".w480-mg-item.wide" not in css480
          and "const qBtn = root.querySelector('#mgQuoteBtn'), lBtn = root.querySelector('#mgLottoBtn');" in w480)
    check("[정적] 🎮 미니게임 부제 — '오늘의 투자 명언 뽑기 · 로또 번호 뽑기' (MBTI 문구 제거)",
          "mgSub: ['오늘의 투자 명언 뽑기 · 로또 번호 뽑기', 'Daily investing quote draw · Lotto number draw'" in w480)
    check("[정적] 🎮 로또 부제 앞 중복 이모지(🎱) 제거 — 아이콘과 겹침 정리",
          "mgLottoSub: ['실사 추첨기 · 지난 회차·배출점·통계'" in w480)

    # 3) 🛠️ 리포트 '전일 마감' 날짜 보정
    check("[정적] 워커 v1.9.36 — krPrevYmd(수급 확정일→직전 평일) · 장전/휴장은 직전 거래일 · 장 마감 후는 당일",
          "const krPrevYmd = (() => {" in wk and "const krPrevMd = krPrevYmd.slice(4, 6) + '.' + krPrevYmd.slice(6, 8);" in wk
          and "(krPhase === 'closed' ? rptDateMD(o.atMs, false) : krPrevMd)" in wk
          and "if (/^\\d{8}$/.test(fk) && fk < ddC) return fk;" in wk)
    check("[정적] 워커 v1.9.36 — 저장된 옛 리포트 조회 시 보정(rptFixPrePrevLabel · rptPrePrevMd) + reportDaily 3경로 적용",
          "function rptPrePrevMd(rep)" in wk and "function rptFixPrePrevLabel(rep)" in wk
          and wk.count("rptFixPrePrevLabel(") >= 4
          and "if (l) { rptFixPrePrevLabel(l); return {" in wk
          and "if (hit && hit.ok) { rptFixPrePrevLabel(hit); return {" in wk
          and "rptFixPrePrevLabel(latest);" in wk)
    check("[정적] 워커 v1.9.36 — /report/live 스냅샷도 장전 '전일 마감'은 직전 평일 날짜",
          "const lPrevMd = (() => { const y = krxExpectedDate();" in wk
          and "(lPhase === 'closed' ? rptDateMD(o.atMs, false) : lPrevMd)" in wk)
    check("[정적] v483 — normalizeReport 가 국장 장전(pre) '전일 마감' 라벨을 직전 거래일로 보정(옛 캐시 리포트 포함)",
          "function prevCloseMdOf(rep)" in rpt and "if (rep.type === 'pre') {" in rpt
          and "o.basis === '전일 마감' && o.tLabel === sameMd" in rpt
          and "rep.shareText.split('전일 종가 ' + sameMd).join('전일 종가 ' + pmd)" in rpt)

    # 4) 🎱 로또 모듈은 건드리지 않았다 — v4.12.32 상태 그대로
    lotto = read("ml_lotto_game.js")
    check("[정적] 🎱 ml_lotto_game.js 미변경 확인 — 기본 보너스 공 제외(bonus:false) 유지",
          "opts: { count: 5, bonus: false, fixed: [], exclude: [] }" in lotto and "bonus: o.bonus === true" in lotto)
    quote = read("ml_quote_game.js")
    check("[정적] 🍀 ml_quote_game.js 유지 — k16 문구·openQuoteGame", "openQuoteGame" in quote and "1,000원짜리 쿠폰" in quote)
    return app


# ══════════════════════════ API 검사 ══════════════════════════
def api_checks(tag="api"):
    x = str(time.time_ns())
    st, h = http_json(WORKER + "/health?x=" + x)
    check(f"[{tag}] /health — v1.9.36 · site 4.12.33 · aiPromptVer 1.9.36 · kv ok",
          st == 200 and h.get("v") == "1.9.36" and h.get("site") == "4.12.33" and h.get("aiPromptVer") == "1.9.36"
          and h.get("kv") is True, {k: h.get(k) for k in ("v", "site", "aiPromptVer")} if isinstance(h, dict) else h)

    # 국장 장전 12.23 리포트 — 저장된 KV 리포트를 조회해도 '전일 마감'이 12.22 로 보정돼야 한다
    st, j = http_json(WORKER + "/report/daily?type=pre&date=2026-12-23&x=" + x)
    r = (j or {}).get("report") or {}
    ms = {m.get("key"): m for m in (r.get("metrics") or [])}
    dom = [ms.get(k) or {} for k in ("kospi", "kosdaq", "samsung", "skhynix")]
    ok_dom = all(m.get("basis") == "전일 마감" and m.get("tLabel") == "12.22" for m in dom)
    check(f"[{tag}] 📰 /report/daily?type=pre&date=2026-12-23 — 코스피·코스닥·삼성전자·SK하이닉스 '전일 마감 12.22' (조회 시 보정)",
          st == 200 and j.get("ok") is True and ok_dom,
          [(m.get("key"), m.get("basis"), m.get("tLabel")) for m in dom])
    f = r.get("facts") or {}
    fdom = [f.get(k) or {} for k in ("kospi", "kosdaq", "samsung", "skhynix")]
    check(f"[{tag}] 📰 facts 도 tLabel 12.22 · '전일 마감 12.23' 잔여 0 · shareText '전일 종가 12.22'",
          all(o.get("tLabel") == "12.22" for o in fdom)
          and "전일 마감 12.23" not in json.dumps(r, ensure_ascii=False)
          and "전일 종가 12.22" in (r.get("shareText") or "")
          and "전일 종가 12.23" not in (r.get("shareText") or ""),
          [o.get("tLabel") for o in fdom])

    # 최신(latest) — 지금은 국장 장전. 어느 타임이든 국내 '전일 마감' 날짜가 발행 당일이 아니어야 한다
    st, jl = http_json(WORKER + "/report/daily?type=latest&x=" + x)
    rl = (jl or {}).get("report") or {}
    sk = str(rl.get("date") or "0000-00-00")[5:].replace("-", ".")
    msl = [m for m in (rl.get("metrics") or []) if m.get("basis") == "전일 마감"]
    badl = [m for m in msl if m.get("tLabel") == sk]
    check(f"[{tag}] 📰 /report/daily?type=latest — {jl.get('type')} {rl.get('date')} · '전일 마감' 라벨이 발행 당일({sk})로 찍힌 지표 0",
          st == 200 and jl.get("ok") is True and len(msl) >= 4 and not badl,
          [(m.get("key"), m.get("tLabel")) for m in msl][:6])

    # 미장 리포트(usclose)는 날짜 보정 대상 아님 — 그대로 정상
    st, ju = http_json(WORKER + "/report/daily?type=usclose&x=" + x)
    ru = (ju or {}).get("report") or {}
    check(f"[{tag}] 📰 /report/daily?type=usclose — {ru.get('date')} 그대로 정상 응답",
          st == 200 and ju.get("ok") is True and ru.get("type") == "usclose", ru.get("generatedAt"))

    # 삭제된 모듈 — 라이브 사이트에서 404
    req = urllib.request.Request(SITE + "/ml_invest_mbti.js?x=" + x, headers={"user-agent": UA_M})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            code = resp.status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception as e:
        code = str(e)
    check(f"[{tag}] 🗑️ https://marketlive.kr/ml_invest_mbti.js → 404 (파일 삭제 확인)",
          code == 404, code)


# ══════════════════════════ 브라우저 검사 ══════════════════════════
ARCADE_JS = """() => {
  const root = document.querySelector('.w480-mg'); if (!root) return {miss:true};
  const card = root.getBoundingClientRect();
  const btns = Array.from(root.querySelectorAll('.w480-mg-item')).map(b => { const r=b.getBoundingClientRect();
    return {id:b.id, w:Math.round(r.width), h:Math.round(r.height), l:Math.round(r.left), top:Math.round(r.top),
      txt:b.innerText.replace(/\\n/g,' | ')};
  });
  const out = Array.from(root.querySelectorAll('.w480-mg-item')).some(b => { const r=b.getBoundingClientRect(); return r.right>card.right+1 || r.left<card.left-1; });
  const main = document.querySelector('#main') || document.documentElement;
  return {n:btns.length, btns, cardW:Math.round(card.width), vw:window.innerWidth, over:out,
    hscroll: main.scrollWidth > main.clientWidth + 1,
    subtitle: (root.querySelector('.w480-hd-t small')||{}).innerText||'',
    hdTitle: (root.querySelector('.w480-hd-t b')||{}).innerText||'',
    inner: root.innerText,
    hasMbtiBtn: !!document.getElementById('mgMbtiBtn'),
    invMbti: typeof window.openInvestMbti, invObj: typeof window.InvestMbti,
    qg: typeof window.openQuoteGame, lg: typeof window.openLottoGame};
}"""


async def dismiss_transient(pg):
    """증빙 스크린샷 전에 잠깐 뜨는 알림·출석 토스트를 치운다(앱 기능·검수 판정에는 영향 없음)"""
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
    errs, reqs, bad = [], [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("request", lambda r: reqs.append(r.url))
    pg.on("response", lambda r: (bad.append((r.status, r.url))) if r.status >= 400 and
          ("marketlive.kr" in r.url or "workers.dev" in r.url or "127.0.0.1" in r.url) else None)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_timeout(3500)

    v = await pg.evaluate("() => ({ ver: (document.querySelector('#verLine') || {}).textContent || '', V: (typeof VERSION === 'string' ? VERSION : '') })")
    check(f"[{tag}] 배포 버전 v4.12.33 — verLine '{v['ver']}' · VERSION '{v['V']}'", "4.12.33" in v["ver"] and v["V"] == "v4.12.33", v)

    # ── 1) 개미놀이터 미니게임 — 성향 테스트 삭제 · 남은 2장 2열 균형 ──
    await pg.evaluate("() => { try { setNav('extra'); } catch (_) {} const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(1400)
    arc = await pg.evaluate(ARCADE_JS)
    ok_layout = (not arc.get("miss")) and arc["n"] == 2 and not arc["over"] and not arc["hscroll"] \
        and arc["btns"][0]["id"] == "mgQuoteBtn" and arc["btns"][1]["id"] == "mgLottoBtn" \
        and abs(arc["btns"][0]["top"] - arc["btns"][1]["top"]) <= 1 \
        and abs(arc["btns"][0]["w"] - arc["btns"][1]["w"]) <= 2
    check(f"[{tag}] 🎮 미니게임 카드 2장(명언 뽑기·로또) 2열 균형 — 같은 행·같은 폭({arc['btns'][0]['w'] if arc.get('btns') else '-'}px) · 390px 넘침 0",
          ok_layout, {"btns": [(x["id"], x["w"], x["top"]) for x in arc.get("btns", [])], "over": arc.get("over"), "hscroll": arc.get("hscroll")})
    check(f"[{tag}] 🗑️ 투자 성향 테스트 완전 제거 — #mgMbtiBtn 없음 · window.openInvestMbti/InvestMbti undefined · '성향' 문구 0",
          arc.get("hasMbtiBtn") is False and arc.get("invMbti") == "undefined" and arc.get("invObj") == "undefined"
          and "성향" not in (arc.get("inner") or "") and "K-개미" not in (arc.get("inner") or ""),
          {"btn": arc.get("hasMbtiBtn"), "inv": arc.get("invMbti"), "obj": arc.get("invObj")})
    check(f"[{tag}] 🎮 미니게임 부제 — '{arc.get('subtitle', '')}' · openQuoteGame/openLottoGame 연결",
          arc.get("subtitle") == "오늘의 투자 명언 뽑기 · 로또 번호 뽑기"
          and arc.get("qg") == "function" and arc.get("lg") == "function",
          {"sub": arc.get("subtitle"), "qg": arc.get("qg"), "lg": arc.get("lg")})
    if shots:
        await dismiss_transient(pg)
        await pg.screenshot(path=os.path.join(OUT, "v41233-live-arcade.png"))

    # 명언 뽑기 정상 작동
    await pg.evaluate("() => document.querySelector('#mgQuoteBtn').click()")
    try:
        await pg.wait_for_function("() => { const w = document.getElementById('mlqWrap'); return w && !w.hidden && document.getElementById('mlqModal') && !document.getElementById('mlqModal').hidden; }", timeout=8000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    q0 = await pg.evaluate("""() => { const m = document.getElementById('mlqModal'); if (!m) return {open:false};
      const r = m.getBoundingClientRect();
      return {open: !m.hidden, title: (document.getElementById('mlqTitle') || {}).innerText || '', w: Math.round(r.width), vw: window.innerWidth,
        drawBtn: !!document.querySelector('#mlqModal [data-mlq-act="draw"], #mlqModal .mlq-cookie')}; }""")
    check(f"[{tag}] 🍀 오늘의 투자 명언 뽑기 — 카드 클릭 → 모달 열림 · 화면 안 390px",
          q0.get("open") and "오늘의 투자 명언 뽑기" in q0.get("title", "") and q0.get("drawBtn") and q0["w"] <= q0["vw"], q0)
    await pg.evaluate("() => { const c = document.getElementById('mlqClose'); if (c) c.click(); }")
    await pg.wait_for_timeout(500)

    # 로또 번호 뽑기 정상 작동
    await pg.evaluate("() => document.querySelector('#mgLottoBtn').click()")
    try:
        await pg.wait_for_function("() => { const m = document.getElementById('mllModal'); return m && !m.hidden; }", timeout=8000)
    except Exception:
        pass
    await pg.wait_for_timeout(700)
    l0 = await pg.evaluate("""() => { const m = document.getElementById('mllModal'); if (!m) return {open:false};
      const r = m.getBoundingClientRect();
      return {open: !!m && !m.hidden, isOpen: (window.MLLottoGame && MLLottoGame.isOpen) ? MLLottoGame.isOpen() : false,
        w: Math.round(r.width), vw: window.innerWidth, txt: m.innerText.replace(/\\s+/g, ' ').slice(0, 80)}; }""")
    check(f"[{tag}] 🎱 로또 번호 뽑기 — 카드 클릭 → 모달 열림 · MLLottoGame.isOpen() · 화면 안 390px",
          l0.get("open") and l0.get("isOpen") and l0["w"] <= l0["vw"], l0)
    await pg.evaluate("() => { try { MLLottoGame.close(); } catch (_) {} const c = document.getElementById('mllClose'); if (c) c.click(); }")
    await pg.wait_for_timeout(400)

    # ── 2) 📰 국장 장전 리포트 공유 카드 — '전일 마감 12.22' ──
    await pg.evaluate("() => ML_V483.open('pre','2026-12-23')")
    await pg.wait_for_timeout(2500)
    rp = await pg.evaluate("""() => { const st = ML_V483.state; const r = (st.cur || {}).report || {};
      const ms = (r.metrics || []).filter(m => ['kospi','kosdaq','samsung','skhynix'].includes(m.key)).map(m => ({k:m.key, b:m.basis, t:m.tLabel}));
      const body = (document.querySelector('#reportBody') || {}).innerText || '';
      return { type: r.type, date: r.date, ms, hasBadge: /전일 마감\s*12[.]22/.test(body), bad: (body.match(/전일 마감\s*12[.]23/g)||[]).length, len: body.length }; }""")
    check(f"[{tag}] 📰 리포트 모달(국장 장전 12.23) — 코스피·코스닥·삼성전자·SK하이닉스 '전일 마감 12.22' · 12.23 배지 0",
          rp.get("type") == "pre" and rp.get("date") == "2026-12-23"
          and all(m["b"] == "전일 마감" and m["t"] == "12.22" for m in rp.get("ms", []) if True) and len(rp.get("ms", [])) == 4
          and rp.get("hasBadge") and rp.get("bad") == 0,
          {"ms": rp.get("ms"), "bad": rp.get("bad")})
    card = await pg.evaluate("""() => {
      try { const rep = ML_V483.state.cur.report;
        const cvs = ML_V483._test.buildCardCanvases(rep); const c = cvs[0]; const pg = cvs._pages[0];
        const T = pg.ops.filter(o => o.k === 't').map(o => o.t); const S = T.join(' | ');
        return { w: c.width, h: c.height,
          c22: (S.match(/전일 마감 12[.]22/g) || []).length, c23: (S.match(/전일 마감 12[.]23/g) || []).length,
          hasSemicon: S.includes('국내 반도체 대형주'), hasSam: S.includes('삼성전자'), hasHyn: S.includes('SK하이닉스'),
          png: c.toDataURL('image/png') };
      } catch (e) { return { err: String(e) }; } }""")
    if "err" not in card:
        check(f"[{tag}] 📰 공유 카드 '국내 반도체 대형주' — '전일 마감 12.22' 배지 {card['c22']}개 · '전일 마감 12.23' {card['c23']}개 · {card['w']}×{card['h']}",
              card["c22"] == 4 and card["c23"] == 0 and card["hasSemicon"] and card["hasSam"] and card["hasHyn"], card)
        if shots:
            open(os.path.join(OUT, "v41233-live-report-card.png"), "wb").write(base64.b64decode(card["png"].split(",")[1]))
    else:
        check(f"[{tag}] 📰 공유 카드 생성", False, card)
    await pg.evaluate("() => ML_V483.close()")
    await pg.wait_for_timeout(200)

    # ── 3) ml_invest_mbti.js 요청 0 · 자사/워커 404 0 ──
    mb_req = [u for u in reqs if "ml_invest_mbti" in u]
    check(f"[{tag}] 🗑️ ml_invest_mbti.js 요청 0건 · 자사/워커 4xx·5xx 0건",
          len(mb_req) == 0 and len(bad) == 0, {"mb": mb_req[:3], "bad": bad[:5]})
    check(f"[{tag}] JS 예외 0", not errs, errs[:3])
    await ctx.close()
    await b.close()


async def run_pc_checks(p, base, tag, shots=False):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2,
                              has_touch=False, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: (bad.append((r.status, r.url))) if r.status >= 400 and
          ("marketlive.kr" in r.url or "workers.dev" in r.url or "127.0.0.1" in r.url) else None)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_timeout(3000)
    await pg.evaluate("() => { try { setNav('extra'); } catch (_) {} const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(1400)
    arc = await pg.evaluate(ARCADE_JS)
    ok = (not arc.get("miss")) and arc["n"] == 2 and not arc["over"] and not arc["hscroll"] \
        and arc["btns"][0]["id"] == "mgQuoteBtn" and arc["btns"][1]["id"] == "mgLottoBtn" \
        and abs(arc["btns"][0]["top"] - arc["btns"][1]["top"]) <= 1 \
        and abs(arc["btns"][0]["w"] - arc["btns"][1]["w"]) <= 2 \
        and arc.get("hasMbtiBtn") is False and arc.get("invMbti") == "undefined" and "성향" not in (arc.get("inner") or "")
    check(f"[{tag}] 🎮 PC 1280×800 — 미니게임 카드 2장 2열 균형(폭 {arc['btns'][0]['w'] if arc.get('btns') else '-'}px) · 성향 테스트 0",
          ok, {"btns": [(x["id"], x["w"], x["top"]) for x in arc.get("btns", [])], "over": arc.get("over"), "hscroll": arc.get("hscroll")})
    if shots:
        el = await pg.query_selector(".w480-mg")
        if el:
            await dismiss_transient(pg)
            await el.scroll_into_view_if_needed()
            await pg.wait_for_timeout(300)
            await pg.screenshot(path=os.path.join(OUT, "v41233-live-arcade-pc.png"))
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
    print(f"\n===== v4.12.33 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    rep = os.path.join(OUT, "v41233-live-report.json" if live else "v41233-local-report.json")
    with open(rep, "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "mode": "live" if live else "local"},
                  f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

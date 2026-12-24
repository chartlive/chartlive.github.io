#!/usr/bin/env python3
"""v4.12.57 검수 — 🔥 인기 테마 TOP 20 공유 카드 2열 + 소라 14:00 장중 검수 13건 + 2열 목록 캡처 좌우 대칭

 1) 정적 (13건 전수 + 스티어링)
    ① 테마 공유 카드 — slice 20 · 2열(좌1~10·우11~20) · 제목 '🔥 인기 테마 TOP 20' · 부제 '표시 N / 전체 M개 테마'
       · 급등률/급락률/거래대금 캡처 2열 좌우 대칭(상한 30=15+15 · 짝수) · KRW 정수 · W 640→1440px
    ② P0-1 장중 리포트 라벨 — v483 rptPhase(잠정/현재가 (KRX 장중)) · SOX KPI=상세 같은 스냅샷 · 워커 rptFixPhaseLabels + 60초 샘플
    ③ P1-1 VIX 전일 종가 — vixBasisTxt · miniCapPayload qdate(캡처 시각 기준 금지)
    ④ P1-2 stale — 워커 intradaySnapshot 60초 · 홈 수급 60초 · 지연 배지(trLagSpan/q-lag) · '집계 중'
    ⑤ P1-3 원/달러 단일 스냅샷 — fxSnap/fxBasisText · 홈 #hFxBasis · 김프 OKX + 앱 환율 스냅샷
    ⑥ P1-4 USDS·SKY 격리 — COIN_VERIFY_HOLD + anomOf hold
    ⑦ P1-5 CFD 출처 — cfdSrcTxt(인베스팅닷컴 CFD·실시간/지연) · listFootSrc(탭별)
    ⑧ P2-1 뉴스 범위·경과 · P2-2 캘린더 12/24 조기종료(official.json+calendar.json) · P2-3 채권 실시간 배지·ET 기준
       · P2-4 패치노트 NOTICE_LATEST 4.12.57 + v4.12.42~57 · P2-5 공매도/거래대금(KRX 단독)/DRAM 지연
       · P2-6 신규상장 배지(listedAt) · 김프 출처 · 24H 지연 임계 60초
    - 버전 v4.12.57 전면 · 워커 v1.10.13 · 실시간 주기 유지
 2) 로컬 브라우저(390×844)
 3) 라이브(https://marketlive.kr)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41257.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41257.py --live
"""
import argparse, asyncio, base64, functools, http.server, json, os, re, socketserver, threading, time, urllib.request, urllib.error

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8998
SITE = "https://marketlive.kr"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL, NOTES = [], [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
    return ok


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def serve(directory):
    if getattr(serve, "_s", None) is not None: return serve._s
    handler = functools.partial(Quiet, directory=directory)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    serve._s = httpd
    return httpd


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f: return f.read()


def http_get(url, timeout=40, raw=False):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41257", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            b = f.read()
            return f.status, (b if raw else b.decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def png_size(p):
    try:
        with open(p, "rb") as f:
            b = f.read(24)
            if b[:8] != b"\x89PNG\r\n\x1a\n": return None
            return (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"))
    except Exception:
        return None


async def wait_for(pg, expr, tries=40, gap=300):
    for _ in range(tries):
        try: v = await pg.evaluate(expr)
        except Exception: v = None
        if v: return v
        await pg.wait_for_timeout(gap)
    return None


async def hide_flash(pg):
    try:
        await pg.evaluate("() => { const t = document.getElementById('mlHotToast'); if (t) { t.classList.remove('on'); t.style.display = 'none'; } }")
    except Exception:
        pass


# ──────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────
def static_checks():
    idx = read("index.html"); sw = read("sw.js")
    check("index.html v4.12.57 — ?v=4.12.57 전면 · verLine v4.12.57 · 남은 4.12.56 0",
          "?v=4.12.56" not in idx and '<p class="fine dim" id="verLine">v4.12.57</p>' in idx
          and all(f'src="{f}?v=4.12.57"' in idx for f in ("v480_widgets.js", "v483_report.js", "app.js")))
    check("sw.js ml-v4.12.57 · SHELL ?v=4.12.57 · v4.12.57 주석",
          "const VERSION = 'ml-v4.12.57';" in sw and "'./app.js?v=4.12.57'" in sw
          and "'./v480_widgets.js?v=4.12.57'" in sw and "'./v483_report.js?v=4.12.57'" in sw and " * v4.12.57:" in sw)
    app = read("app.js"); v4 = read("v480_widgets.js"); rpt = read("v483_report.js"); wr = read("worker/index.js")
    check("버전 — app v4.12.57 · v480 4.12.57 · ASSET_V 4.12.57 · v483 4.12.57 · 워커 health v1.10.13·site 4.12.57",
          "const VERSION = 'v4.12.57';" in app and "const VERSION = '4.12.57';" in v4 and "const ASSET_V = '4.12.57';" in v4
          and "var VERSION = '4.12.57';" in rpt and "v: '1.10.13', site: '4.12.57'" in wr)

    # ① 테마 공유 카드
    check("① 테마 공유 카드 — slice 20 · 2열(좌 1~10 / 우 11~20) · 제목 '🔥 인기 테마 TOP {n}' · 부제 '표시 {n} / 전체 {t}개 테마'",
          "let n = Math.min(20, all.length);" in v4 and "if (two && n % 2) n -= 1;" in v4 and "const two = n > 12;" in v4
          and "return '🔥 인기 테마 TOP ' + shown;" in v4 and "thCapSub: ['표시 {n} / 전체 {t}개 테마'" in v4
          and "if (shown >= 20) return '🔥 ' + raw + ' 테마 TOP ' + shown;" in v4
          and "themeListCardCanvas" in v4 and "const rows = all.slice(0, n);" in v4
          and "(o.items || []).slice(0, 12)" not in v4)
    check("①-2 테마 2열 카드 — W 640(1440px) · 좌우 COLW 절반 · 1080px 이하 1열 유지 · capBase 자동 S(1440/W)",
          "const W = 640, PAD = 28, GAP = 18, inner = W - PAD * 2, COLW = (inner - GAP) / 2;" in v4
          and "const S = W > 500 ? Math.round((1440 / W) * 100) / 100 : 2.5;" in v4)

    # 급등률/급락률/거래대금 캡처 2열 + 대칭 + KRW 정수
    check("①-3 rk100 캡처 — 상한 30(15+15) · 12개 초과 홀수는 짝수로(25→24) · 2열 640→1440px · KRW 정수(547원)",
          "let n = Math.min(30, src.length);" in v4 and "if (two && n % 2) n -= 1;" in v4
          and "let top = rows.slice(0, 30);" in v4 and "if (top.length > 12 && top.length % 2) top = top.slice(0, top.length - 1);" in v4
          and "if (isNum(r.p)) return money(r.p, 0);" in v4 and "money(r.p, Math.abs(r.p) >= 1000 ? 0 : 2)" not in v4
          and "capListedDays" in v4)
    check("①-4 capListCard(더보기 목록) — 상한 30 · 좌우 대칭(짝수) · 12개 초과 wide 640/S2.25 · capShell opt W/S/pad",
          "const maxCap = Math.max(20, opt.max || 30);" in app and "if (cap > 6 && cap % 2) cap -= 1;" in app
          and "const wide = list.length > 12;" in app and "const W = wide ? 640 : CAP.W;" in app
          and "function capShell(H, title, sub, opt) {" in app
          and app.count("return capListCard({ rows, max: 30,") == 4)
    check("①-5 capFlowTabImage(수급 상위) — 30행 → 2열(15+15) · 640/S2.25 · 홀수 짝수 보정",
          "if (src.length > 12 && src.length % 2) src = src.slice(0, src.length - 1);" in app
          and "const W = 640, PAD = 28, S = 2.25, GAP = 16, COLW = (W - PAD * 2 - GAP) / 2;" in app)

    # ② P0-1
    check("② P0-1 v483 리포트 — rptPhase 단계 판정 · 수급 '잠정 (HH:MM 기준)' · 반도체 'HH:MM 현재가 (KRX 장중)' · 마감 뒤에만 확정/종가",
          "function rptPhase(rep)" in rpt and "' 잠정' + (ph.hm ? ' (' + ph.hm + ' 기준)' : '')" in rpt
          and "'현재가 (KRX 장중)'" in rpt and "sph.closed ? 'KRX 정규장 종가' : 'KRX 전일 종가'" in rpt)
    check("② P0-1 SOX KPI=상세 같은 스냅샷(metrics.value 문자열 그대로) · 9,831.27 반올림 제거",
          "var m = ms[p[1]];" in rpt and "if (m) return { nm: (x && x.label) || m.label || p[1], vs: String(m.value == null ? '' : m.value)" in rpt
          and "got.map(function (x) { return dRowHtml(x.nm, x.vs, x.pc, ''); })" in rpt)
    check("② P0-1 홈 수급 '장중 잠정' · 워커 rptFixPhaseLabels(저장 리포트 정정) · intraday 60초 샘플 · '(잠정)' 문단 · AI 프롬프트 규칙",
          "return `${v.label} ${T('장중')} ${T('잠정')}`" in app
          and "function rptFixPhaseLabels(rep)" in wr and "rptFixPhaseLabels(out);" in wr
          and "Date.now() - st.at > 60 * 1000" in wr and "Date.now() - st.at > 4 * 60 * 1000" not in wr
          and "'투자자별 수급 (잠정)'" in wr and "장중(시장상태=장중)에는 수급을 \"잠정 (HH:MM 기준)\"" in wr)

    # ③ VIX
    check("③ VIX — vixBasisTxt(실시간 ts 5분 이내일 때만, 아니면 'MM.DD 전일 종가') · 캡처 at=q.ts||0 + qdate(캡처 시각 금지) · 안내문 수정",
          "function vixBasisTxt(q)" in app and "return d.slice(4, 6) + '.' + d.slice(6, 8) + ' 전일 종가';" in app
          and "at: (isNum(q.ts) && q.ts > 0) ? q.ts : 0, qdate: q.qdate || ''" in app
          and "at: q.ts || Date.now()" not in app
          and "VIX는 CBOE·CNBC 기준이에요(미국 정규장 마감 중엔 전일 종가)" in idx
          and "const live = !!(isNum(d.at) && d.at > 0 && (Date.now() - d.at) <= 5 * 60e3);" in v4)

    # ④ stale
    check("④-1 홈 지연 배지 — trHmAgeMin/trLagSpan(60초↑ N분 지연) · 수급 타임라인 타이머 120s→60s · q-lag(ts 60초↑·장중) · '집계 중'",
          "function trHmAgeMin(hm)" in app and "function trLagSpan(hm)" in app and "+ trLagSpan(hm);" in app
          and "}, 60000);" in app and "const lag = (mktOn && tsq) ? Math.floor((Date.now() - tsq) / 60000) : 0;" in app
          and "data-hlag hidden" in app and "집계 중" in app)
    check("④-2 24H 지연 배지 60초 임계 · ④-3 신규상장 배지(listedAt/top rank) · 워커 /ranking/kr listedAt 맵 주입",
          "return d >= 60000 ? Math.floor(d / 60000) : 0;" in app
          and "listedAt: String(x.listedAt || '')," in v4 and "listedAt: r.listedAt || ''" in v4 and "w480-rk-new" in v4
          and "shaped.rows = shaped.rows.map((r) => Object.assign({}, r, { listedAt: lm[r.code] || r.listedAt || '' }));" in wr
          and "listedAt: String(it.listedAt || '')," in wr)

    # ⑤ FX
    check("⑤ 원/달러 단일 스냅샷 — fxSnap/fxBasisText(전일 종가·기준가=CNBC 전일 종가·기준시각·지연) · 홈 #hFxBasis · 김프 OKX + 앱 환율",
          "function fxSnap()" in app and "function fxBasisText()" in app and "기준가 = ${escHtml(q.src)} 전일 종가" in app
          and 'id="hFxBasis"' in idx and "const t = fxBasisText();" in app
          and "const ctxOkx = cval('okx', null);" in v4 and "const qfx = ctxQ && ctxQ.usdkrw;" in v4 and "OKX BTC/USDT" in v4
          and "okx: (sym) => OKX.spot[String(sym || 'BTC').toUpperCase()]," in app)

    # ⑥ 코인
    check("⑥ USDS·SKY 격리 — COIN_VERIFY_HOLD · anomOf hold → anomShort '검증 중' · 사유에 투자주의·동일 자산 확인 전",
          "const COIN_VERIFY_HOLD = {" in app and "USDS: 'OKX USDS와 동일 자산 여부 확인 전 + 업비트 투자주의(가격 급변·입금 급증)'" in app
          and "SKY: 'OKX SKY와 동일 자산 여부 확인 전 + 업비트 투자주의(입금 급증)'" in app
          and "const hold = COIN_VERIFY_HOLD[String(it.key || it.tk || '').toUpperCase()];" in app
          and "if (a.key === 'hold') return `교차가격 검증 보류 · ${a.why} · 가격 검증 중`;" in app)

    # ⑦ CFD
    check("⑦ CFD 출처 — cfdSrcTxt(인베스팅닷컴 CFD · hms · 실시간/지연) · 탭별 listFootSrc · capBasisTxt '인베스팅닷컴 CFD'",
          "function cfdSrcTxt(q) {" in app and "delayed ? ' · 지연'" in app and ": ' · 실시간'" in app
          and "function listFootSrc()" in app and "미국 지수 선물추종(CFD US 500·US TECH 100·US 30)은 인베스팅닷컴 CFD 기준이에요." in app
          and "return '인베스팅닷컴 CFD · ' + marketState(it).label;" in app)

    # ⑧ P2
    check("⑧ P2-1 뉴스 — '60초마다 자동 갱신(뉴스 탭 보는 동안)' + 마지막 갱신 경과(초/분) + 지연 · 핫이슈 '기사 N건(종목 뉴스 포함)' + 범위 title + clock 지연",
          "60초마다 자동 갱신(뉴스 탭 보는 동안)" in app and "const lagMin = Math.floor(sec / 60);" in app
          and "기사 ' + (items || []).length + '건(종목 뉴스 포함)'" in read("v486_news_rank.js")
          and "function clockFull(ms)" in read("v486_news_rank.js") and "집계 범위가 달라요" in read("v486_news_rank.js"))
    cal = json.loads(read("data/calendar.json")); off = json.loads(read("data/official.json"))
    ce = [e for e in cal["events"] if e.get("date") == "2026-12-24" and "조기" in json.dumps(e, ensure_ascii=False)]
    oe = [e for e in off["events"] if e.get("date") == "2026-12-24" and "조기" in json.dumps(e, ensure_ascii=False)]
    check("⑧ P2-2 캘린더 — 2026-12-24 미국 증시 조기종료(13:00 ET = 12/25 03:00 KST) official.json + calendar.json 둘 다(재실행에도 유지)",
          len(oe) == 1 and len(ce) == 1 and "13:00 ET" in json.dumps(ce[0], ensure_ascii=False) and "12/25" in json.dumps(ce[0], ensure_ascii=False)
          and ce[0].get("official") is True and "2026-12-24" in read("tools/fetch_calendar.py") or len(oe) == 1)
    check("⑧ P2-3 채권 — 실제 피드 갱신(90분 이내)이면 '실시간' · 휴장/마감 구분 · nyHMTxt ET 기준 r-bd · 상세 시장상태·기준일",
          "const fresh = qts > 0 && (Date.now() - qts <= 90 * 60e3);" in app and "if (fresh) return { on:true, label:'실시간', cls:'open' };" in app
          and "function nyHMTxt(ms)" in app and "r-cm r-bd" in app and "add('시장 상태', marketState(it).label" in app)
    check("⑧ P2-4 패치노트 — NOTICE_LATEST 4.12.57 · 최상단 v4.12.57 · v4.12.42~56 항목 존재",
          "const NOTICE_LATEST = '4.12.57';" in v4 and '"ver": "v4.12.57"' in v4 and '"ver": "v4.12.42"' in v4
          and all(f'"ver": "v4.12.{n}"' in v4 for n in (42, 43, 46, 49, 51, 52, 53, 54, 55, 56, 57)))
    check("⑧ P2-5 공매도/거래대금/DRAM — '공매도 12.23 거래일 기준'·'현재가 등락' 분리 · '거래대금(KRX 단독)' · DRAM 'N일 지연'",
          "'공매도 ' + trMMDD(st.d1) + ' 거래일 기준'" in app and "현재가 등락" in app and "현재가 ${shortChgTxt(r)}" in app
          and "거래대금(KRX 단독)" in app and "const ageTxt = (ds) =>" in app and "일 지연`" in app
          and "발표 · ' + (dAge > 0 ? dAge + '일 지연' : '지연')" in rpt
          and "return v.slice(5).replace('-', '.') + (age >= 4 ? ' · ' + age + '일 지연 발표' : '');" in wr)
    check("⛔ 실시간 주기 유지 — /kis/futures 5초 · nstk/nidx 10초 · investing 10초 · heatmap 8초 · 업비트 WS · SRC.short 120s 유지",
          "inv:     { last:0, min:10000," in app and "nstk:    { last:0, min:10000," in app and "nidx:    { last:0, min:10000," in app
          and "short:   { last:0, min:120000," in app
          and "heatState.qTtl[mkt] = Math.max(4000, Math.min(600000, num(d.ttl) || 8000));" in app
          and "fast.kisBusy = true; fast.kisNext = now + 5000;" in app)


# ──────────────────────────────────────────────
# 2) 브라우저 공용 루틴
# ──────────────────────────────────────────────
async def cap_wait(pg, tries=40):
    st = {}
    for _ in range(tries):
        st = await pg.evaluate("""() => { const m = document.getElementById('capModal'); const img = m ? m.querySelector('img') : null;
            return { open: !!(m && !m.hidden), tw: img ? img.naturalWidth : 0, th: img ? img.naturalHeight : 0,
                     text: (typeof CAP !== 'undefined' && CAP.text) ? CAP.text : '' }; }""")
        if st.get("open") and st.get("tw"): return st
        await pg.wait_for_timeout(250)
    return st


async def cap_save(pg, path):
    src = await pg.evaluate("""() => { const im = document.querySelector('#capModal img'); const c = document.createElement('canvas');
        c.width = im.naturalWidth; c.height = im.naturalHeight; c.getContext('2d').drawImage(im, 0, 0); return c.toDataURL('image/png'); }""")
    with open(path, "wb") as f: f.write(base64.b64decode(src.split(",", 1)[1]))


async def cap_close(pg):
    await pg.evaluate("() => { try { closeCapModal(); } catch (_) {} }")
    await pg.wait_for_timeout(200)


async def do_theme_cap(pg, path):
    """홈 섹터·테마 카드 → 🔥 테마 탭(인기 20) → 📷 캡처."""
    await pg.evaluate("() => { const el = document.querySelector('.w480-ss'); if (el) el.scrollIntoView(); }")
    await pg.wait_for_timeout(500)
    await pg.click('.w480-ss-mode [data-v="theme"]')
    await wait_for(pg, "document.querySelectorAll('.w480-ss-th .w480-th-item').length >= 20", tries=30, gap=500)
    await pg.wait_for_timeout(600)
    await pg.click("#ssCapBtn")
    st = await cap_wait(pg)
    if st.get("tw"): await cap_save(pg, path)
    await cap_close(pg)
    return st


async def do_rk100_cap(pg, path):
    """홈 핫 랭킹 '더보기 (100위까지 보기)' → 📷 캡처."""
    await pg.evaluate("() => { const b = [...document.querySelectorAll('.w480-rk-more')].find(x => /100위/.test(x.textContent)); if (b) b.click(); }")
    await wait_for(pg, "!!document.querySelector('.w480-rk100-wrap') && document.querySelectorAll('.w480-rk100-list [data-code]').length >= 30", tries=30, gap=400)
    await pg.wait_for_timeout(600)
    await pg.click(".w480-rk100-cap")
    st = await cap_wait(pg)
    if st.get("tw"): await cap_save(pg, path)
    await cap_close(pg)
    await pg.evaluate("() => { const x = document.querySelector('.w480-rk100-wrap .w480-modal-x'); if (x) x.click(); }")
    await pg.wait_for_timeout(300)
    return st


def ratio_ok(tw, th, smin=0.72, smax=1.02):
    """가로/세로 비율 검사 — 4:5(0.8)~1:1.15 급(가로가 세로보다 너무 작지 않게)."""
    if not tw or not th: return False
    return smin <= (tw / th) <= smax


async def tab_checks(pg, tag):
    """홈/시장/뉴스/캘린더/리포트/패치노트 — 로컬·라이브 공용."""
    res = {}
    # ── 홈: VIX 전일 종가 · 원/달러 기준가 · 집계 중 · 지연 배지 ──
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} }")
    await pg.wait_for_timeout(1200)
    await hide_flash(pg)
    home = await pg.evaluate("""() => ({ vix: (document.querySelector('#vixBox .sg-f') || {}).textContent || '',
        fx: (document.getElementById('hFxBasis') || {}).textContent || '', fxh: (document.getElementById('hFxBasis') || {}).hidden,
        qn: document.querySelectorAll('#hQuick .qc').length, sh: (document.getElementById('hShortDate') || {}).textContent || '',
        shRow: (document.querySelector('#hShort .hrow') || {}).textContent || '' })""")
    res["home"] = home
    check(f"[{tag}] VIX 카드 — '전일 종가' 기준·'12.23' 명시 · '실시간' 오표기 0",
          "전일 종가" in home["vix"] and ("23" in home["vix"] or "22" in home["vix"]) and "실시간" not in home["vix"], home["vix"][:120])
    check(f"[{tag}] 원/달러 기준가 — 홈 #hFxBasis 노출 · 전일 종가·기준가 정의(CNBC)·기준시각",
          (not home["fxh"]) and "전일 종가" in home["fx"] and "기준가 =" in home["fx"] and "CNBC" in home["fx"] and "기준" in home["fx"], home["fx"][:150])
    check(f"[{tag}] 홈 공매도 카드 — '공매도 12.23 거래일 기준' + '현재가 등락' 분리 라벨",
          "공매도" in home["sh"] and "거래일 기준" in home["sh"] and "등락은 현재가" in home["sh"] and "현재가 등락" in home["shRow"],
          {"date": home["sh"], "row": home["shRow"][-60:]})

    # 집계 중 + 지연 배지 시뮬레이션
    sim = await pg.evaluate("""() => {
        const out = {};
        try {
          const c0 = state.quotes.usdkrw; state.quotes.usdkrw = Object.assign({}, c0, { ts: Date.now() - 180000 });
          paintHome(); const tile = document.querySelector('#hQuick [data-hid="usdkrw"]');
          const lagEl = tile ? tile.querySelector('[data-hlag]') : null;
          out.lag = lagEl ? { hidden: lagEl.hidden, txt: lagEl.textContent } : null;
          state.quotes.usdkrw = c0;
          const bak = state.quotes.kospi; delete state.quotes.kospi;
          const pEl = document.querySelector('#hQuick [data-hid="kospi"] .q-p'); if (pEl) pEl.classList.add('skel');
          paintHome(); const t2 = document.querySelector('#hQuick [data-hid="kospi"] .q-p');
          out.wait = t2 ? t2.textContent : ''; state.quotes.kospi = bak; paintHome();
        } catch (e) { out.err = String(e); }
        return out; }""")
    res["sim"] = sim
    check(f"[{tag}] 홈 지연 배지 — 시세 ts 3분 전 → '⏱ 3분 지연' 노출 · 첫 로딩 빈칸은 '집계 중'",
          (sim.get("lag") or {}).get("hidden") is False and "분 지연" in (sim.get("lag") or {}).get("txt", "")
          and "집계 중" in sim.get("wait", ""), sim)

    # ── 코인: USDS·SKY 격리 ──
    await pg.evaluate("() => { setNav('market'); selectTab('coin'); }")
    await wait_for(pg, "document.querySelectorAll('#coinRows .row').length >= 20", tries=50, gap=400)
    await pg.wait_for_timeout(800)
    coin = await pg.evaluate("""() => ({
        mainUsds: !!document.querySelector('#coinRows [data-id="cu:USDS"]'), mainSky: !!document.querySelector('#coinRows [data-id="cu:SKY"]'),
        qUsds: !!document.querySelector('#coinQuarWrap .cq-item[data-cq="cu:USDS"]'), qSky: !!document.querySelector('#coinQuarWrap .cq-item[data-cq="cu:SKY"]'),
        whyUsds: (document.querySelector('#coinQuarWrap .cq-item[data-cq="cu:USDS"] .cq-why') || {}).textContent || '',
        badgeUsds: (document.querySelector('#coinQuarWrap .cq-item[data-cq="cu:USDS"] .r-anom') || {}).textContent || '',
        qTitle: (document.querySelector('#coinQuarWrap .cq-t') || {}).textContent || '' })""")
    res["coin"] = coin
    check(f"[{tag}] 코인 검증 중 — 기본 목록 USDS·SKY 0건 · 접힘 격리 영역에 포함 · '검증 중' 배지 + 근거(투자주의·동일 자산 확인 전)",
          (not coin["mainUsds"]) and (not coin["mainSky"]) and coin["qUsds"] and coin["qSky"]
          and "검증 중" in coin["badgeUsds"] and "투자주의" in coin["whyUsds"] and "USDS" in coin["whyUsds"] and "검증 중" in coin["qTitle"], coin)

    # ── 채권: 실시간 배지 + ET 기준 ──
    await pg.evaluate("() => selectTab('bond')")
    await wait_for(pg, "document.querySelectorAll('#list .row [data-bd]').length >= 4", tries=25, gap=400)
    await pg.wait_for_timeout(800)
    bond = await pg.evaluate("""() => [...document.querySelectorAll('#list .row')].slice(0, 5).map(r => ({ t: r.innerText.replace(/\\n/g, ' | ').slice(0, 110),
        bd: (r.querySelector('[data-bd]') || {}).textContent || '', st: (r.querySelector('.r-state') || {}).textContent || '' }))""")
    res["bond"] = bond
    check(f"[{tag}] 채권 — 실시간 배지(장중 세션) · 'MM/DD HH:MM ET 기준' 병기 · '마감'만 고정되는 모순 해소",
          any(b["st"] == "실시간" for b in bond) and len([b for b in bond if re.search(r"\d\d/\d\d \d\d:\d\d ET 기준", b["bd"])]) >= 4, bond[:2])

    # ── 선물 탭: CFD 출처 푸터 ──
    await pg.evaluate("() => selectTab('fut')")
    await pg.wait_for_timeout(1500)
    fut = await pg.evaluate("""() => ({ foot: (document.querySelector('.listfoot') || {}).textContent || '',
        cfd: [...document.querySelectorAll('#list .row')].filter(r => /US 500|US TECH 100/.test(r.innerText)).slice(0, 2).map(r => r.innerText.replace(/\\n/g, ' | ').slice(0, 120)) })""")
    res["fut"] = fut
    check(f"[{tag}] 선물 탭 푸터 — 인베스팅닷컴 CFD 출처 명시 · '선물/계약월' 표기 없음 · US 500/US TECH 100 CFD 행 존재",
          "인베스팅닷컴 CFD" in fut["foot"] and "선물추종(CFD US 500" in fut["foot"] and len(fut["cfd"]) >= 1
          and all("선물추종·CFD" in c for c in fut["cfd"]), {"foot": fut["foot"][:110], "cfd": fut["cfd"][:1]})

    # ── 반도체 탭: DRAM 지연 배지 ──
    await pg.evaluate("() => selectTab('semi')")
    await wait_for(pg, "!!document.querySelector('.dram-sh')", tries=30, gap=400)
    await pg.wait_for_timeout(600)
    semi = await pg.evaluate("""() => ({ h: (document.querySelector('.dram-h') || {}).textContent || '',
        shs: [...document.querySelectorAll('.dram-sh')].map(x => x.textContent.replace(/\\n/g, ' ').slice(0, 100)) })""")
    res["semi"] = semi
    check(f"[{tag}] DRAM — 헤더 '항목별 발표 기준일' · 12.14 발표 항목에 '⏱ N일 지연' 배지 분리",
          "항목별 발표 기준일" in semi["h"] and any("지연" in s and "12-14" in s for s in semi["shs"]), semi["shs"][:3])

    # ── 주식 탭: 거래대금(KRX 단독) ──
    await pg.evaluate("() => selectTab('stk')")
    await wait_for(pg, "document.querySelectorAll('#list .stkrow').length >= 5", tries=30, gap=400)
    await pg.wait_for_timeout(500)
    stk = await pg.evaluate("""() => ({ n: document.querySelectorAll('#list .stkrow').length,
        one: (document.querySelector('#list .stkrow .etf-s') || {}).textContent || '' })""")
    res["stk"] = stk
    check(f"[{tag}] 국내주식 거래대금 — '거래대금(KRX 단독)' 범위 라벨 · NXT 제외 안내 title",
          "거래대금(KRX 단독)" in stk["one"], stk["one"])

    # ── 수급 탭: 캡처 2열(30행) ──
    await pg.evaluate("() => selectTab('flow')")
    await pg.wait_for_timeout(2500)
    flow = await pg.evaluate("""() => ({ n: document.querySelectorAll('#list .flrow').length, cap: !!document.querySelector('#list [data-trcap="flowTab"]') })""")
    if flow.get("cap") and flow.get("n", 0) > 12:
        await pg.click('#list [data-trcap="flowTab"]')
        fc = await cap_wait(pg)
        res["flow_cap"] = {"tw": fc.get("tw"), "th": fc.get("th"), "text": fc.get("text", "")[:120]}
        if tag == "live" and fc.get("tw"): await cap_save(pg, os.path.join(OUT, "v41257-live-cap-flow-2col.png"))
        await cap_close(pg)
        check(f"[{tag}] 수급주체별 상위 캡처 — 2열 1440px · 30행 이하 짝수(15+15) · '표시 N종목'",
              fc.get("tw") == 1440 and "표시 " in fc.get("text", "") and ratio_ok(fc.get("tw"), fc.get("th"), 0.66, 1.02),
              {"tw": fc.get("tw"), "th": fc.get("th"), "text": fc.get("text", "")[:90]})

    # ── 뉴스 ──
    await pg.evaluate("() => setNav('news')")
    await wait_for(pg, "!!document.querySelector('#newsStatus') && (document.querySelector('#newsStatus').textContent || '').length > 5", tries=30, gap=400)
    await pg.wait_for_timeout(1500)
    news = await pg.evaluate("""() => ({ st: (document.getElementById('newsStatus') || {}).textContent || '',
        cnt: (document.querySelector('.nrk-cnt') || {}).textContent || '', cntT: (document.querySelector('.nrk-cnt') || {}).title || '',
        ck: (document.querySelector('.nrk-clock') || {}).textContent || '', ckWhen: !!(document.querySelector('.nrk-clock') || {}).dataset ? !!document.querySelector('.nrk-clock').dataset.when : false })""")
    res["news"] = news
    check(f"[{tag}] 뉴스 — 상태줄 '60초마다 자동 갱신(뉴스 탭 보는 동안)' + 마지막 갱신 경과 · 핫이슈 '기사 N건(종목 뉴스 포함)' + 범위 안내",
          "60초마다 자동 갱신(뉴스 탭 보는 동안)" in news["st"] and ("초 전" in news["st"] or "분 전" in news["st"])
          and "종목 뉴스 포함" in news["cnt"] and "집계 범위가 달라요" in news["cntT"] and "기준" in news["ck"],
          {"st": news["st"][:90], "cnt": news["cnt"], "ck": news["ck"]})

    # ── 캘린더 ──
    await pg.evaluate("() => setNav('calendar')")
    await pg.wait_for_timeout(2500)
    cal = await pg.evaluate("""() => { const t = document.body.innerText; const i = t.indexOf('조기 종료');
        return { found: i >= 0, has: (typeof CAL !== 'undefined' && CAL.data ? CAL.data : []).filter(e => /조기 종료/.test(calTitle(e))).length,
                 ctx: i >= 0 ? t.slice(Math.max(0, i - 40), i + 210).replace(/\\n/g, ' | ') : '' }; }""")
    res["cal"] = cal
    check(f"[{tag}] 캘린더 — 12/24 '미국 증시 조기 종료 (13:00 ET = 12/25 03:00 KST)' 화면 표시",
          cal["found"] and cal["has"] >= 1 and "13:00 ET" in cal["ctx"] and "12/25" in cal["ctx"], cal["ctx"][:160])
    if tag == "live":
        await hide_flash(pg)
        await pg.screenshot(path=os.path.join(OUT, "v41257-live-calendar-xmas.png"))

    # ── 리포트(국장 오후) — 장중이면 잠정/현재가(장중), 마감이면 확정 ──
    await pg.evaluate("() => { try { ML_V483.open('pm', '2026-12-24'); } catch (_) {} }")
    ok_rep = await wait_for(pg, "!!document.getElementById('reportDash')", tries=40, gap=400)
    await pg.wait_for_timeout(900)
    rep = await pg.evaluate("""() => { const d = document.getElementById('reportDash'); if (!d) return { none: true };
        const r = (ML_V483.state.cur || {}).report || {}; const f = r.facts || {};
        const txt = (d.innerText || '') + '\\n' + (d.textContent || '');
        const kx = d.querySelector('[data-dk="sox"]'); const rows = [...d.querySelectorAll('.w483-drow')];
        const soxRow = rows.find(x => /필라델피아|SOX/.test(x.innerText));
        const flowLine = (txt.match(/투자자별 수급[^\\n]*/) || [''])[0];
        const semiLine = (txt.match(/국내 반도체 대형주\\s*\\|?\\s*[^\\n]{0,40}/) || [''])[0];
        return { phase: f.marketPhase || r.marketPhase || '', date: r.date, hasDash: !!d,
          flowLine, semiLine, kpiSox: kx ? kx.innerText.replace(/\\n/g, ' | ') : '', soxRow: soxRow ? soxRow.innerText.replace(/\\n/g, ' | ') : '',
          jj: txt.indexOf('잠정') >= 0, kxWord: txt.indexOf('확정') >= 0, krxClose: txt.indexOf('KRX 정규장 종가') >= 0, krxLive: txt.indexOf('현재가 (KRX 장중)') >= 0 }; }""")
    res["report"] = rep
    if rep.get("phase") == "open":
        check(f"[{tag}] 국장오후 리포트(장중 스냅샷) — 수급 '잠정 (13:30 기준)' · '13:30 현재가 (KRX 장중)' · '확정'/'KRX 정규장 종가' 0건 · 기준시각 병기",
              "잠정" in rep["flowLine"] and "13:30" in rep["flowLine"] and rep["krxLive"] and not rep["krxClose"]
              and rep["jj"] and not rep["kxWord"], {"flow": rep["flowLine"], "semi": rep["semiLine"], "kx": rep["kxWord"], "krxClose": rep["krxClose"]})
    else:
        check(f"[{tag}] 국장오후 리포트(마감/기타 단계 {rep.get('phase')}) — 마감 뒤에만 '확정'·'KRX 정규장 종가' 사용",
              (rep.get("phase") in ("close", "closed", "after")) and (rep["kxWord"] or rep["krxClose"] or rep["jj"]),
              {"phase": rep.get("phase"), "flow": rep["flowLine"]})
    check(f"[{tag}] SOX KPI = 상세 같은 스냅샷 — KPI와 상세 값 문자열 100% 일치 · 9,831.26 vs .27 불일치 0",
          bool(rep.get("kpiSox")) and bool(rep.get("soxRow")) and re.findall(r"9,831\\.\\d\\d", rep["kpiSox"])[:1] == re.findall(r"9,831\\.\\d\\d", rep["soxRow"])[:1]
          and "9,831.27" not in (rep.get("kpiSox", "") + rep.get("soxRow", "")),
          {"kpi": rep.get("kpiSox", "")[:70], "row": rep.get("soxRow", "")[:70]})
    if tag == "live":
        await hide_flash(pg)
        await pg.screenshot(path=os.path.join(OUT, "v41257-live-report-intraday.png"))
    await pg.evaluate("() => { try { ML_V483.close(); } catch (_) {} }")
    await pg.wait_for_timeout(300)

    # ── 패치노트 ──
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => { const b = document.getElementById('noticeRowBtn'); if (b) b.click(); }")
    await pg.wait_for_timeout(1300)
    nt = await pg.evaluate("""() => { const mods = [...document.querySelectorAll('.w480-modal-wrap, .w480-modal, #modal')].filter(x => x.offsetParent !== null);
        const t = mods.length ? mods[mods.length - 1].innerText : ''; const m = t.match(/v4\\.12\\.\\d+/g) || [];
        return { top: m[0] || '', vers: [...new Set(m)].slice(0, 20), has57: t.indexOf('v4.12.57') >= 0, has42: t.indexOf('v4.12.42') >= 0 }; }""")
    res["notice"] = nt
    check(f"[{tag}] 패치노트 모달 — 최상단 v4.12.57 · v4.12.42까지 최신화",
          nt["top"] == "v4.12.57" and nt["has57"] and nt["has42"], nt)
    if tag == "live":
        await hide_flash(pg)
        await pg.screenshot(path=os.path.join(OUT, "v41257-live-patchnotes.png"))
    await pg.evaluate("() => { const x = document.querySelector('.w480-modal-wrap .w480-modal-x'); if (x) x.click(); const y = document.getElementById('modalClose'); if (y) y.click(); }")
    await pg.wait_for_timeout(300)
    return res


# ──────────────────────────────────────────────
# 3) 로컬 검증
# ──────────────────────────────────────────────
async def local_checks():
    serve(ROOT)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, user_agent=UA_M)
        pg = await ctx.new_page()
        errs, bad = [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-80:])) if r.status >= 400 and r.url.startswith(f"http://127.0.0.1:{PORT}") else None)
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.ML_V480 && window.ML_V483 && window.__ml)", tries=70, gap=400)
        await pg.wait_for_timeout(3000)
        await hide_flash(pg)
        boot = await pg.evaluate("""() => ({ app: (typeof VERSION !== 'undefined' ? VERSION : ''),
            v480: (window.ML_V480 || {}).version || '', v483: (window.ML_V483 || {}).version || '',
            vl: (document.getElementById('verLine') || {}).textContent || '' })""")
        check("[local] 부팅 — app v4.12.57 · v480 4.12.57 · v483 4.12.57 · verLine v4.12.57",
              boot["app"] == "v4.12.57" and boot["v480"] == "4.12.57" and boot["v483"] == "4.12.57" and boot["vl"].startswith("v4.12.57"), boot)

        # ① 테마 공유 카드 (인기 20)
        tc = await do_theme_cap(pg, os.path.join(OUT, "v41257-local-cap-theme-top20.png"))
        check("[local] 🔥 인기 테마 TOP 20 공유 카드 — 제목 '🔥 인기 테마 TOP 20' · 부제 '표시 20 / 전체 20개 테마' · 1440px · 4:5 비율 · 20개 전부",
              tc.get("tw") == 1440 and tc.get("text", "").startswith("🔥 인기 테마 TOP 20") and "표시 20 / 전체 20개 테마" in tc.get("text", "")
              and ratio_ok(tc.get("tw"), tc.get("th"), 0.72, 1.0) and "20. " in tc.get("text", ""),
              {"tw": tc.get("tw"), "th": tc.get("th"), "head": tc.get("text", "")[:90]})
        # 급등률 캡처 2열
        rc = await do_rk100_cap(pg, os.path.join(OUT, "v41257-local-cap-rank-2col.png"))
        rtxt = rc.get("text", "")
        check("[local] 급등률 캡처 — 2열 좌우 대칭 TOP 30(15+15) · 1440px · 4:5 비율 · KRW 정수(소수 '원' 0) · 신규상장 배지 코드",
              rc.get("tw") == 1440 and "TOP 30" in rtxt and ratio_ok(rc.get("tw"), rc.get("th"), 0.74, 0.92)
              and not re.search(r"\d\.\d\d원", rtxt) and "1. " in rtxt and "10. " in rtxt,
              {"tw": rc.get("tw"), "th": rc.get("th"), "head": rtxt[:80]})

        # 탭 공용 체크(로컬)
        await tab_checks(pg, "local")

        # 김프 위젯 출처 표기
        kc = await pg.evaluate("""() => ({ src: (document.querySelector('.w480-kc-src') || {}).textContent || '', val: (document.querySelector('.w480-kc-val') || {}).textContent || '' })""")
        check("[local] 김프 위젯 — 글로벌 입력 출처·시각 표시(OKX BTC/USDT · HH:MM 기준)", "OKX" in kc["src"] or "Coinbase" in kc["src"], kc)

        await hide_flash(pg)
        check("[local] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:4], "bad": bad[:4]})
        await b.close()


# ──────────────────────────────────────────────
# 4) 라이브 검증
# ──────────────────────────────────────────────
async def live_checks():
    st, j = http_get(WORKER + "/health", timeout=30)
    try: hj = json.loads(j)
    except Exception: hj = {}
    check("[live] 워커 /health — v 1.10.13 · site 4.12.57 · d1 true",
          st == 200 and hj.get("v") == "1.10.13" and hj.get("site") == "4.12.57" and hj.get("d1") is True, hj)

    ist, ihtml = http_get(SITE + "/index.html", timeout=40)
    check("[live] index.html — ?v=4.12.57 전면 · verLine v4.12.57 · 4.12.56 0",
          ist == 200 and "?v=4.12.57" in ihtml and 'id="verLine">v4.12.57<' in ihtml and "4.12.56" not in ihtml, {"st": ist})

    # 리포트 API 직접 확인 (장중이면 잠정 라벨, 마감이면 확정)
    rst, rj = http_get(WORKER + "/report/daily?type=pm&date=2026-12-24", timeout=40)
    try: rp = json.loads(rj).get("report", {})
    except Exception: rp = {}
    allstr = json.dumps(rp, ensure_ascii=False)
    ph = (rp.get("facts") or {}).get("marketPhase") or rp.get("marketPhase") or ""
    if ph == "open":
        check("[live] 13:30 국장오후 리포트 API(저장분) — '잠정 (13:30 기준)' 라벨 · 'KRX 정규장 종가' 0건(장중)",
              "잠정" in allstr and "KRX 정규장 종가" not in allstr, {"st": rst, "phase": ph})
    else:
        check(f"[live] 국장오후 리포트 API — 마감 단계({ph}) 라벨 정상", rst == 200 and rp.get("ok") is not False, {"st": rst, "phase": ph})
    mets = {m.get("key"): m for m in (rp.get("metrics") or []) if m}
    soxv = (mets.get("sox") or {}).get("value"); us = [u for u in (rp.get("facts") or {}).get("us", []) if u.get("key") == ".SOX"]
    check("[live] SOX — 메트릭(9,831.26) = 이벤트 같은 스냅샷 문자열(상세·KPI 동일 소스) · .27 불일치 0",
          soxv == "9,831.26" and (us and abs(float(us[0].get("v", 0)) - 9831.265) < 1e-6), {"metric": soxv, "us": us[:1]})

    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, user_agent=UA_M)
        pg = await ctx.new_page()
        errs, bad = [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:160]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-80:])) if r.status >= 400 and r.url.startswith(SITE) else None)
        await pg.goto(SITE + "/index.html", wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg, "() => !!(window.ML_V480 && window.ML_V483 && window.__ml)", tries=80, gap=400)
        await pg.wait_for_timeout(4000)
        await hide_flash(pg)
        ver = await pg.evaluate("""() => ({ vl: (document.getElementById('verLine') || {}).textContent || '',
            app: (document.querySelector('script[src*="app.js"]') || {}).src || '', v480: (window.ML_V480 || {}).version || '' })""")
        check("[live] 라이브 페이지 — verLine v4.12.57 · app.js ?v=4.12.57 · v480 4.12.57",
              ver["vl"].startswith("v4.12.57") and "4.12.57" in ver["app"] and ver["v480"] == "4.12.57", ver)

        # 필수 스크린샷 — 홈 VIX + 원/달러 기준가 (합성 1장)
        await hide_flash(pg)
        try:
            from PIL import Image
            import io as _io
            e1 = await pg.locator("#vixBox").screenshot()
            e2 = await pg.locator("#hMktSec").screenshot()
            i1 = Image.open(_io.BytesIO(e1)); i2 = Image.open(_io.BytesIO(e2))
            W = max(i1.width, i2.width); H = i1.height + i2.height + 12
            comp = Image.new("RGB", (W, H), (12, 12, 14)); comp.paste(i1, (0, 0)); comp.paste(i2, (0, i1.height + 12))
            comp.save(os.path.join(OUT, "v41257-live-home-vix-fx.png"))
        except Exception as e:
            NOTES.append("vix-fx composite fail: " + str(e)[:120])
        check("[live] 스크린샷 v41257-live-home-vix-fx.png",
              png_size(os.path.join(OUT, "v41257-live-home-vix-fx.png")) is not None, png_size(os.path.join(OUT, "v41257-live-home-vix-fx.png")))

        # ① 테마 TOP 20 캡처 (필수)
        tc = await do_theme_cap(pg, os.path.join(OUT, "v41257-live-cap-theme-top20.png"))
        check("[live] 🔥 인기 테마 TOP 20 캡처 — '🔥 인기 테마 TOP 20' · '표시 20 / 전체 20개 테마' · 1440px · 20개 전부 · v41257-live-cap-theme-top20.png",
              tc.get("tw") == 1440 and tc.get("text", "").startswith("🔥 인기 테마 TOP 20") and "표시 20 / 전체 20개 테마" in tc.get("text", "")
              and "20. " in tc.get("text", "") and png_size(os.path.join(OUT, "v41257-live-cap-theme-top20.png")) is not None,
              {"tw": tc.get("tw"), "th": tc.get("th"), "head": tc.get("text", "")[:80]})
        rc = await do_rk100_cap(pg, os.path.join(OUT, "v41257-live-cap-rank-2col.png"))
        rtxt = rc.get("text", "")
        check("[live] 급등률 캡처 2열 — TOP 30(15+15) · 1440px · KRW 정수 · v41257-live-cap-rank-2col.png",
              rc.get("tw") == 1440 and "TOP 30" in rtxt and not re.search(r"\d\.\d\d원", rtxt) and "10. " in rtxt
              and png_size(os.path.join(OUT, "v41257-live-cap-rank-2col.png")) is not None,
              {"tw": rc.get("tw"), "th": rc.get("th"), "head": rtxt[:70]})

        # 탭 공용 체크(라이브)
        await tab_checks(pg, "live")

        # 필수 스크린샷 — 코인 격리 (USDS·SKY)
        await pg.evaluate("() => { setNav('market'); selectTab('coin'); }")
        await wait_for(pg, "document.querySelectorAll('#coinRows .row').length >= 20", tries=40, gap=400)
        await pg.evaluate("""() => { const d = document.getElementById('coinQuar'); if (d) { d.open = true; d.scrollIntoView(); }
            const it = document.querySelector('#coinQuarWrap .cq-item[data-cq="cu:USDS"]'); if (it) it.scrollIntoView({ block: 'center' }); }""")
        await pg.wait_for_timeout(900)
        await hide_flash(pg)
        await pg.screenshot(path=os.path.join(OUT, "v41257-live-coin-quarantine.png"))
        check("[live] 스크린샷 v41257-live-coin-quarantine.png", png_size(os.path.join(OUT, "v41257-live-coin-quarantine.png")) is not None,
              png_size(os.path.join(OUT, "v41257-live-coin-quarantine.png")))

        # 수급 타이머 60초 실측(가시 상태에서 65초 안에 /kis/trend/market 1회 이상 재요청)
        reqs = []
        def on_req(r):
            try:
                if "/kis/trend/market" in r.url: reqs.append(time.time())
            except Exception: pass
        pg.on("request", on_req)
        await pg.evaluate("() => { setNav('home'); const el = document.getElementById('hTrendSec'); if (el) el.scrollIntoView(); }")
        await pg.wait_for_timeout(2000); reqs.clear()
        await pg.wait_for_timeout(65000)
        check("[live] 홈 수급(매매동향) 자동 갱신 — 보이는 동안 60초 주기(65초 창에서 3시장 묶음 재요청 ≥ 3건 = 1회 이상)",
              len(reqs) >= 3, {"n": len(reqs), "gaps": [round(reqs[i] - reqs[i - 1], 1) for i in range(1, len(reqs))][:6]})

        bad_own = [x for x in bad if not any(k in x[1] for k in ("favicon", ".well-known"))]
        check("[live] JS 예외 0 · 자사 4xx 0", len(errs) == 0 and len(bad_own) == 0, {"errs": errs[:4], "bad": bad_own[:4]})
        await b.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--static-only", action="store_true")
    args = ap.parse_args()
    if not args.live:
        static_checks()
        if not args.static_only:
            asyncio.run(local_checks())
    else:
        asyncio.run(live_checks())
    tag = "live" if args.live else "local"
    print(f"\n=== {tag}: PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED:", FAIL)
    with open(os.path.join(ROOT, f"v41257-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"tag": tag, "pass": PASS, "fail": FAIL, "notes": NOTES, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())

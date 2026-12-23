#!/usr/bin/env python3
"""v4.12.53 검수 — 📰 리포트 8종+긴급 공유문구 전면 개선(워커 v1.10.10) + 🥊 스트레스 풀기 10종 + 🔮 오늘의 투자 띠별 운세(2줄 └ 카톡 · 로또 연동 · /fortune/ 랜딩)
 1) 정적: 버전 범프(4.12.53 · 워커 v1.10.10 site 4.12.53) · 패치 마커 · 감사 반영 · 2줄 └ 텍스트 규격 · LIFO/딥링크/로또 리스너 · 랜딩/사이트맵 13 URL · '대니' 0
 2) 로컬 브라우저(390×844):
    - 개미놀이터 허브 4장(명언·로또·🥊 스트레스 풀기·🔮 오늘의 투자 띠별 운세) 2열 · 스크린샷
    - 스트레스 풀기 10종 허브 → g1 파란봉 타격·점수 상승 → LIFO(게임→허브→닫기) · 공유 카드 LIFO
    - 운세 열기(12띠) → getDailyText() 2줄 └ 포맷 → 상세 시트 LIFO → 🍀 행운 숫자로 로또 뽑기(고정수 전달)
    - ?nav=fortune / #fortune 딥링크 · 공유문구 이중 괄호 제거 · JS 예외 0 · 4xx 0
 3) 라이브: /health v1.10.10 · report/daily usclose 2026-12-23 shareText 정제/재생성 · 라이브 허브/스트레스/운세/로또 · /fortune/ 200 · sitemap 13 URL · /paper-trade/ 교차|격리
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41253.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41253.py --live
"""
import argparse, asyncio, functools, http.server, json, os, re, socketserver, threading, time, urllib.request, urllib.error
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8995
SITE = "https://marketlive.kr"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL, NOTES = [], [], []
T0 = time.time()
LANDING_SLUGS = ["lotto", "kimp", "liquidation", "night-futures", "paper-trade", "heatmap", "fortune"]
SEARCH_LINE = '🔍 구글·다음에서 "마켓라이브" 검색'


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


def png_size(path):
    try:
        with open(path, "rb") as f:
            b = f.read(24)
            if b[:8] != b"\x89PNG\r\n\x1a\n": return None
            return (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"))
    except Exception: return None


def http_get(url, timeout=40):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41253", "cache-control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def http_json(url, timeout=60):
    st, txt = http_get(url, timeout=timeout)
    try: return st, json.loads(txt)
    except Exception: return st, {}


async def hide_flash(pg):
    try:
        await pg.evaluate("() => { const t = document.getElementById('mlHotToast'); if (t) { t.classList.remove('on'); t.style.display = 'none'; } }")
    except Exception: pass


async def wait_for(pg, expr, tries=40, gap=300):
    for _ in range(tries):
        try: v = await pg.evaluate(expr)
        except Exception: v = None
        if v: return v
        await pg.wait_for_timeout(gap)
    return None


def daily_text_issues(txt, ymd=None):
    """getDailyText() 2줄 └ 규격 — 문제 목록(빈 목록이면 통과)"""
    bad = []
    lines = txt.split("\n")
    if not lines or lines[0] != "🔮 오늘의 투자 띠별 운세": bad.append("header1")
    if len(lines) < 2 or not re.match(r"^\d{4}\.\d{2}\.\d{2} \([일월화수목금토]\) · .+ · ★ \d+(\.\d+)?$", lines[1]): bad.append("header2:" + (lines[1] if len(lines) > 1 else ""))
    if ymd:
        want = ymd.replace("-", ".") + " ("
        if len(lines) > 1 and want not in lines[1]: bad.append("date")
    if len(lines) < 3 or lines[2] != "": bad.append("blank-after-header")
    i = 3
    pairs = 0
    while i + 1 < len(lines) and lines[i].strip() != "":
        l1, l2 = lines[i], lines[i + 1]
        m = re.match(r"^(?:([🥇🥈🥉]) )?(\S+) (\S+) · (\d+)점$", l1)
        if not m: bad.append("zline:" + l1[:40])
        else:
            rankmedal = m.group(1) or ""
            if pairs < 3 and rankmedal != ["🥇", "🥈", "🥉"][pairs]: bad.append("medal" + str(pairs + 1))
            if pairs >= 3 and rankmedal: bad.append("medal4+")
        if not l2.startswith("└ ") or len(l2.strip()) <= 2: bad.append("subline:" + l2[:30])
        pairs += 1
        i += 2
    if pairs != 12: bad.append("pairs=" + str(pairs))
    if "▫️" in txt: bad.append("▫️")
    rest = lines[i:]
    if len(rest) < 8: bad.append("rest-len:" + str(len(rest)))
    else:
        if not (rest[0] == "" and rest[1].startswith("👶 오늘 1위 한마디 (") and rest[1].endswith(")")): bad.append("top1:" + rest[1][:40])
        if not rest[2].startswith("└ "): bad.append("top1-sub")
        if rest[3] != "⚠️ 오늘의 주의": bad.append("caution-hd:" + rest[3][:30])
        if not rest[4].startswith("└ "): bad.append("caution-sub")
        if rest[5] != "": bad.append("blank-footer")
        if rest[6] != "※ 재미용 · 투자 판단은 본인 몫": bad.append("footer1:" + rest[6][:30])
        if rest[7] != "👉 marketlive.kr/fortune/": bad.append("footer2:" + rest[7][:30])
    if "대니" in txt or "Danny" in txt or "danny" in txt.lower(): bad.append("nick")
    if len(lines) > 60: bad.append("too-long:" + str(len(lines)))
    return bad


def share_text_issues(st):
    bad = []
    if not st: return ["empty"]
    if len(st) > 2000: bad.append("len=" + str(len(st)))
    if "…" in st: bad.append("ellipsis")
    if re.search(r"\([^()\n]*\([^()\n]*\)[^()\n]*\)", st): bad.append("double-parens")
    if st.count("▸ 시간외 시장") > 0: bad.append("time-out-repeat=" + str(st.count("▸ 시간외 시장")))
    if SEARCH_LINE not in st: bad.append("no-search-line")
    if "대니" in st: bad.append("nick")
    if "https://marketlive.kr" not in st: bad.append("no-link")
    # 파편 불릿 — 기호만 있거나 2글자 이하인 불릿
    frag = [l for l in st.split("\n") if re.match(r"^[·•\-▸]\s*\S{0,1}$", l.strip())]
    if frag: bad.append("frag-bullets=" + str(len(frag)))
    # 방향 오류 — 같은 줄에서 상승 표시(+) + 하락 단어 / 하락 표시(−) + 상승 단어
    for l in st.split("\n"):
        if re.search(r"\(\+\d", l) and re.search(r"하락|약세|급락", l): bad.append("dir+:" + l[:40])
        if re.search(r"\(-\d", l) and re.search(r"상승|강세|급등", l): bad.append("dir-:" + l[:40])
    # 중복 줄 — 같은 '· ' 내용이 3번 이상 반복
    bullets = [l.strip() for l in st.split("\n") if l.strip().startswith("· ")]
    for b in set(bullets):
        if bullets.count(b) >= 3: bad.append("dup:" + b[:30])
    return bad


# ──────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────
def static_checks():
    idx = read("index.html")
    check("index.html ?v=4.12.53 전면 반영 · ?v=4.12.52 잔존 0",
          "?v=4.12.52" not in idx and idx.count("?v=4.12.53") >= 32, idx.count("?v=4.12.53"))
    check("index.html 스크립트 — ml_stress_game·ml_fortune ?v=4.12.53 defer · app.js ?v=4.12.53",
          'src="ml_stress_game.js?v=4.12.53" defer' in idx and 'src="ml_fortune.js?v=4.12.53" defer' in idx
          and 'src="app.js?v=4.12.53"' in idx and 'src="ml_paper_trade.js?v=4.12.53"' in idx)
    check("하단 버전 표기 — verLine v4.12.53 (P2-1 · 구버전 v4.5.4 잔존 0)",
          '<p class="fine dim" id="verLine">v4.12.53</p>' in idx and "v4.5.4" not in idx)
    check("en/ja/zh · manifest · SEO 랜딩 7장 ?v=4.12.53 · 4.12.52 잔존 0",
          all("?v=4.12.53" in read(p) and "?v=4.12.52" not in read(p) for p in ("en/index.html", "ja/index.html", "zh/index.html"))
          and "?v=4.12.53" in read("manifest.json") and "?v=4.12.53" in read("manifest.webmanifest")
          and all("?v=4.12.53" in read(f"{s}/index.html") and "?v=4.12.52" not in read(f"{s}/index.html") for s in LANDING_SLUGS))
    sw = read("sw.js")
    check("sw.js ml-v4.12.53 · SHELL app/ml_stress_game/ml_fortune ?v=4.12.53 · ./fortune/ · LANDING_RE fortune",
          "const VERSION = 'ml-v4.12.53';" in sw and "'./app.js?v=4.12.53'" in sw
          and "'./ml_stress_game.js?v=4.12.53'" in sw and "'./ml_fortune.js?v=4.12.53'" in sw
          and "'./fortune/'," in sw and "heatmap|fortune)" in sw and "?v=4.12.52" not in sw)
    app = read("app.js"); v4 = read("v480_widgets.js"); rpt = read("v483_report.js"); wr = read("worker/index.js")
    sg = read("ml_stress_game.js"); ft = read("ml_fortune.js")
    check("버전 — app v4.12.53 · v480 4.12.53 · v483 4.12.53 · 스트레스 1.0.0 · 운세 1.0.0 · 워커 v1.10.10 site 4.12.53",
          "const VERSION = 'v4.12.53';" in app and "const VERSION = '4.12.53';" in v4
          and "var VERSION = '4.12.53';" in rpt and "var VERSION = '1.0.0';" in sg and "var VERSION = '1.0.0';" in ft
          and "v: '1.10.10', site: '4.12.53'" in wr)

    # ① 리포트 패치 (워커 v1.10.10 + 클라 shareTextOf)
    check("① 워커 리포트 패치 마커 — rptSanitizeAi · rptDirectionAudit · rptServeReport · rptNumberAudit 게이트",
          "function rptSanitizeAi(" in wr and "function rptDirectionAudit(" in wr and "function rptServeReport(" in wr
          and "rptServeReport(" in wr and wr.count("rptServeReport(") >= 6 and "rptNumberAudit(cand, facts, dataStr)" in wr
          and "function rptSanitizeAi" in wr)
    check("① 클라 shareTextOf — 서버 shareText 우선 (재조합보다 서버 정제본)",
          "function shareTextOf(" in rpt and "rep.shareText" in rpt)
    check("①+ 장전 코스닥 0.00% 보정 — 15:40 종가 KV(rpt_idx_close_v1) 우선 + 직전 거래일 조회 순차·재시도 (서브리퀘스트 한도 실패 차단)",
          "rpt_idx_close_v1" in wr and "useSaved(kospi, 'kospi'); useSaved(kosdaq, 'kosdaq');" in wr
          and "for (const [o, code] of [[kospi, 'KOSPI'], [kosdaq, 'KOSDAQ']])" in wr
          and "await new Promise((res) => setTimeout(res, 150))" in wr and "krPhase === 'closed' && kospi && kosdaq" in wr)
    check("①+ DRAM 현물가 등락·% 필수 — rptDramChgStr(방향·폭·%) · 결정형 본문·요약·공유문구·AI 보강 반영 · 0이면 보합 · 누락은 미제공",
          "function rptDramChgStr(d)" in wr and wr.count("rptDramChgStr(d)") >= 3
          and "등락 미제공" in wr and "0.000, 보합" in wr and "rptDramDateShort(d.date)" in wr)
    check("①+ 시간외 방향 문장 분기 — 실제 부호가 반대인 종목만 이름 언급 · 모두 같으면 '시간외에서도 정규장과 같은 방향이 이어졌습니다.'",
          "const extOpp = extRaw.filter" in wr and "시간외에서도 정규장과 같은 방향이 이어졌습니다." in wr
          and "${extOpp.join('·')}이(가) 정규장과 다른 방향이 나타났습니다." in wr)

    # ② 감사 반영 (이중 괄호·구표기·공통 푸터)
    check("② 이중 괄호 정리 — app.js 시세 스냅샷 '🌏 미국 지수 선물추종 (CFD·인베스팅닷컴)' + 해외가 shareTitle 4개 언어 단일 괄호",
          "block('🌏 미국 지수 선물추종 (CFD·인베스팅닷컴)'" in app
          and "shareTitle: '🌐 24시간 해외가 (크립토·KRX 공식 시세 아님)'" in app
          and "shareTitle: '🌐 24H Global (Crypto · not an official KRX quote)'" in app
          and "shareTitle: '🌐 24小时海外价 (加密·非 KRX 官方行情)'" in app
          and "shareTitle: '🌐 24時間海外価格 (暗号·KRX 公式価格ではありません)'" in app
          and "선물추종 (CFD) (인베스팅닷컴)" not in app)
    check("② 구표기 정리 — v480 패치노트 '선물추종 (CFD) 실시간' (CFD 실시간 단독 0)",
          "'전일 종가·정규장 마감·선물추종 (CFD) 실시간'" in v4 and "'전일 종가·정규장 마감·CFD 실시간'" not in v4)
    lotto = read("ml_lotto_game.js"); quote = read("ml_quote_game.js")
    check("② 공통 푸터 — AI 채팅 캡처(1,500자 상한+평탄화+👉 https://marketlive.kr+검색) · 로또 · 명언",
          "const text = ['💬 ' + qTxt, '', aCap]" in v4 and "aCap.length > 1500" in v4
          and "'👉 https://marketlive.kr', '🔍 구글·다음에서 \"마켓라이브\" 검색']" in v4
          and "lines.push('👉 https://marketlive.kr');" in lotto and "lines.push('🔍 구글·다음에서 \"마켓라이브\" 검색');" in lotto
          and "'👉 https://marketlive.kr', '🔍 구글·다음에서 \"마켓라이브\" 검색']" in quote
          and "d.text + '\\nhttps://marketlive.kr/'" not in lotto and "d.text + '\\nhttps://marketlive.kr/'" not in quote)

    # ③ 스트레스 풀기 10종
    check("③ 스트레스 풀기 — 10종 GAMES · API(isOpen/openGame/backToHub/isShareOpen/isGameView/closeShare) · <a download>",
          "var GAMES = [" in sg and sg.count("key: 'g") >= 10 and "openGame: openGame, backToHub: goHub" in sg
          and "isShareOpen: function ()" in sg and "closeShare: closeShare" in sg and "isGameView: function ()" in sg
          and "navigator.share" not in sg and "setAttribute('download', out.name)" in sg)
    check("③ 개미놀이터 허브 카드 — 🥊 스트레스 풀기(파란봉·유리창·고래 샌드백 등 10종) · 🔮 오늘의 투자 띠별 운세(매일 자동 갱신 · 단톡방 카드 & 로또 연동)",
          "id=\"mgStressBtn\"" in v4 and "id=\"mgFortuneBtn\"" in v4
          and "mgStressTtl: ['스트레스 풀기'" in v4 and "mgStressSub: ['파란봉·유리창·고래 샌드백 등 10종'" in v4
          and "mgFortuneTtl: ['오늘의 투자 띠별 운세'" in v4 and "mgFortuneSub: ['매일 자동 갱신 · 단톡방 카드 & 로또 연동'" in v4
          and "MLStressGame.open()" in v4 and "MLFortune.open()" in v4)

    # ④ 운세
    check("④ 운세 getDailyText 2줄 └ 구조 — 헤더 2줄 · ▫️ 0 · └ 문장 · 오늘 1위 한마디/주의 · 푸터",
          "lines.push('🔮 오늘의 투자 띠별 운세');" in ft
          and "d.date.replace(/-/g, '.') + ' (' + d.weekday + ') · ' + d.ganji.dayLabel + ' · ' + d.overall.stars" in ft
          and "lines.push('└ ' + z.wealth);" in ft and "medals[z.rank - 1] + ' '" in ft
          and "lines.push('👶 오늘 1위 한마디 (' + mid.label + ' ' + top.label + ')');" in ft
          and "lines.push('⚠️ 오늘의 주의');" in ft and "lines.push('※ 재미용 · 투자 판단은 본인 몫');" in ft
          and "▫️" not in ft and "isDetailOpen: isDetailOpen" in ft and "navigator.share" not in ft)
    check("④ LIFO 스택 — stress-share/stress-game/stress · fortune-detail/fortune 토큰",
          "add('stress-share'" in app and "add('stress-game'" in app and "add('stress'," in app
          and "add('fortune-detail'" in app and "add('fortune'," in app
          and "MLStressGame.isShareOpen" in app and "MLStressGame.isGameView" in app and "MLFortune.isDetailOpen" in app)
    check("④ 로또 고정수 연동 — ml:fortune-lotto → setOptions({ fixed: nums }) + MLFortune.close() + openLottoGame()",
          "addEventListener('ml:fortune-lotto'" in app and "MLLottoGame.setOptions({ fixed: nums })" in app
          and "MLFortune.close()" in app and "window.openLottoGame()" in app)
    check("④ 딥링크 — ?nav=fortune(개미놀이터 탭+모달) · #fortune 자동 오픈",
          "pnav === 'fortune'" in app and "wantFortune" in app and "MLFortune.open()" in app and "'#fortune'" in app)

    # ⑤ SEO 랜딩 /fortune/ + sitemap 13 + paper-trade P2-2
    fl = read("fortune/index.html")
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', fl, re.S)
    ld = {}
    try: ld = json.loads(m.group(1)) if m else {}
    except Exception: ld = {}
    types = [g.get("@type") for g in ld.get("@graph", [])]
    txt = re.sub(r"<script.*?</script>|<style.*?</style>", "", fl, flags=re.S)
    txt = re.sub(r"<[^>]+>", " ", txt)
    kochars = len(re.findall(r"[\uac00-\ud7a3]", txt))
    rel_links = len(re.findall(r'<a href="/[a-z-]+/">', re.search(r'<div class="rel">(.*?)</div>', fl, re.S).group(1))) if '<div class="rel">' in fl else 0
    check("⑤ /fortune/ 랜딩 — JSON-LD(WebApplication·FAQPage) · 한글 2,500~3,200자 · CTA ?nav=fortune · 내부 링크 5 · 대니 0",
          "WebApplication" in types and "FAQPage" in types and 2500 <= kochars <= 3200
          and fl.count('href="/?nav=fortune"') >= 2 and rel_links == 5
          and "대니" not in fl and "Danny" not in fl and "4.12.53" in fl and "?v=4.12.52" not in fl
          and fl.count("<details>") == 5 and "오늘의 투자 띠별 운세" in fl,
          {"types": types, "ko": kochars, "rel": rel_links, "head": fl[:0]})
    sm = read("sitemap.xml")
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    check("⑤ sitemap.xml 13 URL · https://marketlive.kr/fortune/ 포함",
          len(locs) == 13 and "https://marketlive.kr/fortune/" in locs, len(locs))
    pt = read("paper-trade/index.html")
    ptm = re.search(r'<script type="application/ld\+json">(.*?)</script>', pt, re.S)
    pld = json.loads(ptm.group(1)) if ptm else {}
    pfaq = [g for g in pld.get("@graph", []) if g.get("@type") == "FAQPage"]
    pq = [q.get("name") for q in (pfaq[0].get("mainEntity", []) if pfaq else [])]
    check("⑤ P2-2 /paper-trade/ — [교차 | 격리] 2모드(기본값 교차) 본문·용어·FAQ·JSON-LD 반영 · 격리 단독 서술 제거",
          "[교차 | 격리]" in pt and "기본값 <b>교차</b>" in pt and "교차 풀" in pt
          and "교차 마진과 격리 마진은 무엇이 다른가요?" in pq
          and "교차 마진과 격리 마진은 무엇이 다른가요?" in pt and "롱 5× · 교차" in pt
          and "(1×~20× 격리 마진)" not in pt and "<dt>격리 마진 · 예상 청산가</dt>" not in pt
          and pt.count("<details>") == len(pq) == 5, {"faq": pq})

    # 공개 노출 '대니' 0 · 기존 기능 보존
    check("공개 UI '대니' 노출 0 · 기존 기능 보존(LIFO 스택·로또 D1·모투 교차/격리·<a download>)",
          all("대니" not in x for x in (idx, app, v4, sg, ft, fl))
          and "function mlOverlayStack()" in app and "function closeTopOverlay()" in app
          and "lotto_draws" in wr and "function posMode(p)" in read("ml_paper_trade.js")
          and "a.download = out.name" in sg or "download" in sg)


# ──────────────────────────────────────────────
# 2) 로컬 브라우저 검증
# ──────────────────────────────────────────────
async def open_extra(pg):
    await pg.evaluate("() => { try { setNav('extra'); } catch(_){} }")
    await pg.wait_for_timeout(1100)


async def local_checks():
    serve(ROOT)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M, accept_downloads=True)
        pg = await ctx.new_page()
        errs, bad = [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:200]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-80:])) if r.status >= 400 and r.url.startswith(f"http://127.0.0.1:{PORT}") else None)
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded", timeout=60000)
        await wait_for(pg, "() => !!(window.MLStressGame && window.MLFortune && window.__ml)", tries=70, gap=400)
        await pg.wait_for_timeout(1200)
        await hide_flash(pg)
        boot = await pg.evaluate("() => ({app: VERSION, sg: MLStressGame.version, ft: MLFortune.version, fOpen: MLFortune.isOpen(), sOpen: MLStressGame.isOpen()})")
        check("[local] 부팅 — app v4.12.53 · 스트레스 1.0.0 · 운세 1.0.0 · 초기 닫힘",
              boot["app"] == "v4.12.53" and boot["sg"] == "1.0.0" and boot["ft"] == "1.0.0" and not boot["fOpen"] and not boot["sOpen"], boot)

        # ① 개미놀이터 허브 4장
        await open_extra(pg)
        hub = await pg.evaluate("""() => ({
          btns: [...document.querySelectorAll('#view-extra .w480-mg-item')].map(e => ({ id: e.id, t: (e.querySelector('b')||{}).textContent||'', s: (e.querySelector('small')||{}).textContent||'' })),
          cols: getComputedStyle(document.querySelector('#view-extra .w480-mg-grid')).gridTemplateColumns,
          overflow: (() => { const g = document.querySelector('#view-extra .w480-mg-grid'); return g.scrollWidth - g.clientWidth; })()
        })""")
        ids = [x["id"] for x in hub["btns"]]
        sb = [x for x in hub["btns"] if x["id"] == "mgStressBtn"]
        fb = [x for x in hub["btns"] if x["id"] == "mgFortuneBtn"]
        await pg.evaluate("() => { const m = document.querySelector('#view-extra .w480-mg'); if (m) m.scrollIntoView({ block: 'center' }); }")
        await pg.wait_for_timeout(350)
        await hide_flash(pg)
        try: await pg.screenshot(path=os.path.join(OUT, "v41253-live-arcade-hub.png"))
        except Exception: pass
        check("[local] ① 개미놀이터 허브 — 미니게임 4장(명언·로또·🥊 스트레스 풀기·🔮 오늘의 투자 띠별 운세) 2열 · 부제 일치 · 가로 넘침 0 · 스크린샷",
              ids == ["mgQuoteBtn", "mgLottoBtn", "mgStressBtn", "mgFortuneBtn"]
              and sb and sb[0]["t"] == "스트레스 풀기" and sb[0]["s"] == "파란봉·유리창·고래 샌드백 등 10종"
              and fb and fb[0]["t"] == "오늘의 투자 띠별 운세" and fb[0]["s"] == "매일 자동 갱신 · 단톡방 카드 & 로또 연동"
              and len(hub["cols"].split()) == 2 and hub["overflow"] <= 0
              and png_size(os.path.join(OUT, "v41253-live-arcade-hub.png")) is not None,
              {"ids": ids, "cols": hub["cols"], "overflow": hub["overflow"]})

        # ② 스트레스 풀기 — 카드 클릭 → 허브 10종 → g1 타격 → LIFO
        await pg.evaluate("() => document.querySelector('#mgStressBtn').click()")
        await pg.wait_for_timeout(900)
        st0 = await pg.evaluate("() => ({open: MLStressGame.isOpen(), view: MLStressGame._test.state().view, cards: document.querySelectorAll('#mlsRoot .mls-card').length, stack: mlOverlayTokens().map(t => t.key), brand: (document.querySelector('#mlsHub .mls-brand')||{}).textContent||'', search: (document.querySelector('#mlsHub .mls-search')||{}).textContent||''})")
        await hide_flash(pg)
        try: await pg.screenshot(path=os.path.join(OUT, "v41253-live-stress-hub.png"))
        except Exception: pass
        check("[local] ② 🥊 스트레스 풀기 열기 — 허브 10종 카드 · 'stress' 스택 · marketlive.kr+검색 문구 · 스크린샷",
              st0["open"] and st0["view"] == "hub" and st0["cards"] == 10 and st0["stack"] == ["stress"]
              and st0["brand"] == "marketlive.kr" and st0["search"] == SEARCH_LINE
              and png_size(os.path.join(OUT, "v41253-live-stress-hub.png")) is not None, st0)
        await pg.evaluate("() => MLStressGame.openGame('g1')")
        await pg.wait_for_timeout(700)
        tgt = await pg.evaluate("() => { const t = MLStressGame._test.targets().targets; const r = document.getElementById('mlsCanvas').getBoundingClientRect(); const s = MLStressGame._test.state(); return { t, r: { x: r.x, y: r.y, w: r.width, h: r.height }, W: s.W, H: s.H, key: s.key, stack: mlOverlayTokens().map(x => x.key) }; }")
        hit_ok = False
        if tgt.get("t"):
            t0 = tgt["t"][0]
            await pg.mouse.click(tgt["r"]["x"] + t0["x"] * tgt["r"]["w"] / tgt["W"], tgt["r"]["y"] + t0["y"] * tgt["r"]["h"] / tgt["H"])
            await pg.wait_for_timeout(350)
            st1 = await pg.evaluate("() => MLStressGame._test.state()")
            hit_ok = st1.get("score", 0) > 0 and st1.get("hits", 0) >= 1
        else:
            st1 = {}
        check("[local] ② g1 파란봉 타격 — 점수·타격 수 상승 · 'stress-game' 스택",
              tgt.get("key") == "g1" and hit_ok and "stress-game" in (tgt.get("stack") or []),
              {"score": (st1 or {}).get("score"), "hits": (st1 or {}).get("hits"), "stack": tgt.get("stack"), "targets": len(tgt.get("t") or [])})

        # 공유 카드 LIFO
        await pg.evaluate("() => document.getElementById('mlsShareBtn').click()")
        await pg.wait_for_timeout(900)
        sh = await pg.evaluate("() => ({share: MLStressGame.isShareOpen(), stack: mlOverlayTokens().map(t => t.key), ready: (document.getElementById('mlsShareSave')||{}).getAttribute ? document.getElementById('mlsShareSave').getAttribute('data-ready') : ''})")
        shb1 = await pg.evaluate("() => { const r = closeTopOverlay(); return {r, open: MLStressGame.isOpen(), share: MLStressGame.isShareOpen(), view: MLStressGame._test.state().view, stack: mlOverlayTokens().map(t => t.key)}; }")
        check("[local] ② 공유 카드 LIFO — 'stress-share' → closeTopOverlay 1번에 공유 카드만 닫히고 플레이 유지",
              sh["share"] and "stress-share" in (sh["stack"] or []) and shb1["r"] and shb1["open"] and not shb1["share"] and shb1["view"] == "game",
              {"sh": sh, "back": shb1})
        bk1 = await pg.evaluate("() => { const r = closeTopOverlay(); return {r, open: MLStressGame.isOpen(), view: MLStressGame._test.state().view}; }")
        bk2 = await pg.evaluate("() => { const r = closeTopOverlay(); return {r, open: MLStressGame.isOpen(), stack: mlOverlayTokens().map(t => t.key)}; }")
        check("[local] ② LIFO 뒤로가기 — 플레이 → 허브 → 완전 닫힘 (1번에 1단계)",
              bk1["r"] and bk1["open"] and bk1["view"] == "hub" and bk2["r"] and not bk2["open"] and bk2["stack"] == [], {"b1": bk1, "b2": bk2})

        # ③ 운세 열기 + getDailyText 2줄 └ 검증
        await pg.evaluate("() => document.querySelector('#mgFortuneBtn').click()")
        await pg.wait_for_timeout(800)
        f0 = await pg.evaluate("() => ({open: MLFortune.isOpen(), detail: MLFortune.isDetailOpen(), cards: document.querySelectorAll('.mlf-card').length, stack: mlOverlayTokens().map(t => t.key), txt: MLFortune.getDailyText('2026-12-24'), txtToday: MLFortune.getDailyText()})")
        bad12 = daily_text_issues(f0["txt"], "2026-12-24")
        badT = daily_text_issues(f0["txtToday"])
        await hide_flash(pg)
        try:
            el = await pg.query_selector("#mlfModal")
            if el: await el.screenshot(path=os.path.join(OUT, "v41253-live-fortune.png"))
        except Exception: pass
        check("[local] ③ 🔮 오늘의 투자 띠별 운세 열기 — 12띠 카드 · 'fortune' 스택 · 스크린샷",
              f0["open"] and not f0["detail"] and f0["cards"] == 12 and f0["stack"] == ["fortune"]
              and png_size(os.path.join(OUT, "v41253-live-fortune.png")) is not None,
              {"cards": f0["cards"], "stack": f0["stack"]})
        check("[local] ③ getDailyText() 2줄 └ 포맷 — 헤더 2줄 · 12띠 (메달+띠+점수 / └ 문장) · ▫️ 0 · 1위 한마디/주의 · 푸터 · 오늘 날짜 동일 규격",
              not bad12 and not badT, {"bad24": bad12[:6], "badToday": badT[:6], "head": f0["txt"][:120]})

        # 상세 시트 LIFO
        await pg.evaluate("() => document.querySelector('.mlf-card').click()")
        await pg.wait_for_timeout(550)
        d1 = await pg.evaluate("() => ({detail: MLFortune.isDetailOpen(), stack: mlOverlayTokens().map(t => t.key), lottoBtn: !!document.getElementById('mlfLottoBtn'), birthRows: document.querySelectorAll('#mlfSheet .mlf-births li').length})")
        db1 = await pg.evaluate("() => { const r = closeTopOverlay(); return {r, open: MLFortune.isOpen(), detail: MLFortune.isDetailOpen(), stack: mlOverlayTokens().map(t => t.key)}; }")
        check("[local] ③ 상세 시트 LIFO — 'fortune-detail' → 뒤로가기 1번에 상세 시트만 닫히고 운세 모달 유지 · 출생년도 5줄",
              d1["detail"] and d1["stack"] == ["fortune-detail"] and d1["lottoBtn"] and d1["birthRows"] == 5
              and db1["r"] and db1["open"] and not db1["detail"] and db1["stack"] == ["fortune"],
              {"d1": d1, "back": db1})

        # 로또 고정수 연동
        await pg.evaluate("() => document.querySelector('.mlf-card').click()")
        await pg.wait_for_timeout(550)
        pre = await pg.evaluate("""() => {
          const card = document.querySelector('.mlf-card');
          const zid = card.getAttribute('data-mlf-zodiac');
          const d = MLFortune.getDaily();
          const z = d.zodiacs.find(x => x.id === zid);
          return { zid, label: z.label, nums: z.numbers.slice() };
        }""")
        await pg.evaluate("() => document.getElementById('mlfLottoBtn').click()")
        await pg.wait_for_timeout(950)
        lot = await pg.evaluate("() => ({fortuneOpen: MLFortune.isOpen(), lottoOpen: MLLottoGame.isOpen(), fixed: MLLottoGame.getOptions().fixed, numBtn: (document.getElementById('mllNumBtn')||{}).textContent||'', stack: mlOverlayTokens().map(t => t.key)})")
        await pg.evaluate("() => { try { MLLottoGame.close(); } catch(_){} }")
        await pg.wait_for_timeout(450)
        check("[local] ③ 🍀 행운 숫자로 로또 뽑기 — 고정수 2개 실제 전달 · 운세 닫힘 · 로또 모달 열림 · '🎯 고정 2' · 'lotto' 스택",
              sorted(lot["fixed"]) == sorted(pre["nums"]) and len(pre["nums"]) == 2 and not lot["fortuneOpen"]
              and lot["lottoOpen"] and "고정 2" in lot["numBtn"] and lot["stack"] == ["lotto"]
              and pre["label"] in f0["txt"],
              {"pre": pre, "lot": lot})

        # ④ 딥링크 ?nav=fortune / #fortune
        pg2 = await ctx.new_page()
        await pg2.goto(f"http://127.0.0.1:{PORT}/index.html?nav=fortune", wait_until="domcontentloaded", timeout=60000)
        ok2 = await wait_for(pg2, "() => !!(window.MLFortune && MLFortune.isOpen && MLFortune.isOpen() && __ml && __ml.nav === 'extra')", tries=50, gap=300)
        check("[local] ④ 딥링크 ?nav=fortune — 개미놀이터 탭 + 운세 모달 자동 오픈", bool(ok2),
              await pg2.evaluate("() => ({nav: (window.__ml||{}).nav, open: window.MLFortune && MLFortune.isOpen()})"))
        await pg2.close()
        pg3 = await ctx.new_page()
        await pg3.goto(f"http://127.0.0.1:{PORT}/index.html#fortune", wait_until="domcontentloaded", timeout=60000)
        ok3 = await wait_for(pg3, "() => !!(window.MLFortune && MLFortune.isOpen && MLFortune.isOpen())", tries=50, gap=300)
        check("[local] ④ 딥링크 #fortune — 운세 모달 자동 오픈", bool(ok3))
        await pg3.close()

        # ⑤ 공유문구 이중 괄호 제거(런타임)
        share = await pg.evaluate("""() => {
          let out = ''; try { out = buildShareText(); } catch (e) { out = 'ERR ' + e; }
          const parens = (out.match(/\\([^()\\n]*\\([^()\\n]*\\)[^()\\n]*\\)/g) || []);
          return { head: out.split('\\n').slice(4, 12), parens, hasSeonmul: out.indexOf('🌏 미국 지수 선물추종 (CFD·인베스팅닷컴)') >= 0, hasGalaxy: (out.match(/📈 /g)||[]).length };
        }""")
        check("[local] ⑤ 시세 스냅샷 공유문구 — 이중 괄호 0 · '🌏 미국 지수 선물추종 (CFD·인베스팅닷컴)' · 📈 헤딩 중복 해소",
              len(share.get("parens", [])) == 0 and share.get("hasSeonmul"), {"parens": share.get("parens"), "galaxy": share.get("hasGalaxy")})

        # ⑥ 로또·명언 텍스트 푸터(런타임)
        foot = await pg.evaluate("""() => {
          const lots = MLLottoGame._test.setsText([{ label: 'A', numbers: [3, 7, 15, 22, 31, 44], bonus: null }], Date.now());
          return { lots, tail: lots.split('\\n').slice(-3) };
        }""")
        check("[local] ⑥ 로또 공유 텍스트 — '👉 https://marketlive.kr' + 검색 문구 푸터 (중복 링크 0)",
              foot["tail"][0] == "※ 재미로 뽑는 번호" and foot["tail"][1] == "👉 https://marketlive.kr" and foot["tail"][2] == SEARCH_LINE,
              foot["tail"])

        await hide_flash(pg)
        check("[local] JS 예외 0 · 로컬 4xx/5xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:4], "bad": bad[:4]})
        await b.close()


# ──────────────────────────────────────────────
# 3) 라이브 검증
# ──────────────────────────────────────────────
async def live_checks():
    st, h = http_json(WORKER + "/health")
    check("[live] 워커 /health — v1.10.10 · site 4.12.53 · kv/d1/ai 정상",
          st == 200 and h.get("v") == "1.10.10" and h.get("site") == "4.12.53" and h.get("kv") and h.get("d1"),
          {k: h.get(k) for k in ("v", "site", "kv", "d1", "ai")})

    # ① 2026-12-23 usclose 재생성본 shareText 검증
    st, rj = http_json(WORKER + "/report/daily?type=usclose&date=2026-12-23", timeout=60)
    r = rj.get("report") or {}
    sht = rj.get("shareText") or ""
    iss = share_text_issues(sht)
    check("[live] report/daily usclose 2026-12-23 — shareText ≤2,000자 · … 0 · 이중 괄호 0 · 파편 불릿 0 · ▸ 시간외 시장 반복 0 · 방향 오류 0 · 검색 문구 · '대니' 0",
          st == 200 and rj.get("ok") and not iss and sht.startswith("🏁 [마켓라이브] 미장 마감 브리핑")
          and "📌 4대 지수" in sht and "🎯 오늘 관전 포인트" in sht and r.get("date") == "2026-12-23",
          {"len": len(sht), "issues": iss[:6], "source": r.get("source"), "aiOk": (r.get("aiCheck") or {}).get("ok")})
    check("[live] 재생성 리포트 — KV 갱신(date 2026-12-23 · source·sections 4 · summary 8줄 이상 · shareText 서버 응답)",
          r.get("date") == "2026-12-23" and len(r.get("sections") or []) >= 4 and len(r.get("summary") or []) >= 5 and len(sht) > 800,
          {"source": r.get("source"), "sections": len(r.get("sections") or []), "summary": len(r.get("summary") or []), "aiErr": str((r.get("aiCheck") or {}).get("error", ""))[:120]})

    # ①-2 2026-12-24 pre 재생성본 — 코스닥 -0.50% · DRAM 등락·% · 시간외 방향 문장 정확 · shareText 정제
    st, pj = http_json(WORKER + "/report/daily?type=pre&date=2026-12-24", timeout=60)
    pr = pj.get("report") or {}
    pf = pr.get("facts") or {}
    pst = pj.get("shareText") or ""
    p_iss = share_text_issues(pst)
    body_txt = "\n".join("\n".join(sec.get("paras") or []) for sec in (pr.get("sections") or []))
    kq = pf.get("kosdaq") or {}
    kk = pf.get("kospi") or {}
    six6 = ["마이크론", "엔비디아", "테슬라", "TSMC", "애플", "AMD"]
    opp_names = [x.get("label") for x in (pf.get("us") or [])
                 if x.get("label") in six6 and x.get("ext") and x["ext"].get("p", 0) > 0
                 and (x.get("pc", 0) > 0) != (x["ext"].get("pc", 0) > 0)]
    m_ext = re.search(r"시간외 시장에서는 (.+?)이\(가\) 정규장과 다른 방향이 나타났습니다", body_txt)
    if m_ext:
        ext_ok = sorted(m_ext.group(1).split("·")) == sorted(opp_names) and len(opp_names) > 0
    else:
        ext_ok = ("시간외에서도 정규장과 같은 방향이 이어졌습니다." in body_txt) and len(opp_names) == 0
    dram_body_ok = ("DDR5 16Gb (2Gx8) 4800/5600 평균가 $49.500 (-1.330, -2.62%) (12.23)" in body_txt
                    and "DDR5 UDIMM 16GB 4800/5600 평균가 $243.600 (-0.030, -0.01%) (12.14)" in body_txt)
    dram_share_ok = ("DDR5 16Gb 현물 $49.500 (-1.330, -2.62%) (12.23)" in pst
                     and "DDR5 UDIMM 16GB 4800/5600 현물 $243.600 (-0.030, -0.01%) (12.14)" in pst)
    check("[live] pre 2026-12-24 — 코스닥 740.53 (-0.50%) 전일 종가 보존(0.00% 아님) · 코스피 +0.97%",
          st == 200 and abs(float(kq.get("pc", 0)) + 0.50) < 0.005 and abs(float(kk.get("pc", 0)) - 0.97) < 0.01
          and float(kq.get("v", 0)) == 740.53 and float(kk.get("v", 0)) == 5223.44,
          {"kospi": {k: kk.get(k) for k in ("v", "pc")}, "kosdaq": {k: kq.get(k) for k in ("v", "pc")}})
    check("[live] pre 2026-12-24 — DRAMeXchange 현물가 2종 등락 방향·폭·%·날짜 (본문 + 공유문구) · 공유문구 정제(≤2,000 · … 0 · 검색문구)",
          dram_body_ok and dram_share_ok and not p_iss and len(pst) <= 2000,
          {"dram_body": dram_body_ok, "dram_share": dram_share_ok, "iss": p_iss[:5]})
    check("[live] pre 2026-12-24 — 시간외 방향 문장 정확(부호 반대 종목만 이름 언급 · 모두 같으면 같은 방향 문장)",
          ext_ok, {"opp": opp_names, "m": (m_ext.group(1) if m_ext else None)})

    # ② /fortune/ · sitemap · /paper-trade/
    fst, fhtml = http_get(SITE + "/fortune/", timeout=40)
    smst, smhtml = http_get(SITE + "/sitemap.xml", timeout=40)
    locs = re.findall(r"<loc>(.*?)</loc>", smhtml)
    check("[live] https://marketlive.kr/fortune/ HTTP 200 · 제목/JSON-LD(WebApplication·FAQPage) · '대니' 0",
          fst == 200 and "오늘의 투자 띠별 운세" in fhtml and '"WebApplication"' in fhtml and '"FAQPage"' in fhtml and "대니" not in fhtml
          and ".hero > div{min-width:0}" in fhtml,
          {"st": fst, "bytes": len(fhtml)})
    check("[live] sitemap.xml 13 URL · https://marketlive.kr/fortune/ 포함", len(locs) == 13 and "https://marketlive.kr/fortune/" in locs, len(locs))
    pst, phtml = http_get(SITE + "/paper-trade/", timeout=40)
    check("[live] /paper-trade/ — P2-2 [교차 | 격리] 2모드 · 기본값 교차 · FAQ 반영",
          pst == 200 and "[교차 | 격리]" in phtml and "기본값 <b>교차</b>" in phtml and "교차 마진과 격리 마진은 무엇이 다른가요?" in phtml,
          {"st": pst})
    ist, ihtml = http_get(SITE + "/index.html", timeout=40)
    check("[live] index.html — ?v=4.12.53 · ml_stress_game/ml_fortune 로드 · verLine v4.12.53 (v4.5.4 0)",
          ist == 200 and "?v=4.12.53" in ihtml and 'src="ml_stress_game.js?v=4.12.53"' in ihtml and 'src="ml_fortune.js?v=4.12.53"' in ihtml
          and 'id="verLine">v4.12.53<' in ihtml and "v4.5.4" not in ihtml)

    # ③ 라이브 브라우저
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA_M, accept_downloads=True)
        pg = await ctx.new_page()
        errs, bad = [], []
        pg.on("pageerror", lambda e: errs.append("PAGEERR: " + str(e)[:160]))
        pg.on("response", lambda r: bad.append((r.status, r.url[-80:])) if r.status >= 400 and r.url.startswith(SITE) and not any(x in r.url for x in ("/fortune/", "/paper-trade/", "favicon")) else None)
        await pg.goto(SITE + "/index.html", wait_until="domcontentloaded", timeout=70000)
        await wait_for(pg, "() => !!(window.MLStressGame && window.MLFortune && window.__ml)", tries=80, gap=400)
        await pg.wait_for_timeout(1500)
        await hide_flash(pg)
        ver = await pg.evaluate("""() => ({
          app: (document.querySelector('script[src*="app.js"]')||{}).src||'',
          sg: (document.querySelector('script[src*="ml_stress_game"]')||{}).src||'',
          ft: (document.querySelector('script[src*="ml_fortune"]')||{}).src||'',
          sv: window.MLStressGame.version, fv: window.MLFortune.version
        })""")
        check("[live] 라이브 사이트 — app.js/ml_stress_game.js/ml_fortune.js ?v=4.12.53 · 스트레스 1.0.0 · 운세 1.0.0",
              "4.12.53" in ver.get("app", "") and "4.12.53" in ver.get("sg", "") and "4.12.53" in ver.get("ft", "")
              and ver.get("sv") == "1.0.0" and ver.get("fv") == "1.0.0", ver)

        await open_extra(pg)
        lh = await pg.evaluate("""() => ({
          btns: [...document.querySelectorAll('#view-extra .w480-mg-item')].map(e => e.id + '|' + (e.querySelector('b')||{}).textContent),
          cols: getComputedStyle(document.querySelector('#view-extra .w480-mg-grid')).gridTemplateColumns
        })""")
        await pg.evaluate("() => { const m = document.querySelector('#view-extra .w480-mg'); if (m) m.scrollIntoView({ block: 'center' }); }")
        await pg.wait_for_timeout(350)
        await hide_flash(pg)
        try: await pg.screenshot(path=os.path.join(OUT, "v41253-live-arcade-hub.png"))
        except Exception: pass
        check("[live] 개미놀이터 허브 — 4장(🥊 스트레스 풀기 · 🔮 오늘의 투자 띠별 운세 포함) 2열 · 스크린샷",
              len(lh["btns"]) == 4 and any(x.startswith("mgStressBtn|스트레스 풀기") for x in lh["btns"])
              and any(x.startswith("mgFortuneBtn|오늘의 투자 띠별 운세") for x in lh["btns"]) and len(lh["cols"].split()) == 2
              and png_size(os.path.join(OUT, "v41253-live-arcade-hub.png")) is not None, lh)

        await pg.evaluate("() => document.querySelector('#mgStressBtn').click()")
        await pg.wait_for_timeout(900)
        ls = await pg.evaluate("() => ({open: MLStressGame.isOpen(), cards: document.querySelectorAll('#mlsRoot .mls-card').length, stack: mlOverlayTokens().map(t => t.key)})")
        await hide_flash(pg)
        try: await pg.screenshot(path=os.path.join(OUT, "v41253-live-stress-hub.png"))
        except Exception: pass
        await pg.evaluate("() => MLStressGame.openGame('g1')")
        await pg.wait_for_timeout(700)
        lt = await pg.evaluate("() => { const t = MLStressGame._test.targets().targets; const r = document.getElementById('mlsCanvas').getBoundingClientRect(); const s = MLStressGame._test.state(); return { t, r: { x: r.x, y: r.y, w: r.width, h: r.height }, W: s.W, H: s.H, key: s.key }; }")
        lhit = False
        if lt.get("t"):
            t0 = lt["t"][0]
            await pg.mouse.click(lt["r"]["x"] + t0["x"] * lt["r"]["w"] / lt["W"], lt["r"]["y"] + t0["y"] * lt["r"]["h"] / lt["H"])
            await pg.wait_for_timeout(350)
            ls1 = await pg.evaluate("() => MLStressGame._test.state()")
            lhit = ls1.get("score", 0) > 0 and ls1.get("hits", 0) >= 1
        else: ls1 = {}
        lbk = await pg.evaluate("() => { const r1 = closeTopOverlay(); const v1 = MLStressGame._test.state().view; const o1 = MLStressGame.isOpen(); const r2 = closeTopOverlay(); return { r1, v1, o1, r2, open: MLStressGame.isOpen(), stack: mlOverlayTokens().map(t => t.key) }; }")
        check("[live] 🥊 스트레스 풀기 — 10종 허브 · g1 타격 점수 상승 · LIFO 2단(게임→허브→닫힘) · 스크린샷",
              ls["open"] and ls["cards"] == 10 and ls["stack"] == ["stress"] and lt.get("key") == "g1" and lhit
              and lbk["r1"] and lbk["v1"] == "hub" and lbk["o1"] and lbk["r2"] and not lbk["open"] and lbk["stack"] == []
              and png_size(os.path.join(OUT, "v41253-live-stress-hub.png")) is not None,
              {"ls": ls, "score": (ls1 or {}).get("score"), "hits": (ls1 or {}).get("hits"), "bk": lbk})

        await pg.evaluate("() => document.querySelector('#mgFortuneBtn').click()")
        await pg.wait_for_timeout(900)
        lf = await pg.evaluate("() => ({open: MLFortune.isOpen(), cards: document.querySelectorAll('.mlf-card').length, stack: mlOverlayTokens().map(t => t.key), txt: MLFortune.getDailyText()})")
        lfbad = daily_text_issues(lf["txt"])
        await hide_flash(pg)
        try:
            el = await pg.query_selector("#mlfModal")
            if el: await el.screenshot(path=os.path.join(OUT, "v41253-live-fortune.png"))
        except Exception: pass
        await pg.evaluate("() => document.querySelector('.mlf-card').click()")
        await pg.wait_for_timeout(550)
        lfd = await pg.evaluate("() => ({detail: MLFortune.isDetailOpen(), stack: mlOverlayTokens().map(t => t.key)})")
        lbk2 = await pg.evaluate("() => { const r = closeTopOverlay(); return {r, open: MLFortune.isOpen(), detail: MLFortune.isDetailOpen(), stack: mlOverlayTokens().map(t => t.key)}; }")
        lpre = await pg.evaluate("""() => { const card = document.querySelector('.mlf-card'); const zid = card.getAttribute('data-mlf-zodiac'); const z = MLFortune.getDaily().zodiacs.find(x => x.id === zid); return { zid, nums: z.numbers.slice(), label: z.label }; }""")
        await pg.evaluate("() => document.querySelector('.mlf-card').click()")
        await pg.wait_for_timeout(550)
        await pg.evaluate("() => document.getElementById('mlfLottoBtn').click()")
        await pg.wait_for_timeout(1000)
        ll = await pg.evaluate("() => ({fortuneOpen: MLFortune.isOpen(), lottoOpen: MLLottoGame.isOpen(), fixed: MLLottoGame.getOptions().fixed, numBtn: (document.getElementById('mllNumBtn')||{}).textContent||'', stack: mlOverlayTokens().map(t => t.key)})")
        await pg.evaluate("() => { try { MLLottoGame.close(); } catch(_){} }")
        await pg.wait_for_timeout(500)
        check("[live] 🔮 오늘의 투자 띠별 운세 — 12띠 · getDailyText() 2줄 └ 규격 통과 · 스크린샷",
              lf["open"] and lf["cards"] == 12 and lf["stack"] == ["fortune"] and not lfbad
              and png_size(os.path.join(OUT, "v41253-live-fortune.png")) is not None,
              {"cards": lf["cards"], "bad": lfbad[:6], "head": lf["txt"][:110]})
        check("[live] 상세 시트 LIFO — 'fortune-detail' → 1번에 상세만 닫힘(모달 유지)",
              lfd["detail"] and lfd["stack"] == ["fortune-detail"] and lbk2["r"] and lbk2["open"] and not lbk2["detail"] and lbk2["stack"] == ["fortune"],
              {"d": lfd, "back": lbk2})
        check("[live] 🍀 행운 숫자로 로또 뽑기 — 고정수 2개 전달 · 운세 닫힘 · 로또 열림 · '🎯 고정 2'",
              sorted(ll["fixed"]) == sorted(lpre["nums"]) and len(lpre["nums"]) == 2 and not ll["fortuneOpen"]
              and ll["lottoOpen"] and "고정 2" in ll["numBtn"] and ll["stack"] == ["lotto"],
              {"pre": lpre, "lot": ll})

        # ④ SEO 랜딩 라이브 스크린샷
        await pg.goto(SITE + "/fortune/", wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(900)
        await hide_flash(pg)
        try: await pg.screenshot(path=os.path.join(OUT, "v41253-live-seo-fortune.png"), full_page=False)
        except Exception: pass
        fseo = await pg.evaluate("() => ({title: document.title, h1: (document.querySelector('h1')||{}).innerText||'', cta: [...document.querySelectorAll('a.cta')].map(a => a.getAttribute('href')), sw: document.documentElement.scrollWidth, vw: document.documentElement.clientWidth})")
        check("[live] /fortune/ 라이브 랜딩 — 제목·h1·CTA /?nav=fortune · 390px 가로 넘침 0 · 스크린샷 v41253-live-seo-fortune.png",
              "오늘의 투자 띠별 운세" in fseo["title"] and "띠별 운세" in fseo["h1"] and "/?nav=fortune" in fseo["cta"]
              and fseo["sw"] <= fseo["vw"] + 1
              and png_size(os.path.join(OUT, "v41253-live-seo-fortune.png")) is not None, fseo)

        await hide_flash(pg)
        check("[live] 라이브 JS 예외 0 · 4xx/5xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:4], "bad": bad[:4]})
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
    with open(os.path.join(ROOT, f"v41253-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"tag": tag, "pass": PASS, "fail": FAIL, "notes": NOTES, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())

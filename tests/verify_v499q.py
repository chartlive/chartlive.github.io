#!/usr/bin/env python3
"""v4.9.9q 검수 — 🤪 날것 닉네임·일상 잡담 기도 시드 + ↻ 새로고침 피드백 + 🖥️ 트레이딩룸 4초 실시간 시세

  · 정적: 버전(4.9.9q — index ?v · sw ml-v4.9.9q · app.js v4.9.9q · v480_widgets.js 4.9.9q)
          · 워커 v1.9.12 · site 4.9.9q · PRAYER_SEED_VER v499q
          · 시드 풀 — 5시간대 × (닉 30 · 글 40) = 닉 150(중복 0) · 글 200(중복 0)
                     날것 닉 ≥ 60% (숫자·영문 막침·자모/오타·일상 단어) · 일상 잡담 글 ≥ 45%
                     브리프 예시 닉 48종 · 일상 글 22종 전부 수록 · 옛 정직 닉(고점수납기 등) 제거
          · 4대 성지 NPC — 날것 닉(28478·Dhshsjdjs·규ㅗ너런·1234·ㅁㄴㅇㄹ·3736618283·8282·졸리다) + 일상 말풍선
          · CSS .w480-mini.spinning · @keyframes w480-spin (0.6s)
          · JS manualRefresh ×2(기도 전광판·익명 광장) · 0.6초 spinning · toast refreshed/refreshFail 4개국어
          · JS 트레이딩룸 — SP_LIVE_MS 4000 · 6모니터 주식(코스피·코스닥·삼성전자·SK하이닉스·나스닥100·원/달러)
                            코인(BTC·ETH·SOL·XRP·DOGE·김프) · spTradeQuotes · refreshQuotes · LIVE 칩(kstHMS)
                            · upbitTickers · spCnbcBatch · 수동 60초 → 4초
  · 워커 라이브: /health v1.9.12 site 4.9.9q · /prayer/list 시드 전부 새 풀 · 날것 닉 ≥ 50% · 실제 유저 글 보존
  · 브라우저 390×844 (ko):
          · ⛪ 기도매매 전광판 — 날것 닉·일상 잡담 글 표시 · ↻ 클릭 → .spinning(0.6초) + 토스트 '새로 불러왔어요'
          · ↻ 실패(500) → 토스트 '불러오지 못했어요'
          · 🗣 익명 광장 ↻ 도 spinning + 토스트
          · 4개국어 refreshed/refreshFail (ko·en·zh·ja)
          · 🖥️ 트레이딩룸 주식 모드 — 6모니터 실제 시세가 네이버/CNBC 진짜 값과 일치 · LIVE 갱신 시각 존재
          · 4초마다 자동 갱신 (liveN·liveAt 증가 · 차트 꼬리 last == 현재가)
          · 🪙 코인 모드 — 업비트 실제 BTC·ETH·SOL·XRP·DOGE·김프와 일치 · 자동 갱신
          · JS 예외 0 · 콘솔 오류 0
  · 스크린샷: screenshots/v499q-{tag}-prayer-raw.png · v499q-{tag}-trading-stock.png · v499q-{tag}-trading-coin.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499q.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499q.py            # 라이브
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
import urllib.parse
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8921

PASS, FAIL = [], []
T0 = time.time()

RAW_NICK_SAMPLES = [
    "28478", "1234", "3736618283", "0000", "7777", "9910", "4821", "55", "1", "8282", "0912",
    "Dhshsjdjs", "asdfgh", "qwer82", "dkssud", "zxcv", "kkk", "test123", "aaa", "hello99", "jkl", "werty",
    "규ㅗ너런", "ㅁㄴㅇㄹ", "ㅅㄷㄴㅅ", "ㅇㅇ", "ㄱㄱ", "ㅂㅂ", "ㄴㄴ", "ㅎㅎ", "ㅋㅋㅋ", "오호", "음", "ㅏㅏ",
    "김", "이", "박", "밥먹자", "배고파", "잠온다", "치킨", "제육", "고양이", "민초", "칼퇴", "비옴", "추워", "졸림",
]
MUNDANE_TEXTS = [
    "배고프다 뭐먹지", "아 월요일 오지마", "커피 3잔째", "치킨 시킬까 말까", "잠이 안 온다", "테스트", "ㅇㅇ", "ㅋㅋㅋ",
    "1", "나만 이거 뜨냐", "화장실 가고싶다", "점심 제육", "밖 개추움", "졸리다 집에가고싶다", "아무말", "ㅎㅎㅎ",
    "이거 신기하네", "ㅁㄴㅇㄹ", "누구 있음?", "오늘 저녁 삼겹살", "아 심심해", "내일 늦잠 자야지",
]
OLD_HONEST_NICKS = ["고점수납기", "불장에만들어옴", "주말도장열어라", "계좌지켜주세요", "손절왜하는거야",
                    "용돈벌이개미", "이번엔다르다", "하락장생존자", "전업투자꿈나무", "존버는승리한다"]
STOCK_RE = re.compile(r"(주식|주님|계좌|상한가|하한가|손절|매수|매도|세력|외인|기관|차트|코인|비트|미장|나스닥|적금|배당|급등|주가|공매도|본전|떡상|단타|존버|수익|손실|투자|매매|개장|장마감|물타|종목|시장|올인|레버리지|지수)")


def is_raw_nick(n):
    """숫자만·영문 막침·자모/오타·일상 단어 — 주식/기도 컨셉 닉이 아닌 날것"""
    s = str(n or "")
    if s in RAW_NICK_SAMPLES:
        return True
    if re.fullmatch(r"[0-9]+", s):
        return True
    if re.fullmatch(r"[A-Za-z0-9]+", s) and s not in ("xX존버맨Xx",):
        low = s.lower()
        return low in ("asdf", "qwerty", "zxcv", "kkk", "aaa", "abc", "ttt", "ccc", "wow", "hmm", "okok", "abc123",
                       "zzz", "werty", "qwer82", "dkssud", "asdfgh", "jkl", "hello99", "test123", "rlaehd", "qlalf")
    if re.fullmatch(r"[ㄱ-ㅎㅏ-ㅣㅇㅋㅠㅈㄷㄹㅂㅅㅁㅊ]+", s):
        return True
    return s in ("김", "이", "박", "밥먹자", "배고파", "잠온다", "치킨", "제육", "고양이", "민초", "칼퇴", "비옴", "추워", "졸림",
                 "커피", "라면", "집", "퇴근", "월요일", "심심", "밥", "나", "너", "오늘", "내일", "점심", "지하철", "버스",
                 "고구마", "사과", "규ㅗ너런")


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:520]) if detail != "" else ""))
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


def http_json(url, timeout=45, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v499q"})
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return json.loads(f.read().decode("utf-8"))
        except Exception as e:
            last = e
            time.sleep(1.0 + i)
    raise last


def proxy_json(target, ct=0):
    u = WORKER + "/proxy?url=" + urllib.parse.quote(target, safe="") + "&ct=" + str(ct)
    return http_json(u)


def parse_pools():
    wk = open(os.path.join(ROOT, "worker", "index.js"), encoding="utf-8").read()
    m = re.search(r"const PRAYER_SEED_POOLS = \{(.*?)\n\};\nfunction prayerSeedHash", wk, re.S)
    txt = m.group(1) if m else ""
    blocks = re.findall(r"(dawn|morn|day|eve|night):\s*\{\s*nicks: \[(.*?)\],\s*texts: \[(.*?)\],\s*\}", txt, re.S)
    pools, texts, nicks = {}, [], []
    for k, n, t in blocks:
        ns = re.findall(r"'([^']*)'", n)
        ts = re.findall(r"'([^']*)'", t)
        pools[k] = (ns, ts)
        nicks += ns
        texts += ts
    return wk, pools, texts, nicks


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    a, css, ix, sw, wz = rd("app.js"), rd("v480_widgets.css"), rd("index.html"), rd("sw.js"), rd("v480_widgets.js")
    wk, pools, texts, nicks = parse_pools()

    check("버전 — app.js 'v4.9.9q' · v480_widgets.js '4.9.9q' · sw.js 'ml-v4.9.9q'",
          "const VERSION = 'v4.9.9q';" in a and "const VERSION = '4.9.9q';" in wz
          and "const VERSION = 'ml-v4.9.9q';" in sw)
    check("버전 — index.html 전 ?v= 쿼리 4.9.9q (15곳 · 4.9.9p 잔존 0)",
          ix.count("?v=4.9.9q") >= 15 and "?v=4.9.9p" not in ix, ix.count("?v=4.9.9q"))
    check("sw.js — 변경 이력 v4.9.9q · 캐시 ml-v4.9.9q", "v4.9.9q:" in sw and "캐시 ml-v4.9.9q" in sw)
    check("워커 — v1.9.12 · site 4.9.9q · liq v 4.9.9q · PRAYER_SEED_VER 'v499q'",
          "v: '1.9.12', site: '4.9.9q'" in wk and "ok: true, v: '4.9.9q', sym: '', tf," in wk
          and "const PRAYER_SEED_VER = 'v499q';" in wk)

    # ── 시드 풀 ────────────────────────────────────────────────
    check(f"시드 풀 — 5시간대 × (닉 30·글 40) = 닉 {len(nicks)}(중복 {len(nicks) - len(set(nicks))}) · 글 {len(texts)}(중복 {len(texts) - len(set(texts))})",
          len(pools) == 5 and all(len(pools[k][0]) == 30 and len(pools[k][1]) == 40 for k in pools)
          and len(nicks) == 150 and len(set(nicks)) == 150 and len(texts) == 200 and len(set(texts)) == 200)
    raw = [n for n in nicks if is_raw_nick(n)]
    ratio = len(raw) / max(1, len(nicks))
    check(f"날것 닉네임 비율 — {len(raw)}/{len(nicks)} = {ratio * 100:.1f}% (≥ 60%)", ratio >= 0.60, round(ratio, 3))
    miss_n = [x for x in RAW_NICK_SAMPLES if x not in nicks]
    check(f"브리프 날것 닉 예시 {len(RAW_NICK_SAMPLES)}종 전부 수록", not miss_n, miss_n[:10])
    left_old = [x for x in OLD_HONEST_NICKS if x in nicks]
    check("옛 정직·컨셉 충실 닉(고점수납기·불장에만들어옴·주말도장열어라·계좌지켜주세요 등) 시드 풀에서 제거", not left_old, left_old)
    # 순서 — 날것·주식 교차(어느 12개 구간도 날것 60% 이상에 가깝게)
    worst = min(
        sum(1 for n in pools[k][0][i:i + 12] if is_raw_nick(n)) / max(1, len(pools[k][0][i:i + 12]))
        for k in pools for i in range(0, len(pools[k][0]) - 11))
    check(f"닉 교차 배열 — 어떤 연속 12개 구간도 날것 비율 ≥ {worst * 100:.0f}% (≥ 40%)", worst >= 0.40, round(worst, 3))

    miss_t = [x for x in MUNDANE_TEXTS if x not in texts]
    check(f"브리프 일상 잡담·아무 말 예시 {len(MUNDANE_TEXTS)}종 전부 수록", not miss_t, miss_t)
    mundane = [t for t in texts if not STOCK_RE.search(t)]
    mratio = len(mundane) / max(1, len(texts))
    check(f"일상 잡담 글 비율 — {len(mundane)}/{len(texts)} = {mratio * 100:.1f}% (≥ 45% · 기도·주식 글과 교차)", mratio >= 0.45, round(mratio, 3))
    mixed = sum(1 for k in pools for i in range(len(pools[k][1]) - 1)
                if bool(STOCK_RE.search(pools[k][1][i])) != bool(STOCK_RE.search(pools[k][1][i + 1])))
    check("글 배열 교차 — 인접 글의 주식/일상 성격이 번갈아 나온다(전환 ≥ 120 / 200)", mixed >= 120, mixed)

    # ── 4대 성지 NPC ───────────────────────────────────────────
    npc_need = ["nick: '28478'", "nick: 'Dhshsjdjs'", "nick: '규ㅗ너런'", "nick: '1234'", "nick: 'ㅁㄴㅇㄹ'",
                "nick: '3736618283'", "nick: '8282'", "nick: '졸리다'"]
    check("4대 성지 NPC 닉네임 — 날것 닉 8종 반영(예배당 3·법당 3·한강 2)", all(x in wz for x in npc_need),
          [x for x in npc_need if x not in wz][:4])
    for pool_name, sample in [("CH_SHORT_SAY", "배고프다 뭐먹지"), ("TP_SHORT_SAY", "밖 개추움"), ("HG_SHORT_SAY", "치킨 시킬까 말까")]:
        seg = re.search(r"const %s = \[(.*?)\];" % pool_name, wz, re.S)
        body = seg.group(1) if seg else ""
        add = [x for x in ("배고프다 뭐먹지", "아 월요일 오지마", "커피 3잔째", "잠이 안 온다", "누구 있음?", "밖 개추움", "점심 제육",
                           "아 심심해", "화장실 가고싶다", "치킨 시킬까 말까", "오늘 저녁 삼겹살", "졸리다 집에가고싶다", "테스트") if x in body]
        check(f"{pool_name} — 일상 잡담 말풍선 반영({sample} 등 · {len(add)}개)", sample in body and len(add) >= 2, add)
    check("PRAYER_NICKS 🎲 — 날것 닉 대량 추가(28478 · Dhshsjdjs · 규ㅗ너런 · 김 등)",
          all(("'" + x + "'") in wz for x in ["28478", "3736618283", "Dhshsjdjs", "qwer82", "규ㅗ너런", "ㅁㄴㅇㄹ", "밥먹자", "잠온다", "칼퇴"]))

    # ── 새로고침 피드백 ────────────────────────────────────────
    check("CSS — .w480-mini.spinning 0.6초 회전 + @keyframes w480-spin",
          ".w480-mini.spinning{ animation:w480-spin .6s linear 1; }" in css and "@keyframes w480-spin{" in css)
    check("i18n 4개국어 — refreshed · refreshFail",
          "refreshed: ['새로 불러왔어요', 'Refreshed', '已刷新', '更新しました']" in wz
          and "refreshFail: ['불러오지 못했어요', 'Could not refresh', '刷新失败', '更新できませんでした']" in wz)
    bm = wz[wz.index("function mountBamboo("):wz.index("function mountPrayer(")]
    pr = wz[wz.index("function mountPrayer("):wz.index("function mountVerse(")]
    for nm, seg in [("익명 광장", bm), ("기도매매 전광판", pr)]:
        check(f"{nm} ↻ — manualRefresh · 600ms 타이머 · .spinning · toast(refreshed/refreshFail)",
              "async function manualRefresh()" in seg and "refreshBtn.classList.add('spinning')" in seg
              and "}, 600);" in seg and "toast(T(ok ? 'refreshed' : 'refreshFail'))" in seg
              and "refreshBtn.addEventListener('click', manualRefresh);" in seg)
        check(f"{nm} load() — 성공 true · 실패 false 반환", "return true;" in seg[:seg.index("async function manualRefresh")])

    # ── 트레이딩룸 실시간 ─────────────────────────────────────
    tr = wz[wz.index("const SP_LIVE_MS = 4000;"):wz.index("function drawTrading(")]
    check("트레이딩룸 — SP_LIVE_MS = 4000 (4초 자동 갱신)",
          "const SP_LIVE_MS = 4000;" in wz and "}, SP_LIVE_MS);" in wz)
    for key in ["kospi", "kosdaq", "samsung", "hynix", "ndx", "usdkrw"]:
        pass
    stock_def = tr[tr.index("stock: ["):tr.index("coin: [")]
    coin_def = tr[tr.index("coin: ["):tr.index("async function spCnbcBatch")]
    check("주식 모드 6모니터 — 코스피·코스닥·삼성전자·SK하이닉스·나스닥100·원/달러",
          all(("key: '%s'" % k) in stock_def for k in ["kospi", "kosdaq", "samsung", "hynix", "ndx", "usdkrw"])
          and all(("name: '%s'" % n) in stock_def for n in ["코스피", "코스닥", "삼성전자", "SK하이닉스", "나스닥100", "원/달러"]))
    check("코인 모드 6모니터 — 비트코인·이더리움·솔라나·리플·도지코인·김치프리미엄",
          all(("key: '%s'" % k) in coin_def for k in ["btc", "eth", "sol", "xrp", "doge", "kimchi"])
          and all(("name: '%s'" % n) in coin_def for n in ["비트코인", "이더리움", "솔라나", "리플", "도지코인", "김치프리미엄"]))
    check("실시간 소스 — spTradeQuotes(네이버 index/stock · CNBC .NDX·KRW= · 업비트/앱 WS + 김프) · upbitTickers · spCnbcBatch",
          "async function spTradeQuotes(mode)" in wz and "naverPolling('index', ['KOSPI', 'KOSDAQ'], 3)" in wz
          and "naverPolling('stock', ['005930', '000660'], 3)" in wz and "spCnbcBatch(['.NDX', 'KRW='], 3)" in wz
          and "async function upbitTickers(markets, ct)" in wz and "async function spCnbcBatch(syms, ct)" in wz
          and "upbitTickers(missing.map((m) => m[1]), 3)" in wz and "out.kimchi = { p: prem, pc: prem };" in wz)
    check("4초 갱신 루프 — refreshQuotes() 가 시세만 다시 받아 숫자·등락률·차트 꼬리 갱신(같은 모드 차트 보존)",
          "async function refreshQuotes()" in wz and "r.series = (r.series || []).concat(r.p).slice(-40);" in wz
          and "if (old && old.series && old.series.length) nr.series = old.series;" in wz
          and "setInterval(() => {\n            if (!alive || document.hidden || rig.S.paused) return;" in wz)
    check("구 60초 일괄 갱신 제거 — 60000 간격 트레이딩룸 로드 0",
          "}, 60000); } catch (_) {}" not in wz[ wz.index("function mountTrading("):wz.index("function hgStars(")])
    check("LIVE · HH:MM:SS 칩 — drawTrading 상단 오른쪽 (kstHMS(st.liveAt))",
          "const liveTxt = '● LIVE · ' + kstHMS(st.liveAt);" in wz
          and "if (st.liveAt) {" in wz and "const rx = w * 0.96 - l2;" in wz)
    check("상태 노출 — getState().trading.liveAt · liveN · loaded · rows[].key/last",
          "liveAt: acts.trading.st.liveAt, liveN: acts.trading.st.liveN, loaded: acts.trading.st.loaded" in wz
          and "rows: acts.trading.st.rows.map((r) => ({ key: r.key, name: r.name, p: r.p, pc: r.pc, n: r.series.length, last:" in wz)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브
# ══════════════════════════════════════════════════════════════════════
def worker_live_checks():
    wk, pools, texts, nicks = parse_pools()
    h = http_json(WORKER + "/health")
    check("/health — v1.9.12 · site 4.9.9q · kv true · prayer feats",
          h.get("ok") and h.get("v") == "1.9.12" and h.get("site") == "4.9.9q"
          and "prayer/list" in (h.get("feats") or []), {"v": h.get("v"), "site": h.get("site")})
    d = http_json(WORKER + "/prayer/list?clientId=v499q-verify-" + str(int(time.time())))
    items = d.get("items") or []
    seeds = [x for x in items if str(x.get("id", "")).startswith("ps")]
    real = [x for x in items if not str(x.get("id", "")).startswith("ps")]
    bad_t = [x["text"] for x in seeds if x.get("text") not in texts]
    bad_n = [x["nick"] for x in seeds if x.get("nick") not in nicks]
    check(f"라이브 /prayer/list — 시드 {len(seeds)}개 전부 새 풀 문구·닉 · 풀 밖 0",
          d.get("ok") and len(seeds) >= 15 and not bad_t and not bad_n,
          {"n": len(items), "seeds": len(seeds), "bad_t": bad_t[:2], "bad_n": bad_n[:2]})
    raw_seeds = [x["nick"] for x in seeds if is_raw_nick(x.get("nick"))]
    r_ratio = len(raw_seeds) / max(1, len(seeds))
    check(f"라이브 시드 날것 닉 비율 — {len(raw_seeds)}/{len(seeds)} = {r_ratio * 100:.0f}% (≥ 45%)",
          r_ratio >= 0.45, raw_seeds[:10])
    mun = [x["text"] for x in seeds if not STOCK_RE.search(x.get("text", ""))]
    m_ratio = len(mun) / max(1, len(seeds))
    check(f"라이브 시드 일상 잡담 글 — {len(mun)}/{len(seeds)} = {m_ratio * 100:.0f}% (≥ 35%)", m_ratio >= 0.35, mun[:8])
    check(f"실제 유저 글 보존 — 비시드 {len(real)}개 유지(민준 등)", len(real) >= 1,
          [(x.get("nick"), x.get("text")) for x in real[:3]])
    print("   top:", [(x["nick"], x["text"][:24]) for x in seeds[:8]])


# ══════════════════════════════════════════════════════════════════════
# C) 브라우저 (390×844)
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, expr, ms=15000, step=200):
    for _ in range(max(1, int(ms / step))):
        try:
            if await pg.evaluate(expr):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


def live_truth():
    """네이버·CNBC·업비트에서 지금 값을 직접 받아 화면 숫자와 대조"""
    out = {}
    try:
        idx = proxy_json("https://polling.finance.naver.com/api/realtime/domestic/index/KOSPI,KOSDAQ")
        for d in (idx.get("datas") or []):
            out[("kospi" if d.get("itemCode") == "KOSPI" else "kosdaq")] = float(str(d.get("closePrice")).replace(",", ""))
        stk = proxy_json("https://polling.finance.naver.com/api/realtime/domestic/stock/005930,000660")
        for d in (stk.get("datas") or []):
            out[("samsung" if d.get("itemCode") == "005930" else "hynix")] = float(str(d.get("closePrice")).replace(",", ""))
    except Exception as e:
        out["err_idx"] = repr(e)[:80]
    try:
        u = ("https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=" +
             urllib.parse.quote(".NDX|KRW=", safe="") +
             "&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1")
        j = proxy_json(u)
        for d in (j.get("FormattedQuoteResult", {}).get("FormattedQuote") or []):
            if d.get("symbol") == ".NDX":
                out["ndx"] = float(str(d.get("last")).replace(",", ""))
            if d.get("symbol") == "KRW=":
                out["usdkrw"] = float(str(d.get("last")).replace(",", ""))
    except Exception as e:
        out["err_cnbc"] = repr(e)[:80]
    try:
        up = proxy_json("https://api.upbit.com/v1/ticker?markets=" + urllib.parse.quote("KRW-BTC,KRW-ETH,KRW-SOL,KRW-XRP,KRW-DOGE"))
        for d in up:
            out[d["market"].split("-")[1].lower()] = float(d["trade_price"])
    except Exception as e:
        out["err_upbit"] = repr(e)[:80]
    try:
        y = proxy_json("https://query1.finance.yahoo.com/v8/finance/chart/BTC-USD?range=1d&interval=5m")
        out["gd_btc"] = float(y["chart"]["result"][0]["meta"]["regularMarketPrice"])
    except Exception as e:
        out["err_gd"] = repr(e)[:80]
    return out


TRADING_JS = r"""() => {
  const t = window.__ML_SPACES.getState().trading;
  const cv = document.querySelector('.w480-sp-pane[data-pane="trading"] canvas');
  const r = cv ? cv.getBoundingClientRect() : null;
  return { mode: t.mode, loaded: t.loaded, loading: t.loading, liveAt: t.liveAt, liveN: t.liveN,
    rows: t.rows.map(x => ({ key: x.key, name: x.name, p: x.p, pc: x.pc, n: x.n, last: x.last })),
    cv: r ? { w: Math.round(r.width), h: Math.round(r.height), t: Math.round(r.top) } : null };
}"""


async def run_browser(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))

    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v=4.9.9q&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app|i18n-data|i18n)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "lang=ko&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(800)
    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version })")
    check(f"[{tag}] 버전 — app {ver['app']} · widgets {ver['w']}", ver["app"] == "v4.9.9q" and ver["w"] == "4.9.9q", ver)

    # ── 개미놀이터 → 기도매매 전광판 ───────────────────────────
    await pg.evaluate("() => setNav('extra')")
    oklist = await wait_until(pg, "() => document.querySelectorAll('.w480-pr-item').length >= 15", 20000)
    rows = await pg.evaluate("""() => [...document.querySelectorAll('.w480-pr-item')].map(li => ({
        id: li.getAttribute('data-id') || '',
        nick: ((li.querySelector('.w480-pr-meta b') || {}).textContent || '').replace('🕯️', '').trim(),
        text: ((li.querySelector('.w480-pr-msg') || {}).textContent || '').trim() }))""")
    seeds = [r for r in rows if r["id"].startswith("ps")]
    raw_rows = [r for r in seeds if is_raw_nick(r["nick"])]
    mun_rows = [r for r in seeds if not STOCK_RE.search(r["text"])]
    check(f"[{tag}] 기도매매 전광판 — 목록 {len(rows)}개(시드 {len(seeds)}) · 날것 닉 {len(raw_rows)} · 일상 잡담 글 {len(mun_rows)}",
          oklist and len(rows) >= 15 and len(seeds) >= 12 and len(raw_rows) >= 5 and len(mun_rows) >= 5,
          {"raw": [r["nick"] for r in raw_rows[:8]], "mundane": [r["text"] for r in mun_rows[:5]]})
    check(f"[{tag}] 날것·일상 혼합 노출 — 날것 닉 {len(raw_rows)}/{len(seeds)} · 일상 글 {len(mun_rows)}/{len(seeds)} · 옛 정직 닉 0",
          len(raw_rows) >= 5 and len(mun_rows) >= 5 and not any(r["nick"] in OLD_HONEST_NICKS for r in seeds),
          {"raw_sample": [r["nick"] for r in raw_rows[:10]], "mun_sample": [r["text"] for r in mun_rows[:5]]})

    # 📸 브리프 지정 스크린샷 — 날것 닉·일상 잡담이 보이는 기도 목록
    await pg.evaluate("() => { const el = document.querySelector('.w480-pr-list'); if (el) el.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(700)
    shot = os.path.join(OUT, f"v499q-{tag}-prayer-raw.png")
    await pg.screenshot(path=shot)
    check(f"[{tag}] 스크린샷 — {os.path.basename(shot)} ({os.path.getsize(shot) if os.path.exists(shot) else 0} bytes)",
          os.path.exists(shot) and os.path.getsize(shot) > 20000)

    # ── ↻ 새로고침 — 회전 + 토스트 ─────────────────────────────
    await pg.evaluate("() => document.querySelector('.w480-pr-refresh').scrollIntoView({ block: 'center' })")
    await pg.wait_for_timeout(300)
    await pg.evaluate("() => document.querySelector('.w480-pr-refresh').click()")
    await pg.wait_for_timeout(120)
    spin = await pg.evaluate("() => document.querySelector('.w480-pr-refresh').classList.contains('spinning')")
    anim = await pg.evaluate("() => { const b=document.querySelector('.w480-pr-refresh'); const cs=getComputedStyle(b); return cs.animationName + ' ' + cs.animationDuration; }")
    await pg.wait_for_timeout(900)
    spin_after = await pg.evaluate("() => document.querySelector('.w480-pr-refresh').classList.contains('spinning')")
    toast = await pg.evaluate("() => ({ on: document.getElementById('toast').classList.contains('on'), txt: document.getElementById('toast').textContent })")
    check(f"[{tag}] 전광판 ↻ 클릭 — .spinning 0.6초 회전 (animation '{anim}') · 0.9초 뒤 해제", spin and "w480-spin" in anim and "0.6s" in anim and not spin_after, anim)
    check(f"[{tag}] 전광판 ↻ 완료 토스트 — “{toast['txt']}” (새로 불러왔어요)", toast["on"] and toast["txt"] == "새로 불러왔어요", toast)

    # 실패 토스트 (500 강제)
    async def fail_route(route):
        await route.fulfill(status=500, content_type="application/json", body='{"ok":false,"error":"verify"}')
    await pg.route("**/prayer/list**", fail_route)
    await pg.evaluate("() => document.querySelector('.w480-pr-refresh').click()")
    await pg.wait_for_timeout(120)
    spin2 = await pg.evaluate("() => document.querySelector('.w480-pr-refresh').classList.contains('spinning')")
    ok_fail = await wait_until(pg, "() => { const t=document.getElementById('toast'); return t.classList.contains('on') && t.textContent === '불러오지 못했어요'; }", 6000)
    await pg.unroute("**/prayer/list**", fail_route)
    check(f"[{tag}] 전광판 ↻ 실패(500) — 회전 유지 · 토스트 “불러오지 못했어요”", spin2 and ok_fail)

    # ── 익명 광장 ↻ (대나무숲 위젯 — 지금은 자동 마운트가 아니라 모듈로 직접 붙여 확인) ──
    await pg.evaluate("""() => { window.__bmHost = document.createElement('div'); window.__bmHost.id = 'verifyBmHost';
      document.querySelector('#view-extra .tools').appendChild(window.__bmHost);
      window.__bm = window.ML_V480.mountBamboo(window.__bmHost); }""")
    okbm = await wait_until(pg, "() => !!document.querySelector('.w480-bm-refresh') && document.querySelectorAll('.w480-bm-post').length >= 1", 20000)
    await pg.evaluate("() => document.querySelector('.w480-bm-refresh').scrollIntoView({ block: 'center' })")
    await pg.wait_for_timeout(250)
    await pg.evaluate("() => document.querySelector('.w480-bm-refresh').click()")
    await pg.wait_for_timeout(120)
    spin_bm = await pg.evaluate("() => document.querySelector('.w480-bm-refresh').classList.contains('spinning')")
    anim_bm = await pg.evaluate("() => getComputedStyle(document.querySelector('.w480-bm-refresh')).animationName")
    await pg.wait_for_timeout(900)
    toast_bm = await pg.evaluate("() => ({ on: document.getElementById('toast').classList.contains('on'), txt: document.getElementById('toast').textContent })")
    check(f"[{tag}] 익명 광장 ↻ — .spinning 회전({anim_bm}) + 토스트 “{toast_bm['txt']}”",
          okbm and spin_bm and "w480-spin" in anim_bm and toast_bm["on"] and toast_bm["txt"] == "새로 불러왔어요", toast_bm)
    await pg.evaluate("() => { try { window.__bm.destroy(); } catch (_) {} try { window.__bmHost.remove(); } catch (_) {} }")
    await pg.wait_for_timeout(200)

    # ── 4개국어 토스트 문구 ────────────────────────────────────
    i18n = await pg.evaluate("""() => { const T = window.ML_V480._test.T; const S = window.ML_V480._test.setLang; const out = {};
      ['ko','en','zh','ja'].forEach(l => { S(l); out[l] = [T('refreshed'), T('refreshFail')]; }); S('ko'); return out; }""")
    check(f"[{tag}] 새로고침 토스트 4개국어 — ko/en/zh/ja",
          i18n["ko"] == ["새로 불러왔어요", "불러오지 못했어요"] and i18n["en"] == ["Refreshed", "Could not refresh"]
          and i18n["zh"] == ["已刷新", "刷新失败"] and i18n["ja"] == ["更新しました", "更新できませんでした"], i18n)

    # ── 🖥️ 트레이딩룸 — 주식 모드 ─────────────────────────────
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({ block: 'center' })")
    okst = await wait_until(pg, "() => { const t=window.__ML_SPACES.getState().trading; return t.mode==='stock' && t.loaded===true && t.liveAt>0; }", 45000)
    await pg.wait_for_timeout(600)
    st1 = await pg.evaluate(TRADING_JS)
    truth = live_truth()
    names = [r["name"] for r in st1["rows"]]
    check(f"[{tag}] 트레이딩룸 주식 모드 — 6모니터 {names} · loaded · liveAt",
          okst and st1["mode"] == "stock" and names == ["코스피", "코스닥", "삼성전자", "SK하이닉스", "나스닥100", "원/달러"], names)
    vals = {r["key"]: r["p"] for r in st1["rows"]}
    match = {}
    for k in ["kospi", "kosdaq", "samsung", "hynix", "ndx", "usdkrw"]:
        tv = truth.get(k)
        sv = vals.get(k)
        okk = tv is not None and sv is not None and abs(sv - tv) <= max(abs(tv) * 0.002, 0.01)
        match[k] = (sv, tv, okk)
    check(f"[{tag}] 주식 6모니터 숫자 = 실제 시세(네이버·CNBC) — " + ", ".join(f"{k}:{v[0]}/{v[1]}" for k, v in match.items()),
          all(v[2] for v in match.values()), {k: v for k, v in match.items() if not v[2]})
    pct_ok = all(r["pc"] is not None for r in st1["rows"])
    check(f"[{tag}] 주식 등락률 표시 — " + ", ".join(f"{r['name']} {r['pc']:+.2f}%" for r in st1["rows"] if r["pc"] is not None),
          pct_ok)
    check(f"[{tag}] 주식 미니 차트 — 꼬리 마지막 값 == 현재가 (series n {[r['n'] for r in st1['rows']]})",
          all(abs(r["last"] - r["p"]) < max(abs(r["p"]) * 1e-6, 1e-6) for r in st1["rows"] if r["n"] > 0 and r["p"] == r["p"]),
          [(r["name"], r["last"], r["p"]) for r in st1["rows"] if r["n"] > 0][:3])

    shot_s = os.path.join(OUT, f"v499q-{tag}-trading-stock.png")
    await pg.screenshot(path=shot_s)
    check(f"[{tag}] 스크린샷 — {os.path.basename(shot_s)} ({os.path.getsize(shot_s) if os.path.exists(shot_s) else 0} bytes)",
          os.path.exists(shot_s) and os.path.getsize(shot_s) > 20000)

    # 4초 자동 갱신 — liveN·liveAt 증가 (최대 9초 대기)
    t0 = st1["liveAt"]
    n0 = st1["liveN"]
    ok_tick = await wait_until(pg, f"() => {{ const t=window.__ML_SPACES.getState().trading; return t.mode==='stock' && t.liveN > {n0} && t.liveAt > {t0}; }}", 12000, 300)
    st2 = await pg.evaluate(TRADING_JS)
    check(f"[{tag}] 주식 모드 4초 자동 갱신 — liveN {n0}→{st2['liveN']} · liveAt +{(st2['liveAt'] - t0) / 1000:.1f}s (60초 아님)",
          ok_tick and 2500 <= (st2["liveAt"] - t0) <= 9000, {"dt": st2["liveAt"] - t0, "n": st2["liveN"]})

    # ── 🪙 코인 모드 ───────────────────────────────────────────
    await pg.evaluate("() => document.querySelector('[data-mode=\"coin\"]').click()")
    okc = await wait_until(pg, "() => { const t=window.__ML_SPACES.getState().trading; return t.mode==='coin' && t.loaded===true && t.liveAt>0; }", 45000)
    await pg.wait_for_timeout(700)
    co1 = await pg.evaluate(TRADING_JS)
    truth2 = live_truth()
    cnames = [r["name"] for r in co1["rows"]]
    check(f"[{tag}] 트레이딩룸 코인 모드 — 6모니터 {cnames}", okc and co1["mode"] == "coin"
          and cnames == ["비트코인", "이더리움", "솔라나", "리플", "도지코인", "김치프리미엄"], cnames)
    cvals = {r["key"]: r["p"] for r in co1["rows"]}
    cm = {}
    for k in ["btc", "eth", "sol", "xrp", "doge"]:
        tv = truth2.get(k)
        sv = cvals.get(k)
        cm[k] = (sv, tv, tv is not None and sv is not None and abs(sv - tv) <= abs(tv) * 0.01)
    eks = None
    if all(k in truth2 for k in ("btc", "usdkrw", "gd_btc")) and truth2["gd_btc"] > 0:
        eks = (truth2["btc"] / truth2["usdkrw"] / truth2["gd_btc"] - 1) * 100
    check(f"[{tag}] 코인 5종 숫자 = 업비트 실제 시세 — " + ", ".join(f"{k}:{v[0]}/{v[1]}" for k, v in cm.items()),
          all(v[2] for v in cm.values()), {k: v for k, v in cm.items() if not v[2]})
    kim = cvals.get("kimchi")
    check(f"[{tag}] 김치프리미엄 — 화면 {kim}% · 직접 계산 {eks}% (업비트 BTC ÷ 환율 ÷ 글로벌 BTC - 1)",
          kim is not None and -10 < kim < 20 and (eks is None or abs(kim - eks) <= 0.8),
          {"screen": kim, "calc": eks})

    shot_c = os.path.join(OUT, f"v499q-{tag}-trading-coin.png")
    await pg.screenshot(path=shot_c)
    check(f"[{tag}] 스크린샷 — {os.path.basename(shot_c)} ({os.path.getsize(shot_c) if os.path.exists(shot_c) else 0} bytes)",
          os.path.exists(shot_c) and os.path.getsize(shot_c) > 20000)

    # 코인 모드 자동 갱신 + 차트 꼬리
    c_n0 = co1["liveN"]
    c_t0 = co1["liveAt"]
    ok_ctick = await wait_until(pg, f"() => {{ const t=window.__ML_SPACES.getState().trading; return t.mode==='coin' && t.liveN > {c_n0} && t.liveAt > {c_t0}; }}", 12000, 300)
    co2 = await pg.evaluate(TRADING_JS)
    check(f"[{tag}] 코인 모드 4초 자동 갱신 — liveN {c_n0}→{co2['liveN']} · liveAt +{(co2['liveAt'] - c_t0) / 1000:.1f}s · 차트 꼬리 == 현재가",
          ok_ctick and all(abs(r["last"] - r["p"]) <= max(abs(r["p"]) * 1e-6, 1e-6) for r in co2["rows"] if r["n"] > 0),
          [(r["name"], r["last"], r["p"]) for r in co2["rows"] if r["n"] > 0][:3])

    # 모드 왕복 — 주식으로 돌아와도 시세·차트 유지
    await pg.evaluate("() => document.querySelector('[data-mode=\"stock\"]').click()")
    okb = await wait_until(pg, "() => { const t=window.__ML_SPACES.getState().trading; return t.mode==='stock' && t.loaded===true; }", 45000)
    sb = await pg.evaluate(TRADING_JS)
    check(f"[{tag}] 모드 왕복 — 코인 → 주식 복귀 · 코스피 {sb['rows'][0]['p']} · liveAt 갱신",
          okb and sb["rows"][0]["name"] == "코스피" and sb["rows"][0]["p"] == vals.get("kospi") and sb["liveAt"] > co2["liveAt"] - 1000,
          sb["rows"][0])

    # ── 가로 넘침 · 오류 ───────────────────────────────────────
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(300)
    doc = await pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth })")
    check(f"[{tag}] 가로 넘침 0 ({doc['sw']} ≤ {doc['cw']})", doc["sw"] <= doc["cw"] + 1, doc)
    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    noise = ("CORS", "ERR_", "WebSocket", "429", "upbit", "net::", "Failed to load resource")
    serrs = [e for e in errs if not any(n in e for n in noise)]
    check(f"[{tag}] 사이트 콘솔 오류 0(외부 429·CORS·네트워크 제외)", len(serrs) == 0, serrs[:3])

    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-worker", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    try:
        if not args.skip_static:
            static_checks()
        if not args.skip_worker:
            worker_live_checks()
        if not args.skip_browser:
            base = LIVE
            if args.local:
                httpd = serve(args.dir)
                base = f"http://127.0.0.1:{PORT}/index.html"
            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
                try:
                    await run_browser(b, base, tag)
                finally:
                    await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    print("\n==== PASS %d · FAIL %d ====" % (len(PASS), len(FAIL)))
    if FAIL:
        print("FAILED:")
        for x in FAIL:
            print(" -", x)
    with open(os.path.join(OUT, f"v499q-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.9.9q", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

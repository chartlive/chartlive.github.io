#!/usr/bin/env python3
"""v4.9.7 · 🤪 찐 개미 말투·이상한 닉네임 전면 개편 검수
   — 기도 시드 90종(분노/난폭·엉뚱·현타·절박) · 이상한 닉네임 풀 · 예배당/법당/한강 NPC 이름·말풍선
     + 트레이딩룸 말풍선 + 라이브 개미놀이터 화면 스크린샷(v497-live-real-seed.png)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v497.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v497.py            # 라이브
"""
import argparse
import asyncio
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
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8886

PASS, FAIL = [], []
T0 = time.time()

OLD_CLEAN_TEXTS = [
    "출근길에 마음이 조급해지지 않게 해주세요",
    "잠 못 드는 밤 주님 품에서 쉬게 하소서",
    "아침 커피 한 잔의 여유 감사합니다",
    "오늘도 무사히 출근하게 해주셔서 감사해요",
    "점심 맛있게 먹게 해주세요 감사합니다",
    "밤에 차트 보며 불안해하지 않게 하소서",
    "오늘 하루도 수고했습니다 주님 감사해요",
]
OLD_CLEAN_NICKS = ["민준", "서연맘", "찬양하는 고양이", "동탄개미", "k_trader99", "커피한잔",
                   "새벽의촛불", "은혜받은개미", "보리수", "연꽃향", "야경러버", "치맥중", "산책개미"]
RAW_TEXT_SAMPLES = [
    "세력 양아치들아 내 돈 다 토해내라 진짜",
    "아 내 손가락을 잘라야지 이걸 왜 풀매수했냐 ㅡㅡ",
    "주님 오늘 하한가 맞으면 저 진짜 웁니다 살려주십쇼",
    "공매도 친 놈들 평생 양말 한쪽씩만 없어져라",
    "어제 꿈에 붉은 돼지 두 마리 나왔는데 오늘 상한가 가나요",
    "모니터 끄면 손실 아님 수고하세요",
    "오늘 점심 제육 먹으면 오후장 양전함 반박 안 받음",
    "사장님 저랑 결혼하실래요 대주주 되고 싶어요",
    "지금 고양이한테 매수 버튼 누르게 했는데 기분 쎄함",
    "치킨값 아껴서 물탔는데 치킨 서른 마리 증발함 ㅋ",
    "어머니 죄송합니다 적금 깼습니다 본전만 오게 해주세요",
    "99층 구조대 언제 오나요 겨울이라 춥습니다",
    "뇌동매매 참긴 했는데 손이 떨려서 타자도 못 치겠음",
    "이번 달 카드값만 막게 해주세요 아멘 ㅠㅠ",
    "본전 오면 진짜 계좌 지우고 성실히 일할게요 제발",
]
WEIRD_NICK_SAMPLES = ["손절못하는병걸림", "한강물온도체크중", "제육볶음전문가", "99층주민", "치킨값날림",
                      "세력다나와", "매수버튼고장남", "ㅇㅇ(118.235)", "전세금올인함", "xX존버맨Xx",
                      "물타기장인", "내계좌파란불", "내일은양전이지", "떡상가즈아", "고점판독기",
                      "공매도저격수", "오늘도라면각", "월급루팡개미", "적금깨고옴"]
CH_SAY_SAMPLES = ["아 본전 오면 진짜 판다", "모니터 끄면 수익임", "세력 뭐하냐 일 안하고",
                  "점심 제육 땡기네", "물 한번 더 타?", "아 손가락 묶어놔야지",
                  "라면이나 먹자 ㅠ", "내일 상한가 꿈꿨다"]
OLD_CLEAN_SAY = ["아멘 🙏", "평안한 하루 되세요", "조급함 내려놓기", "오늘도 감사", "차분히 지켜보자"]
NEW_NPC_CH = ["손절못하는병걸림", "제육볶음전문가", "한강물온도체크중", "xX존버맨Xx", "적금깨고옴"]
NEW_NPC_TP = ["99층주민", "물타기장인", "공매도저격수", "오늘도라면각"]
NEW_NPC_HG = ["월급루팡개미", "치킨값날림", "내계좌파란불"]


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:480]) if detail != "" else ""))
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


def http_json(url, body=None, timeout=45, tries=4):
    last = None
    for i in range(tries):
        try:
            data = json.dumps(body).encode("utf-8") if body is not None else None
            req = urllib.request.Request(url, data=data, headers={"user-agent": "ml-verify",
                                                                  "content-type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return json.loads(f.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 401, 404) or i == tries - 1:
                raise
            time.sleep(1.2 + i * 0.8)
    raise last


def parse_worker_pools():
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
    rd = lambda n: open(os.path.join(ROOT, n), encoding="utf-8").read()
    app, js, sw, idx = rd("app.js"), rd("v480_widgets.js"), rd("sw.js"), rd("index.html")
    wk, pools, texts, nicks = parse_worker_pools()

    check("버전 — app.js v4.9.7 · v480_widgets 4.9.7 · sw.js ml-v4.9.7 · index.html ?v=4.9.7 (15곳)",
          "const VERSION = 'v4.9.7';" in app and "const VERSION = '4.9.7';" in js
          and "const VERSION = 'ml-v4.9.7';" in sw
          and idx.count("?v=4.9.7") >= 15 and "?v=4.9.6" not in idx)
    check("워커 — PRAYER_SEED_VER 해시 반영 · /health site 4.9.7",
          "const PRAYER_SEED_VER = 'v497';" in wk
          and "prayerSeedHash('prayer-seed-text-' + PRAYER_SEED_VER + '-' + day + '-' + bucket)" in wk
          and "prayerSeedHash('prayer-seed-nick-' + PRAYER_SEED_VER + '-' + day + '-' + bucket)" in wk
          and "pool.texts[(offT + idx) % pool.texts.length]" in wk
          and "site: '4.9.7'" in wk)
    check(f"기도 시드 풀 — 5시간대 × 18 = 문구 {len(texts)}종(중복 {len(texts) - len(set(texts))}) · 닉네임 {len(nicks)}종(중복 {len(nicks) - len(set(nicks))}) · 35~45종 이상",
          len(pools) == 5 and len(texts) >= 60 and len(set(texts)) == len(texts) and len(nicks) >= 60
          and len(set(nicks)) == len(nicks) and all(len(pools[k][1]) >= 12 for k in pools))
    miss = [x for x in RAW_TEXT_SAMPLES if x not in texts]
    check("찐 개미 문구 — 브리프 예시 15종(분노·엉뚱·현타·절박) 전부 수록", not miss, miss)
    old_left = [x for x in OLD_CLEAN_TEXTS if x in texts or x in wk]
    check("옛 건전/AI 문구 전부 삭제 — '출근길에 마음이 조급…' · '잠 못 드는 밤…' 등 0",
          not old_left and not any(x in wk for x in ("출근길에 마음이 조급해지지 않게", "잠 못 드는 밤 주님 품에서")), old_left)
    miss_n = [x for x in WEIRD_NICK_SAMPLES if x not in nicks]
    check("이상한 닉네임 풀 — 브리프 예시 19종 전부 기도 시드 닉에 수록", not miss_n, miss_n)
    old_nick = [x for x in OLD_CLEAN_NICKS if x in nicks or f"'{x}'" in wk]
    check("뻔한 닉(민준·서연맘·찬양하는 고양이 등) 워커 풀에서 전부 제거", not old_nick, old_nick)

    check("프론트 닉네임 풀 — PLAZA_NICKS · PRAYER_NICKS 에 이상한 닉 대량 반영",
          all(x in js for x in WEIRD_NICK_SAMPLES)
          and "const PLAZA_NICKS = {" in js and "const PRAYER_NICKS = {" in js
          and not any(f"'{x}'" in js for x in ("찬양하는 고양이", "민준", "서연맘", "동탄개미", "k_trader99", "커피한잔")))
    check("NPC 이름 — 예배당 5 · 법당 4 · 한강 3 모두 이상한 닉으로 교체",
          all(f"nick: '{x}'" in js for x in NEW_NPC_CH + NEW_NPC_TP + NEW_NPC_HG))
    miss_s = [x for x in CH_SAY_SAMPLES if x not in js]
    check("예배당 NPC 말풍선 — 브리프 예시 8종 수록 · 옛 점잖은 말풍선 삭제",
          not miss_s and not any(f"'{x}'" in js for x in OLD_CLEAN_SAY), miss_s)
    check("법당·한강 NPC 말풍선 풀(TP_SHORT_SAY·HG_SHORT_SAY) + 3개 월드 maybeNpcBubble 배선",
          "const TP_SHORT_SAY = [" in js and "const HG_SHORT_SAY = [" in js
          and js.count("maybeNpcBubble();") >= 3 and js.count("const npcBubs = W.npcs.map") >= 2 and "npcBubs.push(b)" in js)
    check("트레이딩룸 말풍선 — 찐 개미 톤(아 몰라 풀매수!! 등)",
          "trBuyBub: ['아 몰라 풀매수!!'" in js and "trSellBub: ['손절… 내일 다시 산다 ㅠ'" in js)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 API
# ══════════════════════════════════════════════════════════════════════
def worker_checks():
    wk, pools, texts, nicks = parse_worker_pools()
    h = http_json(WORKER + "/health")
    check("/health — site 4.9.7 · feats prayer/seeds 포함", h.get("ok") and h.get("site") == "4.9.7"
          and "prayer/seeds" in (h.get("feats") or []), {"site": h.get("site"), "v": h.get("v")})
    d = http_json(WORKER + "/prayer/list?clientId=v497-verify-" + str(int(time.time())))
    items = d.get("items") or []
    seeds = [x for x in items if str(x.get("id", "")).startswith("ps")]
    real = [x for x in items if not str(x.get("id", "")).startswith("ps")]
    bad_t = [x["text"] for x in seeds if x.get("text") not in texts]
    bad_n = [x["nick"] for x in seeds if x.get("nick") not in nicks]
    old_t = [x["text"] for x in seeds if x.get("text") in OLD_CLEAN_TEXTS]
    old_n = [x["nick"] for x in seeds if x.get("nick") in OLD_CLEAN_NICKS]
    check(f"라이브 /prayer/list — 시드 {len(seeds)}개 전부 새 풀 문구·새 풀 닉 · 옛 건전 문구/닉 0",
          d.get("ok") and len(seeds) >= 15 and not bad_t and not bad_n and not old_t and not old_n,
          {"n": len(items), "seeds": len(seeds), "bad_t": bad_t[:2], "bad_n": bad_n[:2], "old_n": old_n[:2]})
    check(f"실제 유저 글 보존 — 비시드 {len(real)}개 유지(08:26 테스트 글 등)", len(real) >= 1,
          [(x.get("nick"), x.get("text")) for x in real[:4]])
    check(f"시드 문구·닉 다양성 — 문구 {len(set(x['text'] for x in seeds))}종 · 닉 {len(set(x['nick'] for x in seeds))}종",
          len(set(x["text"] for x in seeds)) >= 12 and len(set(x["nick"] for x in seeds)) >= 12)
    print("   top:", [(x["nick"], x["text"]) for x in seeds[:8]])


# ══════════════════════════════════════════════════════════════════════
# C) 라이브 화면 (390×844)
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, expr, ms=10000):
    try:
        await pg.wait_for_function(expr, timeout=ms)
        return True
    except Exception:
        return False


async def run_browser(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))

    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v=4.9.7&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(700)
    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version })")
    check(f"[{tag}] 버전 — app {ver['app']} · widgets {ver['w']}", ver["app"] == "v4.9.7" and ver["w"] == "4.9.7", ver)

    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(1200)

    oklist = await wait_until(pg, "() => document.querySelectorAll('.w480-pr-item').length >= 15", 15000)
    rows = await pg.evaluate("""() => [...document.querySelectorAll('.w480-pr-item')].map(li => ({
        nick: (li.querySelector('.w480-pr-meta b') || {}).textContent || '',
        text: (li.querySelector('.w480-pr-msg') || {}).textContent || '' }))""")
    rows = [{"nick": r["nick"].replace("✝", "").strip(), "text": r["text"].strip()} for r in rows]
    wk, pools, texts, nicks = parse_worker_pools()
    shown_seed = [r for r in rows if r["text"] in texts]
    bad_rows = [r for r in rows if r["text"] not in texts and r["text"] not in ("익절은 항상 옳다",)]
    old_rows = [r for r in rows if r["text"] in OLD_CLEAN_TEXTS or (r["text"] in texts and r["nick"] in OLD_CLEAN_NICKS)]
    raw_mark = sum(1 for r in shown_seed if re.search(r"본전|세력|손가락|적금|치킨|라면|상한가|ㅠ|ㅡㅡ|모니터|고양이|제육|외인|공매도|기관|꿈", r["text"]))
    check(f"[{tag}] 개미놀이터 기도 목록 — {len(rows)}개 표시 · 새 시드 문구 {len(shown_seed)}개 · 날것 문구 {raw_mark}개",
          oklist and len(rows) >= 15 and len(shown_seed) >= 10 and raw_mark >= 8,
          [(r["nick"], r["text"]) for r in shown_seed[:5]])
    check(f"[{tag}] 옛 건전 시드 문구·뻔한 닉 화면에서 0 (실제 유저 글 제외)", not old_rows,
          old_rows[:3])
    check(f"[{tag}] 이상한 닉네임 화면 노출 — 시드 닉 {len(set(r['nick'] for r in shown_seed))}종",
          len(set(r["nick"] for r in shown_seed)) >= 8 and any(n in nicks for n in (r["nick"] for r in shown_seed)),
          list(dict.fromkeys(r["nick"] for r in shown_seed))[:8])

    # 📸 브리프 지정 스크린샷 — 기도 목록(찐 시드)이 화면에 보이게
    await pg.evaluate("() => { const el = document.querySelector('.w480-pr-list'); if (el) el.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(700)
    shot = os.path.join(OUT, "v497-live-real-seed.png" if tag == "live" else "v497-local-real-seed.png")
    await pg.screenshot(path=shot)
    check(f"[{tag}] 스크린샷 저장 — {os.path.basename(shot)} ({os.path.getsize(shot) if os.path.exists(shot) else 0} bytes)",
          os.path.exists(shot) and os.path.getsize(shot) > 20000)

    # ── 4대 성지 NPC 이름·말풍선 ──
    await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({ block: 'start' })")
    await pg.wait_for_timeout(600)
    okw = await wait_until(pg, "() => !!window.__ML_SPACES", 8000)
    ok3d = await wait_until(pg, "() => !!(window.__ML_PRAYER3D && window.__ML_PRAYER3D.getState().ready)", 30000)
    ch = await pg.evaluate("() => window.__ML_PRAYER3D.getState()")
    ch_names = [n["nick"] for n in ch.get("npcs", [])]
    check(f"[{tag}] ⛪ 예배당 NPC 이름 — {' · '.join(ch_names)}", okw and ok3d and ch_names == NEW_NPC_CH, ch_names)
    okb = await wait_until(pg, "() => window.__ML_PRAYER3D.getState().bubblesOn > 0", 12000)
    bub = await pg.evaluate("() => { const st = window.__ML_PRAYER3D.getState(); const n = st.npcs.find(x => x.bubbleOn); return n ? { nick: n.nick, bubble: n.bubble } : null; }")
    wjs_txt = open(os.path.join(ROOT, "v480_widgets.js"), encoding="utf-8").read()
    ch_pool = re.findall(r"'([^']*)'", (re.search(r"const CH_SHORT_SAY = \[(.*?)\];", wjs_txt, re.S) or [None, ""])[1])
    check(f"[{tag}] ⛪ 예배당 NPC 말풍선 — {bub['nick'] if bub else '-'}: “{bub['bubble'] if bub else '-'}”",
          okb and bub and bub["bubble"] in ch_pool, bub)

    await pg.evaluate("() => window.__ML_SPACES.switchTo('temple')")
    await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({ block: 'start' })")
    okt = await wait_until(pg, "() => !!(window.__ML_TEMPLE3D && window.__ML_TEMPLE3D.getState().ready)", 30000)
    await pg.wait_for_timeout(500)
    tp = await pg.evaluate("() => window.__ML_TEMPLE3D.getState()")
    tp_names = [n["nick"] for n in tp.get("npcs", [])]
    check(f"[{tag}] ☸️ 법당 NPC 이름 — {' · '.join(tp_names)}", okt and tp_names == NEW_NPC_TP, tp_names)
    okb2 = await wait_until(pg, "() => window.__ML_TEMPLE3D.getState().bubblesOn > 0", 12000)
    bub2 = await pg.evaluate("() => { const st = window.__ML_TEMPLE3D.getState(); const n = st.npcs.find(x => x.bubbleOn); return n ? { nick: n.nick, bubble: n.bubble } : null; }")
    tp_pool = re.findall(r"'([^']*)'", (re.search(r"const TP_SHORT_SAY = \[(.*?)\];", wjs_txt, re.S) or [None, ""])[1])
    check(f"[{tag}] ☸️ 법당 NPC 말풍선 — {bub2['nick'] if bub2 else '-'}: “{bub2['bubble'] if bub2 else '-'}”",
          okb2 and bub2 and bub2["bubble"] in tp_pool, bub2)
    await pg.screenshot(path=os.path.join(OUT, f"v497-{tag}-temple-npc.png"))

    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.wait_for_timeout(700)
    await pg.locator('[data-tr="buy"]').click()
    await pg.wait_for_timeout(600)
    trb = await pg.evaluate("() => ({ act: window.__ML_SPACES.getState().trading.act, bub: window.ML_V480._test.T('trBuyBub') })")
    check(f"[{tag}] 🖥️ 트레이딩룸 말풍선 — 풀매수! → “{trb['bub']}”",
          trb["act"] == "cheer" and trb["bub"] == "아 몰라 풀매수!!", trb)

    await pg.evaluate("() => window.__ML_SPACES.switchTo('hangang')")
    okh = await wait_until(pg, "() => !!(window.__ML_HANGANG3D && window.__ML_HANGANG3D.getState().ready)", 30000)
    await pg.wait_for_timeout(500)
    hg = await pg.evaluate("() => window.__ML_HANGANG3D.getState()")
    hg_names = [n["nick"] for n in hg.get("npcs", [])]
    check(f"[{tag}] 🌉 한강 NPC 이름 — {' · '.join(hg_names)}", okh and hg_names == NEW_NPC_HG, hg_names)
    okb3 = await wait_until(pg, "() => window.__ML_HANGANG3D.getState().bubblesOn > 0", 12000)
    bub3 = await pg.evaluate("() => { const st = window.__ML_HANGANG3D.getState(); const n = st.npcs.find(x => x.bubbleOn); return n ? { nick: n.nick, bubble: n.bubble } : null; }")
    hg_pool = re.findall(r"'([^']*)'", (re.search(r"const HG_SHORT_SAY = \[(.*?)\];", wjs_txt, re.S) or [None, ""])[1])
    check(f"[{tag}] 🌉 한강 NPC 말풍선 — {bub3['nick'] if bub3 else '-'}: “{bub3['bubble'] if bub3 else '-'}”",
          okb3 and bub3 and bub3["bubble"] in hg_pool, bub3)
    await pg.screenshot(path=os.path.join(OUT, f"v497-{tag}-hangang-npc.png"))

    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(300)
    noise = ("CORS", "ERR_", "WebSocket", "429", "upbit", "api.upbit.com", "net::")
    check(f"[{tag}] 콘솔 오류 없음(pageerror {len(perr)} · console {len(errs)})",
          not perr and not [e for e in errs if not any(n in e for n in noise)], {"perr": perr[:2], "errs": errs[:2]})
    await ctx.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-worker", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
        if not args.skip_static:
            static_checks()
        if not args.skip_worker:
            worker_checks()
        if not args.skip_browser:
            tag = "local" if args.local else "live"
            base = LIVE
            if args.local:
                httpd = serve(ROOT)
                base = f"http://127.0.0.1:{PORT}/index.html"
            async def run():
                async with async_playwright() as p:
                    b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
                    await run_browser(b, base, tag)
                    await b.close()
            asyncio.run(run())
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.7", "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    with open(os.path.join(OUT, "v497-report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    main()

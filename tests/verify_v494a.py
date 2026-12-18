#!/usr/bin/env python3
"""v4.9.4a 검수 — 🕊️ 성령강림·🎵 찬양·🔔 아멘 종 · 📜 오늘의 말씀 뽑기 · ⏳ 뇌동 브레이크 4상황+방어 배지
· 🙏 기도 시드 15~45분 간격+아멘 자연 성장 · 💥 청산맵 세로 막대 + 기본 접힘 · NPC 말풍선 한 명만·12~25초·담백한 말투

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v494a.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v494a.py          # 라이브
"""
import argparse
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
from datetime import datetime, timezone, timedelta

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8857

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:460]) if detail != "" else ""))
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


def http_json(url):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify"})
    with urllib.request.urlopen(req, timeout=20) as f:
        return json.loads(f.read().decode("utf-8"))


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    wjs, wcss, wkr = rd("v480_widgets.js"), rd("v480_widgets.css"), rd("worker/index.js")

    check("v480_widgets.js — VERSION 4.9.4", "const VERSION = '4.9.4';" in wjs)

    # 1) 성령강림 + 찬양 + 아멘 종
    check("예배당 컨트롤 바 6버튼 — 앉기·무릎·할렐루야 + 🎵 찬양(sing) + 🕊️ 성령강림(holy) + 🔔 아멘 종(bell)",
          all(x in wjs for x in ('data-act="sit"', 'data-act="kneel"', 'data-act="praise"',
                                 'data-act="sing"', 'data-act="holy"', 'data-act="bell"'))
          and "grid-template-columns:repeat(3, minmax(0,1fr))" in wcss)
    check("🎵 찬양 — 리드미컬 몸·팔 흔들기(2D/3D singWave) + 머리 위 '♪ 찬양해요' 말풍선",
          wjs.count("const singWave = Math.sin(t * 4.2 + ph);") >= 2
          and "singL = (0.7 + 0.42 * singWave) * sg, singR = (0.7 - 0.42 * singWave) * sg;" in wjs
          and "♪ 찬양해요" in wjs and "w480-pr-bub-sing" in wjs and "w480-pr-bub-sing" in wcss
          and "const showSing = player.act === 'sing' && !W.praying;" in wjs)
    check("🕊️ 성령강림 3D — 금빛·백색 빛기둥(외곽+백색 핵) · 하얀 비둘기 · 성령의 불꽃(머리 위) · 금빛 입자",
          all(x in wjs for x in ("holyPillarMat", "holyCoreMat", "const dove = new THREE.Group()",
                                 "doveWingL", "const flame = new THREE.Group()", "flOuterMat", "rg.flame.visible = holy > 0.05;",
                                 "W.holyAcc += dt * 22;")))
    check("🕊️ 성령강림 2D 폴백 — 빛기둥·빛무리·비둘기·불꽃 모두 그려짐",
          all(x in wjs for x in ("천장→강단·성도 위로 쏟아지는 환한 금빛·백색 빛기둥", "하얀 비둘기(빛을 타고 내려와 머묾)",
                                 "머리 위 따뜻한 금빛 불꽃(성령의 불꽃)")))
    check("🔔 아멘 종 — 은은한 종소리(Web Audio) + 예배당 바닥 금빛 파동(3D 링 2겹 · 2D 타원)",
          "function chPlayBell()" in wjs and "bellRings" in wjs and "W.bellT = W.time;" in wjs
          and "const br = new THREE.Mesh(new THREE.RingGeometry(0.94, 1.0, 56)" in wjs
          and "아멘 종 바닥 금빛 파동" in wjs)
    check("Web Audio 0원 파이프오르간 화음 + 🔊/🔇 음소거 토글(store('churchMuted'))",
          "function chPlayOrgan()" in wjs and "const freqs = [130.81, 196.00, 261.63, 329.63, 392.00, 523.25];" in wjs
          and 'class="w480-pr-mutebtn"' in wjs and "store('churchMuted'" in wjs and ".w480-pr-mutebtn{" in wcss
          and "chPlayOrgan();" in wjs and "chPlayBell();" in wjs)
    check("성령강림·종 — 일반 뷰·전체화면·📷 캡처 공통(같은 view.render/snap 사용 · fs 전용 숨김 없음)",
          "snap() { try { api.render(); } catch (_) {} return " in wjs
          and "rg.flame.visible = holy > 0.05;" in wjs and "W.holy > 0.01" in wjs)

    # 2) 오늘의 말씀 뽑기
    m = re.search(r"const VERSES = \[(.*?)\n  \];", wjs, re.S)
    n_verses = len(re.findall(r"\{ ref: '", m.group(1))) if m else 0
    check("📜 오늘의 말씀 뽑기 — 정통 개신교 구절 30선+ (장절·본문·묵상 한 줄)", n_verses >= 30, f"verses={n_verses}")
    check("📜 말씀 카드 — 1080px 다크&골드 PNG(verseCardCanvas · capBase 432×2.5) · openWidgetCap 공유",
          "function verseCardCanvas(v)" in wjs and "capBase(W, H)" in wjs and "openWidgetCap(out.cv, out.name, out.text);" in wjs
          and "'market-live-verse-' + kstYmdCompact()" in wjs and "function mountVerse(container, ctx)" in wjs)
    check("v4.9.5c — 📜 오늘의 말씀 뽑기는 ⛪ 예배당 공간 안(.w480-sp-vs-slot), 개미놀이터는 기도예배당 → 뇌동 브레이크 → 사주",
          '<div class="w480-pr-church w480-pr-church-flat"></div><div class="w480-sp-vs-slot"></div>' in wjs
          and "const kids = [mountPrayer(root, ctx), mountBrake(root, ctx), mountSaju(root, ctx)];" in wjs)
    check("말씀 카드 버튼 — 📷 말씀 카드 저장/공유 · 다시 뽑기 · 금빛 카드 UI",
          "w480-vs-cap" in wjs and "w480-vs-again" in wjs and ".w480-vs-card{" in wcss)

    # 3) 뇌동매매 브레이크
    m2 = re.search(r"const BRAKE_SITS = \[(.*?)\n  \];\n  const BRAKE_GRADES", wjs, re.S)
    sits_blob = m2.group(1) if m2 else ""
    check("⏳ 뇌동 브레이크 4상황 버튼 — 🚀 급등 추격매수 · 😭 패닉 손절 · 🔥 본전 물타기 · ⚡ 복수매매",
          all(x in sits_blob for x in ("key: 'rush'", "key: 'panic'", "key: 'avg'", "key: 'revenge'"))
          and sits_blob.count("msgs: [") == 4 and sits_blob.count("['") >= 20)
    check("⏳ 상황별 촌철살인 팩트 폭격 — 상황 메시지 풀에서만 노출 + 5초마다 교체",
          "const msgs = curSit ? curSit.msgs : BRAKE_MSGS;" in wjs and "if (left === 5) msgEl.textContent = pickMsg();" in wjs)
    check("🛡️ 오늘 뇌동 방어 카운트 + 멘탈 등급 배지 상승(1·3·5·8·12회) + store('brake.stats')",
          "brGrade1: ['냉정 입문'" in wjs and "brGrade2: ['참을 줄 아는 개미'" in wjs
          and "brGrade3: ['멘탈 강철개미'" in wjs and "min: 1, key: 'brGrade1'" in wjs
          and "min: 3, key: 'brGrade2'" in wjs and "min: 12, key: 'brGrade5'" in wjs
          and "store('brake.stats'" in wjs)
    check("📷 배지 카드 공유 — brakeBadgeCanvas 1080px 다크&골드 PNG(등급·오늘 방어 횟수·상황·문구)",
          "function brakeBadgeCanvas(info)" in wjs and "brakeBadgeCanvas(info)" in wjs
          and "'market-live-brake-badge-'" in wjs and "brBadgeCap" in wjs
          and ".w480-br-badgebtn{" in wcss)

    # 4) 기도 시드
    pools = re.search(r"const PRAYER_SEED_POOLS = \{(.*?)\n\};\nfunction prayerSeedHash", wkr, re.S)
    pool_txt = pools.group(1) if pools else ""
    n_texts = len(re.findall(r"^\s{6}'.+',\s*$", pool_txt, re.M))
    check("기도 시드 — 15~45분 불규칙 간격(결정적 해시) 이벤트 스케줄 + 하루 단위 15·45분 상수",
          "const PRAYER_SEED_MIN_GAP = 15 * 60 * 1000;" in wkr and "const PRAYER_SEED_MAX_GAP = 45 * 60 * 1000;" in wkr
          and "function prayerSeedEvents(fromMs, toMs)" in wkr and "prayerSeedDayStart" in wkr
          and "PRAYER_SEED_SLOT" not in wkr)
    check("기도 시드 풀 — 시간대별 5풀(새벽·아침·낮·저녁·밤) 구어체 기도 60종+ · 닉네임 40종+",
          n_texts >= 60 and all(k in wkr for k in ("dawn:", "morn:", "day:", "eve:", "night:"))
          and len(re.findall(r"nicks: \[", pool_txt)) == 5, f"texts={n_texts}")
    check("시드 아멘 자연 성장 곡선 — 경과 시간(분)에 따라 글마다 제각각 1 → 3 → 7 → 14…",
          "function prayerSeedAmen(ts, now)" in wkr and "Math.floor(Math.sqrt(mins) * 0.78 * f)" in wkr
          and "s.amen = prayerSeedAmen(ts, now);" in wkr and "const nSeed = sd.amen + Object.keys(bucket).length;" in wkr)
    check("시드 id = 'ps' + 이벤트 시각(36진수) · 실제 스케줄 이벤트만 인정",
          "id: 'ps' + ts.toString(36)" in wkr and "if (!prayerSeedEvents(ts, ts + 1).length) return null;" in wkr)

    # 5) 청산맵
    check("청산맵 — 기본 접힘 #w480LiqHost(fold 기본 true · 명시적 펼침 store('liq.fold') false 만 기억)",
          "let fold = store('liq.fold') !== false;" in wjs and "root.classList.toggle('fold', fold);" in wjs)
    check("청산맵 — 코인글래스 스타일 세로 막대: X=가격(왼쪽 저가→현재가→오른쪽 고가), Y=청산 물량($) · 롱=빨강(왼쪽)·숏=초록(오른쪽) · 누적 곡선",
          "코인글래스 스타일 세로 막대 — X=가격" in wjs and "const xOf = (p) => x0 + (p + range) / (range * 2) * plotW;" in wjs
          and "const sideOf = (b) => {" in wjs and "below: mid < 0, v: mid < 0 ? l : s" in wjs
          and "g.fillStyle = sd.below ? LONG : SHORT;" in wjs
          and "누적 청산 곡선 — 저가(왼쪽)부터" in wjs and "accC += sideOf(b).v;" in wjs
          and "liqLegendCum" in wjs and "liqCardLegLong" in wjs)
    check("청산맵 캡처에도 새 세로 막대 차트 그대로 반영(캔버스 이미지 · liqCardCanvas)",
          "g.drawImage(mapCv, 0, 0, mapCv.width, mapCv.height, PAD + 6, mapTop + 6, inner - 12, mapH);" in wjs
          and "liqCardCanvas(data, sym, cvEl)" in wjs)

    # 6) NPC 말풍선 (스티어링)
    check("NPC 말풍선 — 한 번에 최대 1명만 · 12~25초 간격 · 상태 전환 시 말풍선 제거(짧고 담백한 말투)",
          "if (n.bubbleOn) return;" in wjs and "W.bubbleNext = n.bubbleUntil + 9.4 + Math.random() * 11.2;" in wjs
          and "n.dir = Math.PI; npcSay(n);" not in wjs
          and "const CH_SHORT_SAY = [" in wjs and "'아멘 🙏'" in wjs and "'평안한 하루 되세요'" in wjs
          and "'조급함 내려놓기'" in wjs and "maybeNpcBubble();" in wjs)


# ══════════════════════════════════════════════════════════════════════
# B) 브라우저 검사 (390×844)
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, js, timeout=15000, step=150, arg=None):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js, arg):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def get_state(pg):
    return await pg.evaluate("() => window.__ML_PRAYER3D.getState()")


async def cap_info(pg):
    return await pg.evaluate("""() => {
      const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg');
      if (!m || m.hidden || !i) return null;
      const cv = (typeof CAP !== 'undefined' && CAP.items && CAP.items[0] && CAP.items[0].canvas) || null;
      let px = null;
      if (cv && cv.width > 0) {
        const tw = 270, th = Math.max(1, Math.round(cv.height * tw / cv.width));
        const t = document.createElement('canvas'); t.width = tw; t.height = th;
        const x = t.getContext('2d'); x.drawImage(cv, 0, 0, tw, th);
        const d = x.getImageData(0, 0, tw, th).data;
        let sum = 0, nz = 0, gold = 0, warm = 0;
        for (let k = 0; k < d.length; k += 4) {
          const r = d[k], g = d[k+1], b = d[k+2], l = (r + g + b) / 3;
          sum += l; if (l > 28) nz++;
          if (r > 120 && g > 90 && r > b + 25) gold++;
          if (r > b + 12 && r > 55) warm++;
        }
        px = { w: cv.width, h: cv.height, avg: Math.round(sum / (d.length / 4)), nz, gold, warm, tw, th };
      }
      return {
        vis: !m.hidden, z: getComputedStyle(m).zIndex, w: i.naturalWidth, h: i.naturalHeight,
        text: (typeof CAP !== 'undefined' ? (CAP.text || '') : ''),
        name: (typeof CAP !== 'undefined' ? (CAP.name || '') : ''),
        meta: (document.querySelector('#capMeta') || {}).innerText || '', px,
        inModal: !!(document.elementFromPoint(innerWidth / 2, innerHeight / 2) || {}).closest && !!document.elementFromPoint(innerWidth / 2, innerHeight / 2).closest('#capModal'),
      };
    }""")


async def save_card(pg, path):
    data_url = await pg.evaluate("""() => {
      const cv = (typeof CAP !== 'undefined' && CAP.items && CAP.items[0] && CAP.items[0].canvas) || null;
      return cv ? cv.toDataURL('image/png') : '';
    }""")
    if data_url and "," in data_url:
        with open(path, "wb") as f:
            f.write(base64.b64decode(data_url.split(",", 1)[1]))
        return True
    return False


async def close_cap(pg):
    await pg.evaluate("() => { const c = document.querySelector('#capClose'); if (c) c.click(); }")
    await wait_until(pg, "() => { const m = document.querySelector('#capModal'); return !m || m.hidden; }", 4000)


async def canvas_px(pg):
    return await pg.evaluate("""() => {
      const c = document.querySelector('.w480-pr-cv');
      if (!c) return null;
      const t = document.createElement('canvas'); t.width = 180; t.height = 135;
      const x = t.getContext('2d'); x.drawImage(c, 0, 0, 180, 135);
      const d = x.getImageData(0, 0, 180, 135).data;
      let sum = 0, bright = 0, gold = 0, white = 0, nz = 0, warm = 0;
      for (let i = 0; i < d.length; i += 4) {
        const r = d[i], g = d[i+1], b = d[i+2], l = (r + g + b) / 3;
        sum += l; if (l > 24) nz++;
        if (l > 150) bright++;
        if (r > 170 && g > 130 && r > b + 20) gold++;
        if (r > 210 && g > 190 && b > 150) white++;
        if (r > b + 10 && r > 55) warm++;
      }
      return { w: c.width, h: c.height, avg: Math.round(sum / (d.length / 4)), bright, gold, white, warm, nz };
    }""")


async def run_browser(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr, bad_resp = [], [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    pg.on("response", lambda r: bad_resp.append((r.status, r.url[:110])) if r.status >= 400 else None)

    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v=4.9.4a&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(500)

    # ── 0) dict 무결성
    bad = await pg.evaluate("""() => { const L = window.ML_V480 && window.ML_V480._test && window.ML_V480._test.L; if (!L) return 'noL';
      return Object.keys(L).filter(k => !Array.isArray(L[k]) || L[k].length !== 4); }""")
    check(f"[{tag}] i18n 4개국어 사전 — 전 키 4언어 완비(빈 항목 0)", bad == [], bad if bad != [] else f"{await pg.evaluate('() => Object.keys(window.ML_V480._test.L).length')} keys")

    # ── 1) 개미놀이터 구성
    ok = await wait_until(pg, "() => !!document.querySelector('.w480-pr .w480-pr-church')", 10000)
    org = await pg.evaluate("""() => {
      const pz = document.querySelector('.w480-plaza');
      const kids = pz ? [...pz.children] : [];
      const cls = (c) => ['w480-pr', 'w480-vs', 'w480-brake', 'w480-saju'].find(k => c.classList.contains(k)) || c.className;
      return {
        order: kids.map(cls),
        pr: !!pz.querySelector('.w480-pr'), vs: !!pz.querySelector('.w480-vs'), br: !!pz.querySelector('.w480-brake'), sj: !!pz.querySelector('.w480-saju'),
        vsPane: (pz.querySelector('.w480-vs') && pz.querySelector('.w480-vs').closest('[data-pane]')) ? pz.querySelector('.w480-vs').closest('[data-pane]').getAttribute('data-pane') : '',
        vsMedText: (pz.querySelector('.w480-vs-empty p') || {}).textContent || '',
      };
    }""")
    check(f"[{tag}] 개미놀이터 — 기도(예배당) → ⏳ 뇌동 브레이크 → 🔮 사주(3카드) · 📜 말씀 뽑기는 예배당 안",
          ok and org["order"] == ["w480-pr", "w480-brake", "w480-saju"] and all([org["pr"], org["vs"], org["br"], org["sj"]])
          and org["vsPane"] == "church", org)

    okr = await wait_until(pg, "() => !!(window.__ML_PRAYER3D && window.__ML_PRAYER3D.getState().ready)", 30000)
    st0 = await get_state(pg) if okr else {}
    check(f"[{tag}] Three.js WebGL 3D 예배당 준비(mode=webgl)", okr and st0.get("mode") == "webgl", {"mode": st0.get("mode")})

    # 컨트롤 바
    ctl = await pg.evaluate("""() => {
      const btns = [...document.querySelectorAll('.w480-pr-ctl .w480-actbtn')];
      return { n: btns.length, acts: btns.map(b => b.getAttribute('data-act')), texts: btns.map(b => b.textContent.trim()),
               cols: getComputedStyle(document.querySelector('.w480-pr-ctl')).gridTemplateColumns.split(' ').length,
               mute: !!document.querySelector('.w480-pr-mutebtn'), muteTxt: (document.querySelector('.w480-pr-mutebtn') || {}).textContent || '' };
    }""")
    check(f"[{tag}] 예배당 컨트롤 바 — 6버튼(3열×2행) 🪑·🙏·🙌·🎵 찬양·🕊️ 성령강림·🔔 아멘 종 + 🔊 음소거 버튼",
          ctl["n"] == 6 and ctl["acts"] == ["sit", "kneel", "praise", "sing", "holy", "bell"] and ctl["cols"] == 3
          and all(k in " ".join(ctl["texts"]) for k in ("찬양", "성령강림", "아멘 종")) and ctl["mute"] and ctl["muteTxt"] == "🔊", ctl)

    # ── 2) NPC 말풍선 (한 명만·12~25초 간격·짧은 말투·사라짐) ──
    with open(os.path.join(ROOT, "v480_widgets.js"), "r", encoding="utf-8") as _f:
        _wjs = _f.read()
    _m = re.search(r"const CH_SHORT_SAY = \[(.*?)\];", _wjs, re.S)
    short_set = set(re.findall(r"'([^']+)'", _m.group(1))) if _m else set()
    samples = []
    t_start = time.time()
    bubble_events = []
    last_shown_at = None
    max_on = 0
    on_durations = []
    cur_on_start = None
    while time.time() - t_start < 34:
        s = await pg.evaluate("""() => { const st = window.__ML_PRAYER3D.getState();
          const on = st.npcs.filter(n => n.bubbleOn);
          return { t: st.time, shownAt: st.bubbleShownAt, next: st.bubbleNext, on: on.map(n => n.bubble), n: on.length, bubblesOn: st.bubblesOn }; }""")
        now = time.time() - t_start
        if s["shownAt"] is not None and s["shownAt"] > 0 and s["shownAt"] != last_shown_at:
            last_shown_at = s["shownAt"]
            bubble_events.append({"wall": round(now, 2), "t": s["t"], "txt": (s["on"][0] if s["on"] else ""),
                                  "n": s["n"]})
        max_on = max(max_on, s["n"], s["bubblesOn"])
        if s["on"] and cur_on_start is None:
            cur_on_start = s["t"]
        if not s["on"] and cur_on_start is not None:
            on_durations.append(round(s["t"] - cur_on_start, 2)); cur_on_start = None
        samples.append(s)
        if len(bubble_events) >= 2:
            # 두 번째 말풍선이 사라지는 것까지 보고 종료
            if not s["on"] and cur_on_start is None and on_durations:
                break
        await pg.wait_for_timeout(140)
    # 이벤트별 텍스트 — shownAt 시점 샘플에 텍스트가 아직 안 잡혔으면 다음 샘플에서 보충
    for ev in bubble_events:
        if not ev["txt"]:
            for sm in samples:
                if abs(sm["t"] - ev["t"]) < 0.6 and sm["on"]:
                    ev["txt"] = sm["on"][0]; break
    texts = [e["txt"] for e in bubble_events if e["txt"]]
    t_gaps = [round(bubble_events[i]["t"] - bubble_events[i-1]["t"], 1) for i in range(1, len(bubble_events))]
    check(f"[{tag}] NPC 말풍선 — 관찰 {round(samples[-1]['t'] if samples else 0,1)}초 동안 한 번에 최대 1명만(max={max_on}) · {len(bubble_events)}회 표출",
          max_on <= 1 and len(bubble_events) >= 1, {"events": bubble_events, "max_on": max_on})
    check(f"[{tag}] NPC 말풍선 간격 12~25초(실측 {t_gaps}) — 2회 이상 표출 · 자동 소멸",
          (len(bubble_events) >= 2 and all(11 <= g <= 27 for g in t_gaps)) and len(on_durations) >= 1
          and all(2.0 <= d <= 4.6 for d in on_durations),
          {"gaps_s": t_gaps, "durations_s": on_durations[:4], "events": len(bubble_events)})
    check(f"[{tag}] NPC 말풍선 문구 — 길고 봇 같은 기도문이 아니라 짧고 담백한 한국어 한마디(내장 풀 문구만)",
          len(texts) >= 1 and all(len(t) <= 14 and t in short_set for t in texts), {"texts": texts, "pool": len(short_set)})

    # ── 3) 🎵 찬양 ──
    await pg.locator('.w480-pr-church').scroll_into_view_if_needed()
    await pg.wait_for_timeout(250)
    await pg.locator('.w480-pr-ctl [data-act="sing"]').click()
    okS = await wait_until(pg, "() => window.__ML_PRAYER3D.getState().player.act === 'sing' && window.__ML_PRAYER3D.getState().player.sing > 0.6", 3000)
    sing = await pg.evaluate("""() => { const st = window.__ML_PRAYER3D.getState();
      const b = document.querySelector('.w480-pr-bub-sing'); const r = b ? b.getBoundingClientRect() : null;
      return { act: st.player.act, sing: st.player.sing, on: !!(b && b.classList.contains('on')), txt: b ? b.textContent : '',
               btnOn: document.querySelector('.w480-pr-ctl [data-act="sing"]').classList.contains('on'),
               vis: !!(b && getComputedStyle(b).opacity !== '0' && r && r.width > 0), r: r ? {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width)} : null }; }""")
    check(f"[{tag}] 🎵 찬양 — 리드미컬 몸·팔 흔들기(act=sing · sing>0.6) + 머리 위 '♪ 찬양해요' 말풍선 표시 · 버튼 ON",
          okS and sing["on"] and "♪ 찬양해요" in sing["txt"] and sing["vis"] and sing["btnOn"], sing)
    shot_sing = os.path.join(OUT, f"v494-{tag}-sing.png")
    await pg.screenshot(path=shot_sing)
    print("SHOT=" + shot_sing)
    await pg.locator('.w480-pr-ctl [data-act="sing"]').click()
    okS2 = await wait_until(pg, "() => window.__ML_PRAYER3D.getState().player.act === '' && !document.querySelector('.w480-pr-bub-sing').classList.contains('on')", 3000)
    check(f"[{tag}] 🎵 찬양 토글 해제 — 말풍선 사라짐", okS2)

    # ── 4) 🕊️ 성령강림 ──
    px_before = await canvas_px(pg)
    stb = await get_state(pg)
    await pg.locator('.w480-pr-ctl [data-act="holy"]').click()
    okH = await wait_until(pg, "() => { const s = window.__ML_PRAYER3D.getState(); return s.holyOn && s.holy > 0.45; }", 3000)
    await pg.wait_for_timeout(1500)
    stH = await get_state(pg)
    px_after = await canvas_px(pg)
    holy_ui = await pg.evaluate("""() => {
      const btn = document.querySelector('.w480-pr-ctl [data-act="holy"]');
      return { on: btn.classList.contains('on'), pressed: btn.getAttribute('aria-pressed') };
    }""")
    check(f"[{tag}] 🕊️ 성령강림 — holyOn·holy 점등(holy={stH.get('holy')}) · 버튼 ON · 금빛 입자 증가({stb.get('particles')}→{stH.get('particles')})",
          okH and stH.get("holyOn") and stH.get("holy", 0) > 0.6 and holy_ui["on"] and holy_ui["pressed"] == "true"
          and stH.get("particles", 0) > stb.get("particles", 0) + 5, stH.get("holy"))
    check(f"[{tag}] 🕊️ 성령강림 픽셀 — 빛기둥·비둘기·불꽃으로 밝은 금빛·백색 픽셀 급증(bright {px_before['bright']}→{px_after['bright']} · white {px_before['white']}→{px_after['white']} · avg {px_before['avg']}→{px_after['avg']})",
          px_after["bright"] > px_before["bright"] + 200 and px_after["white"] > px_before["white"] and px_after["avg"] > px_before["avg"] + 2,
          {"before": px_before, "after": px_after})
    shot = os.path.join(OUT, f"v494-{tag}-pentecost.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    # 성령강림 중 📷 캡처 → 밝은 금빛 카드
    await pg.locator('.w480-pr-capbtn').click()
    okc = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth > 0; }", 8000)
    cih = await cap_info(pg) if okc else None
    check(f"[{tag}] 🕊️ 성령강림 중 📷 캡처 — 1080px 다크&골드 카드에 빛기둥·비둘기·불꽃 장면 그대로(밝은 픽셀)",
          bool(cih) and cih["px"] and cih["px"]["w"] == 1080 and cih["px"]["avg"] > 18 and cih["px"]["gold"] > 150
          and "market-live-chapel" in cih["name"], cih and {"w": cih["px"]["w"], "avg": cih["px"]["avg"], "gold": cih["px"]["gold"], "name": cih["name"]})
    await save_card(pg, os.path.join(OUT, f"v494-{tag}-pentecost-card.png"))
    await close_cap(pg)

    # 🔊/🔇 음소거 토글
    await pg.locator('.w480-pr-mutebtn').click()
    m1 = await pg.evaluate("() => ({ m: window.__ML_PRAYER3D.getState().muted, t: document.querySelector('.w480-pr-mutebtn').textContent, p: document.querySelector('.w480-pr-mutebtn').getAttribute('aria-pressed') })")
    await pg.locator('.w480-pr-mutebtn').click()
    m2 = await pg.evaluate("() => ({ m: window.__ML_PRAYER3D.getState().muted, t: document.querySelector('.w480-pr-mutebtn').textContent })")
    check(f"[{tag}] 🔊/🔇 음소거 토글 — 🔇 + muted=true 저장 → 다시 🔊 muted=false",
          m1["m"] is True and m1["t"] == "🔇" and m1["p"] == "true" and m2["m"] is False and m2["t"] == "🔊", [m1, m2])

    # ✕ 전체화면에서도 새 버튼·음소거 보임
    await pg.locator('.w480-pr-fsbtn').click()
    okfs = await wait_until(pg, "() => window.__ML_PRAYER3D.getState().isFull === true", 3000)
    fs = await pg.evaluate("""() => { const c = document.querySelector('.w480-pr-church'); const r = c.getBoundingClientRect();
      return { fs: c.classList.contains('fs'), btns: c.querySelectorAll('.w480-pr-ctl .w480-actbtn').length,
               muteVis: !!document.querySelector('.w480-pr-mutebtn') && document.querySelector('.w480-pr-mutebtn').getBoundingClientRect().width > 0,
               h: Math.round(r.height) }; }""")
    check(f"[{tag}] ⛶ 전체화면 — 6버튼·🔊 버튼 그대로 보임(fs={fs['fs']} · h={fs['h']})", okfs and fs["fs"] and fs["btns"] == 6 and fs["muteVis"], fs)
    await pg.screenshot(path=os.path.join(OUT, f"v494-{tag}-pentecost-fs.png"))
    await pg.locator('.w480-pr-fsbtn').click()
    await wait_until(pg, "() => window.__ML_PRAYER3D.getState().isFull === false", 3000)

    # 🔔 아멘 종
    px_b = await canvas_px(pg)
    await pg.locator('.w480-pr-ctl [data-act="bell"]').click()
    await pg.wait_for_timeout(250)
    stb2 = await get_state(pg)
    px_bell = await canvas_px(pg)
    bell_ui = await pg.evaluate("() => ({ on: document.querySelector('.w480-pr-ctl [data-act=\"bell\"]').classList.contains('on') })")
    await pg.wait_for_timeout(450)
    px_bell2 = await canvas_px(pg)
    check(f"[{tag}] 🔔 아멘 종 — bellAge={stb2.get('bellAge')}≥0 · 버튼 ON · 바닥 금빛 파동으로 화면 변화",
          stb2.get("bellAge", -1) >= 0 and bell_ui["on"]
          and abs(px_bell["warm"] - px_b["warm"]) + abs(px_bell["bright"] - px_b["bright"]) > 20,
          {"before": px_b["warm"], "bell": px_bell["warm"], "bell2": px_bell2["warm"], "bellAge": stb2.get("bellAge")})
    shot = os.path.join(OUT, f"v494-{tag}-bell.png")
    await pg.screenshot(path=shot)

    # 성령강림 종료 확인 (최대 12초)
    okend = await wait_until(pg, "() => window.__ML_PRAYER3D.getState().holyOn === false", 12000)
    check(f"[{tag}] 🕊️ 성령강림 종료 — 약 9.5초 뒤 자동 종료(holyOn=false)", okend)

    # ── 5) 📜 오늘의 말씀 뽑기 ──
    vs = await pg.evaluate("""() => { const v = document.querySelector('.w480-vs'); if (!v) return null; v.scrollIntoView({block:'center'});
      const r = v.getBoundingClientRect();
      return { vis: r.width > 0, empty: !v.querySelector('.w480-vs-empty').hidden, card: !v.querySelector('.w480-vs-card').hidden,
               drawTxt: (v.querySelector('.w480-vs-draw') || {}).textContent || '' }; }""")
    check(f"[{tag}] 📜 오늘의 말씀 뽑기 카드 — 처음엔 버튼+안내 · 금빛 뽑기 버튼", bool(vs) and vs["vis"] and vs["empty"] and (not vs["card"]) and "말씀" in vs["drawTxt"], vs)
    await pg.locator('.w480-vs-draw').click()
    okv = await wait_until(pg, "() => !document.querySelector('.w480-vs-card').hidden && document.querySelector('.w480-vs-ref').textContent.length > 2", 3000)
    v1 = await pg.evaluate("""() => { const v = document.querySelector('.w480-vs');
      return { ref: v.querySelector('.w480-vs-ref').textContent, text: v.querySelector('.w480-vs-text').textContent,
               med: v.querySelector('.w480-vs-med').textContent }; }""")
    check(f"[{tag}] 📜 말씀 뽑기 — 장절·본문·묵상 한 줄이 금빛 카드로 표시({v1['ref']})",
          okv and len(v1["ref"]) >= 5 and len(v1["text"]) >= 15 and "묵상" in v1["med"], v1["ref"])
    await pg.locator('.w480-vs-again').click()
    await pg.wait_for_timeout(350)
    v2 = await pg.evaluate("""() => { const v = document.querySelector('.w480-vs'); return { ref: v.querySelector('.w480-vs-ref').textContent, text: v.querySelector('.w480-vs-text').textContent }; }""")
    check(f"[{tag}] 📜 다시 뽑기 — 이전과 다른 구절({v1['ref']} → {v2['ref']})", v2["ref"] != v1["ref"] or v2["text"] != v1["text"])
    await pg.screenshot(path=os.path.join(OUT, f"v494-{tag}-verse.png"))
    await pg.locator('.w480-vs-cap').click()
    okvc = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth > 0; }", 8000)
    civ = await cap_info(pg) if okvc else None
    check(f"[{tag}] 📷 말씀 카드 저장/공유 — 1080px 다크&골드 PNG · 현재 장절({v2['ref']})·본문·묵상 포함 · 공유 모달",
          bool(civ) and civ["px"] and civ["px"]["w"] == 1080 and 900 < civ["px"]["h"] < 2600
          and civ["px"]["avg"] > 16 and civ["px"]["gold"] > 120
          and ("오늘의 말씀" in civ["text"] or "Today's verse" in civ["text"]) and v2["ref"] in civ["text"]
          and "묵상" in civ["text"] and "market-live-verse" in civ["name"], civ and {"w": civ["px"]["w"], "h": civ["px"]["h"], "avg": civ["px"]["avg"], "gold": civ["px"]["gold"], "name": civ["name"], "text": civ["text"][:120]})
    shot = os.path.join(OUT, f"v494-{tag}-verse-cap.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await save_card(pg, os.path.join(OUT, f"v494-{tag}-verse-card.png"))
    await close_cap(pg)

    # ── 6) ⏳ 뇌동매매 브레이크 ──
    br0 = await pg.evaluate("""() => { const b = document.querySelector('.w480-brake'); b.scrollIntoView({block:'center'}); const r = b.getBoundingClientRect();
      const sits = [...b.querySelectorAll('.w480-br-sit')];
      const d = b.querySelector('.w480-br-def');
      return { vis: r.width > 0, sits: sits.map(s => ({ k: s.getAttribute('data-sit'), t: s.textContent.replace(/\\s+/g,' ').trim() })),
               def: d.textContent.replace(/\\s+/g,' ').trim(), count: d.dataset.count, grade: d.dataset.grade }; }""")
    check(f"[{tag}] ⏳ 뇌동 브레이크 — 4상황 버튼(🚀 급등 추격매수·😭 패닉 손절·🔥 본전 물타기·⚡ 복수매매) · 오늘 방어 0회 신규 상태",
          len(br0["sits"]) == 4 and [s["k"] for s in br0["sits"]] == ["rush", "panic", "avg", "revenge"]
          and all(k in " ".join(s["t"] for s in br0["sits"]) for k in ("급등 추격매수", "패닉 손절", "본전 물타기", "복수매매"))
          and br0["count"] == "0" and br0["grade"] == "0", br0["def"])
    await pg.locator('.w480-br-sit[data-sit="rush"]').click()
    okb = await wait_until(pg, "() => !document.querySelector('.w480-br-stage').hidden && document.querySelector('.w480-br-ring b').textContent.trim() !== ''", 2500)
    bms = await pg.evaluate("""() => { const b = document.querySelector('.w480-brake');
      const pool = window.ML_V480._test.BRAKE_SITS.find(s => s.key === 'rush').msgs.map(m => m[0]);
      const msg = b.querySelector('.w480-br-msg').textContent;
      return { badge: b.querySelector('.w480-br-sitbadge').textContent.trim(), msg, inPool: pool.indexOf(msg) >= 0,
               ring: b.querySelector('.w480-br-ring b').textContent, stop: !!b.querySelector('.w480-br-stop'),
               sitsHidden: b.querySelector('.w480-br-sits').hidden }; }""")
    check(f"[{tag}] ⏳ 급등 추격매수 선택 → 10초 심호흡 링 타이머 · 상황 배지 · 급등 상황 전용 팩트 폭격",
          okb and "급등 추격매수" in bms["badge"] and bms["inPool"] and bms["ring"] == "10" and bms["stop"] and bms["sitsHidden"], bms["msg"][:60])
    await pg.wait_for_timeout(1150)
    ring2 = await pg.evaluate("() => document.querySelector('.w480-br-ring b').textContent")
    check(f"[{tag}] ⏳ 10초 카운트다운 진행(1초 뒤 {ring2})", ring2 == "9", ring2)
    okdone = await wait_until(pg, "() => document.querySelector('.w480-br-ring').classList.contains('done') && !!document.querySelector('.w480-br-badgebtn')", 12000)
    bd = await pg.evaluate("""() => { const b = document.querySelector('.w480-brake'); const d = b.querySelector('.w480-br-def');
      const pool = window.ML_V480._test.BRAKE_SITS.find(s => s.key === 'rush').msgs.map(m => m[0]);
      return { done: b.querySelector('.w480-br-sitbadge').textContent.replace(/\\s+/g,' ').trim(),
               verdict: b.querySelector('.w480-br-msg').textContent.length,
               def: d.textContent.replace(/\\s+/g,' ').trim(), count: d.dataset.count, grade: d.dataset.grade,
               badgeBtn: b.querySelector('.w480-br-badgebtn').textContent.trim(), again: !!b.querySelector('[data-a="again"]'),
               pick: !!b.querySelector('[data-a="pick"]') }; }""")
    check(f"[{tag}] 🛡️ 10초 완주 — 오늘 뇌동 방어 +1(count={bd['count']}) · 멘탈 등급 배지 상승(grade={bd['grade']} 🥉 냉정 입문) · 배지 카드 버튼",
          okdone and bd["count"] == "1" and bd["grade"] == "1" and "방어 성공" in bd["done"] and "오늘 1회 방어" in bd["def"]
          and "냉정 입문" in bd["def"] and "배지 카드 공유" in bd["badgeBtn"] and bd["again"] and bd["pick"], bd["def"])
    await pg.locator('.w480-br-badgebtn').click()
    okbc = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth > 0; }", 8000)
    cib = await cap_info(pg) if okbc else None
    check(f"[{tag}] 📷 방어 배지 카드 공유 — 1080px 다크&골드 PNG(등급·오늘 1회·급등 추격매수 상황)",
          bool(cib) and cib["px"] and cib["px"]["w"] == 1080 and 1300 < cib["px"]["h"] < 1900
          and cib["px"]["avg"] > 16 and cib["px"]["gold"] > 160
          and "오늘의 뇌동 방어 배지" in cib["text"] and "냉정 입문" in cib["text"] and "급등 추격매수" in cib["text"]
          and "오늘 1회 방어" in cib["text"] and "market-live-brake-badge" in cib["name"],
          cib and {"w": cib["px"]["w"], "h": cib["px"]["h"], "avg": cib["px"]["avg"], "gold": cib["px"]["gold"], "name": cib["name"], "text": cib["text"][:140]})
    shot = os.path.join(OUT, f"v494-{tag}-brake.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await save_card(pg, os.path.join(OUT, f"v494-{tag}-brake-card.png"))
    await close_cap(pg)

    # 등급 상승(2→3회) + 패닉 손절 상황 + 중지(미카운트)
    today = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")
    await pg.evaluate("""(day) => localStorage.setItem('ml.v480.brake.stats', JSON.stringify({ day, count: 2, total: 2, best: 2 }))""", today)
    await pg.locator('.w480-br-acts [data-a="pick"]').click()
    okpick = await wait_until(pg, "() => !document.querySelector('.w480-br-sits').hidden && document.querySelector('.w480-br-stage').hidden", 2000)
    await pg.locator('.w480-br-sit[data-sit="panic"]').click()
    okp = await wait_until(pg, "() => !document.querySelector('.w480-br-stage').hidden", 2000)
    pm = await pg.evaluate("""() => { const b = document.querySelector('.w480-brake');
      const pool = window.ML_V480._test.BRAKE_SITS.find(s => s.key === 'panic').msgs.map(m => m[0]);
      const msg = b.querySelector('.w480-br-msg').textContent;
      return { badge: b.querySelector('.w480-br-sitbadge').textContent.trim(), inPool: pool.indexOf(msg) >= 0, msg: msg.slice(0, 40) }; }""")
    check(f"[{tag}] ⏳ 세 번째 상황(😭 패닉 손절) 선택 — 패닉 전용 팩트 폭격 노출",
          okpick and okp and "패닉 손절" in pm["badge"] and pm["inPool"], pm)
    okdone2 = await wait_until(pg, "() => document.querySelector('.w480-br-ring').classList.contains('done') && document.querySelector('.w480-br-def').dataset.count === '3'", 12000)
    bd2 = await pg.evaluate("""() => { const d = document.querySelector('.w480-br-def'); return { count: d.dataset.count, grade: d.dataset.grade, def: d.textContent.replace(/\\s+/g,' ').trim() }; }""")
    check(f"[{tag}] 🥈 등급 상승 — 3회 방어 달성 시 멘탈 등급 🥈 참을 줄 아는 개미(grade=2)",
          okdone2 and bd2["grade"] == "2" and "참을 줄 아는 개미" in bd2["def"] and "오늘 3회 방어" in bd2["def"], bd2["def"])
    # 다른 상황 고르기 → 본전 물타기 시작 → '이번엔 참았어요'(v4.9.5 — 방어 +1 기록)
    await pg.locator('.w480-br-acts [data-a="pick"]').click()
    await wait_until(pg, "() => !document.querySelector('.w480-br-sits').hidden", 2000)
    await pg.locator('.w480-br-sit[data-sit="avg"]').click()
    await wait_until(pg, "() => !document.querySelector('.w480-br-stage').hidden", 2000)
    avg_badge = await pg.evaluate("() => document.querySelector('.w480-br-sitbadge').textContent.trim()")
    keep = await pg.locator('.w480-br-more').count()
    await pg.locator('.w480-br-hold').click()
    await pg.wait_for_timeout(400)
    stopped = await pg.evaluate("() => ({ done: document.querySelector('.w480-br-ring').classList.contains('done'), count: document.querySelector('.w480-br-def').dataset.count })")
    check(f"[{tag}] ⏳ 🔥 본전 물타기 배지 확인 후 '이번엔 참았어요'(구 '그래도 참을게요') — 방어 3→4회 기록 · '10초 더 숨 고르기' 버튼 존재",
          "본전 물타기" in avg_badge and keep == 1 and stopped["done"] and stopped["count"] == "4", [avg_badge, keep, stopped])

    # ── 7) 🙏 기도 목록 (워커 라이브 시드) ──
    await pg.locator('.w480-pr-list').scroll_into_view_if_needed()
    okpr = await wait_until(pg, "() => document.querySelectorAll('.w480-pr-list .w480-pr-item').length >= 5", 12000)
    pr = await pg.evaluate("""() => { const items = [...document.querySelectorAll('.w480-pr-list .w480-pr-item')];
      return items.map(li => ({ id: li.getAttribute('data-id'), nick: (li.querySelector('.w480-pr-meta b')||{}).textContent.trim(),
        text: (li.querySelector('.w480-pr-msg')||{}).textContent.trim(),
        amen: (li.querySelector('.w480-pr-amen em')||{}).textContent.trim(),
        on: li.querySelector('.w480-pr-amen').classList.contains('on') })); }""")
    try:
        wl = http_json(WORKER + "/prayer/list?clientId=verify-v494-" + str(int(time.time())))
        wit = wl.get("items", [])
    except Exception as e:
        wl, wit = None, []
        print("worker list err", e)
    ts = [x["ts"] for x in wit]
    gaps = [round((ts[i] - ts[i + 1]) / 60000) for i in range(len(ts) - 1)]
    nowms = time.time() * 1000
    latest_age = round((nowms - ts[0]) / 60000, 1) if ts else -1
    amens = [x["amen"] for x in wit]
    newest_amn = sum(amens[:5]) / 5 if len(amens) >= 5 else 0
    oldest_amn = sum(amens[-5:]) / 5 if len(amens) >= 5 else 0
    seeded_ids = [x["id"] for x in wit if x["id"].startswith("ps")]
    check(f"[{tag}] 🙏 기도 목록 — 시드 {len(seeded_ids)}개 표시 · 30개 목록 · 15~45분 간격(실측 {min(gaps) if gaps else '-'}~{max(gaps) if gaps else '-'}분) · 최신 글 경과 {latest_age}분",
          okpr and len(pr) >= 5 and len(seeded_ids) == len(wit) and len(wit) == 30
          and all(15 <= g <= 45 for g in gaps) and 0 <= latest_age <= 45
          and all(re.match(r"^ps[0-9a-z]+$", x) for x in seeded_ids),
          {"n": len(wit), "gaps_min": (min(gaps), max(gaps)) if gaps else None, "latest_age": latest_age})
    check(f"[{tag}] 🙏 시드 아멘 자연 성장 — 최근 5개 평균 {newest_amn:.1f} < 오래된 5개 평균 {oldest_amn:.1f} · 글마다 제각각",
          oldest_amn > newest_amn and len(set(amens)) >= 8 and all(a >= 1 for a in amens), amens[:10])
    # 워커 목록과 화면 목록 일치 + 아멘 클릭
    first_w = wit[0] if wit else None
    first_ui = pr[0] if pr else None
    match_first = bool(first_w and first_ui and first_w["id"] == first_ui["id"] and str(first_w["amen"]) == first_ui["amen"].replace(",", ""))
    check(f"[{tag}] 🙏 화면 목록 = 워커 시드 최신 글 일치(id={first_w['id'] if first_w else '-'} · 아멘 {first_w['amen'] if first_w else '-'}) · 닉네임·구어체 기도",
          match_first and first_ui and len(first_ui["text"]) >= 8 and len(first_ui["nick"]) >= 2, first_ui)
    if first_w:
        before_n = int(first_ui["amen"].replace(",", ""))
        await pg.locator('.w480-pr-list .w480-pr-item').first.locator('.w480-pr-amen').click()
        okam = await wait_until(pg, f"() => {{ const b = document.querySelector('.w480-pr-list .w480-pr-item .w480-pr-amen'); return b && b.classList.contains('on') && b.querySelector('em').textContent.replace(/,/g,'') === '{before_n + 1}'; }}", 8000)
        after = await pg.evaluate("""() => { const b = document.querySelector('.w480-pr-list .w480-pr-item .w480-pr-amen'); return { on: b.classList.contains('on'), n: b.querySelector('em').textContent.trim(), pressed: b.getAttribute('aria-pressed') }; }""")
        await pg.locator('.w480-pr-list .w480-pr-item').first.locator('.w480-pr-amen').click()
        okam2 = await wait_until(pg, f"() => {{ const b = document.querySelector('.w480-pr-list .w480-pr-item .w480-pr-amen'); return b && !b.classList.contains('on') && b.querySelector('em').textContent.replace(/,/g,'') === '{before_n}'; }}", 8000)
        check(f"[{tag}] 🙏 아멘 함께 기도 클릭 — {before_n}→{before_n + 1}(on) → 다시 {before_n}(해제) 그대로 동작",
              okam and after["on"] and after["pressed"] == "true" and okam2, after)

    # ── 8) 💥 청산맵 — 기본 접힘 → 펼치기 → 세로 막대 + 누적 곡선 + 캡처 ──
    sep = "&" if "?" in base_url else "?"
    await pg.goto(base_url + sep + "nav=market&cat=coin&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(700)
    oklq = await wait_until(pg, "() => { const h = document.querySelector('#w480LiqHost'); const p = document.querySelector('.w480-liq-price'); return !!(h && h.classList.contains('on') && p && p.textContent.trim().startsWith('$')); }", 25000)
    fold0 = await pg.evaluate("""() => {
      const h = document.querySelector('#w480LiqHost'); const root = h.querySelector('.w480-liq'); const body = h.querySelector('.w480-liq-body');
      const foldBtn = h.querySelector('[data-liq-fold]'); const list = document.getElementById('list');
      const hr = h.getBoundingClientRect(), lr = list ? list.getBoundingClientRect() : null;
      return { fold: root.classList.contains('fold'), bodyH: body ? Math.round(body.getBoundingClientRect().height) : -1,
               foldTxt: foldBtn ? foldBtn.textContent.trim() : '', aria: foldBtn ? foldBtn.getAttribute('aria-expanded') : '',
               hostH: Math.round(hr.height), listTop: lr ? Math.round(lr.top) : -1, vh: innerHeight,
               listVisible: !!(list && lr && lr.top < innerHeight && lr.height > 100) }; }""")
    check(f"[{tag}] 💥 청산맵 기본 접힘 — #w480LiqHost.fold · 본문 숨김(h={fold0['bodyH']}) · '펼치기' 버튼 · 시세 목록(#list top={fold0['listTop']}) 바로 보임",
          oklq and fold0["fold"] and fold0["bodyH"] == 0 and "펼치기" in fold0["foldTxt"] and fold0["aria"] == "false"
          and fold0["hostH"] < 170 and fold0["listVisible"], fold0)
    await pg.evaluate("() => document.querySelector('#w480LiqHost').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(250)
    await pg.screenshot(path=os.path.join(OUT, f"v494-{tag}-liq-folded.png"))
    await pg.locator('[data-liq-fold]').click()
    okun = await wait_until(pg, "() => { const h = document.querySelector('#w480LiqHost'); return !h.querySelector('.w480-liq').classList.contains('fold') && h.querySelector('.w480-liq-body').getBoundingClientRect().height > 200; }", 4000)
    await pg.wait_for_timeout(900)
    cvstat = await pg.evaluate("""() => {
      const cv = document.querySelector('.w480-liq-cv'); if (!cv) return null;
      const r = cv.getBoundingClientRect();
      const t = document.createElement('canvas'); t.width = 320; t.height = Math.round(320 * r.height / r.width);
      const x = t.getContext('2d'); x.drawImage(cv, 0, 0, t.width, t.height);
      const d = x.getImageData(0, 0, t.width, t.height).data;
      const W = t.width, H = t.height;
      /* 현재가 세로선은 왼쪽 여백 48 · 오른쪽 여백 10 을 뺀 그리기 영역의 한가운데 */
      const CX = W * ((48 + (r.width - 58) / 2) / r.width);
      let redL = 0, redR = 0, grnL = 0, grnR = 0, amber = 0, cum = 0, brightCol = 0;
      /* 위쪽 레버리지 라벨·아래쪽 축 라벨을 빼고 막대 영역만 */
      for (let yy = Math.round(H * 0.18); yy < Math.round(H * 0.84); yy++) for (let xx = 0; xx < W; xx++) {
        const k = (yy * W + xx) * 4, rr = d[k], gg = d[k+1], bb = d[k+2];
        const isRed = rr > 150 && gg < 110 && bb < 110 && rr > gg + 60;
        const isGrn = gg > 120 && rr < 110 && bb < 140 && gg > rr + 40;
        const isAmber = rr > 200 && gg > 150 && bb < 170 && rr > bb + 60 && gg > bb + 30;
        if (isRed) { if (xx < CX) redL++; else redR++; }
        if (isGrn) { if (xx < CX) grnL++; else grnR++; }
        if (isAmber) amber++;
      }
      return { w: t.width, h: t.height, cx: Math.round(CX), redL, redR, grnL, grnR, amber, folded: document.querySelector('.w480-liq').classList.contains('fold') };
    }""")
    check(f"[{tag}] 💥 청산맵 펼침 — 세로 막대: 왼쪽(현재가 아래)=롱 빨강({cvstat['redL']}) · 오른쪽(현재가 위)=숏 초록({cvstat['grnR']}) · 반대편 미미(redR={cvstat['redR']}, grnL={cvstat['grnL']})",
          okun and cvstat and cvstat["redL"] > 200 and cvstat["grnR"] > 200 and cvstat["redL"] > cvstat["redR"] * 2 and cvstat["grnR"] > cvstat["grnL"] * 2,
          cvstat)
    check(f"[{tag}] 💥 청산맵 — 누적 청산 곡선(금빛 픽셀 {cvstat['amber']}) · 범례에 누적 곡선 포함 · 캡처 버튼",
          cvstat and cvstat["amber"] > 100 and await pg.evaluate("() => !!document.querySelector('.w480-liq-legend .cum') && document.querySelectorAll('.w480-liq-legend span').length === 4"), cvstat["amber"] if cvstat else None)
    # 막대 탭 → 구간 상세(롱/숏 + 누적) — 실제 청산이 있는 구간(최대 막대) 가운데를 누른다
    tgt = await pg.evaluate("""async () => { const j = await window.ML_V480.data.cryptoLiq(); const a = j.assets.BTC;
      let best = null; for (const b of a.buckets.rows) { const mid = (b.loPct + b.hiPct) / 2; const v = mid < 0 ? (b.longUsd || 0) : (b.shortUsd || 0); if (v > 0 && (!best || v > best.v)) best = { v, mid }; }
      if (!best) return null;
      const cv = document.querySelector('.w480-liq-cv'); const r = cv.getBoundingClientRect(); const range = a.buckets.rangePct || 10;
      const padL = 48, padR = 10; const pw = r.width - padL - padR;
      return { x: r.left + padL + (best.mid + range) / (2 * range) * pw, y: r.top + r.height * 0.62, mid: best.mid, v: best.v }; }""")
    tip = ""
    if tgt:
        await pg.mouse.click(tgt["x"], tgt["y"])
        await pg.wait_for_timeout(350)
        tip = await pg.evaluate("() => (document.querySelector('.w480-liq-tip') || {}).textContent || ''")
    check(f"[{tag}] 💥 막대 탭 → 구간 상세(롱/숏 금액 + 누적) 표시", ("롱" in tip or "숏" in tip) and "누적" in tip and tgt is not None, {"tip": tip[:110], "mid": tgt and tgt["mid"]})
    shot = os.path.join(OUT, f"v494-{tag}-liq-vert.png")
    await pg.evaluate("() => document.querySelector('.w480-liq-mapwrap').scrollIntoView({block:'center'})")
    await pg.wait_for_timeout(300)
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await pg.locator('[data-liq-cap]').click()
    oklc = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth > 0; }", 8000)
    cil = await cap_info(pg) if oklc else None
    check(f"[{tag}] 📷 청산맵 캡처 — 1080px 카드에 새 세로 막대 차트 그대로(범례 롱·숏·누적)",
          bool(cil) and cil["px"] and cil["px"]["w"] == 1080 and 1400 < cil["px"]["h"] < 2800
          and cil["px"]["avg"] > 16 and cil["px"]["gold"] > 150
          and ("청산" in cil["text"] and "BTC" in cil["text"])
          and "market-live-liq-btc" in cil["name"],
          cil and {"w": cil["px"]["w"], "h": cil["px"]["h"], "avg": cil["px"]["avg"], "gold": cil["px"]["gold"], "name": cil["name"], "text": cil["text"][:160]})
    await save_card(pg, os.path.join(OUT, f"v494-{tag}-liq-card.png"))
    await close_cap(pg)
    # 명시적 펼침 기억 → 새로고침 후에도 펼침 유지
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(600)
    oklq2 = await wait_until(pg, "() => { const h = document.querySelector('#w480LiqHost'); const p = document.querySelector('.w480-liq-price'); return !!(h && h.classList.contains('on') && p && p.textContent.trim().startsWith('$')); }", 25000)
    fold2 = await pg.evaluate("() => { const h = document.querySelector('#w480LiqHost'); return { fold: h.querySelector('.w480-liq').classList.contains('fold'), stored: localStorage.getItem('ml.v480.liq.fold') }; }")
    check(f"[{tag}] 💥 명시적 펼침 기억 — 새로고침 후에도 펼침 유지(store liq.fold={fold2['stored']})", oklq2 and fold2["fold"] is False and fold2["stored"] == "false", fold2)

    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    site_errs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check(f"[{tag}] 사이트 콘솔 오류 0(429·외부 CORS 제외)", len(site_errs) == 0, site_errs[:3])
    print(f"  [{tag}] 4xx/5xx responses:", [x for x in bad_resp if "kis" not in x[1].lower()][:6])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
        if not args.skip_static:
            static_checks()
        tag = "local" if args.local else "live"
        base = LIVE
        if args.local:
            httpd = serve(args.dir)
            base = f"http://127.0.0.1:{PORT}/index.html"
        try:
            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
                await run_browser(b, base, tag)
                await b.close()
        finally:
            if httpd:
                httpd.shutdown()
    except Exception as e:
        check("예외 없이 완료", False, repr(e))
        raise
    rep = {"version": "v4.9.4a", "tag": "local" if args.local else "live", "pass": len(PASS), "fail": len(FAIL),
           "failed": FAIL, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v494a-{'local' if args.local else 'live'}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:16]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

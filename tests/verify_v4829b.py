#!/usr/bin/env python3
"""v4.8.29b 검수 — 🎡 개미 놀이터 3종 (일정 카드 삭제 · 대나무숲 4리액션 · 사주 운세 카드 캡처) + 홈 '내일 증시 1초 투표' 제거.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4829b.py --local   # 로컬 서버 + 실워커
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4829b.py           # 라이브 실측

검수 항목
  A) 정적 — v480_widgets.js(PLAZA_RX 4종 like/lol/cry/fire · 좋아요/ㅋㅋ/ㅠ/가즈아 · data-rx 동적 ·
     dropExtraCalCard · sajuCardCanvas 1050px 세로 · w480-sj-cap · openCapModal 활용) ·
     v480_widgets.css(.w480-bm-acts 4열 그리드 · .w480-sj-acts/.w480-sj-cap) ·
     worker/index.js(PLAZA_RX 4종 · cry/fire 카운트·토글)
  B) 워커(라이브) — /health · GET /plaza/posts 4종 카운트 필드 · POST 글 초기화 0 ·
     /plaza/react like→lol→cry→fire 전환·토글 · 다른 clientId 카운트 · 잘못된 타입 400 · 없는 글 404
     — 끝나면 KV plaza_v1 스냅샷 원복 + 전파 확인
  C) 브라우저(390×844 · ko-KR) — 개미 놀이터: '주요 경제 일정/오늘 주요 일정' 카드 제거(#calList/'주요 경제 일정' 없음,
     공유 버튼·3카드 유지) · 대나무숲 글마다 4개 리액션 버튼(👍 좋아요 · 😂 ㅋㅋ · 😭 ㅠ · 🔥 가즈아) 한 줄(같은 y·넘침 0) ·
     글 작성 → 4개 버튼 0 → like→lol→cry→fire 전환(서버 반영·개수·on) → fire 해제 ·
     사주 1990-05-15 → 🖼️ 운세 카드 캡처 버튼 → 클릭 시 공유 모달 · 1050×세로 PNG(날짜/일진·점수·4주·오행·
     섹터·습관·마켓라이브·chartlive.github.io) → 스크린샷 v4829b-live-playground.png / v4829b-live-saju-cap.png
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
import urllib.error
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8797

PASS, FAIL = [], []
T0 = time.time()

CF_API = "https://api.cloudflare.com/client/v4"
CF_ACCT = "b3e93fad08edd19e10ed06a71700248a"
CF_NS = "e5acd2e015d64535a1ad4f42b4cee77f"
PLAZA_KEY = "plaza_v1"


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
    return ok


async def wait_until(pg, js, timeout=15000, step=250):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def http_get(url, timeout=40, headers=None):
    h = {"User-Agent": UA, "Cache-Control": "no-cache"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, f.read().decode("utf-8", "replace")


def wcurl(method, path, body=None, timeout=60):
    """워커 JSON 호출 — 브라우저 UA 를 붙여야 Cloudflare 봇 차단(403)을 피한다."""
    data = json.dumps(body).encode() if body is not None else None
    headers = {"content-type": "application/json", "user-agent": UA,
               "Origin": "https://chartlive.github.io"}
    req = urllib.request.Request(WORKER + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, json.loads(f.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            return e.code, {"raw": ""}


# ── Cloudflare KV (plaza_v1) 스냅샷 · 원복 — 공개 대나무숲에 검수 글이 남지 않게 ──
def cf_token():
    return os.environ.get("CLOUDFLARE_API_TOKEN", "")


def kv_raw(method, body=None):
    tok = cf_token()
    if not tok:
        return None, "no-token"
    url = f"{CF_API}/accounts/{CF_ACCT}/storage/kv/namespaces/{CF_NS}/values/{PLAZA_KEY}"
    data = body.encode("utf-8") if isinstance(body, str) else body
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + tok,
        "Content-Type": "text/plain; charset=utf-8",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            return f.status, f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]


def kv_snapshot():
    st, txt = kv_raw("GET")
    if st == 200 and txt:
        return txt
    return None


def kv_restore(snap):
    if snap is None:
        st, _ = kv_raw("DELETE")
        return st in (200, 404)
    st, _ = kv_raw("PUT", snap)
    return st == 200


def kv_settle(snap, timeout_s=150):
    """KV 원복이 워커 GET 에 반영될 때까지 — 원래 글 개수(테스트 글 없음) 기준."""
    try:
        base_ids = {p.get("id") for p in (json.loads(snap).get("posts") or [])} if snap else set()
    except Exception:
        base_ids = set()
    gx = {}
    for _ in range(int(timeout_s / 2)):
        st, gx = wcurl("GET", "/plaza/posts")
        if st == 200:
            ids = {p.get("id") for p in (gx.get("posts") or [])}
            if ids <= base_ids and not any("검수" in str(p.get("text", "")) for p in (gx.get("posts") or [])):
                return True, gx
        time.sleep(2)
    return False, gx


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    wjs = rd("v480_widgets.js")
    wcss = rd("v480_widgets.css")
    worker = rd("worker/index.js")

    check("v480_widgets.js — PLAZA_RX 4종(like·lol·cry·fire) · 이모지 · 라벨 키",
          "const PLAZA_RX = ['like', 'lol', 'cry', 'fire'];" in wjs
          and "PLAZA_RX_EMO = { like: '👍', lol: '😂', cry: '😭', fire: '🔥' }" in wjs
          and "PLAZA_RX_TXT" in wjs)
    check("v480_widgets.js — 리액션 라벨 좋아요 / ㅋㅋ / ㅠ / 가즈아",
          "bmLike: ['좋아요'" in wjs and "bmLol: ['ㅋㅋ'" in wjs
          and "bmCry: ['ㅠ'" in wjs and "bmFire: ['가즈아'" in wjs)
    check("v480_widgets.js — 대나무숲 글마다 4버튼 동적 렌더 · react() 4키 동기화·롤백",
          "PLAZA_RX.map((k) => `<button type=\"button\" class=\"w480-bm-react" in wjs
          and "PLAZA_RX.includes(type)" in wjs and "PLAZA_RX.forEach((k) => { p[k] = num(r.j[k]) || 0; });" in wjs
          and "const rollback = () =>" in wjs)
    check("v480_widgets.js — 개미 놀이터 일정 카드 제거(dropExtraCalCard) · mountIntoSlots/mountPlaza 호출",
          "function dropExtraCalCard()" in wjs and "c.querySelector('#calList, #calOpen')" in wjs
          and wjs.count("dropExtraCalCard();") >= 2)
    check("v480_widgets.js — 홈 하단 '내일 증시 1초 투표' 카드 마운트 제거(한강·김프·랭킹 유지)",
          "out.poll = mountMarketPoll" not in wjs
          and "out.fun = mountFunWidgets(bottom, ctx);" in wjs
          and "out.rank = mountHotRanking(bottom, ctx);" in wjs)
    check("v480_widgets.js — 사주 '🖼️ 운세 카드 캡처' 버튼 · T('sjCap') · click 연결",
          "w480-sj-cap" in wjs and "🖼️ ${esc(T('sjCap'))}" in wjs
          and "sjCap: ['운세 카드 캡처'" in wjs and "capb.addEventListener('click', openCard)" in wjs)
    check("v480_widgets.js — sajuCardCanvas 1050px 세로(420×2.5) · 다크&골드 · 필수 요소",
          "function sajuCardCanvas(last)" in wjs and "const S = 2.5, W = 420" in wjs
          and "cv.width = Math.round(W * S)" in wjs
          and "chartlive.github.io" in wjs and "function sajuCardText(last)" in wjs
          and "sjScore" in wjs and "sjPillars" in wjs and "sjElemTitle" in wjs
          and "sjSectors" in wjs and "sjHabit" in wjs and "sjToday" in wjs)
    check("v480_widgets.js — 운세 카드 모달: openCapModal 활용 + 없으면 captureModal 폴백",
          "function openSajuCapModal(cv, name, text)" in wjs
          and "window.openCapModal" in wjs and "captureModal(cv)" in wjs)
    check("v480_widgets.css — 4리액션 한 줄(4열 그리드 · minmax(0,1fr)) · 사주 캡처 버튼 골드 스타일",
          ".w480-bm-acts{ display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:4px; }" in wcss
          and ".w480-bm-react > span{" in wcss and ".w480-sj-acts{" in wcss
          and ".w480-sj-cap{" in wcss and "linear-gradient(135deg, #f7d170, #d99a2b)" in wcss)
    check("worker/index.js — PLAZA_RX 4종 · 글 초기화 cry/fire 0 · react 타입 검증 · 응답 cry/fire",
          "const PLAZA_RX = ['like', 'lol', 'cry', 'fire'];" in worker
          and "const post = { id: plazaId(), nick, text, ts: Date.now(), like: 0, lol: 0, cry: 0, fire: 0 };" in worker
          and "PLAZA_RX.includes(String(body.type || ''))" in worker
          and "cry: Math.max(0, num(post.cry)), fire: Math.max(0, num(post.fire)), mine" in worker
          and "cry: Math.max(0, num(p.cry)), fire: Math.max(0, num(p.fire)), mine: mine || null" in worker)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 검사
# ══════════════════════════════════════════════════════════════════════
def worker_live_checks(snap):
    st, h = wcurl("GET", "/health")
    check("워커 /health — ok · plaza/posts · plaza/react feats",
          st == 200 and h.get("ok") is True
          and "plaza/posts" in (h.get("feats") or []) and "plaza/react" in (h.get("feats") or []),
          {k: h.get(k) for k in ("v", "site", "feats")})

    st, g0 = wcurl("GET", "/plaza/posts?clientId=verify-v4829b-intro")
    p0s = g0.get("posts") or []
    check("GET /plaza/posts — 모든 글에 like/lol/cry/fire 4종 카운트 필드",
          st == 200 and g0.get("ok") is True and isinstance(p0s, list)
          and all(all(k in p for k in ("like", "lol", "cry", "fire")) for p in p0s),
          {"count": len(p0s), "keys": sorted(p0s[0].keys()) if p0s else []})

    print("  KV plaza_v1 snapshot:", "none" if snap is None else f"{len(snap)} bytes")
    pid = ""
    try:
        uniq = "검수 4감정 " + time.strftime("%H:%M:%S")
        st, okp = 0, {}
        for _ in range(8):
            st, okp = wcurl("POST", "/plaza/posts", {"text": uniq, "nick": "검수 흑우", "clientId": "verify-v4829b-a"})
            if st == 429:
                time.sleep(int(okp.get("retry") or 5) + 1)
                continue
            break
        post = okp.get("post") or {}
        check("POST /plaza/posts 정상 글 → 200 · like/lol/cry/fire 모두 0으로 시작",
              st == 200 and okp.get("ok") is True and post.get("id") and post.get("text") == uniq
              and all(post.get(k) == 0 for k in ("like", "lol", "cry", "fire")),
              {"id": post.get("id"), "count": okp.get("count"), "post": post})
        pid = post.get("id") or ""

        st, r1 = wcurl("POST", "/plaza/react", {"id": pid, "type": "like", "clientId": "v4829b-u1"})
        check("POST /plaza/react like → like 1 · mine like", st == 200 and r1.get("like") == 1 and r1.get("mine") == "like", r1)
        st, r2 = wcurl("POST", "/plaza/react", {"id": pid, "type": "lol", "clientId": "v4829b-u1"})
        check("POST /plaza/react lol(같은 사용자) → like 0 · lol 1 · mine lol (전환)",
              st == 200 and r2.get("like") == 0 and r2.get("lol") == 1 and r2.get("mine") == "lol", r2)
        st, r3 = wcurl("POST", "/plaza/react", {"id": pid, "type": "cry", "clientId": "v4829b-u1"})
        check("POST /plaza/react cry → lol 0 · cry 1 · mine cry",
              st == 200 and r3.get("lol") == 0 and r3.get("cry") == 1 and r3.get("mine") == "cry", r3)
        st, r4 = wcurl("POST", "/plaza/react", {"id": pid, "type": "fire", "clientId": "v4829b-u1"})
        check("POST /plaza/react fire → cry 0 · fire 1 · mine fire",
              st == 200 and r4.get("cry") == 0 and r4.get("fire") == 1 and r4.get("mine") == "fire", r4)
        st, r5 = wcurl("POST", "/plaza/react", {"id": pid, "type": "fire", "clientId": "v4829b-u1"})
        check("POST /plaza/react fire 다시 → 토글 해제(fire 0 · mine null)",
              st == 200 and r5.get("fire") == 0 and r5.get("mine") is None, r5)
        st, r6 = wcurl("POST", "/plaza/react", {"id": pid, "type": "cry", "clientId": "v4829b-u2"})
        st2, g1 = wcurl("GET", "/plaza/posts?clientId=v4829b-u2")
        top = (g1.get("posts") or [{}])[0]
        check("POST /plaza/react cry(다른 사용자) + GET → cry 1 · 내 mine cry 표시",
              st == 200 and r6.get("cry") == 1 and r6.get("mine") == "cry"
              and st2 == 200 and top.get("id") == pid and top.get("cry") == 1 and top.get("mine") == "cry",
              {"top": {k: top.get(k) for k in ("id", "like", "lol", "cry", "fire", "mine")}})
        st, bad = wcurl("POST", "/plaza/react", {"id": pid, "type": "angry", "clientId": "v4829b-u1"})
        check("POST /plaza/react 허용 안 된 타입(angry) → 400",
              st == 400 and bad.get("ok") is False and "cry" in str(bad.get("error", "")), str(bad)[:160])
        st, r7 = wcurl("POST", "/plaza/react", {"id": "no-such-post-id", "type": "cry", "clientId": "v4829b-u1"})
        check("POST /plaza/react 없는 글 → 404", st == 404, str(r7)[:120])
    finally:
        restored = kv_restore(snap)
        print("  KV plaza_v1 restore:", "ok" if restored else "FAILED")
        okw, gx = kv_settle(snap)
        if not okw:
            print("  KV plaza_v1 restore retry (전파 지연)")
            kv_restore(snap)
            okw, gx = kv_settle(snap, 180)
        check("KV plaza_v1 원복 완료 — 검수 테스트 글 사라짐(원래 글 상태로)",
              bool(restored) and okw, {"count": len(gx.get("posts") or []) if isinstance(gx, dict) else "?",
                                       "ids": [p.get("id") for p in (gx.get("posts") or [])][:5] if isinstance(gx, dict) else []})


# ══════════════════════════════════════════════════════════════════════
# C) 브라우저 검사 (390×844)
# ══════════════════════════════════════════════════════════════════════
async def run_browser(browser, base_url, tag, live):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    permissions=["clipboard-read", "clipboard-write"])
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    if live:
        # 방금 배포한 위젯 파일이 CDN 캐시(?v=…)에 가리지 않게 검수 중에만 캐시버스터를 붙인다
        async def bust(route):
            u = route.request.url.split("?")[0] + f"?v=4.8.29b&t={int(time.time())}"
            await route.continue_(url=u)
        await pg.route(re.compile(r"v480_widgets\.(js|css)(\?.*)?$"), bust)

    url = base_url + ("?v=4.8.29b" if live else "")
    await pg.goto(url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(1200)
    ver = await pg.evaluate("() => VERSION")
    print(f"  [{tag}] VERSION={ver}")

    # ── 1) 개미 놀이터 탭: 일정 카드 삭제 · 3카드 유지 ────────────────────
    await pg.evaluate("() => setNav('extra')")
    ok = await wait_until(pg, "() => document.querySelectorAll('#v480PlazaSlot .w480-card').length === 3", 15000)
    await pg.wait_for_timeout(700)
    ex = await pg.evaluate("""() => {
      const view = document.querySelector('#view-extra');
      const txt = view ? view.innerText : '';
      return { hd: (document.querySelector('#view-extra .extra-hd b') || {}).innerText || '',
        cards: [...document.querySelectorAll('#v480PlazaSlot .w480-card')].map(e => e.className),
        calList: !!document.querySelector('#view-extra #calList'),
        calOpen: !!document.querySelector('#view-extra #calOpen'),
        calCard: !!document.querySelector('#view-extra section.card'),
        calWords: ['주요 경제 일정', '오늘 주요 일정'].filter(w => txt.includes(w)),
        copyBtn: !!document.querySelector('#view-extra #copyBtn'),
        shareTx: (document.querySelector('#view-extra #copyBtn') || {}).innerText || '' };
    }""")
    check(f"[{tag}] 개미 놀이터 — '오늘 주요 일정/주요 경제 일정' 카드 제거(#calList·문구 없음) · 3카드 유지",
          ok and not ex["calList"] and not ex["calOpen"] and not ex["calCard"] and ex["calWords"] == []
          and len(ex["cards"]) == 3 and "w480-bamboo" in ex["cards"][0] and "w480-saju" in ex["cards"][2],
          ex)
    check(f"[{tag}] 개미 놀이터 — 단톡방 공유 버튼은 유지(일정 카드만 삭제)",
          ex["copyBtn"] and "단톡방 공유" in ex["shareTx"], ex["shareTx"][:40])

    # ── 2) 대나무숲 4리액션 버튼 한 줄 배치 ──────────────────────────────
    await wait_until(pg, "() => document.querySelectorAll('#v480PlazaSlot .w480-bm-post').length >= 1", 12000)
    await pg.wait_for_timeout(500)
    rb0 = await pg.evaluate("""() => {
      const li = document.querySelector('.w480-bm-post'); if (!li) return null;
      const acts = li.querySelector('.w480-bm-acts');
      const bs = [...li.querySelectorAll('.w480-bm-react')];
      const r = bs.map(b => b.getBoundingClientRect());
      const ar = acts.getBoundingClientRect();
      return { rx: bs.map(b => b.getAttribute('data-rx')),
        tx: bs.map(b => b.innerText.replace(/\\s+/g, ' ').trim()),
        n: bs.length, ys: r.map(x => Math.round(x.top)),
        singleRow: r.length === 4 && r.every(x => Math.abs(x.top - r[0].top) < 1),
        inBox: r.every(x => x.left >= ar.left - 0.5 && x.right <= ar.right + 0.5),
        sameW: r.every(x => Math.abs(x.width - r[0].width) < 1.5),
        overflowX: document.documentElement.scrollWidth > window.innerWidth + 1,
        actsW: Math.round(ar.width), btnW: r.map(x => Math.round(x.width)) };
    }""")
    check(f"[{tag}] 대나무숲 — 글마다 리액션 4버튼(👍 좋아요 · 😂 ㅋㅋ · 😭 ㅠ · 🔥 가즈아)",
          bool(rb0 and rb0["n"] == 4 and rb0["rx"] == ["like", "lol", "cry", "fire"]
               and all(w in " ".join(rb0["tx"]) for w in ("좋아요", "ㅋㅋ", "ㅠ", "가즈아"))
               and "👍" in rb0["tx"][0] and "😂" in rb0["tx"][1] and "😭" in rb0["tx"][2] and "🔥" in rb0["tx"][3]),
          rb0 and rb0["tx"])
    check(f"[{tag}] 대나무숲 — 390px에서 4버튼 한 줄(같은 y·같은 폭·박스 안·가로 넘침 0)",
          bool(rb0 and rb0["singleRow"] and rb0["inBox"] and rb0["sameW"] and not rb0["overflowX"]),
          rb0 and {k: rb0[k] for k in ("ys", "btnW", "actsW", "overflowX")})

    # ── 2b) 홈 하단: '내일 증시 1초 투표' 카드 제거 · 한강 수온/김치프리미엄 유지 ──
    await pg.evaluate("() => setNav('home')")
    await wait_until(pg, "() => !!document.querySelector('#v480HomeBottomSlot .w480-card')", 12000)
    await pg.wait_for_timeout(900)
    hm = await pg.evaluate("""() => { const t = (document.querySelector('#v480HomeBottomSlot') || {}).innerText || '';
      return { cards: [...document.querySelectorAll('#v480HomeBottomSlot .w480-card')].map(e => e.className),
        pollCard: !!document.querySelector('#v480HomeBottomSlot .w480-poll'),
        pollWord: t.includes('내일 증시 1초 투표'),
        hangang: t.includes('한강 수온'), kimchi: t.includes('김치프리미엄'),
        txt: t.replace(/\\s+/g, ' ').slice(0, 240) }; }""")
    check(f"[{tag}] 홈 하단 — '내일 증시 1초 투표' 카드 제거(.w480-poll 없음 · 문구 없음) · 🌊 한강 수온·🪙 김치프리미엄·랭킹 유지",
          not hm["pollCard"] and not hm["pollWord"] and hm["hangang"] and hm["kimchi"]
          and len(hm["cards"]) >= 2, hm)
    await pg.evaluate("() => { const el = document.querySelector('#v480HomeBottomSlot'); if (el) el.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(400)
    shot_home = os.path.join(OUT, f"v4829b-{tag}-home-bottom.png")
    await pg.screenshot(path=shot_home)
    print("SHOT=" + shot_home)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(500)

    # ── 3) 사주 결과: 🖼️ 운세 카드 캡처 버튼 + 카드 모달 ──────────────────
    await pg.fill('.w480-sj-form input[name="date"]', "1990-05-15")
    await pg.select_option('.w480-sj-form select[name="hour"]', "-1")
    await pg.evaluate("() => document.querySelector('.w480-sj-sex [data-sex=\"M\"]').click()")
    await pg.evaluate("() => document.querySelector('.w480-sj-go').click()")
    ok = await wait_until(pg, "() => !document.querySelector('.w480-sj-out').hidden && !!document.querySelector('.w480-sj-cap')", 6000)
    await pg.wait_for_timeout(500)
    sj = await pg.evaluate("""() => { const out = document.querySelector('.w480-sj-out');
      const cap = out.querySelector('.w480-sj-cap'); const cp = out.querySelector('.w480-sj-copy');
      const rc = cap.getBoundingClientRect(), rp = cp.getBoundingClientRect();
      return { capTx: cap.innerText.trim(), copyTx: cp.innerText.trim(),
        sameRow: Math.abs(rc.top - rp.top) < 1.5, capH: Math.round(rc.height),
        capInside: rc.right <= out.getBoundingClientRect().right + 0.5 && rc.left >= out.getBoundingClientRect().left - 0.5,
        overflowX: document.documentElement.scrollWidth > window.innerWidth + 1 }; }""")
    check(f"[{tag}] 사주 결과 하단 — '🖼️ 운세 카드 캡처' 버튼(복사 버튼과 같은 줄 · 결과 영역 안)",
          ok and "운세 카드 캡처" in sj["capTx"] and "🖼️" in sj["capTx"]
          and sj["sameRow"] and sj["capInside"] and not sj["overflowX"] and sj["capH"] >= 34, sj)
    # 버튼 줄이 보이게 스크롤해 저장
    await pg.evaluate("() => { const el = document.querySelector('.w480-sj-acts'); if (el) el.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(400)
    shot_btn = os.path.join(OUT, f"v4829b-{tag}-saju-btn.png")
    await pg.screenshot(path=shot_btn)

    await pg.evaluate("() => document.querySelector('.w480-sj-cap').click()")
    ok = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth > 0; }", 8000)
    await pg.wait_for_timeout(500)
    cap = await pg.evaluate("""() => { const i = document.querySelector('#capImg');
      return { modalHidden: document.querySelector('#capModal').hidden,
        w: i.naturalWidth, h: i.naturalHeight,
        meta: (document.querySelector('#capMeta') || {}).innerText || '',
        name: CAP.name || '', text: CAP.text || '',
        share: (document.querySelector('#capShare') || {}).innerText || '',
        save: (document.querySelector('#capSave') || {}).innerText || '' }; }""")
    check(f"[{tag}] 사주 🖼️ 운세 카드 캡처 클릭 → 공유 모달 오픈 · 1050px 세로 PNG",
          ok and not cap["modalHidden"] and cap["w"] == 1050 and cap["h"] > cap["w"]
          and "1050×" in cap["meta"], {"w": cap["w"], "h": cap["h"], "meta": cap["meta"]})
    check(f"[{tag}] 운세 카드 이미지 정보 — 파일명 market-live-saju · 공유문에 사주·일진·섹터·습관·chartlive.github.io",
          cap["name"].startswith("market-live-saju-") and cap["name"].endswith(".png")
          and "오늘의 사주 투자운" in cap["text"] and "庚辰" in cap["text"] and "丙寅" in cap["text"]
          and "잘 맞는 섹터" in cap["text"] and "조심할 습관" in cap["text"]
          and "https://chartlive.github.io" in cap["text"],
          {"name": cap["name"], "text": cap["text"][:200]})
    # 카드 원본 PNG 도 꺼내 둔다 (육안 검수용)
    try:
        data_url = await pg.evaluate("""async () => { const src = document.querySelector('#capImg').src;
          const r = await fetch(src); const bl = await r.blob();
          return await new Promise(res => { const fr = new FileReader(); fr.onload = () => res(String(fr.result)); fr.readAsDataURL(bl); }); }""")
        card_path = os.path.join(OUT, f"v4829b-{tag}-saju-card.png")
        with open(card_path, "wb") as f:
            f.write(base64.b64decode(data_url.split(",", 1)[1]))
        print("SHOT=" + card_path)
    except Exception as e:
        print("card extract fail", e)
    shot_cap = os.path.join(OUT, f"v4829b-{tag}-saju-cap.png")
    await pg.screenshot(path=shot_cap)
    print("SHOT=" + shot_cap)
    await pg.evaluate("() => { const c = document.querySelector('#capClose'); if (c) c.click(); }")
    await pg.wait_for_timeout(400)
    closed = await pg.evaluate("() => document.querySelector('#capModal').hidden")
    check(f"[{tag}] 운세 카드 모달 닫기(✕) → 닫힘", bool(closed))

    # ── 4) 대나무숲 글 작성 → 4리액션 실제 동작(서버 반영) ─────────────────
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(300)
    uniq = "검수 4감정 한 줄 " + time.strftime("%H:%M:%S")
    posted = False
    for attempt in range(12):
        await wait_until(pg, "() => { const b = document.querySelector('.w480-bm-send'); return b && !b.disabled; }", 4000)
        await pg.fill(".w480-bm-text", uniq)
        await pg.evaluate("() => document.querySelector('.w480-bm-send').click()")
        for _ in range(12):
            first = await pg.evaluate("() => { const p = document.querySelector('.w480-bm-post .w480-bm-msg'); return p ? p.innerText.trim() : ''; }")
            if first == uniq:
                posted = True
                break
            await pg.wait_for_timeout(250)
        if posted:
            break
        await pg.wait_for_timeout(2000)   # 쿨타임이면 남은 초 기다렸다 재시도
    check(f"[{tag}] 대나무숲 — 검수 글 작성 → 서버 저장 · 첫 줄에 표시", posted, uniq)
    state = {}
    if posted:
        state = await pg.evaluate("""() => { const li = document.querySelector('.w480-bm-post');
          return [...li.querySelectorAll('.w480-bm-react')].map(b => ({ rx: b.dataset.rx, on: b.classList.contains('on'), n: b.querySelector('em').innerText.trim() })); }""")
        check(f"[{tag}] 새 글 — 4개 리액션 모두 0 · 활성 없음",
              len(state) == 4 and all(x["n"] == "0" and not x["on"] for x in state), state)

    react_resp = []
    pg.on("response", lambda r: react_resp.append(r.status) if "/plaza/react" in r.url else None)

    async def read_rx():
        return await pg.evaluate("""() => { const li = document.querySelector('.w480-bm-post');
          const o = {}; li.querySelectorAll('.w480-bm-react').forEach(b => { o[b.dataset.rx] = { on: b.classList.contains('on'), n: b.querySelector('em').innerText.trim() }; }); return o; }""")

    async def click_rx(rx, want_n):
        n0 = len(react_resp)
        await pg.evaluate("(rx) => { const b = document.querySelector('.w480-bm-post [data-rx=\"' + rx + '\"]'); if (b) b.click(); }", rx)
        for _ in range(40):
            if len(react_resp) > n0:
                break
            await pg.wait_for_timeout(150)
        await pg.wait_for_timeout(450)   # 서버 응답이 화면에 반영될 여유
        return await read_rx()

    if posted:
        seq = [
            ("like", "👍 좋아요 클릭 → like 1 · 활성"),
            ("lol", "😂 ㅋㅋ 클릭 → like 0 · lol 1 (전환)"),
            ("cry", "😭 ㅠ 클릭 → lol 0 · cry 1 (전환)"),
            ("fire", "🔥 가즈아 클릭 → cry 0 · fire 1 (전환)"),
        ]
        cur = None
        for rx, label in seq:
            cur = await click_rx(rx, "1")
            others_zero = all(cur[k]["n"] == "0" and not cur[k]["on"] for k in ("like", "lol", "cry", "fire") if k != rx)
            check(f"[{tag}] 대나무숲 리액션 — {label}", cur.get(rx, {}).get("n") == "1" and cur[rx]["on"] and others_zero, cur)
        # fire 활성화 상태에서 상단 스크린샷
        await pg.evaluate("() => window.scrollTo(0, 0)")
        await pg.wait_for_timeout(300)
        shot_top = os.path.join(OUT, f"v4829b-{tag}-playground-top.png")
        await pg.screenshot(path=shot_top)
        cur = await click_rx("fire", "0")   # 같은 버튼 다시 클릭 → 토글 해제
        check(f"[{tag}] 대나무숲 리액션 — 🔥 가즈아 다시 클릭 → 토글 해제(fire 0 · 활성 없음)",
              bool(cur and cur["fire"]["n"] == "0" and not cur["fire"]["on"]), cur)

        # 하단(사주 캡처 버튼 + 공유 버튼 — 일정 카드 없음) 스크린샷
        await pg.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        await pg.wait_for_timeout(500)
        shot_bot = os.path.join(OUT, f"v4829b-{tag}-playground-bottom.png")
        await pg.screenshot(path=shot_bot)
        # 좌우 합성 — 기존 v4828 스타일
        try:
            from PIL import Image
            a = Image.open(shot_top).convert("RGB"); b = Image.open(shot_bot).convert("RGB")
            w = a.width + b.width + 12; h = max(a.height, b.height)
            cv = Image.new("RGB", (w, h), (10, 14, 22)); cv.paste(a, (0, 0)); cv.paste(b, (a.width + 12, 0))
            cv = cv.resize((w // 2, h // 2))
            pg_path = os.path.join(OUT, f"v4829b-{tag}-playground.png")
            cv.save(pg_path)
            print("SHOT=" + pg_path)
        except Exception as e:
            print("compose fail", e)

    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-worker", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
        # 시작 시점의 KV 원본 스냅샷 하나만 — 워커·브라우저 검수가 모두 끝나면 이 상태로 원복한다
        snap0 = kv_snapshot()
        print("  KV plaza_v1 snapshot(main):", "none" if snap0 is None else f"{len(snap0)} bytes")
        if not args.skip_static:
            static_checks()
        if not args.skip_worker:
            worker_live_checks(snap0)

        tag = "local" if args.local else "live"
        base = LIVE
        if args.local:
            httpd = serve()
            base = f"http://127.0.0.1:{PORT}/index.html"

        try:
            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox"])
                await run_browser(b, base, tag, not args.local)
                await b.close()
        finally:
            restored = kv_restore(snap0)
            print("  KV plaza_v1 restore(browser):", "ok" if restored else "FAILED")
            okw, gx = kv_settle(snap0)
            if not okw:
                print("  KV plaza_v1 restore(browser) retry (전파 지연)")
                kv_restore(snap0)
                okw, gx = kv_settle(snap0, 180)
            check("KV plaza_v1 원복 — 브라우저 검수 테스트 글 제거 확인",
                  bool(restored) and okw, {"count": len(gx.get("posts") or []) if isinstance(gx, dict) else "?"})
    finally:
        if httpd:
            httpd.shutdown()

    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:12]))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())

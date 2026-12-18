#!/usr/bin/env python3
"""v4.8.30 검수 — 대나무숲 4감정 독립 복수 토글 · 🛡️ 관리자 모드 · NXT 마지막 봉 20:00/마감 확정가 · 사주 풀이·초기화.

  PLAZA_ADMIN_PIN=<비번> LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4830.py --local
  PLAZA_ADMIN_PIN=<비번> LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4830.py
  (관리자 PIN 은 환경변수로만 받는다 — 이 파일에는 적지 않는다)

검수 항목
  A) 정적 — v480_widgets.js/css · worker/index.js · app.js · sw.js · index.html · manifest
  B) 워커(라이브) — /health(plaza/admin · plazaAdmin) · 4감정 독립 복수 토글(like+fire+lol 동시 · 하나만 해제 · 다른 사용자)
     · 관리자 PIN 검증(틀린 PIN 401 → 맞는 PIN 토큰) · 잘못된 토큰 401 · 공지 고정/해제 · 삭제 200 → 404 → KV 원복
  C) 브라우저(390×844 · ko-KR) — 개미 놀이터: 새 글 작성 → 👍+🔥+😂 동시 활성(on 3개) → 👍만 해제 → 활성 2개 유지
     → 🛡️ 관리자 로그인(PIN 모달) → '관리자 ON' 배지·로그아웃·🗑️ 삭제 버튼 노출 → 스크린샷 v4830-live-admin-plaza.png
     → 🗑️ 삭제(확인) → 즉시 사라짐(서버 확인) → 로그아웃 → 삭제 버튼 사라짐
     → 사주 1990-05-15: 사주 풀이 문단 노출 · 🖼️ 카드 캡처(1050px · 풀이 포함 · v4830-live-saju-cap2.png)
     → 🔄 초기화 → 결과 사라짐·폼 리셋·localStorage 삭제
     → 삼성전자 1분봉: 마지막 봉 12/18 20:00 · 종가 = 실제 NXT 마감 확정가(overPrice) · 고/저 범위 유지(v4830-live-nxt-2000.png)
     → 15분봉도 마지막 봉 20:00 · 마감 확정가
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
PORT = 8798
PIN = os.environ.get("PLAZA_ADMIN_PIN", "")

PASS, FAIL = [], []
T0 = time.time()

CF_API = "https://api.cloudflare.com/client/v4"
CF_ACCT = "b3e93fad08edd19e10ed06a71700248a"
CF_NS = "e5acd2e015d64535a1ad4f42b4cee77f"
PLAZA_KEY = "plaza_v1"
NAVER_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
            "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")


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


def http_get(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, f.read().decode("utf-8", "replace")


def wcurl(method, path, body=None, headers=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    h = {"content-type": "application/json", "user-agent": UA, "Origin": "https://chartlive.github.io"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(WORKER + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return f.status, json.loads(f.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            return e.code, {"raw": ""}


def naver_over(code="005930"):
    """네이버 polling 에서 NXT 마감 확정가(overMarketPriceInfo.overPrice) — 검수 기준값"""
    req = urllib.request.Request("https://polling.finance.naver.com/api/realtime/domestic/stock/" + code,
                                 headers={"User-Agent": NAVER_UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as f:
        j = json.loads(f.read().decode("utf-8", "replace"))
    d = (j.get("datas") or [{}])[0]
    om = d.get("overMarketPriceInfo") or {}
    return {"over": float(str(om.get("overPrice", "0")).replace(",", "") or 0),
            "status": om.get("overMarketStatus", ""), "tradedAt": om.get("localTradedAt", ""),
            "close": float(str(d.get("closePriceRaw", "0")) or 0), "session": om.get("tradingSessionType", "")}


# ── Cloudflare KV (plaza_v1) 스냅샷 · 원복 — 공개 대나무숲에 검수 글이 남지 않게 ──
def kv_raw(method, body=None):
    tok = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not tok:
        return None, "no-token"
    url = f"{CF_API}/accounts/{CF_ACCT}/storage/kv/namespaces/{CF_NS}/values/{PLAZA_KEY}"
    data = body.encode("utf-8") if isinstance(body, str) else body
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + tok, "Content-Type": "text/plain; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            return f.status, f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]


def kv_snapshot():
    st, txt = kv_raw("GET")
    return txt if st == 200 and txt else None


def kv_restore(snap):
    if snap is None:
        st, _ = kv_raw("DELETE")
        return st in (200, 404)
    st, _ = kv_raw("PUT", snap)
    return st == 200


def kv_settle(snap, timeout_s=150):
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
    wjs, wcss, worker, appjs, swjs, html, mani = (rd("v480_widgets.js"), rd("v480_widgets.css"),
                                                  rd("worker/index.js"), rd("app.js"), rd("sw.js"),
                                                  rd("index.html"), rd("manifest.webmanifest"))

    check("v480_widgets.js — VERSION 4.8.30", "const VERSION = '4.8.30';" in wjs)
    check("v480_widgets.js — 4감정 독립 복수 토글 (mineArrOf · 배열 mine · 독립 토글)",
          "function mineArrOf(v)" in wjs
          and "const next = was ? cur.filter((k) => k !== type) : cur.concat([type]);" in wjs
          and "mine.indexOf(k) >= 0" in wjs and "const mm = mineArrOf(r.j.mine);" in wjs)
    check("v480_widgets.js — 🛡️ 관리자 버튼 · PIN 모달 · ml.plazaAdminToken · 삭제/고정 호출",
          "w480-bm-adminbtn" in wjs and "function openAdminLogin()" in wjs and "ml.plazaAdminToken" in wjs
          and "'/plaza/admin/verify'" in wjs and "'/plaza/admin/delete'" in wjs and "'/plaza/admin/pin'" in wjs
          and "w480-bm-delbtn" in wjs and "bmAdminOn" in wjs and "bmDeleteConfirm" in wjs)
    check("v480_widgets.js — PIN 하드코딩 없음(서버 시크릿·환경변수만)", not PIN or PIN not in wjs)
    check("v480_widgets.css — 관리자 배지/삭제 버튼/PIN 모달/사주 풀이 문단/초기화 버튼 스타일",
          ".w480-bm-adminbar{" in wcss and ".w480-bm-delbtn" in wcss and ".w480-adm-pin{" in wcss
          and ".w480-sj-readp{" in wcss and ".w480-sj-btns{" in wcss and ".w480-sj-reset{" in wcss)
    check("worker/index.js — 독립 복수 토글(plazaMineOf·prevSet·mine 배열) + 관리자(HMAC 토큰·PLAZA_ADMIN_PIN)",
          "function plazaMineOf(v)" in worker and "const prevSet = {};" in worker and "prevSet[type] = true;" in worker
          and "HMAC" in worker and "env.PLAZA_ADMIN_PIN" in worker and "'/plaza/admin/verify'" in worker
          and "'/plaza/admin/delete'" in worker and "'/plaza/admin/pin'" in worker and "crypto.subtle.sign" in worker)
    check("worker/index.js — PIN 하드코딩 없음(env.PLAZA_ADMIN_PIN 만 사용)", not PIN or PIN not in worker)
    check("app.js — NXT 마지막 봉 20:00 보정 + NXT 마감 확정가 (fixNxtLastBar · nxtLastPrice · 1200분)",
          "function fixNxtLastBar(candles, it, unitMs)" in appjs and "function nxtLastPrice(it, refMs)" in appjs
          and "np.hh * 60 + np.mi >= 1200" in appjs and "if (it.src === 'nstk') fixNxtLastBar(candles, it, t.unit);" in appjs
          and "msKst(lp.y, lp.m, lp.d, 20, 0)" in appjs and "if (nx) state.quotes[id].nx = nx;" in appjs
          and "ep.hh === 20 && ep.mi === 0" in appjs)
    check("버전 범프 — app.js v4.8.30 · sw.js ml-v4.8.30 · index.html/manifest ?v=4.8.30 (4.8.29 잔존 0)",
          "const VERSION = 'v4.8.30';" in appjs and "const VERSION = 'ml-v4.8.30';" in swjs
          and "?v=4.8.30" in html and "?v=4.8.29" not in html and "?v=4.8.29" not in mani and "?v=4.8.30" in mani)
    check("사주 풀이 — 일간 기질 10천간 · 십신 5종 · sajuReading · 화면 문단 + 카드 readLines",
          "const SAJU_DAY_MASTER = [" in wjs and "function sajuTenGod(dayStem, otherStem)" in wjs
          and "const SAJU_TENGOD = {" in wjs and "function sajuReading(pil, today, f)" in wjs
          and "const readLines = sjWrap(mcv, reading, inner - 34)" in wjs and "w480-sj-readp" in wjs
          and "비겁" in wjs and "식상" in wjs and "재성" in wjs and "관성" in wjs and "인성" in wjs)
    check("사주 초기화 — 🔄 초기화 버튼 · ml.v480.saju 삭제 · 폼 리셋 · 결과 숨김",
          "w480-sj-reset" in wjs and "T('sjReset')" in wjs and "localStorage.removeItem('ml.v480.saju')" in wjs
          and "function resetAll(quiet)" in wjs and "outEl.hidden = true; outEl.innerHTML = '';" in wjs)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 검사
# ══════════════════════════════════════════════════════════════════════
def worker_live_checks(snap):
    st, h = wcurl("GET", "/health")
    check("워커 /health — site 4.8.30 · plazaAdmin true · feats plaza/admin",
          st == 200 and h.get("ok") is True and h.get("site") == "4.8.30" and h.get("plazaAdmin") is True
          and "plaza/admin" in (h.get("feats") or []) and "plaza/react" in (h.get("feats") or []),
          {k: h.get(k) for k in ("v", "site", "plazaAdmin", "feats")})

    pid = ""
    try:
        uniq = "검수 v4830 4감정 " + time.strftime("%H:%M:%S")
        st, okp = 0, {}
        for _ in range(8):
            st, okp = wcurl("POST", "/plaza/posts", {"text": uniq, "nick": "검수 흑우", "clientId": "verify-v4830-a"})
            if st == 429:
                time.sleep(int(okp.get("retry") or 5) + 1)
                continue
            break
        post = okp.get("post") or {}
        pid = post.get("id") or ""
        check("POST /plaza/posts → 200 · mine [] · pin false",
              st == 200 and okp.get("ok") is True and bool(pid) and post.get("mine") == [] and post.get("pin") is False, post)

        st, r1 = wcurl("POST", "/plaza/react", {"id": pid, "type": "like", "clientId": "v4830-u1"})
        check("react like → like 1 · mine ['like']", st == 200 and r1.get("like") == 1 and r1.get("mine") == ["like"], r1)
        st, r2 = wcurl("POST", "/plaza/react", {"id": pid, "type": "fire", "clientId": "v4830-u1"})
        check("react fire (같은 사용자) → like 1 유지 · fire 1 · mine ['like','fire'] (복수 독립 토글)",
              st == 200 and r2.get("like") == 1 and r2.get("fire") == 1 and r2.get("mine") == ["like", "fire"], r2)
        st, r3 = wcurl("POST", "/plaza/react", {"id": pid, "type": "lol", "clientId": "v4830-u1"})
        check("react lol → like·fire 유지 · lol 1 · mine 3개",
              st == 200 and r3.get("like") == 1 and r3.get("fire") == 1 and r3.get("lol") == 1
              and r3.get("mine") == ["like", "lol", "fire"], r3)
        st, r4 = wcurl("POST", "/plaza/react", {"id": pid, "type": "like", "clientId": "v4830-u1"})
        check("react like 다시 → like 0 · lol·fire 유지(1) · mine ['lol','fire']",
              st == 200 and r4.get("like") == 0 and r4.get("lol") == 1 and r4.get("fire") == 1
              and r4.get("mine") == ["lol", "fire"], r4)
        st, r5 = wcurl("POST", "/plaza/react", {"id": pid, "type": "cry", "clientId": "v4830-u2"})
        st2, g1 = wcurl("GET", "/plaza/posts?clientId=v4830-u2")
        top = (g1.get("posts") or [{}])[0] if (g1.get("posts") or []) else {}
        top = next((p for p in (g1.get("posts") or []) if p.get("id") == pid), {})
        check("다른 사용자 cry + GET → cry 1 · 내 mine ['cry'] · u1 글은 mine ['lol','fire'] 유지",
              st == 200 and r5.get("cry") == 1 and r5.get("mine") == ["cry"]
              and st2 == 200 and top.get("id") == pid and top.get("cry") == 1 and top.get("mine") == ["cry"], top)
        st, bad = wcurl("POST", "/plaza/react", {"id": pid, "type": "angry", "clientId": "v4830-u1"})
        check("react 허용 안 된 타입 → 400", st == 400, str(bad)[:120])

        # 관리자
        st, vb = wcurl("POST", "/plaza/admin/verify", {"pin": "0000" if PIN != "0000" else "1111"})
        check("관리자 verify 틀린 PIN → 401", st == 401 and vb.get("ok") is False, str(vb)[:120])
        token = ""
        if PIN:
            st, vg = wcurl("POST", "/plaza/admin/verify", {"pin": PIN})
            token = vg.get("token") or ""
            check("관리자 verify 맞는 PIN → 200 · 서명 토큰(pa1.…) · exp 12시간",
                  st == 200 and vg.get("ok") is True and token.startswith("pa1.")
                  and (vg.get("exp", 0) - time.time() * 1000) > 11 * 3600 * 1000, {"token_len": len(token)})
        else:
            check("관리자 verify — PLAZA_ADMIN_PIN 환경변수 없음(검수 불가)", False, "PLAZA_ADMIN_PIN env missing")
        st, db = wcurl("POST", "/plaza/admin/delete", {"id": pid, "token": "pa1.9999999999999.xxx"})
        check("관리자 delete 잘못된 토큰 → 401", st == 401, str(db)[:120])
        st, hb = wcurl("POST", "/plaza/admin/delete", {"id": pid}, headers={"X-Admin-Token": "pa1.1.yyy"})
        check("관리자 delete X-Admin-Token 헤더 검증 → 401", st == 401, str(hb)[:120])
        if token:
            st, pn = wcurl("POST", "/plaza/admin/pin", {"id": pid, "token": token, "pinned": True})
            st2, g2 = wcurl("GET", "/plaza/posts?clientId=v4830-u1")
            top2 = next((p for p in (g2.get("posts") or []) if p.get("id") == pid), {})
            check("관리자 공지 고정(pin) → pin true · GET pin true · 첫 번째 글",
                  st == 200 and pn.get("pin") is True and top2.get("pin") is True
                  and (g2.get("posts") or [{}])[0].get("id") == pid, {"pin": pn, "top": top2.get("pin")})
            st, pn2 = wcurl("POST", "/plaza/admin/pin", {"id": pid, "token": token, "pinned": False})
            check("관리자 공지 고정 해제 → pin false", st == 200 and pn2.get("pin") is False, pn2)
            st, dl = wcurl("POST", "/plaza/admin/delete", {"id": pid, "token": token})
            st2, g3 = wcurl("GET", "/plaza/posts?clientId=v4830-u1")
            gone = not any(p.get("id") == pid for p in (g3.get("posts") or []))
            check("관리자 delete 유효 토큰 → 200 · 글 영구 삭제(GET 에서 사라짐)",
                  st == 200 and dl.get("deleted") is True and dl.get("count") == len(g3.get("posts") or [])
                  and st2 == 200 and gone, dl)
            st, dl2 = wcurl("POST", "/plaza/admin/delete", {"id": pid, "token": token})
            check("이미 삭제한 글 다시 delete → 404", st == 404, str(dl2)[:120])
            st, hd = wcurl("POST", "/plaza/admin/delete", {"id": pid}, headers={"X-Admin-Token": token})
            # 404 because post already deleted → token accepted (not 401)
            check("관리자 delete X-Admin-Token 헤더 → 토큰 통과(404 post not found)",
                  st == 404, str(hd)[:120])
            pid = ""
    finally:
        restored = kv_restore(snap)
        print("  KV plaza_v1 restore:", "ok" if restored else "FAILED")
        okw, gx = kv_settle(snap)
        if not okw:
            print("  KV plaza_v1 restore retry (전파 지연)")
            kv_restore(snap)
            okw, gx = kv_settle(snap, 180)
        check("KV plaza_v1 원복 완료 — 검수 테스트 글 사라짐(원래 글 상태로)",
              bool(restored) and okw, {"count": len(gx.get("posts") or []) if isinstance(gx, dict) else "?"})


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
    dialogs = []

    async def on_dialog(d):
        dialogs.append(d.message)
        await d.accept()
    pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
    if live:
        async def bust(route):
            u = route.request.url.split("?")[0] + f"?v=4.8.30&t={int(time.time())}"
            await route.continue_(url=u)
        await pg.route(re.compile(r"(v480_widgets|app)\.(js|css)(\?.*)?$"), bust)
        await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

    url = base_url + ("" if not live else "?v=4.8.30")
    await pg.goto(url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(1200)
    ver = await pg.evaluate("() => VERSION")
    check(f"[{tag}] VERSION = v4.8.30", ver == "v4.8.30", ver)

    # ── 1) 개미 놀이터 탭: 대나무숲 4버튼 + 관리자 버튼 ───────────────────
    await pg.evaluate("() => setNav('extra')")
    ok = await wait_until(pg, "() => document.querySelectorAll('#v480PlazaSlot .w480-card').length === 3", 15000)
    await wait_until(pg, "() => document.querySelectorAll('#v480PlazaSlot .w480-bm-post').length >= 1", 12000)
    await pg.wait_for_timeout(600)
    b0 = await pg.evaluate("""() => {
      const li = document.querySelector('.w480-bm-post');
      const bs = li ? [...li.querySelectorAll('.w480-bm-react')] : [];
      return { cards: document.querySelectorAll('#v480PlazaSlot .w480-card').length,
        rx: bs.map(b => b.getAttribute('data-rx')), n: bs.length,
        admBtn: !!document.querySelector('.w480-bm-adminbtn'),
        admBarHidden: document.querySelector('.w480-bm-adminbar').hidden,
        dels: document.querySelectorAll('.w480-bm-delbtn').length,
        overflowX: document.documentElement.scrollWidth > window.innerWidth + 1 };
    }""")
    check(f"[{tag}] 개미 놀이터 — 3카드 · 글마다 4감정 버튼 · 🛡️ 버튼 · 관리자 배지/삭제버튼은 숨김",
          ok and b0["cards"] == 3 and b0["n"] == 4 and b0["rx"] == ["like", "lol", "cry", "fire"]
          and b0["admBtn"] and b0["admBarHidden"] and b0["dels"] == 0 and not b0["overflowX"], b0)

    # ── 2) 대나무숲 새 글 작성 → 4감정 복수 독립 토글 ───────────────────
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.wait_for_timeout(300)
    uniq = "검수 v4830 복수감정 " + time.strftime("%H:%M:%S")
    posted = False
    for _ in range(14):
        await wait_until(pg, "() => { const b = document.querySelector('.w480-bm-send'); return b && !b.disabled; }", 4000)
        await pg.fill(".w480-bm-text", uniq)
        await pg.evaluate("() => document.querySelector('.w480-bm-send').click()")
        for _ in range(14):
            first = await pg.evaluate("() => { const p = document.querySelector('.w480-bm-msg'); return p ? p.innerText.trim() : ''; }")
            if first == uniq:
                posted = True
                break
            await pg.wait_for_timeout(250)
        if posted:
            break
        await pg.wait_for_timeout(1800)
    check(f"[{tag}] 대나무숲 — 새 글 작성 → 목록 첫 줄에 표시", posted, uniq)

    react_resp = []
    pg.on("response", lambda r: react_resp.append(r.status) if "/plaza/react" in r.url else None)

    async def read_rx():
        return await pg.evaluate("""() => { const li = document.querySelector('.w480-bm-post');
          const o = {}; li.querySelectorAll('.w480-bm-react').forEach(b => { o[b.dataset.rx] = { on: b.classList.contains('on'), n: b.querySelector('em').innerText.trim() }; }); return o; }""")

    async def click_rx(rx):
        n0 = len(react_resp)
        await pg.evaluate("(rx) => { const b = document.querySelector('.w480-bm-post [data-rx=\"' + rx + '\"]'); if (b) b.click(); }", rx)
        for _ in range(40):
            if len(react_resp) > n0:
                break
            await pg.wait_for_timeout(150)
        await pg.wait_for_timeout(500)
        return await read_rx()

    if posted:
        cur = await click_rx("like")
        check(f"[{tag}] 복수감정 — 👍 좋아요 클릭 → like 1 · on", cur.get("like", {}).get("n") == "1" and cur["like"]["on"], cur)
        cur = await click_rx("fire")
        check(f"[{tag}] 복수감정 — 🔥 가즈아 추가 클릭 → like 1 유지 + fire 1 · 둘 다 on (이전 감정 해제 안 됨)",
              cur["like"]["n"] == "1" and cur["like"]["on"] and cur["fire"]["n"] == "1" and cur["fire"]["on"]
              and cur["lol"]["n"] == "0" and cur["cry"]["n"] == "0", cur)
        cur = await click_rx("lol")
        check(f"[{tag}] 복수감정 — 😂 ㅋㅋ 추가 클릭 → like·fire·lol 3개 모두 on (각 1)",
              cur["like"]["on"] and cur["fire"]["on"] and cur["lol"]["on"] and cur["cry"]["n"] == "0"
              and all(cur[k]["n"] == "1" for k in ("like", "fire", "lol")), cur)
        cur = await click_rx("like")
        check(f"[{tag}] 복수감정 — 👍 다시 클릭 → like 만 0·off · fire·lol 은 on 유지",
              cur["like"]["n"] == "0" and not cur["like"]["on"] and cur["fire"]["on"] and cur["lol"]["on"]
              and cur["fire"]["n"] == "1" and cur["lol"]["n"] == "1", cur)

    # ── 3) 🛡️ 관리자 로그인 → 배지·삭제버튼 → 스크린샷 → 🗑️ 삭제 → 로그아웃 ──
    if PIN:
        await pg.evaluate("() => document.querySelector('.w480-bm-adminbtn').click()")
        okm = await wait_until(pg, "() => !!document.querySelector('.w480-adm-pin')", 4000)
        await pg.wait_for_timeout(250)
        await pg.fill(".w480-adm-pin", "0000" if PIN != "0000" else "1111")
        await pg.evaluate("() => document.querySelector('.w480-adm-ok').click()")
        await pg.wait_for_timeout(1200)
        wrong = await pg.evaluate("""() => ({ modal: !!document.querySelector('.w480-adm-pin'), err: (document.querySelector('.w480-adm-err')||{}).innerText || '', errHidden: (document.querySelector('.w480-adm-err')||{}).hidden, tok: localStorage.getItem('ml.plazaAdminToken') })""")
        check(f"[{tag}] 🛡️ 모달 — 틀린 PIN → 에러 문구·로그인 안 됨(토큰 없음)",
              okm and wrong["modal"] and wrong["err"] and not wrong["errHidden"] and not wrong["tok"], wrong)
        await pg.fill(".w480-adm-pin", PIN)
        await pg.screenshot(path=os.path.join(OUT, f"v4830-{tag}-admin-modal.png"))
        await pg.evaluate("() => document.querySelector('.w480-adm-ok').click()")
        okq = await wait_until(pg, "() => !!localStorage.getItem('ml.plazaAdminToken') && !document.querySelector('.w480-adm-pin')", 6000)
        await pg.wait_for_timeout(600)
        adm = await pg.evaluate("""() => { const bar = document.querySelector('.w480-bm-adminbar');
          return { tok: (localStorage.getItem('ml.plazaAdminToken') || '').slice(0, 3), barHidden: bar.hidden,
            barTxt: bar.innerText.replace(/\\s+/g, ' ').trim(), btnOn: document.querySelector('.w480-bm-adminbtn').classList.contains('on'),
            dels: document.querySelectorAll('.w480-bm-delbtn').length, pins: document.querySelectorAll('.w480-bm-pinbtn').length,
            posts: document.querySelectorAll('.w480-bm-post').length, overflowX: document.documentElement.scrollWidth > window.innerWidth + 1 }; }""")
        check(f"[{tag}] 🛡️ 관리자 로그인 → 토큰 저장(pa1…) · '🛡️ 관리자 ON' 배지 · 로그아웃 · 글마다 🗑️ 삭제 버튼",
              okq and adm["tok"] == "pa1" and not adm["barHidden"] and "관리자 ON" in adm["barTxt"] and "로그아웃" in adm["barTxt"]
              and adm["btnOn"] and adm["dels"] == adm["posts"] and adm["dels"] >= 1 and adm["pins"] == adm["posts"]
              and not adm["overflowX"], adm)
        # 스크린샷 — 관리자 ON + 복수 감정 활성 상태의 테스트 글
        await pg.evaluate("""() => { const hd = document.querySelector('.w480-bamboo .w480-hd'); if (hd) hd.scrollIntoView({ block: 'start' }); window.scrollBy(0, -78); }""")
        await pg.wait_for_timeout(400)
        shot = os.path.join(OUT, f"v4830-{tag}-admin-plaza.png")
        await pg.screenshot(path=shot)
        print("SHOT=" + shot)
        n_before = adm["posts"]
        await pg.evaluate("() => document.querySelector('.w480-bm-delbtn').click()")
        okd = await wait_until(pg, f"() => document.querySelectorAll('.w480-bm-post').length === {n_before - 1}", 8000)
        await pg.wait_for_timeout(1200)
        stg, gg = wcurl("GET", "/plaza/posts")
        still = any(uniq == str(p.get("text", "")) for p in (gg.get("posts") or []))
        check(f"[{tag}] 🗑️ 삭제 클릭 → 확인창 → 즉시 목록에서 사라짐 · 서버에서도 삭제됨(KV)",
              okd and len(dialogs) >= 1 and "삭제" in dialogs[-1] and not still,
              {"dialogs": dialogs[-1:], "posts_left": n_before - 1, "server_still": still})
        # 로그아웃
        await pg.evaluate("() => document.querySelector('.w480-bm-adminout').click()")
        await pg.wait_for_timeout(500)
        lo = await pg.evaluate("""() => ({ tok: localStorage.getItem('ml.plazaAdminToken'), barHidden: document.querySelector('.w480-bm-adminbar').hidden, dels: document.querySelectorAll('.w480-bm-delbtn').length })""")
        check(f"[{tag}] 로그아웃 → 토큰 삭제 · 배지 숨김 · 🗑️ 삭제 버튼 사라짐",
              lo["tok"] is None and lo["barHidden"] and lo["dels"] == 0, lo)
    else:
        check(f"[{tag}] 🛡️ 관리자 브라우저 검수 — PLAZA_ADMIN_PIN 환경변수 없음", False, "env missing")

    # ── 4) 사주 풀이 문단 · 카드 캡처 · 초기화 ───────────────────────────
    await pg.fill('.w480-sj-form input[name="date"]', "1990-05-15")
    await pg.select_option('.w480-sj-form select[name="hour"]', "-1")
    await pg.evaluate("() => document.querySelector('.w480-sj-sex [data-sex=\"M\"]').click()")
    await pg.evaluate("() => document.querySelector('.w480-sj-go').click()")
    oks = await wait_until(pg, "() => !document.querySelector('.w480-sj-out').hidden && !!document.querySelector('.w480-sj-reset')", 6000)
    await pg.wait_for_timeout(500)
    sj = await pg.evaluate("""() => { const out = document.querySelector('.w480-sj-out');
      const rp = out.querySelector('.w480-sj-readp'); const rs = document.querySelector('.w480-sj-reset'); const go = document.querySelector('.w480-sj-go');
      const r1 = rs.getBoundingClientRect(), r2 = go.getBoundingClientRect();
      return { read: rp ? rp.innerText.trim() : '', readH: rp ? Math.round(rp.getBoundingClientRect().height) : 0,
        head: (out.querySelector('.w480-sj-read h4') || {}).innerText || '',
        resetTx: rs.innerText.trim(), sameRow: Math.abs(r1.top - r2.top) < 2, inBox: r1.right <= window.innerWidth + 0.5,
        overflowX: document.documentElement.scrollWidth > window.innerWidth + 1,
        ls: localStorage.getItem('ml.v480.saju') }; }""")
    rd = sj["read"]
    ten = any(w in rd for w in ("비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"))
    check(f"[{tag}] 사주 결과 — '🔮 오늘의 사주 풀이' 문단(일간 기질 · 오늘 십신 · 점수/전략 · 조심할 습관)",
          oks and "오늘의 사주 풀이" in sj["head"] and len(rd) >= 150 and sj["readH"] >= 80
          and "일간이" in rd and ("목인" in rd or "화인" in rd or "토인" in rd or "금인" in rd or "수인" in rd)
          and ten and ("오늘은" in rd) and ("투자운은" in rd) and ("가장 조심할 습관은" in rd),
          {"len": len(rd), "h": sj["readH"], "head": sj["head"], "text": rd[:160]})
    check(f"[{tag}] 🔄 초기화 버튼(운세 보기와 같은 줄 · 넘침 0) · 저장값 ml.v480.saju 있음",
          "초기화" in sj["resetTx"] and "🔄" in sj["resetTx"] and sj["sameRow"] and sj["inBox"]
          and not sj["overflowX"] and sj["ls"] is not None, {k: sj[k] for k in ("resetTx", "sameRow", "inBox", "ls")})
    await pg.evaluate("() => document.querySelector('.w480-sj-read').scrollIntoView({ block: 'center' })")
    await pg.wait_for_timeout(300)
    shot_r = os.path.join(OUT, f"v4830-{tag}-saju-read.png")
    await pg.screenshot(path=shot_r)
    print("SHOT=" + shot_r)

    await pg.evaluate("() => document.querySelector('.w480-sj-cap').click()")
    okc = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth > 0; }", 8000)
    await pg.wait_for_timeout(700)
    cap = await pg.evaluate("""() => { const i = document.querySelector('#capImg');
      return { w: i.naturalWidth, h: i.naturalHeight, text: CAP.text || '', name: CAP.name || '', meta: (document.querySelector('#capMeta') || {}).innerText || '' }; }""")
    check(f"[{tag}] 🖼️ 사주 카드 캡처 — 1050px 세로 PNG(세로 연장) · 공유문에 사주 풀이 포함",
          okc and cap["w"] == 1050 and cap["h"] > 2100 and "오늘의 사주 풀이" in cap["text"]
          and "일간이" in cap["text"] and "가장 조심할 습관은" in cap["text"] and "투자운은" in cap["text"],
          {"w": cap["w"], "h": cap["h"], "meta": cap["meta"], "tail": cap["text"][-120:]})
    shot_c = os.path.join(OUT, f"v4830-{tag}-saju-cap2.png")
    await pg.screenshot(path=shot_c)
    print("SHOT=" + shot_c)
    try:
        data_url = await pg.evaluate("""async () => { const src = document.querySelector('#capImg').src;
          const r = await fetch(src); const bl = await r.blob();
          return await new Promise(res => { const fr = new FileReader(); fr.onload = () => res(String(fr.result)); fr.readAsDataURL(bl); }); }""")
        card_path = os.path.join(OUT, f"v4830-{tag}-saju-card2.png")
        with open(card_path, "wb") as f:
            f.write(base64.b64decode(data_url.split(",", 1)[1]))
        print("SHOT=" + card_path)
    except Exception as e:
        print("card extract fail", e)
    await pg.evaluate("() => { const c = document.querySelector('#capClose'); if (c) c.click(); }")
    await pg.wait_for_timeout(400)

    await pg.evaluate("() => document.querySelector('.w480-sj-reset').click()")
    await pg.wait_for_timeout(500)
    rs = await pg.evaluate("""() => ({ hidden: document.querySelector('.w480-sj-out').hidden, html: document.querySelector('.w480-sj-out').innerHTML.length,
      date: document.querySelector('.w480-sj-form input[name=date]').value, hour: document.querySelector('.w480-sj-form select[name=hour]').value,
      ls: localStorage.getItem('ml.v480.saju'), sexM: document.querySelector('.w480-sj-sex [data-sex="M"]').classList.contains('on') })""")
    check(f"[{tag}] 🔄 초기화 클릭 → 결과 영역 즉시 비워짐 · 입력 기본값 · ml.v480.saju 삭제",
          rs["hidden"] and rs["html"] == 0 and rs["date"] == "" and rs["hour"] == "-1" and rs["ls"] is None and rs["sexM"], rs)
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.evaluate("() => setNav('extra')")
    await wait_until(pg, "() => document.querySelectorAll('#v480PlazaSlot .w480-card').length === 3", 15000)
    await pg.wait_for_timeout(800)
    after = await pg.evaluate("() => ({ hidden: document.querySelector('.w480-sj-out').hidden, date: document.querySelector('.w480-sj-form input[name=date]').value })")
    check(f"[{tag}] 초기화 후 새로고침 → 사주 결과 다시 안 뜸(저장값 없음)", after["hidden"] and after["date"] == "", after)

    # ── 5) 삼성전자 분봉 — 마지막 봉 20:00 · NXT 마감 확정가 ──────────────
    nx = naver_over("005930")
    await pg.evaluate("() => { setNav('market'); openSheet('samsung'); }")
    await wait_until(pg, "() => CH.item && CH.item.id === 'samsung' && CH.candles && CH.candles.length > 1 && !CH.busy", 25000)
    await pg.evaluate("() => setRange('1m')")
    ok1 = await wait_until(pg, "() => CH.range === '1m' && CH.candles && CH.candles.length > 1 && !CH.busy && /1분/.test(CH.src || '')", 30000)
    await pg.wait_for_timeout(600)
    c1 = await pg.evaluate("""() => { const cs = CH.candles || [];
      const fmt = (t) => new Date(t + 9*3600e3).toISOString().slice(5, 16).replace('T', ' ');
      const l = cs[cs.length - 1], p = cs[cs.length - 2];
      const leg = (document.querySelector('#chartLegend, .chart-legend, #chLegend') || {}).innerText || '';
      return { n: cs.length, lastT: fmt(l.t), lastC: l.c, lastO: l.o, lastH: l.h, lastL: l.l, prevT: fmt(p.t),
        legend: leg.replace(/\\s+/g, ' ').trim(), q: state.quotes['samsung'] ? { p: state.quotes['samsung'].p, nx: state.quotes['samsung'].nx ? state.quotes['samsung'].nx.p : null } : null }; }""")
    exp_t = "12-18 20:00"
    from datetime import datetime, timezone, timedelta
    now_kst = datetime.now(timezone(timedelta(hours=9)))
    exp_t = now_kst.strftime("%m-%d") + " 20:00"
    okclose = (not nx["over"]) or abs(c1["lastC"] - nx["over"]) < 1e-6
    check(f"[{tag}] 삼성전자 1분봉 — 마지막 봉 시각 {exp_t} (19:59 아님) · 고/저 범위 유지",
          ok1 and c1["lastT"] == exp_t and c1["lastH"] >= c1["lastC"] >= c1["lastL"] and c1["lastC"] > 0, c1)
    check(f"[{tag}] 삼성전자 1분봉 — 마지막 봉 종가 = 실제 NXT 마감 확정가({nx['over']:,.0f}) · 범례 표기",
          okclose and f"{nx['over']:,.0f}" in c1["legend"] and exp_t.replace("-", "/") in c1["legend"],
          {"lastC": c1["lastC"], "over": nx["over"], "legend": c1["legend"][:120]})
    shot_n = os.path.join(OUT, f"v4830-{tag}-nxt-2000.png")
    await pg.screenshot(path=shot_n)
    print("SHOT=" + shot_n)

    await pg.evaluate("() => setRange('15m')")
    ok15 = await wait_until(pg, "() => !CH.busy && CH.range === '15m' && CH.candles && CH.candles.length > 1", 25000)
    await pg.wait_for_timeout(500)
    c15 = await pg.evaluate("""() => { const cs = CH.candles || []; const fmt = (t) => new Date(t + 9*3600e3).toISOString().slice(5, 16).replace('T', ' '); const l = cs[cs.length - 1]; return { lastT: fmt(l.t), lastC: l.c, h: l.h, l: l.l }; }""")
    check(f"[{tag}] 삼성전자 15분봉 — 마지막 봉도 {exp_t} · 종가 NXT 마감 확정가",
          ok15 and c15["lastT"] == exp_t and (not nx["over"] or abs(c15["lastC"] - nx["over"]) < 1e-6) and c15["h"] >= c15["lastC"] >= c15["l"], c15)

    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    if live:
        site_errs = [e for e in errs if ("chartlive" in e or "127.0.0.1" in e) and "upbit" not in e.lower() and "429" not in e]
        check(f"[{tag}] 사이트 콘솔 오류 0", len(site_errs) == 0, site_errs[:3])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-worker", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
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
        print("FAILED: " + " | ".join(FAIL[:14]))
    sys.exit(0 if not FAIL else 1)


asyncio.run(main())

#!/usr/bin/env python3
"""v4.8.31b 검수 — 🕯️ 기도매매 전광판(개미놀이터) · ⚡ 워커 KV 다이어트.

  PLAZA_ADMIN_PIN=<비번> LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4831b.py --local
  PLAZA_ADMIN_PIN=<비번> LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4831b.py
  (관리자 PIN 은 환경변수로만 받는다 — 이 파일에는 적지 않는다)

검수 항목
  A) 정적 — v480_widgets.js/css(기도매매 전광판 · 촛불/십자가/별빛 Canvas · 공유 관리자 토큰) · worker(기도 API 4종 · KV 다이어트)
  B) 워커(라이브) — /health(prayer 4종 · v1.8.9) · /prayer/add(120자·15초 쿨타임·HTML/링크 차단) · /prayer/amen 토글
     · /prayer/admin/delete(잘못된 토큰 401 → 관리자 토큰 200) · /etf/kr · /stocks/kr(Edge Cache 정상 · KV 미사용)
     · /trend/futures(선물 장중/야간 Edge 저장) · /visit
  C) 브라우저(390×844 · ko-KR) — 개미놀이터: 대나무숲 바로 아래 기도매매 전광판
     → 🕯️ 기도 올리기 → Canvas 하늘 빛/촛불/십자가 이펙트 확인 → 전광판·카드 즉시 등록
     → 🙏 아멘 토글(1 → 0) → 🛡️ 관리자 로그인(대나무숲과 토큰 공유) → 🗑️ 삭제 → KV 원복
     → 스크린샷 screenshots/v4831b-{tag}-prayer.png (이펙트 순간) · -admin.png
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
import urllib.error
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8833
PIN = os.environ.get("PLAZA_ADMIN_PIN", "")

PASS, FAIL = [], []
T0 = time.time()

CF_API = "https://api.cloudflare.com/client/v4"
CF_ACCT = "b3e93fad08edd19e10ed06a71700248a"
CF_NS = "e5acd2e015d64535a1ad4f42b4cee77f"
PRAYER_KEY = "prayer_v1"


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
    return ok


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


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


# ── Cloudflare KV (prayer_v1) 스냅샷 · 원복 — 공개 전광판에 검수 기도가 남지 않게 ──
def kv_raw(method, key, body=None):
    tok = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not tok:
        return None, "no-token"
    url = f"{CF_API}/accounts/{CF_ACCT}/storage/kv/namespaces/{CF_NS}/values/{key}"
    data = body.encode("utf-8") if isinstance(body, str) else body
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + tok, "Content-Type": "text/plain; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as f:
            return f.status, f.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]


def kv_snapshot(key):
    st, txt = kv_raw("GET", key)
    return txt if st == 200 and txt else None


def kv_restore(key, snap):
    if snap is None:
        st, _ = kv_raw("DELETE", key)
        return st in (200, 404)
    st, _ = kv_raw("PUT", key, snap)
    return st == 200


def kv_settle(key, snap, timeout_s=150):
    try:
        base_ids = {p.get("id") for p in (json.loads(snap).get("items") or [])} if snap else set()
    except Exception:
        base_ids = set()
    gx = {}
    for _ in range(int(timeout_s / 2)):
        st, gx = wcurl("GET", "/prayer/list?clientId=settle")
        if st == 200:
            ids = {p.get("id") for p in (gx.get("items") or [])}
            if ids <= base_ids and not any("검수" in str(p.get("text", "")) or "verify" in str(p.get("nick", ""))
                                           for p in (gx.get("items") or [])):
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
    wjs, wcss, worker = rd("v480_widgets.js"), rd("v480_widgets.css"), rd("worker/index.js")

    check("v480_widgets.js — VERSION 4.8.31b", "const VERSION = '4.8.31b';" in wjs)
    check("v480_widgets.js — 🕯️ 기도매매 전광판 mountPrayer · 개미놀이터 대나무숲 바로 아래",
          "function mountPrayer(container, ctx)" in wjs
          and "const kids = [mountBamboo(root, ctx), mountPrayer(root, ctx), mountBrake(root, ctx), mountSaju(root, ctx)];" in wjs)
    check("v480_widgets.js — 흐르는 전광판(marquee 트랙 2겹 · flash) · 4개국어 prTitle",
          "w480-pr-track" in wjs and "w480-pr-half" in wjs and "run" in wjs and "flash" in wjs
          and "prTitle:" in wjs and "prAmen:" in wjs and "prSend:" in wjs)
    check("v480_widgets.js — 기도 올리기 Canvas 파티클(촛불 flame · 별빛 star · 십자가 cross · 빛무리 halo · 1.95s)",
          "function prayerBurst(originEl)" in wjs and "canvas.className = 'w480-pr-fx'" in wjs
          and "'flame' : (k < 0.84 ? 'star' : 'cross')" in wjs and "const DUR = reduced ? 650 : 1950;" in wjs
          and "createRadialGradient" in wjs and "prayerBurst(sendBtn);" in wjs)
    check("v480_widgets.js — 워커 기도 API 4종 호출 + 아멘 토글 + 관리자 삭제(공유 토큰)",
          "plazaReq('GET', '/prayer/list?clientId=' + encodeURIComponent(plazaCid()))" in wjs
          and "plazaReq('POST', '/prayer/add'" in wjs and "plazaReq('POST', '/prayer/amen'" in wjs
          and "'/prayer/admin/delete'" in wjs and "w480-pr-amen" in wjs)
    check("v480_widgets.js — 🛡️ 관리자 토큰 공유 허브(ml.plazaAdminToken · adminTokenGet/Set/Sub · 대나무숲+기도 동기화)",
          "function adminTokenGet()" in wjs and "function adminTokenSet(tk)" in wjs and "function adminTokenSub(fn)" in wjs
          and "'ml.plazaAdminToken'" in wjs
          and "adminTokenSet(adminToken);" in wjs and "const offAdminSub = adminTokenSub(" in wjs)
    check("v480_widgets.js — PIN 하드코딩 없음(서버 시크릿·환경변수만)", not PIN or PIN not in wjs)
    check("v480_widgets.css — 다크골드 스테인드글라스 · 전광판 marquee · 아멘 on · Canvas fx 스타일",
          ".w480-pr{" in wcss and ".w480-pr-ticker" in wcss and "@keyframes w480-pr-marquee" in wcss
          and ".w480-pr-amen.on{" in wcss and "canvas.w480-pr-fx{" in wcss and ".w480-pr-item.new{" in wcss)

    # 워커 — 기도 API
    check("worker/index.js — 기도 API 4종 · prayer_v1(최근 30 · 120자 · 15초 쿨타임 · HTML/링크 차단 · 관리자 서명토큰 검증)",
          "const PRAYER_KEY = 'prayer_v1';" in worker and "const PRAYER_MAX = 30;" in worker
          and "const PRAYER_TEXT_MAX = 120;" in worker and "const PRAYER_COOLDOWN = 15 * 1000;" in worker
          and "p === '/prayer/list'" in worker and "p === '/prayer/add'" in worker
          and "p === '/prayer/amen'" in worker and "p === '/prayer/admin/delete'" in worker
          and "await plazaAdminCheck(env, token)" in worker and "pollSpammy(text)" in worker)
    check("worker/index.js — /health 에 prayer 4종 · v1.8.9 · site 4.8.31b",
          "'prayer/list', 'prayer/add', 'prayer/amen', 'prayer/admin/delete'" in worker
          and "v: '1.8.9'" in worker and "site: '4.8.31b'" in worker)
    # v4.8.31b 후속 · AI 비서 — 현재 시각·장 상태 프롬프트 + 모든 주제 오픈 + 10초 쿨타임
    check("worker/index.js — AI 비서 현재 시각·장 상태(aiMarketClock · KST·ET · 국장/미장 정규장·프리·애프터·야간선물) + '장중이면 마감했습니다 금지' 규칙",
          "function aiMarketClock()" in worker and "- 지금 한국 시각(KST): " in worker
          and "- 지금 미국 동부 시각(ET): " in worker and "정규장 장중" in worker
          and "프리마켓(정규장 개장 전)" in worker and "애프터마켓(정규장 마감 후)" in worker
          and "야간선물(한국): " in worker
          and "절대 \"마감했습니다\"·\"마감\"이라고 쓰지 말고" in worker)
    check("worker/index.js — AI 비서 모든 주제 오픈(일상·저녁 메뉴 추천·멘탈 위로) + 일상 질문엔 면책 금지",
          "일상 대화(저녁 메뉴 추천, 잡담, 멘탈 위로, 생활 정보" in worker
          and "일상·잡담·추천·상담 질문일 때" in worker
          and "면책 문구(\"투자 판단은 본인 몫이에요\")·증시 설명·장 상태를 절대 억지로 붙이지 않는다" in worker)
    check("worker/index.js — AI 비서 10초 쿨타임(AI_COOLDOWN = 10 * 1000 · rate limit (10초) 메시지)",
          "const AI_COOLDOWN = 10 * 1000;" in worker and "if (since < AI_COOLDOWN)" in worker
          and "error: 'rate limit (10초)'" in worker and "'rate limit (1분)'" not in worker)

    # 워커 — KV 다이어트
    check("worker/index.js — Edge Cache + globalThis 메모리 헬퍼(edgeGetJson/edgePutJson/gmem)",
          "function gmemGet(key, ttlMs)" in worker and "async function edgeGetJson(key, ttlMs)" in worker
          and "async function edgePutJson(key, d, keepSec)" in worker and "globalThis.__mlGMem" in worker)
    check("worker/index.js — ETF·국내주식 20초 캐시 → Edge Cache(etf_kr_v2 · stocks_kr_v2), KIS_KV 미사용",
          "const ETF_KV_KEY = 'etf_kr_v2';" in worker and "const STK_KR_KV_KEY = 'stocks_kr_v2';" in worker
          and "await edgePutJson(ETF_KV_KEY, { ts, list }, 6 * 3600);" in worker
          and "await edgePutJson(STK_KR_KV_KEY, { ts, list }, 6 * 3600);" in worker
          and "env.KIS_KV.put(ETF_KV_KEY" not in worker and "env.KIS_KV.put(STK_KR_KV_KEY" not in worker
          and "env.KIS_KV.get(ETF_KV_KEY" not in worker and "env.KIS_KV.get(STK_KR_KV_KEY" not in worker)
    check("worker/index.js — 장중 스냅샷(tr_in_v2) · 선물 장중/야간(fut_intra_v2/fut_night_v2) · CFTC(cftc_v2) → Edge Cache",
          "const key = 'tr_in_v2_' + market + '_' + today;" in worker
          and "const FUT_INTRA_PREFIX = 'fut_intra_v2:';" in worker and "const FUT_NIGHT_PREFIX = 'fut_night_v2:';" in worker
          and "const CFTC_KV_KEY = 'cftc_v2';" in worker and "'fut_intraday_v1:'" not in worker
          and "'fut_night_v1:'" not in worker and "'cftc_cot_v1'" not in worker and "'tr_in_' + market" not in worker)
    check("worker/index.js — 방문 집계: 인메모리 버퍼 + 45분 배치로 단일 키 visit_v2(하루 최대 ~32회 1키 쓰기)",
          "const VISIT_BUNDLE_KEY = 'visit_v2';" in worker and "const VISIT_FLUSH_GAP = 45 * 60 * 1000;" in worker
          and "async function visitFlush(env, force)" in worker and "buf.days = new Map();" in worker
          and "buf.lastFlush = now;" in worker)
    check("worker/index.js — KV 쓰기 한도 소진(429·10048) 대비 Edge 백업(kvLoadShared/kvSaveShared · 대나무숲·기도)",
          "async function kvLoadShared(env, key)" in worker and "async function kvSaveShared(env, key, st, opts)" in worker
          and "await kvSaveShared(env, PLAZA_KEY, st" in worker and "await kvSaveShared(env, PRAYER_KEY, st" in worker)
    check("worker/index.js — 쿨타임·레이트리밋·관리자 실패카운터는 KV 대신 인메모리(plz_cd_/plz_af_/rl_ KV 쓰기 제거)",
          "'plz_cd_'" not in worker and "'plz_af_'" not in worker and "'rl_' + hash32" not in worker
          and "globalThis.__mlPollRate" in worker and "globalThis.__mlAdminFail" in worker)

    # KV.put 허용 키 화이트리스트 — 영구·사용자 데이터만
    puts = re.findall(r"env\.KIS_KV\.put\(([^\n]+)", worker)
    allowed = ("'kis_token_v1'", "'dram_hist_v1'", "FUT_HIST_KEY", "pollKeyOf(", "PLAZA_KEY", "PRAYER_KEY",
               "'short:'", "key, JSON.stringify(val)", "VISIT_BUNDLE_KEY", "lockKey", "key, str, opts")
    bad = [p.strip()[:90] for p in puts if not any(a in p for a in allowed)]
    check("worker/index.js — KIS_KV.put 는 영구·사용자 데이터 키만(허용 화이트리스트 외 0건)", len(bad) == 0,
          {"puts": len(puts), "bad": bad[:5]})
    check("worker/index.js — PIN 하드코딩 없음(env.PLAZA_ADMIN_PIN 만 사용)", not PIN or PIN not in worker)


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 검사
# ══════════════════════════════════════════════════════════════════════
def worker_live_checks():
    tok = ""
    st, h = wcurl("GET", "/health")
    check("[worker] /health v1.8.9 · site 4.8.31b · plazaAdmin · prayer 4종",
          st == 200 and h.get("ok") and h.get("v") == "1.8.9" and h.get("site") == "4.8.31b"
          and h.get("plazaAdmin") is True
          and all(x in (h.get("feats") or []) for x in ("prayer/list", "prayer/add", "prayer/amen", "prayer/admin/delete")),
          {"v": h.get("v"), "site": h.get("site"), "plazaAdmin": h.get("plazaAdmin")})

    st0, l0 = wcurl("GET", "/prayer/list?clientId=verify-before")
    base_count = l0.get("count") if isinstance(l0, dict) else None
    check("[worker] GET /prayer/list 200 · items 배열", st0 == 200 and l0.get("ok") and isinstance(l0.get("items"), list),
          {"count": base_count})

    cid = "verify-" + str(int(time.time()))
    text = "검수 기도: 오늘도 평안한 투자 되게 해주세요"
    # 차단 검사는 쿨타임을 남기지 않으므로 먼저 — (실패한 요청은 stamp 안 됨)
    sth, ah = wcurl("POST", "/prayer/add", {"text": "<script>alert(1)</script>", "nick": "x", "clientId": cid + "h"})
    stl, al = wcurl("POST", "/prayer/add", {"text": "https://evil.example 카톡 문의", "nick": "x", "clientId": cid + "l"})
    check("[worker] /prayer/add — HTML 태그 400 차단 · 링크/광고 400 차단",
          sth == 400 and ah.get("error") == "text blocked" and stl == 400 and al.get("error") == "text blocked",
          {"html": sth, "link": stl})

    # 직전 테스트의 15초 IP 쿨타임이 남아 있으면 기다렸다가 한 번 더 시도
    st1, a1 = wcurl("POST", "/prayer/add", {"text": text, "nick": "검수 촛불", "clientId": cid})
    for _ in range(3):
        if st1 != 429:
            break
        time.sleep(int(a1.get("retry") or 15) + 1)
        st1, a1 = wcurl("POST", "/prayer/add", {"text": text, "nick": "검수 촛불", "clientId": cid})
    item = a1.get("item") if isinstance(a1, dict) else None
    iid = item.get("id") if item else None
    check("[worker] POST /prayer/add 200 · 새 기도 반환(amen 0 · mine false) · count +1",
          st1 == 200 and a1.get("ok") and item and item.get("text") == text and item.get("amen") == 0
          and item.get("mine") is False and a1.get("count") == (base_count or 0) + 1,
          {"id": iid, "count": a1.get("count")})

    stc, ac = wcurl("POST", "/prayer/add", {"text": "두번째 기도", "nick": "x", "clientId": cid})
    check("[worker] POST /prayer/add 15초 쿨타임 429(cooldown · retry)",
          stc == 429 and ac.get("error") == "cooldown" and ac.get("retry", 0) > 0, {"retry": ac.get("retry")})

    if iid:
        sa1, r1 = wcurl("POST", "/prayer/amen", {"id": iid, "clientId": "verify-u1"})
        sa2, r2 = wcurl("POST", "/prayer/amen", {"id": iid, "clientId": "verify-u1"})
        sa3, r3 = wcurl("POST", "/prayer/amen", {"id": iid, "clientId": "verify-u2"})
        check("[worker] POST /prayer/amen — 아멘 토글 on(1) → off(0) → 다른 사람 on(1)",
              sa1 == 200 and r1.get("on") is True and r1.get("amen") == 1
              and sa2 == 200 and r2.get("on") is False and r2.get("amen") == 0
              and sa3 == 200 and r3.get("on") is True and r3.get("amen") == 1,
              {"r1": r1.get("amen"), "r2": r2.get("amen"), "r3": r3.get("amen")})
        sg1, g1 = wcurl("GET", "/prayer/list?clientId=verify-u1")
        mine1 = next((x.get("mine") for x in g1.get("items", []) if x.get("id") == iid), None)
        sg2, g2 = wcurl("GET", "/prayer/list?clientId=verify-u2")
        mine2 = next((x.get("mine") for x in g2.get("items", []) if x.get("id") == iid), None)
        check("[worker] GET /prayer/list — mine(내 아멘 여부) u1=false · u2=true · amen 1",
              mine1 is False and mine2 is True, {"u1": mine1, "u2": mine2})

        sdb, db = wcurl("POST", "/prayer/admin/delete", {"id": iid, "token": "pa1.9999999999999.zzz"})
        check("[worker] /prayer/admin/delete 잘못된 토큰 401", sdb == 401 and db.get("error") == "invalid token")
        stvb, vbad = wcurl("POST", "/plaza/admin/verify", {"pin": "0000"})
        check("[worker] /plaza/admin/verify 틀린 PIN 401", stvb == 401 and vbad.get("error") == "invalid pin")
        stv, vf = wcurl("POST", "/plaza/admin/verify", {"pin": PIN})
        tok = vf.get("token") if isinstance(vf, dict) else ""
        check("[worker] /plaza/admin/verify 맞는 PIN 200 · 서명 토큰(pa1.…)",
              stv == 200 and str(tok).startswith("pa1."), {"tok": str(tok)[:3]})
        sd, dd = wcurl("POST", "/prayer/admin/delete", {"id": iid, "token": tok})
        sd2, dd2 = wcurl("POST", "/prayer/admin/delete", {"id": iid, "token": tok})
        sl2, l2 = wcurl("GET", "/prayer/list?clientId=verify-after-del")
        gone = not any(x.get("id") == iid for x in l2.get("items", []))
        check("[worker] /prayer/admin/delete 관리자 토큰 200 · 목록에서 제거 · 재삭제 404 · count 원복",
              sd == 200 and dd.get("deleted") is True and sd2 == 404 and gone and l2.get("count") == base_count,
              {"del": sd, "again": sd2, "count": l2.get("count"), "base": base_count})

    # 120자 제한 — 쿨타임이 끝난 뒤 확인(반복문자 금지 규칙에 걸리지 않는 문장으로 자름 확인)
    time.sleep(max(0, int(ac.get("retry") or 15)) + 1)
    long_text = " ".join(["가나다라마바사아자차카타파하"] * 18)
    stx, ax = wcurl("POST", "/prayer/add", {"text": long_text, "nick": "검수", "clientId": cid + "x"})
    for _ in range(3):
        if stx != 429:
            break
        time.sleep(int(ax.get("retry") or 15) + 1)
        stx, ax = wcurl("POST", "/prayer/add", {"text": long_text, "nick": "검수", "clientId": cid + "x"})
    xitem = ax.get("item") if isinstance(ax, dict) else None
    check("[worker] /prayer/add — 120자 제한(초과분 잘림 · 120자 이하 저장)",
          stx == 200 and xitem and len(xitem.get("text", "")) == 120 and len(long_text) > 120,
          {"len": len(xitem.get("text", "")) if xitem else None})
    if xitem and xitem.get("id"):
        if not tok:
            _, vf2 = wcurl("POST", "/plaza/admin/verify", {"pin": PIN})
            tok = (vf2.get("token") if isinstance(vf2, dict) else "") or ""
        if tok:
            wcurl("POST", "/prayer/admin/delete", {"id": xitem["id"], "token": tok})
    # 다음 브라우저 검사(같은 공인 IP) 전에 15초 쿨타임을 비운다
    time.sleep(16)

    # ── /etf/kr · /stocks/kr — Edge Cache 정상 응답 · 빠른 재응답(같은 dataTs) ──
    t1 = time.time()
    se1, e1 = wcurl("GET", "/etf/kr?limit=3")
    dt1 = time.time() - t1
    t2 = time.time()
    se2, e2 = wcurl("GET", "/etf/kr?limit=3")
    dt2 = time.time() - t2
    check("[worker] /etf/kr Edge Cache 정상(200 · ok · items · src in naver/edge/stale) · 2회차 캐시 히트(같은 dataTs)",
          se1 == 200 and e1.get("ok") and len(e1.get("items") or []) > 0 and e1.get("src") in ("naver", "edge", "stale")
          and se2 == 200 and e2.get("dataTs") == e1.get("dataTs"),
          {"src": e1.get("src"), "total": e1.get("total"), "ms1": round(dt1 * 1000), "ms2": round(dt2 * 1000)})
    ss1, s1 = wcurl("GET", "/stocks/kr?limit=3")
    ss2, s2 = wcurl("GET", "/stocks/kr?limit=3")
    check("[worker] /stocks/kr Edge Cache 정상(200 · ok · items · src in naver/edge/stale) · 2회차 캐시 히트(같은 dataTs)",
          ss1 == 200 and s1.get("ok") and len(s1.get("items") or []) > 0 and s1.get("src") in ("naver", "edge", "stale")
          and ss2 == 200 and s2.get("dataTs") == s1.get("dataTs"),
          {"src": s1.get("src"), "total": s1.get("total")})

    sf, f1 = wcurl("GET", "/trend/futures")
    check("[worker] /trend/futures 정상(200 · ok · intraday/night Edge 저장 응답)",
          sf == 200 and f1.get("ok") is True and isinstance(f1.get("intraday"), dict) and isinstance(f1.get("night"), dict),
          {"rows": len(f1.get("rows") or []), "night": len((f1.get("night") or {}).get("pts") or [])})
    sv, v1 = wcurl("GET", "/visit")
    check("[worker] /visit 정상(200 · ok · today/total/recent7d)",
          sv == 200 and v1.get("ok") is True and "today" in v1 and "total" in v1 and len(v1.get("recent7d") or []) == 7)


# ══════════════════════════════════════════════════════════════════════
# C) 브라우저 검사 (390×844)
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, js, timeout=15000, step=200, arg=None):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js, arg):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def run_browser(browser, base_url, tag, live):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr, bad_resp = [], [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    pg.on("response", lambda r: bad_resp.append((r.status, r.url[:110])) if r.status >= 400 else None)
    dialogs = []

    async def on_dialog(d):
        dialogs.append(d.message)
        await d.accept()
    pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))

    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v=4.8.31b&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(1200)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(600)

    ok = await wait_until(pg, "() => !!document.querySelector('.w480-pr')", 10000)
    check(f"[{tag}] 개미놀이터에 🕯️ 기도매매 전광판 마운트", ok)

    info = await pg.evaluate("""() => {
      const pr = document.querySelector('.w480-pr');
      if (!pr) return null;
      const plaza = document.querySelector('#v480PlazaSlot');
      const kids = Array.from(plaza.querySelectorAll(':scope > .w480-plaza > .w480-card')).map(x => x.className);
      return {
        inSlot: !!pr.closest('#v480PlazaSlot'), order: kids,
        title: (pr.querySelector('.w480-hd-t b') || {}).textContent || '',
        sendText: (pr.querySelector('.w480-pr-send') || {}).textContent || '',
        hasTicker: !!pr.querySelector('.w480-pr-ticker .w480-pr-track'),
        hasNick: !!pr.querySelector('.w480-pr-nick'), hasText: !!pr.querySelector('.w480-pr-text'),
        w: Math.round(pr.getBoundingClientRect().width),
        cols: getComputedStyle(pr).backgroundImage.includes('gradient'),
        scrollW: document.documentElement.scrollWidth, bodyW: document.documentElement.clientWidth,
      };
    }""")
    ok_ord = bool(info) and info["inSlot"] and len(info["order"]) >= 2 and "w480-bamboo" in info["order"][0] and "w480-pr" in info["order"][1]
    check(f"[{tag}] 대나무숲 바로 아래 배치 · 다크골드 그라디언트 · 390px 가로 넘침 0",
          ok_ord and info["title"] == "기도매매 전광판" and info["sendText"].strip() == "🕯️ 기도 올리기"
          and info["hasTicker"] and info["hasNick"] and info["hasText"] and info["cols"]
          and info["scrollW"] <= info["bodyW"], info)

    await pg.locator(".w480-pr").scroll_into_view_if_needed()
    await pg.wait_for_timeout(300)
    await pg.screenshot(path=os.path.join(OUT, f"v4831b-{tag}-prayer-empty.png"))

    # ── 🕯️ 기도 올리기 ──────────────────────────────────────────────
    text = "검수 기도: 코스피 대박 나게 해주세요 ✝"
    await pg.fill(".w480-pr-nick", "검수 촛불")
    await pg.fill(".w480-pr-text", text)
    await pg.wait_for_timeout(120)
    cnt = await pg.evaluate("() => document.querySelector('.w480-pr-cnt').textContent")
    await pg.click(".w480-pr-send")
    fx_ok = await wait_until(pg, "() => !!document.querySelector('canvas.w480-pr-fx')", 3000, 60)
    await pg.wait_for_timeout(430)
    fx = await pg.evaluate("""() => {
      const c = document.querySelector('canvas.w480-pr-fx');
      if (!c) return { there: false };
      let nz = 0, bright = 0;
      try {
        const x = c.getContext('2d'); const d = x.getImageData(0, 0, c.width, c.height).data;
        for (let i = 0; i < d.length; i += 4 * 53) { if (d[i + 3] > 0) nz++; if (d[i + 3] > 80) bright++; }
      } catch (e) {}
      const r = c.getBoundingClientRect();
      return { there: true, w: c.width, h: c.height, nz, bright, fixed: getComputedStyle(c).position, pe: getComputedStyle(c).pointerEvents, z: getComputedStyle(c).zIndex, rw: Math.round(r.width), rh: Math.round(r.height) };
    }""")
    shot = os.path.join(OUT, f"v4831b-{tag}-prayer.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    check(f"[{tag}] 🕯️ 기도 올리기 → Canvas 하늘 빛/촛불/십자가 파티클 이펙트 표시(전체화면 · pointer-events none)",
          cnt == f"{len(text)}/120" and fx_ok and fx.get("there") and fx["fixed"] == "fixed" and fx["pe"] == "none"
          and fx["nz"] > 200 and fx["bright"] > 40 and fx["rw"] == 390 and fx["rh"] == 844, fx)

    gone = await wait_until(pg, "() => !document.querySelector('canvas.w480-pr-fx')", 4000)
    check(f"[{tag}] 이펙트가 1.5~2초 뒤 정리됨(canvas 제거)", gone)

    # ── 전광판·카드 즉시 등록 ────────────────────────────────────────
    ok_card = await wait_until(pg, "(t) => { const it=document.querySelector('.w480-pr-item'); return !!(it && it.querySelector('.w480-pr-msg').textContent.includes(t)); }", 5000, 200, text)
    posted = await pg.evaluate("""(t) => {
      const pr = document.querySelector('.w480-pr');
      const it = pr.querySelector('.w480-pr-item');
      const tr = pr.querySelector('.w480-pr-track');
      return {
        items: pr.querySelectorAll('.w480-pr-item').length,
        id: it ? it.getAttribute('data-id') : '',
        firstText: it ? it.querySelector('.w480-pr-msg').textContent : '',
        firstNick: it ? it.querySelector('.w480-pr-meta b').textContent.trim() : '',
        tickerRun: tr.classList.contains('run'), halves: pr.querySelectorAll('.w480-pr-half').length,
        tickerHas: (pr.querySelector('.w480-pr-tk') || {}).textContent.includes(t),
        anim: tr ? getComputedStyle(tr).animationName : '',
        animDur: tr ? getComputedStyle(tr).animationDuration : '',
        amenTxt: it ? it.querySelector('.w480-pr-amen').textContent.replace(/\\s+/g, ' ').trim() : '',
        scrollW: document.documentElement.scrollWidth, bodyW: document.documentElement.clientWidth,
      };
    }""", text)
    check(f"[{tag}] 기도 카드 즉시 등록 · 전광판 마퀴(2겹 트랙 · run 애니메이션)에 새 기도 흐름 · 가로 넘침 0",
          ok_card and posted["firstText"] == text and "검수 촛불" in posted["firstNick"]
          and posted["tickerRun"] and posted["halves"] == 2 and posted["tickerHas"]
          and posted["anim"] == "w480-pr-marquee" and posted["scrollW"] <= posted["bodyW"], posted)
    pid = posted["id"]
    await pg.screenshot(path=os.path.join(OUT, f"v4831b-{tag}-prayer-posted.png"))

    # ── 🙏 아멘 토글 ────────────────────────────────────────────────
    async def amen_click():
        async with pg.expect_response(lambda r: "/prayer/amen" in r.url, timeout=12000) as ri:
            await pg.click(".w480-pr-item[data-id='" + pid + "'] .w480-pr-amen")
        resp = await ri.value
        try:
            j = await resp.json()
        except Exception:
            j = {}
        await pg.wait_for_timeout(120)
        ui = await pg.evaluate("""(id) => { const b=document.querySelector(".w480-pr-item[data-id='"+id+"'] .w480-pr-amen"); return b ? { on: b.classList.contains('on'), pressed: b.getAttribute('aria-pressed'), n: b.querySelector('em').textContent.trim(), txt: b.textContent.replace(/\\s+/g,' ').trim() } : null; }""", pid)
        return (resp.status, j, ui)

    s1, j1, u1 = await amen_click()
    s2, j2, u2 = await amen_click()
    check(f"[{tag}] 🙏 아멘·함께 기도 토글 — on(서버 1 · 버튼 on · em 1) → off(서버 0 · em 0)",
          s1 == 200 and j1.get("on") is True and j1.get("amen") == 1 and u1 and u1["on"] and u1["n"] == "1" and u1["pressed"] == "true"
          and s2 == 200 and j2.get("on") is False and j2.get("amen") == 0 and u2 and (not u2["on"]) and u2["n"] == "0",
          {"on": u1, "off": u2, "s1": s1, "s2": s2})
    # 다시 on으로 두어 최종 상태 1
    s3, j3, u3 = await amen_click()
    check(f"[{tag}] 🙏 아멘 다시 on(amen 1) — 다른 사람도 함께 기도 누적 가능", s3 == 200 and j3.get("amen") == 1 and u3 and u3["on"])

    # ── 🛡️ 관리자 로그인(대나무숲과 토큰 공유) → 삭제 ────────────────
    await pg.click(".w480-pr-adminbtn")
    await wait_until(pg, "() => !!document.querySelector('.w480-adm-pin')", 4000)
    await pg.fill(".w480-adm-pin", PIN)
    await pg.click(".w480-adm-ok")
    okadm = await wait_until(pg, "() => !!localStorage.getItem('ml.plazaAdminToken') && document.querySelector('.w480-pr-adminbar').hidden === false", 8000)
    syncj = await pg.evaluate("""(id) => ({
      tok: (localStorage.getItem('ml.plazaAdminToken') || '').slice(0, 3),
      prBarHidden: document.querySelector('.w480-pr-adminbar').hidden,
      prDels: document.querySelectorAll('.w480-pr-del').length,
      prMyDel: !!document.querySelector(".w480-pr-item[data-id='" + id + "'] .w480-pr-del"),
      bmBarHidden: document.querySelector('.w480-bm-adminbar').hidden,
      bmDels: document.querySelectorAll('.w480-bm-delbtn').length,
    })""", pid)
    check(f"[{tag}] 🛡️ 관리자 PIN 로그인 → 서명 토큰 저장 · 기도 카드 🗑️ 삭제 버튼 · 대나무숲 관리자 바 동시 ON(토큰 공유)",
          okadm and syncj["tok"] == "pa1" and (not syncj["prBarHidden"]) and syncj["prMyDel"]
          and (not syncj["bmBarHidden"]) and syncj["bmDels"] >= 1, syncj)
    await pg.screenshot(path=os.path.join(OUT, f"v4831b-{tag}-prayer-admin.png"))

    async with pg.expect_response(lambda r: "/prayer/admin/delete" in r.url, timeout=12000) as rd:
        await pg.click(".w480-pr-item[data-id='" + pid + "'] .w480-pr-del")
    dr = await rd.value
    try:
        dj = await dr.json()
    except Exception:
        dj = {}
    okdel = await wait_until(pg, "(id) => !document.querySelector(\".w480-pr-item[data-id='\" + id + \"']\")", 6000)
    check(f"[{tag}] 🗑️ 관리자 삭제 → 확인창 수락 → 서버 200 · 카드 즉시 제거",
          dr.status == 200 and dj.get("deleted") is True and okdel and any("삭제" in d for d in dialogs),
          {"status": dr.status, "dialogs": dialogs[:2]})
    await pg.click(".w480-pr-adminout")
    await pg.wait_for_timeout(300)

    # 로그아웃 → 관리자 UI 원복 + 삭제 버튼 사라짐
    outj = await pg.evaluate("""() => ({
      tok: localStorage.getItem('ml.plazaAdminToken'),
      prBarHidden: document.querySelector('.w480-pr-adminbar').hidden,
      prDels: document.querySelectorAll('.w480-pr-del').length,
      bmBarHidden: document.querySelector('.w480-bm-adminbar').hidden,
      bmDels: document.querySelectorAll('.w480-bm-delbtn').length,
    })""")
    check(f"[{tag}] 로그아웃 → 토큰 제거 · 기도·대나무숲 관리자 바 숨김 · 삭제 버튼 0",
          outj["tok"] is None and outj["prBarHidden"] and outj["prDels"] == 0 and outj["bmBarHidden"] and outj["bmDels"] == 0, outj)

    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    site_errs = [e for e in errs if "429" not in e and "upbit" not in e.lower()]
    check(f"[{tag}] 사이트 콘솔 오류 0(429 제외)", len(site_errs) == 0, site_errs[:3])
    print(f"  [{tag}] 4xx/5xx responses:", bad_resp[:6])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-worker", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
        snap0 = kv_snapshot(PRAYER_KEY)
        print("  KV prayer_v1 snapshot:", "none" if snap0 is None else f"{len(snap0)} bytes")
        if not args.skip_static:
            static_checks()
        if not args.skip_worker:
            worker_live_checks()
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
            restored = kv_restore(PRAYER_KEY, snap0)
            print("  KV prayer_v1 restore(CF API):", "ok" if restored else "failed(일일 쓰기 한도 소진 시 429 — Edge 백업·라이브 목록으로 확인)")
            okw, gx = kv_settle(PRAYER_KEY, snap0)
            if not okw:
                print("  KV prayer_v1 restore retry (전파 지연)")
                kv_restore(PRAYER_KEY, snap0)
                okw, gx = kv_settle(PRAYER_KEY, snap0, 180)
            check("기도 목록 원복 — 검수 기도 0 · 목록 수 기준값 유지",
                  bool(okw), {"count": len(gx.get("items") or []) if isinstance(gx, dict) else "?", "apiRestore": restored})
    finally:
        if httpd:
            httpd.shutdown()

    rep = {"version": "v4.8.31b", "tag": "local" if args.local else "live", "pass": len(PASS), "fail": len(FAIL),
           "failed": FAIL, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v4831b-{'local' if args.local else 'live'}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:14]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

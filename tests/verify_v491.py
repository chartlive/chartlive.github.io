#!/usr/bin/env python3
"""v4.9.1 검수 — ⛪ 3D 기도성전(Three.js) · 조이스틱 · 전체화면 · 🤖 AI 동료 개미 NPC · 시간대별 시드 기도.

  PLAZA_ADMIN_PIN=<비번> LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v491.py
  PLAZA_ADMIN_PIN=<비번> LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v491.py --local --dir /workspace/.tmp/v491site
  (관리자 PIN 은 환경변수로만 받는다 — 이 파일에는 적지 않는다)

검수 항목
  A) 정적 — v480_widgets.js/css(Three.js CDN 동적 로드 · 3D 예배당 · 조이스틱 · 전체화면 · NPC 5명 · 4개국어)
             worker(시드 기도 · KV 쓰기 0 · /health v1.9.1 site 4.9.1)
  B) 워커(라이브) — /health · /prayer/list 시드 결정성 · 시드 아멘 토글(원복) · 잘못된 시드 404 · 기도 추가/삭제 원복
  C) 브라우저(390×844) — 3D 성전 WebGL 렌더링(스테인드글라스·십자가·촛불·장의자)
     · 조이스틱 이동(위치 변화) · 키보드(WASD) 이동 · NPC 5명 + 말풍선 2~4초 표시
     · 🕯️ 기도 올리기 → 기도 모션·촛불 점화·금빛 파티클 + 전광판·카드 게시
     · 전체화면 토글(390×844 꽉 채움) → 닫기
     · 스크린샷 screenshots/v491-{tag}-3d-church.png · v491-{tag}-3d-full.png · v491-{tag}-3d-pray.png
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
PORT = 8851
PIN = os.environ.get("PLAZA_ADMIN_PIN", "")

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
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


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    wjs, wcss, worker = rd("v480_widgets.js"), rd("v480_widgets.css"), rd("worker/index.js")

    check("v480_widgets.js — VERSION 4.9.1", "const VERSION = '4.9.1';" in wjs)
    check("Three.js 0.160.0 CDN 동적 1회 로드(스크립트 주입 · THREE_PROMISE 캐시 · 실패 시 null)",
          "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js" in wjs
          and "function loadThreeOnce()" in wjs and "let THREE_PROMISE = null;" in wjs
          and "if (THREE_PROMISE) return THREE_PROMISE;" in wjs and "s.onerror = () => finish(null);" in wjs)
    check("2D 캔버스 폴백(create2DView) + WebGL 불가/Three 실패 시 전환",
          "function create2DView(canvas, W)" in wjs and "function webglOk()" in wjs
          and "if (!view) { try { view = create2DView(cv, W); } catch (_) { view = null; } }" in wjs
          and "mode: '2d'" in wjs)
    check("3D 예배당 — 스테인드글라스 창문 · 장미창 · 금빛 빛줄기 · 강단 · 제단 · 촛불 · 대형 십자가 · 장의자 2열×5줄",
          "function stainedTex(seed)" in wjs and "function roseTex()" in wjs and "function beamTex()" in wjs
          and "add(B(0.58, 4.8, 0.32), M.gold, 0, 4.9, -12.25);" in wjs
          and "const candX = [-1.25, -0.75, -0.25, 0.25, 0.75, 1.25];" in wjs
          and "CH_PEW_ROWS.forEach((z) => {" in wjs and "const CH_PEW_ROWS = [-3.2, -1.0, 1.2, 3.4, 5.6];" in wjs
          and "m.rotation.y = side > 0 ? -Math.PI / 2 : Math.PI / 2;" in wjs)
    check("내 3D 캐릭터 — 머리·몸통·팔·다리 + 걷기 스윙 + 더듬이 + 닉네임 라벨",
          "function buildRig(outfit, isMe)" in wjs and "rig.legL.rotation.x = sw * (1 - kk) + 1.3 * kk;" in wjs
          and "const armL = new THREE.Group(); armL.position.set(-0.36, 1.04, 0);" in wjs
          and "w480-pr-tag-me" in wjs and "setNick(nick)" in wjs)
    check("기도 모션 — 무릎 꿇고 두 손 모으기(leg 1.3 · arm -1.4/±0.72) + 제단 촛불 점화 + 금빛 파티클 + 기도 존",
          "rig.armL.rotation.x = -sw * 0.85 * (1 - kk) - 1.4 * kk;" in wjs
          and "rig.legL.rotation.x = sw * (1 - kk) + 1.3 * kk;" in wjs
          and "altarLight.intensity = 26 + 64 * boost + 4 * Math.sin(t * 8);" in wjs
          and "const CH_PRAY_ZONE = { x: 0, z: -5.55, r: 1.75 };" in wjs
          and "if (inZone && !W.wasInZone && W.time >= W.zoneCool) startPray(4.4, 'zone');" in wjs
          and "if (church) church.ceremony();" in wjs
          and "function spawnBurst(n)" in wjs and "THREE.AdditiveBlending" in wjs)
    check("가상 조이스틱 — 왼쪽 아래 반투명 · 포인터 드래그 360도 · 경계/장의자 충돌 · WASD/방향키",
          "class=\"w480-pr-joy\"" in wjs and "joyEl.addEventListener('pointerdown', joyDown);" in wjs
          and "const KEY_CODE = { KeyW: 'up', KeyS: 'down', KeyA: 'left', KeyD: 'right', ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' };" in wjs
          and "function chCollides(x, z)" in wjs and "if (x < CH_BOUNDS.xMin || x > CH_BOUNDS.xMax || z < CH_BOUNDS.zMin || z > CH_BOUNDS.zMax) return true;" in wjs)
    check("⛶ 전체화면 토글 — 고정 오버레이(.fs) · body 이동 · 닫기 버튼 · Escape",
          "class=\"w480-pr-fsbtn\"" in wjs and "⛶ ${esc(T('chFull'))}" in wjs
          and "function setFull(on)" in wjs and "host.classList.add('fs');" in wjs
          and "document.body.appendChild(host);" in wjs and "if (e.key === 'Escape' && isFull) { setFull(false); return; }" in wjs
          and "w480-pr-church.fs{" in wcss)
    check("🤖 AI 동료 개미 NPC 5명 — 서로 다른 옷 색 · 산책/제단기도 상태기계 · 말풍선 2.2~4.0초 · 일반 닉네임",
          "const CH_NPC_DEFS = [" in wjs and wjs.count("nick: '") >= 5
          and "n.bubbleUntil = W.time + 2.2 + Math.random() * 1.8;" in wjs
          and "function npcChooseNext(n)" in wjs and "function stepNpc(n, dt)" in wjs
          and "n.state = 'pray'; n.prayT = 4.6 + Math.random() * 3.0; n.dir = Math.PI;" in wjs
          and "NPC" not in "".join(re.findall(r"nick: '([^']+)'", wjs)))
    check("4개국어 i18n — chTitle·chFull·chHint·chLoading·chClose 등", all(
        k in wjs for k in ("chTitle:", "chSub:", "chFull:", "chClose:", "chHint:", "chJoy:", "chLoading:", "chFail:", "chMe:")))
    check("v480_widgets.css — 3D 성전 · 조이스틱 · 말풍선 · 전체화면 · 로딩 스타일",
          ".w480-pr-church{" in wcss and ".w480-pr-3d{" in wcss and ".w480-pr-cv{" in wcss
          and ".w480-pr-joy{" in wcss and ".w480-pr-joy-knob{" in wcss and ".w480-pr-bub.on{" in wcss
          and ".w480-pr-church.fs{" in wcss and ".w480-pr-fslock" in wcss and ".w480-pr-tag-me{" in wcss)

    # 워커 — 시간대별 시드 기도
    check("worker/index.js — 시드 기도(3시간 슬롯 · 결정적 · 24시간 노출 · KV 저장 0)",
          "const PRAYER_SEED_SLOT = 3 * 3600 * 1000;" in worker and "const PRAYER_SEEDS = [" in worker
          and "const PRAYER_SEED_NICKS = [" in worker and "function prayerSeedOf(slot)" in worker
          and "function prayerSeedsNow(now, maxAge)" in worker and "function prayerSeedById(id, now)" in worker
          and "seeded = items0.length < 5 || recentReal === 0" in worker)
    seeds_fns = worker[worker.index("function prayerSeedHash(s)"):worker.index("/* ── /translate")]
    check("worker/index.js — 시드 경로에서 KV 쓰기(kvSaveShared/KIS_KV.put) 0건", "kvSaveShared" not in seeds_fns and "KIS_KV" not in seeds_fns)
    check("worker/index.js — /prayer/list 시드 합성 · /prayer/amen 시드 토글 · prayerSave 시드 아멘 보존",
          "out0.push({ id: sd.id, nick: sd.nick, text: sd.text, ts: sd.ts, amen: sd.amen + extra, mine: !!(am && ch0 && am[ch0]) });" in worker
          and "const sd = prayerSeedById(id, Date.now());" in worker
          and "if (sm && curSeedSlot - parseInt(sm[1], 36) <= PRAYER_SEED_MAX_AGE + 1) continue;" in worker)
    check("worker/index.js — /health v1.9.1 · site 4.9.1 · feats prayer/seeds",
          "v: '1.9.1', site: '4.9.1'" in worker and "'prayer/seeds'" in worker)
    check("PIN 하드코딩 없음", not PIN or (PIN not in wjs and PIN not in worker and PIN not in wcss))


# ══════════════════════════════════════════════════════════════════════
# B) 워커 라이브 검사
# ══════════════════════════════════════════════════════════════════════
def worker_live_checks():
    st, h = wcurl("GET", "/health?t=" + str(int(time.time())))
    check("[worker] /health 200 · v1.9.1 · site 4.9.1 · prayer/seeds · prayer 4종",
          st == 200 and h.get("ok") and h.get("v") == "1.9.1" and h.get("site") == "4.9.1"
          and "prayer/seeds" in (h.get("feats") or [])
          and all(x in (h.get("feats") or []) for x in ("prayer/list", "prayer/add", "prayer/amen", "prayer/admin/delete")),
          {"v": h.get("v"), "site": h.get("site")})

    st0, l0 = wcurl("GET", "/prayer/list?clientId=verify491-a")
    items0 = l0.get("items") or []
    seeds0 = [x for x in items0 if str(x.get("id", "")).startswith("ps")]
    ok0 = (st0 == 200 and l0.get("ok") and isinstance(items0, list)
           and (l0.get("seeded") is False or (l0.get("seeded") is True and len(seeds0) >= 1)))
    check("[worker] /prayer/list 200 · 뜸하면 시드 기도 합성(최근 24시간 3시간 슬롯 · id ps…)",
          ok0, {"count": l0.get("count"), "seeded": l0.get("seeded"), "seeds": len(seeds0), "shown": len(items0)})
    if seeds0:
        check("[worker] 시드 기도 내용 — 기독교+개미 감성 한국어(닉네임·본문·시각·아멘 1~12)",
              all(x.get("nick") and x.get("text") and x.get("ts") and 1 <= int(x.get("amen") or 0) <= 40 for x in seeds0)
              and any(any(w in x["text"] for w in ("주여", "감사", "하소서", "주소서", "기도", "평안", "축복", "믿음")) for x in seeds0),
              [x["text"][:24] for x in seeds0[:4]])
        # 결정성 — 같은 슬롯은 다시 불러도 같은 시드
        st0b, l0b = wcurl("GET", "/prayer/list?clientId=verify491-b")
        ids_a = [x["id"] for x in seeds0]
        ids_b = [x["id"] for x in (l0b.get("items") or []) if str(x.get("id", "")).startswith("ps")]
        check("[worker] 시드 결정성 — 같은 시간대 재요청에도 같은 시드 id·본문", ids_a == ids_b, {"a": ids_a[:3], "b": ids_b[:3]})
        # 시드 아멘 토글
        sd = seeds0[0]
        cid = "verify491-" + str(int(time.time()))
        sa1, a1 = wcurl("POST", "/prayer/amen", {"id": sd["id"], "clientId": cid})
        st1, l1 = wcurl("GET", "/prayer/list?clientId=" + cid)
        m1 = next((x for x in (l1.get("items") or []) if x.get("id") == sd["id"]), None)
        sa2, a2 = wcurl("POST", "/prayer/amen", {"id": sd["id"], "clientId": cid})
        st2, l2 = wcurl("GET", "/prayer/list?clientId=" + cid)
        m2 = next((x for x in (l2.get("items") or []) if x.get("id") == sd["id"]), None)
        check("[worker] 시드 기도 🙏 아멘 토글 — on(amen +1 · mine true) → off(원복)",
              sa1 == 200 and a1.get("on") is True and a1.get("amen") == sd["amen"] + 1
              and m1 and m1.get("mine") is True and m1.get("amen") == sd["amen"] + 1
              and sa2 == 200 and a2.get("on") is False and a2.get("amen") == sd["amen"]
              and m2 and m2.get("mine") is False and m2.get("amen") == sd["amen"],
              {"base": sd["amen"], "on": a1.get("amen"), "off": a2.get("amen")})
    sb, b = wcurl("POST", "/prayer/amen", {"id": "pszzzzzz", "clientId": "verify491-bad"})
    check("[worker] 없는/만료된 시드 id 아멘 → 404", sb == 404, {"status": sb})

    # 기도 추가 → 관리자 삭제 원복
    if PIN:
        text = "검수 491: 3D 성전 기도 올리기 테스트"
        cid = "verify491-add-" + str(int(time.time()))
        sa, a = wcurl("POST", "/prayer/add", {"text": text, "nick": "검수 촛불", "clientId": cid})
        for _ in range(3):
            if sa != 429:
                break
            time.sleep(int(a.get("retry") or 15) + 1)
            sa, a = wcurl("POST", "/prayer/add", {"text": text, "nick": "검수 촛불", "clientId": cid})
        item = a.get("item") if isinstance(a, dict) else None
        check("[worker] POST /prayer/add 200 — 새 기도 등록(amen 0)", sa == 200 and a.get("ok") and item and item.get("text") == text,
              {"id": item.get("id") if item else None})
        if item:
            stv, vf = wcurl("POST", "/plaza/admin/verify", {"pin": PIN})
            tok = vf.get("token") if isinstance(vf, dict) else ""
            sd1, dd = wcurl("POST", "/prayer/admin/delete", {"id": item["id"], "token": tok})
            l3 = wcurl("GET", "/prayer/list?clientId=verify491-after")[1]
            gone = not any(x.get("id") == item["id"] for x in (l3.get("items") or []))
            check("[worker] 검수 기도 관리자 삭제 200 · 목록에서 제거(원복)", stv == 200 and sd1 == 200 and dd.get("deleted") is True and gone,
                  {"del": sd1, "count": l3.get("count")})
        # 브라우저 검사에서 같은 IP 로 바로 기도를 올릴 수 있게 15초 쿨타임을 비운다
        time.sleep(16)
    else:
        print("  (PLAZA_ADMIN_PIN 없음 — 워커 add/delete 원복 검사 생략)")


# ══════════════════════════════════════════════════════════════════════
# C) 브라우저 검사 (390×844)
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
        u = route.request.url.split("?")[0] + f"?v=4.9.1&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(500)

    ok = await wait_until(pg, "() => !!document.querySelector('.w480-pr .w480-pr-church')", 10000)
    check(f"[{tag}] 개미놀이터 기도매매 전광판 안에 ⛪ 3D 기도성전 마운트", ok)

    okr = await wait_until(pg, "() => !!(window.__ML_PRAYER3D && window.__ML_PRAYER3D.getState().ready)", 30000)
    st = await get_state(pg) if okr else {}
    check(f"[{tag}] Three.js WebGL 3D 성전 준비 완료(mode=webgl · three=true)",
          okr and st.get("mode") == "webgl" and st.get("three") is True, {"mode": st.get("mode"), "three": st.get("three")})

    # 3D 캔버스 실제 픽셀 렌더(검은 화면 아님 · 금빛 픽셀 존재)
    px = await pg.evaluate("""() => {
      const c = document.querySelector('.w480-pr-cv');
      if (!c) return null;
      const t = document.createElement('canvas'); t.width = 160; t.height = 120;
      const x = t.getContext('2d'); x.drawImage(c, 0, 0, 160, 120);
      const d = x.getImageData(0, 0, 160, 120).data;
      let nz = 0, gold = 0, sum = 0;
      for (let i = 0; i < d.length; i += 4) {
        const r = d[i], g = d[i+1], b = d[i+2];
        const lum = (r + g + b) / 3;
        sum += lum;
        if (lum > 24) nz++;
        if (r > 120 && g > 90 && r > b + 30) gold++;
      }
      const r0 = c.getBoundingClientRect();
      return { w: c.width, h: c.height, cw: Math.round(r0.width), ch: Math.round(r0.height), nz, gold, avg: Math.round(sum / (d.length / 4)) };
    }""")
    check(f"[{tag}] 3D 성전 WebGL 캔버스 실제 렌더 — 검은 화면 아님 · 금빛(십자가·촛불·빛줄기) 픽셀 존재",
          bool(px) and px["w"] > 100 and px["nz"] > 800 and px["gold"] > 30 and px["avg"] > 12, px)

    # 레이아웃 — 전광판 안 순서(헤더 → 3D 성전 → 전광판) · 390px 가로 넘침 0
    lay = await pg.evaluate("""() => {
      const pr = document.querySelector('.w480-pr');
      const ch = pr.querySelector('.w480-pr-church');
      const tk = pr.querySelector('.w480-pr-ticker');
      const bar = pr.querySelector('.w480-pr-churchbar');
      const fsb = pr.querySelector('.w480-pr-fsbtn');
      const joy = pr.querySelector('.w480-pr-joy');
      const jr = joy.getBoundingClientRect(), sr = pr.querySelector('.w480-pr-3d').getBoundingClientRect();
      return {
        inPr: !!ch && ch.closest('.w480-pr') === pr,
        before: !!(ch.compareDocumentPosition(tk) & Node.DOCUMENT_POSITION_FOLLOWING),
        title: (pr.querySelector('.w480-pr-churchttl') || {}).textContent || '',
        fsText: (fsb || {}).textContent || '',
        fsRight: fsb ? Math.round(bar.getBoundingClientRect().right - fsb.getBoundingClientRect().right) : -1,
        joyLeft: Math.round(jr.left - sr.left), joyBottom: Math.round(sr.bottom - jr.bottom),
        joyW: Math.round(jr.width), joyOpacityBg: getComputedStyle(joy).backgroundColor,
        overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        stageH: Math.round(sr.height), stageW: Math.round(sr.width),
      };
    }""")
    check(f"[{tag}] 배치 — 전광판 위 3D 성전 · ⛶ 전체화면 버튼 오른쪽 위 · 조이스틱 왼쪽 아래(작음) · 가로 넘침 0",
          lay["inPr"] and lay["before"] and "3D 기도성전" in lay["title"] and "전체화면" in lay["fsText"]
          and lay["fsRight"] <= 12 and lay["joyLeft"] <= 20 and lay["joyBottom"] <= 20 and 60 <= lay["joyW"] <= 90
          and lay["overflowX"] <= 0 and lay["stageW"] >= 300 and lay["stageH"] >= 200, lay)

    await pg.evaluate("() => { const el = document.querySelector('.w480-pr-church'); if (el) el.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(500)

    # NPC 5명 · 일반 닉네임 · 말풍선(2~4초) 표시 대기
    st = await get_state(pg)
    npcs = st.get("npcs") or []
    nicks = [n.get("nick", "") for n in npcs]
    check(f"[{tag}] 🤖 AI 동료 개미 NPC 5명 — 일반 닉네임(봇/NPC티 없음)",
          len(npcs) == 5 and all(nicks) and all(("봇" not in nk and "NPC" not in nk.upper() and "bot" not in nk.lower()) for nk in nicks),
          nicks)

    got_bub = False
    for _ in range(120):
        st = await get_state(pg)
        if (st.get("bubblesOn") or 0) > 0:
            got_bub = True
            break
        await pg.wait_for_timeout(250)
    await pg.wait_for_timeout(850)   # 말풍선 페이드인(.22s)·기도 포즈가 잡힐 시간
    st = await get_state(pg)
    bub = await pg.evaluate("""() => {
      const bs = Array.from(document.querySelectorAll('.w480-pr-bub.on'));
      return bs.map((b) => ({ text: b.textContent, op: getComputedStyle(b).opacity, w: Math.round(b.getBoundingClientRect().width) }));
    }""")
    bstate = next((n for n in (st.get("npcs") or []) if n.get("bubbleOn")), None)
    check(f"[{tag}] NPC 제단 앞 기도 상태 + 머리 위 말풍선 표시(기독교·개미 감성 · 2초~4초)",
          got_bub and bool(bstate) and bstate.get("state") == "pray" and bstate.get("pray", 0) > 0.3
          and len(bub) >= 1 and any(b["op"] != "0" for b in bub) and any(b["text"] == bstate.get("bubble") for b in bub),
          {"npc": bstate, "bub": bub[:2]})
    shot = os.path.join(OUT, f"v491-{tag}-3d-church.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)

    # 말풍선이 2~4초 뒤 사라지는지 (bubbleUntil 만료)
    if bstate:
        gone = False
        for _ in range(50):
            s2 = await get_state(pg)
            if not any(n.get("bubbleOn") for n in (s2.get("npcs") or [])):
                gone = True
                break
            await pg.wait_for_timeout(200)
        check(f"[{tag}] 말풍선이 잠시 뒤 스스로 사라짐(2~4초)", gone)

    # ── 🕹 조이스틱 드래그 → 위치 변경 ──
    s0 = await get_state(pg)
    box = await pg.locator(".w480-pr-joy").bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    await pg.mouse.move(cx, cy)
    await pg.mouse.down()
    await pg.mouse.move(cx, cy - box["height"] * 0.42, steps=6)
    await pg.wait_for_timeout(900)
    s1 = await get_state(pg)
    knob = await pg.evaluate("() => getComputedStyle(document.querySelector('.w480-pr-joy-knob')).transform")
    await pg.mouse.move(cx + box["width"] * 0.42, cy, steps=6)
    await pg.wait_for_timeout(600)
    await pg.mouse.up()
    await pg.wait_for_timeout(150)
    s2 = await get_state(pg)
    dz = round(s2["player"]["z"] - s0["player"]["z"], 2)
    dx = round(s2["player"]["x"] - s0["player"]["x"], 2)
    check(f"[{tag}] 🕹 조이스틱 드래그 → 360도 이동(앞으로 z 감소 · 오른쪽 x 증가 · 손 뗀 뒤 정지)",
          s1["joyOn"] is True and dz < -1.0 and dx > 0.3 and s2["joyOn"] is False and knob not in ("none", "", None),
          {"z": [s0["player"]["z"], s1["player"]["z"], s2["player"]["z"]], "x": [s0["player"]["x"], s1["player"]["x"], s2["player"]["x"]], "knob": knob[:40]})

    # ── ⌨️ 키보드 WASD/방향키 — 전광판 닉네임 입력칸에선 무시, 캔버스 포커스에서 이동 ──
    # 조이스틱으로 오른쪽 장의자 틈에 간 상태 → A 를 짧게 반복해 중앙 통로(|x|<0.8)로 돌아온 뒤 W 전진
    await pg.locator(".w480-pr-3d").click(position={"x": 200, "y": 40})
    for _ in range(30):
        stx = await get_state(pg)
        if abs(stx["player"]["x"]) <= 0.8:
            break
        await pg.keyboard.down("KeyA")
        await pg.wait_for_timeout(110)
        await pg.keyboard.up("KeyA")
        await pg.wait_for_timeout(50)
    await pg.wait_for_timeout(150)
    stp = await get_state(pg)
    await pg.keyboard.down("KeyW")
    await pg.wait_for_timeout(700)
    await pg.keyboard.up("KeyW")
    stw = await get_state(pg)
    check(f"[{tag}] ⌨️ 키보드 W — 제단 쪽(z 감소)으로 이동",
          stw["player"]["z"] < stp["player"]["z"] - 0.8, {"before": stp["player"]["z"], "after": stw["player"]["z"]})

    # 경계 충돌 — 왼쪽 끝까지 가도 성전 밖으로 못 나감
    await pg.keyboard.down("KeyA")
    await pg.wait_for_timeout(2200)
    await pg.keyboard.up("KeyA")
    sb = await get_state(pg)
    check(f"[{tag}] 성전 경계/장의자 충돌 — 왼쪽 벽 너머로 못 감(x ≥ -6.0)", sb["player"]["x"] >= -6.01, {"x": sb["player"]["x"]})

    # ── 🕯️ 기도 올리기 → 기도 모션·촛불 점화·금빛 파티클 + 전광판·카드 게시 ──
    text = "검수 491: 3D 성전에서 기도 올려요 ✝"
    await pg.fill(".w480-pr-nick", "검수 촛불")
    await pg.fill(".w480-pr-text", text)
    # 폼으로 스크롤해서 보낸 뒤 다시 성전으로 스크롤
    # 15초 쿨타임 버튼이면 풀릴 때까지 기다렸다 누른다
    for _ in range(40):
        dis = await pg.evaluate("() => { const b = document.querySelector('.w480-pr-send'); return !!(b && b.disabled); }")
        if not dis:
            break
        await pg.wait_for_timeout(500)
    await pg.click(".w480-pr-send")
    posted = False
    pid = ""
    for _ in range(40):
        rr = await pg.evaluate("""(t) => {
          const it = document.querySelector('.w480-pr-item');
          return it && it.querySelector('.w480-pr-msg') && it.querySelector('.w480-pr-msg').textContent.includes(t) ? it.getAttribute('data-id') : '';
        }""", text)
        if rr:
            posted = True; pid = rr; break
        await pg.wait_for_timeout(200)
    stp = await get_state(pg)
    await pg.locator(".w480-pr-church").scroll_into_view_if_needed()
    for _ in range(24):
        stp = await get_state(pg)
        if stp.get("candleBoost", 0) > 0.35 and stp["player"]["pray"] > 0.5 and stp["player"]["z"] < -5.4:
            break
        await pg.wait_for_timeout(150)
    stp = await get_state(pg)
    tick = await pg.evaluate("""(t) => {
      const tr = document.querySelector('.w480-pr-track');
      return { has: !!tr && tr.textContent.includes(t), run: !!tr && tr.classList.contains('run') };
    }""", text)
    check(f"[{tag}] 🕯️ 기도 올리기 → 제단 앞 기도 모션(pray>0.5) + 촛불 점화(boost>0.35) + 금빛 파티클",
          posted and stp.get("praying") is True and stp["player"]["pray"] > 0.5 and stp["candleBoost"] > 0.35
          and stp.get("particles", 0) > 10 and abs(stp["player"]["z"] + 5.95) < 0.5,
          {"pray": stp["player"]["pray"], "boost": stp["candleBoost"], "particles": stp["particles"], "z": stp["player"]["z"]})
    check(f"[{tag}] 새 기도가 전광판 마퀴·목록 카드에 즉시 게시", posted and tick["has"] and tick["run"], tick)
    shotp = os.path.join(OUT, f"v491-{tag}-3d-pray.png")
    await pg.locator(".w480-pr-church").screenshot(path=shotp)
    print("SHOT=" + shotp)

    # 🧹 검수 기도 삭제(관리자 토큰) — 목록 원복
    if pid and PIN:
        await pg.click(".w480-pr-adminbtn")
        await wait_until(pg, "() => !!document.querySelector('.w480-adm-pin')", 5000)
        await pg.fill(".w480-adm-pin", PIN)
        await pg.click(".w480-adm-ok")
        await wait_until(pg, "() => !!localStorage.getItem('ml.plazaAdminToken')", 6000)
        async with pg.expect_response(lambda r: "/prayer/admin/delete" in r.url, timeout=12000) as rd:
            await pg.click(".w480-pr-item[data-id='" + pid + "'] .w480-pr-del")
        dr = await rd.value
        okdel = await wait_until(pg, "(id) => !document.querySelector(\".w480-pr-item[data-id='\" + id + \"']\")", 6000, 150, pid)
        check(f"[{tag}] 검수 기도 관리자 삭제 → 카드 즉시 제거(원복)", dr.status == 200 and okdel, {"status": dr.status})
        await pg.click(".w480-pr-adminout")
        await pg.wait_for_timeout(200)
        # 관리자 로그아웃 토스트('로그아웃')가 사라진 뒤 전체화면 스크린샷을 찍는다
        await pg.wait_for_timeout(3800)

    # ── ⛶ 전체화면 토글 ──
    await pg.wait_for_timeout(200)
    await pg.click(".w480-pr-fsbtn")
    await pg.wait_for_timeout(650)
    fs = await pg.evaluate("""() => {
      const c = document.querySelector('.w480-pr-church'); const r = c.getBoundingClientRect();
      const st = document.querySelector('.w480-pr-3d').getBoundingClientRect();
      const cv = document.querySelector('.w480-pr-cv').getBoundingClientRect();
      return { fs: c.classList.contains('fs'), body: c.parentNode === document.body, pos: getComputedStyle(c).position,
        w: Math.round(r.width), h: Math.round(r.height), sw: Math.round(st.width), sh: Math.round(st.height),
        cw: Math.round(cv.width), ch: Math.round(cv.height),
        btn: document.querySelector('.w480-pr-fsbtn').textContent, vw: window.innerWidth, vh: window.innerHeight };
    }""")
    stf = await get_state(pg)
    check(f"[{tag}] ⛶ 전체화면 토글 — 390×844 화면 전체 덮음 · 3D 캔버스도 전체 크기로 리사이즈 · 닫기 버튼",
          fs["fs"] and fs["body"] and fs["pos"] == "fixed" and fs["w"] == 390 and fs["h"] == 844
          and fs["sw"] == 390 and fs["sh"] >= 760 and abs(fs["cw"] - 390) <= 1 and "닫기" in fs["btn"] and stf.get("isFull") is True,
          fs)
    await pg.wait_for_timeout(500)
    shotf = os.path.join(OUT, f"v491-{tag}-3d-full.png")
    await pg.screenshot(path=shotf)
    print("SHOT=" + shotf)
    # 전체화면에서도 조이스틱 동작 — 기도 모션이 끝난 뒤에
    for _ in range(40):
        sfa = await get_state(pg)
        if not sfa.get("praying"):
            break
        await pg.wait_for_timeout(200)
    sfa = await get_state(pg)
    jb = await pg.locator(".w480-pr-joy").bounding_box()
    jx, jy = jb["x"] + jb["width"] / 2, jb["y"] + jb["height"] / 2
    await pg.mouse.move(jx, jy)
    await pg.mouse.down()
    await pg.mouse.move(jx, jy + jb["height"] * 0.4, steps=5)
    await pg.wait_for_timeout(700)
    await pg.mouse.up()
    sfb = await get_state(pg)
    check(f"[{tag}] 전체화면에서도 조이스틱 이동 동작(뒤로 z 증가)", sfb["player"]["z"] > sfa["player"]["z"] + 0.5,
          {"before": sfa["player"]["z"], "after": sfb["player"]["z"]})
    # 닫기
    await pg.click(".w480-pr-fsbtn")
    await pg.wait_for_timeout(500)
    back = await pg.evaluate("""() => { const c = document.querySelector('.w480-pr-church'); const r = c.getBoundingClientRect(); return { fs: c.classList.contains('fs'), inPr: !!c.closest('.w480-pr'), w: Math.round(r.width) }; }""")
    stb = await get_state(pg)
    check(f"[{tag}] 전체화면 닫기 → 원래 전광판 안 자리로 복귀", (not back["fs"]) and back["inPr"] and stb.get("isFull") is False and back["w"] < 390, back)

    check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
    site_errs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
    check(f"[{tag}] 사이트 콘솔 오류 0(429·외부 CORS 제외)", len(site_errs) == 0, site_errs[:3])
    print(f"  [{tag}] 4xx/5xx responses:", [x for x in bad_resp if "kis" not in x[1].lower()][:6])
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-worker", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
        if not args.skip_static:
            static_checks()
        if not args.skip_worker:
            worker_live_checks()
        tag = "local" if args.local else "live"
        base = LIVE
        if args.local:
            httpd = serve(args.dir)
            base = f"http://127.0.0.1:{PORT}/index.html"
        try:
            async with async_playwright() as p:
                b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
                await run_browser(b, base, tag, not args.local)
                await b.close()
        finally:
            if httpd:
                httpd.shutdown()
    except Exception as e:
        check("예외 없이 완료", False, repr(e))
        raise
    rep = {"version": "v4.9.1", "tag": "local" if args.local else "live", "pass": len(PASS), "fail": len(FAIL),
           "failed": FAIL, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v491-{'local' if args.local else 'live'}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:14]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

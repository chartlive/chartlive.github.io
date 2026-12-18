#!/usr/bin/env python3
"""v4.9.3b 검수 — 📷 캡처(랭킹100 · 기도예배당 · 청산맵) + 개신교 교회 예배당 컨셉 + 내 캐릭터 동작 3종 + NPC 자연스러운 행동.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v493b.py --local --dir /workspace/.tmp/v493site
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v493b.py            # 라이브

검수 항목
  A) 정적 — VERSION 4.9.3 · 세 캡처 카드(1080px 다크&골드) · 📷 버튼 3곳 · 3D 스냅샷 render 재호출
             · 개신교 예배당(강대상+펼친 성경 · 우드 창문 · 장미창/제단/촛불 제거 · '기도예배당')
             · 대나무숲 제거 & 기도예배당 메인 · 캐릭터 동작 3종 · NPC 역할/행동
  B) 브라우저(390×844)
     - 개미놀이터: 대나무숲 0 · 기도예배당이 맨 위 · WebGL 3D 실제 픽셀(검은 화면 아님)
     - NPC 5명: 앉기/기도/할렐루야/서 있기 섞임 · 일부 오래 정지
     - 🪑 앉기(장의자로 이동·착석) → 이동 시 자동 일어서기 · 🙏 무릎 꿇기 · 🙌 할렐루야 토글
     - 📷 기도예배당 캡처(일반+전체화면): 1080px 카드 · 3D 픽셀 비검은색 · 전체화면에서 모달이 위에 뜸
     - 📷 랭킹100 모달 캡처(급등·거래대금): 헤더 ✕ 왼쪽 버튼 · 상위 25종목 카드
     - 📷 청산맵 캡처(BTC·ETH): 현재가·롱숏비율·OI·1h/4h/24h·청산맵 이미지 카드
     - 스크린샷: v493b-{tag}-rank100-cap.png · v493b-{tag}-pray3d-cap.png · v493b-{tag}-liq-cap.png (+card 원본 PNG)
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

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8853

PASS, FAIL = [], []
T0 = time.time()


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


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    wjs, wcss = rd("v480_widgets.js"), rd("v480_widgets.css")

    check("v480_widgets.js — VERSION 4.9.3", "const VERSION = '4.9.3';" in wjs)

    # 1) 캡처 카드 3종 (1080px = 논리 432 × 2.5)
    check("capture helper — openWidgetCap(#capModal 공유/저장 우선 · captureModal 폴백) + capBase(432×2.5=1080px 다크&골드)",
          "function openWidgetCap(cv, name, text)" in wjs and "window.openCapModal" in wjs
          and "function capBase(W, H)" in wjs and "const S = 2.5;" in wjs
          and "bg.addColorStop(0, '#0c0906'); bg.addColorStop(0.5, '#151006'); bg.addColorStop(1, '#0a0806');" in wjs)
    check("📊 랭킹100 캡처 카드 — 상위 25종목 · 순위·종목명·현재가·등락률·거래대금·기준시각",
          "function rk100CardCanvas(o)" in wjs and "const rows = (o.rows || []).slice(0, 25);" in wjs
          and "function capBrandRow(g, W, PAD, y, rightTxt)" in wjs
          and "g.fillText(isNum(r.p) ? money(r.p" in wjs and "g.fillText(fmtPct(pct), 320, yT + 31);" in wjs
          and "g.fillText(vf.text, W - PAD, yT + 24);" in wjs)
    check("📊 랭킹100 모달 — 헤더 ✕ 왼쪽에 '📷 캡처' 버튼(.w480-rk100-cap) · 현재 보고 있는 type/market 반영",
          "capBtn.className = 'w480-capbtn w480-rk100-cap';" in wjs
          and "rkHd.insertBefore(capBtn, rkHd.querySelector('.w480-modal-x'));" in wjs
          and "rk100CardCanvas({ rows: top, type: rType, market: rMarket })" in wjs
          and "openWidgetCap(out.cv, out.name, lines.join('\\n'));" in wjs
          and "body:has(.w480-rk100-wrap) #capModal{ z-index:260 !important; }" in wcss)
    check("💥 청산맵 캡처 카드 — 선택 코인·현재가·OKX 롱숏비율·OI·1h/4h/24h·실제 청산맵 캔버스",
          "function liqCardCanvas(d, sym, mapCv)" in wjs and "function liqShareText(d, sym)" in wjs
          and "g.drawImage(mapCv, 0, 0, mapCv.width, mapCv.height, PAD + 6, mapTop + 6, inner - 12, mapH);" in wjs
          and "LIQ_WIN_KEYS.forEach(([k, tk], i) => {" in wjs
          and "const ratioTxt = T('liqRatio') + ' ' + (a.ratio && isNum(a.ratio.v) ? fmt(a.ratio.v, 2) : '–');" in wjs
          and "g.fillText(oiTxt, W - PAD, 130);" in wjs)
    check("💥 청산맵 헤더(LIVE / 📷 / ↻) — data-liq-cap 버튼 · 현재 sym/data 로 캡처",
          'class="w480-mini w480-liq-capbtn" data-liq-cap' in wjs
          and "liqCapBtn.addEventListener('click', () => {" in wjs
          and "liqCardCanvas(data, sym, cvEl)" in wjs)
    check("⛪ 기도예배당 캡처 카드 — 3D/2D 화면 + ⛪ 배지 + 내 닉네임/기도문 + 푸터",
          "function churchCardCanvas(snap, info)" in wjs
          and "const badge = '⛪ ' + T('chTitle');" in wjs
          and "g.drawImage(snap, 0, 0, sw, sh, PAD, imgTop, inner, imgH);" in wjs
          and "g.fillText('🙏 ' + nick + ' · ' + T('chCapMyPray'), PAD + 14, boxTop + 22);" in wjs)
    check("⛪ 3D/2D 스냅샷 — 캡처 직전 같은 프레임 renderer.render 재호출(snap) + preserveDrawingBuffer",
          wjs.count("snap() { try { api.render(); } catch (_) {} return ") == 2
          and "preserveDrawingBuffer: true" in wjs
          and "const captureChurch = " not in wjs and "function captureChurch()" in wjs
          and "snap = view.snap ? view.snap() : null;" in wjs)
    check("⛪ 기도예배당 헤더 우측 ⛶ 전체화면 왼쪽에 📷(.w480-pr-capbtn) — 전체화면에서도 같은 버튼",
          'class="w480-pr-capbtn"' in wjs and "capBtn.addEventListener('click', () => { captureChurch(); });" in wjs
          and ".w480-pr-capbtn{" in wcss and "html.w480-pr-fslock #capModal{ z-index:260 !important; }" in wcss)

    # 2) 개신교 교회 예배당 컨셉
    check("명칭 — '기도예배당' (ko/en/zh/ja), '기도성전' 문구 제거",
          "chTitle: ['기도예배당', 'Prayer Chapel', '祈祷礼拜堂', '祈り礼拝堂']," in wjs
          and "chSub: ['조이스틱으로 예배당을 거닐고 강단 앞에서 기도해요'" in wjs
          and "3D 기도성전" not in wjs)
    check("제단·촛불 제거 → 원목 강대상(설교대)+펼쳐진 성경책+따뜻한 강단 스포트라이트",
          "candX" not in wjs and "flames" not in wjs and "M.candle" not in wjs and "M.flame" not in wjs
          and "add(B(1.12, 0.84, 0.68), M.wood, 0, 1.06, -8.9);" in wjs
          and "const bible = new THREE.Group();" in wjs and "M.paper" in wjs
          and "new THREE.SpotLight(0xffe6b8" in wjs and "pulpitSpot.intensity = 52 + 46 * boost" in wjs)
    check("성당 스테인드글라스·장미창 완전 제거 → 우드 프레임 아치 교회 창문 + 은은한 금빛 후광",
          "roseTex" not in wjs and "stainedTex" not in wjs and "GLASS_COLS" not in wjs
          and "function churchWinTex(seed)" in wjs and "function archHaloTex()" in wjs
          and "archShape(x, 8, 6, 112, 244); x.fillStyle = '#6b4526'" in wjs)
    check("십자가 + 은은한 후광 유지 · 2D 폴백도 창문/강대상/성경/후광 교체 · 2D 에도 장미창 0",
          "add(B(0.58, 4.8, 0.32), M.gold, 0, 4.9, -12.25);" in wjs
          and "map: archHaloTex()" in wjs
          and "따뜻한 우드 프레임 교회 창문 (양옆)" in wjs
          and "원목 강대상(설교대) + 펼친 성경책" in wjs
          and "GLASS[" not in wjs and "new THREE.CircleGeometry(1.35" not in wjs)

    # 3) 대나무숲 제거 & 기도예배당 메인
    check("개미놀이터 — 대나무숲 UI 제거 · 기도예배당 맨 위 메인 → 뇌동 브레이크 → 사주 순서",
          "const kids = [mountPrayer(root, ctx), mountBrake(root, ctx), mountSaju(root, ctx)];" in wjs
          and "mountBamboo(root, ctx)" not in wjs
          and "mountBamboo," in wjs)   # API 는 보존

    # 4) 내 캐릭터 동작 3종
    check("내 캐릭터 동작 바(.w480-pr-ctl) — 🪑 앉기 · 🙏 무릎 꿇기 · 🙌 할렐루야 토글 버튼",
          'class="w480-pr-ctl"' in wjs and 'data-act="sit"' in wjs and 'data-act="kneel"' in wjs and 'data-act="praise"' in wjs
          and "function toggleAct(kind)" in wjs and "function syncActBtns()" in wjs
          and ".w480-actbtn.on{" in wcss and ".w480-pr-church.fs .w480-pr-ctl{" in wcss)
    check("포즈 — 🪑 장의자 착석(-π/2 다리 · +0.22 y) · 🙏 무릎 꿇기(1.3/1.4) · 🙌 할렐루야(-π·0.96 팔 + 좌우 흔들)",
          "rig.legL.rotation.x = legSwing + 1.3 * kk - (Math.PI / 2) * ss;" in wjs
          and "const armBase = -sw * 0.85 * (1 - kk) * (1 - ss) * (1 - pp) - 1.4 * kk - 0.55 * ss - (Math.PI * 0.96) * pp + praiseWave;" in wjs
          and "rig.g.rotation.z = Math.sin(t * 2.3 + ph) * 0.045 * pp;" in wjs
          and "rig.g.position.set(c.x, -0.3 * kk + bob + 0.22 * ss, c.z);" in wjs
          and "const praiseWave = Math.sin(t * 3.2 + ph) * 0.26 * pp;" in wjs)
    check("앉기 — 가장 가까운 빈 장의자(CH_SEATS 30석)로 이동 · 이동 입력 시 자동 일어서기(통로 자리로)",
          "const CH_SEATS = [];" in wjs and "CH_SEATS.push({" in wjs
          and "function freeSeatFor(x, z, forNpc)" in wjs and "function standUpFromSit()" in wjs
          and "if (p.act) { if (p.act === 'sit') standUpFromSit(); p.act = ''; p.seat = null; syncActBtns(); }" in wjs)

    # 5) NPC 자연스러운 행동
    check("NPC 5명 역할 — altar·pew·walker·prayer·praiser (앉기·기도·찬양·서 있기·천천히 걷기 혼합)",
          all(x in wjs for x in ("role: 'altar'", "role: 'pew'", "role: 'walker'", "role: 'prayer'", "role: 'praiser'"))
          and "state: 'sit', seat: '2-1-1'" in wjs and "state: 'praise'" in wjs)
    check("NPC — 오래 멈춤(4~10초 idle) · 무릎 꿇고 기도(6~14초) · 할렐루야 찬양 · 앉아 쉬기(12~26초) · 천천히 걷기(1.12~1.28)",
          "npcGoIdle(n, 4, 10)" in wjs and "npcStartPray(n, 7 + Math.random() * 7)" in wjs
          and "npcStartPraise(n, 6 + Math.random() * 6)" in wjs
          and "n.state = 'sit'; n.sitT = 12 + Math.random() * 14;" in wjs
          and "(n.role === 'walker' ? 1.12 : 1.28) * dt;" in wjs
          and "n.state = 'toSeat'; n.path = chPath(n, { x: st.x, z: st.z });" in wjs)
    check("idle 숨쉬기·고개 움직임 — poseRig breath/headTurn (3D) + drawChar breath (2D)",
          "const breath = Math.sin(t * 1.6 + ph) * 0.018 * idleAmt;" in wjs
          and "rig.head.rotation.y = Math.sin(t * 0.62 + ph) * 0.24 * idleAmt;" in wjs
          and "const breath = Math.sin(t * 1.6 + ph) * 0.014 * u * idleAmt;" in wjs)

    # 6) 4개국어
    check("i18n — capBtn·capAria·chCtl·chSit·chKneel·chPraise·chCapMyPray 등 4개국어",
          all(k in wjs for k in ("capBtn:", "capAria:", "capFail:", "chCtl:", "chSit:", "chKneel:", "chPraise:", "chCapMyPray:", "chCapNoPray:", "chCapBadge:")))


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
        let sum = 0, nz = 0, gold = 0, warm = 0, goldLum = 0;
        for (let k = 0; k < d.length; k += 4) {
          const r = d[k], g = d[k+1], b = d[k+2], l = (r + g + b) / 3;
          sum += l; if (l > 28) nz++;
          if (r > 120 && g > 90 && r > b + 25) { gold++; goldLum += l; }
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


async def tap(pg, sel):
    await pg.locator(sel).first.click()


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
        u = route.request.url.split("?")[0] + f"?v=4.9.3b&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(900)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_timeout(500)

    # ── 1) 개미놀이터: 대나무숲 제거 · 기도예배당 메인 ──
    ok = await wait_until(pg, "() => !!document.querySelector('.w480-pr .w480-pr-church')", 10000)
    check(f"[{tag}] 개미놀이터에 ⛪ 기도예배당 마운트", ok)
    org = await pg.evaluate("""() => {
      const pz = document.querySelector('.w480-plaza');
      const kids = pz ? [...pz.children] : [];
      const pr = pz ? pz.querySelector('.w480-pr') : null;
      const idx = pr ? kids.indexOf(pr) : -1;
      const order = kids.map((c) => c.className.replace(/\\bw480\\b\\s*/g, '').trim().split(/\\s+/)[0]);
      return {
        bamboo: !!document.querySelector('.w480-bamboo, .w480-bm-title, .w480-bm-form'),
        idx, order,
        brake: !!pz.querySelector('.w480-brake'), saju: !!pz.querySelector('.w480-saju'),
        prBeforeBrake: !!(pr && pz.querySelector('.w480-brake') && (pr.compareDocumentPosition(pz.querySelector('.w480-brake')) & Node.DOCUMENT_POSITION_FOLLOWING)),
        title: (document.querySelector('.w480-pr-churchttl') || {}).textContent || '',
        sub: (document.querySelector('.w480-pr-churchsub') || {}).textContent || '',
        extraSub: (document.querySelector('#view-extra .extra-hd small') || {}).textContent || '',
        kids: kids.length,
      };
    }""")
    check(f"[{tag}] 대나무숲 UI 제거 · ⛪ 기도예배당이 개미놀이터 맨 위 메인(첫 카드) → 뇌동 브레이크 → 사주",
          (not org["bamboo"]) and org["idx"] == 0 and org["prBeforeBrake"] and org["brake"] and org["saju"] and org["kids"] == 3,
          org)
    check(f"[{tag}] 개미놀이터 머리말 안내문도 '대나무숲' → 기도예배당으로 교체",
          "대나무숲" not in org["extraSub"] and "기도예배당" in org["extraSub"], org["extraSub"])
    check(f"[{tag}] 기도예배당 제목·안내 문구 — 개신교 교회 컨셉('기도예배당', 제단/성전 표현 없음)",
          "기도예배당" in org["title"] and "기도성전" not in org["title"] and "성전" not in org["sub"] and "강단" in org["sub"],
          {"title": org["title"], "sub": org["sub"]})

    okr = await wait_until(pg, "() => !!(window.__ML_PRAYER3D && window.__ML_PRAYER3D.getState().ready)", 30000)
    st = await get_state(pg) if okr else {}
    check(f"[{tag}] Three.js WebGL 3D 예배당 준비 완료(mode=webgl · three=true)",
          okr and st.get("mode") == "webgl" and st.get("three") is True, {"mode": st.get("mode"), "three": st.get("three")})

    # 3D 실제 픽셀 (검은 화면 아님 · 따뜻한 금빛/아이보리 픽셀 존재 · 원색 스테인드글라스 없음)
    px = await pg.evaluate("""() => {
      const c = document.querySelector('.w480-pr-cv');
      if (!c) return null;
      const t = document.createElement('canvas'); t.width = 180; t.height = 135;
      const x = t.getContext('2d'); x.drawImage(c, 0, 0, 180, 135);
      const d = x.getImageData(0, 0, 180, 135).data;
      let nz = 0, gold = 0, warm = 0, rainbow = 0, sum = 0;
      for (let i = 0; i < d.length; i += 4) {
        const r = d[i], g = d[i+1], b = d[i+2], l = (r + g + b) / 3;
        sum += l; if (l > 24) nz++;
        if (r > 120 && g > 90 && r > b + 22) gold++;
        if (r > b + 10 && r > 55) warm++;
        /* 원색 스테인드글라스(파랑·초록·보라) 픽셀 — 교체 후엔 거의 없어야 */
        const mx = Math.max(r, g, b), mn = Math.min(r, g, b);
        if (mx > 110 && mx - mn > 70 && (b > r + 25 || g > r + 25)) rainbow++;
      }
      return { w: c.width, h: c.height, cw: Math.round(c.getBoundingClientRect().width), ch: Math.round(c.getBoundingClientRect().height),
               nz, gold, warm, rainbow, avg: Math.round(sum / (d.length / 4)) };
    }""")
    check(f"[{tag}] 3D 예배당 WebGL 실제 렌더 — 검은 화면 아님 · 따뜻한 금빛/아이보리 픽셀 존재 · 원색 스테인드글라스 없음",
          bool(px) and px["w"] > 100 and px["nz"] > 800 and px["gold"] > 30 and px["warm"] > 800 and px["rainbow"] < 120 and px["avg"] > 14,
          px)

    lay = await pg.evaluate("""() => {
      const ch = document.querySelector('.w480-pr-church');
      const ctl = ch.querySelector('.w480-pr-ctl');
      const cap = ch.querySelector('.w480-pr-capbtn');
      const fsb = ch.querySelector('.w480-pr-fsbtn');
      const acts = [...ch.querySelectorAll('.w480-actbtn')].map((b) => b.getAttribute('data-act') + ':' + b.textContent.trim());
      const bar = ch.querySelector('.w480-pr-churchbar');
      return {
        hasCtl: !!ctl, acts,
        capLeftOfFs: !!(cap && fsb && (cap.compareDocumentPosition(fsb) & Node.DOCUMENT_POSITION_FOLLOWING)) && Math.round(fsb.getBoundingClientRect().left - cap.getBoundingClientRect().right) >= -1,
        capVisible: cap ? Math.round(cap.getBoundingClientRect().width) >= 26 : false,
        ctlW: ctl ? Math.round(ctl.getBoundingClientRect().width) : 0,
        overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        barH: Math.round(bar.getBoundingClientRect().height),
      };
    }""")
    check(f"[{tag}] 헤더: ⛶ 전체화면 왼쪽에 📷 캡처 버튼 · 3D 캔버스 아래 동작 바(🪑 앉기·🙏 무릎 꿇기·🙌 할렐루야) · 가로 넘침 0",
          lay["hasCtl"] and lay["capLeftOfFs"] and lay["capVisible"]
          and [a.split(":")[0] for a in lay["acts"]] == ["sit", "kneel", "praise"]
          and all(any(k in a for k in ("앉", "무릎", "할렐루야")) for a in lay["acts"])
          and lay["ctlW"] >= 300 and lay["overflowX"] <= 0, lay)

    await pg.evaluate("() => { const el = document.querySelector('.w480-pr-church'); if (el) el.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(400)
    shot = os.path.join(OUT, f"v493b-{tag}-chapel.png")
    await pg.locator(".w480-pr-church").screenshot(path=shot)
    print("SHOT=" + shot)

    # ── 2) NPC 자연스러운 행동 — 앉기/기도/할렐루야/서 있기/걷기 섞임 · 일부 오래 정지 ──
    st0 = await get_state(pg)
    npcs0 = st0.get("npcs") or []
    init_states = [n.get("state") for n in npcs0]
    roles = {n.get("nick"): n.get("role") for n in npcs0}
    check(f"[{tag}] NPC 5명 역할 — altar·pew·walker·prayer·praiser 로 행동이 처음부터 섞여 있음(기도·앉기·걷기·서 있기·찬양)",
          len(npcs0) == 5 and set(roles.values()) == {"altar", "pew", "walker", "prayer", "praiser"}
          and "pray" in init_states and "sit" in init_states and "praise" in init_states and "idle" in init_states and "walk" in init_states,
          {"states": init_states, "roles": roles})
    sitn = next((n for n in npcs0 if n.get("state") == "sit"), None)
    check(f"[{tag}] 장의자에 앉아 쉬는 NPC — sit>0.8 · 장의자 자리(seat) 차지 · 한자리에 머무름",
          bool(sitn) and sitn.get("sit", 0) > 0.8 and bool(sitn.get("seat")) and abs(sitn.get("x", 0)) > 1.2,
          sitn)

    # 6초 동안 NPC 위치 변화 관찰 — 앉은 NPC·강단 앞 NPC 등 일부가 계속 한자리(정지)에 있는지
    p0 = {n["nick"]: (n["x"], n["z"]) for n in npcs0}
    seen_states = set(init_states)
    max_move = {n["nick"]: 0.0 for n in npcs0}
    t_end = time.time() + 6.2
    while time.time() < t_end:
        s = await get_state(pg)
        for n in (s.get("npcs") or []):
            seen_states.add(n.get("state"))
            ox, oz = p0.get(n["nick"], (n["x"], n["z"]))
            max_move[n["nick"]] = max(max_move[n["nick"]], ((n["x"] - ox) ** 2 + (n["z"] - oz) ** 2) ** 0.5)
        await pg.wait_for_timeout(350)
    still = [k for k, v in max_move.items() if v < 0.45]
    check(f"[{tag}] NPC 일부는 가만히 서 있거나 기도·착석으로 오래 머무름(6초간 위치 변화 < 0.45m인 NPC ≥ 2명)",
          len(still) >= 2 and "sit" in seen_states and "pray" in seen_states and "praise" in seen_states,
          {"still": still, "max_move": {k: round(v, 2) for k, v in max_move.items()}, "seen": sorted(seen_states)})
    st1 = await get_state(pg)
    idle_like = [n for n in (st1.get("npcs") or []) if n.get("state") in ("idle", "pray", "sit", "praise")]
    check(f"[{tag}] NPC 들이 걷기만 하지 않음 — 관찰 시점에 idle/pray/sit/praise 상태가 다수",
          len(idle_like) >= 3, [n.get("state") for n in (st1.get("npcs") or [])])

    # ── 3) 내 캐릭터 동작 3종 ──
    await pg.evaluate("() => { const el = document.querySelector('.w480-pr-church'); if (el) el.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(300)
    # 🪑 의자에 앉기
    await tap(pg, '.w480-actbtn[data-act="sit"]')
    oks = await wait_until(pg, "() => { const s = window.__ML_PRAYER3D.getState(); return s.player.act === 'sit' && s.player.sit > 0.8 && !!s.player.seat; }", 9000)
    sts = await get_state(pg)
    seat_ok = oks and abs(sts["player"]["x"]) > 1.2 and sts["player"]["sit"] > 0.8
    btn_on = await pg.evaluate("""() => { const b = document.querySelector('.w480-actbtn[data-act="sit"]'); return { on: b.classList.contains('on'), pressed: b.getAttribute('aria-pressed') }; }""")
    check(f"[{tag}] 🪑 의자에 앉기 — 가장 가까운 장의자 자리로 이동해 착석(sit>0.8 · seat · |x|>1.2 · 버튼 ON)",
          seat_ok and btn_on["on"] and btn_on["pressed"] == "true",
          {"act": sts["player"]["act"], "sit": sts["player"]["sit"], "seat": sts["player"]["seat"], "x": sts["player"]["x"], "z": sts["player"]["z"], "btn": btn_on})
    shs = os.path.join(OUT, f"v493b-{tag}-sit.png")
    await pg.locator(".w480-pr-church").screenshot(path=shs)
    print("SHOT=" + shs)

    # 이동하면 자동으로 일어서서 걷기 (WASD)
    x0, z0 = sts["player"]["x"], sts["player"]["z"]
    await pg.keyboard.down("KeyW")
    await pg.wait_for_timeout(650)
    await pg.keyboard.up("KeyW")
    await pg.wait_for_timeout(500)
    stu = await get_state(pg)
    check(f"[{tag}] 앉은 상태에서 WASD 이동 → 자동으로 일어서서 걷기(act='' · sit 감소 · 통로 자리로 이동)",
          stu["player"]["act"] == "" and stu["player"]["sit"] < 0.5 and stu["player"]["z"] < z0 - 0.25,
          {"before": [x0, z0], "after": [stu["player"]["x"], stu["player"]["z"]], "act": stu["player"]["act"], "sit": stu["player"]["sit"]})

    # 🙏 무릎 꿇기
    await tap(pg, '.w480-actbtn[data-act="kneel"]')
    okk = await wait_until(pg, "() => { const s = window.__ML_PRAYER3D.getState(); return s.player.act === 'kneel' && s.player.pray > 0.8; }", 4000)
    stk = await get_state(pg)
    kon = await pg.evaluate("""() => { const b = document.querySelector('.w480-actbtn[data-act="kneel"]'); return b.classList.contains('on') && b.getAttribute('aria-pressed') === 'true'; }""")
    check(f"[{tag}] 🙏 무릎 꿇기 — 무릎 꿇고 합장 기도 포즈(pray>0.8 · 버튼 ON)", okk and kon and stk["player"]["pray"] > 0.8,
          {"act": stk["player"]["act"], "pray": stk["player"]["pray"]})
    shk = os.path.join(OUT, f"v493b-{tag}-kneel.png")
    await pg.locator(".w480-pr-church").screenshot(path=shk)
    print("SHOT=" + shk)
    await tap(pg, '.w480-actbtn[data-act="kneel"]')
    okoff = await wait_until(pg, "() => { const s = window.__ML_PRAYER3D.getState(); return s.player.act === '' && s.player.pray < 0.4; }", 4000)
    check(f"[{tag}] 🙏 무릎 꿇기 다시 누르면 해제(act='' · pray<0.4)", okoff)

    # 🙌 할렐루야
    await tap(pg, '.w480-actbtn[data-act="praise"]')
    okp = await wait_until(pg, "() => { const s = window.__ML_PRAYER3D.getState(); return s.player.act === 'praise' && s.player.praise > 0.8; }", 4000)
    stp = await get_state(pg)
    pon = await pg.evaluate("""() => { const b = document.querySelector('.w480-actbtn[data-act="praise"]'); return b.classList.contains('on') && b.getAttribute('aria-pressed') === 'true'; }""")
    check(f"[{tag}] 🙌 할렐루야 — 양팔 높이 든 찬양 포즈(praise>0.8 · 버튼 ON)", okp and pon and stp["player"]["praise"] > 0.8,
          {"act": stp["player"]["act"], "praise": stp["player"]["praise"]})
    shp = os.path.join(OUT, f"v493b-{tag}-praise.png")
    await pg.locator(".w480-pr-church").screenshot(path=shp)
    print("SHOT=" + shp)
    # 이동하면 자동 해제
    await pg.keyboard.down("KeyS")
    await pg.wait_for_timeout(450)
    await pg.keyboard.up("KeyS")
    await pg.wait_for_timeout(350)
    stp2 = await get_state(pg)
    check(f"[{tag}] 할렐루야 상태에서 이동 → 자동 해제(act='' · praise 감소)",
          stp2["player"]["act"] == "" and stp2["player"]["praise"] < 0.6, {"act": stp2["player"]["act"], "praise": stp2["player"]["praise"]})

    # ── 4) 📷 기도예배당 캡처 (일반 뷰) ──
    await pg.evaluate("() => { const el = document.querySelector('.w480-pr-church'); if (el) el.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(500)
    await tap(pg, ".w480-pr-capbtn")
    okc = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth > 0; }", 8000)
    ci = await cap_info(pg) if okc else None
    check(f"[{tag}] 📷 기도예배당 캡처(일반) — #capModal 열림 · 1080px 다크&골드 카드 · 3D 픽셀 비검은색 · '🙏 닉네임 · 나의 기도' · 공유문에 기도예배당",
          bool(ci) and ci["px"] and ci["px"]["w"] == 1080 and ci["px"]["h"] > 1200 and ci["px"]["avg"] > 18
          and ci["px"]["gold"] > 150 and ci["px"]["warm"] > 600
          and ("기도예배당" in ci["text"]) and ("나의 기도" in ci["text"]) and ("market-live-chapel" in ci["name"])
          and "1장 고화질" in ci["meta"],
          ci and {"w": ci["px"]["w"], "h": ci["px"]["h"], "avg": ci["px"]["avg"], "gold": ci["px"]["gold"], "warm": ci["px"]["warm"], "name": ci["name"], "meta": ci["meta"], "text": ci["text"][:120]})
    shot = os.path.join(OUT, f"v493b-{tag}-pray3d-cap.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    cardp = os.path.join(OUT, f"v493b-{tag}-pray3d-card.png")
    await save_card(pg, cardp)
    await close_cap(pg)

    # ── 5) ⛶ 전체화면 — 동작 버튼 + 📷 캡처가 전체화면 위에 뜨는지 ──
    await tap(pg, ".w480-pr-fsbtn")
    await pg.wait_for_timeout(800)
    stf = await get_state(pg)
    fs = await pg.evaluate("""() => {
      const c = document.querySelector('.w480-pr-church'); const r = c.getBoundingClientRect();
      const ctl = c.querySelector('.w480-pr-ctl').getBoundingClientRect();
      const cap = c.querySelector('.w480-pr-capbtn').getBoundingClientRect();
      const cv = c.querySelector('.w480-pr-cv').getBoundingClientRect();
      return { fs: c.classList.contains('fs'), w: Math.round(r.width), h: Math.round(r.height),
               ctlTop: Math.round(ctl.top), ctlBottom: Math.round(ctl.bottom), ctlH: Math.round(ctl.height),
               capW: Math.round(cap.width), capTop: Math.round(cap.top), cvH: Math.round(cv.height), vh: innerHeight };
    }""")
    check(f"[{tag}] ⛶ 전체화면 — 390×844 가득 · 동작 바·📷 버튼이 화면 안에 보이고 캔버스도 커짐",
          fs["fs"] and stf.get("isFull") is True and fs["w"] == 390 and fs["h"] == 844
          and fs["ctlBottom"] <= fs["vh"] and fs["ctlH"] >= 36 and fs["capW"] >= 26 and fs["capTop"] >= 0 and fs["cvH"] >= 500,
          fs)
    # 전체화면에서 동작 버튼(할렐루야) → 캡처
    await tap(pg, '.w480-actbtn[data-act="praise"]')
    okfp = await wait_until(pg, "() => { const s = window.__ML_PRAYER3D.getState(); return s.player.act === 'praise' && s.player.praise > 0.8; }", 4000)
    stfp = await get_state(pg)
    check(f"[{tag}] 전체화면에서 🙌 할렐루야 버튼 동작", okfp and stfp.get("isFull") is True, {"act": stfp["player"]["act"], "praise": stfp["player"]["praise"]})

    await tap(pg, ".w480-pr-capbtn")
    okcf = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth > 0; }", 8000)
    cif = await cap_info(pg) if okcf else None
    check(f"[{tag}] 📷 전체화면 캡처 — 전체화면(z145) 위로 캡처 모달이 뜸(z=260 · elementFromPoint 가 #capModal) · 세로 3D 화면 카드",
          bool(cif) and cif["vis"] and cif["inModal"] and cif["z"] == "260" and cif["px"] and cif["px"]["w"] == 1080
          and cif["px"]["h"] > (ci["px"]["h"] + 150 if ci and ci["px"] else 0) and cif["px"]["avg"] > 18 and cif["px"]["gold"] > 150,
          cif and {"z": cif["z"], "inModal": cif["inModal"], "w": cif["px"]["w"], "h": cif["px"]["h"], "avg": cif["px"]["avg"], "gold": cif["px"]["gold"]})
    shot = os.path.join(OUT, f"v493b-{tag}-pray3d-cap-full.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    cardf = os.path.join(OUT, f"v493b-{tag}-pray3d-card-full.png")
    await save_card(pg, cardf)
    await close_cap(pg)
    await tap(pg, ".w480-pr-fsbtn")
    await wait_until(pg, "() => window.__ML_PRAYER3D.getState().isFull === false", 3000)
    await pg.wait_for_timeout(600)

    # ── 6) 📷 랭킹 100위 모달 캡처 ──
    await pg.evaluate("() => setNav('home')")
    await pg.wait_for_timeout(700)
    okm = await wait_until(pg, "() => !!document.querySelector('.w480-rank .w480-rk-more')", 12000)
    await pg.locator(".w480-rank .w480-rk-more").scroll_into_view_if_needed()
    await tap(pg, ".w480-rank .w480-rk-more")
    okl = await wait_until(pg, "() => document.querySelectorAll('.w480-rk100-row').length >= 20", 15000)
    rh = await pg.evaluate("""() => {
      const wrap = document.querySelector('.w480-rk100-wrap'); if (!wrap) return null;
      const cap = wrap.querySelector('.w480-rk100-cap'); const x = wrap.querySelector('.w480-modal-x');
      const hd = wrap.querySelector('.w480-modal-hd');
      const nm = wrap.querySelector('.w480-rk100-nm');
      return {
        cap: !!cap, text: cap ? cap.textContent.trim() : '', inHd: !!(cap && hd && cap.parentNode === hd),
        beforeX: !!(cap && x && (cap.compareDocumentPosition(x) & Node.DOCUMENT_POSITION_FOLLOWING)),
        leftOfX: !!(cap && x && cap.getBoundingClientRect().right <= x.getBoundingClientRect().left + 1),
        lx: cap ? Math.round(cap.getBoundingClientRect().left) : -1, rx: x ? Math.round(x.getBoundingClientRect().left) : -1,
        first: nm ? nm.childNodes[0].textContent.trim() : '', rows: wrap.querySelectorAll('.w480-rk100-row').length,
      };
    }""")
    check(f"[{tag}] 랭킹100 모달 헤더 — ✕ 왼쪽에 '📷 캡처' 버튼(헤더 안 · 왼쪽 배치) · 100위 목록 로드",
          okl and rh and rh["cap"] and "📷" in rh["text"] and "캡처" in rh["text"] and rh["inHd"] and rh["beforeX"] and rh["leftOfX"] and rh["rows"] >= 20,
          rh)
    await tap(pg, ".w480-rk100-cap")
    okr = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth > 0; }", 8000)
    cir = await cap_info(pg) if okr else None
    check(f"[{tag}] 📷 랭킹100 캡처(급등) — 1080px 카드(상위 25종목) · 순위/종목명/현재가/등락률/거래대금 · 기준시각 · 공유문에 1위 종목 · 랭킹 모달 위에 뜸",
          bool(cir) and cir["vis"] and cir["inModal"] and cir["z"] == "260" and cir["px"] and cir["px"]["w"] == 1080 and 2000 < cir["px"]["h"] < 3400
          and cir["px"]["avg"] > 18 and cir["px"]["gold"] > 200 and cir["px"]["warm"] > 400
          and "TOP 25" in cir["text"] and "급등" in cir["text"] and (rh["first"] in cir["text"]) and "market-live-rank100-up" in cir["name"],
          cir and {"w": cir["px"]["w"], "h": cir["px"]["h"], "avg": cir["px"]["avg"], "gold": cir["px"]["gold"], "first": rh["first"], "name": cir["name"], "z": cir["z"], "inModal": cir["inModal"], "text": cir["text"][:160]})
    shot = os.path.join(OUT, f"v493b-{tag}-rank100-cap.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await save_card(pg, os.path.join(OUT, f"v493b-{tag}-rank100-card.png"))
    await close_cap(pg)
    # 거래대금 탭 캡처
    await tap(pg, '.w480-rk100-t [data-rt="value"]')
    oksw = await wait_until(pg, "() => document.querySelectorAll('.w480-rk100-row').length >= 20 && !!document.querySelector('.w480-rk100-row')", 15000)
    await pg.wait_for_timeout(700)
    await tap(pg, ".w480-rk100-cap")
    okr2 = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth > 0; }", 8000)
    cir2 = await cap_info(pg) if okr2 else None
    check(f"[{tag}] 📷 랭킹100 캡처(거래대금 탭) — 카드 제목 '거래대금 TOP 25' · 파일명 value · 랭킹 모달 위에 뜸",
          bool(cir2) and cir2["inModal"] and cir2["px"] and cir2["px"]["w"] == 1080 and "거래대금" in cir2["text"] and "TOP 25" in cir2["text"] and "rank100-value" in cir2["name"],
          cir2 and {"w": cir2["px"]["w"], "h": cir2["px"]["h"], "name": cir2["name"], "inModal": cir2["inModal"], "text": cir2["text"][:120]})
    await close_cap(pg)
    await pg.evaluate("() => { const x = document.querySelector('.w480-rk100-wrap .w480-modal-x'); if (x) x.click(); }")
    await pg.wait_for_timeout(300)

    # ── 7) 📷 청산맵 캡처 ──
    sep = "&" if "?" in base_url else "?"
    await pg.goto(base_url + sep + "nav=market&cat=coin&t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(800)
    oklq = await wait_until(pg, "() => { const h = document.querySelector('#w480LiqHost'); const p = document.querySelector('.w480-liq-price'); return !!(h && h.classList.contains('on') && p && p.textContent.trim().startsWith('$')); }", 25000)
    lst = await pg.evaluate("""() => {
      const h = document.querySelector('#w480LiqHost');
      const cap = document.querySelector('[data-liq-cap]');
      const cv = document.querySelector('.w480-liq-cv');
      return {
        on: !!(h && h.classList.contains('on')), cap: !!cap, capIcon: cap ? cap.textContent.trim() : '',
        price: (document.querySelector('.w480-liq-price') || {}).textContent || '',
        wins: document.querySelectorAll('.w480-liq-win').length,
        cvW: cv ? cv.width : 0, cvH: cv ? cv.height : 0,
        capAfterLive: !!(cap && cap.previousElementSibling && cap.previousElementSibling.classList.contains('w480-live')),
      };
    }""")
    check(f"[{tag}] 청산맵 — 코인 탭에 LIVE·📷·↻ 헤더 버튼 · BTC 가격·1h/4h/24h 카드·청산맵 캔버스 렌더",
          oklq and lst["on"] and lst["cap"] and lst["capIcon"] == "📷" and lst["price"].startswith("$") and lst["wins"] == 3 and lst["cvW"] > 200 and lst["capAfterLive"],
          lst)
    await pg.evaluate("() => { const h = document.querySelector('#w480LiqHost'); if (h) h.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(400)
    await tap(pg, "[data-liq-cap]")
    oklc = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth > 0; }", 8000)
    cil = await cap_info(pg) if oklc else None
    check(f"[{tag}] 📷 청산맵 캡처(BTC) — 1080px 다크&골드 카드 · 현재가·OKX 롱숏비율·OI·1h/4h/24h·실제 청산맵 이미지 · 공유문에 BTC 청산",
          bool(cil) and cil["px"] and cil["px"]["w"] == 1080 and 1200 < cil["px"]["h"] < 2600
          and cil["px"]["avg"] > 16 and cil["px"]["gold"] > 150 and cil["px"]["warm"] > 400
          and "청산" in cil["text"] and "BTC" in cil["text"] and "OKX 롱숏비율" in cil["text"] and "1시간" in cil["text"] and "24시간" in cil["text"]
          and "market-live-liq-btc" in cil["name"],
          cil and {"w": cil["px"]["w"], "h": cil["px"]["h"], "avg": cil["px"]["avg"], "gold": cil["px"]["gold"], "name": cil["name"], "text": cil["text"][:200]})
    shot = os.path.join(OUT, f"v493b-{tag}-liq-cap.png")
    await pg.screenshot(path=shot)
    print("SHOT=" + shot)
    await save_card(pg, os.path.join(OUT, f"v493b-{tag}-liq-card.png"))
    await close_cap(pg)
    # ETH 전환 → 캡처
    await tap(pg, '.w480-liq-seg [data-sym="ETH"]')
    await wait_until(pg, "() => (document.querySelector('.w480-liq-price') || {}).textContent.trim().startsWith('$')", 5000)
    await pg.wait_for_timeout(900)
    await tap(pg, "[data-liq-cap]")
    okle = await wait_until(pg, "() => { const m = document.querySelector('#capModal'); const i = document.querySelector('#capImg'); return m && !m.hidden && i && i.naturalWidth > 0; }", 8000)
    cile = await cap_info(pg) if okle else None
    check(f"[{tag}] 📷 청산맵 캡처(ETH 전환) — 선택 코인 ETH 반영 · 파일명 liq-eth",
          bool(cile) and cile["px"] and cile["px"]["w"] == 1080 and "ETH" in cile["text"] and "liq-eth" in cile["name"],
          cile and {"w": cile["px"]["w"], "name": cile["name"], "text": cile["text"][:120]})
    await close_cap(pg)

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
    rep = {"version": "v4.9.3b", "tag": "local" if args.local else "live", "pass": len(PASS), "fail": len(FAIL),
           "failed": FAIL, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v493b-{'local' if args.local else 'live'}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:14]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

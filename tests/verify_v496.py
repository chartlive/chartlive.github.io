#!/usr/bin/env python3
"""v4.9.6 검수 — ☸️ 법당·🌉 한강 Three.js 3D 전환 + 고퀄리티 Web Audio 효과음 + 👨/👩 캐릭터 선택

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v496.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v496.py            # 라이브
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

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8883

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:440]) if detail != "" else ""))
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
    def rd(n):
        with open(os.path.join(ROOT, n), encoding="utf-8") as f:
            return f.read()
    js, css, wk, sw, idx, app = rd("v480_widgets.js"), rd("v480_widgets.css"), rd("v480_widgets.js"), rd("sw.js"), rd("index.html"), rd("app.js")

    check("버전 v4.9.6 — v480_widgets.js · app.js · sw.js(ml-v4.9.6) · index.html ?v=4.9.6",
          "const VERSION = '4.9.6';" in js and "const VERSION = 'v4.9.6';" in app
          and "const VERSION = 'ml-v4.9.6';" in sw and "?v=4.9.5" not in idx and "?v=4.9.6" in idx)
    check("☸️ 3D 법당 — createTempleView(Three.js) + 한옥 기둥·마루·단청 들보·창호지 벽·방석 5·연등 6·향로 연기·금빛 불상(연화좌+후광+스포트라이트)",
          all(x in js for x in ("function createTempleView", "TP_CUSHIONS", "TP_LANTERNS", "hanjiTex", "lotus", "buddha", "haloRing",
                                "SpotLight", "SMOKE_N", "emissiveIntensity", "PointLight"))
          and "length === 5" not in js.split("TP_CUSHIONS")[1][:400] and js.count("id: 'c") >= 5)
    check("☸️ 법당 공용 리그 spBuildAntRig + NPC 4명 + 108배 3D 절 모션 + WebGL 불가 2D 폴백",
          all(x in js for x in ("spBuildAntRig", "보리수", "연꽃향", "목탁소리", "rig.body.rotation.x = bb * 1.05",
                                "function createTemple2DView", "drawTemple(g, { w: D.w", "view.burst(W.player.x, 1.4")))
    check("🌉 3D 한강 — 물결(정점 파도+텍스처 스크롤+반짝임)·달·별·다리 아치·난간·가로등·3D 전광판(CanvasTexture 수온)·벤치·라면 테이블",
          all(x in js for x in ("function createHangangView", "waterTex", "wGeo.attributes.position", "sparkCool", "sparkWarm",
                                "boardCanvas", "hgBillboard", "archG", "bench", "table", "moon")))
    check("🌉 한강 반전 — 3D 천사(날개+헤일로)·3D 동자승·안전매트·컵라면 · 거품/김 파티클 · WebGL 불가 2D 폴백",
          all(x in js for x in ("function spAngel3D", "function spMonk3D", "matBody", "rgSay", "hgNet", "steam", "function createHangang2DView", "drawHangang(g, { w: D.w")))
    check("조이스틱·WASD 자유 이동 — 법당·한강 컨트롤러 공통(키보드·포인터 조이스틱)",
          js.count("class=\"w480-pr-joy\"") >= 3 and js.count("KeyW: 'up'") >= 3 and js.count("addEventListener('pointerdown', joyDown)") >= 3)
    check("🎧 고퀄리티 Web Audio 엔진 — 컨볼버 리버브(Impulse Response) + 배음 + 필터 + 엔벨로프",
          all(x in js for x in ("createConvolver", "spFxOut", "spFxTone", "spFxNoise", "spFxBellTone", "exponentialRampToValueAtTime",
                                "BiquadFilter", "chMuted()", "store('churchMuted')")))
    check("🎧 4개 공간 모든 액션 효과음 — 예배당/법당/트레이딩룸/한강",
          all(x in js for x in ("chPlayOrgan", "chPlayBell", "spFxWorship", "spFxFanfare", "spFxSoftThud",
                                "spMoktakSound", "spLanternChime", "spTpBowSound", "spTpMeditate",
                                "spFxBuy", "spFxSell", "spFxRamen", "spFxCoffee", "spFxSleep", "spFxClink",
                                "spFxRail", "spFxDrip", "spFxUp")))
    check("👨/👩 캐릭터 선택 — 상단 바 토글 · localStorage charSex(기본 male) · 3D 공용 리그(머리·원피스) · 2D spAnt 여자 외형",
          all(x in js for x in ("data-sex=\"male\"", "data-sex=\"female\"", "spSex()", "spSetSex", "store('charSex",
                                "hairM", "hairF", "dress", "spApplySex", "spMeColor")) and ".w480-sp-sex" in css)
    check("NPC 남/여 섞어 배치", all(x in js for x in ("sex: 'female'", "sex: 'male'")) and js.count("sex: 'female'") >= 5)


# ══════════════════════════════════════════════════════════════════════
# B) 화면 (390×844)
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, expr, ms=10000):
    try:
        await pg.wait_for_function(expr, timeout=ms)
        return True
    except Exception:
        return False


CANVAS_STATS = """(sel) => {
  const c = document.querySelector(sel); if (!c) return null;
  const r = c.getBoundingClientRect();
  const t = document.createElement('canvas'); t.width = 180; t.height = 135;
  const x = t.getContext('2d'); x.drawImage(c, 0, 0, 180, 135);
  const d = x.getImageData(0, 0, 180, 135).data;
  let s = 0, nz = 0, bright = 0, warm = 0, cool = 0;
  for (let i = 0; i < d.length; i += 4) {
    const rr = d[i], gg = d[i+1], bb = d[i+2], l = (rr+gg+bb)/3;
    s += l; if (l > 18) nz++; if (l > 140) bright++;
    if (rr > 120 && rr > bb + 30) warm++;
    if (bb > 120 && bb > rr + 30) cool++;
  }
  return { w: Math.round(r.width), h: Math.round(r.height), avg: Math.round(s/(d.length/4)), nz, bright, warm, cool };
}"""


async def close_cap(pg):
    await pg.evaluate("() => { const b = document.querySelector('#capBack'); if (b) b.click(); const x = document.querySelector('#capModal .modal-x, #capModal [data-close]'); if (x) x.click(); }")
    await pg.wait_for_timeout(400)


async def cap_probe(pg, shot_path):
    await pg.locator('.w480-sp-bar .w480-pr-capbtn').click()
    ok = await wait_until(pg, "() => { const m = document.getElementById('capModal'); const i = document.querySelector('#capModal img'); return !!(m && !m.hidden && i && i.naturalWidth > 0); }", 9000)
    await pg.wait_for_timeout(300)
    await pg.screenshot(path=shot_path)
    info = await pg.evaluate("""() => {
      const i = document.querySelector('#capModal img'); const a = document.querySelector('#capModal a[download]');
      let nm = ''; try { nm = CAP.name || ''; } catch (_) {}
      if (!nm && a) nm = a.getAttribute('download') || '';
      const c = document.createElement('canvas'); c.width = 120; c.height = 120; const g = c.getContext('2d');
      let avg = 0, gold = 0, dark = 0, warm = 0, cool = 0;
      if (i) { g.drawImage(i, 0, 0, 120, 120); const d = g.getImageData(0, 0, 120, 120).data;
        for (let k = 0; k < d.length; k += 4) { const r = d[k], gg = d[k+1], b = d[k+2]; avg += (r+gg+b)/3; if (r > 120 && gg > 90 && b < 110) gold++; if (r < 14 && gg < 14 && b < 14) dark++; if (r > 110 && r > b + 30) warm++; if (b > 110 && b > r + 30) cool++; }
        avg = Math.round(avg/(d.length/4)); }
      return { w: i ? i.naturalWidth : 0, h: i ? i.naturalHeight : 0, avg, gold, dark, warm, cool, name: nm };
    }""")
    return ok, info


async def run_browser(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                    timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))

    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v=4.9.6&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))

    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => { try { localStorage.removeItem('ml.v480.charSex'); } catch (_) {} }")
    await pg.evaluate("() => setNav('extra')")
    okw = await wait_until(pg, "() => !!window.__ML_SPACES && !!document.querySelector('.w480-sp-sex')", 12000)
    check(f"[{tag}] 4대 성지 + 👨/👩 토글 — 기본값 남자", okw and await pg.evaluate("() => window.__ML_SPACES.sex()") == "male", await pg.evaluate("() => [...document.querySelectorAll('.w480-sp-sex button')].map(b => b.textContent.trim() + ':' + b.classList.contains('on'))"))

    # ── ⛪ 예배당 3D 그대로
    ok3d = await wait_until(pg, "() => !!(window.__ML_PRAYER3D && window.__ML_PRAYER3D.getState().ready && window.__ML_PRAYER3D.getState().mode === 'webgl')", 30000)
    check(f"[{tag}] ⛪ 예배당 3D 그대로(공용 리그) — mode webgl · NPC 5명", ok3d and len(await pg.evaluate("() => window.__ML_PRAYER3D.getState().npcs.map(n => n.nick)")) == 5)
    await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(1500)
    cs = await pg.evaluate(CANVAS_STATS, ".w480-sp-pane.on canvas")
    check(f"[{tag}] ⛪ 예배당 3D 렌더(밝기 {cs['avg'] if cs else '-'} · 밝은 픽셀 {cs['bright'] if cs else '-'})", cs and cs["avg"] > 16 and cs["bright"] > 40, cs)
    # 예배당 액션 — 찬양/할렐루야/아멘종/성령강림 효과음·모션
    for sel in ('[data-act="sing"]', '[data-act="praise"]', '[data-act="bell"]', '[data-act="holy"]'):
        await pg.locator(sel).click()
        await pg.wait_for_timeout(260)
    chs = await pg.evaluate("() => window.__ML_PRAYER3D.getState()")
    check(f"[{tag}] ⛪ 예배당 액션 — 찬양·할렐루야·아멘종·성령강림 동작(말씀 카드 유지)",
          chs["sing"] >= 0 and chs["bellAge"] >= 0 and chs["holyOn"] is True)

    # ── ☸️ 3D 법당
    await pg.evaluate("() => window.__ML_SPACES.switchTo('temple')")
    okt = await wait_until(pg, "() => !!(window.__ML_TEMPLE3D && window.__ML_TEMPLE3D.getState().ready && window.__ML_TEMPLE3D.getState().mode === 'webgl')", 30000)
    await pg.wait_for_timeout(1200)
    ts = await pg.evaluate(CANVAS_STATS, ".w480-sp-pane.on canvas")
    st0 = await pg.evaluate("() => window.__ML_TEMPLE3D.getState()")
    check(f"[{tag}] ☸️ 법당 Three.js 3D 렌더 — WebGL·따뜻한 픽셀 {ts['warm'] if ts else '-'} · 밝기 {ts['avg'] if ts else '-'} · NPC 4명",
          okt and ts and ts["avg"] > 18 and ts["warm"] > 500 and len(st0["npcs"]) == 4, ts)
    await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(500)
    await pg.screenshot(path=os.path.join(OUT, f"v496-{tag}-temple3d.png"))
    # 108배 모션 — 누른 직후 bowP 상승했다가 복귀 (헤드리스 소프트웨어 GL 은 프레임이 느려 폴링)
    await pg.locator('[data-tp="bow"]').click()
    rose = await wait_until(pg, "() => window.__ML_TEMPLE3D.getState().bowP > 0.25", 4000)
    bow1 = await pg.evaluate("() => window.__ML_TEMPLE3D.getState()")
    back = await wait_until(pg, "() => window.__ML_TEMPLE3D.getState().bowP < 0.12 && window.__ML_TEMPLE3D.getState().bowT < 0", 5000)
    bow2 = await pg.evaluate("() => window.__ML_TEMPLE3D.getState()")
    check(f"[{tag}] 🙏 108배 3D 절 모션 — 누른 뒤 상승(peak {bow1['bowP']}) → 복귀({bow2['bowP']}) · bows {bow2['bows']}",
          rose and back and bow2["bows"] == 1, {"b1": bow1["bowP"], "b2": bow2["bowP"]})
    await pg.locator('[data-tp="bow"]').click(); await pg.wait_for_timeout(180)
    await pg.locator('[data-tp="bow"]').click(); await pg.wait_for_timeout(200)
    await pg.locator('[data-tp="lantern"]').click(); await pg.wait_for_timeout(220)
    await pg.locator('[data-tp="moktak"]').click(); await pg.wait_for_timeout(220)
    await pg.locator('[data-tp="med"]').click(); await pg.wait_for_timeout(700)
    st1 = await pg.evaluate("() => window.__ML_TEMPLE3D.getState()")
    check(f"[{tag}] ☸️ 법당 액션 — 108배 3회({st1['bows']}) · 연등 {st1['lit']}/6 · 목탁(mokAge {st1['mokAge']}) · 좌선(방석 {st1['player']['seat']} sit {st1['player']['sit']}) · 말풍선",
          st1["bows"] == 3 and st1["lit"] == 1 and st1["med"] is True and st1["player"]["seat"] != "" and st1["player"]["sit"] > 0.5 and bool(st1["bub"]), st1["player"])
    await pg.wait_for_timeout(500)
    await pg.screenshot(path=os.path.join(OUT, f"v496-{tag}-temple3d-act.png"))
    cap_ok, cap_i = await cap_probe(pg, os.path.join(OUT, f"v496-{tag}-temple3d-cap.png"))
    check(f"[{tag}] ☸️ 법당 📷 캡처 — 1080px 다크&골드 카드({cap_i['w']}×{cap_i['h']} · 검은화면 아님 avg {cap_i['avg']} · gold {cap_i['gold']} · {cap_i['name']})",
          cap_ok and cap_i["w"] == 1080 and cap_i["avg"] > 16 and cap_i["gold"] > 100 and cap_i["dark"] < 3000 and "temple" in cap_i["name"], cap_i)
    await close_cap(pg)

    # ── 🖥️ 트레이딩룸 (2D 유지)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    okrows = await wait_until(pg, "() => { const t = window.__ML_SPACES.getState().trading; return t.rows.length === 6 && t.rows.filter(r => r.p > 0).length >= 5; }", 25000)
    await pg.wait_for_timeout(700)
    trs = await pg.evaluate(CANVAS_STATS, ".w480-sp-pane.on canvas")
    check(f"[{tag}] 🖥️ 트레이딩룸 2D 6모니터 유지 — 시세 6종 · 밝기 {trs['avg'] if trs else '-'} · 밝은 픽셀 {trs['bright'] if trs else '-'}",
          okrows and trs and trs["avg"] > 12 and trs["bright"] > 200, trs)
    await pg.locator('[data-tr="buy"]').click(); await pg.wait_for_timeout(300)
    await pg.locator('[data-tr="sell"]').click(); await pg.wait_for_timeout(300)
    await pg.locator('[data-tr="ramen"]').click(); await pg.wait_for_timeout(200)
    await pg.locator('[data-tr="coffee"]').click(); await pg.wait_for_timeout(200)
    await pg.locator('[data-tr="drink"]').click(); await pg.wait_for_timeout(250)
    await pg.locator('.w480-sp-pane.on [data-drink="soju"]').click(); await pg.wait_for_timeout(300)
    trd = await pg.evaluate("() => window.__ML_SPACES.getState().trading")
    await pg.locator('[data-tr="sleep"]').click(); await pg.wait_for_timeout(300)
    tr = await pg.evaluate("() => window.__ML_SPACES.getState().trading")
    check(f"[{tag}] 🖥️ 트레이딩룸 액션 효과음 — 풀매수·손절·라면·커피·한잔(소주 act {trd['act']})·잠자기(sleep {tr['sleep']})",
          trd["act"] == "drink" and tr["sleep"] is True)

    # ── 🌉 3D 한강
    await pg.evaluate("() => window.__ML_SPACES.switchTo('hangang')")
    okh = await wait_until(pg, "() => !!(window.__ML_HANGANG3D && window.__ML_HANGANG3D.getState().ready && window.__ML_HANGANG3D.getState().mode === 'webgl')", 30000)
    oktw = await wait_until(pg, "() => { const h = window.__ML_HANGANG3D.getState(); return h.temp > 0; }", 20000)
    await pg.wait_for_timeout(1200)
    hs = await pg.evaluate(CANVAS_STATS, ".w480-sp-pane.on canvas")
    hg = await pg.evaluate("() => window.__ML_HANGANG3D.getState()")
    check(f"[{tag}] 🌉 한강 Three.js 3D 렌더 — WebGL·수온 전광판 {hg['temp']}℃({hg['where']}) · 밝기 {hs['avg'] if hs else '-'} · 차가운 픽셀 {hs['cool'] if hs else '-'}",
          okh and oktw and hs and hs["avg"] > 15 and hs["cool"] > 400, hs)
    await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(500)
    await pg.screenshot(path=os.path.join(OUT, f"v496-{tag}-hangang3d.png"))
    await pg.locator('[data-hg="temp"]').click(); await pg.wait_for_timeout(400)
    tst = await pg.evaluate("() => window.__ML_HANGANG3D.getState()")
    check(f"[{tag}] 🌡️ 물 온도 확인 — 전광판 펄스(tempPulseT {tst['tempPulseT']}) · 말풍선",
          tst["tempPulseT"] > 0.3 and bool(tst["bub"]), tst["bub"])
    await pg.locator('[data-hg="ramen"]').click(); await pg.wait_for_timeout(600)
    rst = await pg.evaluate("() => window.__ML_HANGANG3D.getState()")
    check(f"[{tag}] 🍜 한강 라면 — 3D 컵라면+김(ramen {rst['ramen']}) · act {rst['act']} · 말풍선", rst["ramen"] is True and rst["act"] == "eat" and bool(rst["bub"]))
    await pg.screenshot(path=os.path.join(OUT, f"v496-{tag}-hangang3d-ramen.png"))
    await pg.locator('[data-hg="up"]').click(); await pg.wait_for_timeout(600)
    ust = await pg.evaluate("() => window.__ML_HANGANG3D.getState()")
    check(f"[{tag}] 💪 내일은 양전! — act {ust['act']} · 말풍선", ust["act"] == "cheer", ust["bub"])
    await pg.locator('[data-hg="drink"]').click(); await pg.wait_for_timeout(300)
    nopt = await pg.evaluate("() => document.querySelectorAll('.w480-sp-pane.on .w480-sp-pop:not([hidden]) [data-drink]').length")
    await pg.locator('.w480-sp-pane.on [data-drink="beer"]').click(); await pg.wait_for_timeout(400)
    dst = await pg.evaluate("() => window.__ML_HANGANG3D.getState()")
    check(f"[{tag}] 🍻 한잔하기 팝업 {nopt}종 → 맥주 선택(act {dst['act']} · drink {dst['drink']})", nopt == 6 and dst["act"] == "drink" and dst["drink"] == "beer")
    await pg.locator('[data-hg="stare"]').click(); await pg.wait_for_timeout(500)
    sst = await pg.evaluate("() => window.__ML_HANGANG3D.getState()")
    check(f"[{tag}] 😶 멍때리기 — act {sst['act']} · sit {sst['player']['sit']}", sst["act"] == "stare" and sst["player"]["sit"] > 0.3)
    # 난간 서보기 — 천사+동자승+안전매트
    await pg.locator('[data-hg="rail"]').click()
    await pg.wait_for_timeout(2800)
    rl = await pg.evaluate("() => window.__ML_HANGANG3D.getState()")
    await pg.screenshot(path=os.path.join(OUT, f"v496-{tag}-hangang3d-rail.png"))
    chip = await pg.evaluate("() => { const c = document.querySelector('.w480-pr-railchip'); return c ? { disp: c.style.display, txt: c.textContent } : null; }")
    bub = await pg.evaluate("() => { const x = [...document.querySelectorAll('.w480-sp-pane.on .w480-pr-bub.on')]; return x.length ? x[0].textContent : ''; }")
    check(f"[{tag}] 🌉 난간 서보기 — 3D 천사·동자승·안전매트·컵라면(rail {rl['rail']} · age {rl['railAge']}s) · 말풍선 '{bub[:24]}' · 칩",
          rl["rail"] is True and "상한가" in bub and chip and chip["disp"] != "none" and "안전매트" in chip["txt"], {"chip": chip})
    cap_ok2, cap_i2 = await cap_probe(pg, os.path.join(OUT, f"v496-{tag}-hangang3d-cap.png"))
    check(f"[{tag}] 🌉 한강 📷 캡처 — 1080px 다크&골드 카드({cap_i2['w']}×{cap_i2['h']} · avg {cap_i2['avg']} · gold {cap_i2['gold']} · cool {cap_i2['cool']} · {cap_i2['name']})",
          cap_ok2 and cap_i2["w"] == 1080 and cap_i2["avg"] > 16 and cap_i2["gold"] > 100 and cap_i2["cool"] > 100 and cap_i2["dark"] < 3000 and "hangang" in cap_i2["name"], cap_i2)
    await close_cap(pg)
    await pg.locator('[data-hg="rail"]').click(); await pg.wait_for_timeout(500)

    # ── ⛶ 전체화면
    fs0 = await pg.evaluate("() => { const w = document.querySelector('.w480-sp-world'); return { on: w.classList.contains('fs'), h: Math.round(w.getBoundingClientRect().height) }; }")
    await pg.locator('.w480-sp-bar .w480-pr-fsbtn').click()
    await pg.wait_for_timeout(700)
    fs1 = await pg.evaluate("() => { const w = document.querySelector('.w480-sp-world'); const st = w.querySelector('.w480-sp-pane.on .w480-pr-3d'); return { on: w.classList.contains('fs'), h: Math.round(w.getBoundingClientRect().height), stage: Math.round(st.getBoundingClientRect().height) }; }")
    await pg.screenshot(path=os.path.join(OUT, f"v496-{tag}-hangang3d-fs.png"))
    await pg.locator('.w480-sp-bar .w480-pr-fsbtn').click()
    await pg.wait_for_timeout(500)
    check(f"[{tag}] ⛶ 전체화면 토글 — {fs0['h']}px → {fs1['h']}px(무대 {fs1['stage']}px)", (not fs0["on"]) and fs1["on"] and fs1["h"] > 700 and fs1["stage"] > 300)

    # ── 👩 여자 캐릭터 전환
    await pg.locator('.w480-sp-sex [data-sex="female"]').click()
    await pg.wait_for_timeout(700)
    sx = await pg.evaluate("() => ({ sex: window.__ML_SPACES.sex(), ls: (() => { try { return JSON.parse(localStorage.getItem('ml.v480.charSex')); } catch (_) { return null; } })(), btn: [...document.querySelectorAll('.w480-sp-sex button')].map(b => b.classList.contains('on')), hg: window.__ML_HANGANG3D.getState().sex, tp: window.__ML_TEMPLE3D.getState().sex })")
    check(f"[{tag}] 👩 여자 선택 — localStorage '{sx['ls']}' · 토글 상태 {sx['btn']} · 법당/한강 리그 반영({sx['tp']}/{sx['hg']})",
          sx["sex"] == "female" and sx["ls"] == "female" and sx["btn"] == [False, True] and sx["tp"] == "female" and sx["hg"] == "female", sx)
    await pg.evaluate("() => document.querySelector('.w480-sp-world').scrollIntoView({block:'start'})")
    await pg.wait_for_timeout(500)
    await pg.screenshot(path=os.path.join(OUT, f"v496-{tag}-hangang3d-female.png"))
    await pg.evaluate("() => window.__ML_SPACES.switchTo('temple')")
    await pg.wait_for_timeout(900)
    await pg.screenshot(path=os.path.join(OUT, f"v496-{tag}-temple3d-female.png"))
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.wait_for_timeout(900)
    await pg.screenshot(path=os.path.join(OUT, f"v496-{tag}-trading-female.png"))
    await pg.evaluate("() => window.__ML_SPACES.switchTo('church')")
    await pg.wait_for_timeout(900)
    await pg.screenshot(path=os.path.join(OUT, f"v496-{tag}-church-female.png"))
    # 새로고침 후에도 여자 유지
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof setNav === 'function'", timeout=30000)
    await pg.evaluate("() => setNav('extra')")
    await wait_until(pg, "() => !!window.__ML_SPACES", 12000)
    await pg.wait_for_timeout(600)
    sx2 = await pg.evaluate("() => window.__ML_SPACES.sex()")
    check(f"[{tag}] 👩 여자 선택 새로고침 후 유지('{sx2}')", sx2 == "female")
    await pg.locator('.w480-sp-sex [data-sex="male"]').click()
    await pg.wait_for_timeout(500)
    check(f"[{tag}] 👨 남자로 되돌리기", await pg.evaluate("() => window.__ML_SPACES.sex()") == "male")

    # ── 🔊/🔇 음소거 토글 후에도 오류 0
    await pg.locator('.w480-sp-bar .w480-pr-mutebtn').click()
    await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('temple')")
    await pg.wait_for_timeout(400)
    await pg.locator('[data-tp="moktak"]').click()
    await pg.wait_for_timeout(200)
    muted = await pg.evaluate("() => window.__ML_SPACES.getState().church.muted")
    await pg.locator('.w480-sp-bar .w480-pr-mutebtn').click()
    await pg.wait_for_timeout(200)
    check(f"[{tag}] 🔊/🔇 음소거 토글 — 음소거 중 액션도 오류 0(muted {muted})", muted is True)

    noise = ("CORS", "ERR_", "WebSocket", "429", "upbit", "api.upbit.com", "net::")
    check(f"[{tag}] 콘솔 오류 없음(pageerror {len(perr)} · console {len([e for e in errs if not any(n in e for n in noise)])})",
          not perr and not [e for e in errs if not any(n in e for n in noise)], {"perr": perr[:2], "errs": errs[:2]})
    await ctx.close()


async def run_fallback(browser, base_url, tag):
    """Three.js CDN 차단 → 법당·한강 2D 폴백 유지 확인."""
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    await pg.route("**/three*.js*", lambda r: r.abort())
    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v=4.9.6&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof setNav === 'function'", timeout=30000)
    await pg.evaluate("() => setNav('extra')")
    await wait_until(pg, "() => !!window.__ML_SPACES", 12000)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('temple')")
    okt = await wait_until(pg, "() => !!(window.__ML_TEMPLE3D && window.__ML_TEMPLE3D.getState().ready && window.__ML_TEMPLE3D.getState().mode === '2d')", 20000)
    await pg.wait_for_timeout(700)
    ts = await pg.evaluate(CANVAS_STATS, ".w480-sp-pane.on canvas")
    await pg.evaluate("() => window.__ML_SPACES.switchTo('hangang')")
    okh = await wait_until(pg, "() => !!(window.__ML_HANGANG3D && window.__ML_HANGANG3D.getState().ready && window.__ML_HANGANG3D.getState().mode === '2d')", 20000)
    await pg.wait_for_timeout(900)
    hs = await pg.evaluate(CANVAS_STATS, ".w480-sp-pane.on canvas")
    check(f"[{tag}] Three.js 불가 → 법당·한강 2D 폴백 유지(법당 밝기 {ts['avg'] if ts else '-'} · 한강 차가운 픽셀 {hs['cool'] if hs else '-'})",
          okt and okh and ts and ts["avg"] > 15 and hs and hs["avg"] > 15, {"t": ts, "h": hs})
    noise = ("Failed to load resource", "ERR_", "net::", "jsdelivr", "three")
    check(f"[{tag}] 폴백 콘솔 pageerror 없음({len(perr)})", not perr, perr[:2])
    await ctx.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    ap.add_argument("--skip-fallback", action="store_true")
    args = ap.parse_args()
    httpd = None
    try:
        if not args.skip_static:
            static_checks()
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
                    if not args.skip_fallback:
                        await run_fallback(b, base, tag)
                    await b.close()
            asyncio.run(run())
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.6", "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    with open(os.path.join(OUT, "v496-report.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    main()

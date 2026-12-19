#!/usr/bin/env python3
"""v4.10.6 검수 — ① 🐾 미니 펫 4종(황소·곰·시바견·미니 로봇 · 코디 패널 선택 · 5대 3D 공간 추종 · 장 상승/하락 반응)
② 📣 NPC 떼창 리액션(가즈아·살려줘·라면각·아멘 · 0.1~0.6초 시차 · 점프/웅크림/합장/폭죽 · ±2% 급등락 자동 반응)
③ ✨ 황금 별 오라(1~2 금색 링 · 3~4 반짝이 링 · 5 전설 황금 오라+별 파티클) + 🔥 출석 불꽃(ml.v480.streak · 🔥 N일)
④ ★ NPC 이름표 위 고정 시드 랜덤 별 0~5개  ⑤ 🚪 미니게임 5종 그만하기 버튼(목탁 리듬 포함 · 별/점수 오지급 0)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4106.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4106.py            # 라이브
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

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8961

PASS, FAIL = [], []
T0 = time.time()

GAJA_POOL = ["가즈아! 🚀", "가즈아!!", "떡상 가즈아!", "100배 가즈아!", "와아 가즈아!", "가즈아! 가즈아!"]
HELP_POOL = ["나도 물렸다…", "같이 버티자", "살려줘 ㅠㅠ", "내 계좌 살려줘", "으악 물렸어", "손절할까…"]
RAMEN_POOL = ["라면각 🍜", "물 올려", "김치도 챙겨", "계란 하나 넣자", "라면 먹자", "사리 추가!"]
AMEN_POOL = ["아멘! 🙏", "성불하자", "아멘 🙏", "천국 가즈아", "주님 아멘", "부처님 아멘"]


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:540]) if detail != "" else ""))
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


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def static_checks():
    idx = read("index.html")
    sw = read("sw.js")
    app = read("app.js")
    wid = read("v480_widgets.js")
    wcss = read("v480_widgets.css")
    rd = read("README.md")

    # ── 버전·공지 ──
    check("버전 index.html ?v=4.10.6 (4.10.5 쿼리 잔존 0)", "?v=4.10.6" in idx and "?v=4.10.5" not in idx)
    check("버전 sw.js ml-v4.10.6 + 캐시 주석 v4.10.6", "const VERSION = 'ml-v4.10.6';" in sw and "* v4.10.6:" in sw)
    check("버전 app.js v4.10.6", "const VERSION = 'v4.10.6';" in app)
    check("버전 v480_widgets.js 4.10.6", "const VERSION = '4.10.6';" in wid)
    check("공지 최신 4.10.6 타임라인", "const NOTICE_LATEST = '4.10.6';" in wid and "ver: 'v4.10.6'" in wid)
    check("README v4.10.6 섹션 + 스크린샷 3장 링크",
          "## v4.10.6 " in rd and "v4106-live-pet-aura.png" in rd and "v4106-live-npc-crowd.png" in rd and "v4106-live-rhythm-quit.png" in rd)

    # ── ① 🐾 미니 펫 ──
    check("펫 4종 정의 PET_KINDS ['none','bull','bear','shiba','robot']",
          "const PET_KINDS = ['none', 'bull', 'bear', 'shiba', 'robot'];" in wid)
    check("avatarStyle.pet 저장 — avLoadStyle pet: petNorm · avSetStyle patch.pet",
          "acc: avInt(s.acc, 0, AV_ACCS.length - 1), pet: petNorm(s.pet) };" in wid and
          "if (patch && patch.pet !== undefined) s.pet = petNorm(patch.pet);" in wid)
    check("코디 패널 펫 선택 row (data-avpet · PET_EMOJI · PET_LABEL_KEY)",
          "data-avpet=\"' + k + '\"" in wid and "avPet" in wid and "PET_LABEL_KEY" in wid and "w480-av-petrow" in wid)
    check("Three.js 저폴리 펫 빌더 spBuildPet — 황소·곰·시바견·로봇 4종",
          "function spBuildPet(THREE, scene)" in wid and "kinds.bull" in wid and "kinds.bear" in wid and "kinds.shiba" in wid and "kinds.robot" in wid and "flatShading: true" in wid)
    check("펫 추종·장 반응 spUpdatePet (뒤·옆 목표 · mood up hop / down crouch)",
          "function spUpdatePet(pet, dt, t, px, pz, pdir, mood, opt)" in wid and "Math.abs(Math.sin(t * 8.4 + ph))" in wid and "const crouchS = dn ? 0.74" in wid and "const sn = Math.sin(pdir || 0)" in wid)
    check("5대 3D 뷰 모두 펫 생성 + 매 프레임 추종 (spBuildPet ×5 · spUpdatePet ×5)",
          wid.count("spBuildPet(THREE, scene)") - wid.count("function spBuildPet(THREE, scene)") == 5 and wid.count("spUpdatePet(pet, ") - wid.count("function spUpdatePet(pet, dt") == 5,
          (wid.count("spBuildPet(THREE, scene)") - 1, wid.count("spUpdatePet(pet, ") - 1))
    check("장 기분 SP_MOOD · computeWx 에서 spMoodSet(WX.pct, WX.src)",
          "var SP_MOOD = { dir: 0, pct: null, src: '' };" in wid and "spMoodSet(WX.pct, WX.src);" in wid)

    # ── ② 📣 NPC 떼창 ──
    check("떼창 문구 4종 — 가즈아·살려줘·라면각·아멘 (브리프 예시 포함)",
          all(w in wid for w in ["'가즈아! 🚀'", "'나도 물렸다…'", "'같이 버티자'", "'물 올려'", "'김치도 챙겨'", "'아멘! 🙏'", "'성불하자'"]))
    check("떼창 시차 0.1~0.6초 (chorusDelay = 0.1 + i/(n-1)*0.5)",
          "function chorusDelay(i, n) { const nn = Math.max(1, n); return 0.1 + (Math.min(i, nn - 1) / Math.max(1, nn - 1)) * 0.5; }" in wid)
    check("떼창 실행 chorusRun — NPC 전원 n.ch 예약 + 가즈아 폭죽 (view.fireworks)",
          "function chorusRun(W, kind, view)" in wid and "npc.ch = { kind: kind, at: W.time + d, until: W.time + d + dur, started: false, line: lines[(off + i) % lines.length] };" in wid and
          "if (kind === 'gaja' && view && view.fireworks)" in wid)
    check("떼창 모션 채널 jump·crouch·amen (chorusStepNpc · chorusPoseRig · view.poseRig 연동)",
          "function chorusStepNpc(n, now, dt)" in wid and "function chorusPoseRig(rig, c, t, ph)" in wid and wid.count("chorusPoseRig(rig, c, t, ph);") == 3)
    check("4개 공간 stepNpc/stepMarsNpcs에 chorusStepNpc 연결 (가즈아·살려줘·라면각·아멘)",
          wid.count("if (chorusStepNpc(n,") == 4, wid.count("if (chorusStepNpc(n,"))
    check("1초 리액션 클릭 → sendSpeech + triggerChorus(SAY_CHORUS[k]) · 직접 입력도 chorusFromText",
          "const SAY_CHORUS = { sayGaja: 'gaja', sayHelp: 'help', sayRamen: 'ramen', sayAmen: 'amen' };" in wid and
          "triggerChorus(SAY_CHORUS[k] || 'gaja');" in wid and "function chorusFromText(txt)" in wid)
    check("큰 급등락(±2%) 연출 전환 시 자동 떼창 (computeWx festival→gaja · rain→help)",
          "if (wxChorusArmed && eff !== prevEff && (eff === 'festival' || eff === 'rain')) { try { triggerChorus(eff === 'festival' ? 'gaja' : 'help'); } catch (_) {} }" in wid)
    check("각 공간 api.chorus(kind) + getState.chorus (chorusInfo)",
          wid.count("chorus(kind) { return chorusRun(") >= 4 and wid.count("chorus: chorusInfo(") >= 4)

    # ── ③ ✨ 별 오라 + 🔥 출석 불꽃 ──
    check("오라 레벨 auraLevelOf — 0 / 1~2(1) / 3~4(2) / 5(3)",
          "function auraLevelOf(n) { return n >= 5 ? 3 : n >= 3 ? 2 : n >= 1 ? 1 : 0; }" in wid)
    check("오라 빌더 spBuildAura — 금색 링 · 회전 반짝이 8 · 떠오르는 별 파티클 12 · 전설 황금 오라",
          "function spBuildAura(THREE, scene)" in wid and "for (let i = 0; i < 8; i++)" in wid and "for (let i = 0; i < 12; i++)" in wid and "auraLevelOf(count)" in wid)
    check("5대 3D 뷰 모두 오라 생성 + 갱신 (spBuildAura ×5 · aura.update ×5)",
          wid.count("spBuildAura(THREE, scene)") - wid.count("function spBuildAura(THREE, scene)") == 5 and wid.count("aura.update(") == 5,
          (wid.count("spBuildAura(THREE, scene)") - 1, wid.count("aura.update(")))
    check("ml-clear → 별 캐시 무효화 + 모든 공간 refreshAura (paintStars)",
          "try { SP_STARS_CACHE = null; } catch (_) {}" in wid and "acts[k].refreshAura()" in wid)
    check("출석 불꽃 streakLoad — ml.v480.streak · 어제면 +1 · 오늘 재방문 유지 · 아니면 1",
          "function streakLoad()" in wid and "const today = kstYmd(), yest = kstYmd(Date.now() - 86400e3);" in wid and
          "else if (last === yest) { n = Math.max(1, n) + 1; }" in wid)
    check("헤더 출석 배지 .w480-streak · streakDay '🔥 {n}일' · streakLoad() 호출",
          '<span class="w480-streak"></span>' in wid and "streakDay: ['🔥 {n}일', '🔥 {n}d', '🔥 {n}天', '🔥 {n}日']," in wid and "const STREAK = streakLoad();" in wid)

    # ── ④ ★ NPC 랜덤 별 ──
    check("NPC 별 고정 시드 npcStarCount (salt 18 · %6 → 0~5)",
          "function npcStarCount(seed)" in wid and "Math.imul((seed | 0) + 18, 2654435761)" in wid and "return x % 6;" in wid)
    check("NPC 별 HTML npcStarsHtml · 4개 공간 NPC 태그에 별 삽입 (i+1 · i+19 · i+34 · i+23)",
          "function npcStarsHtml(k)" in wid and "npcStarCount(i + 1)" in wid and "npcStarCount(i + 19)" in wid and "npcStarCount(i + 34)" in wid and "npcStarCount(i + 23)" in wid)
    check("NPC 별 CSS .w480-npc-stars (.w480-pr-stars 위 재사용) · 이름표 상단 중앙",
          ".w480-npc-stars{" in wcss and ".w480-pr-stars{ position:absolute; left:50%; bottom:calc(100% + 2px);" in wcss)

    # ── ⑤ 🚪 그만하기 ──
    check("i18n gameQuit 4개국어 (ko '그만하기')", "gameQuit: ['그만하기', 'Quit', '退出', 'やめる']," in wid)
    check("5종 미니게임 패널 그만하기 버튼 존재 (말씀·목탁·급등급락·라면·로켓)",
          all(c in wid for c in ['w480-vbox-quit', 'w480-rhythm-quit', 'w480-guess-quit', 'w480-ramen-quit', 'w480-rocket-quit']))
    check("즉시 종료 핸들러 rhQuit·gsQuit·ramQuit·rkQuit — 점수/콤보 0 리셋, clearSet 호출 없음",
          "function rhQuit()" in wid and "function gsQuit()" in wid and "function ramQuit()" in wid and "function rkQuit()" in wid and
          "RHY.score = 0; RHY.combo = 0; RHY.hits = 0; RHY.misses = 0; RHY.spawnT = 0; RHY.tEnd = 0;" in wid)
    check("목탁 리듬 그만하기는 하단 줄(.w480-rhythm-foot) 고정 · 급등급락 차트 78px 축소(스테이지 안에 맞춤)",
          "w480-rhythm-foot .w480-rhythm-quit{" in wcss and ".w480-guess-cv{ display:block; width:100%; height:78px;" in wcss and 'height="78"' in wid)
    check("CSS .w480-game-quit 선명한 빨강 버튼 · .w480-streak 배지 · .w480-vbox-quit",
          ".w480-game-quit{" in wcss and ".w480-streak{" in wcss and ".w480-vbox-quit{" in wcss)


async def wait_until(pg, expr, timeout=12000, step=200, arg=None):
    t0 = time.time()
    while (time.time() - t0) * 1000 < timeout:
        try:
            ok = await (pg.evaluate(expr, arg) if arg is not None else pg.evaluate(expr))
            if ok:
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def shot(pg, name):
    p = os.path.join(OUT, name)
    last = None
    for i in range(3):
        try:
            await pg.screenshot(path=p, full_page=False, timeout=45000)
            return p
        except Exception as e:
            last = e
            await pg.wait_for_timeout(500 + 400 * i)
    raise last


async def center(pg, wait=600):
    await pg.evaluate("() => { const e = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); if (e) e.scrollIntoView({block: 'center'}); }")
    await pg.wait_for_timeout(wait)


GEOM_JS = """(sel) => { const st = document.querySelector('.w480-sp-pane.on .w480-pr-3d'); const p = document.querySelector(sel); const q = document.querySelector('.w480-sp-pane.on .w480-game-quit, .w480-sp-pane.on .w480-vbox-quit');
  if (!st || !p || !q) return { missing: true, st: !!st, p: !!p, q: !!q };
  const sr = st.getBoundingClientRect(), pr = p.getBoundingClientRect(), qr = q.getBoundingClientRect();
  const cx = qr.left + qr.width / 2, cy = qr.top + qr.height / 2;
  const hit = document.elementFromPoint(cx, cy);
  return { txt: q.textContent.trim(), qh: Math.round(qr.height), qw: Math.round(qr.width),
    inStage: qr.top >= sr.top - 1 && qr.bottom <= sr.bottom + 1, hitSelf: !!(hit && (hit === q || q.contains(hit))),
    stage: [Math.round(sr.top), Math.round(sr.bottom)], panel: [Math.round(pr.top), Math.round(pr.bottom)] }; }"""


async def run_browser(browser, base, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA)
    pg = await ctx.new_page()
    page_errs, con_errs, bad_res = [], [], []
    pg.on("pageerror", lambda e: page_errs.append(str(e)))
    pg.on("console", lambda m: con_errs.append(m.text) if m.type == "error" else None)
    pg.on("response", lambda r: bad_res.append((r.status, r.url)) if r.status >= 400 else None)

    async def load_extra():
        await pg.goto(base + "?lang=ko&t=" + str(int(time.time())), wait_until="domcontentloaded")
        await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
        await pg.evaluate("() => setNav('extra')")
        await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=25000)
        await pg.wait_for_function("() => window.__ML_PRAYER3D && window.__ML_PRAYER3D.getState().ready === true", timeout=25000)
        await center(pg, 500)

    # ═══ 🔥 출석 불꽃 — 첫 방문 1일 → 어제 4일이면 오늘 5일 → 같은 날 재방문 유지 ═══
    await load_extra()
    check("페이지 로드 · VERSION v4.10.6", await pg.evaluate("() => VERSION") == "v4.10.6", await pg.evaluate("() => VERSION"))
    s1 = await pg.evaluate("""() => ({ st: window.__ML_SPACES.getState().streak, dom: (document.querySelector('.w480-streak') || {}).textContent,
        ls: JSON.parse(localStorage.getItem('ml.v480.streak') || 'null'), today: new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10) })""")
    check("첫 방문 출석 🔥 1일 — 헤더 배지·ml.v480.streak {last:오늘(KST), n:1}",
          s1["st"]["n"] == 1 and s1["st"]["label"] == "🔥 1일" and s1["dom"] == "🔥 1일" and s1["ls"]["n"] == 1 and s1["ls"]["last"] == s1["today"], s1)
    await pg.evaluate("""() => { const d = new Date(Date.now() + 9 * 3600e3 - 86400e3).toISOString().slice(0, 10); localStorage.setItem('ml.v480.streak', JSON.stringify({ last: d, n: 4 })); }""")
    await load_extra()
    s2 = await pg.evaluate("""() => ({ st: window.__ML_SPACES.getState().streak, dom: (document.querySelector('.w480-streak') || {}).textContent,
        ls: JSON.parse(localStorage.getItem('ml.v480.streak') || 'null'), today: new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10) })""")
    check("어제 4일 → 오늘 재방문 시 🔥 5일 (연속 출석 +1 · 배지·저장값 갱신)",
          s2["st"]["n"] == 5 and s2["st"]["label"] == "🔥 5일" and s2["dom"] == "🔥 5일" and s2["ls"]["n"] == 5 and s2["ls"]["last"] == s2["today"], s2)
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.evaluate("() => setNav('extra')")
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=25000)
    await pg.wait_for_function("() => window.__ML_PRAYER3D && window.__ML_PRAYER3D.getState().ready === true", timeout=25000)
    await center(pg, 500)
    s3 = await pg.evaluate("() => window.__ML_SPACES.getState().streak")
    check("같은 날 재방문은 증가 없음 — 🔥 5일 유지 (하루 1회)", s3["n"] == 5, s3)

    # ═══ ① 🐾 코디 패널 펫 선택 → 3D 펫 생성·따라다니기 ═══
    await pg.click('.w480-codybtn')
    await pg.wait_for_timeout(350)
    av = await pg.evaluate("""() => ({ hidden: document.querySelector('.w480-av-panel').hidden,
        btns: [...document.querySelectorAll('[data-avpet]')].map(b => [b.getAttribute('data-avpet'), b.textContent.replace(/\\s+/g, ' ').trim(), b.classList.contains('on')]),
        lbl: [...document.querySelectorAll('.w480-av-petrow .w480-av-lbl')].map(e => e.textContent), sw: document.documentElement.scrollWidth, iw: innerWidth })""")
    vals = [b[0] for b in av["btns"]]
    labels = [b[1] for b in av["btns"]]
    check("코디 패널 안 펫 선택 섹션 — 없음/황소/곰/시바견/로봇 5버튼",
          (not av["hidden"]) and vals == ["none", "bull", "bear", "shiba", "robot"] and av["lbl"] == ["펫"] and av["btns"][0][2] is True and
          all(w in " ".join(labels) for w in ["없음", "황소", "곰", "시바견", "로봇"]), (vals, labels))
    check("코디 패널 펫 줄 추가 후에도 390px 가로 넘침 0", av["sw"] <= av["iw"] + 1, (av["sw"], av["iw"]))
    await pg.click('[data-avpet="bull"]')
    await pg.wait_for_timeout(300)
    av2 = await pg.evaluate("""() => ({ ls: JSON.parse(localStorage.getItem('ml.v480.avatarStyle') || '{}'), style: window.__ML_SPACES.style,
        onBtn: [...document.querySelectorAll('[data-avpet].on')].map(b => b.getAttribute('data-avpet')) })""")
    check("🐂 황소 선택 → ml.v480.avatarStyle.pet = 'bull' 저장 · 버튼 on",
          av2["ls"].get("pet") == "bull" and av2["style"].get("pet") == "bull" and av2["onBtn"] == ["bull"], av2)
    await pg.click('.w480-av-close')
    await center(pg, 500)
    ok_pet = await wait_until(pg, "() => { const p = window.__ML_PRAYER3D.getState().pet; return p && p.kind === 'bull' && p.visible && p.behind > 0.5 && p.behind < 1.8; }", 12000)
    pet0 = await pg.evaluate("() => ({ pet: window.__ML_PRAYER3D.getState().pet, p: window.__ML_PRAYER3D.getState().player })")
    check("⛪ 예배당 3D — 황소 펫 생성 · 아바타 뒤(0.5~1.8m)에서 대기", ok_pet, pet0)
    # 걷기 → 펫이 따라온다
    d0 = await pg.evaluate("() => { const s = window.__ML_PRAYER3D.getState(); return { pz: s.player.z, ptz: s.pet.z, px: s.player.x, ptx: s.pet.x }; }")
    await pg.keyboard.down('ArrowUp')
    await pg.wait_for_timeout(2200)
    await pg.keyboard.up('ArrowUp')
    await pg.wait_for_timeout(800)
    d1 = await pg.evaluate("() => { const s = window.__ML_PRAYER3D.getState(); return { pz: s.player.z, ptz: s.pet.z, px: s.player.x, ptx: s.pet.x, pet: s.pet }; }")
    check("걷기(↑) — 아바타가 앞으로 이동하면 펫도 뒤따라 이동 (장애물·이동 방해 0)",
          (d0["pz"] - d1["pz"]) > 0.6 and (d0["ptz"] - d1["ptz"]) > 0.6 and 0.4 < d1["pet"]["behind"] < 2.2,
          {"before": d0, "after": {"pz": d1["pz"], "ptz": d1["ptz"], "pet": d1["pet"]}})
    # 다른 펫 종류도 즉시 교체되는지 (로봇 → 곰 → 시바견 → 황소)
    kinds_ok = []
    for k in ["robot", "bear", "shiba", "bull"]:
        await pg.click('.w480-codybtn'); await pg.wait_for_timeout(200)
        await pg.click('[data-avpet="%s"]' % k); await pg.wait_for_timeout(200)
        await pg.click('.w480-av-close'); await pg.wait_for_timeout(250)
        okk = await wait_until(pg, "(k) => { const p = window.__ML_PRAYER3D.getState().pet; return p && p.kind === k && p.visible; }", 6000, 150, k)
        kinds_ok.append((k, okk))
    check("펫 종류 즉시 교체 — 🤖 로봇 · 🐻 곰 · 🐕 시바견 · 🐂 황소 모두 3D 표시",
          all(x[1] for x in kinds_ok), kinds_ok)

    # ═══ ② 📣 NPC 떼창 — 🚀 가즈아! ═══
    await center(pg, 400)
    await pg.click('.w480-sp-pane.on .w480-sayquick [data-sayq="sayGaja"]')
    ch0 = await pg.evaluate("() => window.__ML_PRAYER3D.getState().chorus")
    delays = ch0.get("delays", [])
    check("🚀 가즈아! 리액션 → 떼창 시작 — NPC 5명 0.1~0.6초 시차 예약",
          ch0.get("kind") == "gaja" and len(delays) == 5 and all(0.1 <= d <= 0.6 for d in delays) and delays == sorted(delays) and delays[-1] > delays[0], ch0)
    ok_ch = await wait_until(pg, "() => { const s = window.__ML_PRAYER3D.getState(); return s.npcs.every(n => n.jump > 0.8) && s.npcs.every(n => n.bubbleOn && n.bubble); }", 14000)
    ch1 = await pg.evaluate("""() => { const s = window.__ML_PRAYER3D.getState(); return { npcs: s.npcs.map(n => ({ nick: n.nick, jump: n.jump, bubble: n.bubble, on: n.bubbleOn, chorus: n.chorus })),
        dom: [...document.querySelectorAll('.w480-sp-pane.on .w480-pr-bub.on')].map(e => e.textContent) }; }""")
    npc_b = [n["bubble"] for n in ch1["npcs"]]
    check("가즈아 떼창 — NPC 전원 점프(jump=1) + 환호 말풍선 + 말풍선 DOM(.on) 5개 이상",
          ok_ch and len(ch1["dom"]) >= 5 and all(any(b in d for d in ch1["dom"]) for b in npc_b) and all(any(x == b for x in GAJA_POOL) for b in npc_b),
          {"ok": ok_ch, "bubbles": npc_b, "dom": ch1["dom"][:7]})
    await shot(pg, f"v4106-{tag}-npc-crowd.png")
    check("📸 스크린샷 저장 — v4106-%s-npc-crowd.png" % tag, os.path.exists(os.path.join(OUT, f"v4106-{tag}-npc-crowd.png")))
    ok_end = await wait_until(pg, "() => { const s = window.__ML_PRAYER3D.getState(); return !s.chorus.active && document.querySelectorAll('.w480-sp-pane.on .w480-pr-bub.on').length === 0; }", 26000, 300)
    check("떼창 종료 후 NPC 평소 행동 복귀 · 말풍선 정리", ok_end, await pg.evaluate("() => window.__ML_PRAYER3D.getState().chorus"))

    # ═══ ⑤ 🚪 그만하기 — 📜 말씀 함 (예배당) ═══
    await pg.evaluate("() => window.__ML_PRAYER3D.verseNow()")
    ok_vb = await wait_until(pg, "() => { const v = window.__ML_PRAYER3D.getState().vbox; const c = document.querySelector('.w480-sp-pane.on .w480-vbox-card'); return v.card === true && c && !c.hidden; }", 10000)
    await center(pg, 350)
    gvb = await pg.evaluate(GEOM_JS, '.w480-sp-pane.on .w480-vbox-card')
    check("📜 말씀 함 카드 — 선명한 `그만하기` 버튼(스테이지 안·클릭 가능)",
          ok_vb and gvb.get("txt") == "그만하기" and gvb.get("inStage") and gvb.get("hitSelf"), gvb)
    await pg.click('.w480-sp-pane.on .w480-vbox-quit', timeout=8000)
    await pg.wait_for_timeout(300)
    vbq = await pg.evaluate("() => ({ card: document.querySelector('.w480-sp-pane.on .w480-vbox-card').hidden, v: window.__ML_PRAYER3D.getState().vbox })")
    check("📜 말씀 함 그만하기 → 카드 즉시 닫힘", vbq["card"] and vbq["v"]["card"] is False and vbq["v"]["goal"] == 0, vbq)
    # 제단 앞(말씀 함 자리)에서 중앙 통로로 돌아와 — 뒤에 찍을 펫·오라 스크린샷이 NPC 이름표에 가리지 않게
    await center(pg, 300)
    await pg.keyboard.down('ArrowRight')
    await wait_until(pg, "() => window.__ML_PRAYER3D.getState().player.x > -0.3", 9000, 200)
    await pg.keyboard.up('ArrowRight')
    await pg.keyboard.down('ArrowDown')
    await wait_until(pg, "() => window.__ML_PRAYER3D.getState().player.z > 0.1", 14000, 200)
    await pg.keyboard.up('ArrowDown'); await pg.wait_for_timeout(500)

    # ═══ ☸️ 법당 — NPC 별 · 🥁 목탁 리듬 그만하기 · 아멘 떼창 ═══
    await pg.click('.w480-sp-tabs [data-space="temple"]')
    await pg.wait_for_function("() => window.__ML_TEMPLE3D && window.__ML_TEMPLE3D.getState().ready === true", timeout=25000)
    await center(pg, 700)
    ts = await pg.evaluate("""() => { const s = window.__ML_TEMPLE3D.getState(); const dom = [...document.querySelectorAll('.w480-sp-pane.on .w480-pr-tag:not(.w480-pr-tag-me) .w480-npc-stars')].map(e => e.textContent);
        return { stars: s.npcs.map(n => n.stars), dom, nick: s.npcs.map(n => n.nick), pet: s.pet, aura: s.aura }; }""")
    check("법당 NPC 4명 이름표 위 랜덤 별 [2,4,1,5] · DOM ★ 개수 일치",
          ts["stars"] == [2, 4, 1, 5] and ts["dom"] == ["★" * k for k in ts["stars"] if k > 0], ts)
    # 🥁 목탁 리듬 시작 → 그만하기
    await pg.click('.w480-sp-pane.on .w480-act-rhythm')
    ok_r = await wait_until(pg, "() => window.__ML_TEMPLE3D.getState().rhythm.on === true", 8000)
    await pg.wait_for_timeout(900)
    await center(pg, 450)
    grh = await pg.evaluate(GEOM_JS, '.w480-sp-pane.on .w480-rhythm')
    rr = await pg.evaluate("() => window.__ML_TEMPLE3D.getState().rhythm")
    check("🥁 목탁 리듬 진행 중 — 선명한 `그만하기` 버튼(하단 고정 · 높이≥30 · 클릭 가능)",
          ok_r and rr.get("on") and grh.get("txt") == "그만하기" and grh.get("inStage") and grh.get("hitSelf") and grh.get("qh", 0) >= 30 and grh.get("qw", 0) >= 50, grh)
    check("목탁 리듬 타이머 진행 중 (endIn 0~20초 · 노트 낙하)", 0 < rr.get("endIn", 0) <= 20 and rr.get("notes", 0) >= 1, rr)
    await shot(pg, f"v4106-{tag}-rhythm-quit.png")
    check("📸 스크린샷 저장 — v4106-%s-rhythm-quit.png" % tag, os.path.exists(os.path.join(OUT, f"v4106-{tag}-rhythm-quit.png")))
    before_cl = await pg.evaluate("() => { const sp = window.__ML_SPACES.getState(); return { stars: sp.stars, clears: Object.keys(sp.clears) }; }")
    await pg.click('.w480-sp-pane.on .w480-rhythm-quit', timeout=8000)
    await pg.wait_for_timeout(350)
    rq = await pg.evaluate("""() => { const s = window.__ML_TEMPLE3D.getState(); const p = document.querySelector('.w480-sp-pane.on .w480-rhythm'); const sp = window.__ML_SPACES.getState();
        return { hidden: p.hidden, cls: p.className, r: s.rhythm, stars: sp.stars, clears: Object.keys(sp.clears), toast: (document.body.textContent || '').indexOf('황금 별 획득') >= 0 }; }""")
    check("🥁 그만하기 클릭 → 즉시 종료: 패널 숨김 · 타이머 해제(endIn 0, on=false) · 노트 0 · 점수/콤보 0",
          rq["hidden"] and not rq["r"]["on"] and rq["r"]["endIn"] == 0 and rq["r"]["score"] == 0 and rq["r"]["combo"] == 0 and rq["r"]["notes"] == 0 and "is-result" not in rq["cls"], rq)
    check("그만하기 — 별/점수 오지급 0 (클리어 목록·별 개수 그대로)",
          rq["stars"] == before_cl["stars"] and "rhythm" not in rq["clears"] and rq["clears"] == before_cl["clears"], (before_cl, rq["clears"], rq["stars"]))
    await pg.wait_for_timeout(1300)
    rq2 = await pg.evaluate("() => window.__ML_TEMPLE3D.getState().rhythm")
    check("그만하기 후 타이머·판정 완전 정지 (1.3초 뒤에도 on=false · ended=false · 점수 0)",
          (not rq2["on"]) and (not rq2["ended"]) and rq2["score"] == 0, rq2)
    # 🙏 아멘 떼창 (법당)
    await pg.click('.w480-sp-pane.on .w480-sayquick [data-sayq="sayAmen"]')
    ok_am = await wait_until(pg, "() => { const s = window.__ML_TEMPLE3D.getState(); return s.chorus.kind === 'amen' && s.npcs.every(n => n.amen > 0.8) && s.npcs.every(n => n.bubbleOn && n.bubble); }", 14000)
    tch = await pg.evaluate("() => { const s = window.__ML_TEMPLE3D.getState(); return { kind: s.chorus.kind, bubbles: s.npcs.map(n => n.bubble), amen: s.npcs.map(n => n.amen) }; }")
    check("🙏 아멘 떼창(법당) — NPC 전원 합장 모션(amen=1) + `아멘! 🙏`·`성불하자` 말풍선",
          ok_am and all(b in AMEN_POOL for b in tch["bubbles"]), tch)

    # ═══ 🖥️ 트레이딩룸 — 펫 · 오라 · 급등/급락 그만하기 ═══
    await pg.click('.w480-sp-tabs [data-space="trading"]')
    await pg.wait_for_function("() => window.__ML_TRADING3D && window.__ML_TRADING3D.getState().ready === true", timeout=25000)
    await center(pg, 700)
    ok_tp = await wait_until(pg, "() => { const s = window.__ML_TRADING3D.getState(); return s.pet && s.pet.kind === 'bull' && s.pet.visible && s.pet.behind > 0.4 && s.pet.behind < 2.0; }", 12000)
    tr0 = await pg.evaluate("() => { const s = window.__ML_TRADING3D.getState(); return { pet: s.pet, aura: s.aura, npcTags: document.querySelectorAll('.w480-sp-pane.on .w480-npc-stars').length }; }")
    check("🖥️ 트레이딩룸 3D — 황소 펫 따라다님 (뒤 0.4~2.0m) · NPC 없음(별 0)", ok_tp and tr0["npcTags"] == 0, tr0)
    await pg.click('.w480-sp-pane.on .w480-guess-open')
    ok_g = await wait_until(pg, "() => window.__ML_TRADING3D.getState().guess.on === true", 6000)
    await pg.wait_for_timeout(500)
    await center(pg, 400)
    gg = await pg.evaluate(GEOM_JS, '.w480-sp-pane.on .w480-guess')
    check("📈 5초 급등/급락 패널 — `그만하기` 버튼(스테이지 안·클릭 가능)", ok_g and gg.get("txt") == "그만하기" and gg.get("inStage") and gg.get("hitSelf"), gg)
    await pg.click('.w480-sp-pane.on .w480-guess-quit', timeout=8000)
    await pg.wait_for_timeout(300)
    gq = await pg.evaluate("""() => { const s = window.__ML_TRADING3D.getState(); return { hidden: document.querySelector('.w480-sp-pane.on .w480-guess').hidden, g: s.guess }; }""")
    check("📈 급등/급락 그만하기 → 즉시 종료(숨김 · on=false · phase idle · 연승 그대로)",
          gq["hidden"] and (not gq["g"]["on"]) and gq["g"]["phase"] == "idle" and gq["g"]["result"] == "", gq)

    # ═══ 🚀 화성 — NPC 별 · 로켓 그만하기 · 라면각 떼창 ═══
    await pg.click('.w480-sp-tabs [data-space="mars"]')
    await pg.wait_for_function("() => window.__ML_MARS3D && window.__ML_MARS3D.getState().ready === true", timeout=25000)
    await center(pg, 700)
    ms = await pg.evaluate("""() => { const s = window.__ML_MARS3D.getState(); const dom = [...document.querySelectorAll('.w480-sp-pane.on .w480-pr-tag:not(.w480-pr-tag-me) .w480-npc-stars')].map(e => e.textContent);
        return { stars: s.npcs.map(n => n.stars), dom, pet: s.pet }; }""")
    check("🚀 화성 NPC 4명 이름표 위 랜덤 별 [5,0,2,4] · DOM 일치 · 펫 표시",
          ms["stars"] == [5, 0, 2, 4] and ms["dom"] == ["★" * k for k in ms["stars"] if k > 0] and ms["pet"] and ms["pet"]["visible"], ms)
    await pg.click('.w480-sp-pane.on .w480-mars-launchbtn')
    ok_rk = await wait_until(pg, "() => window.__ML_MARS3D.getState().rocket.on === true", 6000)
    await pg.wait_for_timeout(500)
    await center(pg, 400)
    gr = await pg.evaluate(GEOM_JS, '.w480-sp-pane.on .w480-rocket')
    check("🚀 로켓 발사 게임 패널 — `그만하기` 버튼(스테이지 안·클릭 가능)", ok_rk and gr.get("txt") == "그만하기" and gr.get("inStage") and gr.get("hitSelf"), gr)
    await pg.click('.w480-sp-pane.on .w480-rocket-quit', timeout=8000)
    await pg.wait_for_timeout(300)
    rkq = await pg.evaluate("""() => { const s = window.__ML_MARS3D.getState(); return { hidden: document.querySelector('.w480-sp-pane.on .w480-rocket').hidden, r: s.rocket }; }""")
    check("🚀 로켓 그만하기 → 즉시 종료(숨김 · on=false · phase idle · 결과/점수 없음)",
          rkq["hidden"] and (not rkq["r"]["on"]) and rkq["r"]["phase"] == "idle" and rkq["r"]["result"] == "" and rkq["r"]["score"] == 0, rkq)
    await pg.click('.w480-sp-pane.on .w480-sayquick [data-sayq="sayRamen"]')
    ok_rm = await wait_until(pg, "() => { const s = window.__ML_MARS3D.getState(); return s.chorus.kind === 'ramen' && s.npcs.every(n => n.bubbleOn && n.bubble); }", 14000)
    mch = await pg.evaluate("() => { const s = window.__ML_MARS3D.getState(); return { kind: s.chorus.kind, bubbles: s.npcs.map(n => n.bubble) }; }")
    check("🍜 라면각 떼창(화성) — `물 올려`·`김치도 챙겨` 등 라면 드립 말풍선",
          ok_rm and all(b in RAMEN_POOL for b in mch["bubbles"]), mch)

    # ═══ 🌉 한강 — NPC 별 · 라면 게임 그만하기 · 살려줘 떼창 ═══
    await pg.click('.w480-sp-tabs [data-space="hangang"]')
    await pg.wait_for_function("() => window.__ML_HANGANG3D && window.__ML_HANGANG3D.getState().ready === true", timeout=25000)
    await center(pg, 700)
    hs = await pg.evaluate("""() => { const s = window.__ML_HANGANG3D.getState(); const dom = [...document.querySelectorAll('.w480-sp-pane.on .w480-pr-tag:not(.w480-pr-tag-me) .w480-npc-stars')].map(e => e.textContent);
        return { stars: s.npcs.map(n => n.stars), dom, pet: s.pet }; }""")
    check("🌉 한강 NPC 3명 이름표 위 랜덤 별 [5,3,0] · DOM 일치 · 펫 표시",
          hs["stars"] == [5, 3, 0] and hs["dom"] == ["★" * k for k in hs["stars"] if k > 0] and hs["pet"] and hs["pet"]["visible"], hs)
    await pg.click('.w480-sp-pane.on [data-hg="ramegame"]')
    ok_ram = await wait_until(pg, "() => window.__ML_HANGANG3D.getState().ramenGame.on === true", 6000)
    await pg.wait_for_timeout(500)
    await center(pg, 400)
    ghm = await pg.evaluate(GEOM_JS, '.w480-sp-pane.on .w480-ramen')
    check("🍜 황금 라면 게임 패널 — `그만하기` 버튼(스테이지 안·클릭 가능)", ok_ram and ghm.get("txt") == "그만하기" and ghm.get("inStage") and ghm.get("hitSelf"), ghm)
    await pg.click('.w480-sp-pane.on .w480-ramen-quit', timeout=8000)
    await pg.wait_for_timeout(300)
    hmq = await pg.evaluate("""() => { const s = window.__ML_HANGANG3D.getState(); return { hidden: document.querySelector('.w480-sp-pane.on .w480-ramen').hidden, r: s.ramenGame }; }""")
    check("🍜 황금 라면 그만하기 → 즉시 종료(숨김 · on=false · 결과/점수 없음)",
          hmq["hidden"] and (not hmq["r"]["on"]) and hmq["r"]["result"] == "" and hmq["r"]["score"] == 0, hmq)
    await pg.click('.w480-sp-pane.on .w480-sayquick [data-sayq="sayHelp"]')
    ok_hp = await wait_until(pg, "() => { const s = window.__ML_HANGANG3D.getState(); return s.chorus.kind === 'help' && s.npcs.every(n => n.crouch > 0.8) && s.npcs.every(n => n.bubbleOn && n.bubble); }", 14000)
    hch = await pg.evaluate("() => { const s = window.__ML_HANGANG3D.getState(); return { kind: s.chorus.kind, bubbles: s.npcs.map(n => n.bubble), crouch: s.npcs.map(n => n.crouch) }; }")
    check("😭 살려줘 떼창(한강) — NPC 전원 웅크림(crouch=1) + `나도 물렸다…`·`같이 버티자` 말풍선",
          ok_hp and all(b in HELP_POOL for b in hch["bubbles"]), hch)

    # ═══ 실시간 큰 급등락(±2%) 연출 전환 → 자연스러운 자동 떼창 ═══
    wx0 = await pg.evaluate("() => window.__ML_SPACES.getState().weather")
    target = "rain" if wx0.get("eff") != "rain" else "festival"
    expect = "help" if target == "rain" else "gaja"
    await pg.evaluate("(t) => window.__ML_SPACES.setWeatherPref(t)", target)
    await pg.wait_for_timeout(500)
    wch = await pg.evaluate("""() => ({ weather: window.__ML_SPACES.getState().weather, chorus: window.__ML_HANGANG3D.getState().chorus })""")
    check("날씨가 비(-2%)/축제(+2%)로 바뀌면 NPC 가 자동으로 살려줘/가즈아 떼창",
          wch["weather"]["eff"] == target and wch["chorus"]["kind"] == expect and len(wch["chorus"]["delays"]) == 3, wch)
    await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('auto')")
    await pg.wait_for_timeout(300)

    # ═══ ③ ✨ 황금 별 오라 — 1~2 금색 링 · 3~4 반짝이 링 · 5 전설 황금 오라 ═══
    await pg.click('.w480-sp-tabs [data-space="church"]')
    await pg.wait_for_function("() => window.__ML_PRAYER3D && window.__ML_PRAYER3D.getState().ready === true", timeout=25000)
    await center(pg, 700)
    await pg.evaluate("() => { localStorage.removeItem('ml.v480.clear'); window.dispatchEvent(new CustomEvent('ml-clear')); }")
    await pg.wait_for_timeout(700)
    a0 = await pg.evaluate("() => ({ aura: window.__ML_PRAYER3D.getState().aura, stars: window.__ML_SPACES.getState().stars, tag: [...document.querySelectorAll('.w480-sp-pane.on .w480-pr-tag-me .w480-pr-stars')].map(e => e.textContent) })")
    check("별 0개 — 발밑 오라 없음 (level 0 · hidden) · 이름표 별 없음", a0["stars"] == 0 and a0["aura"]["level"] == 0 and a0["aura"]["visible"] is False, a0)
    ares = {}
    for n, keys in [(2, ["verse", "rhythm"]), (4, ["verse", "rhythm", "guess", "ramen"]), (5, ["verse", "rhythm", "guess", "ramen", "rocket"])]:
        await pg.evaluate("""(ks) => { const o = {}; ks.forEach(k => o[k] = Date.now()); localStorage.setItem('ml.v480.clear', JSON.stringify(o)); window.dispatchEvent(new CustomEvent('ml-clear')); }""", keys)
        await pg.wait_for_timeout(650)
        ares[n] = await pg.evaluate("""() => { const s = window.__ML_PRAYER3D.getState(); const sp = window.__ML_SPACES.getState(); return { aura: s.aura, stars: sp.stars, tag: [...document.querySelectorAll('.w480-sp-pane.on .w480-pr-tag-me .w480-pr-stars')].map(e => e.textContent) }; }""")
    check("별 2개 — 은은한 금색 링(level 1) · 이름표 ★★",
          ares[2]["aura"]["count"] == 2 and ares[2]["aura"]["level"] == 1 and ares[2]["aura"]["visible"] and ares[2]["tag"][0] == "★★", ares[2])
    check("별 4개 — 회전하는 반짝이 링(level 2) · 이름표 ★★★★",
          ares[4]["aura"]["count"] == 4 and ares[4]["aura"]["level"] == 2 and ares[4]["tag"][0] == "★★★★", ares[4])
    check("별 5개 올클리어 — 전설 황금 오라 + 떠오르는 별 파티클(level 3) · 이름표 ★★★★★",
          ares[5]["aura"]["count"] == 5 and ares[5]["aura"]["level"] == 3 and ares[5]["aura"]["visible"] and ares[5]["tag"][0] == "★★★★★", ares[5])
    # 오라가 아바타 발밑에 위치 (플레이어 좌표와 일치)
    ap = await pg.evaluate("() => { const s = window.__ML_PRAYER3D.getState(); return { ax: s.aura.x, az: s.aura.z, px: s.player.x, pz: s.player.z, pet: s.pet }; }")
    check("오라가 내 아바타 발밑에 위치 (aura.x/z ≈ player.x/z) · 황소 펫도 함께",
          abs(ap["ax"] - ap["px"]) < 0.05 and abs(ap["az"] - ap["pz"]) < 0.05 and ap["pet"]["visible"] and ap["pet"]["kind"] == "bull", ap)
    # 펫-오라 스크린샷 (말풍선 없는 깔끔한 상태)
    await wait_until(pg, "() => document.querySelectorAll('.w480-sp-pane.on .w480-pr-bub.on').length === 0 && !window.__ML_PRAYER3D.getState().chorus.active", 12000, 250)
    await center(pg, 500)
    await shot(pg, f"v4106-{tag}-pet-aura.png")
    check("📸 스크린샷 저장 — v4106-%s-pet-aura.png" % tag, os.path.exists(os.path.join(OUT, f"v4106-{tag}-pet-aura.png")))

    # ═══ ① 펫 장 반응 — 상승 방방 · 하락 웅크림 ═══
    await pg.evaluate("() => window.__ML_SPACES.setMarket(1)")
    ok_up = await wait_until(pg, "() => { const p = window.__ML_PRAYER3D.getState().pet; return p.posture === 'hop' && p.hop > 0.02; }", 5000, 150)
    up = await pg.evaluate("() => window.__ML_PRAYER3D.getState().pet")
    await pg.evaluate("() => window.__ML_SPACES.setMarket(-1)")
    ok_dn = await wait_until(pg, "() => { const p = window.__ML_PRAYER3D.getState().pet; return p.posture === 'crouch' && p.squash < 0.85; }", 6000, 150)
    dn = await pg.evaluate("() => window.__ML_PRAYER3D.getState().pet")
    await pg.evaluate("() => window.__ML_SPACES.setMarket(0)")
    await pg.wait_for_timeout(500)
    fl = await pg.evaluate("() => window.__ML_PRAYER3D.getState().pet")
    await pg.evaluate("() => window.__ML_SPACES.clearMarket()")
    check("장 상승 — 펫이 방방 뛴다 (posture hop · hop>0)", ok_up and up["mood"] == 1 and up["hop"] > 0.02, up)
    check("장 하락 — 펫이 풀 죽어 웅크린다 (posture crouch · squash<0.85)", ok_dn and dn["mood"] == -1 and dn["squash"] < 0.85, dn)
    check("장 보합 — 펫 평소 자세 (posture idle)", fl["posture"] == "idle" and fl["mood"] == 0, fl)

    # ═══ ★ NPC 별 0~5 전 사분위 분포 확인 ═══
    allstars = await pg.evaluate("""() => { const out = {}; const c = window.__ML_PRAYER3D.getState().npcs.map(n => n.stars); out.church = c; return out; }""")
    union = sorted(set(allstars["church"] + ts["stars"] + ms["stars"] + hs["stars"]))
    check("NPC 랜덤 별 0~5 — 4개 공간 16명 전체에 0·1·2·3·4·5 모두 등장 (뉴비~고인물)",
          union == [0, 1, 2, 3, 4, 5], {"church": allstars["church"], "temple": ts["stars"], "mars": ms["stars"], "hangang": hs["stars"]})
    star2 = await pg.evaluate("() => window.__ML_PRAYER3D.getState().npcs.map(n => n.stars)")
    check("NPC 별은 고정 시드 — 다시 읽어도 동일", star2 == allstars["church"], (allstars["church"], star2))

    # ═══ 마무리 — 가로 넘침 · 오류 ═══
    ov = await pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth, bw: document.body.scrollWidth })")
    check("390px 가로 넘침 0 (개미놀이터 전체)", ov["sw"] <= ov["iw"] + 1 and ov["bw"] <= ov["iw"] + 1, ov)
    check("JS 예외 0", len(page_errs) == 0, page_errs[:4])
    site_bad = [(s, u) for s, u in bad_res if "chartlive.github.io" in u or "127.0.0.1" in u]
    other_console = [e for e in con_errs
                     if not e.startswith("Failed to load resource")
                     and not ("api.upbit.com/websocket" in e and "429" in e)
                     and not ("ws.okx.com" in e and ("ERR_CONNECTION" in e or "WebSocket is closed" in e))]
    check("사이트 리소스 오류 0 · 콘솔 오류 0 (외부 API 차단 제외)", len(site_bad) == 0 and len(other_console) == 0,
          {"site_bad": site_bad[:4], "console": other_console[:4]})
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    os.makedirs(OUT, exist_ok=True)
    try:
        if not args.skip_static:
            static_checks()
        if not args.skip_browser:
            base = LIVE + "index.html"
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
    for x in FAIL:
        print(" -", x)
    with open(os.path.join(OUT, f"v4106-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.10.6", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

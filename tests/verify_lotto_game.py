#!/usr/bin/env python3
"""🎱 개미놀이터 · 로또 번호 뽑기 독립 모듈 (ml_lotto_game.js) 검수.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_lotto_game.py

  · 하니스: tests/lotto_game_harness.html (기존 app.js/index.html 미사용 — 모듈 단독 검수)
  · 모바일 390×844 · PC 1280×800
  · 산출물: downloads/lotto-game-modal-v2.png (돔 + 하단 버튼 히어로 컷) · downloads/lotto-game-modal-v2-full.png (5게임 결과 풀컷) · downloads/lotto-game-share-5games.png (5게임 공유 카드 PNG)
"""
import argparse, asyncio, base64, functools, http.server, json, os, socketserver, sys, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SHOTS = os.path.join(ROOT, "screenshots")
DL = os.path.abspath(os.path.join(ROOT, "..", "..", "downloads"))
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL = [], []
T0 = time.time()
R = {}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(port):
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)[:300]) if detail != "" else ""))
    return ok


async def wait_until(pg, js, timeout=15000, step=120):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


def save_data_url(url, path):
    with open(path, "wb") as f:
        f.write(base64.b64decode(url.split(",", 1)[1]))


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8981)
    a = ap.parse_args()
    os.makedirs(SHOTS, exist_ok=True)
    os.makedirs(DL, exist_ok=True)
    serve(a.port)
    base = f"http://127.0.0.1:{a.port}/tests/lotto_game_harness.html"
    R["base"] = base

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA,
                                  permissions=["clipboard-read", "clipboard-write"])
        pg = await ctx.new_page()
        errs, con = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:240]))
        pg.on("console", lambda m: con.append(m.text[:240]) if m.type == "error" else None)
        await pg.goto(base, wait_until="domcontentloaded")
        await pg.wait_for_timeout(400)

        # ── 0) 정적: 모듈 API ──
        api = await pg.evaluate("""() => {
          const M = window.MLLottoGame || null;
          if (!M) return null;
          const fx = M.EFFECTS || [];
          return { v: M.version, keys: Object.keys(M), fx: fx.length, mix: fx.filter(e => e.group === 'mix').length,
                   aura: fx.filter(e => e.group === 'aura').length, names: fx.map(e => e.name),
                   hasOpen: typeof window.openLottoGame === 'function', hasBatch: typeof M.drawBatch === 'function',
                   hasCard: typeof M.buildCardCanvas === 'function' };
        }""")
        R["api"] = api
        check("모듈 로드 · window.MLLottoGame API 노출(open/close/drawBatch/buildCardCanvas)", bool(api) and api.get("hasOpen") and api.get("hasBatch") and api.get("hasCard") and api.get("v") == "1.0.0", api)
        check("이펙트 풀 — 🎲 섞기 14종 + ✨ 기운 받기 6종 = 총 20종", bool(api) and api.get("mix") == 14 and api.get("aura") == 6 and api.get("fx") == 20, (api or {}).get("names"))

        # ── 1) 모달 열기 ──
        await pg.click("#openBtn")
        ok = await wait_until(pg, "() => { const m = document.querySelector('#mllModal'); return m && !m.hidden && m.classList.contains('on'); }", 4000)
        await pg.wait_for_timeout(450)
        info = await pg.evaluate("""() => {
          const m = document.querySelector('#mllModal'), cv = document.querySelector('#mllCanvas'), body = document.querySelector('#mllBody');
          const r = m.getBoundingClientRect();
          const cs = getComputedStyle(document.documentElement);
          const btns = [...m.querySelectorAll('.mll-main button')].map(b => b.textContent.trim());
          const segs = [...m.querySelectorAll('[data-mll-count]')].map(b => b.textContent.replace(/\\s+/g, ' ').trim());
          return { open: !m.hidden, cls: m.className, rect: { w: Math.round(r.width), h: Math.round(r.height) },
                   overflowX: m.scrollWidth - m.clientWidth, bodyOverflow: body.scrollWidth - body.clientWidth,
                   lock: document.documentElement.classList.contains('mll-open') && cs.overflow === 'hidden',
                   canvas: { w: cv.width, h: cv.height, cw: Math.round(cv.getBoundingClientRect().width) },
                   mainBtns: btns, segs, tabs: [...m.querySelectorAll('.mll-tab')].map(t => t.textContent.trim()) };
        }""")
        R["open"] = info
        check("모달 열림 · 스크롤 잠금(html.mll-open) · 가로 넘침 0 (390px)", ok and info["open"] and info["lock"] and info["overflowX"] <= 0 and info["bodyOverflow"] <= 0, info)
        check("하단 메인 액션 — 🎲 섞기 | ✨ 기운 받기 한 줄 + 풀폭 🎱 번호 추첨하기", info["mainBtns"] == ["🎲 섞기", "✨ 기운 받기", "🎱 번호 추첨하기"], info["mainBtns"])
        check("게임 수 옵션 1게임 / 5게임 (1장) / 10게임", len(info["segs"]) == 3 and "5게임" in info["segs"][1] and "10게임" in info["segs"][2], info["segs"])
        check("탭 — 🎱 추첨기 | 📜 지난 번호", len(info["tabs"]) == 2 and "지난 번호" in info["tabs"][1], info["tabs"])

        # ── 2) 물리 캔버스 초기 상태 ──
        phys = await pg.evaluate("""() => {
          const T = MLLottoGame._test, bs = T.balls(), g = T.geo();
          const inside = bs.every(b => { const dx = b.x - g.cx, dy = b.y - g.cy; return Math.hypot(dx, dy) <= g.R + 1; });
          return { n: bs.length, states: bs.filter(b => b.state === 'chamber').length, inside, R: g.R, BR: g.BR, W: g.W, H: g.H };
        }""")
        check("로또 공 45개 · 유리 돔 안 정상 배치(원형 경계 내부)", phys["n"] == 45 and phys["states"] == 45 and phys["inside"], phys)

        # ── 3) 🎲 섞기 (랜덤) + 배지 + 20종 전수 발동 ──
        await pg.click("#mllMix")
        await pg.wait_for_timeout(350)
        mixinfo = await pg.evaluate("""() => { const u = MLLottoGame._test.ui(); const b = document.querySelector('#mllBadge');
          return { fx: MLLottoGame._test.fxList().length, on: b.classList.contains('on'), t: document.querySelector('#mllBadgeT').textContent, s: document.querySelector('#mllBadgeS').textContent }; }""")
        check("🎲 섞기 클릭 → 랜덤 이펙트 발동 + 이름 배지 표시", mixinfo["fx"] >= 1 and mixinfo["on"] and len(mixinfo["t"]) > 2, mixinfo)
        await pg.screenshot(path=os.path.join(SHOTS, "lotto-mix-effect.png"))

        fx_ids = await pg.evaluate("() => MLLottoGame.EFFECTS.map(e => e.id)")
        fx_err = []
        for fid in fx_ids:
            before = len(errs)
            await pg.evaluate("(id) => MLLottoGame._test.fireEffect(id, { badge: true })", fid)
            await pg.wait_for_timeout(170)
            if len(errs) > before:
                fx_err.append(fid + ":" + errs[-1][:80])
        await pg.wait_for_timeout(300)
        check("20종 이펙트 전수 발동 — JS 예외 0", not fx_err and len(errs) == 0, fx_err or errs[:2])

        # 이펙트 연출 캡처(육안용) — 핵폭발 · 핵폭발 냥냥펀치 · 기도 · 돼지꿈
        await pg.evaluate("() => MLLottoGame._test.fireEffect('nuke')")
        await pg.wait_for_timeout(330)
        await pg.screenshot(path=os.path.join(SHOTS, "lotto-fx-nuke.png"))
        await pg.wait_for_timeout(1900)
        await pg.evaluate("() => MLLottoGame._test.fireEffect('nyan')")
        await pg.wait_for_timeout(280)
        await pg.screenshot(path=os.path.join(SHOTS, "lotto-fx-nyan.png"))
        await pg.wait_for_timeout(1300)
        await pg.evaluate("() => MLLottoGame._test.fireEffect('pray')")
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(SHOTS, "lotto-fx-pray.png"))
        await pg.wait_for_timeout(1700)
        await pg.evaluate("() => MLLottoGame._test.fireEffect('piggy')")
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=os.path.join(SHOTS, "lotto-fx-piggy.png"))
        await pg.wait_for_timeout(1700)

        # ── 4) ✨ 기운 받기 (별도 6종 풀 + 상시 배지) ──
        await pg.evaluate("() => MLLottoGame._test.fireAura()")
        await pg.wait_for_timeout(260)
        aura = await pg.evaluate("""() => { const a = document.querySelector('#mllAura'); const fx = MLLottoGame._test.fxList();
          const last = fx[fx.length - 1];
          return { hidden: a.hidden, text: a.textContent, group: last ? last.def.group : '', name: last ? last.def.name : '', badge: document.querySelector('#mllBadgeT').textContent }; }""")
        check("✨ 기운 받기 → 행운 의식 6종 중 1종 + '기운 충전' 배지 유지", (not aura["hidden"]) and "기운 충전!" in aura["text"] and aura["group"] == "aura", aura)
        await pg.wait_for_timeout(1700)

        # ── 5) 돔 직접 탭 → 랜덤 이펙트 ──
        box = await pg.evaluate("""() => { const r = document.querySelector('#mllCanvas').getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height * 0.36 }; }""")
        await wait_until(pg, "() => MLLottoGame._test.fxList().length === 0", 4000, 100)
        before_cnt = await pg.evaluate("() => MLLottoGame._test.fxList().length")
        await pg.mouse.click(box["x"], box["y"])
        await pg.wait_for_timeout(220)
        tapres = await pg.evaluate("() => ({ n: MLLottoGame._test.fxList().length, on: document.querySelector('#mllBadge').classList.contains('on'), t: document.querySelector('#mllBadgeT').textContent })")
        check("돔 직접 탭 → 랜덤 이펙트 발동", before_cnt == 0 and tapres["n"] >= 1 and tapres["on"], tapres)
        await pg.wait_for_timeout(2200)

        # ── 6) 고정수(최대 3) · 제외수(최대 10) 미니 시트 ──
        await pg.click("#mllNumBtn")
        await pg.wait_for_timeout(200)
        sheet = await pg.evaluate("() => { const s = document.querySelector('#mllNumSheet'); return { hidden: s.hidden, grid: s.querySelectorAll('[data-mll-n]').length }; }")
        check("🎯 고정수·제외수 미니 시트 — 번호 45개 그리드", (not sheet["hidden"]) and sheet["grid"] == 45, sheet)
        for n in (7, 18, 29):
            await pg.click(f'#mllNumSheet [data-mll-n="{n}"]')
        await pg.click('#mllNumSheet [data-mll-ntab="exclude"]')
        for n in (1, 2, 3, 4, 5, 6, 8, 9, 10, 11):
            await pg.click(f'#mllNumSheet [data-mll-n="{n}"]')
        pick = await pg.evaluate("() => { const s = document.querySelector('#mllNumSheet'); return { fixed: s.querySelectorAll('.on-fx').length, ex: s.querySelectorAll('.on-ex').length, fx: document.querySelector('#mllFixedCnt').textContent, ec: document.querySelector('#mllExclCnt').textContent }; }")
        check("고정수 3개·제외수 10개 선택 상태 표시", pick["fixed"] == 3 and pick["ex"] == 10 and pick["fx"] == "3" and pick["ec"] == "10", pick)
        await pg.screenshot(path=os.path.join(SHOTS, "lotto-numsheet.png"))
        await pg.click("#mllNumApply")
        await pg.wait_for_timeout(250)
        opts = await pg.evaluate("() => MLLottoGame.getOptions()")
        check("적용 → 옵션에 고정수 [7,18,29] · 제외수 [1..6,8..11] 저장", opts["fixed"] == [7, 18, 29] and len(opts["exclude"]) == 10, opts)

        # ── 7) 1게임 추첨 (스릴 모드) ──
        await pg.click('#mllModal [data-mll-count="1"]')
        await pg.click("#mllDraw")
        await pg.wait_for_timeout(300)
        busy1 = await pg.evaluate("() => ({ busy: MLLottoGame.isBusy(), mix: document.querySelector('#mllMix').textContent, draw: document.querySelector('#mllDraw').textContent, fxs: MLLottoGame._test.fxList().length })")
        check("추첨 시작 → 추첨 직전 랜덤 이펙트 자동 발동 + 스킵 버튼",
              busy1["busy"] and ("스킵" in busy1["mix"]) and ("추첨 중" in busy1["draw"]) and busy1["fxs"] >= 1, busy1)
        await wait_until(pg, "() => !MLLottoGame.isBusy()", 20000, 150)
        await pg.wait_for_timeout(200)
        res1 = await pg.evaluate("""() => {
          const rows = [...document.querySelectorAll('#mllGames .mll-game')];
          return { n: rows.length, labels: rows.map(r => r.querySelector('.mll-game-lb').textContent),
                   balls: rows.map(r => [...r.querySelectorAll('.mll-ball')].map(b => +b.textContent)),
                   resHidden: document.querySelector('#mllRes').hidden, sub: document.querySelector('#mllResSub').textContent };
        }""")
        nums1 = res1["balls"][0] if res1["balls"] else []
        main1 = nums1[:6]; bonus1 = nums1[6] if len(nums1) > 6 else None
        ok1 = (res1["n"] == 1 and res1["labels"] == ["1게임"] and len(nums1) == 7
               and all(n in nums1 for n in (7, 18, 29))
               and not any(n in main1 for n in (1, 2, 3, 4, 5, 6, 8, 9, 10, 11))
               and main1 == sorted(main1) and len(set(main1)) == 6)
        check("1게임 추첨 — 1게임 라벨 · 고정수 3개 포함 · 제외수 미출현 · 오름차순 · 보너스", ok1, res1)

        # ── 8) 5게임 추첨 + 스킵 ──
        await pg.click('#mllModal [data-mll-count="5"]')
        await pg.click("#mllDraw")
        await pg.wait_for_timeout(350)
        await pg.click("#mllMix")   # 스킵
        await wait_until(pg, "() => !MLLottoGame.isBusy()", 8000, 100)
        await pg.wait_for_timeout(250)
        res5s = await pg.evaluate("""() => {
          const rows = [...document.querySelectorAll('#mllGames .mll-game')];
          return { n: rows.length, labels: rows.map(r => r.querySelector('.mll-game-lb').textContent),
                   balls: rows.map(r => [...r.querySelectorAll('.mll-ball')].map(b => +b.textContent)) };
        }""")
        ok5s = (res5s["n"] == 5 and res5s["labels"] == ["A게임", "B게임", "C게임", "D게임", "E게임"])
        for nums in res5s["balls"]:
            m = nums[:6]
            if len(nums) != 7 or not all(n in nums for n in (7, 18, 29)) or any(n in m for n in (1, 2, 3, 4, 5, 6, 8, 9, 10, 11)) or m != sorted(m) or len(set(m)) != 6:
                ok5s = False
        check("5게임 — 빠른 연속 콤보 드롭 중 '즉시 결과 보기(스킵)' → A~E 5게임 즉시 완성", ok5s, res5s)

        # ── 9) 옵션 초기화 후 실제 5게임 풀 애니메이션(캡처·공유용) ──
        await pg.evaluate("() => MLLottoGame.setOptions({ fixed: [], exclude: [], bonus: true, count: 5 })")
        await pg.evaluate("() => { localStorage.removeItem('ml_lotto_game_v1'); }")
        await pg.evaluate("() => MLLottoGame._test && 0")
        await pg.wait_for_timeout(100)
        # 히스토리 초기화를 위해 상태 리셋 대신 새로고침 없이: recent 를 UI에 유지한 채 실제 추첨
        await pg.click("#mllDraw")
        await pg.wait_for_timeout(500)
        # 애니메이션 중간(공이 튜브/트레이로) 캡처
        await pg.screenshot(path=os.path.join(SHOTS, "lotto-draw-mid.png"))
        ok_anim = await wait_until(pg, "() => !MLLottoGame.isBusy()", 30000, 150)
        await pg.wait_for_timeout(400)
        res5 = await pg.evaluate("""() => {
          const rows = [...document.querySelectorAll('#mllGames .mll-game')];
          return { n: rows.length, labels: rows.map(r => r.querySelector('.mll-game-lb').textContent),
                   balls: rows.map(r => [...r.querySelectorAll('.mll-ball')].map(b => +b.textContent)),
                   sub: document.querySelector('#mllResSub').textContent,
                   tray: MLLottoGame._test.balls().filter(b => b.state === 'tray').length,
                   chamber: MLLottoGame._test.balls().filter(b => b.state === 'chamber').length,
                   copy: document.querySelector('#mllCopy').textContent, toast: document.querySelector('#mllToast').textContent };
        }""")
        ok5 = (res5["n"] == 5 and res5["labels"] == ["A게임", "B게임", "C게임", "D게임", "E게임"] and res5["tray"] == 7 and res5["chamber"] == 38)
        for nums in res5["balls"]:
            m = nums[:6]
            if len(nums) != 7 or m != sorted(m) or len(set(m)) != 6 or nums[6] in m:
                ok5 = False
        check("5게임 실제 추첨 — 애니메이션 완주 · A~E 각 6+보너스(오름차순·중복 0) · 트레이 7개 + 돔 38개", ok_anim and ok5, res5)
        R["sets5"] = res5["balls"]

        # ── 10) 복사 ──
        await pg.click("#mllCopy")
        await pg.wait_for_timeout(350)
        copied = await pg.evaluate("() => ({ btn: document.querySelector('#mllCopy').textContent, toast: document.querySelector('#mllToast').textContent, clip: navigator.clipboard ? true : false })")
        clip_txt = ""
        try:
            clip_txt = await pg.evaluate("async () => { try { return await navigator.clipboard.readText(); } catch (e) { return ''; } }")
        except Exception:
            pass
        check("📋 번호 복사 → '복사됨!' + 클립보드 텍스트 확인", ("복사됨" in copied["btn"] or "복사됨" in copied["toast"]) and ("marketlive.kr" in clip_txt and "A게임" in clip_txt), {"btn": copied["btn"], "toast": copied["toast"], "clip": clip_txt[:160]})

        # ── 11) 공유 카드 PNG (1080px 폭 · 2x) ──
        card = await pg.evaluate("""async () => {
          const cv = await MLLottoGame.buildCardCanvas(MLLottoGame._test.ui().sets, MLLottoGame._test.ui().ts);
          const url = cv.toDataURL('image/png');
          return { w: cv.width, h: cv.height, url, cssW: cv.width / 2, cssH: cv.height / 2 };
        }""")
        save_data_url(card["url"], os.path.join(DL, "lotto-game-share-5games.png"))
        R["card"] = { "w": card["w"], "h": card["h"], "cssW": card["cssW"], "cssH": card["cssH"] }
        check("공유 카드 캔버스 — 논리 1080px 폭 × 2x(2160px) · 5게임", card["w"] == 2160 and card["cssW"] == 1080 and card["h"] > 800, {"w": card["w"], "h": card["h"]})
        await pg.click("#mllShareOpen")
        ok_prev = await wait_until(pg, "() => { const i = document.querySelector('#mllSharePrev img'); return i && i.complete && i.naturalWidth > 0; }", 8000, 120)
        sh = await pg.evaluate("() => ({ hidden: document.querySelector('#mllShare').hidden, meta: document.querySelector('#mllShareMeta').textContent, go: document.querySelector('#mllShareGo').textContent, dis: document.querySelector('#mllShareSave').disabled, imgW: document.querySelector('#mllSharePrev img').naturalWidth })")
        check("🖼 공유 카드 패널 — 미리보기 로드 · 메타 · 저장 버튼 활성", ok_prev and (not sh["hidden"]) and "PNG" in sh["meta"] and (not sh["dis"]), sh)
        await pg.screenshot(path=os.path.join(SHOTS, "lotto-share-panel.png"))
        await pg.click("#mllShareClose")
        await pg.wait_for_timeout(250)

        # ── 12) 최근 기록 ──
        await pg.click("#mllHistToggle")
        await pg.wait_for_timeout(200)
        hist = await pg.evaluate("() => ({ cnt: document.querySelector('#mllHistCnt').textContent, items: document.querySelectorAll('#mllHistList .mll-hist-item').length, hidden: document.querySelector('#mllHistList').hidden })")
        check("🕘 최근 기록 — localStorage 저장 · '최근 기록' 토글 목록 표시", (not hist["hidden"]) and hist["items"] >= 2, hist)
        await pg.click("#mllHistToggle")

        # ── 13) 모바일 스크린샷(돔 + 바로 아래 액션 버튼까지 한눈에 + 5게임 결과 포함 풀컷) ──
        await pg.evaluate("() => { document.querySelector('#mllBody').scrollTop = 0; }")
        await wait_until(pg, "() => !document.querySelector('#mllToast').classList.contains('on')", 4000, 120)
        await pg.wait_for_timeout(300)
        shot_top = os.path.join(SHOTS, "_lotto_modal_top.png")
        shot_bot = os.path.join(SHOTS, "_lotto_modal_bot.png")
        await pg.screenshot(path=shot_top)
        # v2: 390×844 뷰포트 한 장에 유리 돔 + 트레이 + 결과 헤더/1행 + 하단 3버튼이 모두 들어오는 히어로 컷
        v2_path = os.path.join(DL, "lotto-game-modal-v2.png")
        await pg.screenshot(path=v2_path)
        try:
            from PIL import Image as _Image
            v2_im = _Image.open(v2_path)
            check("모바일 히어로 스크린샷 — downloads/lotto-game-modal-v2.png (돔 + 하단 섞기·기운 받기·번호 추첨하기 버튼 한 화면)",
                  v2_im.width == 780 and v2_im.height == 1688, {"w": v2_im.width, "h": v2_im.height})
        except Exception as e:
            check("모바일 히어로 스크린샷 — downloads/lotto-game-modal-v2.png", False, repr(e))
        geo = await pg.evaluate("""() => {
          const body = document.querySelector('#mllBody'), res = document.querySelector('#mllRes'), foot = document.querySelector('#mllFoot');
          const br = body.getBoundingClientRect(), rr = res.getBoundingClientRect(), fr = foot.getBoundingClientRect();
          body.scrollTop = body.scrollTop + (res.getBoundingClientRect().top - body.getBoundingClientRect().top) - 4;
          const br2 = body.getBoundingClientRect(), rr2 = res.getBoundingClientRect();
          return { bodyTop: br.top, bodyBot: br.bottom, resTop: rr.top, footTop: fr.top, footBot: fr.bottom, scrollTop: body.scrollTop,
                   resTop2: rr2.top, bodyTop2: br2.top, bodyBot2: br2.bottom, vh: innerHeight, dpr: devicePixelRatio };
        }""")
        await pg.wait_for_timeout(350)
        await pg.screenshot(path=shot_bot)
        R["stitch"] = geo
        try:
            from PIL import Image
            a_im = Image.open(shot_top)
            b_im = Image.open(shot_bot)
            d = geo["dpr"]
            res_y = int(round(geo["resTop"] * d))
            res_y2 = int(round(geo["resTop2"] * d))
            foot_bot = min(b_im.height, int(round(geo["footBot"] * d)))
            bottom_part = b_im.crop((0, res_y2, b_im.width, foot_bot))
            canvas_h = res_y + (foot_bot - res_y2)
            out = Image.new("RGB", (a_im.width, canvas_h), (7, 12, 23))
            out.paste(a_im.crop((0, 0, a_im.width, res_y)), (0, 0))
            out.paste(bottom_part, (0, res_y))
            out.save(os.path.join(DL, "lotto-game-modal-v2-full.png"))
            R["modal_png"] = {"w": out.width, "h": out.height}
            check("모바일 풀컷 스크린샷 합성 저장 — downloads/lotto-game-modal-v2-full.png (5게임 결과 + 하단 버튼 포함)", out.width == 780 and out.height > 1800, {"w": out.width, "h": out.height})
        except Exception as e:
            check("모바일 풀컷 스크린샷 합성 저장 — downloads/lotto-game-modal-v2-full.png", False, repr(e))

        # ── 14) 📜 지난 번호 탭 — 워커 /lotto 실데이터 (v1.9.34 · 동행복권 프록시) ──
        con_before = len(con)
        await pg.evaluate("() => document.querySelector('[data-mll-tab=\"look\"]').click()")
        await pg.wait_for_timeout(400)
        look0 = await pg.evaluate("""() => { const v = document.querySelector('#mllViewLook');
          return { hidden: v.hidden, footHidden: document.querySelector('#mllFoot').hidden, empty: document.querySelector('.mll-empty b') ? document.querySelector('.mll-empty b').textContent : '',
                   stats: document.querySelector('#mllLookStats') ? document.querySelector('#mllLookStats').textContent.slice(0, 40) : '', qr: !!document.querySelector('#mllLookQr'), html: v.innerHTML.length }; }""")
        check("📜 지난 번호 탭 — 탭 표시 · 하단 draw 버튼 숨김 · 회차 입력/QR UI 존재", (not look0["hidden"]) and look0["footHidden"] and look0["qr"], look0)
        await pg.fill("#mllLookRound", "1146")
        await pg.click("#mllLookGo")
        ok_card = await wait_until(pg, "() => { const r = document.querySelector('#mllLookRes'); return !!r && (!!r.querySelector('.mll-card') || /불러오지 못했어요|응답하지 않아요/.test(r.innerText)); }", 16000, 200)
        await pg.wait_for_timeout(500)
        look1 = await pg.evaluate("""() => { const r = document.querySelector('#mllLookRes');
          const card = r ? r.querySelector('.mll-card') : null;
          return { card: !!card, txt: r ? r.innerText.replace(/\\s+/g, ' ').slice(0, 140) : '', balls: card ? card.querySelectorAll('.mll-num, .mll-ball').length : 0,
                   round: document.querySelector('#mllLookRound').value, loading: !!document.querySelector('.mll-loading'),
                   err: r ? (/불러오지 못했어요/.test(r.innerText)) : false }; }""")
        R["look_live"] = look1
        check(f"회차 조회(1146) — 워커 /lotto 응답 · 당첨번호 카드({look1['balls']}구) 또는 정직한 실패 안내", ok_card and (not look1["loading"]) and ((look1["card"] and look1["balls"] >= 7) or look1["err"]), look1)
        await pg.click("#mllLookLatest")
        try:
            await wait_until(pg, "() => { const r = document.querySelector('#mllLookRes'); return !!r && (!!r.querySelector('.mll-card') || /불러오지 못했어요/.test(r.innerText)); }", 12000, 200)
        except Exception:
            pass
        await pg.wait_for_timeout(600)
        live_latest = await pg.evaluate("""() => { const r = document.querySelector('#mllLookRes'); return { card: !!(r && r.querySelector('.mll-card')), txt: r ? r.innerText.replace(/\\s+/g, ' ').slice(0, 120) : '' }; }""")
        R["look_latest"] = live_latest
        check("최신 회차 버튼 — /lotto/latest 응답 카드 렌더", live_latest["card"] or "불러오지 못했어요" in live_latest["txt"], live_latest)
        await pg.evaluate("() => { const b = document.querySelector('[data-mll-statload]'); if (b) b.click(); }")
        try:
            await wait_until(pg, "() => { const s = document.querySelector('#mllLookStats'); return !!s && (s.querySelectorAll('[data-mll-snum]').length >= 4 || /불러오지 못했어요/.test(s.innerText)); }", 15000, 200)
        except Exception:
            pass
        await pg.wait_for_timeout(500)
        stats_dom = await pg.evaluate("() => ({ txt: document.querySelector('#mllLookStats').textContent.replace(/\\s+/g, ' ').slice(0, 90), btn: !!document.querySelector('[data-mll-statload]'), nums: document.querySelectorAll('#mllLookStats [data-mll-snum]').length })")
        R["stats_live"] = stats_dom
        check(f"📊 통계 — /lotto/stats HOT·COLD TOP5 렌더(번호 버튼 {stats_dom['nums']}개) 또는 정직한 실패 안내", stats_dom["nums"] >= 8 or "불러오지 못했어요" in stats_dom["txt"], stats_dom)

        # ── 15) QR 파서 · 스캐너 오버레이 ──
        qr = await pg.evaluate("""() => {
          const P = MLLottoGame._test.parseLottoQR;
          const r1 = P('https://m.dhlottery.co.kr/?v=1146q010203040506q070809101112');
          const r2 = P('1146m030915223341s041219273845q050611142226');
          const r3 = P('https://example.com/no-qr-data');
          return { r1, r2, r3 };
        }""")
        okr = (qr["r1"] and qr["r1"]["drawNo"] == 1146 and len(qr["r1"]["games"]) == 2
               and qr["r1"]["games"][0]["nums"] == [1, 2, 3, 4, 5, 6] and qr["r1"]["games"][0]["mode"] == "자동"
               and qr["r2"] and qr["r2"]["games"][0]["mode"] == "수동" and qr["r2"]["games"][1]["mode"] == "반자동"
               and qr["r3"] is None)
        check("동행복권 QR 파서 — drawNo + 게임별 6번호 + 자동/수동/반자동 구분", bool(okr), qr)
        await pg.click("#mllLookQr")
        await pg.wait_for_timeout(900)
        qro = await pg.evaluate("""() => { const q = document.querySelector('#mllQr');
          const v = document.querySelector('#mllQrVideo');
          return { exists: !!q, hidden: q ? q.hidden : null, msg: document.querySelector('#mllQrMsg') ? document.querySelector('#mllQrMsg').textContent : '', hasFile: !!document.querySelector('#mllQrFile'), hasPaste: !!document.querySelector('#mllQrUrl'), stream: !!(v && v.srcObject) }; }""")
        check("📷 QR 스캐너 오버레이 — 카메라/실패 안내 + 사진(파일) + 링크 붙여넣기 폴백", qro["exists"] and (not qro["hidden"]) and qro["hasFile"] and qro["hasPaste"] and len(qro["msg"]) > 5, qro)
        await pg.screenshot(path=os.path.join(SHOTS, "lotto-qr.png"))
        # 링크 붙여넣기로 인식 → 지난 회차 조회 시도
        await pg.fill("#mllQrUrl", "https://m.dhlottery.co.kr/?v=1146q010203040506q070809101112")
        await pg.click("#mllQrUrlGo")
        await pg.wait_for_timeout(2600)
        after_qr = await pg.evaluate("() => ({ qrHidden: document.querySelector('#mllQr').hidden, round: document.querySelector('#mllLookRound').value, look: document.querySelector('#mllLookRes').textContent.replace(/\\s+/g, ' ').slice(0, 80) })")
        check("QR 링크 붙여넣기 → 회차 1146 자동 세팅 + 조회 시도", after_qr["qrHidden"] and after_qr["round"] == "1146" and len(after_qr["look"]) > 0, after_qr)

        # ── 16) mock 응답으로 결과 카드 · 대조 · 배출점 · 통계 렌더 검증(네트워크 없이) ──
        mock_ok = await pg.evaluate("""() => {
          const T = MLLottoGame._test, ui = T.ui();
          const raw = { round: 1146, date: '2026-12-19', numbers: [3, 9, 15, 22, 33, 41], bonus: 7, prize1: 2345678901, winners1: 12,
            stores: { first: [{ name: '행운복권방', type: '수동', addr: '서울 강남구 테헤란로 1' }, { name: '꿈꾸는로또', type: '자동', addr: '부산 해운대구 2' }],
                      second: [{ name: '개미로또', type: '반자동', addr: '대구 달성군 3' }] } };
          const norm = T.normalizeRound({ data: raw });
          window.__mockNorm = norm;
          ui.look.data = norm; ui.look.error = null; ui.look.loading = false; ui.look.round = 1146; ui.look.storesOpen = false;
          ui.look.ticket = T.parseLottoQR('1146q030915223341q010203040506');
          const stats = T.normalizeStats({ data: { hot: [{ n: 3, count: 9 }, { n: 22, count: 8 }, { n: 7, count: 7 }, { n: 15, count: 6 }, { n: 41, count: 6 }], cold: [{ n: 44, miss: 21 }, { n: 2, miss: 18 }, { n: 19, miss: 15 }, { n: 30, miss: 14 }, { n: 8, miss: 12 }] } });
          ui.look.stats = stats;
          // 탭 다시 그리기
          document.querySelector('[data-mll-tab="draw"]').click();
          document.querySelector('[data-mll-tab="look"]').click();
          const card = document.querySelector('.mll-card');
          if (!card) return { ok: false, why: 'no card' };
          const cmpRows = document.querySelectorAll('.mll-cmp-row').length;
          const storesBtn = document.querySelector('#mllStoresToggle');
          storesBtn.click();
          const storesBody = document.querySelector('.mll-stores-body');
          const modes = [...document.querySelectorAll('.mll-mode')].map(e => e.textContent);
          const statBtns = document.querySelectorAll('[data-mll-snum]').length;
          document.querySelector('[data-mll-snum="3"]').click();
          const pickBar = document.querySelector('.mll-stat-pick');
          document.querySelector('[data-mll-pickaction="fixed"]').click();
          const fixedAfter = MLLottoGame.getOptions().fixed.slice();
          return { ok: true, cardText: card.textContent.replace(/\\s+/g, ' ').slice(0, 120), cmpRows, stores: !!storesBody, modes, statBtns,
                   pickBar: !!pickBar, fixedAfter, prize: card.querySelector('.mll-prize b').textContent };
        }""")
        R["mock"] = mock_ok
        ok_mock = (mock_ok.get("ok") and mock_ok.get("cmpRows", 0) >= 2 and mock_ok.get("stores") and "수동" in mock_ok.get("modes", []) and "자동" in mock_ok.get("modes", []) and "반자동" in mock_ok.get("modes", []) and mock_ok.get("statBtns") == 10 and mock_ok.get("pickBar") and 3 in mock_ok.get("fixedAfter", []))
        check("회차 카드 렌더 — 당첨번호·1등 당첨금/당첨자·내 최근 번호 대조·QR 티켓 등수·배출점(자동/수동/반자동)", bool(ok_mock), mock_ok)
        check("📊 통계 렌더 — HOT/COLD TOP5 각 5개 · 번호 탭 → 고정수 반영", mock_ok.get("statBtns") == 10 and 3 in mock_ok.get("fixedAfter", []), {"statBtns": mock_ok.get("statBtns"), "fixedAfter": mock_ok.get("fixedAfter")})
        await pg.evaluate("() => { document.querySelector('#mllLookBody').scrollTop = 0; }")
        await pg.screenshot(path=os.path.join(SHOTS, "lotto-look-mock.png"))
        await pg.evaluate("""() => { const M = MLLottoGame; M.setOptions({ fixed: [], exclude: [], count: 5, bonus: true }); const ui = M._test.ui();
          ui.look.data = null; ui.look.ticket = null; ui.look.stats = null; ui.look.round = null; document.querySelector('[data-mll-tab="draw"]').click(); }""")
        await pg.wait_for_timeout(200)

        # ── 17) 콘솔 에러 점검(외부/미배포 워커 네트워크 실패는 예상) ──
        net_con = [c for c in con if ("Failed to load resource" in c or "chartlive-proxy" in c or "ERR_" in c or "CORS" in c)]
        real_con = [c for c in con if c not in net_con]
        R["pageerrors"] = errs[:5]
        R["console_net"] = net_con[:6]
        R["console_other"] = real_con[:6]
        check("JS 예외(pageerror) 0", len(errs) == 0, errs[:3])
        check("콘솔 오류 — 조회 서버 네트워크 실패 외 0", len(real_con) == 0, real_con[:3])

        await pg.close()
        await ctx.close()

        # ── 18) PC 1280×800 ──
        ctx2 = await b.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1, locale="ko-KR")
        pg2 = await ctx2.new_page()
        errs2 = []
        pg2.on("pageerror", lambda e: errs2.append(str(e)[:200]))
        await pg2.goto(base, wait_until="domcontentloaded")
        await pg2.wait_for_timeout(300)
        await pg2.click("#openBtn")
        await pg2.wait_for_timeout(600)
        pc = await pg2.evaluate("""() => { const m = document.querySelector('#mllModal'), cv = document.querySelector('#mllCanvas');
          const r = m.getBoundingClientRect();
          return { w: Math.round(r.width), h: Math.round(r.height), left: Math.round(r.left), top: Math.round(r.top),
                   overflowX: m.scrollWidth - m.clientWidth, bodyOverflow: document.querySelector('#mllBody').scrollWidth - document.querySelector('#mllBody').clientWidth,
                   canvasCssW: Math.round(cv.getBoundingClientRect().width), vw: innerWidth, vh: innerHeight }; }""")
        check("PC 1280×800 — 모달 468px 센터 정렬 · 가로 넘침 0", pc["w"] == 468 and abs(pc["left"] + pc["w"] / 2 - 640) <= 2 and pc["overflowX"] <= 0 and pc["bodyOverflow"] <= 0, pc)
        await pg2.evaluate("() => { const M = MLLottoGame; M._test.fireEffect('wind'); }")
        await pg2.wait_for_timeout(250)
        await pg2.screenshot(path=os.path.join(SHOTS, "lotto-pc.png"))
        sets_pc = await pg2.evaluate("() => { const s = MLLottoGame.drawBatch(10); return s ? s.length : -1; }")
        await pg2.wait_for_timeout(500)
        await pg2.click("#mllMix")   # 스킵
        await wait_until(pg2, "() => !MLLottoGame.isBusy()", 8000, 120)
        pc_rows = await pg2.evaluate("() => ({ rows: document.querySelectorAll('#mllGames .mll-game').length, labels: [...document.querySelectorAll('.mll-game-lb')].map(e => e.textContent), busy: MLLottoGame.isBusy() })")
        check("PC drawBatch(10) → 10게임 라벨(1게임~10게임) · 스킵 정상", sets_pc == 10 and pc_rows["rows"] == 10 and pc_rows["labels"][0] == "1게임" and pc_rows["labels"][9] == "10게임" and not pc_rows["busy"], pc_rows)
        check("PC JS 예외 0", len(errs2) == 0, errs2[:2])
        await ctx2.close()
        await b.close()

    print("\n" + "=" * 60)
    print(f"RESULT  PASS {len(PASS)} · FAIL {len(FAIL)}")
    for f in FAIL:
        print("  FAIL:", f)
    print("R:", json.dumps(R.get("card", {}), ensure_ascii=False), json.dumps(R.get("modal_png", {}), ensure_ascii=False))
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""v4.12.32 검수 — 로또 기본 보너스 공 제외 · 히트맵 종목명 · 최신 리포트 노출(워커 v1.9.35) · '선물추종 (CFD)' 표기
                  + 시간외 라벨(애프터마켓) · 한눈에 보기 줄바꿈 · 단축 링크 4자리

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41232.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41232.py --live
"""
import asyncio
import base64
import functools
import http.server
import json
import os
import socketserver
import sys
import threading
import time
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8991
UA_M = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
SITE = "https://marketlive.kr"

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:500]) if detail != "" else ""))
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


def http_json(url, method="GET", body=None, headers=None, timeout=25):
    h = {"user-agent": UA_M, "accept": "application/json"}
    h.update(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["content-type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            try:
                return r.status, json.loads(raw.decode("utf-8", "replace"))
            except Exception:
                return r.status, raw[:200]
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            return e.code, None
    except Exception as e:
        return 0, {"error": str(e)}


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    w480 = read("v480_widgets.js")
    rpt = read("v483_report.js")
    lotto = read("ml_lotto_game.js")
    sw = read("sw.js")
    html = read("index.html")
    i18n = read("i18n-data.js")
    wk = read("worker/index.js")

    check("[정적] 버전 v4.12.32 — app/VERSION · v480 · v483 · sw(ml-v4.12.32) · index ?v=4.12.32 · html 잔여 없음",
          "const VERSION = 'v4.12.32'" in app and "const VERSION = '4.12.32'" in w480 and "var VERSION = '4.12.32'" in rpt
          and "const VERSION = 'ml-v4.12.32" in sw and "app.js?v=4.12.32" in html and "v=4.12.31" not in html
          and "v=4.12.31" not in read("en/index.html") and "v=4.12.31" not in read("ja/index.html") and "v=4.12.31" not in read("zh/index.html"))
    check("[정적] 워커 v1.9.35 / site 4.12.32 (/health · AI_PROMPT_VER)",
          "v: '1.9.35', site: '4.12.32'" in wk and "const AI_PROMPT_VER = '1.9.35'" in wk)

    # 1) 로또 — 기본 보너스 공 제외(토글 유지)
    check("[정적] 로또 기본 보너스 공 제외 — freshState bonus:false · sanitizeOpts o.bonus===true · 토글 버튼 aria-pressed=false 유지",
          "opts: { count: 5, bonus: false, fixed: [], exclude: [] }" in lotto
          and "bonus: o.bonus === true" in lotto
          and 'id="mllBonus" aria-pressed="false"' in lotto
          and "if (o.bonus && bag.length) bonus = bag.splice" in lotto)

    # 2) 히트맵 — 최소 8px · 말줄임 · 최소 2글자 폭 허용
    check("[정적] 히트맵 타일 — 최소 8px · 말줄임(ellipsis) · 최소글자폭 허용(이전 7.4px 임계값 제거)",
          "fs = Math.min(Math.max(fs, 8), 46, fitH);" in app and "fs = Math.min(Math.max(fs, 8), 44, fitH);" in app
          and "const showName = fs >= 8 && ih >= 10 && iw >= 8 * 0.98 * 2;" in app
          and "const showTk = fs >= 8 && ih >= 10 && iw >= 8 * 0.70 * 2.5;" in app
          and "const showName = showTk && iw >= nf * 0.96 * 2.5 && ih >= fs + nf + 1;" in app)
    css = read("styles.css")
    check("[정적] 히트맵 CSS — .ht-tk/.ht-pc text-overflow ellipsis",
          ".ht-tk{" in css and "text-overflow:ellipsis" in css.split(".ht-tk{")[1].split("}")[0]
          and "text-overflow:ellipsis" in css.split(".ht-pc{")[1].split("}")[0])

    # 3) 최신 리포트 — 8타임 에폭 통합 비교
    check("[정적] 워커 rptGuessSlot — 국장·미장 8타임 에폭 최대(rptLatestSlotCandidates)로 선택(국장 우선 로직 제거)",
          "function rptLatestSlotCandidates()" in wk
          and "const c = rptLatestSlotCandidates()[0];" in wk
          and "out.sort((a, b) => (b.epoch - a.epoch)" in wk
          and "const grid = constRr" not in wk)
    check("[정적] 워커 rptLatestReport — 최신 타임 3개 확인 + recent 최신 리포트 안전망",
          "for (const c of cands.slice(0, 3))" in wk and "최근 발행 이력에 실제로 남아 있는 가장 새 리포트" in wk)
    check("[정적] v483 리포트 — defaultTab 8타임 에폭 비교(rptSlotEpoch) · '최신' 캐시 건너뛰기 · 1분 자동 갱신 · 열 때 loadAuto",
          "function rptSlotEpoch(t, now)" in rpt and "var RPT_SLOT = {" in rpt
          and "if (state.tab === 'latest' && !state.date) delete state.cache[key];" in rpt
          and "setInterval(function () { if (!document.hidden) loadAuto(); }, 60e3);" in rpt
          and "loadAuto();   /* v4.12.32" in rpt)

    # 4) CFD 표기 통일
    check("[정적] app.js CFD 표기 — 배지 '선물추종·CFD' · 이름 '… 선물추종 (US TECH 100·CFD)' · CFD_TXT 선물추종 (CFD)",
          "it.cfd ? '선물추종·CFD'" in app and "'선물추종·CFD':'fut'" in app
          and "ko:'나스닥100 선물추종 (US TECH 100·CFD)'" in app and "ko:'S&P500 선물추종 (US 500·CFD)'" in app
          and "ML.t('인베스팅닷컴 선물추종 (CFD)')" in app and "return '선물추종 (CFD)';" in app
          and "return '선물추종 (CFD) · ' + marketState(it).label" in app)
    check("[정적] i18n — '인베스팅닷컴 선물추종 (CFD)' 4개국어 · 옛 '인베스팅닷컴 CFD 기준' 키 잔여 0",
          "['인베스팅닷컴 선물추종 (CFD)', 'Investing.com futures-tracking (CFD)'" in i18n
          and "인베스팅닷컴 CFD 기준" not in i18n)
    wk_bare = [l for l in wk.split("\n") if "CFD 기준" in l and "선물추종 (CFD) 기준" not in l and not l.strip().startswith(("/*", "*", "//"))]
    check("[정적] 워커 리포트 문구 — CFD 기준→선물추종 (CFD) · 미국 지수 선물추종 (CFD) · 미장 리포트 정의 라벨",
          "cfdLive:   () => rptBasis('선물추종 (CFD)', '선물추종 (CFD)', 'live')" in wk
          and "미국 지수 선물추종 (CFD)" in wk and "나스닥100 선물추종 (US TECH 100·CFD)" in wk
          and not wk_bare, wk_bare[:2])
    check("[정적] v483 — 옛 KV 리포트도 '선물추종 (CFD)'로 보이게 cfdKo/normalizeReport · 카드 제목 '미국 지수 선물추종 (CFD)'",
          "function cfdKo(s)" in rpt and "function normalizeReport(rep)" in rpt and "normalizeReport(j.report)" in rpt
          and "미국 지수 선물추종 (CFD)" in rpt)
    check("[정적] v480 용어사전 — 제목 'CFD' 유지 + 안내 문구에 '선물추종 (CFD)'",
          "n: 'CFD', d:" in w480 and "선물추종 (CFD)" in w480.split("n: 'CFD'")[1][:300])

    # 5) 시간외 라벨(애프터마켓) · 한눈에 보기 줄바꿈
    check("[정적] v483 시간외 라벨 — 지표 기준배지(e.blong/e.basis) 우선 · usclose 등 폴백 애프터마켓",
          "if (!extLabel && e.blong) extLabel = e.blong;" in rpt
          and "extLabel = (rep.type === 'usclose' || rep.type === 'us2' || rep.type === 'us1') ? '애프터마켓' : '프리마켓';" in rpt)
    check("[정적] v483 카드 한눈에 보기 — sumLines 3 (2줄 절단 제거)",
          rpt.count("sumLines: 3") >= 8 and "sumLines: 2, extMax: 3, evMax: 1" in rpt)

    # 6) 단축 링크 — KV 한도 소진 시에도 4자리
    check("[정적] 워커 shortSave — 재공유 KV 쓰기 0 · KV 실패 시 Edge+메모리 폴백(shortUrl 유지) · shortLookup 3단",
          "function shortLookup(env, code)" in wk and "async function shortStore(env, code, rec)" in wk
          and "if (reused && rec && rec.u === u && (rec.t || '') === out.t" in wk
          and "const store = await shortStore(env, code, out);" in wk
          and "const rec = await shortLookup(env, code);" in wk)
    check("[정적] 워커 intradaySnapshot KV 쓰기 30분 스로틀",
          "if (!curK || st.finAt || km % 30 < 5)" in wk)

    # 7) 로또 누끼 동적 캔버스
    check("[정적] 로또 HOSTCUT 동적 크기 — hostCutSync(videoWidth/2, videoHeight) → hostCutResize 상한 576×1024 · 포스터 해상도 동기화 · 고해상도 에셋 1152×1024",
          "function hostCutSync(v)" in lotto and "hostCutResize(vw / 2, vh);" in lotto
          and "Math.min(576, Math.max(64, Math.round(w)))" in lotto and "Math.min(1024, Math.max(64, Math.round(h)))" in lotto
          and "hostCutResize(im.naturalWidth || HOSTCUT.W, im.naturalHeight || HOSTCUT.H);" in lotto and "hostCutSync(v);" in lotto
          and os.path.getsize(os.path.join(ROOT, "assets", "luna-lotto-cutout.mp4")) > 900000
          and os.path.getsize(os.path.join(ROOT, "assets", "leo-lotto-cutout.mp4")) > 900000)
    return app


# ══════════════════════════ API 검사 ══════════════════════════
def api_checks(tag="api"):
    st, h = http_json(WORKER + "/health?x=" + str(int(time.time())))
    check(f"[{tag}] /health — v1.9.35 · site 4.12.32 · observability off(별도) · kv ok",
          st == 200 and h.get("v") == "1.9.35" and h.get("site") == "4.12.32" and h.get("kv") is True, h.get("v") if isinstance(h, dict) else h)

    st, j = http_json(WORKER + "/report/daily?type=latest&x=" + str(int(time.time())))
    rep = (j or {}).get("report") or {}
    check(f"[{tag}] /report/daily?type=latest — 지금 시각 기준 가장 최근 타임({j.get('type')} {j.get('date')})",
          st == 200 and j.get("ok") is True and rep.get("ok") is True, rep.get("generatedAt"))
    # recent 정렬 — 최신 타임이 맨 앞
    rec = (j or {}).get("recent") or []
    check(f"[{tag}] recent 정렬 — 최신 타임이 맨 앞({rec[0].get('type') if rec else '-'}) · 최신 리포트가 최신 타임과 일치",
          bool(rec) and rec[0].get("type") == j.get("type") and rec[0].get("date") == j.get("date"),
          rec[0].get("type") if rec else None)

    st, ju = http_json(WORKER + "/report/daily?type=uspre")
    ru = (ju or {}).get("report") or {}
    gen = ru.get("generatedAt", "")
    check(f"[{tag}] 미장 장전(uspre) 최신 발행본 — {ru.get('date')} · {gen} (12-22 22:30 KST 발행분 유지)",
          st == 200 and ju.get("ok") is True and ru.get("type") == "uspre" and ru.get("date"), gen)

    # 최신 리포트의 CFD 표기(옛 KV 리포트도 조회됨) — 새 워커 기준은 새 리포트부터
    labels = [m.get("label", "") for m in (rep.get("metrics") or [])]
    check(f"[{tag}] 리포트 지표 라벨 — 선물추종 표기({[x for x in labels if 'CFD' in x][:2]})",
          any("CFD" in x for x in labels) or not labels, labels[:3])

    # 단축 링크: POST /s → https://marketlive.kr/{4자리}
    st, s = http_json(WORKER + "/s", method="POST",
                      body={"url": "https://n.news.naver.com/mnews/article/016/0002740600", "title": "검수 기사", "img": "", "src": "헤럴드경제"},
                      headers={"origin": SITE})
    code = (s or {}).get("code", "")
    check(f"[{tag}] POST /s — shortUrl https://marketlive.kr/{code} (4자리 · store {s.get('store') if isinstance(s, dict) else '-'})",
          st == 200 and s.get("ok") is True and s.get("shortUrl", "").startswith("https://marketlive.kr/")
          and len(code) == 4 and "/s?u=" not in json.dumps(s), s if not isinstance(s, dict) else {k: s.get(k) for k in ("ok", "code", "store", "reused")})
    if code:
        # 사람 UA → 302 앱 딥링크 / 봇 UA → OG HTML
        req = urllib.request.Request(f"https://marketlive.kr/{code}?x={int(time.time())}", headers={"user-agent": UA_M})
        try:
            class NoRedir(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, *a, **k):
                    return None
            op = urllib.request.build_opener(NoRedir)
            try:
                r = op.open(req, timeout=20)
                codeh, loc = r.status, ""
            except urllib.error.HTTPError as e:
                codeh, loc = e.code, e.headers.get("Location", "")
        except Exception as e:
            codeh, loc = 0, str(e)
        check(f"[{tag}] https://marketlive.kr/{code} (사람 UA) → 302 앱 딥링크(?nav=news&article=)",
              codeh == 302 and ("nav=news&article=" in loc), f"{codeh} {loc[:90]}")
        stb, _ = http_json(f"https://marketlive.kr/{code}?x={int(time.time())}", headers={"user-agent": "kakaotalk-scrap/1.0"})
        check(f"[{tag}] https://marketlive.kr/{code} (카톡 봇 UA) → 200 OG HTML",
              stb == 200, stb)


# ══════════════════════════ 브라우저 검사 ══════════════════════════
HEAT_JS = """() => {
  const tiles=[...document.querySelectorAll('.ht-tile')];
  const out=tiles.map(t=>{const nm=t.querySelector('.ht-nm');const tk=t.querySelector('.ht-tk');const pc=t.querySelector('.ht-pc');const r=t.getBoundingClientRect();
    const over=[...t.children].some(c=>{const cr=c.getBoundingClientRect(); return cr.right>r.right+0.6||cr.bottom>r.bottom+0.6||cr.left<r.left-0.6||cr.top<r.top-0.6;});
    return {hasName:!!nm, hasTk:!!tk, hasPct:!!pc, fs: nm?parseFloat(nm.style.fontSize||'0'):0, over};
  });
  return {n:out.length, withName:out.filter(x=>x.hasName).length,
    withAny:out.filter(x=>x.hasName||x.hasTk||x.hasPct).length,
    noLabel:out.filter(x=>!x.hasName&&!x.hasTk&&!x.hasPct).length,
    over:out.filter(x=>x.over).length,
    minNameFs: Math.min(...out.filter(x=>x.hasName).map(x=>x.fs).concat([99])),
    maxNameFs: Math.max(...out.filter(x=>x.hasName).map(x=>x.fs).concat([0]))};
}"""


async def run_page_checks(p, base, tag, live=False, shots=False):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(base, wait_until="load")
    await pg.wait_for_timeout(3500)

    v = await pg.evaluate("() => ({ ver: (document.querySelector('#verLine') || {}).textContent || '', V: (typeof VERSION === 'string' ? VERSION : '') })")
    check(f"[{tag}] 배포 버전 v4.12.32 — verLine '{v['ver']}' · VERSION '{v['V']}'", "4.12.32" in v["ver"] and v["V"] == "v4.12.32", v)

    # ── 1) 로또: 기본 보너스 공 꺼짐 · 켜면 기억 ──
    await pg.evaluate("() => { try { localStorage.removeItem('ml_lotto_game_v1'); } catch (_) {} }")
    await pg.evaluate("() => window.openLottoGame()")
    await pg.wait_for_timeout(900)
    l0 = await pg.evaluate("""() => { const b=document.querySelector('#mllBonus'); const m=document.querySelector('#mllModal');
      return { open: MLLottoGame.isOpen(), hasBtn: !!b, on: !!(b && b.classList.contains('on')), pressed: b && b.getAttribute('aria-pressed'),
        opts: MLLottoGame.getOptions(), txt: m ? m.innerText.replace(/\\s+/g,' ').slice(0,120) : '' }; }""")
    # 고해상도 누끼(1152×1024 SBS) → HOSTCUT 캔버스 576×1024 동적 동기화
    await pg.wait_for_timeout(1500)
    hc = await pg.evaluate("() => { const h = MLLottoGame._test.hostcut(); const v = document.querySelector('#mllLunaVid'); return { W: h.W, H: h.H, vw: v ? v.videoWidth : 0, vh: v ? v.videoHeight : 0, rs: v ? v.readyState : 0 }; }")
    check(f"[{tag}] 🎱 누끼 영상·캔버스 1:1 해상도 — video {hc['vw']}×{hc['vh']} → HOSTCUT {hc['W']}×{hc['H']}",
          hc["vw"] == 1152 and hc["vh"] == 1024 and hc["W"] == 576 and hc["H"] == 1024, hc)
    check(f"[{tag}] 🎱 로또 첫 진입 — 보너스 공 포함 토글 꺼짐(on={l0['on']} · aria-pressed={l0['pressed']}) · opts.bonus={l0['opts'].get('bonus')}",
          l0["open"] and l0["hasBtn"] and l0["on"] is False and l0["pressed"] == "false" and l0["opts"].get("bonus") is False, l0["opts"])
    if shots:
        await pg.screenshot(path=os.path.join(OUT, "v41232-live-lotto.png"))
    d1 = await pg.evaluate("() => { const s = MLLottoGame.drawBatch(1); return { nums: s[0].numbers, len: s[0].numbers.length, bonus: s[0].bonus }; }")
    check(f"[{tag}] 🎱 기본 추첨 — 6구만 · bonus null ({d1['nums']})", d1["len"] == 6 and d1["bonus"] is None, d1)
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => { const m=document.querySelector('#mllMix'); if (m) m.click(); }")
    await pg.wait_for_timeout(2200)
    res1 = await pg.evaluate("() => { const r=document.querySelector('#mllRes'); return { balls: r.querySelectorAll('.mll-ball').length, plus: r.querySelectorAll('.mll-plus').length, txt: r.innerText.replace(/\\s+/g,' ').slice(0,80) }; }")
    check(f"[{tag}] 🎱 추첨 결과 — 공 6개 · 보너스 없음", res1["balls"] == 6 and res1["plus"] == 0, res1)
    # 토글 켜기 → 기억
    await pg.evaluate("() => document.querySelector('#mllBonus').click()")
    await pg.wait_for_timeout(300)
    d2 = await pg.evaluate("() => { const s = MLLottoGame.drawBatch(1); const o = MLLottoGame.getOptions(); return { len: s[0].numbers.length, bonus: s[0].bonus, on: document.querySelector('#mllBonus').classList.contains('on'), opt: o.bonus }; }")
    await pg.wait_for_timeout(2200)
    await pg.evaluate("() => { const m=document.querySelector('#mllMix'); if (m) m.click(); }")
    await pg.wait_for_timeout(2200)
    res2 = await pg.evaluate("() => { const r=document.querySelector('#mllRes'); return { balls: r.querySelectorAll('.mll-ball').length, plus: r.querySelectorAll('.mll-plus').length }; }")
    check(f"[{tag}] 🎱 토글 켬 — on={d2['on']} · bonus={d2['bonus']} · 결과 공 {res2['balls']}개(+{res2['plus']})",
          d2["on"] is True and d2["opt"] is True and d2["bonus"] is not None and res2["balls"] >= 6)
    st2 = await pg.evaluate("() => JSON.parse(localStorage.getItem('ml_lotto_game_v1') || '{}').opts || {}")
    check(f"[{tag}] 🎱 켠 상태 localStorage 저장(기억 유지) opts.bonus={st2.get('bonus')}", st2.get("bonus") is True)
    await pg.evaluate("() => { try { MLLottoGame.close(); } catch (_) {} try { localStorage.removeItem('ml_lotto_game_v1'); } catch (_) {} }")
    await pg.wait_for_timeout(300)

    # ── 2) 날씨 — 9개 도시 동일 스타일(창원 전용 강조 0) ──
    await pg.evaluate("() => { const c=document.querySelector('#wxChip'); if (c) c.click(); }")
    try:
        await pg.wait_for_function("() => document.querySelectorAll('.wxpin').length >= 9", timeout=12000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    wx = await pg.evaluate("""() => { const pins=[...document.querySelectorAll('.wxpin')]; const st=pins.map(p=>{const c=getComputedStyle(p); const b=p.querySelector('b'); return c.borderColor+'|'+c.backgroundColor+'|'+c.fontSize+'|'+(b?getComputedStyle(b).color:'');});
      const sums=[...document.querySelectorAll('.wxsum-i')].map(e=>getComputedStyle(e).borderColor+'|'+getComputedStyle(e).backgroundColor);
      return { n:pins.length, cities:pins.map(p=>p.dataset.city), uniq:[...new Set(st)], nSum:sums.length, sumsUniq:[...new Set(sums)], cast:(document.querySelector('#wxCast')||{}).innerText||'' }; }""")
    check(f"[{tag}] 🌤️ 날씨 팝업 — 9개 도시 · 핀/요약 스타일 완전 동일(창원 전용 강조 0)",
          wx["n"] == 9 and "창원" in wx["cities"] and len(wx["uniq"]) == 1 and len(wx["sumsUniq"]) == 1 and wx["nSum"] == 9, wx["uniq"])
    if shots:
        await pg.screenshot(path=os.path.join(OUT, "v41232-live-weather.png"))
    await pg.evaluate("() => { const o=document.querySelector('#mlWxModal'); if (o) o.remove(); }")

    # ── 3) 히트맵 — 종목명 최소 8px·말줄임·많이 ──
    for mkt in ("kr", "us"):
        await pg.evaluate("(m) => { openHeat(m); }", mkt)
        try:
            await pg.wait_for_function("() => document.querySelectorAll('.ht-tile').length > 20", timeout=25000)
        except Exception:
            pass
        await pg.wait_for_timeout(700)
        h = await pg.evaluate(HEAT_JS)
        if mkt == "kr":
            check(f"[{tag}] 🗺️ 국장 히트맵 — 144타일 중 종목명 {h['withName']}개(이전 47) · 8px 이상 · 타일 밖 삐짐 0",
                  h["n"] == 144 and h["withName"] >= 100 and h["minNameFs"] >= 8 and h["over"] == 0, h)
            if shots:
                await pg.screenshot(path=os.path.join(OUT, "v41232-live-heatmap-kr.png"))
        else:
            check(f"[{tag}] 🗺️ 미장 히트맵 — {h['n']}타일 · 이름 {h['withName']}개(이전 20) · 라벨 {h['withAny']}개 · 타일 밖 삐짐 0",
                  h["n"] >= 130 and h["withName"] >= 90 and h["withAny"] >= 110 and h["over"] == 0, h)
        await pg.evaluate("() => closeHeat()")
        await pg.wait_for_timeout(250)

    # ── 4) 최신 리포트 — 홈 배너 + 모달 + 공유 카드 ──
    ban = await pg.evaluate("""() => { const b=document.querySelector('#reportBanner'); return b ? { txt: b.innerText.replace(/\\s+/g,' ').slice(0,160), badge: (document.querySelector('#reportBannerBadge')||{}).textContent||'', at: document.querySelector('#reportBannerBadge') ? (document.querySelector('#reportBannerBadge').getAttribute('data-t')||'') : '' } : null; }""")
    check(f"[{tag}] 📰 홈 리포트 배너 — 최신 리포트 노출 ({ban['badge'] if ban else '-'})", bool(ban) and len(ban["txt"]) > 10, ban and ban["txt"][:60])
    # 최신 타임 선택 로직 — 8타임 에폭 비교(일부러 22:35 KST 등 고정 시각으로 검증): 12-22(화) 22:35 KST → uspre 가 '최신'
    sim = await pg.evaluate("""() => { const S = ML_V483._test; const T = ['pre','noon','pm','close','uspre','us1','us2','usclose']; const cases = [
        ['2026-12-22T22:35:00+09:00', 'uspre'], ['2026-12-22T23:55:00+09:00', 'uspre'], ['2026-12-23T00:30:00+09:00', 'uspre'],
        ['2026-12-23T02:00:00+09:00', 'us1'], ['2026-12-23T05:00:00+09:00', 'us2'], ['2026-12-23T06:20:00+09:00', 'usclose'],
        ['2026-12-23T07:30:00+09:00', 'usclose'], ['2026-12-23T08:30:00+09:00', 'pre'], ['2026-12-23T11:35:00+09:00', 'noon'],
        ['2026-12-23T13:40:00+09:00', 'pm'], ['2026-12-23T15:55:00+09:00', 'close'], ['2026-12-23T22:35:00+09:00', 'uspre'],
        ['2026-12-26T12:00:00+09:00', 'usclose'] ];
      return cases.map(c => { const now = Date.parse(c[0]); let best = '', be = -1;
        for (const t of T) { const e = S.rptSlotEpoch(t, now); if (e > be) { be = e; best = t; } }
        return { at: c[0].slice(5,16), want: c[1], got: best, ok: best === c[1] }; }); }""")
    check(f"[{tag}] 📰 최신 타임 로직 — 22:35 KST 는 uspre(미장 장전) · 07:30 usclose · 08:30 pre · 주말 usclose — {sum(1 for x in sim if x['ok'])}/{len(sim)}",
          all(x["ok"] for x in sim), [x for x in sim if not x["ok"]][:4])
    await pg.evaluate("() => ML_V483.open('latest','')")
    await pg.wait_for_timeout(2500)
    rp = await pg.evaluate("""() => { const st=ML_V483.state; const r=(st.cur||{}).report||{}; const t=(document.querySelector('#reportBody')||{}).innerText||'';
      return { type:r.type, date:r.date, gen:r.generatedAt, hasCp:t.includes('선물추종 (CFD)'), oldCfd:(t.match(/CFD 기준|CFD 실시간/g)||[]).length, len:t.length }; }""")
    LABELS = {"pre": "국장 장전", "noon": "국장 오전", "pm": "국장 오후", "close": "국장 마감",
              "uspre": "미장 장전", "us1": "미장 전반", "us2": "미장 후반", "usclose": "미장 마감"}
    check(f"[{tag}] 📰 리포트 모달 '최신' — {rp['type']} {rp['date']} · '선물추종 (CFD)' {rp['hasCp']} · 옛 'CFD 기준' {rp['oldCfd']}건 · 배너 '{ban['badge'] if ban else '-'}' 와 일치",
          rp["type"] in LABELS and bool(ban) and LABELS[rp["type"]] in ban["badge"] and rp["len"] > 100 and rp["oldCfd"] == 0 and rp["hasCp"],
          rp)
    if shots:
        await pg.screenshot(path=os.path.join(OUT, "v41232-live-report.png"))
    card = await pg.evaluate("""() => {
      try { const cvs=ML_V483._test.buildCardCanvases(ML_V483.state.cur.report); const c=cvs[0]; const pg=cvs._pages[0];
        const texts=pg.ops.filter(o=>o.k==='t').map(o=>o.t).join(' | ');
        const rich=pg.ops.filter(o=>o.k==='r').map(o=>o.t);
        return { w:c.width, h:c.height, cfg:pg.cfg, hasAfter:texts.includes('애프터마켓'), hasPre06:texts.includes('프리마켓 06:10'),
          richDots: rich.filter(x=>x.includes('…')).length, texts: texts.slice(0, 2000), png: c.toDataURL('image/png') };
      } catch(e) { return { err: String(e) }; } }""")
    if "err" not in card:
        check(f"[{tag}] 📰 공유 카드 — 시간외 헤더 애프터마켓(프리마켓 06:10 오표시 0) · 한눈에 보기 3줄(sumLines={card['cfg'].get('sumLines')}) · '…' 잘림 {card['richDots']}건 · 높이 {card['h']}",
              card["hasAfter"] is True and card["hasPre06"] is False and card["cfg"].get("sumLines") == 3 and card["richDots"] == 0 and card["h"] <= 1900,
              card["texts"][:120])
        if shots:
            open(os.path.join(OUT, "v41232-live-report-card.png"), "wb").write(base64.b64decode(card["png"].split(",")[1]))
    else:
        check(f"[{tag}] 📰 공유 카드 생성", False, card)
    await pg.evaluate("() => ML_V483.close()")
    await pg.wait_for_timeout(200)

    check(f"[{tag}] JS 예외 0", not errs, errs[:3])
    await ctx.close()
    await b.close()


async def main():
    live = "--live" in sys.argv
    static_checks()
    api_checks("api")
    httpd = serve(ROOT)
    base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        await run_page_checks(p, base, "local", live=False, shots=False)
        if live:
            await run_page_checks(p, "https://marketlive.kr/index.html", "live", live=True, shots=True)
    httpd.shutdown()
    print(f"\n===== v4.12.32 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    rep = os.path.join(OUT, "v41232-live-report.json" if live else "v41232-local-report.json")
    with open(rep, "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "mode": "live" if live else "local"},
                  f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

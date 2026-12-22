#!/usr/bin/env python3
"""v4.12.31 검수 (시안 파트 — 로또 제외) — 📊 AI 공유 카드 투자자별 매매동향 + 📈 세부 다중 추세선

  ① 공유 PNG — 국장 종목(src nstk)만 📊 투자자별 매매동향 섹션(3열 요약 카드 개인 골드·외국인 레드·기관 블루
     + 연속 순매수/순매도 뱃지 + 최근 5거래일 미니 표 + 외인 보유)이 AI 기술적 차트 아래·AI 핵심 코멘트 위에 배치.
     미장(nvda)·코인(btc)은 깔끔하게 생략. 공유 직전 ensureStkFlow()로 데이터 보장.
  ② 투자자별 연속일 단일 소스 — AI 핵심 코멘트의 '외국인 N일 연속 순매도'가 공유 카드 뱃지와 같은
     한투 KIS 일별 매매동향(STK_TREND) 최대 14거래일 기준으로 계산.
  ③ aiTechData 세부 다중 추세선(trendExtra) — 최근 10~177봉 스윙 고점(하락 저항·k<0)·스윙 저점(상승 지지·k>0)
     2점+ · 꼬리 0.8%/몸통 0.2% 관통 이하 · ±2.5% 중복 제거 · 시작 피벗당 1선 · 장기/중기/단기/핵심 선 유지
     · 부제 '... 추세선 (N개) · 지지/저항' · 얇은 반투명 파선(1.15~1.3px, alpha 0.56~0.74).
  ④ 4개국어 — 새 문구(최근 5거래일·연속 순매수/순매도 뱃지·추세선 N개 부제) 영어 모드 한글 0.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41231.py
  (로컬 서버 + 실데이터 · git push 없음)
"""
import asyncio
import base64
import functools
import http.server
import io
import json
import os
import re
import socketserver
import sys
import threading
import time

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8995
UA_M = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:600]) if detail != "" else ""))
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


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    i18n = read("i18n-data.js")

    src = app[app.index("const trendExtra = (() => {"):app.index("/* 지지·저항 후보 — 최근 60봉의")] \
        if "const trendExtra = (() => {" in app else ""
    check("[정적] aiTechData — trendExtra 추출(10~177봉·XTOL 1.2%·XBRK 0.8%·XBODY 0.2%·XDUP 2.5%·XFAN 1)",
          "const XTOL = 0.012, XBRK = 0.008, XBODY = 0.002, XMIN = 10, XMAX = 177, XDUP = 0.025, XFAN = 1;" in src
          and "kind === 'hi' ? !(kk < -1e-9) : !(kk > 1e-9)" in src
          and "touches.length < 2" in src and "sameLine(c, m, XDUP)" in src
          and "mains.some(m => m.kind === kind && sameLine(c, m, XDUP))" in src
          and "ac >= XFAN" in src, len(src))
    check("[정적] aiTechData 반환 — 기존 trendLong/trendMid/trendShort/trendKey 유지 + trendExtra 추가",
          "return { win, lo, hi, ma20, ma60, prof, poc, sup, res, last, trendLong, trendMid, trendShort, trendKey, trendExtra };" in app)
    check("[정적] 부제 — aiTechLineCount + '... 추세선 (N개) · 지지/저항' 4가지",
          "function aiTechLineCount(tech)" in app and "const suf = n ? ` (${n}개)` : '';" in app
          and "`장기·중기·핵심·단기 추세선${suf} · 지지/저항`" in app
          and "`장기·핵심·단기 추세선${suf} · 지지/저항`" in app
          and "`장기·중기·단기 추세선${suf} · 지지/저항`" in app
          and "`장기·단기 추세선${suf} · 지지/저항`" in app)
    draw = app[app.index("const te = Array.isArray(tech.trendExtra)"):app.index("if (tl) { drawTrend(tl.hi, longCol")]
    check("[정적] aiTechDraw — 세부 추세선 얇은 반투명 파선(1.15~1.3px · alpha 0.56~0.74) + 작은 터치 점 · 핵심선보다 먼저(아래 위계)",
          "ctx.lineWidth = L.span >= 40 ? 1.3 : 1.15;" in draw and "L.broken ? 0.56 : 0.74" in draw
          and "ctx.setLineDash([3, 2.6]);" in draw and "ctx.arc(xOf(s.i), yOf(s.p), 1.6" in draw
          and "const col = L.kind === 'hi' ? keyHiCol : keyLoCol;" in draw)
    check("[정적] AI 기술적 차트 그리기 호출 순서 — 세부(trendExtra) → 장기 → 중기 → 단기 → 핵심",
          app.index("const te = Array.isArray(tech.trendExtra)") < app.index("if (tl) { drawTrend(tl.hi")
          < app.index("if (tk) {\n    if (tk.hi) { drawTrend(tk.hi, keyHiCol"))

    # ── 투자자별 매매동향 공유 섹션 ──
    for fn in ("stkFlowRows(it)", "stkFlowStreak(rows, key)", "ensureStkFlow(it)", "capFlowInfo(it)", "capFlowStreakTxt(st)"):
        check(f"[정적] {fn} 정의", f"function {fn} {{" in app or f"async function {fn} {{" in app)
    cap = app[app.index("function capAiImage() {"):app.index("async function doAiShare() {")]
    check("[정적] capAiImage — 국장(nstk)만 flow · 높이 계산(gapFlow) · 차트 아래/핵심 코멘트 위 섹션",
          "const flow = capFlowInfo(it);" in cap
          and "const gapFlow = flow ? (4 + 18 + 8 + CAP_FLOW.cardH + 6 + flow.boxH + 10) : 0;" in cap
          and "const H = Math.round(headH + scaleH + itemsH + gapTech + gapFlow + gapCore + gapFoot);" in cap
          and cap.index("if (flow) {") < cap.index("/* 💡 AI 핵심 코멘트 — 4줄 */"))
    check("[정적] 공유 섹션 문구 — 📊 투자자별 매매동향 · 최근 5거래일 · 외인 보유 · 일자 · 장중 잠정/장마감/종가 · 주",
          "ctx.fillText(T('📊 투자자별 매매동향'), pad, y);" in cap
          and "ctx.fillText(T('최근 5거래일'), tx0, tbY + F.boxTop + 9);" in cap
          and "`${T('외인 보유')} ${flow.hold.toFixed(2)}%${hd}`" in cap
          and "ctx.fillText(T('일자'), tx0, hdY);" in cap
          and "const intraday = last.d === today && (phase === 'open' || phase === 'pre');" in app
          and "const status = intraday ? '장중 잠정' : (last.d === today ? '장마감' : '종가');" in app)
    check("[정적] 3열 요약 카드 — 개인 골드/외국인 레드/기관 블루(trp/trf/tro) · 5거래일 미니 표(최신일 굵게)",
          "[['p', '개인', 'trp'], ['f', '외국인', 'trf'], ['o', '기관', 'tro']]" in app
          and "const cw = (inner - F.gap * 2) / 3, cH = F.cardH;" in cap
          and "const day5 = rows.slice(0, 5);" in app
          and "capF(ctx, 9, ri === 0 ? 800 : 700); ctx.fillStyle = ri === 0 ? th.tx : th.tx2;" in cap)
    check("[정적] doAiShare — 공유 직전 ensureStkFlow(3.5s 타임아웃, 실패하면 섹션만 생략)",
          "try { await withTimeout(ensureStkFlow(AI.res.it), 3500, '투자자별 매매동향'); } catch (_) {}" in app)
    check("[정적] 연속일 단일 소스 — aiValuation 이 STK_TREND(최대 14거래일)을 네이버 5일치보다 우선",
          "const streakSrc = (stkRows && stkRows.length > (f.deal || []).length) ? stkRows : (f.deal || []);" in app
          and "fStreak: aiDealStreak(streakSrc, 'f'), oStreak: aiDealStreak(streakSrc, 'o')" in app)

    # ── i18n ──
    check("[정적] i18n — '최근 5거래일' 4개국어 · 부제 (N개) 4패턴 · 연속 순매수/순매도 뱃지 패턴",
          "['최근 5거래일', 'Last 5 sessions', '近5个交易日', '直近5営業日']" in i18n
          and i18n.count("추세선 \\\\((\\\\d+)개\\\\) · 지지/저항$") == 4
          and "['^(\\\\d+)일 연속 순매수$'" in i18n and "['^(\\\\d+)일 연속 순매도$'" in i18n
          and "['^1일 순매수$'" in i18n and "['^1일 순매도$'" in i18n)
    return app


# ══════════════════════════ 동적 검사 ══════════════════════════
ANALYZE = """() => {
  const t = AI.res.tech || {};
  const W = t.win ? t.win.length : 0;
  return {
    id: AI.res.it.id, src: AI.res.it.src, name: nm(AI.res.it), W,
    lo: t.lo, hi: t.hi, last: t.last,
    cap: aiTechCaption(t), count: aiTechLineCount(t),
    main: (() => {
      const out = [];
      for (const ch of [t.trendLong, t.trendMid, t.trendShort]) {
        if (!ch) continue;
        if (ch.hi && ch.useHi !== false) out.push(Object.assign({ kind: 'hi', from: 'ch' }, ch.hi));
        if (ch.lo && ch.useLo !== false) out.push(Object.assign({ kind: 'lo', from: 'ch' }, ch.lo));
      }
      if (t.trendKey) { if (t.trendKey.hi) out.push(Object.assign({ kind: 'hi', from: 'key' }, t.trendKey.hi));
        if (t.trendKey.lo) out.push(Object.assign({ kind: 'lo', from: 'key' }, t.trendKey.lo)); }
      return out.map(L => ({ kind: L.kind, from: L.from, i1: L.i1, p1: L.p1, i2: L.i2, p2: L.p2, k: L.k, broken: !!L.broken, breakI: L.breakI }));
    })(),
    hasLong: !!t.trendLong, hasShort: !!t.trendShort,
    extra: (t.trendExtra || []).map(L => ({ kind: L.kind, i1: L.i1, p1: L.p1, i2: L.i2, p2: L.p2, k: L.k, span: L.span,
      touches: (L.touches || []).map(s => ({ i: s.i, p: s.p })), nTouches: L.nTouches, broken: !!L.broken, breakI: L.breakI })),
    win: (t.win || []).map(c => ({ o: c.o, h: c.h, l: c.l, c: c.c })),
    flow: (() => { const f = capFlowInfo(AI.res.it); if (!f) return null;
      return { status: f.status, hold: isNaN(f.hold) ? null : f.hold, holdDay: f.holdDay,
        last: f.last, rowsAll: f.rows.map(r => ({ d: r.d, p: r.p, f: r.f, o: r.o })),
        day5: f.day5.map(r => ({ d: r.d, p: r.p, f: r.f, o: r.o })),
        inv: f.inv.map(x => ({ k: x.k, label: x.label, val: isNaN(x.val) ? null : x.val, streak: x.streak, txt: capFlowStreakTxt(x.streak) })) };
    })(),
    core: aiCoreComment(AI.res).lines.map(l => l.t),
    fStreak: AI.res.val.fStreak, oStreak: AI.res.val.oStreak,
  };
}"""


def line_at(L, i):
    return L["p1"] + L["k"] * (i - L["i1"])


def end_of(L):
    return L["breakI"] if (L["broken"] and L["breakI"] >= 0) else None


def same_line(a, b, pct, W):
    ea = end_of(a) if end_of(a) is not None else W - 1
    eb = end_of(b) if end_of(b) is not None else W - 1
    x0 = max(a["i1"], b["i1"]); x1 = min(ea, eb)
    if x1 < x0:
        return False
    a0, b0 = line_at(a, x0), line_at(b, x0)
    a1, b1 = line_at(a, x1), line_at(b, x1)
    if min(a0, b0, a1, b1) <= 0:
        return False
    return abs(a0 - b0) <= pct * min(a0, b0) and abs(a1 - b1) <= pct * min(a1, b1)


async def run_stock(p, base, tag, sid, label, setup_js, shot_name):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(base, wait_until="load")
    await pg.wait_for_timeout(4000)
    await pg.evaluate(setup_js)
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => document.querySelector('#aiRun').click()")
    ok = False
    for _ in range(60):
        await pg.wait_for_timeout(1000)
        if await pg.evaluate("() => !!(typeof AI !== 'undefined' && AI.res && !AI.busy)"):
            ok = True
            break
    if not check(f"[{tag}·{label}] AI 분석 완료", ok):
        await ctx.close(); await b.close(); return
    await pg.evaluate("async () => { if (AI.res.it.src === 'nstk') { try { await withTimeout(ensureStkFlow(AI.res.it), 5000, 'f'); } catch (_) {} } }")
    info = await pg.evaluate(ANALYZE)
    W = info["W"]
    ex = info["extra"]

    # ── ① 세부 다중 추세선 ──
    check(f"[{tag}·{label}] 세부 다중 추세선 {len(ex)}개 (장기/단기 채널 유지) · 부제 '{info['cap']}'",
          info["hasLong"] and info["hasShort"] and len(ex) >= 2, [e["kind"] for e in ex])
    ok_kind = all((e["k"] < 0 if e["kind"] == "hi" else e["k"] > 0) for e in ex)
    check(f"[{tag}·{label}] 방향 — 고점 하락 저항(k<0) / 저점 상승 지지(k>0)", ok_kind)
    ok_span = all(10 <= e["span"] <= 177 and e["i1"] >= W - 1 - 177 for e in ex)
    check(f"[{tag}·{label}] 구간 — span 10~177봉 · 창 {W}봉 안", ok_span, [(e["span"]) for e in ex])
    ok_touch = all(len(e["touches"]) >= 2 for e in ex)
    check(f"[{tag}·{label}] 터치 2점+ — {[len(e['touches']) for e in ex]}", ok_touch)
    # 관통 검사 (첫 터치~마지막 터치)
    ok_pen = True; pen_det = []
    for e in ex:
        if e["kind"] == "hi":
            mxw = max(info["win"][i]["h"] / line_at(e, i) - 1 for i in range(e["i1"], e["i2"] + 1))
            mxb = max(info["win"][i]["c"] / line_at(e, i) - 1 for i in range(e["i1"], e["i2"] + 1))
        else:
            mxw = max(1 - info["win"][i]["l"] / line_at(e, i) for i in range(e["i1"], e["i2"] + 1))
            mxb = max(1 - info["win"][i]["c"] / line_at(e, i) for i in range(e["i1"], e["i2"] + 1))
        if mxw > 0.008 + 1e-9 or mxb > 0.002 + 1e-9:
            ok_pen = False; pen_det.append((e["kind"], e["i1"], e["i2"], round(mxw * 100, 3), round(mxb * 100, 3)))
    check(f"[{tag}·{label}] 관통 필터 — 꼬리 ≤0.8% · 몸통(종가) ≤0.2%", ok_pen, pen_det[:4])
    ok_brk = all((not e["broken"]) or (e["i2"] < e["breakI"] < W) for e in ex)
    check(f"[{tag}·{label}] 돌파/이탈 — broken 은 마지막 터치 뒤 breakI 에서 멈춤", ok_brk, [(e["kind"], e["i2"], e["breakI"]) for e in ex if e["broken"]])
    # 중복 검사
    dup_ext = [(a["i1"], b["i1"]) for i, a in enumerate(ex) for b in ex[i + 1:]
               if a["kind"] == b["kind"] and same_line(a, b, 0.025, W)]
    dup_main = [(e["kind"], e["i1"], m["i1"]) for e in ex for m in info["main"]
                if m["kind"] == e["kind"] and same_line(e, m, 0.025, W)]
    check(f"[{tag}·{label}] 중복 제거 — 세부끼리 ±2.5% 겹침 0 · 장기/중기/단기/핵심 선과 겹침 0",
          not dup_ext and not dup_main, {"ext": dup_ext[:4], "main": dup_main[:4]})
    # 시작 피벗 팬 1선 제한
    from collections import Counter
    fan = Counter((e["kind"], e["i1"]) for e in ex)
    check(f"[{tag}·{label}] 팬 제한 — 같은 시작 피벗당 세부 추세선 1개", max(fan.values()) <= 1, dict(fan))
    # 부제 카운트 일치
    m = re.search(r"\((\d+)개\) · 지지/저항$", info["cap"])
    check(f"[{tag}·{label}] 부제 개수 — '('{m.group(1) if m else '-'}개)' == aiTechLineCount {info['count']} = 장기/단기/핵심 + 세부 {len(ex)}",
          bool(m) and int(m.group(1)) == info["count"] and info["count"] >= len(ex) + 2)

    # ── ② 투자자별 매매동향 ──
    flow = info["flow"]
    if info["src"] == "nstk":
        if check(f"[{tag}·{label}] 투자자별 매매동향 데이터 — 최근 5거래일 {len(flow['day5']) if flow else 0}행 · 상태 {flow['status'] if flow else '-'}",
                 bool(flow) and len(flow["day5"]) == 5):
            last = flow["last"]; d5 = flow["day5"]
            check(f"[{tag}·{label}] 최신일 값 일치 — 세부 {d5[0]['d']} == 전체 최신 {last['d']} · 개인 {flow['inv'][0]['val']}",
                  d5[0]["d"] == last["d"] and flow["inv"][0]["val"] == last["p"] and flow["inv"][1]["val"] == last["f"] and flow["inv"][2]["val"] == last["o"])
            check(f"[{tag}·{label}] 색 규칙 — 개인 trp · 외국인 trf · 기관 tro · 라벨",
                  [x["label"] for x in flow["inv"]] == ["개인", "외국인", "기관"])
            # 연속일 검증 — rowsAll 에서 직접 계산한 값과 뱃지가 일치
            ok_st = True; st_det = []
            for x, key in zip(flow["inv"], ("p", "f", "o")):
                vals = [r[key] for r in flow["rowsAll"] if r[key] is not None]
                exp = None
                if vals and vals[0] != 0:
                    neg = vals[0] < 0; n = 0
                    for v in vals:
                        if v == 0 or (v < 0) != neg: break
                        n += 1
                    exp = (n, "sell" if neg else "buy")
                st = x["streak"]
                got = (st["n"], st["dir"]) if st else None
                st_det.append((x["k"], got, x["txt"]))
                ok_st = ok_st and got == exp
                if st:
                    want = (f"{st['n']}일 연속 " if st["n"] >= 2 else "1일 ") + ("순매수" if st["dir"] == "buy" else "순매도")
                    ok_st = ok_st and x["txt"] == want
            check(f"[{tag}·{label}] 연속 순매수/순매도 뱃지 — 행에서 계산한 연속일과 일치 · 문구 {st_det}", ok_st)
            # 핵심 코멘트 수급 줄과 같은 숫자
            fs, os_ = info["fStreak"], info["oStreak"]
            core2 = info["core"][1]
            ok_c = True
            if fs:
                ok_c = ok_c and (f"외국인 {fs['n']}일" in core2)
            if os_:
                ok_c = ok_c and (f"기관 {os_['n']}일" in core2)
            if flow["inv"][1]["streak"]:
                ok_c = ok_c and flow["inv"][1]["streak"]["n"] == fs["n"]
            if flow["inv"][2]["streak"]:
                ok_c = ok_c and flow["inv"][2]["streak"]["n"] == os_["n"]
            check(f"[{tag}·{label}] 핵심 코멘트↔뱃지 연속일 일치 — 외국인 {fs['n'] if fs else '-'}일 · 기관 {os_['n'] if os_ else '-'}일", ok_c, core2[:120])
            check(f"[{tag}·{label}] 외인 보유 — {flow['hold']}% ({flow['holdDay']})",
                  flow["hold"] is None or (flow["hold"] > 0 and len(flow["holdDay"]) == 8))
    else:
        check(f"[{tag}·{label}] 미장·코인 — 투자자별 매매동향 섹션 생략(capFlowInfo null)", flow is None)

    # ── ③ 공유 PNG ──
    res = await pg.evaluate("""() => { try { const o = capAiImage(); if (!o) return null;
      return { w: o.cv.width, h: o.cv.height, url: o.cv.toDataURL('image/png') }; } catch (e) { return { err: String(e) }; } }""")
    if check(f"[{tag}·{label}] capAiImage() 생성", bool(res and res.get("url")), res and res.get("err")):
        raw = base64.b64decode(res["url"].split(",", 1)[1])
        im = Image.open(io.BytesIO(raw))
        if info["src"] == "nstk":
            check(f"[{tag}·{label}] 공유 PNG — {im.size[0]}×{im.size[1]}px (세로 {im.size[1]} ≥ 5500 · 매매동향 섹션 포함)",
                  im.size[0] == 2160 and im.size[1] >= 5500 and res["h"] == im.size[1], [res["w"], res["h"]])
        else:
            check(f"[{tag}·{label}] 공유 PNG — {im.size[0]}×{im.size[1]}px (매매동향 없음 → 세로 < 5300)",
                  im.size[0] == 2160 and im.size[1] < 5300, [res["w"], res["h"]])
        if shot_name:
            im.save(os.path.join(OUT, shot_name))
    check(f"[{tag}·{label}] JS 예외 0", not errs, errs[:3])
    await ctx.close(); await b.close()


async def en_check(p, base, tag):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="en-US", user_agent=UA_M)
    pg = await ctx.new_page()
    await pg.goto(base + "?lang=en", wait_until="load")
    await pg.wait_for_timeout(3500)
    out = await pg.evaluate("""() => {
      const T = ML.t;
      const keys = ['📊 투자자별 매매동향', '투자자별 매매동향', '최근 5거래일', '외인 보유', '일자', '장마감', '장중 잠정', '종가', '주', '개인', '외국인', '기관'];
      const caps = ['장기·중기·핵심·단기 추세선 (11개) · 지지/저항', '장기·핵심·단기 추세선 (13개) · 지지/저항',
                    '장기·중기·단기 추세선 (5개) · 지지/저항', '장기·단기 추세선 (4개) · 지지/저항'];
      const st = ['8일 연속 순매도', '2일 연속 순매수', '1일 순매수', '1일 순매도'];
      return { lang: ML.lang(), k: keys.map(k => [k, T(k)]), c: caps.map(s => [s, T(s)]), s: st.map(s => [s, T(s)]) };
    }""")
    allv = out["k"] + out["c"] + out["s"]
    bad = [x for x in allv if re.search(r"[가-힣]", x[1])]
    check(f"[{tag}] 영어 모드 — 새 문구 {len(allv)}개 한글 0", out["lang"] == "en" and not bad, bad[:4])
    check(f"[{tag}] 영어 부제 — '{out['c'][1][1]}'", "(13)" in out["c"][1][1] and "trend lines" in out["c"][1][1])
    await ctx.close(); await b.close()



# ══════════════════════ v4.12.31 정식 통합 — 정적 검사 ══════════════════════
def static_v41231():
    app = read("app.js"); i18n = read("i18n-data.js"); idx = read("index.html"); sw = read("sw.js")
    wk = read("worker/index.js"); w480 = read("v480_widgets.js"); vr = read("v483_report.js"); lot = read("ml_lotto_game.js")
    about = read("about.html"); priv = read("privacy.html"); man = read("manifest.json"); mw = read("manifest.webmanifest")
    en = read("en/index.html"); ja = read("ja/index.html"); zh = read("zh/index.html"); css = read("styles.css")
    check("[정적] 버전 v4.12.31 — app.js VERSION · HTML/manifest ?v=4.12.31 · 4.12.30 잔재 0",
          "const VERSION = 'v4.12.31';" in app and "?v=4.12.31" in idx and "4.12.30" not in idx and "4.12.30" not in en
          and "4.12.30" not in ja and "4.12.30" not in zh and "4.12.30" not in about and "4.12.30" not in priv
          and "4.12.30" not in man and "4.12.30" not in mw and "4.12.31" in about and "4.12.31" in priv and "4.12.31" in man)
    check("[정적] sw.js — ml-v4.12.31 · v4.12.31 체인지로그 · SHELL 에 ml_lotto_game.js + 로또 에셋",
          "const VERSION = 'ml-v4.12.31';" in sw and "* v4.12.31:" in sw and "'./ml_lotto_game.js'" in sw
          and all(x in sw for x in ("'./assets/lotto-b-frame.webp'", "'./assets/luna-lotto-cutout.mp4'", "'./assets/leo-lotto-cutout.mp4'")))
    check("[정적] v480_widgets.js — VERSION 4.12.31 · NOTICE_LATEST 4.12.31 · NOTICES 맨 위 v4.12.31 4개국어",
          "const VERSION = '4.12.31';" in w480 and "const NOTICE_LATEST = '4.12.31';" in w480
          and 'ver: "v4.12.31"' in w480 and 'ver: "v4.12.30"' in w480 and w480.index('ver: "v4.12.31"') < w480.index('ver: "v4.12.30"'))
    check("[정적] v483_report.js — VERSION 4.12.31 · 국장 마감 '평일 15:50' (15:40 잔재 0)",
          "var VERSION = '4.12.31';" in vr and "at: '평일 15:50'" in vr and "평일 15:40" not in vr)
    check("[정적] index.html — ml_lotto_game.js?v=4.12.31 defer · 🎱 로또 번호 뽑기",
          '<script src="ml_lotto_game.js?v=4.12.31" defer></script>' in idx and '로또 번호 뽑기' in idx)
    check("[정적] 개미놀이터 미니게임 3종 — 🎱 로또 카드(mgLottoBtn.wide) → openLottoGame() · 4개국어 키",
          all(x in w480 for x in ('id="mgLottoBtn"', 'w480-mg-item wide', "window.openLottoGame()", "mgLottoTtl:", "mgLottoSub:"))
          and "['로또 번호 뽑기', 'Lotto number draw', '彩票号码抽取', '로토番号抽選']".replace('로토', 'ロト') in w480
          and ".w480-mg-item.wide" in read("v480_widgets.css"))
    check("[정적] ml_lotto_game.js — '미배포 대기' 문구 제거(v4.12.30 약속 0) · 실패 안내문 교체",
          "4.12.30" not in lot and "개통" not in lot and "지난 회차를 불러오지 못했어요" in lot and "통계를 불러오지 못했어요" in lot)
    check("[정적] 워커 v1.9.34 · site 4.12.31 · feats 'lotto' · /lotto 라우트 · AI_PROMPT_VER 1.9.34",
          "v: '1.9.34', site: '4.12.31'" in wk and "'lotto'" in wk and "p === '/lotto'" in wk
          and "const AI_PROMPT_VER = '1.9.34';" in wk and all(x in wk for x in ("lottoLatestRow", "lottoStats", "lottoStores", "lotto_stats_v1")))
    lblock = wk.split("v1.9.34 · 🎱 로또 6/45", 1)[1].split("/* ── v4.9.5", 1)[0] if "v1.9.34 · 🎱 로또 6/45" in wk else ""
    check("[정적] 워커 /lotto — 동행복권 2026 JSON(/lt645/… · selectLtWnShp.do) · Edge Cache 캐시(6h/3분·통계 12h) · KV 0",
          "/lt645/selectPstLt645Info.do" in lblock and "/lt645/selectPstLt645InfoNew.do" in lblock
          and "/wnprchsplcsrch/selectLtWnShp.do" in lblock and "function lottoCacheTtl" in lblock
          and "cachedJSON('lotto_stats_v1'" in wk and "cachedJSON(key, ttl" in wk and "KIS_KV" not in lblock and "env." not in lblock)
    check("[정적] ① 코인 이상값 — 검색 경고 띄(coinAnomWarnHtml) · 전역 검색 경고(anom-sec · r-warn) · 상세 강화(d-anom) · 김프 제외(kimp-off)",
          all(x in app for x in ("function coinAnomWarnHtml", 'id="coinWarnWrap"', 'class="r-warn"', "kimp kimp-off",
                                 "function anomWarnHtml", "순위와 김치프리미엄 계산에서 제외")) and ".anom-sec{" in css and ".r-warn{" in css)
    check("[정적] ② 수급 '잠정' — TR_STAB(5분 안정 시 확정 · 값 변하면 리셋) · i18n 잠정/잠정치/마감 잠정 4개국어 · 리포트 수급 출처/시각(flowTag · src · at)",
          all(x in app for x in ("TR_STAB_KEY", "TR_STAB_MS = 5 * 60 * 1000", "function trFinalSettled", "function trStabNote",
                                 "trFinalSettled(key) ? '' : ` · ${T('잠정')}`", "T(trFinalSettled(key) ? '확정치' : '잠정치')"))
          and "['잠정', 'provisional', '暂定', '暫定']" in i18n and "['잠정치', 'provisional', '暂定值', '暫定値']" in i18n
          and "['마감 잠정', 'close (provisional)', '收盘暂定', '引け暫定']" in i18n
          and "const flowTag" in wk and "src: '네이버 금융·한투 KIS'" in wk)
    check("[정적] ③ 국장 마감 리포트 15:50 — RPT_TYPES close kr 15*60+50 · 폴백 15:50 · close-1550 · 매크로 발행시각 통일(rptKstLabel(nowMs, nowMs) · lnow)",
          "kr: 15 * 60 + 50, at: '평일 15:50'" in wk and "close-1540" not in wk and "평일 15:40" not in wk and "15:40 기준" not in wk
          and "close-1550" in wk and "15:50 기준 ·" in wk and "meta.kr != null ? meta.kr : 15 * 60 + 50" in wk and "d.kr != null ? d.kr : 15 * 60 + 50" in wk
          and "rptKstLabel(nowMs, nowMs) : rptDateMD(o.t, true)" in wk and "rptKstLabel(lnow, lnow) : rptDateMD(o.t, true)" in wk)
    check("[정적] ④ 한강 수온 결측(0.0℃) — 워커 temp<=0 throw · 위젯 temp>0 만 표시 · 실패 시 '–'",
          "if (!isFinite(temp) || temp <= 0) throw new Error('no temperature');" in wk
          and "num(pre.temp) > 0" in w480 and "if (isNum(temp) && temp > 0) return" in w480 and "if (!isNum(temp) || temp <= 0) throw new Error('수온 없음');" in w480
          and "hgTemp.textContent = '–';" in w480)
    check("[정적] ⑤ ETF 괴리율 라벨 — 목록 행 숫자 앞 '괴리율' + CSS(.etf-dis i)",
          '<i>괴리율</i>' in app and ".etf-dis i{" in css)
    check("[정적] 국장 시장 배지 — krxMktMap/krMktOf/krMktLabel/krApplyMasterMarkets · badgeCls KOSPI/KOSDAQ · openKrx/ensureKrItem 마스터 우선",
          all(x in app for x in ("function krxMktMap", "function krMktOf", "function krMktLabel", "function krApplyMasterMarkets",
                                 "KOSPI:'kr', KOSDAQ:'kosdaq'", "const mk = krMktOf(code);", "const codeTxt = [it.tk || it.id, krMktLabel(it)")))


# ══════════════════════ v4.12.31 정식 통합 — 동적 검사 ══════════════════════
async def firsttap_check(p, base, tag):
    """🐛 종목 차트 첫 터치 1회에 열리고 유지 — 합성 click(고스트 클릭)이 #backdrop 에 떨어져도 안 닫힘."""
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(base, wait_until="load"); await pg.wait_for_timeout(3500)
    res = {}
    for scene in ("market", "watch"):
        await pg.evaluate("(s) => { try { closeSheet(); } catch(_){} try { setNav('market'); state.tab = (s === 'watch' ? 'watch' : state.tab); selectTab(s === 'watch' ? 'watch' : 'kospi'); } catch(_){} }", scene)
        await pg.wait_for_timeout(900)
        box = await pg.evaluate("() => { const el = document.querySelector('#list .row[data-id]'); if (!el) return null; const r = el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, id: el.dataset.id }; }")
        if not box:
            res[scene] = {"miss": True}; continue
        await pg.touchscreen.tap(box["x"], box["y"])
        await pg.wait_for_timeout(120)
        st0 = await pg.evaluate("() => ({ open: sheetOpen })")
        await pg.wait_for_timeout(800)
        st1 = await pg.evaluate("() => ({ open: sheetOpen, cls: document.querySelector('#sheet').className, bd: document.querySelector('#backdrop').className, name: (document.querySelector('#sheetScroll .d-name b') || {}).textContent || '', canvas: !!document.querySelector('#sheetScroll canvas') })")
        res[scene] = {"id": box["id"], "st0": st0, "st1": st1}
    await pg.evaluate("() => { const bd = document.querySelector('#backdrop'); if (bd && sheetOpen) bd.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, isPrimary: true, pointerType: 'touch' })); }")
    await pg.wait_for_timeout(150)
    closed = await pg.evaluate("() => !sheetOpen")
    ok = all((not res[s].get("miss")) and res[s]["st0"]["open"] and res[s]["st1"]["open"] and "open" in res[s]["st1"]["cls"] for s in ("market", "watch")) and closed
    check(f"[{tag}] 🐛 종목 차트 첫 터치 1회 — 시장·관심종목 첫 탭에 시트 열림 유지(800ms) · backdrop pointerdown 닫힘 · JS 예외 0",
          ok and not errs, {"res": res, "closed": closed, "errs": errs[:2]})
    await ctx.close(); await b.close()


async def market_label_check(p, base, tag):
    """🇰🇷 국장 KOSPI/KOSDAQ 배지 — 마스터(data/krx.json) 단일 소스로 프리셋·검색·목록·앱 내부 모두 정확."""
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(base, wait_until="load"); await pg.wait_for_timeout(4200)
    out = await pg.evaluate("""() => {
      const want = { '005930': 'KOSPI', '000660': 'KOSPI', '007660': 'KOSPI', '086520': 'KOSDAQ', '196170': 'KOSDAQ', '141080': 'KOSDAQ' };
      const got = {}; Object.keys(want).forEach(c => { got[c] = krMktOf(c); });
      const badPreset = ITEMS.filter(it => it.src === 'nstk' && it.cat !== 'etf' && (it.badge !== 'KOSPI' && it.badge !== 'KOSDAQ')).map(it => it.tk + ':' + it.badge);
      // 마스터 전수 점검 — KS/KQ/ETF 외 값 0
      const badMaster = (state.krx || []).filter(r => !r[2] || !['KS', 'KQ', 'ETF'].includes(r[2])).length;
      // 검색으로 연 종목(kx:) — ensureKrItem 과 같은 경로
      openKrx('007660', '이수페타시스');
      const kx = state.custom['kx:007660'] || {};
      const it2 = ensureKrItem('196170', '알테오젠', 'KOSPI', '');
      // 목록용 ensureKrItem 이 잘못된 market 을 받아도 마스터가 이긴다
      const it3 = ensureKrItem('007660', '이수페타시스', 'KOSDAQ', '');
      // 검색 결과 행 배지
      const row = searchRowCatalog(it3).match(/class="badge[^"]*">([^<]+)</);
      return { got, want, krxLen: (state.krx || []).length, badPreset, badMaster, kxBadge: kx.badge || '', kxLabel: krMktLabel(kx),
               alt: it2.badge, it3: it3.badge, rowBadge: row ? row[1] : '', sheetOpenAfter: sheetOpen };
    }""")
    await pg.wait_for_timeout(500)
    sheet = await pg.evaluate("""() => { const n = document.querySelector('#sheetScroll .d-name'); const bd = n ? n.querySelector('.badge') : null; return { open: sheetOpen, badge: bd ? bd.textContent : '', cls: bd ? bd.className : '' }; }""")
    ok_samples = all(out["got"].get(c) == v for c, v in out["want"].items())
    check(f"[{tag}] 🇰🇷 국장 시장 배지 샘플 6종 — 005930/000660/007660 KOSPI · 086520/196170/141080 KOSDAQ",
          ok_samples, out["got"])
    check(f"[{tag}] 국장 배지 누락 0 — 프리셋 ITEMS 전부 KOSPI/KOSDAQ({len(out['badPreset'])}건 오류) · 마스터 {out['krxLen']}종 이상값 0",
          not out["badPreset"] and out["badMaster"] == 0 and out["krxLen"] >= 4300, {"badPreset": out["badPreset"][:5], "badMaster": out["badMaster"]})
    check(f"[{tag}] 검색·상세·목록 경로 — openKrx('007660')={out['kxBadge']} · ensureKrItem(196170,잘못된 KOSPI 입력)={out['alt']} · ensureKrItem(007660,잘못된 KOSDAQ)={out['it3']} · 행 배지 {out['rowBadge']} · 시트 헤더 {sheet['badge']}",
          out["kxBadge"] == "KOSPI" and out["kxLabel"] == "KOSPI" and out["alt"] == "KOSDAQ" and out["it3"] == "KOSPI"
          and out["rowBadge"] == "KOSPI" and sheet["open"] and sheet["badge"] == "KOSPI" and "kr" in sheet["cls"], {"sheet": sheet})
    check(f"[{tag}] 시장 배지 검사 JS 예외 0", not errs, errs[:2])
    await ctx.close(); await b.close()


async def flow_provisional_check(p, base, tag):
    """② 수급 잠정/확정 — 마감 직후 값 변동 중엔 '잠정', 5분 안정 후 '확정'."""
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(base, wait_until="load"); await pg.wait_for_timeout(4500)
    # 흐름 데이터가 올 때까지 (홈 카드)
    try:
        await pg.wait_for_function("() => !!(MKT_TREND && MKT_TREND.data && (MKT_TREND.rows.kospi || []).length && trLatest('kospi'))", timeout=15000)
    except Exception:
        pass
    out = await pg.evaluate("""() => {
      const R = {};
      MKT_TREND.view = 'today'; MKT_TREND.sel = 'kospi';
      for (const k of ['kospi', 'kosdaq', 'fut']) delete TR_STAB[k];
      const v = trLatest('kospi') || {};
      R.final = !!v.final;
      R.capFresh = trBigCaption('kospi');
      // 값이 방금 관찰됨(변동 중) → 잠정
      R.settledFresh = trFinalSettled('kospi');
      R.bannerFresh = trViewBanner({ view: 'today', intra: 1, fut: 0, final: 1, settled: 0 });
      R.bannerSettled = trViewBanner({ view: 'today', intra: 1, fut: 0, final: 1, settled: 1 });
      // 5분 이상 그대로 → 확정
      if (TR_STAB.kospi) { TR_STAB.kospi.at = Date.now() - (TR_STAB_MS + 5000); }
      R.settledAged = trFinalSettled('kospi');
      R.capAged = trBigCaption('kospi');
      // 값이 또 바뀌면 → 다시 잠정으로 리셋
      if (TR_STAB.kospi && v) trStabNote('kospi', { d: v.d, p: (v.p || 0) + 1, f: v.f, o: v.o });
      R.settledAfterChange = trFinalSettled('kospi');
      R.capAfterChange = trBigCaption('kospi');
      return R;
    }""")
    ok = (out["final"] and out["settledFresh"] is False and "잠정" in out["capFresh"] and "마감 잠정" in out["bannerFresh"]
          and "장마감 확정" in out["bannerSettled"] and out["settledAged"] is True and "잠정" not in out["capAged"]
          and "장마감" in out["capAged"] and out["settledAfterChange"] is False and "잠정" in out["capAfterChange"])
    check(f"[{tag}] ② 수급 잠정/확정 — 마감 직후 변동 중 '잠정' → 5분 안정 '확정' → 또 변하면 다시 '잠정'", ok, out)
    check(f"[{tag}] 수급 잠정 검사 JS 예외 0", not errs, errs[:2])
    await ctx.close(); await b.close()


async def coin_anom_check(p, base, tag):
    """① 코인 이상값 — 검색 경고·상세 강화·김프 제외·순위 제외."""
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(base, wait_until="load"); await pg.wait_for_timeout(4200)
    out = await pg.evaluate("""() => {
      const coins = (typeof allItems === 'function' ? allItems() : ITEMS).filter(x => x.cat === 'coin');
      const it = coins.find(x => x.id === 'btc') || coins[0];
      const saved = JSON.parse(JSON.stringify(state.quotes[it.id] || {}));
      state.quotes[it.id] = Object.assign({}, state.quotes[it.id] || {}, { p: 999999999, pc: 47.5, c: 1, t: Date.now() });
      const a = anomOf(it, state.quotes[it.id]);
      // 1) 기본 순위(검색어 없음)에서 제외
      state.tab = 'coin'; coinView.q = ''; coinView.sort = 'value';
      const inRank = coinViewRows().some(x => x.id === it.id);
      // 2) 코인 검색에선 표시 + 경고 띄
      coinView.q = it.ko || it.tk || '비트';
      renderList();
      const warn = document.querySelector('#coinWarn');
      const warnTxt = warn ? warn.innerText.replace(/\\s+/g, ' ') : '';
      const rowHasAnom = !!document.querySelector('#coinRows .row.is-anom, #coinRows .r-anom, #coinRows .anom');
      // 3) 전역 검색 결과 경고
      const html = searchRowCatalog(it);
      const gWarn = /anom-sec|r-warn/.test(html) && /가격 검증 중|교차|괴리|급등|이상/.test(html);
      // 4) 상세 — 김프 계산 제외 + 경고 강화
      coinView.q = ''; renderList();
      openSheet(it.id);
      const sh = document.querySelector('#sheetScroll');
      const kimpOff = !!(sh && sh.querySelector('.kimp-off'));
      const kimpOn = !!(sh && sh.querySelector('.kimp:not(.kimp-off)'));
      const dAnom = !!(sh && sh.querySelector('.d-anom'));
      const dTxt = sh ? (sh.querySelector('.d-anom') || {}).innerText || '' : '';
      // 복원
      state.quotes[it.id] = saved; renderList();
      return { id: it.id, anomShort: a ? anomShort(a) : null, inRank, warnTxt, rowHasAnom, gWarn, kimpOff, kimpOn, dAnom, dTxt: dTxt.slice(0, 260),
               afterClearAnom: anomOf(it, saved) ? anomShort(anomOf(it, saved)) : null };
    }""")
    ok = (bool(out["anomShort"]) and not out["inRank"] and "가격 검증 중" in out["warnTxt"] and out["rowHasAnom"] and out["gWarn"]
          and out["kimpOff"] and not out["kimpOn"] and out["dAnom"] and "김치프리미엄 계산에서 제외" in out["dTxt"])
    check(f"[{tag}] ① 코인 이상값 — 순위 제외 · 검색 경고 띄 · 상세 경고 강화 · 김치프리미엄 계산 제외", ok, out)
    check(f"[{tag}] 코인 이상값 검사 JS 예외 0", not errs, errs[:2])
    await ctx.close(); await b.close()


async def etf_label_check(p, base, tag):
    """⑤ ETF 괴리율 라벨."""
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(base, wait_until="load"); await pg.wait_for_timeout(3800)
    await pg.evaluate("() => { try { setNav('market'); selectTab('etf'); } catch (_) {} }")
    try:
        await pg.wait_for_function("() => document.querySelectorAll('#list .etf-dis').length > 0", timeout=15000)
    except Exception:
        pass
    out = await pg.evaluate("""() => {
      const els = Array.from(document.querySelectorAll('#list .etf-dis'));
      return { n: els.length, sample: els.slice(0, 3).map(e => e.innerText.replace(/\\s+/g, ' ')), labels: els.filter(e => /괴리율/.test(e.innerText)).length,
               row: els[0] ? (els[0].closest('.row') || {}).innerText.replace(/\\s+/g, ' ').slice(0, 90) : '' };
    }""")
    check(f"[{tag}] ⑤ ETF 괴리율 라벨 — 목록 행 {out['n']}개 중 {out['labels']}개에 '괴리율' 표시",
          out["n"] > 0 and out["labels"] == out["n"], {"sample": out["sample"], "row": out["row"]})
    check(f"[{tag}] ETF 라벨 검사 JS 예외 0", not errs, errs[:2])
    await ctx.close(); await b.close()


async def lotto_arcade_check(p, base, tag, want_live=True):
    """🎱 개미놀이터 로또 카드 · 모달 · /lotto 실데이터."""
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(base, wait_until="load"); await pg.wait_for_timeout(4200)
    await pg.evaluate("() => { try { setNav('extra'); } catch (_) {} const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(1300)
    arc = await pg.evaluate("""() => {
      const root = document.querySelector('.w480-mg'); if (!root) return { miss: true };
      const btns = Array.from(root.querySelectorAll('.w480-mg-item')).map(b => ({ id: b.id, txt: b.innerText.replace(/\\n/g, ' | '), w: Math.round(b.getBoundingClientRect().width) }));
      const card = root.getBoundingClientRect();
      const over = Array.from(root.querySelectorAll('.w480-mg-item')).some(b => { const r = b.getBoundingClientRect(); return r.right > card.right + 1 || r.left < card.left - 1; });
      const hscroll = document.querySelector('#main').scrollWidth > document.querySelector('#main').clientWidth + 1;
      return { btns, over, hscroll, open: typeof window.openLottoGame, api: !!(window.MLLottoGame && window.MLLottoGame.isOpen), mg: typeof window.MLLottoGame };
    }""")
    ok0 = (not arc.get("miss")) and len(arc.get("btns", [])) == 3 and arc["btns"][2]["id"] == "mgLottoBtn" \
        and "로또 번호 뽑기" in arc["btns"][2]["txt"] and arc["open"] == "function" and not arc["over"] and not arc["hscroll"]
    check(f"[{tag}] 🎱 개미놀이터 미니게임 카드 3종 — 3번째 '로또 번호 뽑기' 한 줄 전체 · 390px 넘침 0 · openLottoGame() 연결", ok0, arc)

    await pg.evaluate("() => document.querySelector('#mgLottoBtn').click()")
    try:
        await pg.wait_for_function("() => document.querySelector('#mllModal') && !document.querySelector('#mllModal').hidden && !getComputedStyle(document.querySelector('#mllModal')).display.match(/none/)", timeout=8000)
    except Exception:
        pass
    await pg.wait_for_timeout(900)
    m0 = await pg.evaluate("""() => { const m = document.querySelector('#mllModal'); if (!m) return { miss: true };
      const r = m.getBoundingClientRect();
      return { open: !m.hidden, isOpen: window.MLLottoGame.isOpen(), w: Math.round(r.width), vw: window.innerWidth, txt: m.innerText.replace(/\\s+/g, ' ').slice(0, 90) }; }""")
    check(f"[{tag}] 🎱 로또 모달 열림 — 개미놀이터 카드 클릭 1회 · 390px 안 · MLLottoGame.isOpen", m0.get("open") and m0.get("isOpen") and m0.get("w", 9999) <= m0.get("vw", 0), m0)

    # 지난 번호 탭 → 자동 최신 회차(/lotto/latest) → 회차 조회(/lotto?round=)
    await pg.evaluate("() => document.querySelector('[data-mll-tab=\"look\"]').click()")
    await pg.wait_for_timeout(600)
    if want_live:
        try:
            await pg.wait_for_function("() => { const r = document.querySelector('#mllLookRes'); return !!r && (!!r.querySelector('.mll-card') || /불러오지 못했어요/.test(r.innerText)); }", timeout=15000)
        except Exception:
            pass
        await pg.wait_for_timeout(600)
        look = await pg.evaluate("""() => { const res = document.querySelector('#mllLookRes');
          const card = res ? res.querySelector('.mll-card') : null;
          const balls = card ? card.querySelectorAll('.mll-ball').length : 0;
          const txt = res ? res.innerText.replace(/\\s+/g, ' ').slice(0, 160) : '';
          return { card: !!card, balls, txt, round: (document.querySelector('#mllLookRound') || {}).value || '' }; }""")
        check(f"[{tag}] 🎱 지난 번호 탭 — 자동 최신 회차 실데이터(당첨번호 {look['balls']}구 · 카드 · 입력칸 회차 {look['round']})",
              look["card"] and look["balls"] >= 7 and "제 " in look["txt"], look)
        await pg.fill("#mllLookRound", "1146")
        await pg.click("#mllLookGo")
        try:
            await pg.wait_for_function("() => { const r = document.querySelector('#mllLookRes'); return !!r && /1146/.test(r.innerText) && !!r.querySelector('.mll-card'); }", timeout=12000)
        except Exception:
            pass
        await pg.wait_for_timeout(400)
        l2 = await pg.evaluate("""() => { const res = document.querySelector('#mllLookRes'); const card = res ? res.querySelector('.mll-card') : null;
          return { card: !!card, balls: card ? card.querySelectorAll('.mll-ball').length : 0, txt: res ? res.innerText.replace(/\\s+/g, ' ').slice(0, 120) : '' }; }""")
        check(f"[{tag}] 🎱 회차 조회(1146) — /lotto?round=1146 카드(당첨번호 {l2['balls']}구) · 2024.11.16", l2["card"] and l2["balls"] >= 7 and "1146" in l2["txt"] and "2024" in l2["txt"], l2)
        # 통계 버튼
        await pg.evaluate("() => { const b = document.querySelector('[data-mll-statload]'); if (b) b.click(); }")
        try:
            await pg.wait_for_function("() => document.querySelectorAll('#mllLookStats .mll-stat, #mllLookStats [data-mll-stat]').length >= 4 || /HOT|최다/.test(document.querySelector('#mllLookStats').innerText)", timeout=12000)
        except Exception:
            pass
        await pg.wait_for_timeout(500)
        st = await pg.evaluate("() => { const s = document.querySelector('#mllLookStats'); return { txt: s ? s.innerText.replace(/\\s+/g, ' ').slice(0, 120) : '', n: s ? s.querySelectorAll('button').length : 0 }; }")
        check(f"[{tag}] 🎱 통계 — HOT/COLD TOP 5 렌더(버튼 {st['n']}개)", ("HOT" in st["txt"] or "최다" in st["txt"]) and st["n"] >= 8, st)
    # 닫기 → 모달 닫힘 확인
    await pg.evaluate("() => { try { MLLottoGame.close(); } catch (_) {} }")
    await pg.wait_for_timeout(400)
    closed = await pg.evaluate("() => !MLLottoGame.isOpen()")
    check(f"[{tag}] 🎱 모달 닫기 동작", closed, closed)
    check(f"[{tag}] 로또 연동 JS 예외 0", not errs, errs[:3])
    await ctx.close(); await b.close()


async def live_v41231(p):
    tag = "live"
    base = "https://marketlive.kr/index.html"
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    await pg.goto(base, wait_until="load"); await pg.wait_for_timeout(4500)
    v = await pg.evaluate("() => ({ ver: (document.querySelector('#verLine') || {}).textContent || '', app: (typeof VERSION === 'string' ? VERSION : '') })")
    check(f"[live] 배포 버전 v4.12.31 — verLine '{v['ver']}'", "4.12.31" in v["ver"], v)
    await ctx.close(); await b.close()
    await firsttap_check(p, base, tag)
    await market_label_check(p, base, tag)
    await flow_provisional_check(p, base, tag)
    await coin_anom_check(p, base, tag)
    await etf_label_check(p, base, tag)
    await lotto_arcade_check(p, base, tag, True)



async def main():
    live = "--live" in sys.argv
    static_checks()
    static_v41231()
    httpd = serve(ROOT)
    base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        await run_stock(p, base, "local", "samsung", "삼성전자", "() => { selectTab('stk'); openSheet('samsung'); }",
                        "v41231-verify-samsung-share.png")
        await run_stock(p, base, "local", "isu", "이수페타시스",
                        "() => { ensureKrItem('007660','이수페타시스','KOSPI',''); selectTab('stk'); openSheet('kr_007660'); }",
                        "v41231-verify-isu-share.png")
        await run_stock(p, base, "local", "nvda", "엔비디아", "() => { selectTab('stk'); openSheet('nvda'); }", None)
        await en_check(p, base, "local")
        await firsttap_check(p, base, "local")
        await market_label_check(p, base, "local")
        await flow_provisional_check(p, base, "local")
        await coin_anom_check(p, base, "local")
        await etf_label_check(p, base, "local")
        await lotto_arcade_check(p, base, "local", True)
        if live:
            await live_v41231(p)
    httpd.shutdown()
    print(f"\n===== v4.12.31 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    rep = os.path.join(OUT, "v41231-live-report.json" if live else "v41231-local-report.json")
    with open(rep, "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "mode": "live" if live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

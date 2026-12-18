#!/usr/bin/env python3
"""v4.8.23 검수 — 🌙 선물 주간/야간/해외 탭 · 야간 미결제(ΔOI) 수급 · 해외 CFTC COT · 가격 차트 세션 토글 · 알림 허용 토스트 · 아이콘 개편.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4823_night_cftc.py --mock   # 로컬·결정형
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4823_night_cftc.py         # 라이브 실측

검수 항목
  1) 버전·정적 — app.js v4.8.23 · index.html ?v=4.8.23 · sw.js ml-v4.8.23(문법 포함) · manifest · 새 아이콘 5종 기준
  2) 워커 결정형(브라우저 JS 엔진에서 worker/index.js 그대로 실행 · Date/fetch/KV 가짜)
     - futNightWindow/세션 날짜: 평일 18:00~익일 06:00 · 금요일 밤→토요일 새벽 · 월요일 새벽 휴장 · 주말
     - futNightRegime: 4국면 + flat
     - futNightUpdate: 5분 버킷 누적 · 같은 버킷 55초 스로틀 · ΔP/ΔOI·국면 계산 · 자정 넘어 m 연속 · 창 밖/실패 시 안 씀
     - futNightView: 야간장 밖이면 직전 세션 KV(live:false)
     - cftcCOT: 3종목 × 12주 · 순포지션(Long-Short) · KV cftc_cot_v1 6시간 캐시 · 실패 시 직전 KV 유지
  3) 프론트 결정형(mock) — 홈 선물 [주간/야간/해외] 전환 · 야간 4국면 배지/대기/직전 세션 · CFTC 칩·기준일·차트 ·
     선물 상세 시트 야간/해외 탭 · 가격 차트 [주간/야간/전체] 토글(sess 파라미터) ·
     [data-perm] granted/denied/unsupported 각각 토스트 표시
  4) 라이브 실측(390×844 모바일 + 1440×900 데스크톱) — v4.8.23 · 야간 실데이터 · CFTC 실데이터 · 차트 세션 토글 · JS 예외 0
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
import threading
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse, parse_qs

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
KST = timezone(timedelta(hours=9))
PORT = 8798

PASS, FAIL = [], []
T0 = time.time()
R = {}


def kst_ms(y, m, d, hh, mm, ss=0):
    return int(datetime(y, m, d, hh, mm, ss, tzinfo=KST).timestamp() * 1000)


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
    return ok


# ── 워커 결정형 하네스 ────────────────────────────────────────────────────
PRELUDE = r"""
const RealDate = Date;
const clock = { now: fixed };
class MockDate extends RealDate {
  constructor(...a) { if (a.length === 0) super(MockDate.now()); else super(...a); }
  static now() { return clock.now; }
}
function kvFactory(init) {
  const store = Object.assign({}, init || {});
  let puts = 0, gets = 0;
  return {
    store,
    get puts() { return puts; },
    get gets() { return gets; },
    async get(k, type) { gets++; const v = store[k]; if (v == null) return null; return type === 'json' ? JSON.parse(v) : v; },
    async put(k, v) { puts++; store[k] = v; },
  };
}
const mockCaches = { default: { match: async () => null, put: async () => {} } };
function fetchMock(state) {
  return async (url, init) => {
    const u = String(url);
    if (u.includes('/oauth2/tokenP')) return new Response(JSON.stringify({ access_token: 't', expires_in: 86400 }), { status: 200 });
    if (u.includes('/inquire-price')) {
      state.kisCalls = (state.kisCalls || 0) + 1;
      const q = state.quote || {};
      const o = { futs_prpr: String(q.price), hts_otst_stpl_qty: String(q.oi), acml_vol: String(q.vol),
        futs_oprc: String(q.price), futs_hgpr: String(q.price), futs_lwpr: String(q.price),
        futs_prdy_clpr: '784.75', prdy_vrss: '-2.2', prdy_vrss_sign: '5', prdy_ctrt: '-0.28', hts_kor_isnm: 'F 202703' };
      return new Response(JSON.stringify({ rt_cd: '0', msg_cd: 'MCA00000', output1: o }), { status: 200 });
    }
    if (u.includes('publicreporting.cftc.gov')) {
      state.cftcCalls = (state.cftcCalls || 0) + 1;
      if (state.cftcFail) return new Response('err', { status: 500 });
      const m = /cftc_contract_market_code(?:=|%3D)%27?([0-9A-Z]+)/.exec(u);
      const c = m ? m[1] : '';
      const base = c === '209742' ? 100 : c === '13874A' ? 200 : 300;
      const arr = [];
      for (let i = 11; i >= 0; i--) {
        const d = new Date(Date.UTC(2026, 11, 14) - i * 7 * 86400000).toISOString().slice(0, 10);
        arr.push({ report_date_as_yyyy_mm_dd: d + 'T00:00:00.000', open_interest_all: String(base * 1000 + i),
          asset_mgr_positions_long: String(base * 100 + i), asset_mgr_positions_short: String(base * 30 + i),
          lev_money_positions_long: String(base * 40 + i), lev_money_positions_short: String(base * 60 + i),
          nonrept_positions_long_all: String(base * 20 + i), nonrept_positions_short_all: String(base * 10 + i) });
      }
      return new Response(JSON.stringify(arr), { status: 200 });
    }
    return new Response('{}', { status: 404 });
  };
}
let __src = '';
function makeWorker(fetchState) {
  const body = __src.replace('export default {', 'const __W = {') +
    '; return { __W, futNightWindow, futNightSessionOf, futDaySessionOf, futNightRegime, futNightUpdate, futNightView, futNightState, futNightShaped, cftcCOT, cftcWeekOf, kstParts, shiftYmd };';
  return new Function('Date', 'fetch', 'caches', body)(MockDate, fetchMock(fetchState), mockCaches);
}
"""


async def run_js(pg, body, fixed, src, extra=None):
    js = "(async ({src, fixed, extra}) => {" + PRELUDE + "\n__src = src;\n" + body + "\n})"
    return await pg.evaluate(js, {"src": src, "fixed": fixed, "extra": extra or {}})


async def worker_checks(pg, src):
    # ── ① 창·세션 날짜·국면 ──
    body = r"""
      const st = {};
      const out = {};
      const setT = (y,m,d,hh,mm) => { clock.now = Date.UTC(y, m-1, d, hh-9, mm); };
      const cases = [
        ['fri1800', [2026,12,18,18,0]], ['fri1759', [2026,12,18,17,59]], ['sat0559', [2026,12,19,5,59]],
        ['sat0600', [2026,12,19,6,0]], ['mon0300', [2026,12,21,3,0]], ['mon1000', [2026,12,21,10,0]],
        ['mon1830', [2026,12,21,18,30]], ['sat1000', [2026,12,19,10,0]],
      ];
      const w = makeWorker(st);
      for (const [k, t] of cases) {
        setT(...t);
        const p = w.kstParts();
        const win = w.futNightWindow(p);
        out[k] = { on: win.on, date: win.date, session: w.futNightSessionOf(p), day: w.futDaySessionOf(p), ymd: p.ymd };
      }
      out.reg = {
        li: w.futNightRegime(1, 100), sc: w.futNightRegime(1, -100), si: w.futNightRegime(-1, 100),
        le: w.futNightRegime(-1, -100), flat: w.futNightRegime(0, 0),
      };
      return out;
    """
    o = await run_js(pg, body, kst_ms(2026, 12, 18, 18, 0), src)
    R["w_pure"] = o
    check("[worker] 18:00 금요일 야간장 창 on · 세션 날짜=20261218 · 주간 세션=20261218",
          o["fri1800"]["on"] and o["fri1800"]["date"] == "20261218" and o["fri1800"]["session"] == "20261218" and o["fri1800"]["day"] == "20261218", o["fri1800"])
    check("[worker] 17:59(개장 전) 창 off · 직전 야간 세션=20261217 · 주간 세션=20261218",
          (not o["fri1759"]["on"]) and o["fri1759"]["session"] == "20261217" and o["fri1759"]["day"] == "20261218", o["fri1759"])
    check("[worker] 토 05:59 야간장 창 on(금요일 밤 세션) · 세션 날짜=20261218",
          o["sat0559"]["on"] and o["sat0559"]["date"] == "20261218" and o["sat0559"]["session"] == "20261218", o["sat0559"])
    check("[worker] 토 06:00 창 off · 직전 야간 세션=20261218",
          (not o["sat0600"]["on"]) and o["sat0600"]["session"] == "20261218", o["sat0600"])
    check("[worker] 월 03:00 새벽은 야간장 없음(창 off) · 직전 세션=금요일 20261218",
          (not o["mon0300"]["on"]) and o["mon0300"]["session"] == "20261218", o["mon0300"])
    check("[worker] 월 10:00 주간 세션=월요일 20261221 · 야간 세션=금요일 20261218",
          o["mon1000"]["day"] == "20261221" and o["mon1000"]["session"] == "20261218", o["mon1000"])
    check("[worker] 월 18:30 야간장 창 on · 세션 날짜=20261221",
          o["mon1830"]["on"] and o["mon1830"]["date"] == "20261221", o["mon1830"])
    check("[worker] 국면 판정 — (▲,▲)=long_in · (▲,▼)=short_cover · (▼,▲)=short_in · (▼,▼)=long_exit · (0,0)=flat",
          o["reg"] == {"li": "long_in", "sc": "short_cover", "si": "short_in", "le": "long_exit", "flat": "flat"}, o["reg"])

    # ── ② futNightUpdate 5분 버킷 누적 ──
    body = r"""
      const st = { quote: { price: 782.5, oi: 151216, vol: 1200 } };
      const w = makeWorker(st);
      /* KIS 토큰을 KV에 미리 넣어 kisToken 의 KV 쓰기(1회)를 제거 — puts 는 야간 점 쓰기만 센다 */
      const kv = kvFactory({ kis_token_v1: JSON.stringify({ t: 'tok', exp: Date.now() + 86400000 }) });
      const env = { KIS_KV: kv, KIS_APP_KEY: 'k', KIS_APP_SECRET: 's' };
      const out = {};
      const setT = (y,m,d,hh,mm,ss=0) => { clock.now = kst_ms(y,m,d,hh,mm,ss); };
      const snap = (r) => { const p = r && r.pts ? r.pts[r.pts.length - 1] : null; return p || {}; };
      // 18:02 → 첫 점(버킷 18:00)
      setT(2026,12,18,18,2); let r = await w.futNightUpdate(env);
      out.p1 = { last: snap(r), n: r.pts.length, puts: kv.puts, calls: st.kisCalls };
      // 같은 시각 재호출 → 55초 스로틀(KIS 호출·KV 쓰기 모두 0)
      r = await w.futNightUpdate(env);
      out.thr = { puts: kv.puts, calls: st.kisCalls };
      // 18:07 다음 버킷 · 가격▲ ΔOI▲ → long_in
      st.quote = { price: 783.1, oi: 152000, vol: 5200 };
      setT(2026,12,18,18,7); r = await w.futNightUpdate(env);
      out.p2 = { last: snap(r), n: r.pts.length, puts: kv.puts };
      // 18:12 가격▼ ΔOI▼ → long_exit
      st.quote = { price: 782.8, oi: 151500, vol: 8100 };
      setT(2026,12,18,18,12); r = await w.futNightUpdate(env);
      out.p3 = { last: snap(r), puts: kv.puts };
      // 18:17 가격▲ ΔOI▲ → long_in
      st.quote = { price: 783.5, oi: 151900, vol: 9900 };
      setT(2026,12,18,18,17); r = await w.futNightUpdate(env);
      out.p4 = { last: snap(r), puts: kv.puts };
      // 18:22 가격▲ ΔOI▼ → short_cover
      st.quote = { price: 784.0, oi: 151400, vol: 12000 };
      setT(2026,12,18,18,22); r = await w.futNightUpdate(env);
      out.p5 = { last: snap(r), puts: kv.puts };
      // 18:27 가격▼ ΔOI▲ → short_in
      st.quote = { price: 783.8, oi: 151900, vol: 14000 };
      setT(2026,12,18,18,27); r = await w.futNightUpdate(env);
      out.p6 = { last: snap(r), puts: kv.puts, n: r.pts.length };
      // 18:28:10 같은 버킷(1105) · 55초 지나 값 변경 → 같은 점 교체(중복 0) · Δ는 직전 점(pt5) 기준
      st.quote = { price: 783.9, oi: 151950, vol: 14500 };
      setT(2026,12,18,18,28,10); r = await w.futNightUpdate(env);
      out.replace = { last: snap(r), puts: kv.puts, n: r.pts.length };
      // 18:28:20 같은 버킷 · 55초 안 → 스로틀(puts 그대로)
      st.quote = { price: 783.95, oi: 152050, vol: 14600 };
      setT(2026,12,18,18,28,20); r = await w.futNightUpdate(env);
      out.thr2 = { puts: kv.puts, lastP: snap(r).p };
      // 18:33 가격 0(체결 없음/실패) → 점을 만들지 않는다
      st.quote = { price: 0, oi: 151950, vol: 14600 };
      setT(2026,12,18,18,33); r = await w.futNightUpdate(env);
      out.zero = { n: r.pts.length, puts: kv.puts };
      // 00:05 토요일 새벽(금요일 밤 세션 연속) → m=1445 · t '00:05' · 같은 KV 키 20261218
      st.quote = { price: 784.2, oi: 152100, vol: 20000 };
      setT(2026,12,19,0,5); r = await w.futNightUpdate(env);
      out.midnight = { last: snap(r), puts: kv.puts, date: r.date, n: r.pts.length, keys: Object.keys(kv.store) };
      // 창 밖(토 06:01) → null · 쓰기 0
      setT(2026,12,19,6,1); const rOut = await w.futNightUpdate(env);
      out.outside = { ret: rOut === null, puts: kv.puts };
      // 야간장 밖(금 17:00) → null
      setT(2026,12,18,17,0); const rPre = await w.futNightUpdate(env);
      out.pre = { ret: rPre === null, puts: kv.puts };
      // futNightView: 토 10:00 → 직전 세션(20261218) KV · live:false
      setT(2026,12,19,10,0); const vOut = await w.futNightView(env);
      out.viewOff = { live: vOut.live, session: vOut.session, date: vOut.date, n: vOut.pts.length, last: vOut.latest };
      // futNightView: 야간장 중(토 00:10, 같은 금요일 밤 세션) → 새 점 갱신 후 live:true (새 워커로 kisLastAt 초기화)
      const st2 = { quote: { price: 784.5, oi: 152300, vol: 21000 } };
      const w2 = makeWorker(st2);
      setT(2026,12,19,0,10); const vOn = await w2.futNightView(env);
      out.viewOn = { live: vOn.live, session: vOn.session, n: vOn.pts.length, last: vOn.latest };
      return out;
    """
    body = "const kst_ms = (y,m,d,hh,mm,ss=0) => Date.UTC(y, m-1, d, hh-9, mm, ss||0);\n" + body
    o = await run_js(pg, body, kst_ms(2026, 12, 18, 18, 2), src)
    R["w_night"] = o
    p1 = o["p1"]["last"]
    check("[worker] 18:02 첫 점 — t 18:00 · m 1080 · p 782.5 · oi 151216 · doi 0 · regime flat · puts 1",
          p1["t"] == "18:00" and p1["m"] == 1080 and p1["p"] == 782.5 and p1["oi"] == 151216 and p1["doi"] == 0 and p1["regime"] == "flat" and o["p1"]["puts"] == 1, p1)
    check("[worker] 같은 5분 버킷 재호출 → 55초 스로틀(KIS 호출·KV 쓰기 0)", o["thr"]["puts"] == 1 and o["thr"]["calls"] == o["p1"]["calls"], o["thr"])
    p2 = o["p2"]["last"]
    check("[worker] 18:07 가격▲(+0.6) ΔOI▲(+784) → 18:05 점 · regime long_in · puts 2",
          p2["t"] == "18:05" and abs(p2["dp"] - 0.6) < 1e-6 and p2["doi"] == 784 and p2["regime"] == "long_in" and o["p2"]["puts"] == 2 and o["p2"]["n"] == 2, p2)
    p3 = o["p3"]["last"]
    check("[worker] 18:12 가격▼(-0.3) ΔOI▼(-500) → regime long_exit", p3["regime"] == "long_exit" and abs(p3["dp"] + 0.3) < 1e-6 and p3["doi"] == -500, p3)
    p4 = o["p4"]["last"]
    check("[worker] 18:17 가격▲ ΔOI▲ → regime long_in", p4["regime"] == "long_in" and p4["doi"] == 400, p4)
    p5 = o["p5"]["last"]
    check("[worker] 18:22 가격▲(+0.5) ΔOI▼(-500) → regime short_cover", p5["regime"] == "short_cover" and p5["doi"] == -500, p5)
    p6 = o["p6"]["last"]
    check("[worker] 18:27 가격▼(-0.2) ΔOI▲(+500) → regime short_in · 점 6개",
          p6["regime"] == "short_in" and p6["doi"] == 500 and o["p6"]["n"] == 6 and o["p6"]["puts"] == 6, p6)
    rp = o["replace"]
    check("[worker] 18:28 같은 버킷 55초 후 값 변경 → 같은 점 교체(점 6 유지) · Δ는 직전 점(pt5 784.0/151400) 기준 short_in",
          rp["n"] == 6 and rp["last"]["p"] == 783.9 and rp["last"]["doi"] == 550 and rp["last"]["regime"] == "short_in" and rp["puts"] == 7, rp)
    check("[worker] 같은 버킷 55초 안 재변경 → 스로틀(puts 유지 · 값 783.9 유지)", o["thr2"]["puts"] == 7 and o["thr2"]["lastP"] == 783.9, o["thr2"])
    check("[worker] 가격 0(체결 없음) → 점 추가 안 함(puts 유지)", o["zero"]["n"] == 6 and o["zero"]["puts"] == 7, o["zero"])
    md = o["midnight"]
    check("[worker] 토 00:05 자정 연속 — 같은 KV(20261218) · t 00:05 · m 1445 · 직전 783.9/151950 기준 long_in",
          md["date"] == "20261218" and md["last"]["t"] == "00:05" and md["last"]["m"] == 1445 and md["last"]["regime"] == "long_in"
          and md["last"]["doi"] == 150 and md["n"] == 7 and any("fut_night_v1:20261218" in k for k in md["keys"]), md["last"])
    check("[worker] 야간장 밖(토 06:01·금 17:00) → null · KV 쓰기 0",
          o["outside"]["ret"] and o["pre"]["ret"] and o["outside"]["puts"] == 8 and o["pre"]["puts"] == 8, (o["outside"], o["pre"]))
    vo = o["viewOff"]
    check("[worker] futNightView 토 10:00 — 직전 세션 20261218 · live=false · 점 7개",
          vo["live"] is False and vo["session"] == "20261218" and vo["n"] == 7, vo)
    vn = o["viewOn"]
    check("[worker] futNightView 토 00:10 야간장 중 live=true · 새 점 갱신(t 00:10 · 가격 784.5 · 점 8개)",
          vn["live"] is True and vn["session"] == "20261218" and vn["last"]["p"] == 784.5 and vn["last"]["t"] == "00:10" and vn["n"] == 8, vn)

    # ── ③ cftcCOT ──
    body = r"""
      const st = {};
      const w = makeWorker(st);
      const kv = kvFactory({});
      const env = { KIS_KV: kv };
      const out = {};
      const setT = (y,m,d,hh,mm) => { clock.now = Date.UTC(y, m-1, d, hh-9, mm); };
      setT(2026,12,18,18,0);
      const r1 = await w.cftcCOT(env);
      out.r1 = { ok: r1.ok, n: r1.assets.length, ids: r1.assets.map(a => a.id), weeks: r1.assets[0].weeks.length,
                 first: r1.assets[0].weeks[0].d, last: r1.assets[0].weeks[11].d,
                 nq: r1.assets[0].latest, calls: st.cftcCalls, puts: kv.puts, hasKv: !!kv.store['cftc_cot_v1'], cached: !!r1.cached };
      // 6시간 안 재호출 → KV 캐시(cached:true · fetch 0)
      setT(2026,12,18,20,0);
      const r2 = await w.cftcCOT(env);
      out.r2 = { cached: !!r2.cached, calls: st.cftcCalls };
      // 6시간 뒤 → 재조회
      setT(2026,12,19,0,30);
      const r3 = await w.cftcCOT(env);
      out.r3 = { calls: st.cftcCalls, ok: r3.ok, cached: !!r3.cached };
      // 실패 — 새 KV(캐시 없음)는 ok:false, 기존 KV 있으면 stale 로 유지
      st.cftcFail = true;
      setT(2026,12,19,7,0);
      const r4 = await w.cftcCOT(env);
      out.r4 = { ok: r4.ok, stale: !!r4.stale, n: r4.assets ? r4.assets.length : 0 };
      const kv2 = kvFactory({});
      const r5 = await w.cftcCOT({ KIS_KV: kv2 });
      out.r5 = { ok: r5.ok, error: String(r5.error || '').slice(0, 60) };
      return out;
    """
    o = await run_js(pg, body, kst_ms(2026, 12, 18, 18, 0), src)
    R["w_cftc"] = o
    r1 = o["r1"]
    check("[worker] cftcCOT — 3종목(NQ·ES·BTC) × 12주 · 순포지션 = Long − Short · KV cftc_cot_v1 저장",
          r1["ok"] and r1["n"] == 3 and r1["ids"] == ["NQ", "ES", "BTC"] and r1["weeks"] == 12
          and r1["first"] == "2026-09-28" and r1["last"] == "2026-12-14" and r1["hasKv"] and r1["puts"] == 1
          and r1["nq"]["am"]["n"] == r1["nq"]["am"]["l"] - r1["nq"]["am"]["s"]
          and r1["nq"]["lm"]["n"] == r1["nq"]["lm"]["l"] - r1["nq"]["lm"]["s"]
          and r1["nq"]["nr"]["n"] == r1["nq"]["nr"]["l"] - r1["nq"]["nr"]["s"], r1)
    check("[worker] cftcCOT 6시간 안 재호출 → KV 캐시(cached:true · fetch 0)", o["r2"]["cached"] and o["r2"]["calls"] == 3, o["r2"])
    check("[worker] cftcCOT 6시간 뒤 재조회(fetch 3회 추가)", o["r3"]["ok"] and o["r3"]["calls"] == 6 and not o["r3"]["cached"], o["r3"])
    check("[worker] cftcCOT 실패 — 직전 KV 있으면 stale 로 유지", o["r4"]["ok"] and o["r4"]["stale"], o["r4"])
    check("[worker] cftcCOT 실패 — KV 도 없으면 ok:false", (not o["r5"]["ok"]) and "cftc" in o["r5"]["error"], o["r5"])


# ── 정적 검사 ────────────────────────────────────────────────────────────
def static_checks():
    app_js = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))
    wk = open(os.path.join(ROOT, "worker", "index.js"), encoding="utf-8").read()
    w480 = open(os.path.join(ROOT, "v480_widgets.js"), encoding="utf-8").read()
    i18n = open(os.path.join(ROOT, "i18n-data.js"), encoding="utf-8").read()
    css = open(os.path.join(ROOT, "styles.css"), encoding="utf-8").read()

    check("app.js VERSION v4.8.23", "const VERSION = 'v4.8.23';" in app_js, "")
    check("index.html ?v=4.8.23 · 옛 ?v=4.8.22 없음", "app.js?v=4.8.23" in idx and "?v=4.8.22" not in idx, f"v4.8.23 x{idx.count('?v=4.8.23')}")
    check("sw.js VERSION ml-v4.8.23 · v4.8.23 주석", "const VERSION = 'ml-v4.8.23';" in sw and "v4.8.23:" in sw, "")
    icons = man.get("icons", [])
    check("manifest icons[].src ?v=4.8.23", len(icons) == 3 and all(i["src"].endswith(".png?v=4.8.23") for i in icons), [i["src"] for i in icons])
    check("worker: futNightWindow · futNightSessionOf · futNightRegime · futNightUpdate · futNightView · cftcCOT",
          all(k in wk for k in ("function futNightWindow", "function futNightSessionOf", "function futNightRegime",
                                "async function futNightUpdate", "async function futNightView", "async function cftcCOT")), "")
    check("worker: KV 키 fut_night_v1: · cftc_cot_v1 · TTL 6시간 · CFTC 3종목 코드",
          "fut_night_v1:" in wk and "cftc_cot_v1" in wk and "6 * 3600 * 1000" in wk
          and all(c in wk for c in ("'209742'", "'13874A'", "'133741'")), "")
    check("worker 라우트: /trend/cftc · /kis/trend/market?market=CFTC · FUT 응답 night 필드",
          "p === '/trend/cftc'" in wk and "if (market === 'CFTC')" in wk and "{ night: night ||" in wk, "")
    sched = wk[wk.index("async scheduled(event, env, ctx)"):]
    check("worker scheduled: 야간장일 때 futNightUpdate 누적", "futNightWindow(p).on" in sched and "futNightUpdate(env)" in sched, "")
    check("worker /kis/chart: sess(day/night/all) 파라미터 · 세션 필터 · 1300봉 상한",
          "sess=day" in wk and "sessMode === 'all'" in wk and "futNightSessionOf(p0)" in wk and "1300" in wk, "")
    check("app.js: 주간/야간/해외 탭 · 야간 차트 · CFTC · 세션 토글 함수",
          all(k in app_js for k in ("FUT_MODE_TABS", "function futNightNorm", "function trDrawNight", "function cftcBodyHtml",
                                    "const NIGHT_REGIME", "function futSessActive", "function syncFutSessUI", "chartSess", "&sess=")), "")
    check("v480_widgets: 알림 허용 결과 3분기 토스트 + 4개국어 키",
          "alOkToast" in w480 and "alDeniedToast" in w480 and "alUnsupToast" in w480 and "r === 'granted'" in w480
          and "r === 'denied'" in w480 and "btn.hidden = p === 'granted'" in w480, "")
    check("i18n-data: v4.8.23 새 문구 키(4개국어)",
          all(k in i18n for k in ("선물 야간 미결제(ΔOI) 수급", "신규 매수(롱) 유입", "숏커버링 반등", "기존 롱 청산",
                                  "해외선물 CFTC 포지션", "CFTC 공식 COT (Legacy · 주간)", "자산운용 (기관)")), "")
    check("styles.css: .chart-sess · .ntsec · .cfbig 스타일", ".chart-sess" in css and ".ntbig" in css and ".cfbig" in css, "")

    # 아이콘 5종 — #0D111A 풀블리드 · 테두리 링 제거 · 콘텐츠 폭 68~72% · 4면 모서리 배경색
    try:
        from PIL import Image
        import numpy as np
        files = [("icon-512.png", 512), ("icon-192.png", 192), ("apple-touch-icon.png", 180),
                 ("icon-maskable-512.png", 512), ("favicon-64.png", 64)]
        ok_sizes, ok_bg, ok_ring, ok_box = True, True, True, True
        widths = {}
        for fn, size in files:
            im = Image.open(os.path.join(ROOT, "icons", fn)).convert("RGB")
            if im.size != (size, size):
                ok_sizes = False
            a = np.array(im).astype(int)
            bg = np.array([13, 17, 26])
            # 모서리 4곳 = #0D111A (풀블리드)
            for (yy, xx) in [(0, 0), (0, size - 1), (size - 1, 0), (size - 1, size - 1)]:
                if not (abs(a[yy, xx] - bg).sum() <= 6):
                    ok_bg = False
            # 바깥 테두리 띠(가장자리 3% 이내)에 배경 외 픽셀(금색 링) 0
            band = max(2, int(round(size * 0.03)))
            edge = np.concatenate([a[:band].reshape(-1, 3), a[-band:].reshape(-1, 3),
                                   a[:, :band].reshape(-1, 3), a[:, -band:].reshape(-1, 3)])
            if (np.abs(edge - bg).sum(axis=1) > 18).sum() > 0:
                ok_ring = False
            # 콘텐츠 bbox 폭 = 68~72% (안티앨리어스 가장자리를 뺀 강한 콘텐츠 픽셀 기준)
            d = np.abs(a - bg).sum(axis=2) > 120
            ys, xs = np.where(d)
            w_pct = (xs.max() - xs.min() + 1) / size * 100
            widths[fn] = round(w_pct, 1)
            if not (67.5 <= w_pct <= 72.5):
                ok_box = False
        R["icon_widths"] = widths
        check("아이콘 5종 크기(512/192/180/512/64) · 모서리 #0D111A 풀블리드", ok_sizes and ok_bg, widths)
        check("아이콘: 바깥 금색 테두리 링·여백 완전 제거(가장자리 3% 띠에 배경 외 픽셀 0)", ok_ring, widths)
        check("아이콘: 콘텐츠가 중앙 68~72% 폭에 꽉 참", ok_box, widths)
    except Exception as e:
        check("아이콘 검사 실행", False, str(e))


# ── 프론트 결정형 (mock) ────────────────────────────────────────────────
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


NIGHT_PTS = [
    {"t": "18:00", "m": 1080, "p": 782.5, "oi": 151216, "doi": 0, "dp": 0, "vol": 1200, "regime": "flat"},
    {"t": "18:05", "m": 1085, "p": 783.1, "oi": 152000, "doi": 784, "dp": 0.6, "vol": 5200, "regime": "long_in"},
    {"t": "18:10", "m": 1090, "p": 782.8, "oi": 151500, "doi": -500, "dp": -0.3, "vol": 8100, "regime": "long_exit"},
    {"t": "18:15", "m": 1095, "p": 783.5, "oi": 151900, "doi": 400, "dp": 0.7, "vol": 9900, "regime": "long_in"},
    {"t": "18:20", "m": 1100, "p": 784.0, "oi": 151400, "doi": -500, "dp": 0.5, "vol": 12000, "regime": "short_cover"},
    {"t": "18:25", "m": 1105, "p": 783.8, "oi": 151900, "doi": 500, "dp": -0.2, "vol": 14000, "regime": "short_in"},
]


def mock_trend(market, today="20261218"):
    prev = "20261217"
    if market == "FUT":
        return {"ok": True, "src": "naver", "market": "FUT", "ts": int(time.time() * 1000), "phase": "closed",
                "today": today, "bizdate": today, "personalValue": 1159, "foreignValue": 8154, "institutionalValue": -9434,
                "unit": "억원", "rows": [{"d": today, "p": 1159, "f": 8154, "o": -9434}],
                "intraday": {"date": today, "src": "kv", "pts": [
                    {"t": "15:40", "p": 2231, "f": 7277, "o": -9580}, {"t": "15:45", "p": 1159, "f": 8154, "o": -9434}]},
                "night": {"date": today, "session": today, "live": True, "pts": NIGHT_PTS, "latest": NIGHT_PTS[-1]}}
    return {"ok": True, "src": "kis", "market": market, "ts": int(time.time() * 1000), "phase": "closed",
            "today": today, "bizdate": today, "personalValue": -1955, "foreignValue": -2974, "institutionalValue": 4221,
            "unit": "억원", "rows": [{"d": today, "p": -1955, "f": -2974, "o": 4221}, {"d": prev, "p": -100, "f": -200, "o": 300}],
            "intraday": {"date": today, "src": "snapshot", "pts": [
                {"hm": "0903", "p": 996, "f": -17, "o": -1025}, {"hm": "1518", "p": -707, "f": -5815, "o": 5858}]}}


def mock_cftc():
    from datetime import date, timedelta
    def weeks(base):
        out = []
        start = date(2026, 9, 28)
        for i in range(12):
            dd = (start + timedelta(days=7 * i)).isoformat()
            out.append({"d": dd, "oi": 300000 + i * 1000,
                        "am": {"l": base * 100 + i, "s": base * 30 + i, "n": base * 70},
                        "lm": {"l": base * 40 + i, "s": base * 60 + i, "n": -base * 20},
                        "nr": {"l": base * 20 + i, "s": base * 10 + i, "n": base * 10}})
        return out
    w = [weeks(100), weeks(200), weeks(300)]
    return {"ok": True, "src": "cftc", "ts": int(time.time() * 1000), "fetchedAt": int(time.time() * 1000),
            "unit": "계약", "weeks": 12,
            "assets": [{"id": "NQ", "ko": "나스닥100", "en": "Nasdaq 100", "code": "209742", "weeks": w[0], "latest": w[0][-1]},
                       {"id": "ES", "ko": "S&P 500", "en": "S&P 500", "code": "13874A", "weeks": w[1], "latest": w[1][-1]},
                       {"id": "BTC", "ko": "CME 비트코인", "en": "CME Bitcoin", "code": "133741", "weeks": w[2], "latest": w[2][-1]}]}


async def front_mock_checks(browser):
    httpd = serve()
    try:
        ctx = await browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", has_touch=True, is_mobile=True)
        pg = await ctx.new_page()
        errs, perr = [], []
        pg.on("console", lambda m: errs.append((m.text, (m.location or {}).get("url", ""))) if m.type == "error" else None)
        pg.on("pageerror", lambda e: perr.append(str(e)))
        chart_reqs = []

        async def trend(route):
            q = parse_qs(urlparse(route.request.url).query)
            mk = (q.get("market") or ["KOSPI"])[0].upper()
            body = mock_cftc() if mk == "CFTC" else mock_trend(mk)
            await route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

        async def cftcr(route):
            await route.fulfill(status=200, content_type="application/json", body=json.dumps(mock_cftc()))

        async def chart(route):
            q = parse_qs(urlparse(route.request.url).query)
            sess = (q.get("sess") or [""])[0]
            iv = (q.get("interval") or ["1"])[0]
            chart_reqs.append({"sess": sess, "iv": iv, "url": route.request.url})
            bars = []
            for i in range(60):
                bars.append({"t": "2026-12-18 12:%02d" % i, "o": 780 + i * 0.1, "h": 781 + i * 0.1, "l": 779 + i * 0.1, "c": 780.5 + i * 0.1, "v": 10 + i})
            await route.fulfill(status=200, content_type="application/json",
                                body=json.dumps({"ok": True, "bars": bars, "sess": sess, "mkt": sess or "F"}))

        await pg.route(re.compile(r"https://chartlive-proxy\.chartlive\.workers\.dev/kis/trend/market\?.*"), trend)
        await pg.route(re.compile(r"https://chartlive-proxy\.chartlive\.workers\.dev/trend/cftc.*"), cftcr)
        await pg.route(re.compile(r"https://chartlive-proxy\.chartlive\.workers\.dev/kis/chart\?.*"), chart)
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded")
        await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderMktTrend === 'function'", timeout=25000)
        await pg.evaluate("async () => { setNav('home'); await loadMktTrend(true); }")
        await pg.wait_for_timeout(700)
        check("[mock] 로컬 앱 v4.8.23 로드", await pg.evaluate("() => VERSION") == "v4.8.23", "")

        # ── 코스피 선택 시에는 선물 모드 탭이 보이지 않음(기존 유지) ──
        await pg.evaluate("() => { MKT_TREND.sel = 'kospi'; renderMktTrend(); }")
        await pg.wait_for_timeout(200)
        k0 = await pg.evaluate("() => ({ futm: document.querySelectorAll('#hTrend [data-futm]').length, views: [...document.querySelectorAll('#hTrend [data-trvw]')].map(b => b.innerText.trim()), hmH: (document.querySelector('#hTrendSec .hm-h') || {}).hidden })")
        check("[mock] 코스피·코스닥 선택 시 — 선물 모드 탭 없음 · 오늘/일별/주별/월별 유지 · 헤더 표시",
              k0["futm"] == 0 and k0["views"] == ["오늘", "일별", "주별", "월별"] and k0["hmH"] is False, k0)

        # ── 홈: 선물 선택 → [주간/야간/해외] 탭 ──
        await pg.evaluate("() => { MKT_TREND.sel = 'fut'; renderMktTrend(); }")
        await pg.wait_for_timeout(250)
        tabs = await pg.evaluate("() => [...document.querySelectorAll('#hTrend [data-futm]')].map(b => b.innerText.trim())")
        views = await pg.evaluate("() => [...document.querySelectorAll('#hTrend [data-trvw]')].map(b => b.innerText.trim())")
        check("[mock] 홈 선물 선택 → [주간/야간/해외] 탭 표시 · 주간에서는 오늘/일별/주별/월별 유지",
              tabs == ["주간", "야간", "해외"] and views == ["오늘", "일별", "주별", "월별"], (tabs, views))

        # ── 야간 탭 클릭 ──
        await pg.click('#hTrend [data-futm="night"]')
        await pg.wait_for_timeout(900)
        ni = await pg.evaluate("""() => {
          const sec = document.querySelector('#hNightSec');
          const cv = document.querySelector('#hNightCv');
          return { sec: !!sec, txt: sec ? sec.innerText : '', slots: cv && cv.__ntSlots ? cv.__ntSlots.length : -1,
                   reg: (document.querySelector('#hNightSec .ntreg') || {}).innerText || '',
                   big: [...document.querySelectorAll('#hNightSec .ntb b')].map(e => e.innerText.trim()),
                   hmH: (document.querySelector('#hTrendSec .hm-h') || {}).hidden,
                   views: document.querySelectorAll('#hTrend [data-trvw]').length,
                   cvH: cv ? cv.style.height : '' };
        }""")
        R["mock_night"] = ni
        check("[mock] 야간 탭 — 야간 섹션·캔버스(196px)·점 6개 렌더 · 주간 보기 버튼 숨김 · 헤더 숨김",
              ni["sec"] and ni["slots"] == 6 and ni["cvH"] == "196px" and ni["views"] == 0 and ni["hmH"] is True, {k: ni[k] for k in ("slots", "cvH", "views", "hmH")})
        check("[mock] 야간 최신 국면 배지 = ▼ 신규 매도(숏) 유입 (마지막 점 short_in)", "신규 매도(숏) 유입" in ni["reg"], ni["reg"])
        check("[mock] 야간 큰 숫자 3칸 = 783.80 · 151,900 · 누적거래량 1.4만",
              ni["big"] == ["783.80", "151,900", "1.4만"], ni["big"])
        check("[mock] 야간 안내문 — KRX 야간 순매수 비공개 → ΔOI 기반 수급 추적 문구",
              "KRX 야간 개인/외인/기관 순매수는 비공개" in ni["txt"] and "미결제 증감(ΔOI) 기반 수급 추적" in ni["txt"], "")
        await pg.screenshot(path=os.path.join(OUT, "v4823-mock-night.png"))

        # 대기 상태(점 없음) · 직전 세션(live:false)
        waitst = await pg.evaluate("""() => {
          MKT_TREND.night = futNightNorm({ date: '20261218', session: '20261218', live: false, pts: [] });
          renderMktTrend();
          const sec = document.querySelector('#hNightSec');
          return { txt: sec ? sec.innerText : '', badge: ((document.querySelector('#hNightSec .trbadge') || {}).className || '') };
        }""")
        check("[mock] 야간 점이 없으면 — '야간장은 18:00에 시작해요' 안내 배지",
              "야간장은 18:00에 시작해요" in waitst["txt"] and "야간장 대기" in waitst["txt"], waitst["txt"][:120])
        prevst = await pg.evaluate("""() => {
          MKT_TREND.night = futNightNorm({ date: '20261217', session: '20261217', live: false, pts: %s });
          renderMktTrend();
          const sec = document.querySelector('#hNightSec');
          return { txt: sec ? sec.innerText : '', badge: ((document.querySelector('#hNightSec .trbadge') || {}).innerText || '') };
        }""" % json.dumps(NIGHT_PTS))
        check("[mock] 야간장 밖 — 직전 야간 세션 데이터 + '직전 야간 세션' 배지 · 12.17 18:00~12.18 06:00",
              "직전 야간 세션" in prevst["badge"] and "12.17 18:00 ~ 12.18 06:00" in prevst["txt"], prevst["badge"])
        await pg.evaluate("() => { MKT_TREND.night = futNightNorm(%s); }" % json.dumps({"date": "20261218", "session": "20261218", "live": True, "pts": NIGHT_PTS}))

        # ── 해외(CFTC) 탭 클릭 ──
        await pg.click('#hTrend [data-futm="cftc"]')
        await pg.wait_for_timeout(900)
        cf = await pg.evaluate("""() => {
          const sec = document.querySelector('#hCftcSec');
          const cv = document.querySelector('#hCftcCv');
          return { sec: !!sec, txt: sec ? sec.innerText : '', slots: cv && cv.__trSlots ? cv.__trSlots.length : -1,
                   chips: [...document.querySelectorAll('[data-cfid]')].map(b => b.innerText.trim() + (b.classList.contains('on') ? '*' : '')),
                   big: [...document.querySelectorAll('#hCftcSec .cfb b')].map(e => e.innerText.trim()),
                   meta: (document.querySelector('#hCftcSec .cftc-meta') || {}).innerText || '' };
        }""")
        R["mock_cftc"] = cf
        check("[mock] 해외 탭 — CFTC 섹션 · 3종목 칩(나스닥100*·S&P 500·CME 비트코인) · 12주 막대",
              cf["sec"] and cf["chips"] == ["나스닥100*", "S&P 500", "CME 비트코인"] and cf["slots"] == 12, cf["chips"])
        check("[mock] CFTC 큰 숫자 — 개인 +1,000 · 자산운용 +7,000 · 레버리지펀드 -2,000",
              cf["big"] == ["+1,000", "+7,000", "-2,000"], cf["big"])
        check("[mock] CFTC 발표 기준일 = 2026.12.14 (월) · 공식 주간 안내",
              "발표 기준일 2026.12.14 (월)" in cf["meta"] and "매주 금요일 발표" in cf["meta"], cf["meta"])
        await pg.screenshot(path=os.path.join(OUT, "v4823-mock-cftc.png"))
        # 자산 전환(ES) → 값 변경
        await pg.click('#hCftcSec [data-cfid="ES"]')
        await pg.wait_for_timeout(350)
        cf2 = await pg.evaluate("""() => ({ big: [...document.querySelectorAll('#hCftcSec .cfb b')].map(e => e.innerText.trim()),
          on: [...document.querySelectorAll('#hCftcSec [data-cfid]')].filter(b => b.classList.contains('on')).map(b => b.innerText.trim()) })""")
        check("[mock] CFTC 칩 S&P 500 전환 → 큰 숫자 변경(+2,000/+14,000/-4,000)",
              cf2["on"] == ["S&P 500"] and cf2["big"] == ["+2,000", "+14,000", "-4,000"], cf2)

        # ── 선물 상세 시트: 야간/해외 탭 + 가격 차트 세션 토글 ──
        await pg.evaluate("() => openSheet('kospi200f')")
        await pg.wait_for_timeout(1400)
        stabs = await pg.evaluate("() => [...document.querySelectorAll('#dTrend [data-fuvs]')].map(b => b.innerText.trim())")
        check("[mock] 선물 상세 시트 매매동향 — [주간/야간/해외] 탭", stabs == ["주간", "야간", "해외"], stabs)
        await pg.click('#dTrend [data-fuvs="night"]')
        await pg.wait_for_timeout(700)
        sn = await pg.evaluate("""() => ({ cv: !!document.querySelector('#dNightCv'),
          slots: document.querySelector('#dNightCv') && document.querySelector('#dNightCv').__ntSlots ? document.querySelector('#dNightCv').__ntSlots.length : -1,
          reg: (document.querySelector('#dTrendSec .ntreg') || {}).innerText || '' })""")
        check("[mock] 시트 야간 탭 — 야간 차트·점 6개·국면 배지", sn["cv"] and sn["slots"] == 6 and "신규 매도(숏) 유입" in sn["reg"], sn)
        await pg.click('#dTrend [data-fuvs="cftc"]')
        await pg.wait_for_timeout(700)
        sc = await pg.evaluate("""() => ({ cv: !!document.querySelector('#dCftcCv'), chips: document.querySelectorAll('#dTrend [data-cfid]').length,
          slots: document.querySelector('#dCftcCv') && document.querySelector('#dCftcCv').__trSlots ? document.querySelector('#dCftcCv').__trSlots.length : -1 })""")
        check("[mock] 시트 해외 탭 — CFTC 차트·12주·칩 3개", sc["cv"] and sc["slots"] == 12 and sc["chips"] == 3, sc)
        await pg.screenshot(path=os.path.join(OUT, "v4823-mock-sheet-cftc.png"))
        await pg.click('#dTrend [data-fuvs="day"]')
        await pg.wait_for_timeout(500)

        # 가격 차트 세션 토글 — 일봉에서는 숨김, 1분봉에서 표시 (시간대와 무관하게 주간을 강제해 결정형으로 검증)
        h0 = await pg.evaluate("() => $('#chartSess').hidden")
        await pg.evaluate("() => { CH.futSess = 'day'; setRange('1m'); }")
        await pg.wait_for_timeout(1200)
        h1 = await pg.evaluate("() => $('#chartSess').hidden")
        sbtns = await pg.evaluate("() => [...document.querySelectorAll('#chartSess button')].map(b => b.innerText.replace(/\\s+/g,' ').trim() + (b.classList.contains('on') ? '*' : ''))")
        check("[mock] 가격 차트 세션 토글 — 일봉에서는 숨김 · 1분봉에서 [주간 08:45~15:45* / 야간 18:00~06:00 / 전체]",
              h0 is True and h1 is False and sbtns == ["주간 08:45~15:45*", "야간 18:00~06:00", "전체"], sbtns)
        await pg.click('#chartSess [data-fs="night"]')
        await pg.wait_for_timeout(1100)
        await pg.click('#chartSess [data-fs="all"]')
        await pg.wait_for_timeout(1100)
        await pg.click('#chartSess [data-fs="day"]')
        await pg.wait_for_timeout(1100)
        sess_req = [r["sess"] for r in chart_reqs if r["iv"] == "1"]
        src_txt = await pg.evaluate("() => $('#chartSrc') ? $('#chartSrc').innerText : ''")
        check("[mock] 세션 버튼 클릭 → /kis/chart 에 sess=night · sess=all · sess=day 요청",
              "night" in sess_req and "all" in sess_req and "day" in sess_req, sess_req)
        check("[mock] 세션 전환 후 차트 출처에 세션 표기(주간)", "주간" in src_txt, src_txt)
        await pg.screenshot(path=os.path.join(OUT, "v4823-mock-sheet-sess.png"))

        # ── [data-perm] granted / denied / unsupported 토스트 ──
        await pg.evaluate("() => closeSheet()")
        await pg.wait_for_timeout(400)
        perm_results = {}
        for state in ("granted", "denied", "unsupported"):
            await pg.evaluate("""(state) => {
              window.__notified = [];
              try { navigator.serviceWorker.getRegistration = async () => null; } catch (_) {}
              document.querySelectorAll('.w480-modal-wrap').forEach(e => e.remove());
              if (state === 'unsupported') {
                try { delete window.Notification; } catch (_) {}
                window.Notification = undefined;
              } else {
                class FakeNotif { constructor(t, o) { (window.__notified = window.__notified || []).push(t); } }
                FakeNotif.permission = 'default';
                FakeNotif.requestPermission = async () => { FakeNotif.permission = state; return state; };
                window.Notification = FakeNotif;
              }
            }""", state)
            await pg.evaluate("() => window.ML_V480.openAlertSettings()")
            await pg.wait_for_timeout(350)
            pre = await pg.evaluate("""() => { const b = document.querySelector('.w480-alset [data-perm]');
              const p = document.querySelector('.w480-alset .w480-al-pstat');
              return { btn: !!b, hidden: b ? b.hidden : null, pstat: p ? p.innerText : '' }; }""")
            await pg.click(".w480-alset [data-perm]")
            await pg.wait_for_timeout(450)
            after = await pg.evaluate("""() => { const t = document.querySelector('#toast'); const b = document.querySelector('.w480-alset [data-perm]');
              return { toast: t ? t.innerText : '', on: t ? t.classList.contains('on') : false, notified: (window.__notified || []).slice(),
                       hidden: b ? b.hidden : null }; }""")
            perm_results[state] = {"pre": pre, "after": after}
        R["mock_perm"] = perm_results
        g = perm_results["granted"]
        check("[perm] granted — 토스트 '🔔 알림이 허용됐어요!' 표시 + 테스트 알림 1건 + 버튼 숨김",
              "알림이 허용됐어요" in g["after"]["toast"] and g["after"]["on"] and len(g["after"]["notified"]) >= 1 and g["after"]["hidden"] is True, g["after"])
        d = perm_results["denied"]
        check("[perm] denied — '브라우저 설정(주소창 왼쪽 아이콘 → 권한 → 알림)에서 알림을 허용해 주세요.' 토스트 · 버튼 유지",
              "주소창 왼쪽 아이콘" in d["after"]["toast"] and "알림을 허용해 주세요" in d["after"]["toast"] and d["after"]["on"] and d["after"]["hidden"] is False,
              {k: d["after"][k] for k in ("toast", "on", "hidden")})
        u = perm_results["unsupported"]
        check("[perm] unsupported — '현재 브라우저(카톡 인앱 등)에서는 알림이 지원되지 않아요...' 토스트 · 상태 '지원 안 됨'",
              "지원되지 않아요" in u["after"]["toast"] and "크롬 또는 설치한 앱" in u["after"]["toast"] and u["after"]["on"]
              and "지원 안 됨" in u["pre"]["pstat"], {"toast": u["after"]["toast"], "pstat": u["pre"]["pstat"]})
        await pg.screenshot(path=os.path.join(OUT, "v4823-mock-perm.png"))

        site_errs = [e for e in errs if "127.0.0.1" in e[1] or "chartlive" in e[1]]
        check("[mock] JS 예외 0 · 사이트 콘솔 오류 0", len(perr) == 0 and len(site_errs) == 0,
              {"pageerror": perr[:3], "console": errs[:3]})
        await ctx.close()
    finally:
        httpd.shutdown()


# ── 라이브 실측 ─────────────────────────────────────────────────────────
LIVE_READ_JS = r"""
async () => {
  const out = {};
  out.version = VERSION;
  MKT_TREND.sel = 'fut'; MKT_TREND.futMode = 'day'; renderMktTrend();
  out.dayTabs = [...document.querySelectorAll('#hTrend [data-futm]')].map(b => b.innerText.trim());
  /* 야간 탭 */
  MKT_TREND.futMode = 'night'; renderMktTrend();
  await loadMktTrend(true);
  await new Promise(r => setTimeout(r, 1200));
  const apiFut = await mlApiJSON('/kis/trend/market?market=FUT&days=14', 16000).catch(() => null);
  const n = MKT_TREND.night || {};
  out.night = {
    live: !!n.live, session: n.session || '', n: (n.pts || []).length,
    last: (n.pts || []).slice(-1)[0] || null,
    apiLive: apiFut && apiFut.night ? !!apiFut.night.live : null,
    apiN: apiFut && apiFut.night && apiFut.night.pts ? apiFut.night.pts.length : -1,
    apiLast: apiFut && apiFut.night && apiFut.night.pts ? apiFut.night.pts.slice(-1)[0] : null,
    txt: (document.querySelector('#hNightSec') || {}).innerText || '',
    reg: (document.querySelector('#hNightSec .ntreg') || {}).innerText || '',
    slots: (document.querySelector('#hNightCv') && document.querySelector('#hNightCv').__ntSlots) ? document.querySelector('#hNightCv').__ntSlots.length : -1,
    cv: !!document.querySelector('#hNightCv'),
  };
  /* 해외 탭 */
  MKT_TREND.futMode = 'cftc'; renderMktTrend();
  await loadCftc();
  await new Promise(r => setTimeout(r, 800));
  const apiCf = await mlApiJSON('/trend/cftc', 16000).catch(() => null);
  out.cftc = {
    ok: !!(MKT_TREND.cftc && MKT_TREND.cftc.ok),
    assets: (MKT_TREND.cftc && MKT_TREND.cftc.assets || []).map(a => a.id),
    slots: (document.querySelector('#hCftcCv') && document.querySelector('#hCftcCv').__trSlots) ? document.querySelector('#hCftcCv').__trSlots.length : -1,
    meta: (document.querySelector('#hCftcSec .cftc-meta') || {}).innerText || '',
    big: [...document.querySelectorAll('#hCftcSec .cfb b')].map(e => e.innerText.trim()),
    apiLatestDate: apiCf && apiCf.assets && apiCf.assets[0] ? apiCf.assets[0].latest.d : '',
    apiLatest: apiCf && apiCf.assets && apiCf.assets[0] ? apiCf.assets[0].latest : null,
    apiWeeks: apiCf && apiCf.assets && apiCf.assets[0] ? apiCf.assets[0].weeks.length : 0,
  };
  /* ES 칩 클릭 */
  const esBtn = document.querySelector('#hCftcSec [data-cfid="ES"]');
  if (esBtn) esBtn.click();
  await new Promise(r => setTimeout(r, 300));
  out.cftcEs = { on: [...document.querySelectorAll('#hCftcSec [data-cfid]')].filter(b => b.classList.contains('on')).map(b => b.innerText.trim()),
                 big: [...document.querySelectorAll('#hCftcSec .cfb b')].map(e => e.innerText.trim()) };
  return out;
}
"""


async def live_one(browser, tag, viewport, mobile):
    ctx = await browser.new_context(viewport=viewport, device_scale_factor=2 if mobile else 1,
                                    has_touch=mobile, is_mobile=mobile, locale="ko-KR",
                                    user_agent=UA if mobile else None)
    pg = await ctx.new_page()
    errs, perr, reqfail, chart_reqs = [], [], [], []
    pg.on("console", lambda m: errs.append((m.text, (m.location or {}).get("url", ""))) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.on("requestfailed", lambda r: reqfail.append(r.url[:120]))
    pg.on("request", lambda r: chart_reqs.append(r.url) if "/kis/chart" in r.url else None)
    await pg.goto(LIVE, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined'", timeout=30000)
    await pg.wait_for_timeout(1500)
    ver = await pg.evaluate("() => VERSION")
    check(f"[live:{tag}] 라이브 VERSION v4.8.23", ver == "v4.8.23", ver)
    swst = await pg.evaluate("""async () => { const reg = await navigator.serviceWorker.getRegistration(); return { has: !!reg, active: !!(reg && reg.active), state: reg && reg.active ? reg.active.state : '', controller: !!navigator.serviceWorker.controller }; }""")
    check(f"[live:{tag}] 서비스워커 등록·활성(activated) — v4.8.22 sw.js 주석 문법오류 수정 후 정상",
          swst["has"] and swst["active"] and swst["state"] == "activated", swst)
    await pg.evaluate("async () => { setNav('home'); await loadMktTrend(true); }")
    await pg.wait_for_timeout(1200)
    out = {"version": ver}
    d = await pg.evaluate(LIVE_READ_JS)
    out.update(d)
    check(f"[live:{tag}] 홈 선물 [주간/야간/해외] 탭", d["dayTabs"] == ["주간", "야간", "해외"], d["dayTabs"])
    n = d["night"]
    ok_night = n["cv"] and (n["n"] >= 1 and n["slots"] == n["n"])
    check(f"[live:{tag}] 야간 탭 — 캔버스·점 {n['n']}개(API {n['apiN']}개) · live={n['live']} · 마지막 {n['last']}",
          ok_night and n["n"] == n["apiN"] and "KRX 야간 개인/외인/기관 순매수는 비공개" in n["txt"], {"n": n["n"], "apiN": n["apiN"], "last": n["last"]})
    await pg.screenshot(path=os.path.join(OUT, f"v4823-live-{tag}-night.png"))
    el = await pg.query_selector("#hNightSec")
    if el:
        await el.screenshot(path=os.path.join(OUT, f"v4823-live-{tag}-night-sec.png"))
    c = d["cftc"]
    am = (c["apiLatest"] or {}).get("am", {}).get("n")
    check(f"[live:{tag}] 해외 탭 — CFTC 3종목·12주 슬롯({c['slots']}) · apiWeeks={c['apiWeeks']} · ok={c['ok']}",
          c["ok"] and c["assets"] == ["NQ", "ES", "BTC"] and c["slots"] == 12 and c["apiWeeks"] == 12, {"slots": c["slots"], "apiWeeks": c["apiWeeks"]})
    d_txt = str(c["apiLatestDate"]).replace("-", ".")
    check(f"[live:{tag}] CFTC 발표 기준일({d_txt})이 화면·API 에 모두 표시 · 자산운용 순포지션 {am}",
          d_txt in c["meta"] and str(am) in c["big"][1].replace(",", ""), {"meta": c["meta"][:80], "big": c["big"], "am": am})
    await pg.screenshot(path=os.path.join(OUT, f"v4823-live-{tag}-cftc.png"))
    el = await pg.query_selector("#hCftcSec")
    if el:
        await el.screenshot(path=os.path.join(OUT, f"v4823-live-{tag}-cftc-sec.png"))
    check(f"[live:{tag}] CFTC 칩 ES 전환 → 활성 칩 S&P 500",
          d["cftcEs"]["on"] == ["S&P 500"], d["cftcEs"])

    # ── 선물 상세 시트: 매매동향 야간/해외 탭 + 가격 차트 세션 토글 ──
    await pg.evaluate("() => openSheet('kospi200f')")
    for _ in range(30):
        await pg.wait_for_timeout(300)
        if await pg.evaluate("() => !!document.querySelector('#dTrendSec')"):
            break
    await pg.wait_for_timeout(500)
    stabs = await pg.evaluate("() => [...document.querySelectorAll('#dTrend [data-fuvs]')].map(b => b.innerText.trim())")
    check(f"[live:{tag}] 선물 상세 시트 매매동향 [주간/야간/해외] 탭", stabs == ["주간", "야간", "해외"], stabs)
    await pg.click('#dTrend [data-fuvs="night"]')
    await pg.wait_for_timeout(900)
    sn = await pg.evaluate("""() => ({ cv: !!document.querySelector('#dNightCv'),
      slots: document.querySelector('#dNightCv') && document.querySelector('#dNightCv').__ntSlots ? document.querySelector('#dNightCv').__ntSlots.length : -1,
      txt: (document.querySelector('#dTrendSec') || {}).innerText || '' })""")
    check(f"[live:{tag}] 시트 야간 탭 — 야간 차트(점 {sn['slots']}개)", sn["cv"] and sn["slots"] == n["n"], sn["slots"])
    await pg.click('#dTrend [data-fuvs="cftc"]')
    await pg.wait_for_timeout(900)
    sc = await pg.evaluate("""() => ({ cv: !!document.querySelector('#dCftcCv'),
      slots: document.querySelector('#dCftcCv') && document.querySelector('#dCftcCv').__trSlots ? document.querySelector('#dCftcCv').__trSlots.length : -1 })""")
    check(f"[live:{tag}] 시트 해외 탭 — CFTC 차트 12주", sc["cv"] and sc["slots"] == 12, sc)
    await pg.click('#dTrend [data-fuvs="day"]')
    await pg.wait_for_timeout(500)

    await pg.evaluate("() => setRange('1m')")
    try:
        await pg.wait_for_function("() => !CH.busy && (CH.candles || []).length > 1", timeout=22000)
    except Exception:
        pass
    await pg.wait_for_timeout(300)
    vis = await pg.evaluate("""() => ({ hidden: $('#chartSess').hidden,
      btns: [...document.querySelectorAll('#chartSess button')].map(b => b.innerText.replace(/\\s+/g,' ').trim() + (b.classList.contains('on') ? '*' : '')),
      src: $('#chartSrc') ? $('#chartSrc').innerText : '', n: (CH.candles || []).length, auto: futSessActive() })""")
    check(f"[live:{tag}] 가격 차트 1분봉 — 세션 토글 표시 {vis['btns']} (자동={vis['auto']})",
          vis["hidden"] is False and len(vis["btns"]) == 3 and vis["n"] > 1, vis)
    chart_reqs.clear()
    # 주간 선택 → sess=day 요청·주간 라벨
    if vis["auto"] != "day":
        await pg.click('#chartSess [data-fs="day"]')
    try:
        await pg.wait_for_function("() => !CH.busy && (CH.candles || []).length > 100", timeout=22000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    src2 = await pg.evaluate("() => ({ src: $('#chartSrc').innerText, n: (CH.candles || []).length, on: [...document.querySelectorAll('#chartSess button.on')].map(b => b.innerText.trim()) })")
    day_reqs = [u for u in chart_reqs if "sess=day" in u]
    check(f"[live:{tag}] 세션 토글 '주간' → sess=day 요청 {len(day_reqs)} · 차트 {src2['n']}봉 · 출처 '{src2['src']}'",
          src2["n"] > 100 and "주간" in src2["src"] and "야간" not in src2["src"] and (len(day_reqs) >= 1 or vis["auto"] == "day"),
          {"reqs": len(day_reqs), "n": src2["n"], "src": src2["src"], "on": src2["on"]})
    await pg.screenshot(path=os.path.join(OUT, f"v4823-live-{tag}-sheet-day1m.png"))
    # 야간 선택 → sess=night 요청·야간 라벨(노장 시작 직후라 봉 수는 적을 수 있음)
    chart_reqs.clear()
    await pg.click('#chartSess [data-fs="night"]')
    try:
        await pg.wait_for_function("() => !CH.busy && (CH.candles || []).length > 1 && $('#chartSrc').innerText.includes('야간')", timeout=22000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    night_reqs = [u for u in chart_reqs if "sess=night" in u]
    src1 = await pg.evaluate("() => ({ src: $('#chartSrc').innerText, n: (CH.candles || []).length })")
    check(f"[live:{tag}] 세션 토글 '야간' → sess=night 요청 {len(night_reqs)} · 차트 {src1['n']}봉 · 출처 '{src1['src']}'",
          (len(night_reqs) >= 1 or (vis["auto"] == "night" and "야간" in vis["src"])) and src1["n"] >= 1 and "야간" in src1["src"],
          {"reqs": len(night_reqs), "n": src1["n"], "src": src1["src"]})
    await pg.screenshot(path=os.path.join(OUT, f"v4823-live-{tag}-sheet-night1m.png"))
    # 전체 선택 → sess=all 요청 · 주간+야간 합산 봉 수
    chart_reqs.clear()
    await pg.click('#chartSess [data-fs="all"]')
    try:
        await pg.wait_for_function("() => !CH.busy && (CH.candles || []).length > 100 && $('#chartSrc').innerText.includes('전체')", timeout=26000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)
    all_reqs = [u for u in chart_reqs if "sess=all" in u]
    src3 = await pg.evaluate("() => ({ src: $('#chartSrc').innerText, n: (CH.candles || []).length })")
    check(f"[live:{tag}] 세션 토글 '전체' → sess=all 요청 {len(all_reqs)} · 차트 {src3['n']}봉(주간 {src2['n']} + 야간 {src1['n']}) · 출처 '{src3['src']}'",
          len(all_reqs) >= 1 and src3["n"] >= src2["n"] + src1["n"] - 5 and "전체" in src3["src"],
          {"reqs": len(all_reqs), "n": src3["n"], "day": src2["n"], "night": src1["n"], "src": src3["src"]})
    await pg.screenshot(path=os.path.join(OUT, f"v4823-live-{tag}-sheet-all1m.png"))
    await pg.evaluate("() => closeSheet()")

    ext_429 = [e for e in errs if "api.upbit.com" in e[0] or "api.upbit.com" in e[1]]
    site_errs = [e for e in errs if e not in ext_429 and ("chartlive" in e[1] or "workers.dev" in e[1])]
    check(f"[live:{tag}] JS 예외 0 · 사이트 콘솔 오류 0 (외부 업비트 429 {len(ext_429)}건은 분리 기록)",
          len(perr) == 0 and len(site_errs) == 0, {"pageerror": perr[:3], "site_console": site_errs[:3], "ext_429": len(ext_429)})
    out["ext_429"] = len(ext_429)
    out["errs"] = errs[:10]
    out["pageerrors"] = perr[:5]
    out["reqfail"] = reqfail[:8]
    await ctx.close()
    return out


async def live_checks(browser):
    R["live_m"] = await live_one(browser, "m", {"width": 390, "height": 844}, True)
    R["live_d"] = await live_one(browser, "d", {"width": 1440, "height": 900}, False)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true", help="로컬·결정형 검증")
    ap.add_argument("--live", action="store_true", help="라이브 실측(모바일 + 데스크톱)")
    ap.add_argument("--skip-static", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if not a.skip_static:
        static_checks()
    if a.mock:
        src = open(os.path.join(ROOT, "worker", "index.js"), encoding="utf-8").read()
        async with async_playwright() as p:
            br = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
            pg = await br.new_page()
            await pg.set_content("<html><body></body></html>")
            await worker_checks(pg, src)
            await pg.close()
            await front_mock_checks(br)
            await br.close()
    if a.live:
        async with async_playwright() as p:
            br = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
            await live_checks(br)
            await br.close()
    print()
    print(f"PASS {len(PASS)} · FAIL {len(FAIL)}")
    if FAIL:
        print("FAILED:", FAIL)
    name = "v4823-live-report.json" if a.live and not a.mock else "v4823-mock-report.json"
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "R": R}, f, ensure_ascii=False, indent=1)
    if FAIL:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())

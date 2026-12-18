#!/usr/bin/env python3
"""v4.8.22 검수 — 📈 매매동향·선물 장 마감 확정치(15:30 / 15:45) 끝까지 반영.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4822_close_final.py --mock   # 로컬·결정형
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4822_close_final.py         # 라이브 실측

검수 항목
  1) 버전 · 정적 — app.js v4.8.22 · index.html ?v=4.8.22 · sw.js ml-v4.8.22 · manifest ?v=4.8.22
  2) 워커 결정형(브라우저 JS 엔진에서 worker/index.js 그대로 실행 · Date/fetch/KV 가짜)
     - 코스피·코스닥 intradaySnapshot: 15:35 장 마감 확정 구간에 15:30 확정점(hm '1530') 추가 · 같으면 KV 안 씀 ·
       60초 안 값 변경은 안 씀 · 60초 지나면 같은 15:30 점 교체(중복 추가 0) · 18:10 이후/주말엔 안 바뀜 ·
       15:30~15:35(phase open)에도 15:31 점이 아니라 15:30 확정점 · 장중(10:03) 5분 누적은 그대로 · 점 없으면 안 만듦
     - 선물 futIntradayUpdate: 15:45~17:30 에 15:45 점을 최종 확정치로 교체(중복 0) · 같으면 안 씀 · 60초 간격 ·
       17:30 이후/주말엔 안 바뀜 · 장중 15:45 버킷 누적은 그대로
     - */5 크론 scheduled: 15:55(확정 구간)에 KOSPI·KOSDAQ 스냅샷 15:30 + FUT 15:45 확정치가 모두 갱신 ·
       16:15(확정 구간 밖)엔 KOSPI·KOSDAQ 는 그대로, FUT 만 17:30 창 안이라 갱신
  3) 프론트 결정형(mock /kis/trend/market) — 장 마감 후 오래된 장중 끝점(15:18·15:45 7,220)이 와도
     상단 3칸·꺾은선 마지막 점·하단 장마감 카드가 모두 오늘 확정치로 일치 · 라벨 `15:30 장마감`/`15:45 장마감` ·
     장중(phase open)엔 확정치로 덮지 않음 · FUT 상세 시트도 `15:45 장마감` · 확정점이 이미 있어도 중복 0
  4) 라이브 실측(390×844 모바일 + 1440×900 데스크톱) — v4.8.22 · 코스피·코스닥·선물 top/꺾은선 끝점/하단 카드
     = API 확정치 일치 · 스크린샷 · JS 예외 0 · 사이트 콘솔 오류 0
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

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
KST = timezone(timedelta(hours=9))
PORT = 8797

PASS, FAIL = [], []
T0 = time.time()
R = {}


def kst_ms(y, m, d, hh, mm):
    return int(datetime(y, m, d, hh, mm, tzinfo=KST).timestamp() * 1000)


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:400]) if detail != "" else ""))
    return ok


# ── 워커 결정형 하네스 — worker/index.js 를 브라우저 JS 엔진에서 그대로 실행 ──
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
function naverFetch(naverMap) {
  return async (url) => {
    const u = String(url);
    const m = u.match(/\/api\/index\/([A-Z]+)\/trend/);
    if (m && naverMap && naverMap[m[1]]) {
      const d = naverMap[m[1]];
      const body = (d.raw && d.raw.bizdate) ? d.raw : {
        bizdate: d.d, personalValue: String(d.p), foreignValue: String(d.f), institutionalValue: String(d.o),
      };
      return new Response(JSON.stringify(body), { status: 200, headers: { 'content-type': 'application/json' } });
    }
    return new Response('{"error":"mock"}', { status: 503, headers: { 'content-type': 'application/json' } });
  };
}
const mockCaches = { default: { match: async () => null, put: async () => {} } };
function makeWorker(naverMap) {
  const body = src.replace('export default {', 'const __W = {') +
    '; return { __W, intradaySnapshot, futIntradayUpdate, closeFinalWindow, futFinalWindow, futIntraWindow, ' +
    'marketTrend, kstParts, marketPhase, trendFinalToday };';
  return new Function('Date', 'fetch', 'caches', body)(MockDate, naverFetch(naverMap), mockCaches);
}
"""

SNAP_KEY = "tr_in_KOSPI_20261218"
SNAP_KEY_Q = "tr_in_KOSDAQ_20261218"
FUT_KEY = "fut_intraday_v1:20261218"


def snap_pts():
    return [
        {"hm": "0903", "p": 996, "f": -17, "o": -1025},
        {"hm": "1512", "p": -801, "f": -5629, "o": 5785},
        {"hm": "1518", "p": -707, "f": -5815, "o": 5858},
    ]


def fut_pts():
    return [
        {"t": "15:30", "p": 2330, "f": 6763, "o": -9176},
        {"t": "15:35", "p": 2233, "f": 7254, "o": -9592},
        {"t": "15:40", "p": 2231, "f": 7277, "o": -9580},
        {"t": "15:45", "p": 2178, "f": 7220, "o": -9447},
    ]


FINAL_KOSPI = {"d": "20261218", "p": -1955, "f": -2974, "o": 4221}
FINAL_KOSDAQ = {"d": "20261218", "p": -1464, "f": 713, "o": 1053}
FINAL_FUT = {"d": "20261218", "p": 1159, "f": 8154, "o": -9434}


async def run_js(pg, body, fixed, naver, src):
    js = "(async ({src, fixed, naver}) => {" + PRELUDE + body + "\n})"
    return await pg.evaluate(js, {"src": src, "fixed": fixed, "naver": naver})


async def worker_checks(pg, src):
    # ── ① 코스피 스냅샷: 15:35 장 마감 확정 구간 ──
    body = r"""
      const k = 'tr_in_KOSPI_20261218';
      const kv = kvFactory({ [k]: JSON.stringify({ pts: [
        { hm: '0903', p: 996, f: -17, o: -1025 },
        { hm: '1518', p: -707, f: -5815, o: 5858 }], at: clock.now - 3600000 }) });
      const w = makeWorker({ KOSPI: { d: '20261218', p: -1955, f: -2974, o: 4221 } });
      const env = { KIS_KV: kv };
      const fr = { d: '20261218', p: -1955, f: -2974, o: 4221 };
      const out = {};
      const r1 = await w.intradaySnapshot(env, 'KOSPI', fr);
      out.r1 = { last: r1.pts[r1.pts.length - 1], n: r1.pts.length, puts: kv.puts };
      await w.intradaySnapshot(env, 'KOSPI', fr);
      out.samePuts = kv.puts;                                   // 같으면 KV 안 씀
      clock.now += 5000;
      const r3 = await w.intradaySnapshot(env, 'KOSPI', { d: '20261218', p: -1960, f: -2974, o: 4221 });
      out.throttle = { last: r3.pts[r3.pts.length - 1], puts: kv.puts };
      clock.now += 61000;
      const r4 = await w.intradaySnapshot(env, 'KOSPI', { d: '20261218', p: -1960, f: -2974, o: 4221 });
      out.after60 = { last: r4.pts[r4.pts.length - 1], n: r4.pts.length, puts: kv.puts };
      clock.now = __KST18_1811__;
      const r5 = await w.intradaySnapshot(env, 'KOSPI', { d: '20261218', p: -1999, f: -2974, o: 4221 });
      out.after1811 = { last: r5.pts[r5.pts.length - 1], puts: kv.puts };
      /* 15:30~15:35 (phase open) 에도 15:31 점이 아니라 15:30 확정점 */
      const kv2 = kvFactory({ [k]: JSON.stringify({ pts: [{ hm: '1518', p: -707, f: -5815, o: 5858 }], at: clock.now - 3600000 }) });
      clock.now = __KST18_1531__;
      const r6 = await w.intradaySnapshot({ KIS_KV: kv2 }, 'KOSPI', fr);
      out.at1531 = { last: r6.pts[r6.pts.length - 1], n: r6.pts.length, puts: kv2.puts, phase: w.marketPhase() };
      /* 점이 없으면 15:30 점을 만들지 않는다 */
      const kv3 = kvFactory({});
      clock.now = __KST18_1540__;
      const r7 = await w.intradaySnapshot({ KIS_KV: kv3 }, 'KOSPI', fr);
      out.empty = { n: r7.pts.length, puts: kv3.puts };
      /* 장중(10:03) 5분 누적은 그대로 */
      const kv4 = kvFactory({ [k]: JSON.stringify({ pts: [{ hm: '0903', p: 1, f: 2, o: 3 }], at: __KST18_0903__ }) });
      clock.now = __KST18_1003__;
      const r8 = await w.intradaySnapshot({ KIS_KV: kv4 }, 'KOSPI', fr);
      out.open = { last: r8.pts[r8.pts.length - 1], n: r8.pts.length, puts: kv4.puts, phase: w.marketPhase() };
      /* 주말엔 창 밖 */
      const kv5 = kvFactory({ 'tr_in_KOSPI_20261219': JSON.stringify({ pts: [{ hm: '1518', p: 1, f: 2, o: 3 }], at: 0 }) });
      clock.now = __KST19_1540__;
      const r9 = await w.intradaySnapshot({ KIS_KV: kv5 }, 'KOSPI', { d: '20261219', p: 9, f: 9, o: 9 });
      out.weekend = { last: r9.pts[r9.pts.length - 1], puts: kv5.puts, win: w.closeFinalWindow(w.kstParts()) };
      return out;
    """
    body = (body.replace("__KST18_1811__", str(kst_ms(2026, 12, 18, 18, 11)))
                .replace("__KST18_1531__", str(kst_ms(2026, 12, 18, 15, 31)))
                .replace("__KST18_1540__", str(kst_ms(2026, 12, 18, 15, 40)))
                .replace("__KST18_0903__", str(kst_ms(2026, 12, 18, 9, 3)))
                .replace("__KST18_1003__", str(kst_ms(2026, 12, 18, 10, 3)))
                .replace("__KST19_1540__", str(kst_ms(2026, 12, 19, 15, 40))))
    o = await run_js(pg, body, kst_ms(2026, 12, 18, 15, 35), {"KOSPI": FINAL_KOSPI}, src)
    R["w_snap"] = o
    check("[worker] 15:35 코스피 스냅샷 → 15:30 확정점 추가(중복 0) · KV 쓰기 1",
          o["r1"]["last"] == {"hm": "1530", "p": -1955, "f": -2974, "o": 4221} and o["r1"]["n"] == 3 and o["r1"]["puts"] == 1, o["r1"])
    check("[worker] 같은 값으로 다시 호출 → KV 쓰기 0", o["samePuts"] == 1, o["samePuts"])
    check("[worker] 60초 안 값 변경은 KV 안 씀(쓰기 한도 보호)", o["throttle"]["puts"] == 1 and o["throttle"]["last"]["p"] == -1955, o["throttle"])
    check("[worker] 60초 뒤 값 변경 → 같은 15:30 점 교체(중복 추가 0, 길이 3 유지) · puts 2",
          o["after60"]["last"]["p"] == -1960 and o["after60"]["n"] == 3 and o["after60"]["puts"] == 2, o["after60"])
    check("[worker] 18:11(창 밖) → 갱신 안 함", o["after1811"]["last"]["p"] == -1960 and o["after1811"]["puts"] == 2, o["after1811"])
    check("[worker] 15:31(phase open)에도 15:31 점이 아니라 15:30 확정점",
          o["at1531"]["last"] == {"hm": "1530", "p": -1955, "f": -2974, "o": 4221} and o["at1531"]["phase"] == "open", o["at1531"])
    check("[worker] 점이 없으면 15:30 점을 만들지 않음", o["empty"]["n"] == 0 and o["empty"]["puts"] == 0, o["empty"])
    check("[worker] 장중(10:03) 5분 누적은 그대로(hm 1003 추가 · puts 1)",
          o["open"]["last"]["hm"] == "1003" and o["open"]["last"]["p"] == -1955 and o["open"]["puts"] == 1 and o["open"]["phase"] == "open", o["open"])
    check("[worker] 주말(토)엔 확정 창 밖 → 갱신 0", o["weekend"]["win"] is False and o["weekend"]["puts"] == 0, o["weekend"])

    # ── ② 선물 15:45 최종 확정점 ──
    body = r"""
      const fk = 'fut_intraday_v1:20261218';
      const base = { date: '20261218', pts: [
        { t: '15:30', p: 2330, f: 6763, o: -9176 },
        { t: '15:35', p: 2233, f: 7254, o: -9592 },
        { t: '15:40', p: 2231, f: 7277, o: -9580 },
        { t: '15:45', p: 2178, f: 7220, o: -9447 }], at: clock.now - 3600000 };
      const kv = kvFactory({ [fk]: JSON.stringify(base) });
      const w = makeWorker({});
      const env = { KIS_KV: kv };
      const nv = { d: '20261218', p: 1159, f: 8154, o: -9434 };
      const out = {};
      const r1 = await w.futIntradayUpdate(env, nv);
      out.r1 = { last: r1.pts[r1.pts.length - 1], n: r1.pts.length, puts: kv.puts };
      await w.futIntradayUpdate(env, nv);
      out.samePuts = kv.puts;
      clock.now += 5000;
      const r3 = await w.futIntradayUpdate(env, { d: '20261218', p: 1200, f: 8154, o: -9434 });
      out.throttle = { last: r3.pts[r3.pts.length - 1], puts: kv.puts };
      clock.now += 61000;
      const r4 = await w.futIntradayUpdate(env, { d: '20261218', p: 1200, f: 8154, o: -9434 });
      out.after60 = { last: r4.pts[r4.pts.length - 1], n: r4.pts.length, puts: kv.puts };
      clock.now = __KST18_1731__;
      const r5 = await w.futIntradayUpdate(env, { d: '20261218', p: 1300, f: 8154, o: -9434 });
      out.after1731 = { last: r5.pts[r5.pts.length - 1], puts: kv.puts, win: w.futFinalWindow(w.kstParts()) };
      /* 15:45 장중 버킷 누적은 그대로 */
      const kv2 = kvFactory({ [fk]: JSON.stringify({ date: '20261218', pts: [
        { t: '15:35', p: 1, f: 2, o: 3 }, { t: '15:40', p: 4, f: 5, o: 6 }], at: __KST18_1540__ }) });
      clock.now = __KST18_1545__;
      const r6 = await w.futIntradayUpdate({ KIS_KV: kv2 }, { d: '20261218', p: 7, f: 8, o: 9 });
      out.at1545 = { last: r6.pts[r6.pts.length - 1], n: r6.pts.length, puts: kv2.puts, open: w.futIntraWindow(w.kstParts()) };
      /* 15:40 점까지만 있고 15:45 점이 없으면 15:45 확정점을 이어 붙인다 */
      const kv3 = kvFactory({ [fk]: JSON.stringify({ date: '20261218', pts: [
        { t: '15:35', p: 1, f: 2, o: 3 }, { t: '15:40', p: 4, f: 5, o: 6 }], at: 0 }) });
      clock.now = __KST18_1600__;
      const r7 = await w.futIntradayUpdate({ KIS_KV: kv3 }, nv);
      out.append1545 = { last: r7.pts[r7.pts.length - 1], n: r7.pts.length, puts: kv3.puts };
      /* 주말엔 창 밖 */
      const kv4 = kvFactory({ 'fut_intraday_v1:20261219': JSON.stringify({ date: '20261219', pts: [{ t: '15:45', p: 1, f: 2, o: 3 }], at: 0 }) });
      clock.now = __KST19_1600__;
      const r8 = await w.futIntradayUpdate({ KIS_KV: kv4 }, { d: '20261219', p: 9, f: 9, o: 9 });
      out.weekend = { last: r8.pts[r8.pts.length - 1], puts: kv4.puts };
      return out;
    """
    body = (body.replace("__KST18_1731__", str(kst_ms(2026, 12, 18, 17, 31)))
                .replace("__KST18_1540__", str(kst_ms(2026, 12, 18, 15, 40)))
                .replace("__KST18_1545__", str(kst_ms(2026, 12, 18, 15, 45)))
                .replace("__KST18_1600__", str(kst_ms(2026, 12, 18, 16, 0)))
                .replace("__KST19_1600__", str(kst_ms(2026, 12, 19, 16, 0))))
    o = await run_js(pg, body, kst_ms(2026, 12, 18, 16, 0), {}, src)
    R["w_fut"] = o
    check("[worker] 16:00 선물 → 15:45 점을 최종 확정치(1159/8154/-9434)로 교체(중복 0, 길이 4)",
          o["r1"]["last"] == {"t": "15:45", "p": 1159, "f": 8154, "o": -9434} and o["r1"]["n"] == 4 and o["r1"]["puts"] == 1, o["r1"])
    check("[worker] 선물 같은 값 재호출 → KV 쓰기 0", o["samePuts"] == 1, o["samePuts"])
    check("[worker] 선물 60초 안 값 변경 → KV 안 씀", o["throttle"]["puts"] == 1 and o["throttle"]["last"]["p"] == 1159, o["throttle"])
    check("[worker] 선물 60초 뒤 값 변경 → 같은 15:45 점 교체 · puts 2",
          o["after60"]["last"]["p"] == 1200 and o["after60"]["n"] == 4 and o["after60"]["puts"] == 2, o["after60"])
    check("[worker] 선물 17:31(창 밖) → 갱신 안 함", o["after1731"]["last"]["p"] == 1200 and o["after1731"]["puts"] == 2 and o["after1731"]["win"] is False, o["after1731"])
    check("[worker] 선물 15:45 장중 버킷 누적은 그대로(15:45 점 추가, 값 7/8/9)",
          o["at1545"]["last"]["t"] == "15:45" and o["at1545"]["last"]["p"] == 7 and o["at1545"]["n"] == 3 and o["at1545"]["open"] is True, o["at1545"])
    check("[worker] 선물 15:40 점까지만 있으면 15:45 확정점을 이어 붙임",
          o["append1545"]["last"] == {"t": "15:45", "p": 1159, "f": 8154, "o": -9434} and o["append1545"]["n"] == 3, o["append1545"])
    check("[worker] 선물 주말엔 갱신 0", o["weekend"]["puts"] == 0, o["weekend"])

    # ── ③ */5 크론 scheduled ──
    body = r"""
      const init = {
        'tr_in_KOSPI_20261218': JSON.stringify({ pts: [{ hm: '0903', p: 996, f: -17, o: -1025 }, { hm: '1518', p: -707, f: -5815, o: 5858 }], at: 0 }),
        'tr_in_KOSDAQ_20261218': JSON.stringify({ pts: [{ hm: '1518', p: -1409, f: 556, o: 1157 }], at: 0 }),
        'fut_intraday_v1:20261218': JSON.stringify({ date: '20261218', pts: [
          { t: '15:40', p: 2231, f: 7277, o: -9580 }, { t: '15:45', p: 2178, f: 7220, o: -9447 }], at: 0 }),
      };
      const navmap = {
        KOSPI: { d: '20261218', p: -1955, f: -2974, o: 4221 },
        KOSDAQ: { d: '20261218', p: -1464, f: 713, o: 1053 },
        FUT: { d: '20261218', p: 1159, f: 8154, o: -9434 },
      };
      const w = makeWorker(navmap);
      const out = {};
      const kv = kvFactory(init);
      const env = { KIS_KV: kv };
      let pending = null;
      await w.__W.scheduled({}, env, { waitUntil(p) { pending = p; } });
      if (pending) await pending;
      const kj = JSON.parse(kv.store['tr_in_KOSPI_20261218']);
      const kq = JSON.parse(kv.store['tr_in_KOSDAQ_20261218']);
      const ff = JSON.parse(kv.store['fut_intraday_v1:20261218']);
      out.c1555 = {
        kospi: kj.pts[kj.pts.length - 1], kosdaq: kq.pts[kq.pts.length - 1],
        fut: ff.pts[ff.pts.length - 1], puts: kv.puts,
      };
      /* 16:15 — 코스피·코스닥 확정 창(≤16:10) 밖 → 스냅샷은 그대로, 선물은 17:30 창 안이라 갱신 */
      const kv2 = kvFactory(init);
      clock.now = __KST18_1615__;
      let pending2 = null;
      await w.__W.scheduled({}, { KIS_KV: kv2 }, { waitUntil(p) { pending2 = p; } });
      if (pending2) await pending2;
      const kj2 = JSON.parse(kv2.store['tr_in_KOSPI_20261218']);
      const ff2 = JSON.parse(kv2.store['fut_intraday_v1:20261218']);
      out.c1615 = { kospi: kj2.pts[kj2.pts.length - 1], fut: ff2.pts[ff2.pts.length - 1], puts: kv2.puts };
      return out;
    """
    body = body.replace("__KST18_1615__", str(kst_ms(2026, 12, 18, 16, 15)))
    o = await run_js(pg, body, kst_ms(2026, 12, 18, 15, 55), {}, src)
    R["w_cron"] = o
    c = o["c1555"]
    check("[cron 15:55] 코스피 스냅샷 15:30 확정치 · 코스닥 15:30 확정치 · 선물 15:45 확정치",
          c["kospi"] == {"hm": "1530", "p": -1955, "f": -2974, "o": 4221}
          and c["kosdaq"] == {"hm": "1530", "p": -1464, "f": 713, "o": 1053}
          and c["fut"] == {"t": "15:45", "p": 1159, "f": 8154, "o": -9434}, c)
    c2 = o["c1615"]
    check("[cron 16:15] 코스피 스냅샷은 그대로(1518) · 선물은 17:30 창 안이라 15:45 갱신",
          c2["kospi"]["hm"] == "1518" and c2["fut"] == {"t": "15:45", "p": 1159, "f": 8154, "o": -9434}, c2)


def static_checks():
    app_js = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))
    wk = open(os.path.join(ROOT, "worker", "index.js"), encoding="utf-8").read()
    check("app.js VERSION v4.8.22", "const VERSION = 'v4.8.22';" in app_js, "")
    check("index.html ?v=4.8.22 · 옛 ?v=4.8.21 없음",
          "app.js?v=4.8.22" in idx and "?v=4.8.21" not in idx, f"v4.8.22 x{idx.count('?v=4.8.22')}")
    check("sw.js VERSION ml-v4.8.22 · v4.8.22 변경 주석", "const VERSION = 'ml-v4.8.22';" in sw and "v4.8.22:" in sw, "")
    icons = man.get("icons", [])
    check("manifest icons[].src ?v=4.8.22 (3종)",
          len(icons) == 3 and all(i["src"].endswith(".png?v=4.8.22") for i in icons), [i["src"] for i in icons])
    check("worker: closeFinalWindow · futFinalWindow · 15:30/15:45 확정점 코드 존재",
          "function closeFinalWindow" in wk and "function futFinalWindow" in wk
          and "hm: '1530'" in wk and "t: '15:45'" in wk and "trendFinalToday" in wk, "")
    sched = wk[wk.index("async scheduled(event, env, ctx)"):]
    check("worker scheduled: 선물 확정 창 + 15:30~16:10 코스피·코스닥 스냅샷 보강 포함",
          "futIntraWindow(p) || futFinalWindow(p)" in sched and "closeFinalWindow(p) && p.mins <= 16 * 60 + 10" in sched
          and "['KOSPI', 'KOSDAQ']" in sched, "")
    check("app.js: TR_FINAL_HM · trFinalized · trFinalIntra · trEffPts + 장마감 라벨",
          all(k in app_js for k in ("TR_FINAL_HM", "function trFinalized", "function trFinalIntra", "function trEffPts"))
          and "T('장마감')" in app_js, "")


# ── 프론트 결정형 (mock /kis/trend/market) ──────────────────────────────
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def save_png(res, fname):
    if not res or not res.get("url"):
        return None
    raw = base64.b64decode(res["url"].split(",", 1)[1])
    with open(os.path.join(OUT, fname), "wb") as f:
        f.write(raw)
    return "screenshots/" + fname


def mock_payloads(today):
    """오늘(확정) 행 + 오래된 장중 끝점이 섞인 응답 — v4.8.22 이전에 화면이 어긋나던 입력."""
    y, m, d = today[:4], today[4:6], today[6:8]
    prev = "20261217"
    kos = {
        "ok": True, "src": "kis", "market": "KOSPI", "ts": 1766035000000, "phase": "closed",
        "today": today, "bizdate": today, "personalValue": -1955, "foreignValue": -2974, "institutionalValue": 4221,
        "unit": "억원",
        "rows": [
            {"d": today, "p": -1955, "f": -2974, "o": 4221, "close": 5150.48},
            {"d": prev, "p": -1000, "f": -2000, "o": 3000, "close": 5153.66},
            {"d": "20261216", "p": 500, "f": -1500, "o": 1000, "close": 5100.1},
        ],
        "intraday": {"date": today, "src": "snapshot", "pts": [
            {"hm": "0903", "p": 996, "f": -17, "o": -1025},
            {"hm": "1200", "p": -300, "f": -4100, "o": 4400},
            {"hm": "1512", "p": -801, "f": -5629, "o": 5785},
            {"hm": "1518", "p": -707, "f": -5815, "o": 5858},
        ]},
    }
    kq = {
        "ok": True, "src": "kis", "market": "KOSDAQ", "ts": 1766035000000, "phase": "closed",
        "today": today, "bizdate": today, "personalValue": -1464, "foreignValue": 713, "institutionalValue": 1053,
        "unit": "억원",
        "rows": [
            {"d": today, "p": -1464, "f": 713, "o": 1053, "close": 746.92},
            {"d": prev, "p": -300, "f": 200, "o": 100, "close": 748.0},
        ],
        "intraday": {"date": today, "src": "snapshot", "pts": [
            {"hm": "0903", "p": 141, "f": 16, "o": -54},
            {"hm": "1512", "p": -1321, "f": 456, "o": 1173},
            {"hm": "1518", "p": -1409, "f": 556, "o": 1157},
        ]},
    }
    fut = {
        "ok": True, "src": "naver", "market": "FUT", "ts": 1766035000000, "phase": "closed",
        "today": today, "bizdate": today, "personalValue": 1159, "foreignValue": 8154, "institutionalValue": -9434,
        "unit": "억원",
        "rows": [{"d": today, "p": 1159, "f": 8154, "o": -9434}],
        "intraday": {"date": today, "src": "kv", "pts": [
            {"t": "15:30", "p": 2330, "f": 6763, "o": -9176},
            {"t": "15:35", "p": 2233, "f": 7254, "o": -9592},
            {"t": "15:40", "p": 2231, "f": 7277, "o": -9580},
            {"t": "15:45", "p": 2178, "f": 7220, "o": -9447},
        ]},
    }
    return {"KOSPI": kos, "KOSDAQ": kq, "FUT": fut}


READ_TREND_JS = r"""
(key) => {
  MKT_TREND.sel = key;
  renderMktTrend();
  const cv = document.querySelector('#hTrCv');
  const slots = (cv && cv.__trSlots) || [];
  const last = slots[slots.length - 1] || null;
  const big = [...document.querySelectorAll('#hTrend .trbig .trbg b')].map(e => e.innerText.trim());
  const cap = (document.querySelector('#hTrend .trbig-d') || {}).innerText || '';
  const card = document.querySelector('#hTrend .trm[data-trm="' + key.toUpperCase() + '"]');
  const cardVals = card ? [...card.querySelectorAll('.trm-v')].map(e => e.innerText.trim()) : [];
  const cardBadge = card ? (card.querySelector('.trbadge') || {}).innerText || '' : '';
  const topBadge = (document.querySelector('#hTrendBadge') || {}).innerText || '';
  return { key, big, cap, last: last ? { label: last.label, p: last.p, f: last.f, o: last.o } : null,
           nSlots: slots.length, cardVals, cardBadge, topBadge,
           headBadge: (document.querySelector('#hTrendBadge') || {}).className || '' };
}
"""


async def front_mock_checks(browser):
    httpd = serve()
    try:
        today = (datetime.now(KST)).strftime("%Y%m%d")
        payloads = mock_payloads(today)
        ctx = await browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR")
        pg = await ctx.new_page()
        errs, perr = [], []
        pg.on("console", lambda m: errs.append((m.text, (m.location or {}).get("url", ""))) if m.type == "error" else None)
        pg.on("pageerror", lambda e: perr.append(str(e)))

        async def handler(route):
            from urllib.parse import urlparse, parse_qs
            q = parse_qs(urlparse(route.request.url).query)
            mk = (q.get("market") or ["KOSPI"])[0].upper()
            body = dict(payloads[mk])
            body["ts"] = int(time.time() * 1000)
            await route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

        await pg.route(re.compile(r"https://chartlive-proxy\.chartlive\.workers\.dev/kis/trend/market\?.*"), handler)
        await pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="domcontentloaded")
        await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof renderMktTrend === 'function'", timeout=25000)
        await pg.evaluate("async () => { setNav('home'); await loadMktTrend(true); }")
        for _ in range(40):
            await pg.wait_for_timeout(300)
            if await pg.evaluate("() => !!(MKT_TREND.data && MKT_TREND.data.kospi && MKT_TREND.intra && MKT_TREND.intra.kospi)"):
                break
        await pg.wait_for_timeout(400)
        ver = await pg.evaluate("() => VERSION")
        check("[mock] 로컬 앱 v4.8.22 로드", ver == "v4.8.22", ver)

        # ── 코스피: phase closed, 오래된 15:18 끝점 → 화면은 15:30 확정치로 맞춘다 ──
        st = await pg.evaluate(READ_TREND_JS, "kospi")
        R["mock_kospi"] = st
        check("[mock] 코스피 상단 3칸 = 확정치(-1,955 / -2,974 / +4,221)",
              st["big"] == ["-1,955", "-2,974", "+4,221"], st["big"])
        check("[mock] 코스피 라벨 `15:30 장마감`", st["cap"] == "15:30 장마감", st["cap"])
        check("[mock] 코스피 꺾은선 마지막 점 = 15:30 · 확정치",
              st["last"] and st["last"]["label"] == "15:30" and [st["last"]["p"], st["last"]["f"], st["last"]["o"]] == [-1955, -2974, 4221],
              st["last"])
        check("[mock] 코스피 하단 장마감 카드 = 확정치 · 배지 장마감",
              st["cardVals"] == ["▼-1,955", "▼-2,974", "▲+4,221"] and "장마감" in st["cardBadge"], (st["cardVals"], st["cardBadge"]))
        el = await pg.query_selector("#hTrendSec")
        if el:
            await el.screenshot(path=os.path.join(OUT, "v4822-mock-kospi.png"))

        st2 = await pg.evaluate(READ_TREND_JS, "kosdaq")
        R["mock_kosdaq"] = st2
        check("[mock] 코스닥 상단 3칸 = 확정치(-1,464 / +713 / +1,053) · 라벨 15:30 장마감 · 끝점 15:30",
              st2["big"] == ["-1,464", "+713", "+1,053"] and st2["cap"] == "15:30 장마감"
              and st2["last"] and st2["last"]["label"] == "15:30"
              and [st2["last"]["p"], st2["last"]["f"], st2["last"]["o"]] == [-1464, 713, 1053], st2)

        st3 = await pg.evaluate(READ_TREND_JS, "fut")
        R["mock_fut"] = st3
        check("[mock] 선물 상단 3칸 = 확정치(+1,159 / +8,154 / -9,434) · 라벨 15:45 장마감",
              st3["big"] == ["+1,159", "+8,154", "-9,434"] and st3["cap"] == "15:45 장마감", (st3["big"], st3["cap"]))
        check("[mock] 선물 꺾은선 마지막 점 = 15:45 · 최종 확정치(7,220 이 아니라 8,154)",
              st3["last"] and st3["last"]["label"] == "15:45"
              and [st3["last"]["p"], st3["last"]["f"], st3["last"]["o"]] == [1159, 8154, -9434], st3["last"])
        check("[mock] 선물 하단 카드 = 확정치 · 선물 배지 주간장 마감",
              st3["cardVals"] == ["▲+1,159", "▲+8,154", "▼-9,434"] and "마감" in st3["cardBadge"], (st3["cardVals"], st3["cardBadge"]))
        el = await pg.query_selector("#hTrendSec")
        if el:
            await el.screenshot(path=os.path.join(OUT, "v4822-mock-fut.png"))

        # ── 장중(phase open · 마지막 점 10:30)엔 확정치로 덮지 않는다 ──
        open_state = await pg.evaluate("""() => {
          MKT_TREND.phase = 'open';
          MKT_TREND.intra.kospi = { date: kstToday(), src: 'kis', pts: [
            { hm: '0903', p: 996, f: -17, o: -1025 }, { hm: '1030', p: 123, f: 456, o: -789 }] };
          MKT_TREND.sel = 'kospi'; renderMktTrend();
          const cv = document.querySelector('#hTrCv'); const s = cv.__trSlots || [];
          return { big: [...document.querySelectorAll('#hTrend .trbig .trbg b')].map(e => e.innerText.trim()),
                   cap: (document.querySelector('#hTrend .trbig-d') || {}).innerText || '',
                   last: s.length ? { label: s[s.length - 1].label, p: s[s.length - 1].p } : null };
        }""")
        R["mock_open"] = open_state
        check("[mock] 장중(open · 10:30)엔 덮지 않음 — 상단 +123/+456/-789 · 라벨 `10:30 장중` · 끝점 10:30",
              open_state["big"] == ["+123", "+456", "-789"] and open_state["cap"] == "10:30 장중"
              and open_state["last"] == {"label": "10:30", "p": 123}, open_state)

        # ── 장 마감 뒤 늦게 도착한 스냅샷(마지막 점 15:18)도 15:30 확정점으로 이어 붙인다 ──
        closed_state = await pg.evaluate("""() => {
          MKT_TREND.phase = 'closed';
          MKT_TREND.intra.kospi = { date: kstToday(), src: 'snapshot', pts: [
            { hm: '0903', p: 996, f: -17, o: -1025 }, { hm: '1518', p: -707, f: -5815, o: 5858 }] };
          MKT_TREND.sel = 'kospi'; renderMktTrend();
          const cv = document.querySelector('#hTrCv'); const s = cv.__trSlots || [];
          return { big: [...document.querySelectorAll('#hTrend .trbig .trbg b')].map(e => e.innerText.trim()),
                   cap: (document.querySelector('#hTrend .trbig-d') || {}).innerText || '',
                   n: s.length, last: s.length ? { label: s[s.length - 1].label, p: s[s.length - 1].p, f: s[s.length - 1].f, o: s[s.length - 1].o } : null };
        }""")
        R["mock_closed"] = closed_state
        check("[mock] closed + 15:18 끝점 → 15:30 확정점 이어 붙임(점 2→3) · 상단 확정치",
              closed_state["n"] == 3 and closed_state["last"] and closed_state["last"]["label"] == "15:30"
              and closed_state["last"]["p"] == -1955 and closed_state["big"] == ["-1,955", "-2,974", "+4,221"], closed_state)

        # ── 이미 15:30 확정점이 들어와 있어도 중복 추가 0 ──
        dup_state = await pg.evaluate("""() => {
          MKT_TREND.phase = 'closed';
          MKT_TREND.intra.kospi = { date: kstToday(), src: 'snapshot', pts: [
            { hm: '1518', p: -707, f: -5815, o: 5858 },
            { hm: '1530', p: -1955, f: -2974, o: 4221 }] };
          MKT_TREND.sel = 'kospi'; renderMktTrend();
          const cv = document.querySelector('#hTrCv'); const s = cv.__trSlots || [];
          return { n: s.length, last: s[s.length - 1] ? { label: s[s.length - 1].label, p: s[s.length - 1].p } : null };
        }""")
        check("[mock] 이미 15:30 점이 있으면 중복 추가 0 (점 2개 유지)", dup_state["n"] == 2 and dup_state["last"]["label"] == "15:30", dup_state)

        # ── FUT 상세 시트(futTrendHtml) ──
        await pg.evaluate("() => { MKT_TREND.phase = 'closed'; }")
        await pg.evaluate("() => openSheet('kospi200f')")
        for _ in range(30):
            await pg.wait_for_timeout(300)
            if await pg.evaluate("() => !!document.querySelector('#dTrendSec .trbig-d')"):
                break
        sh = await pg.evaluate("""() => {
          const sec = document.querySelector('#dTrendSec');
          const cv = document.querySelector('#dTrendCv');
          const s = (cv && cv.__trSlots) || [];
          return sec ? {
            big: [...sec.querySelectorAll('.trbig .trbg b')].map(e => e.innerText.trim()),
            cap: (sec.querySelector('.trbig-d') || {}).innerText || '',
            last: s.length ? { label: s[s.length - 1].label, p: s[s.length - 1].p, f: s[s.length - 1].f, o: s[s.length - 1].o } : null,
            view: FUT_VIEW.view,
          } : null;
        }""")
        R["mock_fut_sheet"] = sh
        check("[mock] FUT 상세 시트 — 상단 3칸 확정치 · 라벨 `15:45 장마감` · 끝점 15:45 확정치",
              sh and sh["big"] == ["+1,159", "+8,154", "-9,434"] and sh["cap"] == "15:45 장마감"
              and sh["last"] and sh["last"]["label"] == "15:45"
              and [sh["last"]["p"], sh["last"]["f"], sh["last"]["o"]] == [1159, 8154, -9434], sh)
        await pg.screenshot(path=os.path.join(OUT, "v4822-mock-fut-sheet.png"))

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
  const cv = () => document.querySelector('#hTrCv');
  const read = (key) => {
    MKT_TREND.sel = key; renderMktTrend();
    const c = cv(); const s = (c && c.__trSlots) || [];
    const last = s.length ? s[s.length - 1] : null;
    const big = [...document.querySelectorAll('#hTrend .trbig .trbg b')].map(e => e.innerText.trim());
    const cap = (document.querySelector('#hTrend .trbig-d') || {}).innerText || '';
    const card = document.querySelector('#hTrend .trm[data-trm="' + key.toUpperCase() + '"]');
    return {
      big, cap,
      last: last ? { label: last.label, p: last.p, f: last.f, o: last.o } : null,
      nSlots: s.length,
      cardVals: card ? [...card.querySelectorAll('.trm-v')].map(e => e.innerText.trim()) : [],
      cardBadge: card ? (card.querySelector('.trbadge') || {}).innerText || '' : '',
      rows0: (MKT_TREND.rows[key] || [])[0] || null,
      intraLast: (MKT_TREND.intra[key] && MKT_TREND.intra[key].pts && MKT_TREND.intra[key].pts.slice(-1)[0]) || null,
      intraN: (MKT_TREND.intra[key] && MKT_TREND.intra[key].pts || []).length,
    };
  };
  out.version = VERSION;
  out.phase = MKT_TREND.phase;
  for (const k of ['kospi', 'kosdaq', 'fut']) out[k] = read(k);
  /* API 원문 확정치 */
  const api = {};
  for (const m of ['KOSPI', 'KOSDAQ', 'FUT']) {
    const j = await mlApiJSON('/kis/trend/market?market=' + m + '&days=14', 16000).catch(() => null);
    const p = (j && j.intraday && j.intraday.pts) || [];
    api[m] = j ? { p: j.personalValue, f: j.foreignValue, o: j.institutionalValue, bizdate: j.bizdate, phase: j.phase,
                   last: p.length ? p[p.length - 1] : null, n: p.length } : null;
  }
  out.api = api;
  out.errs = [];
  return out;
}
"""


def num_of(s):
    """'+1,159' / '▼-9,434' / '▲+713' 같은 표시 문자열 → 숫자"""
    t = re.sub(r"[^0-9.\-+]", "", str(s or ""))
    if t.startswith("+"):
        t = t[1:]
    try:
        return float(t) if "." in t else int(t)
    except Exception:
        return None


LIVE_CLICK_READ_JS = r"""
(key) => {
  const btn = document.querySelector('#hTrend [data-trmk="' + key + '"]');
  if (btn) btn.click(); else { MKT_TREND.sel = key; renderMktTrend(); }
  const cv = document.querySelector('#hTrCv');
  const s = (cv && cv.__trSlots) || [];
  const last = s.length ? s[s.length - 1] : null;
  const card = document.querySelector('#hTrend .trm[data-trm="' + key.toUpperCase() + '"]');
  const rows = (MKT_TREND.rows[key] || []).slice().sort((a, b) => (a.d < b.d ? -1 : 1));
  const today = kstToday();
  const todayRow = rows.filter(r => String(r.d) === today).slice(-1)[0] || null;
  return {
    sel: MKT_TREND.sel,
    big: [...document.querySelectorAll('#hTrend .trbig .trbg b')].map(e => e.innerText.trim()),
    cap: (document.querySelector('#hTrend .trbig-d') || {}).innerText || '',
    banner: (document.querySelector('#hTrend .trvb') || {}).innerText || '',
    last: last ? { label: last.label, p: last.p, f: last.f, o: last.o } : null,
    nSlots: s.length,
    cardVals: card ? [...card.querySelectorAll('.trm-v')].map(e => e.innerText.trim()) : [],
    cardBadge: card ? (card.querySelector('.trbadge') || {}).innerText || '' : '',
    topBadge: (document.querySelector('#hTrendBadge') || {}).innerText || '',
    phase: MKT_TREND.phase,
    today,
    todayRow: todayRow ? { d: todayRow.d, p: todayRow.p, f: todayRow.f, o: todayRow.o } : null,
    dataTop: MKT_TREND.data && MKT_TREND.data[key] ? { d: MKT_TREND.data[key].d, p: MKT_TREND.data[key].p, f: MKT_TREND.data[key].f, o: MKT_TREND.data[key].o } : null,
    rawLast: (MKT_TREND.intra[key] && MKT_TREND.intra[key].pts || []).slice(-1)[0] || null,
  };
}
"""

LIVE_API_JS = r"""
async () => {
  const out = {};
  for (const m of ['KOSPI', 'KOSDAQ', 'FUT']) {
    const j = await mlApiJSON('/kis/trend/market?market=' + m + '&days=14', 16000).catch(() => null);
    const p = (j && j.intraday && j.intraday.pts) || [];
    out[m] = j ? { p: j.personalValue, f: j.foreignValue, o: j.institutionalValue, bizdate: j.bizdate, phase: j.phase,
                   src: j.intraday && j.intraday.src, last: p.length ? p[p.length - 1] : null, n: p.length } : null;
  }
  return out;
}
"""


async def live_one(browser, tag, viewport, mobile):
    ctx = await browser.new_context(viewport=viewport, device_scale_factor=2 if mobile else 1,
                                    has_touch=mobile, is_mobile=mobile, locale="ko-KR",
                                    user_agent=UA if mobile else None)
    pg = await ctx.new_page()
    errs, perr, reqfail = [], [], []
    pg.on("console", lambda m: errs.append((m.text, (m.location or {}).get("url", ""))) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.on("requestfailed", lambda r: reqfail.append(r.url[:120]))
    await pg.goto(LIVE, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined'", timeout=30000)
    await pg.wait_for_timeout(1500)
    ver = await pg.evaluate("() => VERSION")
    check(f"[live:{tag}] 라이브 VERSION v4.8.22", ver == "v4.8.22", ver)
    await pg.evaluate("async () => { setNav('home'); await loadMktTrend(true); }")
    for _ in range(60):
        await pg.wait_for_timeout(500)
        ok = await pg.evaluate("() => !!(MKT_TREND.data && MKT_TREND.data.kospi && MKT_TREND.data.kosdaq && MKT_TREND.data.fut && MKT_TREND.intra && MKT_TREND.intra.kospi && MKT_TREND.intra.kospi.pts && MKT_TREND.intra.kospi.pts.length)")
        if ok:
            break
    await pg.wait_for_timeout(500)
    out = {"version": ver}
    exp_fin = {"kospi": "15:30 장마감", "kosdaq": "15:30 장마감", "fut": "15:45 장마감"}
    for key, mk in (("kospi", "KOSPI"), ("kosdaq", "KOSDAQ"), ("fut", "FUT")):
        d = await pg.evaluate(LIVE_CLICK_READ_JS, key)
        await pg.wait_for_timeout(250)
        out[key] = d
        big = [num_of(x) for x in d["big"]]
        card = [num_of(x) for x in d["cardVals"]]
        last = d["last"]
        check(f"[live:{tag}] {mk} 상단 3칸 = 하단 장마감 카드 = 꺾은선 끝점 수치",
              d["todayRow"] is not None and big == [d["todayRow"]["p"], d["todayRow"]["f"], d["todayRow"]["o"]]
              and card == big and last is not None and [last["p"], last["f"], last["o"]] == big,
              {"big": big, "card": card, "last": last, "todayRow": d["todayRow"]})
        check(f"[live:{tag}] {mk} 라벨 `{exp_fin[key]}` · 꺾은선 마지막 점 {exp_fin[key][:5]}",
              d["cap"] == exp_fin[key] and last is not None and last["label"] == exp_fin[key][:5],
              {"cap": d["cap"], "lastLabel": last and last["label"], "phase": d["phase"]})
        check(f"[live:{tag}] {mk} 상단 = API 상위값(dataTop) 일치",
              d["dataTop"] is not None and [d["dataTop"]["p"], d["dataTop"]["f"], d["dataTop"]["o"]] == big,
              {"dataTop": d["dataTop"], "big": big})
        el = await pg.query_selector("#hTrendSec")
        if el:
            await el.screenshot(path=os.path.join(OUT, f"v4822-live-{tag}-trend-{key}.png"))
    await pg.screenshot(path=os.path.join(OUT, f"v4822-live-{tag}-home.png"))
    # API 원문 — 확정점이 마지막 점이고 상위값과 같은지
    api = await pg.evaluate(LIVE_API_JS)
    out["api"] = api
    for mk, hm in (("KOSPI", "1530"), ("KOSDAQ", "1530"), ("FUT", "1545")):
        j = api.get(mk)
        ok = bool(j and j["last"] and str(j["last"].get("hm") or str(j["last"].get("t", "")).replace(":", "")) == hm
                  and [j["last"]["p"], j["last"]["f"], j["last"]["o"]] == [j["p"], j["f"], j["o"]])
        check(f"[live:{tag}] API {mk} 마지막 점이 {hm} 확정점 · 값 = 상위값({j and j['p']}, {j and j['f']}, {j and j['o']})", ok, j and j["last"])
    # FUT 상세 시트
    await pg.evaluate("() => openSheet('kospi200f')")
    for _ in range(40):
        await pg.wait_for_timeout(400)
        if await pg.evaluate("() => !!document.querySelector('#dTrendSec .trbig-d')"):
            break
    await pg.wait_for_timeout(600)
    sh = await pg.evaluate("""() => {
      const sec = document.querySelector('#dTrendSec'); if (!sec) return null;
      const cv = document.querySelector('#dTrendCv'); const s = (cv && cv.__trSlots) || [];
      const last = s.length ? s[s.length - 1] : null;
      return { big: [...sec.querySelectorAll('.trbig .trbg b')].map(e => e.innerText.trim()),
               cap: (sec.querySelector('.trbig-d') || {}).innerText || '',
               last: last ? { label: last.label, p: last.p, f: last.f, o: last.o } : null };
    }""")
    out["futSheet"] = sh
    fbig = [num_of(x) for x in (sh or {}).get("big", [])]
    flast = (sh or {}).get("last")
    f_api = api.get("FUT") or {}
    check(f"[live:{tag}] FUT 상세 시트 — 상단 3칸 = 확정치 · 라벨 `15:45 장마감` · 끝점 15:45 확정치",
          bool(sh and sh["cap"] == "15:45 장마감" and flast and flast["label"] == "15:45"
               and fbig == [f_api.get("p"), f_api.get("f"), f_api.get("o")]
               and [flast["p"], flast["f"], flast["o"]] == fbig),
          {"cap": sh and sh["cap"], "big": fbig, "last": flast, "api": [f_api.get("p"), f_api.get("f"), f_api.get("o")]})
    await pg.screenshot(path=os.path.join(OUT, f"v4822-live-{tag}-fut-sheet.png"))
    await pg.evaluate("""() => { const s = document.querySelector('#dTrendSec'); if (s) s.scrollIntoView({ block: 'start' }); }""")
    await pg.wait_for_timeout(350)
    await pg.screenshot(path=os.path.join(OUT, f"v4822-live-{tag}-fut-sheet-trend.png"))
    await pg.evaluate("() => closeSheet()")
    # 외부 업스트림 429(샌드박스 공용 IP — 업비트 직접 호출/WS)는 사이트 오류와 분리한다(v4.8.21 검수와 같은 기준)
    ext_429 = [e for e in errs if "api.upbit.com" in e[0] or "api.upbit.com" in e[1]]
    site_errs = [e for e in errs if e not in ext_429 and ("chartlive" in e[1] or "workers.dev" in e[1])]
    check(f"[live:{tag}] JS 예외 0 · 사이트 콘솔 오류 0 (외부 업비트 429 {len(ext_429)}건은 분리 기록)",
          len(perr) == 0 and len(site_errs) == 0,
          {"pageerror": perr[:3], "site_console": site_errs[:3], "ext_429": len(ext_429)})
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
    ap.add_argument("--mock", action="store_true", help="로컬·결정형 검증(워커 로직 + mock API 프론트)")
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
    name = "v4822-live-report.json" if a.live and not a.mock else "v4822-mock-report.json"
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "R": R}, f, ensure_ascii=False, indent=1)
    if FAIL:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())

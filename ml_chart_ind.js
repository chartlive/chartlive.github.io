/*!
 * 마켓라이브 차트 프로 · 모듈 A — 지표 5종(EMA·VWAP·일목균형표·스토캐스틱·StochRSI) + 지표 설정 ⚙️ + 그리기 수학
 * 파일: ml_chart_ind.js · 버전 1.0.0 · 의존성 0 · 외부 요청 0 · 순수 JS/CSS
 * 계약: scratch_chart_pro/CONTRACT.md §1 (`window.MLChartInd`)
 *
 * ── 코어(그리기/차트)가 기억할 규칙 ──────────────────────────────────────────────
 * 1) 캔들 표준형: { t: ms, o, h, l, c, v }  (오름차순 정렬 가정)
 * 2) 계산 함수는 모두 "배열 길이 = 입력 길이" 로 돌려주고, 값이 없는 자리는 NaN 패딩.
 *    - 예외① vwap(): 누적 거래량이 0이면 null (isNum(v) 로 거르면 NaN/null 둘 다 안전).
 *    - 예외② ichimoku(): 다섯 배열 모두 길이 = n + disp (미래 구름대까지). 인덱스 = 차트 봉 위치.
 *        · tenkan[i], kijun[i]          : i번 봉 기준 값 (i < n)
 *        · spanA[i + disp], spanB[i + disp] : i번 봉에서 계산한 구름을 disp봉 "앞(오른쪽)"에 표시
 *        · chikou[j] = close[j + disp]  : j번 봉 자리에 disp봉 "뒤(왼쪽)"로 밀어 표시한 후행스팬
 * 3) 그리기 수학의 점(p)은 캔버스 픽셀 좌표 { x, y } (y는 아래로 갈수록 커짐).
 *    measureBox(c1, p1, c2, p2, idx1, idx2) 의 p1·p2 만 가격(숫자)이고 c1·c2 는 캔들, idx1·idx2 는 봉 인덱스.
 * 4) 저장: localStorage 'ml.indcfg.1' (손상/누락/차단 시 기본값으로 안전 병합, 절대 throw 안 함).
 */
(function (root) {
  'use strict';

  var VERSION = '1.0.0';
  var CFG_KEY = 'ml.indcfg.1';
  var MAX_LEN = 1000;      // 지표 기간 상한
  var MAX_DISP = 500;      // 일목 disp 상한
  var MAX_SMOOTH = 500;    // 스무딩 상한
  var MAX_MULT = 10;       // 볼린저 배수 상한
  var MAX_PERIODS = 8;     // MA/EMA 기간 개수 상한
  var OHLC_FIELDS = ['o', 'h', 'l', 'c'];   // 자석 스냅 동률 우선순위 o → h → l → c

  /* ════════════════════════════ 기본값 ════════════════════════════ */

  var DEFAULT_CFG = deepFreeze({
    ma: [5, 20, 60, 120],
    ema: [9, 21, 50, 200],
    bb: { len: 20, mult: 2 },
    rsi: { len: 14 },
    macd: { fast: 12, slow: 26, sig: 9 },
    stoch: { k: 14, d: 3, smooth: 3 },
    ichimoku: { tenkan: 9, kijun: 26, senkouB: 52, disp: 26 },
    vwap: { mode: 'session' } // 'session' | 'all'
  });

  /* ════════════════════════════ 공통 유틸 ════════════════════════════ */

  function isNum(v) { return typeof v === 'number' && Number.isFinite(v); }

  function nanArr(n) {
    var a = new Array(n);
    for (var i = 0; i < n; i++) a[i] = NaN;
    return a;
  }

  function deepClone(obj) { return JSON.parse(JSON.stringify(obj)); }

  function deepFreeze(obj) {
    if (obj && typeof obj === 'object' && !Object.isFrozen(obj)) {
      Object.freeze(obj);
      var keys = Object.keys(obj);
      for (var i = 0; i < keys.length; i++) deepFreeze(obj[keys[i]]);
    }
    return obj;
  }

  /* 숫자 또는 숫자 문자열만 허용 (불리언·null·undefined 는 NaN) */
  function toFiniteNum(v) {
    if (typeof v === 'number') return Number.isFinite(v) ? v : NaN;
    if (typeof v === 'string' && v.trim() !== '') {
      var n = Number(v);
      if (Number.isFinite(n)) return n;
    }
    return NaN;
  }

  function plainObj(v) {
    return (v && typeof v === 'object' && !Array.isArray(v)) ? v : {};
  }

  /* 정수 파라미터 안전 변환 — 범위 밖/비숫자면 def */
  function vInt(v, def, min, max) {
    var n = Number(v);
    if (!Number.isFinite(n)) return def;
    n = Math.round(n);
    if (n < min || n > max) return def;
    return n;
  }

  /* ════════════════════════════ 설정 저장소 ════════════════════════════ */

  function getLS() {
    try {
      if (typeof localStorage !== 'undefined' && localStorage) return localStorage;
    } catch (e) {}
    try {
      if (root && root.localStorage) return root.localStorage;
    } catch (e) {}
    return null;
  }

  function sanitizePeriods(arr, def) {
    if (!Array.isArray(arr)) return def.slice();
    var out = [];
    for (var i = 0; i < arr.length && out.length < MAX_PERIODS; i++) {
      var raw = arr[i];
      if (typeof raw !== 'number' && typeof raw !== 'string') continue;
      var n = Number(raw);
      if (!Number.isFinite(n)) continue;
      n = Math.round(n);
      if (n < 1 || n > MAX_LEN) continue;
      if (out.indexOf(n) >= 0) continue;
      out.push(n);
    }
    if (!out.length) return def.slice();
    out.sort(function (a, b) { return a - b; });
    return out;
  }

  function sanitizeCfg(raw) {
    var src = plainObj(raw);
    var out = deepClone(DEFAULT_CFG);

    out.ma = sanitizePeriods(src.ma, DEFAULT_CFG.ma);
    out.ema = sanitizePeriods(src.ema, DEFAULT_CFG.ema);

    var bb = plainObj(src.bb);
    out.bb = {
      len: vInt(bb.len, DEFAULT_CFG.bb.len, 1, MAX_LEN),
      mult: (function () {
        var n = Number(bb.mult);
        if (!Number.isFinite(n)) return DEFAULT_CFG.bb.mult;
        n = Math.round(n * 100) / 100;
        if (n < 0.1 || n > MAX_MULT) return DEFAULT_CFG.bb.mult;
        return n;
      })()
    };

    var rsi = plainObj(src.rsi);
    out.rsi = { len: vInt(rsi.len, DEFAULT_CFG.rsi.len, 1, MAX_LEN) };

    var macd = plainObj(src.macd);
    var fast = vInt(macd.fast, DEFAULT_CFG.macd.fast, 1, MAX_LEN);
    var slow = vInt(macd.slow, DEFAULT_CFG.macd.slow, 1, MAX_LEN);
    var sig = vInt(macd.sig, DEFAULT_CFG.macd.sig, 1, MAX_LEN);
    if (fast >= slow) { // 단기가 장기보다 짧아야 정상 — 손상된 저장값이면 기본값으로
      fast = DEFAULT_CFG.macd.fast; slow = DEFAULT_CFG.macd.slow;
    }
    out.macd = { fast: fast, slow: slow, sig: sig };

    var st = plainObj(src.stoch);
    out.stoch = {
      k: vInt(st.k, DEFAULT_CFG.stoch.k, 1, MAX_LEN),
      d: vInt(st.d, DEFAULT_CFG.stoch.d, 1, MAX_SMOOTH),
      smooth: vInt(st.smooth, DEFAULT_CFG.stoch.smooth, 1, MAX_SMOOTH)
    };

    var ic = plainObj(src.ichimoku);
    out.ichimoku = {
      tenkan: vInt(ic.tenkan, DEFAULT_CFG.ichimoku.tenkan, 1, MAX_LEN),
      kijun: vInt(ic.kijun, DEFAULT_CFG.ichimoku.kijun, 1, MAX_LEN),
      senkouB: vInt(ic.senkouB, DEFAULT_CFG.ichimoku.senkouB, 1, MAX_LEN),
      disp: vInt(ic.disp, DEFAULT_CFG.ichimoku.disp, 0, MAX_DISP)
    };

    var vw = plainObj(src.vwap);
    out.vwap = { mode: vw.mode === 'all' ? 'all' : 'session' };

    return out;
  }

  function loadCfg() {
    var ls = getLS();
    if (!ls) return deepClone(DEFAULT_CFG);
    var raw = null;
    try { raw = ls.getItem(CFG_KEY); } catch (e) { return deepClone(DEFAULT_CFG); }
    if (raw === null || raw === undefined || raw === '') return deepClone(DEFAULT_CFG);
    var parsed;
    try { parsed = JSON.parse(raw); } catch (e) { return deepClone(DEFAULT_CFG); }
    return sanitizeCfg(parsed);
  }

  function saveCfg(cfg) {
    var clean = sanitizeCfg(cfg);
    var ls = getLS();
    if (ls) {
      try { ls.setItem(CFG_KEY, JSON.stringify(clean)); } catch (e) {}
    }
    return clean;
  }

  function resetCfg() {
    var ls = getLS();
    if (ls) {
      try { ls.removeItem(CFG_KEY); } catch (e) {}
    }
    return deepClone(DEFAULT_CFG);
  }

  /* ════════════════════════════ 지표 계산 ════════════════════════════ */

  /* EMA — 첫 len개 유효값의 단순평균(SMA)으로 시드, 이후 지수평활. 값 없는 자리는 NaN.
     유효하지 않은 입력(null/NaN)은 건너뛰고 순서를 유지한다(기존 app.js emaOf 와 동일 의미). */
  function ema(vals, len) {
    var src = Array.isArray(vals) ? vals : [];
    var n = src.length;
    var out = nanArr(n);
    var L = Math.round(Number(len));
    if (!Number.isFinite(L) || L < 1 || n < L) return out;
    var k = 2 / (L + 1);
    var sum = 0, cnt = 0, prev = NaN;
    for (var i = 0; i < n; i++) {
      var v = src[i];
      if (!isNum(v)) continue;
      if (!isNum(prev)) {
        sum += v; cnt++;
        if (cnt === L) { prev = sum / L; out[i] = prev; }
      } else {
        prev = v * k + prev * (1 - k);
        out[i] = prev;
      }
    }
    return out;
  }

  /* EMA 세트 — 기본 기간 [9, 21, 50, 200] */
  function emaSet(closes, lens) {
    var src = Array.isArray(closes) ? closes : [];
    var use = Array.isArray(lens) ? lens : DEFAULT_CFG.ema;
    var out = [];
    for (var i = 0; i < use.length; i++) {
      var L = Math.round(Number(use[i]));
      if (!Number.isFinite(L) || L < 1 || L > MAX_LEN) continue;
      var dup = false;
      for (var j = 0; j < out.length; j++) if (out[j].len === L) { dup = true; break; }
      if (dup) continue;
      out.push({ len: L, vals: ema(src, L) });
    }
    if (!out.length) {
      for (var d = 0; d < DEFAULT_CFG.ema.length; d++) {
        out.push({ len: DEFAULT_CFG.ema[d], vals: ema(src, DEFAULT_CFG.ema[d]) });
      }
    }
    return out;
  }

  /* VWAP — 거래량 가중 평균가(대표가 = (고+저+종)/3).
     mode 'session': 한국시간(KST, UTC+9) 날짜가 바뀌면 누적을 0으로 리셋.
     mode 'all'    : 전체 구간 누적.
     누적 거래량이 0인 자리는 null (거래량 0 / 거래량 없음 안전 처리). */
  function vwap(candles, mode) {
    var cs = Array.isArray(candles) ? candles : [];
    var n = cs.length;
    var out = new Array(n);
    var m = mode;
    if (m && typeof m === 'object') m = m.mode;
    if (m === undefined || m === null || m === '') m = DEFAULT_CFG.vwap.mode;
    m = (m === 'all') ? 'all' : 'session';

    var cumPV = 0, cumV = 0, curDay = null;
    for (var i = 0; i < n; i++) {
      var c = cs[i];
      if (!c || typeof c !== 'object') { out[i] = null; continue; }
      var t = Number(c.t);
      if (m === 'session' && Number.isFinite(t)) {
        var day = Math.floor((t + 9 * 3600000) / 86400000); // KST 날짜 인덱스
        if (day !== curDay) { cumPV = 0; cumV = 0; curDay = day; }
      }
      var tp;
      if (isNum(c.h) && isNum(c.l) && isNum(c.c)) tp = (c.h + c.l + c.c) / 3;
      else if (isNum(c.c)) tp = c.c;
      else tp = NaN;
      var v = (isNum(c.v) && c.v > 0) ? c.v : 0;
      if (isNum(tp) && v > 0) { cumPV += tp * v; cumV += v; }
      out[i] = cumV > 0 ? cumPV / cumV : null;
    }
    return out;
  }

  function resolveIchimoku(cfg) {
    var root = plainObj(cfg);
    var sub = (root.ichimoku && typeof root.ichimoku === 'object' && !Array.isArray(root.ichimoku)) ? root.ichimoku : root;
    return {
      tenkan: vInt(sub.tenkan, DEFAULT_CFG.ichimoku.tenkan, 1, MAX_LEN),
      kijun: vInt(sub.kijun, DEFAULT_CFG.ichimoku.kijun, 1, MAX_LEN),
      senkouB: vInt(sub.senkouB, DEFAULT_CFG.ichimoku.senkouB, 1, MAX_LEN),
      disp: vInt(sub.disp, DEFAULT_CFG.ichimoku.disp, 0, MAX_DISP)
    };
  }

  /* 구간 [from, to] 의 최고·최저 — 캔들 h/l 이 하나라도 비정상이면 ok=false */
  function rangeHL(cs, from, to) {
    var hi = -Infinity, lo = Infinity;
    for (var i = from; i <= to; i++) {
      var c = cs[i];
      if (!c || !isNum(c.h) || !isNum(c.l)) return { ok: false, hi: NaN, lo: NaN };
      if (c.h > hi) hi = c.h;
      if (c.l < lo) lo = c.l;
    }
    return { ok: true, hi: hi, lo: lo };
  }

  /* 일목균형표 — 표준 9 / 26 / 52, 선행 26봉(+disp), 후행 26봉(-disp).
     반환 배열 다섯 개는 모두 길이 (n + disp) 이고, 인덱스 = 차트의 봉 위치(미래 여백 포함):
       tenkan[i]              = (최근 tenkan봉 최고 + 최저)/2
       kijun[i]               = (최근 kijun봉 최고 + 최저)/2
       spanA[i + disp]        = (tenkan[i] + kijun[i]) / 2     ← disp봉 앞(선행)
       spanB[i + disp]        = (최근 senkouB봉 최고 + 최저) / 2 ← disp봉 앞(선행)
       chikou[j] = close[j + disp]                             ← disp봉 뒤(후행)
     추가 메타: { disp, n } */
  function ichimoku(candles, cfg) {
    var cs = Array.isArray(candles) ? candles : [];
    var n = cs.length;
    var ic = resolveIchimoku(cfg);
    var disp = ic.disp;
    var len = n > 0 ? n + disp : 0;
    var tenkan = nanArr(len), kijun = nanArr(len), spanA = nanArr(len), spanB = nanArr(len), chikou = nanArr(len);
    if (!n) return { tenkan: tenkan, kijun: kijun, spanA: spanA, spanB: spanB, chikou: chikou, disp: disp, n: 0 };

    for (var i = 0; i < n; i++) {
      if (i >= ic.tenkan - 1) {
        var r1 = rangeHL(cs, i - ic.tenkan + 1, i);
        if (r1.ok) tenkan[i] = (r1.hi + r1.lo) / 2;
      }
      if (i >= ic.kijun - 1) {
        var r2 = rangeHL(cs, i - ic.kijun + 1, i);
        if (r2.ok) kijun[i] = (r2.hi + r2.lo) / 2;
      }
      if (i >= ic.senkouB - 1 && i + disp < len) {
        var r3 = rangeHL(cs, i - ic.senkouB + 1, i);
        if (r3.ok) spanB[i + disp] = (r3.hi + r3.lo) / 2;
      }
      if (isNum(tenkan[i]) && isNum(kijun[i]) && i + disp < len) {
        spanA[i + disp] = (tenkan[i] + kijun[i]) / 2;
      }
    }
    for (var j = 0; j + disp < n; j++) {
      var cc = cs[j + disp];
      if (cc && isNum(cc.c)) chikou[j] = cc.c;
    }
    return { tenkan: tenkan, kijun: kijun, spanA: spanA, spanB: spanB, chikou: chikou, disp: disp, n: n };
  }

  function resolveStoch(cfg) {
    var root = plainObj(cfg);
    var sub = (root.stoch && typeof root.stoch === 'object' && !Array.isArray(root.stoch)) ? root.stoch : root;
    return {
      k: vInt(sub.k, DEFAULT_CFG.stoch.k, 1, MAX_LEN),
      d: vInt(sub.d, DEFAULT_CFG.stoch.d, 1, MAX_SMOOTH),
      smooth: vInt(sub.smooth, DEFAULT_CFG.stoch.smooth, 1, MAX_SMOOTH)
    };
  }

  /* 연속 구간 단순이동평균 — 창 안에 NaN/비숫자가 하나라도 있으면 그 자리는 NaN */
  function smaLine(arr, len) {
    var n = Array.isArray(arr) ? arr.length : 0;
    var out = nanArr(n);
    var L = Math.round(Number(len));
    if (!Number.isFinite(L) || L < 1) return out;
    for (var i = L - 1; i < n; i++) {
      var s = 0, ok = true;
      for (var j = i - L + 1; j <= i; j++) {
        if (!isNum(arr[j])) { ok = false; break; }
        s += arr[j];
      }
      if (ok) out[i] = s / L;
    }
    return out;
  }

  /* 스토캐스틱 (슬로우) — 기간 k(기본 14) · 스무딩 smooth(3) · 신호 d(3).
     %K원본 = (종가 - 최근 k봉 최저) / (최근 k봉 최고 - 최저) × 100
     k(느린 %K) = %K원본의 smooth봉 SMA,  d = k의 d봉 SMA.
     고가 == 저가(평탄 구간)는 50(중립)으로 둔다. */
  function stoch(candles, cfg) {
    var cs = Array.isArray(candles) ? candles : [];
    var n = cs.length;
    var sc = resolveStoch(cfg);
    var K = sc.k;
    var raw = nanArr(n);
    for (var i = K - 1; i < n; i++) {
      var hi = -Infinity, lo = Infinity, ok = true;
      for (var j = i - K + 1; j <= i; j++) {
        var c = cs[j];
        if (!c || !isNum(c.h) || !isNum(c.l) || !isNum(c.c)) { ok = false; break; }
        if (c.h > hi) hi = c.h;
        if (c.l < lo) lo = c.l;
      }
      if (!ok) continue;
      raw[i] = (hi === lo) ? 50 : ((cs[i].c - lo) / (hi - lo)) * 100;
    }
    var kArr = smaLine(raw, sc.smooth);
    var dArr = smaLine(kArr, sc.d);
    return { k: kArr, d: dArr };
  }

  /* Wilder RSI — 기존 app.js rsiOf 와 같은 정의(첫 n봉 단순평균 시드 → Wilder 평활).
     al(평균 하락폭)이 0이면 ag도 0일 때 50, 아니면 100. */
  function rsiCalc(vals, len) {
    var src = Array.isArray(vals) ? vals : [];
    var n = src.length;
    var out = nanArr(n);
    var L = Math.round(Number(len));
    if (!Number.isFinite(L) || L < 1 || n <= L) return out;
    var g = 0, l = 0;
    for (var i = 1; i <= L; i++) {
      var d0 = src[i] - src[i - 1];
      if (!isNum(d0)) continue;
      if (d0 >= 0) g += d0; else l -= d0;
    }
    var ag = g / L, al = l / L;
    var val = function (a, b) { return b === 0 ? (a === 0 ? 50 : 100) : 100 - 100 / (1 + a / b); };
    out[L] = val(ag, al);
    for (var q = L + 1; q < n; q++) {
      var d = src[q] - src[q - 1];
      if (isNum(d)) {
        ag = (ag * (L - 1) + (d > 0 ? d : 0)) / L;
        al = (al * (L - 1) + (d < 0 ? -d : 0)) / L;
      }
      out[q] = val(ag, al);
    }
    return out;
  }

  /* stochRsi 설정 해석 — 우선순위: cfg.stochRsi.* → cfg.rsi.len / cfg.stoch.k·smooth·d → 기본 14/14/3/3
     서브 설정만 직접 넘기는 { rsiLen, len, k, d } 형태도 허용. */
  function resolveStochRsi(cfg) {
    var root = plainObj(cfg);
    var isSub = !root.stochRsi && (Object.prototype.hasOwnProperty.call(root, 'rsiLen') || Object.prototype.hasOwnProperty.call(root, 'len'));
    var sr = isSub ? root : plainObj(root.stochRsi);
    var r = plainObj(root.rsi);
    var st = plainObj(root.stoch);
    var rsiLen = vInt(sr.rsiLen !== undefined ? sr.rsiLen : (sr.rsi !== undefined ? sr.rsi : r.len), 14, 1, MAX_LEN);
    var stochLen = vInt(sr.len !== undefined ? sr.len : st.k, 14, 1, MAX_LEN);
    var kSmooth = vInt(sr.k !== undefined ? sr.k : st.smooth, 3, 1, MAX_SMOOTH);
    var dLen = vInt(sr.d !== undefined ? sr.d : st.d, 3, 1, MAX_SMOOTH);
    return { rsiLen: rsiLen, stochLen: stochLen, kSmooth: kSmooth, dLen: dLen };
  }

  /* Stochastic RSI — RSI(rsiLen) 를 다시 stochLen봉 스토캐스틱으로 → kSmooth봉 SMA(k) → dLen봉 SMA(d).
     기본 연결: rsiLen = cfg.rsi.len(14) · stochLen = cfg.stoch.k(14) · kSmooth = cfg.stoch.smooth(3) · dLen = cfg.stoch.d(3).
     cfg.stochRsi = { rsiLen, len, k, d } 로 개별 덮어쓰기 가능.
     RSI 창이 모두 같으면(평탄) 50. */
  function stochRsi(closes, cfg) {
    var src = Array.isArray(closes) ? closes : [];
    var n = src.length;
    var o = resolveStochRsi(cfg);
    var rsi = rsiCalc(src, o.rsiLen);
    var raw = nanArr(n);
    var L = o.stochLen;
    for (var i = L - 1; i < n; i++) {
      var hi = -Infinity, lo = Infinity, ok = true;
      for (var j = i - L + 1; j <= i; j++) {
        var v = rsi[j];
        if (!isNum(v)) { ok = false; break; }
        if (v > hi) hi = v;
        if (v < lo) lo = v;
      }
      if (!ok) continue;
      raw[i] = (hi === lo) ? 50 : ((rsi[i] - lo) / (hi - lo)) * 100;
    }
    var kArr = smaLine(raw, o.kSmooth);
    var dArr = smaLine(kArr, o.dLen);
    return { k: kArr, d: dArr };
  }

  /* ════════════════════════════ 그리기 수학 ════════════════════════════ */

  /* 🧲 자석 스냅 — rawPrice 에서 픽셀 거리가 thresholdPx 이내인 o/h/l/c 중 가장 가까운 값.
     yOf(price) → 픽셀 y (없으면 가격 차이를 그대로 거리로 사용). 동률이면 o→h→l→c 순. */
  function snapToOHLC(candle, rawPrice, thresholdPx, yOf) {
    var out = { price: isNum(rawPrice) ? rawPrice : null, snapped: false, field: null };
    if (out.price === null || !candle || typeof candle !== 'object') return out;
    var thr = isNum(thresholdPx) ? thresholdPx : 0;
    if (thr < 0) thr = 0;
    var yf = (typeof yOf === 'function') ? yOf : function (p) { return p; };
    var y0;
    try { y0 = yf(out.price); } catch (e) { y0 = NaN; }
    if (!isNum(y0)) return out;

    var bestField = null, bestVal = null, bestDist = Infinity;
    for (var i = 0; i < OHLC_FIELDS.length; i++) {
      var f = OHLC_FIELDS[i];
      var v = candle[f];
      if (!isNum(v)) continue;
      var yy;
      try { yy = yf(v); } catch (e) { continue; }
      if (!isNum(yy)) continue;
      var d = Math.abs(y0 - yy);
      if (d < bestDist - 1e-12) { bestDist = d; bestField = f; bestVal = v; }
    }
    if (bestField !== null && bestDist <= thr + 1e-9) {
      return { price: bestVal, snapped: true, field: bestField };
    }
    return out;
  }

  /* "14봉" 표기용 — 정수면 그대로, 소수면 소수 둘째 자리까지 다듬음 */
  function fmtBars(v) {
    var r = Math.round(v * 100) / 100;
    return String(r);
  }

  /* 부호 있는 퍼센트 문자열 — +12.40% / -3.50% / 0.00% (반올림 후 -0.00% 는 0.00% 로) */
  function fmtPctSigned(pct) {
    if (!isNum(pct)) return null;
    var r = Math.round(pct * 100) / 100;
    if (r === 0) r = 0;
    var sign = r > 0 ? '+' : (r < 0 ? '-' : '');
    return sign + Math.abs(r).toFixed(2) + '%';
  }

  /* 기간 문자열 — 초·분·시간·일 (복합 표기: 3시간 30분 / 1일 12시간 / 14일) */
  function fmtDuration(ms) {
    if (!isNum(ms) || ms < 0) return null;
    var totalSec = Math.round(ms / 1000);
    if (totalSec < 60) return totalSec + '초';
    var totalMin = Math.floor(totalSec / 60), ss = totalSec % 60;
    if (totalMin < 60) return ss === 0 ? totalMin + '분' : totalMin + '분 ' + ss + '초';
    var totalHr = Math.floor(totalMin / 60), mm = totalMin % 60;
    if (totalHr < 24) return mm === 0 ? totalHr + '시간' : totalHr + '시간 ' + mm + '분';
    var dys = Math.floor(totalHr / 24), hh = totalHr % 24;
    return hh === 0 ? dys + '일' : dys + '일 ' + hh + '시간';
  }

  /* 📏 자(측정기) — 두 점(c1,p1,idx1) → (c2,p2,idx2).
     dPrice·dPct 는 부호 있음(위로 끌면 +), bars·dMs 는 절댓값.
     label 예: "+12.40% · 14봉 · 14일" */
  function measureBox(c1, p1, c2, p2, idx1, idx2) {
    var a = isNum(p1) ? p1 : NaN;
    var b = isNum(p2) ? p2 : NaN;
    var dPrice = (isNum(a) && isNum(b)) ? b - a : null;
    var dPct = null;
    if (dPrice !== null && a !== 0) {
      var p = (dPrice / a) * 100;
      if (Number.isFinite(p)) dPct = p;
    }
    var bars = (isNum(idx1) && isNum(idx2)) ? Math.abs(idx2 - idx1) : null;
    var t1 = (c1 && isNum(c1.t)) ? c1.t : NaN;
    var t2 = (c2 && isNum(c2.t)) ? c2.t : NaN;
    var dMs = (Number.isFinite(t1) && Number.isFinite(t2)) ? Math.abs(t2 - t1) : null;

    var parts = [];
    var ps = fmtPctSigned(dPct);
    if (ps) parts.push(ps);
    if (bars !== null) parts.push(fmtBars(bars) + '봉');
    var ds = fmtDuration(dMs);
    if (ds) parts.push(ds);

    return {
      dPrice: (dPrice !== null && dPrice === 0) ? 0 : dPrice,
      dPct: dPct,
      bars: bars,
      dMs: dMs,
      label: parts.join(' · ')
    };
  }

  function normSide(side) {
    if (typeof side !== 'string') return null;
    var s = side.trim().toLowerCase();
    if (s === 'long' || s === 'buy' || s === '롱' || s === '매수') return 'long';
    if (s === 'short' || s === 'sell' || s === '숏' || s === '매도') return 'short';
    return null;
  }

  /* ⚖️ 롱/숏 손익비 박스.
     롱  정상: 손절 < 진입 < 목표   ·   숏 정상: 목표 < 진입 < 손절
     risk = 진입에서 손절까지(방향 부호 포함), reward = 진입에서 목표까지(방향 부호 포함).
     valid = 방향이 맞고 risk>0 && reward>0 && entry>0.
     rr = reward / risk (valid 일 때만, 아니면 null) · label 예 "롱 1:2.80" · detail 예 "손절 -10.00% · 목표 +28.00%" */
  function rrBox(entry, target, stop, side) {
    var e = toFiniteNum(entry);
    var tg = toFiniteNum(target);
    var st = toFiniteNum(stop);
    var sd = normSide(side);
    if (!sd && Number.isFinite(e) && Number.isFinite(tg)) {
      sd = tg >= e ? 'long' : 'short';   // side 생략 시 목표 방향으로 추론
    }
    var sideKo = sd === 'long' ? '롱' : (sd === 'short' ? '숏' : '');
    var res = {
      side: sd, risk: null, reward: null, rr: null, riskPct: null, rewardPct: null,
      valid: false, label: '', detail: ''
    };
    if (!sd || !Number.isFinite(e) || !Number.isFinite(tg) || !Number.isFinite(st)) {
      res.label = '손익비 불가';
      res.detail = '진입·목표·손절 가격을 확인해 주세요';
      return res;
    }
    var risk = sd === 'long' ? e - st : st - e;
    var reward = sd === 'long' ? tg - e : e - tg;
    res.risk = risk;
    res.reward = reward;
    res.riskPct = e > 0 ? (risk / e) * 100 : null;
    res.rewardPct = e > 0 ? (reward / e) * 100 : null;
    var valid = e > 0 && risk > 0 && reward > 0 && Number.isFinite(risk) && Number.isFinite(reward);
    res.valid = valid;
    if (!valid) {
      res.label = sideKo + ' 손익비 불가';
      res.detail = sd === 'long' ? '롱: 손절 < 진입 < 목표' : '숏: 목표 < 진입 < 손절';
      return res;
    }
    var rr = reward / risk;
    res.rr = rr;
    res.label = sideKo + ' 1:' + rr.toFixed(2);
    var rp = Math.round(Math.abs(res.riskPct) * 100) / 100;
    var wp = Math.round(Math.abs(res.rewardPct) * 100) / 100;
    res.detail = '손절 -' + rp.toFixed(2) + '% · 목표 +' + wp.toFixed(2) + '%';
    return res;
  }

  function ptXY(p) {
    if (Array.isArray(p) && p.length >= 2) {
      return { x: Number(p[0]), y: Number(p[1]) };
    }
    if (p && typeof p === 'object') return { x: Number(p.x), y: Number(p.y) };
    return null;
  }

  /* 평행 채널 — 픽셀 좌표 p1→p2 기준선, p3 를 지나는 평행선. 4꼭짓점 p1,p2,p4,p3 (p4 = p2 + offset).
     기준선 y = slope·x + baseOffset (y 아래로 증가) · offset = p3.y − 기준선(p3.x).
     기준선이 세로(dx=0)면: slope=null, baseOffset=null, offset = p3.x − p1.x, p4 = { x: p3.x, y: p2.y }. */
  function parallelChannel(p1, p2, p3) {
    var a = ptXY(p1), b = ptXY(p2), c = ptXY(p3);
    if (!a || !b || !c || !Number.isFinite(a.x) || !Number.isFinite(a.y) ||
        !Number.isFinite(b.x) || !Number.isFinite(b.y) || !Number.isFinite(c.x) || !Number.isFinite(c.y)) {
      return { slope: null, baseOffset: null, offset: null, p1: null, p2: null, p3: null, p4: null };
    }
    var A = { x: a.x, y: a.y }, B = { x: b.x, y: b.y }, C = { x: c.x, y: c.y };
    var dx = B.x - A.x;
    if (dx === 0) {
      return { slope: null, baseOffset: null, offset: C.x - A.x, p1: A, p2: B, p3: C, p4: { x: C.x, y: B.y } };
    }
    var slope = (B.y - A.y) / dx;
    var baseOffset = A.y - slope * A.x;
    var offset = C.y - (slope * C.x + baseOffset);
    var p4 = { x: B.x, y: B.y + offset };
    return { slope: slope, baseOffset: baseOffset, offset: offset, p1: A, p2: B, p3: C, p4: p4 };
  }

  /* 직사각형 경계 — 픽셀 좌표 두 점을 xMin/xMax/yMin/yMax 로 정리 */
  function rectBounds(p1, p2) {
    var a = ptXY(p1), b = ptXY(p2);
    if (!a || !b || !Number.isFinite(a.x) || !Number.isFinite(a.y) || !Number.isFinite(b.x) || !Number.isFinite(b.y)) {
      return { xMin: null, xMax: null, yMin: null, yMax: null };
    }
    return {
      xMin: Math.min(a.x, b.x), xMax: Math.max(a.x, b.x),
      yMin: Math.min(a.y, b.y), yMax: Math.max(a.y, b.y)
    };
  }

  /* ════════════════════════════ 설정 모달 UI ════════════════════════════ */

  var CSS_ID = 'ml-chart-ind-css';
  var MODAL_ID = 'mlciModal';
  var modalState = null;

  var TABS = [
    {
      key: 'ma', label: '이평선', kind: 'periods',
      desc: '이평선(MA) — 최근 N봉 종가의 평균선이에요. 기본 5·20·60·120봉. 빈 칸은 쓰지 않고, 숫자는 자동으로 오름차순 정리돼요.'
    },
    {
      key: 'ema', label: 'EMA', kind: 'periods',
      desc: 'EMA(지수이평) — 최근 봉에 가중치를 더 주는 이동평균이라 가격 변화에 MA보다 빨리 반응해요. 기본 9·21·50·200봉.'
    },
    {
      key: 'bb', label: '볼린저', kind: 'fields',
      desc: '볼린저밴드 — 가운데 이평선(기간) 위아래로 표준편차 × 배수만큼 벌린 띠예요. 기본 20봉 · 2배.',
      fields: [
        { k: 'len', label: '기간 (봉)', min: 1, max: MAX_LEN, isInt: true },
        { k: 'mult', label: '표준편차 배수', min: 0.1, max: MAX_MULT, isFloat: true }
      ]
    },
    {
      key: 'rsi', label: 'RSI', kind: 'fields',
      desc: 'RSI — 최근 N봉의 상승폭과 하락폭 비율이에요. 70 위면 과매수, 30 아래면 과매도로 자주 봐요. 기본 14봉.',
      fields: [
        { k: 'len', label: '기간 (봉)', min: 1, max: MAX_LEN, isInt: true }
      ]
    },
    {
      key: 'macd', label: 'MACD', kind: 'fields',
      desc: 'MACD — 단기 EMA에서 장기 EMA를 뺀 선과, 그 선을 한 번 더 이평한 신호선이에요. 단기는 장기보다 작아야 해요. 기본 12·26·9.',
      fields: [
        { k: 'fast', label: '단기 EMA', min: 1, max: MAX_LEN, isInt: true },
        { k: 'slow', label: '장기 EMA', min: 1, max: MAX_LEN, isInt: true },
        { k: 'sig', label: '신호 EMA', min: 1, max: MAX_LEN, isInt: true }
      ]
    },
    {
      key: 'stoch', label: '스토캐스틱', kind: 'fields',
      desc: '스토캐스틱 — 최근 N봉 최고·최저 사이에서 현재 종가가 몇 % 위치인지 봐요. 80 위 과매수, 20 아래 과매도. 기본 14·3·3(기간·스무딩·신호).',
      fields: [
        { k: 'k', label: '기간 %K', min: 1, max: MAX_LEN, isInt: true },
        { k: 'smooth', label: '스무딩 %K', min: 1, max: MAX_SMOOTH, isInt: true },
        { k: 'd', label: '신호 %D', min: 1, max: MAX_SMOOTH, isInt: true }
      ]
    },
    {
      key: 'ichimoku', label: '일목', kind: 'fields',
      desc: '일목균형표 — 전환·기준·선행B 기간으로 구름대를 만들고, 선행 스팬을 disp봉 앞(오른쪽)으로 밀어 보여줘요. 기본 9·26·52·26.',
      fields: [
        { k: 'tenkan', label: '전환 (tenkan)', min: 1, max: MAX_LEN, isInt: true },
        { k: 'kijun', label: '기준 (kijun)', min: 1, max: MAX_LEN, isInt: true },
        { k: 'senkouB', label: '선행 B (senkouB)', min: 1, max: MAX_LEN, isInt: true },
        { k: 'disp', label: '이동 (disp)', min: 0, max: MAX_DISP, isInt: true }
      ]
    },
    {
      key: 'vwap', label: 'VWAP', kind: 'vwap',
      desc: 'VWAP(거래량 가중 평균가) — 거래량이 많았던 가격에 가중치를 더 준 평균이에요. 분·시간봉에서 오늘 세력들의 평균 단가를 볼 때 많이 써요.'
    }
  ];

  var CSS_TEXT = [
    '#mlciModal.mlci-wrap *{ box-sizing:border-box; -webkit-tap-highlight-color:transparent; }',
    '#mlciModal.mlci-wrap{',
    "  position:fixed; inset:0; z-index:380; display:flex; align-items:flex-end; justify-content:center;",
    "  font-family:'Pretendard','Pretendard Variable',-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Noto Sans KR',system-ui,sans-serif;",
    '  color:#eef2f9; line-height:1.35; letter-spacing:-.1px; }',
    '#mlciModal .mlci-bd{ position:absolute; inset:0; background:rgba(2,5,10,.68); -webkit-backdrop-filter:blur(3px); backdrop-filter:blur(3px); }',
    '#mlciModal .mlci-panel{',
    '  position:relative; display:flex; flex-direction:column; width:100%; max-width:480px;',
    '  max-height:88dvh; background:linear-gradient(180deg,#101a2e 0%,#0b1220 42%);',
    '  border:1px solid rgba(212,175,95,.42); border-bottom:0; border-radius:20px 20px 0 0;',
    '  box-shadow:0 -18px 48px rgba(0,0,0,.6); overflow:hidden;',
    '  animation:mlciUp .2s cubic-bezier(.2,.9,.25,1); }',
    '@keyframes mlciUp{ from{ transform:translateY(26px); opacity:.6 } to{ transform:none; opacity:1 } }',
    '@media (prefers-reduced-motion: reduce){ #mlciModal .mlci-panel{ animation:none } }',
    '#mlciModal .mlci-grab{ height:18px; display:grid; place-items:center; flex:0 0 auto; }',
    '#mlciModal .mlci-grab span{ width:38px; height:4px; border-radius:2px; background:rgba(212,175,95,.35); }',
    '#mlciModal .mlci-head{ display:flex; align-items:center; justify-content:space-between; gap:8px; padding:0 14px 6px; flex:0 0 auto; }',
    '#mlciModal .mlci-title{ font-size:16.5px; font-weight:800; color:#f4e4bd; }',
    '#mlciModal .mlci-x{ flex:0 0 auto; width:38px; height:38px; border-radius:11px; border:1px solid #2a3750; background:#111c30; color:#c7d2e4; font-size:15px; font-weight:700; cursor:pointer; touch-action:manipulation; font-family:inherit; }',
    '#mlciModal .mlci-x:active{ background:#18253c; }',
    '#mlciModal .mlci-tabs{ position:relative; display:flex; gap:6px; padding:2px 14px 10px; overflow-x:auto; -webkit-overflow-scrolling:touch; scrollbar-width:none; flex:0 0 auto; touch-action:pan-x; }',
    '#mlciModal .mlci-tabs::-webkit-scrollbar{ display:none; }',
    '#mlciModal .mlci-tab{ flex:0 0 auto; min-height:36px; padding:0 13px; border-radius:999px; border:1px solid #2a3750; background:#111c30; color:#b9c6da; font-size:13px; font-weight:700; white-space:nowrap; cursor:pointer; touch-action:manipulation; font-family:inherit; }',
    '#mlciModal .mlci-tab.on{ background:linear-gradient(135deg,#e8c878,#d4af5f 60%,#bd9442); color:#101827; border-color:#e5c473; box-shadow:0 4px 12px rgba(212,175,95,.25); }',
    '#mlciModal .mlci-body{ flex:1 1 auto; min-height:0; overflow-y:auto; -webkit-overflow-scrolling:touch; overscroll-behavior:contain; padding:0 14px 8px; }',
    '#mlciModal .mlci-desc{ font-size:12.5px; line-height:1.55; color:#a9b8cf; background:rgba(212,175,95,.07); border:1px solid rgba(212,175,95,.18); border-radius:11px; padding:9px 11px; margin-bottom:11px; word-break:keep-all; overflow-wrap:anywhere; }',
    '#mlciModal .mlci-grid{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }',
    '#mlciModal .mlci-grid1{ grid-template-columns:minmax(0,1fr); }',
    '#mlciModal .mlci-grid4{ grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px; }',
    '#mlciModal .mlci-field{ display:flex; flex-direction:column; gap:5px; min-width:0; }',
    '#mlciModal .mlci-lb{ font-size:11.5px; font-weight:700; color:#93a3bb; padding-left:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }',
    '#mlciModal .mlci-in{ width:100%; min-height:44px; height:44px; border-radius:11px; border:1px solid #2a3750; background:#0d1626; color:#f2f5fb; font-size:16px; font-weight:700; text-align:center; padding:0 6px; outline:none; font-family:inherit; font-variant-numeric:tabular-nums; -moz-appearance:textfield; appearance:textfield; touch-action:manipulation; }',
    '#mlciModal .mlci-in::-webkit-outer-spin-button,',
    '#mlciModal .mlci-in::-webkit-inner-spin-button{ -webkit-appearance:none; margin:0; }',
    '#mlciModal .mlci-in:focus{ border-color:#d4af5f; box-shadow:0 0 0 3px rgba(212,175,95,.2); background:#101b2d; }',
    '#mlciModal .mlci-in.bad{ border-color:#ff6b6b; box-shadow:0 0 0 3px rgba(255,107,107,.16); }',
    '#mlciModal .mlci-note{ font-size:11.5px; color:#7f8ea6; padding:9px 2px 0; line-height:1.45; word-break:keep-all; }',
    '#mlciModal .mlci-err{ font-size:12.5px; font-weight:700; color:#ff8c8c; padding:10px 2px 0; line-height:1.45; word-break:keep-all; }',
    '#mlciModal .mlci-err[hidden]{ display:none !important; }',
    '#mlciModal .mlci-seg{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px; }',
    '#mlciModal .mlci-segbtn{ min-height:46px; border-radius:12px; border:1px solid #2a3750; background:#111c30; color:#c3cfe2; font-size:13.5px; font-weight:700; cursor:pointer; font-family:inherit; touch-action:manipulation; padding:0 8px; }',
    '#mlciModal .mlci-segbtn.on{ background:linear-gradient(135deg,#e8c878,#d4af5f 60%,#bd9442); color:#101827; border-color:#e5c473; }',
    '#mlciModal .mlci-hint{ flex:0 0 auto; font-size:11px; color:#7c8aa1; text-align:center; padding:2px 14px 6px; }',
    '#mlciModal .mlci-foot{ flex:0 0 auto; display:flex; gap:8px; padding:8px 14px calc(12px + env(safe-area-inset-bottom, 0px)); border-top:1px solid rgba(255,255,255,.08); background:rgba(8,13,23,.6); }',
    '#mlciModal .mlci-btn{ min-height:48px; border-radius:13px; font-size:15px; font-weight:800; cursor:pointer; font-family:inherit; touch-action:manipulation; letter-spacing:-.2px; }',
    '#mlciModal .mlci-reset{ flex:0 0 auto; padding:0 15px; background:#121d31; border:1px solid #2c3a54; color:#c7d2e4; }',
    '#mlciModal .mlci-reset:active{ background:#1a2942; }',
    '#mlciModal .mlci-apply{ flex:1 1 auto; background:linear-gradient(135deg,#eccd80,#d4af5f 55%,#b9923f); border:1px solid #e6c578; color:#101827; box-shadow:0 8px 18px rgba(212,175,95,.25); }',
    '#mlciModal .mlci-apply:active{ filter:brightness(.94); }',
    '@media (min-width:600px){ #mlciModal.mlci-wrap{ align-items:center; padding:20px; } #mlciModal .mlci-panel{ border-bottom:1px solid rgba(212,175,95,.42); border-radius:20px; max-height:min(86dvh, 720px); } #mlciModal .mlci-grab{ display:none; } #mlciModal .mlci-head{ padding-top:12px; } }',
    '@media (max-width:358px){ #mlciModal .mlci-grid4{ grid-template-columns:repeat(2,minmax(0,1fr)); } }'
  ].join('\n');

  function ensureCss() {
    if (typeof document === 'undefined' || !document.createElement) return;
    try {
      if (document.getElementById(CSS_ID)) return;
      var st = document.createElement('style');
      st.id = CSS_ID;
      st.textContent = CSS_TEXT;
      var host = document.head || document.documentElement || document.body;
      if (host) host.appendChild(st);
    } catch (e) {}
  }

  function tabByKey(key) {
    var want = String(key == null ? '' : key).toLowerCase();
    for (var i = 0; i < TABS.length; i++) if (TABS[i].key === want) return TABS[i];
    return TABS[0];
  }

  /* 탭 상태(입력칸에 보여줄 문자열 스냅샷)를 cfg 에서 뽑는다 */
  function rawFromCfg(tab, cfg) {
    var out = {};
    if (tab.kind === 'periods') {
      var arr = (cfg && Array.isArray(cfg[tab.key])) ? cfg[tab.key] : [];
      var slots = Math.max(4, arr.length);
      for (var i = 0; i < slots; i++) out['p' + i] = arr[i] != null ? String(arr[i]) : '';
    } else if (tab.kind === 'fields') {
      var obj = plainObj(cfg ? cfg[tab.key] : null);
      for (var j = 0; j < tab.fields.length; j++) {
        var f = tab.fields[j];
        out[f.k] = obj[f.k] != null ? String(obj[f.k]) : '';
      }
    } else if (tab.kind === 'vwap') {
      out.mode = (cfg && cfg.vwap && cfg.vwap.mode === 'all') ? 'all' : 'session';
    }
    return out;
  }

  /* 탭 하나 검증 → { ok:true, value } | { ok:false, msg, field } */
  function validateTab(tab, raw) {
    raw = raw || {};
    if (tab.kind === 'periods') {
      var nums = [];
      var slots = 0;
      for (var q = 0; q < 32; q++) if (Object.prototype.hasOwnProperty.call(raw, 'p' + q)) slots = q + 1;
      if (slots > MAX_PERIODS) return { ok: false, msg: '기간은 최대 ' + MAX_PERIODS + '개까지 넣을 수 있어요', field: 'p' + MAX_PERIODS };
      for (var i = 0; i < slots; i++) {
        var s = String(raw['p' + i] == null ? '' : raw['p' + i]).trim();
        if (s === '') continue;
        if (!/^\d+$/.test(s)) return { ok: false, msg: '기간 ' + (i + 1) + ': 1 이상의 정수를 입력해 주세요', field: 'p' + i };
        var n = parseInt(s, 10);
        if (n < 1 || n > MAX_LEN) return { ok: false, msg: '기간 ' + (i + 1) + ': 1~' + MAX_LEN + ' 사이로 입력해 주세요', field: 'p' + i };
        if (nums.indexOf(n) >= 0) return { ok: false, msg: '같은 기간(' + n + '봉)이 두 번 들어 있어요', field: 'p' + i };
        nums.push(n);
      }
      if (!nums.length) return { ok: false, msg: '기간을 한 칸 이상 입력해 주세요', field: 'p0' };
      nums.sort(function (a, b) { return a - b; });
      return { ok: true, value: nums };
    }
    if (tab.kind === 'fields') {
      var val = {};
      for (var j = 0; j < tab.fields.length; j++) {
        var f = tab.fields[j];
        var s2 = String(raw[f.k] == null ? '' : raw[f.k]).trim().replace(',', '.');
        var okSyntax = f.isFloat ? /^\d+(\.\d+)?$/.test(s2) : /^\d+$/.test(s2);
        if (!okSyntax) {
          return { ok: false, msg: f.label + ': ' + f.min + '~' + f.max + ' 사이 ' + (f.isFloat ? '숫자' : '정수') + '로 입력해 주세요', field: f.k };
        }
        var v = Number(s2);
        if (!(v >= f.min && v <= f.max)) {
          return { ok: false, msg: f.label + ': ' + f.min + '~' + f.max + ' 사이로 입력해 주세요', field: f.k };
        }
        val[f.k] = f.isFloat ? Math.round(v * 100) / 100 : Math.round(v);
      }
      if (tab.key === 'macd' && !(val.fast < val.slow)) {
        return { ok: false, msg: 'MACD: 단기(빠른) EMA는 장기(느린) EMA보다 작아야 해요', field: 'fast' };
      }
      return { ok: true, value: val };
    }
    // vwap
    return { ok: true, value: { mode: raw.mode === 'all' ? 'all' : 'session' } };
  }

  function closeModal(applied, cfg) {
    var st = modalState;
    if (!st) return;
    modalState = null;
    try { document.removeEventListener('keydown', st.onKey, false); } catch (e) {}
    try {
      if (st.els && st.els.wrap) {
        if (st.els.wrap.parentNode) st.els.wrap.parentNode.removeChild(st.els.wrap);
        else if (typeof st.els.wrap.remove === 'function') st.els.wrap.remove();
      }
    } catch (e) {}
    try {
      if (st.prevActive && typeof st.prevActive.focus === 'function') st.prevActive.focus();
    } catch (e) {}
    if (typeof st.onClose === 'function') {
      try { st.onClose(!!applied, cfg || null); } catch (e) {}
    }
  }

  /* 설정 모달 — openCfgModal({ indKey, onChange, onClose })
     · indKey: 'ma'|'ema'|'bb'|'rsi'|'macd'|'stoch'|'ichimoku'|'vwap' 중 열 탭 (없으면 'ma')
     · [적용] → saveCfg() → onChange(저장된 cfg, 활성 탭 key) → 닫힘 · onClose(true, cfg)
     · ✕ / 바깥 클릭 / Esc → 저장 없이 닫힘 · onClose(false, null)
     · 반환: { close(), el } (document 가 없으면 null) */
  function openCfgModal(opts) {
    if (typeof document === 'undefined' || !document.createElement) return null;
    opts = plainObj(opts);
    if (modalState) closeModal(false, null);
    ensureCss();

    var baseCfg = loadCfg();
    var activeTab = tabByKey(opts.indKey);

    var state = {
      baseCfg: baseCfg,
      raw: {},
      active: activeTab.key,
      onChange: opts.onChange,
      onClose: opts.onClose,
      prevActive: null,
      els: {},
      inputs: {},
      onKey: function (ev) {
        if (ev && (ev.key === 'Escape' || ev.key === 'Esc' || ev.keyCode === 27)) closeModal(false, null);
      }
    };
    try { state.prevActive = document.activeElement || null; } catch (e) {}
    for (var ti = 0; ti < TABS.length; ti++) state.raw[TABS[ti].key] = rawFromCfg(TABS[ti], baseCfg);

    var wrap = document.createElement('div');
    wrap.id = MODAL_ID;
    wrap.className = 'mlci-wrap';
    wrap.setAttribute('role', 'dialog');
    wrap.setAttribute('aria-modal', 'true');
    wrap.setAttribute('aria-labelledby', 'mlciTitle');

    var bd = document.createElement('div');
    bd.className = 'mlci-bd';
    bd.addEventListener('click', function () { closeModal(false, null); });
    wrap.appendChild(bd);

    var panel = document.createElement('div');
    panel.className = 'mlci-panel';
    panel.setAttribute('role', 'document');
    wrap.appendChild(panel);

    var grab = document.createElement('div');
    grab.className = 'mlci-grab';
    grab.appendChild(document.createElement('span'));
    panel.appendChild(grab);

    var head = document.createElement('div');
    head.className = 'mlci-head';
    var title = document.createElement('div');
    title.id = 'mlciTitle';
    title.className = 'mlci-title';
    title.textContent = '⚙️ 지표 설정';
    var xBtn = document.createElement('button');
    xBtn.type = 'button';
    xBtn.className = 'mlci-x';
    xBtn.setAttribute('aria-label', '닫기');
    xBtn.textContent = '✕';
    xBtn.addEventListener('click', function () { closeModal(false, null); });
    head.appendChild(title);
    head.appendChild(xBtn);
    panel.appendChild(head);

    var tabsEl = document.createElement('div');
    tabsEl.className = 'mlci-tabs';
    tabsEl.setAttribute('role', 'tablist');
    var tabBtns = {};
    for (var i = 0; i < TABS.length; i++) {
      (function (tb) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'mlci-tab';
        b.setAttribute('role', 'tab');
        b.setAttribute('data-tab', tb.key);
        b.textContent = tb.label;
        b.addEventListener('click', function () { state.active = tb.key; hideError(); render(); });
        tabBtns[tb.key] = b;
        tabsEl.appendChild(b);
      })(TABS[i]);
    }
    panel.appendChild(tabsEl);

    var body = document.createElement('div');
    body.className = 'mlci-body';
    var desc = document.createElement('div');
    desc.className = 'mlci-desc';
    var form = document.createElement('div');
    form.className = 'mlci-form';
    var err = document.createElement('div');
    err.className = 'mlci-err';
    err.setAttribute('role', 'alert');
    err.hidden = true;
    body.appendChild(desc);
    body.appendChild(form);
    body.appendChild(err);
    panel.appendChild(body);

    var hint = document.createElement('div');
    hint.className = 'mlci-hint';
    hint.textContent = '바꾼 값은 [적용]을 눌러야 저장돼요';
    panel.appendChild(hint);

    var foot = document.createElement('div');
    foot.className = 'mlci-foot';
    var resetBtn = document.createElement('button');
    resetBtn.type = 'button';
    resetBtn.className = 'mlci-btn mlci-reset';
    resetBtn.textContent = '기본값 복원';
    var applyBtn = document.createElement('button');
    applyBtn.type = 'button';
    applyBtn.className = 'mlci-btn mlci-apply';
    applyBtn.textContent = '적용';
    foot.appendChild(resetBtn);
    foot.appendChild(applyBtn);
    panel.appendChild(foot);

    state.els = { wrap: wrap, bd: bd, panel: panel, tabsEl: tabsEl, tabBtns: tabBtns, body: body, desc: desc, form: form, err: err, resetBtn: resetBtn, applyBtn: applyBtn };

    function hideError() { err.textContent = ''; err.hidden = true; }
    function showError(msg) { err.textContent = msg; err.hidden = false; }

    function bindInput(inp, tabKey, fieldKey) {
      inp.addEventListener('input', function () {
        var vals = state.raw[tabKey];
        if (vals) vals[fieldKey] = inp.value;
        hideError();
        inp.className = 'mlci-in';
      });
      inp.addEventListener('keydown', function (ev) {
        if (ev && ev.key === 'Enter') {
          if (ev.preventDefault) ev.preventDefault();
          doApply();
        }
      });
    }

    function clearForm() {
      while (form.children && form.children.length) form.removeChild(form.children[0]);
      state.inputs = {};
    }

    /* 활성 탭 칩이 탭 줄 밖(오른쪽 끝)에 숨어 있으면 가운데로 스크롤 — 모바일에서 '일목·VWAP' 탭이 잘려 보이지 않게 */
    function centerActiveTab() {
      try {
        var btn = tabBtns[state.active];
        if (!btn || typeof btn.offsetLeft !== 'number' || !tabsEl || !tabsEl.clientWidth) return;
        var w = btn.offsetWidth || 0;
        var target = btn.offsetLeft - (tabsEl.clientWidth - w) / 2;
        if (target < 0) target = 0;
        tabsEl.scrollLeft = target;
      } catch (e) {}
    }

    function render() {
      for (var k = 0; k < TABS.length; k++) {
        var tb = TABS[k];
        var on = tb.key === state.active;
        var btn = tabBtns[tb.key];
        btn.className = 'mlci-tab' + (on ? ' on' : '');
        btn.setAttribute('aria-selected', on ? 'true' : 'false');
      }
      var tab = tabByKey(state.active);
      desc.textContent = tab.desc || '';
      centerActiveTab();
      clearForm();
      var vals = state.raw[tab.key];

      if (tab.kind === 'periods') {
        var slots = 0;
        for (var p = 0; p < 32; p++) if (Object.prototype.hasOwnProperty.call(vals, 'p' + p)) slots = p + 1;
        slots = Math.max(4, slots);
        var g = document.createElement('div');
        g.className = 'mlci-grid mlci-grid4';
        for (var s = 0; s < slots; s++) {
          var fld = document.createElement('div');
          fld.className = 'mlci-field';
          var lb = document.createElement('label');
          lb.className = 'mlci-lb';
          lb.setAttribute('for', 'mlci_' + tab.key + '_p' + s);
          lb.textContent = '기간 ' + (s + 1);
          var inp = document.createElement('input');
          inp.className = 'mlci-in';
          inp.id = 'mlci_' + tab.key + '_p' + s;
          inp.type = 'number';
          inp.inputMode = 'numeric';
          inp.setAttribute('inputmode', 'numeric');
          inp.setAttribute('min', '1');
          inp.setAttribute('max', String(MAX_LEN));
          inp.setAttribute('step', '1');
          inp.setAttribute('autocomplete', 'off');
          inp.setAttribute('aria-label', tab.label + ' 기간 ' + (s + 1));
          inp.value = vals['p' + s] == null ? '' : String(vals['p' + s]);
          bindInput(inp, tab.key, 'p' + s);
          state.inputs['p' + s] = inp;
          fld.appendChild(lb);
          fld.appendChild(inp);
          g.appendChild(fld);
        }
        form.appendChild(g);
        var note = document.createElement('div');
        note.className = 'mlci-note';
        note.textContent = '빈 칸은 쓰지 않아요 · 최대 ' + MAX_PERIODS + '개 · 숫자는 작은 순서로 자동 정리돼요.';
        form.appendChild(note);
      } else if (tab.kind === 'fields') {
        var g2 = document.createElement('div');
        g2.className = 'mlci-grid' + (tab.fields.length === 1 ? ' mlci-grid1' : '');
        for (var j = 0; j < tab.fields.length; j++) {
          var f = tab.fields[j];
          var fl = document.createElement('div');
          fl.className = 'mlci-field';
          var lb2 = document.createElement('label');
          lb2.className = 'mlci-lb';
          lb2.setAttribute('for', 'mlci_' + tab.key + '_' + f.k);
          lb2.textContent = f.label;
          var in2 = document.createElement('input');
          in2.className = 'mlci-in';
          in2.id = 'mlci_' + tab.key + '_' + f.k;
          in2.type = 'number';
          in2.setAttribute('inputmode', f.isFloat ? 'decimal' : 'numeric');
          in2.setAttribute('min', String(f.min));
          in2.setAttribute('max', String(f.max));
          in2.setAttribute('step', f.isFloat ? '0.1' : '1');
          in2.setAttribute('autocomplete', 'off');
          in2.setAttribute('aria-label', tab.label + ' ' + f.label);
          in2.value = vals[f.k] == null ? '' : String(vals[f.k]);
          bindInput(in2, tab.key, f.k);
          state.inputs[f.k] = in2;
          fl.appendChild(lb2);
          fl.appendChild(in2);
          g2.appendChild(fl);
        }
        form.appendChild(g2);
      } else if (tab.kind === 'vwap') {
        var seg = document.createElement('div');
        seg.className = 'mlci-seg';
        seg.setAttribute('role', 'group');
        seg.setAttribute('aria-label', 'VWAP 다시 계산 기준');
        var choices = [
          { v: 'session', t: '한국 시간 날짜마다 리셋' },
          { v: 'all', t: '전체 기간 누적' }
        ];
        for (var oi = 0; oi < choices.length; oi++) {
          (function (o) {
            var b = document.createElement('button');
            b.type = 'button';
            b.className = 'mlci-segbtn' + (vals.mode === o.v ? ' on' : '');
            b.setAttribute('data-mode', o.v);
            b.setAttribute('aria-pressed', vals.mode === o.v ? 'true' : 'false');
            b.textContent = o.t;
            b.addEventListener('click', function () { vals.mode = o.v; hideError(); render(); });
            seg.appendChild(b);
            state.inputs['mode_' + o.v] = b;
          })(choices[oi]);
        }
        form.appendChild(seg);
        var note2 = document.createElement('div');
        note2.className = 'mlci-note';
        note2.textContent = '리셋: 한국시간 밤 12시(00:00)에 다시 계산 시작해요.';
        form.appendChild(note2);
      }
    }

    function markBad(fieldKey) {
      var inp = state.inputs[fieldKey];
      if (inp) inp.className = (inp.className ? inp.className + ' ' : '') + 'bad';
    }

    function doApply() {
      var next = deepClone(state.baseCfg);
      for (var t = 0; t < TABS.length; t++) {
        var tab = TABS[t];
        var res = validateTab(tab, state.raw[tab.key]);
        if (!res.ok) {
          state.active = tab.key;
          render();
          showError(res.msg);
          if (res.field) markBad(res.field);
          return;
        }
        next[tab.key] = res.value;
      }
      var saved = saveCfg(next);
      if (typeof state.onChange === 'function') {
        try { state.onChange(saved, state.active); } catch (e) {}
      }
      closeModal(true, saved);
    }

    resetBtn.addEventListener('click', function () {
      var tab = tabByKey(state.active);
      state.raw[tab.key] = rawFromCfg(tab, DEFAULT_CFG);
      hideError();
      render();
    });
    applyBtn.addEventListener('click', doApply);

    var host = document.body || document.documentElement;
    if (!host) return null;
    host.appendChild(wrap);
    try { document.addEventListener('keydown', state.onKey, false); } catch (e) {}
    modalState = state;
    render();

    return {
      el: wrap,
      close: function () { closeModal(false, null); }
    };
  }

  /* ════════════════════════════ 공개 API ════════════════════════════ */

  var API = {
    version: VERSION,
    CFG_KEY: CFG_KEY,
    DEFAULT_CFG: DEFAULT_CFG,
    loadCfg: loadCfg,
    saveCfg: saveCfg,
    resetCfg: resetCfg,
    ema: ema,
    emaSet: emaSet,
    vwap: vwap,
    ichimoku: ichimoku,
    stoch: stoch,
    stochRsi: stochRsi,
    snapToOHLC: snapToOHLC,
    measureBox: measureBox,
    rrBox: rrBox,
    parallelChannel: parallelChannel,
    rectBounds: rectBounds,
    openCfgModal: openCfgModal
  };

  root.MLChartInd = API;
  if (typeof module === 'object' && module && module.exports) module.exports = API;
})(typeof window !== 'undefined' ? window : (typeof globalThis !== 'undefined' ? globalThis : this));

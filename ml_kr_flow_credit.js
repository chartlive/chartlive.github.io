/*! ml_kr_flow_credit.js — 마켓라이브 v4.12.97 『🇰🇷 차트 한국 전용 3대장 [수급] [신용] [공매도]』 독립 모듈 v1.0.0
 * ─ 국내 주식 · 코스피/코스닥 지수 **일봉(D)** 차트 하단 보조패널 (해외·코인·분봉은 자동 숨김 + 1줄 안내)
 * ─ 0 의존성 · 외부 라이브러리 0 · CSS 자동 주입(<style id="mlfc-style">) · 모든 클래스 mlfc- 접두사
 * ─ 쓰는 기존 워커 API (새 호출 0):
 *     수급  종목: /kis/trend/stock?code=005930&days=30   (FHPTJ04160001 · fa/oa/pa 억원)
 *     수급  지수: /kis/trend/market?market=KOSPI&days=30 (FHPTJ04040000 · f/o/p 억원)
 *     신용  종목: /kr/credit-balance?symbol=005930&days=40  ← worker_kr_funds_patch.md 신규 패치 (KIS FHPST04760000)
 *     신용  지수: /kr/market-funds (KOFIA 신용공여잔고 추이 kospi/kosdaq · 예탁금 대비 비중)
 *     공매도 종목: /short/stock?code=005930&days=30 (FHPST04830000 · rlim % · se 억원)
 * ─ 공개 API: window.MLKrFlowCredit
 *     configure({ proxyBase, ttlMs, flowDays, creditDays, shortDays })
 *     isKR(item) · isDaily(tf) · shouldShow(item, tf) · hideReason(item, tf) · normalizeItem(item) · hideNotice(item, tf)
 *     fetchFlow(item, opts) · fetchCredit(item, opts) · fetchShort(item, opts) → Promise<model>
 *     buildFlowModel(json, item) · buildCreditModel(json, item, mf) · buildShortModel(json)
 *     mount(container, opts) → ctrl { setItem(item, tf), setTab(tab), refresh(), destroy(), state }
 *         opts = { item, tf, proxyBase, fetchImpl, ttlMs, defaultTab:'flow'|'credit'|'short' }
 *     paintFlow(canvas, model, o) · paintCredit(canvas, model, o) · paintShort(canvas, model, o)
 *     injectStyles()
 *     _test: { ... }
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(root);
  else root.MLKrFlowCredit = factory(root);
})(typeof globalThis !== 'undefined' ? globalThis : this, function (root) {
  'use strict';

  var VERSION = '1.0.0';
  var CFG = {
    proxyBase: 'https://chartlive-proxy.chartlive.workers.dev',
    ttlMs: 10 * 60 * 1000,     /* 브라우저 메모리 캐시 10분 (워커가 따로 캐시) */
    flowDays: 30,
    creditDays: 40,
    shortDays: 30
  };
  var DOC = (typeof document !== 'undefined') ? document : null;
  var FONT = '"Pretendard Variable",Pretendard,-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif';
  var STYLE_ID = 'mlfc-style';
  var TABS = ['flow', 'credit', 'short'];
  var TAB_LB = { flow: '수급', credit: '신용', short: '공매도' };
  var TAB_OBJ = { flow: '수급을', credit: '신용을', short: '공매도를' };
  var COLORS = { foreign: '#f0b90b', inst: '#a78bfa', retail: '#4f7cff', credit: '#4f7cff', kospi: '#f0b90b', kosdaq: '#2dd4bf', short: '#ff6b6b' };
  var memCache = {};           /* url → { t, d } */

  /* ═══════════════════════════ 유틸 ═══════════════════════════ */

  function isNum(v) { return typeof v === 'number' && Number.isFinite(v); }
  function toNum(v) {
    if (typeof v === 'number') return Number.isFinite(v) ? v : null;
    if (typeof v === 'string' && v.trim() !== '') { var n = Number(v.replace(/,/g, '')); return Number.isFinite(n) ? n : null; }
    return null;
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return c === '&' ? '&amp;' : c === '<' ? '&lt;' : c === '>' ? '&gt;' : c === '"' ? '&quot;' : '&#39;';
    });
  }
  function comma(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function clamp(v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); }
  function dash(ymd) { var s = String(ymd || ''); return /^\d{8}$/.test(s) ? s.slice(0, 4) + '-' + s.slice(4, 6) + '-' + s.slice(6, 8) : ''; }
  function dateSlash(date) { var m = /^\d{4}-(\d{2})-(\d{2})$/.exec(String(date || '')); return m ? m[1] + '/' + m[2] : ''; }
  function dateShort(date) { var m = /^\d{4}-(\d{2})-(\d{2})$/.exec(String(date || '')); return m ? m[1] + '.' + m[2] : ''; }
  function isLight() {
    try { return !!(DOC && DOC.documentElement && DOC.documentElement.getAttribute('data-theme') === 'light'); } catch (_) { return false; }
  }
  function hexA(hex, a) {
    var h = String(hex || '#f0b90b').replace('#', '');
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    var r = parseInt(h.slice(0, 2), 16), g = parseInt(h.slice(2, 4), 16), b = parseInt(h.slice(4, 6), 16);
    return 'rgba(' + r + ',' + g + ',' + b + ',' + a + ')';
  }
  function sumLast(arr, k) {
    var s = 0, c = 0;
    for (var i = Math.max(0, arr.length - k); i < arr.length; i++) if (isNum(arr[i])) { s += arr[i]; c++; }
    return c ? s : null;
  }
  function avgLast(arr, k) {
    var s = 0, c = 0;
    for (var i = Math.max(0, arr.length - k); i < arr.length; i++) if (isNum(arr[i])) { s += arr[i]; c++; }
    return c ? s / c : null;
  }
  function csum(arr) {
    var out = [], s = 0, has = false;
    for (var i = 0; i < arr.length; i++) {
      if (isNum(arr[i])) { s += arr[i]; has = true; }
      out.push(has ? s : null);
    }
    return out;
  }

  /* ── 표시 포맷: 수급 값은 '억원' 단위 숫자 ── */
  function fmtEok(v) {
    if (!isNum(v)) return '–';
    var a = Math.abs(v);
    if (a >= 10000) return (v / 10000).toFixed(2) + '조';
    return comma(v) + '억';
  }
  function fmtSignedEok(v) {
    if (!isNum(v)) return '–';
    if (Math.abs(v) < 0.5) return '0억';
    var a = Math.abs(v);
    var s = v > 0 ? '+' : '-';
    if (a >= 10000) return s + (a / 10000).toFixed(2) + '조';
    return s + comma(a) + '억';
  }
  /* 신용·잔고 등 원 단위 금액 → 조/억 */
  function fmtWon(v) {
    if (!isNum(v)) return '–';
    var a = Math.abs(v), sign = v < 0 ? '-' : '';
    if (a >= 1e12) return sign + (a / 1e12).toFixed(2) + '조';
    if (a >= 1e8) return sign + comma(a / 1e8) + '억';
    if (a >= 1e4) return sign + comma(a / 1e4) + '만';
    return sign + comma(a) + '원';
  }
  function fmtSignedWon(chg) {
    if (!isNum(chg)) return '–';
    if (chg === 0) return '0';
    var a = Math.abs(chg);
    if (a >= 1e12) return (a / 1e12).toFixed(2) + '조';
    if (a >= 1e8) { var e = a / 1e8; return (e >= 100 ? comma(e) : String(Math.round(e * 10) / 10)) + '억'; }
    if (a >= 1e4) return comma(a / 1e4) + '만';
    return comma(a) + '원';
  }
  function fmtPct(v, dp) {
    if (!isNum(v)) return '–';
    dp = (dp == null) ? 2 : dp;
    return v.toFixed(dp) + '%';
  }
  function fmtSignedPct(v) {
    if (!isNum(v)) return '–';
    if (Math.abs(v) < 0.005) return '0%';
    return (v > 0 ? '+' : '-') + Math.abs(v).toFixed(2) + '%';
  }
  function axisFmt(v, unit) {
    if (!isNum(v)) return '';
    if (unit === 'pct') return (Math.abs(v) >= 100 ? comma(v) : (Math.round(v * 100) / 100)) + '%';
    if (unit === 'eok') {
      var a = Math.abs(v);
      if (a >= 10000) return (v / 10000).toFixed(1) + '조';
      return comma(v) + '억';
    }
    var b = Math.abs(v);
    if (b >= 1e12) return (v / 1e12).toFixed(1) + '조';
    if (b >= 1e8) return comma(v / 1e8) + '억';
    if (b >= 1e4) return comma(v / 1e4) + '만';
    return comma(v);
  }

  /* ═══════════════════════════ 항목 판별 ═══════════════════════════ */

  function normalizeItem(item) {
    if (!item || typeof item !== 'object') {
      return { ok: false, isKR: false, isIndex: false, indexKey: '', code: '', market: '', name: '' };
    }
    var cat = String(item.cat || '').toLowerCase();
    var src = String(item.src || '').toLowerCase();
    var key = String(item.key || item.tk || item.id || '').trim();
    var tk = String(item.tk || '').trim();
    var isKR = (item.mk === 'KR') || src === 'nstk' || src === 'nidx' || (cat === 'stk' && /^\d{6}$/.test(tk || key));
    var isIdx = cat === 'idx';
    var code = '';
    if (cat === 'stk') code = /^\d{6}$/.test(tk) ? tk : (/^\d{6}$/.test(key) ? key : '');
    var indexKey = '';
    if (isIdx) {
      var up = key.toUpperCase();
      if (up === 'KOSPI' || String(item.id).toLowerCase() === 'kospi') indexKey = 'KOSPI';
      else if (up === 'KOSDAQ' || String(item.id).toLowerCase() === 'kosdaq') indexKey = 'KOSDAQ';
      else if (up === 'KPI200' || up === 'KOSPI200' || String(item.id).toLowerCase() === 'kospi200') indexKey = '';  /* 코스피200 → 미지원 */
    }
    var market = indexKey || (item.market ? String(item.market).toUpperCase() : '');
    var name = String(item.ko || item.name || item.nm || tk || key || '');
    return {
      ok: true, isKR: !!isKR, isIndex: isIdx, indexKey: indexKey, code: code, market: market, name: name
    };
  }
  function isKR(item) {
    var ni = normalizeItem(item);
    if (!ni.isKR) return false;
    if (ni.isIndex) return !!ni.indexKey;
    return !!ni.code;
  }
  function isDaily(tf) { return String(tf || '').toUpperCase() === 'D'; }
  /* 숨김 사유: '' 이면 표시 · 'overseas' | 'intraday' | 'unsupported-index' | 'noitem' | 'futures' */
  function hideReason(item, tf) {
    if (!item || typeof item !== 'object') return 'noitem';
    var cat = String(item.cat || '').toLowerCase();
    var ni = normalizeItem(item);
    if (cat === 'fut' || cat === 'coin' || cat === 'crypto') return 'overseas';
    if (!ni.isKR) return 'overseas';
    if (ni.isIndex && !ni.indexKey) return 'unsupported-index';
    if (!ni.isIndex && !ni.code) return 'overseas';
    if (!isDaily(tf)) return 'intraday';
    return '';
  }
  function shouldShow(item, tf) { return hideReason(item, tf) === ''; }
  function hideNotice(item, tf) {
    var r = hideReason(item, tf);
    if (!r) return '';
    if (r === 'intraday') return '🇰🇷 수급·신용·공매도는 일봉(D) 차트에서 보여요 — 지금은 분·시간봉이에요';
    if (r === 'unsupported-index') return '🇰🇷 코스피200 지수는 수급·신용·공매도 데이터가 없어요 — 코스피·코스닥 지수나 개별 종목에서 확인하세요';
    if (r === 'futures') return '🇰🇷 수급·신용·공매도는 국내 주식·지수 일봉에서만 보여요';
    return '🇰🇷 수급·신용·공매도는 국내 주식·지수 일봉 차트에서만 보여요';
  }

  /* ═══════════════════════════ 데이터 요청 ═══════════════════════════ */

  function proxyUrl(path) { return String(CFG.proxyBase).replace(/\/+$/, '') + path; }
  function getJSON(url, opts) {
    var ttl = (opts && opts.ttlMs != null) ? opts.ttlMs : CFG.ttlMs;
    var now = Date.now();
    if (memCache[url] && now - memCache[url].t < ttl) return Promise.resolve(memCache[url].d);
    var fi = (opts && opts.fetchImpl) || (typeof fetch === 'function' ? fetch : null);
    if (!fi) return Promise.reject(new Error('fetch unavailable'));
    return Promise.resolve().then(function () { return fi(url, { headers: { accept: 'application/json' } }); })
      .then(function (res) {
        if (!res || !(res.ok || res.status === 200)) {
          var err = new Error('HTTP ' + (res && res.status));
          err.status = res && res.status;
          throw err;
        }
        return res.json();
      })
      .then(function (j) { memCache[url] = { t: Date.now(), d: j }; return j; });
  }
  function clearCache() { memCache = {}; }

  function fetchFlowJson(item, opts) {
    var ni = normalizeItem(item);
    if (ni.isIndex) {
      if (!ni.indexKey) return Promise.reject(new Error('지원하지 않는 지수'));
      return getJSON(proxyUrl('/kis/trend/market?market=' + encodeURIComponent(ni.indexKey) + '&days=' + CFG.flowDays), opts);
    }
    return getJSON(proxyUrl('/kis/trend/stock?code=' + encodeURIComponent(ni.code) + '&days=' + CFG.flowDays), opts);
  }
  function fetchFlow(item, opts) {
    return fetchFlowJson(item, opts).then(function (j) { return buildFlowModel(j, item); });
  }
  function fetchCredit(item, opts) {
    var ni = normalizeItem(item);
    if (ni.isIndex) {
      return getJSON(proxyUrl('/kr/market-funds'), opts).then(function (mf) { return buildCreditModel(null, item, mf); });
    }
    return getJSON(proxyUrl('/kr/credit-balance?symbol=' + encodeURIComponent(ni.code) + '&days=' + CFG.creditDays), opts)
      .then(function (j) { return buildCreditModel(j, item, null); })
      .catch(function (e) {
        /* 종목별 신용 API 가 아직 없거나 실패하면 → 시장 전체(코스피) 신용 추이로 정직하게 폴백 */
        return getJSON(proxyUrl('/kr/market-funds'), opts).then(function (mf) {
          var m = buildCreditModel(null, { cat: 'idx', id: 'kospi', key: 'KOSPI', mk: 'KR', ko: ni.name }, mf);
          if (m && m.ok) {
            m.fallback = true;
            m.fallbackFrom = ni.code;
            m.note = '종목별 신용잔고를 불러오지 못해 시장 전체(코스피) 신용융자 추이를 보여줘요';
          }
          return m;
        }).catch(function () {
          return { ok: false, error: '신용 데이터를 불러오지 못했어요' + (e && e.status ? ' (HTTP ' + e.status + ')' : '') };
        });
      });
  }
  function fetchShort(item, opts) {
    var ni = normalizeItem(item);
    if (ni.isIndex) {
      return Promise.resolve({ ok: false, na: true, error: '지수는 개별 종목 공매도 추이가 없어요 — 종목 차트에서 확인해 주세요' });
    }
    return getJSON(proxyUrl('/short/stock?code=' + encodeURIComponent(ni.code) + '&days=' + CFG.shortDays), opts)
      .then(function (j) { return buildShortModel(j); });
  }

  /* ═══════════════════════════ 모델 빌드 (순수 함수) ═══════════════════════════ */

  function buildFlowModel(json, item) {
    if (!json || json.ok === false) return { ok: false, error: (json && (json.error || json.note)) || '수급 데이터가 없어요' };
    var rows = Array.isArray(json.rows) ? json.rows.slice() : [];
    if (!rows.length) return { ok: false, error: '수급 데이터가 없어요' };
    var ni = normalizeItem(item);
    var isMkt = ni.isIndex || json.market === 'KOSPI' || json.market === 'KOSDAQ';
    rows.sort(function (a, b) { return String(a.d) < String(b.d) ? -1 : (String(a.d) > String(b.d) ? 1 : 0); });
    var days = [], dates = [], foreign = [], inst = [], retail = [], close = [];
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i] || {};
      var d = String(r.d || '');
      if (!/^\d{8}$/.test(d)) continue;
      var f = isMkt ? toNum(r.f) : toNum(r.fa);
      var o = isMkt ? toNum(r.o) : toNum(r.oa);
      var p = isMkt ? toNum(r.p) : toNum(r.pa);
      var c = toNum(r.close != null ? r.close : r.c);
      var date = dash(d);
      dates.push(date);
      foreign.push(f); inst.push(o); retail.push(p); close.push(c);
      days.push({ d: d, date: date, foreign: f, inst: o, retail: p, close: c });
    }
    if (!dates.length) return { ok: false, error: '수급 날짜가 없어요' };
    var n = dates.length;
    return {
      ok: true, kind: isMkt ? 'market' : 'stock',
      name: ni.name, code: ni.code, market: isMkt ? (ni.indexKey || json.market || 'KOSPI') : (ni.market || ''),
      unit: '억원', dates: dates, days: days, foreign: foreign, inst: inst, retail: retail, close: close,
      sums: {
        f5: sumLast(foreign, 5), i5: sumLast(inst, 5), p5: sumLast(retail, 5),
        f20: sumLast(foreign, 20), i20: sumLast(inst, 20), p20: sumLast(retail, 20)
      },
      lastDate: dates[n - 1], prevDate: n > 1 ? dates[n - 2] : '',
      src: json.src || 'kis', phase: json.phase || ''
    };
  }

  /* mf(선택): /kr/market-funds 응답 — 지수 신용(코스피/코스닥) · 종목 실패 시 폴백 */
  function buildCreditModel(json, item, mf) {
    var ni = normalizeItem(item);
    if (mf && (ni.isIndex || !json || json.ok === false)) {
      var rawDays = Array.isArray(mf.days) ? mf.days.slice() : (Array.isArray(mf.capital) ? mf.capital : []);
      if (!rawDays.length) return { ok: false, error: '시장 신용 데이터가 없어요' };
      var idxKey = ni.indexKey || 'KOSPI';
      var days = [];
      for (var k = 0; k < rawDays.length; k++) {
        var d = rawDays[k] || {};
        var date = d.date || dash(d.basDt);
        if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) continue;
        var v = idxKey === 'KOSDAQ' ? toNum(d.kosdaq != null ? d.kosdaq : d.crdTrFingKosdaq) : toNum(d.kospi != null ? d.kospi : d.crdTrFingScrs);
        var dep = toNum(d.deposit != null ? d.deposit : d.invrDpsgAmt);
        if (v == null) continue;
        days.push({ d: String(d.basDt || ''), date: date, v: v, gvrt: null, ratio: (dep && dep > 0) ? Math.round(v / dep * 1000) / 10 : null, close: null, qty: null });
      }
      days.sort(function (a, b) { return a.date < b.date ? -1 : 1; });
      if (!days.length) return { ok: false, error: '지수 신용 데이터가 없어요' };
      var slice = days.slice(-CFG.creditDays);
      var values = slice.map(function (x) { return x.v; });
      var ratios = slice.map(function (x) { return x.ratio; });
      var dst = slice.map(function (x) { return x.date; });
      var nn = slice.length;
      var lastV = slice[nn - 1].v, prevV = nn > 1 ? slice[nn - 2].v : null;
      var chg = (prevV != null) ? lastV - prevV : null;
      return {
        ok: true, kind: 'index', indexKey: idxKey,
        label: (idxKey === 'KOSDAQ' ? '코스닥' : '코스피') + ' 신용융자',
        name: idxKey === 'KOSDAQ' ? '코스닥' : '코스피',
        unit: 'won', dates: dst, values: values, ratio: ratios, gvrt: null, days: slice,
        v: lastV, prev: prevV, chg: chg, pct: (chg != null && prevV) ? Math.round(chg / prevV * 10000) / 100 : null,
        lastRatio: ratios[nn - 1], ratioChg: (nn > 1 && isNum(ratios[nn - 1]) && isNum(ratios[nn - 2])) ? Math.round((ratios[nn - 1] - ratios[nn - 2]) * 10) / 10 : null,
        lastDate: dst[nn - 1], prevDate: nn > 1 ? dst[nn - 2] : '',
        provider: '금융투자협회 (KOFIA)', fallback: false
      };
    }
    if (!json || json.ok === false) return { ok: false, error: (json && (json.error || '')) || '신용 데이터가 없어요' };
    var rows = Array.isArray(json.rows) ? json.rows.slice() : [];
    if (!rows.length) return { ok: false, error: (json && json.error) || '신용 데이터가 없어요' };
    rows.sort(function (a, b) { return String(a.d) < String(b.d) ? -1 : (String(a.d) > String(b.d) ? 1 : 0); });
    var sdays = [], sdates = [], svals = [], sgvrt = [];
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i] || {};
      var dd = String(r.d || '');
      if (!/^\d{8}$/.test(dd)) continue;
      var amount = toNum(r.amt);
      var g = toNum(r.gvrt);
      sdates.push(dash(dd)); svals.push(amount); sgvrt.push(g);
      sdays.push({ d: dd, date: dash(dd), v: amount, gvrt: g, ratio: null, close: toNum(r.c), qty: toNum(r.qty) });
    }
    if (!sdates.length) return { ok: false, error: '신용 날짜가 없어요' };
    var m = sdates.length;
    var lv = svals[m - 1], pv = m > 1 ? svals[m - 2] : null;
    var lc = (lv != null && pv != null) ? lv - pv : null;
    return {
      ok: true, kind: 'stock', label: '신용융자 잔고', name: ni.name, code: ni.code,
      unit: 'won', dates: sdates, values: svals, gvrt: sgvrt, ratio: null, days: sdays,
      v: lv, prev: pv, chg: lc, pct: (lc != null && pv) ? Math.round(lc / pv * 10000) / 100 : null,
      lastGvrt: sgvrt[m - 1], gvrtChg: (m > 1 && isNum(sgvrt[m - 1]) && isNum(sgvrt[m - 2])) ? Math.round((sgvrt[m - 1] - sgvrt[m - 2]) * 10) / 10 : null,
      lastQty: sdays[m - 1].qty,
      lastDate: sdates[m - 1], prevDate: m > 1 ? sdates[m - 2] : '',
      provider: '한국투자증권 OpenAPI (KIS)', todayPending: !!json.todayPending, fallback: false
    };
  }

  function buildShortModel(json) {
    if (!json || json.ok === false) return { ok: false, error: (json && (json.error || json.note)) || '공매도 데이터가 없어요' };
    var rows = Array.isArray(json.rows) ? json.rows.slice() : [];
    if (!rows.length) return { ok: false, error: '공매도 데이터가 없어요' };
    rows.sort(function (a, b) { return String(a.d) < String(b.d) ? -1 : (String(a.d) > String(b.d) ? 1 : 0); });
    var dates = [], vals = [], ses = [], qty = [], days = [];
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i] || {};
      var d = String(r.d || '');
      if (!/^\d{8}$/.test(d)) continue;
      var pct = toNum(r.rlim);
      var se = toNum(r.se);
      dates.push(dash(d)); vals.push(pct); ses.push(se); qty.push(toNum(r.qty));
      days.push({ d: d, date: dash(d), pct: pct, se: se, qty: toNum(r.qty), vol: toNum(r.vol), close: toNum(r.c) });
    }
    if (!dates.length) return { ok: false, error: '공매도 날짜가 없어요' };
    var n = dates.length;
    return {
      ok: true, kind: 'stock', label: '공매도 비중',
      unit: 'pct', dates: dates, values: vals, se: ses, days: days,
      v: vals[n - 1], prev: n > 1 ? vals[n - 2] : null,
      avg5: avgLast(vals, 5),
      lastSe: ses[n - 1], lastQty: qty[n - 1],
      lastDate: dates[n - 1], prevDate: n > 1 ? dates[n - 2] : '',
      todayPending: !!json.todayPending, provider: '한국투자증권 OpenAPI (KIS)'
    };
  }

  /* ═══════════════════════════ 배지·읽기줄 HTML ═══════════════════════════ */

  function signCls(v) { return !isNum(v) ? 'flat' : (v > 0 ? 'up' : (v < 0 ? 'down' : 'flat')); }
  function badge(label, val, cls) {
    return '<span class="mlfc-badge">' + esc(label) + ' <b class="' + (cls || '') + '">' + esc(val) + '</b></span>';
  }
  function flowBadgesHtml(m) {
    return badge('외국인 5일 누적', fmtSignedEok(m.sums.f5), signCls(m.sums.f5))
      + badge('기관 5일 누적', fmtSignedEok(m.sums.i5), signCls(m.sums.i5))
      + badge('개인 5일 누적', fmtSignedEok(m.sums.p5), signCls(m.sums.p5));
  }
  function creditBadgesHtml(m) {
    if (m.kind === 'index') {
      return badge(m.label, fmtWon(m.v), '')
        + badge('전일 대비', (isNum(m.chg) && m.chg !== 0 ? (m.chg > 0 ? '▲ ' : '▼ ') : '') + fmtSignedWon(m.chg), signCls(m.chg))
        + badge('신용잔고율', isNum(m.lastRatio) ? m.lastRatio.toFixed(1) + '%' : '–', '');
    }
    return badge('신용융자 잔고', fmtWon(m.v), '')
      + badge('전일 대비', (isNum(m.chg) && m.chg !== 0 ? (m.chg > 0 ? '▲ ' : '▼ ') : '') + fmtSignedWon(m.chg), signCls(m.chg))
      + (isNum(m.lastGvrt) ? badge('담보비율', m.lastGvrt.toFixed(1) + '%', '') : '');
  }
  function shortBadgesHtml(m) {
    return badge('공매도 비중', fmtPct(m.v, 2), '')
      + badge('5일 평균', fmtPct(m.avg5, 2), '')
      + badge('공매도 대금', isNum(m.lastSe) ? m.lastSe.toFixed(1) + '억' : '–', '');
  }

  function flowReadout(m, idx) {
    var i = (typeof idx === 'number' && idx >= 0) ? idx : m.dates.length - 1;
    if (i < 0 || i >= m.dates.length) return '';
    return dateSlash(m.dates[i]) + ' · 외국인 ' + fmtSignedEok(m.foreign[i]) + ' · 기관 ' + fmtSignedEok(m.inst[i]) + ' · 개인 ' + fmtSignedEok(m.retail[i]);
  }
  function creditReadout(m, idx) {
    var i = (typeof idx === 'number' && idx >= 0) ? idx : m.dates.length - 1;
    if (i < 0 || i >= m.dates.length) return '';
    var s = dateSlash(m.dates[i]) + ' · ' + (m.kind === 'index' ? m.label : '신용융자') + ' ' + fmtWon(m.values[i]);
    if (m.kind === 'index') {
      if (isNum(m.ratio[i])) s += ' · 예탁금 대비 ' + m.ratio[i].toFixed(1) + '%';
    } else if (isNum(m.gvrt[i])) {
      s += ' · 담보비율 ' + m.gvrt[i].toFixed(1) + '%';
    }
    if (i > 0 && isNum(m.values[i]) && isNum(m.values[i - 1])) {
      var chg = m.values[i] - m.values[i - 1];
      s += ' · 전일 대비 ' + (chg > 0 ? '▲\u00a0' : chg < 0 ? '▼\u00a0' : '') + fmtSignedWon(chg);
    }
    return s;
  }
  function shortReadout(m, idx) {
    var i = (typeof idx === 'number' && idx >= 0) ? idx : m.dates.length - 1;
    if (i < 0 || i >= m.dates.length) return '';
    var s = dateSlash(m.dates[i]) + ' · 공매도 비중 ' + fmtPct(m.values[i], 2);
    if (isNum(m.se[i])) s += ' · 대금 ' + m.se[i].toFixed(1) + '억';
    if (i > 0 && isNum(m.values[i]) && isNum(m.values[i - 1])) {
      var d = m.values[i] - m.values[i - 1];
      s += ' · 전일 대비 ' + (d > 0 ? '+' : '') + d.toFixed(2) + '%p';
    }
    return s;
  }

  /* ═══════════════════════════ Canvas ═══════════════════════════ */

  function setupCanvas(canvas, defH) {
    var rect = typeof canvas.getBoundingClientRect === 'function' ? canvas.getBoundingClientRect() : null;
    var cssW = Math.max(160, Math.round((rect && rect.width) || canvas.clientWidth || 330));
    var cssH = Math.max(110, Math.round((rect && rect.height) || canvas.clientHeight || defH || 190));
    var dpr = Math.min(3, (root.devicePixelRatio && root.devicePixelRatio > 0) ? root.devicePixelRatio : 1);
    var pw = Math.round(cssW * dpr), ph = Math.round(cssH * dpr);
    if (canvas.width !== pw) canvas.width = pw;
    if (canvas.height !== ph) canvas.height = ph;
    var ctx = canvas.getContext('2d');
    if (!ctx) return null;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, cssW, cssH);
    return { ctx: ctx, cssW: cssW, cssH: cssH };
  }
  function themeColors() {
    var light = isLight();
    return {
      light: light,
      grid: light ? 'rgba(15,23,42,.09)' : 'rgba(255,255,255,.075)',
      zero: light ? 'rgba(15,23,42,.28)' : 'rgba(255,255,255,.26)',
      tx: light ? '#6e7a8c' : '#7b8799',
      cross: light ? 'rgba(15,23,42,.36)' : 'rgba(255,255,255,.38)',
      dotBg: light ? '#ffffff' : '#0b111e'
    };
  }
  function drawGrid(ctx, padL, padT, plotW, plotH, yMin, yMax, unit, showZero) {
    var th = themeColors();
    ctx.font = '600 9.5px ' + FONT;
    ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    ctx.lineWidth = 1;
    for (var g = 0; g <= 3; g++) {
      var gv = yMax - ((yMax - yMin) * g) / 3;
      var gy = Math.round(padT + (plotH * g) / 3) + 0.5;
      ctx.strokeStyle = th.grid;
      ctx.beginPath(); ctx.moveTo(padL, gy); ctx.lineTo(padL + plotW, gy); ctx.stroke();
      ctx.fillStyle = th.tx;
      ctx.fillText(axisFmt(gv, unit), padL - 6, gy);
    }
    if (showZero && yMin < 0 && yMax > 0) {
      var zy = Math.round(padT + (1 - (0 - yMin) / (yMax - yMin)) * plotH) + 0.5;
      ctx.strokeStyle = th.zero;
      ctx.beginPath(); ctx.moveTo(padL, zy); ctx.lineTo(padL + plotW, zy); ctx.stroke();
    }
  }
  function drawXLabels(ctx, padL, padT, plotW, plotH, dates, xAt) {
    var th = themeColors();
    var n = dates.length;
    ctx.font = '600 9.5px ' + FONT;
    ctx.textBaseline = 'top';
    ctx.fillStyle = th.tx;
    var idxs = n <= 1 ? [0] : [0, Math.round((n - 1) / 3), Math.round(((n - 1) * 2) / 3), n - 1];
    var seen = {};
    for (var k = 0; k < idxs.length; k++) {
      var ix = idxs[k];
      if (seen[ix]) continue; seen[ix] = 1;
      ctx.textAlign = ix === 0 ? 'left' : (ix === n - 1 ? 'right' : 'center');
      ctx.fillText(dateSlash(dates[ix]), xAt(ix), padT + plotH + 7);
    }
  }
  function emptyText(ctx, cssW, cssH, msg) {
    var th = themeColors();
    ctx.fillStyle = th.tx; ctx.font = '600 11px ' + FONT; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(msg || '표시할 데이터가 없어요', cssW / 2, cssH / 2);
  }

  /* 수급 — bar: 일별 3색 막대 · cum: 누적 3선 */
  function paintFlow(canvas, model, o) {
    if (!canvas || typeof canvas.getContext !== 'function' || !model || !model.ok) return null;
    o = o || {};
    var mode = o.mode === 'cum' ? 'cum' : 'bar';
    var sc = setupCanvas(canvas, 190);
    if (!sc) return null;
    var ctx = sc.ctx, W = sc.cssW, H = sc.cssH;
    var th = themeColors();
    var padL = 46, padR = 8, padT = 10, padB = 20;
    var plotW = Math.max(10, W - padL - padR), plotH = Math.max(10, H - padT - padB);
    var n = model.dates.length;

    var series = mode === 'cum'
      ? [csum(model.foreign), csum(model.inst), csum(model.retail)]
      : [model.foreign, model.inst, model.retail];
    var colors = [COLORS.foreign, COLORS.inst, COLORS.retail];
    var mn = Infinity, mx = -Infinity;
    for (var s = 0; s < series.length; s++) for (var i = 0; i < n; i++) {
      var v = series[s][i];
      if (isNum(v)) { if (v < mn) mn = v; if (v > mx) mx = v; }
    }
    if (!(mx > -Infinity)) { emptyText(ctx, W, H); return null; }
    if (mode === 'bar') { mn = Math.min(0, mn); mx = Math.max(0, mx); }
    if (mx === mn) { mn -= 1; mx += 1; }
    var span = mx - mn;
    var yMin = mn - span * 0.08, yMax = mx + span * 0.08;

    function slotX(i) { return padL + (i + 0.5) * (plotW / n); }
    function lineX(i) { return padL + (n <= 1 ? plotW / 2 : (i / (n - 1)) * plotW); }
    function xAt(i) { return mode === 'bar' ? slotX(i) : lineX(i); }
    function yAt(v) { return padT + (1 - (v - yMin) / (yMax - yMin)) * plotH; }
    function idxAt(px) {
      if (mode === 'bar') return clamp(Math.floor(((px - padL) / plotW) * n), 0, n - 1);
      if (n <= 1) return n - 1;
      return clamp(Math.round(((px - padL) / plotW) * (n - 1)), 0, n - 1);
    }

    drawGrid(ctx, padL, padT, plotW, plotH, yMin, yMax, 'eok', mode === 'bar');
    drawXLabels(ctx, padL, padT, plotW, plotH, model.dates, xAt);

    if (mode === 'bar') {
      var slotW = plotW / n;
      var groupW = Math.max(3, slotW * 0.74);
      var gap = Math.max(0.6, groupW * 0.06);
      var bw = Math.max(1, (groupW - gap * 2) / 3);
      var y0 = yAt(0);
      for (var d = 0; d < n; d++) {
        var x0 = slotX(d) - groupW / 2;
        for (var k = 0; k < 3; k++) {
          var val = series[k][d];
          if (!isNum(val) || val === 0) continue;
          var bx = x0 + k * (bw + gap);
          var by = yAt(val);
          var top = Math.min(by, y0), hBar = Math.max(1, Math.abs(by - y0));
          ctx.fillStyle = hexA(colors[k], val < 0 ? 0.62 : 0.92);
          ctx.fillRect(bx, top, bw, hBar);
        }
      }
    } else {
      for (var s2 = 0; s2 < 3; s2++) {
        var arr = series[s2];
        ctx.beginPath();
        var started = false;
        for (var j = 0; j < n; j++) {
          if (!isNum(arr[j])) { started = false; continue; }
          var px = lineX(j), py = yAt(arr[j]);
          if (!started) { ctx.moveTo(px, py); started = true; } else ctx.lineTo(px, py);
        }
        ctx.strokeStyle = colors[s2]; ctx.lineWidth = 1.8; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
        ctx.stroke();
      }
    }

    /* 크로스헤어 */
    var hi = (typeof o.hi === 'number' && o.hi >= 0 && o.hi < n) ? o.hi : -1;
    if (hi >= 0) {
      var hx = xAt(hi);
      ctx.save();
      ctx.strokeStyle = th.cross; ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.moveTo(hx, padT); ctx.lineTo(hx, padT + plotH); ctx.stroke();
      ctx.restore();
      if (mode === 'cum') {
        for (var s3 = 0; s3 < 3; s3++) {
          if (!isNum(series[s3][hi])) continue;
          var dy = yAt(series[s3][hi]);
          ctx.beginPath(); ctx.arc(hx, dy, 3.2, 0, Math.PI * 2); ctx.fillStyle = th.dotBg; ctx.fill();
          ctx.lineWidth = 2; ctx.strokeStyle = colors[s3]; ctx.stroke();
        }
      }
    }

    return { padL: padL, padT: padT, plotW: plotW, plotH: plotH, n: n, mode: mode, cssW: W, cssH: H, xAt: xAt, idxAt: idxAt, hi: hi };
  }

  /* 신용 — 선 + 영역 */
  function paintCredit(canvas, model, o) {
    if (!canvas || typeof canvas.getContext !== 'function' || !model || !model.ok) return null;
    o = o || {};
    var sc = setupCanvas(canvas, 190);
    if (!sc) return null;
    var ctx = sc.ctx, W = sc.cssW, H = sc.cssH;
    var th = themeColors();
    var padL = 46, padR = 8, padT = 10, padB = 20;
    var plotW = Math.max(10, W - padL - padR), plotH = Math.max(10, H - padT - padB);
    var n = model.dates.length;
    var vals = model.values;
    var color = model.kind === 'index' ? (model.indexKey === 'KOSDAQ' ? COLORS.kosdaq : COLORS.kospi) : COLORS.credit;

    var mn = Infinity, mx = -Infinity;
    for (var i = 0; i < n; i++) if (isNum(vals[i])) { if (vals[i] < mn) mn = vals[i]; if (vals[i] > mx) mx = vals[i]; }
    if (!(mx > -Infinity)) { emptyText(ctx, W, H); return null; }
    if (mx === mn) { var p0 = Math.max(Math.abs(mx) * 0.01, 1); mn -= p0; mx += p0; }
    var span = mx - mn;
    var yMin = mn - span * 0.10, yMax = mx + span * 0.10;

    function xAt(i) { return padL + (n <= 1 ? plotW / 2 : (i / (n - 1)) * plotW); }
    function yAt(v) { return padT + (1 - (v - yMin) / (yMax - yMin)) * plotH; }
    function idxAt(px) { if (n <= 1) return 0; return clamp(Math.round(((px - padL) / plotW) * (n - 1)), 0, n - 1); }

    drawGrid(ctx, padL, padT, plotW, plotH, yMin, yMax, 'won', false);
    drawXLabels(ctx, padL, padT, plotW, plotH, model.dates, xAt);

    var grad = ctx.createLinearGradient(0, padT, 0, padT + plotH);
    grad.addColorStop(0, hexA(color, 0.26)); grad.addColorStop(1, hexA(color, 0.0));
    var first = -1, last = -1;
    for (var q = 0; q < n; q++) if (isNum(vals[q])) { if (first < 0) first = q; last = q; }
    if (first >= 0) {
      ctx.beginPath(); ctx.moveTo(xAt(first), yAt(vals[first]));
      for (var q2 = first + 1; q2 <= last; q2++) if (isNum(vals[q2])) ctx.lineTo(xAt(q2), yAt(vals[q2]));
      ctx.lineTo(xAt(last), padT + plotH); ctx.lineTo(xAt(first), padT + plotH); ctx.closePath();
      ctx.fillStyle = grad; ctx.fill();
      ctx.beginPath(); ctx.moveTo(xAt(first), yAt(vals[first]));
      for (var q3 = first + 1; q3 <= last; q3++) if (isNum(vals[q3])) ctx.lineTo(xAt(q3), yAt(vals[q3]));
      ctx.strokeStyle = color; ctx.lineWidth = 1.9; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke();
      ctx.beginPath(); ctx.arc(xAt(last), yAt(vals[last]), 5.2, 0, Math.PI * 2); ctx.fillStyle = hexA(color, 0.22); ctx.fill();
      ctx.beginPath(); ctx.arc(xAt(last), yAt(vals[last]), 2.5, 0, Math.PI * 2); ctx.fillStyle = color; ctx.fill();
    }
    var hi = (typeof o.hi === 'number' && o.hi >= 0 && o.hi < n) ? o.hi : -1;
    if (hi >= 0 && isNum(vals[hi])) {
      var hx = xAt(hi), hy = yAt(vals[hi]);
      ctx.save(); ctx.strokeStyle = th.cross; ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.moveTo(hx, padT); ctx.lineTo(hx, padT + plotH); ctx.stroke(); ctx.restore();
      ctx.beginPath(); ctx.arc(hx, hy, 6.2, 0, Math.PI * 2); ctx.fillStyle = hexA(color, 0.28); ctx.fill();
      ctx.beginPath(); ctx.arc(hx, hy, 3.2, 0, Math.PI * 2); ctx.fillStyle = th.dotBg; ctx.fill();
      ctx.lineWidth = 2; ctx.strokeStyle = color; ctx.stroke();
    }
    return { padL: padL, padT: padT, plotW: plotW, plotH: plotH, n: n, cssW: W, cssH: H, xAt: xAt, idxAt: idxAt, hi: hi };
  }

  /* 공매도 — 비중(%) 막대 */
  function paintShort(canvas, model, o) {
    if (!canvas || typeof canvas.getContext !== 'function' || !model || !model.ok) return null;
    o = o || {};
    var sc = setupCanvas(canvas, 190);
    if (!sc) return null;
    var ctx = sc.ctx, W = sc.cssW, H = sc.cssH;
    var th = themeColors();
    var padL = 40, padR = 8, padT = 10, padB = 20;
    var plotW = Math.max(10, W - padL - padR), plotH = Math.max(10, H - padT - padB);
    var n = model.dates.length;
    var vals = model.values;
    var mn = Infinity, mx = -Infinity;
    for (var i = 0; i < n; i++) if (isNum(vals[i])) { if (vals[i] < mn) mn = vals[i]; if (vals[i] > mx) mx = vals[i]; }
    if (!(mx > -Infinity)) { emptyText(ctx, W, H); return null; }
    mn = Math.min(0, mn); mx = Math.max(mx, 0.01);
    if (mx === mn) mx = mn + 1;
    var span = mx - mn;
    var yMin = Math.max(0, mn - span * 0.04), yMax = mx + span * 0.12;

    function slotX(i) { return padL + (i + 0.5) * (plotW / n); }
    function xAt(i) { return slotX(i); }
    function yAt(v) { return padT + (1 - (v - yMin) / (yMax - yMin)) * plotH; }
    function idxAt(px) { return clamp(Math.floor(((px - padL) / plotW) * n), 0, n - 1); }

    drawGrid(ctx, padL, padT, plotW, plotH, yMin, yMax, 'pct', true);
    drawXLabels(ctx, padL, padT, plotW, plotH, model.dates, xAt);

    var slotW = plotW / n;
    var bw = Math.max(1.5, Math.min(12, slotW * 0.62));
    var y0 = yAt(0);
    var hi = (typeof o.hi === 'number' && o.hi >= 0 && o.hi < n) ? o.hi : -1;
    for (var d = 0; d < n; d++) {
      var v = vals[d];
      if (!isNum(v)) continue;
      var bx = slotX(d) - bw / 2, by = yAt(v);
      var top = Math.min(by, y0), hBar = Math.max(1, Math.abs(by - y0));
      ctx.fillStyle = hexA(COLORS.short, d === hi ? 1 : (d === n - 1 ? 0.95 : 0.55));
      ctx.fillRect(bx, top, bw, hBar);
    }
    if (hi >= 0) {
      var hx = slotX(hi);
      ctx.save(); ctx.strokeStyle = th.cross; ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.moveTo(hx, padT); ctx.lineTo(hx, padT + plotH); ctx.stroke(); ctx.restore();
    }
    return { padL: padL, padT: padT, plotW: plotW, plotH: plotH, n: n, cssW: W, cssH: H, xAt: xAt, idxAt: idxAt, hi: hi };
  }

  /* ═══════════════════════════ 스타일 주입 ═══════════════════════════ */

  var CSS = ''
    + '.mlfc,.mlfc *{box-sizing:border-box;}'
    + '.mlfc{--mlfc-gold:#f0b90b;--mlfc-blue:#4f7cff;--mlfc-red:#ff6b6b;--mlfc-teal:#2dd4bf;--mlfc-violet:#a78bfa;'
    + '--mlfc-card:var(--card,#111827);--mlfc-card2:var(--card-2,#151d2a);--mlfc-line:var(--ml-border-c,rgba(255,255,255,.08));'
    + '--mlfc-tx:var(--tx,#eef2f9);--mlfc-tx2:var(--tx-2,#a6b2c5);--mlfc-tx3:var(--tx-3,#7b8799);--mlfc-up:var(--up,#f6465d);--mlfc-down:var(--down,#2f7cf6);'
    + 'color:var(--mlfc-tx);font-variant-numeric:tabular-nums;-webkit-tap-highlight-color:transparent;}'
    + '.mlfc-off{display:flex;align-items:center;gap:7px;margin:8px 0 0;padding:9px 11px;border-radius:12px;background:var(--mlfc-card);border:1px dashed var(--mlfc-line);'
    + 'font-size:11px;line-height:1.45;color:var(--mlfc-tx3);letter-spacing:-.2px;}'
    + '.mlfc-off b{color:var(--mlfc-tx2);font-weight:750;}'
    + '.mlfc{background:var(--mlfc-card);border:1px solid var(--mlfc-line);border-radius:var(--ml-radius-sm,12px);padding:11px 11px 9px;margin-top:10px;}'
    + '.mlfc-hd{display:flex;align-items:center;gap:6px;margin:0 1px 8px;min-height:22px;}'
    + '.mlfc-flag{font-size:13px;line-height:1;flex:0 0 auto;}'
    + '.mlfc-ttl{font-size:12.5px;font-weight:850;letter-spacing:-.3px;color:var(--mlfc-tx);line-height:1.3;}'
    + '.mlfc-sub{font-size:9.5px;font-weight:700;color:var(--mlfc-tx3);letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;}'
    + '.mlfc-help{margin-left:auto;display:inline-flex;align-items:center;justify-content:center;position:relative;width:20px;height:20px;min-width:20px;padding:0;'
    + 'border-radius:50%;border:1px solid color-mix(in srgb,var(--mlfc-tx3) 50%,transparent);background:color-mix(in srgb,var(--mlfc-tx3) 12%,transparent);'
    + 'color:var(--mlfc-tx3);font:inherit;font-size:11px;font-weight:850;line-height:1;cursor:pointer;}'
    + '.mlfc-help::after{content:"";position:absolute;inset:-10px;}'
    + '.mlfc-help[aria-expanded="true"]{background:color-mix(in srgb,var(--mlfc-gold) 20%,transparent);border-color:var(--mlfc-gold);color:var(--mlfc-gold);}'
    + '.mlfc-helpbox{margin:0 1px 8px;padding:9px 10px;border-radius:10px;font-size:11px;line-height:1.55;color:var(--mlfc-tx2);letter-spacing:-.2px;'
    + 'background:color-mix(in srgb,var(--mlfc-gold) 8%,transparent);border:1px solid color-mix(in srgb,var(--mlfc-gold) 30%,transparent);}'
    + '.mlfc-helpbox b{color:var(--mlfc-tx);font-weight:800;}'
    + '.mlfc-helpbox[hidden]{display:none !important;}'
    + '.mlfc-tabs{display:flex;gap:5px;margin:0 0 9px;}'
    + '.mlfc-tabs button{flex:1 1 0;height:32px;padding:0 8px;border-radius:10px;cursor:pointer;font:inherit;font-size:12px;font-weight:800;letter-spacing:-.2px;'
    + 'background:var(--mlfc-card2);border:1px solid var(--mlfc-line);color:var(--mlfc-tx3);transition:background .15s,color .15s,border-color .15s;}'
    + '.mlfc-tabs button.on{background:color-mix(in srgb,var(--mlfc-gold) 14%,transparent);border-color:color-mix(in srgb,var(--mlfc-gold) 55%,transparent);'
    + 'color:color-mix(in srgb,var(--mlfc-gold) 88%,var(--mlfc-tx));}'
    + '.mlfc-tabs button:focus-visible{outline:2px solid var(--mlfc-gold);outline-offset:1px;}'
    + '.mlfc-badges{display:flex;flex-wrap:wrap;gap:5px;margin:0 0 8px;}'
    + '.mlfc-badge{display:inline-flex;align-items:center;gap:4px;padding:4px 7px;border-radius:8px;font-size:10px;font-weight:700;letter-spacing:-.2px;'
    + 'background:var(--mlfc-card2);border:1px solid var(--mlfc-line);color:var(--mlfc-tx3);white-space:nowrap;}'
    + '.mlfc-badge b{font-weight:850;color:var(--mlfc-tx);}'
    + '.mlfc-badge b.up{color:var(--mlfc-up);} .mlfc-badge b.down{color:var(--mlfc-down);} .mlfc-badge b.flat{color:var(--mlfc-tx2);}'
    + '.mlfc-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:0 0 5px;}'
    + '.mlfc-seg{display:flex;gap:4px;}'
    + '.mlfc-seg button{height:26px;padding:0 9px;border-radius:999px;cursor:pointer;font:inherit;font-size:10.5px;font-weight:800;letter-spacing:-.2px;'
    + 'background:var(--mlfc-card2);border:1px solid var(--mlfc-line);color:var(--mlfc-tx3);}'
    + '.mlfc-seg button.on{background:color-mix(in srgb,var(--mlfc-blue) 16%,transparent);border-color:color-mix(in srgb,var(--mlfc-blue) 55%,transparent);color:color-mix(in srgb,var(--mlfc-blue) 78%,#fff);}'
    + '.mlfc-legend{display:flex;gap:8px;margin-left:auto;flex-wrap:wrap;font-size:9.5px;font-weight:750;color:var(--mlfc-tx3);letter-spacing:-.2px;white-space:nowrap;}'
    + '.mlfc-legend span{display:inline-flex;align-items:center;gap:3px;}'
    + '.mlfc-legend i{display:inline-block;width:7px;height:7px;border-radius:2px;}'
    + '.mlfc-cw{position:relative;width:100%;height:190px;}'
    + '.mlfc-cw canvas{display:block;width:100%;height:100%;touch-action:pan-y;}'
    + '.mlfc-tip{position:absolute;z-index:2;pointer-events:none;top:2px;left:0;padding:5px 8px;border-radius:8px;font-size:10px;line-height:1.45;letter-spacing:-.2px;word-break:keep-all;'
    + 'white-space:nowrap;color:var(--mlfc-tx2);background:color-mix(in srgb,var(--bg-elev,#0d121b) 94%,transparent);'
    + 'border:1px solid var(--ml-border-strong-c,rgba(255,255,255,.16));box-shadow:0 8px 20px rgba(0,0,0,.35);}'
    + '.mlfc-tip[hidden]{display:none !important;}'
    + '.mlfc-tip b{display:block;color:var(--mlfc-tx);font-size:10.5px;font-weight:800;}'
    + '.mlfc-tip .up{color:var(--mlfc-up);font-weight:800;} .mlfc-tip .down{color:var(--mlfc-down);font-weight:800;}'
    + '.mlfc-readout{min-height:16px;margin:3px 1px 0;font-size:10.5px;font-weight:700;color:var(--mlfc-tx2);letter-spacing:-.2px;white-space:normal;line-height:1.4;word-break:keep-all;}'
    + '.mlfc-readout b{color:var(--mlfc-tx);font-weight:800;}'
    + '.mlfc-note{margin:5px 1px 0;font-size:9.5px;line-height:1.45;color:var(--mlfc-tx3);letter-spacing:-.2px;word-break:keep-all;}'
    + '.mlfc-nw{white-space:nowrap;}'
    + '.mlfc-note b{color:var(--mlfc-tx2);font-weight:750;}'
    + '.mlfc-skel{padding:4px 0 2px;}'
    + '.mlfc-skel i{display:block;border-radius:6px;background:color-mix(in srgb,var(--mlfc-tx3) 19%,transparent);animation:mlfc-pulse 1.3s ease-in-out infinite;}'
    + '.mlfc-skel .k1{width:76%;height:10px;margin-bottom:8px;} .mlfc-skel .k2{width:100%;height:160px;} .mlfc-skel .k3{width:56%;height:9px;margin-top:9px;}'
    + '@keyframes mlfc-pulse{0%,100%{opacity:1;}50%{opacity:.42;}}'
    + '.mlfc-msg{display:flex;align-items:center;gap:9px;padding:11px 10px;border-radius:10px;background:var(--mlfc-card2);border:1px dashed var(--mlfc-line);}'
    + '.mlfc-msg .ic{font-size:16px;flex:0 0 auto;}'
    + '.mlfc-msg .tx{flex:1 1 auto;min-width:0;font-size:11px;line-height:1.45;color:var(--mlfc-tx2);letter-spacing:-.2px;}'
    + '.mlfc-msg .tx b{display:block;font-size:11.5px;font-weight:800;color:var(--mlfc-tx);}'
    + '.mlfc-retry{flex:0 0 auto;height:30px;padding:0 11px;border-radius:9px;cursor:pointer;font:inherit;font-size:11px;font-weight:800;color:var(--mlfc-gold);'
    + 'background:color-mix(in srgb,var(--mlfc-gold) 12%,transparent);border:1px solid color-mix(in srgb,var(--mlfc-gold) 48%,transparent);}'
    + '@media (min-width:900px){.mlfc{padding:14px 14px 11px;} .mlfc-tabs button{height:34px;font-size:12.5px;} .mlfc-cw{height:220px;}}'
    + '@media (prefers-reduced-motion:reduce){.mlfc-skel i{animation:none;}}';

  function injectStyles() {
    if (!DOC || !DOC.head) return false;
    if (DOC.getElementById(STYLE_ID)) return true;
    var s = DOC.createElement('style');
    s.id = STYLE_ID;
    s.textContent = CSS;
    DOC.head.appendChild(s);
    return true;
  }

  /* ═══════════════════════════ HTML 조각 ═══════════════════════════ */

  var HELP_TEXT = {
    flow: '<b>수급</b> = 그날 누가 더 많이 샀는지예요. 외국인·기관·개인의 <b>순매수(산 금액 − 판 금액)</b>를 보여줘요. +면 사는 쪽이 더 많았다는 뜻이에요.',
    credit: '<b>신용</b> = 증권사에서 빚을 내서 주식 산 돈(<b>신용융자 잔고</b>)이에요. 늘수록 빚투가 많은 상태예요. 종목은 담보 비율(%), 지수는 예탁금 대비 비중(<b>신용잔고율</b>)을 같이 보여줘요.',
    short: '<b>공매도</b> = 주식을 빌려서 먼저 판 뒤, 나중에 다시 사서 갚는 거래예요. 거래량에서 공매도가 차지하는 <b>비중(%)</b>이 클수록 하락에 베팅하는 돈이 많다는 뜻이에요.'
  };

  function shellHtml(st) {
    return '<div class="mlfc" data-tab="' + st.tab + '">'
      + '<div class="mlfc-hd"><span class="mlfc-flag" aria-hidden="true">🇰🇷</span><b class="mlfc-ttl">국내 전용</b>'
      + '<span class="mlfc-sub">일봉 기준</span>'
      + '<button type="button" class="mlfc-help" aria-label="지표 설명" aria-expanded="' + (st.helpOpen ? 'true' : 'false') + '">?</button></div>'
      + '<div class="mlfc-tabs" role="tablist" aria-label="국내 전용 보조지표">'
      + TABS.map(function (t) {
        var on = t === st.tab;
        return '<button type="button" role="tab" data-tab="' + t + '" aria-selected="' + (on ? 'true' : 'false') + '" class="' + (on ? 'on' : '') + '">' + TAB_LB[t] + '</button>';
      }).join('')
      + '</div>'
      + '<div class="mlfc-helpbox"' + (st.helpOpen ? '' : ' hidden') + '>' + (HELP_TEXT[st.tab] || '') + '</div>'
      + '<div class="mlfc-body"></div>'
      + '</div>';
  }

  function paneHtml(tab, m, st) {
    var badges, toolRow, legend, note, aria;
    if (tab === 'flow') {
      badges = flowBadgesHtml(m);
      var mode = st.flowMode;
      toolRow = '<div class="mlfc-row"><div class="mlfc-seg" role="group" aria-label="수급 표시 방식">'
        + '<button type="button" data-mode="bar" aria-pressed="' + (mode === 'bar') + '" class="' + (mode === 'bar' ? 'on' : '') + '">일별 막대</button>'
        + '<button type="button" data-mode="cum" aria-pressed="' + (mode === 'cum') + '" class="' + (mode === 'cum' ? 'on' : '') + '">누적 선</button>'
        + '</div><div class="mlfc-legend"><span><i style="background:#f0b90b"></i>외국인</span><span><i style="background:#a78bfa"></i>기관</span><span><i style="background:#4f7cff"></i>개인</span></div></div>';
      note = '최근 ' + m.dates.length + '영업일 · 단위 억원 · '
        + (m.kind === 'market' ? '한국투자증권 KIS 시장별 투자자 매매동향' : '한국투자증권 KIS 종목별 투자자 매매동향')
        + (m.lastDate ? ' · <span class="mlfc-nw">기준 ' + m.lastDate + '</span>' : '');
      aria = (m.kind === 'market' ? (m.market || '') + ' 지수' : m.name) + ' 최근 ' + m.dates.length + '영업일 외국인·기관·개인 순매수 차트';
    } else if (tab === 'credit') {
      badges = creditBadgesHtml(m);
      var col = m.kind === 'index' ? (m.indexKey === 'KOSDAQ' ? '#2dd4bf' : '#f0b90b') : '#4f7cff';
      var lgen = m.kind === 'index' ? (m.label + ' (원)') : '신용융자 잔고 (원)';
      toolRow = '<div class="mlfc-row"><div class="mlfc-legend"><span><i style="background:' + col + '"></i>' + esc(lgen) + '</span></div></div>';
      note = '최근 ' + m.dates.length + '영업일 · '
        + (m.kind === 'index' ? '금융투자협회(KOFIA) 신용공여잔고 추이 (공공누리 제1유형)' : '한국투자증권 KIS 신용융자 잔고 추이 (FHPST04760000)')
        + (m.fallback ? ' · <b>' + esc(m.note || '') + '</b>' : '')
        + (m.lastDate ? ' · <span class="mlfc-nw">기준 ' + m.lastDate + '</span>' : '');
      aria = (m.name || m.label) + ' 최근 ' + m.dates.length + '영업일 신용융자 잔고 차트';
    } else {
      badges = shortBadgesHtml(m);
      toolRow = '<div class="mlfc-row"><div class="mlfc-legend"><span><i style="background:#ff6b6b"></i>공매도 거래량 비중(%)</span></div></div>';
      note = '최근 ' + m.dates.length + '영업일 · 공매도 비중 = 공매도 체결 수량 ÷ 전체 거래량 · 정규장분 15:40 / 전체 20:10 공표'
        + (m.lastDate ? ' · <span class="mlfc-nw">기준 ' + m.lastDate + '</span>' : '');
      aria = (st.item && (st.item.ko || st.item.name) || '종목') + ' 최근 ' + m.dates.length + '영업일 공매도 거래량 비중 차트';
    }
    return '<div class="mlfc-badges" aria-label="요약">' + badges + '</div>'
      + toolRow
      + '<div class="mlfc-cw"><canvas class="mlfc-cv" role="img" aria-label="' + esc(aria) + '"></canvas><div class="mlfc-tip" hidden></div></div>'
      + '<div class="mlfc-readout" aria-live="polite">' + esc(readoutOf(tab, m, -1)) + '</div>'
      + '<p class="mlfc-note">' + note + '</p>';
  }

  function readoutOf(tab, m, idx) {
    if (tab === 'flow') return flowReadout(m, idx);
    if (tab === 'credit') return creditReadout(m, idx);
    return shortReadout(m, idx);
  }
  function emptyBodyHtml(tab) {
    return '<div class="mlfc-msg"><span class="ic" aria-hidden="true">📭</span><span class="tx"><b>' + TAB_LB[tab] + ' 데이터가 없어요</b>영업일 기준 하루 뒤 집계돼요.</span></div>';
  }
  function errorBodyHtml(tab, msg) {
    return '<div class="mlfc-msg" role="status"><span class="ic" aria-hidden="true">⚠️</span><span class="tx"><b>' + (TAB_OBJ[tab] || TAB_LB[tab]) + ' 불러오지 못했어요</b>'
      + esc(msg || '잠시 후 다시 시도해 주세요.') + '</span><button type="button" class="mlfc-retry" data-act="retry">다시 시도</button></div>';
  }

  /* ═══════════════════════════ mount ═══════════════════════════ */

  function mount(container, opts) {
    opts = opts || {};
    var el = (typeof container === 'string') ? (DOC && DOC.querySelector(container)) : container;
    if (!el) return null;
    injectStyles();

    var st = {
      el: el, opts: opts, item: null, tf: null, visible: false, reason: '',
      tab: (TABS.indexOf(opts.defaultTab) >= 0) ? opts.defaultTab : 'flow',
      flowMode: 'bar', helpOpen: false,
      data: { flow: { status: 'idle', model: null }, credit: { status: 'idle', model: null }, short: { status: 'idle', model: null } },
      hi: { flow: -1, credit: -1, short: -1 },
      geo: null, itemSeq: 0, destroyed: false, raf: 0
    };

    function model(tab) { return st.data[tab].model; }

    function paintCurrent(tab) {
      tab = tab || st.tab;
      var pane = st.data[tab];
      if (!st.visible || !pane || pane.status !== 'ready' || !pane.model || !pane.model.ok) return;
      var cv = el.querySelector('.mlfc-cv');
      if (!cv) return;
      var hi = st.hi[tab];
      if (tab === 'flow') st.geo = paintFlow(cv, pane.model, { mode: st.flowMode, hi: hi });
      else if (tab === 'credit') st.geo = paintCredit(cv, pane.model, { hi: hi });
      else st.geo = paintShort(cv, pane.model, { hi: hi });
      updateTip(tab);
    }
    function updateTip(tab) {
      var tip = el.querySelector('.mlfc-tip');
      var ro = el.querySelector('.mlfc-readout');
      var m = model(tab);
      if (!m || !m.ok) return;
      var hi = st.hi[tab];
      if (ro) ro.textContent = readoutOf(tab, m, hi);
      if (!tip) return;
      if (hi < 0 || !st.geo) { tip.hidden = true; return; }
      var tipHtml = '';
      if (tab === 'flow') {
        tipHtml = '<b>' + esc(m.dates[hi] || '') + '</b>외국인 ' + esc(fmtSignedEok(m.foreign[hi])) + ' · 기관 ' + esc(fmtSignedEok(m.inst[hi])) + ' · 개인 ' + esc(fmtSignedEok(m.retail[hi]));
      } else if (tab === 'credit') {
        tipHtml = '<b>' + esc(m.dates[hi] || '') + '</b>' + esc((m.kind === 'index' ? m.label : '신용융자')) + ' ' + esc(fmtWon(m.values[hi]))
          + (m.kind === 'stock' && isNum(m.gvrt[hi]) ? '<br>담보비율 ' + m.gvrt[hi].toFixed(1) + '%' : '')
          + (m.kind === 'index' && isNum(m.ratio[hi]) ? '<br>예탁금 대비 ' + m.ratio[hi].toFixed(1) + '%' : '');
      } else {
        tipHtml = '<b>' + esc(m.dates[hi] || '') + '</b>공매도 비중 ' + esc(fmtPct(m.values[hi], 2))
          + (isNum(m.se[hi]) ? '<br>대금 ' + m.se[hi].toFixed(1) + '억' : '');
      }
      tip.innerHTML = tipHtml;
      tip.hidden = false;
      var wrap = tip.parentNode;
      var wrapW = (wrap && wrap.clientWidth) || (st.geo && st.geo.cssW) || 330;
      var tw = tip.offsetWidth || 120;
      var x = st.geo.xAt(hi);
      /* 세로 기준선 반대쪽에 띄운다 — Y축 라벨 가림 방지 */
      var left = (x < wrapW / 2) ? clamp(x + 12, 4, Math.max(4, wrapW - tw - 4)) : clamp(x - tw - 12, 4, Math.max(4, wrapW - tw - 4));
      tip.style.left = Math.round(left) + 'px';
      tip.style.top = '2px';
    }

    function paintDeferred(tab) {
      paintCurrent(tab);
      try {
        requestAnimationFrame(function () { if (!st.destroyed && st.visible && st.tab === (tab || st.tab)) paintCurrent(tab); });
      } catch (_) {}
    }

    function bindCanvas(tab) {
      var cv = el.querySelector('.mlfc-cv');
      var tip = el.querySelector('.mlfc-tip');
      if (!cv) return;
      var move = function (ev) {
        if (!st.geo) return;
        var rect = cv.getBoundingClientRect();
        var idx = st.geo.idxAt(ev.clientX - rect.left);
        if (idx < 0 || idx >= st.geo.n) return;
        if (st.hi[tab] === idx) return;
        st.hi[tab] = idx;
        paintCurrent(tab);
      };
      var down = function (ev) { move(ev); try { ev.preventDefault(); } catch (_) {} };
      var leave = function () { if (st.hi[tab] === -1) return; st.hi[tab] = -1; paintCurrent(tab); };
      cv.addEventListener('pointermove', move);
      cv.addEventListener('pointerdown', down);
      cv.addEventListener('pointerleave', leave);
      cv.addEventListener('pointercancel', leave);
      cv.addEventListener('mousedown', down);
      cv.addEventListener('mouseleave', leave);
      cv._mlfcTab = tab;
    }

    function renderBody() {
      if (st.destroyed) return;
      var body = el.querySelector('.mlfc-body');
      if (!body) return;
      var tab = st.tab;
      var pane = st.data[tab];
      if (pane.status === 'ready' && pane.model && pane.model.ok) {
        body.innerHTML = paneHtml(tab, pane.model, st);
        bindCanvas(tab);
        paintDeferred(tab);
      } else if (pane.status === 'loading' || pane.status === 'idle') {
        body.innerHTML = '<div class="mlfc-skel" aria-hidden="true"><i class="k1"></i><i class="k2"></i><i class="k3"></i></div>';
      } else if (pane.status === 'na') {
        body.innerHTML = '<div class="mlfc-msg"><span class="ic" aria-hidden="true">ℹ️</span><span class="tx"><b>' + TAB_LB[tab] + ' 자료가 없어요</b>' + esc(pane.error || '') + '</span></div>';
      } else if (pane.status === 'empty') {
        body.innerHTML = emptyBodyHtml(tab);
      } else {
        body.innerHTML = errorBodyHtml(tab, pane.error);
      }
    }

    function render() {
      if (st.destroyed) return;
      if (!st.visible) {
        el.innerHTML = '<div class="mlfc-off" role="note"><span aria-hidden="true">🇰🇷</span><span>' + esc(st.notice || hideNotice(st.item, st.tf)) + '</span></div>';
        return;
      }
      el.innerHTML = shellHtml(st);
      renderBody();
    }

    function loadTab(tab, force) {
      var seq = st.itemSeq;
      var pane = st.data[tab];
      if (!force && (pane.status === 'loading')) return Promise.resolve(pane.model);
      if (!force && pane.status === 'ready' && pane.model && pane.model.ok) return Promise.resolve(pane.model);
      if (tab === 'short' && st.item) {
        var ni = normalizeItem(st.item);
        if (ni.isIndex) {
          pane.status = 'na'; pane.error = '지수는 개별 종목 공매도 추이가 없어요 — 종목 차트에서 확인해 주세요';
          if (st.tab === tab) renderBody();
          return Promise.resolve(null);
        }
      }
      pane.status = 'loading'; pane.error = '';
      if (st.tab === tab) renderBody();
      var p;
      try {
        if (tab === 'flow') p = fetchFlow(st.item, st.opts);
        else if (tab === 'credit') p = fetchCredit(st.item, st.opts);
        else p = fetchShort(st.item, st.opts);
      } catch (e) { p = Promise.reject(e); }
      return Promise.resolve(p).then(function (m) {
        if (st.destroyed || seq !== st.itemSeq) return null;
        if (!m || (m.ok === false && m.na)) {
          pane.status = 'na'; pane.error = (m && m.error) || ''; pane.model = null;
        } else if (!m || m.ok === false) {
          pane.status = 'error'; pane.error = (m && m.error) || ''; pane.model = null;
        } else {
          pane.status = 'ready'; pane.model = m; st.hi[tab] = -1;
        }
        if (st.tab === tab) renderBody();
        if (st.opts.onState) { try { st.opts.onState(tab, pane.status); } catch (_) {} }
        return pane.model;
      }).catch(function (e) {
        if (st.destroyed || seq !== st.itemSeq) return null;
        pane.status = 'error'; pane.error = String((e && e.message) || e);
        if (st.tab === tab) renderBody();
        return null;
      });
    }

    function ensure(tab) {
      if (!st.visible) return;
      var pane = st.data[tab];
      if (pane.status === 'idle') loadTab(tab, false);
    }

    /* 클릭 위임 */
    st._onClick = function (ev) {
      var t = ev.target;
      while (t && t !== el) {
        if (t.getAttribute) {
          var tab = t.getAttribute('data-tab');
          if (tab && TABS.indexOf(tab) >= 0) { setTab(tab); return; }
          var mode = t.getAttribute('data-mode');
          if (mode && (mode === 'bar' || mode === 'cum')) {
            st.flowMode = mode; st.hi.flow = -1;
            var pane = st.data.flow;
            if (pane.status === 'ready' && pane.model && pane.model.ok && st.tab === 'flow') renderBody();
            return;
          }
          var act = t.getAttribute('data-act');
          if (act === 'retry') { loadTab(st.tab, true); return; }
          if (t.classList && t.classList.contains('mlfc-help')) {
            st.helpOpen = !st.helpOpen;
            var hb = el.querySelector('.mlfc-helpbox');
            if (hb) { hb.hidden = !st.helpOpen; hb.innerHTML = HELP_TEXT[st.tab] || ''; }
            t.setAttribute('aria-expanded', st.helpOpen ? 'true' : 'false');
            return;
          }
        }
        t = t.parentNode;
      }
    };
    el.addEventListener('click', st._onClick);

    st._onResize = function () {
      if (st.raf || !st.visible) return;
      st.raf = requestAnimationFrame(function () { st.raf = 0; if (!st.destroyed && st.visible) paintCurrent(st.tab); });
    };
    if (typeof window !== 'undefined' && window.addEventListener) window.addEventListener('resize', st._onResize);

    function setTab(tab) {
      if (TABS.indexOf(tab) < 0) return;
      st.tab = tab; st.hi[tab] = -1;
      if (st.visible) {
        var root = el.querySelector('.mlfc');
        if (root) root.setAttribute('data-tab', tab);
        var btns = el.querySelectorAll('.mlfc-tabs [data-tab]');
        for (var i = 0; i < btns.length; i++) {
          var on = btns[i].getAttribute('data-tab') === tab;
          btns[i].className = on ? 'on' : '';
          btns[i].setAttribute('aria-selected', on ? 'true' : 'false');
        }
        var hb = el.querySelector('.mlfc-helpbox');
        if (hb) hb.innerHTML = HELP_TEXT[tab] || '';
        renderBody();
        ensure(tab);
      }
    }

    function setItem(item, tf) {
      st.itemSeq++;
      st.item = item || null; st.tf = tf;
      st.reason = hideReason(st.item, st.tf);
      st.visible = !st.reason;
      st.notice = st.reason ? hideNotice(st.item, st.tf) : '';
      st.data = { flow: { status: 'idle', model: null }, credit: { status: 'idle', model: null }, short: { status: 'idle', model: null } };
      st.hi = { flow: -1, credit: -1, short: -1 };
      st.geo = null;
      if (!st.visible) render();
      else {
        if (TABS.indexOf(st.tab) < 0) st.tab = 'flow';
        st.helpOpen = false;
        render();
        ensure(st.tab);
      }
    }

    /* 초기 렌더 */
    if (opts.item) setItem(opts.item, opts.tf);
    else { st.notice = hideNotice(null, null); st.visible = false; render(); }

    return {
      version: VERSION,
      state: st,
      setItem: setItem,
      setTab: setTab,
      refresh: function () { var t = st.tab; return loadTab(t, true); },
      destroy: function () {
        st.destroyed = true; st.itemSeq++;
        try { el.removeEventListener('click', st._onClick); } catch (_) {}
        try { if (typeof window !== 'undefined' && window.removeEventListener) window.removeEventListener('resize', st._onResize); } catch (_) {}
        try { if (st.raf) cancelAnimationFrame(st.raf); } catch (_) {}
        try { el.innerHTML = ''; } catch (_) {}
      }
    };
  }

  function configure(cfg) {
    cfg = cfg || {};
    if (typeof cfg.proxyBase === 'string' && cfg.proxyBase) CFG.proxyBase = cfg.proxyBase.replace(/\/+$/, '');
    if (isNum(cfg.ttlMs)) CFG.ttlMs = cfg.ttlMs;
    if (isNum(cfg.flowDays)) CFG.flowDays = Math.max(10, Math.min(120, cfg.flowDays));
    if (isNum(cfg.creditDays)) CFG.creditDays = Math.max(10, Math.min(120, cfg.creditDays));
    if (isNum(cfg.shortDays)) CFG.shortDays = Math.max(10, Math.min(30, cfg.shortDays));
    return CFG;
  }

  return {
    version: VERSION,
    CFG: CFG,
    TAB_LB: TAB_LB,
    COLORS: COLORS,
    configure: configure,
    clearCache: clearCache,
    injectStyles: injectStyles,
    normalizeItem: normalizeItem,
    isKR: isKR,
    isDaily: isDaily,
    hideReason: hideReason,
    shouldShow: shouldShow,
    hideNotice: hideNotice,
    fetchFlow: fetchFlow,
    fetchCredit: fetchCredit,
    fetchShort: fetchShort,
    buildFlowModel: buildFlowModel,
    buildCreditModel: buildCreditModel,
    buildShortModel: buildShortModel,
    flowBadgesHtml: flowBadgesHtml,
    creditBadgesHtml: creditBadgesHtml,
    shortBadgesHtml: shortBadgesHtml,
    flowReadout: flowReadout,
    creditReadout: creditReadout,
    shortReadout: shortReadout,
    fmtEok: fmtEok,
    fmtSignedEok: fmtSignedEok,
    fmtWon: fmtWon,
    fmtSignedWon: fmtSignedWon,
    paintFlow: paintFlow,
    paintCredit: paintCredit,
    paintShort: paintShort,
    mount: mount,
    _test: {
      VERSION: VERSION, CFG: CFG, TABS: TABS, TAB_LB: TAB_LB, COLORS: COLORS, HELP_TEXT: HELP_TEXT, CSS: CSS,
      normalizeItem: normalizeItem, isKR: isKR, isDaily: isDaily, hideReason: hideReason, shouldShow: shouldShow,
      hideNotice: hideNotice, buildFlowModel: buildFlowModel, buildCreditModel: buildCreditModel, buildShortModel: buildShortModel,
      flowBadgesHtml: flowBadgesHtml, creditBadgesHtml: creditBadgesHtml, shortBadgesHtml: shortBadgesHtml,
      flowReadout: flowReadout, creditReadout: creditReadout, shortReadout: shortReadout,
      fmtEok: fmtEok, fmtSignedEok: fmtSignedEok, fmtWon: fmtWon, fmtSignedWon: fmtSignedWon, fmtPct: fmtPct, fmtSignedPct: fmtSignedPct,
      axisFmt: axisFmt, csum: csum, sumLast: sumLast, avgLast: avgLast, comma: comma, esc: esc, dash: dash, dateSlash: dateSlash
    }
  };
});

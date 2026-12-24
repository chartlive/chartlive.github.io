/*! ml_portfolio.js — 마켓라이브 v4.12.58 『내 포트폴리오』 독립 모듈 v1.0.0
 * ─ 로그인 0 · 계좌 연동 0 · 서버 전송 0 — 입력한 보유 종목은 이 기기의 localStorage 에만 저장
 * ─ 기존 파일 수정 0 · 외부 의존성 0
 * ─ 연동: <script src="ml_portfolio.js?v=4.12.58" defer></script>
 *         MLPortfolio.mount(container, { universe, quotes, usdKrw })
 *         MLPortfolio.setQuotes(state.quotes)  ← app.js tick 마다(값이 바뀐 경우만 다시 그림)
 * ─ 공개 API: window.MLPortfolio
 *     STORE_KEY, load, list, add, update, remove, clearAll,
 *     setQuotes, setUsdKrw, setUniverse, calc, mount,
 *     exportJSON, importJSON, buildShareCanvas, shareLines, openShareModal,
 *     _test: { normalizeEntry, fmtKrw, fmtUsd, fmtQty, fmtPct, mapUniverseItem, universeSearch, calcWith }
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(root);
  else root.MLPortfolio = factory(root);
})(typeof globalThis !== 'undefined' ? globalThis : this, function (root) {
  'use strict';

  var VERSION = '1.0.0';
  var STORE_KEY = 'ml_portfolio_v1';
  var PREFS_KEY = 'ml_portfolio_prefs_v1';
  var DOC = (typeof document !== 'undefined') ? document : null;
  var FONT = '"Pretendard Variable",Pretendard,-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif';

  var state = { holdings: [], updatedAt: 0 };
  var prefs = { fxMode: 'native' };            /* 'native' = 통화 그대로 · 'krw' = 원화 환산 */
  var quotes = {};
  var usdKrw = NaN;
  var universe = [];
  var mounted = [];                            /* [{root, opts}] */
  var nowOverride = 0;

  /* ───────────────────────── 유틸 ───────────────────────── */
  function isNum(v) { return typeof v === 'number' && isFinite(v); }
  function num(v) {
    if (v == null) return NaN;
    if (typeof v === 'number') return isFinite(v) ? v : NaN;
    var s = String(v).trim().replace(/[,\s₩$원주]/g, '');
    if (!s) return NaN;
    var n = parseFloat(s);
    return isFinite(n) ? n : NaN;
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return c === '&' ? '&amp;' : c === '<' ? '&lt;' : c === '>' ? '&gt;' : c === '"' ? '&quot;' : '&#39;';
    });
  }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function nowMs() { return nowOverride || Date.now(); }
  function kstParts(ts) {
    var d = new Date(ts + 9 * 3600000);
    return { y: d.getUTCFullYear(), m: d.getUTCMonth() + 1, d: d.getUTCDate(), hh: d.getUTCHours(), mi: d.getUTCMinutes() };
  }
  function stampKst(ts) {
    var p = kstParts(ts);
    return p.y + '.' + pad2(p.m) + '.' + pad2(p.d) + ' ' + pad2(p.hh) + ':' + pad2(p.mi) + ' KST';
  }
  function safeName(s, max) {
    s = String(s == null ? '' : s).replace(/[<>]/g, '').replace(/\s+/g, ' ').trim();
    return s.length > max ? s.slice(0, max) : s;
  }

  /* ───────────────────────── 저장 ───────────────────────── */
  function normalizeEntry(raw) {
    if (!raw || typeof raw !== 'object') return null;
    var market = String(raw.market || '').toLowerCase();
    if (market === 'kr' || market === 'kospi' || market === 'kosdaq') market = 'kr';
    if (market === 'us' || market === 'usa') market = 'us';
    if (market === 'coin' || market === 'crypto') market = 'coin';
    if (['kr', 'us', 'coin'].indexOf(market) < 0) return null;
    var symbol = String(raw.symbol || raw.tk || raw.code || '').replace(/\s+/g, '').trim();
    if (market === 'kr') {
      if (!/^\d{6}$/.test(symbol)) return null;
    } else {
      symbol = symbol.toUpperCase();
      if (!/^[0-9A-Z.\-]{1,15}$/.test(symbol)) return null;
    }
    var name = safeName(raw.name || raw.ko || symbol, 40) || symbol;
    var avgPrice = num(raw.avgPrice != null ? raw.avgPrice : raw.avg);
    var qty = num(raw.qty != null ? raw.qty : raw.quantity);
    if (!isNum(avgPrice) || avgPrice < 0) return null;
    if (!isNum(qty) || qty <= 0) return null;
    var ccy = String(raw.ccy || raw.currency || '').toUpperCase();
    if (ccy !== 'KRW' && ccy !== 'USD') ccy = market === 'us' ? 'USD' : 'KRW';
    var memoDate = String(raw.memoDate || raw.date || '').trim();
    if (!/^\d{4}-\d{2}-\d{2}$/.test(memoDate)) memoDate = '';
    var note = safeName(raw.note || raw.memo || '', 80);
    var qkey = safeName(raw.qkey || raw.id || '', 24);
    return {
      id: market + ':' + symbol, market: market, symbol: symbol, name: name,
      avgPrice: avgPrice, qty: qty, ccy: ccy, note: note, memoDate: memoDate,
      qkey: qkey && qkey !== ('market:' + symbol) ? qkey : '', addedAt: isNum(num(raw.addedAt)) ? num(raw.addedAt) : nowMs()
    };
  }

  function load() {
    try {
      var raw = root.localStorage ? root.localStorage.getItem(STORE_KEY) : null;
      if (raw) {
        var d = JSON.parse(raw);
        var arr = Array.isArray(d) ? d : (d && Array.isArray(d.holdings) ? d.holdings : []);
        var out = [], seen = {};
        for (var i = 0; i < arr.length; i++) {
          var e = normalizeEntry(arr[i]);
          if (!e || seen[e.id]) continue;
          seen[e.id] = 1; out.push(e);
        }
        state.holdings = out;
        state.updatedAt = d && isNum(num(d.updatedAt)) ? num(d.updatedAt) : 0;
      }
    } catch (_) { state.holdings = []; }
    try {
      var p = root.localStorage ? root.localStorage.getItem(PREFS_KEY) : null;
      if (p) { var pd = JSON.parse(p); if (pd && pd.fxMode === 'krw') prefs.fxMode = 'krw'; }
    } catch (_) {}
    return state.holdings;
  }
  function save() {
    state.updatedAt = nowMs();
    try { if (root.localStorage) root.localStorage.setItem(STORE_KEY, JSON.stringify({ v: 1, updatedAt: state.updatedAt, holdings: state.holdings })); } catch (_) {}
    try { if (root.localStorage) root.localStorage.setItem(PREFS_KEY, JSON.stringify({ fxMode: prefs.fxMode })); } catch (_) {}
  }
  function list() { return clone(state.holdings); }
  function findIndex(id) { for (var i = 0; i < state.holdings.length; i++) if (state.holdings[i].id === id) return i; return -1; }

  function add(raw) {
    var e = normalizeEntry(raw);
    if (!e) return { ok: false, error: '종목·평단·수량을 확인해 주세요' };
    var i = findIndex(e.id);
    if (i >= 0) {
      e.addedAt = state.holdings[i].addedAt;
      state.holdings[i] = e;
      save(); reRender();
      return { ok: true, updated: true, entry: clone(e) };
    }
    state.holdings.push(e);
    save(); reRender();
    return { ok: true, updated: false, entry: clone(e) };
  }
  function update(id, patch) {
    var i = findIndex(id);
    if (i < 0) return { ok: false, error: '없는 종목이에요' };
    var merged = clone(state.holdings[i]);
    for (var k in (patch || {})) if (Object.prototype.hasOwnProperty.call(patch, k)) merged[k] = patch[k];
    if (patch && (patch.symbol || patch.market)) merged.id = merged.market + ':' + merged.symbol;
    var e = normalizeEntry(merged);
    if (!e) return { ok: false, error: '평단·수량을 확인해 주세요' };
    e.addedAt = state.holdings[i].addedAt;
    state.holdings[i] = e;
    save(); reRender();
    return { ok: true, entry: clone(e) };
  }
  function remove(id) {
    var i = findIndex(id);
    if (i < 0) return false;
    state.holdings.splice(i, 1);
    save(); reRender();
    return true;
  }
  function clearAll() {
    state.holdings = [];
    save(); reRender();
    return true;
  }
  function exportJSON() {
    return JSON.stringify({
      app: 'marketlive', kind: 'portfolio', v: 1,
      exportedAt: new Date(nowMs()).toISOString(),
      holdings: state.holdings.map(function (h) {
        return { market: h.market, symbol: h.symbol, name: h.name, avgPrice: h.avgPrice, qty: h.qty, ccy: h.ccy, note: h.note, memoDate: h.memoDate, qkey: h.qkey, addedAt: h.addedAt };
      })
    }, null, 2);
  }
  function importJSON(text) {
    var d;
    try { d = JSON.parse(String(text || '')); } catch (_) { return { ok: false, error: 'JSON 파일을 읽을 수 없어요' }; }
    var arr = Array.isArray(d) ? d : (d && Array.isArray(d.holdings) ? d.holdings : null);
    if (!arr) return { ok: false, error: '포트폴리오 백업 파일 형식이 아니에요' };
    var out = [], seen = {}, bad = 0;
    for (var i = 0; i < arr.length; i++) {
      var e = normalizeEntry(arr[i]);
      if (!e) { bad++; continue; }
      if (seen[e.id]) { bad++; continue; }
      seen[e.id] = 1; out.push(e);
    }
    if (!out.length) return { ok: false, error: '가져올 수 있는 보유 종목이 없어요' };
    state.holdings = out;
    save(); reRender();
    return { ok: true, count: out.length, skipped: bad };
  }

  /* ───────────────────────── 시세·유니버스 ───────────────────────── */
  function setQuotes(q) {
    quotes = q || {};
    var sig = quoteSig();
    if (sig !== setQuotes._sig) { setQuotes._sig = sig; reRender(); }
  }
  function quoteSig() {
    var s = '';
    for (var i = 0; i < state.holdings.length; i++) {
      var h = state.holdings[i], q = quoteOf(h);
      s += h.id + ':' + (q && isNum(q.p) ? q.p : '-') + ':' + (q && isNum(q.prev) ? q.prev : '-') + ';';
    }
    return s + '|' + usdKrw + '|' + prefs.fxMode;
  }
  function setUsdKrw(rate) { usdKrw = num(rate); }
  function mapUniverseItem(it) {
    if (!it || typeof it !== 'object') return null;
    var cat = it.cat || '';
    if (cat && ['stk', 'coin'].indexOf(cat) < 0) return null;
    if (it.market && ['kr', 'us', 'coin'].indexOf(String(it.market).toLowerCase()) < 0) return null;
    var mk = String(it.mk || '').toUpperCase();
    var market = (cat === 'coin' || String(it.market).toLowerCase() === 'coin') ? 'coin' : ((mk === 'US' || String(it.market).toLowerCase() === 'us') ? 'us' : 'kr');
    var symbol = String(it.tk || it.symbol || it.code || it.key || '').trim();
    if (market === 'kr') { if (!/^\d{6}$/.test(symbol)) return null; }
    else { symbol = symbol.toUpperCase(); if (!symbol) return null; }
    var name = String(it.ko || it.name || symbol).trim();
    return {
      market: market, symbol: symbol, name: name, en: String(it.en || ''), qkey: String(it.id || ''),
      aliases: (it.al || it.aliases || []).join(' '), ccy: market === 'us' ? 'USD' : 'KRW'
    };
  }
  function setUniverse(items) {
    var out = [], seen = {};
    (items || []).forEach(function (it) {
      var u = mapUniverseItem(it);
      if (!u || seen[u.market + ':' + u.symbol]) return;
      seen[u.market + ':' + u.symbol] = 1; out.push(u);
    });
    universe = out;
  }
  function universeSearch(q, limit) {
    q = String(q || '').trim().toLowerCase();
    if (!q) return [];
    var hits = [];
    for (var i = 0; i < universe.length; i++) {
      var u = universe[i];
      var hay = (u.name + ' ' + u.en + ' ' + u.symbol + ' ' + u.aliases).toLowerCase();
      if (hay.indexOf(q) < 0) continue;
      var sc = u.name.toLowerCase().indexOf(q) === 0 ? 0 : (u.symbol.toLowerCase().indexOf(q) === 0 ? 1 : 2);
      if (u.en.toLowerCase().indexOf(q) === 0) sc = Math.min(sc, 1);
      hits.push({ u: u, s: sc, i: i });
    }
    hits.sort(function (a, b) { return (a.s - b.s) || (a.i - b.i); });
    return hits.slice(0, limit || 8).map(function (x) { return x.u; });
  }
  function autoMarket(raw) {
    var s = String(raw || '').trim();
    if (/^\d{6}$/.test(s)) return 'kr';
    if (/^[A-Za-z.\-]{1,10}$/.test(s)) return 'us';
    return 'kr';
  }
  function quoteOf(h) {
    var keys = [h.qkey, h.symbol, String(h.symbol || '').toUpperCase(), String(h.symbol || '').toLowerCase(), h.name];
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i]; if (!k) continue;
      var q = quotes[k];
      if (q && isNum(num(q.p))) {
        return { p: num(q.p), prev: num(q.prev), pc: num(q.pc), c: num(q.c), ts: num(q.ts), src: q.src || '' };
      }
    }
    /* 대소문자 무시 키 탐색 */
    var low = String(h.symbol || '').toLowerCase();
    for (var k2 in quotes) {
      if (!Object.prototype.hasOwnProperty.call(quotes, k2)) continue;
      if (String(k2).toLowerCase() === low && quotes[k2] && isNum(num(quotes[k2].p))) {
        var q2 = quotes[k2];
        return { p: num(q2.p), prev: num(q2.prev), pc: num(q2.pc), c: num(q2.c), ts: num(q2.ts), src: q2.src || '' };
      }
    }
    return null;
  }

  /* ───────────────────────── 계산·표기 ───────────────────────── */
  function priceDp(ccy, price) {
    if (ccy !== 'USD') return 0;
    return (isNum(price) && price > 0 && price < 1) ? 4 : 2;
  }
  function fmtKrw(n) {
    if (!isNum(n)) return '–';
    var r = Math.round(n);
    if (r === 0) return '0원';
    return (r < 0 ? '-' : '') + Math.abs(r).toLocaleString('en-US') + '원';
  }
  function fmtSignedKrw(n) {
    if (!isNum(n)) return '–';
    var r = Math.round(n);
    return (r > 0 ? '+' : r < 0 ? '-' : '') + Math.abs(r).toLocaleString('en-US') + '원';
  }
  function fmtUsd(n, dp) {
    if (!isNum(n)) return '–';
    var d = isNum(dp) ? dp : 2;
    return (n < 0 ? '-$' : '$') + Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function fmtNative(v, ccy, priceHint) {
    if (ccy === 'USD') return fmtUsd(v, priceDp('USD', priceHint != null ? priceHint : v));
    return fmtKrw(v);
  }
  function fmtPct(v) {
    if (!isNum(v)) return '–';
    var r = Math.abs(v) < 0.005 ? 0 : v;
    return (r > 0 ? '+' : '') + r.toFixed(2) + '%';
  }
  function fmtQty(q) {
    if (!isNum(q)) return '–';
    if (Math.abs(q - Math.round(q)) < 1e-9) return Math.round(q).toLocaleString('ko-KR') + '주';
    var s = q.toFixed(Math.abs(q) < 1 ? 6 : 4).replace(/0+$/, '').replace(/\.$/, '');
    return Number(s).toLocaleString('ko-KR', { maximumFractionDigits: 8 }) + (q < 1 ? '개' : '주');
  }
  function calcFrom(holdings, qmap, fx, mode) {
    var fxOk = isNum(fx) && fx > 0;
    var items = [], totVal = 0, totCost = 0, totDay = 0, totPrev = 0, missing = 0, hasUsd = false;
    (holdings || []).forEach(function (h) {
      var keys = [h.qkey, h.symbol, String(h.symbol || '').toUpperCase(), String(h.symbol || '').toLowerCase(), h.name];
      var q = null;
      for (var i = 0; i < keys.length; i++) {
        if (keys[i] && qmap && qmap[keys[i]] && isNum(num(qmap[keys[i]].p))) { q = qmap[keys[i]]; break; }
      }
      var price = q ? num(q.p) : NaN;
      var live = isNum(price) && price > 0;
      var prev = q && isNum(num(q.prev)) && num(q.prev) > 0 ? num(q.prev) : (q && isNum(num(q.c)) && live ? price - num(q.c) : NaN);
      var pc = q && isNum(num(q.pc)) ? num(q.pc) : (live && isNum(prev) && prev > 0 ? (price / prev - 1) * 100 : NaN);
      var costN = h.avgPrice * h.qty;
      var valN = (live ? price : h.avgPrice) * h.qty;
      var pnlN = valN - costN;
      var pnlPct = costN > 0 ? (pnlN / costN) * 100 : NaN;
      var dayN = live && isNum(prev) ? (price - prev) * h.qty : NaN;
      var toKrw = h.ccy === 'USD' ? (fxOk ? fx : NaN) : 1;
      if (h.ccy === 'USD') hasUsd = true;
      var valK = isNum(toKrw) ? valN * toKrw : NaN;
      var costK = isNum(toKrw) ? costN * toKrw : NaN;
      var pnlK = isNum(toKrw) ? pnlN * toKrw : NaN;
      var dayK = isNum(toKrw) && isNum(dayN) ? dayN * toKrw : NaN;
      var prevK = isNum(toKrw) && isNum(prev) ? prev * h.qty * toKrw : NaN;
      if (!live) missing++;
      if (isNum(valK)) { totVal += valK; totCost += costK; }
      if (isNum(dayK)) { totDay += dayK; if (isNum(prevK)) totPrev += prevK; }
      items.push({
        entry: h, id: h.id, live: live, price: live ? price : NaN, prev: prev, pc: pc,
        costN: costN, valN: valN, pnlN: pnlN, pnlPct: pnlPct, dayN: dayN,
        valK: valK, costK: costK, pnlK: pnlK, dayK: dayK,
        sharePct: 0, toKrw: toKrw
      });
    });
    items.forEach(function (it) { it.sharePct = (isNum(it.valK) && totVal > 0) ? (it.valK / totVal) * 100 : 0; });
    items.sort(function (a, b) { return (b.valK || 0) - (a.valK || 0); });
    var totalPnl = totVal - totCost;
    return {
      items: items, count: items.length, mode: mode || 'native', fx: fxOk ? fx : NaN, hasUsd: hasUsd,
      totalValueKrw: totVal, totalCostKrw: totCost, totalPnlKrw: totalPnl,
      totalPnlPct: totCost > 0 ? (totalPnl / totCost) * 100 : NaN,
      totalValueUsd: hasUsd && fxOk ? totVal / fx : NaN,
      dayPnlKrw: totDay, dayPnlPct: totPrev > 0 ? (totDay / totPrev) * 100 : NaN,
      missing: missing
    };
  }
  function calc() { return calcFrom(state.holdings, quotes, usdKrw, prefs.fxMode); }

  /* ───────────────────────── 스타일 ───────────────────────── */
  var CSS = [
    '.mlpf-bd[hidden]{display:none!important}',
    '.mlpf{color:var(--tx,#eef2f9);font-family:' + FONT + ';letter-spacing:-.2px}',
    '.mlpf *{box-sizing:border-box}',
    '.mlpf-hd{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px}',
    '.mlpf-hd h3{margin:0;font-size:17px;font-weight:850;letter-spacing:-.4px}',
    '.mlpf-sub{margin:2px 0 0;font-size:11.5px;color:var(--tx-3,#7b8799)}',
    '.mlpf-privacy{display:flex;align-items:center;gap:6px;padding:8px 10px;border-radius:11px;background:rgba(79,124,255,.10);border:1px solid rgba(79,124,255,.22);color:#c9d6ff;font-size:11.5px;font-weight:700;margin-bottom:10px}',
    '.mlpf-card{border-radius:16px;border:1px solid rgba(255,255,255,.08);background:var(--card,#111827);padding:14px}',
    '.mlpf-sum-k{font-size:12px;font-weight:750;color:var(--tx-2,#a6b2c5)}',
    '.mlpf-sum-v{margin-top:2px;font-size:27px;font-weight:900;letter-spacing:-.8px;line-height:1.15}',
    '.mlpf-sum-r{display:flex;align-items:center;flex-wrap:wrap;gap:6px;margin-top:6px;font-size:12.5px;font-weight:750;color:var(--tx-2,#a6b2c5)}',
    '.mlpf-pill{display:inline-block;padding:3px 8px;border-radius:8px;font-size:12px;font-weight:850;color:#fff;background:#56637c}',
    '.mlpf-pill.up{background:var(--up,#f6465d)} .mlpf-pill.down{background:var(--down,#2f7cf6)}',
    '.mlpf-up{color:var(--up,#f6465d)!important} .mlpf-down{color:var(--down,#2f7cf6)!important} .mlpf-flat{color:var(--flat,#8b95a7)!important}',
    '.mlpf-allocbar{display:flex;height:10px;border-radius:6px;overflow:hidden;background:rgba(255,255,255,.06);margin-top:12px}',
    '.mlpf-allocbar i{display:block;height:100%;min-width:2px}',
    '.mlpf-legend{display:flex;flex-wrap:wrap;gap:6px 12px;margin-top:8px;font-size:11.5px;color:var(--tx-2,#a6b2c5);font-weight:650}',
    '.mlpf-legend em{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:4px;vertical-align:1px}',
    '.mlpf-row2{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:10px 0 8px}',
    '.mlpf-seg{display:inline-flex;padding:3px;border-radius:10px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.07)}',
    '.mlpf-seg button{border:0;background:transparent;color:var(--tx-2,#a6b2c5);font:700 11.5px ' + FONT + ';padding:5px 10px;border-radius:8px;cursor:pointer}',
    '.mlpf-seg button.on{background:rgba(79,124,255,.25);color:#fff}',
    '.mlpf-fx{font-size:11px;color:var(--tx-3,#7b8799);font-weight:700}',
    '.mlpf-list{display:flex;flex-direction:column;gap:8px}',
    '.mlpf-item{border-radius:14px;border:1px solid rgba(255,255,255,.08);background:var(--card,#111827);padding:11px 12px}',
    '.mlpf-it-top{display:flex;align-items:center;gap:6px;flex-wrap:wrap}',
    '.mlpf-it-top b{font-size:14.5px;font-weight:800;letter-spacing:-.3px}',
    '.mlpf-mk{font-size:10px;font-weight:800;padding:2px 6px;border-radius:6px;background:rgba(255,255,255,.07);color:var(--tx-2,#a6b2c5)}',
    '.mlpf-mk.kr{background:rgba(79,124,255,.16);color:#b9c9ff} .mlpf-mk.us{background:rgba(240,185,11,.16);color:#ffe7b0} .mlpf-mk.coin{background:rgba(246,70,93,.16);color:#ffb9c3}',
    '.mlpf-sym{font-size:11px;color:var(--tx-3,#7b8799);font-weight:650}',
    '.mlpf-pct{margin-left:auto;font-size:13px;font-weight:850}',
    '.mlpf-it-grid{display:grid;grid-template-columns:1fr 1fr;gap:4px 10px;margin-top:7px;font-size:12px;color:var(--tx-2,#a6b2c5)}',
    '.mlpf-it-grid b{color:var(--tx,#eef2f9);font-weight:750}',
    '.mlpf-it-grid em{font-style:normal;font-weight:750;font-size:11.5px}',
    '.mlpf-note-line{margin-top:5px;font-size:11.5px;color:var(--tx-3,#7b8799)}',
    '.mlpf-it-bar{height:4px;border-radius:3px;background:rgba(255,255,255,.06);margin-top:8px;overflow:hidden}',
    '.mlpf-it-bar i{display:block;height:100%;border-radius:3px}',
    '.mlpf-it-act{display:flex;justify-content:flex-end;gap:6px;margin-top:8px}',
    '.mlpf-mini{border:1px solid rgba(255,255,255,.10);background:rgba(255,255,255,.03);color:var(--tx-2,#a6b2c5);font:700 11.5px ' + FONT + ';padding:5px 10px;border-radius:8px;cursor:pointer}',
    '.mlpf-actions{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}',
    '.mlpf-btn{border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04);color:var(--tx,#eef2f9);font:750 12.5px ' + FONT + ';padding:9px 12px;border-radius:11px;cursor:pointer;white-space:nowrap}',
    '.mlpf-btn.sm{padding:7px 10px;font-size:11.5px}',
    '.mlpf-btn.pri{background:rgba(79,124,255,.22);border-color:rgba(79,124,255,.45);color:#fff}',
    '.mlpf-btn.gold{background:rgba(240,185,11,.16);border-color:rgba(240,185,11,.42);color:#ffe7b0}',
    '.mlpf-btn.danger{border-color:rgba(246,70,93,.35);color:#ffb0b8}',
    '.mlpf-note{margin-top:10px;font-size:11px;line-height:1.5;color:var(--tx-3,#7b8799)}',
    '.mlpf-empty{padding:26px 12px;text-align:center;border:1px dashed rgba(255,255,255,.14);border-radius:16px}',
    '.mlpf-empty b{display:block;font-size:15px;font-weight:800}',
    '.mlpf-empty p{margin:6px 0 12px;font-size:12.5px;line-height:1.5;color:var(--tx-2,#a6b2c5)}',
    '.mlpf-bd{position:fixed;inset:0;background:rgba(2,5,10,.68);z-index:310;display:flex;align-items:flex-end;justify-content:center;opacity:0;transition:opacity .16s}',
    '.mlpf-bd.on{opacity:1}',
    '.mlpf-modal{width:100%;max-width:520px;max-height:86vh;display:flex;flex-direction:column;background:var(--bg-elev,#0d121b);border:1px solid rgba(255,255,255,.10);border-bottom:0;border-radius:20px 20px 0 0;color:var(--tx,#eef2f9);transform:translateY(14px);transition:transform .18s}',
    '.mlpf-bd.on .mlpf-modal{transform:translateY(0)}',
    '.mlpf-mh{display:flex;align-items:center;justify-content:space-between;padding:14px 16px 10px;border-bottom:1px solid rgba(255,255,255,.07)}',
    '.mlpf-mh b{font-size:15.5px;font-weight:850}',
    '.mlpf-mx{border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04);color:var(--tx-2,#a6b2c5);width:30px;height:30px;border-radius:50%;font-weight:800;cursor:pointer}',
    '.mlpf-mb{flex:1;min-height:0;overflow-y:auto;padding:12px 16px 16px}',
    '.mlpf-mf{padding:10px 16px calc(12px + env(safe-area-inset-bottom,0px));border-top:1px solid rgba(255,255,255,.07);display:flex;gap:8px;justify-content:flex-end}',
    '.mlpf-field{margin-bottom:10px}',
    '.mlpf-field label{display:block;font-size:11.5px;font-weight:750;color:var(--tx-2,#a6b2c5);margin-bottom:4px}',
    '.mlpf-in,.mlpf-sel{width:100%;padding:10px 11px;border-radius:11px;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04);color:var(--tx,#eef2f9);font:600 14px ' + FONT + ';outline:none}',
    '.mlpf-in:focus{border-color:rgba(79,124,255,.6)}',
    '.mlpf-2col{display:grid;grid-template-columns:1fr 1fr;gap:8px}',
    '.mlpf-sugg{position:relative}',
    '.mlpf-sugg-list{position:absolute;left:0;right:0;top:100%;z-index:5;margin-top:4px;max-height:220px;overflow-y:auto;border-radius:12px;border:1px solid rgba(255,255,255,.12);background:#121a28;box-shadow:0 14px 34px rgba(0,0,0,.5)}',
    '.mlpf-sugg-item{display:flex;align-items:center;gap:6px;width:100%;padding:9px 10px;border:0;background:transparent;color:var(--tx,#eef2f9);font:650 13px ' + FONT + ';text-align:left;cursor:pointer}',
    '.mlpf-sugg-item:hover,.mlpf-sugg-item:active{background:rgba(79,124,255,.14)}',
    '.mlpf-sugg-item small{margin-left:auto;color:var(--tx-3,#7b8799);font-size:11px}',
    '.mlpf-err{color:#ffb0b8;font-size:12px;font-weight:700;margin-top:4px}',
    '.mlpf-chk{display:flex;align-items:center;gap:8px;padding:10px 12px;border-radius:12px;border:1px solid rgba(240,185,11,.38);background:rgba(240,185,11,.10);font-size:13px;font-weight:800;color:#ffe7b0;cursor:pointer}',
    '.mlpf-chk input{width:18px;height:18px;accent-color:#f0b90b}',
    '.mlpf-share-cv{display:block;width:100%;max-width:320px;margin:10px auto 0;border-radius:14px;border:1px solid rgba(255,255,255,.12);background:#04070d}',
    '.mlpf-toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%) translateY(8px);z-index:400;padding:9px 14px;border-radius:12px;background:#1a2436;border:1px solid rgba(255,255,255,.14);color:#fff;font:700 12.5px ' + FONT + ';opacity:0;transition:opacity .15s,transform .15s;pointer-events:none;max-width:86vw;text-align:center}',
    '.mlpf-toast.on{opacity:1;transform:translateX(-50%) translateY(0)}',
    '@media (min-width:720px){.mlpf-bd{align-items:center}.mlpf-modal{border-radius:18px;border-bottom:1px solid rgba(255,255,255,.10);max-height:82vh}}',
    '@media (max-width:420px){.mlpf-it-grid{grid-template-columns:1fr 1fr}}'
  ].join('\n');

  function injectCss() {
    if (!DOC || DOC.getElementById('mlpfCss')) return;
    var st = DOC.createElement('style'); st.id = 'mlpfCss'; st.textContent = CSS;
    (DOC.head || DOC.documentElement).appendChild(st);
  }
  var toastTimer = 0;
  function toast(msg) {
    if (!DOC) return;
    injectCss();
    var el = DOC.getElementById('mlpfToast');
    if (!el) { el = DOC.createElement('div'); el.id = 'mlpfToast'; el.className = 'mlpf-toast'; DOC.body.appendChild(el); }
    el.textContent = msg;
    el.classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove('on'); }, 2200);
  }

  /* ───────────────────────── 색 ───────────────────────── */
  var PALETTE = ['#4f7cff', '#f0b90b', '#f6465d', '#2f7cf6', '#34d399', '#a78bfa', '#fb923c', '#22d3ee', '#f472b6', '#84cc16'];
  function colorOf(i) { return PALETTE[i % PALETTE.length]; }
  function tone(v) { return (isNum(v) && v > 0) ? 'up' : (isNum(v) && v < 0) ? 'down' : 'flat'; }
  var MK_LABEL = { kr: '국장', us: '미장', coin: '코인' };

  /* ───────────────────────── 메인 렌더 ───────────────────────── */
  function renderInto(rootEl, opts) {
    injectCss();
    opts = opts || {};
    var c = calc();
    var html = '';
    /* v4.12.66 · P0-4 — 보유 0종목이면 공유 카드 버튼을 비활성(빈 판 공유 차단) */
    html += '<div class="mlpf-hd"><div><h3>📊 내 포트폴리오</h3><p class="mlpf-sub">실시간 시세로 평가손익 자동 계산</p></div>' +
      (c.count ? '<button type="button" class="mlpf-btn sm gold" data-mlpf-act="share">🖼️ 공유 카드</button>' : '<button type="button" class="mlpf-btn sm" disabled aria-disabled="true" title="종목을 추가하면 공유 카드를 만들 수 있어요">🖼️ 공유 카드</button>') + '</div>';
    html += '<div class="mlpf-privacy" data-mlpf-privacy="1">🔒 내 폰에만 저장됨 · 서버 전송·계좌 연동 없음</div>';
    if (!c.count) {
      html += '<div class="mlpf-empty"><b>아직 담은 종목이 없어요</b><p>국장·미장·코인을 검색해 평균단가와 수량만 넣으면<br>평가금액·수익률·비중을 실시간 시세로 계산해 드려요.</p>' +
        '<button type="button" class="mlpf-btn pri" data-mlpf-act="add">＋ 첫 종목 추가</button></div>';
      html += '<div class="mlpf-actions"><button type="button" class="mlpf-btn" data-mlpf-act="import">⬆ 백업 불러오기</button></div>';
      html += '<div class="mlpf-note">로그인·계좌 연동 없이 이 브라우저에만 저장돼요. 브라우저 캐시를 지우면 사라지니 <b>JSON 백업</b>을 권장해요.</div>';
      rootEl.innerHTML = html;
      return;
    }
    var ucls = tone(c.totalPnlPct);
    html += '<div class="mlpf-card mlpf-sum" data-mlpf-sum="1">';
    html += '<div class="mlpf-sum-k">총 평가금액</div><div class="mlpf-sum-v">' + esc(fmtKrw(c.totalValueKrw)) + '</div>';
    html += '<div class="mlpf-sum-r"><span class="mlpf-pill ' + ucls + '">' + esc(fmtPct(c.totalPnlPct)) + '</span>' +
      '<span class="mlpf-' + ucls + '">' + esc(fmtSignedKrw(c.totalPnlKrw)) + '</span>' +
      (isNum(c.dayPnlKrw) ? '<span>오늘 <b class="mlpf-' + tone(c.dayPnlPct) + '">' + esc(fmtSignedKrw(c.dayPnlKrw)) + ' (' + esc(fmtPct(c.dayPnlPct)) + ')</b></span>' : '') +
      '</div>';
    html += '<div class="mlpf-allocbar" aria-label="자산 비중">';
    c.items.forEach(function (it, i) {
      if (it.sharePct <= 0) return;
      html += '<i style="width:' + it.sharePct.toFixed(2) + '%;background:' + colorOf(i) + '"></i>';
    });
    html += '</div><div class="mlpf-legend">';
    c.items.forEach(function (it, i) {
      html += '<span><em style="background:' + colorOf(i) + '"></em>' + esc(it.entry.name) + ' ' + it.sharePct.toFixed(1) + '%</span>';
    });
    html += '</div></div>';

    html += '<div class="mlpf-row2"><div class="mlpf-seg" role="tablist">' +
      '<button type="button" class="' + (prefs.fxMode === 'native' ? 'on' : '') + '" data-mlpf-act="fx" data-fx="native">통화 그대로</button>' +
      '<button type="button" class="' + (prefs.fxMode === 'krw' ? 'on' : '') + '" data-mlpf-act="fx" data-fx="krw">원화 환산</button>' +
      '</div><span class="mlpf-fx">' + (isNum(c.fx) ? 'USD/KRW ' + c.fx.toLocaleString('ko-KR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : 'USD/KRW –') + '</span></div>';

    html += '<div class="mlpf-list">';
    c.items.forEach(function (it, i) {
      var h = it.entry, cls = tone(it.pnlPct);
      var isUsd = h.ccy === 'USD';
      var conv = prefs.fxMode === 'krw' && isUsd && isNum(it.toKrw);
      html += '<div class="mlpf-item" data-hid="' + esc(h.id) + '">';
      html += '<div class="mlpf-it-top"><span class="mlpf-mk ' + h.market + '">' + MK_LABEL[h.market] + '</span><b>' + esc(h.name) + '</b><span class="mlpf-sym">' + esc(h.symbol) + '</span>' +
        '<span class="mlpf-pct mlpf-' + cls + '">' + esc(fmtPct(it.pnlPct)) + '</span></div>';
      html += '<div class="mlpf-it-grid">';
      html += '<span>평단 <b>' + esc(fmtNative(h.avgPrice, h.ccy, h.avgPrice)) + '</b> · <b>' + esc(fmtQty(h.qty)) + '</b></span>';
      if (it.live) {
        if (conv) html += '<span>현재 <b>' + esc(fmtKrw(it.price * c.fx)) + '</b> <em class="mlpf-' + tone(it.pc) + '">' + esc(fmtPct(it.pc)) + '</em></span>';
        else html += '<span>현재 <b>' + esc(fmtNative(it.price, h.ccy, it.price)) + '</b> <em class="mlpf-' + tone(it.pc) + '">' + esc(fmtPct(it.pc)) + '</em></span>';
      } else html += '<span>현재 <b>–</b> <em>시세 없음</em></span>';
      if (conv) html += '<span>평가 <b>' + esc(fmtKrw(it.valK)) + '</b> <em>(' + esc(fmtUsd(it.valN)) + ')</em></span>';
      else html += '<span>평가 <b>' + esc(fmtNative(it.valN, h.ccy, it.price)) + '</b>' + (isUsd && isNum(it.valK) ? ' <em>≈ ' + esc(fmtKrw(it.valK)) + '</em>' : '') + '</span>';
      if (conv) html += '<span>손익 <b class="mlpf-' + cls + '">' + esc(fmtSignedKrw(it.pnlK)) + '</b></span>';
      else html += '<span>손익 <b class="mlpf-' + cls + '">' + esc((it.pnlN > 0 ? '+' : '') + fmtNative(it.pnlN, h.ccy, it.price)) + '</b></span>';
      html += '</div>';
      if (h.note || h.memoDate) html += '<div class="mlpf-note-line">' + (h.memoDate ? esc(h.memoDate) + ' · ' : '') + esc(h.note) + '</div>';
      html += '<div class="mlpf-it-bar"><i style="width:' + it.sharePct.toFixed(1) + '%;background:' + colorOf(i) + '"></i></div>';
      html += '<div class="mlpf-it-act"><button type="button" class="mlpf-mini" data-mlpf-act="edit" data-hid="' + esc(h.id) + '">수정</button>' +
        '<button type="button" class="mlpf-mini" data-mlpf-act="del" data-hid="' + esc(h.id) + '">삭제</button></div>';
      html += '</div>';
    });
    html += '</div>';

    html += '<div class="mlpf-actions">' +
      '<button type="button" class="mlpf-btn pri" data-mlpf-act="add">＋ 종목 추가</button>' +
      '<button type="button" class="mlpf-btn" data-mlpf-act="export">⬇ JSON 백업</button>' +
      '<button type="button" class="mlpf-btn" data-mlpf-act="import">⬆ 복원</button>' +
      '<button type="button" class="mlpf-btn danger" data-mlpf-act="clear">🗑 전체 삭제</button></div>';
    html += '<div class="mlpf-note">' + (c.missing ? '⚠ 시세를 못 받은 종목 ' + c.missing + '개는 평단가로 계산했어요.<br>' : '') +
      '입력한 평단·수량으로 계산한 참고용 손익이에요 · 시세 지연 가능 · 투자 권유 아님</div>';
    rootEl.innerHTML = html;
  }

  function reRender() {
    mounted.forEach(function (m) { if (m.root && m.root.isConnected !== false) renderInto(m.root, m.opts); });
  }

  /* ───────────────────────── 추가·수정 모달 ───────────────────────── */
  var FM = null;
  function ensureFormModal() {
    if (FM || !DOC) return FM;
    var bd = DOC.createElement('div'); bd.className = 'mlpf-bd'; bd.id = 'mlpfFormBd'; bd.hidden = true;
    bd.innerHTML = '<div class="mlpf-modal" role="dialog" aria-modal="true" aria-label="종목 추가"><div class="mlpf-mh"><b id="mlpfFormTitle">종목 추가</b><button type="button" class="mlpf-mx" data-fm-close="1" aria-label="닫기">✕</button></div>' +
      '<div class="mlpf-mb">' +
      '<input type="hidden" id="fmId" />' +
      '<div class="mlpf-field"><label for="fmSearch">종목 검색 (국장·미장·코인)</label><div class="mlpf-sugg"><input class="mlpf-in" id="fmSearch" placeholder="예: 삼성전자 · NVDA · 비트코인" autocomplete="off" /><div class="mlpf-sugg-list" id="fmSugg" hidden></div></div></div>' +
      '<div class="mlpf-2col"><div class="mlpf-field"><label for="fmMarket">시장</label><select class="mlpf-sel" id="fmMarket"><option value="kr">국장 (KRW)</option><option value="us">미장 (USD)</option><option value="coin">코인 (KRW)</option></select></div>' +
      '<div class="mlpf-field"><label for="fmCcy">통화</label><select class="mlpf-sel" id="fmCcy"><option value="KRW">KRW 원</option><option value="USD">USD 달러</option></select></div></div>' +
      '<div class="mlpf-2col"><div class="mlpf-field"><label for="fmSymbol">코드/티커</label><input class="mlpf-in" id="fmSymbol" placeholder="005930 · NVDA · BTC" autocomplete="off" /></div>' +
      '<div class="mlpf-field"><label for="fmName">종목명</label><input class="mlpf-in" id="fmName" placeholder="삼성전자" autocomplete="off" /></div></div>' +
      '<div class="mlpf-2col"><div class="mlpf-field"><label for="fmAvg">평균단가</label><input class="mlpf-in" id="fmAvg" inputmode="decimal" placeholder="172000" autocomplete="off" /></div>' +
      '<div class="mlpf-field"><label for="fmQty">보유수량</label><input class="mlpf-in" id="fmQty" inputmode="decimal" placeholder="10" autocomplete="off" /></div></div>' +
      '<div class="mlpf-2col"><div class="mlpf-field"><label for="fmDate">메모 날짜 (선택)</label><input class="mlpf-in" id="fmDate" type="date" /></div>' +
      '<div class="mlpf-field"><label for="fmNote">메모 (선택)</label><input class="mlpf-in" id="fmNote" placeholder="장기 보유 · 분할 매수 등" autocomplete="off" /></div></div>' +
      '<div class="mlpf-err" id="fmErr" hidden></div>' +
      '<div class="mlpf-note">검색에 없으면 코드·종목명을 직접 입력해 추가할 수 있어요. 저장은 내 폰에만 돼요.</div>' +
      '</div><div class="mlpf-mf"><button type="button" class="mlpf-btn" data-fm-close="1">취소</button><button type="button" class="mlpf-btn pri" id="fmSave">저장</button></div></div>';
    DOC.body.appendChild(bd);
    var q = function (id) { return bd.querySelector('#' + id); };
    var search = q('fmSearch'), sugg = q('fmSugg');
    var picked = null;
    function close() { bd.classList.remove('on'); setTimeout(function () { if (!bd.classList.contains('on')) bd.hidden = true; }, 180); }
    bd.addEventListener('click', function (e) {
      if (e.target === bd || (e.target.closest && e.target.closest('[data-fm-close]'))) close();
    });
    function showSugg() {
      var v = search.value.trim();
      if (!v) { sugg.hidden = true; sugg.innerHTML = ''; return; }
      var list = universeSearch(v, 7);
      if (!list.length) { sugg.hidden = true; sugg.innerHTML = ''; return; }
      sugg.innerHTML = list.map(function (u, i) {
        return '<button type="button" class="mlpf-sugg-item" data-si="' + i + '"><span class="mlpf-mk ' + u.market + '">' + MK_LABEL[u.market] + '</span>' + esc(u.name) + ' <small>' + esc(u.symbol) + '</small></button>';
      }).join('');
      sugg.hidden = false;
      sugg.onclick = function (e) {
        var b = e.target.closest ? e.target.closest('[data-si]') : null;
        if (!b) return;
        var u = list[+b.getAttribute('data-si')];
        if (!u) return;
        picked = u;
        q('fmMarket').value = u.market; q('fmCcy').value = u.ccy;
        q('fmSymbol').value = u.symbol; q('fmName').value = u.name;
        search.value = u.name + ' (' + u.symbol + ')';
        sugg.hidden = true;
        q('fmAvg').focus();
      };
    }
    search.addEventListener('input', function () { picked = null; showSugg(); });
    q('fmMarket').addEventListener('change', function () {
      q('fmCcy').value = q('fmMarket').value === 'us' ? 'USD' : 'KRW';
    });
    q('fmSave').addEventListener('click', function () {
      var err = q('fmErr'); err.hidden = true;
      var id = q('fmId').value;
      var market = q('fmMarket').value, symbol = q('fmSymbol').value.trim();
      if (market === 'kr' && !/^\d{6}$/.test(symbol)) { err.textContent = '국장 코드는 6자리 숫자예요 (예: 005930)'; err.hidden = false; return; }
      if (!symbol) { err.textContent = '코드/티커를 입력해 주세요'; err.hidden = false; return; }
      var entry = {
        market: market, symbol: symbol, name: q('fmName').value.trim() || symbol,
        avgPrice: num(q('fmAvg').value), qty: num(q('fmQty').value),
        ccy: q('fmCcy').value, note: q('fmNote').value, memoDate: q('fmDate').value,
        qkey: picked && (picked.market + ':' + picked.symbol === market + ':' + symbol.toUpperCase()) ? picked.qkey : ''
      };
      if (!isNum(entry.avgPrice) || entry.avgPrice < 0) { err.textContent = '평균단가를 숫자로 입력해 주세요'; err.hidden = false; return; }
      if (!isNum(entry.qty) || entry.qty <= 0) { err.textContent = '보유수량을 0보다 큰 숫자로 입력해 주세요'; err.hidden = false; return; }
      var r = id ? update(id, entry) : add(entry);
      if (!r.ok) { err.textContent = r.error; err.hidden = false; return; }
      close();
      toast(r.updated ? '보유 종목을 수정했어요' : '보유 종목을 추가했어요 · 내 폰에만 저장됨');
      FM.lastFocus = search;
    });
    FM = { bd: bd, close: close, q: q, search: search, sugg: sugg };
    return FM;
  }
  function openForm(entry) {
    var fm = ensureFormModal(); if (!fm) return;
    var q = fm.q;
    q('fmErr').hidden = true;
    if (entry) {
      q('fmId').value = entry.id;
      q('fmSearch').value = entry.name + ' (' + entry.symbol + ')';
      q('fmMarket').value = entry.market; q('fmCcy').value = entry.ccy;
      q('fmSymbol').value = entry.symbol; q('fmName').value = entry.name;
      q('fmAvg').value = entry.avgPrice; q('fmQty').value = entry.qty;
      q('fmNote').value = entry.note || ''; q('fmDate').value = entry.memoDate || '';
      q('mlpfFormTitle').textContent = '보유 종목 수정';
    } else {
      q('fmId').value = '';
      q('fmSearch').value = ''; q('fmSugg').hidden = true;
      q('fmMarket').value = 'kr'; q('fmCcy').value = 'KRW';
      q('fmSymbol').value = ''; q('fmName').value = '';
      q('fmAvg').value = ''; q('fmQty').value = '';
      q('fmNote').value = ''; q('fmDate').value = '';
      q('mlpfFormTitle').textContent = '종목 추가';
    }
    fm.bd.hidden = false;
    requestAnimationFrame(function () { fm.bd.classList.add('on'); });
    setTimeout(function () { try { fm.search.focus(); } catch (_) {} }, 60);
  }

  /* ───────────────────────── 확인 모달 ───────────────────────── */
  function askConfirm(title, body, okLabel, onOk) {
    injectCss();
    var bd = DOC.createElement('div'); bd.className = 'mlpf-bd'; bd.id = 'mlpfConfirmBd';
    bd.innerHTML = '<div class="mlpf-modal" role="alertdialog" aria-modal="true"><div class="mlpf-mh"><b>' + esc(title) + '</b><button type="button" class="mlpf-mx" data-cf-no="1">✕</button></div>' +
      '<div class="mlpf-mb"><p style="margin:0;font-size:13.5px;line-height:1.6;color:var(--tx-2,#a6b2c5)">' + esc(body) + '</p></div>' +
      '<div class="mlpf-mf"><button type="button" class="mlpf-btn" data-cf-no="1">취소</button><button type="button" class="mlpf-btn danger" data-cf-yes="1">' + esc(okLabel) + '</button></div></div>';
    DOC.body.appendChild(bd);
    function close() { bd.remove(); }
    bd.addEventListener('click', function (e) {
      if (e.target === bd || (e.target.closest && e.target.closest('[data-cf-no]'))) { close(); return; }
      if (e.target.closest && e.target.closest('[data-cf-yes]')) { close(); onOk(); }
    });
    requestAnimationFrame(function () { bd.classList.add('on'); });
    return bd;
  }

  /* ───────────────────────── 공유 카드 (1080×1350) ───────────────────────── */
  function roundRect(g, x, y, w, h, r) {
    var rr = Math.min(r, w / 2, h / 2);
    g.beginPath();
    g.moveTo(x + rr, y); g.arcTo(x + w, y, x + w, y + h, rr); g.arcTo(x + w, y + h, x, y + h, rr);
    g.arcTo(x, y + h, x, y, rr); g.arcTo(x, y, x + w, y, rr); g.closePath();
  }
  function fitFont(g, text, weight, size, maxW) {
    var s = size;
    g.font = weight + ' ' + s + 'px ' + FONT;
    while (g.measureText(text).width > maxW && s > 9) { s -= 1; g.font = weight + ' ' + s + 'px ' + FONT; }
    return s;
  }
  function drawBrandMark(g, cx, cy, r) {
    g.save();
    g.strokeStyle = '#e8b43e'; g.lineWidth = Math.max(2, r * 0.16);
    g.beginPath(); g.arc(cx, cy, r * 0.7, 0, Math.PI * 2); g.stroke();
    g.fillStyle = '#ffe7b0'; g.beginPath(); g.arc(cx, cy, r * 0.24, 0, Math.PI * 2); g.fill();
    g.strokeStyle = 'rgba(232,180,62,.6)'; g.lineWidth = Math.max(1.5, r * 0.1);
    g.beginPath(); g.arc(cx, cy, r * 1.04, -0.62, 0.62); g.stroke();
    g.beginPath(); g.arc(cx, cy, r * 1.04, Math.PI - 0.62, Math.PI + 0.62); g.stroke();
    g.restore();
  }

  /* 카드에 실제로 그려지는 문구(테스트·복사용) */
  function shareLines(masked, opts) {
    opts = opts || {};
    var now = opts.now || nowMs();
    masked = masked !== false;
    var c = calc();
    var totalTxt = fmtPct(c.totalPnlPct);
    var alloc = c.items.map(function (it) { return { name: it.entry.name, symbol: it.entry.symbol, shareTxt: it.sharePct.toFixed(1) + '%', retTxt: fmtPct(it.pnlPct), pnlPct: it.pnlPct }; });
    var rows = c.items.map(function (it) {
      var r = { label: it.entry.name + ' (' + it.entry.symbol + ')', shareTxt: it.sharePct.toFixed(1) + '%', retTxt: fmtPct(it.pnlPct), pnlPct: it.pnlPct };
      if (!masked) {
        r.valueTxt = fmtNative(it.valN, it.entry.ccy, it.price);
        r.qtyTxt = fmtQty(it.entry.qty);
        r.avgTxt = '평단 ' + fmtNative(it.entry.avgPrice, it.entry.ccy, it.entry.avgPrice);
      }
      return r;
    });
    var lines = {
      brand: '마켓라이브',
      title: '내 포트폴리오',
      sub: masked ? '금액 숨김 · 수익률만 공개' : '평가금액·수익률 공개',
      big: totalTxt,
      bigLabel: '총 수익률',
      totalValueTxt: masked ? '' : fmtKrw(c.totalValueKrw),
      totalPnlTxt: masked ? '' : fmtSignedKrw(c.totalPnlKrw),
      alloc: alloc, rows: rows,
      stamp: stampKst(now),
      foot1: 'marketlive.kr',
      foot2: '🔍 구글·다음에서 "마켓라이브" 검색',
      foot3: '내 폰에만 저장 · 서버 전송·계좌 연동 없음 · 투자 권유 아님',
      note: masked ? '금액·수량은 숨기고 비중(%)과 수익률(%)만 표시합니다' : '시세 기준 · 지연 가능',
      facts: []
    };
    if (masked) {
      lines.facts.push(c.count + '종목');
      var topIt = c.items[0], bestIt = c.items.slice().sort(function (a, b) { return (b.pnlPct || -1e9) - (a.pnlPct || -1e9); })[0];
      /* v4.12.59 · 소라 시각 검수 — 박스 라벨('최대 비중'·'최고 수익률')과 값이 겹쳐 두 번 찍히던 것 제거 */
      if (topIt) lines.facts.push(topIt.entry.name + ' ' + topIt.sharePct.toFixed(1) + '%');
      if (bestIt) lines.facts.push(bestIt.entry.name + ' ' + fmtPct(bestIt.pnlPct));
    }
    return lines;
  }

  function drawShareCanvas(masked, opts) {
    if (!DOC) return null;
    opts = opts || {};
    var now = opts.now || nowMs();
    var L = shareLines(masked, { now: now });
    var c = calc();
    var W = 1080, H = 1350;
    var cv = DOC.createElement('canvas'); cv.width = W; cv.height = H;
    var g = cv.getContext('2d');

    var bg = g.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, '#0c1630'); bg.addColorStop(0.45, '#080e1c'); bg.addColorStop(1, '#04070d');
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    var rg = g.createRadialGradient(W * 0.5, -40, 0, W * 0.5, -40, 760);
    rg.addColorStop(0, 'rgba(232,180,62,.26)'); rg.addColorStop(1, 'rgba(232,180,62,0)');
    g.fillStyle = rg; g.fillRect(0, 0, W, 780);
    g.save(); g.strokeStyle = 'rgba(232,180,62,.06)'; g.lineWidth = 2;
    for (var rr = 0; rr < 4; rr++) { g.beginPath(); g.arc(W - 70, H - 170, 120 + rr * 70, 0, Math.PI * 2); g.stroke(); }
    g.restore();
    g.strokeStyle = 'rgba(232,180,62,.7)'; g.lineWidth = 3; roundRect(g, 26, 26, W - 52, H - 52, 40); g.stroke();
    g.strokeStyle = 'rgba(232,180,62,.22)'; g.lineWidth = 1.5; roundRect(g, 40, 40, W - 80, H - 80, 30); g.stroke();

    var x0 = 72, x1 = W - 72, innerW = x1 - x0;
    g.textBaseline = 'middle';

    /* 헤더 */
    drawBrandMark(g, x0 + 26, 104, 24);
    g.textAlign = 'left'; g.fillStyle = '#ffe7b0'; g.font = '900 32px ' + FONT; g.fillText(L.brand, x0 + 66, 94);
    g.fillStyle = '#93a0b8'; g.font = '700 21px ' + FONT; g.fillText('내 포트폴리오 · 수익률 요약', x0 + 66, 126);
    g.textAlign = 'right'; g.fillStyle = '#8e9bb0'; g.font = '700 19px ' + FONT; g.fillText(stampKst(now), x1, 108);
    g.strokeStyle = 'rgba(255,255,255,.10)'; g.lineWidth = 2; g.beginPath(); g.moveTo(x0, 164); g.lineTo(x1, 164); g.stroke();

    /* 금액 숨김 배지 */
    g.textAlign = 'left';
    var badgeTxt = masked ? '🔒 금액 숨김 · 수익률만 공개' : '💵 금액·수량 포함';
    g.font = '800 20px ' + FONT;
    var bw = Math.min(innerW, g.measureText(badgeTxt).width + 36);
    g.fillStyle = masked ? 'rgba(240,185,11,.18)' : 'rgba(79,124,255,.20)';
    roundRect(g, x0, 190, bw, 40, 20); g.fill();
    g.fillStyle = masked ? '#ffe7b0' : '#c9d6ff'; g.fillText(badgeTxt, x0 + 18, 211);

    /* 총 수익률 */
    g.fillStyle = '#93a0b8'; g.font = '750 23px ' + FONT; g.fillText(L.bigLabel, x0, 274);
    var retCol = isNum(c.totalPnlPct) ? (c.totalPnlPct > 0 ? '#f6465d' : c.totalPnlPct < 0 ? '#3d8bff' : '#ffffff') : '#ffffff';
    fitFont(g, L.big, 900, 104, innerW);
    g.fillStyle = retCol; g.fillText(L.big, x0, 350);
    if (!masked) {
      g.fillStyle = '#eef2f9'; g.font = '800 30px ' + FONT;
      g.fillText(L.totalValueTxt + '  ·  ' + L.totalPnlTxt, x0, 418);
    } else {
      g.fillStyle = '#8e9bb0'; g.font = '700 22px ' + FONT;
      g.fillText('금액·수량은 숨기고 비중과 수익률만 보여요', x0, 414);
    }

    /* 비중 막대 */
    var barY = masked ? 452 : 462, barH = 24;
    g.fillStyle = 'rgba(255,255,255,.08)'; roundRect(g, x0, barY, innerW, barH, 12); g.fill();
    var cx = x0;
    for (var i = 0; i < c.items.length && i < 10; i++) {
      var it = c.items[i]; if (it.sharePct <= 0) continue;
      var w = Math.max(4, innerW * it.sharePct / 100);
      g.fillStyle = colorOf(i);
      roundRect(g, cx, barY, Math.max(0, Math.min(w, x0 + innerW - cx)), barH, Math.min(12, w / 2)); g.fill();
      cx += w;
      if (cx >= x0 + innerW) break;
    }

    /* 종목 목록 */
    var listY = barY + barH + 34;
    var maxRows = Math.min(c.items.length, 6);
    var rowH = masked ? 96 : 108;
    g.font = '700 20px ' + FONT;
    for (var r = 0; r < maxRows; r++) {
      var row = L.rows[r], itm = c.items[r];
      var y = listY + r * rowH;
      if (y + rowH > 1170) break;
      g.fillStyle = 'rgba(255,255,255,.045)'; roundRect(g, x0, y, innerW, rowH - 12, 18); g.fill();
      g.strokeStyle = 'rgba(255,255,255,.07)'; g.lineWidth = 1.5; roundRect(g, x0, y, innerW, rowH - 12, 18); g.stroke();
      g.fillStyle = colorOf(r); roundRect(g, x0 + 14, y + 18, 8, rowH - 48, 4); g.fill();
      /* 이름 */
      g.textAlign = 'left'; fitFont(g, row.label, 850, 27, innerW - 320);
      g.fillStyle = '#eef2f9'; g.fillText(row.label, x0 + 36, y + 30);
      /* 우측 수익률 */
      g.textAlign = 'right'; g.font = '900 30px ' + FONT;
      g.fillStyle = row.pnlPct > 0 ? '#f6465d' : row.pnlPct < 0 ? '#3d8bff' : '#c7d0e2';
      g.fillText(row.retTxt, x1 - 20, y + 31);
      /* 서브라인 */
      g.textAlign = 'left'; g.fillStyle = '#93a0b8'; g.font = '700 20px ' + FONT;
      var sub = masked
        ? '비중 ' + row.shareTxt
        : '비중 ' + row.shareTxt + '  ·  ' + row.valueTxt + '  ·  ' + row.qtyTxt + '  ·  ' + row.avgTxt;
      fitFont(g, sub, 700, 20, innerW - 56);
      g.fillText(sub, x0 + 36, y + (masked ? 66 : 70));
    }
    if (c.items.length > maxRows) {
      g.textAlign = 'left'; g.fillStyle = '#7f8ca3'; g.font = '700 19px ' + FONT;
      g.fillText('외 ' + (c.items.length - maxRows) + '종목 더', x0 + 8, Math.min(1150, listY + maxRows * rowH + 4));
    }

    /* 금액 숨김 카드 — 남는 아래 공간에 금액 없는 요약 3칸 */
    if (masked && L.facts && L.facts.length) {
      var listEnd = listY + Math.max(1, maxRows) * rowH;
      var factY = Math.max(listEnd + 14, 950);
      if (factY + 92 < 1140) {
        var fw = (innerW - 24) / 3;
        for (var fi = 0; fi < Math.min(3, L.facts.length); fi++) {
          var fx = x0 + fi * (fw + 12);
          g.fillStyle = 'rgba(255,255,255,.045)'; roundRect(g, fx, factY, fw, 84, 16); g.fill();
          g.strokeStyle = 'rgba(255,255,255,.08)'; g.lineWidth = 1.5; roundRect(g, fx, factY, fw, 84, 16); g.stroke();
          g.textAlign = 'center'; g.fillStyle = '#93a0b8'; g.font = '700 17px ' + FONT; g.fillText(['보유 종목', '최대 비중', '최고 수익률'][fi], fx + fw / 2, factY + 26);
          fitFont(g, L.facts[fi], 850, 23, fw - 20); g.fillStyle = '#eef2f9'; g.fillText(L.facts[fi], fx + fw / 2, factY + 56);
        }
      }
    }

    /* 푸터 */
    var fy = 1186;
    g.strokeStyle = 'rgba(255,255,255,.09)'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(x0, fy - 24); g.lineTo(x1, fy - 24); g.stroke();
    g.textAlign = 'center'; g.fillStyle = '#8e9bb0'; g.font = '700 19px ' + FONT;
    g.fillText(L.stamp + ' 기준 · 시세 지연 가능 · 투자 권유 아님', W / 2, fy);
    g.fillStyle = '#e8b43e'; g.font = '900 30px ' + FONT; g.fillText(L.foot1, W / 2, fy + 40);
    g.fillStyle = '#e3c47e'; g.font = '800 20px ' + FONT; g.fillText(L.foot2, W / 2, fy + 74);
    g.fillStyle = '#7f8ca3'; g.font = '700 16px ' + FONT; g.fillText(L.foot3, W / 2, fy + 102);
    return cv;
  }
  function buildShareCanvas(opts) {
    opts = opts || {};
    return drawShareCanvas(opts.masked !== false, opts);
  }

  /* 공유 모달 */
  var SM = null;
  function ensureShareModal() {
    if (SM || !DOC) return SM;
    var bd = DOC.createElement('div'); bd.className = 'mlpf-bd'; bd.id = 'mlpfShareBd'; bd.hidden = true;
    bd.innerHTML = '<div class="mlpf-modal" role="dialog" aria-modal="true" aria-label="포트폴리오 공유 카드"><div class="mlpf-mh"><b>🖼️ 포트폴리오 공유 카드</b><button type="button" class="mlpf-mx" data-sm-close="1" aria-label="닫기">✕</button></div>' +
      '<div class="mlpf-mb">' +
      '<label class="mlpf-chk" for="mlpfMaskChk"><input type="checkbox" id="mlpfMaskChk" checked /><span>금액 숨김 (수익률만 공개)</span></label>' +
      '<p class="mlpf-note" style="margin:6px 0 0">켜 두면 평가금액·수량·평단가를 숨기고 <b>비중 %</b>와 <b>수익률 %</b>만 카드에 담아요. 기본값은 숨김입니다.</p>' +
      '<canvas class="mlpf-share-cv" id="mlpfShareCv" width="1080" height="1350"></canvas>' +
      '<p class="mlpf-note" style="text-align:center">1080×1350 PNG · 내 폰에만 저장된 종목으로 만든 카드예요.</p>' +
      '</div><div class="mlpf-mf"><button type="button" class="mlpf-btn" data-sm-close="1">닫기</button><button type="button" class="mlpf-btn" id="mlpfCopyBtn">📋 요약 복사</button><button type="button" class="mlpf-btn gold" id="mlpfSaveBtn">💾 이미지 저장</button></div></div>';
    DOC.body.appendChild(bd);
    SM = { bd: bd };
    function close() { bd.classList.remove('on'); setTimeout(function () { if (!bd.classList.contains('on')) bd.hidden = true; }, 180); }
    SM.close = close;
    bd.addEventListener('click', function (e) { if (e.target === bd || (e.target.closest && e.target.closest('[data-sm-close]'))) close(); });
    var chk = bd.querySelector('#mlpfMaskChk');
    chk.addEventListener('change', function () { redrawShare(); });
    bd.querySelector('#mlpfSaveBtn').addEventListener('click', function () {
      var cv = SM.cv; if (!cv) return;
      var masked = chk.checked;
      cv.toBlob(function (blob) {
        if (!blob) { toast('이미지를 만들지 못했어요'); return; }
        var a = DOC.createElement('a');
        var url = URL.createObjectURL(blob);
        a.href = url; a.download = 'marketlive-portfolio-' + (masked ? 'rate' : 'full') + '-' + stampKst(nowMs()).slice(0, 10).replace(/\./g, '') + '.png';
        DOC.body.appendChild(a); a.click(); a.remove();
        setTimeout(function () { URL.revokeObjectURL(url); }, 3000);
        toast(masked ? '금액 숨김 카드 저장 완료' : '카드 저장 완료');
      }, 'image/png');
    });
    bd.querySelector('#mlpfCopyBtn').addEventListener('click', function () {
      var masked = chk.checked;
      var c = calc();
      var lines = ['📊 내 포트폴리오' + (masked ? ' (금액 숨김 · 수익률만)' : ''), '총 수익률 ' + fmtPct(c.totalPnlPct)];
      if (!masked) lines.push('총 평가금액 ' + fmtKrw(c.totalValueKrw) + ' · 평가손익 ' + fmtSignedKrw(c.totalPnlKrw));
      c.items.slice(0, 8).forEach(function (it) {
        lines.push('· ' + it.entry.name + ' (' + it.entry.symbol + ') 비중 ' + it.sharePct.toFixed(1) + '% · 수익률 ' + fmtPct(it.pnlPct) + (masked ? '' : ' · ' + fmtNative(it.valN, it.entry.ccy, it.price)));
      });
      lines.push('기준 ' + stampKst(nowMs()) + ' · marketlive.kr · 투자 권유 아님');
      var txt = lines.join('\n');
      function done(ok) { toast(ok ? '요약을 복사했어요' : '복사가 안 됐어요 · 길게 눌러 복사해 주세요'); }
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(function () { done(true); }, function () { done(false); });
        else done(false);
      } catch (_) { done(false); }
    });
    return SM;
  }
  function redrawShare() {
    if (!SM) return;
    var chk = SM.bd.querySelector('#mlpfMaskChk');
    var cv = drawShareCanvas(chk.checked, { now: nowMs() });
    if (!cv) return;
    var live = SM.bd.querySelector('#mlpfShareCv');
    if (live) { live.width = cv.width; live.height = cv.height; live.getContext('2d').drawImage(cv, 0, 0); }
    SM.cv = cv; SM.masked = chk.checked;
    SM.bd.setAttribute('data-masked', chk.checked ? '1' : '0');
  }
  function openShareModal() {
    /* v4.12.66 · P0-4 — 보유 종목이 없으면 빈 카드 대신 안내 */
    if (!state.holdings || !state.holdings.length) { toast('아직 담은 종목이 없어요 · 첫 종목을 추가하면 공유 카드를 만들 수 있어요'); return null; }
    ensureShareModal();
    SM.bd.hidden = false;
    requestAnimationFrame(function () { SM.bd.classList.add('on'); redrawShare(); });
    return SM.cv;
  }

  /* ───────────────────────── 마운트 ───────────────────────── */
  function mount(container, opts) {
    if (!DOC || !container) return null;
    injectCss();
    opts = opts || {};
    if (opts.universe) setUniverse(opts.universe);
    if (opts.quotes) quotes = opts.quotes;
    if (opts.usdKrw != null) usdKrw = num(opts.usdKrw);
    if (opts.storageKey) { /* test-only override not supported — fixed key */ }
    var rootEl = container;
    rootEl.classList.add('mlpf');
    var rec = { root: rootEl, opts: opts };
    mounted.push(rec);
    if (!rootEl.__mlpfBound) {
      rootEl.__mlpfBound = true;
      rootEl.addEventListener('click', function (e) {
        var b = e.target && e.target.closest ? e.target.closest('[data-mlpf-act]') : null;
        if (!b) return;
        var act = b.getAttribute('data-mlpf-act');
        if (act === 'add') openForm(null);
        else if (act === 'edit') { var id = b.getAttribute('data-hid'); var h = state.holdings[findIndex(id)]; if (h) openForm(h); }
        else if (act === 'del') {
          var id2 = b.getAttribute('data-hid'); var h2 = state.holdings[findIndex(id2)]; if (!h2) return;
          askConfirm('종목 삭제', h2.name + ' (' + h2.symbol + ') 보유 기록을 삭제할까요? 내 폰에 저장된 내용에서 지워져요.', '삭제', function () { remove(id2); toast('삭제했어요'); });
        }
        else if (act === 'fx') { var fx = b.getAttribute('data-fx') === 'krw' ? 'krw' : 'native'; if (fx !== prefs.fxMode) { prefs.fxMode = fx; save(); reRender(); } }
        else if (act === 'share') openShareModal();
        else if (act === 'export') {
          var txt = exportJSON();
          try {
            var blob = new Blob([txt], { type: 'application/json' });
            var url = URL.createObjectURL(blob);
            var a = DOC.createElement('a'); a.href = url;
            a.download = 'marketlive-portfolio-backup-' + stampKst(nowMs()).slice(0, 10).replace(/\./g, '') + '.json';
            DOC.body.appendChild(a); a.click(); a.remove();
            setTimeout(function () { URL.revokeObjectURL(url); }, 3000);
            toast('JSON 백업 파일을 내려받았어요');
          } catch (_) { toast('백업 파일을 만들지 못했어요'); }
        }
        else if (act === 'import') {
          var inp = DOC.createElement('input'); inp.type = 'file'; inp.accept = 'application/json,.json';
          inp.onchange = function () {
            var f = inp.files && inp.files[0]; if (!f) return;
            var fr = new FileReader();
            fr.onload = function () {
              var res = importJSON(String(fr.result || ''));
              if (!res.ok) { toast(res.error || '가져오지 못했어요'); return; }
              toast(res.count + '개 보유 종목을 불러왔어요' + (res.skipped ? ' (형식 오류 ' + res.skipped + '건 건너뜀)' : ''));
            };
            fr.readAsText(f);
          };
          inp.click();
        }
        else if (act === 'clear') {
          var n = state.holdings.length;
          askConfirm('전체 삭제', '내 폰에 저장된 보유 종목 ' + n + '개를 모두 지울까요? 되돌릴 수 없어요. (미리 JSON 백업을 받아 두면 복원할 수 있어요)', '전체 삭제', function () { clearAll(); toast('전체 삭제했어요'); });
        }
      });
    }
    renderInto(rootEl, opts);
    return {
      render: function () { renderInto(rootEl, opts); },
      openAdd: function () { openForm(null); },
      openShare: openShareModal,
      unmount: function () { var i = mounted.indexOf(rec); if (i >= 0) mounted.splice(i, 1); }
    };
  }

  load();

  var api = {
    version: VERSION,
    STORE_KEY: STORE_KEY,
    load: load, list: list, add: add, update: update, remove: remove, clearAll: clearAll,
    exportJSON: exportJSON, importJSON: importJSON,
    setQuotes: setQuotes, setUsdKrw: setUsdKrw, setUniverse: setUniverse, universeSearch: universeSearch,
    calc: calc,
    mount: mount,
    openShareModal: openShareModal,
    buildShareCanvas: buildShareCanvas,
    shareLines: shareLines,
    getPrefs: function () { return clone(prefs); },
    toast: toast,
    _test: {
      normalizeEntry: normalizeEntry, fmtKrw: fmtKrw, fmtUsd: fmtUsd, fmtNative: fmtNative, fmtQty: fmtQty, fmtPct: fmtPct,
      mapUniverseItem: mapUniverseItem, calcFrom: calcFrom, priceDp: priceDp, stampKst: stampKst,
      setNow: function (t) { nowOverride = t; }, getState: function () { return clone(state); },
      setHoldingsForTest: function (arr) { state.holdings = (arr || []).map(normalizeEntry).filter(Boolean); },
      setQuotesDirect: function (q) { quotes = q || {}; }, setFx: function (r) { usdKrw = num(r); }
    }
  };
  return api;
});

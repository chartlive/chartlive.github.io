/*! ml_stock_brief.js — 마켓라이브 v4.12.64 『🤖 종목 AI 분석』 통합 1장 독립 모듈 v1.1.1
 * ─ v1.1.1 · v4.12.64 · 상세 헤더와 같은 라이브 가격·등락률로 AI 카드 가격을 즉시 맞춤(syncQuote · 마운트 뒤 틱이 지나도 어긋나지 않게)
 * ─ v1.1.0 · v4.12.63 · 이름 복구(🤖 종목 AI 분석) · 이유 한 줄 카드 삭제 · 빈 '주의할 점' 숨김 · 소형 테마(제습기 등) 필터
 *   · 📉 공매도 현황(당일 비중·거래량·대금 · 평단 vs 현재가 · 10일 평균 · 전일 대비 %p · 10일 미니 막대)을 카드·공유 이미지에 통합
 *   · 공유 이미지(1080×1350) 제목 '삼성전자 (005930)' + 현재가·등락률 · 출처 한국거래소(KRX)
 * ─ v1.0.1 · v4.12.62 · 기업·재무 응답을 기다리는 동안 '불러오는 중…'을 보여 주고, '자료 없음'은 응답이 온 뒤에만 표시
 * ─ 기존 '종목 AI 분석'의 애매한 숫자 점수(○○/100)를 없애고,
 *   실제 데이터(시세·기업개요·재무/예상·수급·공매도·테마·뉴스)를 한 화면에 정리한 1페이지 분석.
 * ─ 점수 없음 · 매수/매도 추천 없음 · 사실 숫자만. 외부 의존성 0 · 기존 파일 수정 0
 * ─ 연동: <script src="ml_stock_brief.js?v=4.12.63" defer></script>
 *         MLStockBrief.mount(container, item, ctx)
 * ─ ctx (모두 선택):
 *     { now, quotes, quote, news, themes, stockFlow, flow, short, supply,
 *       company (MLCompanyInfo 모델 또는 raw bundle), onOpenFinancials: fn(item, tab) }
 * ─ 공개 API: window.MLStockBrief
 *     buildBrief(item, ctx) → model, renderHtml(model) → HTML, mount(container, item, ctx)
 *     copySummary(model), buildShareCanvas(model, {tech}) → 1080×가변 canvas, openShare(model, {tech}) → openCapModal(#capModal), summaryText(model)
 *     _test: { pctChange, pickFin, buildChecks, fmtMetric, latestCols }
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(root);
  else root.MLStockBrief = factory(root);
})(typeof globalThis !== 'undefined' ? globalThis : this, function (root) {
  'use strict';

  var VERSION = '1.3.0';   /* v4.12.75 · 📉 공매도 30거래일 넓은 줄그래프(% 단위) + 누적 공매도 거래 4칸 · 📊 매출·영업이익 2중 막대 + 영업이익률 꺾은선 · 🩺 재무 건강검진 4칸 · 기관 0만→0억 */   /* v4.12.74 · 공유 카드 전면 개편(100점 채점표·기술적 요약 게이지·3줄 코멘트·매동·뉴스·가변 높이·공통 캡처 모달) */   /* v4.12.65 · 조 금액 천 단위 콤마(1,075.0조) */
  var DOC = (typeof document !== 'undefined') ? document : null;
  var FONT = '"Pretendard Variable",Pretendard,-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif';

  function isNum(v) { return typeof v === 'number' && isFinite(v); }
  function num(v) {
    if (v == null) return NaN;
    if (typeof v === 'number') return isFinite(v) ? v : NaN;
    var s = String(v).trim().replace(/[,\s%₩$원배주]/g, '');
    if (!s || /^(-|–|—|n\/?a)$/i.test(s)) return NaN;
    var n = parseFloat(s);
    return isFinite(n) ? n : NaN;
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return c === '&' ? '&amp;' : c === '<' ? '&lt;' : c === '>' ? '&gt;' : c === '"' ? '&quot;' : '&#39;';
    });
  }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function stampKst(ts) {
    var d = new Date(ts + 9 * 3600000);
    return d.getUTCFullYear() + '.' + pad2(d.getUTCMonth() + 1) + '.' + pad2(d.getUTCDate()) + ' ' + pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()) + ' KST';
  }
  function kstToday(ts) {
    var d = new Date(ts + 9 * 3600000);
    return d.getUTCFullYear() + pad2(d.getUTCMonth() + 1) + pad2(d.getUTCDate());
  }
  function fmtKrw(n) { if (!isNum(n)) return '–'; var r = Math.round(n); return (r < 0 ? '-' : '') + Math.abs(r).toLocaleString('en-US') + '원'; }
  function fmtSignedKrw(n) { if (!isNum(n)) return '–'; var r = Math.round(n); return (r > 0 ? '+' : r < 0 ? '-' : '') + Math.abs(r).toLocaleString('en-US') + '원'; }
  function fmtUsd(n, dp) { if (!isNum(n)) return '–'; var d = dp == null ? 2 : dp; return (n < 0 ? '-$' : '$') + Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function fmtPct(v) { if (!isNum(v)) return '–'; var r = Math.abs(v) < 0.005 ? 0 : v; return (r > 0 ? '+' : '') + r.toFixed(2) + '%'; }
  function pctChange(cur, prev) { if (!isNum(cur) || !isNum(prev) || prev === 0) return NaN; return (cur / prev - 1) * 100; }
  function safeUrl(u) { var s = String(u || '').trim(); return /^https?:\/\/[^\s"'<>]+$/i.test(s) ? s : ''; }

  /* ───────────────────────── 데이터 추출 ───────────────────────── */
  function quoteOf(item, ctx) {
    if (ctx.quote && isNum(num(ctx.quote.p))) return ctx.quote;
    var q = ctx.quotes || {};
    var keys = [item.id, item.tk, item.key, item.symbol, item.ko, item.name];
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i];
      if (k && q[k] && isNum(num(q[k].p))) {
        var x = q[k];
        return { p: num(x.p), pc: num(x.pc), c: num(x.c), prev: num(x.prev), ts: num(x.ts), src: x.src || '', vol: num(x.vol) };
      }
    }
    return null;
  }
  function rowOf(fin, title) {
    if (!fin || !fin.rows) return null;
    for (var i = 0; i < fin.rows.length; i++) if (fin.rows[i].title === title) return fin.rows[i];
    return null;
  }
  function valOf(row, colKey) {
    if (!row) return NaN;
    var c = row.cells && row.cells[colKey];
    return c && isNum(c.value) ? c.value : NaN;
  }
  function latestCols(fin) {
    if (!fin || !fin.cols || !fin.cols.length) return { actual: [], est: [] };
    var actual = fin.cols.filter(function (c) { return !c.isEst; });
    var est = fin.cols.filter(function (c) { return c.isEst; });
    return { actual: actual, est: est };
  }
  /* 최근 확정치 + 직전 확정치 + 예상치 */
  function pickFin(fin) {
    if (!fin || !fin.cols || !fin.cols.length) return null;
    var lc = latestCols(fin);
    var last = lc.actual[lc.actual.length - 1] || null;
    var prev = lc.actual[lc.actual.length - 2] || null;
    var est = lc.est[0] || null;
    var picks = {};
    ['매출액', '영업이익', '당기순이익'].forEach(function (t) {
      var r = rowOf(fin, t); if (!r) return;
      picks[t] = {
        last: last ? valOf(r, last.key) : NaN,
        prev: prev ? valOf(r, prev.key) : NaN,
        est: est ? valOf(r, est.key) : NaN
      };
    });
    /* v4.12.66 · P0-2 — 최근 확정 분기 추이(최대 5개) + 예상 1개 — 공유 카드가 빈 판이 되지 않게 채우는 재료 */
    var tRow = rowOf(fin, '매출액');
    var pRow = rowOf(fin, '영업이익') || rowOf(fin, 'EBIT') || rowOf(fin, '당기순이익');
    var trend = [];
    if (tRow) {
      lc.actual.slice(-5).forEach(function (c) {
        var v = valOf(tRow, c.key);
        if (isNum(v)) trend.push({ title: c.title, rev: v, profit: pRow ? valOf(pRow, c.key) : NaN, est: false });
      });
      var e0 = lc.est[0];
      if (e0) { var ev = valOf(tRow, e0.key); if (isNum(ev)) trend.push({ title: e0.title, rev: ev, profit: pRow ? valOf(pRow, e0.key) : NaN, est: true }); }
    }
    return {
      lastCol: last, prevCol: prev, estCol: est,
      actual: lc.actual[lc.actual.length - 1] ? lc.actual[lc.actual.length - 1].key : '',
      prevKey: lc.actual[lc.actual.length - 2] ? lc.actual[lc.actual.length - 2].key : '',
      estKey: est ? est.key : '',
      picks: picks, market: fin.market, unit: fin.unit, cols: fin.cols,
      trend: trend, profitKey: pRow ? pRow.title : ''
    };
  }
  /* 같은 분기 전년 대비(YoY)를 찾는다 — KR 분기는 6분기(전년 동기 포함)가 온다 */
  function quarterYoY(fin) {
    var lc = latestCols(fin);
    var last = lc.actual[lc.actual.length - 1];
    if (!last) return null;
    var m = String(last.title).match(/^(\d{4})\.(\d{2})$/);
    if (!m) return null;
    var ykey = (+m[1] - 1) + '.' + m[2];
    var prevSame = null;
    fin.cols.forEach(function (c) { if (c.title === ykey && !c.isEst) prevSame = c; });
    if (!prevSame) return null;
    var out = { col: prevSame, picks: {} };
    ['매출액', '영업이익', '당기순이익'].forEach(function (t) {
      var r = rowOf(fin, t);
      if (!r) return;
      out.picks[t] = { cur: valOf(r, last.key), prev: valOf(r, prevSame.key) };
    });
    return out;
  }
  function fmtFinAmt(v, market) {
    if (!isNum(v)) return '–';
    if (market === 'us') return Math.abs(v) >= 1000 ? '$' + (v / 1000).toFixed(1) + 'B' : '$' + Math.round(v) + 'M';
    var a = Math.abs(v), s = v < 0 ? '-' : '';
    if (a >= 10000) return s + (a / 10000).toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + '조';
    return s + Math.round(a).toLocaleString('en-US') + '억';
  }

  /* 수급 */
  function flowOf(item, ctx) {
    var code = String(item.tk || item.key || item.symbol || '').replace(/[^0-9A-Za-z]/g, '');
    var sf = ctx.stockFlow || {};
    var box = (code && sf[code]) || (item.id && sf[item.id]);
    var rows = box && (Array.isArray(box) ? box : box.rows);
    if (!rows || !rows.length) return null;
    var last = rows[0], prev = rows[1] || null;
    if (!isNum(num(last.f)) && !isNum(num(last.o)) && !isNum(num(last.p))) return null;
    function streak(key) {
      var vals = rows.map(function (r) { return num(r && r[key]); }).filter(isNum);
      if (!vals.length || vals[0] === 0) return null;
      var neg = vals[0] < 0, n = 0;
      for (var i = 0; i < vals.length; i++) { if (vals[i] === 0 || (vals[i] < 0) !== neg) break; n++; }
      return { n: n, dir: neg ? 'sell' : 'buy' };
    }
    return {
      date: String(last.d || ''), rows: rows,
      p: num(last.p), f: num(last.f), o: num(last.o), r: num(last.r),
      prevF: prev ? num(prev.f) : NaN, prevO: prev ? num(prev.o) : NaN,
      fs: streak('f'), os: streak('o'), ps: streak('p')
    };
  }

  /* 공매도 — 최근 30거래일(최신순) + 당일/전일/30일 평균 + 누적 공매도 거래(가중 비중·가중 평단) 계산
     · 원천(KIS FHPST04830000)은 일별 공매도 '거래'만 준다. 누적도 '거래 기준'이며 공매도 잔고(T+2)는 KRX 개방 후 추가 — 잔고를 지어내지 않는다. */
  function shortOf(item, ctx) {
    var sh = ctx.short;
    if (!sh) return null;
    var rows = Array.isArray(sh) ? sh : sh.rows;
    if (!rows || !rows.length) return null;
    var sorted = rows.slice().sort(function (a, b) { return String(b.d || '') < String(a.d || '') ? -1 : String(b.d || '') > String(a.d || '') ? 1 : 0; });
    var last = sorted[0] || {};
    if (!isNum(num(last.rlim)) && !isNum(num(last.qty))) return null;
    var lim = sorted.slice(0, 30);
    var vals = lim.map(function (r) { return num(r.rlim); }).filter(isNum);
    var avgN = vals.length ? vals.reduce(function (s, v) { return s + v; }, 0) / vals.length : NaN;
    var prev = sorted[1] || null;
    var prevR = prev ? num(prev.rlim) : NaN;
    var rlim = num(last.rlim);
    /* 누적 공매도 거래 (최근 N거래일 · 거래 기준): 거래량 합 · 대금 합 · 가중 비중(수량÷거래량) · 가중 평단(대금÷수량) */
    var cQty = 0, cVol = 0, cAmt = 0, hasQty = false, hasVol = false, hasAmt = false;
    lim.forEach(function (r) {
      var q2 = num(r.qty), v2 = num(r.vol), a2 = num(r.samt);
      if (isNum(q2)) { cQty += q2; hasQty = true; }
      if (isNum(v2)) { cVol += v2; hasVol = true; }
      if (isNum(a2)) { cAmt += a2; hasAmt = true; }
    });
    var cum = {
      days: lim.length,
      qty: hasQty ? cQty : NaN, vol: hasVol ? cVol : NaN, amt: hasAmt ? cAmt : NaN,
      se: hasAmt ? cAmt / 1e8 : NaN,   /* 억원 */
      rlim: (hasQty && hasVol && cVol > 0) ? (cQty / cVol * 100) : NaN,
      avg: (hasQty && hasAmt && cQty > 0) ? (cAmt / cQty) : NaN
    };
    return {
      d: String(last.d || ''), rlim: rlim, qty: num(last.qty), vol: num(last.vol), se: num(last.se), avg: num(last.avg), pending: !!sh.pending,
      close: num(last.c), rows: lim, days: lim.length, avgN: avgN, avg10: avgN, prevR: prevR, prevD: prev ? String(prev.d || '') : '',
      chgPp: (isNum(rlim) && isNum(prevR)) ? rlim - prevR : NaN, cum: cum
    };
  }
  function fmtEokShort(v) { if (!isNum(v)) return '–'; var a = Math.abs(v); if (a >= 10000) return (v / 10000).toFixed(1) + '조원'; if (a >= 1) return Math.round(a).toLocaleString('en-US') + '억원'; return Math.round(a * 10000).toLocaleString('en-US') + '만원'; }
  function fmtShortPct(v) { if (!isNum(v)) return '–'; return v.toFixed(2) + '%'; }
  function fmtPp(v) { if (!isNum(v)) return '–'; return (v > 0 ? '+' : '') + v.toFixed(2) + '%p'; }
  function fmtQtyShort(v) {
    if (!isNum(v)) return '–';
    var a = Math.abs(v);
    if (a >= 1e8) return (v / 1e8).toFixed(1) + '억주';
    if (a >= 1e4) return (v / 1e4).toLocaleString('en-US', { maximumFractionDigits: 1 }) + '만주';
    return Math.round(v).toLocaleString('en-US') + '주';
  }
  /* 공매도 평단 vs 현재가 괴리 — 현재가가 평단보다 높으면 공매도 세력 손실 구간 */
  function shortZone(price, avg) {
    if (!isNum(price) || !isNum(avg) || avg <= 0 || price <= 0) return null;
    var gap = (price / avg - 1) * 100;
    return { gap: gap, loss: gap >= 0, label: gap >= 0 ? '공매도 손실 구간' : '공매도 이익 구간' };
  }
  /* 한 줄 해석 — '전일 2.09% → 0.75% (-1.34%p) · 30일 평균(1.48%) 하회' */
  function shortComment(s) {
    if (!s) return '';
    var bits = [];
    if (isNum(s.prevR) && isNum(s.rlim)) bits.push('전일 ' + fmtShortPct(s.prevR) + ' → ' + fmtShortPct(s.rlim) + ' (' + fmtPp(s.chgPp) + ')');
    else if (isNum(s.rlim)) bits.push('당일 ' + fmtShortPct(s.rlim));
    if (isNum(s.avgN) && isNum(s.rlim)) {
      var t = s.avgN, nd = s.days || (s.rows ? s.rows.length : 0) || 30;
      bits.push(nd + '일 평균(' + fmtShortPct(t) + ') ' + (s.rlim < t - 0.005 ? '하회' : s.rlim > t + 0.005 ? '상회' : '부합'));
    }
    return bits.join(' · ');
  }

  /* 테마 매칭 — v4.12.63 · 소형·비주력 테마 제외(제습기 8종목·27위 같은 우연 매칭이 대형주에 붙지 않게)
     · 상위(1~15위)이면서 종목 수 10개 이상인 테마만 표시한다. 해당 테마가 없으면 테마 줄 자체를 숨긴다. */
  var THEME_TOP_RANK = 15, THEME_MIN_TOTAL = 10;
  function themeIsMajor(th) {
    var total = num(th.total), rank = num(th.rank);
    if (isNum(total) && total > 0 && total < THEME_MIN_TOTAL) return false;
    if (isNum(rank) && rank > THEME_TOP_RANK) return false;
    return true;
  }
  function themesOf(item, ctx) {
    var out = [];
    var code = String(item.tk || item.key || '').replace(/[^0-9A-Za-z]/g, '');
    var nm = String(item.ko || item.name || '');
    (ctx.themes || []).forEach(function (th) {
      if (!th || !themeIsMajor(th)) return;
      var ld = th.leaders || [];
      for (var i = 0; i < ld.length; i++) {
        var L = ld[i] || {};
        if ((code && String(L.code || '').replace(/[^0-9A-Za-z]/g, '') === code) || (nm && L.name === nm)) {
          out.push({ name: String(th.name || '').replace(/\s*\([^)]*\)\s*/g, ' ').trim(), pct: num(th.pct), rank: num(th.rank), up: num(th.up), dn: num(th.dn), total: num(th.total) });
          break;
        }
      }
    });
    out.sort(function (a, b) { return Math.abs(b.pct) - Math.abs(a.pct); });
    return out.slice(0, 2);
  }

  /* 뉴스 */
  function newsOf(item, ctx, why) {
    var out = [];
    if (why && why.events) {
      why.events.forEach(function (e) { if (e.kind === 'news') out.push({ title: e.title, src: e.src, ts: e.ts, link: e.link }); });
    }
    if (!out.length && root.MLWhyMoved && root.MLWhyMoved._test && ctx.news) {
      try {
        var hits = root.MLWhyMoved._test.matchNews(item, ctx.news, { now: ctx.now || Date.now() });
        hits.slice(0, 4).forEach(function (h) { out.push({ title: h.title, src: String(h.n.src || h.n.tag || ''), ts: h.ts, link: safeUrl(h.n.link || h.n.url || '') }); });
      } catch (_) {}
    }
    return out.slice(0, 3);
  }
  function relTime(ts, now) {
    if (!isNum(ts) || ts <= 0) return '';
    var d = now - ts;
    if (d < 0 || d < 60000) return '방금';
    if (d < 3600000) return Math.floor(d / 60000) + '분 전';
    if (d < 86400000) return Math.floor(d / 3600000) + '시간 전';
    var dt = new Date(ts + 9 * 3600000);
    return (dt.getUTCMonth() + 1) + '.' + dt.getUTCDate() + ' ' + pad2(dt.getUTCHours()) + ':' + pad2(dt.getUTCMinutes());
  }

  /* ── 팩트 체크포인트 (점수 없음 · 숫자 근거만) ── */
  function buildChecks(d) {
    var pros = [], risks = [];
    function pro(t, w) { pros.push({ icon: '✔', text: t, w: w || 1 }); }
    function risk(t, w) { risks.push({ icon: '⚠', text: t, w: w || 1 }); }
    var fin = d.financials || {}, q = fin.quarter || null, a = fin.annual || null, est = fin.estimate || null, qy = fin.quarterYoY || null;

    /* 실적 */
    if (q && q.picks) {
      var op = q.picks['영업이익'], rev = q.picks['매출액'], net = q.picks['당기순이익'];
      if (op && isNum(op.last)) {
        if (op.last < 0) risk('최근 분기 영업이익 적자 (' + fmtFinAmt(op.last, fin.market) + ')', 5);
        var opQoQ = op.prev ? pctChange(op.last, op.prev) : NaN;
        if (isNum(opQoQ) && opQoQ >= 5) pro('영업이익 QoQ ' + fmtPct(opQoQ) + ' (전분기 대비)', 4);
        if (isNum(opQoQ) && opQoQ <= -5) risk('영업이익 QoQ ' + fmtPct(opQoQ) + ' (전분기 대비)', 4);
      }
      if (rev && isNum(rev.last) && q.prevKey && isNum(rev.prev)) {
        var revQoQ = pctChange(rev.last, rev.prev);
        if (isNum(revQoQ) && revQoQ >= 3) pro('매출 QoQ ' + fmtPct(revQoQ) + ' (전분기 대비)', 3);
        if (isNum(revQoQ) && revQoQ <= -3) risk('매출 QoQ ' + fmtPct(revQoQ) + ' (전분기 대비)', 3);
      }
      if (net && isNum(net.last) && net.last < 0) risk('최근 분기 당기순이익 적자', 4);
    }
    if (qy && qy.picks) {
      var opy = qy.picks['영업이익'];
      if (opy && isNum(opy.cur) && isNum(opy.prev) && opy.prev !== 0) {
        var opYoY = pctChange(opy.cur, opy.prev);
        if (isNum(opYoY) && opYoY >= 10) pro('영업이익 YoY ' + fmtPct(opYoY) + ' (전년 동기 대비)', 3.5);
        if (isNum(opYoY) && opYoY <= -10) risk('영업이익 YoY ' + fmtPct(opYoY) + ' (전년 동기 대비)', 3.5);
      }
    }
    if (est && est.picks && a && a.picks) {
      var opE = est.picks['영업이익'], opA = a.picks['영업이익'];
      if (opE && opA && isNum(opE.est) && isNum(opA.last) && opA.last !== 0) {
        var g = pctChange(opE.est, opA.last);
        if (isNum(g) && g >= 10) pro((est.estCol ? est.estCol.title : '') + '(E) 영업이익 컨센서스 ' + fmtPct(g) + ' (예상)', 2.6);
        if (isNum(g) && g <= -10) risk((est.estCol ? est.estCol.title : '') + '(E) 영업이익 컨센서스 ' + fmtPct(g) + ' (예상)', 2.6);
      }
    }
    /* 밸류·컨센서스 */
    var met = d.metrics || {};
    var per = met.per, pbr = met.pbr, divy = met.divy, cons = d.consensus;
    if (isNum(per)) {
      if (per <= 8 && per > 0) pro('PER ' + per.toFixed(2) + '배 (낮은 밸류 구간)', 2.2);
      else if (per >= 50) risk('PER ' + per.toFixed(1) + '배 (높은 밸류 부담)', 2.6);
    }
    if (isNum(pbr) && pbr > 0 && pbr <= 1) pro('PBR ' + pbr.toFixed(2) + '배 (순자산 이하)', 2);
    if (isNum(divy) && divy >= 2) pro('배당수익률 ' + divy.toFixed(2) + '% (' + (met.divySub || '최근 배당 기준') + ')', 2);
    if (cons && isNum(cons.targetMean) && isNum(d.price)) {
      var up = pctChange(cons.targetMean, d.price);
      if (isNum(up) && up >= 10) pro('증권사 목표주가 평균 ' + (cons.currency === 'USD' ? fmtUsd(cons.targetMean) : fmtKrw(cons.targetMean)) + ' · 현재가 대비 ' + fmtPct(up), 3.2);
      if (isNum(up) && up <= -5) risk('현재가가 목표주가 평균을 ' + Math.abs(up).toFixed(1) + '% 상회', 3.2);
      if (isNum(cons.recommMean)) {
        if (cons.recommMean >= 4) pro('증권사 투자의견 평균 ' + cons.recommMean.toFixed(2) + '/5.00 (매수 우위)', 2.4);
        else if (cons.recommMean <= 2.5) risk('증권사 투자의견 평균 ' + cons.recommMean.toFixed(2) + '/5.00 (보유~매도 우위)', 2.4);
      }
    } else if (!cons && (d.market === 'kr' || d.market === 'us')) {
      risk('증권사 목표주가 데이터 없음', 1.2);
    }
    /* 수급 */
    var fl = d.flow;
    if (fl) {
      if (fl.fs && fl.fs.n >= 2 && fl.fs.dir === 'buy') pro('외국인 ' + fl.fs.n + '거래일 연속 순매수 (최근 ' + fmtEok(fl.f) + ')', 3);
      if (fl.fs && fl.fs.n >= 2 && fl.fs.dir === 'sell') risk('외국인 ' + fl.fs.n + '거래일 연속 순매도 (최근 ' + fmtEok(fl.f) + ')', 3);
      if (!fl.fs && isNum(fl.f) && fl.f <= -50) risk('외국인 순매도 ' + fmtEok(fl.f) + ' (' + fl.date.slice(4, 6) + '.' + fl.date.slice(6, 8) + ')', 2);
      if (fl.os && fl.os.n >= 2 && fl.os.dir === 'buy') pro('기관 ' + fl.os.n + '거래일 연속 순매수 (최근 ' + fmtEok(fl.o) + ')', 2.4);
      if (fl.os && fl.os.n >= 2 && fl.os.dir === 'sell') risk('기관 ' + fl.os.n + '거래일 연속 순매도 (최근 ' + fmtEok(fl.o) + ')', 2.4);
    }
    /* 공매도 */
    var sh = d.short;
    if (sh && isNum(sh.rlim)) {
      var dtxt = sh.d && sh.d.length === 8 ? sh.d.slice(4, 6) + '.' + sh.d.slice(6, 8) : '';
      if (sh.rlim >= 30) risk('공매도 거래 집중 · 비중 ' + sh.rlim.toFixed(1) + '% (' + dtxt + ')', 4);
      else if (sh.rlim >= 10) risk('공매도 비중 ' + sh.rlim.toFixed(1) + '% (' + dtxt + ' 거래량 대비)', 3);
      else if (sh.rlim <= 3) pro('공매도 비중 ' + sh.rlim.toFixed(2) + '% (낮은 공매도 거래)', 1.5);
    }
    /* 가격 위치 */
    if (isNum(d.w52h) && isNum(d.w52l) && isNum(d.price) && d.w52h > d.w52l) {
      var fromHigh = pctChange(d.price, d.w52h);
      var pos = (d.price - d.w52l) / (d.w52h - d.w52l) * 100;
      if (isNum(fromHigh) && fromHigh <= -20) risk('52주 고점 대비 ' + fromHigh.toFixed(1) + '%', 2.2);
      else if (isNum(fromHigh) && fromHigh >= -3) pro('52주 고점 부근 (' + fromHigh.toFixed(1) + '%, 52주 위치 ' + Math.round(pos) + '%)', 1.8);
    }
    /* 테마 */
    if (d.themes && d.themes.length && isNum(d.themes[0].pct) && Math.abs(d.themes[0].pct) >= 2) {
      var t0 = d.themes[0];
      if (t0.pct > 0 && (d.pc == null || d.pc >= 0)) pro(t0.name + ' 테마 동반 강세 (' + fmtPct(t0.pct) + ')', 2);
      else if (t0.pct < 0 && (d.pc == null || d.pc <= 0)) risk(t0.name + ' 테마 동반 약세 (' + fmtPct(t0.pct) + ')', 2);
    }
    pros.sort(function (a, b) { return b.w - a.w; });
    risks.sort(function (a, b) { return b.w - a.w; });
    return { pros: pros.slice(0, 4), risks: risks.slice(0, 4) };
  }
  function fmtEok(v) {
    if (!isNum(v)) return '–';
    var a = Math.abs(v), s = v > 0 ? '+' : v < 0 ? '-' : '';
    if (a >= 100) return s + Math.round(a).toLocaleString('en-US') + '억';
    if (a >= 1) return s + a.toFixed(1) + '억';
    if (Math.round(a * 10000) === 0) return '0억';   /* v4.12.75 · 0만 → 0억 (억/만 단위 튐 통일) */
    return s + Math.round(a * 10000).toLocaleString('en-US') + '만';
  }

  /* ───────────────────────── 모델 ───────────────────────── */
  function buildBrief(item, ctx) {
    ctx = ctx || {};
    item = item || {};
    var now = isNum(ctx.now) ? ctx.now : Date.now();
    var q = quoteOf(item, ctx) || {};
    var price = num(q.p), pc = num(q.pc);
    var market = item.cat === 'coin' ? 'coin' : (item.mk === 'US' ? 'us' : 'kr');

    /* 이유(why) — 뉴스 추출에만 쓰고 화면에는 그리지 않는다 */
    var why = ctx.why || null;
    if (!why && root.MLWhyMoved) { try { why = root.MLWhyMoved.matchWhyMoved(item, ctx); } catch (_) { why = null; } }

    /* 기업 모델 */
    var company = ctx.company || null;
    if (company && !company.metricMap && (company.annual || company.basic || company.overview)) {
      if (root.MLCompanyInfo) { try { company = root.MLCompanyInfo.buildModel(company, { market: market === 'coin' ? 'kr' : market, code: item.tk || item.key, name: item.ko || item.name }); } catch (_) {} }
    }
    var metrics = {};
    if (company && company.metricMap) {
      var mm = company.metricMap;
      metrics.per = mm.per ? num(mm.per.v) : NaN;
      metrics.perSub = mm.per ? (mm.per.sub || '') : '';
      metrics.pbr = mm.pbr ? num(mm.pbr.v) : NaN;
      metrics.divy = mm.dividendYieldRatio ? num(mm.dividendYieldRatio.v) : NaN;
      metrics.divySub = mm.dividendYieldRatio ? (mm.dividendYieldRatio.sub || '') : '';
      metrics.eps = mm.eps ? num(mm.eps.v) : NaN;
      metrics.epsSub = mm.eps ? (mm.eps.sub || '') : '';
      metrics.w52h = mm.highPriceOf52Weeks ? num(mm.highPriceOf52Weeks.v) : NaN;
      metrics.w52l = mm.lowPriceOf52Weeks ? num(mm.lowPriceOf52Weeks.v) : NaN;
      metrics.marketCap = mm.marketValue ? mm.marketValue.v : '';
      metrics.foreignRate = mm.foreignRate ? num(mm.foreignRate.v) : NaN;
    }
    /* v4.12.64 · 시가총액은 20초마다 갱신되는 목록 시총이 더 신선 — 있으면 그 값으로 맞춘다(상세 요약 카드와 같은 값) */
    if (ctx.liveCap && String(ctx.liveCap).trim()) metrics.marketCap = String(ctx.liveCap).trim();

    /* 실적 요약 */
    var financials = { market: market, annual: null, quarter: null, estimate: null, quarterYoY: null, hasAny: false };
    if (company && company.hasFinance) {
      financials.annual = pickFin(company.annual);
      financials.quarter = pickFin(company.quarter);
      var qEst = financials.quarter && financials.quarter.estCol ? financials.quarter : (financials.annual && financials.annual.estCol ? financials.annual : null);
      financials.estimate = qEst;
      /* v4.12.66 · P1-17 — 컨센서스 (E) 가 분기 추정인지 연간 추정인지 명시(217.9조(분기) vs 718.5조(연간) 혼동 방지) */
      financials.estKind = (financials.quarter && financials.quarter.estCol) ? '분기' : '연간';
      financials.quarterYoY = quarterYoY(company.quarter);
      financials.hasAny = !!(financials.annual || financials.quarter);
    }

    var flow = flowOf(item, ctx);
    var shrt = shortOf(item, ctx);
    if (shrt) {
      shrt.px = isNum(price) && price > 0 ? price : shrt.close;
      shrt.zone = shortZone(shrt.px, shrt.avg);
      shrt.comment = shortComment(shrt);
      shrt.cumZone = shrt.cum ? shortZone(shrt.px, shrt.cum.avg) : null;
    }
    var themes = themesOf(item, ctx);
    var news = newsOf(item, ctx, why);

    var model = {
      item: item, id: item.id || item.tk || '', name: String(item.ko || item.name || item.tk || ''),
      symbol: String(item.tk || item.key || item.symbol || ''), market: market,
      ccy: market === 'us' ? 'USD' : 'KRW',
      price: isNum(price) ? price : NaN, pc: isNum(pc) ? pc : NaN, c: num(q.c),
      quoteSrc: q.src || '', quoteTs: q.ts || now,
      basisTxt: stampKst(now), now: now,
      why: why ? { kind: why.kind, headline: why.headline, meta: why.meta, link: why.link, count: why.count } : null,
      company: company ? {
        summaryLines: (company.summaryLines || []).slice(0, 3), summarySource: company.summarySource || '',
        industry: company.industry || '', employees: company.employees || null, website: company.website || '',
        sourceTxt: company.sourceTxt || '', hasFinance: !!company.hasFinance, fetchedAt: company.fetchedAt || now
      } : null,
      metrics: metrics,
      consensus: company && company.consensus ? company.consensus : null,
      researches: company && company.researches ? company.researches.slice(0, 2) : [],
      financials: financials,
      health: (company && company.health) || [],   /* v4.12.75 · 🩺 재무 건강검진 4칸 */
      flow: flow, short: shrt, themes: themes, news: news,
      /* v4.12.62 · 당일 기업·재무 요청이 아직 진행 중인지 — 응답 전 '자료 없음'을 보여주지 않기 위해 */
      companyLoading: !company && !!ctx.companyLoading,
      noScore: true
    };
    model.checks = buildChecks(model);
    return model;
  }

  /* ───────────────────────── 스타일 ───────────────────────── */
  var CSS = [
    '.mlbr-bd[hidden]{display:none!important}',
    '.mlbr{color:var(--tx,#eef2f9);font-family:' + FONT + ';letter-spacing:-.2px}',
    '.mlbr *{box-sizing:border-box}',
    '.mlbr-card{border-radius:16px;border:1px solid rgba(255,255,255,.08);background:var(--card,#111827);padding:13px 14px;margin-bottom:10px}',
    '.mlbr-hd{border-color:rgba(240,185,11,.30);background:linear-gradient(160deg,rgba(240,185,11,.09),rgba(17,24,39,1) 55%)}',
    '.mlbr-title{display:flex;align-items:baseline;gap:6px;margin-bottom:8px;padding-bottom:7px;border-bottom:1px solid rgba(240,185,11,.18)}',
    '.mlbr-title .mlbr-ti{font-size:15px;line-height:1}',
    '.mlbr-title b{font-size:15px;font-weight:900;letter-spacing:-.3px;color:#ffe7b0}',
    '.mlbr-title small{font-size:10.5px;font-weight:700;color:var(--tx-3,#7b8799);margin-left:auto;text-align:right}',
    '.mlbr-grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}',
    '.mlbr-short-zone{display:flex;align-items:center;flex-wrap:wrap;gap:4px 6px;margin-top:8px;padding:8px 10px;border-radius:10px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07);font-size:11.5px;font-weight:650;color:var(--tx-2,#a6b2c5)}',
    '.mlbr-short-zone b{color:var(--tx,#eef2f9);font-weight:850}',
    '.mlbr-zone{font-style:normal;font-size:10px;font-weight:850;padding:2px 6px;border-radius:6px;margin-left:auto}',
    '.mlbr-zone.loss{background:rgba(246,70,93,.16);color:#ffb0b8}',
    '.mlbr-zone.profit{background:rgba(47,124,246,.18);color:#a9c6ff}',
    '.mlbr-short-comment{margin-top:6px;font-size:12px;font-weight:750;color:var(--tx,#eef2f9);line-height:1.4}',
    '.mlbr-chart{margin-top:8px}',
    '.mlbr-chart-t{display:flex;align-items:baseline;justify-content:space-between;gap:8px;font-size:11px;font-weight:800;color:var(--tx-2,#a6b2c5);margin-bottom:2px;line-height:1.35}',
    '.mlbr-chart-t b{color:#ffe7b0;font-weight:850;white-space:nowrap}',
    '.mlbr-chart-t small{font-size:10px;font-weight:700;color:var(--tx-3,#7b8799);white-space:nowrap}',
    '.mlbr-line{display:block;width:100%;height:auto;overflow:visible}',
    '.mlbr-sub-h{display:flex;align-items:baseline;justify-content:space-between;gap:8px;margin-top:10px;font-size:11.5px;font-weight:850;color:var(--tx,#eef2f9)}',
    '.mlbr-sub-h small{font-size:10px;font-weight:650;color:var(--tx-3,#7b8799);text-align:right}',
    '.mlbr-health{display:grid;grid-template-columns:1fr 1fr;gap:6px}',
    '.mlbr-hcell{padding:8px 9px;border-radius:10px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.06)}',
    '.mlbr-hcell em{display:block;font-style:normal;font-size:10px;font-weight:700;color:var(--tx-3,#7b8799)}',
    '.mlbr-hcell b{display:block;font-size:14px;font-weight:850;margin-top:1px}',
    '.mlbr-hcell small{display:block;font-size:9.5px;color:var(--tx-3,#7b8799);font-weight:600;line-height:1.35;margin-top:1px}',
    '.mlbr-hcell.neg b{color:var(--down,#2f7cf6)}',
    '.mlbr-bars{display:flex;align-items:flex-end;gap:3px;height:76px;margin-top:8px;padding:0 1px}',
    '.mlbr-bar{flex:1;min-width:0;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:2px;height:100%}',
    '.mlbr-bar b{font-size:8.5px;font-weight:750;color:var(--tx-2,#a6b2c5);line-height:1}',
    '.mlbr-bar i{display:block;width:100%;max-width:18px;border-radius:3px 3px 0 0;background:var(--down,#2f7cf6);min-height:2px}',
    '.mlbr-bar.hot i{background:var(--up,#f6465d)}',
    '.mlbr-bar.cur i{box-shadow:0 0 0 1.5px rgba(240,185,11,.65) inset}',
    '.mlbr-bar span{font-size:8px;font-weight:650;color:var(--tx-3,#7b8799);line-height:1;white-space:nowrap}',
    '.mlbr-top{display:flex;align-items:center;gap:6px;flex-wrap:wrap}',
    '.mlbr-mk{font-size:10px;font-weight:800;padding:2px 6px;border-radius:6px;background:rgba(255,255,255,.08);color:var(--tx-2,#a6b2c5)}',
    '.mlbr-name{font-size:17px;font-weight:900;letter-spacing:-.4px}',
    '.mlbr-sym{font-size:11px;color:var(--tx-3,#7b8799);font-weight:650}',
    '.mlbr-basis{margin-left:auto;font-size:10px;color:var(--tx-3,#7b8799);font-weight:650}',
    '.mlbr-px{display:flex;align-items:baseline;gap:8px;margin-top:5px;flex-wrap:wrap}',
    '.mlbr-px b{font-size:26px;font-weight:900;letter-spacing:-.8px}',
    '.mlbr-chg{font-size:13.5px;font-weight:850}',
    '.mlbr-up{color:var(--up,#f6465d)} .mlbr-down{color:var(--down,#2f7cf6)} .mlbr-flat{color:var(--flat,#8b95a7)}',
    '.mlbr-why{display:flex;align-items:center;gap:6px;width:100%;margin-top:9px;padding:8px 10px;border-radius:11px;border:1px solid rgba(79,124,255,.28);background:rgba(79,124,255,.12);color:var(--tx,#eef2f9);font:700 12.5px ' + FONT + ';text-align:left;cursor:pointer}',
    '.mlbr-why.mlbr-why-none{background:rgba(255,255,255,.04);border-color:rgba(255,255,255,.08);color:var(--tx-3,#7b8799)}',
    '.mlbr-why .mlbr-why-t{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}',
    '.mlbr-why small{flex:none;font-size:10.5px;color:var(--tx-3,#7b8799);font-weight:650}',
    '.mlbr-h{display:flex;align-items:center;gap:6px;font-size:12.5px;font-weight:850;color:var(--tx,#eef2f9);margin-bottom:8px}',
    '.mlbr-h .mlbr-hi{color:var(--gold,#f0b90b)}',
    '.mlbr-h small{margin-left:auto;font-size:10px;font-weight:650;color:var(--tx-3,#7b8799)}',
    '.mlbr-go{margin-left:auto;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04);color:#b9c9ff;font:750 10.5px ' + FONT + ';padding:4px 8px;border-radius:8px;cursor:pointer}',
    '.mlbr-sum{margin:0;padding:0;list-style:none;font-size:12px;line-height:1.52;color:var(--tx-2,#a6b2c5)}',
    '.mlbr-sum li{position:relative;padding-left:9px;margin-bottom:2px}',
    '.mlbr-sum li::before{content:"";position:absolute;left:0;top:7px;width:3.5px;height:3.5px;border-radius:50%;background:var(--gold,#f0b90b)}',
    '.mlbr-chips{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:9px}',
    '.mlbr-chip{padding:7px 8px;border-radius:10px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.06)}',
    '.mlbr-chip em{display:block;font-style:normal;font-size:10px;font-weight:700;color:var(--tx-3,#7b8799)}',
    '.mlbr-chip b{display:block;font-size:13px;font-weight:850;margin-top:1px;letter-spacing:-.25px}',
    '.mlbr-chip small{display:block;font-size:9.5px;color:var(--tx-3,#7b8799);font-weight:600}',
    '.mlbr-cons{margin-top:8px;padding:8px 10px;border-radius:11px;border:1px solid rgba(240,185,11,.28);background:rgba(240,185,11,.08);font-size:12px;font-weight:750;color:#ffe7b0}',
    '.mlbr-cons small{margin-left:6px;color:var(--tx-2,#a6b2c5);font-weight:650;font-size:11px}',
    '.mlbr-fin{display:grid;grid-template-columns:1fr;gap:6px}',
    '.mlbr-finblk{border-radius:11px;border:1px solid rgba(255,255,255,.07);background:rgba(255,255,255,.03);padding:9px 10px}',
    '.mlbr-finblk.est{border-color:rgba(240,185,11,.36);background:rgba(240,185,11,.07)}',
    '.mlbr-finblk-h{display:flex;align-items:center;gap:6px;font-size:11px;font-weight:800;color:var(--tx-2,#a6b2c5);margin-bottom:4px}',
    '.mlbr-finblk.est .mlbr-finblk-h{color:#ffe7b0}',
    '.mlbr-estpill{display:inline-block;padding:1px 6px;border-radius:6px;background:rgba(240,185,11,.26);color:#ffe7b0;font-size:9.5px;font-weight:850;font-style:normal}',
    '.mlbr-finrow{display:flex;align-items:baseline;justify-content:space-between;gap:8px;padding:2px 0;font-size:12px;color:var(--tx-2,#a6b2c5)}',
    '.mlbr-finrow b{color:var(--tx,#eef2f9);font-weight:800;font-size:12.5px;font-style:normal}',
    '.mlbr-finblk.est .mlbr-finrow b{color:#f3e3bd;font-style:italic}',
    '.mlbr-finrow em{font-style:normal;font-size:11px;font-weight:750;margin-left:5px}',
    '.mlbr-note{margin-top:6px;font-size:10px;line-height:1.5;color:var(--tx-3,#7b8799);word-break:keep-all;overflow-wrap:anywhere}',
    '.mlbr-note b{color:#ffe7b0}',
    '.mlbr-grid2{display:grid;grid-template-columns:1fr 1fr;gap:6px}',
    '.mlbr-stat{padding:8px 9px;border-radius:10px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.06)}',
    '.mlbr-stat em{display:block;font-style:normal;font-size:10px;font-weight:700;color:var(--tx-3,#7b8799)}',
    '.mlbr-stat b{display:block;font-size:13px;font-weight:850;margin-top:1px}',
    '.mlbr-stat small{display:block;font-size:10px;color:var(--tx-3,#7b8799);font-weight:600}',
    '.mlbr-streaks{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}',
    '.mlbr-streak{font-size:10.5px;font-weight:750;padding:2px 7px;border-radius:7px;background:rgba(255,255,255,.06);color:var(--tx-2,#a6b2c5)}',
    '.mlbr-streak.up{background:rgba(246,70,93,.14);color:#ffb0b8} .mlbr-streak.down{background:rgba(47,124,246,.16);color:#a9c6ff}',
    '.mlbr-tags{display:flex;flex-wrap:wrap;gap:5px;margin-bottom:7px}',
    '.mlbr-tag{font-size:11px;font-weight:750;padding:3px 8px;border-radius:8px;background:rgba(255,255,255,.06);color:var(--tx-2,#a6b2c5)}',
    '.mlbr-tag.up{background:rgba(246,70,93,.14);color:#ffb0b8} .mlbr-tag.down{background:rgba(47,124,246,.16);color:#a9c6ff}',
    '.mlbr-news{list-style:none;margin:0;padding:0}',
    '.mlbr-news li{padding:5px 0;border-top:1px solid rgba(255,255,255,.05);font-size:12px;line-height:1.4}',
    '.mlbr-news li:first-child{border-top:0}',
    '.mlbr-news a,.mlbr-news span{color:var(--tx,#eef2f9);text-decoration:none;font-weight:650}',
    '.mlbr-news small{display:block;font-size:10px;color:var(--tx-3,#7b8799);font-weight:600;margin-top:1px}',
    '.mlbr-fact-h{font-size:11px;font-weight:850;margin:8px 0 4px;letter-spacing:.1px}',
    '.mlbr-fact-h.pro{color:#ff9aa5} .mlbr-fact-h.risk{color:#9fc0ff}',
    '.mlbr-fact{list-style:none;margin:0;padding:0}',
    '.mlbr-fact li{display:flex;gap:6px;padding:3px 0;font-size:12px;line-height:1.42;color:var(--tx,#eef2f9);font-weight:600}',
    '.mlbr-fact li i{font-style:normal;flex:none;font-weight:900}',
    '.mlbr-fact li.pro i{color:#ff7b8a} .mlbr-fact li.risk i{color:#ffc04d}',
    '.mlbr-none{font-size:11.5px;color:var(--tx-3,#7b8799);padding:4px 0}',
    '.mlbr-loading{display:flex;align-items:center;gap:7px;color:var(--tx-2,#a6b2c5)}',
    '.mlbr-loading::before{content:"";flex:0 0 auto;width:11px;height:11px;border-radius:50%;border:2px solid rgba(255,255,255,.16);border-top-color:var(--gold,#f0b90b);animation:mlbrSpin .8s linear infinite}',
    '@keyframes mlbrSpin{to{transform:rotate(360deg)}}',
    '.mlbr-acts{display:flex;gap:6px;margin-top:2px}',
    '.mlbr-btn{flex:1;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04);color:var(--tx,#eef2f9);font:750 12px ' + FONT + ';padding:10px 8px;border-radius:11px;cursor:pointer}',
    '.mlbr-btn.gold{background:rgba(240,185,11,.16);border-color:rgba(240,185,11,.42);color:#ffe7b0}',
    '.mlbr-foot{margin-top:8px;font-size:10.5px;line-height:1.5;color:var(--tx-3,#7b8799);text-align:center;word-break:keep-all;overflow-wrap:anywhere}',
    '.mlbr-bd{position:fixed;inset:0;background:rgba(2,5,10,.74);z-index:330;display:flex;align-items:center;justify-content:center;padding:14px;opacity:0;transition:opacity .16s}',
    '.mlbr-bd.on{opacity:1}',
    '.mlbr-modal{width:100%;max-width:420px;max-height:90vh;display:flex;flex-direction:column;background:var(--bg-elev,#0d121b);border:1px solid rgba(255,255,255,.12);border-radius:18px;overflow:hidden}',
    '.mlbr-mh{display:flex;align-items:center;justify-content:space-between;padding:12px 14px;border-bottom:1px solid rgba(255,255,255,.07)}',
    '.mlbr-mh b{font-size:14px;font-weight:850}',
    '.mlbr-mx{width:28px;height:28px;border-radius:50%;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04);color:var(--tx-2,#a6b2c5);font-weight:800;cursor:pointer}',
    '.mlbr-mb{padding:12px;overflow-y:auto}',
    '.mlbr-cv{display:block;width:100%;border-radius:12px;border:1px solid rgba(255,255,255,.10);background:#04070d}',
    '.mlbr-mf{display:flex;gap:6px;padding:10px 12px calc(12px + env(safe-area-inset-bottom,0px));border-top:1px solid rgba(255,255,255,.07)}'
  ].join('\n');
  function injectCss() {
    if (!DOC || DOC.getElementById('mlbrCss')) return;
    var st = DOC.createElement('style'); st.id = 'mlbrCss'; st.textContent = CSS;
    (DOC.head || DOC.documentElement).appendChild(st);
  }
  var toastTimer = 0;
  function toast(msg) {
    if (!DOC) return;
    var el = DOC.getElementById('mlbrToast');
    if (!el) {
      el = DOC.createElement('div'); el.id = 'mlbrToast';
      el.style.cssText = 'position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:400;padding:9px 14px;border-radius:12px;background:#1a2436;border:1px solid rgba(255,255,255,.14);color:#fff;font:700 12.5px ' + FONT + ';opacity:0;transition:opacity .15s;pointer-events:none;max-width:86vw;text-align:center';
      DOC.body.appendChild(el);
    }
    el.textContent = msg; el.style.opacity = '1';
    clearTimeout(toastTimer); toastTimer = setTimeout(function () { el.style.opacity = '0'; }, 2000);
  }

  /* ───────────────────────── 렌더 ───────────────────────── */
  function toneCls(v) { return isNum(v) && v > 0 ? 'mlbr-up' : isNum(v) && v < 0 ? 'mlbr-down' : 'mlbr-flat'; }
  function toneTag(v) { return isNum(v) && v > 0 ? 'up' : isNum(v) && v < 0 ? 'down' : ''; }
  function priceTxt(m) {
    if (!isNum(m.price)) return '–';
    return m.ccy === 'USD' ? fmtUsd(m.price, m.price < 1 ? 4 : 2) : fmtKrw(m.price);
  }
  function renderFinBlock(title, col, picks, market, est) {
    if (!picks) return '';
    var rows = ['매출액', '영업이익', '당기순이익'].map(function (t) {
      var p = picks[t]; if (!p) return '';
      var v = est ? p.est : p.last, prev = est ? p.last : p.prev;
      if (!isNum(v) && !isNum(prev)) return '';
      var ch = (isNum(v) && isNum(prev) && prev !== 0) ? pctChange(v, prev) : NaN;
      var chLbl = est ? ' vs 직전 확정' : (col && col._qoq ? ' QoQ' : '');
      return '<div class="mlbr-finrow"><span>' + esc(t) + '</span><span><b>' + esc(fmtFinAmt(v, market)) + '</b>' +
        (isNum(ch) ? '<em class="' + toneCls(ch) + '">' + (ch > 0 ? '+' : '') + ch.toFixed(1) + '%' + chLbl + '</em>' : '') + '</span></div>';
    }).filter(Boolean).join('');
    if (!rows) return '';
    return '<div class="mlbr-finblk' + (est ? ' est' : '') + '"><div class="mlbr-finblk-h">' +
      (est ? '<span class="mlbr-estpill">(E) 예상</span>' : '') + esc(title) + '</div>' + rows + '</div>';
  }
  function niceCeil(v) {
    if (!isNum(v) || v <= 0) return 1;
    var mag = Math.pow(10, Math.floor(Math.log(v) / Math.LN10));
    var c = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10], t = v / mag;
    for (var i = 0; i < c.length; i++) if (t <= c[i] + 1e-9) return c[i] * mag;
    return 10 * mag;
  }
  function fmtAxisPct(v) {
    if (!isNum(v)) return '';
    var r = Math.round(v);
    if (Math.abs(v - r) < 0.005) return r.toFixed(0) + '%';
    return (Math.abs(v) >= 10 ? v.toFixed(0) : v.toFixed(1)) + '%';
  }
  function shortDateLbl(d) { d = String(d || ''); return d.length === 8 ? (+d.slice(4, 6)) + '.' + d.slice(6, 8) : d; }
  /* SVG 텍스트 라벨 뒤 어두운 칩(rect) 크기 추정 — 한글 1em · 숫자/영문 0.58em · 공백 0.3em */
  function svgTextW(txt, fs) {
    var w = 0, s = String(txt || '');
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i);
      if (c >= 0xAC00 && c <= 0xD7A3) w += fs * 1.0;
      else if (c === 32) w += fs * 0.3;
      else if (c === 46 || c === 37 || c === 44) w += fs * 0.5;
      else w += fs * 0.6;
    }
    return w;
  }
  /* v4.12.75 · 📉 최근 N거래일 공매도 비중 — 넓은 줄그래프(선 + 그라데이션 채움 · Y축 % · 평균 점선 · 최고/최신 % 라벨 · X축 시작·중간·끝) */
  function shortBarsHtml(sh) {
    var rows = (sh.rows || []).slice().reverse();   /* 오래된 날 → 최신 날 왼쪽→오른쪽 */
    var n = rows.length;
    if (!n) return '';
    var vals = rows.map(function (r) { var v = num(r.rlim); return isNum(v) ? v : 0; });
    var maxV = Math.max.apply(null, vals.concat([0]));
    var axisMax = niceCeil(Math.max(1e-6, maxV) * 1.12);
    var avg = isNum(sh.avgN) ? sh.avgN : (vals.reduce(function (s, v) { return s + v; }, 0) / Math.max(1, vals.length));
    var W = 336, H = 152, padL = 32, padR = 10, padT = 26, padB = 22;
    var pw = W - padL - padR, ph = H - padT - padB;
    function X(i) { return n === 1 ? padL + pw / 2 : padL + pw * i / (n - 1); }
    function Y(v) { return padT + (1 - Math.max(0, Math.min(axisMax, v)) / axisMax) * ph; }
    var baseY = padT + ph;
    var pts = vals.map(function (v, i) { return X(i).toFixed(1) + ',' + Y(v).toFixed(1); }).join(' ');
    var areaD = 'M' + X(0).toFixed(1) + ',' + baseY.toFixed(1) + ' L' + vals.map(function (v, i) { return X(i).toFixed(1) + ',' + Y(v).toFixed(1); }).join(' L') + ' L' + X(n - 1).toFixed(1) + ',' + baseY.toFixed(1) + ' Z';
    var grid = [0, axisMax / 2, axisMax].map(function (t) {
      var yy = Y(t).toFixed(1);
      return '<line x1="' + padL + '" y1="' + yy + '" x2="' + (W - padR) + '" y2="' + yy + '" stroke="rgba(255,255,255,' + (t === 0 ? '.20' : '.10') + ')" stroke-width="1"' + (t === 0 ? '' : ' stroke-dasharray="2 3"') + '/>' +
        '<text x="' + (padL - 5) + '" y="' + (Y(t) + 3).toFixed(1) + '" text-anchor="end" font-size="8.5" font-weight="700" fill="#7b8799">' + esc(fmtAxisPct(t)) + '</text>';
    }).join('');
    var yAvg = Y(avg);
    var hiI = 0; vals.forEach(function (v, i) { if (v > vals[hiI]) hiI = i; });
    var lastI = n - 1, hiV = vals[hiI], lastV = vals[lastI];
    var dots = vals.map(function (v, i) {
      var isLast = i === lastI, isHi = i === hiI;
      var r = isLast ? 3.8 : isHi ? 3.2 : 1.8;
      var fill = v >= 30 ? '#f6465d' : isLast ? '#ffe7b0' : '#5b9dff';
      return '<circle cx="' + X(i).toFixed(1) + '" cy="' + Y(v).toFixed(1) + '" r="' + r + '" fill="' + fill + '"' + (isLast ? ' stroke="#0d1424" stroke-width="1.4"' : '') + '/>';
    }).join('');
    var labelFs = 10.5;
    function anchorFor(x) { return (x < padL + 34) ? 'start' : (x > W - padR - 34) ? 'end' : 'middle'; }
    /* 최고점 · 최신점 % 라벨 (같은 날이면 하나로) */
    var hiY = Y(hiV), hiAbove = hiY - 11 >= padT - 14;
    var hiTY = hiAbove ? hiY - 11 : hiY + 17;
    var hiLabel, lastLabel = '';
    if (hiI === lastI) {
      hiLabel = '<text x="' + X(hiI).toFixed(1) + '" y="' + hiTY.toFixed(1) + '" text-anchor="' + anchorFor(X(hiI)) + '" font-size="' + labelFs + '" font-weight="850" fill="#ffe7b0" stroke="#0d1424" stroke-width="2.4" paint-order="stroke" stroke-linejoin="round">' + esc('최고·최신 ' + fmtShortPct(lastV)) + '</text>';
    } else {
      hiLabel = '<text x="' + X(hiI).toFixed(1) + '" y="' + hiTY.toFixed(1) + '" text-anchor="' + anchorFor(X(hiI)) + '" font-size="' + labelFs + '" font-weight="800" fill="' + (hiV >= 30 ? '#ffb0b8' : '#ffe7b0') + '" stroke="#0d1424" stroke-width="2.4" paint-order="stroke" stroke-linejoin="round">' + esc('최고 ' + fmtShortPct(hiV)) + '</text>';
      var lY = Y(lastV);
      var lTY = lY + 18 <= baseY - 2 ? lY + 18 : lY - 12;
      lastLabel = '<text x="' + X(lastI).toFixed(1) + '" y="' + lTY.toFixed(1) + '" text-anchor="end" font-size="' + labelFs + '" font-weight="850" fill="#ffe7b0" stroke="#0d1424" stroke-width="2.4" paint-order="stroke" stroke-linejoin="round">' + esc(fmtShortPct(lastV)) + '</text>';
    }
    /* 평균 점선 + 라벨 */
    var avgTxt = n + '일 평균 ' + fmtShortPct(avg);
    var avgLeft = !(hiI <= 3 && Math.abs(Y(hiV) - yAvg) < 26);
    var avgX = avgLeft ? padL + 4 : W - padR - 2;
    var avgAnchor = avgLeft ? 'start' : 'end';
    var avgY = yAvg - 7 >= padT - 12 ? yAvg - 7 : yAvg + 15;
    var avgW = svgTextW(avgTxt, 9.5) + 8;
    var avgRX = avgLeft ? avgX - 4 : avgX - avgW + 4;
    var avgLine = '<line x1="' + padL + '" y1="' + yAvg.toFixed(1) + '" x2="' + (W - padR) + '" y2="' + yAvg.toFixed(1) + '" stroke="#e8c87a" stroke-width="1.3" stroke-dasharray="5 4" opacity=".9"/>' +
      '<rect x="' + avgRX.toFixed(1) + '" y="' + (avgY - 8.5).toFixed(1) + '" width="' + avgW.toFixed(1) + '" height="12.5" rx="3.5" fill="rgba(13,20,36,.88)"/>' +
      '<text x="' + avgX.toFixed(1) + '" y="' + avgY.toFixed(1) + '" text-anchor="' + avgAnchor + '" font-size="9.5" font-weight="800" fill="#e8c87a">' + esc(avgTxt) + '</text>';
    /* X축: 시작 · 중간 · 끝 */
    var midI = Math.floor((n - 1) / 2);
    var xl = '<text x="' + padL + '" y="' + (H - 6) + '" text-anchor="start" font-size="8.5" font-weight="700" fill="#7b8799">' + esc(shortDateLbl(rows[0].d)) + '</text>' +
      (n > 2 ? '<text x="' + (W / 2).toFixed(1) + '" y="' + (H - 6) + '" text-anchor="middle" font-size="8.5" font-weight="700" fill="#7b8799">' + esc(shortDateLbl(rows[midI].d)) + '</text>' : '') +
      '<text x="' + (W - padR) + '" y="' + (H - 6) + '" text-anchor="end" font-size="8.5" font-weight="700" fill="#7b8799">' + esc(shortDateLbl(rows[lastI].d)) + '</text>';
    var svg = '<svg class="mlbr-line" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="최근 ' + n + '거래일 공매도 비중 선그래프 (단위: %)">' +
      '<defs><linearGradient id="mlbrShGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5b9dff" stop-opacity=".36"/><stop offset="1" stop-color="#5b9dff" stop-opacity="0"/></linearGradient></defs>' +
      grid + '<path d="' + areaD + '" fill="url(#mlbrShGrad)"/>' +
      '<polyline points="' + pts + '" fill="none" stroke="#5b9dff" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>' +
      dots + avgLine + hiLabel + lastLabel + xl + '</svg>';   /* v4.12.75 · 평균 라벨은 선·점 위에 그려 줄이 글자를 지나지 않게 */
    return '<div class="mlbr-chart" data-mlbr-shortline="' + n + '">' +
      '<div class="mlbr-chart-t"><span>최근 ' + n + '거래일 공매도 비중 <b>(단위: %)</b></span><small>' + esc(shortDateLbl(rows[lastI].d)) + ' 기준</small></div>' + svg + '</div>';
  }
  /* v4.12.75 · 누적 공매도 거래 4칸 — 거래 기반(qty·samt 합 · 가중 비중 · 가중 평단). 잔고(T+2) 아님 */
  function shortCumHtml(sh) {
    var c = sh && sh.cum;
    if (!c || !isNum(c.qty)) return '';
    var n = c.days || (sh.rows ? sh.rows.length : 0) || 30;
    var zone = sh.cumZone;
    var avgSub = zone ? ('현재가 대비 ' + (zone.gap > 0 ? '+' : '') + zone.gap.toFixed(2) + '% · ' + zone.label) : '대금 ÷ 수량';
    return '<div class="mlbr-sub-h"><span>📊 최근 ' + n + '거래일 누적 공매도 거래</span><small>가중 비중 = 누적 수량 ÷ 누적 거래량</small></div>' +
      '<div class="mlbr-grid2">' +
      '<div class="mlbr-stat" data-mlbr-cum="qty"><em>누적 공매도 거래량</em><b>' + esc(fmtQtyShort(c.qty)) + '</b><small>최근 ' + n + '거래일 합</small></div>' +
      '<div class="mlbr-stat" data-mlbr-cum="se"><em>누적 공매도 거래대금</em><b>' + esc(fmtEokShort(c.se)) + '</b><small>최근 ' + n + '거래일 합</small></div>' +
      '<div class="mlbr-stat" data-mlbr-cum="rlim"><em>누적 비중</em><b class="' + (c.rlim >= 10 ? 'mlbr-up' : '') + '">' + esc(fmtShortPct(c.rlim)) + '</b><small>누적 수량 ÷ 누적 거래량</small></div>' +
      '<div class="mlbr-stat" data-mlbr-cum="avg"><em>누적 가중 평단</em><b>' + esc(isNum(c.avg) ? fmtKrw(Math.round(c.avg)) : '–') + '</b><small>' + esc(avgSub) + '</small></div>' +
      '</div>';
  }
  function healthHtml(m) {
    var hs = m && m.health;
    if (!hs || !hs.length) return '';
    return '<section class="mlbr-card" data-mlbr-sec="health">' +
      '<div class="mlbr-h"><span class="mlbr-hi">🩺</span> 재무 건강검진 <small>최근 확정 실적 · 참고 지표</small></div>' +
      '<div class="mlbr-health">' + hs.map(function (h) {
        return '<div class="mlbr-hcell' + (isNum(h.value) && h.value < 0 ? ' neg' : '') + '" data-mlbr-health="' + esc(h.key) + '"><em>' + esc(h.label) + '</em><b>' + esc(h.txt) + '</b><small>' + esc(h.sub || '') + '</small></div>';
      }).join('') + '</div>' +
      '<p class="mlbr-note">영업이익률 = 영업이익 ÷ 매출액 · ROE = 자기자본이익률 · 부채비율 = 부채 ÷ 자기자본 · 유보율 = 이익유보금 ÷ 자본금' + (m.market === 'us' ? ' · 미장은 원천에 있는 지표로 대체' : '') + '</p></section>';
  }
  /* v4.12.64 · 가격 헤더 블록 — mount 와 syncQuote 가 같은 함수로 그린다(헤더·AI 카드 가격 100% 일치) */
  function pxHtml(m) {
    return '<div class="mlbr-px"><b>' + esc(priceTxt(m)) + '</b>' +
      (isNum(m.pc) ? '<span class="mlbr-chg ' + toneCls(m.pc) + '">' + (m.pc > 0 ? '▲ ' : m.pc < 0 ? '▼ ' : '') + fmtPct(m.pc) + '</span>' : '<span class="mlbr-chg mlbr-flat">등락 –</span>') +
      (m.quoteSrc ? '<span class="mlbr-sym">' + esc(m.quoteSrc) + '</span>' : '') + '</div>';
  }
  function renderHtml(m) {
    if (!m) return '';
    var html = '<div class="mlbr">';

    /* ① 🤖 종목 AI 분석 헤더 */
    html += '<section class="mlbr-card mlbr-hd">';
    html += '<div class="mlbr-title"><span class="mlbr-ti" aria-hidden="true">🤖</span><b>종목 AI 분석</b><small>100점 채점표 · 기술적 요약 · 참고 지표</small></div>';
    html += '<div class="mlbr-top"><span class="mlbr-mk">' + (m.market === 'us' ? '미장' : m.market === 'coin' ? '코인' : '국장') + '</span>' +
      '<span class="mlbr-name">' + esc(m.name) + '</span><span class="mlbr-sym">' + esc(m.symbol) + '</span>' +
      '<span class="mlbr-basis">' + esc(m.basisTxt) + '</span></div>';
    html += pxHtml(m);
    html += '</section>';

    /* ② 뭐 하는 회사 · 밸류 */
    html += '<section class="mlbr-card" data-mlbr-sec="company">';
    html += '<div class="mlbr-h"><span class="mlbr-hi">🏢</span> 뭐 하는 회사 · 밸류' +
      (m.company ? '<button type="button" class="mlbr-go" data-mlbr-fin="company">기업·재무 자세히 ›</button>' : '') + '</div>';
    if (m.company && m.company.summaryLines && m.company.summaryLines.length) {
      html += '<ul class="mlbr-sum">' + m.company.summaryLines.map(function (s) { return '<li>' + esc(s) + '</li>'; }).join('') + '</ul>';
    } else if (m.company) {
      html += '<div class="mlbr-none">회사 소개 글은 아직 없어요.</div>';
    } else if (m.companyLoading) {
      html += '<div class="mlbr-none mlbr-loading">기업 개요·재무 불러오는 중…</div>';
    } else {
      html += '<div class="mlbr-none">기업 개요·재무 자료가 없는 종목이에요 (코인·ETF·신규상장 등).</div>';
    }
    var chips = [];
    if (m.metrics.marketCap) chips.push(['시가총액', m.metrics.marketCap, '']);
    if (isNum(m.metrics.per)) chips.push(['PER', m.metrics.per.toFixed(2) + '배', m.metrics.perSub || '']);
    if (isNum(m.metrics.pbr)) chips.push(['PBR', m.metrics.pbr.toFixed(2) + '배', '']);
    if (isNum(m.metrics.divy)) chips.push(['배당수익률', m.metrics.divy.toFixed(2) + '%', m.metrics.divySub || '']);
    if (isNum(m.metrics.eps)) chips.push(['EPS', m.ccy === 'USD' ? '$' + m.metrics.eps.toFixed(2) : fmtKrw(m.metrics.eps), m.metrics.epsSub || '']);
    if (chips.length) {
      html += '<div class="mlbr-chips">' + chips.slice(0, 6).map(function (c) {
        return '<div class="mlbr-chip"><em>' + esc(c[0]) + '</em><b>' + esc(c[1]) + '</b>' + (c[2] ? '<small>' + esc(c[2]) + '</small>' : '') + '</div>';
      }).join('') + '</div>';
    }
    if (m.consensus && (isNum(m.consensus.targetMean) || isNum(m.consensus.recommMean))) {
      var c = m.consensus;
      var up = isNum(c.targetMean) && isNum(m.price) ? pctChange(c.targetMean, m.price) : NaN;
      var tv = isNum(c.targetMean) ? (c.currency === 'USD' ? fmtUsd(c.targetMean) : fmtKrw(c.targetMean)) : '–';
      html += '<div class="mlbr-cons">🎯 증권사 목표주가 ' + esc(tv) +
        (isNum(up) ? '<small data-mlbr-up>현재가 대비 ' + fmtPct(up) + '</small>' : '') +
        (isNum(c.recommMean) ? '<small>· 투자의견 ' + c.recommMean.toFixed(2) + '/5</small>' : '') +
        (c.date ? '<small>· ' + esc(c.date) + '</small>' : '') + '</div>';
    }
    html += '</section>';

    /* ③ 실적 요약 */
    html += '<section class="mlbr-card" data-mlbr-sec="fin">';
    html += '<div class="mlbr-h"><span class="mlbr-hi">📊</span> 실적 요약 (연간 · 분기 + 예상)' +
      (m.financials.hasAny ? '<button type="button" class="mlbr-go" data-mlbr-fin="financials">재무 탭 자세히 ›</button>' : '') + '</div>';
    if (m.financials.hasAny) {
      var f = m.financials;
      html += '<div class="mlbr-fin">';
      if (f.quarter) {
        var qcol = f.quarter.lastCol ? Object.assign({}, f.quarter.lastCol, { _qoq: true }) : null;
        html += renderFinBlock('최근 분기 실적' + (f.quarter.lastCol ? ' · ' + f.quarter.lastCol.title : ''), qcol, f.quarter.picks, f.market, false);
      }
      if (f.annual) {
        html += renderFinBlock('최근 연간 실적' + (f.annual.lastCol ? ' · ' + f.annual.lastCol.title : ''), f.annual.lastCol, f.annual.picks, f.market, false);
      }
      if (f.estimate && f.estimate.estCol) {
        html += renderFinBlock('컨센서스 (' + (f.estKind || '분기') + ' E) ' + f.estimate.estCol.title, null, f.estimate.picks, f.market, true);
      }
      html += '</div>';
      html += '<p class="mlbr-note">실적 = 확정 공시 · <b>(E) 예상</b> = 증권사 컨센서스(FnGuide 등), 변동 가능 · 단위 ' + esc(f.market === 'us' ? 'USD' : '억원') + '</p>';
    } else if (m.companyLoading) {
      html += '<div class="mlbr-none mlbr-loading">실적 요약 불러오는 중…</div>';
    } else {
      html += '<div class="mlbr-none">재무제표 데이터가 없어요 (ETF·신규상장·코인 등은 기업 실적이 없어요).</div>';
    }
    html += '</section>';

    /* ③-2 🩺 재무 건강검진 4칸 (v4.12.75 — 영업이익률·ROE·부채비율·유보율) */
    html += healthHtml(m);

    /* ④ 수급 */
    html += '<section class="mlbr-card" data-mlbr-sec="flow">';
    html += '<div class="mlbr-h"><span class="mlbr-hi">🧲</span> 수급' + (m.flow && m.flow.date ? '<small>' + esc(m.flow.date.slice(4, 6) + '.' + m.flow.date.slice(6, 8)) + ' 기준</small>' : '') + '</div>';
    if (m.flow) {
      html += '<div class="mlbr-grid3">' +
        '<div class="mlbr-stat"><em>외국인</em><b class="' + toneCls(m.flow.f) + '">' + esc(fmtEok(m.flow.f)) + '</b><small>' + (isNum(m.flow.r) ? '보유 ' + m.flow.r.toFixed(2) + '%' : '순매수 기준') + '</small></div>' +
        '<div class="mlbr-stat"><em>기관</em><b class="' + toneCls(m.flow.o) + '">' + esc(fmtEok(m.flow.o)) + '</b><small>순매수 기준</small></div>' +
        '<div class="mlbr-stat"><em>개인</em><b class="' + toneCls(m.flow.p) + '">' + esc(fmtEok(m.flow.p)) + '</b><small>순매수 기준</small></div>' +
        '</div>';
      var streaks = [];
      if (m.flow.fs && m.flow.fs.n >= 2) streaks.push('<span class="mlbr-streak ' + (m.flow.fs.dir === 'buy' ? 'up' : 'down') + '">외국인 ' + m.flow.fs.n + '일 연속 ' + (m.flow.fs.dir === 'buy' ? '순매수' : '순매도') + '</span>');
      if (m.flow.os && m.flow.os.n >= 2) streaks.push('<span class="mlbr-streak ' + (m.flow.os.dir === 'buy' ? 'up' : 'down') + '">기관 ' + m.flow.os.n + '일 연속 ' + (m.flow.os.dir === 'buy' ? '순매수' : '순매도') + '</span>');
      if (m.flow.ps && m.flow.ps.n >= 2) streaks.push('<span class="mlbr-streak ' + (m.flow.ps.dir === 'buy' ? 'up' : 'down') + '">개인 ' + m.flow.ps.n + '일 연속 ' + (m.flow.ps.dir === 'buy' ? '순매수' : '순매도') + '</span>');
      if (streaks.length) html += '<div class="mlbr-streaks">' + streaks.join('') + '</div>';
      if (!m.short && m.market === 'kr') html += '<p class="mlbr-note">📉 공매도 자료를 아직 못 불러왔어요.</p>';
    } else {
      html += '<div class="mlbr-none">' + (m.market === 'kr' ? '수급 데이터를 아직 못 불러왔어요.' : '수급·공매도 자료는 국장(KRX) 종목에서 제공돼요.') + '</div>';
    }
    html += '</section>';

    /* ⑤ 📉 공매도 현황 (국장 · 최근 10거래일) — 카드와 공유 이미지에 함께 들어간다 */
    if (m.short) {
      var sh = m.short;
      var sdt = sh.d && sh.d.length === 8 ? (+sh.d.slice(4, 6)) + '.' + sh.d.slice(6, 8) : '';
      html += '<section class="mlbr-card" data-mlbr-sec="short">';
      html += '<div class="mlbr-h"><span class="mlbr-hi">📉</span> 공매도 현황 <small>한국거래소(KRX) · 공매도 거래 기준</small></div>';
      html += '<div class="mlbr-grid3">' +
        '<div class="mlbr-stat"><em>당일 공매도 비중</em><b class="' + (isNum(sh.rlim) && sh.rlim >= 10 ? 'mlbr-up' : '') + '">' + esc(fmtShortPct(sh.rlim)) + '</b><small>거래량 대비</small></div>' +
        '<div class="mlbr-stat"><em>공매도 거래량</em><b>' + esc(fmtQtyShort(sh.qty)) + '</b><small>전체 ' + esc(fmtQtyShort(sh.vol)) + '</small></div>' +
        '<div class="mlbr-stat"><em>공매도 거래대금</em><b>' + esc(fmtEokShort(sh.se)) + '</b><small>' + (sdt ? esc(sdt) + ' 기준' : '거래 기준') + '</small></div>' +
        '</div>';
      if (sh.zone) {
        html += '<div class="mlbr-short-zone"><span>공매도 평단 <b>' + esc(fmtKrw(sh.avg)) + '</b></span>' +
          '<span>현재가 대비 <b class="' + (sh.zone.loss ? 'mlbr-up' : 'mlbr-down') + '">' + (sh.zone.gap > 0 ? '+' : '') + sh.zone.gap.toFixed(2) + '%</b></span>' +
          '<em class="mlbr-zone ' + (sh.zone.loss ? 'loss' : 'profit') + '">' + esc(sh.zone.label) + '</em></div>';
      }
      if (sh.comment) html += '<div class="mlbr-short-comment">' + esc(sh.comment) + '</div>';
      html += shortCumHtml(sh);
      html += shortBarsHtml(sh);
      html += '<p class="mlbr-note" data-mlbr-cum-note="1">최근 ' + (sh.days || (sh.rows ? sh.rows.length : 0) || 0) + '거래일 누적 거래 기준 · 공매도 잔고(T+2)는 KRX 개방 후 추가</p>';
      html += '<p class="mlbr-note">한국거래소(KRX) · 공매도 거래 기준 · 비중 = 공매도 체결수량 ÷ 거래량' +
        (sh.pending ? ' · 오늘 공매도는 장 마감 후 발표돼요' : '') + ' · 장중 수치는 잠정치예요</p>';
      html += '</section>';
    }

    /* ⑥ 테마 · 뉴스 */
    if ((m.themes && m.themes.length) || (m.news && m.news.length)) {
      var thHd = (m.themes && m.themes.length) ? (m.news && m.news.length ? '소속 테마 · 최근 뉴스' : '소속 테마') : '최근 뉴스';
      html += '<section class="mlbr-card" data-mlbr-sec="theme">';
      html += '<div class="mlbr-h"><span class="mlbr-hi">🔥</span> ' + thHd + '</div>';
      if (m.themes && m.themes.length) {
        html += '<div class="mlbr-tags">' + m.themes.map(function (t) {
          return '<span class="mlbr-tag ' + toneTag(t.pct) + '">' + esc(t.name) + ' ' + fmtPct(t.pct) + '</span>';
        }).join('') + '</div>';
      }
      if (m.news && m.news.length) {
        html += '<ul class="mlbr-news">' + m.news.map(function (n) {
          var inner = esc(n.title);
          var t = n.link ? '<a href="' + esc(n.link) + '" target="_blank" rel="noopener noreferrer">' + inner + '</a>' : '<span>' + inner + '</span>';
          return '<li>' + t + '<small>' + esc(n.src || '뉴스') + (n.ts ? ' · ' + esc(relTime(n.ts, m.now)) : '') + '</small></li>';
        }).join('') + '</ul>';
      }
      html += '</section>';
    }

    /* ⑦ 팩트 체크포인트 */
    html += '<section class="mlbr-card" data-mlbr-sec="checks">';
    html += '<div class="mlbr-h"><span class="mlbr-hi">✅</span> 팩트 체크포인트 <small>기계적 사실 · 추천 아님</small></div>';
    var pros = (m.checks && m.checks.pros) || [], risks = (m.checks && m.checks.risks) || [];
    if (pros.length) {
      html += '<div class="mlbr-fact-h pro">긍정 근거 ' + pros.length + '</div><ul class="mlbr-fact">' +
        pros.map(function (x) { return '<li class="pro"><i>✔</i><span>' + esc(x.text) + '</span></li>'; }).join('') + '</ul>';
    }
    if (risks.length) {
      html += '<div class="mlbr-fact-h risk">주의할 점 ' + risks.length + '</div><ul class="mlbr-fact">' +
        risks.map(function (x) { return '<li class="risk"><i>⚠</i><span>' + esc(x.text) + '</span></li>'; }).join('') + '</ul>';
    }
    if (!pros.length && !risks.length) html += '<div class="mlbr-none">확인된 수치에서 뚜렷한 신호를 찾지 못했어요.</div>';
    html += '<p class="mlbr-note">위 숫자에서 기계적으로 뽑은 사실·지표만 정리했어요 · 매수·매도 추천이 아니에요 · 투자 판단의 책임은 본인에게 있어요.</p>';
    html += '</section>';

    /* 버튼 */
    html += '<div class="mlbr-acts"><button type="button" class="mlbr-btn" data-mlbr-copy="1">📋 요약 복사</button><button type="button" class="mlbr-btn gold" data-mlbr-share="1">🖼️ 이미지 공유</button></div>';
    html += '<p class="mlbr-foot">출처: 네이버 금융 · 한국거래소(KRX) · MarketLive 수집 뉴스/테마 · 기준 ' + esc(m.basisTxt) + '<br>시세 지연 가능 · 투자 권유 아님</p>';
    html += '</div>';
    return html;
  }

  /* ───────────────────────── 요약 텍스트 ───────────────────────── */
  function summaryText(m) {
    if (!m) return '';
    var L = [];
    L.push('🤖 ' + m.name + ' (' + m.symbol + ') 종목 AI 분석 · ' + m.basisTxt);
    L.push('현재가 ' + priceTxt(m) + (isNum(m.pc) ? ' (' + fmtPct(m.pc) + ')' : ''));
    if (m.company && m.company.summaryLines && m.company.summaryLines.length) L.push('🏢 ' + m.company.summaryLines.join(' '));
    if (isNum(m.metrics.per) || isNum(m.metrics.pbr) || m.consensus && isNum(m.consensus.targetMean)) {
      var vs = [];
      if (isNum(m.metrics.per)) vs.push('PER ' + m.metrics.per.toFixed(2) + '배');
      if (isNum(m.metrics.pbr)) vs.push('PBR ' + m.metrics.pbr.toFixed(2) + '배');
      if (isNum(m.metrics.divy)) vs.push('배당 ' + m.metrics.divy.toFixed(2) + '%');
      if (m.consensus && isNum(m.consensus.targetMean)) vs.push('목표주가 ' + (m.consensus.currency === 'USD' ? fmtUsd(m.consensus.targetMean) : fmtKrw(m.consensus.targetMean)) + (isNum(m.consensus.recommMean) ? ' (의견 ' + m.consensus.recommMean.toFixed(2) + '/5)' : ''));
      L.push('📈 ' + vs.join(' · '));
    }
    if (m.financials.hasAny) {
      var f = m.financials, bits = [];
      if (f.quarter && f.quarter.picks['매출액']) bits.push('최근 분기 매출 ' + fmtFinAmt(f.quarter.picks['매출액'].last, f.market) + ' / 영업이익 ' + fmtFinAmt(f.quarter.picks['영업이익'] ? f.quarter.picks['영업이익'].last : NaN, f.market));
      if (f.estimate && f.estimate.estCol) bits.push(f.estimate.estCol.title + '(' + (f.estKind || '분기') + ' E) 예상 영업이익 ' + fmtFinAmt(f.estimate.picks['영업이익'] ? f.estimate.picks['영업이익'].est : NaN, f.market));
      L.push('📊 ' + bits.join(' · '));
    }
    if (m.health && m.health.length) L.push('🩺 재무 건강검진 ' + m.health.map(function (h) { return h.label + ' ' + h.txt; }).join(' · '));
    if (m.flow) L.push('🧲 외국인 ' + fmtEok(m.flow.f) + ' · 기관 ' + fmtEok(m.flow.o) + ' · 개인 ' + fmtEok(m.flow.p));
    if (m.short) {
      var sh = m.short;
      var sbits = ['비중 ' + fmtShortPct(sh.rlim), '거래량 ' + fmtQtyShort(sh.qty), '거래대금 ' + fmtEokShort(sh.se)];
      if (isNum(sh.avg)) sbits.push('평단 ' + fmtKrw(sh.avg) + (sh.zone ? ' (현재가 대비 ' + (sh.zone.gap > 0 ? '+' : '') + sh.zone.gap.toFixed(2) + '% · ' + sh.zone.label + ')' : ''));
      L.push('📉 공매도 현황(한국거래소 KRX) ' + sbits.join(' · '));
      if (sh.comment) L.push('   ' + sh.comment);
      if (sh.cum && isNum(sh.cum.qty)) L.push('📊 최근 ' + (sh.days || sh.rows.length) + '거래일 누적 공매도 거래(거래 기준 · 잔고 아님) 거래량 ' + fmtQtyShort(sh.cum.qty) + ' · 거래대금 ' + fmtEokShort(sh.cum.se) + ' · 누적 비중 ' + fmtShortPct(sh.cum.rlim) + ' · 누적 가중 평단 ' + (isNum(sh.cum.avg) ? fmtKrw(Math.round(sh.cum.avg)) : '–'));
    }
    if (m.checks.pros.length) L.push('✔ ' + m.checks.pros.map(function (x) { return x.text; }).join(' / '));
    if (m.checks.risks.length) L.push('⚠ ' + m.checks.risks.map(function (x) { return x.text; }).join(' / '));
    L.push('marketlive.kr · 투자 권유 아님 · 참고 지표');
    return L.join('\n');
  }
  function copySummary(m) {
    var txt = summaryText(m);
    return new Promise(function (resolve) {
      try {
        if (typeof navigator !== 'undefined' && navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(function () { resolve(true); }, function () { resolve(false); });
        } else resolve(false);
      } catch (_) { resolve(false); }
    });
  }

  /* ───────────────────────── 공유 카드 1080×1350 ───────────────────────── */
  function roundRect(g, x, y, w, h, r) {
    var rr = Math.min(r, w / 2, h / 2);
    g.beginPath();
    g.moveTo(x + rr, y); g.arcTo(x + w, y, x + w, y + h, rr); g.arcTo(x + w, y + h, x, y + h, rr);
    g.arcTo(x, y + h, x, y, rr); g.arcTo(x, y, x + w, y, rr); g.closePath();
  }
  function fitFont(g, text, weight, size, maxW) {
    var s = size; g.font = weight + ' ' + s + 'px ' + FONT;
    while (g.measureText(text).width > maxW && s > 9) { s -= 1; g.font = weight + ' ' + s + 'px ' + FONT; }
    return s;
  }
  function wrapLines(g, text, maxW, maxLines) {
    var words = String(text || '').split(/\s+/).filter(Boolean), lines = [], cur = '';
    for (var i = 0; i < words.length; i++) {
      var t = cur ? cur + ' ' + words[i] : words[i];
      if (g.measureText(t).width > maxW && cur) { lines.push(cur); cur = words[i]; if (lines.length >= maxLines) break; }
      else cur = t;
    }
    if (cur && lines.length < maxLines) lines.push(cur);
    if (lines.length === maxLines && words.length && g.measureText(lines[maxLines - 1] + ' …').width > maxW) lines[maxLines - 1] += ' …';
    return lines;
  }
  function drawBrandMark(g, cx, cy, r) {
    g.save();
    g.strokeStyle = '#e8b43e'; g.lineWidth = Math.max(2, r * 0.16);
    g.beginPath(); g.arc(cx, cy, r * 0.7, 0, Math.PI * 2); g.stroke();
    g.fillStyle = '#ffe7b0'; g.beginPath(); g.arc(cx, cy, r * 0.24, 0, Math.PI * 2); g.fill();
    g.restore();
  }
  function mdDot(s) { s = String(s || ''); return s.length === 8 ? (+s.slice(4, 6)) + '.' + s.slice(6, 8) : ''; }
  function fmtSharePx(m, v) { if (!isNum(v)) return '–'; return m.market === 'us' ? fmtUsd(v) : fmtKrw(v); }
  /* v4.12.74 · 하단 기준 줄 — 휴장·마감일엔 지연 문구 대신 실제 종가 기준일(예: 2026.12.24 종가 기준 · 투자 권유 아님) */
  function dueTextOf(m, tech) {
    var ld = (tech && tech.score && tech.score.lastDate) ? String(tech.score.lastDate) : '';
    if (ld) {
      var today = kstToday(isNum(m.now) ? m.now : Date.now());
      if (ld.replace(/\./g, '') !== today) return ld + ' 종가 기준 · 투자 권유 아님';
      return m.basisTxt + ' 기준 · 투자 권유 아님';
    }
    return m.basisTxt + ' 기준 · 투자 권유 아님';
  }
  /* v4.12.74 · 3줄 핵심 코멘트 — 있는 숫자만으로 추세·수급·실적/밸류를 한 줄씩 (지어내지 않음) */
  function buildShareComment(m, tech) {
    var out = [];
    if (tech && tech.ok) {
      var vd = SHARE_VD[tech.verdictIdx] || SHARE_VD[2];
      var bits = [vd.ko + ' 신호', '매수 ' + tech.buys + ' · 매도 ' + tech.sells + ' · 중립 ' + tech.neut + '/' + ((tech.sigs || []).length)];
      if (tech.ma && isNum(tech.ma[20]) && isNum(tech.px)) bits.push(tech.px >= tech.ma[20] ? '현재가 MA20 위' : '현재가 MA20 아래');
      if (isNum(tech.rsi)) bits.push('RSI ' + tech.rsi.toFixed(1));
      out.push({ k: '추세', text: bits.join(' · ') });
    }
    if (m.flow) {
      var fb = [];
      if (isNum(m.flow.f)) fb.push('외국인 ' + fmtEok(m.flow.f));
      if (isNum(m.flow.o)) fb.push('기관 ' + fmtEok(m.flow.o));
      if (isNum(m.flow.p)) fb.push('개인 ' + fmtEok(m.flow.p));
      if (fb.length) {
        var st = '';
        if (m.flow.fs && m.flow.fs.n >= 2) st = ' · 외국인 ' + m.flow.fs.n + '일 연속 ' + (m.flow.fs.dir === 'buy' ? '순매수' : '순매도');
        else if (m.flow.os && m.flow.os.n >= 2) st = ' · 기관 ' + m.flow.os.n + '일 연속 ' + (m.flow.os.dir === 'buy' ? '순매수' : '순매도');
        out.push({ k: '수급', text: fb.join(' · ') + (mdDot(m.flow.date) ? ' (' + mdDot(m.flow.date) + ')' : '') + st });
      }
    }
    var vb = [];
    if (m.financials && m.financials.quarterYoY && m.financials.quarterYoY.picks) {
      var opy = m.financials.quarterYoY.picks['영업이익'];
      var rvy = m.financials.quarterYoY.picks['매출액'];
      if (opy && isNum(opy.cur) && isNum(opy.prev) && opy.prev !== 0) vb.push('영업이익 YoY ' + fmtPct(pctChange(opy.cur, opy.prev)));
      else if (rvy && isNum(rvy.cur) && isNum(rvy.prev) && rvy.prev !== 0) vb.push('매출 YoY ' + fmtPct(pctChange(rvy.cur, rvy.prev)));
    }
    if (isNum(m.metrics.per)) vb.push('PER ' + m.metrics.per.toFixed(2) + '배');
    if (isNum(m.metrics.pbr)) vb.push('PBR ' + m.metrics.pbr.toFixed(2) + '배');
    if (m.consensus && isNum(m.consensus.targetMean)) {
      var up = isNum(m.price) ? pctChange(m.consensus.targetMean, m.price) : NaN;
      vb.push('목표주가 ' + (m.consensus.currency === 'USD' ? fmtUsd(m.consensus.targetMean) : fmtKrw(m.consensus.targetMean)) + (isNum(up) ? ' (' + fmtPct(up) + ')' : ''));
    }
    if (vb.length) out.push({ k: '실적·밸류', text: vb.join(' · ') });
    /* 수급이 없는 미장도 3줄이 차도록 — 위치·변동성 (실측값만) */
    if (tech && tech.ok) {
      var pb = [];
      if (isNum(tech.pos52)) pb.push('52주 범위 ' + Math.round(tech.pos52) + '%');
      if (isNum(tech.atrPct)) pb.push('ATR(14) 하루 변동폭 ' + tech.atrPct.toFixed(2) + '%');
      if (isNum(tech.volRatio)) pb.push('거래량 20일 평균 대비 ' + tech.volRatio.toFixed(2) + '배');
      if (pb.length) out.push({ k: '위치·변동성', text: pb.join(' · ') });
    }
    return out.slice(0, 3);
  }
  function shareLines(m, opts) {
    opts = opts || {};
    var tech = opts.tech || null;
    var L = {
      brand: '마켓라이브', title: '종목 AI 분석', sub: '🤖 종목 AI 분석 · 100점 채점표 · 기술적 요약 · 투자 권유 아님',
      name: m.name + ' (' + m.symbol + ')',
      price: priceTxt(m) + (isNum(m.pc) ? '  ' + (m.pc > 0 ? '▲ ' : m.pc < 0 ? '▼ ' : '') + fmtPct(m.pc) : ''),
      due: dueTextOf(m, tech),
      foot1: 'marketlive.kr', foot2: '🔍 구글·다음에서 "마켓라이브" 검색',
      tiles: [], fin: [], pros: [], risks: [], short: null, w52: null, target: null, trend: [], profitKey: '', finUnit: '', usFill: false,
      tech: null, flow: null, news: [], comment: [], themes: null, health: []
    };
    if (isNum(m.metrics.per)) L.tiles.push(['PER', m.metrics.per.toFixed(2) + '배']);
    if (isNum(m.metrics.pbr)) L.tiles.push(['PBR', m.metrics.pbr.toFixed(2) + '배']);
    if (m.consensus && isNum(m.consensus.targetMean)) L.tiles.push(['목표주가', m.consensus.currency === 'USD' ? fmtUsd(m.consensus.targetMean) : fmtKrw(m.consensus.targetMean)]);
    if (m.consensus && isNum(m.consensus.recommMean)) L.tiles.push(['투자의견', m.consensus.recommMean.toFixed(2) + '/5']);
    /* v4.12.66 · P0-2 — 미국 주식(AI 공유 카드가 60% 빈 판이던 NVDA·TSLA)은 시총·52주 위치·배당까지 타일로 채운다 */
    L.usFill = (m.market === 'us');
    if (L.usFill) {
      if (m.metrics.marketCap) L.tiles.push(['시가총액', String(m.metrics.marketCap)]);
      if (isNum(m.metrics.w52h) && isNum(m.metrics.w52l) && isNum(m.price) && m.metrics.w52h > m.metrics.w52l) {
        var posU = Math.max(0, Math.min(100, (m.price - m.metrics.w52l) / (m.metrics.w52h - m.metrics.w52l) * 100));
        L.tiles.push(['52주 위치', Math.round(posU) + '%']);
      }
      if (isNum(m.metrics.divy)) L.tiles.push(['배당수익률', m.metrics.divy.toFixed(2) + '%']);
    }
    if (isNum(m.metrics.w52h) && isNum(m.metrics.w52l) && isNum(m.price) && m.metrics.w52h > m.metrics.w52l) {
      L.w52 = { hi: m.metrics.w52h, lo: m.metrics.w52l, cur: m.price };
    }
    if (m.consensus && isNum(m.consensus.targetMean) && isNum(m.price)) {
      L.target = { t: m.consensus.targetMean, cur: m.price, up: pctChange(m.consensus.targetMean, m.price), ccy: m.consensus.currency };
    }
    if (m.financials && m.financials.quarter) {
      L.trend = m.financials.quarter.trend || [];
      L.profitKey = m.financials.quarter.profitKey || '';
      L.finUnit = m.financials.quarter.unit || '';
    }
    if (m.financials.hasAny) {
      var f = m.financials;
      if (f.quarter && f.quarter.lastCol) {
        var qKeys = (f.quarter.picks['영업이익'] ? ['매출액', '영업이익'] : ['매출액', '당기순이익']);
        qKeys.forEach(function (t) {
          if (f.quarter.picks[t] && isNum(f.quarter.picks[t].last)) L.fin.push(['분기 ' + t + ' (' + f.quarter.lastCol.title + ')', fmtFinAmt(f.quarter.picks[t].last, f.market)]);
        });
      }
      if (f.estimate && f.estimate.estCol) {
        var ek = '(' + (f.estKind || '분기') + ' E) ';
        var estKeys = (f.estimate.picks['영업이익'] ? ['매출액', '영업이익'] : ['매출액', '당기순이익']);
        estKeys.forEach(function (t) {
          if (f.estimate.picks[t] && isNum(f.estimate.picks[t].est)) L.fin.push([ek + f.estimate.estCol.title + ' ' + t, fmtFinAmt(f.estimate.picks[t].est, f.market)]);
        });
      }
    }
    if (m.themes && m.themes.length) L.themes = m.themes.slice(0, 2).map(function (t) { return t.name + ' ' + fmtPct(t.pct); });
    if (m.short) {
      var sh = m.short;
      var sBars = (sh.rows || []).slice().reverse().map(function (r) {
        var d = String(r.d || '');
        return { v: num(r.rlim), lbl: d.length === 8 ? (+d.slice(4, 6)) + '.' + d.slice(6, 8) : d };
      });
      var scum = sh.cum || null;
      L.short = {
        rlim: fmtShortPct(sh.rlim), qty: fmtQtyShort(sh.qty), vol: fmtQtyShort(sh.vol), se: fmtEokShort(sh.se),
        d: (sh.d && sh.d.length === 8) ? ((+sh.d.slice(4, 6)) + '.' + sh.d.slice(6, 8)) : '',
        avg: fmtKrw(sh.avg), px: isNum(sh.px) ? fmtKrw(sh.px) : '–',
        gapTxt: sh.zone ? ((sh.zone.gap > 0 ? '+' : '') + sh.zone.gap.toFixed(2) + '%') : '',
        zoneTxt: sh.zone ? sh.zone.label : '', loss: !!(sh.zone && sh.zone.loss),
        comment: sh.comment || '',
        avgN: sh.avgN, days: sh.days || sBars.length,
        bars: sBars,
        /* v4.12.75 · 누적 공매도 거래(거래 기준 · 잔고 아님) — 4칸 미니 요약 */
        cum: scum ? {
          days: scum.days || sBars.length, qtyTxt: fmtQtyShort(scum.qty), seTxt: fmtEokShort(scum.se),
          rlimTxt: fmtShortPct(scum.rlim), avgTxt: isNum(scum.avg) ? fmtKrw(Math.round(scum.avg)) : '–',
          gapTxt: sh.cumZone ? ((sh.cumZone.gap > 0 ? '+' : '') + sh.cumZone.gap.toFixed(2) + '%') : '',
          zoneTxt: sh.cumZone ? sh.cumZone.label : '', loss: !!(sh.cumZone && sh.cumZone.loss)
        } : null
      };
    }
    /* v4.12.75 · 🩺 재무 건강검진 4칸 */
    if (m.health && m.health.length) {
      L.health = m.health.map(function (h) { return { key: h.key, label: h.label, txt: h.txt, value: h.value, sub: h.sub || '' }; });
    }
    /* v4.12.74 · 홈리포트 급 — 긍정 3 / 주의·리스크 2 */
    L.pros = (m.checks.pros || []).slice(0, 3).map(function (x) { return x.text; });
    L.risks = (m.checks.risks || []).slice(0, 2).map(function (x) { return x.text; });
    /* v4.12.74 · 📐 기술적 요약 + 🎯 100점 채점표 — AI 분석 탭에서 계산한 tech 를 공유 카드에 그대로 옮긴다 */
    if (tech && tech.ok) {
      var sc = tech.score || null;
      L.tech = {
        px: tech.px, verdictIdx: tech.verdictIdx, raw: tech.raw,
        buys: tech.buys || 0, sells: tech.sells || 0, neut: tech.neut || 0, nsig: (tech.sigs || []).length,
        sigs: ['ma20', 'ma60', 'ma120', 'rsi', 'macd', 'bb'].map(function (k) {
          var hit = (tech.sigs || []).filter(function (s) { return s.key === k; })[0];
          return hit ? { key: hit.key, name: hit.name, valTxt: hit.valTxt, side: hit.side } : null;
        }).filter(Boolean),
        score: sc ? {
          total: sc.total, activeN: sc.activeN, nBars: sc.nBars, lastDate: sc.lastDate || '',
          cats: (sc.cats || []).map(function (c) { return { key: c.key, label: c.label, icon: c.icon, score: c.score }; })
        } : null,
        support: (tech.support || []).map(function (l) { return { v: l.v, dist: l.dist }; }),
        resist: (tech.resist || []).map(function (l) { return { v: l.v, dist: l.dist }; })
      };
    }
    /* v4.12.74 · 🧲 투자자 매매동향 (외국인·기관·개인 + 연속 순매수) */
    if (m.flow) {
      L.flow = {
        date: mdDot(m.flow.date), f: m.flow.f, o: m.flow.o, p: m.flow.p, r: m.flow.r,
        fs: m.flow.fs || null, os: m.flow.os || null, ps: m.flow.ps || null
      };
    }
    L.news = (m.news || []).slice(0, 2).map(function (n) { return { title: n.title, src: n.src || '뉴스', ago: relTime(n.ts, m.now) }; });
    L.comment = buildShareComment(m, tech);
    return L;
  }
  /* ───────────────────────── 공유 카드 (v4.12.74 · 1080×가변 높이 · 네이비+골드) ───────────────────────── */
  function roundRect(g, x, y, w, h, r) {
    var rr = Math.min(r, w / 2, h / 2);
    g.beginPath(); g.moveTo(x + rr, y); g.arcTo(x + w, y, x + w, y + h, rr); g.arcTo(x + w, y + h, x, y + h, rr);
    g.arcTo(x, y + h, x, y, rr); g.arcTo(x, y, x + w, y, rr); g.closePath();
  }
  function fitFont(g, text, weight, size, maxW) {
    var s = size; g.font = weight + ' ' + s + 'px ' + FONT;
    while (g.measureText(text).width > maxW && s > 9) { s -= 1; g.font = weight + ' ' + s + 'px ' + FONT; }
    return s;
  }
  var SHARE_VD = [
    { ko: '강력매도', col: '#2f6fe0' }, { ko: '매도', col: '#5b9dff' }, { ko: '중립', col: '#8b98ad' },
    { ko: '매수', col: '#ff7a86' }, { ko: '강력매수', col: '#ff4d5e' }
  ];
  /* 상단 브랜드 마크 — v4.12.74 · 노란 빈 ○ 링 폐기 → 다른 캡처 카드와 같은 실제 마켓라이브 로고(__ML_MARK) */
  function drawBrandMark(g, cx, cy, d) {
    try {
      if (root.__ML_MARK) { root.__ML_MARK(g, cx, cy, d / 2.45, false); return; }
    } catch (_) {}
    g.save();
    g.strokeStyle = '#e8b43e'; g.lineWidth = Math.max(2, d * 0.07);
    g.beginPath(); g.arc(cx, cy, d * 0.32, 0, Math.PI * 2); g.stroke();
    g.fillStyle = '#ffe7b0'; g.beginPath(); g.arc(cx, cy, d * 0.11, 0, Math.PI * 2); g.fill();
    g.restore();
  }
  /* 본문(헤더~마지막 섹션)만 그린다 — 측정 패스(probe)에서도 같은 함수를 써 높이를 먼저 잡는다. 반환값 = 내용 하단 y */
  function drawShareContent(g, L, m) {
    var W = 1080, x0 = 72, x1 = W - 72, innerW = x1 - x0;
    var tx = '#eef3fb', tx2 = '#a9b8d0', tx3 = '#8e9bb0', gold = '#e8c87a', gold2 = '#ffe7b0', up = '#f6465d', down = '#3d8bff';
    g.textBaseline = 'middle'; g.textAlign = 'left'; g.lineJoin = 'round';
    var hair = 'rgba(255,255,255,.09)';
    function hline(y) { g.strokeStyle = hair; g.lineWidth = 2; g.beginPath(); g.moveTo(x0, y + 0.5); g.lineTo(x1, y + 0.5); g.stroke(); }
    function secHead(y, ic, title, right) {
      g.textAlign = 'left'; g.fillStyle = tx; g.font = '850 22px ' + FONT;
      g.fillText(ic + ' ' + title, x0, y);
      if (right) { g.textAlign = 'right'; g.fillStyle = tx3; g.font = '700 16px ' + FONT; g.fillText(right, x1, y); }
      g.textAlign = 'left';
    }
    function pill(xr, yc, txt, col, bg, weight, size, align) {
      g.font = (weight || 800) + ' ' + (size || 15) + 'px ' + FONT;
      var w = g.measureText(txt).width + 20, h = (size || 15) + 15;
      var bx = align === 'left' ? xr : xr - w;
      g.fillStyle = bg; roundRect(g, bx, yc - h / 2, w, h, 8); g.fill();
      g.fillStyle = col; g.textAlign = 'left'; g.fillText(txt, bx + 10, yc + 1);
      return w;
    }

    /* ── 헤더: 실제 로고 + 브랜드 · 부제 · 기준시각 ── */
    drawBrandMark(g, x0 + 27, 104, 54);
    g.textAlign = 'left'; g.fillStyle = gold2; g.font = '900 34px ' + FONT; g.fillText(L.brand, x0 + 68, 100);
    g.fillStyle = '#93a0b8'; fitFont(g, L.sub, 700, 18, innerW - 68 - 230); g.fillText(L.sub, x0 + 68, 140);
    g.textAlign = 'right'; g.fillStyle = tx3; g.font = '700 19px ' + FONT; g.fillText(m.basisTxt, x1, 108);
    g.textAlign = 'left';
    hline(172);

    /* ── 종목·현재가 ── */
    fitFont(g, L.name, 900, 50, innerW - 360); g.fillStyle = '#ffffff'; g.fillText(L.name, x0, 232);
    g.font = '900 40px ' + FONT;
    g.fillStyle = isNum(m.pc) && m.pc > 0 ? up : isNum(m.pc) && m.pc < 0 ? down : '#ffffff';
    g.textAlign = 'right'; fitFont(g, L.price.replace(/\s+/g, ' '), 900, 40, 430); g.fillText(L.price.replace(/\s+/g, ' '), x1, 232);
    g.textAlign = 'left';
    var y = 272;

    /* ── 지표 타일 ── */
    if (L.tiles.length) {
      var tn = L.tiles.length, cols = tn <= 4 ? tn : 4;
      var tw = (innerW - (cols - 1) * 12) / cols, th = 74;
      for (var i = 0; i < tn; i++) {
        var tx0 = x0 + (i % cols) * (tw + 12), ty0 = y + Math.floor(i / cols) * (th + 9);
        g.fillStyle = 'rgba(255,255,255,.05)'; roundRect(g, tx0, ty0, tw, th, 15); g.fill();
        g.strokeStyle = 'rgba(255,255,255,.08)'; g.lineWidth = 1.5; roundRect(g, tx0, ty0, tw, th, 15); g.stroke();
        g.textAlign = 'left'; g.fillStyle = '#93a0b8'; g.font = '700 16px ' + FONT; g.fillText(L.tiles[i][0], tx0 + 16, ty0 + 23);
        fitFont(g, L.tiles[i][1], 850, 28, tw - 32); g.fillStyle = '#ffffff'; g.fillText(L.tiles[i][1], tx0 + 16, ty0 + 52);
      }
      y += Math.ceil(tn / cols) * (th + 9) + 4;
    }

    /* ── ① 🎯 종목 AI 100점 채점표 ── */
    if (L.tech && L.tech.score) {
      var sc = L.tech.score;
      hline(y + 4); secHead(y + 36, '🎯', '종목 AI 100점 채점표', '기계적 산출 · 참고 지표 · 투자 권유 아님');
      var ty = y + 58;
      g.fillStyle = 'rgba(240,185,11,.08)'; roundRect(g, x0, ty, innerW, 90, 16); g.fill();
      g.strokeStyle = 'rgba(240,185,11,.30)'; g.lineWidth = 1.5; roundRect(g, x0, ty, innerW, 90, 16); g.stroke();
      g.textAlign = 'left'; g.fillStyle = gold2; g.font = '900 46px ' + FONT;
      var totTxt = String(sc.total);
      g.fillText(totTxt, x0 + 22, ty + 38);
      var totW = g.measureText(totTxt).width;
      g.fillStyle = '#93a0b8'; g.font = '800 20px ' + FONT; g.fillText('/ 100', x0 + 26 + totW, ty + 44);
      var gd = sc.total >= 70 ? ['양호', '#ffe7b0', 'rgba(232,200,122,.22)'] : sc.total >= 45 ? ['보통', '#9fc0ff', 'rgba(91,157,255,.22)'] : ['주의', '#ff9aa5', 'rgba(255,93,108,.20)'];
      pill(x0 + 26 + totW + 96, ty + 38, gd[0], gd[1], gd[2], 850, 17, 'left');
      /* 진행바 — 0~100 */
      var barX = x0 + 330, barW = x1 - 24 - barX, barY = ty + 34, barH = 16;
      g.fillStyle = 'rgba(255,255,255,.09)'; roundRect(g, barX, barY - barH / 2, barW, barH, barH / 2); g.fill();
      var gw = Math.max(barH, barW * Math.max(0, Math.min(100, sc.total)) / 100);
      var bgd = g.createLinearGradient(barX, 0, barX + barW, 0);
      bgd.addColorStop(0, '#5b9dff'); bgd.addColorStop(0.5, '#e8c87a'); bgd.addColorStop(1, '#ff5d6c');
      g.fillStyle = bgd; roundRect(g, barX, barY - barH / 2, gw, barH, barH / 2); g.fill();
      g.fillStyle = '#ffffff'; g.beginPath(); g.arc(barX + gw, barY, barH / 2 + 3, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#0c1424'; g.beginPath(); g.arc(barX + gw, barY, barH / 2 - 2, 0, Math.PI * 2); g.fill();
      g.textAlign = 'left'; g.fillStyle = tx3; g.font = '700 15px ' + FONT;
      g.fillText(sc.activeN + '개 항목 × 20점 · ' + m.name + ' · 일봉 ' + sc.nBars + '개' + (sc.lastDate ? ' · ' + sc.lastDate + ' 기준' : ''), x0 + 22, ty + 72);
      /* 5개 항목 미니 카드 */
      var cats = sc.cats || [], cN = Math.max(1, cats.length);
      var cw = (innerW - (cN - 1) * 12) / cN, chh = 98, cy0 = ty + 90 + 12;
      for (var ci = 0; ci < cats.length; ci++) {
        var c = cats[ci], bx = x0 + ci * (cw + 12);
        g.fillStyle = 'rgba(255,255,255,.04)'; roundRect(g, bx, cy0, cw, chh, 14); g.fill();
        g.strokeStyle = 'rgba(255,255,255,.08)'; g.lineWidth = 1.5; roundRect(g, bx, cy0, cw, chh, 14); g.stroke();
        g.textAlign = 'left'; g.fillStyle = tx2; fitFont(g, c.icon + ' ' + c.label, 800, 17, cw - 24); g.fillText(c.icon + ' ' + c.label, bx + 13, cy0 + 25);
        g.fillStyle = gold2; g.font = '900 31px ' + FONT; g.fillText(String(c.score), bx + 13, cy0 + 57);
        var sw2 = g.measureText(String(c.score)).width;
        g.fillStyle = '#7b8799'; g.font = '700 15px ' + FONT; g.fillText('/20', bx + 17 + sw2, cy0 + 62);
        var cbY = cy0 + 82, cbW = cw - 26;
        g.fillStyle = 'rgba(255,255,255,.08)'; roundRect(g, bx + 13, cbY - 4, cbW, 8, 4); g.fill();
        g.fillStyle = bgd; roundRect(g, bx + 13, cbY - 4, Math.max(8, cbW * Math.max(0, Math.min(20, c.score)) / 20), 8, 4); g.fill();
      }
      y = cy0 + chh;
    }

    /* ── ② 📐 기술적 요약 — 반원 게이지 + 지표 6칸 + 신호 수 + 지지·저항 ── */
    if (L.tech) {
      var t = L.tech;
      var vd = SHARE_VD[t.verdictIdx] || SHARE_VD[2];
      hline(y + 4);
      secHead(y + 36, '📐', '기술적 요약', '일봉 ' + (t.score ? t.score.nBars : 0) + '개' + (t.score && t.score.lastDate ? ' · ' + t.score.lastDate : '') + ' · 참고 지표');
      var gy = y + 58;
      var cx = x0 + 196, R = 84, SW = 20, cyg = gy + 116;
      g.lineCap = 'butt';
      for (var si = 0; si < 5; si++) {
        g.beginPath(); g.arc(cx, cyg, R, Math.PI + si * Math.PI / 5, Math.PI + (si + 1) * Math.PI / 5);
        g.strokeStyle = SHARE_VD[si].col; g.lineWidth = SW; g.globalAlpha = si === t.verdictIdx ? 1 : 0.26; g.stroke();
      }
      g.globalAlpha = 1;
      var ang = Math.max(-1, Math.min(1, isNum(t.raw) ? t.raw : 0)) * Math.PI / 2;
      var nx = cx + (R - 28) * Math.sin(ang), ny = cyg - (R - 28) * Math.cos(ang);
      g.strokeStyle = '#f2f6fd'; g.lineWidth = 4; g.lineCap = 'round';
      g.beginPath(); g.moveTo(cx, cyg); g.lineTo(nx, ny); g.stroke();
      g.fillStyle = '#f2f6fd'; g.beginPath(); g.arc(cx, cyg, 8, 0, Math.PI * 2); g.fill();
      g.fillStyle = vd.col; g.beginPath(); g.arc(cx, cyg, 3.6, 0, Math.PI * 2); g.fill();
      g.textAlign = 'center'; g.fillStyle = vd.col; g.font = '900 32px ' + FONT; g.fillText(vd.ko, cx, cyg + 40);
      g.fillStyle = tx3; g.font = '700 16px ' + FONT;
      g.fillText('매수 ' + t.buys + ' · 중립 ' + t.neut + ' · 매도 ' + t.sells + ' / ' + t.nsig + '개 지표', cx, cyg + 70);
      g.fillStyle = '#7f8fab'; g.font = '800 14px ' + FONT;
      g.textAlign = 'right'; g.fillText('매도', cx - R - 14, cyg + 2);
      g.textAlign = 'left'; g.fillText('매수', cx + R + 14, cyg + 2);
      /* 지표 6칸 (2열 × 3행) */
      var sx = x0 + 388, sW = x1 - sx, cw2 = (sW - 14) / 2, cH2 = 46;
      for (var k = 0; k < t.sigs.length && k < 6; k++) {
        var sg = t.sigs[k], bxs = sx + (k % 2) * (cw2 + 14), bys = gy + 6 + Math.floor(k / 2) * (cH2 + 8);
        g.fillStyle = 'rgba(255,255,255,.04)'; roundRect(g, bxs, bys, cw2, cH2, 12); g.fill();
        g.strokeStyle = 'rgba(255,255,255,.08)'; g.lineWidth = 1.4; roundRect(g, bxs, bys, cw2, cH2, 12); g.stroke();
        g.textAlign = 'left'; g.fillStyle = '#93a0b8'; g.font = '700 14px ' + FONT; g.fillText(sg.name, bxs + 13, bys + 15);
        fitFont(g, sg.valTxt, 850, 18, cw2 - 92); g.fillStyle = '#ffffff'; g.fillText(sg.valTxt, bxs + 13, bys + 34);
        var sideTxt = sg.side === 'buy' ? '매수' : sg.side === 'sell' ? '매도' : '중립';
        var sideCol = sg.side === 'buy' ? '#ff9aa5' : sg.side === 'sell' ? '#9fc0ff' : '#a6b2c5';
        var sideBg = sg.side === 'buy' ? 'rgba(255,93,108,.18)' : sg.side === 'sell' ? 'rgba(91,157,255,.18)' : 'rgba(255,255,255,.09)';
        g.textAlign = 'right';
        pill(bxs + cw2 - 12, bys + cH2 / 2, sideTxt, sideCol, sideBg, 850, 14, 'right');
      }
      var afterG = gy + 116 + 92;
      /* 지표 구성 한 줄 + 지지·저항 한 줄 */
      g.textAlign = 'left'; g.fillStyle = tx2; g.font = '700 16px ' + FONT;
      g.fillText('MA 5·20·60·120 · RSI(14) · MACD(12,26,9) · 볼린저(20,2) · ATR(14)', x0, afterG);
      var ly = afterG + 30;
      if ((t.support && t.support.length) || (t.resist && t.resist.length)) {
        var lx = x0;
        g.font = '800 16px ' + FONT; g.fillStyle = '#ffe7b0'; g.fillText('📏 지지·저항', lx, ly); lx += g.measureText('📏 지지·저항').width + 14;
        g.font = '700 16px ' + FONT;
        var addLv = function (lab, arr, col) {
          arr.slice(0, 2).forEach(function (lv, ii) {
            var s = (ii === 0 ? lab + ' ' : '') + fmtSharePx(m, lv.v) + ' (' + (lv.dist >= 0 ? '+' : '') + lv.dist.toFixed(1) + '%)';
            if (lx + g.measureText(s).width > x1) return;
            g.fillStyle = col; g.fillText(s, lx, ly); lx += g.measureText(s).width + 12;
          });
        };
        addLv('지지', t.support || [], '#9fc0ff');
        addLv('저항', t.resist || [], '#ff9aa5');
        ly += 30;
      }
      y = ly - 8;
    }

    /* ── ③ 💬 핵심 코멘트 3줄 ── */
    if (L.comment.length) {
      hline(y + 4); secHead(y + 36, '💬', '핵심 코멘트', '기계적 요약 · 투자 권유 아님');
      var cmy = y + 66;
      L.comment.forEach(function (cm) {
        g.font = '800 15px ' + FONT;
        var kw = Math.max(82, g.measureText(cm.k).width + 24);
        g.fillStyle = 'rgba(232,200,122,.14)'; roundRect(g, x0, cmy - 15, kw, 30, 9); g.fill();
        g.strokeStyle = 'rgba(232,200,122,.34)'; g.lineWidth = 1.4; roundRect(g, x0, cmy - 15, kw, 30, 9); g.stroke();
        g.textAlign = 'center'; g.fillStyle = gold; g.font = '800 15px ' + FONT; g.fillText(cm.k, x0 + kw / 2, cmy + 1);
        g.textAlign = 'left'; fitFont(g, cm.text, 700, 19, innerW - kw - 18); g.fillStyle = tx; g.fillText(cm.text, x0 + kw + 14, cmy + 1);
        cmy += 36;
      });
      y = cmy - 6;
    }

    /* ── ④ ✅ 팩트 체크포인트 — 긍정 3 / 주의·리스크 2 ── */
    hline(y + 4); secHead(y + 36, '✅', '팩트 체크포인트', '기계적 사실 · 추천 아님');
    var py2 = y + 68;
    if (L.pros.length) {
      g.textAlign = 'left'; g.fillStyle = '#ff9aa5'; g.font = '850 18px ' + FONT; g.fillText('긍정 근거 ' + L.pros.length, x0, py2); py2 += 30;
      L.pros.forEach(function (p) {
        g.fillStyle = '#ff7b8a'; g.font = '900 19px ' + FONT; g.fillText('✔', x0, py2);
        fitFont(g, p, 650, 19, innerW - 32); g.fillStyle = tx; g.fillText(p, x0 + 28, py2); py2 += 32;
      });
    }
    if (L.risks.length) {
      if (L.pros.length) py2 += 4;
      g.fillStyle = '#9fc0ff'; g.font = '850 18px ' + FONT; g.fillText('주의할 점 ' + L.risks.length, x0, py2); py2 += 30;
      L.risks.forEach(function (r) {
        g.fillStyle = '#ffc04d'; g.font = '900 19px ' + FONT; g.fillText('⚠', x0, py2);
        fitFont(g, r, 650, 19, innerW - 32); g.fillStyle = tx; g.fillText(r, x0 + 28, py2); py2 += 32;
      });
    }
    if (!L.pros.length && !L.risks.length) {
      g.fillStyle = '#7b8799'; g.font = '650 18px ' + FONT; g.fillText('확인된 수치에서 뚜렷한 신호를 찾지 못했어요.', x0, py2); py2 += 32;
    }
    y = py2 - 8;

    /* ── ⑤ 🧲 투자자 매매동향 (외국인·기관·개인 + 쌍끌이·연속) ── */
    if (L.flow) {
      var fl = L.flow;
      hline(y + 4); secHead(y + 36, '🧲', '투자자 매매동향', (fl.date ? fl.date + ' 기준' : '') + ' · 순매수');
      var fy0 = y + 56, fw3 = (innerW - 24) / 3, fh3 = 84;
      var fbox = [
        ['외국인', fl.f, isNum(fl.r) ? '보유 ' + fl.r.toFixed(2) + '%' : '순매수 기준'],
        ['기관', fl.o, '순매수 기준'],
        ['개인', fl.p, '순매수 기준']
      ];
      for (var fi = 0; fi < 3; fi++) {
        var fbx = x0 + fi * (fw3 + 12);
        g.fillStyle = 'rgba(255,255,255,.05)'; roundRect(g, fbx, fy0, fw3, fh3, 14); g.fill();
        g.strokeStyle = 'rgba(255,255,255,.08)'; g.lineWidth = 1.5; roundRect(g, fbx, fy0, fw3, fh3, 14); g.stroke();
        g.textAlign = 'left'; g.fillStyle = '#93a0b8'; g.font = '700 16px ' + FONT; g.fillText(fbox[fi][0], fbx + 16, fy0 + 23);
        var fv = fbox[fi][1];
        g.fillStyle = isNum(fv) && fv > 0 ? up : isNum(fv) && fv < 0 ? down : '#ffffff';
        g.font = '850 28px ' + FONT; g.fillText(fmtEok(fv), fbx + 16, fy0 + 50);
        g.fillStyle = '#7b8799'; g.font = '650 14px ' + FONT; fitFont(g, fbox[fi][2], 650, 14, fw3 - 32); g.fillText(fbox[fi][2], fbx + 16, fy0 + 70);
      }
      y = fy0 + fh3 + 10;
      /* 쌍끌이 · 연속 순매수 배지 */
      var streaks = [];
      if (isNum(fl.f) && isNum(fl.o) && fl.f > 0 && fl.o > 0) streaks.push(['외국인·기관 쌍끌이 순매수', '#ffb0b8', 'rgba(246,70,93,.16)']);
      if (isNum(fl.f) && isNum(fl.o) && fl.f < 0 && fl.o < 0) streaks.push(['외국인·기관 쌍끌이 순매도', '#a9c6ff', 'rgba(47,124,246,.18)']);
      if (fl.fs && fl.fs.n >= 2) streaks.push(['외국인 ' + fl.fs.n + '일 연속 ' + (fl.fs.dir === 'buy' ? '순매수' : '순매도'), fl.fs.dir === 'buy' ? '#ffb0b8' : '#a9c6ff', fl.fs.dir === 'buy' ? 'rgba(246,70,93,.16)' : 'rgba(47,124,246,.18)']);
      if (fl.os && fl.os.n >= 2) streaks.push(['기관 ' + fl.os.n + '일 연속 ' + (fl.os.dir === 'buy' ? '순매수' : '순매도'), fl.os.dir === 'buy' ? '#ffb0b8' : '#a9c6ff', fl.os.dir === 'buy' ? 'rgba(246,70,93,.16)' : 'rgba(47,124,246,.18)']);
      if (streaks.length) {
        var stx = x0;
        streaks.slice(0, 3).forEach(function (s2) { stx += pill(stx, y + 12, s2[0], s2[1], s2[2], 750, 15, 'left') + 8; });
        y += 34;
      }
    }

    /* ── ⑥ 📊 실적 요약 (확정 / (E) 예상 분리) ── */
    if (L.fin.length) {
      hline(y + 4); secHead(y + 36, '📊', '실적 요약', '(E) = 증권사 예상 · 확정과 분리');
      var fn = Math.min(4, L.fin.length);
      var fw2 = (innerW - 14) / 2;
      for (var j = 0; j < fn; j++) {
        var fx2 = x0 + (j % 2) * (fw2 + 14), fy2 = y + 56 + Math.floor(j / 2) * 68;
        var isEst = /^\(.*E\)/.test(L.fin[j][0]) || /^\u2026/.test(L.fin[j][0]) || / E\)/.test(L.fin[j][0]);
        g.fillStyle = isEst ? 'rgba(240,185,11,.10)' : 'rgba(255,255,255,.04)'; roundRect(g, fx2, fy2, fw2, 60, 14); g.fill();
        g.strokeStyle = isEst ? 'rgba(240,185,11,.4)' : 'rgba(255,255,255,.07)'; g.lineWidth = 1.5; roundRect(g, fx2, fy2, fw2, 60, 14); g.stroke();
        g.textAlign = 'left'; g.fillStyle = isEst ? gold2 : '#93a0b8'; fitFont(g, L.fin[j][0], 700, 17, fw2 - 32); g.fillText(L.fin[j][0], fx2 + 16, fy2 + 21);
        g.fillStyle = isEst ? '#f3e3bd' : '#ffffff'; g.font = (isEst ? 'italic 850 ' : '850 ') + '26px ' + FONT; g.fillText(L.fin[j][1], fx2 + 16, fy2 + 43);
      }
      y += 56 + Math.ceil(fn / 2) * 68 + 4;
    }
    /* 소속 테마 (있으면 한 줄) */
    if (L.themes && L.themes.length) {
      g.textAlign = 'left'; g.fillStyle = '#b9c9ff'; var thTxt = '🔥 ' + L.themes.join('  ·  ');
      fitFont(g, thTxt, 750, 18, innerW); g.fillText(thTxt, x0, y + 14); y += 40;
    }

    /* ── ⑥-2 🩺 재무 건강검진 4칸 (v4.12.75 · 영업이익률·ROE·부채비율·유보율) ── */
    if (L.health && L.health.length) {
      hline(y + 4); secHead(y + 36, '🩺', '재무 건강검진', '최근 확정 실적 · 참고 지표');
      var hn = L.health.length, hgap = 12, hw = (innerW - (hn - 1) * hgap) / hn, hh = 98, hy = y + 56;
      for (var hi = 0; hi < hn; hi++) {
        var hx = x0 + hi * (hw + hgap), H2 = L.health[hi];
        g.fillStyle = 'rgba(255,255,255,.05)'; roundRect(g, hx, hy, hw, hh, 14); g.fill();
        g.strokeStyle = 'rgba(255,255,255,.08)'; g.lineWidth = 1.5; roundRect(g, hx, hy, hw, hh, 14); g.stroke();
        g.textAlign = 'left'; g.fillStyle = '#93a0b8'; fitFont(g, H2.label, 800, 16, hw - 28); g.fillText(H2.label, hx + 14, hy + 24);
        g.fillStyle = (isNum(H2.value) && H2.value < 0) ? down : '#ffffff'; fitFont(g, H2.txt, 900, 29, hw - 28); g.fillText(H2.txt, hx + 14, hy + 55);
        g.fillStyle = '#7b8799'; fitFont(g, H2.sub || '', 650, 12.5, hw - 26); g.fillText(H2.sub || '', hx + 14, hy + 80);
      }
      g.textAlign = 'left'; g.fillStyle = '#7f8fab'; g.font = '700 13.5px ' + FONT;
      fitFont(g, '영업이익률 = 영업이익 ÷ 매출액 · ROE = 자기자본이익률 · 부채비율 = 부채 ÷ 자기자본 · 유보율 = 이익유보금 ÷ 자본금' + (m.market === 'us' ? ' · 미장은 원천에 있는 지표로 대체' : ''), 700, 13.5, innerW);
      g.fillText('영업이익률 = 영업이익 ÷ 매출액 · ROE = 자기자본이익률 · 부채비율 = 부채 ÷ 자기자본 · 유보율 = 이익유보금 ÷ 자본금' + (m.market === 'us' ? ' · 미장은 원천에 있는 지표로 대체' : ''), x0, hy + hh + 24);
      y = hy + hh + 34;
    }

    /* ── ⑦ 📉 공매도 현황 (국장 · 한국거래소 KRX) ── */
    if (L.short) {
      var S = L.short;
      hline(y + 4); secHead(y + 36, '📉', '공매도 현황', '한국거래소(KRX) · 공매도 거래 기준');
      var sy = y + 56, sw3 = (innerW - 24) / 3, sh3 = 84;
      var sBox = [
        ['당일 공매도 비중', S.rlim, '거래량 대비'],
        ['공매도 거래량', S.qty, '전체 ' + S.vol],
        ['공매도 거래대금', S.se, S.d ? S.d + ' 기준' : '거래 기준']
      ];
      for (var k = 0; k < 3; k++) {
        var bx = x0 + k * (sw3 + 12);
        g.fillStyle = 'rgba(255,255,255,.05)'; roundRect(g, bx, sy, sw3, sh3, 14); g.fill();
        g.strokeStyle = 'rgba(255,255,255,.08)'; g.lineWidth = 1.5; roundRect(g, bx, sy, sw3, sh3, 14); g.stroke();
        g.textAlign = 'left'; g.fillStyle = '#93a0b8'; g.font = '700 16px ' + FONT; g.fillText(sBox[k][0], bx + 16, sy + 23);
        fitFont(g, sBox[k][1], 850, 28, sw3 - 32); g.fillStyle = '#ffffff'; g.fillText(sBox[k][1], bx + 16, sy + 48);
        g.fillStyle = '#7b8799'; g.font = '650 14px ' + FONT; fitFont(g, sBox[k][2], 650, 14, sw3 - 32); g.fillText(sBox[k][2], bx + 16, sy + 69);
      }
      y = sy + sh3 + 12;
      if (S.zoneTxt) {
        g.textAlign = 'left'; g.fillStyle = '#a6b2c5'; g.font = '700 19px ' + FONT;
        var zL = '공매도 평단 ', zA = S.avg, zB = ' · 현재가 대비 ', zG = S.gapTxt, zC = ' · ', zZ = S.zoneTxt;
        var zx = x0;
        g.fillStyle = '#93a0b8'; g.fillText(zL, zx, y + 12); zx += g.measureText(zL).width;
        g.fillStyle = '#ffffff'; g.font = '850 19px ' + FONT; g.fillText(zA, zx, y + 12); zx += g.measureText(zA).width;
        g.fillStyle = '#93a0b8'; g.font = '700 19px ' + FONT; g.fillText(zB, zx, y + 12); zx += g.measureText(zB).width;
        g.fillStyle = S.loss ? '#ff9aa5' : '#8fb4ff'; g.font = '850 19px ' + FONT; g.fillText(zG, zx, y + 12); zx += g.measureText(zG).width;
        g.fillStyle = '#93a0b8'; g.font = '700 19px ' + FONT; g.fillText(zC, zx, y + 12); zx += g.measureText(zC).width;
        g.fillStyle = S.loss ? '#ff9aa5' : '#8fb4ff'; g.font = '850 19px ' + FONT; g.fillText(zZ, zx, y + 12);
        y += 34;
      }
      if (S.comment) {
        g.textAlign = 'left'; fitFont(g, S.comment, 800, 20, innerW); g.fillStyle = tx; g.fillText(S.comment, x0, y + 10);
        y += 32;
      }
      /* v4.12.75 · 누적 공매도 거래(거래 기준) 4칸 — 잔고 아님 */
      if (S.cum && S.cum.qtyTxt) {
        var cn = S.cum.days || (S.bars ? S.bars.length : 0);
        g.textAlign = 'left'; g.fillStyle = '#a9b8d0'; g.font = '800 17px ' + FONT;
        g.fillText('📊 최근 ' + cn + '거래일 누적 공매도 거래', x0, y + 10);
        g.textAlign = 'right'; g.fillStyle = '#7f8fab'; g.font = '700 14px ' + FONT;
        g.fillText('가중 비중 = 누적 수량 ÷ 누적 거래량', x1, y + 10);
        y += 26;
        var cw4 = (innerW - 36) / 4, ch4 = 82, cy4 = y;
        var cBox = [
          ['누적 공매도 거래량', S.cum.qtyTxt, cn + '거래일 합'],
          ['누적 공매도 거래대금', S.cum.seTxt, cn + '거래일 합'],
          ['누적 비중', S.cum.rlimTxt, '누적 수량 ÷ 누적 거래량'],
          ['누적 가중 평단', S.cum.avgTxt, S.cum.zoneTxt ? ('현재가 대비 ' + S.cum.gapTxt + ' · ' + S.cum.zoneTxt) : '대금 ÷ 수량']
        ];
        for (var c4 = 0; c4 < 4; c4++) {
          var cx4 = x0 + c4 * (cw4 + 12);
          g.fillStyle = 'rgba(255,255,255,.05)'; roundRect(g, cx4, cy4, cw4, ch4, 13); g.fill();
          g.strokeStyle = 'rgba(255,255,255,.08)'; g.lineWidth = 1.4; roundRect(g, cx4, cy4, cw4, ch4, 13); g.stroke();
          g.textAlign = 'left'; g.fillStyle = '#93a0b8'; fitFont(g, cBox[c4][0], 700, 14, cw4 - 24); g.fillText(cBox[c4][0], cx4 + 13, cy4 + 22);
          g.fillStyle = (c4 === 2 && num(S.cum.rlimTxt) >= 10) ? '#ffb0b8' : '#ffffff'; fitFont(g, cBox[c4][1], 850, 24, cw4 - 24); g.fillText(cBox[c4][1], cx4 + 13, cy4 + 48);
          g.fillStyle = '#7b8799'; fitFont(g, cBox[c4][2], 650, 12, cw4 - 24); g.fillText(cBox[c4][2], cx4 + 13, cy4 + 68);
        }
        y = cy4 + ch4 + 10;
        g.textAlign = 'left'; g.fillStyle = '#7f8fab'; g.font = '700 13.5px ' + FONT;
        g.fillText('최근 ' + cn + '거래일 누적 거래 기준 · 공매도 잔고(T+2)는 KRX 개방 후 추가', x0, y + 6);
        y += 24;
      }
      /* v4.12.75 · 30거래일 넓은 줄그래프(선 + 그라데이션 · Y축 % · 평균 점선 · 최고/최신 % 라벨 · X축 시작·중간·끝) */
      if (S.bars && S.bars.length) {
        var bars = S.bars, bn = bars.length;
        var bvals = bars.map(function (bb) { return isNum(bb.v) ? bb.v : 0; });
        var bmax = Math.max.apply(null, bvals.concat([0]));
        var axisMax = niceCeil(Math.max(1e-6, bmax) * 1.12);
        var bavg = isNum(S.avgN) ? S.avgN : (bvals.reduce(function (aa, bb2) { return aa + bb2; }, 0) / Math.max(1, bn));
        var pL = x0 + 52, pR = x1 - 6, pT = y + 44, pH = 128, pB = pT + pH, pW = pR - pL;
        var bx = function (ii) { return bn === 1 ? pL + pW / 2 : pL + pW * ii / (bn - 1); };
        var by = function (vv) { return pT + (1 - Math.max(0, Math.min(axisMax, vv)) / axisMax) * pH; };
        /* 제목 + 단위 + 평균 */
        g.textAlign = 'left'; g.fillStyle = '#a9b8d0'; g.font = '800 18px ' + FONT;
        var stT = '최근 ' + bn + '거래일 공매도 비중 ';
        g.fillText(stT, x0, y + 16);
        var stW = g.measureText(stT).width;
        g.fillStyle = gold2; g.font = '850 18px ' + FONT; g.fillText('(단위: %)', x0 + stW, y + 16);
        g.textAlign = 'right'; g.fillStyle = gold; g.font = '750 16px ' + FONT;
        g.fillText(bn + '일 평균 ' + fmtShortPct(bavg), x1, y + 16);
        /* 격자 + Y축 % 눈금 */
        [0, axisMax / 2, axisMax].forEach(function (t2) {
          var gy2 = by(t2);
          g.strokeStyle = t2 === 0 ? 'rgba(255,255,255,.20)' : 'rgba(255,255,255,.10)'; g.lineWidth = 1.4;
          g.save(); if (t2 !== 0) g.setLineDash([4, 5]); g.beginPath(); g.moveTo(pL, Math.round(gy2) + 0.5); g.lineTo(pR, Math.round(gy2) + 0.5); g.stroke(); g.restore();
          g.textAlign = 'right'; g.fillStyle = '#8e9bb0'; g.font = '750 14px ' + FONT;
          g.fillText(fmtAxisPct(t2), pL - 8, Math.max(pT + 7, Math.min(pB - 5, gy2)));
        });
        /* 그라데이션 채움 + 선 */
        var areaG = g.createLinearGradient(0, pT, 0, pB);
        areaG.addColorStop(0, 'rgba(91,157,255,.38)'); areaG.addColorStop(1, 'rgba(91,157,255,0)');
        g.beginPath(); g.moveTo(bx(0), pB);
        bvals.forEach(function (v3, i3) { g.lineTo(bx(i3), by(v3)); });
        g.lineTo(bx(bn - 1), pB); g.closePath(); g.fillStyle = areaG; g.fill();
        /* 평균 점선 */
        var yA = by(bavg);
        g.save(); g.strokeStyle = 'rgba(232,200,122,.9)'; g.lineWidth = 2; g.setLineDash([8, 6]);
        g.beginPath(); g.moveTo(pL, yA); g.lineTo(pR, yA); g.stroke(); g.restore();
        g.strokeStyle = '#5b9dff'; g.lineWidth = 3.2; g.lineJoin = 'round'; g.lineCap = 'round';
        g.beginPath(); bvals.forEach(function (v4, i4) { if (i4 === 0) g.moveTo(bx(i4), by(v4)); else g.lineTo(bx(i4), by(v4)); }); g.stroke();
        /* 점 */
        var hiI = 0; bvals.forEach(function (v5, i5) { if (v5 > bvals[hiI]) hiI = i5; });
        for (var bi2 = 0; bi2 < bn; bi2++) {
          var isLast2 = bi2 === bn - 1, isHi2 = bi2 === hiI;
          var rr2 = isLast2 ? 6 : isHi2 ? 5 : 2.6;
          g.beginPath(); g.arc(bx(bi2), by(bvals[bi2]), rr2, 0, Math.PI * 2);
          g.fillStyle = bvals[bi2] >= 30 ? '#f6465d' : (isLast2 ? '#ffe7b0' : '#5b9dff'); g.fill();
          if (isLast2) { g.strokeStyle = '#0d1424'; g.lineWidth = 2; g.stroke(); }
        }
        /* 평균 라벨 */
        var tagBg = 'rgba(12,20,36,.86)';
        var hiV2 = bvals[hiI], lastV2 = bvals[bn - 1];
        var avgTag = bn + '일 평균 ' + fmtShortPct(bavg);
        var avgY2 = (yA - 10 > pT + 10) ? yA - 10 : yA + 18;
        if (hiI <= 3 && Math.abs(by(hiV2) - yA) < 30) avgY2 = yA + 18;
        pill(pL + 2, avgY2, avgTag, gold, tagBg, 800, 14.5, 'left');   /* v4.12.75 · 어두운 칩 배경으로 선과 겹침 방지 */
        /* 최고점 · 최신점 % 라벨 (칩 배경으로 겹침 방지) */
        var hiTagTxt = (hiI === bn - 1) ? ('최고·최신 ' + fmtShortPct(lastV2)) : ('최고 ' + fmtShortPct(hiV2));
        g.font = '850 15px ' + FONT;
        var hiTagW = g.measureText(hiTagTxt).width + 20;
        var hiTagX = Math.max(pL + hiTagW / 2, Math.min(pR - hiTagW / 2, bx(hiI)));
        var hiTagY = by(hiV2) - 19 >= pT + 8 ? by(hiV2) - 19 : by(hiV2) + 21;
        pill(hiTagX + hiTagW / 2, hiTagY, hiTagTxt, hiV2 >= 30 ? '#ffb0b8' : '#ffe7b0', tagBg, 850, 15, 'right');
        if (hiI !== bn - 1) {
          var lTagTxt = fmtShortPct(lastV2);
          var lTagY = by(lastV2) + 21 <= pB - 2 ? by(lastV2) + 21 : by(lastV2) - 19;
          pill(pR, lTagY, lTagTxt, '#ffe7b0', tagBg, 850, 15, 'right');
        }
        /* X축 날짜: 시작 · 중간 · 끝 (겹침 0) */
        var midI2 = Math.floor((bn - 1) / 2);
        g.font = '750 14px ' + FONT; g.fillStyle = '#8e9bb0';
        g.textAlign = 'left'; g.fillText(bars[0].lbl, pL, pB + 22);
        if (bn > 2) { g.textAlign = 'center'; g.fillText(bars[midI2].lbl, pL + pW / 2, pB + 22); }
        g.textAlign = 'right'; g.fillText(bars[bn - 1].lbl, pR, pB + 22);
        g.textAlign = 'left';
        y = pB + 44;
      }
    }

    /* ── ⑧ 📈 52주 가격 범위 · 목표주가 ── */
    var absPx = function (v) { return fmtSharePx(m, v); };
    if (L.w52 || L.target) {
      hline(y + 4); secHead(y + 36, '📈', '52주 가격 범위' + (L.target ? ' · 목표주가' : ''), '참고 지표');
      var fby = y + 58;
      if (L.w52) {
        var fpos = Math.max(0, Math.min(1, (L.w52.cur - L.w52.lo) / (L.w52.hi - L.w52.lo)));
        g.fillStyle = 'rgba(255,255,255,.08)'; roundRect(g, x0, fby, innerW, 14, 7); g.fill();
        var fgrd = g.createLinearGradient(x0, 0, x0 + innerW, 0); fgrd.addColorStop(0, '#3d8bff'); fgrd.addColorStop(1, '#f6465d');
        g.fillStyle = fgrd; roundRect(g, x0, fby, Math.max(16, innerW * (0.03 + fpos * 0.97)), 14, 7); g.fill();
        g.fillStyle = '#ffffff'; g.beginPath(); g.arc(x0 + innerW * fpos, fby + 7, 13, 0, Math.PI * 2); g.fill();
        g.fillStyle = '#0c1424'; g.beginPath(); g.arc(x0 + innerW * fpos, fby + 7, 6, 0, Math.PI * 2); g.fill();
        g.textAlign = 'left'; g.fillStyle = '#93a0b8'; g.font = '700 17px ' + FONT; g.fillText('저 ' + absPx(L.w52.lo), x0, fby + 42);
        g.textAlign = 'right'; g.fillText('고 ' + absPx(L.w52.hi), x1, fby + 42);
        g.textAlign = 'center'; g.fillStyle = gold2; g.font = '800 17px ' + FONT;
        g.fillText('현재 ' + absPx(L.w52.cur) + ' · 52주 위치 ' + Math.round(fpos * 100) + '%', x0 + innerW * 0.5, fby + 42);
        fby += 64;
      }
      if (L.target) {
        var tup = L.target.up;
        g.textAlign = 'left'; g.fillStyle = '#93a0b8'; g.font = '700 18px ' + FONT;
        g.fillText('증권사 목표주가 평균 ' + (L.target.ccy === 'USD' ? fmtUsd(L.target.t) : fmtKrw(L.target.t)), x0, fby + 18);
        g.textAlign = 'right'; g.fillStyle = tup >= 0 ? '#ff9aa5' : '#8fb4ff'; g.font = '850 20px ' + FONT;
        g.fillText('현재가 대비 ' + fmtPct(tup), x1, fby + 18);
        fby += 36;
      }
      y = fby;
    }

    /* ── ⑨ 📊 최근 분기 매출액 · 영업이익 추이 (v4.12.75 · 2중 막대 + 영업이익률 꺾은선) ── */
    if (L.trend && L.trend.length >= 2) {
      var tr = L.trend, tn2 = tr.length;
      var pk = L.profitKey || '영업이익';
      var lineName = pk === '영업이익' ? '영업이익률(%)' : (pk === 'EBIT' ? 'EBIT 마진(%)' : (pk === '당기순이익' ? '순이익률(%)' : pk + '률(%)'));
      hline(y + 4);
      secHead(y + 36, '📊', '최근 분기 매출액 · ' + pk + ' 추이', '');
      if (L.finUnit) { g.textAlign = 'right'; g.fillStyle = tx3; g.font = '700 15px ' + FONT; g.fillText('단위: ' + String(L.finUnit).split('(')[0] + (String(L.finUnit).indexOf('백만') >= 0 ? '(백만)' : ''), x1, y + 36); }
      /* 범례 한 줄: ■ 매출액  ■ 영업이익  ● 영업이익률(%)  (E) 예상 */
      var lg = y + 64, lx2 = x0;
      var anyEst = tr.some(function (t0) { return !!t0.est; });
      g.textAlign = 'left'; g.font = '750 15px ' + FONT;
      g.fillStyle = '#4f7cff'; roundRect(g, lx2, lg - 7, 16, 14, 3); g.fill();
      lx2 += 22; g.fillStyle = tx2; g.fillText('매출액', lx2, lg); lx2 += g.measureText('매출액').width + 24;
      g.fillStyle = '#f0b90b'; roundRect(g, lx2, lg - 7, 16, 14, 3); g.fill();
      lx2 += 22; g.fillStyle = tx2; g.fillText(pk, lx2, lg); lx2 += g.measureText(pk).width + 24;
      g.fillStyle = '#5fe0b0'; g.beginPath(); g.arc(lx2 + 7, lg, 5.5, 0, Math.PI * 2); g.fill();
      lx2 += 22; g.fillStyle = tx2; g.fillText(lineName, lx2, lg); lx2 += g.measureText(lineName).width + 24;
      if (anyEst) {
        g.save(); g.globalAlpha = .5; g.fillStyle = '#f0b90b'; roundRect(g, lx2, lg - 7, 16, 14, 3); g.fill(); g.restore();
        g.save(); g.strokeStyle = '#f0b90b'; g.lineWidth = 1.4; g.setLineDash([3, 3]); roundRect(g, lx2 + .5, lg - 6.5, 15, 13, 3); g.stroke(); g.restore();
        lx2 += 22; g.fillStyle = gold2; g.fillText('(E) 예상', lx2, lg);
      }
      /* 차트 영역 · 좌축(금액) · 우축(마진 %) */
      var px0 = x0 + 64, px1 = x1 - 62, pW2 = px1 - px0;
      var cTop = y + 90, cH2 = 148, cBase = cTop + cH2;
      var revs = tr.map(function (t1) { return isNum(t1.rev) ? t1.rev : NaN; });
      var profs = tr.map(function (t1) { return isNum(t1.profit) ? t1.profit : NaN; });
      var maxRev = Math.max.apply(null, revs.filter(isNum).concat([0]));
      var maxProf = Math.max.apply(null, profs.filter(isNum).concat([0]));
      var minProf = Math.min.apply(null, profs.filter(isNum).concat([0]));
      var margins = tr.map(function (t1) { return (isNum(t1.rev) && t1.rev > 0 && isNum(t1.profit)) ? (t1.profit / t1.rev * 100) : NaN; });
      var posM = Math.max.apply(null, margins.filter(isNum).concat([0]));
      var negM = Math.min.apply(null, margins.filter(isNum).concat([0]));
      var hasNeg = (minProf < -1e-9) || (negM < -1e-9);
      var negH = hasNeg ? 30 : 0;
      var zeroY = cBase - negH;
      var posMax = niceCeil(Math.max(maxRev, maxProf, 1) * 1.08);
      var mMax = niceCeil(Math.max(1, posM) * 1.1);
      var mMin = negM < -1e-9 ? Math.abs(negM) * 1.1 : 0;
      var yBar = function (v6) { if (v6 >= 0) return zeroY - (v6 / posMax) * (zeroY - (cTop + 10)); return zeroY + (Math.min(-v6, posMax) / posMax) * (cBase - zeroY); };
      var yM = function (m6) { if (m6 >= 0) return zeroY - (m6 / mMax) * (zeroY - (cTop + 10)); return zeroY + (mMin > 0 ? Math.min(-m6, mMin) / mMin : 0) * (cBase - zeroY); };
      [0, 0.5, 1].forEach(function (r1) {
        var gy3 = zeroY - r1 * (zeroY - (cTop + 10));
        g.strokeStyle = r1 === 0 ? 'rgba(255,255,255,.22)' : 'rgba(255,255,255,.10)'; g.lineWidth = 1.4;
        g.save(); if (r1 > 0) g.setLineDash([4, 5]); g.beginPath(); g.moveTo(px0, Math.round(gy3) + 0.5); g.lineTo(px1, Math.round(gy3) + 0.5); g.stroke(); g.restore();
        g.textAlign = 'right'; g.fillStyle = '#8e9bb0'; g.font = '750 13.5px ' + FONT;
        g.fillText(r1 === 0 ? '0' : fmtFinAmt(r1 * posMax, m.market), px0 - 8, gy3 + 1);
        g.textAlign = 'left'; g.fillStyle = 'rgba(95,224,176,.92)'; g.font = '750 13.5px ' + FONT;
        g.fillText(fmtAxisPct(r1 * mMax), px1 + 8, gy3 + 1);
      });
      if (hasNeg && mMin > 0) { g.textAlign = 'left'; g.fillStyle = 'rgba(95,224,176,.75)'; g.font = '750 12.5px ' + FONT; g.fillText('-' + fmtAxisPct(mMin), px1 + 8, cBase - 1); }
      /* 막대 (매출액 파랑 · 영업이익 골드/적자 빨강 · (E) 반투명+점선) */
      var slotT = pW2 / tn2;
      var bwT = Math.min(28, Math.max(12, slotT * 0.2));
      var gapT = 5;
      var bLab = [];
      var cxs = [];
      var drawBar = function (bc, val, col, isEst, mk) {
        if (!isNum(val)) return;
        var y0 = zeroY, y1 = yBar(val);
        var top = Math.min(y0, y1), h = Math.max(3, Math.abs(y1 - y0));
        if (isEst) {
          g.save(); g.globalAlpha = 0.42; g.fillStyle = col; roundRect(g, bc - bwT / 2, top, bwT, h, 4); g.fill(); g.restore();
          g.save(); g.strokeStyle = col; g.lineWidth = 1.6; g.setLineDash([4, 3]); roundRect(g, bc - bwT / 2 + 0.5, top + 0.5, bwT - 1, Math.max(2, h - 1), 4); g.stroke(); g.restore();
        } else {
          g.fillStyle = col; roundRect(g, bc - bwT / 2, top, bwT, h, 4); g.fill();
        }
        bLab.push({ bc: bc, val: val, txt: fmtFinAmt(val, m.market), isEst: isEst, neg: val < 0, top: top, bottom: Math.max(y0, y1), mk: mk });
      };
      for (var ti = 0; ti < tn2; ti++) {
        var cxT = px0 + slotT * (ti + 0.5); cxs.push(cxT);
        var rv = revs[ti], pf = profs[ti], eT = !!tr[ti].est;
        drawBar(cxT - bwT / 2 - gapT / 2, rv, '#4f7cff', eT, 'rev');
        drawBar(cxT + bwT / 2 + gapT / 2, pf, pf < 0 ? '#e05263' : '#f0b90b', eT, 'pf');
      }
      /* 영업이익률(%) 꺾은선 — 매출>0 · 이익 유효 분기만 연결, 예상 구간은 점선 (막대 라벨보다 먼저 그려 라벨이 선 위에 오게) */
      var mPts = [];
      for (var mi = 0; mi < tn2; mi++) if (isNum(margins[mi])) mPts.push({ i: mi, x: cxs[mi], y: yM(margins[mi]), est: !!tr[mi].est, v: margins[mi] });
      g.strokeStyle = '#5fe0b0'; g.lineWidth = 2.8; g.lineJoin = 'round'; g.lineCap = 'round';
      for (var mp = 1; mp < mPts.length; mp++) {
        var a3 = mPts[mp - 1], b3 = mPts[mp];
        if (b3.i !== a3.i + 1) continue;
        g.save(); if (a3.est || b3.est) g.setLineDash([6, 5]); g.beginPath(); g.moveTo(a3.x, a3.y); g.lineTo(b3.x, b3.y); g.stroke(); g.restore();
      }
      mPts.forEach(function (pt) {
        g.beginPath(); g.arc(pt.x, pt.y, 4.8, 0, Math.PI * 2);
        if (pt.est) { g.fillStyle = '#111c30'; g.fill(); g.strokeStyle = '#5fe0b0'; g.lineWidth = 2.2; g.stroke(); }
        else { g.fillStyle = '#5fe0b0'; g.fill(); g.strokeStyle = '#0d1424'; g.lineWidth = 1.6; g.stroke(); }
      });
      /* 막대 라벨 — 사긴 라벨·꺾은선 점과 겹치면 위로 올림 + 어두운 테두리(halo)로 가독성 확보 */
      var revLabs = [];
      bLab.forEach(function (lb) { if (lb.mk === 'rev') { lb.ly = lb.neg ? lb.bottom + 15 : lb.top - 13; revLabs.push(lb); } });
      bLab.forEach(function (lb) {
        if (lb.mk !== 'pf') return;
        lb.ly = lb.neg ? lb.bottom + 15 : lb.top - 13;
        var sib = revLabs.filter(function (x2) { return Math.abs(x2.bc - lb.bc) < 42; })[0];
        if (sib && Math.abs(sib.ly - lb.ly) < 18) lb.ly = Math.min(sib.ly, lb.ly) - 18;
      });
      bLab.forEach(function (lb) {
        g.font = (lb.mk === 'rev' ? '800 14px ' : '850 14px ') + FONT;
        var tw2 = g.measureText(lb.txt).width;
        for (var tries = 0; tries < 3; tries++) {
          var hitP = mPts.filter(function (pt) { return Math.abs(pt.x - lb.bc) < tw2 / 2 + 9 && Math.abs(pt.y - lb.ly) < 17; })[0];
          if (!hitP) break;
          lb.ly = hitP.y - 19;
        }
        var txx = Math.max(px0 + tw2 / 2, Math.min(px1 - tw2 / 2, lb.bc));
        g.textAlign = 'center';
        g.lineJoin = 'round'; g.lineWidth = 5; g.strokeStyle = 'rgba(13,20,36,.92)';
        g.strokeText(lb.txt, txx, lb.ly);
        g.fillStyle = lb.mk === 'rev' ? (lb.isEst ? 'rgba(243,217,154,.95)' : '#cfe0ff') : (lb.neg ? '#ffb0b8' : (lb.isEst ? 'rgba(243,217,154,.95)' : '#ffe7b0'));
        g.fillText(lb.txt, txx, lb.ly);
      });
      /* X축 날짜 + 영업이익률 % 값 행 */
      var xRow = cBase + (hasNeg ? 34 : 20), mRow = xRow + 21;
      for (var xi = 0; xi < tn2; xi++) {
        var tr2 = tr[xi], eX = !!tr2.est;
        g.textAlign = 'center'; g.font = '750 14px ' + FONT; g.fillStyle = eX ? gold2 : '#8e9bb0';
        g.fillText((eX ? '(E) ' : '') + String(tr2.title || '').replace(/^\d{4}\./, ''), cxs[xi], xRow);
        g.font = '800 13.5px ' + FONT;
        if (isNum(margins[xi])) { g.fillStyle = eX ? 'rgba(243,217,154,.92)' : '#5fe0b0'; g.fillText(margins[xi].toFixed(1) + '%' + (eX ? '(E)' : ''), cxs[xi], mRow); }
        else { g.fillStyle = '#5c677a'; g.fillText('–', cxs[xi], mRow); }
      }
      g.textAlign = 'left';
      y = mRow + 22;
    }

    /* ── ⑩ 📰 최근 주요 뉴스 (2줄) ── */
    if (L.news && L.news.length) {
      hline(y + 4); secHead(y + 36, '📰', '최근 주요 뉴스', '');
      var ny2 = y + 68;
      L.news.forEach(function (n) {
        g.textAlign = 'left'; g.fillStyle = gold; g.font = '900 18px ' + FONT; g.fillText('•', x0, ny2);
        fitFont(g, n.title, 700, 18, innerW - 30); g.fillStyle = tx; g.fillText(n.title, x0 + 22, ny2);
        g.fillStyle = '#7b8799'; g.font = '650 14px ' + FONT; g.fillText(n.src + (n.ago ? ' · ' + n.ago : ''), x0 + 22, ny2 + 22);
        ny2 += 56;
      });
      y = ny2 - 12;
    }
    return y + 6;
  }
  function buildShareCanvas(m, opts) {
    if (!DOC) return null;
    opts = opts || {};
    var W = 1080;
    var L = shareLines(m, opts);
    /* 1) 측정 패스 — 본문을 임시 캔버스에 한 번 그려 내용 하단을 잡고 높이를 정한다(가변 높이) */
    var probe = DOC.createElement('canvas').getContext('2d');
    var py = drawShareContent(probe, L, m);
    var footDiv = py + 12;
    var dueY = footDiv + 38;      /* 기준 줄 (17px) */
    var urlY = dueY + 38;         /* marketlive.kr (27px) */
    var srchY = urlY + 40;        /* 검색 줄 (19px) — 이모지 높이까지 여유 */
    var H = Math.max(1350, Math.ceil((srchY + 78) / 10) * 10);
    var cv = DOC.createElement('canvas'); cv.width = W; cv.height = H;
    var g = cv.getContext('2d');
    /* 2) 배경 — 네이비 쿨 다크 + 샴페인 골드 포인트 (다른 캡처 카드와 동일) */
    var bg = g.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, '#0d1424'); bg.addColorStop(.55, '#111c30'); bg.addColorStop(1, '#0c1322');
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    var gl = g.createRadialGradient(W - 30, 10, 10, W - 30, 10, 640);
    gl.addColorStop(0, 'rgba(212,175,95,.16)'); gl.addColorStop(1, 'rgba(212,175,95,0)');
    g.fillStyle = gl; g.fillRect(0, 0, W, H);
    g.strokeStyle = 'rgba(212,175,95,.55)'; g.lineWidth = 2.4; roundRect(g, 20, 20, W - 40, H - 40, 40); g.stroke();
    g.strokeStyle = 'rgba(232,200,122,.16)'; g.lineWidth = 1.4; roundRect(g, 32, 32, W - 64, H - 64, 32); g.stroke();
    /* 3) 본문 다시 그리기 */
    drawShareContent(g, L, m);
    /* 4) 푸터 — 기준 줄 → +38 → marketlive.kr → +34 → 검색 줄 → +34 여백 (겹침 0) */
    g.strokeStyle = 'rgba(255,255,255,.10)'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(72, Math.round(footDiv) + 0.5); g.lineTo(W - 72, Math.round(footDiv) + 0.5); g.stroke();
    g.textBaseline = 'middle'; g.textAlign = 'center';
    fitFont(g, L.due, 700, 17, W - 180); g.fillStyle = '#8e9bb0'; g.fillText(L.due, W / 2, dueY);
    g.font = '900 27px ' + FONT; g.fillStyle = '#e8c87a'; g.fillText(L.foot1, W / 2, urlY);
    g.font = '800 19px ' + FONT; g.fillStyle = '#e3c47e'; g.fillText(L.foot2, W / 2, srchY);
    try {
      cv.__mlShare = {
        w: W, h: H, dueY: dueY, urlY: urlY, srchY: srchY, py: py, due: L.due,
        hasScore: !!(L.tech && L.tech.score), score: L.tech && L.tech.score ? L.tech.score.total : null,
        cats: L.tech && L.tech.score ? L.tech.score.cats.map(function (c) { return c.label + ' ' + c.score; }) : [],
        verdict: L.tech ? (SHARE_VD[L.tech.verdictIdx] || SHARE_VD[2]).ko : '', buys: L.tech ? L.tech.buys : 0, sells: L.tech ? L.tech.sells : 0, neut: L.tech ? L.tech.neut : 0,
        comment: L.comment.map(function (c) { return c.k + ': ' + c.text; }), pros: L.pros.length, risks: L.risks.length, news: L.news.length,
        flow: !!L.flow, short: !!L.short, fin: L.fin.length, trend: L.trend.length, w52: !!L.w52, target: !!L.target,
        /* v4.12.75 · 검수용 메타 — 30일 줄그래프 · 누적 공매도 거래 · 2중 막대 · 재무 4칸 */
        healthN: (L.health || []).length, health: (L.health || []).map(function (h) { return h.label + ' ' + h.txt; }),
        shortN: L.short && L.short.bars ? L.short.bars.length : 0, shortAvgN: L.short ? L.short.avgN : NaN,
        shortCum: L.short && L.short.cum ? { qty: L.short.cum.qtyTxt, se: L.short.cum.seTxt, rlim: L.short.cum.rlimTxt, avg: L.short.cum.avgTxt } : null,
        trendN: L.trend.length, trendProfitKey: L.profitKey || '',
        trendProfitBars: L.trend.filter(function (t) { return isNum(t.profit); }).length,
        trendMarginPts: L.trend.filter(function (t) { return isNum(t.rev) && t.rev > 0 && isNum(t.profit); }).length
      };
    } catch (_) {}
    return cv;
  }
  /* v4.12.74 · 커스텀 #mlbrShareBd 폐기 → 기존 공통 캡처 모달(#capModal · openCapModal)로 완전 통일
     (공유하기 / 이미지 복사 / 이미지 저장 3버튼 · 이미지 저장은 <a download> 직접 다운로드) */
  function openShare(m, opts) {
    if (!DOC || !m) return null;
    opts = opts || {};
    var cv = buildShareCanvas(m, opts);
    if (!cv) return null;
    var nm = 'market-live-brief-' + (m.symbol || 'stock') + '.png';
    var text = (root.ML ? root.ML.brand() : '마켓라이브') + ' · ' + m.name + ' (' + m.symbol + ') · 종목 AI 분석 · ' + m.basisTxt + '\n' + (root.CAP_SITE || 'marketlive.kr');
    try {
      if (typeof root.openCapModal === 'function') {
        root.openCapModal(null, nm, text, cv);
        return cv;
      }
    } catch (e) { try { console.error('mlbr openShare', e); } catch (_) {} }
    return cv;
  }
  /* ───────────────────────── 마운트 ───────────────────────── */
  function mount(container, item, ctx) {
    if (!DOC || !container) return null;
    injectCss();
    ctx = ctx || {};
    var model = buildBrief(item, ctx);
    container.classList.add('mlbr');
    container.__mlbrModel = model;
    container.__mlbrCtx = ctx;
    container.innerHTML = renderHtml(model);
    var oldHandler = container.__mlbrHandler;
    if (oldHandler) container.removeEventListener('click', oldHandler);
    var handler = function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      var finBtn = t.closest('[data-mlbr-fin]');
      if (finBtn) {
        var tab = finBtn.getAttribute('data-mlbr-fin') === 'financials' ? 'quarter' : 'annual';
        if (typeof ctx.onOpenFinancials === 'function') { try { ctx.onOpenFinancials(item, tab); return; } catch (_) {} }
        if (root.MLCompanyInfo) {
          if (ctx.company) root.MLCompanyInfo.openModal(ctx.company, { tab: tab, price: model.price });
          else root.MLCompanyInfo.openModal(item, { tab: tab, quote: ctx.quote || null });
        }
        return;
      }
      if (t.closest('[data-mlbr-copy]')) {
        copySummary(model).then(function (ok) { toast(ok ? '종목 AI 분석 요약을 복사했어요' : '복사가 안 됐어요'); });
        return;
      }
      if (t.closest('[data-mlbr-share]')) {
        /* v4.12.74 · AI 분석 탭의 📐 기술적 요약 · 🎯 100점 채점표(host.__mlbrTech)를 공유 카드에 그대로 넘긴다 */
        openShare(model, { tech: container.__mlbrTech || null, ctx: ctx });
        return;
      }
    };
    container.addEventListener('click', handler);
    container.__mlbrHandler = handler;
    return model;
  }

  /* v4.12.64 · 헤더와 같은 라이브 시세로 AI 카드의 현재가·등락률·목표가 괴리율만 즉시 패치 (재렌더 없이 DOM 두 곳만) */
  function syncQuote(container, item, q) {
    if (!container || !q) return false;
    var m = container.__mlbrModel;
    if (!m) return false;
    var p = num(q.p); if (!isNum(p)) return false;
    var pc = num(q.pc); if (!isNum(pc)) pc = m.pc;
    var c = num(q.c);
    if (isNum(m.price) && Math.abs(m.price - p) < 1e-9 && (m.pc === pc || (isNum(m.pc) && Math.abs(m.pc - pc) < 1e-9))) return false;
    m.price = p; m.pc = pc; if (isNum(c)) m.c = c;
    var node = container.querySelector('.mlbr-px');
    if (node) node.outerHTML = pxHtml(m);
    var upEl = container.querySelector('[data-mlbr-up]');
    if (upEl && m.consensus && isNum(m.consensus.targetMean) && p > 0) upEl.textContent = '현재가 대비 ' + fmtPct(pctChange(m.consensus.targetMean, p));
    return true;
  }

  var api = {
    version: VERSION,
    buildBrief: buildBrief,
    renderHtml: renderHtml,
    mount: mount,
    syncQuote: syncQuote,
    summaryText: summaryText,
    copySummary: copySummary,
    buildShareCanvas: buildShareCanvas,
    shareLines: shareLines,
    openShare: openShare,
    _test: { pctChange: pctChange, pickFin: pickFin, quarterYoY: quarterYoY, buildChecks: buildChecks, fmtEok: fmtEok, fmtFinAmt: fmtFinAmt, latestCols: latestCols }
  };
  return api;
});

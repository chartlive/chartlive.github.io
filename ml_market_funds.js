/*! ml_market_funds.js — 마켓라이브 v4.12.97 『🌡️ 증시 체온계 4칸』 독립 모듈 v1.0.0
 * ─ 홈 「증시 체온계」: ① 투자자 예탁금 ② 신용융자 잔고(코스피/코스닥 미니 바) ③ 미수금·반대매매(비중 %) ④ CMA 잔고
 * ─ 데이터: GET {proxyBase}/kr/market-funds  (Cloudflare Worker 패치안 worker_kr_funds_patch.md)
 *           └ 공공데이터포털 금융위원회_금융투자협회종합통계정보 3종 · 0원 · 공공누리 제1유형(출처 표시)
 * ─ 0 의존성 · 외부 요청은 워커 1곳뿐 · 기존 파일 수정 0 · 모든 클래스 mlmf- 접두사
 * ─ 공개 API: window.MLMarketFunds
 *     configure({ proxyBase, path, ttlMs, cacheKey })
 *     fetchFunds({ force, fetchImpl, proxyBase }) → Promise<raw>
 *     buildModel(raw) → model           (워커 응답 / sample_kofia_60d.json 둘 다 정규화)
 *     mount(container, opts) → ctrl { refresh, destroy, open, close, getModel, state }
 *     openModal(key, opts) / closeModal()
 *     paintChart(canvas, o) → geo
 *     fmt: moneyParts · fmtMoney · fmtSignedEon · fmtPct · fmtWonShort · delta
 *     _test: { ... }  (단위 테스트용 내부 함수)
 *
 * ─ model 형태
 *   { ok, date:'2026-12-23', basDt, prevDate, dateLabel:'12.23', weekday:'수', count:60,
 *     provider, license, updateRule, stale,
 *     dates:['2026-09-29',...], days:[normDay...],
 *     cards:{ deposit:{v,prev,chg,pct,...}, credit:{v,kospi,kosdaq,kospiPct,kosdaqPct,...},
 *             unpaid:{v,oppsAmt,oppsPct,hot,...}, cma:{v,personal,corp,...} } }
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(root);
  else root.MLMarketFunds = factory(root);
})(typeof globalThis !== 'undefined' ? globalThis : this, function (root) {
  'use strict';

  var VERSION = '1.0.0';
  var CFG = {
    proxyBase: 'https://chartlive-proxy.chartlive.workers.dev',
    path: '/kr/market-funds',
    ttlMs: 30 * 60 * 1000,             /* 브라우저 localStorage 캐시 30분 (워커 Edge 캐시는 6시간) */
    cacheKey: 'ml_market_funds_v1'
  };
  var DOC = (typeof document !== 'undefined') ? document : null;
  var FONT = '"Pretendard Variable",Pretendard,-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif';
  var memCache = null;                  /* { t, d: raw } */
  var LAST = null;                      /* 마지막 mount 상태 (openModal 이 사용) */
  var MODAL = null;                     /* 열려 있는 모달 상태 */

  var SOURCE_LINE = '출처 금융위원회 · 금융투자협회 (공공누리 제1유형) · 영업일 익일 13시 갱신';

  /* ═══════════════════════════ 유틸 ═══════════════════════════ */

  function isNum(v) { return typeof v === 'number' && Number.isFinite(v); }
  function toNum(v) {
    if (typeof v === 'number') return Number.isFinite(v) ? v : null;
    if (typeof v === 'string' && v.trim() !== '') { var n = Number(v.replace(/,/g, '')); return Number.isFinite(n) ? n : null; }
    return null;
  }
  function pickNum(obj, keys) {
    if (!obj) return null;
    for (var i = 0; i < keys.length; i++) {
      var v = toNum(obj[keys[i]]);
      if (v != null) return v;
    }
    return null;
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return c === '&' ? '&amp;' : c === '<' ? '&lt;' : c === '>' ? '&gt;' : c === '"' ? '&quot;' : '&#39;';
    });
  }
  function comma(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function clamp(v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function dash(ymd) { var s = String(ymd || ''); return /^\d{8}$/.test(s) ? s.slice(0, 4) + '-' + s.slice(4, 6) + '-' + s.slice(6, 8) : ''; }
  function weekdayKo(date) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(date || ''));
    if (!m) return '';
    var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).getUTCDay();
    return ['일', '월', '화', '수', '목', '금', '토'][d];
  }
  function dateLabel(date) { var m = /^\d{4}-(\d{2})-(\d{2})$/.exec(String(date || '')); return m ? m[1] + '.' + m[2] : ''; }
  function dateSlash(date) { var m = /^\d{4}-(\d{2})-(\d{2})$/.exec(String(date || '')); return m ? m[1] + '/' + m[2] : ''; }

  /* ── 금액 포맷 (원 입력 → 조/억) ── */

  /* 큰 금액을 { text, unit } 으로: 88.06조 · 8,605억 · 35억 */
  function moneyParts(won) {
    if (!isNum(won)) return { text: '–', unit: '' };
    var a = Math.abs(won), sign = won < 0 ? '-' : '';
    if (a >= 1e12) return { text: sign + (a / 1e12).toFixed(2), unit: '조' };
    if (a >= 1e8) return { text: sign + comma(a / 1e8), unit: '억' };
    if (a >= 1e4) return { text: sign + comma(a / 1e4), unit: '만' };
    return { text: sign + comma(a), unit: '원' };
  }
  function fmtMoney(won) { var p = moneyParts(won); return p.text + (p.unit ? p.unit : ''); }

  /* 전일 대비 금액 — 부호 없이 크기만(화살표는 UI가 붙인다): 5,175억 · 1,014억 · 2.01조 */
  function fmtSignedEon(chg) {
    if (!isNum(chg)) return '–';
    var a = Math.abs(chg);
    if (a === 0) return '0';
    if (a >= 1e12) return (a / 1e12).toFixed(2) + '조';
    if (a >= 1e8) {
      var e = a / 1e8;
      return (e >= 100 ? comma(e) : String(Math.round(e * 10) / 10)) + '억';
    }
    if (a >= 1e4) return comma(a / 1e4) + '만';
    return comma(a) + '원';
  }
  /* 증감률: +0.39% / -0.58% / 0.00% */
  function fmtPct(pct) {
    if (!isNum(pct)) return '';
    if (pct === 0) return '0.00%';
    return (pct > 0 ? '+' : '-') + Math.abs(pct).toFixed(2) + '%';
  }
  /* 표·축용 짧은 금액: 26.04조 · 8,605억 · 0.4% */
  function fmtWonShort(won) {
    if (!isNum(won)) return '–';
    var a = Math.abs(won);
    if (a >= 1e12) return (won / 1e12).toFixed(2) + '조';
    if (a >= 1e8) return comma(won / 1e8) + '억';
    if (a >= 1e4) return comma(won / 1e4) + '만';
    return comma(won) + '원';
  }
  function fmtPctShort(v) { return isNum(v) ? (Math.round(v * 10) / 10).toFixed(1) + '%' : '–'; }
  /* 카드 보조줄용 초간단: 조 단위는 소수 1자리(90.3조), 억 단위는 정수 */
  function fmtWonShort1(won) {
    if (!isNum(won)) return '–';
    var a = Math.abs(won);
    if (a >= 1e12) return (won / 1e12).toFixed(1) + '조';
    return fmtWonShort(won);
  }

  /* 전일 대비 — {v, prev, chg, pct} (0으로 나누기 금지 · 없으면 null) */
  function delta(cur, prev) {
    var v = isNum(cur) ? cur : null;
    var p = isNum(prev) ? prev : null;
    var chg = (v != null && p != null) ? v - p : null;
    var pct = (chg != null && p !== 0) ? Math.round((chg / p) * 10000) / 100 : null;
    return { v: v, prev: p, chg: chg, pct: pct };
  }

  /* CMA 원본 행 합산 — '합계' 행은 유형별 합과 같아 빼고 합산(2배 중복 방지). 워커 kofiaCmaAggregate 와 같은 규칙. */
  function aggregateCmaRows(rows) {
    var out = { total: null, personal: null, corp: null, typeRows: 0, totalRows: 0 };
    if (!Array.isArray(rows) || !rows.length) return out;
    var t = 0, p = 0, c = 0, hasP = false, hasC = false;
    for (var i = 0; i < rows.length; i++) {
      var x = rows[i] || {};
      var kind = String(x.mngInvTgt == null ? '' : x.mngInvTgt).trim();
      var v = toNum(x.actBal);
      if (v == null) continue;
      if (kind === '합계') { out.totalRows++; continue; }
      out.typeRows++;
      t += v;
      var inv = String(x.invrCtg == null ? '' : x.invrCtg).trim();
      if (inv === '개인') { p += v; hasP = true; }
      else if (inv === '기관') { c += v; hasC = true; }
    }
    if (out.typeRows > 0) { out.total = t; out.personal = hasP ? p : null; out.corp = hasC ? c : null; return out; }
    if (out.totalRows > 0) {
      for (var j = 0; j < rows.length; j++) {
        var y = rows[j] || {};
        if (String(y.mngInvTgt || '').trim() !== '합계') continue;
        var vv = toNum(y.actBal); if (vv == null) continue;
        t += vv;
        var inv2 = String(y.invrCtg || '').trim();
        if (inv2 === '개인') { p += vv; hasP = true; }
        else if (inv2 === '기관') { c += vv; hasC = true; }
      }
      out.total = t; out.personal = hasP ? p : null; out.corp = hasC ? c : null;
    }
    return out;
  }

  /* 하루치 정규화 — 워커 응답(deposit·credit·kospi…)과 원본 스냅샷(invrDpsgAmt·crdTrFingWhl…) 둘 다 지원 */
  function normDay(d) {
    d = d || {};
    return {
      basDt: String(d.basDt || ''),
      date: d.date || dash(d.basDt),
      deposit: pickNum(d, ['deposit', 'invrDpsgAmt']),
      derivDeposit: pickNum(d, ['derivDeposit', 'onbdDrvPrdTrRcAdvAmt']),
      rpBal: pickNum(d, ['rpBal', 'toCstRpchCndBndSlgBal']),
      unpaid: pickNum(d, ['unpaid', 'brkTrdUcolMny']),
      oppsAmt: pickNum(d, ['oppsAmt', 'brkTrdUcolMnyVsOppsTrdAmt']),
      oppsPct: pickNum(d, ['oppsPct', 'ucolMnyVsOppsTrdRlImpt']),
      credit: pickNum(d, ['credit', 'crdTrFingWhl']),
      kospi: pickNum(d, ['kospi', 'crdTrFingScrs']),
      kosdaq: pickNum(d, ['kosdaq', 'crdTrFingKosdaq']),
      loan: pickNum(d, ['loan', 'crdTrLndrWhl']),
      dpsgScrt: pickNum(d, ['dpsgScrt', 'dpsgScrtMogFing']),
      cma: pickNum(d, ['cma', 'cmaTotal']),
      cmaPersonal: pickNum(d, ['cmaPersonal']),
      cmaCorp: pickNum(d, ['cmaCorp'])
    };
  }

  function seriesOf(days, key) {
    var out = new Array(days.length);
    for (var i = 0; i < days.length; i++) {
      var v = days[i] ? days[i][key] : null;
      out[i] = isNum(v) ? v : null;
    }
    return out;
  }

  /* 모달 세그먼트 정의 — 카드별로 볼 수 있는 추이 */
  var CARD_DEFS = {
    deposit: {
      key: 'deposit', idx: 0, icon: '💰', title: '투자자 예탁금', short: '예탁금',
      segments: [{ key: 'deposit', label: '예탁금', unit: 'won', color: '#f0b90b' }],
      table: [{ key: 'deposit', label: '예탁금', fmt: 'won' }],
      deltaCol: true
    },
    credit: {
      key: 'credit', idx: 1, icon: '💳', title: '신용융자 잔고', short: '신용융자',
      segments: [
        { key: 'credit', label: '전체', unit: 'won', color: '#4f7cff' },
        { key: 'kospi', label: '코스피', unit: 'won', color: '#f0b90b' },
        { key: 'kosdaq', label: '코스닥', unit: 'won', color: '#2dd4bf' }
      ],
      table: [
        { key: 'credit', label: '전체', fmt: 'won' },
        { key: 'kospi', label: '코스피', fmt: 'won' },
        { key: 'kosdaq', label: '코스닥', fmt: 'won' }
      ]
    },
    unpaid: {
      key: 'unpaid', idx: 2, icon: '⚠️', title: '미수금 · 반대매매', short: '미수금',
      segments: [
        { key: 'unpaid', label: '미수금', unit: 'won', color: '#f0b90b' },
        { key: 'oppsAmt', label: '반대매매', unit: 'won', color: '#ff6b6b' },
        { key: 'oppsPct', label: '비중(%)', unit: 'pct', color: '#a78bfa' }
      ],
      table: [
        { key: 'unpaid', label: '미수금', fmt: 'won' },
        { key: 'oppsAmt', label: '반대매매', fmt: 'won' },
        { key: 'oppsPct', label: '비중', fmt: 'pct' }
      ]
    },
    cma: {
      key: 'cma', idx: 3, icon: '🏦', title: 'CMA 잔고', short: 'CMA',
      segments: [
        { key: 'cma', label: '전체', unit: 'won', color: '#2dd4bf' },
        { key: 'cmaPersonal', label: '개인', unit: 'won', color: '#f0b90b' },
        { key: 'cmaCorp', label: '기관', unit: 'won', color: '#a78bfa' }
      ],
      table: [
        { key: 'cma', label: 'CMA', fmt: 'won' },
        { key: 'cmaPersonal', label: '개인', fmt: 'won' },
        { key: 'cmaCorp', label: '기관', fmt: 'won' }
      ]
    }
  };
  var CARD_KEYS = ['deposit', 'credit', 'unpaid', 'cma'];

  /* 워커 응답 또는 sample_kofia_60d.json → model */
  function buildModel(raw) {
    if (!raw || typeof raw !== 'object') return { ok: false, error: '빈 응답' };
    if (raw.ok === false) return { ok: false, error: String(raw.error || '데이터 없음') };

    var rawDays = Array.isArray(raw.days) ? raw.days : [];
    var days = [];
    for (var i = 0; i < rawDays.length; i++) {
      var nd = normDay(rawDays[i]);
      if (/^\d{4}-\d{2}-\d{2}$/.test(nd.date)) days.push(nd);
    }
    days.sort(function (a, b) { return a.date < b.date ? -1 : (a.date > b.date ? 1 : 0); });
    /* 같은 날짜 중복은 마지막 것만 */
    var uniq = [];
    for (var j = 0; j < days.length; j++) {
      if (uniq.length && uniq[uniq.length - 1].date === days[j].date) uniq[uniq.length - 1] = days[j];
      else uniq.push(days[j]);
    }
    days = uniq;
    if (!days.length) return { ok: false, error: '날짜가 없어요' };

    var n = days.length;
    var last = days[n - 1];
    var prev = n > 1 ? days[n - 2] : null;
    var P = function (k) { return prev ? prev[k] : null; };

    var dep = delta(last.deposit, P('deposit'));
    var crd = delta(last.credit, P('credit'));
    var unp = delta(last.unpaid, P('unpaid'));
    var cma = delta(last.cma, P('cma'));

    var meta = (raw.meta && typeof raw.meta === 'object') ? raw.meta : {};
    var provider = raw.provider || (meta.provider ? String(meta.provider).split('(')[0].trim() : '') || '금융위원회 · 금융투자협회';
    var licenseRaw = raw.license || meta.license || '공공누리 제1유형';
    var license = String(licenseRaw).replace(/\s*\(.*$/, '');

    var model = {
      ok: true,
      date: last.date, basDt: last.basDt || '',
      prevDate: prev ? prev.date : '',
      dateLabel: dateLabel(last.date), weekday: weekdayKo(last.date),
      count: n,
      provider: provider, license: license,
      updateRule: raw.updateRule || '영업일 익일 13시 갱신',
      stale: !!raw.stale,
      dates: days.map(function (d) { return d.date; }),
      days: days,
      cards: {
        deposit: {
          key: 'deposit', v: dep.v, prev: dep.prev, chg: dep.chg, pct: dep.pct,
          series: seriesOf(days, 'deposit'),
          avg20: avgOf(seriesOf(days, 'deposit'), 20)
        },
        credit: {
          key: 'credit', v: crd.v, prev: crd.prev, chg: crd.chg, pct: crd.pct,
          kospi: last.kospi, kosdaq: last.kosdaq,
          kospiPct: (isNum(last.kospi) && isNum(last.credit) && last.credit > 0) ? Math.round(last.kospi / last.credit * 1000) / 10 : null,
          kosdaqPct: (isNum(last.kosdaq) && isNum(last.credit) && last.credit > 0) ? Math.round(last.kosdaq / last.credit * 1000) / 10 : null,
          loan: last.loan, dpsgScrt: last.dpsgScrt,
          series: seriesOf(days, 'credit'),
          kospiSeries: seriesOf(days, 'kospi'),
          kosdaqSeries: seriesOf(days, 'kosdaq')
        },
        unpaid: {
          key: 'unpaid', v: unp.v, prev: unp.prev, chg: unp.chg, pct: unp.pct,
          oppsAmt: last.oppsAmt, oppsPct: last.oppsPct,
          oppsPrev: P('oppsAmt'),
          oppsChg: (isNum(last.oppsAmt) && isNum(P('oppsAmt'))) ? last.oppsAmt - P('oppsAmt') : null,
          oppsPctPrev: P('oppsPct'),
          hot: isNum(last.oppsPct) && last.oppsPct >= 1,
          series: seriesOf(days, 'unpaid'),
          oppsSeries: seriesOf(days, 'oppsAmt'),
          pctSeries: seriesOf(days, 'oppsPct')
        },
        cma: {
          key: 'cma', v: cma.v, prev: cma.prev, chg: cma.chg, pct: cma.pct,
          personal: last.cmaPersonal, corp: last.cmaCorp,
          series: seriesOf(days, 'cma'),
          personalSeries: seriesOf(days, 'cmaPersonal'),
          corpSeries: seriesOf(days, 'cmaCorp')
        }
      }
    };
    return model;
  }
  function avgOf(arr, days) {
    var s = 0, c = 0;
    for (var i = Math.max(0, arr.length - days); i < arr.length; i++) {
      if (isNum(arr[i])) { s += arr[i]; c++; }
    }
    return c ? s / c : null;
  }

  /* ═══════════════════════════ 데이터 요청 ═══════════════════════════ */

  function lsGet(key) {
    try { if (root.localStorage) { var s = root.localStorage.getItem(key); return s ? JSON.parse(s) : null; } } catch (_) {}
    return null;
  }
  function lsSet(key, val) {
    try { if (root.localStorage) root.localStorage.setItem(key, JSON.stringify(val)); } catch (_) {}
  }

  function fetchFunds(opts) {
    opts = opts || {};
    var now = Date.now();
    var cacheKey = opts.cacheKey || CFG.cacheKey;
    var ttl = (opts.ttlMs != null) ? opts.ttlMs : CFG.ttlMs;
    var fi = opts.fetchImpl || (typeof fetch === 'function' ? fetch : null);

    if (!opts.force) {
      if (memCache && now - memCache.t < ttl) return Promise.resolve(memCache.d);
      var c = lsGet(cacheKey);
      if (c && c.t && c.d && (now - c.t < ttl) && c.d.ok !== false) { memCache = c; return Promise.resolve(c.d); }
    }
    if (!fi) return Promise.reject(new Error('fetch unavailable'));

    var url = String(opts.proxyBase || CFG.proxyBase).replace(/\/+$/, '') + CFG.path;
    return Promise.resolve().then(function () { return fi(url, { headers: { accept: 'application/json' } }); })
      .then(function (res) {
        if (!res || !(res.ok || res.status === 200)) throw new Error('HTTP ' + (res && res.status));
        return res.json();
      })
      .then(function (json) {
        if (!json || json.ok === false) throw new Error((json && json.error) || '증시 자금 응답 오류');
        memCache = { t: Date.now(), d: json };
        lsSet(cacheKey, memCache);
        return json;
      });
  }

  /* ═══════════════════════════ HTML 렌더 (순수 문자열) ═══════════════════════════ */

  function deltaUi(chg, pct) {
    if (!isNum(chg)) return { cls: 'flat', arrow: '', text: '–', pctTxt: '' };
    if (chg > 0) return { cls: 'up', arrow: '▲', text: fmtSignedEon(chg), pctTxt: fmtPct(pct) };
    if (chg < 0) return { cls: 'down', arrow: '▼', text: fmtSignedEon(chg), pctTxt: fmtPct(pct) };
    return { cls: 'flat', arrow: '', text: '보합', pctTxt: '' };
  }

  function renderSkeleton() {
    var cells = '';
    for (var i = 0; i < 4; i++) {
      cells += '<div class="mlmf-skel-card" aria-hidden="true"><span class="mlmf-sk s1"></span><span class="mlmf-sk s2"></span><span class="mlmf-sk s3"></span></div>';
    }
    return '<div class="mlmf" data-state="loading">'
      + '<div class="mlmf-head"><span class="mlmf-head-ic" aria-hidden="true">🌡️</span><h3 class="mlmf-title">증시 체온계</h3></div>'
      + '<div class="mlmf-grid" aria-busy="true">' + cells + '</div>'
      + '</div>';
  }

  function helpBoxHtml() {
    return '<div class="mlmf-helpbox" hidden>'
      + '<b>증시 체온계</b>는 시장에 돈이 얼마나 있는지 4개 숫자로 보여줘요.<br>'
      + '· <b>예탁금</b> — 주식 사려고 증권계좌에 맡겨 둔 돈(증시 대기자금)<br>'
      + '· <b>신용융자</b> — 증권사에서 빌려서 주식 산 돈(빚투). 갑자기 늘면 과열 신호<br>'
      + '· <b>미수금·반대매매</b> — 못 낸 결제 대금과 강제로 팔아 버린 금액. 비중이 커지면 위험 신호<br>'
      + '· <b>CMA</b> — 하루만 맡겨도 이자를 주는 통장에 모인 돈<br>'
      + '카드를 누르면 최근 60영업일 그래프와 일별 숫자가 보여요.</div>';
  }

  function cardDeltaHtml(chg, pct) {
    var d = deltaUi(chg, pct);
    return '<span class="mlmf-c-d ' + d.cls + '">'
      + (d.arrow ? '<span class="ar" aria-hidden="true">' + d.arrow + '</span>' : '')
      + '<span>' + d.text + '</span>'
      + (d.pctTxt ? '<em>' + d.pctTxt + '</em>' : '')
      + '</span>';
  }

  function cardHtml(model, key) {
    var c = model.cards[key];
    var def = CARD_DEFS[key];
    if (!c) return '';
    var mp = moneyParts(c.v);
    var aria = def.title + ' ' + mp.text + mp.unit;
    var body = '';

    if (key === 'deposit') {
      var du = deltaUi(c.chg, c.pct);
      aria += ', 전일 대비 ' + (du.text === '보합' ? '보합' : (du.text + (du.cls === 'down' ? ' 감소' : du.cls === 'up' ? ' 증가' : '')));
      body = '<span class="mlmf-c-hd"><span class="mlmf-c-ic" aria-hidden="true">' + def.icon + '</span><span class="mlmf-c-tt">투자자 예탁금</span><span class="mlmf-c-more" aria-hidden="true">›</span></span>'
        + '<span class="mlmf-c-v"><b>' + mp.text + '</b><i>' + mp.unit + '</i></span>'
        + cardDeltaHtml(c.chg, c.pct)
        + '<span class="mlmf-c-sub">증시 대기자금</span>';
      return '<button type="button" class="mlmf-card" role="listitem" data-key="deposit" aria-haspopup="dialog" aria-label="' + esc(aria) + '">' + body + '</button>';
    }

    if (key === 'credit') {
      var cu = deltaUi(c.chg, c.pct);
      aria += ', 전일 대비 ' + (cu.text === '보합' ? '보합' : (cu.text + (cu.cls === 'down' ? ' 감소' : cu.cls === 'up' ? ' 증가' : '')))
        + ', 코스피 ' + fmtMoney(c.kospi) + ' 코스닥 ' + fmtMoney(c.kosdaq);
      var kp = isNum(c.kospiPct) ? clamp(c.kospiPct, 0, 100) : 50;
      var dp = Math.round((100 - kp) * 10) / 10;   /* 부동소수점 찌꺼기 방지(24.2999…% → 24.3%) */
      body = '<span class="mlmf-c-hd"><span class="mlmf-c-ic" aria-hidden="true">' + def.icon + '</span><span class="mlmf-c-tt">신용융자 잔고</span><span class="mlmf-c-more" aria-hidden="true">›</span></span>'
        + '<span class="mlmf-c-v"><b>' + mp.text + '</b><i>' + mp.unit + '</i></span>'
        + cardDeltaHtml(c.chg, c.pct)
        + '<span class="mlmf-mini">'
        + '<span class="mlmf-mini-bar" aria-hidden="true"><span class="k" style="width:' + kp + '%"></span><span class="d" style="width:' + dp + '%"></span></span>'
        + '<span class="mlmf-mini-lb"><span class="k">코스피 <b>' + esc(fmtMoney(c.kospi)) + '</b></span><span class="d">코스닥 <b>' + esc(fmtMoney(c.kosdaq)) + '</b></span></span>'
        + '</span>';
      return '<button type="button" class="mlmf-card" role="listitem" data-key="credit" aria-haspopup="dialog" aria-label="' + esc(aria) + '">' + body + '</button>';
    }

    if (key === 'unpaid') {
      var uu = deltaUi(c.chg, c.pct);
      aria += ', 반대매매 ' + fmtMoney(c.oppsAmt) + ', 비중 ' + fmtPctShort(c.oppsPct);
      body = '<span class="mlmf-c-hd"><span class="mlmf-c-ic" aria-hidden="true">' + def.icon + '</span><span class="mlmf-c-tt">미수금·반대매매</span><span class="mlmf-c-more" aria-hidden="true">›</span></span>'
        + '<span class="mlmf-c-v is-small"><b>' + mp.text + '</b><i>' + mp.unit + '</i></span>'
        + cardDeltaHtml(c.chg, c.pct)
        + '<span class="mlmf-c-sub' + (c.hot ? ' is-hot' : '') + '">반대 <b>' + esc(fmtMoney(c.oppsAmt)) + '</b> · 비중 <b>' + esc(fmtPctShort(c.oppsPct)) + '</b></span>';
      return '<button type="button" class="mlmf-card' + (c.hot ? ' is-warn' : '') + '" role="listitem" data-key="unpaid" aria-haspopup="dialog" aria-label="' + esc(aria) + '">' + body + '</button>';
    }

    /* cma */
    var mu = deltaUi(c.chg, c.pct);
    aria += ', 전일 대비 ' + (mu.text === '보합' ? '보합' : (mu.text + (mu.cls === 'down' ? ' 감소' : mu.cls === 'up' ? ' 증가' : '')))
      + ', 개인 ' + fmtMoney(c.personal) + ' 기관 ' + fmtMoney(c.corp);
    body = '<span class="mlmf-c-hd"><span class="mlmf-c-ic" aria-hidden="true">' + def.icon + '</span><span class="mlmf-c-tt">CMA 잔고</span><span class="mlmf-c-more" aria-hidden="true">›</span></span>'
      + '<span class="mlmf-c-v"><b>' + mp.text + '</b><i>' + mp.unit + '</i></span>'
      + cardDeltaHtml(c.chg, c.pct)
      + '<span class="mlmf-c-sub">개인 <b>' + esc(fmtWonShort1(c.personal)) + '</b> · 기관 <b>' + esc(fmtWonShort1(c.corp)) + '</b></span>';
    return '<button type="button" class="mlmf-card" role="listitem" data-key="cma" aria-haspopup="dialog" aria-label="' + esc(aria) + '">' + body + '</button>';
  }

  function footHtml(model) {
    var head = (model.stale ? '마지막 성공값 · ' : '') + '기준 ' + esc(model.date) + ' · ';
    return '<p class="mlmf-foot">' + head + esc(SOURCE_LINE) + '</p>';
  }

  function renderSectionHtml(model, ui) {
    ui = ui || {};
    var helpOpen = !!ui.helpOpen;
    var chip = '기준 <b>' + esc(model.dateLabel) + (model.weekday ? '(' + esc(model.weekday) + ')' : '') + '</b>';
    var cards = '';
    for (var i = 0; i < CARD_KEYS.length; i++) cards += cardHtml(model, CARD_KEYS[i]);
    return '<div class="mlmf" data-state="ready">'
      + '<div class="mlmf-head"><span class="mlmf-head-ic" aria-hidden="true">🌡️</span><h3 class="mlmf-title">증시 체온계</h3>'
      + '<button type="button" class="mlmf-help" aria-label="증시 체온계 설명" aria-expanded="' + (helpOpen ? 'true' : 'false') + '">?</button>'
      + '<span class="mlmf-chip">' + chip + '</span></div>'
      + helpBoxHtml()
      + '<div class="mlmf-grid" role="list" aria-label="증시 체온계 4칸">' + cards + '</div>'
      + footHtml(model)
      + '</div>';
  }

  function renderErrorHtml(msg) {
    return '<div class="mlmf" data-state="error">'
      + '<div class="mlmf-head"><span class="mlmf-head-ic" aria-hidden="true">🌡️</span><h3 class="mlmf-title">증시 체온계</h3></div>'
      + '<div class="mlmf-err" role="status"><span class="mlmf-err-ic" aria-hidden="true">🌡️</span>'
      + '<span class="mlmf-err-tx"><b>증시 자금 수치를 불러오지 못했어요</b>' + esc(msg || '금융투자협회 집계는 영업일 익일 13시에 공개돼요. 잠시 후 다시 시도해 주세요.') + '</span>'
      + '<button type="button" class="mlmf-err-retry" data-act="retry">다시 시도</button></div>'
      + '<p class="mlmf-foot">' + esc(SOURCE_LINE) + '</p>'
      + '</div>';
  }

  /* ═══════════════════════════ Canvas 차트 ═══════════════════════════ */

  function isLight() {
    try { return !!(DOC && DOC.documentElement && DOC.documentElement.getAttribute('data-theme') === 'light'); } catch (_) { return false; }
  }
  function hexA(hex, a) {
    var h = String(hex || '#f0b90b').replace('#', '');
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    var r = parseInt(h.slice(0, 2), 16), g = parseInt(h.slice(2, 4), 16), b = parseInt(h.slice(4, 6), 16);
    return 'rgba(' + r + ',' + g + ',' + b + ',' + a + ')';
  }

  function axisFmt(v, unit, span) {
    if (!isNum(v)) return '';
    if (unit === 'pct') return (Math.round(v * 10) / 10).toFixed(1) + '%';
    var a = Math.abs(v);
    if (a >= 1e12) return (v / 1e12).toFixed(span < 2e12 ? 2 : 1) + '조';
    if (a >= 1e8) return comma(v / 1e8) + '억';
    if (a >= 1e4) return comma(v / 1e4) + '만';
    return comma(v);
  }

  /* o = { labels:[date...], values:[number|null...], color, unit:'won'|'pct', hi:index|-1, aria } → geo */
  function paintChart(canvas, o) {
    if (!canvas || typeof canvas.getContext !== 'function') return null;
    o = o || {};
    var labels = Array.isArray(o.labels) ? o.labels : [];
    var values = Array.isArray(o.values) ? o.values : [];
    var n = Math.min(labels.length, values.length);
    var rect = typeof canvas.getBoundingClientRect === 'function' ? canvas.getBoundingClientRect() : null;
    var cssW = Math.max(140, Math.round((rect && rect.width) || canvas.clientWidth || 320));
    var cssH = Math.max(90, Math.round((rect && rect.height) || canvas.clientHeight || 188));
    var dpr = Math.min(3, (root.devicePixelRatio && root.devicePixelRatio > 0) ? root.devicePixelRatio : 1);
    var pxW = Math.round(cssW * dpr), pxH = Math.round(cssH * dpr);
    if (canvas.width !== pxW) canvas.width = pxW;
    if (canvas.height !== pxH) canvas.height = pxH;
    var ctx = canvas.getContext('2d');
    if (!ctx) return null;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, cssW, cssH);

    var light = isLight();
    var gridC = light ? 'rgba(15,23,42,.09)' : 'rgba(255,255,255,.075)';
    var txC = light ? '#6e7a8c' : '#7b8799';
    var color = o.color || '#f0b90b';
    var unit = o.unit === 'pct' ? 'pct' : 'won';

    var padL = 48, padR = 10, padT = 12, padB = 22;
    var plotW = Math.max(10, cssW - padL - padR);
    var plotH = Math.max(10, cssH - padT - padB);

    var finite = [];
    for (var i = 0; i < n; i++) if (isNum(values[i])) finite.push(values[i]);
    if (!finite.length) {
      ctx.fillStyle = txC; ctx.font = '600 11px ' + FONT; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText('표시할 데이터가 없어요', cssW / 2, cssH / 2);
      return { padL: padL, padT: padT, plotW: plotW, plotH: plotH, n: n, cssW: cssW, cssH: cssH, xAt: function () { return padL; }, idxAt: function () { return -1; } };
    }
    var mn = Math.min.apply(null, finite), mx = Math.max.apply(null, finite);
    var span = mx - mn;
    if (!(span > 0)) { var pad0 = Math.max(Math.abs(mx) * 0.01, 1); mn -= pad0; mx += pad0; span = mx - mn; }
    var yMin = mn - span * 0.10, yMax = mx + span * 0.10;
    var spanY = yMax - yMin;

    function xAt(idx) { return padL + (n <= 1 ? plotW / 2 : (idx / (n - 1)) * plotW); }
    function yAt(v) { return padT + (1 - (v - yMin) / spanY) * plotH; }
    function idxAt(px) {
      if (n <= 1) return n - 1;
      return clamp(Math.round(((px - padL) / plotW) * (n - 1)), 0, n - 1);
    }

    /* 가로 그리드 4줄 + Y 라벨 */
    ctx.font = '600 9.5px ' + FONT;
    ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    ctx.lineWidth = 1;
    for (var g = 0; g <= 3; g++) {
      var gv = yMax - (spanY * g) / 3;
      var gy = Math.round(padT + (plotH * g) / 3) + 0.5;
      ctx.strokeStyle = gridC;
      ctx.beginPath(); ctx.moveTo(padL, gy); ctx.lineTo(padL + plotW, gy); ctx.stroke();
      ctx.fillStyle = txC;
      ctx.fillText(axisFmt(gv, unit, spanY), padL - 6, gy);
    }

    /* X 라벨 4개 */
    ctx.textBaseline = 'top';
    var xIdx = n <= 1 ? [0] : [0, Math.round((n - 1) / 3), Math.round(((n - 1) * 2) / 3), n - 1];
    var seenX = {};
    for (var xi = 0; xi < xIdx.length; xi++) {
      var ix = xIdx[xi];
      if (seenX[ix]) continue; seenX[ix] = 1;
      var lx = xAt(ix);
      ctx.textAlign = ix === 0 ? 'left' : (ix === n - 1 ? 'right' : 'center');
      ctx.fillStyle = txC;
      ctx.fillText(dateSlash(labels[ix]), lx, padT + plotH + 7);
    }

    /* 영역 그라디언트 + 선 */
    var grad = ctx.createLinearGradient(0, padT, 0, padT + plotH);
    grad.addColorStop(0, hexA(color, 0.26));
    grad.addColorStop(1, hexA(color, 0.0));
    var segs = [], cur = [];
    for (var p = 0; p < n; p++) {
      if (isNum(values[p])) cur.push(p);
      else if (cur.length) { segs.push(cur); cur = []; }
    }
    if (cur.length) segs.push(cur);

    for (var s = 0; s < segs.length; s++) {
      var seg = segs[s];
      if (seg.length < 2) continue;
      ctx.beginPath();
      ctx.moveTo(xAt(seg[0]), yAt(values[seg[0]]));
      for (var q = 1; q < seg.length; q++) ctx.lineTo(xAt(seg[q]), yAt(values[seg[q]]));
      var lastIdx = seg[seg.length - 1], firstIdx = seg[0];
      ctx.lineTo(xAt(lastIdx), padT + plotH);
      ctx.lineTo(xAt(firstIdx), padT + plotH);
      ctx.closePath();
      ctx.fillStyle = grad; ctx.fill();

      ctx.beginPath();
      ctx.moveTo(xAt(seg[0]), yAt(values[seg[0]]));
      for (var q2 = 1; q2 < seg.length; q2++) ctx.lineTo(xAt(seg[q2]), yAt(values[seg[q2]]));
      ctx.strokeStyle = color; ctx.lineWidth = 1.9; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
      ctx.stroke();
    }

    /* 마지막 점 */
    var lastFinite = -1;
    for (var z = n - 1; z >= 0; z--) if (isNum(values[z])) { lastFinite = z; break; }
    if (lastFinite >= 0) {
      var lx2 = xAt(lastFinite), ly2 = yAt(values[lastFinite]);
      ctx.beginPath(); ctx.arc(lx2, ly2, 5.5, 0, Math.PI * 2); ctx.fillStyle = hexA(color, 0.22); ctx.fill();
      ctx.beginPath(); ctx.arc(lx2, ly2, 2.6, 0, Math.PI * 2); ctx.fillStyle = color; ctx.fill();
    }

    /* 크로스헤어 (호버/터치) */
    var hi = (typeof o.hi === 'number' && o.hi >= 0 && o.hi < n) ? o.hi : -1;
    if (hi >= 0 && isNum(values[hi])) {
      var hx = xAt(hi), hy = yAt(values[hi]);
      ctx.save();
      ctx.strokeStyle = light ? 'rgba(15,23,42,.35)' : 'rgba(255,255,255,.38)';
      ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.moveTo(hx, padT); ctx.lineTo(hx, padT + plotH); ctx.stroke();
      ctx.restore();
      ctx.beginPath(); ctx.arc(hx, hy, 6.5, 0, Math.PI * 2); ctx.fillStyle = hexA(color, 0.28); ctx.fill();
      ctx.beginPath(); ctx.arc(hx, hy, 3.4, 0, Math.PI * 2); ctx.fillStyle = light ? '#ffffff' : '#0b111e'; ctx.fill();
      ctx.lineWidth = 2; ctx.strokeStyle = color; ctx.stroke();
    }

    return {
      padL: padL, padT: padT, plotW: plotW, plotH: plotH, n: n, cssW: cssW, cssH: cssH,
      xAt: xAt, yAt: yAt, idxAt: idxAt, hi: hi
    };
  }

  /* ═══════════════════════════ 모달 ═══════════════════════════ */

  function modalExtraHtml(model, key) {
    var c = model.cards[key];
    if (key === 'deposit') {
      return (isNum(c.avg20) ? '최근 20영업일 평균 <b>' + esc(fmtMoney(c.avg20)) + '</b>' : '')
        + (isNum(c.v) && isNum(c.avg20) ? ' · 현재 <b>' + esc(fmtPct(Math.round((c.v / c.avg20 - 1) * 10000) / 100)) + '</b>' : '');
    }
    if (key === 'credit') {
      return '코스피 <b>' + esc(fmtWonShort(c.kospi)) + '</b>'
        + (isNum(c.kospiPct) ? ' (' + c.kospiPct + '%)' : '') + ' · 코스닥 <b>' + esc(fmtWonShort(c.kosdaq)) + '</b>'
        + (isNum(c.kosdaqPct) ? ' (' + c.kosdaqPct + '%)' : '');
    }
    if (key === 'unpaid') {
      var hc = c.hot ? ' class="hot"' : '';
      return '반대매매 <b' + hc + '>' + esc(fmtMoney(c.oppsAmt)) + '</b> · 비중 <b' + hc + '>' + esc(fmtPctShort(c.oppsPct)) + '</b>'
        + (isNum(c.oppsChg) ? ' · 반대매매 전일 대비 <b>' + (c.oppsChg > 0 ? '▲ ' : c.oppsChg < 0 ? '▼ ' : '') + esc(fmtSignedEon(c.oppsChg)) + '</b>' : '');
    }
    return '개인 <b>' + esc(fmtWonShort(c.personal)) + '</b> · 기관 <b>' + esc(fmtWonShort(c.corp)) + '</b>';
  }

  function segmentValues(model, seg) {
    if (seg.key === 'deposit') return model.cards.deposit.series;
    if (seg.key === 'credit') return model.cards.credit.series;
    if (seg.key === 'kospi') return model.cards.credit.kospiSeries;
    if (seg.key === 'kosdaq') return model.cards.credit.kosdaqSeries;
    if (seg.key === 'unpaid') return model.cards.unpaid.series;
    if (seg.key === 'oppsAmt') return model.cards.unpaid.oppsSeries;
    if (seg.key === 'oppsPct') return model.cards.unpaid.pctSeries;
    if (seg.key === 'cma') return model.cards.cma.series;
    if (seg.key === 'cmaPersonal') return model.cards.cma.personalSeries;
    if (seg.key === 'cmaCorp') return model.cards.cma.corpSeries;
    return seriesOf(model.days, seg.key);
  }

  function fmtSegValue(seg, v) {
    if (!isNum(v)) return '–';
    if (seg.unit === 'pct') return fmtPctShort(v);
    return fmtWonShort(v);
  }

  function readoutText(model, def, seg, values, idx) {
    var i = (typeof idx === 'number' && idx >= 0) ? idx : values.length - 1;
    var v = values[i];
    var prev = i > 0 ? values[i - 1] : null;
    var dl = delta(v, prev);
    var s = (model.dates[i] || '').replace(/^\d{4}-/, '') + ' · ' + seg.label + ' ' + fmtSegValue(seg, v);
    if (isNum(dl.chg) && dl.chg !== 0) {
      var cls = dl.chg > 0 ? 'up' : 'down';
      s += ' · ' + (dl.chg > 0 ? '▲\u00a0' : '▼\u00a0') + (seg.unit === 'pct' ? (Math.abs(dl.chg).toFixed(1) + '%p') : fmtSignedEon(dl.chg))
        + (isNum(dl.pct) ? ' (' + fmtPct(dl.pct) + ')' : '');
    } else if (isNum(v)) {
      s += ' · 전일과 같음';
    }
    return { text: s, cls: (isNum(dl.chg) && dl.chg > 0) ? 'up' : ((isNum(dl.chg) && dl.chg < 0) ? 'down' : 'flat') };
  }

  function renderTableHtml(model, key) {
    var def = CARD_DEFS[key];
    var cols = def.table;
    var h = '<thead><tr><th scope="col">날짜</th>';
    for (var c = 0; c < cols.length; c++) h += '<th scope="col">' + esc(cols[c].label) + '</th>';
    if (def.deltaCol) h += '<th scope="col">전일대비</th>';
    h += '</tr></thead><tbody>';
    for (var i = model.days.length - 1; i >= 0; i--) {
      var d = model.days[i];
      var curCls = i === model.days.length - 1 ? ' class="cur"' : '';
      h += '<tr' + curCls + '><td>' + esc(dateSlash(d.date)) + '</td>';
      for (var c2 = 0; c2 < cols.length; c2++) {
        var col = cols[c2];
        var v = d[col.key];
        var txt = col.fmt === 'pct' ? fmtPctShort(v) : fmtWonShort(v);
        var hot = (col.key === 'oppsPct' && isNum(v) && v >= 1) ? ' hot' : '';
        h += '<td class="v' + hot + '">' + esc(txt) + '</td>';
      }
      if (def.deltaCol) {
        var prevV = i > 0 ? model.days[i - 1][cols[0].key] : null;
        var dl = delta(d[cols[0].key], prevV);
        var cls = isNum(dl.chg) ? (dl.chg > 0 ? 'up' : (dl.chg < 0 ? 'down' : 'flat')) : 'flat';
        var dtxt = isNum(dl.chg) ? (dl.chg === 0 ? '보합' : (dl.chg > 0 ? '▲ ' : '▼ ') + fmtSignedEon(dl.chg)) : '–';
        h += '<td class="' + cls + '">' + esc(dtxt) + '</td>';
      }
      h += '</tr>';
    }
    h += '</tbody>';
    return h;
  }

  function modalHtml(model, key, segIdx) {
    var def = CARD_DEFS[key];
    var c = model.cards[key];
    var seg = def.segments[segIdx] || def.segments[0];
    var mp = moneyParts(c.v);
    var dl = deltaUi(c.chg, c.pct);
    var deltaCls = dl.cls + ((key === 'unpaid' && c.hot && dl.cls === 'up') ? ' hot' : '');
    var segs = '';
    if (def.segments.length > 1) {
      segs = '<div class="mlmf-m-seg" role="group" aria-label="추이 항목 선택">';
      for (var i = 0; i < def.segments.length; i++) {
        segs += '<button type="button" data-seg="' + i + '" class="' + (i === segIdx ? 'on' : '') + '" aria-pressed="' + (i === segIdx ? 'true' : 'false') + '">' + esc(def.segments[i].label) + '</button>';
      }
      segs += '</div>';
    }
    return '<div class="mlmf-mask" id="mlmfMask">'
      + '<div class="mlmf-modal" role="dialog" aria-modal="true" aria-labelledby="mlmfMTitle">'
      + '<div class="mlmf-m-handle" aria-hidden="true"></div>'
      + '<div class="mlmf-m-hd"><div class="mlmf-m-tt" id="mlmfMTitle"><span class="ic" aria-hidden="true">' + def.icon + '</span>' + esc(def.title)
      + ' <span class="mlmf-m-date">기준 ' + esc(model.date) + (model.weekday ? ' (' + esc(model.weekday) + ')' : '') + '</span></div>'
      + '<button type="button" class="mlmf-m-x" data-act="close" aria-label="닫기">✕</button></div>'
      + '<div class="mlmf-m-sum"><div class="mlmf-m-big"><b>' + mp.text + '</b><i>' + mp.unit + '</i></div>'
      + '<div class="mlmf-m-delta ' + deltaCls + '">' + (dl.arrow ? dl.arrow + ' ' : '') + dl.text + (dl.pctTxt ? ' (' + dl.pctTxt + ')' : '') + '</div>'
      + '<div class="mlmf-m-extra">' + modalExtraHtml(model, key) + '</div></div>'
      + segs
      + '<div class="mlmf-m-chartwrap"><canvas class="mlmf-m-cv" aria-label="' + esc(def.title) + ' 최근 ' + model.count + '영업일 추이 차트"></canvas><div class="mlmf-m-tip" hidden></div></div>'
      + '<div class="mlmf-m-readout" aria-live="polite"></div>'
      + '<div class="mlmf-m-tablewrap"><table class="mlmf-m-tbl">' + renderTableHtml(model, key) + '</table></div>'
      + '<p class="mlmf-m-foot">최근 ' + model.count + '영업일 · 기준 ' + esc(model.date) + ' · ' + esc(SOURCE_LINE) + '</p>'
      + '</div></div>';
  }

  function closeModal() {
    if (!MODAL) { return false; }
    var m = MODAL;
    MODAL = null;
    try { if (m.onKey) DOC.removeEventListener('keydown', m.onKey); } catch (_) {}
    try { if (m.onResize) window.removeEventListener('resize', m.onResize); } catch (_) {}
    try { if (m.rafResize) cancelAnimationFrame(m.rafResize); } catch (_) {}
    try { if (m.mask && m.mask.parentNode) m.mask.parentNode.removeChild(m.mask); } catch (_) {}
    try { if (m.prevFocus && typeof m.prevFocus.focus === 'function') m.prevFocus.focus(); } catch (_) {}
    try { if (DOC && DOC.body) DOC.body.classList.remove('mlmf-modal-open'); } catch (_) {}
    return true;
  }

  function openModal(key, opts) {
    if (!DOC || !DOC.body) return null;
    opts = opts || {};
    var model = opts.model || (LAST && LAST.model);
    if (!model || !model.ok || !CARD_DEFS[key]) return null;
    closeModal();

    var def = CARD_DEFS[key];
    var wrap = DOC.createElement('div');
    wrap.innerHTML = modalHtml(model, key, 0);
    var mask = wrap.firstChild;
    DOC.body.appendChild(mask);

    var q = function (sel) { return mask.querySelector(sel); };
    var canvas = q('.mlmf-m-cv');
    var tip = q('.mlmf-m-tip');
    var readout = q('.mlmf-m-readout');

    var st = {
      mask: mask, model: model, key: key, segIdx: 0, hi: -1, geo: null,
      canvas: canvas, tip: tip, readout: readout,
      prevFocus: (DOC.activeElement && typeof DOC.activeElement.focus === 'function') ? DOC.activeElement : null
    };
    MODAL = st;

    function currentSeg() { return def.segments[st.segIdx] || def.segments[0]; }

    function updateReadout() {
      var seg = currentSeg();
      var vals = segmentValues(model, seg);
      var r = readoutText(model, def, seg, vals, st.hi >= 0 ? st.hi : vals.length - 1);
      readout.innerHTML = '<b>' + esc(r.text.split(' · ')[0]) + '</b>' + esc(r.text.slice(r.text.indexOf(' · '))) ;
      if (r.cls === 'up') readout.style.color = ''; else readout.style.color = '';
    }

    function paint() {
      var seg = currentSeg();
      var vals = segmentValues(model, seg);
      st.geo = paintChart(canvas, {
        labels: model.dates, values: vals, color: seg.color, unit: seg.unit,
        hi: st.hi
      });
      updateReadout();
      positionTip();
    }

    function positionTip() {
      if (!tip) return;
      if (st.hi < 0 || !st.geo || st.hi >= model.dates.length) { tip.hidden = true; return; }
      var seg = currentSeg();
      var vals = segmentValues(model, seg);
      var v = vals[st.hi];
      if (!isNum(v)) { tip.hidden = true; return; }
      var prevV = st.hi > 0 ? vals[st.hi - 1] : null;
      var dl = delta(v, prevV);
      var cls = isNum(dl.chg) ? (dl.chg > 0 ? 'up' : (dl.chg < 0 ? 'down' : 'flat')) : 'flat';
      var dTxt = isNum(dl.chg) ? (dl.chg === 0 ? '전일과 같음' : '전일 ' + (dl.chg > 0 ? '▲ ' : '▼ ') + (seg.unit === 'pct' ? Math.abs(dl.chg).toFixed(1) + '%p' : fmtSignedEon(dl.chg))) : '';
      tip.innerHTML = '<b>' + esc(model.dates[st.hi]) + '</b>' + esc(seg.label) + ' ' + esc(fmtSegValue(seg, v))
        + (dTxt ? '<br><em class="' + cls + '">' + esc(dTxt) + '</em>' : '');
      tip.hidden = false;
      var wrapEl = canvas.parentNode;
      var wrapW = (wrapEl && wrapEl.clientWidth) || st.geo.cssW;
      var tw = tip.offsetWidth || 120;
      var x = st.geo.xAt(st.hi);
      /* 세로 기준선 반대쪽에 띄운다 — 왼쪽 절반이면 오른쪽에, 오른쪽 절반이면 왼쪽에 (Y축 라벨 가림 방지) */
      var left = (x < wrapW / 2) ? clamp(x + 12, 4, Math.max(4, wrapW - tw - 4)) : clamp(x - tw - 12, 4, Math.max(4, wrapW - tw - 4));
      tip.style.left = Math.round(left) + 'px';
      tip.style.top = '4px';
    }

    function setHi(idx) {
      if (idx === st.hi) return;
      st.hi = idx;
      paint();
    }

    function idxFromClientX(clientX) {
      if (!st.geo) return -1;
      var rect = canvas.getBoundingClientRect();
      return st.geo.idxAt(clientX - rect.left);
    }
    function onMove(ev) {
      var idx = idxFromClientX(ev.clientX);
      if (idx >= 0) setHi(idx);
    }
    function onDown(ev) {
      var idx = idxFromClientX(ev.clientX);
      if (idx >= 0) { setHi(idx); ev.preventDefault(); }
    }
    function onLeave() { st.hi = -1; paint(); }

    canvas.addEventListener('pointermove', onMove);
    canvas.addEventListener('pointerdown', onDown);
    canvas.addEventListener('pointerleave', onLeave);
    canvas.addEventListener('pointercancel', onLeave);
    canvas.addEventListener('mouseleave', onLeave);

    mask.addEventListener('click', function (ev) {
      var t = ev.target;
      if (t === mask) { closeModal(); return; }
      while (t && t !== mask) {
        if (t.getAttribute) {
          var act = t.getAttribute('data-act');
          if (act === 'close') { closeModal(); return; }
          var seg = t.getAttribute('data-seg');
          if (seg != null) {
            st.segIdx = parseInt(seg, 10) || 0; st.hi = -1;
            var btns = mask.querySelectorAll('[data-seg]');
            for (var i = 0; i < btns.length; i++) {
              var on = i === st.segIdx;
              btns[i].className = on ? 'on' : '';
              btns[i].setAttribute('aria-pressed', on ? 'true' : 'false');
            }
            paint();
            return;
          }
        }
        t = t.parentNode;
      }
    });

    st.onKey = function (ev) {
      if (ev.key === 'Escape' || ev.keyCode === 27) { closeModal(); }
    };
    DOC.addEventListener('keydown', st.onKey);

    st.onResize = function () {
      if (st.rafResize) return;
      st.rafResize = requestAnimationFrame(function () { st.rafResize = 0; if (MODAL === st) paint(); });
    };
    window.addEventListener('resize', st.onResize);

    try { DOC.body.classList.add('mlmf-modal-open'); } catch (_) {}

    /* 열림 애니메이션 */
    mask.setAttribute('hidden', '');
    /* 강제 리플로우 */
    try { void mask.offsetWidth; } catch (_) {}
    mask.removeAttribute('hidden');
    requestAnimationFrame(function () {
      if (MODAL !== st) return;
      mask.classList.add('on');
      paint();
      requestAnimationFrame(function () { if (MODAL === st) paint(); });
    });
    /* 레이아웃 확정 후 한 번 더 (모바일 주소창 등) */
    var tmr = setTimeout(function () { if (MODAL === st) paint(); }, 80);
    st.tmr = tmr;

    return st;
  }

  /* ═══════════════════════════ mount ═══════════════════════════ */

  function mount(container, opts) {
    opts = opts || {};
    var el = (typeof container === 'string') ? (DOC && DOC.querySelector(container)) : container;
    if (!el) return null;

    var state = {
      el: el, model: null, loading: false, destroyed: false, helpOpen: !!opts.helpOpen,
      opts: opts, seq: 0
    };
    LAST = state;

    function bindEvents() {
      if (state._bound) return;
      state._bound = true;
      state._onClick = function (ev) {
        var t = ev.target;
        while (t && t !== el) {
          if (t.getAttribute) {
            var act = t.getAttribute('data-act');
            if (act === 'retry') { load(true); return; }
            if (t.classList && t.classList.contains('mlmf-help')) {
              state.helpOpen = !state.helpOpen;
              var hb = el.querySelector('.mlmf-helpbox');
              if (hb) hb.hidden = !state.helpOpen;
              t.setAttribute('aria-expanded', state.helpOpen ? 'true' : 'false');
              return;
            }
            var k = t.getAttribute('data-key');
            if (k && t.classList && t.classList.contains('mlmf-card')) { openModal(k, { model: state.model }); return; }
          }
          t = t.parentNode;
        }
      };
      el.addEventListener('click', state._onClick);
    }

    function render() {
      if (state.destroyed) return;
      if (state.model && state.model.ok) el.innerHTML = renderSectionHtml(state.model, { helpOpen: state.helpOpen });
      else el.innerHTML = renderErrorHtml(state.model && state.model.error);
    }

    function load(force) {
      var seq = ++state.seq;
      state.loading = true;
      if (!state.model) el.innerHTML = renderSkeleton();
      bindEvents();
      var p;
      try { p = fetchFunds({ force: !!force, fetchImpl: opts.fetchImpl, proxyBase: opts.proxyBase, ttlMs: opts.ttlMs }); }
      catch (e) { p = Promise.reject(e); }
      return p.then(function (raw) {
        if (state.destroyed || seq !== state.seq) return state.model;
        var m = buildModel(raw);
        state.model = m;
        state.loading = false;
        render();
        return m;
      }).catch(function (e) {
        if (state.destroyed || seq !== state.seq) return state.model;
        state.loading = false;
        state.model = { ok: false, error: '' };
        if (opts.silent !== true) { /* console.error 금지 — 화면 폴백만 */ }
        render();
        if (opts.onError) { try { opts.onError(e); } catch (_) {} }
        return state.model;
      });
    }

    /* opts.model / opts.data 우선 */
    if (opts.model && opts.model.ok) {
      state.model = opts.model;
      render();
      bindEvents();
    } else if (opts.data) {
      state.model = buildModel(opts.data);
      render();
      bindEvents();
    } else {
      load(false);
    }

    return {
      version: VERSION,
      state: state,
      getModel: function () { return state.model; },
      refresh: function (force) { return load(!!force); },
      open: function (key) { return openModal(key, { model: state.model }); },
      close: closeModal,
      destroy: function () {
        state.destroyed = true;
        state.seq++;
        try { if (state._onClick) el.removeEventListener('click', state._onClick); } catch (_) {}
        if (MODAL && MODAL.model === state.model) closeModal();
        try { el.innerHTML = ''; } catch (_) {}
        if (LAST === state) LAST = null;
      }
    };
  }

  /* ═══════════════════════════ 공개 API ═══════════════════════════ */

  function configure(cfg) {
    cfg = cfg || {};
    if (typeof cfg.proxyBase === 'string' && cfg.proxyBase) CFG.proxyBase = cfg.proxyBase.replace(/\/+$/, '');
    if (typeof cfg.path === 'string' && cfg.path) CFG.path = cfg.path;
    if (isNum(cfg.ttlMs)) CFG.ttlMs = cfg.ttlMs;
    if (typeof cfg.cacheKey === 'string' && cfg.cacheKey) CFG.cacheKey = cfg.cacheKey;
    return CFG;
  }
  function resetCache() { memCache = null; try { if (root.localStorage) root.localStorage.removeItem(CFG.cacheKey); } catch (_) {} }

  return {
    version: VERSION,
    CFG: CFG,
    CARD_DEFS: CARD_DEFS,
    SOURCE_LINE: SOURCE_LINE,
    configure: configure,
    resetCache: resetCache,
    fetchFunds: fetchFunds,
    buildModel: buildModel,
    normDay: normDay,
    aggregateCmaRows: aggregateCmaRows,
    moneyParts: moneyParts,
    fmtMoney: fmtMoney,
    fmtSignedEon: fmtSignedEon,
    fmtPct: fmtPct,
    fmtWonShort: fmtWonShort,
    fmtPctShort: fmtPctShort,
    fmtWonShort1: fmtWonShort1,
    delta: delta,
    mount: mount,
    openModal: openModal,
    closeModal: closeModal,
    paintChart: paintChart,
    renderSectionHtml: renderSectionHtml,
    renderSkeleton: renderSkeleton,
    renderErrorHtml: renderErrorHtml,
    renderTableHtml: renderTableHtml,
    modalHtml: modalHtml,
    segmentValues: segmentValues,
    readoutText: readoutText,
    _test: {
      VERSION: VERSION, CFG: CFG, CARD_DEFS: CARD_DEFS, CARD_KEYS: CARD_KEYS,
      moneyParts: moneyParts, fmtMoney: fmtMoney, fmtSignedEon: fmtSignedEon, fmtPct: fmtPct,
      fmtWonShort: fmtWonShort, fmtWonShort1: fmtWonShort1, fmtPctShort: fmtPctShort, delta: delta, aggregateCmaRows: aggregateCmaRows,
      normDay: normDay, buildModel: buildModel, seriesOf: seriesOf, weekdayKo: weekdayKo,
      dateLabel: dateLabel, dateSlash: dateSlash, axisFmt: axisFmt, avgOf: avgOf,
      renderSectionHtml: renderSectionHtml, renderTableHtml: renderTableHtml, modalHtml: modalHtml,
      readoutText: readoutText, segmentValues: segmentValues, deltaUi: deltaUi, esc: esc,
      setLast: function (s) { LAST = s; }, getLast: function () { return LAST; }
    }
  };
});

/*! ml_company_info.js — 마켓라이브 v4.12.58 『🏢 기업·재무』 독립 모듈 v1.0.0
 * ─ "종목 누르면 뭐 하는 회사인지 + 재무제표 + 분기재무제표 + 예상(컨센서스)까지 한눈에"
 * ─ 0원 네이버 금융 공개 데이터만 사용 · 외부 라이브러리 0 · 기존 파일 수정 0
 * ─ 데이터 출처(모두 네이버 금융 공개 API · 2026-12-24 실측 200 OK):
 *     KR 연간(예상 포함)  https://m.stock.naver.com/api/stock/{code}/finance/annual
 *     KR 분기(예상 포함)  https://m.stock.naver.com/api/stock/{code}/finance/quarter
 *     KR 통합(밸류·컨센서스) https://m.stock.naver.com/api/stock/{code}/integration
 *     US 기본(밸류)       https://api.stock.naver.com/stock/{reutersCode}/basic
 *     US 개요(뭐 하는 회사) https://api.stock.naver.com/stock/{reutersCode}/overview
 *     US 통합(목표주가)   https://api.stock.naver.com/stock/{reutersCode}/integration
 *     US 연간/분기        https://api.stock.naver.com/stock/{reutersCode}/finance/annual|quarter
 *     reutersCode 규칙: 나스닥 = 티커 + '.O' (NVDA.O) · NYSE = 티커 그대로 (JPM, V)
 *   ※ 브라우저 직접 호출은 CORS 헤더가 없어 막힌다 → 워커 프록시 한 줄 필요:
 *       GET https://chartlive-proxy.chartlive.workers.dev/company/{kr|us}/{code}
 *       (워커가 위 API들을 합쳐 {ok, market, code, annual, quarter, integration, overview, basic} 로 반환 · Edge Cache 6h)
 * ─ 공개 API: window.MLCompanyInfo
 *     configure({ proxyBase, ttlMs }), fetchCompany(item, opts?) → Promise<model>
 *     buildModel(bundle, meta?) → model
 *     mountInline(container, itemOrModel, opts?) → 패널 렌더 (연간|분기 토글·차트)
 *     openModal(item, opts?) / closeModal()
 *     renderPanel(model, opts?) → HTML 문자열
 *     paintChart(canvas, fin, opts)
 *     parseFinance(json, market), buildKrModel(bundle), buildUsModel(bundle)
 *     _test: {...}
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(root);
  else root.MLCompanyInfo = factory(root);
})(typeof globalThis !== 'undefined' ? globalThis : this, function (root) {
  'use strict';

  var VERSION = '1.0.4';   /* v4.12.79 · 🏠 공식 홈페이지(website) — 국장은 worker /company/kr/{code} 의 website, 미장은 overview summaries.url */   /* v4.12.75 · 🩺 재무 건강검진 4칸 */
  var CACHE_PREFIX = 'ml_company_v3:';   /* v4.12.79 · website 필드 추가로 구 캐시(ml_company_v2:) 폐기 */
  var CFG = { proxyBase: 'https://chartlive-proxy.chartlive.workers.dev/company', ttlMs: 6 * 3600 * 1000 };
  var DOC = (typeof document !== 'undefined') ? document : null;
  var FONT = '"Pretendard Variable",Pretendard,-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif';
  var memCache = {};

  /* ───────────────────────── 유틸 ───────────────────────── */
  function isNum(v) { return typeof v === 'number' && isFinite(v); }
  function num(v) {
    if (v == null) return NaN;
    if (typeof v === 'number') return isFinite(v) ? v : NaN;
    var s = String(v).trim().replace(/[,\s%₩$원배주]/g, '');
    if (!s || /^(n\/?a|-|–|—)$/i.test(s)) return NaN;
    var n = parseFloat(s);
    return isFinite(n) ? n : NaN;
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return c === '&' ? '&amp;' : c === '<' ? '&lt;' : c === '>' ? '&gt;' : c === '"' ? '&quot;' : '&#39;';
    });
  }
  function stripHtml(s) {
    return String(s == null ? '' : s)
      .replace(/<br\s*\/?>/gi, '\n').replace(/<[^>]*>/g, ' ')
      .replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'")
      .replace(/[ \t]+/g, ' ');
  }
  function splitSentences(text, max) {
    var t = stripHtml(text).replace(/\n+/g, ' ').replace(/\s+/g, ' ').trim();
    if (!t) return [];
    var parts = t.split(/(?<=[.!?。])\s+/);
    var out = [];
    for (var i = 0; i < parts.length && out.length < (max || 3); i++) {
      var p = parts[i].trim();
      if (p) out.push(p);
    }
    return out;
  }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function stampKst(ts) {
    var d = new Date(ts + 9 * 3600000);
    return d.getUTCFullYear() + '.' + pad2(d.getUTCMonth() + 1) + '.' + pad2(d.getUTCDate()) + ' ' + pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()) + ' KST';
  }
  function safeUrl(u) { var s = String(u || '').trim(); return /^https?:\/\/[^\s"'<>]+$/i.test(s) ? s : ''; }

  /* ───────────────────────── 파서 ───────────────────────── */
  function shortPeriodTitle(t) {
    var s = String(t || '').trim().replace(/\.$/, '');
    /* '2025.12.' → '2025.12' · '2024.01.28' → '2024.01' */
    var m = s.match(/^(\d{4})\.(\d{1,2})/);
    return m ? (m[1] + '.' + pad2(+m[2])) : s;
  }
  function parseFinance(json, market) {
    if (!json) return null;
    var fi = json.financeInfo || json;
    if (!fi || !Array.isArray(fi.trTitleList) || !Array.isArray(fi.rowList)) return null;
    if (!fi.trTitleList.length || !fi.rowList.length) return null;
    var cols = fi.trTitleList.map(function (t) {
      return { key: String(t.key), title: shortPeriodTitle(t.title), isEst: t.isConsensus === 'Y' };
    });
    var rows = fi.rowList.map(function (r) {
      var cells = {};
      cols.forEach(function (c) {
        var cell = (r.columns && r.columns[c.key]) || {};
        var raw = cell.value;
        var v = num(raw);
        cells[c.key] = {
          value: isNum(v) ? v : NaN,
          text: (raw == null || raw === '' || raw === '-') ? '–' : String(raw),
          krw: num(cell.krw)
        };
      });
      return { title: String(r.title || ''), cells: cells };
    });
    return {
      cols: cols, rows: rows,
      unit: market === 'kr' ? '억원' : String(json.unit || 'USD(백만)'),
      market: market || 'kr'
    };
  }
  function pickMetricRows(rows, titles) {
    var out = [];
    titles.forEach(function (t) {
      for (var i = 0; i < rows.length; i++) {
        if (rows[i].title === t) { out.push(rows[i]); return; }
      }
    });
    return out;
  }

  function metricListFromTotalInfos(infos) {
    var wanted = { marketValue: 1, per: 1, cnsPer: 1, cnsEps: 1, pbr: 1, dividendYieldRatio: 1, dividend: 1, dividendAt: 1, exDividendAt: 1, faceValueDivisionRate: 1, eps: 1, bps: 1, highPriceOf52Weeks: 1, lowPriceOf52Weeks: 1, foreignRate: 1, industryGroupKor: 1, accumulatedTradingValue: 1 };   /* v4.12.64 · 미국 주식 배당일·배당락일·액면분할 추가 */
    var out = [], map = {};
    (infos || []).forEach(function (x) {
      if (!x || !wanted[x.code]) return;
      /* v4.12.66 · P2-21 — '2026.09.' 처럼 끝에 마침표가 붙는 기준일 표기 정리 */
      var sub = String(x.valueDesc || x.keyDesc || '').replace(/(\d{4}\.\d{2})\.$/, '$1').replace(/(\d{4})\.(\d{2})\.$/, '$1.$2');
      var item = { code: x.code, k: String(x.key || ''), v: String(x.value == null ? '–' : x.value), sub: sub };
      out.push(item);
      map[x.code] = item;
    });
    return { list: out, map: map };
  }

  /* KR */
  function buildKrModel(bundle) {
    bundle = bundle || {};
    var annualRaw = bundle.annual || null, quarterRaw = bundle.quarter || null, integ = bundle.integration || null, basic = bundle.basic || null;
    var name = (basic && basic.stockName) || (integ && integ.stockName) || bundle.name || '';
    var code = (basic && basic.itemCode) || (integ && integ.itemCode) || bundle.code || '';
    var annual = parseFinance(annualRaw, 'kr'), quarter = parseFinance(quarterRaw, 'kr');
    var cs = (annualRaw && annualRaw.corporationSummary) || (quarterRaw && quarterRaw.corporationSummary) || null;
    var summaryLines = [];
    if (cs) { [cs.comment1, cs.comment2, cs.comment3].forEach(function (c) { var t = stripHtml(c).replace(/\s+/g, ' ').trim(); if (t && summaryLines.indexOf(t) < 0) summaryLines.push(t); }); }
    var summarySource = summaryLines.length ? '네이버 금융 기업개요' : '';
    if (!summaryLines.length && integ && integ.description) {
      summaryLines = splitSentences(integ.description, 3); summarySource = '네이버 금융 상품 설명';
    }
    var m = metricListFromTotalInfos((integ && integ.totalInfos) || []);
    var cons = null;
    if (integ && integ.consensusInfo && (isNum(num(integ.consensusInfo.priceTargetMean)) || isNum(num(integ.consensusInfo.recommMean)))) {
      cons = {
        recommMean: num(integ.consensusInfo.recommMean),
        targetMean: num(integ.consensusInfo.priceTargetMean),
        targetHigh: num(integ.consensusInfo.priceTargetHigh),
        targetLow: num(integ.consensusInfo.priceTargetLow),
        date: String(integ.consensusInfo.createDate || ''),
        currency: 'KRW'
      };
    }
    var peers = [];
    if (integ && Array.isArray(integ.industryCompareInfo)) {
      peers = integ.industryCompareInfo.slice(0, 5).map(function (p) { return String(p && p.stockName || ''); }).filter(Boolean);
    }
    var researches = [];
    if (integ && Array.isArray(integ.researches)) {
      researches = integ.researches.slice(0, 4).map(function (r) {
        var w = String(r.wdt || '');
        return { title: String(r.tit || ''), broker: String(r.bnm || ''), date: w.length === 8 ? w.slice(0, 4) + '.' + w.slice(4, 6) + '.' + w.slice(6, 8) : w };
      }).filter(function (r) { return r.title; });
    }
    var hasFinance = !!(annual && annual.rows.length) || !!(quarter && quarter.rows.length);
    var krModel = {
      market: 'kr', code: String(code), name: String(name), currency: 'KRW', unit: '억원',
      summaryLines: summaryLines, summarySource: summarySource,
      industry: (m.map.industryGroupKor && m.map.industryGroupKor.v) || '', employees: null, website: safeUrl(bundle.website), hq: '',
      peers: peers,
      metrics: m.list, metricMap: m.map, consensus: cons, researches: researches,
      annual: annual, quarter: quarter, hasFinance: hasFinance,
      description: integ && integ.description ? stripHtml(integ.description).trim() : '',
      sourceTxt: '네이버 금융 · KRX', fetchedAt: isNum(bundle.fetchedAt) ? bundle.fetchedAt : Date.now()
    };
    krModel.health = buildHealth(krModel);   /* v4.12.75 · 🩺 재무 건강검진 4칸 */
    return krModel;
  }

  /* US */
  function buildUsModel(bundle) {
    bundle = bundle || {};
    var basic = bundle.basic || null, overview = bundle.overview || null, integ = bundle.integration || null;
    var name = (basic && (basic.stockName || basic.stockNameEng)) || (overview && overview.companyName) || bundle.name || '';
    var code = (basic && basic.symbolCode) || bundle.code || '';
    var annual = parseFinance(bundle.annual, 'us'), quarter = parseFinance(bundle.quarter, 'us');
    var ovSum = (overview && overview.summaries) || {};
    var summaryLines = [];
    var rawSummary = (overview && overview.summary) || (integ && integ.corporateOverview) || ovSum.summary || '';
    if (rawSummary) {
      var txt = stripHtml(rawSummary).replace(/\n+/g, ' ');
      var parts = txt.split(/(?<=[.!?。]|다\.)\s+/).map(function (s) { return s.trim(); }).filter(Boolean);
      summaryLines = parts.slice(0, 4);
    }
    var summarySource = summaryLines.length ? '네이버 금융 기업개요' : '';
    var m = metricListFromTotalInfos((basic && basic.stockItemTotalInfos) || []);
    var cons = null;
    if (integ && integ.consensusInfo && (isNum(num(integ.consensusInfo.priceTargetMean)) || isNum(num(integ.consensusInfo.recommMean)))) {
      cons = {
        recommMean: num(integ.consensusInfo.recommMean),
        targetMean: num(integ.consensusInfo.priceTargetMean),
        targetHigh: num(integ.consensusInfo.priceTargetHigh),
        targetLow: num(integ.consensusInfo.priceTargetLow),
        date: String(integ.consensusInfo.createDate || ''),
        currency: String((integ.consensusInfo.currencyType && integ.consensusInfo.currencyType.code) || 'USD')
      };
    }
    var industry = (overview && overview.industry && overview.industry.industryGroupKor) || (m.map.industryGroupKor && m.map.industryGroupKor.v) || '';
    var hasFinance = !!(annual && annual.rows.length) || !!(quarter && quarter.rows.length);
    var usModel = {
      market: 'us', code: String(code), name: String(name), currency: 'USD', unit: 'USD 백만',
      summaryLines: summaryLines, summarySource: summarySource,
      industry: industry,
      employees: isNum(num(ovSum.employees)) ? num(ovSum.employees) : null,
      website: safeUrl(ovSum.url), hq: String(ovSum.city || ovSum.address || ''),
      peers: [], metrics: m.list, metricMap: m.map, consensus: cons, researches: [],
      annual: annual, quarter: quarter, hasFinance: hasFinance, description: '',
      sourceTxt: '네이버 금융 · US', fetchedAt: isNum(bundle.fetchedAt) ? bundle.fetchedAt : Date.now()
    };
    usModel.health = buildHealth(usModel);   /* v4.12.75 · 🩺 재무 건강검진 (미장은 원천에 있는 지표로) */
    return usModel;
  }

  /* ───────────────────────── 🩺 재무 건강검진 (v4.12.75) ─────────────────────────
     원천(네이버 금융 재무제표 rowList)에 이미 있는 영업이익률·ROE·부채비율·유보율을 최근 확정 분기(없으면 연간)에서 뽑는다.
     미장은 원천에 ROE·부채비율·유보율이 없어 있는 지표(EBIT 마진·ROA·순이익률·PBR)로 정직하게 대체한다. 절대 지어내지 않는다. */
  function latestActualCol(fin) {
    if (!fin || !fin.cols) return null;
    var last = null;
    for (var i = 0; i < fin.cols.length; i++) if (!fin.cols[i].isEst) last = fin.cols[i];
    return last;
  }
  function rowIn(fin, title) {
    if (!fin || !fin.rows) return null;
    for (var i = 0; i < fin.rows.length; i++) if (fin.rows[i].title === title) return fin.rows[i];
    return null;
  }
  function cellOf(row, col) {
    if (!row || !col) return NaN;
    var c = row.cells && row.cells[col.key];
    return c && isNum(c.value) ? c.value : NaN;
  }
  function healthRatioTxt(title, v) {
    if (!isNum(v)) return '–';
    if (title === '유보율') return v.toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + '%';
    return v.toFixed(2) + '%';
  }
  function buildHealth(model) {
    if (!model) return [];
    var market = model.market || 'kr';
    var q = model.quarter || null, a = model.annual || null;
    var out = [];
    function pickRatio(title) {
      var res = { v: NaN, date: '', kind: '' };
      if (q) { var cq = latestActualCol(q); var vq = cellOf(rowIn(q, title), cq); if (isNum(vq)) { res.v = vq; res.date = String(cq.title || ''); res.kind = '분기'; return res; } }
      if (a) { var ca = latestActualCol(a); var va = cellOf(rowIn(a, title), ca); if (isNum(va)) { res.v = va; res.date = String(ca.title || ''); res.kind = '연간'; return res; } }
      return res;
    }
    if (market === 'us') {
      var cqU = q ? latestActualCol(q) : null;
      var finU = (q && cqU) ? q : a;
      var cU = (q && cqU) ? cqU : (a ? latestActualCol(a) : null);
      var dtU = cU ? String(cU.title || '') : '';
      var revU = cellOf(rowIn(finU, '매출액'), cU);
      var opU = cellOf(rowIn(finU, '영업이익'), cU); if (!isNum(opU)) opU = cellOf(rowIn(finU, 'EBIT'), cU);
      var netU = cellOf(rowIn(finU, '당기순이익'), cU);
      var roeU = cellOf(rowIn(finU, 'ROE'), cU);
      var roaU = cellOf(rowIn(finU, 'ROA'), cU);
      if (isNum(revU) && revU > 0 && isNum(opU)) { var mu = opU / revU * 100; out.push({ key: 'opm', label: '영업이익률(EBIT)', txt: mu.toFixed(2) + '%', value: mu, sub: (dtU ? dtU + ' · ' : '') + 'EBIT ÷ 매출액' }); }
      if (isNum(roeU)) out.push({ key: 'roe', label: 'ROE', txt: roeU.toFixed(2) + '%', value: roeU, sub: (dtU ? dtU + ' · ' : '') + '순이익 ÷ 자기자본' });
      else if (isNum(roaU)) out.push({ key: 'roa', label: 'ROA', txt: roaU.toFixed(2) + '%', value: roaU, sub: (dtU ? dtU + ' · ' : '') + '순이익 ÷ 총자산' });
      if (isNum(revU) && revU > 0 && isNum(netU)) { var nmU = netU / revU * 100; out.push({ key: 'npm', label: '순이익률', txt: nmU.toFixed(2) + '%', value: nmU, sub: (dtU ? dtU + ' · ' : '') + '당기순이익 ÷ 매출액' }); }
      var pbrV = model.metricMap && model.metricMap.pbr ? num(model.metricMap.pbr.v) : NaN;
      if (isNum(pbrV)) out.push({ key: 'pbr', label: 'PBR', txt: pbrV.toFixed(2) + '배', value: pbrV, sub: '현재가 기준 · 주가 ÷ 순자산' });
      return out;
    }
    [['opm', '영업이익률', '영업이익 ÷ 매출액'], ['roe', 'ROE', '순이익 ÷ 자기자본'], ['debt', '부채비율', '부채 ÷ 자기자본'], ['reserve', '유보율', '이익유보금 ÷ 자본금']].forEach(function (t) {
      var p = pickRatio(t[1]);
      out.push({ key: t[0], label: t[1], txt: healthRatioTxt(t[1], p.v), value: p.v, sub: p.date ? (p.date + ' ' + p.kind + ' · ' + t[2]) : '자료 없음' });
    });
    return out;
  }

  function buildModel(bundle, meta) {
    bundle = Object.assign({}, bundle || {});
    if (meta) Object.keys(meta).forEach(function (k) { if (bundle[k] == null) bundle[k] = meta[k]; });
    var mk = String(bundle.market || (meta && meta.market) || '').toLowerCase();
    if (!mk) mk = (bundle.basic && bundle.basic.stockExchangeType && bundle.basic.stockExchangeType.nationType === 'USA') || bundle.overview ? 'us' : 'kr';
    return mk === 'us' ? buildUsModel(bundle) : buildKrModel(bundle);
  }

  /* ───────────────────────── 표기 ───────────────────────── */
  function fmtBig(v, market) {
    if (!isNum(v)) return '–';
    if (market === 'us') {
      /* USD 백만 단위 → B/M 표기 */
      if (Math.abs(v) >= 1000) return '$' + (v / 1000).toFixed(1) + 'B';
      return '$' + Math.round(v).toLocaleString('en-US') + 'M';
    }
    /* 억원 → 조/억 (v4.12.65 · 1,000조 이상도 천 단위 콤마 — 1075.0조 → 1,075.0조) */
    var a = Math.abs(v), s = v < 0 ? '-' : '';
    if (a >= 10000) return s + (a / 10000).toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + '조';
    return s + Math.round(a).toLocaleString('en-US') + '억';
  }
  function rowKind(title) {
    if (title === '매출액' || title === '영업이익' || title === '당기순이익' || title === '지배주주순이익' || title === '비지배주주순이익' || title === 'EBITDA' || title === 'EBIT' || title === '세전손익' || title === '세후손익') return 'amount';
    if (title === 'EPS' || title === 'BPS' || title === '주당배당금') return 'perShare';
    return 'ratio';
  }
  function fmtCell(row, cell, market) {
    if (!cell || !isNum(cell.value)) return '–';
    var kind = rowKind(row.title);
    if (kind === 'amount') return fmtBig(cell.value, market);
    if (kind === 'perShare') return market === 'us' ? '$' + cell.value.toLocaleString('en-US', { maximumFractionDigits: 2 }) : Math.round(cell.value).toLocaleString('en-US') + '원';
    var v = cell.value;
    if (row.title === 'PER' || row.title === 'PBR') return v.toFixed(2) + '배';
    /* v4.12.75 · 유보율(65,323.5%)처럼 큰 % 에도 천 단위 콤마 */
    return v.toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + '%';
  }
  function fmtMetricNum(v) { return isNum(v) ? v.toLocaleString('ko-KR', { maximumFractionDigits: 2 }) : ''; }

  /* 표시할 핵심 행 — v4.12.75 · 부채비율·유보율 추가 (네이버 금융 원천 rowList 에 이미 있는 값) */
  var CORE_ROWS = ['매출액', '영업이익', '당기순이익', '영업이익률', 'ROE', '부채비율', '유보율', 'EPS', 'EBITDA', 'PBR', 'PER'];

  /* ───────────────────────── 스타일 ───────────────────────── */
  var CSS = [
    '.mlci-bd[hidden]{display:none!important}',
    '.mlci{color:var(--tx,#eef2f9);font-family:' + FONT + ';letter-spacing:-.2px}',
    '.mlci *{box-sizing:border-box}',
    '.mlci-sec{border-radius:16px;border:1px solid rgba(255,255,255,.08);background:var(--card,#111827);padding:14px;margin-bottom:10px}',
    '.mlci-h{display:flex;align-items:center;gap:6px;font-size:13px;font-weight:850;color:var(--tx,#eef2f9);margin-bottom:8px}',
    '.mlci-h b{color:var(--gold,#f0b90b)}',
    '.mlci-h small{margin-left:auto;font-size:10.5px;font-weight:650;color:var(--tx-3,#7b8799)}',
    '.mlci-sum{margin:0;padding:0;list-style:none;font-size:12.5px;line-height:1.55;color:var(--tx-2,#a6b2c5)}',
    '.mlci-sum li{position:relative;padding-left:10px;margin-bottom:3px}',
    '.mlci-sum li::before{content:"";position:absolute;left:0;top:8px;width:4px;height:4px;border-radius:50%;background:var(--gold,#f0b90b)}',
    '.mlci-meta{display:flex;flex-wrap:wrap;gap:4px 10px;margin-top:7px;font-size:11px;color:var(--tx-3,#7b8799);font-weight:650}',
    '.mlci-chips{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:10px}',
    '.mlci-chip{padding:8px 9px;border-radius:11px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.06)}',
    '.mlci-chip em{display:block;font-style:normal;font-size:10.5px;font-weight:700;color:var(--tx-3,#7b8799)}',
    '.mlci-chip b{display:block;margin-top:2px;font-size:13.5px;font-weight:850;letter-spacing:-.25px;color:var(--tx,#eef2f9)}',
    '.mlci-chip small{display:block;font-size:10px;color:var(--tx-3,#7b8799);font-weight:600;margin-top:1px}',
    '.mlci-health{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-top:2px}',
    '.mlci-hcell{padding:8px 9px;border-radius:11px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.06)}',
    '.mlci-hcell em{display:block;font-style:normal;font-size:10.5px;font-weight:700;color:var(--tx-3,#7b8799)}',
    '.mlci-hcell b{display:block;font-size:15px;font-weight:850;margin-top:1px;letter-spacing:-.2px}',
    '.mlci-hcell small{display:block;font-size:9.5px;color:var(--tx-3,#7b8799);font-weight:600;margin-top:1px;line-height:1.35}',
    '.mlci-hcell.neg b{color:var(--down,#2f7cf6)}',
    '.mlci-cons{margin-top:10px;padding:10px 12px;border-radius:12px;border:1px solid rgba(240,185,11,.30);background:rgba(240,185,11,.08)}',
    '.mlci-cons-k{font-size:11px;font-weight:800;color:#ffe7b0}',
    '.mlci-cons-v{margin-top:3px;font-size:16px;font-weight:900;color:#ffe7b0}',
    '.mlci-cons-v small{font-size:11.5px;font-weight:700;color:var(--tx-2,#a6b2c5);margin-left:6px}',
    '.mlci-cons-sub{margin-top:3px;font-size:11px;color:var(--tx-3,#7b8799);font-weight:650}',
    '.mlci-tabs{display:inline-flex;padding:3px;border-radius:10px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.07);margin-left:auto}',
    '.mlci-tabs button{border:0;background:transparent;color:var(--tx-2,#a6b2c5);font:750 11.5px ' + FONT + ';padding:4px 10px;border-radius:8px;cursor:pointer}',
    '.mlci-tabs button.on{background:rgba(79,124,255,.28);color:#fff}',
    '.mlci-tw{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:2px -4px 0;padding:0 4px}',
    '.mlci-tab{border-collapse:separate;border-spacing:0;width:100%;table-layout:fixed;font-size:11.5px}',
    '.mlci-tab th,.mlci-tab td{padding:7px 4px;text-align:right;white-space:nowrap;border-bottom:1px solid rgba(255,255,255,.06);overflow:hidden;text-overflow:ellipsis}',
    '.mlci-tab th:first-child,.mlci-tab td:first-child{width:62px;text-align:left;position:sticky;left:0;background:var(--card,#111827);z-index:1;font-weight:750;color:var(--tx-2,#a6b2c5)}',
    '.mlci-tab.many{font-size:10.5px}',
    '.mlci-tab.many th,.mlci-tab.many td{padding:6px 2px}',
    '.mlci-tab.many th:first-child,.mlci-tab.many td:first-child{width:48px;letter-spacing:-.3px}',
    '.mlci-tab.many .mlci-est{font-size:8.5px;padding:1px 3px}',
    '.mlci-tab thead th{font-size:10.5px;font-weight:750;color:var(--tx-3,#7b8799);padding-bottom:6px;vertical-align:bottom}',
    '.mlci-tab thead th.is-est{color:#ffe7b0;background:rgba(240,185,11,.09);border-radius:9px 9px 0 0}',
    '.mlci-tab td.is-est{background:rgba(240,185,11,.065);color:#f3e3bd;font-style:italic}',
    '.mlci-est{display:inline-block;margin-bottom:3px;padding:1px 6px;border-radius:6px;background:rgba(240,185,11,.24);color:#ffe7b0;font-style:normal;font-weight:850;font-size:9.5px;letter-spacing:.1px}',
    '.mlci-tab td b{color:var(--tx,#eef2f9);font-weight:800}',
    '.mlci-tab td.neg{color:var(--down,#2f7cf6)}',
    '.mlci-note{margin-top:7px;font-size:10.5px;line-height:1.5;color:var(--tx-3,#7b8799)}',
    '.mlci-note b{color:#ffe7b0;font-weight:800}',
    '.mlci-chart{display:block;width:100%;height:190px;margin-top:4px}',
    '.mlci-legend{display:flex;flex-wrap:wrap;gap:6px 12px;font-size:10.5px;color:var(--tx-2,#a6b2c5);font-weight:650;margin-top:4px}',
    '.mlci-legend em{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:4px;vertical-align:0}',
    '.mlci-legend em.est{background:repeating-linear-gradient(45deg,rgba(240,185,11,.65) 0 3px,rgba(240,185,11,.2) 3px 6px)}',
    '.mlci-empty{padding:22px 8px;text-align:center;font-size:12.5px;line-height:1.55;color:var(--tx-2,#a6b2c5)}',
    '.mlci-empty b{display:block;font-size:14.5px;color:var(--tx,#eef2f9);margin-bottom:6px}',
    '.mlci-err{padding:14px;text-align:center;font-size:12.5px;color:#ffb0b8}',
    '.mlci-bd{position:fixed;inset:0;background:rgba(2,5,10,.72);z-index:320;display:flex;align-items:flex-end;justify-content:center;opacity:0;transition:opacity .16s}',
    '.mlci-bd.on{opacity:1}',
    '.mlci-modal{width:100%;max-width:560px;max-height:88vh;display:flex;flex-direction:column;background:var(--bg-elev,#0d121b);border:1px solid rgba(255,255,255,.10);border-bottom:0;border-radius:20px 20px 0 0;transform:translateY(14px);transition:transform .18s}',
    '.mlci-bd.on .mlci-modal{transform:translateY(0)}',
    '.mlci-mh{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:14px 16px 10px;border-bottom:1px solid rgba(255,255,255,.07)}',
    '.mlci-mh b{font-size:15.5px;font-weight:850}',
    '.mlci-mx{border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04);color:var(--tx-2,#a6b2c5);width:30px;height:30px;border-radius:50%;font-weight:800;cursor:pointer}',
    '.mlci-mb{flex:1;min-height:0;overflow-y:auto;padding:12px 14px calc(16px + env(safe-area-inset-bottom,0px))}',
    '.mlci-sk{height:14px;border-radius:7px;background:linear-gradient(90deg,rgba(255,255,255,.05),rgba(255,255,255,.11),rgba(255,255,255,.05));margin:8px 0;animation:mlciPulse 1.2s infinite}',
    '@keyframes mlciPulse{50%{opacity:.45}}',
    '@media (min-width:720px){.mlci-bd{align-items:center}.mlci-modal{border-radius:18px;border-bottom:1px solid rgba(255,255,255,.10)}}'
  ].join('\n');
  function injectCss() {
    if (!DOC || DOC.getElementById('mlciCss')) return;
    var st = DOC.createElement('style'); st.id = 'mlciCss'; st.textContent = CSS;
    (DOC.head || DOC.documentElement).appendChild(st);
  }

  /* ───────────────────────── 차트 (Canvas 2D · 라이브러리 0) ───────────────────────── */
  function paintChart(canvas, fin, opts) {
    if (!canvas || !fin || !fin.cols || !fin.cols.length) return;
    opts = opts || {};
    var market = fin.market || opts.market || 'kr';
    var cols = fin.cols;
    var revRow = null, opRow = null;
    fin.rows.forEach(function (r) { if (r.title === '매출액') revRow = r; if (r.title === '영업이익') opRow = r; });
    var dpr = (typeof window !== 'undefined' && window.devicePixelRatio) ? Math.min(2, window.devicePixelRatio) : 1;
    var cssW = opts.width || canvas.clientWidth || 340, cssH = opts.height || 190;
    canvas.width = Math.round(cssW * dpr); canvas.height = Math.round(cssH * dpr);
    var g = canvas.getContext('2d');
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, cssW, cssH);
    var padL = 8, padR = 8, padT = 22, padB = 30;
    var plotW = cssW - padL - padR, plotH = cssH - padT - padB;
    var n = cols.length;
    var vals = [];
    function valOf(row, c) { if (!row) return NaN; var cell = row.cells[c.key]; return cell && isNum(cell.value) ? cell.value : NaN; }
    cols.forEach(function (c) {
      var v1 = valOf(revRow, c), v2 = valOf(opRow, c);
      if (isNum(v1)) vals.push(v1);
      if (isNum(v2)) vals.push(v2);
    });
    if (!vals.length) {
      g.fillStyle = '#7b8799'; g.font = '700 11px ' + FONT; g.textAlign = 'center';
      g.fillText('차트로 그릴 재무 수치가 없어요', cssW / 2, cssH / 2);
      return;
    }
    var maxV = Math.max.apply(null, vals.concat([0]));
    var minV = Math.min.apply(null, vals.concat([0]));
    if (maxV === minV) maxV = minV + 1;
    var span = maxV - minV;
    maxV += span * 0.08;
    if (minV < 0) minV -= span * 0.08;
    var yOf = function (v) { return padT + (maxV - v) / (maxV - minV) * plotH; };
    var zeroY = yOf(0);
    /* 기준선 */
    g.strokeStyle = 'rgba(255,255,255,.12)'; g.lineWidth = 1;
    g.beginPath(); g.moveTo(padL, zeroY); g.lineTo(padL + plotW, zeroY); g.stroke();
    g.strokeStyle = 'rgba(255,255,255,.05)';
    for (var gl = 1; gl <= 2; gl++) {
      var gy = padT + plotH * gl / 3;
      g.beginPath(); g.moveTo(padL, gy); g.lineTo(padL + plotW, gy); g.stroke();
    }
    var groupW = plotW / n;
    var barW = Math.min(26, Math.max(7, groupW * 0.26));
    var gap = Math.max(2, barW * 0.18);
    cols.forEach(function (c, i) {
      var cx = padL + groupW * i + groupW / 2;
      var v1 = valOf(revRow, c), v2 = valOf(opRow, c);
      function bar(v, x, w, color, isEst, label) {
        if (!isNum(v)) return;
        var y0 = zeroY, y1 = yOf(v);
        var top = Math.min(y0, y1), h = Math.max(1.5, Math.abs(y1 - y0));
        g.save();
        if (isEst) {
          g.globalAlpha = 0.34; g.fillStyle = color;
          g.fillRect(x, top, w, h);
          g.globalAlpha = 0.95; g.strokeStyle = color; g.lineWidth = 1.2; g.setLineDash([3, 3]);
          g.strokeRect(x + 0.5, top + 0.5, w - 1, h - 1);
          g.setLineDash([]);
        } else {
          g.fillStyle = color; g.fillRect(x, top, w, h);
        }
        g.restore();
      }
      bar(v1, cx - barW - gap / 2, barW, '#4f7cff', c.isEst);
      bar(v2, cx + gap / 2, barW, '#f0b90b', c.isEst);
      /* x 라벨 */
      g.textAlign = 'center'; g.fillStyle = c.isEst ? '#ffe7b0' : '#7b8799'; g.font = '700 ' + (n > 5 ? 9 : 10) + 'px ' + FONT;
      var lbl = c.title.replace(/^\d{2}/, '').replace(/\./g, '.');
      if (n >= 5) lbl = c.title.slice(2);
      g.fillText(lbl, cx, cssH - 14);
      if (c.isEst) {
        g.fillStyle = '#f0b90b'; g.font = '800 8.5px ' + FONT;
        g.fillText('(E) 예상', cx, cssH - 3);
      }
    });
    /* 범례는 HTML 로 따로 표시 */
  }

  /* ───────────────────────── 렌더 ───────────────────────── */
  /* v4.12.75 · 🩺 재무 건강검진 4칸 — 영업이익률 · ROE · 부채비율 · 유보율 (미장은 원천에 있는 지표로 대체) */
  function renderHealthHtml(model) {
    var hs = (model && model.health) || [];
    if (!hs.length) return '';
    var html = '<section class="mlci-sec" data-mlci-healthsec="1">' +
      '<div class="mlci-h"><b>🩺</b> 재무 건강검진 <small>최근 확정 실적 기준 · 참고 지표</small></div>' +
      '<div class="mlci-health">' + hs.map(function (h) {
        return '<div class="mlci-hcell' + (isNum(h.value) && h.value < 0 ? ' neg' : '') + '" data-mlci-health="' + esc(h.key) + '"><em>' + esc(h.label) + '</em><b>' + esc(h.txt) + '</b><small>' + esc(h.sub || '') + '</small></div>';
      }).join('') + '</div>' +
      '<p class="mlci-note">영업이익률 = 영업이익 ÷ 매출액 · ROE = 자기자본이익률 · 부채비율 = 부채 ÷ 자기자본 · 유보율 = 이익유보금 ÷ 자본금' +
      (model.market === 'us' ? ' · 미장은 원천에 없는 ROE·부채비율·유보율 대신 있는 지표(ROA·순이익률·PBR)로 표시했어요' : '') + '</p></section>';
    return html;
  }
  function coreRowsOf(fin) {
    if (!fin) return [];
    var out = [];
    CORE_ROWS.forEach(function (t) {
      if (t === 'PER' || t === 'PBR') return;        /* 표는 핵심 손익 중심, PER/PBR 은 지표 칩에서 */
      for (var i = 0; i < fin.rows.length; i++) if (fin.rows[i].title === t) { out.push(fin.rows[i]); return; }
    });
    return out;
  }
  function renderTableHtml(fin, market) {
    if (!fin || !fin.cols.length) return '';
    var rows = coreRowsOf(fin);
    var cols = fin.cols;
    var head = '<tr><th>구분</th>' + cols.map(function (c) {
      return '<th class="' + (c.isEst ? 'is-est' : '') + '">' + (c.isEst ? '<span class="mlci-est">(E) 예상</span><br>' : '') + esc(c.title) + '</th>';
    }).join('') + '</tr>';
    var body = rows.map(function (r) {
      return '<tr><td>' + esc(r.title) + '</td>' + cols.map(function (c) {
        var cell = r.cells[c.key];
        var neg = cell && isNum(cell.value) && cell.value < 0 && rowKind(r.title) !== 'ratio';
        return '<td class="' + (c.isEst ? 'is-est' : '') + (neg ? ' neg' : '') + '">' + esc(fmtCell(r, cell, market)) + '</td>';
      }).join('') + '</tr>';
    }).join('');
    return '<div class="mlci-tw"><table class="mlci-tab' + (cols.length >= 6 ? ' many' : '') + '"><thead>' + head + '</thead><tbody>' + body + '</tbody></table></div>' +
      '<p class="mlci-note">실적 = 확정 공시 · <b>(E) 예상</b> = 증권사 컨센서스(FnGuide 등), 실제와 달라질 수 있어요. · 단위: ' + esc(market === 'us' ? 'USD 백만' : '억원') + '</p>';
  }

  function renderPanel(model, opts) {
    opts = opts || {};
    if (!model) return '';
    var m = model, market = m.market || 'kr';
    var html = '<div class="mlci">';
    /* ① 뭐 하는 회사 */
    html += '<section class="mlci-sec">';
    html += '<div class="mlci-h"><b>🏢</b> ' + esc(m.name || m.code) + ' · 뭐 하는 회사? <small>' + esc(m.sourceTxt || '') + '</small></div>';
    if (m.summaryLines && m.summaryLines.length) {
      html += '<ul class="mlci-sum">' + m.summaryLines.map(function (s) { return '<li>' + esc(s) + '</li>'; }).join('') + '</ul>';
      html += '<div class="mlci-meta">' + (m.summarySource ? '<span>출처 ' + esc(m.summarySource) + '</span>' : '') +
        (m.industry ? '<span>업종 ' + esc(m.industry) + '</span>' : '') +
        (m.employees ? '<span>임직원 ' + Math.round(m.employees).toLocaleString('en-US') + '명</span>' : '') +
        (m.hq ? '<span>' + esc(m.hq) + '</span>' : '') + '</div>';
    } else {
      html += '<div class="mlci-empty">회사 소개 글이 아직 없어요. 재무 수치는 아래에 있어요.</div>';
    }
    /* 지표 칩 */
    var order = ['marketValue', 'per', 'pbr', 'dividendYieldRatio', 'eps', 'foreignRate', 'highPriceOf52Weeks', 'lowPriceOf52Weeks', 'cnsPer'];
    var chips = [];
    order.forEach(function (code) {
      var x = m.metricMap && m.metricMap[code];
      if (x && x.v && x.v !== '–') chips.push(x);
    });
    if (chips.length) {
      html += '<div class="mlci-chips">' + chips.slice(0, 6).map(function (x) {
        return '<div class="mlci-chip"><em>' + esc(x.k) + '</em><b>' + esc(x.v) + '</b>' + (x.sub ? '<small>' + esc(x.sub) + '</small>' : '') + '</div>';
      }).join('') + '</div>';
    }
    /* 컨센서스 */
    if (m.consensus && (isNum(m.consensus.targetMean) || isNum(m.consensus.recommMean))) {
      var c = m.consensus;
      var cur = isNum(opts.price) && opts.price > 0 ? opts.price : NaN;
      var up = isNum(c.targetMean) && isNum(cur) ? (c.targetMean / cur - 1) * 100 : NaN;
      var tv = isNum(c.targetMean) ? (c.currency === 'USD' ? '$' + c.targetMean.toLocaleString('en-US', { maximumFractionDigits: 2 }) : Math.round(c.targetMean).toLocaleString('en-US') + '원') : '–';
      html += '<div class="mlci-cons"><div class="mlci-cons-k">📈 증권사 컨센서스' + (c.date ? ' · ' + esc(c.date) + ' 기준' : '') + '</div>' +
        '<div class="mlci-cons-v">목표주가 ' + esc(tv) + (isNum(up) ? '<small>현재가 대비 ' + (up > 0 ? '+' : '') + up.toFixed(1) + '%</small>' : '') + '</div>' +
        '<div class="mlci-cons-sub">' + (isNum(c.recommMean) ? '투자의견 평균 ' + c.recommMean.toFixed(2) + ' / 5.00 (5에 가까울수록 매수 우위)' : '') +
        (isNum(c.targetHigh) && isNum(c.targetLow) ? ' · 목표가 범위 ' + (c.currency === 'USD' ? '$' + c.targetLow + '~$' + c.targetHigh : Math.round(c.targetLow).toLocaleString('en-US') + '~' + Math.round(c.targetHigh).toLocaleString('en-US') + '원') : '') + '</div></div>';
    }
    if (m.peers && m.peers.length) {
      html += '<div class="mlci-meta"><span>동일업종: ' + esc(m.peers.slice(0, 4).join(', ')) + '</span></div>';
    }
    html += '</section>';

    /* ①-2 🩺 재무 건강검진 (v4.12.75) */
    html += renderHealthHtml(m);

    /* ② 재무제표 */
    html += '<section class="mlci-sec" data-mlci-fin="1">';
    if (!m.hasFinance) {
      html += '<div class="mlci-h"><b>📊</b> 재무제표</div><div class="mlci-empty"><b>기업 재무제표가 없는 종목이에요</b>' + (market === 'us' ? '이 종목은 네이버 금융에 재무제표가 없어요.' : 'ETF·신규상장 등은 기업 재무제표(매출·영업이익)가 없어요.') + (m.description ? '<br><br>' + esc(m.description.slice(0, 220)) : '') + '</div></section>';
    } else {
      var tab = opts.tab === 'quarter' ? 'quarter' : 'annual';
      html += '<div class="mlci-h"><b>📊</b> 재무제표 <span class="mlci-tabs" role="tablist"><button type="button" class="' + (tab === 'annual' ? 'on' : '') + '" data-mlci-tab="annual">연간</button><button type="button" class="' + (tab === 'quarter' ? 'on' : '') + '" data-mlci-tab="quarter">분기</button></span></div>';
      html += '<div data-mlci-pane="annual"' + (tab === 'annual' ? '' : ' hidden') + '>' + renderTableHtml(m.annual, market) + '</div>';
      html += '<div data-mlci-pane="quarter"' + (tab === 'quarter' ? '' : ' hidden') + '>' + renderTableHtml(m.quarter, market) + '</div>';
      html += '<canvas class="mlci-chart" data-mlci-chart="1" aria-label="매출액·영업이익 추이"></canvas>' +
        '<div class="mlci-legend"><span><em style="background:#4f7cff"></em>매출액</span><span><em style="background:#f0b90b"></em>영업이익</span><span><em class="est"></em>(E) 예상 · 빗금·반투명</span></div>';
      html += '<p class="mlci-note">막대가 아래로 내려가면 적자예요. (E) 예상은 확정 실적이 아니라 증권사 전망치예요.</p>';
      html += '</section>';
    }
    if (m.researches && m.researches.length) {
      html += '<section class="mlci-sec"><div class="mlci-h"><b>📑</b> 최근 증권사 리포트</div><ul class="mlci-sum">' +
        m.researches.slice(0, 3).map(function (r) { return '<li>' + esc(r.broker) + (r.date ? ' · ' + esc(r.date) : '') + ' — ' + esc(r.title) + '</li>'; }).join('') + '</ul></section>';
    }
    html += '<p class="mlci-note" style="padding:0 4px 6px">출처: 네이버 금융 공개 데이터 · 기준 ' + esc(stampKst(m.fetchedAt || Date.now())) + ' · 투자 권유가 아닌 참고 자료예요.</p>';
    html += '</div>';
    return html;
  }

  /* v4.12.64 · 탭이 숨겨진 동안 그린 차트(폭 0 → 340px 고정)를 탭을 열 때 실제 폭으로 다시 그린다 */
  function repaint(host) {
    if (!host) return;
    if (typeof host.__mlciPaint === 'function') { try { host.__mlciPaint(); } catch (_) {} }
  }

  function wirePanel(host, model, opts) {
    if (!host) return;
    opts = opts || {};
    var tab = opts.tab === 'quarter' ? 'quarter' : 'annual';
    function paint() {
      var cv = host.querySelector('[data-mlci-chart]');
      if (cv) {
        var fin = tab === 'quarter' ? model.quarter : model.annual;
        if (fin) paintChart(cv, fin, { market: model.market });
      }
    }
    host.querySelectorAll('[data-mlci-tab]').forEach(function (b) {
      b.addEventListener('click', function () {
        var v = b.getAttribute('data-mlci-tab') === 'quarter' ? 'quarter' : 'annual';
        if (v === tab) return;
        tab = v;
        host.querySelectorAll('[data-mlci-tab]').forEach(function (x) { x.classList.toggle('on', x.getAttribute('data-mlci-tab') === tab); });
        host.querySelectorAll('[data-mlci-pane]').forEach(function (p) { p.hidden = p.getAttribute('data-mlci-pane') !== tab; });
        paint();
      });
    });
    paint();
    host.__mlciPaint = paint;   /* v4.12.64 · repaint() 훅 */
  }

  function mountInline(container, itemOrModel, opts) {
    if (!DOC || !container) return null;
    injectCss();
    opts = opts || {};
    container.classList.add('mlci');
    var isModel = itemOrModel && itemOrModel.metrics && itemOrModel.market && (itemOrModel.annual !== undefined || itemOrModel.summaryLines);
    if (isModel) {
      var model = itemOrModel;
      container.innerHTML = renderPanel(model, opts);
      wirePanel(container, model, opts);
      return Promise.resolve(model);
    }
    var item = itemOrModel || {};
    container.innerHTML = '<div class="mlci-sec"><div class="mlci-sk" style="width:42%"></div><div class="mlci-sk"></div><div class="mlci-sk" style="width:78%"></div><div class="mlci-sk" style="width:64%"></div></div><div class="mlci-sec"><div class="mlci-sk" style="width:30%"></div><div class="mlci-sk" style="height:110px"></div></div>';
    return fetchCompany(item, opts).then(function (model) {
      container.innerHTML = renderPanel(model, opts);
      wirePanel(container, model, opts);
      return model;
    }).catch(function (e) {
      container.innerHTML = '<div class="mlci-sec"><div class="mlci-err">기업·재무 자료를 불러오지 못했어요.<br>' + esc((e && e.message) || '') + '</div></div>';
      throw e;
    });
  }

  /* 모달 */
  var MODAL = null;
  function ensureModal() {
    if (MODAL || !DOC) return MODAL;
    var bd = DOC.createElement('div'); bd.className = 'mlci-bd'; bd.id = 'mlciModalBd'; bd.hidden = true;
    bd.innerHTML = '<div class="mlci-modal" role="dialog" aria-modal="true" aria-label="기업·재무"><div class="mlci-mh"><b id="mlciModalTitle">🏢 기업·재무</b><button type="button" class="mlci-mx" data-mlci-close="1" aria-label="닫기">✕</button></div><div class="mlci-mb" id="mlciModalBody"></div></div>';
    DOC.body.appendChild(bd);
    MODAL = { bd: bd, body: bd.querySelector('#mlciModalBody'), title: bd.querySelector('#mlciModalTitle') };
    bd.addEventListener('click', function (e) {
      if (e.target === bd || (e.target.closest && e.target.closest('[data-mlci-close]'))) closeModal();
    });
    return MODAL;
  }
  function openModal(itemOrModel, opts) {
    var mm = ensureModal();
    opts = opts || {};
    mm.bd.hidden = false;
    requestAnimationFrame(function () { mm.bd.classList.add('on'); });
    var p = mountInline(mm.body, itemOrModel, opts);
    if (p && p.catch) p.catch(function () {});
    return p;
  }
  function closeModal() {
    if (!MODAL) return;
    MODAL.bd.classList.remove('on');
    setTimeout(function () { if (!MODAL.bd.classList.contains('on')) MODAL.bd.hidden = true; }, 180);
  }

  /* ───────────────────────── 조회 ───────────────────────── */
  function marketCodeOf(item) {
    if (!item) return null;
    var cat = String(item.cat || item.market || '').toLowerCase();
    var mk = String(item.mk || item.market || '').toLowerCase();
    if (cat === 'coin' || mk === 'coin' || cat === 'crypto') return { market: 'coin', code: String(item.tk || item.symbol || item.key || '') };
    var isUs = mk === 'us' || cat === 'us' || item.src === 'cnbc';
    var code = String(item.tk || item.key || item.symbol || '').replace(/\s+/g, '');
    if (isUs) return { market: 'us', code: code };
    if (/^\d{6}$/.test(code)) return { market: 'kr', code: code };
    if (/^\d{6}$/.test(String(item.key || ''))) return { market: 'kr', code: String(item.key) };
    return null;
  }
  function cacheGet(key) {
    var hit = memCache[key];
    if (hit && Date.now() - hit.at < CFG.ttlMs) return hit.model;
    try {
      var raw = root.localStorage && root.localStorage.getItem(CACHE_PREFIX + key);
      if (raw) {
        var d = JSON.parse(raw);
        if (d && d.model && Date.now() - (d.at || 0) < CFG.ttlMs) { memCache[key] = { at: d.at, model: d.model }; return d.model; }
      }
    } catch (_) {}
    return null;
  }
  function cacheSet(key, model) {
    memCache[key] = { at: Date.now(), model: model };
    try { if (root.localStorage) root.localStorage.setItem(CACHE_PREFIX + key, JSON.stringify({ at: Date.now(), model: model })); } catch (_) {}
  }
  function configure(o) {
    if (!o) return;
    if (o.proxyBase != null) CFG.proxyBase = String(o.proxyBase || '');
    if (isNum(o.ttlMs)) CFG.ttlMs = o.ttlMs;
  }
  function fetchCompany(item, opts) {
    opts = opts || {};
    if (opts.bundle) {
      var mm = buildModel(opts.bundle, { market: opts.market, code: opts.code, name: opts.name });
      return Promise.resolve(mm);
    }
    if (opts.model) return Promise.resolve(opts.model);
    var mc = marketCodeOf(item);
    if (!mc) return Promise.reject(new Error('종목 코드를 확인할 수 없어요'));
    if (mc.market === 'coin') return Promise.reject(new Error('코인은 기업 재무제표가 없어요'));
    var key = mc.market + ':' + mc.code;
    if (!opts.force) { var hit = cacheGet(key); if (hit) { hit.fromCache = true; return Promise.resolve(hit); } }
    if (!CFG.proxyBase) return Promise.reject(new Error('워커 프록시 주소가 설정되지 않았어요'));
    var url = CFG.proxyBase.replace(/\/+$/, '') + '/' + mc.market + '/' + encodeURIComponent(mc.code);
    return fetch(url, { cache: 'no-store' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then(function (j) {
      if (!j || j.ok === false) throw new Error((j && (j.error || j.note)) || '자료 없음');
      var bundle = j.data || j;
      bundle.market = mc.market; bundle.code = mc.code; bundle.fetchedAt = isNum(bundle.fetchedAt) ? bundle.fetchedAt : Date.now();
      var model = buildModel(bundle, { market: mc.market, code: mc.code, name: item.ko || item.name || '' });
      cacheSet(key, model);
      return model;
    });
  }

  var api = {
    version: VERSION,
    configure: configure,
    fetchCompany: fetchCompany,
    buildModel: buildModel,
    parseFinance: parseFinance,
    buildKrModel: buildKrModel,
    buildUsModel: buildUsModel,
    renderPanel: renderPanel,
    mountInline: mountInline,
    repaint: repaint,
    openModal: openModal,
    closeModal: closeModal,
    paintChart: paintChart,
    formatCell: fmtCell,
    fmtBig: fmtBig,
    stampKst: stampKst,
    buildHealth: buildHealth,
    _test: {
      num: num, stripHtml: stripHtml, shortPeriodTitle: shortPeriodTitle, rowKind: rowKind,
      fmtBig: fmtBig, fmtCell: fmtCell, CORE_ROWS: CORE_ROWS, marketCodeOf: marketCodeOf, buildHealth: buildHealth
    }
  };
  return api;
});

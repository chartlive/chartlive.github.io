/*! ml_why_moved.js — 마켓라이브 v4.12.58 『왜 움직였나』 독립 모듈 v1.0.0
 * ─ 기존 파일(app.js · index.html · styles.css · sw.js) 수정 0 · 외부 의존성 0
 * ─ 연동: <script src="ml_why_moved.js?v=4.12.58" defer></script> 한 줄
 * ─ 원칙: 실제로 수집한 뉴스 제목·수급·테마 데이터만 매칭한다. 근거가 없으면 null.
 *         이유를 지어내지 않는다. (뉴스를 못 찾으면 '이유 뉴스 수집 전'을 눌렀을 때만 표시)
 * ─ 공개 API: window.MLWhyMoved
 *     matchWhyMoved(item, ctx) → null | { kind, kinds, headline, meta, link, ts, events, count, direction }
 *     pillHtml(res, item)      → 1줄 pill HTML (<span class="mlwm-pill" role="button">)
 *     decorate(root, ctxOrFn)  → 목록 행 아래에 pill 부착(변경분만 갱신)
 *     bind(root, ctxOrFn)      → [data-mlwm-open] 클릭 위임
 *     renderCard(container, item, ctx) → 종목 상세 안 인라인 카드
 *     openTimeline(item, ctx) / closeTimeline() → LIFO 히스토리 타임라인 시트
 *     _test: { cleanText, smartTruncate, esc, safeUrl, buildTerms, matchWhyMoved, matchNews,
 *              buildFlowEvent, buildThemeEvent, fmtEok, fmtKstTime, relTime,
 *              GENERIC_KO, AMBIGUOUS_KO, MAX_AGE_H }
 *
 * ctx 모양(모두 선택):
 *   {
 *     now: Date.now(),
 *     quotes: { [id|symbol]: { p, prev, pc, c, ts, src } },     // app.js state.quotes
 *     news:   [ { title, desc, link, src, tag, ts } ],            // app.js NEWS.items
 *     themes: [ { no, name, pct, up, dn, fl, total, rank, leaders:[{code,name,pct}] } ], // /themes/kr
 *     stockFlow: { '005930': { rows:[{ d, p, f, o, r }], phase } },   // /kis/trend/stock (억원, rows[0]=최신)
 *     supply: { foreign:[{code,name,netEok,net,sharePct,estimated}], organ:[...], bizdate, estimated }, // /supply/top
 *     flow:   { [code]: {foreign, organ} } | { kospi:{f,o}, kosdaq:{f,o} },   // 보조(직접 억원)
 *     marketFlow: { kospi:{f,o}, kosdaq:{f,o}, fut:{f,o} },
 *     itemById: function(id) → item
 *   }
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(root);
  else root.MLWhyMoved = factory(root);
})(typeof globalThis !== 'undefined' ? globalThis : this, function (root) {
  'use strict';

  var VERSION = '1.0.0';
  var MAX_AGE_H = 72;                 /* 뉴스 유효 시간(시간) — 이보다 오래된 기사는 '지금'의 이유로 쓰지 않는다 */
  var FLOW_MIN_EOK = 1;               /* 종목 수급 최소 표시(억원) */
  var MKT_FLOW_MIN_EOK = 50;          /* 시장 전체 수급 최소 표시(억원) */
  var THEME_MIN_PCT = 1.0;            /* 테마 동반 표기 최소 등락률(%) */
  var DOC = (typeof document !== 'undefined') ? document : null;

  /* ── 절대 단독 매칭 용어로 쓰지 않는 흔한 산업·일반 단어 ── */
  var GENERIC_KO = {
    '반도체': 1, '2차전지': 1, '이차전지': 1, '배터리': 1, '원전': 1, '원자력': 1, '방산': 1, '방위산업': 1,
    '로봇': 1, '바이오': 1, '제약': 1, '은행': 1, '증권': 1, '보험': 1, '자동차': 1, '조선': 1, '철강': 1,
    '화학': 1, '게임': 1, '엔터': 1, '코인': 1, '가상자산': 1, '가상화폐': 1, '블록체인': 1, '인공지능': 1,
    '테마': 1, '시장': 1, '주식': 1, '주가': 1, '종목': 1, '투자': 1, '실적': 1, '전기': 1, '전자': 1,
    '금융': 1, '건설': 1, '통신': 1, '유통': 1, '식품': 1, '제조': 1, '수출': 1, '내수': 1, '지주': 1,
    'ai': 1, 'etf': 1, 'etn': 1, 'usd': 1, 'krw': 1, 'kospi': 1, 'kosdaq': 1
  };
  /* ── 2글자 일반 명사로도 자주 쓰여 '주식 문맥' 없이는 매칭하면 안 되는 말 ── */
  var AMBIGUOUS_KO = {
    '대상': 1, '모두': 1, '우리': 1, '하나': 1, '미래': 1, '동원': 1, '한국': 1, '미국': 1, '중국': 1,
    '일본': 1, '정부': 1, '국내': 1, '해외': 1, '전체': 1, '오늘': 1, '내일': 1, '올해': 1, '내년': 1,
    '지난': 1, '최근': 1, '현재': 1, '기준': 1, '발표': 1, '공개': 1, '확대': 1, '축소': 1, '신규': 1,
    '최대': 1, '최고': 1, '최저': 1, '증가': 1, '감소': 1, '반등': 1, '반락': 1, '돌파': 1, '이탈': 1,
    '회복': 1, '매수': 1, '매도': 1, '분석': 1, '전망': 1, '예상': 1, '목표': 1, '가격': 1, '거래': 1,
    '상승': 1, '하락': 1, '급등': 1, '급락': 1, '강세': 1, '약세': 1, '보합': 1, '변동': 1, '조정': 1,
    '위험': 1, '기회': 1, '수혜': 1, '악재': 1, '호재': 1, '이슈': 1, '한미': 1, '삼성': 1, '현대': 1,
    '한화': 1, '롯데': 1, '두산': 1, '신세계': 1, '포스코': 1, '우선주': 1, '보통주': 1, '상장': 1,
    'cj': 1, 'gs': 1, 'hd': 1, 'sk': 1, 'lg': 1, 'ls': 1, 'ns': 1
  };
  /* 한글 단어 뒤에 붙어도 '같은 회사'로 인정하는 조사·꼬리 (삼성전자는 · 삼성전자 주가 · 삼성전자株 …) */
  var ALLOW_SUFFIX = {
    '은': 1, '는': 1, '이': 1, '가': 1, '을': 1, '를': 1, '의': 1, '에': 1, '도': 1, '와': 1, '과': 1,
    '로': 1, '만': 1, '측': 1, '발': 1, '주': 1, '보': 1, '처': 1, '까': 1, '부': 1, '마': 1, '조': 1,
    '라': 1, '등': 1, '급': 1, '쪽': 1, '계': 1, '사': 1
  };
  /* 주식 기사 문맥을 확인하는 단어 — 2글자·애매한 용어는 이 문맥이 있어야 '이유'로 인정 */
  var CONTEXT_RX = /(주가|주식|종목|실적|영업이익|매출|공시|목표주가|투자의견|상승|하락|급등|급락|강세|약세|수주|계약|인수|합병|배당|증권|리포트|시총|시가총액|컨센서스|어닝|가이던스|순이익|흑자|적자|매각|상장|편입|ETF|지수|출시|양산|수출|증설|공급|판매|생산|공장|투자|개발|전기차|자율주행|배터리|반도체|신제품|점유율|모델|인상|인하|호조|부진|개선|악화|성장|둔화)/;

  /* ─────────────────────────── 기본 유틸 ─────────────────────────── */
  function isNum(v) { return typeof v === 'number' && isFinite(v); }
  function num(v) {
    if (v == null) return NaN;
    if (typeof v === 'number') return isFinite(v) ? v : NaN;
    var s = String(v).trim().replace(/[,\s%₩$원]/g, '');
    if (!s || /^(-|–|—|n\/?a)$/i.test(s)) return NaN;
    var n = parseFloat(s);
    return isFinite(n) ? n : NaN;
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return c === '&' ? '&amp;' : c === '<' ? '&lt;' : c === '>' ? '&gt;' : c === '"' ? '&quot;' : '&#39;';
    });
  }
  function safeUrl(u) {
    var s = String(u == null ? '' : u).trim();
    return /^https?:\/\/[^\s"'<>]+$/i.test(s) ? s : '';
  }
  function cleanText(s) {
    var t = String(s == null ? '' : s);
    if (/<[a-z!/]/i.test(t)) t = t.replace(/<[^>]*>/g, ' ');
    var map = { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'", '&apos;': "'", '&nbsp;': ' ', '&#034;': '"', '&#x27;': "'" };
    t = t.replace(/&[a-zA-Z#0-9]+;/g, function (m) { return map[m] || (m === '&nbsp;' ? ' ' : m); });
    if (t.normalize) { try { t = t.normalize('NFC'); } catch (_) {} }
    t = t.replace(/^\[[^\]]{2,40}\]\s*/, '');          /* [서울=뉴시스] 머리표 제거 */
    return t.replace(/\s+/g, ' ').trim();
  }
  /* 한국어 낱말을 중간에서 자르지 않는 말줄임 */
  function smartTruncate(s, max) {
    var t = cleanText(s);
    max = max || 40;
    if (t.length <= max) return t;
    var cut = t.slice(0, max);
    var m = cut.match(/^[\s\S]*[\s,.;:!?·…"'”’)\]}>~\-]/);
    if (m) {
      var b = m[0].replace(/[\s,.;:!?·…"'”’)\]}>~\-]+$/, '');
      if (b.length >= Math.floor(max * 0.5)) return b + '…';
    }
    /* 구분자가 없으면 현재 '단어'를 통째로 버린다 */
    var k = cut.length;
    while (k > 0 && /[가-힣A-Za-z0-9]/.test(t.charAt(k - 1))) k--;
    if (k >= Math.floor(max * 0.5)) return t.slice(0, k).replace(/\s+$/, '') + '…';
    return cut.replace(/\s+$/, '') + '…';
  }
  function kstDate(ts) { return new Date(ts + 9 * 3600000); }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function fmtKstTime(ts, now) {
    if (!isNum(ts) || ts <= 0) return '';
    var d = kstDate(ts);
    var hhmm = pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes());
    if (isNum(now)) {
      var n = kstDate(now);
      if (n.getUTCFullYear() === d.getUTCFullYear() && n.getUTCMonth() === d.getUTCMonth() && n.getUTCDate() === d.getUTCDate()) return hhmm;
    }
    return pad2(d.getUTCMonth() + 1) + '.' + pad2(d.getUTCDate()) + ' ' + hhmm;
  }
  function relTime(ts, now) {
    if (!isNum(ts) || ts <= 0) return '';
    now = isNum(now) ? now : Date.now();
    var d = now - ts;
    if (d < 0) return '방금';
    if (d < 60000) return '방금';
    if (d < 3600000) return Math.floor(d / 60000) + '분 전';
    if (d < 86400000) return Math.floor(d / 3600000) + '시간 전';
    return fmtKstTime(ts, now);
  }
  function fmtEok(v) {
    if (!isNum(v)) return '';
    var a = Math.abs(v);
    var s = v > 0 ? '+' : v < 0 ? '-' : '';
    if (a >= 100) return s + Math.round(a).toLocaleString('en-US') + '억';
    if (a >= 1) return s + a.toFixed(1) + '억';
    if (a > 0) return s + Math.round(a * 10000).toLocaleString('en-US') + '만';
    return '0';
  }
  function fmtPct(v) {
    if (!isNum(v)) return '';
    var r = Math.abs(v) < 0.005 ? 0 : v;
    return (r > 0 ? '+' : '') + r.toFixed(2) + '%';
  }
  function isHangul(c) { return /[가-힣ㄱ-ㅎㅏ-ㅣ]/.test(c); }
  function isWordChar(c) { return /[0-9A-Za-z가-힣]/.test(c); }
  function dateKeyToTs(d) { /* '20261223' → KST 15:30 타임스탬프 */
    var s = String(d || '');
    if (!/^\d{8}$/.test(s)) return 0;
    return Date.UTC(+s.slice(0, 4), +s.slice(4, 6) - 1, +s.slice(6, 8), 6, 30, 0);
  }

  /* ─────────────────────────── 용어 추출 ─────────────────────────── */
  function buildTerms(item) {
    var out = [], seen = {};
    item = item || {};
    function push(term, kind, source) {
      term = cleanText(term);
      if (!term) return;
      var k = kind + ':' + term;
      if (seen[k]) return;
      seen[k] = 1;
      if (kind === 'hangul') {
        if (term.length < 2) return;
        var lk = term.toLowerCase();
        if (GENERIC_KO[term] || GENERIC_KO[lk]) return;
        var amb = !!AMBIGUOUS_KO[term] || !!AMBIGUOUS_KO[lk];
        var tier = (term.length >= 3 && !amb) ? 1 : 2;
        out.push({ term: term, kind: 'hangul', source: source, tier: tier, ambiguous: amb });
      } else if (kind === 'latin') {
        var up = term.toUpperCase(), low = up.toLowerCase();
        if (GENERIC_KO[low] || GENERIC_KO[up]) return;
        if (!/^[0-9A-Za-z][0-9A-Za-z.&\- ]*$/.test(term)) return;
        var tier2 = term.length >= 4 ? 1 : (term.length === 3 ? 2 : 3);
        if (source === 'ticker') tier2 = term.length >= 4 ? 1 : (term.length === 3 ? 2 : 3);
        out.push({ term: term, kind: 'latin', ci: source === 'en', source: source, tier: tier2, ambiguous: false });
      } else if (kind === 'code') {
        if (!/^\d{6}$/.test(term)) return;
        out.push({ term: term, kind: 'code', source: source, tier: 1, ambiguous: false });
      }
    }
    var ko = item.ko || item.name || '';
    if (ko) {
      if (/[가-힣]/.test(ko)) push(ko, 'hangul', 'name');
      else push(ko, 'latin', 'name');
    }
    if (item.en && item.en !== ko) {
      var en = String(item.en).trim();
      if (/[가-힣]/.test(en)) push(en, 'hangul', 'en');
      else push(en, 'latin', 'en');
    }
    var tk = String(item.tk || item.symbol || '').trim();
    var key = String(item.key || '').trim();
    if (/^\d{6}$/.test(tk)) push(tk, 'code', 'ticker');
    else if (tk) push(tk, 'latin', 'ticker');
    if (/^\d{6}$/.test(key) && key !== tk) push(key, 'code', 'ticker');
    (item.al || item.aliases || []).forEach(function (a) {
      a = String(a || '').trim();
      if (!a) return;
      if (/^\d{6}$/.test(a)) { push(a, 'code', 'ticker'); return; }
      if (/[가-힣]/.test(a)) push(a, 'hangul', 'alias');
      else if (/^[0-9A-Za-z.\-]{2,}$/.test(a)) push(a, 'latin', 'alias');
    });
    return out;
  }

  function ambiguousOk(text, idx, term) {
    var before = text.slice(Math.max(0, idx - 8), idx);
    var after = text.slice(idx + term.length, idx + term.length + 10);
    if (/(㈜|\(주\)|주식회사)\s*$/.test(before)) return true;
    if (/^\s*(㈜|\(주\))/.test(after)) return true;
    if (/^[,、·:：]/.test(after) && CONTEXT_RX.test(text)) return true;
    if (/^(주가|주식|그룹|측은|측이|측|증권|실적|공시|목표주가|영업이익|매출|전자|화학|건설|중공업|물산|생명|화재|카드|에너지|솔루션)/.test(after.replace(/^\s+/, ''))) return true;
    return false;
  }

  function countTermIn(text, t) {
    if (!text) return 0;
    var cnt = 0, i;
    if (t.kind === 'code') {
      var from = 0, idx;
      while ((idx = text.indexOf(t.term, from)) !== -1 && cnt < 2) {
        from = idx + 1;
        var pv = idx > 0 ? text.charAt(idx - 1) : '', nx = text.charAt(idx + t.term.length);
        if (pv && /[0-9A-Za-z가-힣]/.test(pv)) continue;
        if (nx && /[0-9A-Za-z가-힣]/.test(nx)) continue;
        cnt++;
      }
      return cnt;
    }
    if (t.kind === 'latin') {
      var hay = t.ci ? text.toLowerCase() : text;
      var needle = t.ci ? t.term.toLowerCase() : t.term;
      var f2 = 0, ix;
      while ((ix = hay.indexOf(needle, f2)) !== -1 && cnt < 2) {
        f2 = ix + 1;
        var pv2 = ix > 0 ? hay.charAt(ix - 1) : '', nx2 = hay.charAt(ix + needle.length);
        if (pv2 && isWordChar(pv2)) continue;
        if (nx2 && isWordChar(nx2)) continue;
        if (t.tier === 3) {
          var wrapped = pv2 === '$' || (pv2 === '(' && nx2 === ')') || (pv2 === '"' && nx2 === '"') || (pv2 === "'" && nx2 === "'");
          if (!wrapped) continue;
        }
        cnt++;
      }
      return cnt;
    }
    /* hangul */
    var f3 = 0, i3;
    while ((i3 = text.indexOf(t.term, f3)) !== -1 && cnt < 2) {
      f3 = i3 + 1;
      var pv3 = i3 > 0 ? text.charAt(i3 - 1) : '', nx3 = text.charAt(i3 + t.term.length);
      if (pv3 && isWordChar(pv3)) continue;
      if (nx3 && isHangul(nx3) && !ALLOW_SUFFIX[nx3]) continue;
      if (nx3 && /[0-9A-Za-z]/.test(nx3)) continue;
      if (t.ambiguous) { if (!ambiguousOk(text, i3, t.term)) continue; }
      else if (t.tier === 2) { if (!CONTEXT_RX.test(text)) continue; }
      cnt++;
    }
    return cnt;
  }

  /* ─────────────────────────── 뉴스 매칭 ─────────────────────────── */
  function matchNews(item, news, opts) {
    opts = opts || {};
    var now = isNum(opts.now) ? opts.now : Date.now();
    var maxAgeH = isNum(opts.maxAgeH) ? opts.maxAgeH : MAX_AGE_H;
    var terms = buildTerms(item);
    var hits = [];
    (news || []).forEach(function (n) {
      if (!n) return;
      var title = cleanText(n.title || n.headline || '');
      var desc = cleanText(n.desc || n.description || n.summary || '');
      if (!title && !desc) return;
      var ts = num(n.ts) || 0;
      if (ts > 0) {
        var ageH = (now - ts) / 3600000;
        if (ageH > maxAgeH || ageH < -1) return;
      }
      var best = null;
      for (var i = 0; i < terms.length; i++) {
        var t = terms[i];
        var cT = countTermIn(title, t);
        var cD = countTermIn(desc, t);
        if (!cT && !cD) continue;
        if (!cT && t.tier > 1) continue;             /* 요약문에만 스친 짧은/애매한 말은 매칭하지 않는다 */
        var base = t.tier === 1 ? 4 : (t.tier === 2 ? 2 : 1);
        var sc = (cT ? base * 2 : 0) + (cD ? (cT ? 0.5 : base * 0.5) : 0);
        if (!best || sc > best.score) best = { score: sc, term: t.term, inTitle: !!cT };
      }
      if (!best) return;
      var age = ts > 0 ? Math.max(0, (now - ts) / 3600000) : maxAgeH;
      var rec = Math.max(0, 1 - age / maxAgeH) * 1.5;
      hits.push({
        n: n, ts: ts, score: best.score + rec, matched: best.term, inTitle: best.inTitle,
        title: title, desc: desc
      });
    });
    hits.sort(function (a, b) { return (b.score - a.score) || (b.ts - a.ts); });
    var out = [], seen = {};
    for (var j = 0; j < hits.length; j++) {
      var h = hits[j];
      var lk = safeUrl(h.n.link || h.n.url || '').split('#')[0];
      var tk = h.title.replace(/[^0-9a-z가-힣]/gi, '').slice(0, 42);
      if ((lk && seen['L:' + lk]) || seen['T:' + tk]) continue;
      if (lk) seen['L:' + lk] = 1;
      seen['T:' + tk] = 1;
      out.push(h);
      if (out.length >= 8) break;
    }
    return out;
  }

  /* ─────────────────────────── 수급 ─────────────────────────── */
  function findCodeRow(rows, code) {
    if (!Array.isArray(rows) || !code) return null;
    for (var i = 0; i < rows.length; i++) if (String(rows[i] && rows[i].code) === code) return rows[i];
    return null;
  }
  function streakOf(rows, key) {
    var vals = [];
    for (var i = 0; i < (rows || []).length; i++) {
      var v = num(rows[i] && rows[i][key]);
      if (isNum(v)) vals.push(v);
    }
    if (!vals.length || vals[0] === 0) return null;
    var neg = vals[0] < 0, n = 0;
    for (var j = 0; j < vals.length; j++) { if (vals[j] === 0 || (vals[j] < 0) !== neg) break; n++; }
    return { n: n, dir: neg ? 'sell' : 'buy' };
  }
  function pickActorText(name, val, prevVal) {
    if (!isNum(val) || Math.abs(val) < FLOW_MIN_EOK) return '';
    var word = val > 0 ? '순매수' : '순매도';
    var flip = isNum(prevVal) && prevVal !== 0 && ((prevVal > 0) !== (val > 0));
    if (flip) return name + ' ' + word + ' 전환 (' + fmtEok(val) + ')';
    return name + ' ' + fmtEok(val) + ' ' + word;
  }
  function flowFor(item, ctx) {
    var code = String(item.tk || item.key || item.symbol || '').replace(/[^0-9A-Za-z]/g, '');
    var id = String(item.id || '');
    var isKr = /^\d{6}$/.test(code) && (item.mk === 'KR' || item.cat === 'stk' || item.src === 'nstk' || !item.mk);
    /* 1) KIS 종목별 투자자 매매동향 (rows[0]=최신, 억원) */
    var sf = ctx.stockFlow || {};
    var box = (code && sf[code]) || (id && sf[id]) || (item.symbol && sf[item.symbol]);
    var rows = box && (Array.isArray(box) ? box : box.rows);
    if (rows && rows.length && isNum(num(rows[0].f) || num(rows[0].o) || num(rows[0].p))) {
      var last = rows[0], prev = rows[1] || null;
      return {
        scope: 'stock', rows: rows, date: String(last.d || ''),
        foreign: num(last.f), organ: num(last.o), indiv: num(last.p),
        prevForeign: prev ? num(prev.f) : NaN, prevOrgan: prev ? num(prev.o) : NaN,
        holdRatio: num(last.r), source: 'KIS 투자자별 매매동향', estimated: false
      };
    }
    /* 2) 직접 맵: ctx.flow[code] = { foreign, organ } (억원) */
    var f = ctx.flow || {};
    var direct = (code && (f[code] || (f.byCode && f.byCode[code]))) || (id && f.bySymbol && f.bySymbol[code || id]) || null;
    if (direct && (isNum(num(direct.foreign)) || isNum(num(direct.organ)) || isNum(num(direct.f)) || isNum(num(direct.o)))) {
      return {
        scope: 'stock', rows: null, date: String(direct.date || direct.d || ''),
        foreign: isNum(num(direct.foreign)) ? num(direct.foreign) : num(direct.f),
        organ: isNum(num(direct.organ)) ? num(direct.organ) : num(direct.o),
        indiv: num(direct.indiv),
        prevForeign: num(direct.prevForeign), prevOrgan: num(direct.prevOrgan),
        holdRatio: num(direct.holdRatio), source: String(direct.source || '투자자별 매매동향'), estimated: !!direct.estimated
      };
    }
    /* 3) /supply/top 상위 행 (netEok 확정 · 장중은 수량 추정) */
    var sup = ctx.supply || {};
    if (code && (sup.foreign || sup.organ)) {
      var fr = findCodeRow(sup.foreign, code), or = findCodeRow(sup.organ, code);
      if (fr || or) {
        var est = !!(sup.estimated || (fr && fr.sharePct == null) || (or && or.sharePct == null));
        if (est) return null;                       /* 장중 수량 추정은 금액으로 바꾸지 않는다(과장 금지) */
        return {
          scope: 'stock', rows: null, date: String(sup.bizdate || ''), source: 'KRX 투자자별 매매동향',
          foreign: fr ? num(fr.netEok) : NaN, organ: or ? num(or.netEok) : NaN, indiv: NaN,
          prevForeign: NaN, prevOrgan: NaN, holdRatio: NaN, estimated: false
        };
      }
    }
    /* 4) 시장 전체 수급 (지수 단위 · 종목이 아니라 '시장 전체'라고 명시) */
    if (isKr) {
      var mf = ctx.marketFlow || ctx.flow || {};
      var mk = (item.market2 === 'KOSDAQ' || item.ex === 'KOSDAQ') ? 'kosdaq' : 'kospi';
      var m = mf[mk] || (mf.market && mf.market[mk]) || null;
      if (m && (isNum(num(m.f)) || isNum(num(m.o)))) {
        return {
          scope: 'market', market: mk, rows: null, date: String(m.date || m.d || ''), source: (mk === 'kosdaq' ? '코스닥' : '코스피') + ' 시장 전체 수급',
          foreign: num(m.f), organ: num(m.o), indiv: num(m.p),
          prevForeign: NaN, prevOrgan: NaN, holdRatio: NaN, estimated: false
        };
      }
    }
    return null;
  }
  function buildFlowEvent(item, ctx) {
    var fl = flowFor(item, ctx || {});
    if (!fl) return null;
    var min = fl.scope === 'market' ? MKT_FLOW_MIN_EOK : FLOW_MIN_EOK;
    var parts = [];
    var ftxt = pickActorText('외국인', fl.foreign, fl.prevForeign);
    var otxt = pickActorText('기관', fl.organ, fl.prevOrgan);
    if (isNum(fl.foreign) && Math.abs(fl.foreign) >= min) parts.push(ftxt);
    if (isNum(fl.organ) && Math.abs(fl.organ) >= min) parts.push(otxt);
    if (!parts.length) return null;
    var title = parts.join(' · ');
    if (fl.scope === 'market') title = (fl.market === 'kosdaq' ? '코스닥' : '코스피') + ' 전체: ' + title;
    var bits = [];
    if (fl.date) bits.push(fl.date.length === 8 ? fl.date.slice(4, 6) + '.' + fl.date.slice(6, 8) : fl.date);
    bits.push(fl.source);
    if (fl.rows) {
      var sf = streakOf(fl.rows, 'f'), so = streakOf(fl.rows, 'o');
      if (sf && sf.n >= 2) bits.push('외국인 ' + sf.n + '거래일 연속 ' + (sf.dir === 'buy' ? '순매수' : '순매도'));
      if (so && so.n >= 2) bits.push('기관 ' + so.n + '거래일 연속 ' + (so.dir === 'buy' ? '순매수' : '순매도'));
    }
    if (fl.scope === 'market') bits.push('개별 종목이 아닌 시장 합계');
    if (isNum(fl.holdRatio) && fl.holdRatio > 0) bits.push('외국인 보유 ' + fl.holdRatio.toFixed(2) + '%');
    return {
      kind: 'flow', text: title, title: title, desc: bits.join(' · '),
      src: fl.source, ts: dateKeyToTs(fl.date) || (ctx && isNum(ctx.now) ? ctx.now : 0),
      link: '', date: fl.date, scope: fl.scope
    };
  }

  /* ─────────────────────────── 테마 ─────────────────────────── */
  function quoteFor(item, ctx) {
    var q = (ctx && ctx.quotes) || {};
    var keys = [item.id, item.tk, item.key, item.symbol, item.name && item.ko];
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i];
      if (k && q[k] && isNum(num(q[k].p))) return { p: num(q[k].p), pc: num(q[k].pc), prev: num(q[k].prev), c: num(q[k].c), ts: num(q[k].ts), src: q[k].src || '' };
    }
    return null;
  }
  function themeShortName(name) {
    var s = cleanText(name);
    s = s.replace(/\s*\([^)]*\)\s*/g, ' ').trim();
    return s || cleanText(name);
  }
  function buildThemeEvent(item, ctx) {
    var themes = (ctx && ctx.themes) || [];
    if (!themes.length) return null;
    var code = String(item.tk || item.key || item.symbol || '').replace(/[^0-9A-Za-z]/g, '');
    var nm = cleanText(item.ko || item.name || '');
    var q = quoteFor(item, ctx);
    var dir = q && isNum(q.pc) ? (q.pc > 0 ? 1 : q.pc < 0 ? -1 : 0) : 0;
    var best = null;
    for (var i = 0; i < themes.length; i++) {
      var th = themes[i];
      if (!th) continue;
      var ld = Array.isArray(th.leaders) ? th.leaders : [];
      var hit = false;
      for (var j = 0; j < ld.length; j++) {
        var L = ld[j] || {};
        var lc = String(L.code || '').replace(/[^0-9A-Za-z]/g, '');
        if ((code && lc && lc === code) || (nm && cleanText(L.name) === nm)) { hit = true; break; }
      }
      if (!hit && ctx.themeMembers) {
        var mem = ctx.themeMembers[th.no] || ctx.themeMembers[String(th.no)];
        if (Array.isArray(mem) && (mem.indexOf(code) >= 0 || mem.indexOf(nm) >= 0)) hit = true;
      }
      if (!hit) continue;
      var pct = num(th.pct);
      if (!isNum(pct) || Math.abs(pct) < THEME_MIN_PCT) continue;
      if (dir !== 0 && (pct > 0 ? 1 : pct < 0 ? -1 : 0) !== dir) continue;      /* 주가 방향과 반대인 테마는 이유로 쓰지 않는다 */
      var up = num(th.up), dn = num(th.dn);
      if (dir > 0 && isNum(dn) && dn > up) continue;
      if (dir < 0 && isNum(up) && up > dn) continue;
      if (!best || Math.abs(pct) > Math.abs(num(best.pct))) best = th;
    }
    if (!best) return null;
    var tp = num(best.pct);
    var word = tp > 0 ? '동반 강세' : '동반 약세';
    var name = themeShortName(best.name);
    var text = name + ' 테마 ' + word + ' (' + fmtPct(tp) + ')';
    var bits = [];
    if (isNum(num(best.total))) {
      bits.push('테마 ' + num(best.total) + '종목 중 ' + (num(best.up) || 0) + '↑ ' + (num(best.dn) || 0) + '↓ ' + (num(best.fl) || 0) + '보합');
    }
    var leaders = (best.leaders || []).map(function (x) { return cleanText(x && x.name) + (isNum(num(x && x.pct)) ? ' ' + fmtPct(num(x.pct)) : ''); }).filter(Boolean);
    if (leaders.length) bits.push('주도주 ' + leaders.join(', '));
    if (isNum(num(best.rank))) bits.push('테마 순위 ' + num(best.rank) + '위');
    return {
      kind: 'theme', text: text, title: text, desc: bits.join(' · '),
      src: '네이버 테마', ts: (ctx && isNum(ctx.now) ? ctx.now : Date.now()), link: '', themeNo: best.no
    };
  }

  /* ─────────────────────────── 통합 ─────────────────────────── */
  function matchWhyMoved(item, ctx) {
    if (!item) return null;
    ctx = ctx || {};
    var now = isNum(ctx.now) ? ctx.now : Date.now();
    var hits = matchNews(item, ctx.news || [], { now: now });
    var flowEv = buildFlowEvent(item, ctx);
    var themeEv = buildThemeEvent(item, ctx);
    var events = [];
    for (var i = 0; i < hits.length; i++) {
      var h = hits[i];
      var n = h.n || {};
      events.push({
        kind: 'news',
        title: h.title,
        desc: smartTruncate(h.desc, 130),
        src: cleanText(n.src || n.tag || ''),
        link: safeUrl(n.link || n.url || ''),
        ts: h.ts || 0,
        score: h.score,
        matched: h.matched
      });
    }
    if (flowEv) events.push(flowEv);
    if (themeEv) events.push(themeEv);
    if (!events.length) return null;

    var main;
    if (hits.length) {
      var m = hits[0];
      main = {
        kind: 'news',
        headline: smartTruncate(m.title, 46),
        meta: [cleanText((m.n && (m.n.src || m.n.tag)) || '뉴스'), relTime(m.ts, now)].filter(Boolean).join(' · '),
        link: safeUrl((m.n && (m.n.link || m.n.url)) || ''),
        ts: m.ts || 0
      };
    } else if (flowEv) {
      main = { kind: 'flow', headline: flowEv.text, meta: '수급 · ' + (flowEv.date ? (flowEv.date.length === 8 ? flowEv.date.slice(4, 6) + '.' + flowEv.date.slice(6, 8) : flowEv.date) + ' 기준' : '최근'), link: '', ts: flowEv.ts };
    } else {
      main = { kind: 'theme', headline: themeEv.text, meta: '테마 · ' + fmtKstTime(themeEv.ts, now) + ' 기준', link: '', ts: themeEv.ts };
    }
    var kinds = [];
    events.forEach(function (e) { if (kinds.indexOf(e.kind) < 0) kinds.push(e.kind); });
    events.sort(function (a, b) { return (a.ts || 0) - (b.ts || 0); });
    var q = quoteFor(item, ctx);
    return {
      kind: main.kind, kinds: kinds, headline: main.headline, meta: main.meta, link: main.link, ts: main.ts,
      events: events, count: events.length,
      direction: q && isNum(q.pc) ? (q.pc > 0 ? 'up' : q.pc < 0 ? 'down' : 'flat') : 'flat'
    };
  }

  /* ─────────────────────────── UI ─────────────────────────── */
  var CSS = [
    '.mlwm-sheet[hidden],.mlwm-sheet-bd[hidden]{display:none!important}',
    '.mlwm-pill{display:flex;align-items:center;gap:6px;width:100%;min-width:0;margin:4px 0 0;padding:4px 8px;border-radius:9px;border:1px solid rgba(255,255,255,.08);background:rgba(79,124,255,.10);color:var(--tx,#eef2f9);font:600 11.5px/1.3 Pretendard,-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;letter-spacing:-.2px;text-align:left;cursor:pointer;-webkit-tap-highlight-color:transparent}',
    '.mlwm-pill.mlwm-flow{background:rgba(240,185,11,.10);border-color:rgba(240,185,11,.28)}',
    '.mlwm-pill.mlwm-theme{background:rgba(246,70,93,.10);border-color:rgba(246,70,93,.26)}',
    '.mlwm-pill.mlwm-none{background:rgba(255,255,255,.035);border-color:rgba(255,255,255,.07);color:var(--tx-3,#7b8799)}',
    '.mlwm-pill .mlwm-ico{flex:none;font-size:12px;line-height:1}',
    '.mlwm-pill .mlwm-tx{flex:0 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}',
    '.mlwm-pill .mlwm-meta{flex:none;color:var(--tx-3,#7b8799);font-weight:600;font-size:10.5px;white-space:nowrap}',
    '.mlwm-pill .mlwm-go{flex:none;margin-left:auto;color:var(--tx-3,#7b8799);font-weight:800}',
    '.mlwm-rowslot{display:block}',
    '.mlwm-card{margin:10px 14px 0;padding:10px 12px;border-radius:14px;border:1px solid rgba(255,255,255,.08);background:var(--card,#111827)}',
    '.mlwm-card-h{display:flex;align-items:center;gap:6px;font-size:12.5px;font-weight:800;color:var(--tx-2,#a6b2c5);margin-bottom:2px}',
    '.mlwm-card-h b{color:var(--gold,#f0b90b)}',
    '.mlwm-card .mlwm-pill{margin-top:0;font-size:13px;padding:8px 10px}',
    '.mlwm-sheet-bd{position:fixed;inset:0;background:rgba(2,5,10,.68);z-index:290;opacity:0;transition:opacity .18s;backdrop-filter:blur(2px)}',
    '.mlwm-sheet-bd.on{opacity:1}',
    '.mlwm-sheet{position:fixed;left:0;right:0;bottom:0;z-index:300;max-height:82vh;display:flex;flex-direction:column;background:var(--bg-elev,#0d121b);border:1px solid rgba(255,255,255,.10);border-bottom:0;border-radius:20px 20px 0 0;box-shadow:0 -18px 44px rgba(0,0,0,.5);transform:translateY(102%);transition:transform .22s cubic-bezier(.2,.8,.2,1);color:var(--tx,#eef2f9)}',
    '.mlwm-sheet.on{transform:translateY(0)}',
    '.mlwm-sheet-h{display:flex;align-items:flex-start;gap:8px;padding:14px 16px 10px;border-bottom:1px solid rgba(255,255,255,.07)}',
    '.mlwm-sheet-t{flex:1;min-width:0}',
    '.mlwm-sheet-k{font-size:11px;font-weight:800;color:var(--gold,#f0b90b);letter-spacing:.2px}',
    '.mlwm-sheet-nm{display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin-top:2px;font-size:16px;font-weight:850;letter-spacing:-.3px}',
    '.mlwm-sheet-pc{font-size:12.5px;font-weight:800;padding:2px 7px;border-radius:8px;background:rgba(255,255,255,.07)}',
    '.mlwm-sheet-pc.up{color:var(--up,#f6465d)} .mlwm-sheet-pc.down{color:var(--down,#2f7cf6)}',
    '.mlwm-x{flex:none;width:30px;height:30px;border-radius:50%;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04);color:var(--tx-2,#a6b2c5);font-size:14px;font-weight:800;cursor:pointer}',
    '.mlwm-sheet-b{flex:1;min-height:0;overflow-y:auto;padding:10px 16px 14px;-webkit-overflow-scrolling:touch}',
    '.mlwm-evlist{list-style:none;margin:0;padding:0 0 0 6px}',
    '.mlwm-ev{position:relative;padding:0 0 14px 18px;border-left:2px solid rgba(255,255,255,.10)}',
    '.mlwm-ev:last-child{border-left-color:transparent;padding-bottom:4px}',
    '.mlwm-dot{position:absolute;left:-6px;top:2px;width:10px;height:10px;border-radius:50%;background:var(--accent,#4f7cff);box-shadow:0 0 0 3px rgba(79,124,255,.18)}',
    '.mlwm-ev-flow .mlwm-dot{background:var(--gold,#f0b90b);box-shadow:0 0 0 3px rgba(240,185,11,.18)}',
    '.mlwm-ev-theme .mlwm-dot{background:var(--up,#f6465d);box-shadow:0 0 0 3px rgba(246,70,93,.18)}',
    '.mlwm-evh{display:flex;align-items:center;gap:6px;flex-wrap:wrap;font-size:11px;color:var(--tx-3,#7b8799);font-weight:700}',
    '.mlwm-kind{padding:1px 6px;border-radius:6px;background:rgba(79,124,255,.16);color:#b9c9ff}',
    '.mlwm-ev-flow .mlwm-kind{background:rgba(240,185,11,.16);color:#ffe7b0}',
    '.mlwm-ev-theme .mlwm-kind{background:rgba(246,70,93,.16);color:#ffb9c3}',
    '.mlwm-ev-t{display:block;margin-top:4px;font-size:14px;font-weight:750;line-height:1.38;color:var(--tx,#eef2f9);text-decoration:none;letter-spacing:-.25px}',
    'a.mlwm-ev-t:active{opacity:.75}',
    '.mlwm-ev-d{margin:3px 0 0;font-size:12px;line-height:1.45;color:var(--tx-2,#a6b2c5);display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}',
    '.mlwm-empty{padding:26px 8px 22px;text-align:center}',
    '.mlwm-empty b{display:block;font-size:15px;font-weight:800;color:var(--tx,#eef2f9)}',
    '.mlwm-empty p{margin:8px 0 0;font-size:12.5px;line-height:1.55;color:var(--tx-2,#a6b2c5)}',
    '.mlwm-foot{padding:10px 16px calc(12px + env(safe-area-inset-bottom,0px));border-top:1px solid rgba(255,255,255,.07);font-size:11px;line-height:1.45;color:var(--tx-3,#7b8799)}',
    '@media (min-width:720px){.mlwm-sheet{left:50%;right:auto;bottom:auto;top:50%;width:520px;max-height:76vh;border-radius:18px;border-bottom:1px solid rgba(255,255,255,.10);transform:translate(-50%,-46%);opacity:0;pointer-events:none} .mlwm-sheet.on{transform:translate(-50%,-50%);opacity:1;pointer-events:auto}}'
  ].join('\n');

  function injectCss() {
    if (!DOC || DOC.getElementById('mlwmCss')) return;
    var st = DOC.createElement('style'); st.id = 'mlwmCss'; st.textContent = CSS;
    (DOC.head || DOC.documentElement).appendChild(st);
  }

  function iconOf(kind) { return kind === 'flow' ? '🧲' : kind === 'theme' ? '🔥' : '📰'; }
  function kindClass(kind) { return kind === 'flow' ? ' mlwm-flow' : kind === 'theme' ? ' mlwm-theme' : ''; }

  function pillHtml(res, item) {
    var id = esc((item && (item.id || item.tk || item.symbol || item.ko)) || '');
    if (!res) {
      return '<span class="mlwm-pill mlwm-none" role="button" tabindex="0" data-mlwm-open="1" data-mlwm-id="' + id + '">' +
        '<span class="mlwm-ico">💬</span><span class="mlwm-tx">왜 움직였나?</span><span class="mlwm-go">›</span></span>';
    }
    return '<span class="mlwm-pill' + kindClass(res.kind) + '" role="button" tabindex="0" data-mlwm-open="1" data-mlwm-id="' + id + '" data-mlwm-kind="' + esc(res.kind) + '">' +
      '<span class="mlwm-ico">' + iconOf(res.kind) + '</span>' +
      '<span class="mlwm-tx">' + esc(res.headline) + '</span>' +
      (res.meta ? '<span class="mlwm-meta">' + esc(res.meta) + '</span>' : '') +
      '<span class="mlwm-go">›</span></span>';
  }

  function resolveCtx(ctxOrFn) { return typeof ctxOrFn === 'function' ? ctxOrFn() : (ctxOrFn || {}); }
  function findItem(id, ctx) {
    if (typeof ctx.resolveItem === 'function') { try { return ctx.resolveItem(id); } catch (_) {} }
    if (ctx.itemById && ctx.itemById[id]) return ctx.itemById[id];
    if (ctx.itemsById && ctx.itemsById[id]) return ctx.itemsById[id];
    if (ctx.items && Array.isArray(ctx.items)) {
      for (var i = 0; i < ctx.items.length; i++) if (ctx.items[i] && (ctx.items[i].id === id || ctx.items[i].tk === id || ctx.items[i].symbol === id)) return ctx.items[i];
    }
    if (ctx.rowsItems && ctx.rowsItems[id]) return ctx.rowsItems[id];
    return null;
  }

  function decorate(rootEl, ctxOrFn) {
    if (!DOC || !rootEl) return 0;
    var ctx = resolveCtx(ctxOrFn);
    var rows = rootEl.querySelectorAll('[data-id]');
    var n = 0;
    for (var i = 0; i < rows.length; i++) {
      var row = rows[i];
      var id = row.getAttribute('data-id');
      var item = findItem(id, ctx);
      if (!item) continue;
      var slot = row.querySelector('[data-mlwm-slot]') || row.querySelector('.mlwm-rowslot');
      if (!slot) {
        slot = DOC.createElement('span'); slot.className = 'mlwm-rowslot';
        var main = row.querySelector('.r-main') || row;
        main.appendChild(slot);
      }
      var res = matchWhyMoved(item, ctx);
      var sig = res ? (res.kind + '|' + res.headline + '|' + res.meta + '|' + res.count) : 'none';
      if (slot.getAttribute('data-mlwm-sig') === sig) continue;
      slot.setAttribute('data-mlwm-sig', sig);
      slot.innerHTML = pillHtml(res, item);
      n++;
    }
    return n;
  }

  /* ── LIFO 시트 스택 ── */
  var STACK = [];
  var DOMS = null;
  function ensureDom() {
    if (DOMS || !DOC) return DOMS;
    injectCss();
    var bd = DOC.createElement('div'); bd.className = 'mlwm-sheet-bd'; bd.hidden = true;
    var sh = DOC.createElement('section'); sh.className = 'mlwm-sheet'; sh.hidden = true;
    sh.setAttribute('role', 'dialog'); sh.setAttribute('aria-modal', 'true'); sh.setAttribute('aria-label', '왜 움직였나');
    sh.innerHTML = '<div class="mlwm-sheet-h"><div class="mlwm-sheet-t"><div class="mlwm-sheet-k">WHY IT MOVED · 왜 움직였나</div><div class="mlwm-sheet-nm" id="mlwmSheetNm"></div></div><button type="button" class="mlwm-x" data-mlwm-close="1" aria-label="닫기">✕</button></div><div class="mlwm-sheet-b" id="mlwmSheetBody"></div><div class="mlwm-foot">마켓라이브가 수집한 뉴스 제목·수급·테마 데이터만 그대로 보여줘요. 근거가 없으면 이유를 지어내지 않아요. 투자 권유가 아닙니다.</div>';
    (DOC.body || DOC.documentElement).appendChild(bd);
    (DOC.body || DOC.documentElement).appendChild(sh);
    bd.addEventListener('click', function () { requestClose(); });
    sh.addEventListener('click', function (e) {
      var t = e.target && e.target.closest ? e.target.closest('[data-mlwm-close]') : null;
      if (t) requestClose();
    });
    DOMS = { bd: bd, sh: sh };
    if (!root.__mlwmPopBound) {
      root.__mlwmPopBound = true;
      root.addEventListener('popstate', function () {
        if (!STACK.length) return;
        if (root.history && root.history.state && root.history.state.__mlwm) {
          /* 우리가 밀어 넣은 상태가 아직 남아 있는 다른 항목이 있으면 그대로 둔다 */
        }
        STACK.pop();
        if (STACK.length) renderTop(); else hideNow();
      });
      DOC.addEventListener('keydown', function (e) { if (e.key === 'Escape' && STACK.length) requestClose(); });
    }
    return DOMS;
  }
  function hideNow() {
    if (!DOMS) return;
    DOMS.bd.classList.remove('on');
    DOMS.sh.classList.remove('on');
    DOMS.bd.hidden = true;
    setTimeout(function () { if (!STACK.length) { DOMS.sh.hidden = true; DOMS.bd.hidden = true; } }, 220);
    if (DOC && DOC.body) DOC.body.classList.remove('mlwm-open');
  }
  function requestClose() {
    if (!STACK.length) return;
    if (root.history && root.history.state && root.history.state.__mlwm) {
      /* 뒤로가기 1번으로 LIFO 닫기 — popstate 핸들러가 스택을 하나 뺀다 */
      root.history.back();
      return;
    }
    STACK.pop();
    if (STACK.length) renderTop(); else hideNow();
  }
  function renderEventList(events) {
    if (!events || !events.length) {
      return '<div class="mlwm-empty"><b>이유 뉴스 수집 전</b><p>수집된 뉴스·수급·테마 자료에서 이 종목과 직접 연결되는 근거를 아직 찾지 못했어요.<br>근거 없는 추측은 표시하지 않아요. 자료가 들어오면 여기에 바로 나타납니다.</p></div>';
    }
    return '<ul class="mlwm-evlist">' + events.map(function (e) {
      var kindTxt = e.kind === 'news' ? '📰 뉴스' : e.kind === 'flow' ? '🧲 수급' : '🔥 테마';
      var tm = fmtKstTime(e.ts, STACK.length ? STACK[STACK.length - 1].ctx.now : 0);
      var t = e.title || e.text || '';
      var head = '<div class="mlwm-evh"><span class="mlwm-kind">' + kindTxt + '</span>' + (tm ? '<time>' + esc(tm) + '</time>' : '') + (e.src ? '<span>' + esc(e.src) + '</span>' : '') + '</div>';
      var title = e.link
        ? '<a class="mlwm-ev-t" href="' + esc(e.link) + '" target="_blank" rel="noopener noreferrer">' + esc(t) + '</a>'
        : '<span class="mlwm-ev-t">' + esc(t) + '</span>';
      var d = e.desc ? '<p class="mlwm-ev-d">' + esc(e.desc) + '</p>' : '';
      return '<li class="mlwm-ev mlwm-ev-' + esc(e.kind) + '"><span class="mlwm-dot"></span>' + head + title + d + '</li>';
    }).join('') + '</ul>';
  }
  function renderTop() {
    var top = STACK[STACK.length - 1];
    if (!top || !DOMS) return;
    var item = top.item || {}, res = top.res, q = quoteFor(item, top.ctx);
    var nm = cleanText(item.ko || item.name || item.id || '');
    var pc = q && isNum(q.pc) ? '<span class="mlwm-sheet-pc ' + (q.pc > 0 ? 'up' : q.pc < 0 ? 'down' : '') + '">' + fmtPct(q.pc) + '</span>' : '';
    var nmEl = DOMS.sh.querySelector('#mlwmSheetNm'), bodyEl = DOMS.sh.querySelector('#mlwmSheetBody');
    if (nmEl) nmEl.innerHTML = esc(nm) + pc;
    if (bodyEl) bodyEl.innerHTML = renderEventList(res ? res.events : []);
    DOMS.sh.querySelector('.mlwm-sheet-k').textContent = 'WHY IT MOVED · 왜 움직였나';
  }
  function openTimeline(item, ctx) {
    if (!DOC) return;
    ensureDom();
    ctx = ctx || {};
    if (!isNum(ctx.now)) ctx.now = Date.now();
    var res = matchWhyMoved(item, ctx);
    STACK.push({ item: item, ctx: ctx, res: res });
    try { if (root.history && root.history.pushState) root.history.pushState({ __mlwm: STACK.length, id: item && (item.id || item.tk) }, ''); } catch (_) {}
    renderTop();
    DOMS.bd.hidden = false; DOMS.sh.hidden = false;
    requestAnimationFrame(function () { DOMS.bd.classList.add('on'); DOMS.sh.classList.add('on'); });
    if (DOC.body) DOC.body.classList.add('mlwm-open');
  }
  function closeTimeline() {
    if (!STACK.length) return;
    STACK = [];
    hideNow();
  }

  function bind(rootEl, ctxOrFn) {
    if (!DOC || !rootEl || rootEl.__mlwmBound) return;
    rootEl.__mlwmBound = true;
    function openFrom(el) {
      var id = el.getAttribute('data-mlwm-id');
      var ctx = resolveCtx(ctxOrFn);
      var item = findItem(id, ctx) || (el.closest && el.closest('[data-id]') ? findItem(el.closest('[data-id]').getAttribute('data-id'), ctx) : null);
      if (!item) return;
      openTimeline(item, ctx);
    }
    /* 캡처 단계에서 가로채야 <button class="row"> 안에 있어도 상세 시트가 같이 열리지 않는다 */
    rootEl.addEventListener('click', function (e) {
      var el = e.target && e.target.closest ? e.target.closest('[data-mlwm-open]') : null;
      if (!el || !rootEl.contains(el)) return;
      e.preventDefault(); e.stopPropagation();
      openFrom(el);
    }, true);
    rootEl.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter' && e.key !== ' ') return;
      var el = e.target && e.target.closest ? e.target.closest('[data-mlwm-open]') : null;
      if (!el || !rootEl.contains(el)) return;
      e.preventDefault(); e.stopPropagation();
      openFrom(el);
    }, true);
  }

  function renderCard(container, item, ctx) {
    if (!DOC || !container) return null;
    injectCss();
    var res = matchWhyMoved(item, ctx || {});
    container.innerHTML = '<div class="mlwm-card"><div class="mlwm-card-h"><b>💬</b> 왜 움직였나</div>' +
      (res ? pillHtml(res, item) : pillHtml(null, item) + '<div class="mlwm-ev-d" style="margin-top:6px">수집된 뉴스·수급·테마에서 직접 연결되는 근거를 찾지 못했어요.</div>') +
      '</div>';
    bind(container, ctx || {});
    return res;
  }

  var api = {
    version: VERSION,
    MAX_AGE_H: MAX_AGE_H,
    matchWhyMoved: matchWhyMoved,
    pillHtml: pillHtml,
    decorate: decorate,
    bind: bind,
    renderCard: renderCard,
    openTimeline: openTimeline,
    closeTimeline: closeTimeline,
    quoteFor: quoteFor,
    _test: {
      cleanText: cleanText, smartTruncate: smartTruncate, esc: esc, safeUrl: safeUrl,
      buildTerms: buildTerms, countTermIn: countTermIn, matchNews: matchNews,
      buildFlowEvent: buildFlowEvent, buildThemeEvent: buildThemeEvent, flowFor: flowFor,
      fmtEok: fmtEok, fmtKstTime: fmtKstTime, relTime: relTime, fmtPct: fmtPct,
      GENERIC_KO: GENERIC_KO, AMBIGUOUS_KO: AMBIGUOUS_KO, MAX_AGE_H: MAX_AGE_H
    }
  };
  return api;
});

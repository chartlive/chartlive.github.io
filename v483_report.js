/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 v4.8.5 · 📰 마켓라이브 시황 리포트 — 국장 4타임 + 미장 4타임 (8타임)
   ─ 홈 상단(AI 증시 비서 위) 배너 + #reportModal + 3종 공유(텍스트 복사/카드 이미지/링크)
   ─ 데이터: 워커 GET /report/daily?type=latest|pre|noon|pm|close|uspre|us1|us2|usclose|urgent&date=&refresh=
            워커 GET /report/live → 상단 지표 8칸 실시간 스냅샷 (KV 14일 캐시 + 20초 메모)
   ─ 딥링크: https://chartlive.github.io/?nav=report → 리포트 모달 자동 오픈 (최신 타임)
   ─ 공개 API · window.ML_V483
       version, open(type?, date?), close(), isOpen(), openFromDeepLink(), state, _test
   ══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';
  var VERSION = '4.8.10';
  var WORKER = 'https://chartlive-proxy.chartlive.workers.dev';
  var DEEPLINK = 'https://chartlive.github.io/?nav=report';
  var CACHE_KEY = 'ml.v485.latest';
  var LIVE_TTL = 60e3;

  /* 8타임 — 국장 4 (KST 평일) · 미장 4 (뉴욕 거래일) */
  var TYPES = {
    pre:     { label: '국장 장전', icon: '🌅', market: 'kr', short: '국장장전', at: '평일 08:25', color: '#f59e0b' },
    noon:    { label: '국장 오전', icon: '☀️', market: 'kr', short: '국장오전', at: '평일 11:30', color: '#fbbf24' },
    pm:      { label: '국장 오후', icon: '⚡', market: 'kr', short: '국장오후', at: '평일 13:30', color: '#c084fc' },
    close:   { label: '국장 마감', icon: '🌇', market: 'kr', short: '국장마감', at: '평일 15:40', color: '#6d5efc' },
    uspre:   { label: '미장 장전', icon: '🌙', market: 'us', short: '미장장전', at: '한국 22:30 (서머 21:30)', color: '#0ea5e9' },
    us1:     { label: '미장 전반', icon: '🇺🇸', market: 'us', short: '미장전반', at: '한국 01:30 (서머 00:30)', color: '#2563eb' },
    us2:     { label: '미장 후반', icon: '🔥', market: 'us', short: '미장후반', at: '한국 04:00 (서머 03:00)', color: '#ef4444' },
    usclose: { label: '미장 마감', icon: '🏁', market: 'us', short: '미장마감', at: '한국 06:15 (서머 05:15)', color: '#10b981' },
    urgent:  { label: '국장 급변', icon: '🚨', market: 'kr', short: '급변', at: '요청 시', color: '#dc2626' },
  };
  var TYPE_ORDER = ['pre', 'noon', 'pm', 'close', 'uspre', 'us1', 'us2', 'usclose'];
  function typeMeta(t) { return TYPES[t] || { label: '시황', icon: '📰', market: 'kr', short: '시황', at: '', color: '#6d5efc' }; }

  var state = {
    open: false, loading: false, tab: 'latest', date: '', err: '',
    auto: null,        // 마지막 latest 응답 { type, date, report, recent }
    recent: [],
    cache: {},         // 'type|date' → response
    seq: 0,
    metricsAll: false, // 지표 그리드 12개 먼저 → '지표 더 보기' 로 전체
    live: null,        // /report/live 응답
    liveT: 0,
  };

  function $(sel) { return document.querySelector(sel); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }
  function toast(msg, ms) {
    try { if (typeof window.toast === 'function') { window.toast(msg, ms); return; } } catch (_) {}
    try { window.dispatchEvent(new CustomEvent('ml:toast', { detail: { msg: msg, ms: ms } })); } catch (_) {}
  }
  function kstNow() { return new Date(Date.now() + 9 * 3600e3); }
  function hmOfIso(iso) {
    var t = Date.parse(iso || '');
    if (!isFinite(t)) return '';
    var d = new Date(t + 9 * 3600e3);
    return String(d.getUTCHours()).padStart(2, '0') + ':' + String(d.getUTCMinutes()).padStart(2, '0');
  }
  function badgeText(type) {
    var m = typeMeta(type);
    return m.icon + ' ' + m.label;
  }

  /* ── 배너 ─────────────────────────────────────────── */
  var banner = null;
  function buildBanner() {
    if (banner) return banner;
    var el = document.createElement('button');
    el.type = 'button';
    el.id = 'reportBanner';
    el.className = 'w483 w483-banner';
    el.setAttribute('aria-label', '마켓라이브 시황 리포트 열기');
    el.innerHTML = ''
      + '<div class="w483-bn-top">'
      + '  <span class="w483-bn-ic" aria-hidden="true">📰</span>'
      + '  <b class="w483-bn-t">마켓라이브 시황 리포트</b>'
      + '  <span class="w483-bn-badge" id="reportBannerBadge" hidden>장전</span>'
      + '  <span class="w483-bn-date" id="reportBannerDate"></span>'
      + '</div>'
      + '<p class="w483-bn-sum" id="reportBannerSum">리포트를 불러오는 중…</p>'
      + '<div class="w483-bn-foot"><span id="reportBannerAt">국장 4타임 · 미장 4타임 = 하루 8번 자동 발행</span><span class="w483-bn-go">리포트 보기 ›</span></div>';
    el.addEventListener('click', function () { open(null, null); });
    banner = el;
    return el;
  }
  function mountBanner() {
    var slot = document.getElementById('v480HomeTopSlot');
    if (!slot) return false;
    var el = buildBanner();
    if (el.parentNode !== slot || slot.firstChild !== el) slot.insertBefore(el, slot.firstChild);
    return true;
  }
  function renderBanner(j) {
    mountBanner();
    if (!banner) return;
    var r = j && j.report;
    var badge = $('#reportBannerBadge'), dateEl = $('#reportBannerDate'), sum = $('#reportBannerSum'), at = $('#reportBannerAt');
    if (!r) {
      if (badge) badge.hidden = true;
      if (sum) sum.textContent = (j && j.message) || '리포트를 준비하고 있어요. 잠시 뒤 다시 확인해 주세요.';
      return;
    }
    var type = j.type || r.type;
    var meta = typeMeta(type);
    if (badge) {
      badge.hidden = false;
      badge.textContent = meta.icon + ' ' + meta.label;
      badge.className = 'w483-bn-badge' + (meta.market === 'us' ? ' us' : '');
      badge.setAttribute('data-t', type);
    }
    if (dateEl) dateEl.textContent = (r.date || '').replace(/-/g, '.');
    if (sum) sum.textContent = r.preview || (r.summary && r.summary[0]) || r.title || '';
    if (at) at.textContent = (j.pending ? '최근 리포트 · ' : '') + (hmOfIso(r.generatedAt) ? hmOfIso(r.generatedAt) + ' KST 발행' : '') + (r.source === 'ai' ? ' · AI 편집' : ' · 자동 정리');
  }

  /* ── 모달 ─────────────────────────────────────────── */
  var modalBuilt = false;
  function buildModal() {
    if (modalBuilt) return;
    modalBuilt = true;
    var back = document.createElement('div');
    back.id = 'reportBack';
    back.className = 'w483-backdrop';
    back.hidden = true;
    var m = document.createElement('div');
    m.id = 'reportModal';
    m.className = 'w483-modal';
    m.hidden = true;
    m.setAttribute('role', 'dialog');
    m.setAttribute('aria-modal', 'true');
    m.setAttribute('aria-labelledby', 'reportTitle');
    var tabs = '<button type="button" class="w483-tab latest" role="tab" data-rtab="latest" aria-selected="true">최신</button>';
    tabs += '<span class="w483-tsep" aria-hidden="true">국장</span>';
    ['pre', 'noon', 'pm', 'close'].forEach(function (t) {
      tabs += '<button type="button" class="w483-tab" role="tab" data-rtab="' + t + '">' + typeMeta(t).icon + ' ' + typeMeta(t).short + '</button>';
    });
    tabs += '<span class="w483-tsep" aria-hidden="true">미장</span>';
    ['uspre', 'us1', 'us2', 'usclose'].forEach(function (t) {
      tabs += '<button type="button" class="w483-tab" role="tab" data-rtab="' + t + '">' + typeMeta(t).icon + ' ' + typeMeta(t).short + '</button>';
    });
    m.innerHTML = ''
      + '<div class="w483-m-top">'
      + '  <span class="w483-m-brand" id="reportTitle">📰 마켓라이브 시황 리포트</span>'
      + '  <span class="w483-m-date" id="reportDateLbl"></span>'
      + '  <button type="button" class="w483-x" id="reportClose" aria-label="닫기">✕</button>'
      + '</div>'
      + '<div class="w483-tabs" role="tablist" aria-label="리포트 타임">' + tabs + '</div>'
      + '<div class="w483-dates" id="reportDates" aria-label="최근 발행 리포트"></div>'
      + '<div class="w483-scroll" id="reportBody"></div>'
      + '<div class="w483-acts">'
      + '  <button type="button" class="w483-act primary" id="reportCopy">📋 단톡방 텍스트 복사</button>'
      + '  <button type="button" class="w483-act" id="reportCard">📷 카드 이미지 저장/공유</button>'
      + '  <button type="button" class="w483-act" id="reportLink">🔗 링크 공유</button>'
      + '</div>';
    document.body.appendChild(back);
    document.body.appendChild(m);
    back.addEventListener('click', close);
    m.querySelector('#reportClose').addEventListener('click', close);
    m.querySelector('.w483-tabs').addEventListener('click', function (e) {
      var b = e.target.closest('[data-rtab]');
      if (!b) return;
      var tab = b.getAttribute('data-rtab');
      if (tab === state.tab && !state.date) return;
      load(tab, '');
    });
    m.querySelector('#reportDates').addEventListener('click', function (e) {
      var b = e.target.closest('[data-rdate]');
      if (!b) return;
      load(b.getAttribute('data-rtype') || state.tab, b.getAttribute('data-rdate') || '');
    });
    m.querySelector('#reportCopy').addEventListener('click', onCopy);
    m.querySelector('#reportCard').addEventListener('click', onCard);
    m.querySelector('#reportLink').addEventListener('click', onLink);
  }
  function setOpen(v) {
    state.open = !!v;
    var back = $('#reportBack'), m = $('#reportModal');
    if (back) back.hidden = !v;
    if (m) m.hidden = !v;
    try { document.documentElement.classList.toggle('w483-open', !!v); } catch (_) {}
  }
  function close() { if (state.open) setOpen(false); }
  function isOpen() { return state.open; }

  function open(tab, date) {
    buildModal();
    setOpen(true);
    var t = tab || 'latest';
    if (!state.auto) loadAuto();
    load(t, date || '');
  }
  function openFromDeepLink() {
    buildModal();
    setOpen(true);
    loadAuto();
    load('latest', '');
  }
  /* 지금 시각 기준으로 가장 최근에 발행됐어야 할 타임 (안내 문구용) */
  function defaultTab() {
    var p = kstNow();
    var dow = p.getUTCDay(), mins = p.getUTCHours() * 60 + p.getUTCMinutes();
    if (dow >= 1 && dow <= 5) {
      if (mins >= 15 * 60 + 40) return 'close';
      if (mins >= 13 * 60 + 30) return 'pm';
      if (mins >= 11 * 60 + 30) return 'noon';
      if (mins >= 8 * 60 + 25) return 'pre';
    }
    if (mins >= 22 * 60 + 30 || mins < 1 * 60 + 30) return 'uspre';
    if (mins < 4 * 60) return 'us1';
    if (mins < 6 * 60 + 15) return 'us2';
    return 'usclose';
  }

  function renderTabs() {
    var tabs = document.querySelectorAll('#reportModal [data-rtab]');
    for (var i = 0; i < tabs.length; i++) {
      var key = tabs[i].getAttribute('data-rtab');
      var on = !state.date && key === state.tab;
      tabs[i].classList.toggle('on', on);
      tabs[i].setAttribute('aria-selected', on ? 'true' : 'false');
    }
    var host = $('#reportDates');
    if (!host) return;
    var list = (state.recent || []).slice(0, 14);
    var html = '';
    if (list.length) {
      list.forEach(function (x) {
        var meta = typeMeta(x.type);
        var on = state.date === x.date && state.tab === x.type;
        html += '<button type="button" class="w483-dchip' + (on ? ' on' : '') + '" data-rdate="' + esc(x.date) + '" data-rtype="' + esc(x.type) + '">'
          + esc(String(x.date || '').slice(5).replace('-', '.')) + ' ' + meta.icon + ' ' + esc(meta.short) + '</button>';
      });
    }
    host.innerHTML = html;
    host.hidden = !html;
  }

  function skelHtml() {
    return '<div class="w483-skel" aria-label="리포트 불러오는 중"><i class="big"></i><i></i><i></i><i></i><i></i><i></i><i></i><i style="width:60%"></i></div>';
  }

  function loadAuto() {
    var p = fetchJson(WORKER + '/report/daily?type=latest');
    return p.then(function (j) {
      if (!j || !j.ok) { if (j && j.message) renderBanner(j); return j; }
      state.auto = j;
      state.recent = j.recent || state.recent || [];
      renderBanner(j);
      try { sessionStorage.setItem(CACHE_KEY, JSON.stringify({ t: Date.now(), j: j })); } catch (_) {}
      return j;
    }).catch(function () { return null; });
  }

  function fetchJson(url) {
    return fetch(url, { cache: 'no-store', mode: 'cors' }).then(function (r) {
      return r.json().catch(function () { return { ok: false, error: 'HTTP ' + r.status }; });
    });
  }

  /* 타임·날짜 전환 → 리포트 로드 */
  function load(tab, date) {
    state.tab = tab || 'latest';
    state.date = date || '';
    state.err = '';
    state.metricsAll = false;
    renderTabs();
    var key = state.tab + '|' + (state.date || '');
    var hit = state.cache[key];
    if (hit && hit.ok && hit.report) {
      state.cur = hit;
      renderReport(hit);
      if (!state.date) loadLive(false);
      return;
    }
    var seq = ++state.seq;
    state.loading = true;
    var body = $('#reportBody');
    if (body) body.innerHTML = skelHtml();
    setActionsEnabled(false);
    var url = WORKER + '/report/daily?type=' + encodeURIComponent(state.tab) + (state.date ? '&date=' + encodeURIComponent(state.date) : '');
    fetchJson(url).then(function (j) {
      if (seq !== state.seq) return;
      state.loading = false;
      if (j && j.recent) { state.recent = j.recent; renderTabs(); }
      if (j && j.ok && j.report) {
        state.cache[key] = j;
        state.cur = j;
        renderReport(j);
        if (!state.date) loadLive(false);
        if (j.pending && j.message) toast(j.message, 2600);
      } else {
        state.cur = null;
        renderEmpty(j);
      }
    }).catch(function () {
      if (seq !== state.seq) return;
      state.loading = false;
      renderEmpty({ ok: false, message: '리포트를 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요.' });
    });
  }

  function renderEmpty(j) {
    var body = $('#reportBody');
    if (!body) return;
    var meta = typeMeta(state.tab === 'latest' ? defaultTab() : state.tab);
    var msg = (j && j.message) || (meta.label + ' 리포트는 ' + meta.at + '에 자동 발행돼요.');
    if (msg.indexOf(meta.label) === 0) msg = msg.slice(meta.label.length).replace(/^\s+/, '');   // 제목과 겹치는 라벨은 한 번만
    body.innerHTML = '<div class="w483-empty">' + meta.icon + ' <b>' + esc(meta.label) + ' 리포트</b><br>' + esc(msg)
      + '<br><button type="button" class="w483-retry" id="reportRetry">↻ 다시 불러오기</button></div>';
    var rb = $('#reportRetry');
    if (rb) rb.addEventListener('click', function () { delete state.cache[state.tab + '|' + (state.date || '')]; load(state.tab, state.date); });
    setActionsEnabled(false);
  }

  function metricHtml(m) {
    var cls = m.dir === 'up' ? 'up' : m.dir === 'down' ? 'down' : 'flat';
    var tail = m.pctText || (m.chgText ? '(' + m.chgText + ')' : '');
    var sub = m.sub && m.sub !== '美 전일' && m.sub !== '美' && m.sub !== '국내' ? '<span class="w483-mc-sub">' + esc(m.sub) + '</span>' : '';
    return '<div class="w483-mc' + (m.live ? ' w483-mc-live' : '') + '">'
      + '<span class="w483-mc-l">' + esc(m.label) + '</span>'
      + '<b class="w483-mc-v">' + esc(m.value) + '</b>'
      + '<span class="w483-mc-c ' + cls + '">' + esc(tail) + sub + '</span>'
      + '</div>';
  }
  function visibleMetrics(rep) {
    var all = (rep && rep.metrics) || [];
    return state.metricsAll ? all : all.slice(0, 12);
  }

  /* ══ v4.8.9 · 리포트 본문 구조화 — 콤마 줄글을 표·리스트·짧은 문단으로 ══
     기존 KV 리포트(AI·결정형 줄글)와 새 리포트(줄바꿈·불릿) 모두 같은 파서를 거친다. */
  var KR_COUNTRY = { 'Japan': '일본', 'United States': '미국', 'US': '미국', 'USA': '미국', 'Malaysia': '말레이시아', 'UK': '영국', 'United Kingdom': '영국', 'China': '중국', 'Eurozone': '유로존', 'Germany': '독일', 'Canada': '캐나다', 'Australia': '호주', 'France': '프랑스', 'Switzerland': '스위스', 'New Zealand': '뉴질랜드' };
  function cleanName(s) { return String(s == null ? '' : s).replace(/^\s*[•·]\s*/, '').replace(/\s*(?:은|는|이|가)$/, '').trim(); }
  function clipText(s, n) { s = String(s == null ? '' : s).trim(); return s.length > n ? s.slice(0, n - 1).trimEnd() + '…' : s; }
  function dirOf(s) { s = String(s == null ? '' : s); if (/^\+/.test(s) || /순매수/.test(s)) return 'up'; if (/^-/.test(s) || /순매도/.test(s)) return 'down'; return 'flat'; }
  function fmtInline(text) {
    var s = esc(text);
    s = s.replace(/([+-]\d+(?:\.\d+)?%)/g, function (m) { return '<span class="w483-t' + (m.charAt(0) === '-' ? 'down' : 'up') + '">' + m + '</span>'; });
    s = s.replace(/순매수/g, '<span class="w483-tup">순매수</span>').replace(/순매도/g, '<span class="w483-tdown">순매도</span>');
    return s;
  }
  function splitSentences(text) {
    var t = String(text || '').replace(/\s+/g, ' ').trim();
    var out = [], start = 0;
    for (var i = 0; i < t.length; i++) {
      var ch = t.charAt(i);
      if (ch === '.' || ch === '!' || ch === '?') {
        if (t.charAt(i + 1) === ' ') {
          var nx = t.charAt(i + 2);
          if (nx && /[가-힣A-Z(~"'“‘\[]/.test(nx)) {
            out.push(t.slice(start, i + 1).trim());
            start = i + 2; i += 1;
          }
        }
      }
    }
    if (start < t.length) out.push(t.slice(start).trim());
    return out.filter(function (x) { return !!x; });
  }
  function splitClauses(s, maxLen) {
    if (s.length <= maxLen + 30) return [s];
    var parts = s.split(', ');
    var out = [], cur = '';
    parts.forEach(function (p) {
      if (!cur) cur = p;
      else if (cur.length + 2 + p.length <= maxLen) cur += ', ' + p;
      else { out.push(cur + ','); cur = p; }
    });
    if (cur) out.push(cur);
    return out;
  }
  function chunkProse(text, maxLen) {
    maxLen = maxLen || 100;
    var sents = splitSentences(text);
    var chunks = [], cur = '';
    function flush() { if (cur) { chunks.push(cur); cur = ''; } }
    sents.forEach(function (s) {
      if (s.length > maxLen + 20) {
        flush();
        splitClauses(s, maxLen).forEach(function (c) { chunks.push(c); });
        return;
      }
      if (!cur) cur = s;
      else if (cur.length + 1 + s.length <= maxLen) cur += ' ' + s;
      else { flush(); cur = s; }
    });
    flush();
    return chunks;
  }
  /* 시간외: “마이크론 정규장 859.81 (+7.24%) → 프리마켓 799.30 (-7.04%)” */
  function parseExtLine(line) {
    var re = /([가-힣A-Za-z0-9.&]+)\s*[:：]?\s*정규장\s+([+\-]?[\d,]+(?:\.\d+)?)\s*\(([+\-]?[\d.]+%)\)\s*(?:→|->)\s*(프리마켓|애프터마켓|시간외)\s*([+\-]?[\d,]+(?:\.\d+)?)\s*\(([+\-]?[\d.]+%)\)/g;
    var rows = [], m, first = -1, last = 0, label = '';
    while ((m = re.exec(line))) {
      if (first < 0) first = m.index;
      last = re.lastIndex;
      if (!label) label = m[4];
      rows.push({ name: cleanName(m[1]), regV: m[2], regP: m[3], extV: m[5], extP: m[6] });
    }
    if (!rows.length) return null;
    var before = line.slice(0, first).replace(/^[\s•·,\-]+/, '').trim();
    var after = line.slice(last).replace(/^[\s,]+/, '').trim();
    after = after.replace(/^(?:으로|로)\s+/, '').replace(/^(?:(?:거래\s*)?중)?(?:입니다|이다|중입니다)[.!]?$/, '').trim();
    if (before && /(?:에서는|에서|에는|은|는)$/.test(before)) before = '';
    if (before && before.length < 4) before = '';
    return { block: { type: 'ext', rows: rows, extLabel: label, caption: '' }, before: before, after: after };
  }
  /* 수급: “코스피: 외국인 2,582억원 순매도 · 기관 2,238억원 순매수 · 개인 37억원 순매수” */
  function parseFlowLine(line) {
    var re = /(?:^|[\s•])(코스피|코스닥)?\s*[:：]?\s*(?:수급은\s*)?(?:코스피|코스닥)?\s*외국인(?:은)?\s+([\d,]+)\s*억원\s*(순매수|순매도)\s*[·,]\s*기관(?:은)?\s+([\d,]+)\s*억원\s*(순매수|순매도)\s*[·,]\s*개인(?:은)?\s+([\d,]+)\s*억원\s*(순매수|순매도)/;
    var m = line.match(re);
    if (!m) return null;
    var mk = m[1] || (line.match(/코스피|코스닥/) || [''])[0];
    var row = { market: mk || '수급', foreign: { v: m[2], dir: m[3] }, inst: { v: m[4], dir: m[5] }, per: { v: m[6], dir: m[7] } };
    var after = line.slice(m.index + m[0].length).replace(/^[\s,]*/, '').replace(/^(?:(?:거래\s*)?중)?(?:입니다|이다)[.!]?$/, '').trim();
    return { block: { type: 'flow', rows: [row], caption: '' }, after: after };
  }
  /* 콤마로 나열된 시세 목록: “다우 48,973.79 (+2.21%), S&P500 7,196.60 (+3.19%)…” */
  function parseQuotesMulti(sent) {
    var pcts = sent.match(/\([+-]?\d+(?:\.\d+)?%\)/g) || [];
    if (pcts.length < 2) return null;
    if (sent.indexOf(', ') < 0 && sent.indexOf(' · ') < 0) return null;
    var raw = sent.replace(/^[\s•·]+/, '').replace(/[.!]?\s*$/, '');
    var parts = raw.split(/\s*,\s+|\s+·\s+/).map(function (x) { return x.trim(); }).filter(Boolean);
    var rows = [], caption = '';
    for (var i = 0; i < parts.length; i++) {
      var m = parts[i].match(/^(.+?)\s+((?:\$)?[\d,]+(?:\.\d+)?(?:원|%|\$)?)\s*\(([+-]?[\d.]+%)\)\s*(.*)$/);
      if (!m) return null;
      var nm = m[1].trim();
      if (i === 0) {
        var lm = nm.match(/^(.*(?:은|는|이|가|:))\s+(.+)$/);
        if (lm) { caption = lm[1].replace(/[:：]\s*$/, '').replace(/\s*(?:은|는|이|가)$/, '').trim(); nm = lm[2].trim(); }
      }
      rows.push({ name: cleanName(nm), val: m[2], pct: m[3] });
    }
    if (rows.length < 2) return null;
    return { block: { type: 'quotes', caption: caption, rows: rows } };
  }
  /* 한 항목 시세 문장: “원/달러 환율은 1,340.13원 (0.28, +0.02%)입니다.” 등 */
  function parseSingleQuote(line) {
    var s = String(line || '').replace(/^[\s•·]+/, '').trim();
    if (!s || s.length > 150) return null;
    if (/[.!?]\s+\S/.test(s)) return null;
    var m = s.match(/^(.+?)(?:은|는)\s*(?:배럴당\s*)?((?:\$)?[\d,]+(?:\.\d+)?(?:원|%|\$)?)\s*\(([^()]+)\)\s*(?:(?:이고|이며|입니다|를 기록했습니다|에 거래 중입니다|로 마감했습니다)\.?)?$/);
    if (!m) {
      m = s.match(/^([가-힣A-Za-z][가-힣A-Za-z0-9.& ]*?)\s+((?:\$)?[\d,]+(?:\.\d+)?(?:원|%)?)\s*\(([^()]+)\)\s*\.?$/);
      if (!m) {
        var m2 = s.match(/^(.+?)(?:은|는)\s*((?:\$)?[\d,]+(?:\.\d+)?(?:원|%)?)입니다\.?$/);
        if (m2) return { name: cleanName(m2[1]), val: m2[2], pct: '' };
        return null;
      }
    }
    var inner = m[3].trim();
    var toks = inner.split(/\s*,\s*/);
    var pct = toks.length > 1 ? (toks.filter(function (x) { return /[+-]?[\d.]+%/.test(x); }).pop() || toks[toks.length - 1]) : toks[0];
    if (!/[+-]?\d/.test(pct)) return null;
    return { name: cleanName(m[1]), val: m[2], pct: pct };
  }
  function parseDramLine(txt) {
    var s = String(txt || '').trim().replace(/^[•·]\s*/, '');
    var m = s.match(/^(.+?)\s+(?:평균가\s+)?((?:\$)?[\d,]+(?:\.\d+)?)\s*\((\d{4}-\d{2}-\d{2})\)$/);
    if (!m) return null;
    return { name: cleanName(m[1]), val: m[2], pct: m[3].slice(5).replace('-', '.') };
  }
  function parseEventLine(txt) {
    var s = String(txt || '').trim().replace(/^[•·]\s*/, '');
    var m = s.match(/^(\d{1,2}:\d{2})\s+(.+)$/);
    if (!m) return null;
    var time = m[1], rest = m[2].trim(), country = '', body = '';
    var keys = Object.keys(KR_COUNTRY).sort(function (a, b) { return b.length - a.length; });
    for (var i = 0; i < keys.length; i++) {
      if (rest.indexOf(keys[i] + ' ') === 0) { country = KR_COUNTRY[keys[i]]; body = rest.slice(keys[i].length).trim(); break; }
    }
    if (!country) {
      var sp = rest.indexOf(' ');
      if (sp < 0) return null;
      country = rest.slice(0, sp); body = rest.slice(sp + 1).trim();
    }
    if (!body) return null;
    var meta = '';
    var mm = body.match(/^(.*?)\s*\(([^()]*(?:예상|이전|실제)[^()]*)\)\s*$/);
    if (mm) { body = mm[1].trim(); meta = mm[2].trim(); }
    return { time: time, country: country, event: body, meta: meta };
  }
  function parseEventsText(txt) {
    return String(txt || '').split(/\s+·\s+/).map(parseEventLine).filter(Boolean);
  }
  function parseHeadItem(txt) {
    var m = String(txt || '').trim().replace(/^[•·]\s*/, '').match(/^\[([^\]]+)\]\s*(.+)$/);
    if (!m) return null;
    var title = m[2].trim(), desc = '';
    var d = title.indexOf(' — ');
    if (d > 0) { desc = title.slice(d + 3).trim(); title = title.slice(0, d).trim(); }
    return { src: m[1].trim(), title: title, desc: clipText(desc, 140) };
  }
  function safeParseBlocks(sec, rep) {
    try { return parseSectionBlocks(sec, rep); } catch (_) { return (sec.paras || []).map(function (p) { return { type: 'prose', text: String(p || '') }; }); }
  }
  function parseSectionBlocks(sec, rep) {
    var blocks = [];
    function push(b) {
      if (!b) return;
      var last = blocks[blocks.length - 1];
      if (last && last.type === b.type) {
        if (b.type === 'quotes') {
          if (!b.caption || last.caption === b.caption) {
            last.rows = last.rows.concat(b.rows);
            if (b.caption && !last.caption) last.caption = b.caption;
            return;
          }
        } else if (b.type === 'ext' || b.type === 'flow') {
          last.rows = last.rows.concat(b.rows);
          if (b.extLabel && !last.extLabel) last.extLabel = b.extLabel;
          if (b.caption && !last.caption) last.caption = b.caption;
          return;
        } else if (b.type === 'events' || b.type === 'heads') {
          if (!b.caption || last.caption === b.caption) { last.rows = last.rows.concat(b.rows); return; }
        }
      }
      blocks.push(b);
    }
    function prose(t) {
      t = String(t || '').trim();
      if (!t) return;
      chunkProse(t).forEach(function (c) { push({ type: 'prose', text: c }); });
    }
    function sentence(s) {
      s = String(s || '').trim();
      if (!s) return;
      var ex = parseExtLine(s);
      if (ex) { if (ex.before) prose(ex.before); push(ex.block); if (ex.after) splitSentences(ex.after).forEach(sentence); return; }
      var fl = parseFlowLine(s);
      if (fl) { push(fl.block); if (fl.after) splitSentences(fl.after).forEach(sentence); return; }
      var qm = parseQuotesMulti(s);
      if (qm) { push(qm.block); return; }
      var sq = parseSingleQuote(s);
      if (sq) { push({ type: 'quotes', caption: '', rows: [sq] }); return; }
      prose(s);
    }
    function bodyLines(lines, caption) {
      var pendingCap = caption || '';
      for (var li = 0; li < lines.length; li++) {
        var raw = String(lines[li] || '').trim();
        if (!raw) continue;
        var isBullet = /^[•·]\s*/.test(raw);
        var body = raw.replace(/^[•·]\s*/, '').trim();
        if (!body) continue;
        if (pendingCap && /일정\s*$/.test(pendingCap)) {
          var ev = parseEventLine(body);
          if (ev) { push({ type: 'events', caption: pendingCap, rows: [ev] }); continue; }
        }
        if (pendingCap && /헤드라인\s*$/.test(pendingCap)) {
          var hi = parseHeadItem(body);
          if (hi) { push({ type: 'heads', caption: pendingCap, rows: [hi] }); continue; }
        }
        if (isBullet) {
          var ex = parseExtLine(body);
          if (ex) {
            if (ex.before) prose(ex.before);
            var eb = ex.block; if (pendingCap && !eb.caption) eb.caption = pendingCap;
            push(eb);
            if (ex.after) splitSentences(ex.after).forEach(prose);
            continue;
          }
          var fl = parseFlowLine(body);
          if (fl) { if (pendingCap && !fl.block.caption) fl.block.caption = pendingCap; push(fl.block); if (fl.after) prose(fl.after); continue; }
          var sq = parseSingleQuote(body) || parseDramLine(body);
          if (sq) { push({ type: 'quotes', caption: pendingCap || '', rows: [sq] }); continue; }
          splitSentences(body).forEach(sentence);
          continue;
        }
        // 비불릿 줄: 다음 줄이 불릿이고 짧은 라벨이면 새 캡션으로 삼는다 (예: “DRAMeXchange 현물가”)
        var nxt = lines[li + 1] != null ? String(lines[li + 1]).trim() : '';
        if (/^[•·]\s*/.test(nxt) && body.length <= 34 && !/[.!?]$/.test(body)) { pendingCap = body; continue; }
        pendingCap = caption || '';
        splitSentences(body).forEach(sentence);
      }
    }
    (sec.paras || []).forEach(function (para, pi) {
      var txt = String(para || '').replace(/\r/g, '').trim();
      if (!txt) return;
      var lines = txt.split('\n').map(function (x) { return x.trim(); }).filter(Boolean);
      var mEv = txt.match(/^((?:오늘|내일|다음|모레)?\s*주요\s*일정)\s*[:：]\s*([\s\S]+)$/);
      if (mEv) {
        var evs = parseEventsText(mEv[2]);
        if (evs.length) { push({ type: 'events', caption: mEv[1].replace(/\s+/g, ' ').trim(), rows: evs }); return; }
      }
      var mHd = txt.match(/^(주요\s*헤드라인)\s*[:：]\s*([\s\S]+)$/);
      if (mHd) {
        var hds = mHd[2].split(/\s+\/\s+(?=\[)/).map(parseHeadItem).filter(Boolean);
        if (hds.length) { push({ type: 'heads', caption: '주요 헤드라인', rows: hds.slice(0, 6) }); return; }
      }
      if (lines.length > 1 && !/^[•·]/.test(lines[0]) && /^[•·]/.test(lines[1])) {
        var cap = lines[0].replace(/[:：]\s*$/, '').trim();
        bodyLines(lines.slice(1), cap);
        return;
      }
      bodyLines(lines, '');
    });
    return blocks;
  }
  /* 한눈에 보기 — 항목별 칩 */
  function parseChip(p) {
    var s = String(p || '').trim();
    if (!s) return null;
    if (/→|->/.test(s)) return { kind: 'wide', text: s };
    var m = s.match(/^(.+?)\s+((?:\$)?[\d,]+(?:\.\d+)?(?:원|%|\$)?)\s*\(([+-]?[\d.,]+%?)\)$/);
    if (m) return { kind: 'pair', name: cleanName(m[1]), val: m[2], pct: m[3] };
    m = s.match(/^(.+?)\s+([+-]?\d[\d,.]*%)$/);
    if (m) return { kind: 'pct', name: cleanName(m[1]), pct: m[2] };
    m = s.match(/^(.+?)\s+((?:\$)?[\d,]+(?:\.\d+)?(?:원|%)?)$/);
    if (m) return { kind: 'pair', name: cleanName(m[1]), val: m[2], pct: '' };
    return { kind: 'wide', text: s };
  }
  function parseSummaryItem(s) {
    var t = String(s || '').trim(), label = '';
    var m = t.match(/^(.{1,28}?):\s+(.+)$/);
    if (m) { label = m[1].trim(); t = m[2].trim(); }
    var parts = t.split(/\s*·\s*|\s*,\s+/).map(function (x) { return x.trim(); }).filter(Boolean);
    var chips = parts.map(parseChip).filter(Boolean).reduce(function (acc, c) {
      var prev = acc[acc.length - 1];
      if (c.kind === 'pct' && c.name === '시간외' && prev && prev.kind === 'pct' && /정규장$/.test(prev.name)) {
        acc[acc.length - 1] = { kind: 'wide', text: prev.name + ' ' + prev.pct + ' → 시간외 ' + c.pct };
      } else acc.push(c);
      return acc;
    }, []);
    if (!chips.length) chips = [{ kind: 'wide', text: t }];
    return { label: label, chips: chips, raw: s };
  }
  function chipText(c) {
    if (c.kind === 'pair') return c.name + ' ' + c.val + (c.pct ? ' (' + c.pct + ')' : '');
    if (c.kind === 'pct') return c.name + ' ' + c.pct;
    return c.text || '';
  }
  function chipHtml(c) {
    if (c.kind === 'pair') {
      return '<span class="w483-chip"><em>' + esc(c.name) + '</em><b class="w483-num">' + esc(c.val) + '</b>' + (c.pct ? '<b class="w483-t' + dirOf(c.pct) + '">' + esc(c.pct) + '</b>' : '') + '</span>';
    }
    if (c.kind === 'pct') {
      return '<span class="w483-chip"><em>' + esc(c.name) + '</em><b class="w483-t' + dirOf(c.pct) + '">' + esc(c.pct) + '</b></span>';
    }
    return '<span class="w483-chip wide">' + fmtInline(c.text) + '</span>';
  }
  function renderSummary(r) {
    var arr = r.summary || [];
    if (!arr.length) return '';
    var html = '<div class="w483-sum"><h3>📌 한눈에 보기</h3><ul class="w483-sumlist">';
    arr.forEach(function (s) {
      var it = parseSummaryItem(s);
      html += '<li class="w483-sumli">' + (it.label ? '<span class="w483-sumlbl">' + esc(it.label) + '</span>' : '')
        + '<div class="w483-chips">' + it.chips.map(chipHtml).join('') + '</div></li>';
    });
    return html + '</ul></div>';
  }
  /* 본문 블록 → HTML (표·리스트) */
  function numCell(v, p) {
    return '<td class="r"><b class="w483-tv">' + esc(v) + '</b><span class="w483-tp w483-t' + dirOf(p) + '">' + esc(p) + '</span></td>';
  }
  function extTableHtml(b) {
    var lbl = b.extLabel === '애프터마켓' ? '애프터마켓' : (b.extLabel || '시간외');
    var capMain = String(b.caption || '시간외 시장').replace(/\s*\([^)]*\)\s*$/, '').trim() || '시간외 시장';
    var html = '<div class="w483-tblock"><div class="w483-tcap">' + esc(capMain) + '<span>정규장 → ' + esc(lbl) + '</span></div>'
      + '<div class="w483-tblwrap"><table class="w483-tbl"><colgroup><col style="width:30%"><col style="width:35%"><col style="width:35%"></colgroup>'
      + '<thead><tr><th class="l">종목</th><th class="r">정규장</th><th class="r">' + esc(lbl) + '</th></tr></thead><tbody>';
    b.rows.forEach(function (r) {
      html += '<tr><td class="l nm">' + esc(r.name) + '</td>' + numCell(r.regV, r.regP) + numCell(r.extV, r.extP) + '</tr>';
    });
    return html + '</tbody></table></div></div>';
  }
  function quotesHtml(b) {
    if (!b.rows || !b.rows.length) return '';
    var html = '<div class="w483-qblock">' + (b.caption ? '<div class="w483-qcap">' + esc(b.caption) + '</div>' : '') + '<div class="w483-qlist">';
    b.rows.forEach(function (r) {
      html += '<div class="w483-q"><span class="w483-qn">' + esc(r.name) + '</span><span class="w483-qv">' + esc(r.val) + '</span>'
        + (r.pct ? '<span class="w483-qp w483-t' + dirOf(r.pct) + '">' + esc(r.pct) + '</span>' : '<span class="w483-qp"></span>') + '</div>';
    });
    return html + '</div></div>';
  }
  function flowTableHtml(b) {
    if (!b.rows || !b.rows.length) return '';
    var cell = function (c) {
      var d = c.dir === '순매수' ? 'up' : c.dir === '순매도' ? 'down' : 'flat';
      return '<td class="r"><b class="w483-tv w483-t' + d + '">' + esc(c.v) + '<small>억원</small></b><span class="w483-tp w483-t' + d + '">' + esc(c.dir) + '</span></td>';
    };
    var html = '<div class="w483-tblock"><div class="w483-tcap">' + esc(b.caption || '투자자별 수급') + '<span>단위 억원</span></div>'
      + '<div class="w483-tblwrap"><table class="w483-tbl w483-flow"><colgroup><col style="width:22%"><col style="width:26%"><col style="width:26%"><col style="width:26%"></colgroup>'
      + '<thead><tr><th class="l">시장</th><th class="r">외국인</th><th class="r">기관</th><th class="r">개인</th></tr></thead><tbody>';
    b.rows.forEach(function (r) {
      html += '<tr><td class="l nm">' + esc(r.market) + '</td>' + cell(r.foreign) + cell(r.inst) + cell(r.per) + '</tr>';
    });
    return html + '</tbody></table></div></div>';
  }
  function eventsHtml(b) {
    if (!b.rows || !b.rows.length) return '';
    var html = '<div class="w483-evblock">' + (b.caption ? '<div class="w483-qcap">' + esc(b.caption) + '</div>' : '') + '<div class="w483-evlist">';
    b.rows.forEach(function (e) {
      html += '<div class="w483-ev"><span class="w483-evt">' + esc(e.time) + '</span>'
        + (e.country ? '<span class="w483-evc">' + esc(e.country) + '</span>' : '')
        + '<span class="w483-evb"><b>' + esc(e.event) + '</b>' + (e.meta ? '<i>' + esc(e.meta) + '</i>' : '') + '</span></div>';
    });
    return html + '</div></div>';
  }
  function headsHtml(b) {
    if (!b.rows || !b.rows.length) return '';
    var html = '<div class="w483-hlblock">' + (b.caption ? '<div class="w483-qcap">' + esc(b.caption) + '</div>' : '') + '<div class="w483-hlist">';
    b.rows.forEach(function (r) {
      html += '<div class="w483-hl"><em>' + esc(r.src) + '</em><div><b>' + esc(r.title) + '</b>'
        + (r.desc ? '<i>' + esc(r.desc) + '</i>' : '') + '</div></div>';
    });
    return html + '</div></div>';
  }
  function renderBlocks(blocks) {
    var html = '';
    (blocks || []).forEach(function (b) {
      if (b.type === 'prose') html += '<p class="w483-p">' + fmtInline(b.text) + '</p>';
      else if (b.type === 'ext') html += extTableHtml(b);
      else if (b.type === 'quotes') html += quotesHtml(b);
      else if (b.type === 'flow') html += flowTableHtml(b);
      else if (b.type === 'events') html += eventsHtml(b);
      else if (b.type === 'heads') html += headsHtml(b);
    });
    return html;
  }
  function renderReport(j) {
    var r = j.report;
    state.cur = j;
    var dateLbl = $('#reportDateLbl');
    if (dateLbl) dateLbl.textContent = (r.dateLabel || r.date) + (r.typeLabel ? ' · ' + r.typeLabel : '');
    renderTabs();
    var body = $('#reportBody');
    if (!body) return;
    var html = '';
    var allM = r.metrics || [];
    html += '<div class="w483-live" id="reportLiveLbl" hidden></div>';
    html += '<div class="w483-metrics" id="reportMetrics">' + visibleMetrics(r).map(metricHtml).join('') + '</div>';
    if (allM.length > 12) {
      html += '<button type="button" class="w483-more" id="reportMetricsMore">' + (state.metricsAll ? '지표 접기 ▴' : '지표 더 보기 (' + allM.length + ') ▾') + '</button>';
    }
    html += renderSummary(r);
    (r.sections || []).forEach(function (s) {
      html += '<div class="w483-sec"><h3>' + esc(s.icon || '') + ' ' + esc(s.title) + '</h3>'
        + renderBlocks(safeParseBlocks(s, r)) + '</div>';
    });
    if (r.strategy) html += '<div class="w483-strat"><b>🎯 한 줄 전략</b><span>' + fmtInline(r.strategy) + '</span></div>';
    if (r.headlines && r.headlines.length) {
      html += '<div class="w483-heads"><h3>📰 오늘의 헤드라인</h3>' + r.headlines.slice(0, 8).map(function (h) {
        var t = esc(h.title || '');
        var d = h.desc ? '<i>' + esc(h.desc) + '</i>' : '';
        return h.link ? '<a href="' + esc(h.link) + '" target="_blank" rel="noopener noreferrer"><em>' + esc(h.src || '') + '</em><span>' + t + d + '</span></a>'
          : '<a><em>' + esc(h.src || '') + '</em><span>' + t + d + '</span></a>';
      }).join('') + '</div>';
    }
    html += '<p class="w483-note">' + (r.source === 'ai' ? '🤖 Workers AI 편집 · ' : '⚙️ 수집 수치 자동 정리 · ')
      + esc((hmOfIso(r.generatedAt) || '') + ' KST 기준') + ' · 수치는 실시간 수집 시점 기준이며 투자 판단의 책임은 본인에게 있습니다.</p>';
    body.innerHTML = html;
    body.scrollTop = 0;
    var moreBtn = $('#reportMetricsMore');
    if (moreBtn) moreBtn.addEventListener('click', function () {
      state.metricsAll = !state.metricsAll;
      renderReport(state.cur);
    });
    setActionsEnabled(true);
  }

  /* ── 상단 지표 실시간 연동 (최신 타임을 볼 때만) ───────────── */
  function loadLive(force) {
    if (!force && state.live && Date.now() - state.liveT < LIVE_TTL) { applyLive(); return; }
    fetchJson(WORKER + '/report/live').then(function (j) {
      if (!j || !j.ok) return;
      state.live = j;
      state.liveT = Date.now();
      applyLive();
    }).catch(function () {});
  }
  function applyLive() {
    if (!state.live || !state.cur || !state.cur.report || state.date) return;
    var rep = state.cur.report;
    /* 발행 3시간이 지난 리포트는 실시간으로 덮지 않는다 — 그 시점 스냅샷을 그대로 보여 준다 */
    var gen = Date.parse(rep.generatedAt || '');
    if (isFinite(gen) && Date.now() - gen > 3 * 3600e3) return;
    var map = {};
    (state.live.items || []).forEach(function (it) { map[it.key] = it; });
    var n = 0;
    (rep.metrics || []).forEach(function (m) {
      var l = map[m.key];
      if (!l) return;
      m.value = l.value; m.chgText = l.chgText; m.pctText = l.pctText;
      m.pct = l.pct; m.dir = l.dir; m.live = true; n++;
    });
    var host = $('#reportMetrics');
    if (host && n) host.innerHTML = visibleMetrics(rep).map(metricHtml).join('');
    var lbl = $('#reportLiveLbl');
    if (lbl && n) {
      lbl.hidden = false;
      lbl.innerHTML = '● 실시간 ' + esc(state.live.asOfKST || '') + ' 기준 상단 지표 · 본문은 ' + esc(hmOfIso(rep.generatedAt) || '') + ' 발행 시점 분석';
    }
  }

  function setActionsEnabled(on) {
    ['#reportCopy', '#reportCard', '#reportLink'].forEach(function (s) {
      var b = $(s);
      if (b) b.disabled = !on;
    });
  }

  /* ── 액션 1 · 📋 단톡방 텍스트 복사 ─────────────────── */
  function copyToClipboard(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(function () { return true; }).catch(function () { return legacyCopy(text); });
    }
    return Promise.resolve(legacyCopy(text));
  }
  function legacyCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0;';
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand && document.execCommand('copy');
      ta.remove();
      return !!ok;
    } catch (_) { return false; }
  }
  /* v4.8.9 · 단톡방 복사 텍스트도 본문을 구조화해 항목별 줄바꿈으로 만든다 */
  function buildShareText(rep) {
    if (!rep) return '';
    var meta = typeMeta(rep.type);
    var lines = [];
    lines.push('📰 마켓라이브 ' + (rep.typeLabel || meta.label) + ' 리포트 | ' + String(rep.date || '').replace(/-/g, '.') + ' (' + (rep.dow || '') + ')');
    lines.push(meta.icon + ' ' + (meta.market === 'us' ? '미국 증시' : '국내 증시') + ' · ' + (rep.dateLabel || rep.date || ''));
    lines.push('━━━━━━━━━━━━━━━━');
    var ms = (rep.metrics || []).slice(0, 12);
    if (ms.length) {
      lines.push('📊 핵심 지표');
      ms.forEach(function (m) {
        var tail = m.pctText || (m.chgText ? '(' + m.chgText + ')' : '');
        var sub = m.sub && m.sub !== '美 전일' && m.sub !== '국내' && m.sub !== '실시간' && m.sub !== '美' ? ' [' + m.sub + ']' : '';
        lines.push('• ' + m.label + sub + ' ' + m.value + (tail ? ' ' + tail : ''));
      });
      lines.push('');
    }
    (rep.sections || []).forEach(function (s, si) {
      var head = String(s.title || '');
      lines.push(/^\d+\./.test(head) ? head : ((s.no || si + 1) + '. ' + head));
      safeParseBlocks(s, rep).forEach(function (b) {
        if (b.type === 'prose') { lines.push('• ' + b.text); return; }
        if (b.type === 'quotes') {
          if (b.caption) lines.push('  ▸ ' + b.caption);
          b.rows.forEach(function (r) { lines.push('• ' + r.name + ': ' + r.val + (r.pct ? ' (' + r.pct + ')' : '')); });
          return;
        }
        if (b.type === 'ext') {
          lines.push('  ▸ ' + String(b.caption || '시간외 시장').replace(/\s*\([^)]*\)\s*$/, '').trim() + ' (' + (b.extLabel || '시간외') + ')');
          b.rows.forEach(function (r) { lines.push('• ' + r.name + ': 정규장 ' + r.regV + ' (' + r.regP + ') → ' + (b.extLabel || '시간외') + ' ' + r.extV + ' (' + r.extP + ')'); });
          return;
        }
        if (b.type === 'flow') {
          lines.push('  ▸ ' + (b.caption || '투자자별 수급'));
          b.rows.forEach(function (r) {
            lines.push('• ' + r.market + ' 수급: 외국인 ' + r.foreign.v + '억원 ' + r.foreign.dir + ' · 기관 ' + r.inst.v + '억원 ' + r.inst.dir + ' · 개인 ' + r.per.v + '억원 ' + r.per.dir);
          });
          return;
        }
        if (b.type === 'events') {
          lines.push('  ▸ ' + (b.caption || '주요 일정'));
          b.rows.forEach(function (e) { lines.push('• ' + e.time + ' ' + (e.country || '') + ' ' + e.event + (e.meta ? ' (' + e.meta + ')' : '')); });
          return;
        }
        if (b.type === 'heads') {
          lines.push('  ▸ ' + (b.caption || '주요 헤드라인'));
          b.rows.forEach(function (h) { lines.push('• [' + h.src + '] ' + h.title + (h.desc ? ' — ' + clipText(h.desc, 90) : '')); });
          return;
        }
      });
      lines.push('');
    });
    var stratLines = [];
    if (rep.strategy) { stratLines.push('🎯 한 줄 전략: ' + rep.strategy); }
    var foot = '\n👉 실시간 차트·수급: ' + DEEPLINK;
    var LIMIT = 2800;
    var body = lines.join('\n').replace(/\n{3,}/g, '\n\n').trim();
    var tail = (stratLines.length ? '\n\n' + stratLines.join('\n') : '') + foot;
    if (body.length + tail.length > LIMIT) {
      var allowed = LIMIT - tail.length - 12;
      var out = [], used = 0, arr = body.split('\n');
      for (var i = 0; i < arr.length; i++) {
        if (used + arr[i].length + 1 > allowed) break;
        out.push(arr[i]); used += arr[i].length + 1;
      }
      while (out.length && (/^\d+\.\s/.test(out[out.length - 1]) || /^\s*▸/.test(out[out.length - 1]) || !out[out.length - 1])) out.pop();
      body = out.join('\n').trimEnd() + '\n…';
    }
    return body + tail;
  }
  function shareTextOf() {
    var j = state.cur;
    if (!j || !j.report) return '';
    try { var t = buildShareText(j.report); if (t) return t; } catch (_) {}
    return j.shareText || j.report.shareText || '';
  }
  function onCopy() {
    var text = shareTextOf();
    if (!text) { toast('복사할 리포트가 없어요'); return; }
    copyToClipboard(text).then(function (ok) {
      if (ok) toast('📋 단톡방에 붙여넣을 텍스트를 복사했어요!', 2400);
      else toast('복사가 안 됐어요 · 길게 눌러 직접 복사해 주세요', 2600);
    });
  }

  /* ── 액션 2 · 📷 카드 이미지 (1080px 다크 네이비 세로 자동) ── */
  var CARD_FONT = '"Pretendard Variable", Pretendard, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif';
  function wrapLines(ctx, text, maxW, maxLines) {
    var words = String(text || '').replace(/\s+/g, ' ').trim().split(' ').filter(Boolean);
    var lines = [], cur = '', cut = false;
    for (var i = 0; i < words.length; i++) {
      var test = cur ? cur + ' ' + words[i] : words[i];
      if (ctx.measureText(test).width <= maxW || !cur) { cur = test; }
      else {
        lines.push(cur); cur = words[i];
        if (maxLines && lines.length >= maxLines) { cut = true; break; }
      }
    }
    if (cur && !cut) lines.push(cur);
    if (lines.length && (cut || ctx.measureText(lines[lines.length - 1]).width > maxW)) {
      var t = lines[lines.length - 1];
      while (t.length > 1 && ctx.measureText(t + '…').width > maxW) t = t.slice(0, -1);
      lines[lines.length - 1] = t + '…';
    }
    return lines;
  }
  function pickCardMetrics(metrics, type) {
    var usType = typeMeta(type).market === 'us';
    var pref = usType
      ? ['ixic', 'spx', 'dji', 'sox', 'nqf', 'esf', 'nvda', 'mu', 'mu_ext', 'us10y', 'dxy', 'usdkrw']
      : ['kospi', 'kospi200f', 'nqf', 'esf', 'sox', 'mu', 'mu_ext', 'nvda', 'usdkrw', 'us10y', 'btc', 'samsung'];
    var rank = function (k) { var i = pref.indexOf(k); return i < 0 ? 999 : i; };
    var out = [], used = {};
    (metrics || []).forEach(function (m) { if (rank(m.key) < 999) { out.push(m); used[m.key] = 1; } });
    (metrics || []).forEach(function (m) { if (out.length < 8 && !used[m.key]) { out.push(m); used[m.key] = 1; } });
    out.sort(function (a, b) { return rank(a.key) - rank(b.key); });
    return out.slice(0, 8);
  }
  /* v4.8.10 · 카드 이미지 — 고화질 분할(1/N 요약·전략 + 2/N~ 상세 표·일정).
     한 장 1080px 폭 · 세로 1,920px 이내(최대 2,160px)로 자동 분할한다.
     · 1/N : 헤더(1/N 뱃지) + 핵심 지표 4×2 + 📌 한눈에 보기 + 🎯 한 줄 전략 + 딥링크
     · 2/N~ : 섹션 1~4 블록(지수·수급·시간외·일정·헤드라인)을 블록 단위로 끊어 배치 */
  function buildCardCanvases(rep) {
    var W = 1080, PAD = 56, INNER = W - PAD * 2;
    var MAX_H = 1920, HARD_H = 2160, FOOTER_RESERVE = 126, DETAIL_TOP = 112;
    var meta = typeMeta(rep.type);

    var mcv = document.createElement('canvas'); mcv.width = W; mcv.height = 10;
    var mctx = mcv.getContext('2d');

    var TX = '#eef3ff', TX2 = '#a8b6d4', TX3 = '#7d8db0', UP = '#f87171', DOWN = '#60a5fa', BLUE = '#9db6ff', GOLD = '#f6b73c';
    var FILL = 'rgba(255,255,255,0.055)', STROKE = 'rgba(255,255,255,0.11)', LINES = 'rgba(255,255,255,0.08)';
    var F = function (w, s) { return w + ' ' + s + 'px ' + CARD_FONT; };
    function dirColor(p) { var d = dirOf(p); return d === 'up' ? UP : d === 'down' ? DOWN : TX2; }
    function wrap(text, font, maxW, maxLines) { mctx.font = font; return wrapLines(mctx, String(text || ''), maxW, maxLines); }
    function fit(text, font, maxW) { mctx.font = font; return fitText(mctx, String(text == null ? '' : text), maxW); }

    function opsOn(ops) {
      return {
        ops: ops,
        rect: function (x, y, w, h, r, fill, stroke) { ops.push({ k: 'rect', x: x, y: y, w: w, h: h, r: r, fill: fill || null, stroke: stroke || null }); },
        hline: function (x, y, w, c) { ops.push({ k: 'line', x: x, y: y, w: w, c: c || LINES }); },
        text: function (x, y, t, font, color, align) { ops.push({ k: 't', x: x, y: y, t: String(t == null ? '' : t), f: font, c: color, a: align || 'left' }); },
        rich: function (x, y, t, font, color) { ops.push({ k: 'r', x: x, y: y, t: String(t == null ? '' : t), f: font, c: color }); },
      };
    }
    function newOps() { return opsOn([]); }

    /* ── 블록 1개를 [cy → end] 로 계획한다(그리지 않고 op만 쌓는다) ── */
    function planBlock(b, cy) {
      var p = newOps();
      if (b.type === 'prose') {
        var ls = wrap(b.text, F(550, 24), INNER, 12);
        ls.forEach(function (ln) { p.rich(PAD, cy + 24, ln, F(550, 24), TX2); cy += 35; });
        cy += 6;
      } else if (b.type === 'quotes') {
        var qr = b.rows || [];
        if (!qr.length) return { ops: [], end: cy };
        if (b.caption) { p.text(PAD, cy + 22, b.caption, F(800, 22), BLUE); cy += 32; }
        var rh = 46, h = qr.length * rh + 10;
        p.rect(PAD, cy, INNER, h, 16, FILL, STROKE);
        var vRight = PAD + INNER - 132, pRight = PAD + INNER - 18;
        qr.forEach(function (r, i) {
          var ry = cy + 5 + i * rh;
          if (i > 0) p.hline(PAD + 14, ry, INNER - 28, LINES);
          p.text(PAD + 16, ry + 30, fit(r.name, F(750, 23), INNER - 300), F(750, 23), TX);
          if (r.val) p.text(vRight, ry + 30, r.val, F(850, 23), TX, 'right');
          if (r.pct) p.text(pRight, ry + 30, r.pct, F(800, 22), dirColor(r.pct), 'right');
        });
        cy += h + 12;
      } else if (b.type === 'ext') {
        var er = b.rows || [];
        if (!er.length) return { ops: [], end: cy };
        var lbl = b.extLabel === '애프터마켓' ? '애프터마켓' : (b.extLabel || '시간외');
        var capMain = String(b.caption || '시간외 시장').replace(/\s*\([^)]*\)\s*$/, '').trim() || '시간외 시장';
        p.text(PAD, cy + 22, capMain, F(800, 22), BLUE);
        p.text(PAD + INNER, cy + 22, '정규장 → ' + lbl, F(700, 20), TX3, 'right');
        cy += 32;
        var headH = 36, erh = 62, eh = headH + er.length * erh + 10;
        p.rect(PAD, cy, INNER, eh, 16, FILL, STROKE);
        var c2 = PAD + INNER * 0.60, c3 = PAD + INNER - 16;
        p.text(PAD + 16, cy + 24, '종목', F(750, 20), TX3);
        p.text(c2, cy + 24, '정규장', F(750, 20), TX3, 'right');
        p.text(c3, cy + 24, lbl, F(750, 20), TX3, 'right');
        er.forEach(function (r, i) {
          var ry = cy + headH + i * erh;
          if (i > 0) p.hline(PAD + 14, ry, INNER - 28, LINES);
          p.text(PAD + 16, ry + 38, fit(r.name, F(800, 24), INNER * 0.30), F(800, 24), TX);
          p.text(c2, ry + 27, r.regV, F(850, 24), TX, 'right');
          p.text(c2, ry + 52, r.regP, F(800, 20), dirColor(r.regP), 'right');
          p.text(c3, ry + 27, r.extV, F(850, 24), TX, 'right');
          p.text(c3, ry + 52, r.extP, F(800, 20), dirColor(r.extP), 'right');
        });
        cy += eh + 12;
      } else if (b.type === 'flow') {
        var fr = b.rows || [];
        if (!fr.length) return { ops: [], end: cy };
        if (b.caption) { p.text(PAD, cy + 22, b.caption, F(800, 22), BLUE); cy += 32; }
        var fhH = 36, frh = 62, fh = fhH + fr.length * frh + 10;
        p.rect(PAD, cy, INNER, fh, 16, FILL, STROKE);
        var f2 = PAD + INNER * 0.44, f3 = PAD + INNER * 0.70, f4 = PAD + INNER - 16;
        p.text(PAD + 16, cy + 24, '시장', F(750, 20), TX3);
        p.text(f2, cy + 24, '외국인', F(750, 20), TX3, 'right');
        p.text(f3, cy + 24, '기관', F(750, 20), TX3, 'right');
        p.text(f4, cy + 24, '개인', F(750, 20), TX3, 'right');
        fr.forEach(function (r, i) {
          var ry = cy + fhH + i * frh;
          if (i > 0) p.hline(PAD + 14, ry, INNER - 28, LINES);
          p.text(PAD + 16, ry + 38, r.market, F(800, 24), TX);
          [{ x: f2, d: r.foreign }, { x: f3, d: r.inst }, { x: f4, d: r.per }].forEach(function (o) {
            var col = o.d.dir === '순매수' ? UP : o.d.dir === '순매도' ? DOWN : TX2;
            p.text(o.x, ry + 27, o.d.v + '억원', F(850, 22), col, 'right');
            p.text(o.x, ry + 50, o.d.dir, F(750, 19), col, 'right');
          });
        });
        cy += fh + 12;
      } else if (b.type === 'events') {
        var evr = b.rows || [];
        if (!evr.length) return { ops: [], end: cy };
        if (b.caption) { p.text(PAD, cy + 22, b.caption, F(800, 22), BLUE); cy += 32; }
        var evh = evr.length * 50 + 12;
        p.rect(PAD, cy, INNER, evh, 16, FILL, STROKE);
        evr.forEach(function (e, i) {
          var ry = cy + 6 + i * 50;
          if (i > 0) p.hline(PAD + 14, ry, INNER - 28, LINES);
          p.rect(PAD + 14, ry + 10, 84, 30, 9, 'rgba(79,124,255,0.24)', null);
          p.text(PAD + 14 + 42, ry + 31, e.time, F(800, 19), BLUE, 'center');
          p.text(PAD + 108, ry + 32, fit(e.country || '', F(750, 20), 96), F(750, 20), TX2);
          var bodyTxt = e.event + (e.meta ? '  (' + e.meta + ')' : '');
          p.text(PAD + 220, ry + 32, fit(bodyTxt, F(700, 22), INNER - 238), F(700, 22), TX);
        });
        cy += evh + 12;
      } else if (b.type === 'heads') {
        var hr = b.rows || [];
        if (!hr.length) return { ops: [], end: cy };
        if (b.caption) { p.text(PAD, cy + 22, b.caption, F(800, 22), BLUE); cy += 32; }
        var hh = hr.length * 48 + 12;
        p.rect(PAD, cy, INNER, hh, 16, FILL, STROKE);
        hr.forEach(function (r, i) {
          var ry = cy + 6 + i * 48;
          if (i > 0) p.hline(PAD + 14, ry, INNER - 28, LINES);
          p.text(PAD + 16, ry + 31, fit(r.src, F(750, 19), 118), F(750, 19), BLUE);
          p.text(PAD + 146, ry + 31, fit(r.title, F(700, 22), INNER - 164), F(700, 22), TX);
        });
        cy += hh + 12;
      }
      return { ops: p.ops, end: cy };
    }

    function appendFooter(p, cy) {
      cy += 12;
      p.hline(PAD, cy, INNER, 'rgba(255,255,255,0.12)');
      cy += 40;
      p.text(PAD, cy, '실시간 차트·수급 →', F(850, 24), BLUE);
      p.text(W - PAD, cy, 'chartlive.github.io/?nav=report', F(800, 24), TX, 'right');
      cy += 28;
      p.text(PAD, cy, '마켓라이브 · 무료 공개 시세 기반 · 투자 판단의 책임은 본인에게 있습니다', F(650, 19), TX3);
      p.text(W - PAD, cy, '{PN}', F(700, 19), TX3, 'right');
      cy += PAD - 10;
      return cy;
    }

    /* ── 1/N 페이지 : 요약·전략 ── */
    function planSummaryPage() {
      var p = newOps();
      var cy = PAD + 14;
      p.text(PAD, cy + 24, '📰 마켓라이브 시황 리포트', F(850, 26), BLUE);
      var pillW = 94, pillX = W - PAD - pillW;
      p.rect(pillX, cy - 4, pillW, 40, 12, '#4f7cff', null);
      p.text(pillX + pillW / 2, cy + 23, '{PN}', F(850, 23), '#ffffff', 'center');
      var badgeTxt = meta.icon + ' ' + meta.label;
      mctx.font = F(850, 22);
      var bw = mctx.measureText(badgeTxt).width + 36;
      p.rect(pillX - 12 - bw, cy - 4, bw, 40, 12, meta.color || '#6d5efc', null);
      p.text(pillX - 12 - bw / 2, cy + 23, badgeTxt, F(850, 22), '#ffffff', 'center');
      cy += 60;
      var titleLs = wrap(rep.title || '마켓라이브 시황 리포트', F(850, 48), INNER, 2);
      titleLs.forEach(function (ln) { p.text(PAD, cy + 44, ln, F(850, 48), TX); cy += 60; });
      cy += 4;
      p.text(PAD, cy + 26, (rep.dateLabel || rep.date || '') + ' · ' + (rep.source === 'ai' ? 'AI 편집 시황 리포트' : '수집 수치 시황 리포트'), F(700, 24), TX2);
      cy += 62;

      /* 핵심 지표 4×2 */
      var mm = pickCardMetrics(rep.metrics, rep.type);
      if (mm.length) {
        var cols = 4, gap = 14, cw = (INNER - gap * (cols - 1)) / cols, ch = 102;
        mm.forEach(function (m, i) {
          var cx = PAD + (i % cols) * (cw + gap), yy = cy + Math.floor(i / cols) * (ch + 14);
          p.rect(cx, yy, cw, ch, 16, FILL, STROKE);
          p.text(cx + 14, yy + 30, fit(m.label, F(750, 21), cw - 26), F(750, 21), TX3);
          p.text(cx + 14, yy + 64, fit(m.value, F(850, 29), cw - 26), F(850, 29), TX);
          var tail = m.pctText || (m.chgText ? '(' + m.chgText + ')' : '');
          p.text(cx + 14, yy + 91, fit(tail, F(800, 22), cw - 26), F(800, 22), dirColor(tail));
        });
        cy += Math.ceil(mm.length / cols) * (ch + 14) + 12;
      }

      /* 📌 한눈에 보기 */
      var sums = (rep.summary || []).slice(0, 8);
      if (sums.length) {
        p.text(PAD, cy + 28, '📌 한눈에 보기', F(850, 28), BLUE); cy += 44;
        sums.forEach(function (s) {
          var it = parseSummaryItem(s);
          var composed = (it.label ? it.label + ': ' : '') + it.chips.map(chipText).join(' · ');
          var ls = wrap(composed, F(600, 24), INNER - 30, 3);
          p.rect(PAD + 2, cy + 12, 9, 9, 4.5, '#6b8cff', null);
          ls.forEach(function (ln) { p.rich(PAD + 26, cy + 26, ln, F(600, 24), TX); cy += 34; });
          cy += 6;
        });
        cy += 14;
      }

      /* 🎯 한 줄 전략 */
      if (rep.strategy) {
        var stL = wrap(rep.strategy, F(700, 25), INNER - 44, 6);
        var bh = 62 + stL.length * 36 + 16;
        p.rect(PAD, cy, INNER, bh, 18, 'rgba(246,183,60,0.14)', 'rgba(246,183,60,0.45)');
        p.text(PAD + 20, cy + 34, '🎯 한 줄 전략', F(850, 24), GOLD);
        stL.forEach(function (ln, i) { p.rich(PAD + 20, cy + 72 + i * 36, ln, F(700, 25), TX); });
        cy += bh + 20;
      }
      var endY = appendFooter(p, cy);
      return { kind: 'summary', ops: p.ops, h: Math.min(HARD_H, Math.ceil(endY)) };
    }

    /* ── 2/N~ 페이지 : 상세 ── */
    function newDetailPage() {
      var p = newOps();
      p.text(PAD, 64, '📰 마켓라이브 시황 리포트 · {PN}', F(850, 25), BLUE);
      p.text(W - PAD, 64, rep.dateLabel || rep.date || '', F(700, 20), TX2, 'right');
      p.hline(PAD, 88, INNER, 'rgba(255,255,255,0.12)');
      return { kind: 'detail', ops: p.ops, cy: DETAIL_TOP, hasContent: false, h: 0 };
    }
    function planSectionHead(title, cy, cont) {
      var p = newOps();
      p.hline(PAD, cy, INNER, 'rgba(255,255,255,0.14)');
      cy += 16;
      p.text(PAD, cy + 28, fit(title + (cont ? ' (계속)' : ''), F(850, 28), INNER), F(850, 28), TX);
      cy += 42;
      return { ops: p.ops, end: cy + 8 };
    }
    function finishDetail(pg) {
      if (pg._done) return;
      pg._done = true;
      var p = opsOn(pg.ops);
      var endY = appendFooter(p, pg.cy + 6);
      pg.h = Math.min(HARD_H, Math.ceil(endY));
    }

    var pages = [planSummaryPage()];
    var pg = newDetailPage();
    pages.push(pg);
    (rep.sections || []).forEach(function (s) {
      var blocks = safeParseBlocks(s, rep);
      if (!blocks.length) return;
      var title = ((s.icon ? s.icon + ' ' : '') + (s.title || '')).trim() || '시황 상세';
      var headOnPage = false, renderedAny = false;
      blocks.forEach(function (b) {
        var hPlan = null;
        var ty = pg.cy;
        if (!headOnPage) { hPlan = planSectionHead(title, ty, renderedAny); ty = hPlan.end; }
        var bPlan = planBlock(b, ty);
        if (bPlan.end + FOOTER_RESERVE > MAX_H && pg.hasContent) {
          finishDetail(pg);
          pg = newDetailPage();
          pages.push(pg);
          headOnPage = false;
          hPlan = planSectionHead(title, pg.cy, renderedAny);
          ty = hPlan.end;
          bPlan = planBlock(b, ty);
        }
        if (hPlan) { for (var i = 0; i < hPlan.ops.length; i++) pg.ops.push(hPlan.ops[i]); pg.cy = hPlan.end; headOnPage = true; }
        for (var j = 0; j < bPlan.ops.length; j++) pg.ops.push(bPlan.ops[j]);
        pg.cy = bPlan.end; pg.hasContent = true; renderedAny = true;
      });
    });
    finishDetail(pg);

    function drawRichOn(ctx, x, y, str, baseColor) {
      var tokens = String(str).split(/([+-]?\d[\d,]*(?:\.\d+)?%|순매수|순매도)/g);
      var cx = x;
      ctx.textAlign = 'left';
      tokens.forEach(function (tok) {
        if (!tok) return;
        var c = baseColor;
        if (/^[+-]/.test(tok) && /%$/.test(tok)) c = tok.charAt(0) === '-' ? DOWN : UP;
        else if (tok === '순매수') c = UP; else if (tok === '순매도') c = DOWN;
        ctx.fillStyle = c; ctx.fillText(tok, cx, y);
        cx += ctx.measureText(tok).width;
      });
    }
    function renderPage(page, idx, total) {
      var PN = (idx + 1) + '/' + total;
      var H = Math.max(200, Math.min(HARD_H, Math.ceil(page.h)));
      var cv = document.createElement('canvas');
      cv.width = W; cv.height = H;
      var ctx = cv.getContext('2d');
      var g = ctx.createLinearGradient(0, 0, W, H * 0.6);
      g.addColorStop(0, '#0b1226'); g.addColorStop(0.55, '#0d1830'); g.addColorStop(1, '#0b1226');
      ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
      var rg = ctx.createRadialGradient(W - 60, 20, 10, W - 60, 20, 460);
      rg.addColorStop(0, 'rgba(79,124,255,0.34)'); rg.addColorStop(1, 'rgba(79,124,255,0)');
      ctx.fillStyle = rg; ctx.fillRect(0, 0, W, 520);
      var ag = ctx.createLinearGradient(0, 0, W, 0);
      ag.addColorStop(0, '#4f7cff'); ag.addColorStop(0.6, '#22d3ee'); ag.addColorStop(1, meta.color || '#a855f7');
      ctx.fillStyle = ag; ctx.fillRect(0, 0, W, 8);

      ctx.textBaseline = 'alphabetic';
      page.ops.forEach(function (op) {
        if (op.k === 'rect') {
          roundRect(ctx, op.x, op.y, op.w, op.h, op.r);
          if (op.fill) { ctx.fillStyle = op.fill; ctx.fill(); }
          if (op.stroke) { ctx.strokeStyle = op.stroke; ctx.lineWidth = 1.5; ctx.stroke(); }
        } else if (op.k === 'line') {
          ctx.fillStyle = op.c; ctx.fillRect(op.x, op.y, op.w, 1.5);
        } else if (op.k === 't') {
          ctx.font = op.f; ctx.fillStyle = op.c; ctx.textAlign = op.a;
          ctx.fillText(String(op.t).replace(/\{PN\}/g, PN), op.x, op.y);
          ctx.textAlign = 'left';
        } else if (op.k === 'r') {
          ctx.font = op.f;
          drawRichOn(ctx, op.x, op.y, String(op.t).replace(/\{PN\}/g, PN), op.c);
        }
      });
      return cv;
    }

    var total = pages.length;
    var out = pages.map(function (pgp, i) { return renderPage(pgp, i, total); });
    out._pages = pages;
    return out;
  }
  /* 이전 API 호환 — 첫 장(1/N 요약)을 돌려준다 */
  function buildCardCanvas(rep) { return buildCardCanvases(rep)[0]; }
  function fitText(ctx, text, maxW) {
    var t = String(text == null ? '' : text);
    if (ctx.measureText(t).width <= maxW) return t;
    while (t.length > 1 && ctx.measureText(t + '…').width > maxW) t = t.slice(0, -1);
    return t + '…';
  }
  function roundRect(ctx, x, y, w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  function onCard() {
    var j = state.cur;
    if (!j || !j.report) { toast('캡처할 리포트가 없어요'); return; }
    var rep = j.report;
    Promise.resolve(document.fonts && document.fonts.ready ? document.fonts.ready : null).catch(function () {}).then(function () {
      var cvs;
      try { cvs = buildCardCanvases(rep); } catch (e) { toast('카드 이미지를 만들지 못했어요'); return; }
      if (!cvs || !cvs.length) { toast('카드 이미지를 만들지 못했어요'); return; }
      var base = 'market-live-report-' + rep.type + '-' + String(rep.date || '').replace(/-/g, '');
      var names = cvs.map(function (c, i) { return cvs.length > 1 ? base + '-' + (i + 1) + '.png' : base + '.png'; });
      Promise.all(cvs.map(function (cv) {
        return new Promise(function (res) { try { cv.toBlob(res, 'image/png'); } catch (_) { res(null); } });
      })).then(function (blobs) {
        if (blobs.some(function (b) { return !b; })) { toast('이미지를 만들지 못했어요 · 다시 시도해 주세요'); return; }
        var text = j.shareText || rep.shareText || '';
        var items = cvs.map(function (cv, i) { return { canvas: cv, blob: blobs[i], name: names[i], dataUrl: (function () { try { return cv.toDataURL('image/png'); } catch (_) { return ''; } })() }; });
        if (typeof window.openCapModal === 'function') {
          try { window.openCapModal(items, names[0], text); return; } catch (_) {}
        }
        // 폴백: 바로 다운로드 (v4.8.8 · dataURL — blob: 다운로드가 막히는 인앱에서도 저장 가능)
        items.forEach(function (it) {
          var url = it.dataUrl;
          if (!url) { try { url = URL.createObjectURL(it.blob); } catch (_) {} }
          if (!url) return;
          var a = document.createElement('a'); a.href = url; a.download = it.name; a.rel = 'noopener';
          document.body.appendChild(a); a.click(); a.remove();
          if (url.indexOf('data:') !== 0) setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
        });
        toast(items.length > 1 ? ('카드 이미지 ' + items.length + '장을 저장했어요 · 안 되면 이미지를 꾹 눌러 저장해 주세요') : '카드 이미지를 저장했어요 · 안 되면 이미지를 꾹 눌러 저장해 주세요');
      });
    });
  }

  /* ── 액션 3 · 🔗 링크 공유 ─────────────────────────── */
  function onLink() {
    var j = state.cur;
    var rep = j && j.report;
    var title = rep ? ('📰 ' + rep.title) : '📰 마켓라이브 시황 리포트';
    var payload = title + '\n' + DEEPLINK;
    if (navigator.share) {
      navigator.share({ text: payload }).then(function () { toast('공유 창을 열었어요', 1800); }).catch(function (e) {
        if (e && e.name === 'AbortError') return;
        copyToClipboard(payload).then(function (ok) { toast(ok ? '🔗 링크를 복사했어요! 단톡방에 붙여넣어 주세요' : '링크 공유를 열지 못했어요', 2400); });
      });
      return;
    }
    copyToClipboard(payload).then(function (ok) {
      toast(ok ? '🔗 링크를 복사했어요! 단톡방에 붙여넣어 주세요' : '링크를 복사하지 못했어요', 2400);
    });
  }

  /* ── 초기화 ─────────────────────────────────────────── */
  var inited = false;
  function init() {
    if (inited) return;
    inited = true;
    try { buildModal(); } catch (_) {}
    mountBanner();
    // 이전 방문의 최신 리포트를 먼저 그려 배너 깜빡임을 없앤다
    try {
      var c = JSON.parse(sessionStorage.getItem(CACHE_KEY) || 'null');
      if (c && c.j && c.j.ok && Date.now() - c.t < 15 * 60e3) {
        state.auto = c.j; state.recent = c.j.recent || [];
        renderBanner(c.j);
      }
    } catch (_) {}
    loadAuto();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, { once: true });
  else setTimeout(init, 0);
  // 슬롯이 나중에 채워져도 배너를 맨 앞에 다시 꽂는다
  window.addEventListener('load', function () { mountBanner(); if (!state.auto) loadAuto(); });

  window.ML_V483 = {
    version: VERSION,
    open: open,
    close: close,
    isOpen: isOpen,
    openFromDeepLink: function () { try { openFromDeepLink(); } catch (_) { open(null, null); } },
    load: load,
    state: state,
    TYPES: TYPES,
    TYPE_ORDER: TYPE_ORDER,
    _test: {
      buildCardCanvas: buildCardCanvas, buildCardCanvases: buildCardCanvases, pickCardMetrics: pickCardMetrics, wrapLines: wrapLines, esc: esc, DEEPLINK: DEEPLINK, typeMeta: typeMeta,
      parseSectionBlocks: parseSectionBlocks, parseSummaryItem: parseSummaryItem, buildShareText: buildShareText, splitSentences: splitSentences,
    },
  };
  window.ML_V484 = window.ML_V483;
  window.ML_V485 = window.ML_V483;
  window.ML_V489 = window.ML_V483;
  window.ML_V4810 = window.ML_V483;
})();

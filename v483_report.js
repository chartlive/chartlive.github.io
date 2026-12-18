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
  var VERSION = '4.8.5';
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
    if (r.summary && r.summary.length) {
      html += '<div class="w483-sum"><h3>📌 한눈에 보기</h3><ul>' + r.summary.map(function (s) { return '<li>' + esc(s) + '</li>'; }).join('') + '</ul></div>';
    }
    (r.sections || []).forEach(function (s) {
      html += '<div class="w483-sec"><h3>' + esc(s.icon || '') + ' ' + esc(s.title) + '</h3>'
        + (s.paras || []).map(function (p) { return '<p>' + esc(p) + '</p>'; }).join('') + '</div>';
    });
    if (r.strategy) html += '<div class="w483-strat"><b>🎯 한 줄 전략</b><span>' + esc(r.strategy) + '</span></div>';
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
  function shareTextOf() {
    var j = state.cur;
    if (!j || !j.report) return '';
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
  function buildCardCanvas(rep) {
    var W = 1080, PAD = 56, INNER = W - PAD * 2;
    var meta = typeMeta(rep.type);
    var cv = document.createElement('canvas');
    cv.width = W; cv.height = 10;
    var ctx = cv.getContext('2d');

    // 1) 레이아웃 측정용(dummy) — 모든 줄을 미리 접어 높이를 계산한다
    var items = [];
    ctx.font = '850 46px ' + CARD_FONT;
    items.push({ t: 'title', lines: wrapLines(ctx, rep.title || '마켓라이브 시황 리포트', INNER, 2) });
    ctx.font = '700 24px ' + CARD_FONT;
    items.push({ t: 'sub', lines: [((rep.dateLabel || rep.date || '') + ' · ' + (rep.source === 'ai' ? 'AI 편집 시황 리포트' : '수집 수치 시황 리포트'))] });

    var mm = pickCardMetrics(rep.metrics, rep.type);
    var sumLines = [];
    if (rep.summary && rep.summary.length) {
      ctx.font = '600 25px ' + CARD_FONT;
      rep.summary.slice(0, 5).forEach(function (s) { sumLines.push(wrapLines(ctx, s, INNER - 26, 2)); });
    }
    /* 각 섹션의 모든 문단(최대 3문단)을 카드에 그린다 */
    var secs = [];
    (rep.sections || []).forEach(function (s) {
      var tl = (s.icon ? s.icon + ' ' : '') + s.title;
      ctx.font = '550 23px ' + CARD_FONT;
      var blocks = [];
      (s.paras || []).slice(0, 3).forEach(function (p) {
        var ls = wrapLines(ctx, p, INNER - 4, 8);
        if (ls.length) blocks.push(ls);
      });
      secs.push({ title: tl, blocks: blocks });
    });

    // 2) 높이 계산
    var y = PAD;
    y += 58;                       // brand row
    y += items[0].lines.length * 56 + 6;
    y += 40;                        // sub
    y += 22;
    y += mm.length ? (Math.ceil(mm.length / 4) * 108 + 16) : 0;
    if (sumLines.length) {
      y += 40;
      sumLines.forEach(function (ls) { y += ls.length * 35 + 8; });
      y += 16;
    }
    secs.forEach(function (s) {
      y += 14 + 42;
      s.blocks.forEach(function (ls) { y += ls.length * 34 + 6; });
      y += 14;
    });
    if (rep.strategy) {
      ctx.font = '700 24px ' + CARD_FONT;
      var stL0 = wrapLines(ctx, rep.strategy, INNER - 40, 6);
      y += 56 + stL0.length * 34 + 16 + 20;
    }
    y += 74;                        // footer
    y += PAD - 8;
    cv.height = Math.ceil(y);
    ctx = cv.getContext('2d');

    // 3) 배경 (다크 네이비)
    var g = ctx.createLinearGradient(0, 0, W, cv.height * 0.6);
    g.addColorStop(0, '#0b1226');
    g.addColorStop(0.55, '#0d1830');
    g.addColorStop(1, '#0b1226');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, cv.height);
    var rg = ctx.createRadialGradient(W - 60, 20, 10, W - 60, 20, 460);
    rg.addColorStop(0, 'rgba(79,124,255,0.34)'); rg.addColorStop(1, 'rgba(79,124,255,0)');
    ctx.fillStyle = rg; ctx.fillRect(0, 0, W, 520);
    // 상단 액센트 라인
    var ag = ctx.createLinearGradient(0, 0, W, 0);
    ag.addColorStop(0, '#4f7cff'); ag.addColorStop(0.6, '#22d3ee'); ag.addColorStop(1, meta.color || '#a855f7');
    ctx.fillStyle = ag; ctx.fillRect(0, 0, W, 8);

    var TX = '#eef3ff', TX2 = '#a8b6d4', TX3 = '#7d8db0', UP = '#ff5c6c', DOWN = '#4c8dff', GOLD = '#f6b73c';
    var cy = PAD + 8;

    // brand row
    ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
    ctx.font = '850 24px ' + CARD_FONT; ctx.fillStyle = '#9db6ff';
    ctx.fillText('📰 마켓라이브 시황 리포트', PAD, cy + 22);
    var badgeTxt = meta.icon + ' ' + meta.label;
    ctx.font = '850 22px ' + CARD_FONT;
    var bw = ctx.measureText(badgeTxt).width + 34;
    roundRect(ctx, W - PAD - bw, cy - 2, bw, 36, 10);
    ctx.fillStyle = meta.color || '#6d5efc'; ctx.fill();
    ctx.fillStyle = '#fff'; ctx.textAlign = 'center';
    ctx.fillText(badgeTxt, W - PAD - bw / 2, cy + 23);
    ctx.textAlign = 'left';
    cy += 58;

    // title
    ctx.font = '850 46px ' + CARD_FONT; ctx.fillStyle = TX;
    items[0].lines.forEach(function (ln) { ctx.fillText(ln, PAD, cy + 42); cy += 56; });
    cy += 6;
    ctx.font = '700 24px ' + CARD_FONT; ctx.fillStyle = TX2;
    ctx.fillText(items[1].lines[0], PAD, cy + 26); cy += 40 + 22;

    // metrics 4 cols
    if (mm.length) {
      var cols = 4, gap = 14, cw = (INNER - gap * (cols - 1)) / cols, ch = 94;
      mm.forEach(function (m, i) {
        var cx = PAD + (i % cols) * (cw + gap), yy = cy + Math.floor(i / cols) * (ch + 14);
        roundRect(ctx, cx, yy, cw, ch, 16);
        ctx.fillStyle = 'rgba(255,255,255,0.055)'; ctx.fill();
        ctx.strokeStyle = 'rgba(255,255,255,0.10)'; ctx.lineWidth = 1.5; ctx.stroke();
        ctx.fillStyle = TX3; ctx.font = '750 19px ' + CARD_FONT;
        ctx.fillText(fitText(ctx, m.label, cw - 26), cx + 14, yy + 28);
        ctx.fillStyle = TX; ctx.font = '850 27px ' + CARD_FONT;
        ctx.fillText(fitText(ctx, m.value, cw - 26), cx + 14, yy + 60);
        var tail = m.pctText || (m.chgText ? '(' + m.chgText + ')' : '');
        var cls = m.dir === 'up' ? UP : m.dir === 'down' ? DOWN : TX2;
        ctx.fillStyle = cls; ctx.font = '800 20px ' + CARD_FONT;
        ctx.fillText(fitText(ctx, tail, cw - 26), cx + 14, yy + 84);
      });
      cy += Math.ceil(mm.length / cols) * (ch + 14) + 16;
    }

    // summary
    if (sumLines.length) {
      ctx.fillStyle = '#9db6ff'; ctx.font = '850 26px ' + CARD_FONT;
      ctx.fillText('📌 한눈에 보기', PAD, cy + 26); cy += 40;
      sumLines.forEach(function (ls) {
        ctx.fillStyle = '#6b8cff'; ctx.beginPath(); ctx.arc(PAD + 8, cy + 15, 4, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = TX; ctx.font = '600 25px ' + CARD_FONT;
        ls.forEach(function (ln) { ctx.fillText(ln, PAD + 26, cy + 24); cy += 35; });
        cy += 8;
      });
      cy += 16;
    }

    // sections — 모든 문단(최대 3문단)을 그린다
    secs.forEach(function (s) {
      ctx.fillStyle = 'rgba(255,255,255,0.12)'; ctx.fillRect(PAD, cy - 8, INNER, 1.5);
      cy += 14;
      ctx.fillStyle = '#eef3ff'; ctx.font = '850 26px ' + CARD_FONT;
      ctx.fillText(fitText(ctx, s.title, INNER), PAD, cy + 26); cy += 42;
      ctx.fillStyle = TX2; ctx.font = '550 23px ' + CARD_FONT;
      s.blocks.forEach(function (ls) {
        ls.forEach(function (ln) { ctx.fillText(ln, PAD, cy + 22); cy += 34; });
        cy += 6;
      });
      cy += 14;
    });

    // strategy box — v4.8.4 자동 높이(56 + 줄×34 + 16) 유지
    if (rep.strategy) {
      ctx.font = '700 24px ' + CARD_FONT;
      var stL = wrapLines(ctx, rep.strategy, INNER - 40, 6);
      var bh = 56 + stL.length * 34 + 16;
      roundRect(ctx, PAD, cy, INNER, bh, 18);
      ctx.fillStyle = 'rgba(246,183,60,0.14)'; ctx.fill();
      ctx.strokeStyle = 'rgba(246,183,60,0.45)'; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.fillStyle = GOLD; ctx.font = '850 22px ' + CARD_FONT;
      ctx.fillText('🎯 한 줄 전략', PAD + 20, cy + 32);
      ctx.fillStyle = TX; ctx.font = '700 24px ' + CARD_FONT;
      stL.forEach(function (ln, i) { ctx.fillText(ln, PAD + 20, cy + 68 + i * 34); });
      cy += bh + 20;
    }

    // footer
    cy += 10;
    ctx.fillStyle = 'rgba(255,255,255,0.12)'; ctx.fillRect(PAD, cy, INNER, 1.5);
    cy += 38;
    ctx.fillStyle = '#9db6ff'; ctx.font = '850 24px ' + CARD_FONT;
    ctx.fillText('실시간 차트·수급 →', PAD, cy);
    ctx.fillStyle = '#eef3ff'; ctx.font = '800 24px ' + CARD_FONT;
    ctx.textAlign = 'right'; ctx.fillText('chartlive.github.io/?nav=report', W - PAD, cy); ctx.textAlign = 'left';
    cy += 30;
    ctx.fillStyle = TX3; ctx.font = '650 19px ' + CARD_FONT;
    ctx.fillText('마켓라이브 · 무료 공개 시세 기반 · 투자 판단의 책임은 본인에게 있습니다', PAD, cy);

    return cv;
  }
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
      var cv;
      try { cv = buildCardCanvas(rep); } catch (e) { toast('카드 이미지를 만들지 못했어요'); return; }
      cv.toBlob(function (blob) {
        if (!blob) { toast('이미지를 만들지 못했어요 · 다시 시도해 주세요'); return; }
        var name = 'market-live-report-' + rep.type + '-' + String(rep.date || '').replace(/-/g, '') + '.png';
        var text = j.shareText || rep.shareText || '';
        if (typeof window.openCapModal === 'function') {
          try { window.openCapModal(blob, name, text, cv); return; } catch (_) {}
        }
        // 폴백: 바로 다운로드 (v4.8.8 · dataURL — blob: 다운로드가 막히는 인앱에서도 저장 가능)
        var url = '';
        try { url = cv.toDataURL('image/png'); } catch (_) {}
        if (!url) url = URL.createObjectURL(blob);
        var a = document.createElement('a'); a.href = url; a.download = name; a.rel = 'noopener';
        document.body.appendChild(a); a.click(); a.remove();
        if (url.indexOf('data:') !== 0) setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
        toast('카드 이미지를 저장했어요 · 안 되면 이미지를 꾹 눌러 저장해 주세요');
      }, 'image/png');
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
    _test: { buildCardCanvas: buildCardCanvas, pickCardMetrics: pickCardMetrics, wrapLines: wrapLines, esc: esc, DEEPLINK: DEEPLINK, typeMeta: typeMeta },
  };
  window.ML_V484 = window.ML_V483;
  window.ML_V485 = window.ML_V483;
})();

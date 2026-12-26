/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 v4.8.5 · 📰 마켓라이브 시황 리포트 — 국장 4타임 + 미장 4타임 (8타임)
   ─ 홈 상단(AI 증시 비서 위) 배너 + #reportModal + 3종 공유(텍스트 복사/카드 이미지/링크)
   ─ 데이터: 워커 GET /report/daily?type=latest|pre|noon|pm|close|uspre|us1|us2|usclose|urgent&date=&refresh=
            워커 GET /report/live → 상단 지표 8칸 실시간 스냅샷 (KV 14일 캐시 + 20초 메모)
   ─ 딥링크: https://marketlive.kr/?nav=report → 리포트 모달 자동 오픈 (최신 타임)
   ─ 공개 API · window.ML_V483
       version, open(type?, date?), close(), isOpen(), openFromDeepLink(), state, _test
   ══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';
  var VERSION = '4.12.74';   /* v4.12.69 · 휴장일 리포트 배지·대상 라인 (국장 휴장 · 12.24 종가 기준) */
  /* v4.12.45 · 공유 카드 하단 검색 유도 한 줄 — 구글·다음에서 "마켓라이브" 검색 */
  var CAP_SEARCH = '🔍 구글·다음에서 "마켓라이브" 검색';
  var ICO = function (n, c, s) { return window.__ML_SVG ? window.__ML_SVG(n, c, s) : ''; };
  var WORKER = 'https://chartlive-proxy.chartlive.workers.dev';
  var DEEPLINK = 'https://marketlive.kr/?nav=report';
  var CACHE_KEY = 'ml.v485.latest';
  var LIVE_TTL = 60e3;

  /* 8타임 — 국장 4 (KST 평일) · 미장 4 (뉴욕 거래일) */
  var TYPES = {
    pre:     { label: '국장 장전', icon: '🌅', market: 'kr', short: '국장장전', at: '평일 08:25', color: '#f59e0b' },
    noon:    { label: '국장 오전', icon: '☀️', market: 'kr', short: '국장오전', at: '평일 11:30', color: '#fbbf24' },
    pm:      { label: '국장 오후', icon: '⚡', market: 'kr', short: '국장오후', at: '평일 13:30', color: '#c084fc' },
    close:   { label: '국장 마감', icon: '🌇', market: 'kr', short: '국장마감', at: '평일 15:50', color: '#6d5efc' },
    uspre:   { label: '미장 장전', icon: '🌙', market: 'us', short: '미장장전', at: '한국 22:30 (서머 21:30)', color: '#0ea5e9' },
    us1:     { label: '미장 전반', icon: '🌃', market: 'us', short: '미장전반', at: '한국 01:30 (서머 00:30)', color: '#2563eb' },
    us2:     { label: '미장 후반', icon: '🔥', market: 'us', short: '미장후반', at: '한국 04:00 (서머 03:00)', color: '#ef4444' },
    usclose: { label: '미장 마감', icon: '🏁', market: 'us', short: '미장마감', at: '한국 06:10 (서머 05:10)', color: '#10b981' },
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
    view: 'summary',   // v4.12.54 · [한눈에 요약 | 상세 리포트] — 기본값 한눈에 요약
    live: null,        // /report/live 응답
    liveT: 0,
    x: { at: 0, busy: false, fng: null, themes: [], short: [], shortD1: '', dram: null },   /* v4.12.66 · 리포트 2.0 추가 데이터(공탐·테마·공매도·DRAM 고점) */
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
  /* v4.12.32 · 'CFD' 표기 통일 — 초보자도 읽게 '선물추종 (CFD)'. 이미 새 표기인 문자열은 건드리지 않는다(멱등) */
  function cfdKo(s) {
    /* v4.12.70 · 리포트 본문에서 'CFD' 잔여 문구를 정리 — '선물추종 (US TECH 100·CFD)' → '선물추종' */
    var t = String(s == null ? '' : s);
    if (!t || t.indexOf('CFD') < 0) return t;
    return t
      .replace(/인베스팅닷컴\s*선물추종\s*\(CFD\)/g, '선물추종')
      .replace(/인베스팅닷컴\s*CFD\s*기준/g, '선물추종 기준')
      .replace(/\s*\([^()]*?CFD[^()]*\)/g, '')           /* (US TECH 100·CFD) · (CFD) 괄호 통째로 제거 */
      .replace(/\s*·\s*CFD/g, '')
      .replace(/CFD\s*기준시각/g, '선물추종 기준시각')
      .replace(/CFD\s*실시간/g, '선물추종 실시간')
      .replace(/CFD\s*기준/g, '선물추종 기준')
      .replace(/CFD\s*마감/g, '선물추종 마감')
      .replace(/CFD\s*방향/g, '선물추종 방향')
      .replace(/CFD\s*봉/g, '선물추종 봉')
      .replace(/미국 지수\s*CFD/g, '미국 지수 선물추종')
      .replace(/인베스팅닷컴\s*/g, '')
      .replace(/인베스팅/g, '선물추종')
      .replace(/CFD/g, '')
      .replace(/선물추종\s+선물추종/g, '선물추종')
      .replace(/\(\s*\)/g, '')
      .replace(/\s{2,}/g, ' ')
      .trim();
  }
  /* v4.12.33 · 국장 장전(pre) 리포트 '전일 마감' 라벨 날짜 보정 — 발행 당시 당일(12.23)이 찍힌 옛 저장 리포트도
     실제 직전 거래일(12.22)로 보이게. 우선순위: 수급 확정일(facts.flow) → 직전 평일. */
  function prevCloseMdOf(rep) {
    var dd = String((rep && rep.date) || '').replace(/-/g, '');
    if (!/^\d{8}$/.test(dd)) return '';
    var f = (rep && rep.facts) || {};
    var fk = String((f.flow && f.flow.kospi && f.flow.kospi.date) || '');
    var fq = String((f.flow && f.flow.kosdaq && f.flow.kosdaq.date) || '');
    var ymd = (/^\d{8}$/.test(fk) && fk < dd) ? fk : ((/^\d{8}$/.test(fq) && fq < dd) ? fq : String(rptPrevWeekdayYmd(+dd)));
    return ymd.slice(4, 6) + '.' + ymd.slice(6, 8);
  }
  /* KV 에 이미 저장된 옛 리포트(14일)도 화면·공유 문구에서 새 표기로 보이게 — 렌더 직전 문자열만 바꾼다 */
  function normalizeReport(rep) {
    if (!rep || typeof rep !== 'object') return rep;
    /* v4.12.54b · 저장된 옛 리포트의 중복 괄호도 렌더 전에 한 번에 정리 (요약·상세·공유·복사 전부 같은 문자열) */
    /* v4.12.66 · P1-22 — 옛 리포트(KV 14일)·스냅샷 문구에 남은 '인베스팅' 출처 표기를 중립 표기로 바꾼다 */
    var deInv = function (s) { return String(s == null ? '' : s).replace(/인베스팅닷컴\s*선물추종\s*\(CFD\)/g, '선물추종').replace(/인베스팅닷컴/g, '선물추종').replace(/인베스팅/g, '선물추종'); };
    var f = function (s) { return flatSumParens(cfdKo(deInv(s))); };
    if (Array.isArray(rep.summary)) rep.summary = rep.summary.map(f);
    /* v4.12.58 · 소라 검수 — 요약 불릿 '원/달러 1,335.72원 (-1.83)' → 등락률 '(-0.14%)'로 (워커 수정 전 저장 리포트도 동일) */
    var fx = (rep.facts && rep.facts.fx) || null;
    if (fx && isFinite(Number(fx.pc)) && isFinite(Number(fx.v))) {
      var fxv = String(fx.v).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
      var fxp = (Number(fx.pc) > 0 ? '+' : '') + Number(fx.pc).toFixed(2) + '%';
      var fxRe = /원\/달러\s*[\d,]+(?:\.\d+)?원\s*\(\s*[+-]?[\d,]+(?:\.\d+)?\s*\)/g;
      var fxF = function (s) { return String(s == null ? '' : s).replace(fxRe, '원/달러 ' + fxv + '원 (' + fxp + ')'); };
      if (Array.isArray(rep.summary)) rep.summary = rep.summary.map(fxF);
    }
    if (Array.isArray(rep.sections)) rep.sections.forEach(function (se) { if (se && typeof se === 'object') { if (se.title) se.title = f(se.title); if (Array.isArray(se.paras)) se.paras = se.paras.map(f); } });
    if (Array.isArray(rep.metrics)) rep.metrics.forEach(function (m) { if (!m) return; if (m.label) m.label = f(m.label); if (m.basis) m.basis = f(m.basis); if (m.blong) m.blong = f(m.blong); if (m.sub) m.sub = f(m.sub); if (m.tLabel) m.tLabel = deInv(m.tLabel); });
    if (rep.facts) { ['usFut', 'us', 'fut', 'futDay'].forEach(function (kk) { var arr = rep.facts[kk]; if (Array.isArray(arr)) arr.forEach(function (x) { if (x && typeof x === 'object') { if (x.basis) x.basis = f(x.basis); if (x.blong) x.blong = f(x.blong); if (x.src && /investing/.test(x.src)) x.basis = deInv(x.basis || ''); } }); }); }
    if (rep.preview) rep.preview = f(rep.preview);
    if (rep.strategy) rep.strategy = f(rep.strategy);
    if (rep.title) rep.title = f(rep.title);
    if (rep.shareText) rep.shareText = f(rep.shareText);
    if (Array.isArray(rep.headlines)) rep.headlines.forEach(function (h) { if (h && h.title) h.title = f(h.title); });
    /* v4.12.33 · 국장 장전(pre)의 '전일 마감' 라벨 — 발행 당일이 찍힌 옛 리포트를 실제 직전 거래일로 보정 */
    if (rep.type === 'pre') {
      var sameMd = String(rep.date || '').slice(5).replace('-', '.');
      var pmd = prevCloseMdOf(rep);
      if (pmd && pmd !== sameMd) {
        var fixPrev = function (o) { if (o && o.basis === '전일 마감' && o.tLabel === sameMd) o.tLabel = pmd; };
        if (Array.isArray(rep.metrics)) rep.metrics.forEach(fixPrev);
        if (rep.facts) ['kospi', 'kosdaq', 'samsung', 'skhynix'].forEach(function (k) { fixPrev(rep.facts[k]); });
        if (typeof rep.shareText === 'string') rep.shareText = rep.shareText.split('전일 종가 ' + sameMd).join('전일 종가 ' + pmd);
      }
    }
    /* v4.12.72 · 소라 P1-3 — 휴장일 국장 리포트(저장분): 단계명 '국장 장전'→휴장 시황, 본문 '현재 시각 실시간'→'발행 시각 기준' */
    if (isKrHolidayRep(rep)) {
      var hmd = String(rep.date || '').slice(5).replace('-', '.');
      var hdow = rep.dow ? '(' + rep.dow + ')' : '';
      var hprev = krPrevMd(rep);
      rep.typeLabel = '휴장 시황';
      rep.title = hmd + ' ' + hdow + ' 휴장 · ' + hprev + ' 종가 기준';
      rep.dateLabel = hprev + ' 종가 기준';
      var holFix = function (str) {
        return String(str == null ? '' : str)
          .replace(/미국 지수 CFD 현재 시각 실시간 등락률/g, '미국 지수 선물추종 등락률(발행 시각 기준)')
          .replace(/현재 시각 실시간 등락률/g, '발행 시각 기준 등락률')
          .replace(/현재 시각 실시간/g, '발행 시각 기준');
      };
      if (Array.isArray(rep.summary)) rep.summary = rep.summary.map(holFix);
      if (Array.isArray(rep.sections)) rep.sections.forEach(function (se) { if (se && Array.isArray(se.paras)) se.paras = se.paras.map(holFix); });
      if (rep.strategy) rep.strategy = holFix(rep.strategy);
      if (rep.preview) rep.preview = holFix(rep.preview);
      if (rep.title) rep.title = holFix(rep.title);
    }
    return rep;
  }
  function hmOfIso(iso) {
    var t = Date.parse(iso || '');
    if (!isFinite(t)) return '';
    var d = new Date(t + 9 * 3600e3);
    return String(d.getUTCHours()).padStart(2, '0') + ':' + String(d.getUTCMinutes()).padStart(2, '0');
  }
  /* v4.11.4 · 발행 시각을 KST 날짜·요일까지 — '옛 날짜 리포트'를 오늘 값으로 오해하지 않게 기준일을 분명히 표시 */
  function kstPartsOfIso(iso) {
    var t = Date.parse(iso || '');
    if (!isFinite(t)) return null;
    var d = new Date(t + 9 * 3600e3);
    var p2 = function (n) { return String(n).padStart(2, '0'); };
    return {
      md: p2(d.getUTCMonth() + 1) + '.' + p2(d.getUTCDate()),
      dow: '일월화수목금토'[d.getUTCDay()],
      hm: p2(d.getUTCHours()) + ':' + p2(d.getUTCMinutes()),
      ymd: d.getUTCFullYear() + '-' + p2(d.getUTCMonth() + 1) + '-' + p2(d.getUTCDate())
    };
  }
  /* v4.12.22 · 실제 생성(발행) 시각 — '발행 YYYY.MM.DD HH:MM KST' (좁은 카드용 '발행 MM.DD HH:MM') */
  function pubKst(iso) {
    var t = Date.parse(iso || '');
    if (!isFinite(t)) return null;
    var d = new Date(t + 9 * 3600e3);
    var p2 = function (n) { return String(n).padStart(2, '0'); };
    return { y: d.getUTCFullYear(), md: p2(d.getUTCMonth() + 1) + '.' + p2(d.getUTCDate()), hm: p2(d.getUTCHours()) + ':' + p2(d.getUTCMinutes()) };
  }
  function pubFull(rep) { var p = pubKst(rep && rep.generatedAt); return p ? ('발행 ' + p.y + '.' + p.md + ' ' + p.hm + ' KST') : ''; }
  function pubShort(rep) { var p = pubKst(rep && rep.generatedAt); return p ? ('발행 ' + p.md + ' ' + p.hm) : ''; }
  /* v4.12.22b · 대상 거래일·세션 — 발행 일시와 분리해 '어느 장을 기준한 리포트인지' 명시 */
  /* v4.12.69 · KRX 휴장일 — 휴장일에 발행된 국장 리포트는 '국장 장전' 대신 '휴장 · 직전 거래일 종가 기준' 으로 정직하게 */
  var KR_HOLIDAYS = { '2026-12-25': '성탄절', '2026-12-31': '연말 휴장', '2027-01-01': '신정' };
  /* v4.12.81 · P1-1 — 미국 휴장일(성탄절·신정)에 발행된 미장 리포트는 대상일을 직전 실제 거래일로 */
  var US_HOLIDAYS = { '2026-12-25': '성탄절', '2027-01-01': '신정' };
  function usHolidayName(rep) {
    if (!rep || !rep.date) return '';
    var td = typeMeta(rep.type);
    if (td.market !== 'us') return '';
    var d = new Date(rep.date + 'T00:00:00Z'); var w = d.getUTCDay();
    if (w === 0 || w === 6) return '주말';
    return US_HOLIDAYS[rep.date] || '';
  }
  /* 리포트 지표의 실제 거래일(tLabel 예: '12.24')과 요일 */
  function usActualMd(rep) {
    var tl = '';
    try {
      var ms = rep.metrics || [];
      for (var i = 0; i < ms.length; i++) {
        var m = ms[i];
        if (m && (m.key === 'ixic' || m.key === 'spx' || m.key === 'dji') && m.tLabel) { tl = String(m.tLabel); break; }
      }
    } catch (_) {}
    if (!tl && rep.facts && rep.facts.us && rep.facts.us.length && rep.facts.us[0].tLabel) tl = String(rep.facts.us[0].tLabel);
    if (!/^\d{1,2}\.\d{1,2}$/.test(tl)) return null;
    var y = +String(rep.date || '').slice(0, 4) || (new Date().getFullYear());
    var mm = tl.split('.'); var dt = new Date(Date.UTC(y, +mm[0] - 1, +mm[1]));
    if (String(rep.date || '').slice(5, 7) === '01' && +mm[0] === 12) dt = new Date(Date.UTC(y - 1, +mm[0] - 1, +mm[1]));
    var wd = ['일', '월', '화', '수', '목', '금', '토'][dt.getUTCDay()];
    return { md: tl, dow: wd };
  }
  function usHolidayTxt(rep) {
    var nm = usHolidayName(rep);
    if (!nm) return '';
    var ac = usActualMd(rep);
    if (!ac) return (nm === '주말' ? '주말 휴장' : '미 휴장(' + nm + ')') + ' · 직전 거래일 종가 기준';
    return (nm === '주말' ? '주말 휴장' : '미 휴장(' + nm + ')') + ' · ' + ac.md + '(' + ac.dow + ') 정규장 마감 기준';
  }
  function prevKrxYmd(ymd) {
    var d = new Date(ymd + 'T00:00:00Z');
    for (var i = 0; i < 12; i++) {
      d.setUTCDate(d.getUTCDate() - 1);
      var s = d.getUTCFullYear() + '-' + String(d.getUTCMonth() + 1).padStart(2, '0') + '-' + String(d.getUTCDate()).padStart(2, '0');
      if (d.getUTCDay() !== 0 && d.getUTCDay() !== 6 && !KR_HOLIDAYS[s]) return s;
    }
    return ymd;
  }
  function krHolidayTxt(rep) {
    if (!rep) return '';
    var td = typeMeta(rep.type);
    if (td.market === 'us') return usHolidayTxt(rep);   /* v4.12.81 · P1-1 — 미장 휴장일도 직전 거래일 표기 */
    if (td.market !== 'kr' || !KR_HOLIDAYS[rep.date]) return '';   /* v4.12.72 · 지난 휴장일 리포트도 같은 라벨 */
    return '국내 휴장(' + KR_HOLIDAYS[rep.date] + ') · ' + String(prevKrxYmd(rep.date)).slice(5).replace('-', '.') + ' 종가 기준';
  }
  /* v4.12.72 · 소라 P1-3 — 휴장일에 발행된 국장 리포트(저장분 포함)는 단계명·제목도 실제 대상 세션에 맞춘다 */
  function isKrHolidayRep(rep) {
    if (!rep || !rep.date) return false;
    var td = typeMeta(rep.type);
    return td.market === 'kr' && !!KR_HOLIDAYS[rep.date];
  }
  function krPrevMd(rep) { return String(prevKrxYmd(rep.date)).slice(5).replace('-', '.'); }
  function targetLine(rep) {
    if (!rep) return '';
    var htxt = krHolidayTxt(rep);
    if (htxt) return htxt;
    var td = typeMeta(rep.type);
    var md = String(rep.date || '').slice(5).replace('-', '.');
    var dow = rep.dow ? '(' + rep.dow + ')' : '';
    var mk = td.market === 'us' ? '미' : '국내';
    var ph = ({ usclose: '정규장 마감', us2: '정규장 장중(후반)', us1: '정규장 장중(전반)', uspre: '정규장 개장 전(프리마켓)', close: '정규장 마감', pm: '정규장 장중(오후)', noon: '정규장 장중(오전)', pre: '정규장 개장 전' })[rep.type] || '정규장';
    return (md + dow + ' ' + mk + ' ' + ph + ' 기준').trim();
  }
  function kstTodayYmd() {
    var d = new Date(Date.now() + 9 * 3600e3);
    var p2 = function (n) { return String(n).padStart(2, '0'); };
    return d.getUTCFullYear() + '-' + p2(d.getUTCMonth() + 1) + '-' + p2(d.getUTCDate());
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
      /* v4.12.12 · PC 넓은 화면 전용 — 최신 리포트 핵심 지표 칩 6개 + 요약 2줄 (모바일에서는 CSS 로 숨김) */
      + '<div class="w483-bn-chips" id="reportBannerChips"></div>'
      + '<p class="w483-bn-sum" id="reportBannerSum">리포트를 불러오는 중…</p>'
      + '<div class="w483-bn-more" id="reportBannerMore"></div>'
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
  /* v4.12.12 · PC 홈 리포트 카드의 핵심 지표 칩 · 추가 요약 — 최신 리포트 숫자만 그대로 옮겨 적는다(가짜 값 0) */
  var BANNER_CHIP_KEYS = ['kospi', 'kosdaq', 'kospi200f', 'nqf', 'esf', 'sox'];
  function bannerChipsHtml(r) {
    var ms = (r && r.metrics) || [], by = {}, i, out = '';
    for (i = 0; i < ms.length; i++) if (ms[i] && ms[i].key) by[ms[i].key] = ms[i];
    for (i = 0; i < BANNER_CHIP_KEYS.length; i++) {
      var m = by[BANNER_CHIP_KEYS[i]];
      if (!m || m.value == null || m.value === '') continue;
      var cls = m.dir === 'up' ? 'w483-tup' : (m.dir === 'down' ? 'w483-tdown' : 'w483-tflat');
      out += '<span class="w483-chip"><i>' + esc(m.label || '') + '</i><b>' + esc(m.value) + '</b>'
        + (m.pctText ? '<em class="' + cls + '">' + esc(m.pctText) + '</em>' : '') + '</span>';
    }
    return out;
  }
  function bannerMoreHtml(r) {
    var s = (r && r.summary) || [], pick = [], i;
    var want = [1, 3, 2, 4, 5, 6];
    for (i = 0; i < want.length && pick.length < 2; i++) {
      var t = s[want[i]];
      if (t && pick.indexOf(t) < 0) pick.push(t);
    }
    return pick.map(function (t) { return '<p class="w483-bn-line">' + esc(t) + '</p>'; }).join('');
  }
  function renderBanner(j) {
    mountBanner();
    if (!banner) return;
    var r = j && j.report;
    var badge = $('#reportBannerBadge'), dateEl = $('#reportBannerDate'), sum = $('#reportBannerSum'), at = $('#reportBannerAt');
    var chipsEl = $('#reportBannerChips'), moreEl = $('#reportBannerMore');
    if (!r) {
      if (badge) badge.hidden = true;
      if (sum) sum.textContent = (j && j.message) || '리포트를 준비하고 있어요. 잠시 뒤 다시 확인해 주세요.';
      if (chipsEl) { chipsEl.innerHTML = ''; chipsEl.classList.remove('on'); }
      if (moreEl) { moreEl.innerHTML = ''; moreEl.classList.remove('on'); }
      return;
    }
    var type = j.type || r.type;
    var meta = typeMeta(type);
    var htxt = krHolidayTxt(r);
    if (badge) {
      badge.hidden = false;
      if (htxt) {
        /* v4.12.82 · 390px 좁은 폭 — 긴 휴장 배지가 제목을 밀어내지 않게 컴팩트 문구로 전환(전환은 CSS 미디어쿼리) */
        badge.innerHTML = '<span class="w483-bn-bd-l">🎄 휴장 · 직전 거래일 종가</span><span class="w483-bn-bd-s">🎄 휴장 · 직전 종가</span><span class="w483-bn-bd-xs">🎄 휴장</span>';
      } else {
        badge.textContent = meta.icon + ' ' + meta.label;
      }
      badge.className = 'w483-bn-badge' + (meta.market === 'us' ? ' us' : '');
      badge.setAttribute('data-t', type);
    }
    /* v4.12.22 · 발행 일시를 실제 생성 시각(generatedAt)으로 — 홈 좁은 카드엔 '발행 12.22 06:10' (기준일은 아래 줄) */
    var baseDate = String(r.date || '').slice(5).replace('-', '.') + (r.dow ? '(' + r.dow + ')' : '');
    if (dateEl) dateEl.textContent = pubShort(r) || (baseDate + ' 기준');
    if (sum) sum.textContent = r.preview || (r.summary && r.summary[0]) || r.title || '';
    if (chipsEl) { var ch = bannerChipsHtml(r); chipsEl.innerHTML = ch; chipsEl.classList.toggle('on', !!ch); }
    if (moreEl) { var mo = bannerMoreHtml(r); moreEl.innerHTML = mo; moreEl.classList.toggle('on', !!mo); }
    var pubTxt = pubFull(r) || (hmOfIso(r.generatedAt) ? '발행 ' + hmOfIso(r.generatedAt) + ' KST' : '');
    if (at) at.textContent = (j.pending ? '최근 리포트 · ' : '') + pubTxt + (targetLine(r) ? ' · 대상 ' + targetLine(r) : '') + (r.source === 'ai' ? ' · AI 편집' : ' · 자동 정리');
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
      + '  <span class="w483-m-pub" id="reportPubLbl"></span>'
      + '  <button type="button" class="w483-x" id="reportClose" aria-label="닫기">' + ICO('close', '', 15) + '</button>'
      + '</div>'
      + '<div class="w483-tabs" role="tablist" aria-label="리포트 타임">' + tabs + '</div>'
      + '<div class="w483-dates" id="reportDates" aria-label="최근 발행 리포트"></div>'
      + '<div class="w483-scroll" id="reportBody"></div>'
      + '<div class="w483-acts">'
      + '  <button type="button" class="w483-act primary" id="reportSumCopy">📋 요약 복사</button>'
      + '  <button type="button" class="w483-act" id="reportCopy">📋 단톡방 텍스트 복사</button>'
      + '  <button type="button" class="w483-act ml-icbtn" id="reportCard">' + ICO('cam', '', 14) + ' 카드 이미지 저장/공유</button>'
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
    m.querySelector('#reportBody').addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('[data-rview]') : null;
      if (b) {
        var v = b.getAttribute('data-rview');
        if (v && v !== state.view) { state.view = v; if (state.cur) { state.metricsAll = false; renderReport(state.cur); } }
        return;
      }
      if (e.target.closest && e.target.closest('#reportImgSave')) { onCardSave(); return; }
    });
    m.querySelector('#reportSumCopy').addEventListener('click', onSumCopy);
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
    loadAuto(true);   /* v4.12.32 · 열 때마다 최신 리포트 배너·이력 갱신(방금 발행된 최신 타임 즉시 반영) */
    load(t, date || '');
  }
  function openFromDeepLink() {
    buildModal();
    setOpen(true);
    loadAuto(true);
    load('latest', '');
  }
  /* v4.12.32 · 8타임 정기 발행 시각(분) — 국장 KST · 미장 뉴욕(ET) */
  var RPT_SLOT = { pre: [505, 'kr'], noon: [690, 'kr'], pm: [810, 'kr'], close: [950, 'kr'], uspre: [510, 'us'], us1: [690, 'us'], us2: [840, 'us'], usclose: [970, 'us'] };
  function rptYmdUTC(ymd) { return Date.UTC(Math.floor(ymd / 10000), Math.floor(ymd / 100) % 100 - 1, ymd % 100); }
  function rptPrevWeekdayYmd(ymd) {
    var d = ymd;
    for (var i = 0; i < 8; i++) {
      var t = rptYmdUTC(d) - 86400000;
      var dt = new Date(t);
      d = dt.getUTCFullYear() * 10000 + (dt.getUTCMonth() + 1) * 100 + dt.getUTCDate();
      var w = dt.getUTCDay();
      if (w >= 1 && w <= 5) break;
    }
    return d;
  }
  function rptNyNow(ms) {
    try {
      var f = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23', weekday: 'short' });
      var o = {};
      f.formatToParts(new Date(ms)).forEach(function (p) { o[p.type] = p.value; });
      var wd = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };
      var h = (+o.hour) % 24;
      return { ymd: (+o.year) * 10000 + (+o.month) * 100 + (+o.day), mins: h * 60 + (+o.minute), dow: wd[o.weekday] || 0 };
    } catch (_) { return null; }
  }
  function rptNyOffMin(ms) {
    var n = rptNyNow(ms);
    if (!n) return -300;
    var wall = rptYmdUTC(n.ymd) + n.mins * 60000;
    return Math.round((ms - wall) / 60000);
  }
  /* 타임별 '가장 최근 정기 발행 시각'의 UTC 에폭 — 지금 시각 이전 */
  function rptSlotEpoch(t, now) {
    var sl = RPT_SLOT[t];
    if (!sl) return 0;
    if (sl[1] === 'kr') {
      var p = new Date(now + 9 * 3600e3);   /* 전달된 시각 기준 KST (기본 now=Date.now()) */
      var ymd = p.getUTCFullYear() * 10000 + (p.getUTCMonth() + 1) * 100 + p.getUTCDate();
      var dow = p.getUTCDay(), mins = p.getUTCHours() * 60 + p.getUTCMinutes();
      if (!(dow >= 1 && dow <= 5 && mins >= sl[0])) ymd = rptPrevWeekdayYmd(ymd);
      return rptYmdUTC(ymd) + (sl[0] - 540) * 60000;
    }
    var n = rptNyNow(now);
    if (!n) return 0;
    var uymd = n.ymd;
    if (!(n.dow >= 1 && n.dow <= 5 && n.mins >= sl[0])) uymd = rptPrevWeekdayYmd(uymd);
    var base = rptYmdUTC(uymd);
    var off = rptNyOffMin(base + sl[0] * 60000 + 5 * 3600000);
    return base + (sl[0] + off) * 60000;
  }
  /* 지금 시각 기준으로 가장 최근에 발행됐어야 할 타임 (안내 문구용) — v4.12.32 국장·미장 8타임을 에폭으로 합쳐 비교
     (이전: 평일 15:50 이후엔 무조건 국장 마감 → 22:30 미장 장전이 가려짐) */
  function defaultTab() {
    var now = Date.now(), best = 'usclose', bestE = -1;
    Object.keys(RPT_SLOT).forEach(function (t) {
      var e = rptSlotEpoch(t, now);
      if (e > bestE) { bestE = e; best = t; }
    });
    return best;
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
    /* v4.12.66 · P2-17 — '최신'으로 열었을 때도 지금 보고 있는 리포트의 날짜칩이 선택(.on) 표시되게 */
    var curRep = state.cur && state.cur.report;
    var curDate = state.date || (curRep && curRep.date) || '';
    var curType = state.date ? state.tab : ((curRep && curRep.type) || state.tab);
    if (list.length) {
      list.forEach(function (x) {
        var meta = typeMeta(x.type);
        var on = curDate === x.date && curType === x.type;
        var holK = isKrHolidayRep(x);
        html += '<button type="button" class="w483-dchip' + (on ? ' on' : '') + (holK ? ' hol' : '') + '" data-rdate="' + esc(x.date) + '" data-rtype="' + esc(x.type) + '">'
          + esc(String(x.date || '').slice(5).replace('-', '.')) + ' ' + (holK ? '🎄 ' + esc('휴장') : meta.icon + ' ' + esc(meta.short)) + '</button>';
      });
    }
    host.innerHTML = html;
    host.hidden = !html;
  }

  function skelHtml() {
    return '<div class="w483-skel" aria-label="리포트 불러오는 중"><i class="big"></i><i></i><i></i><i></i><i></i><i></i><i></i><i style="width:60%"></i></div>';
  }

  function loadAuto(force) {
    /* v4.12.38 · Worker 폴링 다이어트 — 분당 1회로 제한(탭 복귀가 겹쳐도 최소 55초 간격) */
    if (!force && state.autoAt && Date.now() - state.autoAt < 55000) return Promise.resolve(state.auto);
    state.autoAt = Date.now();
    var p = fetchJson(WORKER + '/report/daily?type=latest');
    return p.then(function (j) {
      if (!j || !j.ok) { if (j && j.message) renderBanner(j); return j; }
      if (j.report) normalizeReport(j.report);
      state.auto = j; state.autoAt = Date.now();
      state.recent = j.recent || state.recent || [];
      renderBanner(j);
      try { sessionStorage.setItem(CACHE_KEY, JSON.stringify({ t: Date.now(), j: j })); } catch (_) {}
      return j;
    }).catch(function () { return null; });
  }

  function fetchJson(url) {
    return fetch(url, { cache: 'default', mode: 'cors' }).then(function (r) {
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
    /* v4.12.32 · '최신' 탭은 세션 메모리 캐시를 건너뛰고 항상 새로 받는다 — 앱을 켜 둔 사이 새 리포트가 발행돼도 바로 보이게 */
    if (state.tab === 'latest' && !state.date) delete state.cache[key];
    var hit = state.cache[key];
    if (hit && hit.ok && hit.report) {
      state.cur = hit;
      renderReport(hit);
      /* v4.12.3 · 실시간 스냅샷으로 리포트 지표를 덮지 않는다 — 단일 스냅샷 일치 */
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
        normalizeReport(j.report);
        state.cache[key] = j;
        state.cur = j;
        renderReport(j);
        /* v4.12.3 · 실시간 스냅샷으로 리포트 지표를 덮지 않는다 — 단일 스냅샷 일치 */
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
    /* v4.11.4 · 코스피200 선물 기준 배지 — '야간' → '야간 마감', '정규' → '정규장' (옛 캐시 리포트도 동일 표기) */
    var subRaw = m.key === 'kospi200f' ? (m.sub === '야간' ? '야간 마감' : m.sub === '정규' ? '정규장' : m.sub) : m.sub;
    var sub = subRaw && subRaw !== '美 전일' && subRaw !== '美' && subRaw !== '국내' ? '<span class="w483-mc-sub">' + esc(subRaw) + '</span>' : '';
    /* v4.12.22 · 기준 배지(전일 종가·정규장 마감·프리마켓·애프터마켓·CFD 실시간·실시간…) + 기준 시각
       — 종가·마감 계열은 날짜만(12/19), 실시간·프리/애프터 계열은 시각(HH:MM)을 작은 글씨로.
       — 옛 캐시 리포트(basis 없음)는 기존 sub 표시를 그대로 둔다. */
    var bk = '';
    if (m.basis) {
      var kind = m.bkind === 'live' ? 'live' : m.bkind === 'ext' ? 'ext' : m.bkind === 'close' ? 'close' : 'ref';
      var tShort = String(m.tLabel || '').replace(/\s*KST$/, '');
      bk = '<span class="w483-mc-b"><em class="w483-mc-bk bk-' + kind + '">' + esc(m.basis) + '</em>'
        + (tShort ? '<i class="w483-mc-bt">' + esc(tShort) + '</i>' : '') + '</span>';
    }
    /* v4.12.32 · 모달 지표 카드 제목도 '나스닥100 선물추종 (US TECH 100·CFD)' → '나스닥100 선물추종' (박스 폭에 맞게 괄호 티커 생략 · 배지 '선물추종 (CFD)'가 구분) */
    var mlab = String(m.label || '').replace(/선물추종\s*\([^()]*\)\s*$/, '선물추종').trim();
    return '<div class="w483-mc' + (m.live ? ' w483-mc-live' : '') + (m.basis ? ' w483-mc-hasb' : '') + '">'
      + '<span class="w483-mc-l">' + esc(mlab) + '</span>'
      + '<b class="w483-mc-v">' + esc(m.value) + '</b>'
      + '<span class="w483-mc-c ' + cls + '">' + esc(tail) + sub + '</span>'
      + bk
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
  /* 수급: “코스피: 외국인 2,582억원 순매도 · 기관 2,238억원 순매수 · 개인 37억원 순매수” · v4.8.18 선물 행 “선물 외국인 … · 기관 … · 개인 …” */
  function parseFlowLine(line) {
    var re = /(?:^|[\s•])\s*(코스피200\s*선물|코스피|코스닥|선물)?\s*(?:수급(?:은)?\s*)?[:：]?\s*(?:코스피200\s*선물|코스피|코스닥|선물)?\s*외국인(?:은)?\s+([\d,]+)\s*억원\s*(순매수|순매도)\s*[·,]\s*기관(?:은)?\s+([\d,]+)\s*억원\s*(순매수|순매도)\s*[·,]\s*개인(?:은)?\s+([\d,]+)\s*억원\s*(순매수|순매도)/;
    var m = line.match(re);
    if (!m) return null;
    var mk = m[1] || (line.match(/코스피200\s*선물|코스피|코스닥|선물/) || [''])[0];
    if (/선물/.test(mk)) mk = '선물';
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
    /* v4.12.22b · '12.22 06:00' 실제 날짜 접두 허용 */
    var dm = s.match(/^(\d{1,2}[./]\d{1,2})\s+(\d{1,2}:\d{2})\s+(.+)$/);
    var m = dm ? [s, dm[2], dm[3]] : s.match(/^(\d{1,2}:\d{2})\s+(.+)$/);
    if (!m) return null;
    var evDate = dm ? dm[1] : '';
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
    return { date: evDate, time: time, country: country, event: body, meta: meta };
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
    /* v4.12.22b · 헤드라인 끝 '......' 이중 말줄임표 → 한 개(또는 제거)로 깔끔하게 */
    title = title.replace(/(?:\.{2,}|…)+\s*$/, '').trim();
    if (!title) title = m[2].trim();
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
    var t = flatSumParens(String(s || '')).trim(), label = '';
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
      html += '<div class="w483-ev"><span class="w483-evt">' + esc((e.date ? e.date + ' ' : '') + e.time) + '</span>'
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
  /* ════ v4.12.54 · [한눈에 요약 | 상세 리포트] — 공유 카드와 같은 1장 대시보드를 실제 HTML/CSS로 ════ */
  function num2(v) { var n = parseFloat(String(v == null ? '' : v).replace(/[^0-9.\-]/g, '')); return isFinite(n) ? n : NaN; }
  function fmt2(v, dp) {
    if (!isFinite(v)) return '-';
    var d = dp == null ? 2 : dp;
    return v.toLocaleString('ko-KR', { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function pctStr(p) { var n = num2(p); return isFinite(n) ? ((n > 0 ? '+' : '') + n.toFixed(2) + '%') : (String(p == null ? '' : p) || ''); }
  function dcls(p) { var n = num2(p); return n > 0 ? 'up' : n < 0 ? 'down' : 'flat'; }
  /* 중복 괄호 정리 — '미국 지수 선물추종 (CFD) (선물추종·CFD 08:38 KST)' → '미국 지수 선물추종 (CFD · 08:38 KST)'
     v4.12.54b · 바로 붙은 '(야간) (야간선물 마감 06:00 KST)' 같은 반복 괄호도 한 겹으로 */
  function flatSumParens(s) {
    var t = String(s == null ? '' : s);
    t = t.replace(/\s*\(([^()]*)\)\s*\(\s*선물추종\s*[·,]?\s*CFD\s*([^()]*)\)/g, function (m, a, b) {
      var tt = String(b || '').trim();
      return ' (' + String(a || '').trim().replace(/\s*[·,]\s*$/, '') + (tt ? ' · ' + tt : '') + ')';
    });
    t = t.replace(/\s*\(([^()]{1,12})\)\s*\((\1[^()]*)\)/g, function (m, a, b) { return ' (' + b + ')'; });
    return t;
  }
  function metricMap(rep) { var m = {}; (rep && rep.metrics || []).forEach(function (x) { if (x && x.key && !m[x.key]) m[x.key] = x; }); return m; }
  /* v4.12.57 · 소라 P0-1 — 리포트 발행 시점의 세션 단계. 장중 스냅샷이면 '잠정/현재가(장중)', 마감 확정 뒤에만 '확정/종가' */
  function rptPhase(rep) {
    var f = (rep && rep.facts) || {};
    var ph = String(f.marketPhase || (rep && rep.marketPhase) || '').toLowerCase();
    var at = String((f.flow && f.flow.at) || f.asOf || '');
    var m = at.match(/(\d{1,2}:\d{2})/);
    var open = (ph === 'open' || ph === 'intraday' || ph === 'live');
    var closed = (ph === 'close' || ph === 'closed' || ph === 'after');
    return { ph: ph, open: open, closed: closed, hm: m ? m[1] : '' };
  }
  /* ═════════ v4.12.59 · 소라 P1-2 — 수급 확정/잠정·값을 홈 카드와 같은 단일 기준으로 ═════════
     · 오늘 수급이 '확정'인 것은 장 마감 뒤 값이 5분 이상 그대로일 때뿐 (app.js mlFlowConfirmed)
     · 확정 전에는 리포트도 홈 카드와 같은 최신 스냅샷(app.js mlFlowSnap) 값 + '잠정 (HH:MM 기준)'
     · 지난 거래일 리포트는 저장된 값을 그대로 확정치로 둔다 */
  function flowStateOf(rep) {
    var f = (rep && rep.facts) || {}, fl = f.flow || {};
    var dd = String((fl.kospi && fl.kospi.date) || (fl.kosdaq && fl.kosdaq.date) || '').replace(/[^0-9]/g, '').slice(0, 8);
    var ph = rptPhase(rep);
    var snap = null, today = '';
    try { if (typeof window !== 'undefined' && typeof window.mlFlowSnap === 'function') snap = window.mlFlowSnap(); } catch (_) {}
    try { if (typeof window !== 'undefined' && typeof window.kstToday === 'function') today = window.kstToday(); } catch (_) {}
    var sameDay = !!(dd && today && dd === today);
    var confirmed = sameDay ? !!(snap && snap.confirmed && snap.date === dd) : !ph.open;
    var hm = (sameDay && snap && snap.hm) || ph.hm || '';
    return { dd: dd, sameDay: sameDay, ph: ph, confirmed: confirmed, snap: snap, rep: fl, hm: hm };
  }
  function flowRowOf(fs, key) {
    if (fs.sameDay && fs.snap && fs.snap[key]) { var x = fs.snap[key]; return { foreign: num2(x.f), institution: num2(x.o), personal: num2(x.p) }; }
    var r = fs.rep && fs.rep[key];
    return r ? { foreign: num2(r.foreign), institution: num2(r.institution), personal: num2(r.personal) } : null;
  }
  function flowTagOf(fs) {
    var t = /^[0-9]{8}$/.test(fs.dd) ? fs.dd.slice(4, 6) + '.' + fs.dd.slice(6, 8) : '';
    if (!t) return '';
    if (!fs.sameDay) return t + (fs.ph.closed ? ' 확정' : ' 전일 마감');
    if (fs.confirmed) return t + ' 확정';
    return t + ' 잠정' + (fs.hm ? ' (' + fs.hm + ' 기준)' : '');
  }
  function applyLiveFlow(rep) {
    if (!rep || typeof rep !== 'object') return rep;
    var fs = flowStateOf(rep);
    try { rep.__flow = { dd: fs.dd, hm: fs.hm, confirmed: fs.confirmed, sameDay: fs.sameDay }; } catch (_) {}
    if (fs.sameDay && !fs.snap) {
      try {
        if (!window.__mlRptFlowQ && typeof window.loadMktTrend === 'function') {
          window.__mlRptFlowQ = true;
          Promise.resolve(window.loadMktTrend()).catch(function () {}).then(function () { window.__mlRptFlowQ = false; });
        }
      } catch (_) {}
    }
    if (!fs.sameDay || !fs.snap) return rep;
    var fmtE = function (n) { return Math.abs(Math.round(Number(n) || 0)).toLocaleString('en-US'); };
    var word = function (n) { return n > 0 ? '순매수' : n < 0 ? '순매도' : '보합'; };
    var rowTxt = function (mk, x) { return mk + ' 외국인 ' + fmtE(x.foreign) + '억원 ' + word(x.foreign) + ' · 기관 ' + fmtE(x.institution) + '억원 ' + word(x.institution) + ' · 개인 ' + fmtE(x.personal) + '억원 ' + word(x.personal); };
    var fixLine = function (s) {
      var t = String(s == null ? '' : s);
      t = t.replace(/(코스피|코스닥|선물)\s*외국인\s*[0-9,]+억원?\s*(?:순매수|순매도|보합)?\s*·\s*기관\s*[0-9,]+억원?\s*(?:순매수|순매도|보합)?\s*·\s*개인\s*[0-9,]+억원?\s*(?:순매수|순매도|보합)?/g, function (all, mk) {
        var key = mk === '코스피' ? 'kospi' : mk === '코스닥' ? 'kosdaq' : 'futures';
        var x = flowRowOf(fs, key);
        return x ? rowTxt(mk, x) : all;
      });
      if (!fs.confirmed) {
        t = t.replace(/(\d{1,2}\.\d{1,2})([^\n]{0,8})확정(?!치)/g, function (all, d, mid) { return d + mid + '잠정' + (fs.hm ? ' (' + fs.hm + ' 기준)' : ''); });
        t = t.replace(/(투자자별 수급)\s*\(([^()]{0,80}?)\s*(\d{1,2}:\d{2})\s*KST\s*기준\)/g, function (all, h, a, tm) { return h + ' (' + a + ' ' + (fs.hm || tm) + ' KST 기준 · 잠정)'; });
      }
      return t;
    };
    if (Array.isArray(rep.summary)) rep.summary = rep.summary.map(fixLine);
    if (Array.isArray(rep.sections)) rep.sections.forEach(function (se) { if (se && Array.isArray(se.paras)) se.paras = se.paras.map(fixLine); });
    if (typeof rep.strategy === 'string') rep.strategy = fixLine(rep.strategy);
    if (typeof rep.preview === 'string') rep.preview = fixLine(rep.preview);
    return rep;
  }
  function dashKpiKeys(rep) {
    var us = typeMeta(rep.type).market === 'us';
    return us ? ['ixic', 'spx', 'dji', 'sox', 'nqf', 'esf', 'nvda', 'mu']
              : ['kospi', 'kosdaq', 'kospi200f', 'nqf', 'esf', 'sox', 'nvda', 'mu'];
  }
  function dRowHtml(name, val, pct, extra, cls) {
    return '<div class="w483-drow' + (cls ? ' ' + cls : '') + '"><span class="w483-dn">' + esc(name) + '</span>'
      + (extra ? '<i class="w483-dex">' + esc(extra) + '</i>' : '')
      + '<b class="w483-dv">' + esc(val) + '</b>'
      + '<em class="w483-dp w483-t' + dcls(pct) + '">' + esc(pct || '') + '</em></div>';
  }
  function dCard(title, inner, cls) {
    if (!inner) return '';
    return '<section class="w483-dcard' + (cls ? ' ' + cls : '') + '">' + (title ? '<h4>' + title + '</h4>' : '') + inner + '</section>';
  }
  function corrHtml(rep) {
    if (!rep || !Array.isArray(rep.corrected) || !rep.corrected.length) return '';
    return '<div class="w483-corr" role="note">🩹 <b>정정 안내</b> ' + rep.corrected.map(function (c) { return esc(c && (c.note || c.label) || ''); }).join(' / ') + '</div>';
  }
  function dashSummaryHtml(rep) {
    var arr = (rep.summary || []).slice(0, 6).filter(function (x) { return String(x || '').trim(); });
    if (!arr.length) return '';
    return dCard('📌 한눈에 보기', '<ul class="w483-dbul">' + arr.map(function (s) { return '<li>' + fmtInline(flatSumParens(s)) + '</li>'; }).join('') + '</ul>', 'w483-dsum');
  }
  function dashKrHtml(rep) {
    var ms = metricMap(rep), parts = '';
    var rows = [ms.kospi, ms.kosdaq, ms.kospi200f].filter(Boolean).map(function (m) {
      return dRowHtml(String(m.label || '').replace(/\s*선물추종.*$/, '').replace(/야간선물$/, '선물'), m.value, m.pctText || m.chgText || '', (m.basis || '') + (m.tLabel ? ' ' + m.tLabel : ''));
    }).join('');
    if (rows) parts += '<div class="w483-drows">' + rows + '</div>';
    var f = rep.facts || {}, fl = f.flow || {};
    /* v4.12.59 · 소라 P1-2 — 홈 카드와 같은 스냅샷·같은 확정 판정 (확정 전엔 잠정 (HH:MM 기준)) */
    var fs = flowStateOf(rep);
    var fr = [['kospi', '코스피'], ['kosdaq', '코스닥'], ['futures', '선물']].map(function (p) { var r = flowRowOf(fs, p[0]); return r ? { nm: p[1], d: r } : null; }).filter(Boolean);
    if (fr.length) {
      var cell = function (x) {
        var v = num2(x); var c = v > 0 ? 'up' : v < 0 ? 'down' : 'flat';
        return '<td class="r"><b class="' + c + '">' + (v > 0 ? '+' : '') + fmt2(v, 0) + '</b><small>' + (v > 0 ? '순매수' : v < 0 ? '순매도' : '보합') + '</small></td>';
      };
      var flowTag = flowTagOf(fs);
      parts += '<div class="w483-dcap"><span>투자자별 수급' + (flowTag ? ' · ' + flowTag : '') + '</span><span>단위 억원</span></div>'
        + '<div class="w483-dtblwrap"><table class="w483-dtbl"><thead><tr><th>시장</th><th class="r">외국인</th><th class="r">기관</th><th class="r">개인</th></tr></thead><tbody>'
        + fr.map(function (r) { return '<tr><td>' + esc(r.nm) + '</td>' + cell(r.d.foreign) + cell(r.d.institution) + cell(r.d.personal) + '</tr>'; }).join('')
        + '</tbody></table></div>';
    }
    return dCard('📈 국내 증시 &amp; 수급', parts, 'w483-dkr w483-dons');
  }
  function dashUsHtml(rep) {
    var f = rep.facts || {}, ms = metricMap(rep), rows = '';
    var us = Array.isArray(f.us) ? f.us : [];
    var pick = [['.DJI', 'dji'], ['.SPX', 'spx'], ['.IXIC', 'ixic'], ['.SOX', 'sox']];
    /* v4.12.57 · 소라 P0-1 — KPI 와 상세가 같은 스냅샷(metrics)의 표시 문자열을 그대로 써서 9,831.26 vs 9,831.27 같은 반올림 차이 제거 */
    var got = pick.map(function (p) {
      var m = ms[p[1]];
      var x = us.filter(function (u) { return u && u.key === p[0]; })[0];
      if (m) return { nm: (x && x.label) || m.label || p[1], vs: String(m.value == null ? '' : m.value), pc: m.pctText || m.chgText || '', tl: m.tLabel || (x && x.tLabel) || '' };
      if (x) return { nm: x.label || p[1], vs: fmt2(num2(x.v), 2), pc: pctStr(x.pc), tl: x.tLabel || '' };
      return null;
    }).filter(Boolean);
    if (got.length) {
      rows += '<div class="w483-dcap"><span>간밤 미 증시 마감' + (got[0].tl ? ' · ' + got[0].tl : '') + '</span><span>현물 정규장</span></div><div class="w483-drows">'
        + got.map(function (x) { return dRowHtml(x.nm, x.vs, x.pc, ''); }).join('') + '</div>';
    }
    var fut = Array.isArray(f.usFut) ? f.usFut.slice(0, 2) : [];
    if (fut.length) {
      rows += '<div class="w483-dcap"><span>미국 지수 선물추종</span><span>' + esc(fut[0].tLabel || '') + '</span></div><div class="w483-drows">'
        + fut.map(function (x) { return dRowHtml(String(x.label || '').replace(/\s*\([^()]*\)\s*$/, ''), fmt2(num2(x.v), 2), pctStr(x.pc), ''); }).join('') + '</div>';
    }
    return dCard('🌙 간밤 미 증시 &amp; 선물', rows, 'w483-dus w483-dons');
  }
  function dramPctOf(d) { var a = num2(d.avg), c = num2(d.chg); var prev = a - c; return (prev > 0 && isFinite(c)) ? (c / prev * 100) : NaN; }
  function dashSemiHtml(rep) {
    var ms = metricMap(rep), parts = '';
    var pairs = [['nvda', 'nvda_ext', '엔비디아'], ['mu', 'mu_ext', '마이크론'], ['tsla', 'tsla_ext', '테슬라']].map(function (t) {
      var a = ms[t[0]], e = ms[t[1]]; if (!a) return null; return { nm: t[2], a: a, e: e || null };
    }).filter(Boolean);
    if (pairs.length) {
      var rows = pairs.map(function (p) {
        var e = p.e;
        return '<div class="w483-dxrow"><span class="w483-dn">' + esc(p.nm) + '</span>'
          + '<span class="w483-dx2"><b>' + esc(p.a.value) + '</b><em class="w483-t' + dcls(p.a.pctText || p.a.chgText) + '">' + esc(p.a.pctText || p.a.chgText || '') + '</em></span>'
          + (e ? '<span class="w483-dx3"><i>→ ' + esc(e.basis || '시간외') + '</i><b>' + esc(e.value) + '</b><em class="w483-t' + dcls(e.pctText || e.chgText) + '">' + esc(e.pctText || e.chgText || '') + '</em></span>' : '<span class="w483-dx3"></span>')
          + '</div>';
      }).join('');
      parts += '<div class="w483-dcap"><span>미국 반도체 · 빅테크</span><span>정규장 → 시간외</span></div><div class="w483-drows">' + rows + '</div>';
    }
    var krs = [ms.samsung, ms.skhynix].filter(Boolean);
    if (krs.length) {
      var sph = rptPhase(rep);
      /* v4.12.57 · 소라 P0-1 — 장중 스냅샷이면 'HH:MM 현재가 (KRX 장중)' · 마감 뒤에만 'KRX 정규장 종가' */
      var krLbl = sph.open ? ((sph.hm ? sph.hm + ' ' : '') + '현재가 (KRX 장중)') : (sph.closed ? 'KRX 정규장 종가' : 'KRX 전일 종가');
      parts += '<div class="w483-dcap"><span>국내 반도체 대형주</span><span>' + esc(krLbl) + '</span></div><div class="w483-drows">'
        + krs.map(function (m) { return dRowHtml(m.label, m.value, m.pctText || m.chgText || '', (m.basis || '') + (m.tLabel ? ' ' + m.tLabel : '')); }).join('') + '</div>';
    }
    var dram = (rep.facts && Array.isArray(rep.facts.dram)) ? rep.facts.dram.slice(0, 2) : [];
    if (dram.length) {
      var today = kstTodayYmd();
      parts += '<div class="w483-dcap"><span>DRAMeXchange 현물가</span><span>전일 대비</span></div><div class="w483-drows">'
        + dram.map(function (d) {
          var pc = dramPctOf(d);
          var md = String(d.date || '').slice(5).replace('-', '.');
          var old = /^\d{4}-\d{2}-\d{2}$/.test(String(d.date || '')) && (Date.parse(d.date + 'T00:00:00+09:00') < Date.now() - 4 * 86400e3);
          var dAge = old ? Math.round((Date.now() - Date.parse(d.date + 'T00:00:00+09:00') - 9 * 3600e3) / 86400000) : 0;
          /* v4.12.66 · 리포트 2.0 — DRAM 기간 고점 대비 % (DRAMeXchange 표 h=고점) */
          var dHi = dramHighOf(d);
          var offTxt = (isFinite(dHi) && dHi > 0) ? ('고점比 ' + ((num2(d.avg) / dHi - 1) * 100).toFixed(1) + '% · ') : '';
          return dRowHtml(String(d.name || '').split(' (')[0].replace(/\s+\d+G.*$/, ''), '$' + fmt2(num2(d.avg), 3), isFinite(pc) ? pctStr(pc) : '보합', offTxt + md + (old ? ' 발표 · ' + (dAge > 0 ? dAge + '일 지연' : '지연') : ''));
        }).join('') + '</div>';
    }
    return dCard('💾 반도체 · 시간외 · DRAM 현물', parts, 'w483-dsemi');
  }
  function dashMacroHtml(rep) {
    var f = rep.facts || {}, parts = '';
    if (f.fx) parts += dRowHtml('원/달러', fmt2(num2(f.fx.v), 2) + '원', pctStr(f.fx.pc), (f.fx.basis || '') + (f.fx.tLabel ? ' ' + f.fx.tLabel : ''));
    if (f.us10y) parts += dRowHtml('미 10년물', fmt2(num2(f.us10y.v), 3) + '%', (num2(f.us10y.c) >= 0 ? '+' : '') + fmt2(num2(f.us10y.c) * 100, 1) + 'bp', (f.us10y.basis || '') + (f.us10y.tLabel ? ' ' + f.us10y.tLabel : ''));
    if (f.dxy) parts += dRowHtml('달러인덱스', fmt2(num2(f.dxy.v), 3), pctStr(f.dxy.pc), f.dxy.basis || '');
    if (f.wti) parts += dRowHtml('WTI', '$' + fmt2(num2(f.wti.v), 2), pctStr(f.wti.pc), (f.wti.basis || '') + (f.wti.tLabel ? ' ' + f.wti.tLabel : ''));
    if (f.btc) parts += dRowHtml('비트코인', fmt2(num2(f.btc.krw), 0) + '원', pctStr(f.btc.pc), isFinite(num2(f.btc.kimchi)) ? ('김프 ' + pctStr(f.btc.kimchi)) : '');
    if (!parts) return '';
    return dCard('💱 환율 · 금리 · 원자재 · 코인', '<div class="w483-drows">' + parts + '</div>', 'w483-dmacro w483-dons');
  }
  /* ═══ v4.12.66 · 🔥 시황 리포트 2.0 — VIX·공탐 + 인기테마 TOP3 + 수급·공매도 + DRAM 고점대비% + 다가올 일정·휴장 + 좌우 대칭 ═══ */
  function dx() { return (state.x = state.x || { at: 0, busy: false, fng: null, themes: [], short: [], shortD1: '', dram: null }); }
  function fngKo(cls) {
    var c = String(cls || '').toLowerCase();
    if (c.indexOf('extreme fear') >= 0) return '극단적 공포';
    if (c.indexOf('fear') >= 0) return '공포';
    if (c.indexOf('extreme greed') >= 0) return '극단적 탐욕';
    if (c.indexOf('greed') >= 0) return '탐욕';
    return '중립';
  }
  function dramHighOf(d) {
    var x = dx();
    if (!x.dram || !d || !d.name) return NaN;
    var nm = String(d.name).replace(/\s+/g, ' ').trim().toLowerCase();
    var best = NaN;
    for (var i = 0; i < x.dram.length; i++) {
      var rows = (x.dram[i] && x.dram[i].rows) || [];
      for (var j = 0; j < rows.length; j++) {
        var rn = String(rows[j].n || '').replace(/\s+/g, ' ').trim().toLowerCase();
        if (rn === nm || rn.indexOf(nm.slice(0, 12)) === 0 || nm.indexOf(rn.slice(0, 12)) === 0) { if (isNum(num2(rows[j].h)) && num2(rows[j].h) > 0) return num2(rows[j].h); }
      }
    }
    return best;
  }
  /* 추가 데이터(공탐·테마·공매도·DRAM) — 2분 캐시 · 실패해도 리포트는 기본 데이터로 그대로 보인다 */
  function loadExtras(rep) {
    var x = dx();
    if (x.busy) return;
    if (x.at && Date.now() - x.at < 120000) return;
    x.busy = true;
    var jf = function (u) { return fetch(u, { cache: 'no-store', mode: 'cors' }).then(function (r) { return r.json(); }).catch(function () { return null; }); };
    Promise.all([
      jf(WORKER + '/themes/kr'),
      jf(WORKER + '/short/top?mkt=kr'),
      jf(WORKER + '/dram/spot'),
      jf('https://api.alternative.me/fng/?limit=1')
    ]).then(function (arr) {
      x.busy = false; x.at = Date.now();
      try {
        x.themes = (arr[0] && arr[0].ok && arr[0].items) ? arr[0].items.slice() : [];
        x.short = (arr[1] && arr[1].ok && arr[1].rows) ? arr[1].rows.slice() : [];
        x.shortD1 = (arr[1] && arr[1].d1) ? String(arr[1].d1) : '';
        x.dram = (arr[2] && arr[2].ok && arr[2].sections) ? arr[2].sections : null;
        var fg = arr[3] && arr[3].data && arr[3].data[0];
        x.fng = fg ? { v: num2(fg.value), cls: fg.value_classification || '' } : null;
      } catch (_) {}
      try { if (state.open && state.cur && state.cur.report && state.view !== 'detail') renderReport(state.cur); } catch (_) {}
    });
  }
  function dashSentHtml(rep) {
    var ms = metricMap(rep), x = dx(), rows = '';
    var v = ms.vix;
    if (v) rows += dRowHtml('VIX', v.value, v.pctText || v.chgText || '', (v.blong || v.basis || '') + (v.tLabel ? ' ' + v.tLabel : ''));
    if (x.fng && isFinite(x.fng.v)) rows += dRowHtml('공포·탐욕', String(Math.round(x.fng.v)), fngKo(x.fng.cls), 'alternative.me · 코인');
    if (!rows) return '';
    return dCard('😱 시장 심리 · VIX · 공포탐욕', '<div class="w483-drows">' + rows + '</div>', 'w483-dsent');
  }
  function dashThemesHtml(rep) {
    var x = dx();
    var items = (x.themes || []).slice().sort(function (a, b) { return (num2(b.value) || 0) - (num2(a.value) || 0); }).slice(0, 3);
    if (!items.length) return '';
    var rows = items.map(function (t, i) {
      var ld = (t.leaders || [])[0];
      return '<div class="w483-drow"><span class="w483-dn">' + (i + 1) + '. ' + esc(t.name) + (ld ? ' <i class="w483-dex">' + esc(ld.name) + ' ' + esc(pctStr(ld.pct)) + '</i>' : '') + '</span>'
        + '<em class="w483-dp w483-t' + dcls(t.pct) + '">' + esc(pctStr(t.pct)) + '</em></div>';
    }).join('');
    return dCard('🔥 인기 테마 TOP 3', '<div class="w483-dcap"><span>거래대금순 · 네이버 테마</span><span>조회 시점</span></div><div class="w483-drows">' + rows + '</div>', 'w483-dthemes');
  }
  function dashShortHtml(rep) {
    var x = dx();
    var rows = (x.short || []).slice().sort(function (a, b) { return (num2(b.rlim) || 0) - (num2(a.rlim) || 0); }).slice(0, 3);
    if (!rows.length) return '';
    var d1 = String(x.shortD1 || '').slice(4);
    var inner = '<div class="w483-dcap"><span>공매도 거래 비중 상위' + (d1 ? ' · ' + d1.slice(0, 2) + '.' + d1.slice(2) : '') + '</span><span>비중 · 등락</span></div><div class="w483-drows">'
      + rows.map(function (r) { return dRowHtml(String(r.name || ''), (num2(r.rlim) || 0).toFixed(2) + '%', pctStr(r.pct), (num2(r.tradAmt) ? fmt2(num2(r.tradAmt) / 1e8, 0) + '억' : '')); }).join('') + '</div>';
    return dCard('📉 공매도 상위', inner, 'w483-dshort');
  }
  function dashHeadsHtml(rep) {
    var hds = (rep.headlines || []).slice(0, 4);
    if (!hds.length) return '';
    var inner = '<div class="w483-dcap"><span>주요 헤드라인</span><span>TOP ' + hds.length + '</span></div><div class="w483-dhlist">'
      + hds.map(function (h2) {
        var tt = esc(String(h2.title || '').replace(/(?:\.{2,}|…)+\s*$/, '').trim());
        return h2.link ? '<a href="' + esc(h2.link) + '" target="_blank" rel="noopener noreferrer"><em>' + esc(h2.src || '') + '</em><span>' + tt + '</span></a>'
          : '<div class="w483-dhl"><em>' + esc(h2.src || '') + '</em><span>' + tt + '</span></div>';
      }).join('') + '</div>';
    return dCard('📰 주요 헤드라인', inner, 'w483-dheads');
  }
  function dashEventsHtml(rep) {
    /* v4.12.66 · 리포트 2.0 — 지나간 일정은 빼고 '다가올 일정'만 + 연말 휴장 안내 */
    var now = Date.now();
    var evs = (rep.events || []).filter(function (e) {
      if (!e || !e.time || !e.event) return false;
      if (/^\d{1,2}:\d{2}/.test(String(e.time))) {
        var dt = String(e.date || '') + 'T' + String(e.time).slice(0, 5) + ':00+09:00';
        var t = Date.parse(dt);
        if (isFinite(t) && t < now - 20 * 60000) return false;
      }
      return true;
    }).slice(0, 4);
    var hol = [];
    try {
      var today = kstTodayYmd();
      var addH = function (set, nm) {
        if (typeof set === 'undefined' || !set) return;
        set.forEach(function (d) {
          if (String(d).replace(/-/g, '') >= String(today)) hol.push({ d: d, nm: nm });
        });
      };
      addH(typeof KR_HOLIDAYS !== 'undefined' ? KR_HOLIDAYS : null, '한국');
      addH(typeof US_HOLIDAYS !== 'undefined' ? US_HOLIDAYS : null, '미국');
    } catch (_) {}
    var holMap = {};
    hol.forEach(function (o) { holMap[o.d] = (holMap[o.d] ? holMap[o.d] + '·' : '') + o.nm; });
    var holRows = Object.keys(holMap).sort().slice(0, 3).map(function (d) {
      return '<div class="w483-dev"><span class="w483-devt">' + esc(d.slice(5).replace('-', '.')) + '</span><span class="w483-devc">휴장</span><b>' + esc(holMap[d]) + ' 증시 휴장</b></div>';
    }).join('');
    if (!evs.length && !holRows) return '';
    var inner = '';
    if (evs.length) {
      inner += '<div class="w483-dcap"><span>다가올 일정</span><span>KST</span></div><div class="w483-drows">'
        + evs.map(function (e) {
          var md = String(e.date || '').slice(5).replace('-', '.');
          return '<div class="w483-dev"><span class="w483-devt">' + esc((md ? md + ' ' : '') + e.time) + '</span><span class="w483-devc">' + esc(KR_COUNTRY[e.country] || e.country || '') + '</span><b>' + esc(e.event) + '</b></div>';
        }).join('') + '</div>';
    }
    if (holRows) inner += '<div class="w483-dcap"><span>휴장 안내</span><span>한국 · 미국</span></div><div class="w483-drows">' + holRows + '</div>';
    return dCard('📅 다가올 일정 · 휴장', inner, 'w483-dev2');
  }
  function dashHtml(rep) {
    var ms = metricMap(rep);
    var kpi = dashKpiKeys(rep).map(function (k) { return ms[k]; }).filter(Boolean).map(function (m) {
      return '<div data-dk="' + esc(m.key) + '">' + metricHtml(m) + '</div>';
    }).join('');
    var usFirst = typeMeta(rep.type).market === 'us';
    var pair1 = usFirst ? [dashUsHtml(rep), dashKrHtml(rep)] : [dashKrHtml(rep), dashUsHtml(rep)];
    var pairs = [
      pair1,
      [dashSemiHtml(rep), dashThemesHtml(rep)],
      [dashShortHtml(rep), dashSentHtml(rep)],
      [dashMacroHtml(rep), dashEventsHtml(rep)],
      [dashHeadsHtml(rep), '']
    ];
    var grid = '';
    pairs.forEach(function (pr) {
      var l = pr[0] || '', r = pr[1] || '';
      if (!l && !r) return;
      if (!l || !r) { grid += '<div class="w483-dpair solo">' + (l || r) + '</div>'; return; }
      grid += '<div class="w483-dpair">' + l + r + '</div>';
    });
    var strat = rep.strategy ? '<div class="w483-strat w483-dstrat"><b>🎯 한 줄 전략</b><span>' + fmtInline(flatSumParens(rep.strategy)) + '</span></div>' : '';
    var note = '<p class="w483-note">' + (rep.source === 'ai' ? '🤖 Workers AI 편집 · ' : '⚙️ 수집 수치 자동 정리 · ')
      + esc((pubFull(rep) ? pubFull(rep) + ' · ' : '') + (rep.date ? rep.date.replace(/-/g, '.') + ' 기준' : '')) + ' · 본문 수치는 발행 시각 기준 스냅샷 · 테마·공매도·공포탐욕 카드는 조회 시점 기준이며 투자 판단의 책임은 본인에게 있습니다.</p>';
    return '<div class="w483-dash" id="reportDash">'
      + corrHtml(rep)
      + '<div class="w483-dkpi" id="reportKpi">' + kpi + '</div>'
      + dashSummaryHtml(rep)
      + '<div class="w483-dpairs">' + grid + '</div>'
      + strat + note + '</div>';
  }
  function viewBarHtml(view) {
    var on = view === 'detail' ? 'detail' : 'summary';
    return '<div class="w483-viewbar">'
      + '<div class="w483-seg" role="tablist" aria-label="리포트 보기 방식">'
      + '<button type="button" role="tab" data-rview="summary" class="' + (on === 'summary' ? 'on' : '') + '" aria-selected="' + (on === 'summary' ? 'true' : 'false') + '">한눈에 요약</button>'
      + '<button type="button" role="tab" data-rview="detail" class="' + (on === 'detail' ? 'on' : '') + '" aria-selected="' + (on === 'detail' ? 'true' : 'false') + '">상세 리포트</button>'
      + '</div>'
      + '<button type="button" class="w483-imgsave" id="reportImgSave" aria-label="리포트 이미지 저장">📷 이미지 저장</button>'
      + '</div>';
  }
  /* 📷 이미지 저장 — 기존 공유 카드 PNG(1080px) 를 곧바로 다운로드 */
  function onCardSave() {
    var j = state.cur;
    if (!j || !j.report) { toast('저장할 리포트가 없어요'); return; }
    var rep = j.report;
    Promise.resolve(document.fonts && document.fonts.ready ? document.fonts.ready : null).catch(function () {}).then(function () {
      var cv;
      try { cv = buildCardCanvases(rep)[0]; } catch (e) { cv = null; }
      if (!cv) { toast('카드 이미지를 만들지 못했어요'); return; }
      var name = 'market-live-report-' + rep.type + '-' + String(rep.date || '').replace(/-/g, '') + '.png';
      var url = '';
      try { url = cv.toDataURL('image/png'); } catch (_) {}
      if (!url) { toast('이미지를 저장하지 못했어요'); return; }
      var a = document.createElement('a'); a.href = url; a.download = name; a.rel = 'noopener';
      document.body.appendChild(a); a.click(); a.remove();
      toast('📷 리포트 이미지를 저장했어요 · marketlive.kr', 2400);
    });
  }

  function renderReport(j) {
    var r = j.report;
    state.cur = j;
    try { applyLiveFlow(r); } catch (_) {}   /* v4.12.59 · 수급 스냅샷·잠정 라벨 반영 */
    var dateLbl = $('#reportDateLbl');
    /* v4.12.22b · 대상 거래일(기준)과 발행 일시를 분리 — '대상: 12.21(월) 미 정규장 마감 기준' / '발행 2026.12.22 06:40 KST' */
    if (dateLbl) dateLbl.textContent = '대상: ' + targetLine(r);
    var pubLbl = $('#reportPubLbl');
    if (pubLbl) pubLbl.textContent = (pubFull(r) || '') + (r.source === 'ai' ? ' · AI 편집' : ' · 자동 정리');
    renderTabs();
    var body = $('#reportBody');
    if (!body) return;
    var view = state.view === 'detail' ? 'detail' : 'summary';
    var bar = viewBarHtml(view);
    /* v4.12.54 · 기본값 '한눈에 요약' — 공유 카드와 같은 1장 대시보드를 실제 HTML/CSS 로 보여준다 */
    if (view === 'summary') {
      body.innerHTML = bar + dashHtml(r);
      body.scrollTop = 0;
      setActionsEnabled(true);
      try { loadExtras(r); } catch (_) {}
      return;
    }
    var html = bar;
    var allM = r.metrics || [];
    html += '<div class="w483-live" id="reportLiveLbl" hidden></div>';
    /* v4.11.4 · 오늘 날짜가 아닌 리포트면 상단에 기준일 안내를 띄운다 (옛 날짜 값을 오늘 값으로 오해 방지) */
    var kpS = kstPartsOfIso(r.generatedAt);
    var todayY = kstTodayYmd();
    if (r.date && r.date !== todayY) {
      html += '<div class="w483-stalebasis" id="reportStaleBasis">📅 이 리포트는 <b>' + esc(r.dateLabel || r.date) + '</b> 기준 · '
        + esc(pubFull(r) || ((kpS ? kpS.md + '(' + kpS.dow + ') ' + kpS.hm : hmOfIso(r.generatedAt)) + ' KST 발행')) + ' 리포트예요 (오늘 ' + esc(todayY.slice(5).replace('-', '.')) + ' 기준 아님)</div>';
    }
    html += corrHtml(r);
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
        var t = esc(String(h.title || '').replace(/(?:\.{2,}|…)+\s*$/, '').trim());
        var d = h.desc ? '<i>' + esc(h.desc) + '</i>' : '';
        return h.link ? '<a href="' + esc(h.link) + '" target="_blank" rel="noopener noreferrer"><em>' + esc(h.src || '') + '</em><span>' + t + d + '</span></a>'
          : '<a><em>' + esc(h.src || '') + '</em><span>' + t + d + '</span></a>';
      }).join('') + '</div>';
    }
    html += '<p class="w483-note">' + (r.source === 'ai' ? '🤖 Workers AI 편집 · ' : '⚙️ 수집 수치 자동 정리 · ')
      + esc((pubFull(r) ? pubFull(r) + ' · ' : '') + (r.date ? r.date.replace(/-/g, '.') + ' 기준' : '')) + ' · 본문 수치는 발행 시각 기준 스냅샷 · 테마·공매도·공포탐욕 카드는 조회 시점 기준이며 투자 판단의 책임은 본인에게 있습니다.</p>';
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
    /* v4.12.3 · 리포트 본문과 표 숫자 100% 일치 — 발행 시점 단일 스냅샷(rep.metrics)을 그대로 두고
       실시간 스냅샷(/report/live)으로 표·캡처 카드를 덮지 않는다(본문은 발행 시점 값이라 서로 달라 보이던 문제) */
    return;
  }
  function applyLiveLegacy() {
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
    ['#reportSumCopy', '#reportCopy', '#reportCard', '#reportLink', '#reportImgSave'].forEach(function (s) {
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
        /* v4.12.22 · 기준 배지(예: 전일 정규장 종가 12/19 06:00 KST) */
        var btxt = (m.blong || m.basis) ? ' (' + (m.blong || m.basis) + (m.tLabel ? ' ' + m.tLabel : '') + ')' : '';
        var sub = m.sub && m.sub !== '美 전일' && m.sub !== '국내' && m.sub !== '실시간' && m.sub !== '美' ? ' [' + m.sub + ']' : '';
        lines.push('• ' + m.label + btxt + sub + ' ' + m.value + (tail ? ' ' + tail : ''));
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
          b.rows.forEach(function (e) { lines.push('• ' + (e.date ? e.date + ' ' : '') + e.time + ' ' + (e.country || '') + ' ' + e.event + (e.meta ? ' (' + e.meta + ')' : '')); });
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
    var foot = '\n👉 시세·차트·수급: ' + DEEPLINK;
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
  /* v4.12.52 · 서버가 정제한 공유문구(shareText)를 최우선 사용 — 없을 때만 클라이언트 재조합 */
  function shareTextOf() {
    var j = state.cur;
    if (!j) return '';
    var srv = j.shareText || (j.report && j.report.shareText) || '';
    if (srv && srv.length > 200) return srv;
    if (!j.report) return srv;
    try { var t = buildShareText(j.report); if (t) return t; } catch (_) {}
    return srv;
  }
  function onCopy() {
    var text = shareTextOf();
    if (!text) { toast('복사할 리포트가 없어요'); return; }
    copyToClipboard(text).then(function (ok) {
      if (ok) toast('📋 단톡방에 붙여넣을 텍스트를 복사했어요!', 2400);
      else toast('복사가 안 됐어요 · 길게 눌러 직접 복사해 주세요', 2600);
    });
  }

  /* ── v4.12.70 · 📋 요약 복사 — 카톡에 붙여넣기 좋은 5줄 요약(📈·🔥·✔·🔺·🔻) + 단일 링크 ── */
  function rptClip(s, n) {
    var t = String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
    if (t.length <= n) return t;
    var cut = t.slice(0, n);
    var i = Math.max(cut.lastIndexOf('. '), cut.lastIndexOf('다. '), cut.lastIndexOf(', '), cut.lastIndexOf(' '));
    if (i > n * 0.55) cut = cut.slice(0, i + 1);
    return cut.replace(/[\s,·]+$/, '') + '…';
  }
  function rptNextKrOpenTxt() {
    try {
      var hol = (typeof KR_HOLIDAYS !== 'undefined' && KR_HOLIDAYS) ? KR_HOLIDAYS : null;
      var DOW = ['일', '월', '화', '수', '목', '금', '토'];
      for (var i = 0; i < 14; i++) {
        var d = new Date(Date.now() + i * 86400000 + 9 * 3600e3);
        var w = d.getUTCDay(); if (w === 0 || w === 6) continue;
        var ymd = d.getUTCFullYear() + '-' + ('0' + (d.getUTCMonth() + 1)).slice(-2) + '-' + ('0' + d.getUTCDate()).slice(-2);
        if (i === 0) continue;   /* 오늘 이후 첫 정규 개장 */
        if (hol && hol.has && hol.has(ymd)) continue;
        return ('0' + (d.getUTCMonth() + 1)).slice(-2) + '/' + ('0' + d.getUTCDate()).slice(-2) + '(' + DOW[w] + ') 09:00';
      }
    } catch (_) {}
    return '';
  }
  function buildSummaryCopy(rep, link) {
    if (!rep) return '';
    var meta = typeMeta(rep.type);
    var isUs = String(rep.market || meta.market || '') === 'us';
    var ms = metricMap(rep), f = rep.facts || {}, x = dx();
    var mv = function (k) { var m = ms[k]; if (!m) return null; return { k: k, label: cfdKo(m.label || ''), value: m.value || '', pct: num2(m.pct), pctText: m.pctText || '' }; };
    var idxKeys = isUs ? ['dji', 'spx', 'ixic', 'ndx', 'sox'] : ['kospi', 'kosdaq', 'kospi200f'];
    var idxs = idxKeys.map(mv).filter(function (x2) { return x2 && isFinite(x2.pct); }).sort(function (a, b) { return b.pct - a.pct; });
    var L = [];
    /* 📈 헤드라인 — 강한 지수 ↔ 약한 지수 대비가 한눈에 */
    var head = cfdKo(rep.title || (rep.dateLabel || '') + ' 시황 리포트');
    var strong = idxs.slice(0, 2).map(function (m) { return m.label + (isUs ? ' ' : ' ') + (m.pctText || ((m.pct > 0 ? '+' : '') + m.pct.toFixed(2) + '%')); });
    var weak = idxs.length ? idxs[idxs.length - 1] : null;
    var contrast = strong.join(' · ');
    if (weak && weak.pct < 0 && idxs.length > 2) contrast += ' ↔ ' + weak.label + ' ' + (weak.pctText || (weak.pct.toFixed(2) + '%'));
    L.push('📈 ' + head + (contrast ? ' — ' + contrast : ''));
    /* 🔥 핵심 이유 — 리포트 전략 한 줄(없으면 요약 첫 문장) */
    var reason = cfdKo(rep.strategy || '');
    if (!reason) { try { var pb = parseSectionBlocks((rep.sections || [])[0] || {}, rep); var pr = pb.filter(function (b) { return b.type === 'prose'; })[0]; reason = pr ? cfdKo(pr.text) : ''; } catch (_) {} }
    if (!reason) reason = cfdKo((rep.summary || [])[0] || '');
    if (reason) L.push('🔥 ' + rptClip(reason, 104));
    /* ✔ 핵심 지표 — 미국: VIX·공탐·다음 개장 / 국내: 수급·테마·공매도 */
    var okBits = [];
    var vix = mv('vix'), fng = x && x.fng;
    if (isUs) {
      if (vix) okBits.push('VIX ' + vix.value + (vix.pctText ? ' (' + vix.pctText + ')' : ''));
      if (fng && isFinite(fng.v)) okBits.push('공탐 ' + Math.round(fng.v) + '(' + fngKo(fng.cls) + ')');
      var nxt = rptNextKrOpenTxt(); if (nxt) okBits.push('다음 개장 ' + nxt);
      if (vix && vix.pctText) { /* VIX 이미 포함 */ }
    } else {
      var fl = (f.flow && f.flow.kospi) || null;
      if (fl) {
        var fmtEok = function (v) { v = num2(v); return (v > 0 ? '+' : '') + fmt2(Math.round(v), 0) + '억'; };
        okBits.push('수급 외국인 ' + fmtEok(fl.foreign) + ' · 기관 ' + fmtEok(fl.institution));
      }
      var th = (x && x.themes || []).slice().sort(function (a, b) { return (num2(b.value) || 0) - (num2(a.value) || 0); })[0];
      if (th) okBits.push('테마 1위 ' + th.name + ' ' + pctStr(th.pct));
      var sh = (x && x.short || []).slice().sort(function (a, b) { return (num2(b.rlim) || 0) - (num2(a.rlim) || 0); })[0];
      if (sh) okBits.push('공매도 ' + sh.name + ' ' + (num2(sh.rlim) || 0).toFixed(2) + '%');
      if (vix) okBits.push('VIX ' + vix.value + (vix.pctText ? ' (' + vix.pctText + ')' : ''));
    }
    if (okBits.length) L.push('✔ ' + okBits.join(' · '));
    /* 🔺 상승 / 🔻 하락 — 종목 등락률 상위 3 */
    var stockKeys = ['samsung', 'skhynix', 'nvda', 'tsla', 'aapl', 'msft', 'amzn', 'meta', 'googl', 'amd', 'tsm', 'mu'];
    var stks = stockKeys.map(mv).filter(function (x2) { return x2 && isFinite(x2.pct); });
    var up = stks.filter(function (x2) { return x2.pct > 0; }).sort(function (a, b) { return b.pct - a.pct; }).slice(0, 3);
    var dn = stks.filter(function (x2) { return x2.pct < 0; }).sort(function (a, b) { return a.pct - b.pct; }).slice(0, 3);
    if (up.length) L.push('🔺 ' + up.map(function (x2) { return x2.label + ' ' + (x2.pctText || ((x2.pct > 0 ? '+' : '') + x2.pct.toFixed(2) + '%')); }).join(' · '));
    if (dn.length) L.push('🔻 ' + dn.map(function (x2) { return x2.label + ' ' + (x2.pctText || ((x2.pct > 0 ? '+' : '') + x2.pct.toFixed(2) + '%')); }).join(' · '));
    /* 단일 링크 — 다른 홍보·주소 없음 */
    L.push('더 자세히 보기 · ' + (link || DEEPLINK));
    return L.join('\n');
  }
  function onSumCopy() {
    var j = state.cur;
    if (!j || !j.report) { toast('복사할 리포트가 없어요'); return; }
    var rep = j.report;
    var doIt = function (link) {
      var text = buildSummaryCopy(rep, link);
      copyToClipboard(text).then(function (ok) {
        if (ok) toast('📋 요약을 복사했어요! 카톡에 붙여넣어 보세요', 2400);
        else toast('복사가 안 됐어요 · 길게 눌러 직접 복사해 주세요', 2600);
      });
    };
    if (state._sumLink) { doIt(state._sumLink); return; }
    try {
      fetch(WORKER + '/s', { method: 'POST', cache: 'no-store', mode: 'cors', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ url: DEEPLINK, title: '📰 마켓라이브 시황 리포트', img: '', src: '마켓라이브' }) })
        .then(function (r) { return r.json(); })
        .then(function (jk) { var su = (jk && jk.ok && jk.shortUrl) ? jk.shortUrl : DEEPLINK; state._sumLink = su; doIt(su); })
        .catch(function () { doIt(DEEPLINK); });
    } catch (_) { doIt(DEEPLINK); }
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
  /* v4.8.11 · 카드 이미지 — 단 1장 고화질 2단 대시보드(1440px 폭 · 세로 1,900px 이하 권장 · 절대 2,048px 이하).
     · 상단 헤더(타임 뱃지·기준 시각) + 핵심 지표 4×2 + 좌우 2단 대시보드(각 656px) + 🎯 한 줄 전략 + 푸터
     · 좌: 📌 한눈에 보기 / KR 국내 증시 & 수급 / US 간밤 미 증시 & 선물
     · 우: 💾 반도체 & 시간외 시장 / 💱 환율·금리·원자재·코인 / 📅 주요 일정 & 헤드라인 TOP 3
     · 두 칼럼 높이를 재서(Math.max) 그 아래에 전략·푸터를 붙이고, 1,900px을 넘으면 요약·시간외·일정·헤드라인 개수를 자동으로 줄인다. */
  function buildCardCanvases(rep) {
    var W = 1440, PAD = 48, CW = W - PAD * 2, GAP = 32, COL = (CW - GAP) / 2;
    var TARGET_H = 1960, HARD_H = 2048;
    var meta = typeMeta(rep.type);

    var mcv = document.createElement('canvas'); mcv.width = W; mcv.height = 10;
    var mctx = mcv.getContext('2d');

    var TX = '#eef3ff', TX2 = '#a8b6d4', TX3 = '#7d8db0', UP = '#f87171', DOWN = '#60a5fa', BLUE = '#9db6ff', GOLD = '#f6b73c';
    var FILL = 'rgba(255,255,255,0.055)', STROKE = 'rgba(255,255,255,0.11)', LINES = 'rgba(255,255,255,0.08)';
    var F = function (w, s) { return w + ' ' + s + 'px ' + CARD_FONT; };
    function dirColor(p) { var d = dirOf(p); return d === 'up' ? UP : d === 'down' ? DOWN : TX2; }
    function wrap(text, font, maxW, maxLines) { mctx.font = font; return wrapLines(mctx, String(text || ''), maxW, maxLines); }
    function fit(text, font, maxW) { mctx.font = font; return fitText(mctx, String(text == null ? '' : text), maxW); }
    function tw(text, font) { mctx.font = font; return mctx.measureText(String(text == null ? '' : text)).width; }
    /* v4.12.54 · '한눈에 보기' 말줄임(…) 0건 — 글씨를 한 단계씩 줄이고, 그래도 최대 줄을 넘으면 꼬리 칩부터 덜어낸다 */
    function fitSumChips(label, chips, maxW, maxLines) {
      var sizes = [23, 22, 21, 20, 19];
      var arr = (chips || []).slice();
      while (arr.length) {
        var text = label + arr.join(' · ');
        for (var i = 0; i < sizes.length; i++) {
          mctx.font = F(600, sizes[i]);
          var ls = wrapLines(mctx, text, maxW, 0);
          if (ls.length && ls.length <= maxLines && ls[ls.length - 1].indexOf('…') < 0) return { lines: ls, size: sizes[i] };
        }
        if (arr.length <= 1) break;
        arr.pop();
      }
      mctx.font = F(600, 19);
      return { lines: wrapLines(mctx, label + arr.join(' · '), maxW, 0), size: 19 };
    }

    function opsOn(ops) {
      return {
        ops: ops,
        rect: function (x, y, w, h, r, fill, stroke) { ops.push({ k: 'rect', x: x, y: y, w: w, h: h, r: r, fill: fill || null, stroke: stroke || null }); },
        hline: function (x, y, w, c) { ops.push({ k: 'line', x: x, y: y, w: w, c: c || LINES }); },
        text: function (x, y, t, font, color, align) { ops.push({ k: 't', x: x, y: y, t: String(t == null ? '' : t), f: font, c: color, a: align || 'left' }); },
        rich: function (x, y, t, font, color) { ops.push({ k: 'r', x: x, y: y, t: String(t == null ? '' : t), f: font, c: color }); },
        /* v4.11.7 · 최종 로고 마크(라이브 링) */
        mark: function (x, y, r) { ops.push({ k: 'mark', x: x, y: y, r: r }); },
      };
    }
    function bkColorOf(kind) { return kind === 'live' ? '#34d399' : kind === 'ext' ? '#38bdf8' : kind === 'close' ? '#fbbf24' : TX3; }
    function bkFillOf(kind) { return kind === 'live' ? 'rgba(16,185,129,0.18)' : kind === 'ext' ? 'rgba(14,165,233,0.18)' : kind === 'close' ? 'rgba(245,158,11,0.16)' : 'rgba(148,163,184,0.14)'; }
    /* v4.12.22b · 행 이름 + 구분·기준 배지 — 이름·배지·숫자 겹침 0 (숫자 폭까지 재서 예산 계산) */
    function rowWithBadge(p, colX, y, r, colW, nameSize, valSize) {
      var nf = F(750, nameSize), bf = F(700, 15);
      var x = colX + 18;
      var vw = r.val ? tw(r.val, F(850, valSize || nameSize)) : 0;
      var budget = Math.max(60, (colW - 136 - 12 - vw) - 18);   // 숫자(오른쪽 COL-136 정렬) 왼쪽 여백까지
      var bk = r.bk || '';
      var bkw = bk ? tw(bk, bf) + 16 : 0;
      if (bkw + 24 > budget) bk = '';                              // 자리가 없으면 배지만 생략(겹침 금지)
      var nm = fit(r.name, nf, Math.max(50, budget - (bk ? bkw + 10 : 0)));
      p.text(x, y, nm, nf, TX);
      if (bk) {
        var nx = x + tw(nm, nf) + 10;
        p.rect(nx, y - 17, bkw, 22, 6, bkFillOf(r.bkKind), null);
        p.text(nx + bkw / 2, y - 1, bk, bf, bkColorOf(r.bkKind), 'center');
      }
    }

    /* ── 리포트 데이터 뽑기 (AI 편집 리포트·자동 정리 리포트 모두에서 동작하도록 지표+섹션 블록을 함께 사용) ── */
    var mMap = {};
    (rep.metrics || []).forEach(function (m) { if (m && m.key && !mMap[m.key]) mMap[m.key] = m; });
    function M(k) { return mMap[k] || null; }
    /* v4.12.23 · 카드 지표 박스 제목 — '나스닥100 (US TECH 100 · CFD)' 처럼 길어 말줄임(CF…)으로 잘리던 제목을 줄인다.
       바로 아래 'CFD 실시간' 기준 배지가 이미 구분을 해 준다 */
    function cardLabelOf(m) {
      var s = String((m && m.label) || '');
      /* v4.12.32 · 새 라벨 '나스닥100 선물추종 (US TECH 100·CFD)' → '나스닥100 선물추종' (박스 폭에 맞게 괄호 티커는 생략 — 바로 아래 배지 '선물추종 (CFD)'가 구분) · 옛 라벨도 동일 */
      if (/선물추종/.test(s)) return s.replace(/\s*\([^()]*\)\s*$/, '').trim();
      return s.replace(/\s*·\s*CFD\s*\)/g, ')').replace(/\s*·\s*CFD\s*$/g, '').trim();
    }
    function mRow(k, nm, ns) {
      var m = M(k); if (!m) return null;
      /* v4.12.22b · 행마다 구분·기준 배지 — 예: '현물 마감 12.21' · 'CFD 실시간 06:37' · '전일 마감 12.21' · ns = 행 이름 글씨 크기 */
      return { name: nm || m.label || k, val: m.value || '', pct: m.pctText || m.chgText || '', ns: ns || 0,
        bk: m.basis ? (m.basis + (m.tLabel ? ' ' + String(m.tLabel).replace(/\s*KST$/, '') : '')) : '', bkKind: m.bkind || 'ref' };
    }

    var blocks = [];
    (rep.sections || []).forEach(function (s) {
      try { safeParseBlocks(s, rep).forEach(function (b) { blocks.push(b); }); } catch (_) {}
    });
    var allText = (rep.summary || []).join('\n') + '\n' + (rep.sections || []).map(function (s) { return (s.paras || []).join('\n'); }).join('\n');

    var flowRows = [], flowSeen = {};
    blocks.forEach(function (b) {
      if (b.type !== 'flow') return;
      (b.rows || []).forEach(function (r) {
        var mk = String(r.market || '').trim();
        if (!mk || mk === '수급') mk = '코스피';
        if (flowSeen[mk]) return;
        flowSeen[mk] = 1;
        flowRows.push({ market: mk, foreign: r.foreign, inst: r.inst, per: r.per });
      });
    });
    flowRows = flowRows.slice(0, 3);

    var extRows = [], extLabel = '';
    blocks.forEach(function (b) {
      if (b.type === 'ext' && b.rows && b.rows.length) {
        if (!extLabel && b.extLabel) extLabel = b.extLabel;
        extRows = extRows.concat(b.rows);
      }
    });
    if (!extRows.length) {
      [['nvda', 'nvda_ext', '엔비디아'], ['mu', 'mu_ext', '마이크론'], ['tsla', 'tsla_ext', '테슬라']].forEach(function (t) {
        var a = M(t[0]), e = M(t[1]);
        if (a && e) {
          extRows.push({ name: t[2], regV: a.value, regP: a.pctText || a.chgText || '', extV: e.value, extP: e.pctText || e.chgText || '' });
          /* v4.12.32 · 시간외 라벨은 지표의 기준 배지(애프터마켓/프리마켓)를 따른다
             — 예전엔 무조건 '프리마켓'으로 박혀 06:10 KST 미장 마감 리포트가 '프리마켓 06:10 KST'로 오표시됐다 */
          if (!extLabel && e.blong) extLabel = e.blong;
          if (!extLabel && e.basis) extLabel = e.basis;
        }
      });
      if (extRows.length && !extLabel) extLabel = (rep.type === 'usclose' || rep.type === 'us2' || rep.type === 'us1') ? '애프터마켓' : '프리마켓';
    }

    var domRows = [mRow('kospi'), mRow('kosdaq'), mRow('kospi200f')].filter(Boolean);
    if (!domRows.length) {
      blocks.forEach(function (b) {
        if (b.type !== 'quotes') return;
        (b.rows || []).forEach(function (r) {
          if (/^(코스피|코스닥|코스피200)/.test(r.name) && !/야간/.test(r.name) && domRows.length < 3) domRows.push({ name: r.name, val: r.val, pct: r.pct });
        });
      });
    }
    var usIdx = [mRow('dji'), mRow('spx'), mRow('ixic'), mRow('sox')].filter(Boolean);
    /* v4.12.10 · 미국 지수 CFD — '선물' 표기 제거, 카드 폭에 맞는 짧은 이름 */
    /* v4.12.32 · 배지가 '선물추종 (CFD)'로 길어져 카드 행 이름은 짧게 — 제목 '미국 지수 선물추종'와 배지가 구분해 준다(말줄임 … 방지) */
    var usFut = [mRow('nqf', '나스닥100', 20), mRow('esf', 'S&P500', 20)].filter(Boolean);
    var fxRows = [mRow('usdkrw', '원/달러'), mRow('us10y', '미 10년물'), mRow('dxy', '달러인덱스'), mRow('wti', 'WTI'), mRow('btc', '비트코인')].filter(Boolean);
    var kp = '';
    var btcM = M('btc');
    if (btcM && btcM.sub) { var km = String(btcM.sub).match(/([+-]?\d+(?:\.\d+)?%)/); if (km) kp = km[1]; }
    if (!kp) { var kt = allText.match(/김치\s*프리미엄[은는]?\s*([+-]?\d+(?:\.\d+)?%)/); if (kt) kp = kt[1]; }
    if (kp) fxRows.push({ name: '김치프리미엄', val: kp, pct: '' });

    var semiRows = [mRow('samsung'), mRow('skhynix')].filter(Boolean);
    if (!semiRows.length) {
      blocks.forEach(function (b) {
        if (b.type === 'quotes' && /국내\s*반도체/.test(b.caption || '')) (b.rows || []).forEach(function (r) { if (semiRows.length < 2) semiRows.push({ name: r.name, val: r.val, pct: r.pct }); });
      });
    }
    var dramRows = [];
    /* v4.12.54 · DRAM 현물 — facts.dram(평균가·변동·날짜)에서 '전일 대비 +/-%' 를 계산해 카드에 반영 */
    if (rep.facts && Array.isArray(rep.facts.dram) && rep.facts.dram.length) {
      dramRows = rep.facts.dram.slice(0, 2).map(function (d) {
        var a = num(d.avg), c = num(d.chg), prev = a - c;
        var pct = (prev > 0 && isFinite(c)) ? (c / prev * 100) : NaN;
        var shortNm = String(d.name || '').split(' (')[0].replace(/\s+\d+G.*$/, '');
        var md = String(d.date || '').slice(5).replace('-', '.');
        return { name: shortNm + (md ? ' (' + md + ')' : ''), val: '$' + a.toFixed(3), pct: isFinite(pct) ? ((pct > 0 ? '+' : '') + pct.toFixed(2) + '%') : '' };
      });
    }
    if (!dramRows.length) {
      blocks.forEach(function (b) { if (b.type === 'quotes' && /DRAM/i.test(b.caption || '')) dramRows = dramRows.concat(b.rows || []); });
      dramRows = dramRows.slice(0, 2);
    }

    function eventsFor(max) {
      var out = [];
      function mkEv(e, day) {
        /* v4.12.22b · 상대 날짜(오늘/내일) → 실제 날짜 12.22 06:00 */
        var md = String((e && e.date) || '').slice(5).replace('-', '.');
        return { md: md, time: e.time, country: KR_COUNTRY[e.country] || e.country || '', event: e.event || '', day: day };
      }
      var todayAll = (rep.events || []).filter(function (e) { return e && e.time && e.event; });
      var next = (rep.nextEvents || []).filter(function (e) { return e && e.time && e.event; });
      /* v4.12.65 · 발행 시점에 이미 지난 오늘 일정(예: 12.24 00:00 — 22:30 발행이면 22시간 전)은 빼고 뒤 일정으로 채운다 — 지난 아침 일정이 박스를 부풀리지 않게 */
      function pastEv(e) {
        var m = String((e && e.date) || '').match(/^(\d{4})-(\d{2})-(\d{2})$/), t = String((e && e.time) || '').match(/^(\d{1,2}):(\d{2})/);
        if (!m || !t) return false;
        return (Date.UTC(+m[1], +m[2] - 1, +m[3], +t[1], +t[2]) - 9 * 3600e3) < Date.now() - 20 * 60e3;
      }
      var todayFut = todayAll.filter(function (e) { return !pastEv(e); });
      /* v4.12.65 · 장전 리포트는 앞으로 있을 일정만 — 오늘 일정이 이미 다 지났고 다음 일정도 없으면 일정 칸을 통으로 생략한다(지난 아침 일정으로 박스가 부풀지 않게) */
      var preType = rep.type === 'pre' || rep.type === 'uspre';
      var today = todayFut.length ? todayFut : ((next.length || preType) ? [] : todayAll);
      if (today.length || next.length) {
        today.slice(0, Math.min(2, max)).forEach(function (e) { out.push(mkEv(e, '오늘')); });
        next.forEach(function (e) { if (out.length < max) out.push(mkEv(e, '내일')); });
        today.forEach(function (e, i) { if (i >= 2 && out.length < max) out.push(mkEv(e, '오늘')); });
        return out.slice(0, max);
      }
      if (preType) return out.slice(0, max);   /* v4.12.65 · 장전 리포트는 본문에서 지난 일정을 다시 긁어오지 않는다 */
      blocks.forEach(function (b) {
        if (b.type !== 'events') return;
        (b.rows || []).forEach(function (e) { if (out.length < max) out.push({ md: String(e.date || '').slice(5).replace('-', '.'), time: e.time, country: e.country || '', event: e.event || '', day: /내일/.test(b.caption || '') ? '내일' : '오늘' }); });
      });
      return out.slice(0, max);
    }
    function cleanHl(t) { return String(t || '').replace(/(?:\.{2,}|…)+\s*$/, '').trim(); }
    function headsFor(max) {
      /* v4.12.54 · 주요 헤드라인 3줄 꽉 채움 — 섹션에 적힌 헤드라인이 모자라면 수집 헤드라인으로 빈칸을 메운다(중복 제거) */
      var out = [], seenT = {};
      var add = function (src, title) { var t = cleanHl(title); if (out.length < max && t && !seenT[t]) { seenT[t] = 1; out.push({ src: src || '', title: t }); } };
      blocks.forEach(function (b) { if (b.type === 'heads') (b.rows || []).forEach(function (r) { add(r.src, r.title); }); });
      (rep.headlines || []).forEach(function (h) { add(h.src, h.title); });
      return out.slice(0, max);
    }

    function plan(cfg) {
      var ops = [];
      var p = opsOn(ops);
      var cy = 38;

      /* ── 상단 헤더 ── v4.11.7 · 최종 로고 마크(라이브 링) + 타이틀 */
      p.mark(PAD + 17, cy + 17, 15);
      p.text(PAD + 40, cy + 26, '마켓라이브 시황 리포트', F(850, 27), BLUE);
      var badgeTxt = isKrHolidayRep(rep) ? '🎄 휴장 시황' : (meta.icon + ' ' + meta.label);
      var bw = tw(badgeTxt, F(850, 22)) + 38;
      var bx = W - PAD - bw;
      p.rect(bx, cy - 6, bw, 42, 12, meta.color || '#6d5efc', null);
      p.text(bx + bw / 2, cy + 22, badgeTxt, F(850, 22), '#ffffff', 'center');
      /* v4.12.22 · 발행 일시(실제 생성 시각) — '발행 YYYY.MM.DD HH:MM KST' */
      var timeTxt = pubFull(rep) || ('발행 ' + (hmOfIso(rep.generatedAt) || String(rep.generatedAtKST || '').replace(/^\d{4}-\d{2}-\d{2}\s+/, '').replace(/\s*KST$/, '')) + ' KST');
      p.text(bx - 18, cy + 22, timeTxt, F(700, 21), TX2, 'right');
      cy += 56;
      var titleLs = wrap(rep.title || '마켓라이브 시황 리포트', F(850, 50), CW, 2);
      titleLs.forEach(function (ln) { p.text(PAD, cy + 46, ln, F(850, 50), TX); cy += 60; });
      cy += 2;
      /* v4.12.22b · 발행 일시와 대상 거래일 분리 — '발행 2026.12.22 06:40 KST · 대상: 12.21(월) 미 정규장 마감 기준' */
      var subTxt = (pubFull(rep) || '') + (targetLine(rep) ? ' · 대상: ' + targetLine(rep) : '') + ' · ' + (rep.source === 'ai' ? 'AI 편집' : '수집 수치 자동 정리');
      p.text(PAD, cy + 24, fit(subTxt, F(700, 23), CW), F(700, 23), TX2);
      cy += 46;

      /* ── 핵심 지표 바 4×2 ── */
      cy += 8;
      var mm = pickCardMetrics(rep.metrics, rep.type);
      if (mm.length) {
        var cols = 4, mg = 14, mcw = (CW - mg * (cols - 1)) / cols, mch = 114;
        mm.forEach(function (m, i) {
          var cx = PAD + (i % cols) * (mcw + mg), yy = cy + Math.floor(i / cols) * (mch + 12);
          p.rect(cx, yy, mcw, mch, 16, FILL, STROKE);
          p.text(cx + 18, yy + 30, fit(cardLabelOf(m), F(750, 20), mcw - 36), F(750, 20), TX3);
          p.text(cx + 18, yy + 64, fit(m.value, F(850, 29), mcw - 118), F(850, 29), TX);
          var tail = m.pctText || (m.chgText ? '(' + m.chgText + ')' : '');
          if (tail) p.text(cx + mcw - 18, yy + 64, fit(tail, F(800, 23), 110), F(800, 23), dirColor(tail), 'right');
          /* v4.12.22 · 기준 배지 + 기준 시각 — 전일 종가·마감(앰버) vs 실시간(민트)·프리/애프터(시안) 색 구분 */
          if (m.basis) {
            var bkKind = m.bkind === 'live' ? 'live' : m.bkind === 'ext' ? 'ext' : m.bkind === 'close' ? 'close' : 'ref';
            var bkCol = bkKind === 'live' ? '#34d399' : (bkKind === 'ext' ? '#38bdf8' : (bkKind === 'close' ? '#fbbf24' : TX3));
            var bkBg = bkKind === 'live' ? 'rgba(16,185,129,0.18)' : (bkKind === 'ext' ? 'rgba(14,165,233,0.18)' : (bkKind === 'close' ? 'rgba(245,158,11,0.16)' : 'rgba(148,163,184,0.14)'));
            var bkFont = F(800, 15);
            var bw = tw(m.basis, bkFont) + 16;
            p.rect(cx + 18, yy + 77, bw, 25, 7, bkBg, null);
            p.text(cx + 18 + bw / 2, yy + 95, m.basis, bkFont, bkCol, 'center');
            if (m.tLabel) p.text(cx + 18 + bw + 9, yy + 95, fit(m.tLabel, F(650, 15), mcw - 36 - bw - 9), F(650, 15), TX2);
          }
        });
        cy += Math.ceil(mm.length / cols) * (mch + 12) + 10;
      }

      var bodyY = cy;
      var lx = PAD, rx = PAD + COL + GAP;
      var ly = bodyY, ry = bodyY;

      /* ══════ 왼쪽 칼럼 ══════ */

      /* 1) 📌 한눈에 보기 */
      var sums = (rep.summary || []).slice(0, cfg.sumMax);
      if (sums.length) {
        p.text(lx, ly + 28, '📌 한눈에 보기', F(850, 28), BLUE); ly += 46;
        sums.forEach(function (s) {
          var it = parseSummaryItem(s);
          var fw = fitSumChips((it.label ? it.label + ': ' : ''), it.chips.map(chipText), COL - 28, cfg.sumLines);
          var lh2 = Math.round(fw.size * 1.35);
          p.rect(lx + 3, ly + Math.round(fw.size * 0.48), 9, 9, 4.5, '#6b8cff', null);
          fw.lines.forEach(function (ln) { p.rich(lx + 24, ly + Math.round(fw.size * 1.12) + 1, ln, F(600, fw.size), TX); ly += lh2; });
          ly += 6;
        });
        ly += 10;
      }

      /* 2) KR 국내 증시 & 수급 */
      if (domRows.length || flowRows.length) {
        p.text(lx, ly + 28, '📈 국내 증시 & 수급', F(850, 28), BLUE); ly += 44;
        if (domRows.length) {
          var dh = domRows.length * 36 + 10;
          p.rect(lx, ly, COL, dh, 16, FILL, STROKE);
          domRows.forEach(function (r, i) {
            var qy = ly + 5 + i * 36;
            if (i > 0) p.hline(lx + 14, qy, COL - 28, LINES);
            rowWithBadge(p, lx, qy + 26, r, COL, 23, 23);
            p.text(lx + COL - 136, qy + 26, r.val, F(850, 23), TX, 'right');
            if (r.pct) p.text(lx + COL - 18, qy + 26, r.pct, F(800, 22), dirColor(r.pct), 'right');
          });
          ly += dh + 12;
        }
        if (flowRows.length) {
          p.text(lx, ly + 20, '투자자별 수급', F(750, 21), TX3);
          p.text(lx + COL, ly + 20, '단위 억원', F(700, 19), TX3, 'right');
          ly += 30;
          var fh = 32 + flowRows.length * 54 + 8;
          p.rect(lx, ly, COL, fh, 16, FILL, STROKE);
          var f1 = lx + 18, f2 = lx + COL * 0.46, f3 = lx + COL * 0.72, f4 = lx + COL - 18;
          p.text(f1, ly + 24, '시장', F(750, 20), TX3);
          p.text(f2, ly + 24, '외국인', F(750, 20), TX3, 'right');
          p.text(f3, ly + 24, '기관', F(750, 20), TX3, 'right');
          p.text(f4, ly + 24, '개인', F(750, 20), TX3, 'right');
          flowRows.forEach(function (r, i) {
            var fy = ly + 32 + i * 54;
            if (i > 0) p.hline(lx + 14, fy, COL - 28, LINES);
            p.text(f1, fy + 34, r.market, F(800, 23), TX);
            [{ x: f2, d: r.foreign }, { x: f3, d: r.inst }, { x: f4, d: r.per }].forEach(function (o) {
              var col = o.d.dir === '순매수' ? UP : o.d.dir === '순매도' ? DOWN : TX2;
              p.text(o.x, fy + 24, o.d.v + '억원', F(850, 21), col, 'right');
              p.text(o.x, fy + 46, o.d.dir, F(750, 18), col, 'right');
            });
          });
          ly += fh + 14;
        } else {
          ly += 4;
        }
      }

      /* 3) US 간밤 미 증시 & 선물 */
      var usRows = usIdx.concat(usFut);
      if (usRows.length) {
        p.text(lx, ly + 28, meta.market === 'us' ? '🌙 미 증시 마감 & 미국 지수 선물추종' : '🌙 간밤 미 증시 & 미국 지수 선물추종', F(850, 28), BLUE); ly += 44;
        var uh = usRows.length * 34 + 10;
        p.rect(lx, ly, COL, uh, 16, FILL, STROKE);
        usRows.forEach(function (r, i) {
          var qy = ly + 5 + i * 34;
          if (i > 0) p.hline(lx + 14, qy, COL - 28, LINES);
          rowWithBadge(p, lx, qy + 24, r, COL, r.ns || 22, 22);
          p.text(lx + COL - 136, qy + 24, r.val, F(850, 22), TX, 'right');
          if (r.pct) p.text(lx + COL - 18, qy + 24, r.pct, F(800, 22), dirColor(r.pct), 'right');
        });
        ly += uh + 10;
      }

      /* ══════ 오른쪽 칼럼 ══════ */

      /* 1) 💾 반도체 & 시간외 시장 */
      if (extRows.length || semiRows.length) {
        p.text(rx, ry + 28, '💾 반도체 & 시간외 시장', F(850, 28), BLUE); ry += 44;
        if (extRows.length) {
          var lbl = extLabel === '애프터마켓' ? '애프터마켓' : (extLabel || '시간외');
          p.text(rx, ry + 20, '시간외 시장', F(750, 21), TX3);
          p.text(rx + COL, ry + 20, '정규장 → ' + lbl, F(700, 19), TX3, 'right');
          ry += 30;
          var er = extRows.slice(0, cfg.extMax);
          var eh = 32 + er.length * 50 + 8;
          p.rect(rx, ry, COL, eh, 16, FILL, STROKE);
          var e2 = rx + COL * 0.62, e3 = rx + COL - 18;
          var extRegD = (M('nvda') && M('nvda').tLabel) || (M('mu') && M('mu').tLabel) || '';
          var extTm = (M('nvda_ext') && M('nvda_ext').tLabel) || (M('mu_ext') && M('mu_ext').tLabel) || '';
          p.text(rx + 18, ry + 24, '종목', F(750, 20), TX3);
          p.text(e2, ry + 24, '정규장' + (extRegD ? ' ' + extRegD : ''), F(750, 20), TX3, 'right');
          p.text(e3, ry + 24, lbl + (extTm ? ' ' + extTm : ''), F(750, 20), TX3, 'right');
          er.forEach(function (r, i) {
            var ey = ry + 32 + i * 50;
            if (i > 0) p.hline(rx + 14, ey, COL - 28, LINES);
            p.text(rx + 18, ey + 32, fit(r.name, F(800, 23), COL * 0.32), F(800, 23), TX);
            p.text(e2, ey + 22, r.regV, F(850, 22), TX, 'right');
            p.text(e2, ey + 43, r.regP, F(800, 18), dirColor(r.regP), 'right');
            p.text(e3, ey + 22, r.extV, F(850, 22), TX, 'right');
            p.text(e3, ey + 43, r.extP, F(800, 18), dirColor(r.extP), 'right');
          });
          ry += eh + 12;
        }
        if (semiRows.length) {
          p.text(rx, ry + 20, '국내 반도체 대형주', F(750, 21), TX3); ry += 28;
          var sh = semiRows.length * 34 + 10;
          p.rect(rx, ry, COL, sh, 16, FILL, STROKE);
          semiRows.forEach(function (r, i) {
            var sy = ry + 5 + i * 34;
            if (i > 0) p.hline(rx + 14, sy, COL - 28, LINES);
            rowWithBadge(p, rx, sy + 24, r, COL, 22, 22);
            p.text(rx + COL - 136, sy + 24, r.val, F(850, 22), TX, 'right');
            if (r.pct) p.text(rx + COL - 18, sy + 24, r.pct, F(800, 22), dirColor(r.pct), 'right');
          });
          ry += sh + 12;
        }
        if (cfg.dram && dramRows.length) {
          p.text(rx, ry + 20, 'DRAMeXchange 현물가', F(750, 21), TX3); ry += 28;
          var drh = dramRows.length * 32 + 10;
          p.rect(rx, ry, COL, drh, 16, FILL, STROKE);
          dramRows.forEach(function (r, i) {
            var dy = ry + 5 + i * 32;
            if (i > 0) p.hline(rx + 14, dy, COL - 28, LINES);
            p.text(rx + 18, dy + 23, fit(r.name, F(750, 20), COL - 190), F(750, 20), TX);
            p.text(rx + COL - 96, dy + 23, r.val, F(800, 20), TX, 'right');
            p.text(rx + COL - 18, dy + 23, r.pct || '', F(800, 19), dirColor(r.pct || ''), 'right');
          });
          ry += drh + 12;
        }
      }

      /* 2) 💱 환율 · 금리 · 원자재 · 코인 */
      if (fxRows.length) {
        p.text(rx, ry + 28, '💱 환율 · 금리 · 원자재 · 코인', F(850, 28), BLUE); ry += 44;
        var xh = fxRows.length * 34 + 10;
        p.rect(rx, ry, COL, xh, 16, FILL, STROKE);
        fxRows.forEach(function (r, i) {
          var xy = ry + 5 + i * 34;
          if (i > 0) p.hline(rx + 14, xy, COL - 28, LINES);
          rowWithBadge(p, rx, xy + 24, r, COL, 22, 22);
          p.text(rx + COL - 136, xy + 24, r.val, F(850, 22), TX, 'right');
          if (r.pct) p.text(rx + COL - 18, xy + 24, r.pct, F(800, 22), dirColor(r.pct), 'right');
        });
        ry += xh + 14;
      }

      /* 3) 📅 주요 일정 & 헤드라인 TOP 3 — v4.12.65 · 좌·우 칼럼 끝 높이를 재서 가장 균형 잡히는 칸에 그린다
         (한 덩어리로 오른쪽/왼쪽, 또는 '일정'과 '헤드라인'을 좌우로 나눠 배치 — 한쪽 아래만 크게 비는 공백 방지) */
      var evs = eventsFor(cfg.evMax);
      var hds = headsFor(cfg.headMax);
      if (evs.length || hds.length) {
        var evh0 = evs.length ? evs.length * 44 + 8 : 0, hh0 = hds.length ? hds.length * 44 + 8 : 0;
        var combH = 44 + (evs.length ? 28 + evh0 + 12 : 0) + (hds.length ? 28 + hh0 + 12 : 0);
        var evAloneH = evs.length ? 44 + evh0 + 12 : 0, hdAloneH = hds.length ? 44 + hh0 + 12 : 0;
        var cand = [
          { id: 'R', aL: 0, aR: combH },
          { id: 'splitRL', aL: evAloneH, aR: hdAloneH },
          { id: 'splitLR', aL: hdAloneH, aR: evAloneH },
          { id: 'L', aL: combH, aR: 0 },
        ];
        var best = null;
        cand.forEach(function (o, oi) {
          if (!o.aL && !o.aR) return;
          var diff = Math.abs((ly + o.aL) - (ry + o.aR));
          var sc = diff + oi * 0.5;   /* 차이가 거의 같으면 기존 배치(오른쪽 한 덩어리) 우선 */
          if (!best || sc < best.sc) best = { id: o.id, sc: sc, diff: diff };
        });
        var evBox = function (x, y) {
          var h = evs.length * 44 + 8;
          p.rect(x, y, COL, h, 16, FILL, STROKE);
          evs.forEach(function (e, i) {
            var vy = y + 4 + i * 44;
            if (i > 0) p.hline(x + 14, vy, COL - 28, LINES);
            var chip = ((e.md || e.day || '') + ' ' + e.time).trim();
            p.rect(x + 14, vy + 8, 104, 28, 9, e.day === '내일' ? 'rgba(168,85,247,0.30)' : 'rgba(79,124,255,0.28)', null);
            p.text(x + 14 + 52, vy + 28, chip, F(800, 16), BLUE, 'center');
            p.text(x + 120, vy + 29, fit(e.country || '', F(750, 19), 84), F(750, 19), TX2);
            p.text(x + 210, vy + 29, fit(e.event, F(700, 22), COL - 226), F(700, 22), TX);
          });
          return y + h + 12;
        };
        var hdBox = function (x, y) {
          var h = hds.length * 44 + 8;
          p.rect(x, y, COL, h, 16, FILL, STROKE);
          hds.forEach(function (h2, i) {
            var hy = y + 4 + i * 44;
            if (i > 0) p.hline(x + 14, hy, COL - 28, LINES);
            p.text(x + 18, hy + 29, fit(h2.src || '', F(750, 18), 100), F(750, 18), BLUE);
            p.text(x + 126, hy + 29, fit(h2.title || '', F(700, 21), COL - 142), F(700, 21), TX);
          });
          return y + h + 12;
        };
        var evSec = function (x, y, head) {   /* head=true → 단독 섹션 제목, false → '주요 일정' 소제목 */
          if (head) { p.text(x, y + 28, '📅 주요 일정', F(850, 28), BLUE); y += 44; }
          else { p.text(x, y + 20, '주요 일정', F(750, 21), TX3); y += 28; }
          return evBox(x, y);
        };
        var hdSec = function (x, y, head) {
          if (head) { p.text(x, y + 28, '📰 주요 헤드라인 TOP ' + hds.length, F(850, 28), BLUE); y += 44; }
          else { p.text(x, y + 20, '주요 헤드라인', F(750, 21), TX3); y += 28; }
          return hdBox(x, y);
        };
        if (best.id === 'R') {
          p.text(rx, ry + 28, '📅 주요 일정 & 헤드라인 TOP 3', F(850, 28), BLUE); ry += 44;
          if (evs.length) ry = evSec(rx, ry, false);
          if (hds.length) ry = hdSec(rx, ry, false);
        } else if (best.id === 'L') {
          p.text(lx, ly + 28, '📅 주요 일정 & 헤드라인 TOP 3', F(850, 28), BLUE); ly += 44;
          if (evs.length) ly = evSec(lx, ly, false);
          if (hds.length) ly = hdSec(lx, ly, false);
        } else if (best.id === 'splitRL') {
          if (evs.length) ly = evSec(lx, ly, true);
          if (hds.length) ry = hdSec(rx, ry, true);
        } else {
          if (hds.length) ly = hdSec(lx, ly, true);
          if (evs.length) ry = evSec(rx, ry, true);
        }
      }

      /* ── 하단 전체 폭 : 🎯 한 줄 전략 ── */
      var bodyEnd = Math.max(ly, ry);
      cy = bodyEnd + 18;
      if (rep.strategy) {
        var stL = wrap(rep.strategy, F(700, 26), CW - 44, 3);
        var bh = 68 + stL.length * 36 + 16;
        p.rect(PAD, cy, CW, bh, 18, 'rgba(246,183,60,0.14)', 'rgba(246,183,60,0.50)');
        p.text(PAD + 22, cy + 36, '🎯 한 줄 전략', F(850, 25), GOLD);
        stL.forEach(function (ln, i) { p.rich(PAD + 22, cy + 72 + i * 36, ln, F(700, 26), TX); });
        cy += bh + 16;
      }

      /* ── 푸터 ── */
      cy += 14;
      p.hline(PAD, cy, CW, 'rgba(255,255,255,0.12)');
      cy += 38;
      p.text(PAD, cy, '시세·차트·수급 →', F(850, 24), BLUE);
      p.text(W - PAD, cy, 'marketlive.kr', F(800, 24), TX, 'right');   /* v4.12.3 · 공유 카드 푸터 주소는 marketlive.kr 단독(쿼리·해시 없음) */
      cy += 30;
      p.text(PAD, cy, '마켓라이브 · 무료 공개 시세 기반 · 투자 판단의 책임은 본인에게 있습니다', F(650, 19), TX3);
      /* v4.12.45 · 구글·다음 검색 유도 한 줄 — 정중앙 */
      cy += 32;
      p.text(W / 2, cy, CAP_SEARCH, F(800, 22), GOLD, 'center');
      cy += PAD - 14;
      return { ops: ops, h: Math.ceil(cy), leftEnd: ly, rightEnd: ry, cfg: cfg };
    }

    /* 1,900px 권장 높이 안에 들어오도록 요약·시간외·일정·헤드라인 개수를 단계적으로 줄인다 */
    var cfgs = [
      /* v4.12.54 · DRAM 현물 행을 끝까지 유지 + 주요 헤드라인 3줄 꽉 채움(headMax 3) — 대신 한눈에 보기 항목 수·시간외 행으로 높이를 맞춘다 */
      { sumMax: 8, sumLines: 3, extMax: 6, evMax: 3, headMax: 3, dram: true },
      { sumMax: 6, sumLines: 3, extMax: 5, evMax: 3, headMax: 3, dram: true },
      { sumMax: 5, sumLines: 3, extMax: 4, evMax: 3, headMax: 3, dram: true },
      { sumMax: 5, sumLines: 3, extMax: 4, evMax: 2, headMax: 3, dram: true },
      { sumMax: 5, sumLines: 2, extMax: 4, evMax: 2, headMax: 3, dram: true },
      { sumMax: 4, sumLines: 2, extMax: 3, evMax: 2, headMax: 3, dram: true },
      { sumMax: 4, sumLines: 2, extMax: 3, evMax: 1, headMax: 3, dram: true },
      { sumMax: 4, sumLines: 2, extMax: 3, evMax: 1, headMax: 2, dram: true },
      { sumMax: 4, sumLines: 2, extMax: 3, evMax: 1, headMax: 1, dram: true },
      { sumMax: 4, sumLines: 2, extMax: 3, evMax: 1, headMax: 1, dram: false },
    ];
    var page = null;
    for (var ci = 0; ci < cfgs.length; ci++) {
      page = plan(cfgs[ci]);
      if (page.h <= TARGET_H) break;
    }
    page.kind = 'dashboard';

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

    var H = Math.max(240, Math.min(HARD_H, Math.ceil(page.h)));
    var cv = document.createElement('canvas');
    cv.width = W; cv.height = H;
    var ctx = cv.getContext('2d');
    /* v4.12.70 · 🎨 리포트 카드도 네이비 쿨 다크 + 샴페인 골드 포인트로 통일 */
    var g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, '#0d1424'); g.addColorStop(0.55, '#111c30'); g.addColorStop(1, '#0c1322');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    var rg = ctx.createRadialGradient(W - 80, 20, 10, W - 80, 20, 560);
    rg.addColorStop(0, 'rgba(212,175,95,0.16)'); rg.addColorStop(1, 'rgba(212,175,95,0)');
    ctx.fillStyle = rg; ctx.fillRect(0, 0, W, 560);
    var ag = ctx.createLinearGradient(0, 0, W, 0);
    ag.addColorStop(0, '#c9a24d'); ag.addColorStop(0.6, '#e8c87a'); ag.addColorStop(1, '#d4af5f');
    ctx.fillStyle = ag; ctx.fillRect(0, 0, W, 9);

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
        ctx.fillText(String(op.t), op.x, op.y);
        ctx.textAlign = 'left';
      } else if (op.k === 'r') {
        ctx.font = op.f;
        drawRichOn(ctx, op.x, op.y, String(op.t), op.c);
      } else if (op.k === 'mark') {
        try { if (window.__ML_MARK) window.__ML_MARK(ctx, op.x, op.y, op.r, false); } catch (_) {}
      }
    });
    /* v4.12.70 · 은은한 샴페인 골드 외곽 얇은 테두리 */
    ctx.strokeStyle = 'rgba(212,175,95,0.50)'; ctx.lineWidth = 3;
    ctx.strokeRect(1.5, 1.5, W - 3, H - 3);
    var out = [cv];
    out._pages = [page];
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
      var cv;
      try { cv = buildCardCanvases(rep)[0]; } catch (e) { toast('카드 이미지를 만들지 못했어요'); return; }
      if (!cv) { toast('카드 이미지를 만들지 못했어요'); return; }
      var name = 'market-live-report-' + rep.type + '-' + String(rep.date || '').replace(/-/g, '') + '.png';
      var text = j.shareText || rep.shareText || '';
      cv.toBlob(function (blob) {
        if (!blob) { toast('이미지를 만들지 못했어요 · 다시 시도해 주세요'); return; }
        if (typeof window.openCapModal === 'function') {
          try { window.openCapModal(blob, name, text, cv); return; } catch (_) {}
        }
        // 폴백: 바로 다운로드 (v4.8.8 · dataURL — blob: 다운로드가 막히는 인앱에서도 저장 가능)
        var url = '';
        try { url = cv.toDataURL('image/png'); } catch (_) {}
        if (!url) { try { url = URL.createObjectURL(blob); } catch (_) {} }
        if (!url) { toast('이미지를 저장하지 못했어요'); return; }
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
    /* v4.12.66 · P2-16 — 리포트 모달 Escape 로 닫기 */
    try {
      document.addEventListener('keydown', function (e) {
        if (state.open && (e.key === 'Escape' || e.key === 'Esc')) { try { e.preventDefault(); } catch (_) {} close(); }
      });
    } catch (_) {}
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
  /* v4.12.32 · 배너 자동 갱신 — 1분마다(화면 보일 때)·탭 복귀 시 최신 리포트를 다시 받아, 발행 직후 홈에도 바로 노출 */
  try {
    setInterval(function () { if (!document.hidden) loadAuto(); }, 120e3);   /* v4.12.56 · 0원 다이어트 #5 — 리포트 자동 갱신 60 → 120초 */
    document.addEventListener('visibilitychange', function () { if (!document.hidden) loadAuto(); });
  } catch (_) {}  // 슬롯이 나중에 채워져도 배너를 맨 앞에 다시 꽂는다
  window.addEventListener('load', function () { mountBanner(); if (!state.auto) loadAuto(); });

  window.ML_V483 = {
    version: VERSION,
    open: open,
    _flowRefresh: function () {
      try {
        if (!state.cur || !state.cur.report) return;
        var fs = flowStateOf(state.cur.report);
        if (fs.sameDay && state.view === 'summary' && typeof renderReport === 'function') renderReport(state.cur);
      } catch (_) {}
    },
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
      buildSummaryCopy: buildSummaryCopy, onSumCopy: onSumCopy,
      rptSlotEpoch: rptSlotEpoch, defaultTab: defaultTab,
    },
  };
  window.ML_V484 = window.ML_V483;
  window.ML_V485 = window.ML_V483;
  window.ML_V489 = window.ML_V483;
  window.ML_V4810 = window.ML_V483;
  window.ML_V4811 = window.ML_V483;
})();

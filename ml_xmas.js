/*!
 * ml_xmas.js — 마켓라이브 🎄 겨울 시즌 에디션 (2026-12-24 00:00 ~ 2026-12-31 23:59 KST 한정)
 * ─ 독립 모듈 · 기존 앱( index.html / app.js / styles.css ) 수정 0 · 외부 CDN 0
 * ─ 2027-01-01 00:00 KST 부터 자동 완전 해제(DOM 미생성)
 * ─ 미리보기: ?xmas=1 (강제 ON) · ?xmas=0 (강제 OFF)
 * ─ API: window.MLXmas = { mount, unmount, toggleSnow, toggleMusic, isActive, getState, version }
 * ─ 테스트 훅: window.__MLXMAS_NOW__ = Date|number|ISO|function / window.MLXMAS_OPTS = { audioUrl, now }
 *
 * 🎵 음악: 사용자가 🎵 버튼을 누르기 전까지 네트워크 0바이트 (preload="none" · src 미설정).
 *           클릭 시 ./assets/xmas-cafe-jazz.mp3?v=4.12.54 재생(루프 · 0→0.38 페이드 인 0.5s).
 *           파일이 없거나 로드 실패할 때만 0KB Web Audio 오리지널 재즈 벨 신스로 자동 폴백.
 */
(function (global) {
  'use strict';
  if (global.MLXmas && global.MLXmas.__mlx) return;   /* 중복 로드 방지 */

  /* ───────────── 상수 ───────────── */
  var VERSION = '1.2.2';   /* v4.12.63 · 안내 모달 기능 목록에서 이유 카드 항목 제거 · '점수 없는 AI 브리핑' → '종목 AI 분석'(상단 리본 문구는 그대로) */
  var TZ_KST = 9 * 3600 * 1000;
  var X_START = Date.parse('2026-12-24T00:00:00+09:00');
  var X_END   = Date.parse('2027-01-01T00:00:00+09:00');   /* exclusive — 2027-01-01 00:00 KST 자동 해제 */
  var LS_SNOW = 'mlx.snow';                 /* '1' | '0' (기본 ON) */
  /* v4.12.59c · 리본 문구를 '교체 중'으로 되돌리고 닫기 키를 srv3로 올린다 — 이전 문구를 캐시·닫기 상태로 못 본 사용자에게도 다시 보이게 */
  var RIBBON_DISABLED = true;   /* v4.12.80 · 홈 상단 '이용자 증가로 실시간 서버 업그레이드 중' 리본 내림(A안) — 새 소식은 ☰ 메뉴 공지(ANNOUNCE/NOTICES)에 유지 */
  var LS_RIBBON = 'mlx.ribbonDismissed.srv4';   /* v4.12.66 · 문구 '업그레이드 중' 교체와 함께 키 갱신 */    /* 닫은 날짜 'YYYY-MM-DD' (KST) — 그날만 유지, 다음 날 다시 표시 */
  var DEFAULT_AUDIO = './assets/xmas-cafe-jazz.mp3?v=4.12.54';
  var MP3_VOL = 0.38;
  var MP3_FADE_IN = 500, MP3_FADE_OUT = 400;
  var SYNTH_VOL = 0.16, SYNTH_FADE_IN = 0.4, SYNTH_FADE_OUT = 0.4;
  var SNOW_MOBILE = 28;    /* 390px 모바일 26~32개 */
  var SNOW_PC = 52;        /* PC 48~58개 */

  var ID = {
    snow: 'mlx-snow', style: 'mlx-style',
    ribbon: 'mlx-ribbon', dock: 'mlx-dock', snowBtn: 'mlx-snowBtn', musicBtn: 'mlx-musicBtn',
    audio: 'mlx-audio', notice: 'mlx-notice'
  };
  var LOGO_ASSET = './assets/logo-santa-2026.webp?v=4.12.59';
  /* 이 스크립트 자신의 주소 — 하위 경로(/en/ 등) 페이지에서도 assets/ 가 사이트 루트를 가리키게 */
  var SELF_SRC = '';
  try { SELF_SRC = (document.currentScript && document.currentScript.src) || ''; } catch (_) {}
  function resolveAudioUrl(u) {
    try {
      if (typeof u === 'string' && /^\.?\//.test(u) && /^https?:/i.test(SELF_SRC)) {
        var su = new URL(SELF_SRC);
        if (su.origin === global.location.origin) return new URL(u.replace(/^\.\//, ''), SELF_SRC).href;
      }
    } catch (_) {}
    return u;
  }
  function resolveLocal(u) { return resolveAudioUrl(u); }

  /* ───────────── 상태 ───────────── */
  var S = {
    mounted: false,
    nowOverride: null,
    audioUrl: DEFAULT_AUDIO,
    snowPref: true,          /* localStorage 설정 (기본 ON) */
    snowOn: false,           /* 현재 캔버스 살아 있음 */
    flakes: [], w: 0, h: 0, dpr: 1, raf: 0, lastTs: 0, animating: false,
    reduced: false, resizeTimer: 0, tier: 0,
    musicOn: false, audioMode: null,   /* null | 'mp3' | 'synth' */
    audioEl: null, mp3FadeIv: 0, watchdog: 0, mp3Settled: false, mp3Token: 0,
    synth: null,
    expireTimer: 0,
    dom: {},
    globalsBound: false,
    headerRetry: 0
  };

  /* ───────────── 유틸 ───────────── */
  function toMs(v) {
    if (v == null) return NaN;
    if (typeof v === 'function') v = v();
    if (v instanceof Date) return v.getTime();
    if (typeof v === 'number') return v;
    return Date.parse(String(v));
  }
  function getNow() {
    try {
      if (S.nowOverride != null) { var a = toMs(S.nowOverride); if (isFinite(a)) return a; }
      if (global.__MLXMAS_NOW__ != null) { var b = toMs(global.__MLXMAS_NOW__); if (isFinite(b)) return b; }
    } catch (_) {}
    return Date.now();
  }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function kstDateKey(ms) {
    var d = new Date(ms + TZ_KST);
    return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate());
  }
  function kstMonthDay(ms) {
    var d = new Date(ms + TZ_KST);
    return (d.getUTCMonth() + 1) * 100 + d.getUTCDate();
  }
  function lsGet(k) { try { return global.localStorage.getItem(k); } catch (_) { return null; } }
  function lsSet(k, v) { try { global.localStorage.setItem(k, v); } catch (_) {} }
  function readForce() {
    try {
      var q = new URLSearchParams(global.location.search);
      var v = q.get('xmas');
      if (v === '1' || v === 'true' || v === 'on') return true;
      if (v === '0' || v === 'false' || v === 'off') return false;
    } catch (_) {}
    return null;
  }
  function $(sel, root) { return (root || document).querySelector(sel); }
  function byId(id) { return document.getElementById(id); }
  function removeEl(el) { if (el && el.parentNode) { try { el.parentNode.removeChild(el); } catch (_) {} } }

  /* ───────────── 기간 판정 ───────────── */
  function isActive(at) {
    var f = readForce();
    if (f === false) return false;        /* ?xmas=0 강제 끄기 */
    if (f === true) return true;          /* ?xmas=1 강제 미리보기 */
    var t = (at != null) ? toMs(at) : getNow();
    if (!isFinite(t)) return false;
    return t >= X_START && t < X_END;
  }

  /* v4.12.58b · 🔧 상단 리본 = 실시간 서버 교체 안내(사용자 지시 2026-12-24 15:59 KST)
     기존 성탄절·연말 문구는 아래 주석으로 보관 — 서버 안정화 뒤 다시 쓰면 된다.
     · 12/24~25: 🎄 'Merry Christmas · 12/25(금) 성탄절 휴장'
     · 12/26~31: ❄️ 'Happy Winter · 12/31(목) 연말 휴장 / 오늘 휴장' */
  /* v4.12.59c · 리본 = 실시간 서버 교체 중 안내(이전 문구 그대로 · 숫자 약속·내부 이름 없음) — 누르면 진행 상황 모달 */
  var SERVER_NOTICE_RIBBON = { emoji: '🔧', text: '이용자 증가로 실시간 서버 업그레이드 중 · 잠시 불안정할 수 있어요' };   /* v4.12.66 · 교체→업그레이드 */
  function ribbonContent(ms) {
    /* v4.12.66c · EN 모드는 리본 문구를 직접 영문으로 (기계 치환이 '이용자 증가로 … unstable할' 로 섞이던 것 방지) */
    /* v4.12.77 · P1-6 — EN 은 390px 한 줄에 들어가게 짧게, ZH/JA 는 한국어 대신 각 언어 문구로 */
    var lg = 'ko';
    try { lg = localStorage.getItem('ml.lang') || 'ko'; } catch (_) {}
    if (lg === 'en') return { emoji: '🔧', text: 'Live server upgrade · may be briefly unstable' };
    if (lg === 'zh') return { emoji: '🔧', text: '正在升级实时服务器 · 可能短暂不稳定' };
    if (lg === 'ja') return { emoji: '🔧', text: 'リアルタイムサーバーをアップグレード中 · しばらく不安定な場合があります' };
    return SERVER_NOTICE_RIBBON;
  }

  /* ───────────── 스타일 (한 번만 주입 · unmount 시 제거) ───────────── */
  var CSS = [
    /* 눈송이 캔버스 — 포인터 차단 0 · 헤더(40)/탭바(50)/모달(55+) 아래 레이어 */
    '#' + ID.snow + '{position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:30;display:block;}',

    /* v4.12.59 · 산타 모자는 로고 그림 자체에 맞춰 그린 맞춤 로고로 교체 — 떠 있는 SVG 모자·스파클 제거 */

    /* 시즌 리본 — 헤더 맨 아래 한 줄 (높이 26px · 헤더 높이 변수는 ResizeObserver 가 자동 갱신) */
    /* v4.12.58b · 긴 서버 교체 안내 문구가 오른쪽 ❄️/🎵 버튼과 겹치지 않게 오른쪽 여백을 도크(76px)만큼 확보 */
    '#' + ID.ribbon + '{position:relative;display:flex;align-items:center;justify-content:center;gap:6px;height:26px;padding:0 78px 0 10px;box-sizing:border-box;font-family:inherit;font-size:11.5px;font-weight:750;letter-spacing:-.2px;line-height:1;color:#ffe2a8;white-space:nowrap;overflow:hidden;background:linear-gradient(90deg,rgba(245,184,65,.07) 0%,rgba(217,45,58,.20) 50%,rgba(245,184,65,.07) 100%);border-top:1px solid rgba(245,184,65,.24);text-shadow:0 1px 2px rgba(0,0,0,.45);}',
    /* v4.12.70 · 390px — 문구 오른쪽이 ❄️ 도크(318px~)와 겹치던 문제: 도크 폭+오른쪽 여백+간격 = 80px 안전대 */
    '@media (max-width:410px){#' + ID.ribbon + '{font-size:9.8px;letter-spacing:-.2px;padding:0 82px 0 5px;gap:4px;}#' + ID.ribbon + ' .mlx-rb-e{font-size:12px;}}',
    '@media (max-width:375px){#' + ID.ribbon + '{font-size:9.6px;padding:0 82px 0 4px;}}',
    '@media (max-width:345px){#' + ID.ribbon + '{font-size:9.2px;padding:0 80px 0 3px;letter-spacing:-.3px;}}',   /* v4.12.59e · 320px 에서 리본 글자 ↔ ❄️/🎵 도크 겹침 0 (도크 왼쪽 = 248px) */
    '#' + ID.ribbon + '::before{content:"";position:absolute;left:0;right:0;top:0;height:1px;background:linear-gradient(90deg,transparent,rgba(255,215,130,.65) 50%,transparent);opacity:.8;pointer-events:none;}',
    '#' + ID.ribbon + ' .mlx-rb-e{font-size:13px;line-height:1;flex:0 0 auto;}',
    '#' + ID.ribbon + ' .mlx-rb-t{overflow:hidden;text-overflow:ellipsis;}',
    '#' + ID.ribbon + ' .mlx-rb-d{color:#f5b841;font-weight:850;}',
    '#' + ID.ribbon + ' .mlx-rb-x{position:absolute;right:4px;top:50%;transform:translateY(-50%);width:22px;height:22px;display:grid;place-items:center;border-radius:50%;color:rgba(255,226,168,.72);font-size:10.5px;line-height:1;cursor:pointer;background:transparent;border:0;padding:0;-webkit-tap-highlight-color:transparent;transition:background .15s,color .15s;}',
    '#' + ID.ribbon + ' .mlx-rb-x:hover{background:rgba(245,184,65,.16);color:#fff;}',
    '#' + ID.ribbon + ' .mlx-rb-x:focus-visible{outline:2px solid #f5b841;outline-offset:1px;}',
    '#' + ID.ribbon + '.mlx-rb-closing{transition:height .24s ease,opacity .2s ease,border-color .2s ease;height:0 !important;opacity:0;border-top-color:transparent;}',
    '@media (min-width:1024px){#' + ID.ribbon + '{font-size:12px;height:28px;padding-right:38px;}#' + ID.ribbon + ' .mlx-rb-x{right:10px;}}',
    ':root[data-theme="light"] #' + ID.ribbon + '{color:#8a4a12;text-shadow:none;background:linear-gradient(90deg,rgba(245,184,65,.16),rgba(217,45,58,.10) 50%,rgba(245,184,65,.16));}',

    /* v4.12.54 · ❄️ / 🎵 는 플로팅 알약 대신 시즌 리본 오른쪽 끝(✕ 왼쪽) 컴팩트 아이콘 — 본문 가림 0 */
    '#' + ID.ribbon + ' #' + ID.dock + '{position:absolute;right:28px;top:50%;transform:translateY(-50%);display:inline-flex;align-items:center;gap:0;margin:0;padding:0;border:0;background:transparent;box-shadow:none;-webkit-backdrop-filter:none;backdrop-filter:none;flex:0 0 auto;z-index:2;}',
    '@media (min-width:1024px){#' + ID.ribbon + ' #' + ID.dock + '{right:34px;}}',
    ':root[data-theme="light"] #' + ID.ribbon + ' #' + ID.dock + '{background:transparent;border-color:transparent;box-shadow:none;}',
    '#' + ID.dock + ' .mlx-pill{position:relative;width:22px;height:22px;border-radius:50%;display:grid;place-items:center;font-size:11.5px;line-height:1;color:#ffe2a8;background:transparent;border:0;padding:0;cursor:pointer;-webkit-tap-highlight-color:transparent;transition:background .15s,box-shadow .2s,transform .1s,opacity .2s;}',
    '@media (min-width:1024px){#' + ID.dock + ' .mlx-pill{width:24px;height:24px;font-size:12.5px;}}',
    '#' + ID.dock + ' .mlx-pill:hover{background:rgba(245,184,65,.16);}',
    '#' + ID.dock + ' .mlx-pill:active{transform:scale(.92);}',
    '#' + ID.dock + ' .mlx-pill:focus-visible{outline:2px solid #f5b841;outline-offset:1px;}',
    '#' + ID.dock + ' .mlx-pill[aria-pressed="false"]{opacity:.5;}',
    '#' + ID.dock + ' .mlx-pill[aria-pressed="true"]{opacity:1;}',
    ':root[data-theme="light"] #' + ID.dock + ' .mlx-pill{color:#8a4a12;}',
    '#' + ID.snowBtn + '[aria-pressed="true"]{background:rgba(120,170,255,.13);box-shadow:0 0 0 1px rgba(140,190,255,.38),0 0 10px rgba(140,190,255,.26);}',
    '#' + ID.musicBtn + '[aria-pressed="true"]{background:rgba(245,184,65,.17);box-shadow:0 0 0 1px rgba(245,184,65,.6),0 0 12px rgba(245,184,65,.5);animation:mlxMusicGlow 2.2s ease-in-out infinite;}',
    '@keyframes mlxMusicGlow{0%,100%{box-shadow:0 0 0 1px rgba(245,184,65,.5),0 0 8px rgba(245,184,65,.32);}50%{box-shadow:0 0 0 1px rgba(245,184,65,.8),0 0 16px rgba(245,184,65,.62);}}',
    '@media (prefers-reduced-motion:reduce){#' + ID.musicBtn + '[aria-pressed="true"]{animation:none !important;}}',
    /* v4.12.59c · 리본 누르면 열리는 서버 업그레이드 진행 안내 모달 */
    '#' + ID.ribbon + '{cursor:pointer;}',
    '#' + ID.dock + ',#' + ID.dock + ' .mlx-pill,#' + ID.ribbon + ' .mlx-rb-x{cursor:pointer;}',
    '#' + ID.notice + '{position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;padding:18px;background:rgba(4,8,16,.72);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);box-sizing:border-box;}',
    '#' + ID.notice + ' .mlx-nt-card{width:min(360px,100%);max-height:84vh;overflow:auto;border-radius:20px;background:linear-gradient(180deg,#151c2b,#0d121c);border:1px solid rgba(245,184,65,.42);box-shadow:0 24px 60px rgba(0,0,0,.55),0 0 0 1px rgba(255,255,255,.04) inset;color:#eef2f9;font-family:inherit;padding:18px 18px 14px;box-sizing:border-box;}',
    '#' + ID.notice + ' .mlx-nt-h{display:flex;align-items:center;gap:8px;margin:0 0 4px;}',
    '#' + ID.notice + ' .mlx-nt-h b{font-size:16px;font-weight:850;letter-spacing:-.3px;color:#ffe2a8;}',
    '#' + ID.notice + ' .mlx-nt-sub{font-size:12px;color:#9aa7bb;margin:0 0 12px;line-height:1.45;}',
    '#' + ID.notice + ' ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px;}',
    '#' + ID.notice + ' li{display:flex;gap:9px;align-items:flex-start;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07);border-radius:13px;padding:9px 11px;}',
    '#' + ID.notice + ' li i{font-style:normal;font-size:16px;line-height:1.25;flex:0 0 auto;}',
    '#' + ID.notice + ' li span{display:flex;flex-direction:column;gap:2px;min-width:0;}',
    '#' + ID.notice + ' li b{font-size:13px;font-weight:800;color:#eef2f9;}',
    '#' + ID.notice + ' li em{font-style:normal;font-size:11.5px;color:#9aa7bb;line-height:1.4;}',
    '#' + ID.notice + ' .mlx-nt-ok{display:block;width:100%;margin-top:14px;height:42px;border-radius:13px;border:0;background:linear-gradient(180deg,#f6c65a,#e2a52c);color:#1b1507;font-weight:850;font-size:14px;cursor:pointer;font-family:inherit;}',
    ':root[data-theme="light"] #' + ID.notice + ' .mlx-nt-card{background:linear-gradient(180deg,#ffffff,#f4f6fa);border-color:rgba(200,140,30,.45);color:#18202c;}',
    ':root[data-theme="light"] #' + ID.notice + ' .mlx-nt-h b{color:#8a4a12;}',
    ':root[data-theme="light"] #' + ID.notice + ' .mlx-nt-sub,:root[data-theme="light"] #' + ID.notice + ' li em{color:#5a6577;}',
    ':root[data-theme="light"] #' + ID.notice + ' li{background:rgba(0,0,0,.03);border-color:rgba(0,0,0,.06);}',
    ':root[data-theme="light"] #' + ID.notice + ' li b{color:#18202c;}'
  ].join('\n');

  function injectStyle() {
    if (byId(ID.style)) return;
    var st = document.createElement('style');
    st.id = ID.style;
    st.setAttribute('data-mlx', 'xmas');
    st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
    S.dom.style = st;
  }

  /* ───────────── 헤더 로고 — 맞춤 산타 모자 로고 (v4.12.59) ─────────────
     디자이너가 로고 곡선에 맞춰 그린 logo-santa-2026 (192×192 webp) 를 헤더 로고 이미지에 갈아 끼운다.
     원래 로고 주소는 img.dataset 에 보관해 두었다가 unmount(2027-01-01 00:00 KST) 때 그대로 되돌린다. */
  var LOGO_ATTR = 'mlxOrigSrc';
  function brandImg() {
    var brand = byId('brandHome') || $('.brand');
    if (!brand) return null;
    return brand.querySelector('.brand-mark img') || brand.querySelector('img');
  }
  function buildHat() {
    var img = brandImg();
    if (!img) return false;
    if (img.getAttribute('data-mlx-santa') === '1') return true;
    var cur = img.getAttribute('src') || '';
    img.setAttribute(LOGO_ATTR, cur);
    img.setAttribute('data-mlx-santa', '1');
    img.setAttribute('src', resolveLocal(LOGO_ASSET));
    S.dom.brandImg = img;
    S.dom.brandOrig = cur;
    return true;
  }
  function restoreHat() {
    var img = S.dom.brandImg || brandImg();
    if (!img) return;
    if (img.getAttribute('data-mlx-santa') === '1') {
      var orig = S.dom.brandOrig || img.getAttribute(LOGO_ATTR) || '';
      if (orig) { try { img.setAttribute('src', orig); } catch (_) {} }
      try { img.removeAttribute('data-mlx-santa'); img.removeAttribute(LOGO_ATTR); } catch (_) {}
    }
    S.dom.brandImg = null; S.dom.brandOrig = '';
  }
  function santaOn() {
    var img = S.dom.brandImg || brandImg();
    return !!(img && img.getAttribute('data-mlx-santa') === '1');
  }

  /* ───────────── 시즌 리본 ───────────── */
  function ribbonDismissedToday() {
    return lsGet(LS_RIBBON) === kstDateKey(getNow());
  }
  function buildRibbon() {
    if (RIBBON_DISABLED) return true;   /* v4.12.80 · 상단 리본 미생성(홈 깔끔) */
    var hdr = byId('hdr') || $('.hdr');
    if (!hdr) return false;
    if (byId(ID.ribbon)) return true;
    if (ribbonDismissedToday()) return true;     /* 오늘 이미 닫음 → 미생성 */
    var c = ribbonContent(getNow());
    var el = document.createElement('div');
    el.id = ID.ribbon;
    el.className = 'mlx-ribbon';
    el.setAttribute('role', 'note');
    el.setAttribute('aria-label', '실시간 서버 업그레이드 중 안내 — 눌러서 새 기능 보기');
    el.innerHTML = '<span class="mlx-rb-e" aria-hidden="true">' + c.emoji + '</span>'
      + '<span class="mlx-rb-t">' + c.text.replace(' · ', ' <span class="mlx-rb-d">·</span> ') + '</span>'
      + '<button type="button" class="mlx-rb-x" aria-label="시즌 안내 닫기" title="오늘 하루 닫기">✕</button>';
    hdr.appendChild(el);
    el.querySelector('.mlx-rb-x').addEventListener('click', onRibbonClose);
    el.addEventListener('click', function (e) {
      if (e && e.target && e.target.closest && (e.target.closest('.mlx-rb-x') || e.target.closest('#' + ID.dock))) return;
      openNotice();
    });
    S.dom.ribbon = el;
    return true;
  }

  /* ───────────── 업그레이드 진행 안내 모달 (v4.12.59c) — 리본을 누르면 새 기능 요약 ───────────── */
  var NOTICE_ITEMS = [
    ['⚡', '빠른 실시간 시세', '시세 서버를 업그레이드하고 있어요. 업그레이드가 끝나면 움직임을 더 빠르게 보여 줘요.'],
    ['💼', '내 포트폴리오', '보유 종목을 기록해 수익률을 보고, 금액 숨김 카드로 공유해요.'],
    ['🏢', '기업·재무 (E)', '회사 소개·재무제표와 증권사 예상치를 한눈에 봐요.'],
    ['🤖', '종목 AI 분석', '점수 대신 사실과 숫자만 정리한 종목 1장 분석 — 공매도 현황까지 함께 보여 줘요.']
  ];
  function onNoticeKey(e) {
    if (!e) return;
    if (e.key === 'Escape' || e.key === 'Esc') {
      if (e.stopPropagation) e.stopPropagation();
      if (e.preventDefault) e.preventDefault();
      closeNotice();
    }
  }
  function openNotice() {
    if (byId(ID.notice)) return true;
    var bd = document.createElement('div');
    bd.id = ID.notice;
    bd.setAttribute('role', 'dialog');
    bd.setAttribute('aria-modal', 'true');
    bd.setAttribute('aria-label', '실시간 서버 업그레이드 중 안내');
    bd.innerHTML = '<div class="mlx-nt-card" role="document">'
      + '<div class="mlx-nt-h"><b>🔧 실시간 서버 업그레이드 중 · 잠시 불안정할 수 있어요</b></div>'
      + '<p class="mlx-nt-sub">이용자 증가에 맞춰 실시간 시세 서버를 업그레이드하고 있어요. 작업 중에는 잠시 불안정할 수 있어요. 새로 생긴 기능도 함께 챙겨 보세요.</p>'
      + '<ul>' + NOTICE_ITEMS.map(function (x) { return '<li><i aria-hidden="true">' + x[0] + '</i><span><b>' + x[1] + '</b><em>' + x[2] + '</em></span></li>'; }).join('') + '</ul>'
      + '<button type="button" class="mlx-nt-ok" data-mlx-nt-ok>확인</button></div>';
    bd.addEventListener('click', function (e) { if (e.target === bd || (e.target && e.target.closest && e.target.closest('[data-mlx-nt-ok]'))) closeNotice(); });
    (document.body || document.documentElement).appendChild(bd);
    S.dom.notice = bd;
    document.addEventListener('keydown', onNoticeKey, true);
    return true;
  }
  function closeNotice() {
    var el = byId(ID.notice);
    removeEl(el);
    if (S.dom.notice === el) S.dom.notice = null;
    document.removeEventListener('keydown', onNoticeKey, true);
  }
  function onRibbonClose(e) {
    if (e && e.stopPropagation) e.stopPropagation();
    var el = byId(ID.ribbon);
    lsSet(LS_RIBBON, kstDateKey(getNow()));      /* 오늘 닫으면 오늘 하루만 유지 */
    if (!el) return;
    el.classList.add('mlx-rb-closing');
    setTimeout(function () { removeEl(el); if (S.dom.ribbon === el) S.dom.ribbon = null; if (S.dom.dock && !document.body.contains(S.dom.dock)) { S.dom.dock = null; S.dom.snowBtn = null; S.dom.musicBtn = null; } }, 260);
  }

  /* ───────────── ❄️ / 🎵 플로팅 알약 ───────────── */
  function buildDock() {
    if (byId(ID.dock)) return true;
    var ribbon = byId(ID.ribbon);
    if (!ribbon) return false;            /* v4.12.54 · 리본이 없으면(닫힘) 플로팅 알약도 만들지 않는다 — 본문 가림 0 */
    var dock = document.createElement('div');
    dock.id = ID.dock;
    dock.setAttribute('role', 'group');
    dock.setAttribute('aria-label', '겨울 시즌 컨트롤');

    var sb = document.createElement('button');
    sb.type = 'button'; sb.id = ID.snowBtn; sb.className = 'mlx-pill';
    sb.innerHTML = '<span aria-hidden="true">❄️</span>';
    sb.addEventListener('click', function (e) { if (e && e.stopPropagation) e.stopPropagation(); toggleSnow(); });

    var mb = document.createElement('button');
    mb.type = 'button'; mb.id = ID.musicBtn; mb.className = 'mlx-pill';
    mb.innerHTML = '<span aria-hidden="true">🎵</span>';
    mb.addEventListener('click', function (e) { if (e && e.stopPropagation) e.stopPropagation(); toggleMusic(); });

    dock.appendChild(sb); dock.appendChild(mb);
    var x = ribbon.querySelector('.mlx-rb-x');
    if (x) ribbon.insertBefore(dock, x); else ribbon.appendChild(dock);
    S.dom.dock = dock; S.dom.snowBtn = sb; S.dom.musicBtn = mb;
    return true;
  }

  function syncDock() {
    if (!S.dom.dock || !S.dom.snowBtn || !S.dom.musicBtn) { var dz = byId(ID.dock); if (dz) { S.dom.dock = dz; S.dom.snowBtn = byId(ID.snowBtn); S.dom.musicBtn = byId(ID.musicBtn); } }
    if (!S.dom.dock || !S.dom.snowBtn || !S.dom.musicBtn) return;
    var sb = S.dom.snowBtn, mb = S.dom.musicBtn;
    sb.setAttribute('aria-pressed', S.snowOn ? 'true' : 'false');
    sb.setAttribute('aria-label', S.snowOn ? '눈송이 끄기' : '눈송이 켜기');
    sb.title = S.snowOn ? '눈송이 끄기' : '눈송이 켜기';
    mb.setAttribute('aria-pressed', S.musicOn ? 'true' : 'false');
    mb.setAttribute('aria-label', S.musicOn ? '캐롤 음악 끄기' : '캐롤 음악 켜기');
    mb.title = S.musicOn ? '캐롤 음악 끄기' : '캐롤 음악 켜기';
    S.dom.dock.setAttribute('data-snow', S.snowOn ? 'on' : 'off');
    S.dom.dock.setAttribute('data-music', S.musicOn ? 'on' : 'off');
    S.dom.dock.setAttribute('data-mode', S.audioMode || 'none');
  }

  /* ───────────── 눈송이 (Canvas 2D · 저전력) ───────────── */
  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function snowCountFor(w) {
    if (w <= 480) return SNOW_MOBILE;
    if (w >= 1024) return SNOW_PC;
    return Math.round(SNOW_MOBILE + (w - 480) / (1024 - 480) * (SNOW_PC - SNOW_MOBILE));
  }
  function snowTier(w) { return w <= 480 ? 0 : (w >= 1024 ? 2 : 1); }
  function makeSprite(rgb) {
    var c = document.createElement('canvas'); c.width = 32; c.height = 32;
    var x = c.getContext('2d');
    var g = x.createRadialGradient(16, 16, 0, 16, 16, 16);
    g.addColorStop(0, 'rgba(' + rgb + ',1)');
    g.addColorStop(0.32, 'rgba(' + rgb + ',.92)');
    g.addColorStop(0.62, 'rgba(' + rgb + ',.38)');
    g.addColorStop(1, 'rgba(' + rgb + ',0)');
    x.fillStyle = g; x.beginPath(); x.arc(16, 16, 16, 0, Math.PI * 2); x.fill();
    return c;
  }
  var SPR_WHITE = null, SPR_GOLD = null;

  function buildFlakes(n, w, h) {
    var rnd = mulberry32(20261224);
    var out = [];
    for (var i = 0; i < n; i++) {
      var gold = rnd() < 0.12;
      var r = 1.05 + rnd() * 1.75 + (rnd() < 0.16 ? 0.55 : 0);   /* 1.05 ~ 3.35 */
      out.push({
        x0: rnd() * w,
        y: rnd() * h,
        r: r,
        a: 0.18 + rnd() * 0.37,                    /* 0.18 ~ 0.55 */
        vy: 15 + rnd() * 26,                       /* px/s 완만한 낙하 */
        drift: (rnd() - 0.5) * 8,
        amp: 6 + rnd() * 20,
        swf: 0.28 + rnd() * 0.55,
        ph: rnd() * Math.PI * 2,
        tw: 0.6 + rnd() * 1.4,
        spr: null, gold: gold
      });
    }
    return out;
  }

  function snowCreate() {
    if (S.snowOn) return;
    if (!SPR_WHITE) { SPR_WHITE = makeSprite('238,244,255'); SPR_GOLD = makeSprite('255,214,130'); }
    var cv = document.createElement('canvas');
    cv.id = ID.snow;
    cv.setAttribute('aria-hidden', 'true');
    document.body.appendChild(cv);
    S.dom.snow = cv;
    S.snowOn = true;
    snowInit(true);
    syncDock();
  }
  function snowDestroy() {
    cancelAnimationFrame(S.raf); S.raf = 0; S.animating = false;
    removeEl(byId(ID.snow));
    S.dom.snow = null; S.snowOn = false; S.flakes = [];
    syncDock();
  }
  function snowInit(rebuild) {
    var cv = byId(ID.snow);
    if (!cv) return;
    var w = Math.max(1, global.innerWidth || document.documentElement.clientWidth || 390);
    var h = Math.max(1, global.innerHeight || document.documentElement.clientHeight || 844);
    var dpr = Math.min(2, global.devicePixelRatio || 1);
    S.w = w; S.h = h; S.dpr = dpr;
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
    var ctx = cv.getContext('2d');
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    S.ctx = ctx;
    var n = snowCountFor(w);
    var tier = snowTier(w);
    if (rebuild || !S.flakes.length || S.flakes.length !== n || S.tier !== tier) {
      S.flakes = buildFlakes(n, w, h);
      S.tier = tier;
    }
    for (var i = 0; i < S.flakes.length; i++) {
      var f = S.flakes[i];
      f.spr = f.gold ? SPR_GOLD : SPR_WHITE;
      if (f.x0 > w) f.x0 = f.x0 % w;
      if (f.y > h) f.y = f.y % h;
    }
    S.reduced = isReducedMotion();
    /* reduced-motion: 정지된 눈송이 한 장만 (rAF 없음) */
    snowDraw(0);
    if (!S.reduced) snowStartLoop();
  }
  function isReducedMotion() {
    try { return !!(global.matchMedia && global.matchMedia('(prefers-reduced-motion: reduce)').matches); }
    catch (_) { return false; }
  }
  function snowStartLoop() {
    if (S.raf || S.reduced || document.hidden || !S.snowOn) return;
    S.lastTs = 0;
    S.animating = true;
    S.raf = requestAnimationFrame(snowFrame);
  }
  function snowPause() {
    if (S.raf) cancelAnimationFrame(S.raf);
    S.raf = 0; S.animating = false;
  }
  function snowStep(dt) {
    var W = S.w, H = S.h;
    for (var i = 0; i < S.flakes.length; i++) {
      var f = S.flakes[i];
      f.y += f.vy * dt;
      f.x0 += f.drift * dt;
      if (f.y > H + 14) { f.y = -14; f.x0 = Math.random() * W; }
      if (f.x0 > W + 34) f.x0 -= (W + 68);
      else if (f.x0 < -34) f.x0 += (W + 68);
    }
  }
  function snowDraw(t) {
    var ctx = S.ctx;
    if (!ctx) return;
    ctx.clearRect(0, 0, S.w, S.h);
    for (var i = 0; i < S.flakes.length; i++) {
      var f = S.flakes[i];
      var x = f.x0 + Math.sin(t * f.swf + f.ph) * f.amp;
      var tw = S.reduced ? 1 : (0.86 + 0.14 * Math.sin(t * f.tw + f.ph * 1.7));
      var a = f.a * tw;
      if (a < 0.18) a = 0.18; else if (a > 0.55) a = 0.55;
      var d = f.r * 4;
      ctx.globalAlpha = a;
      ctx.drawImage(f.spr, x - d / 2, f.y - d / 2, d, d);
    }
    ctx.globalAlpha = 1;
  }
  function snowFrame(ts) {
    S.raf = 0; S.animating = false;
    if (!S.snowOn || !S.ctx) return;
    if (document.hidden) return;                 /* 숨김 탭 → 일시정지 */
    if (!S.lastTs) S.lastTs = ts;
    var dt = Math.min(0.05, Math.max(0, (ts - S.lastTs) / 1000));
    S.lastTs = ts;
    snowStep(dt);
    snowDraw(ts / 1000);
    S.animating = true;
    S.raf = requestAnimationFrame(snowFrame);
  }
  function toggleSnow(force) {
    if (!S.mounted) return false;
    var want = (typeof force === 'boolean') ? force : !S.snowOn;
    if (want === S.snowOn) { syncDock(); return S.snowOn; }
    if (want) { lsSet(LS_SNOW, '1'); S.snowPref = true; snowCreate(); }
    else { lsSet(LS_SNOW, '0'); S.snowPref = false; snowDestroy(); }
    return S.snowOn;
  }
  function onResize() {
    if (!S.snowOn) return;
    clearTimeout(S.resizeTimer);
    S.resizeTimer = setTimeout(function () { if (S.snowOn) { snowInit(false); } }, 140);
  }

  /* ───────────── 오디오 (MP3 우선 · 실패 시 Web Audio 신스 폴백) ───────────── */
  function buildAudioEl() {
    if (S.audioEl) return S.audioEl;
    var a = document.createElement('audio');
    a.id = ID.audio;
    a.preload = 'none';          /* 클릭 전 네트워크 0바이트 — src 도 비워 둔다 */
    a.loop = true;
    a.setAttribute('playsinline', '');
    a.setAttribute('aria-hidden', 'true');
    a.style.display = 'none';
    document.body.appendChild(a);
    S.audioEl = a;
    S.dom.audio = a;
    /* 재생 중(MP3 모드) 예기치 못한 오류 → 신스 폴백 */
    a.addEventListener('error', function () {
      if (S.musicOn && S.audioMode === 'mp3') fallbackToSynth('stream-error');
    });
    return a;
  }

  function fadeMp3(target, ms, done) {
    var a = S.audioEl;
    if (!a) return;
    clearInterval(S.mp3FadeIv);
    var from = 0;
    try { from = a.volume; } catch (_) {}
    var t0 = Date.now();
    S.mp3FadeIv = setInterval(function () {
      var k = Math.min(1, (Date.now() - t0) / ms);
      try { a.volume = Math.max(0, Math.min(1, from + (target - from) * k)); } catch (_) {}
      if (k >= 1) {
        clearInterval(S.mp3FadeIv); S.mp3FadeIv = 0;
        if (typeof done === 'function') { try { done(); } catch (_) {} }
      }
    }, 25);
  }

  function startMusic() {
    S.musicOn = true;
    syncDock();
    clearTimeout(S.watchdog); S.watchdog = 0; clearInterval(S.mp3FadeIv); S.mp3FadeIv = 0;
    var token = ++S.mp3Token;

    /* 이미 신스로 폴백된 상태면 신스 재개 */
    if (S.audioMode === 'synth') { synthStart(); syncDock(); return; }

    var a = buildAudioEl();
    S.audioMode = null;
    S.mp3Settled = false;

    /* 폴백 대비: 클릭(사용자 제스처) 안에서 AudioContext 를 미리 잠금 해제 (소리는 0) */
    try { var s0 = ensureSynthCtx(); if (s0 && s0.ctx.state === 'suspended') { var pr0 = s0.ctx.resume(); if (pr0 && pr0.catch) pr0.catch(function () {}); } } catch (_) {}

    var settle = function () { if (S.mp3Settled || token !== S.mp3Token || !S.musicOn) return false; S.mp3Settled = true; return true; };

    var onPlaying = function () {
      if (token !== S.mp3Token || !S.musicOn) { try { a.pause(); } catch (_) {} return; }
      if (!settle()) return;
      clearTimeout(S.watchdog); S.watchdog = 0;
      S.audioMode = 'mp3';
      /* 신스 컨텍스트는 잠시 쉬게 */
      try { if (S.synth && S.synth.ctx.state === 'running') { var p = S.synth.ctx.suspend(); if (p && p.catch) p.catch(function () {}); } } catch (_) {}
      fadeMp3(MP3_VOL, MP3_FADE_IN);
      syncDock();
    };
    var onError = function () {
      if (token !== S.mp3Token || !S.musicOn) return;
      if (!settle()) return;
      clearTimeout(S.watchdog); S.watchdog = 0;
      fallbackToSynth('load-error');
    };

    try {
      try { a.volume = 0; } catch (_) {}
      a.preload = 'auto';
      var srcUrl = resolveAudioUrl(S.audioUrl);
      if (a.getAttribute('data-mlx-src') !== srcUrl) {
        a.setAttribute('data-mlx-src', srcUrl);
        a.src = srcUrl;
      } else if (!a.paused) {
        a.pause();
      }
      a.addEventListener('playing', onPlaying, { once: true });
      a.addEventListener('error', onError, { once: true });
      var p = a.play();
      if (p && typeof p.then === 'function') {
        p.then(function () { /* 'playing' 이벤트에서 처리 */ }).catch(function () { onError(); });
      }
      /* 네트워크가 멈춘 경우: 4.5초 안에 재생 시작 못 하면 신스로 폴백 */
      S.watchdog = setTimeout(function () {
        if (token !== S.mp3Token || !S.musicOn || S.mp3Settled) return;
        if (a.readyState >= 3 && !a.paused) { onPlaying(); }
        else { S.mp3Settled = true; fallbackToSynth('timeout'); }
      }, 4500);
    } catch (_) {
      if (settle()) fallbackToSynth('exception');
    }
  }

  function stopMusic() {
    S.musicOn = false;
    S.mp3Token++;
    clearTimeout(S.watchdog); S.watchdog = 0;
    if (S.audioMode === 'mp3' && S.audioEl) {
      clearInterval(S.mp3FadeIv); S.mp3FadeIv = 0;
      fadeMp3(0, MP3_FADE_OUT, function () {
        if (S.musicOn) return;
        try { S.audioEl.pause(); } catch (_) {}
      });
    } else if (S.audioMode === 'synth') {
      synthStop();
    } else if (S.audioEl) {
      clearInterval(S.mp3FadeIv); S.mp3FadeIv = 0;
      try { S.audioEl.pause(); S.audioEl.volume = 0; } catch (_) {}
      /* 재생 시작 전에 꺼진 경우: 미리 잠금 해제해 둔 신스 컨텍스트는 다시 재운다 */
      try { if (S.synth && S.synth.ctx.state === 'running') { var sp = S.synth.ctx.suspend(); if (sp && sp.catch) sp.catch(function () {}); } } catch (_) {}
    }
    if (S.audioMode === 'mp3') { /* 모드는 유지 — 다음 재생은 이어서 */ }
    syncDock();
  }

  function fallbackToSynth(reason) {
    if (!S.musicOn) return;
    /* MP3 정지 */
    try {
      if (S.audioEl) {
        S.audioEl.pause();
        try { S.audioEl.volume = 0; } catch (_) {}
      }
    } catch (_) {}
    clearInterval(S.mp3FadeIv); S.mp3FadeIv = 0;
    S.audioMode = 'synth';
    var ok = synthStart();
    if (!ok) { S.musicOn = false; }
    try { S.dom.dock && S.dom.dock.setAttribute('data-fallback', String(reason || '1')); } catch (_) {}
    syncDock();
  }

  function toggleMusic(force) {
    if (!S.mounted) return false;
    var want = (typeof force === 'boolean') ? force : !S.musicOn;
    if (want === S.musicOn) return S.musicOn;
    if (want) startMusic(); else stopMusic();
    return S.musicOn;
  }

  /* ───── Web Audio 오리지널 재즈 벨 신스 (0KB 폴백 전용 · 기존 캐롤 멜로디 0) ───── */
  var SYNTH_BEAT = 60 / 66;                 /* 66 BPM lo-fi */
  var SYNTH_PROG = [
    { bass: 48, notes: [52, 55, 59, 62] },   /* Cmaj9   : E3 G3 B3 D4  */
    { bass: 45, notes: [52, 55, 59, 60] },   /* Am9     : E3 G3 B3 C4  */
    { bass: 50, notes: [53, 57, 60, 64] },   /* Dm9     : F3 A3 C4 E4  */
    { bass: 43, notes: [53, 57, 59, 64] },   /* G13     : F3 A3 B3 E4  */
    { bass: 40, notes: [52, 55, 59, 62] },   /* Em7     : E3 G3 B3 D4  */
    { bass: 45, notes: [49, 55, 64, 65] },   /* A7b13   : C#3 G3 E4 F4 */
    { bass: 50, notes: [53, 57, 60, 64] },   /* Dm9     : F3 A3 C4 E4  */
    { bass: 43, notes: [53, 57, 60, 62] }    /* G9sus4  : F3 A3 C4 D4  */
  ];
  /* 오리지널 8분음표 아르페지오 패턴 (인덱스 = 코드 톤 사다리, -1 = 쉼) — 어느 유명 캐롤과도 무관 */
  var SYNTH_MEL = [
    [2, -1, 3, 1, -1, 4, 2, -1],
    [1, -1, 2, 4, -1, 3, 1, 2],
    [3, 2, -1, 1, 2, -1, 4, -1],
    [0, -1, 1, 3, 2, -1, 1, -1],
    [2, -1, 4, 2, -1, 3, 1, -1],
    [1, 2, -1, 4, 3, -1, 2, -1],
    [3, -1, 2, 1, -1, 2, 4, -1],
    [0, -1, 1, -1, 2, 3, -1, 1]
  ];

  function m2f(m) { return 440 * Math.pow(2, (m - 69) / 12); }

  function ensureSynthCtx() {
    if (S.synth && S.synth.ctx) return S.synth;
    var AC = global.AudioContext || global.webkitAudioContext;
    if (!AC) return null;
    var ctx;
    try { ctx = new AC(); } catch (_) { return null; }
    var master = ctx.createGain(); master.gain.value = 0.0001;
    var lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 5200; lp.Q.value = 0.4;
    var dry = ctx.createGain(); dry.gain.value = 1;
    var delay = ctx.createDelay(1.0); delay.delayTime.value = 0.36;
    var fb = ctx.createGain(); fb.gain.value = 0.24;
    var wet = ctx.createGain(); wet.gain.value = 0.16;
    lp.connect(dry); dry.connect(master);
    lp.connect(delay); delay.connect(fb); fb.connect(delay); delay.connect(wet); wet.connect(master);
    master.connect(ctx.destination);
    /* 노이즈 버퍼 (하이햇·슬레이벨 쉬머) */
    var nb = ctx.createBuffer(1, Math.floor(ctx.sampleRate * 0.5), ctx.sampleRate);
    var nd = nb.getChannelData(0);
    for (var i = 0; i < nd.length; i++) nd[i] = Math.random() * 2 - 1;
    S.synth = {
      ctx: ctx, master: master, lp: lp, dry: dry, delay: delay, fb: fb, wet: wet,
      noise: nb, timer: 0, nextTime: 0, bar: 0, stopTimer: 0
    };
    return S.synth;
  }

  function playEP(s, t, midi, dur, vel) {
    var ctx = s.ctx, freq = m2f(midi);
    var o1 = ctx.createOscillator(); o1.type = 'sine'; o1.frequency.value = freq;
    var o2 = ctx.createOscillator(); o2.type = 'triangle'; o2.frequency.value = freq * 2.001;
    var g2 = ctx.createGain(); g2.gain.value = 0.16;
    var f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = Math.min(2300, freq * 4.5);
    var g = ctx.createGain();
    o1.connect(g); o2.connect(g2); g2.connect(g); g.connect(f); f.connect(s.lp);
    var peak = 0.085 * (vel || 1);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(peak, t + 0.03);
    g.gain.exponentialRampToValueAtTime(peak * 0.34, t + 0.46);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o1.start(t); o2.start(t); o1.stop(t + dur + 0.06); o2.stop(t + dur + 0.06);
    o1.onended = function () { try { o1.disconnect(); o2.disconnect(); g2.disconnect(); f.disconnect(); g.disconnect(); } catch (_) {} };
  }

  function playBell(s, t, midi, dur, vel) {
    var ctx = s.ctx, freq = m2f(midi);
    var o1 = ctx.createOscillator(); o1.type = 'sine'; o1.frequency.value = freq;
    var o2 = ctx.createOscillator(); o2.type = 'sine'; o2.frequency.value = freq * 2;
    var o3 = ctx.createOscillator(); o3.type = 'sine'; o3.frequency.value = freq * 3.01;
    var g2 = ctx.createGain(); g2.gain.value = 0.22;
    var g3 = ctx.createGain(); g3.gain.value = 0.07;
    var g = ctx.createGain();
    o1.connect(g); o2.connect(g2); g2.connect(g); o3.connect(g3); g3.connect(g); g.connect(s.lp);
    var peak = 0.105 * (vel || 1);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(peak, t + 0.008);
    g.gain.exponentialRampToValueAtTime(peak * 0.24, t + 0.3);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o1.start(t); o2.start(t); o3.start(t);
    o1.stop(t + dur + 0.06); o2.stop(t + dur + 0.06); o3.stop(t + dur + 0.06);
    o1.onended = function () { try { o1.disconnect(); o2.disconnect(); o3.disconnect(); g2.disconnect(); g3.disconnect(); g.disconnect(); } catch (_) {} };
  }

  function playBass(s, t, midi, dur, vel) {
    var ctx = s.ctx, freq = m2f(midi);
    var o = ctx.createOscillator(); o.type = 'triangle'; o.frequency.value = freq;
    var o2 = ctx.createOscillator(); o2.type = 'sine'; o2.frequency.value = freq;
    var g2 = ctx.createGain(); g2.gain.value = 0.55;
    var f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 380;
    var g = ctx.createGain();
    o.connect(g); o2.connect(g2); g2.connect(g); g.connect(f); f.connect(s.lp);
    var peak = 0.11 * (vel || 1);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(peak, t + 0.04);
    g.gain.exponentialRampToValueAtTime(peak * 0.4, t + dur * 0.5);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.start(t); o2.start(t); o.stop(t + dur + 0.06); o2.stop(t + dur + 0.06);
    o.onended = function () { try { o.disconnect(); o2.disconnect(); g2.disconnect(); f.disconnect(); g.disconnect(); } catch (_) {} };
  }

  function playNoise(s, t, dur, peak, hp, bp) {
    var ctx = s.ctx;
    var src = ctx.createBufferSource(); src.buffer = s.noise;
    var f1 = ctx.createBiquadFilter(); f1.type = 'highpass'; f1.frequency.value = hp;
    var f2 = ctx.createBiquadFilter(); f2.type = bp ? 'bandpass' : 'highpass';
    f2.frequency.value = bp ? bp : hp * 1.6; if (bp) f2.Q.value = 1.2;
    var g = ctx.createGain();
    src.connect(f1); f1.connect(f2); f2.connect(g); g.connect(s.lp);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(peak, t + 0.006);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.start(t, Math.random() * 0.3, dur + 0.05);
    src.onended = function () { try { f1.disconnect(); f2.disconnect(); g.disconnect(); } catch (_) {} };
  }

  function synthScheduleBar(s, idx, t0) {
    var beat = SYNTH_BEAT;
    var sw = beat * 0.57;                       /* 스윙 오프비트 */
    var e = [0, sw, beat, beat + sw, 2 * beat, 2 * beat + sw, 3 * beat, 3 * beat + sw];
    var ch = SYNTH_PROG[idx % 8];
    var i, n;

    /* 일렉트릭 피아노 코드 (롤링 스트럼) */
    for (i = 0; i < ch.notes.length; i++) {
      playEP(s, t0 + i * 0.028, ch.notes[i], 2.7, i === 0 ? 1 : 0.85);
    }
    /* 코드 위쪽 두 음 살짝 다시 */
    playEP(s, t0 + e[4] + 0.01, ch.notes[2] + 12, 1.5, 0.34);
    playEP(s, t0 + e[4] + 0.03, ch.notes[3] + 12, 1.5, 0.30);

    /* 베이스 */
    playBass(s, t0, ch.bass, beat * 1.7, 1);
    playBass(s, t0 + e[5], ch.bass + (idx % 2 ? 7 : 12), beat * 0.9, 0.55);

    /* 벨 멜로디 — 오리지널 아르페지오 (한 옥타브 위 코드 톤 사다리) */
    var tones = [ch.notes[1] + 12, ch.notes[2] + 12, ch.notes[3] + 12, ch.notes[0] + 24, ch.notes[1] + 24, ch.notes[2] + 24];
    var pat = SYNTH_MEL[(idx + (Math.floor(idx / 16) % 2) * 3) % 8];
    for (i = 0; i < 8; i++) {
      n = pat[i];
      if (n < 0) continue;
      var sustain = (i === 2 || i === 5) ? 1.5 : 1.05;
      playBell(s, t0 + e[i], tones[n], sustain, (i % 2 === 0) ? 0.92 : 0.68);
    }

    /* 아주 약한 하이햇(스윙 8분) + 슬레이벨 쉬머(2·4박) */
    for (i = 0; i < 8; i++) {
      if (i % 2 === 1 && (idx + i) % 4 === 0) continue;
      playNoise(s, t0 + e[i], 0.045, i % 2 === 0 ? 0.009 : 0.006, 6200, 0);
    }
    for (i = 0; i < 4; i++) {
      playNoise(s, t0 + e[2] + i * 0.03, 0.09, 0.014 - i * 0.002, 5600, 8200);
      playNoise(s, t0 + e[6] + i * 0.03, 0.09, 0.012 - i * 0.002, 5600, 8200);
    }
  }

  function synthTick() {
    var s = S.synth;
    if (!s || !S.musicOn || S.audioMode !== 'synth') return;
    var ctx = s.ctx;
    if (ctx.state === 'suspended') { try { ctx.resume(); } catch (_) {} }
    var horizon = ctx.currentTime + 0.4;
    if (!s.nextTime || s.nextTime < ctx.currentTime - 0.1) s.nextTime = ctx.currentTime + 0.08;
    var guard = 0;
    while (s.nextTime < horizon && guard++ < 4) {
      synthScheduleBar(s, s.bar, s.nextTime);
      s.nextTime += SYNTH_BEAT * 4;
      s.bar++;
    }
  }

  function synthStart() {
    var s = ensureSynthCtx();
    if (!s) return false;
    var ctx = s.ctx;
    clearTimeout(s.stopTimer); s.stopTimer = 0;
    try { if (ctx.state === 'suspended') { var p = ctx.resume(); if (p && p.catch) p.catch(function () {}); } } catch (_) {}
    var now = ctx.currentTime;
    var g = s.master.gain;
    try {
      g.cancelScheduledValues(now);
      g.setValueAtTime(Math.max(0.0001, Math.min(SYNTH_VOL, g.value || 0.0001)), now);
      g.linearRampToValueAtTime(SYNTH_VOL, now + SYNTH_FADE_IN);
    } catch (_) {}
    s.nextTime = now + 0.08;
    if (!s.timer) s.timer = setInterval(synthTick, 100);
    synthTick();
    return true;
  }

  function synthStop() {
    var s = S.synth;
    if (!s) return;
    var ctx = s.ctx;
    if (s.timer) { clearInterval(s.timer); s.timer = 0; }
    var now = ctx.currentTime;
    try {
      var g = s.master.gain;
      g.cancelScheduledValues(now);
      g.setValueAtTime(Math.max(0.0001, g.value || 0.0001), now);
      g.linearRampToValueAtTime(0.0001, now + SYNTH_FADE_OUT);
    } catch (_) {}
    clearTimeout(s.stopTimer);
    s.stopTimer = setTimeout(function () {
      if (S.musicOn && S.audioMode === 'synth') return;
      try { var p = s.ctx.suspend(); if (p && p.catch) p.catch(function () {}); } catch (_) {}
    }, Math.round(SYNTH_FADE_OUT * 1000) + 80);
  }

  /* ───────────── 전역 이벤트 ───────────── */
  function onVisibility() {
    if (!S.mounted) return;
    if (document.hidden) {
      snowPause();                                  /* 숨김 탭 → 자동 일시정지 */
    } else {
      if (S.snowOn && !S.reduced) snowStartLoop();
      if (readForce() !== true && !isActive()) unmount();   /* 탭 복귀 시 만료 재확인 */
    }
  }

  function bindGlobals() {
    if (S.globalsBound) return;
    S.globalsBound = true;
    document.addEventListener('visibilitychange', onVisibility);
    global.addEventListener('resize', onResize);
    global.addEventListener('orientationchange', onResize);
  }
  function unbindGlobals() {
    if (!S.globalsBound) return;
    S.globalsBound = false;
    document.removeEventListener('visibilitychange', onVisibility);
    global.removeEventListener('resize', onResize);
    global.removeEventListener('orientationchange', onResize);
  }

  function scheduleExpire() {
    clearTimeout(S.expireTimer); S.expireTimer = 0;
    if (readForce() === true) return;                     /* ?xmas=1 강제 미리보기 */
    if (S.nowOverride != null || global.__MLXMAS_NOW__ != null) return;  /* mock 시각 테스트 */
    var left = X_END - Date.now();
    if (left <= 0) { unmount(); return; }
    if (left < 2147483000) {
      S.expireTimer = setTimeout(function () {
        if (!isActive()) unmount();
      }, left + 80);                                       /* 2027-01-01 00:00 KST → 완전 해제 */
    }
  }

  function ensureHeaderParts() {
    if (!S.mounted) return;
    var okH = buildHat();
    var okR = byId(ID.ribbon) || S.dom.ribbon || ribbonDismissedToday() || buildRibbon();
    if (okR && byId(ID.ribbon) && !byId(ID.dock)) { buildDock(); syncDock(); }
    if (!okH || !okR) {
      if (S.headerRetry < 25) {
        S.headerRetry++;
        setTimeout(ensureHeaderParts, 200);
      }
    }
  }

  /* ───────────── mount / unmount ───────────── */
  function mount(opts) {
    opts = opts || {};
    if (opts.audioUrl) S.audioUrl = opts.audioUrl;
    if (opts.now != null) S.nowOverride = opts.now;
    if (!isActive()) { unmount(); return false; }
    if (S.mounted) return true;

    injectStyle();
    buildAudioEl();
    S.mounted = true;
    bindGlobals();

    /* 눈 설정 (기본 ON) */
    S.snowPref = lsGet(LS_SNOW) !== '0';
    if (S.snowPref) snowCreate(); else syncDock();

    /* 로고 모자·리본 (헤더가 아직 없으면 잠깐 재시도) */
    S.headerRetry = 0;
    ensureHeaderParts();

    scheduleExpire();
    syncDock();
    return true;
  }

  function unmount() {
    clearTimeout(S.expireTimer); S.expireTimer = 0;
    clearTimeout(S.resizeTimer); S.resizeTimer = 0;

    /* 오디오 즉시 정지 */
    S.musicOn = false; S.mp3Token++;
    clearTimeout(S.watchdog); S.watchdog = 0; clearInterval(S.mp3FadeIv); S.mp3FadeIv = 0;
    if (S.audioEl) {
      try { S.audioEl.pause(); S.audioEl.removeAttribute('src'); } catch (_) {}
    }
    if (S.synth) {
      clearInterval(S.synth.timer); clearTimeout(S.synth.stopTimer);
      try { S.synth.master.gain.cancelScheduledValues(S.synth.ctx.currentTime); } catch (_) {}
      try { var c = S.synth.ctx.close(); if (c && c.catch) c.catch(function () {}); } catch (_) {}
      S.synth = null;
    }
    S.audioMode = null; S.audioEl = null;

    /* 눈 정지 */
    cancelAnimationFrame(S.raf); S.raf = 0; S.animating = false; S.snowOn = false; S.flakes = [];
    unbindGlobals();

    /* 헤더 로고 원복 + 모달 닫기 */
    restoreHat();
    try { closeNotice(); } catch (_) {}
    /* DOM 완전 제거 */
    [ID.snow, ID.ribbon, ID.dock, ID.audio, ID.style, ID.notice, 'mlx-hat', 'mlx-spark'].forEach(function (id) { removeEl(byId(id)); });
    S.dom = {};
    S.mounted = false;
    return true;
  }

  /* ───────────── 상태 ───────────── */
  function getState() {
    return {
      version: VERSION,
      mounted: S.mounted,
      active: isActive(),
      snow: !!byId(ID.snow),
      snowPref: S.snowPref,
      snowCount: S.flakes.length,
      snowAnimating: S.animating,
      snowReduced: S.reduced,
      music: S.musicOn,
      mode: S.audioMode || 'none',
      ribbon: !!byId(ID.ribbon),
      hat: santaOn(),
      logo: (brandImg() && brandImg().getAttribute('src')) || '',
      notice: !!byId(ID.notice),
      dock: !!byId(ID.dock),
      audioSrc: S.audioEl ? (S.audioEl.getAttribute('src') || '') : '',
      audioPreload: S.audioEl ? S.audioEl.preload : '',
      startAt: new Date(X_START).toISOString(),
      endAt: new Date(X_END).toISOString()
    };
  }

  /* ───────────── 공개 API ───────────── */
  var api = {
    __mlx: true,
    version: VERSION,
    mount: mount,
    unmount: unmount,
    toggleSnow: toggleSnow,
    toggleMusic: toggleMusic,
    isActive: isActive,
    getState: getState,
    openNotice: openNotice,
    closeNotice: closeNotice
  };
  global.MLXmas = api;

  /* ───────────── 자동 부팅 ───────────── */
  function autoBoot() {
    var o = (global.MLXMAS_OPTS && typeof global.MLXMAS_OPTS === 'object') ? global.MLXMAS_OPTS : {};
    if (isActive()) mount(o);
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', autoBoot, { once: true });
  } else {
    autoBoot();
  }
})(typeof window !== 'undefined' ? window : this);

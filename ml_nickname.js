/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 · 🏷️ 전역 닉네임 독립 모듈 v1.0.0
   ─ 기존 파일(app.js · index.html · v480_widgets.* · ml_paper_trade.js · sw.js)을 전혀 건드리지 않는다.
   ─ 연동: <script src="ml_nickname.js?v=1" defer></script> 한 줄
   ─ 공개 API: window.MLNick
       { version, STORE_KEY, EVENT_NAME, MIN_LEN, MAX_LEN, PREFIX,
         sanitizeNick(raw) → 정리된 문자열
         validateNick(raw) → { ok, nick, error }     (저장은 하지 않음)
         get()   → 현재 닉네임 (항상 유효, 없으면 익명개미XXXX 자동 생성·저장)
         set(raw) → { ok, nick, error } + CustomEvent('ml:nick-changed', { detail:{ nick } })
         reset() → 새 익명개미XXXX 발급·저장 + 이벤트
         renderSettingsCard(container) → 설정 탭용 다크/골드 닉네임 변경 카드 (엘리먼트 반환)
         openModal(opts?) / closeModal() → 3D 월드·기도·공유카드용 초간단 모달
         _test: { nickLen, makeDefaultNick, containsImpersonation, containsProfanity, compactForCheck,
                  readValidStored, IMPERSONATE, PROFANITY_KO, PROFANITY_EN_STRONG, PROFANITY_EN_SHORT, ERR, HINT } }
   ─ 저장: localStorage['ml.nick']  (새로고침·재방문에도 유지 · 사생활 모드 등 저장 불가 시 세션 메모리 폴백)
       저장값이 없거나 규칙에 어긋나면 '익명개미' + 4자리 숫자(0000~9999)를 자동 생성해 저장한다.
   ─ 규칙: 앞뒤 공백·줄바꿈·제어문자·제로폭 제거 · 연속 공백 1칸 · 2~10자(유니코드 글자 수 기준)
       · 사칭 금지어 차단 (관리자·운영자·어드민·admin·master·마켓라이브·공식·시스템 등 —
         대소문자·띄어쓰기·기호·숫자 치환(4→a, 1→i, @→a …) 우회까지 편 뒤 검사)
       · 흔한 한국어/영어 욕설·비속어 차단
   ─ 이벤트: window 에서 'ml:nick-changed' (detail.nick) 발송 · 다른 탭의 변경도 storage 이벤트로 중계
   ─ UI: 스타일은 전부 .mlnk- 접두사로 격리 + 주입(style#mlnk-style) · 페이지 CSS 토큰(var(--card) 등)을
        최대한 따라가고 토큰이 없는 단독 페이지에서도 다크/골드로 보이게 폴백값을 둔다.
   ══════════════════════════════════════════════════════════════════════ */
(function (root) {
  'use strict';

  if (root.MLNick && root.MLNick.version) {
    if (typeof module !== 'undefined' && module.exports) module.exports = root.MLNick;
    return;
  }

  var VERSION = '1.0.0';
  var STORE_KEY = 'ml.nick';
  var EVENT_NAME = 'ml:nick-changed';
  var PREFIX = '익명개미';
  var MIN_LEN = 2;
  var MAX_LEN = 10;
  var HINT = '2~10자 · 사칭·욕설이 든 이름은 쓸 수 없어요';

  var ERR = {
    EMPTY: '닉네임을 입력해 주세요.',
    SHORT: '닉네임은 2자 이상이어야 해요.',
    LONG: '닉네임은 10자까지 쓸 수 있어요.',
    RESERVED: '운영진·공식 사칭으로 보이는 이름은 쓸 수 없어요.',
    PROFANE: '욕설·비속어가 들어간 이름은 쓸 수 없어요.'
  };

  function win() { return (typeof window !== 'undefined' && window) ? window : null; }

  /* ────────────────────────────────────────────────────────────────
     0) 저장소 (localStorage['ml.nick'] · 실패 시 세션 메모리 폴백)
     ──────────────────────────────────────────────────────────────── */
  var memVal = null;

  function storage() {
    try {
      var w = win();
      if (w && w.localStorage) return w.localStorage;
      if (typeof localStorage !== 'undefined' && localStorage) return localStorage;
    } catch (_) {}
    return null;
  }
  function storeGet() {
    try {
      var ls = storage();
      if (ls && typeof ls.getItem === 'function') {
        var v = ls.getItem(STORE_KEY);
        return v === undefined ? null : v;
      }
    } catch (_) {}
    return memVal;
  }
  function storeSet(v) {
    memVal = v;
    try {
      var ls = storage();
      if (ls && typeof ls.setItem === 'function') { ls.setItem(STORE_KEY, v); return true; }
    } catch (_) {}
    return false;
  }

  /* ────────────────────────────────────────────────────────────────
     1) 기본 닉네임 생성 — 익명개미 + 4자리 숫자
     ──────────────────────────────────────────────────────────────── */
  function randInt(n) {
    try {
      var w = win();
      var c = (w && (w.crypto || w.msCrypto)) || (root && root.crypto) || null;
      if (c && typeof c.getRandomValues === 'function') {
        var a = new Uint32Array(1);
        c.getRandomValues(a);
        return Math.floor((a[0] / 4294967296) * n);
      }
    } catch (_) {}
    return Math.floor(Math.random() * n);
  }
  function pad4(n) { return ('000' + n).slice(-4); }
  function makeDefaultNick(exclude) {
    var s = '';
    for (var i = 0; i < 8; i++) {
      s = PREFIX + pad4(randInt(10000));
      if (s !== exclude) break;
    }
    return s;
  }

  /* ────────────────────────────────────────────────────────────────
     2) 정리(sanitize) · 검증(validate)
     ──────────────────────────────────────────────────────────────── */
  var WS_RE = /[\t\n\r\v\f\u0085\u2028\u2029]+/g;
  /* 제어문자(Cc) · 소프트하이픈 · 제로폭/조인 · 양방향 제어 · BOM */
  var CTRL_RE = /[\u0000-\u001F\u007F-\u009F\u00AD\u200B-\u200F\u202A-\u202E\u2060-\u206F\uFEFF]/g;

  function sanitizeNick(raw) {
    if (raw === null || raw === undefined) return '';
    var s = String(raw);
    try { if (typeof s.normalize === 'function') s = s.normalize('NFC'); } catch (_) {}
    s = s.replace(WS_RE, ' ');      /* 줄바꿈·탭 → 공백 (단어 사이 한 칸) */
    s = s.replace(CTRL_RE, '');     /* 제어문자·제로폭·양방향 제어 제거 */
    s = s.replace(/\s+/g, ' ').trim();  /* 연속 공백 1칸 · 앞뒤 공백 제거 */
    return s;
  }

  function nickLen(s) {
    try { return Array.from(String(s)).length; } catch (_) { return String(s).length; }
  }

  /* 사칭 금지어 — 운영진·공식으로 오해하게 만드는 이름 */
  var IMPERSONATE = [
    '관리자', '운영자', '어드민', '운영팀', '운영진', '개발자', '개발팀', '고객센터', '고객지원', '매니저', '관리', '운영',
    '마켓라이브', '차트라이브', 'marketlive', 'chartlive',
    '공식', '시스템', 'official', 'system', 'admin', 'administrator', 'master', 'manager',
    'staff', '스태프', 'operator', 'moderator', 'support', 'owner', 'founder', 'ceo'
  ];

  /* 흔한 한국어 욕설·비속어 (공백·기호를 편 문자열에서 부분일치) */
  var PROFANITY_KO = [
    '씨발', '시발', '씨빨', '시빨', '씨뽈', '시팔', '씨팔', 'ㅅㅂ', 'ㅆㅂ',
    '씹', '좆', '좃', '좆같', '좆나', '존나', '졸라', 'ㅈㄴ',
    '병신', '븅신', 'ㅂㅅ', 'ㅄ', 'ㅅㅄ', 'ㅆㅄ', '빡대가리',
    '새끼', '개새끼', '개색기', '개색끼', '개자식', '개같', '개소리', '개지랄', '개년', '개놈',
    '미친놈', '미친년', '미친새끼', '지랄', '염병', '닥쳐', '꺼져', '주둥아리',
    '후레자식', '호로새끼', '호로자식', '쌍년', '쌍놈', '걸레', '창녀', '갈보', '매춘',
    '야동', '섹스', '포르노', '자위', '강간', '성폭행', '성매매', '오르가즘', '애널', '보지', '자지', '음경', '음부',
    '느금', '느금마', '똥꼬충', '엠창', '니미럴', '씨부랄', '시부랄', '좆부랄'
  ];

  /* 흔한 영어 욕설 — 공백·기호를 편 문자열에서 부분일치 (4글자 이상 뚜렷한 것) */
  var PROFANITY_EN_STRONG = [
    'fuck', 'motherfuck', 'shit', 'bullshit', 'bitch', 'bastard', 'asshole', 'dickhead', 'shithead', 'dumbass', 'jackass', 'douche',
    'cunt', 'nigger', 'nigga', 'faggot', 'fagot', 'whore', 'slut', 'pussy', 'dick', 'wanker', 'twat',
    'prick', 'retard', 'porn', 'nazi', 'hitler', 'milf', 'penis', 'vagina', 'dildo', 'horny', 'bollocks'
  ];
  /* 짧은 영어 욕설 — 낱말 단위로만 검사 (과탐 방지: classic·assassin·grape·peacock·cocktail) */
  var PROFANITY_EN_SHORT = ['ass', 'fag', 'cum', 'tit', 'hoe', 'sex', 'cock', 'rape', 'anus', 'boob'];

  /* 간단한 숫자·기호 치환 (4dmin → admin, adm1n → admin, @ → a …) — 검사용 사본에만 적용 */
  var LEET = { '0': 'o', '1': 'i', '3': 'e', '4': 'a', '5': 's', '7': 't', '8': 'b', '@': 'a', '$': 's', '!': 'i' };
  function leetMap(t) {
    return t.replace(/[0134578@$!]/g, function (ch) { return LEET[ch] || ch; });
  }

  var STRIP_RE = null;
  try { STRIP_RE = new RegExp('[\\s\\p{P}\\p{S}]', 'gu'); }
  catch (_) { STRIP_RE = /[\s\-_.,:;'"`~!@#$%^&*()\[\]{}|\\\/?<>+=·•…]/g; }

  /* 검사용 압축 사본: 소문자 · NFKC(전각→반각) · 숫자치환 · 공백/기호/이모지 제거 */
  function compactForCheck(s) {
    var t = String(s === null || s === undefined ? '' : s).toLowerCase();
    try { if (typeof t.normalize === 'function') t = t.normalize('NFKC'); } catch (_) {}
    t = leetMap(t);
    try { t = t.replace(STRIP_RE, ''); } catch (_) {}
    return t;
  }
  function textTokens(s) {
    var t = String(s === null || s === undefined ? '' : s).toLowerCase();
    try { if (typeof t.normalize === 'function') t = t.normalize('NFKC'); } catch (_) {}
    t = leetMap(t);
    return t.split(/[^0-9a-z]+/).filter(Boolean);
  }

  var IMP_C = IMPERSONATE.map(compactForCheck);
  var KO_C = PROFANITY_KO.map(compactForCheck);

  function containsImpersonation(s) {
    var c = compactForCheck(s);
    for (var i = 0; i < IMP_C.length; i++) {
      if (IMP_C[i] && c.indexOf(IMP_C[i]) >= 0) return true;
    }
    return false;
  }

  function containsProfanity(s) {
    var c = compactForCheck(s), i, j;
    for (i = 0; i < KO_C.length; i++) {
      if (KO_C[i] && c.indexOf(KO_C[i]) >= 0) return true;
    }
    for (i = 0; i < PROFANITY_EN_STRONG.length; i++) {
      if (c.indexOf(PROFANITY_EN_STRONG[i]) >= 0) return true;
    }
    var toks = textTokens(s);
    for (i = 0; i < toks.length; i++) {
      var w = toks[i];
      for (j = 0; j < PROFANITY_EN_SHORT.length; j++) {
        var sw = PROFANITY_EN_SHORT[j];
        if (w === sw || (w.indexOf(sw) === 0 && w.length <= sw.length + 2)) return true;
      }
    }
    return false;
  }

  /* validateNick(raw) → { ok, nick, error } · 저장은 하지 않는다 */
  function validateNick(raw) {
    var nick = sanitizeNick(raw);
    if (!nick) return { ok: false, nick: nick, error: ERR.EMPTY };
    var len = nickLen(nick);
    if (len < MIN_LEN) return { ok: false, nick: nick, error: ERR.SHORT };
    if (len > MAX_LEN) return { ok: false, nick: nick, error: ERR.LONG };
    if (containsImpersonation(nick)) return { ok: false, nick: nick, error: ERR.RESERVED };
    if (containsProfanity(nick)) return { ok: false, nick: nick, error: ERR.PROFANE };
    return { ok: true, nick: nick, error: null };
  }

  /* ────────────────────────────────────────────────────────────────
     3) 읽기 · 저장 · 초기화 · 이벤트
     ──────────────────────────────────────────────────────────────── */
  function readValidStored() {
    var raw = storeGet();
    if (raw === null || raw === undefined || raw === '') return null;
    var res = validateNick(raw);
    if (!res.ok) return null;                 /* 손상·변조된 저장값은 규칙 위반 → 새로 발급 */
    if (res.nick !== raw) { try { storeSet(res.nick); } catch (_) {} }  /* 공백 정리 등 정규화 저장 */
    return res.nick;
  }

  function get() {
    var cur = readValidStored();
    if (cur) return cur;
    var n = makeDefaultNick();
    storeSet(n);
    return n;
  }

  function broadcast(nick) {
    var ev = null;
    try {
      if (typeof CustomEvent === 'function') ev = new CustomEvent(EVENT_NAME, { detail: { nick: nick } });
    } catch (_) {}
    if (!ev) ev = { type: EVENT_NAME, detail: { nick: nick } };
    var target = win() || root;
    if (target && typeof target.dispatchEvent === 'function') {
      try { target.dispatchEvent(ev); } catch (_) {}
    }
    return ev;
  }

  function set(raw) {
    var res = validateNick(raw);
    if (!res.ok) {
      return { ok: false, nick: get(), error: res.error };   /* 실패 시 기존 닉네임 유지 · 이벤트 없음 */
    }
    storeSet(res.nick);
    broadcast(res.nick);
    return { ok: true, nick: res.nick, error: null };
  }

  function reset() {
    var cur = null;
    try { cur = readValidStored(); } catch (_) {}
    var n = makeDefaultNick(cur || undefined);
    storeSet(n);
    broadcast(n);
    return { ok: true, nick: n, error: null };
  }

  /* ────────────────────────────────────────────────────────────────
     4) UI — CSS (자동 주입 · 전부 .mlnk- 접두사로 격리)
     ──────────────────────────────────────────────────────────────── */
  var CSS = [
    '.mlnk-card,.mlnk-card *,.mlnk-backdrop,.mlnk-wrap,.mlnk-wrap *{box-sizing:border-box;}',
    '.mlnk-card{',
    '  --mlnk-goldtx:#f0b90b;',
    '  display:block;width:100%;margin:0;',
    '  background:var(--ml-card-bg,var(--card,#111827));',
    '  border:var(--ml-border,1px solid rgba(255,255,255,.08));',
    '  border-radius:var(--ml-radius,16px);',
    '  padding:var(--ml-pad,14px);',
    '  color:var(--tx,#eef2f9);',
    '  font-family:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR","Segoe UI",sans-serif;',
    '  font-size:14px;line-height:1.4;letter-spacing:-.2px;text-align:left;',
    '}',
    ':root[data-theme="light"] .mlnk-card{--mlnk-goldtx:#8a5d00;}',
    '.mlnk-head{display:flex;align-items:center;gap:8px;margin:0 0 10px;min-width:0;}',
    '.mlnk-title{display:inline-flex;align-items:center;gap:6px;margin:0;font-size:12.5px;font-weight:800;color:var(--tx-2,#a6b2c5);letter-spacing:-.1px;white-space:nowrap;line-height:1.2;}',
    '.mlnk-title i{font-style:normal;font-size:14px;line-height:1;}',
    '.mlnk-cur{display:inline-flex;align-items:center;gap:4px;margin-left:auto;min-width:0;font-size:11.5px;font-weight:650;color:var(--tx-3,#7b8799);white-space:nowrap;}',
    '.mlnk-cur b{display:inline-block;max-width:11em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:800;color:var(--mlnk-goldtx,#f0b90b);}',
    '.mlnk-row{display:flex;align-items:center;gap:6px;min-width:0;}',
    '.mlnk-input{',
    '  flex:1 1 auto;min-width:0;width:auto;height:42px;',
    '  padding:0 12px;border-radius:12px;',
    '  border:1px solid var(--line-2,#27303f);',
    '  background:var(--card-2,#151d2a);',
    '  color:var(--tx,#eef2f9);',
    '  font:inherit;font-size:14px;font-weight:750;letter-spacing:-.2px;',
    '  outline:none;-webkit-appearance:none;appearance:none;',
    '  transition:border-color .15s ease,box-shadow .15s ease;',
    '}',
    '.mlnk-input::placeholder{color:var(--tx-3,#7b8799);font-weight:600;opacity:1;}',
    '.mlnk-input:focus{border-color:rgba(240,185,11,.72);box-shadow:0 0 0 3px rgba(240,185,11,.16);}',
    '.mlnk-input.err{border-color:rgba(255,107,107,.85);box-shadow:0 0 0 3px rgba(255,107,107,.14);}',
    '.mlnk-btn{',
    '  flex:0 0 auto;height:42px;padding:0 13px;border-radius:12px;border:0;',
    '  font:inherit;font-size:13px;font-weight:800;letter-spacing:-.2px;white-space:nowrap;',
    '  cursor:pointer;-webkit-tap-highlight-color:transparent;',
    '  display:inline-flex;align-items:center;justify-content:center;gap:4px;',
    '  transition:transform .08s ease,opacity .15s ease;',
    '}',
    '.mlnk-btn:active{transform:scale(.97);}',
    '.mlnk-btn.primary{color:#1a1206;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e);box-shadow:0 6px 14px rgba(240,185,11,.22);}',
    '.mlnk-btn.ghost{color:var(--mlnk-goldtx,#f0b90b);background:rgba(240,185,11,.09);border:1px solid rgba(240,185,11,.45);}',
    '.mlnk-btn:focus-visible,.mlnk-icbtn:focus-visible{outline:2px solid rgba(240,185,11,.85);outline-offset:2px;}',
    '.mlnk-msg{min-height:17px;margin:6px 2px 0;font-size:11.5px;font-weight:650;line-height:1.45;letter-spacing:-.15px;color:var(--tx-3,#7b8799);word-break:keep-all;}',
    '.mlnk-msg.err{color:var(--warn,#ff6b6b);}',
    '.mlnk-msg.ok{color:var(--mlnk-goldtx,#f0b90b);}',
    '@keyframes mlnkShake{0%,100%{transform:translateX(0);}25%{transform:translateX(-4px);}75%{transform:translateX(4px);}}',
    '.mlnk-row.shake{animation:mlnkShake .26s ease;}',

    /* 모달 (항상 다크/골드 — 다른 독립 모듈 모달과 같은 톤) */
    '.mlnk-backdrop{position:fixed;inset:0;z-index:1200;background:rgba(3,6,14,.72);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);opacity:0;transition:opacity .2s ease;}',
    '.mlnk-backdrop.on{opacity:1;}',
    '.mlnk-wrap{position:fixed;inset:0;z-index:1201;display:flex;align-items:center;justify-content:center;padding:18px;pointer-events:none;}',
    '.mlnk-modal{',
    '  --mlnk-goldtx:#f0b90b;',
    '  pointer-events:auto;position:relative;width:100%;max-width:400px;max-height:calc(100dvh - 36px);overflow:auto;',
    '  padding:16px 16px 14px;border-radius:20px;',
    '  background:radial-gradient(120% 80% at 50% 0%,#16233f 0%,rgba(13,20,38,0) 62%),linear-gradient(180deg,#0b1224 0%,#0a101f 55%,#070c17 100%);',
    '  border:1px solid rgba(245,196,81,.34);',
    '  color:#eef2f9;box-shadow:0 30px 80px rgba(0,0,0,.68),inset 0 1px 0 rgba(255,255,255,.06);',
    '  font-family:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR","Segoe UI",sans-serif;',
    '  font-size:14px;line-height:1.4;letter-spacing:-.2px;text-align:left;color-scheme:dark;',
    '  opacity:0;transform:translateY(8px) scale(.97);transition:opacity .18s ease,transform .2s cubic-bezier(.2,.9,.25,1);',
    '}',
    '.mlnk-wrap.on .mlnk-modal{opacity:1;transform:none;}',
    '.mlnk-m-head{display:flex;align-items:center;gap:8px;margin:0 0 12px;}',
    '.mlnk-m-ic{flex:0 0 auto;width:36px;height:36px;border-radius:12px;display:grid;place-items:center;font-size:18px;background:radial-gradient(circle at 30% 25%,rgba(255,231,176,.36),rgba(245,196,81,.09) 62%,transparent);border:1px solid rgba(245,196,81,.42);box-shadow:0 0 18px rgba(245,196,81,.16);}',
    '.mlnk-m-head h2{flex:1 1 auto;min-width:0;margin:0;font-size:16px;font-weight:850;letter-spacing:-.5px;color:#fff3d6;line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlnk-icbtn{flex:0 0 auto;width:34px;height:34px;border-radius:11px;display:grid;place-items:center;background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.1);color:#b9c4d8;font-size:15px;line-height:1;cursor:pointer;padding:0;font-family:inherit;-webkit-tap-highlight-color:transparent;}',
    '.mlnk-icbtn:active{transform:scale(.93);}',
    '.mlnk-m-cur{display:flex;align-items:baseline;gap:6px;margin:0 2px 10px;font-size:12px;font-weight:650;color:#93a0b8;white-space:nowrap;min-width:0;}',
    '.mlnk-m-cur b{min-width:0;overflow:hidden;text-overflow:ellipsis;font-size:13px;font-weight:850;color:#ffe7b0;}',
    '.mlnk-modal .mlnk-input{background:rgba(255,255,255,.055);border-color:rgba(255,255,255,.13);color:#eef2f9;}',
    '.mlnk-modal .mlnk-input::placeholder{color:#7d8aa0;}',
    '.mlnk-modal .mlnk-input:focus{border-color:rgba(245,196,81,.75);box-shadow:0 0 0 3px rgba(245,196,81,.16);}',
    '.mlnk-modal .mlnk-input.err{border-color:rgba(255,107,107,.85);box-shadow:0 0 0 3px rgba(255,107,107,.14);}',
    '.mlnk-modal .mlnk-msg{color:#8e9bb0;}',
    '.mlnk-modal .mlnk-msg.err{color:#ff8484;}',
    '.mlnk-modal .mlnk-msg.ok{color:#ffe7b0;}',
    '.mlnk-m-hint{margin:9px 2px 0;font-size:10.5px;font-weight:650;color:#7d8aa0;line-height:1.45;word-break:keep-all;}',
    'html.mlnk-open,html.mlnk-open #main{overflow:hidden!important;}',
    '@media (max-width:359px){',
    '  .mlnk-btn{padding:0 10px;font-size:12px;}',
    '  .mlnk-cur b{max-width:8em;}',
    '}',
    '@media (prefers-reduced-motion: reduce){',
    '  .mlnk-backdrop,.mlnk-modal,.mlnk-btn{transition:none!important;animation:none!important;}',
    '}'
  ].join('\n');

  var cssInjected = false;
  function injectCSS() {
    if (cssInjected) return;
    cssInjected = true;
    try {
      if (typeof document === 'undefined') return;
      if (document.getElementById('mlnk-style')) return;
      var s = document.createElement('style');
      s.id = 'mlnk-style';
      s.textContent = CSS;
      (document.head || document.documentElement).appendChild(s);
    } catch (_) {}
  }

  /* ────────────────────────────────────────────────────────────────
     5) UI — 조각 만들기 · 동기화
     ──────────────────────────────────────────────────────────────── */
  var uiList = [];
  var eventsBound = false;

  function bindEvents() {
    if (eventsBound) return;
    var w = win();
    if (!w || typeof w.addEventListener !== 'function') return;
    eventsBound = true;
    try {
      w.addEventListener(EVENT_NAME, function (e) {
        var nick = e && e.detail && e.detail.nick;
        if (nick) syncUI(nick);
      });
      w.addEventListener('storage', function (e) {
        if (!e || e.key !== STORE_KEY || !e.newValue) return;
        var res = validateNick(e.newValue);
        if (res.ok) broadcast(res.nick);     /* 다른 탭 변경 → 이 탭 UI에 중계 */
      });
    } catch (_) {}
  }
  function syncUI(nick) {
    for (var i = uiList.length - 1; i >= 0; i--) {
      var u = uiList[i];
      if (!u) { uiList.splice(i, 1); continue; }
      if (u.root && u.root.isConnected === false) { uiList.splice(i, 1); continue; }
      try { u.sync(nick); } catch (_) {}
    }
  }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }

  function buildFields() {
    var curB = el('b', '', get());
    curB.setAttribute('data-mlnk-cur', '');

    var input = el('input', 'mlnk-input');
    input.type = 'text';
    input.setAttribute('autocomplete', 'off');
    input.setAttribute('autocapitalize', 'off');
    input.setAttribute('autocorrect', 'off');
    input.setAttribute('spellcheck', 'false');
    input.setAttribute('enterkeyhint', 'done');
    input.setAttribute('aria-label', '닉네임 (2~10자)');
    input.placeholder = '닉네임 입력 (2~10자)';
    input.value = get();

    var saveBtn = el('button', 'mlnk-btn primary', '저장');
    saveBtn.type = 'button';
    var randBtn = el('button', 'mlnk-btn ghost', '🎲 랜덤');
    randBtn.type = 'button';
    randBtn.title = '익명개미XXXX 새로 발급';
    randBtn.setAttribute('aria-label', '익명 닉네임 랜덤 재발급');

    var row = el('div', 'mlnk-row');
    row.appendChild(input); row.appendChild(saveBtn); row.appendChild(randBtn);

    var msg = el('p', 'mlnk-msg', HINT);
    msg.setAttribute('role', 'status');
    msg.setAttribute('aria-live', 'polite');

    return { curB: curB, input: input, saveBtn: saveBtn, randBtn: randBtn, row: row, msg: msg };
  }

  function wireControl(r, hooks) {
    hooks = hooks || {};
    function setMsg(kind, text) {
      r.msg.className = 'mlnk-msg' + (kind ? ' ' + kind : '');
      r.msg.textContent = text;
      if (kind === 'err') r.input.classList.add('err'); else r.input.classList.remove('err');
    }
    function live() {
      var raw = r.input.value;
      if (!sanitizeNick(raw)) { setMsg('', HINT); return; }
      var res = validateNick(raw);
      if (res.ok) setMsg('', '사용할 수 있는 닉네임이에요 · ' + nickLen(res.nick) + '/' + MAX_LEN + '자');
      else setMsg('err', res.error);
    }
    function shake() {
      try {
        r.row.classList.remove('shake');
        void r.row.offsetWidth;
        r.row.classList.add('shake');
      } catch (_) {}
    }
    function doSave() {
      var res = set(r.input.value);
      if (res.ok) {
        r.input.value = res.nick;
        setMsg('ok', '닉네임을 저장했어요 ✓');
        if (typeof hooks.onSaved === 'function') hooks.onSaved(res.nick);
      } else {
        setMsg('err', res.error || '저장하지 못했어요.');
        shake();
      }
    }
    function doRandom() {
      var res = reset();
      r.input.value = res.nick;
      setMsg('ok', '새 익명 닉네임을 발급했어요 ✓');
      if (typeof hooks.onSaved === 'function') hooks.onSaved(res.nick);
    }
    r.input.addEventListener('input', live);
    r.input.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); doSave(); }
    });
    r.saveBtn.addEventListener('click', doSave);
    r.randBtn.addEventListener('click', doRandom);

    return {
      setMsg: setMsg,
      sync: function (nick) {
        r.curB.textContent = nick;
        if (document.activeElement !== r.input) {
          r.input.value = nick;
          setMsg('', HINT);
        }
      }
    };
  }

  /* ────────────────────────────────────────────────────────────────
     6) renderSettingsCard(container) — 설정 탭용 다크/골드 카드
     ──────────────────────────────────────────────────────────────── */
  function renderSettingsCard(container) {
    if (typeof document === 'undefined') return null;
    injectCSS();
    var host = container;
    if (typeof host === 'string') { try { host = document.querySelector(host); } catch (_) { host = null; } }
    if (!host || typeof host.appendChild !== 'function') return null;

    /* 같은 컨테이너에 이미 붙인 카드가 있으면 교체 */
    try {
      var prev = host.querySelector ? host.querySelector('[data-mlnk-card]') : null;
      if (prev && prev.parentNode) prev.parentNode.removeChild(prev);
    } catch (_) {}

    var card = el('section', 'mlnk-card');
    card.setAttribute('data-mlnk-card', 'settings');
    card.setAttribute('aria-label', '닉네임 변경');

    var head = el('div', 'mlnk-head');
    var title = el('h2', 'mlnk-title');
    var ic = el('i', '', '🏷️');
    ic.setAttribute('aria-hidden', 'true');
    title.appendChild(ic);
    title.appendChild(document.createTextNode('닉네임'));
    head.appendChild(title);

    var r = buildFields();
    var cur = el('span', 'mlnk-cur');
    cur.appendChild(document.createTextNode('현재 닉네임 '));
    cur.appendChild(r.curB);
    head.appendChild(cur);

    card.appendChild(head);
    card.appendChild(r.row);
    card.appendChild(r.msg);

    var ui = wireControl(r, {});
    ui.root = card;
    host.appendChild(card);
    uiList.push(ui);
    bindEvents();
    return card;
  }

  /* ────────────────────────────────────────────────────────────────
     7) openModal() / closeModal() — 3D 월드·기도·공유카드용 초간단 모달
     ──────────────────────────────────────────────────────────────── */
  var modal = { backdrop: null, wrap: null, ui: null, lastFocus: null, closeTimer: 0 };

  function onModalKey(e) {
    if (!modal.wrap) return;
    if (e.key === 'Escape') { e.preventDefault(); closeModal(); return; }
    if (e.key === 'Tab') {
      try {
        var all = modal.wrap.querySelectorAll('button, input, [href], [tabindex]:not([tabindex="-1"])');
        var list = Array.prototype.filter.call(all, function (n) {
          return !n.disabled && (n.getClientRects ? n.getClientRects().length > 0 : true);
        });
        if (!list.length) return;
        var first = list[0], last = list[list.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      } catch (_) {}
    }
  }

  function closeModal() {
    if (!modal.wrap) return false;
    var backdrop = modal.backdrop, wrap = modal.wrap, ui = modal.ui, lastFocus = modal.lastFocus;
    if (modal.closeTimer) { try { clearTimeout(modal.closeTimer); } catch (_) {} }
    modal.backdrop = null; modal.wrap = null; modal.ui = null; modal.lastFocus = null; modal.closeTimer = 0;
    try {
      wrap.classList.remove('on');
      if (backdrop) backdrop.classList.remove('on');
      if (document.documentElement) document.documentElement.classList.remove('mlnk-open');
      document.removeEventListener('keydown', onModalKey, true);
      if (ui) { var idx = uiList.indexOf(ui); if (idx >= 0) uiList.splice(idx, 1); }
      setTimeout(function () {
        try { if (wrap.parentNode) wrap.parentNode.removeChild(wrap); } catch (_) {}
        try { if (backdrop && backdrop.parentNode) backdrop.parentNode.removeChild(backdrop); } catch (_) {}
      }, 220);
      if (lastFocus && typeof lastFocus.focus === 'function') {
        try { lastFocus.focus({ preventScroll: true }); } catch (_) { try { lastFocus.focus(); } catch (__) {} }
      }
    } catch (_) {}
    return true;
  }

  function openModal(opts) {
    if (typeof document === 'undefined') return null;
    injectCSS();
    bindEvents();
    if (modal.wrap) {     /* 이미 열려 있으면 그대로 재사용 */
      try { modal.ui.input.focus(); modal.ui.input.select(); } catch (_) {}
      return modal.ui.root;
    }
    opts = opts || {};
    var lastFocus = document.activeElement;

    var backdrop = el('div', 'mlnk-backdrop');
    var wrap = el('div', 'mlnk-wrap');
    wrap.setAttribute('role', 'dialog');
    wrap.setAttribute('aria-modal', 'true');
    wrap.setAttribute('aria-labelledby', 'mlnkModalTitle');

    var box = el('div', 'mlnk-modal');

    var head = el('div', 'mlnk-m-head');
    var ic = el('span', 'mlnk-m-ic', '🏷️');
    ic.setAttribute('aria-hidden', 'true');
    head.appendChild(ic);
    var h2 = el('h2', '', '닉네임 변경');
    h2.id = 'mlnkModalTitle';
    head.appendChild(h2);
    var xbtn = el('button', 'mlnk-icbtn', '✕');
    xbtn.type = 'button';
    xbtn.setAttribute('aria-label', '닫기');
    head.appendChild(xbtn);
    box.appendChild(head);

    var r = buildFields();
    var curLine = el('div', 'mlnk-m-cur');
    curLine.appendChild(document.createTextNode('지금 닉네임'));
    curLine.appendChild(r.curB);
    box.appendChild(curLine);

    box.appendChild(r.row);
    box.appendChild(r.msg);
    box.appendChild(el('p', 'mlnk-m-hint', '저장하면 게시판·공유 카드·3D 월드에 바로 반영돼요.'));

    wrap.appendChild(box);
    (document.body || document.documentElement).appendChild(backdrop);
    (document.body || document.documentElement).appendChild(wrap);

    modal.backdrop = backdrop;
    modal.wrap = wrap;
    modal.lastFocus = lastFocus;

    var ui = wireControl(r, {
      onSaved: function (nick) {
        if (typeof opts.onSaved === 'function') { try { opts.onSaved(nick); } catch (_) {} }
        if (opts.keepOpen) return;
        modal.closeTimer = setTimeout(function () { modal.closeTimer = 0; closeModal(); }, 420);
      }
    });
    ui.root = box;
    modal.ui = ui;
    uiList.push(ui);

    xbtn.addEventListener('click', function () { closeModal(); });
    backdrop.addEventListener('click', function () { closeModal(); });
    document.addEventListener('keydown', onModalKey, true);

    try { document.documentElement.classList.add('mlnk-open'); } catch (_) {}

    setTimeout(function () {
      try { backdrop.classList.add('on'); wrap.classList.add('on'); } catch (_) {}
      try {
        r.input.focus({ preventScroll: true });
        r.input.setSelectionRange(0, r.input.value.length);
      } catch (_) {}
    }, 16);
    return box;
  }

  /* ────────────────────────────────────────────────────────────────
     8) 공개 API · 자동 초기화
     ──────────────────────────────────────────────────────────────── */
  var API = {
    version: VERSION,
    STORE_KEY: STORE_KEY,
    EVENT_NAME: EVENT_NAME,
    MIN_LEN: MIN_LEN,
    MAX_LEN: MAX_LEN,
    PREFIX: PREFIX,
    sanitizeNick: sanitizeNick,
    validateNick: validateNick,
    get: get,
    set: set,
    reset: reset,
    randomNick: makeDefaultNick,   /* v4.12.90 · 드로어 프로필 카드 🎲 — 저장 없이 입력칸에만 랜덤 닉네임 채우기 */
    renderSettingsCard: renderSettingsCard,
    openModal: openModal,
    closeModal: closeModal,
    _test: {
      nickLen: nickLen,
      makeDefaultNick: makeDefaultNick,
      containsImpersonation: containsImpersonation,
      containsProfanity: containsProfanity,
      compactForCheck: compactForCheck,
      readValidStored: readValidStored,
      IMPERSONATE: IMPERSONATE,
      PROFANITY_KO: PROFANITY_KO,
      PROFANITY_EN_STRONG: PROFANITY_EN_STRONG,
      PROFANITY_EN_SHORT: PROFANITY_EN_SHORT,
      ERR: ERR,
      HINT: HINT
    }
  };

  root.MLNick = API;
  var _w = win();
  if (_w && _w !== root) { try { _w.MLNick = API; } catch (_) {} }   /* 테스트용 가짜 window · 브라우저에선 동일 객체 */
  if (typeof module !== 'undefined' && module.exports) module.exports = API;

  /* 브라우저에서는 로드 즉시 저장값을 보장(없으면 익명개미XXXX 자동 생성·저장) + 이벤트 연결 */
  try {
    if (typeof document !== 'undefined' && win()) {
      bindEvents();
      get();
    }
  } catch (_) {}
})(typeof globalThis !== 'undefined' ? globalThis : this);
